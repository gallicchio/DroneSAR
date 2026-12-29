#!/usr/bin/env python3
"""The calibration path: the dummy load, a sample of it, a fast chopper, a splitter, and a weak tap into each receiver."""
import sch
from sch import *      # noqa: F401,F403
from sch_blocks import star

G = 2.54
PAPER = "A3"
TITLE = "the calibration path"
SAYS = "The transmitter's dummy load, and a chopped sample of it into both receivers: the radar measures itself."


def draw(c):
    title(20.32, 20.32, "The radar hears itself: a known echo, chopped so that the receivers' high-pass filters let it through")
    y = 88.9
    x = 40.64
    port(x, y, "TX_LOAD", face="left", shape="input")
    n1 = (x + 5 * G, y)                             # the tap goes on to the right, the ladder below it
    W((x, y), n1)
    e = ser("R1403", *n1, lead=16 * G, text="inline")
    yl = y + 12 * G
    W(n1, (n1[0], yl))
    down("R1401", n1[0], yl)
    a = ser("R1402", n1[0], yl, lead=3 * G, text="inline")
    a2 = (a[0] + 3 * G, yl)
    W(a, a2)
    tag(a[0] + 0.3 * G, yl, "LOAD_A", size=0.8)
    down("R1405", *a2)
    b = ser("R1406", *a2, lead=3 * G, text="inline")
    b2 = (b[0] + 3 * G, yl)
    W(b, b2)
    tag(b[0] + 0.3 * G, yl, "LOAD_B", size=0.8)
    down("R1407", *b2)
    e2 = ser("C1401", *e, lead=5 * G, text="inline")
    tag(e[0] + G, y, "CAL_A", size=0.8)
    s = chip("U14", e2[0] + 4 * G, y, pin="IN")
    W(e2, xy(s, "IN"))
    tag(e2[0] + 0.5 * G, y, "CAL_B", size=0.8)
    finish(s, skip=["1", "3", "4", "6"])
    q = xy(s, "OUT1")
    e = ser("C1403", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, q[1], "CAL_C", size=0.8)
    d = (e[0] + 3 * G, q[1])
    W(e, d)
    tag(e[0] + 0.5 * G, q[1], "CAL_D", size=0.8)
    a, b = star(141, *d, drop=17 * G, reach=3 * G)
    for k, p in ((1, a), (2, b)):
        down("R142%d" % k, *p, text="right")
        tag(p[0] - 2.5 * G, p[1], "CAL_%d" % k, size=0.8)
        e = ser("R143%d" % k, *p, lead=4 * G, text="inline")
        W(e, (e[0] + 3 * G, p[1]))
        port(e[0] + 3 * G, p[1], "ANT_R%d" % k, shape="output")
    q = xy(s, "OUT2")
    e = ser("C1402", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, q[1], "CAL_P", size=0.8)
    n = (e[0] + 3 * G, q[1])
    W(e, n)
    tag(e[0] + 0.5 * G, q[1], "CAL_Q", size=0.8)
    down("R1404", *n)
    # the two control lines and the inverters that make them
    for pin, cap, net in (("VCTL1", "C1405", "CHOP_N"), ("VCTL2", "C1404", "CHOP")):
        q = xy(s, pin)
        n = (q[0] - 5 * G, q[1])
        W(q, n)
        down(cap, *n, text="left")
        W(n, (n[0] - 3 * G, n[1]))
        port(n[0] - 3 * G, n[1], net, face="left", shape="input", size=1.0)
    yy = 193.04
    v = chip("U15", 81.28, yy, pin="1A")
    port(66.04, yy, "CAL_CHOP_R", face="left", shape="input", size=1.0)
    W((66.04, yy), xy(v, "1A"))
    decouple(v, ["VCC"], ["C1501"], side=+1, rise=5 * G)
    q, r = xy(v, "1Y"), xy(v, "2A")
    port(q[0] + 6 * G, q[1], "CHOP_N", shape="output", size=1.0)
    W(q, (q[0] + 6 * G, q[1]))
    port(r[0] - 6 * G, r[1], "CHOP_N", face="left", shape="input", size=1.0)
    W(r, (r[0] - 6 * G, r[1]))
    q = xy(v, "2Y")
    port(q[0] + 6 * G, q[1], "CHOP", shape="output", size=1.0)
    W(q, (q[0] + 6 * G, q[1]))
    finish(v)
    about(v, "Two inverters in a row make the chopper's two opposite lines from CAL_CHOP.", cols=50)
    about(s, "SKY13351, switches in 0.1 us. OUT1, to the receivers, when CHOP is high; at rest OUT2, a load.", cols=32, dx=-4 * G, dy=G)
    note(200.0, 190.0, "Why it is chopped. The path from the transmitter to the receivers is 2 ns long here, and a sweep of 265 MHz in 1 ms turns 2 ns into a beat "
         "of 530 Hz: the baseband's high-pass filters, there to hold back the leakage, take it down by 89 dB. Switching the sample at some 500 kHz puts it at "
         "500 kHz, in the middle of the echoes' band, where its amplitude and phase across the sweep are the whole chain's.\n"
         "- The dummy load is a ladder of five resistors of a sixteenth of a watt, none of which takes more than a quarter of the power: attenuator at 14 dB or more until this board's power is measured, then 8 dB or more (docs/HEAD_INTERFACE.md).\n"
         "- The last 1 k in each tap keeps it 26 dB off the receivers' lines, and costs them 0.2 dB.", cols=78)
