#!/usr/bin/env python3
"""The digitizer's core on a real board: ECP5-2ADC-2DAC rev A with gateware/build/bench_a.bit in it, Ethernet on this computer's network, CLK OUT cabled to CLK IN and each
DAC output to its ADC input.

    $EM firmware/test/try_stream.py --port /dev/ttyUSB1 --ip A.B.C.D [--seconds 10] [--long 600] [--save FOLDER]      the board (numpy, scipy, pyserial). --ip: the address it shall take
    $EM firmware/test/try_stream.py sim                                                                  the same steps on the simulated board first (Verilator)

It loads nothing. The address goes in over the serial line, everything else over the Ethernet. Each step prints what it measured; the last line says whether all of it is right."""
import argparse
import os
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gateware")
sys.path[:0] = [HERE, os.path.dirname(HERE), G + "/dsp"]
import ddc_design                                                               # noqa: E402
import echo_model                                                               # noqa: E402
from dronesar_head import ctrl                                                  # noqa: E402
from dronesar_rec import digitizer, stream                                                 # noqa: E402
from dronesar_rec.udpbus import BusError, UdpBus                                # noqa: E402

N = 3360


class Board:
    sim = False
    second = 1.0

    def __init__(self, a):
        import serial
        self.ip, self.s = a.ip, serial.Serial(a.port, 115200, timeout=1.0)

    def say(self, line):
        self.s.reset_input_buffer()
        self.s.write((line + "\n").encode())
        return self.s.readline().decode(errors="replace").strip()

    def wait(self, s):
        time.sleep(s)

    def bus(self, **k):
        return UdpBus(self.ip, **k)

    def record(self, rec, seconds):
        return rec.take(seconds=seconds)

    def close(self):
        self.s.close()


class Sim:
    """The same, a second a thousand times shorter."""
    sim = True
    second = 1e-3
    ip = "10.0.0.9"

    def __init__(self):
        import fastsim
        from wire import Wire
        os.chdir(G)
        m = ["wire_pipe", "rgmii_phy_model", "ecp5_sim_models", "digi_parts_model"]
        r = "core net eth_rx eth_cmd eth_tx eth_tmpl pkt_ring pkt_samples pkt_log ram2k bus_cdc uart_bus clk_watch head_ctrl head_spi ddc raw_cap imu serial_rec serial_tx pll_25 house i2c_reg".split()
        self.w = Wire(fastsim.build("tb_bench_a", [G + "/test/tb_bench_a.v"] + ["%s/test/models/%s.v" % (G, n) for n in m],
                                    ["%s/bench/%s.v" % (G, n) for n in ("bench_a", "echo_gen")] + ["%s/rtl/%s.v" % (G, n) for n in r], "tb_bench_a", G), log=G + "/build/tb_bench_a.log")
        self.w.wait(1.2e-3)
        self.ports = 40000

    def say(self, line):
        for c in (line + "\n").encode():
            self.w.x(6, c)
        out = b""
        for _ in range(3000):
            c = self.w.x(7)
            if c == 10:
                return out.decode().strip()
            if c:
                out += bytes([c])
            else:
                self.w.wait(5e-6)
        return ""

    def wait(self, s):
        self.w.wait(s * self.second)

    def bus(self, **k):
        from wire import Sock
        self.ports += 1
        return UdpBus(self.ip, sock=Sock(self.w, bytes.fromhex("02445341520A"), port=self.ports), timeout=400e-6)

    def record(self, rec, seconds):
        self.w.wait(seconds * self.second)
        return b"".join(f.data for f in self.w.take("udp", rec.s.port) if len(f.data) == stream.SIZE)

    def close(self):
        self.w.close()


class Count:
    """Where a long recording goes: only its packets' numbers are looked at. Each block overlaps the one before by a packet, so nothing is missed between them."""
    n = lost = dropped = 0
    last = b""

    def write(self, v):
        v = bytes(v)
        lost, dropped = stream.missing(stream.packets(self.last + v))
        self.lost, self.dropped, self.n, self.last = self.lost + lost, self.dropped + dropped, self.n + len(v) // stream.SIZE, v[-stream.SIZE:] or self.last


class House:
    """The housekeeping stands at 80 in the bench design's page 3."""

    def __init__(self, bus):
        self.b = bus

    def many(self, ops):
        return self.b.many([(o[0], o[1] + 0x80 * (o[1] >> 8 == 3), *o[2:]) for o in ops])

    def read(self, addr):
        return self.many([("r", addr)])[0]

    def write(self, addr, value):
        self.many([("w", addr, value)])


fails = []


def check(ok, what):
    print("  %-5s %s" % ("ok" if ok else "FAIL", what), flush=True)
    if not ok:
        fails.append(what)
    return ok


def db(x):
    return 10 * np.log10(max(x, 1e-30))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sim", nargs="?")
    ap.add_argument("--port")
    ap.add_argument("--ip")
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--save")
    ap.add_argument("--long", type=float, default=0)
    a = ap.parse_args()
    b = Sim() if a.sim else Board(a)
    try:
        run(b, a)
    finally:
        b.close()
    print("try_stream%s: %s" % (" (simulated)" if a.sim else "", "all ok" if not fails else "FAIL: %d" % len(fails)))
    return len(fails)


def run(b, a):
    sec = 3.0 if b.sim else 1.0                                                 # simulated seconds are milliseconds: three sweeps' worth
    print("the serial line")
    check(b.say("R 0200") == "44535331", "the board answers on its serial line; built %s" % b.say("R 0204"))
    ip = bytes(int(v) for v in b.ip.split("."))
    check(b.say("W 021C " + ip.hex().upper()) == "K", "it takes the address")
    b.wait(0.1)
    print("the network")
    bus = b.bus()
    if not b.sim:
        for _ in range(8):                                                      # the first packet waits for an ARP answer
            try:
                bus.read(0x0200)
                break
            except BusError:
                pass
    t0 = time.monotonic()
    n = 200 if not b.sim else 20
    ids = [bus.read(0x0200) for _ in range(n)]
    dt = (time.monotonic() - t0) / n
    check(all(v == 0x44535331 for v in ids), "%d reads over Ethernet%s, %d asked again" % (n, "" if b.sim else ", %.0f us each" % (dt * 1e6), bus.lost))
    link = bus.read(0x0234)
    check(link == 0b1101, "the PHY says: link %s, speed %d (2: gigabit)" % ("up" if link & 1 else "down", link >> 1 & 3))
    clk = bus.read(0x0238)
    check(clk & 1, "the 50 MHz through the cable is good; lost %d times since the start" % (clk >> 8))
    b.wait(2.1)
    hz = bus.read(0x020C)
    want = 50e6 * b.second
    check(abs(hz - want) <= 1, "the head's clock counted against the board's own: %d a second (they are the same oscillator here)" % hz)

    head = ctrl.Head(bus, sleep=b.wait if not b.sim else (lambda s: b.w.wait(20e-6)))
    head.stop()
    bus.write(ctrl.FAULT, 0x3F)
    rec = stream.Recorder(b.bus())
    if rec.room:
        print("        this computer holds %.1f MB of packets that nobody has read yet: %.0f ms" % (rec.room / 1e6, rec.room / (19091 * 2304) * 1e3))
    bus.write(0x0304, 1)                                                        # the pretended synthesizer
    bus.write(ctrl.PERIOD, 55000)

    print("the housekeeping's small buses, on this board's chips")
    d = digitizer.Digitizer(House(bus), sleep=b.wait if not b.sim else (lambda s: b.w.wait(max(s * 1e-3, 1e-6))))
    b.wait(1.2)
    phy = d.mdio_read(1, 2), d.mdio_read(1, 3)
    check(phy == (0x001C, 0xC916), "the Ethernet chip at address 1 says %04X %04X (RTL8211F: 001C C916); nobody at 2: %04X" % (*phy, d.mdio_read(2, 2)))
    d.mdio_write(1, 31, 0x0A43)                                                 # the page in which its state stands, which is also where it starts
    if not b.sim:
        v = d.mdio_read(1, 26)
        check(v >> 4 & 3 == 2 and v >> 2 & 1, "its own word on the link (page A43, register 26): %04X, gigabit and up" % v)
        t = d.temperature()
        check(10 <= t[0] <= 85, "the FPGA's thermometer: %d C now, %d at most, %d readings" % (*t, bus.read(0x038C) >> 16))
        check(d.i2c_read(0x60, 183) >> 8 & 0x3F == 0x12, "the clock chip at 60 on I2C, register 183: %02X" % (d.i2c_read(0x60, 183) >> 8))
    try:
        d.i2c_read(0x33, 0)
        check(False, "a chip answers at 33, where none is")
    except digitizer.DigitizerError:
        check(True, "nobody answers at 33")
    check(not d.state()["own_address"] and d.state()["ethernet"], "no address chip here, and it is noticed")

    print("the known pattern, at the pace of two receivers")
    r0 = bus.many([("r", 0x0228), ("r", 0x0230)])
    bus.write(0x0104, 9)
    rec.start()
    head.start(armed=False)
    raw = b.record(rec, a.seconds if not b.sim else 3.0)
    head.stop()
    bus.write(0x0104, 0)
    p = stream.packets(raw)
    v = np.frombuffer(p["iq"].tobytes(), "<u4").reshape(len(p), 160, 2)
    lost, dropped = stream.missing(p)
    good = (v[..., 1] == ~v[..., 0]).all() and (np.diff(v[..., 0].astype(np.int64), axis=1) == 1).all()
    check(good, "%d packets, %.1f MB, every byte as it was sent" % (len(p), len(raw) / 1e6))
    check(lost == 0 and dropped == 0, "%d lost on the way or in this computer, %d dropped by the board" % (lost, dropped))
    if len(p) > 100:
        dt = float(int(p["t"][-1]) - int(p["t"][0])) / 50e6
        print("        %.2f MB/s of packets, %.0f Mbit/s on the wire" % (len(raw) / dt / 1e6, len(p) * 1414 * 8 / dt / 1e6))

    if a.long:
        print("for %.0f s, with a second program asking 100 times a second" % a.long)
        bus.write(0x0104, 9)
        other, stop, took = b.bus(), threading.Event(), []

        def ask():
            while not stop.is_set():
                t = time.monotonic()
                assert other.read(0x0200) == 0x44535331
                took.append(time.monotonic() - t)
                time.sleep(0.01)
        th = threading.Thread(target=ask)
        th.start()
        t0, g0, u0 = time.monotonic(), 0, time.process_time()
        head.start(armed=False)
        sink = Count()
        rec.take(seconds=a.long, out=sink)
        u0 = time.process_time() - u0
        head.stop()
        stop.set()
        th.join()
        bus.write(0x0104, 0)
        rec.take(0.05)
        check(sink.lost == 0 and sink.dropped == 0, "%d packets, %.2f GB, %d lost, %d dropped by the board; this program was busy %.0f %% of a processor" %
              (sink.n, sink.n * 1344 / 1e9, sink.lost, sink.dropped, 100 * u0 / a.long))
        check(other.lost == 0, "%d questions meanwhile, %d asked again, %.0f us each, the slowest %.1f ms" % (len(took), other.lost, 1e6 * np.mean(took), 1e3 * max(took)))
    print("echoes")
    targets = [echo_model.Target(0.6e6, 1, 0.10, 0.0), echo_model.Target(1.7e6, 3, 0.35, 0.05), echo_model.Target(2.6e6, 6, 0.80, -0.2), echo_model.Target(-1.2e6, 3, 0.0, 0.0)]

    def load(ts):
        for k in range(4):
            w = ts[k].words() if k < len(ts) else (0, 0, 0, 15)
            bus.many([("w", 0x0310 + 16 * k + 4 * j, w[j]) for j in range(4)])
        bus.write(0x030C, 1)

    def sweeps(seconds, on=1, **start):
        b.record(rec, 0.02 if not b.sim else 0.0)                               # what the step before left on its way
        bus.write(0x0104, on)
        head.start(**(start or dict(armed=False)))
        r = b.record(rec, seconds)
        head.stop()
        b.wait(0.02 if not b.sim else 1.2)
        r += b.record(rec, 0.02 if not b.sim else 0.0)
        bus.write(0x0104, 0)
        return stream.packets(r)

    load(targets)
    s0 = bus.read(0x011C)                                                       # sweeps so far: the next one is the echoes' number 0
    p = sweeps(sec, att_db=10, antennas=("H", "V"))
    num, trig, x, fl = stream.sweeps(p)
    check(stream.missing(p) == (0, 0) and len(num) >= 2, "%d whole sweeps, nothing missing" % len(num))
    check((np.diff(trig.astype(np.int64)) == 55000).all(), "triggers exactly 1100 us apart, by the clock that samples")
    ints = ddc_design.integers()
    # the generator's first sample falls a few clocks after the receiver's: which, the search says, and it must be the same for every sweep
    bad, lags = 0, set()
    look = range(0, len(num), max(1, len(num) // 12))
    for k in look:
        best = min((np.abs(x[k, MEMORY:, 1] - shifted(targets, int(num[k]) - s0 - 1, ints, lag)[MEMORY:N]).max(), lag) for lag in LAGS)
        bad += best[0] != 0
        lags.add(best[1])
    check(not bad and len(lags) == 1, "receiver 2, straight from the generator: %d of %d sweeps bit for bit as computed (the generator %s clocks behind the receiver)" % (len(look) - bad, len(look), sorted(lags)))
    # receiver 1 went through the converters
    w1, w2 = x[0, 60:N - 60, 0], x[0, 60:N - 60, 1]
    win = np.blackman(len(w1))
    f = np.fft.fftfreq(len(w1), 1 / stream.RATE) + 50e6 / 30
    s1, s2 = (np.abs(np.fft.fft(w * win)) ** 2 / win.sum() ** 2 for w in (w1, w2))
    for t, hz_ in zip(targets, (0.6e6, 1.7e6, 2.6e6)):
        k = np.argmin(np.abs(f - hz_))
        a1, a2 = (s[k - 3:k + 4].sum() for s in (s1, s2))
        h = np.vdot(w2 * win * np.exp(-2j * np.pi * (hz_ - 50e6 / 30) * np.arange(len(w1)) / stream.RATE), np.ones(len(w1))), np.vdot(w1 * win * np.exp(-2j * np.pi * (hz_ - 50e6 / 30) * np.arange(len(w1)) / stream.RATE), np.ones(len(w1)))
        print("        %.1f MHz: receiver 1 is %+.2f dB and %+.1f degrees from receiver 2" % (hz_ / 1e6, db(a1 / a2), np.degrees(np.angle(h[0] / h[1]))))
        check(-4 < db(a1 / a2) < 2, "the echo at %.1f MHz comes through the converters" % (hz_ / 1e6))
    if a.save:
        os.makedirs(a.save, exist_ok=True)
        open(os.path.join(a.save, "echoes.dsr"), "wb").write(p.tobytes())
    # the phase from sweep to sweep, which is what makes an image
    if len(num) >= 3:
        for hz_, want in ((0.6e6, 0.0), (1.7e6, 0.05), (2.6e6, -0.2)):
            e = np.exp(-2j * np.pi * (hz_ - 50e6 / 30) * np.arange(len(w1)) / stream.RATE) * win
            c = x[:, 60:N - 60, 0] @ e
            ph = np.angle(c[1:] / c[:-1] * np.exp(-2j * np.pi * want)) / 2 / np.pi
            check(np.abs(ph.mean()) < 2e-3 and ph.std() < 0.02, "%.1f MHz: the phase moves %+.4f turns a sweep (%+.2f set), scatter %.4f" % (hz_ / 1e6, want + ph.mean(), want, ph.std()))
    sent = p[(p["type"] == 1) & (p["index"] == 5)]
    check((sent["flags"][2:] & 1).all() and set(sent["flags"][2:] >> 6 & 3) <= {1, 2}, "the controller 'transmits' on H and V in turn (into nothing: no head)")
    check(bus.read(ctrl.FAULT) == 0, "no fault in the controller")

    print("one tone below zero: what the mixer throws away")
    load([echo_model.Target(-1.2e6, 1)])
    p = sweeps(sec)
    _, _, y, _ = stream.sweeps(p)
    load([echo_model.Target(1.2e6, 1)])
    p = sweeps(sec)
    _, _, z, _ = stream.sweeps(p)
    e = np.exp(-2j * np.pi * (1.2e6 - 50e6 / 30) * np.arange(len(w1)) / stream.RATE) * win
    for m, name in ((0, "through the converters"), (1, "straight")):
        im = db(abs(y[-1, 60:N - 60, m] @ e) ** 2 / abs(z[-1, 60:N - 60, m] @ e) ** 2)
        check(im < (-25 if m == 0 else -70), "the mirror image of a tone at -1.2 MHz, %s: %.1f dB" % (name, im))
    # of a tone below zero, what stands above zero is half of (1 - g exp(j phi)): g the gain of Q over I, phi its phase. A time between the two paths makes a phase that grows with frequency
    if not b.sim:
        for hz_ in (0.4e6, 0.8e6, 1.6e6, 2.4e6, 3.0e6):
            c = []
            for s in (-1, 1):
                load([echo_model.Target(s * hz_, 1)])
                _, _, y, _ = stream.sweeps(sweeps(0.1))
                c.append(y[-1, 60:N - 60, 0] @ (np.exp(-2j * np.pi * (hz_ - 50e6 / 30) * np.arange(len(w1)) / stream.RATE) * win))
            v = (1 - c[0] / c[1]) / (1 + c[0] / c[1])
            print("        %.1f MHz: image %.1f dB; Q against I: %+.3f dB, %+.2f degrees, which is %+.2f ns" % (hz_ / 1e6, db(abs(c[0] / c[1]) ** 2), 2 * db(abs(v)),
                  np.degrees(np.angle(v)), np.angle(v) / 2 / np.pi / hz_ * 1e9))

    print("raw captures at 50 MS/s")
    load([echo_model.Target(1.0e6 * 50 / 48, 1)])
    for edge in (0, 1):
        bus.write(0x015C, edge)
        p = sweeps(sec, on=5)
        _, _, r, _ = stream.sweeps(p)
        if not check(len(r) > 0 and r.shape[1] == 1920, "%d captures of 1920 samples, data taken at the %s edge" % (len(r), "falling" if edge else "rising")):
            continue
        r = r[-1] / 4
        n = np.arange(1920)
        res = []
        for m in (0, 1):
            for part in (r[:, m].real, r[:, m].imag):
                f0 = 50e6 / 48
                M = np.stack([np.cos(2 * np.pi * f0 / 50e6 * n), np.sin(2 * np.pi * f0 / 50e6 * n), np.ones(1920)], 1)
                c, *_ = np.linalg.lstsq(M[200:], part[200:], rcond=None)
                res.append((np.hypot(c[0], c[1]), c[2], (part - M @ c)[200:].std()))
        print("        receiver 1: I %.0f steps of 14 bits, offset %+.1f, what is left %.1f; Q %.0f, %+.1f, %.1f" % (*res[0], *res[1]))
        if edge == 0:
            check(res[0][2] < 40 and res[1][2] < 40, "no wrong bits at the rising edge")
        if a.save:
            np.save(os.path.join(a.save, "raw_%d.npy" % edge), r)
    bus.write(0x015C, 0)

    print("the head's clock taken away, and given back")
    bus.write(0x0104, 1)
    head.start(armed=False)
    b.wait(0.05 if not b.sim else 1.5)
    c0 = bus.read(0x0238) >> 8
    bus.write(0x0308, 20 if not b.sim else 100)
    b.wait(0.01 if not b.sim else 0.06)
    try:
        bus.read(0x0100)
        check(False, "page 1 answered without a clock")
    except BusError:
        check(True, "without the clock its registers answer with an error")
    check(bus.read(0x0238) & 1 == 0 and bus.read(0x0200) == 0x44535331, "the board itself goes on")
    b.wait(0.1 if not b.sim else 0.6)
    st = bus.read(0x0238)
    check(st & 1 == 1 and (st >> 8) - c0 == 1, "the clock is believed again, and one loss was counted")
    check(bus.read(ctrl.STATUS) >> 5 & 1 == 0 and bus.read(0x0104) == 0, "nothing began again by itself")
    b.record(rec, 0.02)

    print("the log")
    bus.write(0x0304, 3)
    b.wait(1.5)
    n0 = bus.read(0x0128)
    text = b"The quick brown fox, 0123456789\r\n" * (1 if b.sim else 8)
    if b.sim:
        bus.many([("w", 0x0134, 100), ("w", 0x0138, 100)])
    else:
        bus.write(0x0138, 434)                                                  # the autopilot's line hears the same bytes: the same rate
    bus.write(0x0104, 2)
    b.wait(0.01)
    for k in range(0, len(text), 32):
        bus.many([("w", 0x013C, c) for c in text[k:k + 32]])
    q = b.record(rec, 5.0 if not b.sim else 12.0)
    bus.write(0x0104, 0)
    b.wait(0.02)
    q += b.record(rec, 0.02)
    p = stream.packets(q)
    r = stream.records(p)
    pps = [e[1] for e in r if e[0] == "pps"]
    check(len(pps) >= 4 and np.abs(np.diff(pps) - 50e6 * b.second).max() <= 1, "%d pulses, a second apart: %s clocks" % (len(pps), sorted(set(int(v) for v in np.diff(pps)))))
    for name in ("gnss", "autopilot"):
        got = b"".join(e[2] for e in r if e[0] == name)
        check(got == text, "%d bytes sent on the GNSS line came back as the %s's" % (len(got), name))
    check(stream.missing(p) == (0, 0), "no packet of the log missing")
    rec.stop()
    check(bus.read(0x0210) == 0, "the stream is off")
    r1 = bus.many([("r", 0x0228), ("r", 0x0230)])
    print("        frames received: %d good, %d bad; sent: %d; requests repeated: %d" % (r1[0] & 0xFFFF, r1[0] >> 16, r1[1], bus.read(0x022C) >> 16))
    check(r1[0] >> 16 == r0[0] >> 16, "no frame with a wrong check sum arrived")


LAGS = range(2, 6)
MEMORY = 32                                                                     # results that still depend on what came before the first sample: 30, computed
_memo = {}


def shifted(targets, sweep, ints, lag):
    """The receiver's output for an echo generator that is `lag` clocks behind the receiver's first sample. Before its first sample the generator still plays the end of the last
    sweep, so the caller leaves out the first MEMORY results: before the first sweep it is not known what played."""
    key = (sweep, lag)
    if key not in _memo:
        now = echo_model.echoes(targets, sweep, N * 15 + 300)
        before = echo_model.echoes(targets, sweep - 1, 55000)
        i, q = (np.concatenate([u[55000 - lag:], v])[:N * 15 + 300] for u, v in zip(before, now))
        w = ddc_design.ddc(i, q, ints, True)
        _memo[key] = w[0] + 1j * w[1]
        if len(_memo) > 200:
            _memo.clear()
            _memo[key] = w[0] + 1j * w[1]
    return _memo[key]


if __name__ == "__main__":
    sys.exit(main())
