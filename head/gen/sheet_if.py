#!/usr/bin/env python3
"""One receiver's two baseband amplifiers, I and Q."""
import sch
from sch import *      # noqa: F401,F403
from sch_blocks import bench_jack

G = 2.54
PAPER = "A3"
TITLE = "receiver %d: baseband amplifiers"
SAYS = "I and Q of receiver %d: high-pass at 90 kHz twice, 29 dB of gain, low-pass at 5.6 MHz, 50 ohm out."


def amp(ref, name, y):
    n = ref[1:]
    a = "A" + n
    u = chip(ref, 180.34, y, pin="IN+")
    for leg, k, pin, fb, inp, out, s in (("HI", 1, "IN+", "FB-", "P", "N", -1), ("LO", 2, "IN-", "FB+", "N", "P", 1)):
        q, f = xy(u, pin), xy(u, fb)
        x = 50.8
        port(x, q[1], "%s_%s" % (name, leg), face="left", shape="input")
        e = ser("C%s0%d" % (n, k), x, q[1], lead=5 * G, text="inline")
        tag(e[0] + 0.5 * G, q[1], "%s_C%d" % (a, k), size=0.8)
        e = ser("R%s0%d" % (n, k), *e, lead=6 * G, text="inline")
        W(e, q)
        tag(e[0] + 0.5 * G, q[1], "%s_I%s" % (a, inp), size=0.8)
        xr, xc = q[0] - 4 * G, q[0] - 10 * G
        W(f, (xr, f[1]))
        W((xr, f[1]), (xc, f[1]))
        tag(f[0] - 2.5 * G, f[1], "%s_F%s" % (a, out), size=0.8, up=s < 0)
        for part, xp in (("R%s1%d" % (n, k), xr), ("C%s1%d" % (n, k), xc)):
            ym = (q[1] + f[1]) / 2
            t, b = V(part, xp, ym)
            hi, lo = (f[1], q[1]) if s < 0 else (q[1], f[1])
            W((xp, hi), t)
            W(b, (xp, lo))
            sch.tee(xp, q[1])
    p, m = xy(u, "IN+"), xy(u, "IN-")
    xd = p[0] - 2 * G
    t, b = V("C%s24" % n, xd, (p[1] + m[1]) / 2, text="left")
    for end, y1 in ((t, min(p[1], m[1])), (b, max(p[1], m[1]))):
        W((xd, y1), end)
        sch.tee(xd, y1)
    decouple(u, ["12", "5", "6", "7", "8"], ["C%s22" % n, "C%s23" % n], side=+1, rise=4 * G)
    grounds(u, ["13", "14", "15", "16", "17"])
    q = xy(u, "Vocm")
    tag(q[0] + 0.5 * G, q[1], a + "_CM", size=0.8)
    W(q, (q[0] + 5 * G, q[1]))
    down("C%s21" % n, q[0] + 5 * G, q[1])
    for k, leg, pin in ((1, "P", "OUT+"), (2, "N", "OUT-")):
        q = xy(u, pin)
        tag(q[0] + 0.5 * G, q[1], "%s_O%s" % (a, leg), size=0.8)
        e = ser("R%s3%d" % (n, k), *q, lead=5 * G, text="inline")
        tag(e[0] + 0.5 * G, q[1], "%s_H%s" % (a, leg), size=0.8)
        e = ser("C%s3%d" % (n, k), *e, lead=6 * G, text="inline")
        d = (e[0] + 3 * G, q[1])
        W(e, d)
        down("R%s4%d" % (n, k), *d)
        z = (d[0] + 13 * G, q[1])
        W(d, z)
        port(z[0], z[1], name + leg, shape="output")
        if leg == "P":
            j = (d[0] + 8 * G, q[1])
            jr = {"I1": "J7", "Q1": "J8", "I2": "J9", "Q2": "J10"}[name]
            W(j, (j[0], j[1] - 7 * G), (j[0] + 4 * G, j[1] - 7 * G))
            bench_jack(jr, j[0] + 4 * G, j[1] - 7 * G, name, "one leg: half the pair")
    finish(u)
    return u


def draw(c, k):
    title(20.32, 20.32, "Receiver %d, baseband: near ground is loud and far ground is faint, and the high-pass filters even them out" % k)
    n = 10 * (k + 1)
    u = amp("U%d" % (n + 3), "I%d" % k, 81.28)
    amp("U%d" % (n + 4), "Q%d" % k, 187.96)
    note(20.32, 125.0, "THS4541, differential amplifier.\n"
         "- 10 nF and the 150 ohm with the mixer's own 25: a high-pass at 90 kHz, 50 m of range. 3.3 nF into 536 ohm: another. An echo's strength falls with range, "
         "and these two make the converter see it nearly level.\n"
         "- 5.1 k over 175 ohm: 29 dB. 5.6 pF over the 5.1 k: a low-pass at 5.6 MHz, 3 km.\n"
         "- 10 pF between the inputs, right at the pins: without it the 5.6 pF would make this an oscillator near 800 MHz (sim/if_stability.py).\n"
         "- The capacitors that carry the signal are C0G. X7R turns a drone's vibration into voltage.", cols=50)
    note(300.0, 135.0, "Out: 0 V in the middle, 1 V each way between the legs at full scale. The 536 ohm to ground set the level, so the far end must not load it: at the "
         "bench set the instrument to high impedance.", cols=50)
