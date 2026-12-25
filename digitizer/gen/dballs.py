#!/usr/bin/env python3
"""Which ball of its bank should each of the FPGA's signals have, so that the lines cross each other least?

    python3 digitizer/gen/dballs.py          the exchanges it would make, with the count of crossings before and after; writes nothing
    python3 digitizer/gen/dballs.py write    the same, put into fpga.py's USE and into wires.py's list of connections; then run circuit.py,
                                             tools/prove_digitizer.py and draw.py

Signals may change places inside a group: same bank, same rules (fpga.py), and never a clock ball. The lines are taken as straight from the ball to the
nearest pad of the net outside the chip; a crossing costs as much as 6 mm of line. Annealed, from a fixed seed. fpga.py's table stays the one
place to read.
"""
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dplace as PL                                                     # noqa: E402
import fpga                                                             # noqa: E402

GROUPS = {"converter A": ["ADA_" + b for b in fpga.BITS], "converter B": ["ADB_" + b for b in fpga.BITS],
          "converters' settings": ["ADC_SCLK", "ADC_SDIO", "ADC_CSA", "ADC_CSB"],
          "Ethernet": [s for s in fpga.USE if s.startswith("ETH_") and s != "ETH_RXC"],
          "bank 3": [s for s in fpga.USE if s.startswith(("UART_", "IMU_", "LED", "IO"))],
          "banks 0 and 1": ["SCK", "MOSI", "MISO", "PLL_LE", "ATT_LE", "RAMP_TRIG", "RAMP_FLAG", "LOCK", "PA_EN", "CAL_CHOP", "TX_SEL0", "TX_SEL1", "SDA", "SCL", "HEAD_EN", "HEAD_FLT", "DRV_EN", "CLK_SEL",
                            "TEST_CLK", "SYNC6", "SYNC3", "SYNC1", "MON_SDA", "MON_SCL", "GNSS_TX", "GNSS_RX", "GNSS_PPS", "GNSS_MARK", "AP_RX"]}


def cross(a, b, c, d):
    def s(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return s(a, b, c) * s(a, b, d) < 0 and s(c, d, a) * s(c, d, b) < 0


def ends():
    """signal -> the pad of its net nearest the FPGA, not on the FPGA."""
    c, F, at = PL.places()
    pads = {}
    for r, q in at.items():
        for num, bs in PL.pad_boxes(r, c, F, q).items():
            net = c.parts[r].net.get(num) or (c.parts[r].net.get(int(num)) if num.isdigit() else None)
            if r != "U10" and net:
                pads.setdefault(net, []).append(((bs[0][0] + bs[0][2]) / 2, (bs[0][1] + bs[0][3]) / 2))
    for n, name in c.parts["J2"].net.items():
        if name:
            pads.setdefault(name, []).append(PL.j2_pin(int(n)))
    x, y, _ = PL.FIXED["U10"]
    return {s: min(pads[s], key=lambda p: math.dist(p, (x, y))) for s in fpga.USE if s in pads}


def main():
    end = ends()
    use = {s: b for s, (b, _) in fpga.USE.items()}
    fixed = [s for s in use if s in end and not any(s in g for g in GROUPS.values())]
    random.seed(1)

    def cost(ss, u):
        L = [(PL.ball(u[s]), end[s]) for s in ss] + [(PL.ball(u[s]), end[s]) for s in fixed]
        n = sum(cross(*L[i], *L[j]) for i in range(len(L)) for j in range(i))
        return 6 * n + sum(math.dist(a, b) for a, b in L), n
    new = dict(use)
    for name, ss in GROUPS.items():
        ss = [s for s in ss if s in end]
        now, n0 = cost(ss, new)
        best, keep, T = (now, n0), dict(new), 20.0
        for k in range(12000):
            a, b = random.sample(ss, 2)
            new[a], new[b] = new[b], new[a]
            c, n = cost(ss, new)
            if c < now or random.random() < math.exp((now - c) / T):
                now = c
                if c < best[0]:
                    best, keep = (c, n), dict(new)
            else:
                new[a], new[b] = new[b], new[a]
            T = max(0.05, T * 0.9993)
        new = keep
        print("%-22s crossings %3d -> %3d" % (name, n0, best[1]))
        print("   " + " ".join("%s:%s" % (s, new[s]) for s in ss if new[s] != use[s]))
    return new


def write(new):
    """new: signal -> ball, into fpga.py and wires.py."""
    old = {s: b for s, (b, _) in fpga.USE.items()}
    moved = {old[s]: new[s] for s in old}
    assert sorted(moved) == sorted(moved.values())
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "fpga.py")
    t = open(path).read()
    for tag in "AB":
        t = re.sub(r'^_%s = "[^"]*"' % tag, '_%s = "%s"' % (tag, " ".join(new["AD%s_%s" % (tag, b)] for b in fpga.BITS)), t, flags=re.M)
    spare = sorted(fpga.SPARE)
    t = re.sub(r'(SPARE = dict\(zip\(\()[^)]*(\), ")[^"]*"', lambda m: m[1] + ", ".join('"%s"' % s for s in spare) + m[2] + " ".join(new[s] for s in spare) + '"', t)
    for s in old:
        t = re.sub(r'("%s": \(")[A-T]\d+(")' % re.escape(s), lambda m: m[1] + new[s] + m[2], t)
    open(path, "w").write(t)
    path = os.path.join(here, "wires.py")
    t = open(path).read()
    for tag in "AB":
        t = re.sub(r'^_U%s = "[^"]*"' % tag, '_U%s = "%s"' % (tag, " ".join(new["AD%s_%s" % (tag, b)] for b in fpga.BITS + ["DCO"])), t, flags=re.M)
    t = re.sub(r'("U10", ")([A-T]\d+)(")', lambda m: m[1] + moved.get(m[2], m[2]) + m[3], t)
    open(path, "w").write(t)


if __name__ == "__main__":
    n = main()
    if sys.argv[1:] == ["write"]:
        write(n)
