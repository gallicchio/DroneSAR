#!/usr/bin/env python3
"""The calibration path: the dummy load, a sample of it, a fast chopper, a splitter, and a weak tap into each receiver."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import star

G = 2.54
PAPER = "A3"
TITLE = "the calibration path"
SAYS = "The transmitter's dummy load, and a chopped sample of it into both receivers: the radar measures itself."


def draw(c):
    sch.SIZE = 1.5
    title(20.32, 20.32, "The radar hears itself: a known echo, chopped so that the receivers' high-pass filters let it through")
    y = 88.9
    x = 30.48
    section(15.24, 43.18, 113.03, 170.18, "DUMMY LOAD", "used up step by step")
    section(115.57, 43.18, 228.6, 170.18, "SAMPLE AND CHOP", "26 dB down  ->  on, off, on, off")
    section(231.14, 43.18, 403.86, 170.18, "INTO BOTH RECEIVERS", "halves  ->  32 dB down  ->  the antenna's own line")
    section(15.24, 172.72, 152.4, 252.73, "THE CHOPPER'S TWO LINES", "one line  ->  two opposite ones")
    port(x, y, "TX_LOAD", face="left", shape="input")
    n1 = (x + 5 * G, y)                             # the tap goes on to the right, the ladder below it
    W((x, y), n1)
    e = ser("R1403", *n1, lead=31 * G, text="inline")
    yl = y + 12 * G
    W(n1, (n1[0], yl))
    down("R1401", n1[0], yl)
    a = ser("R1402", n1[0], yl, lead=3 * G, text="inline")
    a2 = (a[0] + 3 * G, yl)
    W(a, a2)
    tag(a[0] + 0.3 * G, yl, "LOAD_A", size=0.8)
    down("R1405", *a2)
    b = ser("R1406", *a2, lead=3 * G, text="inline")
    b2 = (b[0] + 5 * G, yl)
    W(b, b2)
    tag(b[0] + 2.3 * G, yl, "LOAD_B", size=0.8)
    down("R1407", *b2)
    e2 = ser("C1401", *e, lead=6 * G, text="inline")
    tag(e[0] + G, y, "CAL_A", size=0.8)
    s = chip("U14", e2[0] + 4 * G, y, pin="IN")
    W(e2, xy(s, "IN"))
    tag(e2[0] + 0.5 * G, y, "CAL_B", size=0.8)
    finish(s, skip=["1", "3", "4", "6"])
    q = xy(s, "OUT1")
    e = ser("C1403", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, q[1], "CAL_C", size=0.8)
    d = (e[0] + 7 * G, q[1])
    W(e, d)
    tag(e[0] + 0.5 * G, q[1], "CAL_D", size=0.8)
    a, b = star(141, *d, drop=22 * G, reach=3 * G)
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
    yy = 208.28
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
    sig(17.78, 57.15, "FROM THE SWITCH, AT REST\nWith the amplifier on and 8 dB of attenuation some 0.1 W, on a typical board", cols=30, at=(36.83, y))
    sig(117.48, 92.71, "THE SAMPLE\n26 dB under the load", cols=22, at=(130.81, y))
    why(17.78, 134.62, "WHY FIVE RESISTORS AND NOT ONE\n"
        "At 5.8 GHz a resistor to ground is also its own length of wire. Two of 100 ohm in 0805 sent half the power back, four of 200 ohm in 0402 a sixth, "
        "this ladder less than a hundredth: each solved in 3D on this board's copper. What reaches the last one is weak, so its faults are too.", cols=56)
    warn(17.78, 160.02, "HALF A WATT AT MOST\n14 dB of attenuation or more here until this board is measured; then what keeps the load under 0.25 W, half of what it bears.", cols=66, size=1.27)
    note(118.11, 140.97, "U14, SKY13351: changes over in 0.1 us, where others take more than 1. At rest it sends the sample into R1404 and not to the receivers. 100 pF at each control pin hold it still at 5.8 GHz.", cols=52)
    why(313.69, 57.15, "WHY IT ENTERS AT THE ANTENNA'S LINE\n"
        "Everything a real echo passes is then in the measurement: filter, amplifier, mixer, baseband, converter. And both receivers get the same signal at the same moment, "
        "so what differs between them is theirs, to 0.2 dB, and can be taken out of every image.", cols=54)
    note(313.69, 96.52, "The last 1 k in each arm keeps this path 32 dB off the receiver's line. It costs an echo 0.2 dB, always there: the price of being able to ask.", cols=54)
    why(313.69, 121.92, "WHAT IT IS GOOD FOR\n"
        "- The gain and phase of I against Q and of receiver 1 against 2.\n"
        "- The power amplifier's own unevenness across the sweep.\n"
        "- On the bench, before there is an antenna: is every stage alive?", cols=54)
    note(17.78, 236.22, "U15: two inverters in a row. The switch wants two lines that are never the same, and one pin of the FPGA is enough to make them. "
         "CAL_CHOP rests low, which is off.", cols=66)
    why(160.02, 177.8, "WHY THE SAMPLE IS CHOPPED\n"
        "This radar turns delay into pitch: %.0f Hz for each nanosecond. The way from the transmitter to the receivers inside the board is some 2 ns with its chips and filters (an estimate; its longest "
        "copper, 83 mm, is 0.5 ns), so the sample would come out as a hum of %.0f Hz. The baseband's high-pass filters are there to stop exactly such hums, because the transmitter's leakage is one, "
        "and would take %.0f dB off it.\n"
        "Switched on and off 500,000 times a second it comes out at 500 kHz instead, where an echo from %.0f m would be: in the middle of what the receivers are made for. "
        "Its strength and phase from the bottom of the sweep to the top are then the whole chain's own." % (N.PER_NS, 2 * N.PER_NS, N.high_pass(530.0), 500e3 / N.PER_M), cols=80, size=1.7)
