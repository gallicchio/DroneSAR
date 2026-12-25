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
    decouple(u, ["VDD"], ["C6101" if ref == "U61" else "C6102"], side=-1, first=6 * G)
    return u


def draw(c):
    title(20.32, 20.32, "The monitor: a board that does not start says which rail is wrong, before anyone finds a meter")
    y1, y2 = 55.88, 142.24
    x = 187.96
    u1 = reader("U61", x, y1, [("AIN0", "R6111", "R6121", "C6111"), ("AIN1", "R6112", "R6122", "C6112"), ("AIN2", "R6113", "R6123", "C6113"), ("AIN3", "R6131", None, "C6131")])
    u2 = reader("U62", x, y2, [("AIN0", "R6132", None, "C6132"), ("AIN1", "R6133", None, "C6133"), ("AIN2", "R6134", None, "C6134"), ("AIN3", "R6135", None, "C6135")])
    n = chip("U63", 157.48, 228.6, pin="SCL")
    decouple(n, ["VCC"], ["C6301"], side=1, first=6 * G)
    f = fpga_unit("the monitor's bus", 60.96, 106.68, pin="MON_SCL")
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
    xp, yp = 335.28, 55.88
    heading(xp - 10 * G, yp - 5 * G, "Nine pads for a probe")
    for k, (net, what) in enumerate(PADS.items()):
        yy = yp + 5 * G * k
        a = (xp - 6 * G, yy)
        gnd(*a, rot=270) if net == "GND" else flag(net, *a, rot=270)
        W(a, (xp, yy))
        tp("TP%d" % (k + 1), xp, yy)
        word(xp + 4.5 * G, yy, what)
    word(20.32, y2 - 2.5 * G, "On this bus too: U8, the battery's")
    word(20.32, y2 - 1.6 * G, "monitor, on the battery's sheet")
    sig(20.32, 83.82, "I2C at 3.3 V, 100 or 400 kHz: 0x40 battery, 0x48, 0x49, 0x50", cols=26)
    note(213.36, y2 + 33 * G, "24AA025E48: a serial number that is an Ethernet address, so two boards on one network do not answer to one name.", cols=40)
    note(284.48, 175.26, "ADS1115, a converter of 16 bits with four inputs, twice; 0x48 with ADDR low, 0x49 with ADDR high.\n"
         "- V6, V6H and 3V3 stand at or over its own supply, so it gets a third of them (100 k and 49.9 k). The other rails come in whole.\n"
         "- 100 nF at each input takes off the converters' ripple.\n"
         "- U7_ILM is the head's current: the switch puts a voltage in proportion on its limit resistor. The 100 k is there because that pin may see 50 pF and no more.\n"
         "- Every rail can be read over the network: a wrong one is then found in a minute, without a probe.", cols=60)
