#!/usr/bin/env python3
"""One receiver, from its antenna to the mixer's four outputs."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import lna

G = 2.54
PAPER = "A3"
TITLE = "receiver %d: filter, amplifier, I/Q mixer"
SAYS = "Antenna R%d: a filter, one low-noise amplifier, and an I/Q mixer whose oscillator is the transmitted sweep. An echo comes out as a tone, its pitch the distance."


def draw(c, k):
    n = 10 * (k + 1)
    m = "U%d" % (n + 2)
    sch.SIZE = 1.5
    title(20.32, 20.32, "Receiver %d: what comes back, multiplied by what is being sent" % k)
    y = 109.22
    ant = "ANT_R%d" % k
    x = 35.56
    section(15.24, 43.18, 109.22, 208.28, "ANTENNA AND FILTER")
    section(111.76, 43.18, 207.01, 208.28, "LOW-NOISE AMPLIFIER", "x 145 in power")
    section(209.55, 43.18, 403.86, 208.28, "MIXER", "echo  x  the sweep being sent  ->  a tone for each distance")
    p = sch.jack("J%d" % (k + 2), x, y, face="right")
    word(x - 5 * G, y - 5 * G, "RX %d" % k, size=3.0, bold=True)
    d = (x + 4 * G, y)
    W(p, d)
    down("D%d" % n, *d, text="right")
    f = chip("FL%d" % n, d[0] + 10 * G, y, pin="IN")
    W(d, xy(f, "IN"))
    tag(d[0] + G, y, ant, size=1.0, shape="bidirectional")
    q = xy(f, "OUT")
    u, b = lna("U%d" % (n + 1), q[0] + 5 * G, y, out=12 * G)
    W(q, (q[0] + 5 * G, y))
    finish(f)
    tag(q[0] + G, y, "RX%d_F" % k, size=0.8)
    tag(b[0] - 10 * G, y, "RX%d_A" % k, size=0.8)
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
    W(q, (q[0] - 2 * G, q[1]))
    port(q[0] - 2 * G, q[1], "LO_%d" % k, face="left", shape="input")
    pair(t2, ("C%d03" % (n + 2), "C%d04" % (n + 2)), "LO", ("LOIN", "LOIP"))
    finish(t2)
    s = n + 2
    decouple(mx, ["VCC1", "VCC2", "VCC3"], ["C%d%d%d" % (s, a, j) for j in (1, 2, 3) for a in (1, 2)], side=+1, rise=3 * G, pitch=5 * G, first=4 * G)
    grounds(mx, ["7", "2", "5", "14", "17", "1", "18", "20", "23", "8", "11", "25"])
    finish(mx, shapes={x_: "output" for x_ in ("IHI", "ILO", "QHI", "QLO")})
    sig(17.78, 60.96, "FROM THE ANTENNA\nA 30 cm corner reflector 300 m away: some -99 dBm with 100 mW sent, a tenth of a picowatt. The transmitter, 57 dB weaker by our panels as solved: some -37 dBm", cols=36, at=(d[0] + 1.27, y))
    sig(177.8, 125.73, "BEHIND THE AMPLIFIER\n%.0f dB more:\n%.0f and %.0f dBm" % (sum(s_[1] for s_ in N.L.RX[:3]), -99 + sum(s_[1] for s_ in N.L.RX[:3]), -37 + sum(s_[1] for s_ in N.L.RX[:3])), cols=18, at=(b[0] - 13.6 * G, y))
    q = xy(mx, "IHI")
    sig(350.52, 107.95, "OUT OF THE MIXER\n%.2f kHz for each metre: %s for 300 m. The transmitter's leakage: 1.3 kHz" % (N.PER_M / 1e3, N.tone(300)), cols=36, at=None)
    q = xy(t2, "UNBAL")
    sig(212.09, q[1] + 6 * G, "THE SWEEP\n%+.1f dBm,\n%+.0f at the mixer" % (N.LO_SPLIT, N.LO_MIX), cols=17, at=(q[0] - 2 * G, q[1]))
    why(17.78, 139.7, "WHY A FILTER BEFORE THE AMPLIFIER\n"
        "What the amplifier never meets cannot overload it: the control link, phones, 2.4 GHz Wi-Fi all stop here (it passes 5150 to 5925 MHz). Everything lost in front of the amplifier is "
        "noise, so this place is dear: %.1f dB." % -N.L.RX[1][1], cols=52)
    warn(17.78, 165.1, "Wi-Fi AT 5 GHz DOES NOT STOP HERE\nIt shares the band. The mixer moves most of it far from the echoes, where the digitizer's filters take it; what the sweep crosses, processing/interference.py weighs out.", cols=52)
    note(17.78, 190.5, "D%d takes the spark when an antenna lead is plugged in. The calibration path joins this line." % n, cols=52)
    why(114.3, 139.7, "WHY ONE AND NOT TWO\n"
        "The first amplifier decides how deaf a receiver is: behind its %.1f dB the rest adds 0.9 dB, and the whole is %.1f dB from ideal. A second would win that and bring the transmitter's own "
        "leakage 22 dB nearer to what the mixer can bear." % (N.L.RX[2][1], N.NF), cols=50)
    note(114.3, 175.26, "U%d, QPL9503: 0.95 dB of noise at 5.5 GHz. 4.3 k sets its 56 mA, 18 nH feeds it, 0.2 and 0.4 pF match it: its maker's board for 5 to 6 GHz." % (n + 1), cols=50)
    why(212.09, 53.34, "WHY THE SWEEP ITSELF IS THE OSCILLATOR\n"
        "An echo is the same sweep, late by twice the way there: 2 us for 300 m. In that time the sweep has gone on by 530 kHz. Multiply the two and the difference comes out, a steady "
        "tone. A signal 265 MHz wide has become one of a few MHz, and its pitch is the distance.", cols=62)
    note(212.09, 71.12, "T%d, T%d, HHM1907B1. The mixer's inputs are pairs, two wires that swing opposite ways; a balun makes such a pair of one line, for 0.8 dB." % (n, n + 1), cols=52)
    why(351.79, 124.46, "WHY TWO OUTPUTS, I AND Q\n"
        "One mixer cannot tell a tone above the oscillator from one below. Two, a quarter turn apart, can. Echoes are all on one side, so the noise of the other is thrown away: half of it.", cols=36)
    note(212.09, 172.72, "U%d, ADL5380. ENBL low is on; ADJ open is right for 5 to 6 GHz. 1.5 pF toward it and not 100: with the half nanohenry of an 0402 that is nearly nothing at 5.8 GHz (an estimate)." % (n + 2), cols=50)
    note(212.09, 190.5, "THE OSCILLATOR'S TWO LEGS CHANGE PLACES, on purpose: uncrossing them would cost two vias at 5.8 GHz. It turns I and Q over together, in both receivers alike, and no image knows it.", cols=62)
    warn(351.79, 167.64, "8 dBm COMPRESS IT, 15 BREAK IT\nThe transmitter's leakage comes with some %.0f at the most that docs/SYSTEM.md allows (antennas apart by the power in dBm plus 32 dB); our panels do better." % (-32 + sum(s_[1] for s_ in N.L.RX[:4])), cols=36)
    why(20.32, 215.9, "WHY SO LITTLE GAIN AT 5.8 GHz, AND SO MUCH LATER\n"
        "A receiver is judged by the weakest echo it hears beside the strongest thing in the room, and here the strongest thing is its own transmitter, some 60 dB over a good echo. At 5.8 GHz the two cannot be told apart: both are the "
        "same sweep. Behind the mixer they can, because the leakage is nanoseconds late and hums at 1.3 kHz while the ground sings above 190 kHz. So this sheet has only the gain it needs to be sensitive, "
        "%.1f dB, and the other %.1f dB wait until the next sheet's first high-pass has taken 37 dB off the leakage." % (N.GAIN + N.L.MIX_OPEN, N.L.IF_GAIN_DB), cols=80, size=1.8)
