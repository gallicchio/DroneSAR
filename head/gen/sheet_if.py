#!/usr/bin/env python3
"""One receiver's two baseband amplifiers, I and Q."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import bench_jack

G = 2.54
PAPER = "A3"
TITLE = "receiver %d: baseband amplifiers"
SAYS = "I and Q of receiver %d, each: a high-pass at 91 kHz, 29 dB of gain with a low-pass at 5.6 MHz, a high-pass at 82 kHz, 50 ohm out."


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
        e = ser("R%s3%d" % (n, k), *q, lead=11 * G, text="inline")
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
    title(20.32, 20.32, "Receiver %d, baseband: take the transmitter's own leakage away, then make the echoes %.0f times larger" % (k, 10 ** (N.L.IF_GAIN_DB / 20)))
    sch.SIZE = 1.5
    y1, y2 = 88.9, 195.58
    section(15.24, 43.18, 111.76, 241.3, "HIGH-PASS", "weakens what is under 91 kHz")
    section(114.3, 43.18, 237.49, 241.3, "GAIN, AND A LOW-PASS")
    section(240.03, 43.18, 403.86, 241.3, "THE SECOND HIGH-PASS, AND OUT")
    n = 10 * (k + 1)
    u = amp("U%d" % (n + 3), "I%d" % k, y1)
    v = amp("U%d" % (n + 4), "Q%d" % k, y2)
    for name, ym in (("I", y1), ("Q", y2)):
        text(20.32, ym + 7.62, name, size=6.0, bold=True)
    sig(17.78, 60.96, "FROM THE MIXER\nEchoes from 190 kHz up. The transmitter's leakage at 1.3 kHz, 20 to 30 dB over the loudest of them", cols=44)
    why(17.78, 111.76, "WHY A HIGH-PASS BEFORE THE GAIN\n"
        "The loudest thing in this receiver is its own transmitter, heard across the gap between the antennas. It is also the nearest, so it hums lowest. Made %.0f times larger it would fill the "
        "amplifier; so it goes first. 10 nF, 150 ohm and the mixer's own 25 weaken all that lies under 91 kHz, which is ground nearer than %.0f m: there is none." % (10 ** (N.L.IF_GAIN_DB / 20), 91e3 / N.PER_M), cols=54)
    note(17.78, 210.82, "C0G here and at the output, never X7R: such a capacitor is a microphone, and it hangs under six propellers.", cols=54)
    xm = xy(u, "Vocm")[0]
    why(116.84, 134.62, "WHY TWO WIRES FOR EACH SIGNAL\n"
        "What a supply or a neighbour does to both alike drops out of the difference: here, across the connector, and up to the converter's own two pins.", cols=62)
    note(116.84, 53.34, "U%d, U%d, THS4541.\n5.1 k over 175 ohm: 29 dB.\n5.6 pF over 5.1 k: a low-pass at 5.6 MHz, 3 km. The digitizer adds three poles more." % (n + 3, n + 4), cols=36)
    warn(116.84, 218.44, "10 pF BETWEEN THE INPUTS,\nAT THE PINS\nWithout them the 5.6 pF make this an oscillator near 765 MHz (sim/if_stability.py).", cols=36)
    note(116.84, 153.67, "Vocm is left open, which puts both outputs at half the supply; C%d21 and C%d21 keep that half quiet." % (n + 3, n + 4), cols=48)
    why(245.11, 124.46, "WHY A SECOND ONE BEHIND THE GAIN\n"
        "The first takes %.0f dB off a hum of 1.3 kHz, both take %.0f, and an echo from 300 m loses %.1f. This one also takes out what the amplifier adds of its own that stands still: the pair rests at 0 V." % (
            N.first_high_pass(1.3e3), N.high_pass(1.3e3), N.high_pass(300 * N.PER_M)), cols=62)
    sig(330.2, 71.12, "TO THE CONNECTOR\n4 V each way between the two wires fill the digitizer's converter. The receiver's own noise over the 5.6 MHz: about 1.2 mV", cols=44)
    warn(330.2, 177.8, "THE FAR END MUST NOT LOAD IT\n50 ohm on a leg would move this corner to 500 kHz and halve the rest. On the bench: the instrument at high impedance.", cols=42)
    note(330.2, 95.25, "The jacks carry one wire of the pair, so half its voltage.", cols=42)
    why(17.78, 246.38, "WHY %.0f dB FROM ANTENNA TO CONNECTOR, AND NOT MORE\n"
        "The receiver's own noise has to arrive larger than what the next stage adds, or the first amplifier was good for nothing; the loudest ground must still fit. With this gain the digitizer "
        "adds 0.2 dB to the noise, and with 100 mW sent a large building 150 m away stays 26 dB under the converter's full scale: room for what strangers send (docs/SYSTEM.md)." % N.TO_PAIR, cols=80, size=1.8)
