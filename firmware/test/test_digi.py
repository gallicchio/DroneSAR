#!/usr/bin/env python3
"""The whole digitizer (gateware/rtl/digi_top.v) among models of the chips around its FPGA, driven over the simulated cable by the host's own software:

    $EM firmware/test/test_digi.py [part ...] [prove] [-v]          numpy, scipy, Verilator; two minutes on a busy computer

Parts: start (what is on after power-on, the board's address, the small buses, the rails), chain (head on, converters set, every sample of a sweep from the converters' pins to the
packets), early and late (the same after another start, with faster and slower
converters), order (refusals, the bench clock, a short), hot, label (the head's own memory and thermometer), flight (fly.py from switch-on to switch-off), eye (from which delay to which the converters' words are caught)."""
import concurrent.futures
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gateware")
sys.path[:0] = [HERE, os.path.dirname(HERE), G + "/dsp"]
import ddc_design                                                               # noqa: E402
import fastsim                                                                  # noqa: E402
import test_core                                                                # noqa: E402
from dronesar_head import ctrl                                                  # noqa: E402
from dronesar_rec import digitizer as D, fly, gnss, headboard, stream                              # noqa: E402
from dronesar_rec.udpbus import BusError, UdpBus                                # noqa: E402
from wire import Sock, Wire                                                     # noqa: E402

MAC = bytes.fromhex("0004A3123456")
RTL = test_core.RTL + ["digi_top", "house", "i2c_reg", "adc9251", "pll_25"]
MODELS = test_core.MODELS + ["digi_parts_model"]
need = test_core.need


def build(tag="digi", swap=None):
    src = ["%s/rtl/%s.v" % (G, n) for n in RTL]
    if swap:
        src = [swap[1] if s.endswith("/%s.v" % swap[0]) else s for s in src]
    return fastsim.build("tb_digi", [G + "/test/tb_digi.v"] + ["%s/test/models/%s.v" % (G, n) for n in MODELS], src, "tb_" + tag, G)


class Rig:
    def __init__(self, w, mac=MAC):
        self.w = w
        self.bus = UdpBus("10.0.0.2", sock=Sock(w, mac), timeout=400e-6)
        self.rec = Sock(w, mac, port=40010)
        w.wait(300e-6)                                                          # the address is read, the Ethernet chip awake
        self.d = D.Digitizer(self.bus, sleep=lambda s: w.wait(max(1e-6, min(s, 20e-3) * 1e-3)))


def part_start(r):
    w, d, b = r.w, r.d, r.bus
    need(w.x(3) & 0xF == 0 and w.x(4) & 0x1FF == 0, "something is on after power-on")
    need((b.read(0x0224), b.read(0x0220)) == (0x0004, 0xA3123456) and d.state()["own_address"], "the board's address: %04X %08X" % (b.read(0x0224), b.read(0x0220)))
    need(20000 <= w.x(7, 0) <= 20200, "the Ethernet chip's reset: %d ns, thousandths of the real one" % w.x(7, 0))
    need(b.read(0x0238) & 1 == 0, "a clock is believed that nobody has switched on")
    try:
        b.read(0x0100)
        need(False, "page 1 answers without a clock")
    except BusError:
        pass
    # the monitors: a conversion of each input asked for as the sheet wants it, and the answer in volts
    w.x(15, 16264)                                                              # 2.033 V at the pin
    v = d.rail("6V")
    need(abs(v - 6.107) < 0.002, "6 V read as %.3f" % v)
    need(w.x(14) & 0xFFFF == 0xC3E3, "the monitor was told %04X" % (w.x(14) & 0xFFFF))
    w.x(15, 1 << 31 | 0xFFF0)
    need(abs(d.rail("2.5V") + 0.002) < 1e-9 and w.x(14) >> 16 == 0xE3E3, "a small negative reading: %f, told %04X" % (d.rail("2.5V"), w.x(14) >> 16))
    need(np.allclose(d.battery(), (16.0, 1.0)), "battery %s" % (d.battery(),))
    for f in (d.check_rails, lambda: d.i2c_read(0x33, 0), lambda: d.drivers(True)):
        try:
            f()
            need(False, "a wrong rail or a missing chip was not noticed")
        except D.DigitizerError:
            pass
    need(w.x(3) & 0xF == 0, "the drivers came on over a wrong rail")
    try:
        d.i2c_read(0x48, 0, D.HEAD_BUS)
        need(False, "the head's bus was used without a head")
    except BusError:
        pass
    need(125_000 <= w.x(7, 4) <= 135_000, "the Ethernet chip's registers open %d ns after its reset, thousandths of the real ones" % w.x(7, 4))
    need(d.mdio_read(1, 2) == 0x001C and d.mdio_read(1, 3) == 0xC916, "the Ethernet chip is not who it is: %04X %04X" % (d.mdio_read(1, 2), d.mdio_read(1, 3)))
    d.mdio_write(1, 9, 0xA55A)
    need(d.mdio_read(1, 9) == 0xA55A == w.x(13, 9) and d.mdio_read(2, 9) == 0xFFFF, "MDIO written and read back")
    w.x(1, 1)                                                                   # the head switched on into a short
    refused(lambda: d.head(True), "a short behind the switch was not noticed")
    w.wait(150e-6)
    s = d.state()
    need(s["fault"] and not s["supply"] and w.x(4) == 0, "after switching on into a short: %s, lines %X" % (s, w.x(4)))
    w.x(1, 0)
    w.x(2, 30)
    w.wait(2.2e-3)
    need(d.temperature() == (40, 40), "temperature %s" % (d.temperature(),))
    return 16


def ready(r):
    r.d.head(True)
    r.d.converters()


def capture(r, t=2.4e-3):
    """Raw captures of the next sweeps."""
    r.bus.write(0x0104, 5)
    r.w.wait(t)
    r.bus.write(0x0104, 0)
    r.w.wait(1.2e-3)
    p = stream.packets(b"".join(f.data for f in r.w.take("udp", r.rec.port) if len(f.data) == stream.SIZE))
    return stream.sweeps(p)


def where(x, e):
    """How many clocks after the trigger number 0 of a raw capture was taken: the same for all four channels, and all 1920 right."""
    out = set()
    for m in (0, 1):
        for part, a in ((x[:, m].real, e[2 * m]), (x[:, m].imag, e[2 * m + 1])):
            v = part.astype(int) >> 2
            a = np.concatenate([a[55000 - 40:55000], a[:2000]])
            hit = [k - 40 for k in range(80) if np.array_equal(v, a[k:k + 1920])]
            need(len(hit) == 1, "receiver %d: a raw capture that is none of the converters' (first %s, the trigger's: %s)" % (m + 1, v[:4], a[40:44]))
            out.add(hit[0])
    need(len(out) == 1, "the four channels do not stand at the same moment: %s" % out)
    return out.pop()


def part_chain(r):
    w, d, b = r.w, r.d, r.bus
    e = test_core.echoes()
    ready(r)
    need(30_000 <= w.x(7, 3) <= 33_000, "the lines may rise %d ns after the switch, thousandths of the real ones" % w.x(7, 3))
    need(w.x(7, 1) > 9500, "a line to the head rose %d ns after its supply, thousandths of the real ones" % w.x(7, 1))
    need([w.x(8, k << 8 | v) for k in range(4) for v in (0x14, 0x17, 0x0D)] == [0xA1, 0x87, 0] * 4, "the converters are not set")
    s = [w.x(6, k) for k in range(3)]
    need(s == [80 << 16 | 2000, 500 << 16 | 1000, 500 << 16 | 1000], "the supplies' clocks: %s ns" % [(v >> 16, v & 0xFFFF) for v in s])
    need(d.i2c_read(0x48, 0, D.HEAD_BUS) == 0x1234, "the head's own monitor")
    h = programmed(r, True)
    UdpBus("10.0.0.2", sock=r.rec, timeout=400e-6).write(0x0210, 1)
    h.start(att_db=10, antennas=("H", "V"))
    w.wait(0.2e-3)
    _, _, x, _ = capture(r)
    k0 = where(x[-1], e)
    need(k0 == 0, "number 0 was taken %d clocks after the trigger" % k0)
    # a sweep, sample for sample
    b.write(0x0104, 1)
    w.wait(2.3e-3)
    b.write(ctrl.CTRL, 0)
    w.wait(1.2e-3)
    b.write(0x0104, 0)
    p = stream.packets(b"".join(f.data for f in w.take("udp", r.rec.port) if len(f.data) == stream.SIZE))
    n, t, y, _ = stream.sweeps(p)
    need(len(n) >= 2 and stream.missing(p) == (0, 0), "%d sweeps, %s missing" % (len(n), stream.missing(p)))
    ints = ddc_design.integers()
    for m in (0, 1):
        i, q = ddc_design.ddc(e[2 * m][:50700], e[2 * m + 1][:50700], ints, True)[:2]
        need(np.array_equal(y[-1, :, m], (i + 1j * q)[:3360]), "receiver %d: samples differ" % (m + 1))
    need(w.x(5) == 0 and w.x(4) >> 16 == 0, "%d rules broken at the head" % w.x(5))
    d.head(False)
    need(w.x(3) & 0xF == 0, "the head is still on")
    return y.size


def programmed(r, wires=False):
    """The synthesizer's registers written, the most of a minute here: once in each simulation."""
    h = ctrl.Head(r.bus, sleep=lambda s: r.w.wait(min(s, 20e-6)))
    r.w.wait(120e-6)
    if wires:
        h.check_wires()                                                         # it resets the synthesizer: before its registers are written
    h.program(verify=False)
    r.bus.write(ctrl.FAULT, 0x3F)
    h.set_limits(4)                                                            # a typical board's
    return h


def again(r, late):
    """Sample 0 is still the trigger's moment after another start, with converters faster or slower than the sheet's one number."""
    r.w.x(10, late)
    r.d.bench(True)
    r.d.converters()
    ready(r)
    h = programmed(r)
    UdpBus("10.0.0.2", sock=r.rec, timeout=400e-6).write(0x0210, 1)
    h.start(armed=False)
    r.w.wait(0.2e-3)
    _, _, x, _ = capture(r)
    k = where(x[-1], test_core.echoes())
    need(k == 0, "number 0 was taken %d clocks after the trigger" % k)
    need(r.w.x(5) == 0, "%d rules broken at the head" % r.w.x(5))
    return x.size


def part_early(r):
    return again(r, 18)


def part_late(r):
    return again(r, 45)


def refused(f, what):
    try:
        f()
    except (BusError, D.DigitizerError):
        return
    need(False, what)


def part_order(r):
    w, d, b = r.w, r.d, r.bus
    for v in (5, 7):
        refused(lambda: b.write(D.POWER, v), "the head and the bench clock together")
    need(b.read(D.POWER) == 0, "a refused order was half obeyed")
    # the bench clock: converters without a head
    d.bench(True)
    need(w.x(3) & 0xF == 4 and w.x(4) == 0, "the bench clock: %X" % w.x(3))
    d.converters()
    refused(lambda: b.write(D.POWER, D.HEAD), "the head's supply came on over the bench clock")
    d.head(True)                                                                # it takes the bench clock away first
    n = w.x(3) >> 16
    w.wait(50e-6)
    need(w.x(3) & 0xF == 9 and w.x(3) >> 16 == n, "the bench clock goes on beside the head's")
    refused(lambda: b.write(D.POWER, D.HEAD | D.BENCH), "the bench clock came on beside the head's")
    # in a sweep
    sweep(r)
    refused(lambda: b.write(D.POWER, 0), "the supply was taken away in a sweep")
    refused(lambda: d.adc_write(1, 0x0D, 1), "the converters' port was used in a sweep")
    need(w.x(3) & 1 and w.x(11) == 0, "the converters' port moved in a sweep")
    b.write(D.POWER, D.HEAD | D.DRIVERS)                                        # the drivers may
    need(w.x(3) & 0xF == 0xB, "the drivers")
    need(w.x(5) == 0, "%d rules broken so far" % w.x(5))
    # a short behind the switch
    w.x(1, 1)
    w.wait(150e-6)
    s = d.state()
    need(s["fault"] and not s["supply"] and not s["lines"] and w.x(3) & 9 == 0 and w.x(4) & 0x1FF == 0, "after a short: %s" % s)
    refused(lambda: d.head(True), "the supply came on again after a fault")
    w.x(1, 0)
    d.clear()
    d.head(True)
    need(d.state()["lines"], "the head does not come back after a fault was cleared")
    return 11


def sweep(r):
    """Sweeps with the amplifier on; back when it is."""
    programmed(r).start(att_db=10, antennas=("H",))
    for _ in range(200):
        if r.w.x(4) & 8:
            return
        r.w.wait(20e-6)
    need(False, "the amplifier does not come on")


def part_hot(r):
    """In a sweep the FPGA grows too hot: one reading is not believed, two are."""
    w, d = r.w, r.d
    d.head(True)
    sweep(r)
    w.x(2, 44)
    w.wait(3.2e-3)
    need(not d.state()["hot"] and d.temperature()[1] == 89, "89 C is not too hot: %s" % (d.temperature(),))
    w.x(2, 45)
    w.wait(3.3e-3)
    s = d.state()
    need(s["hot"] and not s["supply"] and w.x(3) & 9 == 0, "95 C: %s" % s)
    need(90_000 < w.x(7, 2) < 130_000, "from the amplifier to the supply: %d ns" % w.x(7, 2))
    need(w.x(5) == w.x(5, 1) == 1, "only the amplifier's order may suffer: %d rules broken" % w.x(5))
    refused(lambda: d.head(True), "a hot board switched the head on")
    w.x(2, 22)
    w.wait(2.2e-3)
    d.clear()
    d.head(True)
    need(d.state()["supply"] and d.temperature()[1] < 60, "after it has cooled")
    return 7


def part_label(r):
    """The head's own memory, thermometer and monitor, over its bus (headboard.py)."""
    w, d = r.w, r.d
    d.head(True)
    b = headboard.HeadBoard(d)
    need(b.label() is None and b.serial() == "0004A3654321", "an empty memory: %s, %s" % (b.label(), b.serial()))
    w.x(16, 0x4B10)
    warm = b.temperature()
    w.x(16, 0xFFF0)
    need((warm, b.temperature()) == (75.0625, -0.0625), "the thermometer: %s, %s" % (warm, b.temperature()))
    need(abs(b.volts("9V") - 5600 * 0.125e-3 * 149.9 / 49.9) < 1e-9 and abs(b.volts("detector") - 0.7) < 1e-9, "the monitor: %.4f" % b.volts("9V"))
    want = dict(band="C", number=7, mw100=9.5, mw250=5.25, load=9.25, only100=False)
    need(b.write_label(7, 9.5, 5.25) == want == b.label(), "the label came back as %s" % b.label())
    need((headboard.least(want), headboard.least(want, 8), headboard.setting(want, 100), headboard.setting(want, 250), headboard.least(None), headboard.least(None, 4)) == (5.25, 8, 9.5, 5.25, None, 4), "what follows from it")
    weak = dict(want, only100=True)
    need(headboard.least(weak) == 9.5, "a board that stays at 100 mW")
    for f in (lambda: headboard.least(want, 5), lambda: headboard.setting(weak, 250), lambda: headboard.setting(want, 500), lambda: headboard.setting(None, 100), lambda: b.write_label(7, 5.25, 9.5), lambda: b.write_label(7, 9.6, 5.25)):
        refused(f, "a wrong number was taken")
    d.i2c_write(0x50, 6, 0x0101, D.HEAD_BUS)                                    # two bytes of it damaged: a limit of a quarter decibel
    w.wait(100e-6)
    need(b.label() is None and b.serial() == "0004A3654321", "a damaged label is believed: %s" % b.label())
    return 12


def part_flight(r):
    """fly.py from switch-on to switch-off: H and V in turn, the motion sensor's records beside the sweeps, and everything dark at the end."""
    w = r.w
    gnss.MAY_BE = (gnss.BAUD,)                                                  # the other rates are test_gnss.py's: here each takes minutes
    f = fly.Flight(r.bus, sleep=lambda s: w.wait(max(1e-6, min(s, 20e-3) * 1e-3)))
    ask = f.d.rail

    def rail(name):                                                             # the model's monitors have one voltage for all inputs: before each reading, the right one
        w.x(15, (D.RAILS[name][0] == 0x49) << 31 | round((D.RAILS[name][3] or 1.0) / D.RAILS[name][2] / 4.096 * 32768))
        return ask(name)
    f.d.rail = rail
    f.d.head(True)
    f.board.write_label(3, 9.5, 5.25)                                           # as the bring-up left it; the flight is told nothing
    f.wake(verify=False)
    need(f.h.limits() == (5.25, 9.25), "the head's own limits: %s" % (f.h.limits(),))
    need(w.x(4) >> 16 == 0 and f.h.status()["transmitted"] == 0, "something was transmitted while it woke")
    f.h.sleep, was = (lambda s: w.wait(1e-6 if s == 0.001 else max(1e-6, s))), f.h.sleep     # a millisecond is the driver asking whether a word has gone: 280 words
    f.h.tune = lambda hz: f.h.stop()                                            # the synthesizer stands still between sweeps too; 140 words twice over the simulated network are three minutes
    fly.morse.elements = lambda text, all=fly.morse.elements: all(text)[:3]     # its first letter: test_morse.py reads the rest
    f.sign("N0CALL", "H", 31.5, unit_s=0.05e-3)                                 # a thousandth of the real length, one step of the attenuator: the walk is tb_key.v's
    need(w.x(4) >> 16 == 0 and not f.h.status()["faults"] and f.call, "after the call sign: %s" % f.h.status())
    UdpBus("10.0.0.2", sock=r.rec, timeout=400e-6).write(0x0210, 1)
    f.listen()
    w.wait(2.6e-3)
    f.sweep(10, ("H", "V"))
    w.wait(2.4e-3)
    f.kick()
    w.wait(2.4e-3)
    s = f.h.status()
    need(s["transmitted"] >= 3 and not s["faults"] and s["att_db"] == 10, "in the middle of it: %s" % s)
    w.x(16, 0x5400)
    need(f.warm() == 84.0 and not f.hot and f.h.status()["running"], "84 C is not too warm")
    need(re.match(r"battery \d+\.\d V, -?\d+\.\d\d A; +\d+ sweeps, .*; head 84 C, FPGA ", f.how()), "the ten-second line: %s" % f.how())
    w.x(16, 0x5500)
    need(f.warm() == 85.0 and f.hot and not f.h.status()["running"], "85 C beside the amplifier, and the sweeps go on")
    wrong = f.rest()
    need(not wrong, "at the end: %s" % wrong)
    need(w.x(3) & 0xF == 0 and w.x(4) & 0x1FF == 0, "something is still on")
    w.wait(1.2e-3)
    p = stream.packets(b"".join(g.data for g in w.take("udp", r.rec.port) if len(g.data) == stream.SIZE))
    n, t, _, flags = stream.sweeps(p)
    sent = stream.sent(flags)
    to = (flags[sent, 0] >> 6 & 3).tolist()
    need(len(to) >= 3 and sent[1:].all() and all({a, b} == {1, 2} for a, b in zip(to, to[1:])), "%d sweeps, sent %s, into %s" % (len(n), sent.tolist(), to))
    rec = stream.records(p)
    k = [x[1] for x in rec if x[0] == "imu_acc"]
    need(len(k) >= 4 and min(k) < t[0] < max(k) and stream.missing(p) == (0, 0), "%d readings of the motion sensor, the first %d clocks before the first sweep" % (len(k), t[0] - min(k) if k else 0))
    need(w.x(5) == 0, "%d rules broken at the head" % w.x(5))
    return len(n) + len(k)


def part_eye(r):
    """The model's converters answer after 3 ns; the real ones may be earlier or later. For the setting that is meant, and for others: which times are caught right?"""
    w, d = r.w, r.d
    d.bench(True)
    d.converters()
    d.pattern(2, 3)
    seen = {}
    for delay in (0, 3, 7):
        d.adc_write(3, 0x17, 0x80 | delay)
        d.adc_write(3, 0xFF, 1)
        d._wait(D.ADC, "the port")
        for late in range(5, 125, 10):
            w.x(10, late)
            w.wait(0.5e-6)
            for fall in (0, 1):
                r.bus.write(0x015C, fall | fall << 8)
                w.wait(0.2e-6)
                if d.wrong_lines(2) == [0, 0]:
                    seen.setdefault((fall, delay), []).append(late / 10)
    for (fall, delay), v in sorted(seen.items()):
        print("        taken at the %s edge, clock delay %d: right for converters of %.1f to %.1f ns" % ("falling" if fall else "rising", delay, v[0], v[-1])) if "-v" in sys.argv else None
    g = seen.get((0, 7), [])
    need(g and g[0] <= 0.5 and g[-1] >= 9.5 and len(g) >= 10, "as it is meant to be used it is right only for %s" % g)
    w.x(10, 30)
    r.bus.write(0x015C, 0)
    e = d.eye()
    need(len(e) == 18 and not any(any(v) for v in e.values()), "the eye of a converter as its sheet has it: %s" % e)
    w.x(12, 20)                                                                 # a poor one: blurred for 2 ns after its clock, so that only a clock that is late enough finds its data
    e = d.eye()
    good = [k for k in (None, *range(8)) if e[0, k] == (0, 0)]
    need(good == [1, 2, 3, 4, 5, 6, 7], "a blurred converter is right at the settings %s" % good)
    return 72


PARTS = {k[5:]: v for k, v in list(globals().items()) if k.startswith("part_")}
FAULTS = [
    ("start", "house", "the last two bytes of the address left out", "8'hFA + {4'd0, ms_n, 1'b0}", "8'hFA + {5'd0, ms_n}"),
    ("start", "i2c_reg", "the second byte read is answered", "~(rd && k == 3'd2)", "1'b0"),
    ("start", "house", "the Ethernet chip's registers opened too early", "up >= 8'd150", "up >= 8'd62"),
    ("start", "house", "MDIO not let go for the answer", "if (m_rd && m_n >= 7'd45) mdio_low <= 1'b0;", ""),
    ("chain", "adc9251", "the channels exchanged", "swap ? {v[14:0], v[29:15]} : v", "swap ? v : {v[14:0], v[29:15]}"),
    ("chain", "adc9251", "taken at the other edge", "wire [29:0] v = fall ? n : p;", "wire [29:0] v = fall ? p : n;"),
    ("chain", "house", "the lines open too early", "wait_ms == 6'd31", "wait_ms == 6'd3"),
    ("chain", "digi_top", "SYNC6 a square", "(sy >= 7'd12) & (sy < 7'd16)", "(sy < 7'd50)"),
    ("order", "house", "the head and the bench clock together", "(wdata[0] && wdata[2]) || ", ""),
    ("order", "house", "the converters' port open in a sweep", "a_busy || sw[1] || wdata[23:22]", "a_busy || wdata[23:22]"),
    ("order", "house", "a fault that nobody keeps", "if (&f_n) tripped <= 1'b1;", ""),
    ("hot", "house", "one hot reading believed at 89 C", "HOT = 8'd45", "HOT = 8'd44"),
    ("hot", "house", "the supply off with the lines", "off == 12'd2500", "off == 12'd2"),
    ("flight", "imu", "an INT1 that was up before the log is never read", "(!i1[2] || &up)", "!i1[2]"),
    ("order", "house", "the head on while the bench clock runs", " || (wdata[0] && clk_sel)", ""),
]


def job(prog, part, echo_ok=True):
    t0 = time.time()
    w = Wire(prog, log="%s.%s.log" % (prog, part))
    try:
        n = PARTS[part](Rig(w))
        print("        %s took %.0f s" % (part, time.time() - t0)) if "-v" in sys.argv else None
        return n, None
    except (AssertionError, BusError, D.DigitizerError) as e:
        return 0, "%s: %s" % (type(e).__name__, e)
    except RuntimeError as e:
        w = None
        return 0, "the simulation broke off: %s" % e
    finally:
        if w:
            w.close()


def planted(k):
    part, f, name, a, b = FAULTS[k]
    t = open("%s/rtl/%s.v" % (G, f)).read()
    if t.count(a) != 1:
        return name, "the text to spoil is not there once: %s" % a, False
    d = "%s/build/planted_digi_%d" % (G, k)
    os.makedirs(d, exist_ok=True)
    open("%s/%s.v" % (d, f), "w").write(t.replace(a, b))
    n, err = job(build("digi_f%d" % k, (f, "%s/%s.v" % (d, f))), part)
    return "%s: %s" % (f, name), err, err is not None


def main():
    os.chdir(G)
    e = test_core.echoes()
    if not os.path.exists("build/echo_in.hex"):
        with open("build/echo_in.hex", "w") as f:
            f.write("\n".join("%014x" % sum((int(v) & 0x3FFF) << 14 * k for k, v in enumerate(s)) for s in zip(*e)) + "\n")
    names = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
    quarter = int(re.search(r"QUARTER = (\d+)", open("rtl/house.v").read()).group(1))
    bad = 2 * quarter * 40 < 4700                                               # the I2C standard's 4.7 us low at 100 kHz; the simulation runs its bus faster
    prog = build()
    with concurrent.futures.ThreadPoolExecutor(7) as x:
        for name, (n, err) in zip(names, x.map(lambda p: job(prog, p), names)):
            print("%-7s %s" % (name, err or "%d good" % n), flush=True)
            bad |= err is not None
        if "prove" in sys.argv and not bad:
            for name, err, ok in x.map(planted, range(len(FAULTS))):
                print("%s %s: %s" % ("found " if ok else "MISSED", name, err), flush=True)
                bad |= not ok
    print("the digitizer: %s" % ("FAIL" if bad else "all ok"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
