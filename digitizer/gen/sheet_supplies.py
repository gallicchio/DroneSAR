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
    title(20.32, 20.32, "Our three switching converters keep the head's clock, so their ripple goes with the average sweep. The fourth, inside the Ethernet chip, keeps its own")
    x, y1 = 88.9, 60.96
    section(15.24, 43.18, 67.31, 187.96, "THREE CLOCKS")
    section(68.58, 43.18, 280.67, 115.57, "6 V  ->  3.3 V")
    section(68.58, 118.11, 280.67, 187.96, "6 V  ->  1.1 V, THE FPGA'S CORE")
    section(283.21, 43.18, 403.86, 187.96, "THREE LINEAR ONES", "3.3 V  ->  quiet")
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
    sig(17.78, 137.16, "SYNC3, SYNC1\n3.3 V squares at 1.000 MHz: the head's 50 MHz over 50. They start when that clock is steady.", cols=32)
    why(17.78, 54.61, "WHY THE FPGA GIVES THE BEAT\nAlone each converter runs near 1 MHz, no two alike, and their beats would wander through the image. In step with the head's clock 1100 cycles go into "
        "the 1100 us from sweep to sweep: the same ripple every time, and it goes with the average sweep.", cols=32)
    sig(247.65, 55.88, "3V3\n0.7 A in use, 1.0 A at most", cols=20)
    sig(247.65, 127.0, "1V1\n0.4 A in use, 1.0 A at most (estimates)", cols=20)
    note(218.44, 78.74, "U2 and U3, TPS62913, 3 A, made to be quiet.\n- 5.1 k over 1.78 k holds EN at 1.58 V, over its 1.04: it starts by itself.\n"
         "- S-CONF, 9.31 k: near 1 MHz, and no spreading of its frequency, which would spread its ripple over the echoes.\n- 470 nF: a slow start and a quiet reference.", cols=44)
    note(218.44, 154.94, "0.8 V at FB: 14.7 k over 4.7 k makes 3.3 V, 1.78 k over 4.7 k makes 1.1.", cols=40)
    warn(17.78, 153.67, "SYNC RESTING LOW MUST NOT KILL THE BOARD\n10 us of low at EN is a shutdown, and U2 feeds the FPGA that holds the line. So it comes through 3.3 nF: a clock that stops is "
         "forgotten in 7 us.", cols=32)
    note(285.75, 88.9, "U4: the converters' analog side and the drivers' middle voltage, 171 of 300 mA.", cols=46)
    note(285.75, 139.7, "U5: the converters' outputs, and the two FPGA banks that read them.", cols=46)
    note(355.6, 171.45, "U6: the clock's fan-out, and the FPGA's 2.5 V.", cols=30)
    why(17.78, 193.04, "WHY THREE STEPS AND NOT ONE\n"
        "A switching converter wastes little and is loud, a linear regulator is quiet and wastes what it drops. So the big step, 6 V to 3.3, is switched, and the last step to the converters is linear and small: "
        "3.3 to 1.8 V at 0.17 A is a quarter of a watt. The FPGA's core hears nothing, so its 1.1 V comes straight from a converter.", cols=80, size=1.8)
    why(157.48, 193.04, "WHY THE CONVERTERS HAVE TWO 1.8 V AND NOT ONE\n"
        "Sixteen output lines a chip change up to a hundred million times a second and pull at their supply as they do. The other half of the chip weighs signals of a ten-thousandth of a volt. Each half has its regulator, "
        "and each converter a bead of its own besides.", cols=70, size=1.8)
