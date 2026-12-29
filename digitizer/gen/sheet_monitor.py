#!/usr/bin/env python3
"""Every rail can be read over one bus, and touched on a pad."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the monitor: every rail, and test pads"
SAYS = "Two slow converters read seven rails and the head's current, over one bus with the battery's monitor and a serial number."

PADS = {"V6": "6.12 V", "V6H": "6.1 V, head on", "3V3": "3.3 V", "1V1": "1.1 V", "1V8A": "1.8 V", "1V8D": "1.8 V", "2V5": "2.5 V", "1V0": "1.0 V, made in U40", "GND": "the meter's black lead"}


def reader(ref, x, y, ways):
    """A slow converter with what it reads coming in from the right, each row a rail, its divider or its resistor, and its capacitor."""
    u = chip(ref, x, y, pin="AIN0")
    for k, (pin, top, bottom, cap) in enumerate(ways):
        q = xy(u, pin)
        net = netof(ref, pin)
        far = q[0] + 30 * G
        tag(q[0] + 0.5 * G, q[1], net, size=0.8)
        a = (q[0] + 7 * G, q[1])
        W(q, a)
        down(cap, *a, drop=0)
        if bottom:
            b = (a[0] + 6 * G, q[1])
            W(a, b)
            a = b
            down(bottom, *b, drop=0)
        e = ser(top, *a, lead=(27 * G - a[0] + q[0]) - 7.62 - 4 * G, text="inline")
        rail = [n for n in sch.far_net(top) if n != net][0]
        W(e, (far - 4 * G, q[1]))
        if sch.is_supply(rail):
            flag(rail, far - 4 * G, q[1], rot=90)
        else:
            port(far - 4 * G, q[1], rail, shape="input")
    decouple(u, ["VDD"], ["C6101" if ref == "U61" else "C6102"], side=-1, first=6 * G, rise=3 * G)
    return u


def draw(c):
    title(20.32, 20.32, "The monitor: while the FPGA runs, the board says which rail is wrong, and nobody needs a meter")
    y1, y2 = 73.66, 156.21
    section(15.24, 43.18, 144.78, 264.16, "ONE BUS")
    section(147.32, 43.18, 274.32, 214.63, "SEVEN RAILS AND A CURRENT", "a third, or whole  ->  16 bits")
    section(147.32, 217.17, 274.32, 264.16, "A NAME", low=True)
    section(276.86, 43.18, 403.86, 180.34, "NINE PADS FOR A PROBE")
    x = 187.96
    u1 = reader("U61", x, y1, [("AIN0", "R6111", "R6121", "C6111"), ("AIN1", "R6112", "R6122", "C6112"), ("AIN2", "R6113", "R6123", "C6113"), ("AIN3", "R6131", None, "C6131")])
    u2 = reader("U62", x, y2, [("AIN0", "R6132", None, "C6132"), ("AIN1", "R6133", None, "C6133"), ("AIN2", "R6134", None, "C6134"), ("AIN3", "R6135", None, "C6135")])
    n = chip("U63", 157.48, 241.3, pin="SCL")
    decouple(n, ["VCC"], ["C6301"], side=1, first=6 * G, rise=3 * G)
    f = fpga_unit("the monitor's bus", 60.96, 119.38, pin="MON_SCL")
    # the bus: two lines down the page, a branch to each chip
    top = y1 - 2 * G
    for net, xt, part, xp in (("MON_SCL", 88.9, "R6102", 0), ("MON_SDA", 104.14, "R6101", 0)):
        q = xy(f, net)
        W(q, (xt, q[1]))
        ends = [xy(p, net[4:]) for p in (u1, u2, n)]
        W((xt, top), (xt, ends[0][1]), (xt, q[1]), (xt, ends[1][1]), (xt, ends[2][1]))
        for e in ends:
            W((xt, e[1]), e)
        for yy in (ends[0][1], q[1], ends[1][1]):
            J(xt, yy)
        up(part, xt, top, rise=0)
        tag(q[0] + 0.5 * G, q[1], net, size=0.8)
    for p in (f, u1, u2, n):
        finish(p)
    # the pads
    xp, yp = 325.12, 60.96
    for k, (net, what) in enumerate(PADS.items()):
        yy = yp + 5 * G * k
        a = (xp - 6 * G, yy)
        gnd(*a, rot=270) if net == "GND" else flag(net, *a, rot=270)
        W(a, (xp, yy))
        tp("TP%d" % (k + 1), xp, yy)
        word(xp + 4.5 * G, yy, what)
    sig(17.78, 96.52, "I2C, 3.3 V, 100 kHz\n0x40 the battery's meter (on its own sheet), 0x48 and 0x49 these two, 0x50 the name", cols=30)
    why(17.78, 146.05, "WHY TWO SLOW CONVERTERS\n"
        "A board that behaves oddly often has one bad supply of eight. As long as the FPGA runs this one says which of seven it is, over the network or the serial line. Before a flight the recorder checks them "
        "and stops if one is off. ECP5-2ADC-2DAC had nothing of the kind.", cols=42, size=1.5)
    note(17.78, 193.04, "What feeds these two is one of the rails they read. With 3.3 V gone they are silent, and that says it too: then the pads.", cols=42, size=1.5)
    note(228.6, 106.68, "V6, V6H and 3V3 stand at or over the converter's own supply, so it gets a third of them (100 k and 49.9 k). The others come in whole, and read 1 or 2 % low: the converter draws a little through the 100 k.", cols=34)
    note(228.6, 158.75, "100 nF at each input takes the converters' ripple off.", cols=30)
    note(205.74, 200.66, "U7_ILM is the head's current: 0.24 V for each ampere. The 100 k is there because that pin may see 50 pF and no more.", cols=50)
    note(208.28, 231.14, "U63, 24AA025E48: a number that no other chip has, and it is an Ethernet address: two boards on one network do not answer to one name.", cols=44)
    sch.SIZE = 1.6
    why(279.4, 185.42, "WHY PADS, WHEN THE BOARD CAN SAY IT ITSELF\n"
        "Because the thing that says it may be what is broken. A pad is there on the first evening, when nothing is loaded yet: black lead on TP9, and go down the row (docs/BRINGUP_DIGITIZER.md).", cols=70)
    why(279.4, 215.9, "WHY SLOW ONES\n"
        "100 k and 100 nF let 16 Hz through (48 where a divider feeds them), plenty for a supply, and 16 bits show a rail that sags by a millivolt. What is quicker than that belongs to a scope.", cols=70)
