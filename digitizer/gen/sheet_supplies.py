#!/usr/bin/env python3
"""From 6 V to what the chips run on: two switching converters, alike, and three quiet regulators."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "3.3 V, 1.1 V and the quiet supplies"
SAYS = "Two alike converters make 3.3 V and 1.1 V from the 6 V, on the head's clock; three linear ones make 1.8 V twice and 2.5 V."


def converter(ref, x, y):
    """One TPS62913 with its parts, its 6 V flag at (x, y). Returns the wire's end that wants the clock."""
    n = int(ref[1:]) * 100
    rail = netof(ref, "VO")
    flag("V6", x, y)
    a = (x, y)
    for k, cap in ((3, n + 2), (8, n + 3)):
        p = (x + k * G, y)
        W(a, p)
        down("C%d" % cap, *p, drop=0)
        a = p
    u = chip(ref, x + 18 * G, y, pin="VIN", val_at=(x + 18 * G + 5.08 + 12.7 + 3.0, y + 16.24 * G + 1.0))
    e = (x + 14 * G, y)
    W(a, e)
    W(e, xy(u, "VIN"))
    en = xy(u, "EN/SYNC")
    t, b = V("R%d" % (n + 1), e[0], (y + en[1]) / 2, text="left")
    W(e, t)
    m = (e[0], en[1])
    W(b, m)
    W(m, en)
    down("R%d" % (n + 2), *m, text="left")
    tag(m[0] + G, m[1], ref + "_EN", size=0.8)
    z = ser("R%d" % (n + 3), *m, dx=-1, lead=13 * G, text="inline")
    tag(z[0] - 2.5 * G, z[1], ref + "_SY", size=0.8)
    z = ser("C%d" % (n + 7), *z, dx=-1, lead=3 * G)
    for pin, part, name in (("S-CONF", "R%d" % (n + 4), "_CONF"), ("NR/SS", "C%d" % (n + 1), "_SS")):
        q = xy(u, pin)
        if pin == "S-CONF":
            W(q, (q[0] - 8 * G, q[1]))
            down(part, q[0] - 8 * G, q[1], text="left")
            tag(q[0] - 3 * G, q[1], ref + name, size=0.8)
        else:
            W(q, (q[0] - 3 * G, q[1]))
            down(part, q[0] - 3 * G, q[1], text="left")
            tag(q[0] - 2.5 * G, q[1], ref + name, size=0.8)
    sw, vo, fb = (xy(u, p) for p in ("SW", "VO", "FB"))
    o = ser("L%s" % ref[1:], *sw, lead=2 * G, text="inline")
    tag(sw[0] + 0.3 * G, y, ref + "_SW", size=0.8, up=False)
    k = (o[0] + G, y)
    W(o, k)
    W(vo, (k[0], vo[1]), k)
    f = (k[0] + 4 * G, y)
    W(k, f)
    t, b = V("R%d" % (n + 5), f[0], (y + fb[1]) / 2)
    W(f, t)
    W(b, (f[0], fb[1]))
    W(fb, (f[0], fb[1]))
    tag(fb[0] + 2 * G, fb[1], ref + "_FB", size=0.8)
    down("R%d" % (n + 6), f[0], fb[1])
    a = f
    for j in range(3):
        p = (f[0] + (5 + 5 * j) * G, y)
        W(a, p)
        down("C%d" % (n + 4 + j), *p)
        a = p
    W(a, (a[0] + 4 * G, y))
    flag(rail, a[0] + 4 * G, y)
    finish(u)
    return u, z


def linear(ref, x, y):
    n = int(ref[1:]) * 100
    flag("3V3", x, y)
    p = (x + 2 * G, y)
    W((x, y), p)
    down("C%d" % (n + 1), *p)
    u = chip(ref, x + 9 * G, y, pin="IN")
    a, e = xy(u, "IN"), xy(u, "EN")
    k = (a[0] - G, y)
    W(p, k)
    W(k, a)
    W(k, (k[0], e[1]), e)
    o = xy(u, "OUT")
    p = (o[0] + 2 * G, y)
    W(o, p)
    down("C%d" % (n + 2), *p)
    W(p, (p[0] + 4 * G, y))
    flag(netof(ref, "OUT"), p[0] + 4 * G, y)
    finish(u)
    return u


def draw(c):
    title(20.32, 20.32, "Every switching converter is locked to the head's clock: its ripple is the same in each sweep and goes away with the average")
    x, y1 = 88.9, 60.96
    y2 = y1 + 28 * G
    u, z1 = converter("U2", x, y1)
    u3, z2 = converter("U3", x, y2)
    f = fpga_unit("the converters' clocks", 53.34, 121.92, pin="SYNC3")
    for net, z in (("SYNC3", z1), ("SYNC1", z2)):
        q = xy(f, net)
        xv = q[0] + 5 * G
        W(q, (xv, q[1]), (xv, z[1]), z)
        tag(q[0] + 0.5 * G, q[1], net, size=0.8)
    finish(f, shapes={"SYNC6": "output"})
    xl = 292.1
    u4 = linear("U4", xl, y1)
    linear("U5", xl, y1 + 20 * G)
    u6 = linear("U6", xl, y1 + 40 * G)
    sig(20.32, y1 - 4 * G, "3.3 V squares at 1.000 MHz, half the time high: the head's 50 MHz over 50. They start when that clock is steady.", cols=26)
    sig(x + 47 * G, y1 - 10 * G, "3V3: 0.7 A in use, 1.0 A at most", cols=34)
    sig(x + 47 * G, y2 - 7 * G, "1V1, the FPGA's core: 0.4 A in use, 1.0 A at most", cols=34)
    note(20.32, 210.82, "TPS62913, a quiet 3 A step-down converter, twice.\n"
         "- 5.1 k over 1.78 k puts EN/SYNC at 1.58 V, over its 1.04 V: it starts by itself, before the FPGA and without it. Then the FPGA's square is its "
         "clock: 1100 whole cycles in a sweep of 1100 us.\n"
         "- The capacitor in that line: 10 us of low at EN/SYNC is a shutdown, and U2 feeds the FPGA. A pin of the FPGA that rests low must not switch off "
         "the FPGA. Through 3.3 nF only edges pass, and a clock that stops low is forgotten in 7 us.\n"
         "- 9.31 k on S-CONF: near 1 MHz alone, no spreading of its frequency (that would spread its ripple over the echoes), and it takes a clock of 0.9 to 1.2 MHz.\n"
         "- 470 nF makes the start slow and the reference quiet.\n"
         "- 0.8 V at FB: 14.7 k over 4.7 k is 3.3 V, 1.78 k over 4.7 k is 1.1 V.", cols=76)
    note(xl, y1 + 57 * G, "Linear, from 3.3 V.\n"
         "- 1V8A feeds the converters' analog side and nothing else: 171 of 300 mA.\n"
         "- 1V8D is their outputs and the two FPGA banks that read them.\n"
         "- 2V5: the clock's fan-out and the FPGA's auxiliary supply.", cols=46)
