#!/usr/bin/env python3
"""The digitizer's whole core (gateware/rtl/core.v) with the head's models, driven over the simulated Ethernet cable by the host's own software:

    $EM firmware/test/test_core.py [part ...] [slow] [prove]        numpy, scipy; Verilator (slow: iverilog, which knows unknown values; ten times longer)

Parts, each on a simulation of its own: sweep (the head programmed and swept; every sample against dsp/ddc_design.py, every header), raw (raw captures, the known pattern,
over-range), clock (the head's supply and clock lost and back), log (motion sensor, GNSS, autopilot, pulses, marks), serial (the second way in, both at once)."""
import concurrent.futures
import glob
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gateware")
sys.path[:0] = [HERE, os.path.dirname(HERE), G + "/dsp"]
import ddc_design                                                               # noqa: E402
import fastsim                                                                  # noqa: E402
from dronesar_head import ctrl                                                  # noqa: E402
from dronesar_rec import gnss, motion, stream                                                 # noqa: E402
from dronesar_rec.udpbus import BusError, UdpBus                                # noqa: E402
from wire import Sock, Wire                                                     # noqa: E402

MAC = bytes.fromhex("024453415201")
SLOW = "slow" in sys.argv
PERIOD = 55000
MODELS = ["wire_pipe", "rgmii_phy_model", "ecp5_sim_models", "ism330_model", "head_model", "lmx2491_model", "pe43711_model"]
RTL = ["core", "net", "eth_rx", "eth_cmd", "eth_tx", "eth_tmpl", "pkt_ring", "pkt_samples", "pkt_log", "ram2k", "bus_cdc", "uart_bus", "clk_watch", "head_ctrl", "head_spi", "ddc",
       "raw_cap", "imu", "serial_rec", "serial_tx"]


def echoes():
    """What the four converters show from the trigger on: three echoes at each receiver, a little noise, and at the second one a burst that is too loud."""
    n = np.arange(65536)
    r = np.random.default_rng(7)
    x = np.zeros((2, 65536), complex)
    for f, a, p, d in ((0.31e6, 2500, 0.3, 0.9), (1.27e6, 900, 2.0, -0.4), (2.9e6, 300, 1.0, 2.2)):
        for k in (0, 1):
            x[k] += a * np.exp(1j * (2 * np.pi * f / 50e6 * n + p + k * d))
    x += r.normal(0, 3, x.shape) + 1j * r.normal(0, 3, x.shape)
    x[1, 20000:20400] += 7800 * np.sign(np.sin(2 * np.pi * 1.6e6 / 50e6 * n[:400])) * (1 + 1j)
    f = lambda v: np.clip(np.round(v), -8192, 8191).astype(int)
    return f(x[0].real), f(x[0].imag), f(x[1].real), f(x[1].imag)


def build(tag="core", swap=None):
    src = ["%s/rtl/%s.v" % (G, n) for n in RTL]
    if swap:
        src = [swap[1] if s.endswith("/%s.v" % swap[0]) else s for s in src]
    mod = ["%s/test/models/%s.v" % (G, n) for n in MODELS]
    top = G + "/test/tb_core.v"
    if SLOW:
        out = "%s/build/tb_%s.vvp" % (G, tag)
        r = subprocess.run(["iverilog", "-g2005", "-Wall", "-I", G + "/rtl", "-o", out, top] + mod + src, capture_output=True, text=True)
        if r.returncode or "warning" in r.stderr.replace("all 65536 words", "").replace("tb_core.v:35: warning: @* is sensitive", ""):
            raise SystemExit(r.stderr)
        return out
    return fastsim.build("tb_core", [top] + mod, src, "tb_" + tag, G)


def need(ok, what):
    if not ok:
        raise AssertionError(what)


class Rig:
    def __init__(self, w):
        self.w = w
        self.sock = Sock(w, MAC)
        self.bus = UdpBus("10.0.0.2", sock=self.sock, timeout=400e-6)
        self.head = ctrl.Head(self.bus, sleep=lambda s: w.wait(min(s, 20e-6)))
        self.rec = Sock(w, MAC, port=40010)
        self.rbus = UdpBus("10.0.0.2", sock=self.rec, timeout=400e-6)
        for _ in range(200):                                                    # the head's clock must first be believed
            if self.bus.read(0x0238) & 1:
                break
            w.wait(20e-6)
        need(self.bus.read(0x0238) == 1, "the head's clock is not believed, or was lost: %08X" % self.bus.read(0x0238))
        w.wait(120e-6)                                                          # the attenuator's first word

    def program(self):
        self.head.check_wires()
        self.head.program(verify=False)                                         # reading every register back is test_sim.py's
        self.bus.write(ctrl.FAULT, 0x3F)
        self.head.set_limits(4)                                                 # a typical board's

    def go(self, ctrl_bits, **start):
        self.bus.write(0x0104, ctrl_bits)
        self.head.start(**(start or dict(armed=False)))

    def packets(self):
        """What has come to the recorder's address since."""
        out = b"".join(f.data for f in self.w.take("udp", self.rec.port) if self.good(f))
        return stream.packets(out)

    @staticmethod
    def good(f):
        need(f.ok and len(f.data) == stream.SIZE, "a packet is broken")
        return True


def part_sweep(r):
    w, b = r.w, r.bus
    r.program()
    r.rbus.write(0x0210, 1)
    need(b.read(0x0218) == 40010 and b.read(0x0214) == 0x0A000001, "the stream's address")
    r.go(1, att_db=10, antennas=("H", "V"))
    w.wait(3 * 1.1e-3 + 60e-6)
    b.write(ctrl.CTRL, 0)
    w.wait(1.2e-3)
    p = r.packets()
    lost, dropped = stream.missing(p)
    n, t, x, f = stream.sweeps(p)
    need(lost == dropped == 0 and len(n) >= 3 and x.shape[1:] == (3360, 2), "%d sweeps, %d lost, %d dropped, %s" % (len(n), lost, dropped, x.shape))
    need((np.diff(n) == 1).all() and (np.diff(t.astype(np.int64)) == PERIOD).all(), "sweep numbers %s, triggers %s apart" % (n, np.diff(t)))
    # every sample
    i1, q1, i2, q2 = echoes()
    ints = ddc_design.integers()
    want = [ddc_design.ddc(a[:3360 * 15 + 300], c[:3360 * 15 + 300], ints, True) for a, c in ((i1, q1), (i2, q2))]
    for k in range(len(n)):
        for m in (0, 1):
            y = want[m][0][:3360] + 1j * want[m][1][:3360]
            need(np.array_equal(x[k, :, m], y.astype(complex)), "sweep %d receiver %d: %d samples differ, the first at %d" %
                 (k, m + 1, (x[k, :, m] != y).sum(), np.argmax(x[k, :, m] != y)))
    # every header of a sweep that was sent
    s = p[p["type"] == 1]
    s = s[s["sweep"] == n[1]]
    fl = s["flags"]
    bit = lambda k: (fl >> k & 1).astype(bool)
    rise = int(s["rise"][-1])
    print("rise", s["rise"], "status", s["status"], "flags", ["%03X" % v for v in fl]) if "-v" in sys.argv else None
    need(1000 < rise < 1100 and s["rise"][0] == rise, "the flag rose %d clocks after the trigger" % rise)
    fall = rise + 49000
    first = s["t"].astype(np.int64) - int(s["t_trig"][0])
    need((np.diff(first) == 2400).all() and first[0] == 53, "packets begin %s" % first[:3])
    a, e = first, first + 2400
    need((bit(1) == (a >= rise) & (e <= fall)).all() and (bit(2) == (a < fall) & (e > rise)).all(), "the gate's marks: %s %s" % (bit(1) * 1, bit(2) * 1))
    need((bit(0) == (e < fall + 100)).all() or bit(0)[:20].all(), "sent: %s" % (bit(0) * 1))
    ok = stream.sent(stream.sweeps(p)[3])
    need(ok[1] and not ok[0], "the reader's rule takes the sweeps %s as sent; the first after a start is not, the second is" % ok.tolist())
    need([int(v) & ~(3 << 6 | 1 << 3 | 1 << 4 | 1 << 5) for v in fl] == list(stream.PLAIN), "a sweep's flags are not what stream.py has: %s" % ["%03X" % v for v in fl])
    need((bit(11) == (s["index"] == 20)).all() and (s["n"] == 160).all(), "the last packet's mark")
    pol = [int(p[(p["type"] == 1) & (p["sweep"] == k)]["flags"][5]) >> 6 & 3 for k in n]
    need(all(a != c and {a, c} == {1, 2} for a, c in zip(pol[1:], pol[2:])), "the antennas: %s" % pol)
    need((s["att_qdb"][2:19] == 40).all() and (s["status"][2:19] >> 4 & 7 == 5).all(), "attenuator %s, status %s" % (s["att_qdb"], s["status"]))
    y = np.abs(x[1, :, 1]) >= 0
    cut = np.array([(np.abs(np.stack([want[1][0], want[1][1]])[:, 160 * k:160 * k + 160]) >= 32767).any() for k in range(21)])
    need((bit(3) == cut).all() and cut.any(), "cut samples are marked at %s, are at %s" % (np.flatnonzero(bit(3)), np.flatnonzero(cut)))
    # the power: the CIC's output squared, over 480 samples
    for m, name in ((0, "power1"), (1, "power2")):
        e2 = want[m][2].astype(np.int64) ** 2 + want[m][3].astype(np.int64) ** 2
        c = np.concatenate([[0], np.cumsum(e2)])
        got = s[name].astype(np.int64)
        ends = np.append(0, 480 * np.arange(1, 22) + off) if (off := next((o for o in range(-9, 9) if got[0] == c[480 + o]), None)) is not None else None
        need(ends is not None and abs(off) < 4 and (got == np.diff(c[ends])).all(), "%s: %s, not %s" % (name, got[:3], np.diff(c[480 * np.arange(4)])))
    need(w.x(5) == 0, "%d rules broken at the head" % w.x(5))
    f = b.read(ctrl.FAULT)
    need(f == 0, "faults %02X" % f)
    return len(n) * 6720


def part_raw(r):
    w, b = r.w, r.bus
    r.program()
    r.rbus.write(0x0210, 1)
    r.go(1 | 4)                                                                 # raw captures
    w.wait(2.4e-3)
    p = r.packets()
    n, t, x, f = stream.sweeps(p)
    need(len(n) >= 2 and x.shape[1] == 1920 and (p["type"] == 3).all() and stream.missing(p) == (0, 0), "%d raw captures" % len(n))
    e = [v[:1920] * 4 for v in echoes()]
    for k in range(len(n)):
        need(np.array_equal(x[k, :, 0], e[0] + 1j * e[1]) and np.array_equal(x[k, :, 1], e[2] + 1j * e[3]), "raw samples differ in capture %d" % k)
    # over-range, a channel at a time, seen in the header and in each raw sample's lowest bit
    for ch in range(4):
        w.x(12, ch)
        w.wait(1.2e-3)
        r.packets()
        w.wait(1.15e-3)
        p = r.packets()
        q = p[-3]
        need([int(v) for v in q["over"]] == [255 * (k == ch) for k in range(4)] and q["flags"] >> 4 & 1, "over-range at %d: %s" % (ch, q["over"]))
        need((q["iq"][:, ch] & 1).all() and not (np.delete(q["iq"], ch, 1) & 3).any(), "over-range marks in the samples")
    w.x(12, 15)
    # the known pattern, more packets than the sweep has room for (30 a sweep: 1440 us), so each trigger cuts the last sweep off
    b.many([("w", 0x0104, 9), ("w", 0x0108, 30)])
    w.wait(1.2e-3)
    r.packets()
    c0 = b.read(0x0118)
    w.wait(2.5e-3)
    p = r.packets()
    v = np.frombuffer(p["iq"].tobytes(), "<u4").reshape(len(p), 160, 2)
    need((v[..., 1] == ~v[..., 0]).all() and (np.diff(v[..., 0], axis=1) == 1).all() and (p["flags"] >> 9 & 1).all(), "the known pattern")
    need(b.read(0x0118) - c0 in (2, 3) and stream.missing(p)[0] == 0 and stream.missing(p)[1] in (2, 3), "cut sweeps: %d, %s" % (b.read(0x0118) - c0, stream.missing(p)))
    # nobody reads the ring? then the board drops, says so, and goes on
    b.write(0x0108, 21)
    b.write(ctrl.CTRL, 0)
    w.wait(1.2e-3)
    b.write(0x0104, 0)
    # one at once, without a sweep
    r.packets()
    b.write(0x0104, 5)
    b.write(0x0168, 1)
    w.wait(0.7e-3)
    p = r.packets()
    need(len(p) == 12 and (p["type"] == 3).all(), "a capture on request: %d packets" % len(p))
    # the pages that nothing answers in, and the top level's page
    b.write(0x0310, 0xCAFE0001)
    need(b.read(0x0310) == 0xCAFE0001, "page 3")
    try:
        b.read(0x0400)
        need(False, "page 4 answered")
    except BusError:
        pass
    return 4 * 1920 * len(n)


def part_clock(r):
    w, b = r.w, r.bus
    r.rbus.write(0x0210, 1)
    b.write(0x0104, 3)
    t0 = b.many([("r", 0x0120), ("r", 0x0124)])
    w.wait(2.2e-3)
    need(b.read(0x020C) in range(49999, 50009), "the head's clock counted as %d in a second of 25000 clocks" % b.read(0x020C))     # the bench's own clock is 150 ppm slow
    r.program()
    r.go(3, att_db=10, antennas=("H",))
    w.wait(0.4e-3)
    need(b.read(ctrl.STATUS) >> 5 & 1, "it does not sweep")
    for how in ("still", "power"):
        for _ in range(200):                                                    # in the middle of a sweep, with the amplifier on
            if w.x(10) & 0x09 == 0x09:
                break
            w.wait(20e-6)
        need(w.x(10) & 0x09 == 0x09, "the amplifier is not on: %03X" % w.x(10))
        if how == "still":
            w.x(2, 300000)
        else:
            w.x(1, 0)
            w.wait(1e-6)
            need(w.x(10) & 0x1FF == 0, "lines to a head without supply: %03X" % w.x(10))
        w.wait(60e-6)
        if how == "power":
            for a in (0x0000, 0x0100):
                try:
                    b.read(a)
                    need(False, "page %02X answered without a clock" % (a >> 8))
                except BusError:
                    pass
            need(b.read(0x0200) == 0x44535331 and b.read(0x0238) & 1 == 0, "the board itself must go on")
            w.x(1, 1)
        for _ in range(100):
            if b.read(0x0238) & 1:
                break
            w.wait(20e-6)
        need(b.read(0x0238) & 1, "the clock is not believed again")
        w.wait(150e-6)
        need(b.read(0x0104) == 0 and b.read(ctrl.CTRL) == 0 and not b.read(ctrl.STATUS) >> 5 & 1, "after a lost clock (%s) nothing may run by itself" % how)
        r.program()
        if how == "still":
            r.go(3, att_db=10, antennas=("V", "H"))
        else:
            r.go(3)
            w.wait(1.3e-3)
    need(b.read(0x0238) == 0x201, "clock losses: %08X" % b.read(0x0238))
    t1 = b.many([("r", 0x0120), ("r", 0x0124)])
    need(t1[0] > t0[0] and t1[1] == t0[1] == 0, "the clock count must survive")
    p = r.packets()
    need(stream.missing(p)[0] == 0 and (p[p["type"] == 1]["status"][-1] & 15) == 2, "packet numbers go on, and say how often the clock was lost")
    ev = [x for x in stream.records(p) if x[0] == "event"]
    need([e[2][4] for e in ev if e[2][0] & 2] == [0, 1, 2], "events: %s" % ev)
    need(w.x(5, 1) == 1 and w.x(5, 19) == 1, "the amplifier could not be switched off in its order, twice, and only then")
    # somebody switches clocks
    w.x(13, 1)
    w.wait(5e-6)
    need(b.read(0x0238) & 1 == 0 and w.x(10) == 0, "hold")
    w.x(13, 0)
    w.wait(400e-6)
    need(b.read(0x0238) & 1, "after hold")
    return 3


def part_log(r):
    w, b = r.w, r.bus
    r.program()
    r.rbus.write(0x0210, 1)
    b.many([("w", 0x0134, 100), ("w", 0x0138, 100), ("w", 0x0144, 2), ("w", 0x0104, 2)])
    nap = lambda s: w.wait(min(s, 20e-6))                                       # noqa: E731
    motion.start(b, nap)                                                        # who it is, every register written and read back
    w.wait(3e-3)                                                                 # the sensor's INT1 is up, unread, before the log begins: no edge will come
    r.go(2 | 0x20)
    said = {"gnss": b"$GNGGA,not a real one*00\r\n" + bytes(range(256))[::9], "autopilot": bytes([0xFD, 9, 0, 0, 0xFF, 0x55, 0xAA])}
    pulses = []
    for k in range(max(map(len, said.values()))):
        for name, x in (("gnss", 3), ("autopilot", 9)):
            if k < len(said[name]):
                w.x(x, said[name][k])
        if k % 9 == 4:
            pulses.append(w.x(4))
            w.wait(20e-6)
    told = gnss.settings(**gnss.FLIGHT)
    gnss.send(b, told, lambda s: w.wait(50e-6))
    w.wait(7e-3)
    own = w.x(11)                                                                # so many sets at the sensor's own rate; from here on each comes 14 us before a sweep
    w.x(15, 1)
    w.wait(3.5e-3)
    aimed = w.x(11) - own
    w.x(15, 0)
    b.write(ctrl.CTRL, 0)
    w.wait(1.2e-3)
    need(aimed >= 2, "the motion sensor was to come just before a sweep, and did %d times" % aimed)
    late = b.read(0x014C) >> 16
    need(late == 1, "%d of the motion sensor's readings counted as late, not the first alone" % late)
    b.write(0x0104, 0)
    w.wait(0.6e-3)
    p = r.packets()
    rec = stream.records(p)
    need(stream.missing(p) == (0, 0) and b.read(0x0154) == 0, "log packets missing")
    for name in said:
        got = b"".join(x[2] for x in rec if x[0] == name)
        need(got == said[name], "%s: %r" % (name, got))
    t = [x for x in rec if x[0] == "pps"]
    need([int.from_bytes(x[2], "little") for x in t] == list(range(1, len(pulses) + 1)) and all(0 <= x[1] - q <= 4 for x, q in zip(t, pulses)), "pulses: %s, given at %s" % (t, pulses))
    lo, hi = b.many([("r", 0x012C), ("r", 0x0130)])
    need(hi << 32 | lo == t[-1][1] and b.read(0x0128) == len(pulses), "the last pulse's time")
    m = [(x[1], int.from_bytes(x[2], "little")) for x in rec if x[0] == "mark"]
    need(len(m) >= 3 and all(c[0] - a[0] == 2 * PERIOD and c[1] - a[1] == 2 for a, c in zip(m, m[1:])), "marks: %s" % m)
    a, c = [x for x in rec if x[0] == "imu_rates"], [x for x in rec if x[0] == "imu_acc"]
    need(len(a) == len(c) >= 6 and [x[1] for x in a] == [x[1] for x in c], "%d and %d records of the motion sensor" % (len(a), len(c)))
    for x, y in zip(a, c):
        n = x[2][0]
        need(x[2] + y[2][:6] == bytes((n + 16 * k) & 0xFF for k in range(14)) and y[2][6] == 7, "the motion sensor's numbers: %s %s" % (x[2].hex(), y[2].hex()))
    seen = [x[2][0] for x in a]
    need(seen == list(range(seen[0], seen[0] + len(seen))) and seen[0] <= 3 and w.x(11) - seen[-1] <= 1, "sets of numbers %s of %d" % (seen, w.x(11)))
    d = np.diff([x[1] for x in a if x[2][0] <= own])[1:]                        # the first was found standing: its time is when it was found
    need((np.abs(d - 60000) < 1700).all(), "INT1's times: %s apart" % d)
    need(w.x(8) == 0, "the motion sensor's wires moved %d times during a sweep" % w.x(8))
    heard = bytes(iter(lambda: w.x(14), 256))
    need(heard == told and len(told) > 64, "the GNSS receiver heard %r" % heard)
    need(b.read(0x0158) == 0, "characters without a stop bit")
    return len(rec)


def part_serial(r):
    w, b = r.w, r.bus

    def say(line, meanwhile=False):
        for c in (line + "\n").encode():
            w.x(6, c)
            if meanwhile and c % 3 == 0:
                need(b.read(0x0200) == 0x44535331, "the Ethernet's turn")
        out = b""
        for _ in range(3000):
            c = w.x(7)
            if c:
                out += bytes([c])
                if c == 10:
                    return out.decode().strip()
            else:
                w.wait(5e-6)
        raise AssertionError("no answer to %r" % line)

    for line, want in (("R 0200", "44535331"), ("R 0100", "44534431"), ("r 0000", "44534331"), ("W 0108 00000007", "K"), ("R0108", "00000007"), ("R 0500", "!"), ("W 0210 00000001", "!"), ("R 0210", "00000000"),
                       ("R 02000", "?"), ("hello", "?"), ("W 0108 0007", "?"), ("R 0108", "00000007"), ("R 0204", "20261225")):
        a = say(line, meanwhile=len(line) % 2 == 0)
        need(a == want, "%r answered %r, not %r" % (line, a, want))
    # a new address, given over the serial line: how a board on a bench gets one
    need(say("W 021C 0A000009") == "K", "a new address")
    w.wait(20e-6)
    need(UdpBus("10.0.0.9", sock=Sock(w, MAC, port=40020), timeout=400e-6).read(0x021C) == 0x0A000009, "the new address does not answer")
    try:
        UdpBus("10.0.0.2", sock=Sock(w, MAC, port=40021), timeout=200e-6, tries=2).read(0x021C)
        need(False, "the old address still answers")
    except BusError:
        pass
    return 15


PARTS = {k[5:]: v for k, v in list(globals().items()) if k.startswith("part_")}


ALLOWED = {"clock": 2}                                                          # that part takes the clock and the supply away in mid-sweep


def job(prog, part):
    os.makedirs(G + "/build", exist_ok=True)
    t0 = time.time()
    w = Wire(prog, log="%s.%s.log" % (os.path.splitext(prog)[0], part))
    try:
        w.wait(3e-6)
        n = PARTS[part](Rig(w))
        need(w.x(5) == ALLOWED.get(part, 0), "%d rules broken at the head" % w.x(5))
        print("        %-7s %.0f s" % (part, time.time() - t0)) if "-v" in sys.argv else None
        return n
    except (AssertionError, RuntimeError, BusError, ctrl.HeadError, ValueError) as e:
        return "%s: %s" % (type(e).__name__, str(e)[:400])
    finally:
        w.close()


FAULTS = [("imu", "log", "an INT1 that was up before the log is never read", "(!i1[2] || &up)", "!i1[2]"),
          ("core", "sweep", "the receivers exchanged", "{oq2, oi2, oq1, oi1};", "{oq1, oi1, oq2, oi2};"),
          ("core", "sweep", "sample 0 a clock late", "if (start_at == 16'd0) begin start <= 1'b1; st_run <= 1'b0; end", "if (1'b0) begin start <= 1'b1; st_run <= 1'b0; end"),
          ("pkt_samples", "sweep", "a square lost at each packet's end", "(full ? 44'd0 : p1_now) + ((yv & ~ys) ?", "(full ? 44'd0 : p1_now) + ((yv & ~ys & ~full & (n != 8'd0)) ?"),
          ("pkt_samples", "raw", "over-range counted at another channel", "g_ov[i] <= ov[i];", "g_ov[i] <= ov[i ^ 1];"),
          ("raw_cap", "raw", "one raw sample lost", "if (wa_now == N - 1) begin giving <= 1'b1; ra <= 11'd0;", "if (wa_now == N - 1) begin giving <= 1'b1; ra <= 11'd1;"),
          ("core", "clock", "the lines not held low without supply", "wire        open = alive & head_ok;", "wire        open = alive;"),
          ("bus_cdc", "clock", "no answer without a clock", "if (!alive || a2 != t || busy) begin", "if (1'b0) begin"),
          ("core", "log", "the motion sensor read at any time", "wire        quiet = ~gate &", "wire        quiet = 1'b1 | ~gate &"),
          ("core", "log", "the motion sensor read until the flag rises", "since == 17'd3000", "since == 17'd99999"),
          ("serial_rec", "log", "the last bytes of a line kept back", "if (quiet == 5'd30) begin has <= 1'b1;", "if (quiet == 5'd30) begin has <= 1'b0;"),
          ("pkt_log", "log", "a record's second half misplaced", "{n, 1'b0} + 8'd9", "{n, 1'b0} + 8'd8"),
          ("core", "serial", "the answer given to the other master", "e_ack <= ~mine; u_ack <= mine;", "e_ack <= mine; u_ack <= ~mine;")]


def main():
    os.makedirs(G + "/build", exist_ok=True)
    os.chdir(G)
    e = echoes()
    m = [v & 0x3FFF for v in e]
    text = "\n".join("%014x" % (int(d) << 42 | int(c) << 28 | int(b) << 14 | int(a)) for a, b, c, d in zip(*m)) + "\n"
    if not os.path.exists("build/echo_in.hex") or open("build/echo_in.hex").read() != text:
        open("build/echo_in.hex", "w").write(text)
    names = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
    prog = build()
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for p, g in zip(names, pool.map(lambda p: job(prog, p), names)):
            bad += isinstance(g, str)
            print("%-7s %s" % (p, g if isinstance(g, str) else "%d good" % g))
        if "prove" in sys.argv and not bad:
            jobs = []
            for k, (f, part, what, a, b) in enumerate(FAULTS):
                s = open("rtl/%s.v" % f).read()
                if s.count(a) != 1:
                    raise SystemExit("the fault %r cannot be planted (%d places)" % (what, s.count(a)))
                p = "build/core_fault%d.v" % k
                open(p, "w").write(s.replace(a, b))
                jobs.append((f, what, pool.submit(lambda k, f, p, part: job(build("core_fault%d" % k, (f, G + "/" + p)), part), k, f, p, part)))
            for f, what, j in jobs:
                r = j.result()
                bad += not isinstance(r, str)
                print("%-6s %s: %s: %s" % ("found" if isinstance(r, str) else "MISSED", f, what, str(r)[:140]))
    print("the digitizer's core: %s" % ("all ok" if not bad else "FAIL"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
