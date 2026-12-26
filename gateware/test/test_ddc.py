#!/usr/bin/env python3
"""gateware/rtl/ddc.v against gateware/dsp/ddc_design.py, number for number: $EM gateware/test/test_ddc.py [prove]    (numpy, scipy, iverilog; 20 s)

Six short sweeps one after the other, begun at moments that suit nothing: a tone, a square wave too loud for 16 bits, noise, one step at a time, a sweep cut short, and the other
sense of rotation. prove: plants faults in copies of ddc.v and wants each found."""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(G, "dsp"))
import ddc_design as D                                                          # noqa: E402


def sweeps():
    r = np.random.default_rng(1)
    n = np.arange(6000)
    tone = lambda a, f: (np.round(a * np.cos(2 * np.pi * f / 50e6 * n)), np.round(a * np.sin(2 * np.pi * f / 50e6 * n)))
    impulse = np.zeros(3001)
    impulse[[0, 1, 700, 1503]] = 8191, -8192, 5000, -5000
    return [(tone(8000, 1.1e6), True), (tuple(np.where(v >= 0, 8191, -8192)[:2011] for v in tone(8000, 1.6e6)), True), ((r.integers(-8192, 8192, 6007), r.integers(-8192, 8192, 6007)), True),
            ((impulse, np.roll(impulse, 5)), True), ((r.integers(-90, 90, 313), r.integers(-90, 90, 313)), True), (tone(8191, -2.5e6), False)]


def run(rtl, tag):
    s = sweeps()
    words, want = [], []
    ints = D.integers()
    for (i, q), down in s:
        i, q = i.astype(int), q.astype(int)
        words += ["%08X" % ((k == 0) << 29 | (not down) << 28 | (int(a) & 0x3FFF) << 14 | (int(b) & 0x3FFF)) for k, (a, b) in enumerate(zip(i, q))]
        want.append(D.ddc(i, q, ints, down))
    b = os.path.join(G, "build")
    os.makedirs(b, exist_ok=True)
    work = os.path.join(b, tag)
    os.makedirs(os.path.join(work, "build"), exist_ok=True)
    open(os.path.join(work, "build", "ddc_in.hex"), "w").write("\n".join(words) + "\n")
    subprocess.run(["iverilog", "-g2005", "-Wall", "-I", os.path.join(G, "rtl"), "-o", work + "/t.vvp", os.path.join(HERE, "tb_ddc.v"), rtl], check=True)
    subprocess.run(["nice", "-n", "15", "vvp", "-n", "t.vvp", "+n=%d" % len(words)], cwd=work, check=True, stdout=subprocess.DEVNULL)
    out, cur = [], None
    mids = []
    for line in open(os.path.join(work, "build", "ddc_out.txt")):
        k, *v = line.split()
        if "x" in line or "z" in line:
            return "an unknown value came out: %s" % line.strip()
        v = [int(x) for x in v]
        if k == "m":
            mids.append(v)
        else:
            if v[2]:
                cur = []
                out.append(cur)
            if cur is None:
                return "a result before the first sweep"
            cur.append(v)
    if len(out) != len(s):
        return "%d sweeps came out of %d" % (len(out), len(s))
    total = 0
    for n, (got, (wi, wq, mi, mq)) in enumerate(zip(out, want)):
        got = np.array(got)
        k = min(len(got), len(wi))
        # the pipeline is cut by the next sweep's start: its last result or two may be missing or belong to nobody
        if k < len(wi) - 2 or k < 10:
            return "sweep %d: %d results of %d" % (n, len(got), len(wi))
        k = min(k, len(wi) - 2)
        if not np.array_equal(got[:k, 0], wi[:k]) or not np.array_equal(got[:k, 1], wq[:k]):
            bad = np.nonzero((got[:k, 0] != wi[:k]) | (got[:k, 1] != wq[:k]))[0]
            return "sweep %d: %d of %d results differ, the first at %d: (%d, %d) for (%d, %d)" % (n, len(bad), k, bad[0], *got[bad[0], :2], wi[bad[0]], wq[bad[0]])
        total += k
    first = np.array(mids[:len(want[0][2]) - 4])
    if not np.array_equal(first[:, 0], want[0][2][:len(first)]) or not np.array_equal(first[:, 1], want[0][3][:len(first)]):
        return "the CIC's own output differs"
    clipped = sum(v[3] for o in out for v in o)
    if not clipped:
        return "nothing was cut to 16 bits, so that was not tried"
    return total


FAULTS = [("rounding left out", "31'sd2048) >>> 12;\n    wire signed [30:0] rnd_q", "31'sd0) >>> 12;\n    wire signed [30:0] rnd_q"), ("a tap's pair one place off", "a - 5'd29 +", "a - 5'd28 +"),
          ("the oscillator not begun anew", "n  <= start ? 5'd0 :", "n  <= 1'b0 ? 5'd0 :"), ("old samples taken for this sweep's", "wire       okb = {1'b0, ah}", "wire       okb = 1'b1 | {1'b0, ah}"),
          ("one sum too narrow", "reg signed [29:0] ai [1:5]", "reg signed [27:0] ai [1:5]"), ("the clip left out", "cut = (v > 42'sd32767) ? 16'h7FFF :", "cut = (v > 42'sd99999) ? 16'h7FFF :"),
          ("I and Q exchanged in one product", "p_qs <= q1 * si;", "p_qs <= i1 * si;")]


def main():
    src = os.path.join(G, "rtl", "ddc.v")
    got = run(src, "ddc")
    if isinstance(got, str):
        print("FAIL: " + got)
        return 1
    bad = 0
    if "prove" in sys.argv:
        t = open(src).read()
        for k, (what, a, b) in enumerate(FAULTS):
            if t.count(a) != 1:
                raise SystemExit("the fault %r cannot be planted" % what)
            p = os.path.join(G, "build", "ddc_fault%d.v" % k)
            open(p, "w").write(t.replace(a, b))
            r = run(p, "ddc_fault%d" % k)
            bad += not isinstance(r, str)
            print("%-6s %s: %s" % ("found" if isinstance(r, str) else "MISSED", what, r))
    print("%d results of 6 sweeps the same as the Python's: %s" % (got, "all ok" if not bad else "FAIL"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
