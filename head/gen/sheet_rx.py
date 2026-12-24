#!/usr/bin/env python3
"""One receiver, from its antenna to the mixer's four outputs."""
import sch
from sch import *      # noqa: F401,F403
from sch_blocks import lna

G = 2.54
PAPER = "A3"
TITLE = "receiver %d: filter, amplifier, I/Q mixer"
SAYS = "Antenna R%d: a filter, a low-noise amplifier and an I/Q mixer whose oscillator is the transmitted sweep."


def draw(c, k):
    n = 10 * (k + 1)
    m = "U%d" % (n + 2)
    title(20.32, 20.32, "Receiver %d: what comes back, multiplied by what is being sent" % k)
    y = 116.84
    ant = "ANT_R%d" % k
    x = 43.18
    p = sch.jack("J%d" % (k + 2), x, y, face="right")
    word(x - 5 * G, y - 5 * G, "RX %d" % k, size=3.0, bold=True)
    d = (x + 4 * G, y)
    W(p, d)
    down("D%d" % n, *d, text="right")
    f = chip("FL%d" % n, d[0] + 9 * G, y, pin="IN")
    W(d, xy(f, "IN"))
    tag(d[0] + G, y, ant, size=1.0, shape="bidirectional")
    q = xy(f, "OUT")
    u, b = lna("U%d" % (n + 1), q[0] + 3 * G, y)
    W(q, (q[0] + 3 * G, y))
    finish(f)
    tag(q[0] + G, y, "RX%d_F" % k, size=0.8)
    tag(b[0] - 3 * G, y, "RX%d_A" % k, size=0.8)
    t = chip("T%d" % n, b[0], y, pin="UNBAL")
    mx = None

    def pair(tr, caps, pre, pins):
        """From a balun's two ends through its two capacitors to the mixer."""
        nonlocal mx
        for leg, cap, bal in (("P", caps[0], "BAL1"), ("N", caps[1], "BAL2")):
            q = xy(tr, bal)
            e = ser(cap, *q, lead=5 * G, text="inline")
            tag(q[0] + 0.5 * G, q[1], "%s%d_B%s" % (pre, k, leg), size=0.8)
            if mx is None:
                mx = chip(m, e[0] + 5 * G, e[1], pin=pins[0])
            to = xy(mx, pins[0] if leg == "P" else pins[1])
            if abs(to[1] - e[1]) < 0.01:
                W(e, to)
            else:                                       # the oscillator's legs change places: joined by name
                W(e, (e[0] + 0.5 * G, e[1]))
                W((to[0] - 2 * G, to[1]), to)
                tag(to[0] - 2 * G, to[1], "%s%d_%s" % (pre, k, leg), size=0.8)
            tag(e[0] + 0.5 * G, e[1], "%s%d_%s" % (pre, k, leg), size=0.8)
    pair(t, ("C%d01" % (n + 2), "C%d02" % (n + 2)), "RX", ("RFIP", "RFIN"))
    finish(t)
    lo = xy(mx, "LOIP")
    t2 = chip("T%d" % (n + 1), xy(t, "BAL1")[0], lo[1], pin="BAL1")
    q = xy(t2, "UNBAL")
    W(q, (q[0] - 3 * G, q[1]))
    port(q[0] - 3 * G, q[1], "LO_%d" % k, face="left", shape="input")
    pair(t2, ("C%d03" % (n + 2), "C%d04" % (n + 2)), "LO", ("LOIN", "LOIP"))
    finish(t2)
    s = n + 2
    decouple(mx, ["VCC1", "VCC2", "VCC3"], ["C%d%d%d" % (s, a, j) for j in (1, 2, 3) for a in (1, 2)], side=+1, rise=3 * G, pitch=5 * G, first=4 * G)
    grounds(mx, ["7", "2", "5", "14", "17", "1", "18", "20", "23", "8", "11", "25"])
    finish(mx, shapes={x_: "output" for x_ in ("IHI", "ILO", "QHI", "QLO")})
    about(f, "Band-pass, 5150 to 5925 MHz, 0.6 dB. The control link and the Wi-Fi of a whole campus stop here.", cols=32, dx=-6 * G, dy=5 * G)
    about(u, "QPL9503, low-noise amplifier: 0.9 dB noise figure, 21.6 dB of gain (data sheet, 5.5 GHz).\n"
             "- One and not two: a second would add nothing to the 2.9 dB of the whole receiver that matters, and would bring the transmitter's own leakage "
             "22 dB nearer the mixer's limit (sim/level_plan.py).", cols=56, dy=4 * G)
    about(mx, "ADL5380, I/Q demodulator, 0.4 to 6 GHz. Its oscillator is the sweep being sent, so an echo comes out as a tone whose frequency is its distance: "
              "1.8 kHz a metre.\n- ENBL low is on. ADJ open is right for 5 to 6 GHz.\n- I and Q: which side of the oscillator a tone is on, so the noise of the other "
              "side stays out.", cols=62, dx=-8 * G, dy=2 * G)
