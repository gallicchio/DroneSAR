#!/usr/bin/env python3
"""The supplies: two come in, six linear regulators, nothing that switches."""
import sch
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
TITLE = "supplies"
SAYS = "6 V and 12 to 25 V in; six linear regulators; no switching converter on this board."


def big(ref, rail, x, y, says):
    n = ref[1:]
    u = chip(ref, x, y, pin="15")
    a, b, en = xy(u, "15"), xy(u, "16"), xy(u, "EN")
    xb = a[0] - 3 * G
    bar([a, b, en], xb)
    W((xb, y), (xb - 6 * G, y))
    flag("V6", xb - 6 * G, y)
    down("C%s01" % n, xb - 3 * G, y, text="left")
    o1, o2, s = xy(u, "1"), xy(u, "20"), xy(u, "SENSE")
    xo = o1[0] + 2 * G
    bar([o1, o2, s], xo)
    W((xo, o1[1]), (xo + 9 * G, o1[1]))
    down("C%s02" % n, xo + 3 * G, o1[1])
    down("C%s03" % n, xo + 9 * G, o1[1])
    flag(rail, xo + 9 * G, o1[1])
    q = xy(u, "NR")
    tag(q[0] + 0.5 * G, q[1], "NR_" + n, size=0.8, up=False)
    W(q, (q[0] + 4 * G, q[1]))
    down("C%s04" % n, q[0] + 4 * G, q[1])
    if "R%s01" % n in sch.M.parts:                      # the two resistors that choose the voltage, drawn beside the chip under their nets' names
        for k, (net, r) in enumerate((("SET32_" + n, "R%s01" % n), ("SET16_" + n, "R%s02" % n))):
            xx, yy = x - (14 - 5 * k) * G, y + 11 * G
            W((xx - 3 * G, yy), (xx, yy))
            tag(xx - 3 * G, yy, net, size=0.8)
            down(r, xx, yy)
    finish(u, stub=G)
    about(u, says, cols=46, dx=-6 * G)


def small(ref, rail, x, y, says):
    n = ref[1:]
    u = chip(ref, x, y, pin="IN")
    a, en = xy(u, "IN"), xy(u, "EN")
    xb = a[0] - 2 * G
    bar([a, en], xb)
    W((xb, y), (xb - 5 * G, y))
    flag("5V_RX", xb - 5 * G, y)
    down("C%s01" % n, xb - 3 * G, y, text="left")
    q = xy(u, "OUT")
    W(q, (q[0] + 5 * G, y))
    down("C%s02" % n, q[0] + 3 * G, y)
    flag(rail, q[0] + 5 * G, y)
    finish(u)
    about(u, says, cols=30, dx=-4 * G)


def draw(c):
    title(20.32, 20.32, "Supplies: every regulator here is linear, because a switching converter's lines would fall among the echoes")
    # what comes in
    x, y = 38.1, 60.96
    port_y = y
    for net, d, caps, xx in (("V6", "D1", ("C4001", "C4002"), x), ("V12", "D2", ("C4003",), x + 34 * G)):
        flag(net, xx, port_y)
        last = (xx, port_y)
        if net == "V12":                                # the battery's lead ends in a resistor: then the suppressor, then the regulator
            last = ser("R4003", xx, port_y)
        for part in (d,) + caps:
            p = (last[0] + 6 * G, port_y)
            W(last, p)
            down(part, *p)
            last = p
        if net == "V12":
            W(last, (last[0] + 6 * G, port_y))
            flag("V12F", last[0] + 6 * G, port_y, rot=180)
    note(38.1, 86.0, "V6 is 5.7 to 6.5 V, up to 2 A, from the digitizer's converter or a bench supply. V12 is 10.5 to 26 V at 5 mA: 12 V on the bench, and in flight the "
         "battery itself, 4S to 6S, so that the digitizer needs no converter for it. R4003 limits what D2 has to carry and, with C4003, takes the motor controllers' ripple "
         "off (300 to 600 Hz). The suppressors also catch a reversed supply: they conduct, and the supply's current limit, or R4003, does the rest.", cols=62)
    big("U41", "5V_PA", 68.58, 129.54, "TPS7A4700, 5 V for the power amplifier alone, whose current steps when it is keyed. Each pin that is grounded adds its name to 1.4 V: 0P4V always, "
                                       "3P2V through R4101, so 5.0 V. Move that resistor to R4102 and it is 3.4 V: the amplifier idles at 0.35 A whatever it sends, and a "
                                       "lower supply is the cheap way to halve its heat. Its maker allows 3.15 to 5.5 V; try it on the bench (BRINGUP.md, step 8b).")
    big("U42", "5V_RX", 205.74, 129.54, "TPS7A4700, 5 V for everything else: 0.8 A. 4 uV of noise.")
    # 9 V
    x, y = 330.2, 63.5
    u = chip("U43", x, y, pin="IN")
    a, en = xy(u, "IN"), xy(u, "EN")
    xb = a[0] - 2 * G
    bar([a, en], xb)
    W((xb, y), (xb - 5 * G, y))
    flag("V12F", xb - 5 * G, y)
    down("C4301", xb - 3 * G, y, text="left")
    q, fb, nr = xy(u, "OUT"), xy(u, "FB"), xy(u, "NR")
    x1, x2, x3 = q[0] + 3 * G, q[0] + 9 * G, q[0] + 14 * G
    W(q, (x1, y))
    W((x1, y), (x2, y))
    W((x2, y), (x3, y))
    flag("9V0", x3, y)
    W(fb, (x1, fb[1]))
    for part, xp in (("R4301", x1), ("C4304", x2)):
        t, b = V(part, xp, (y + fb[1]) / 2)
        W((xp, y), t)
        W(b, (xp, fb[1]))
    W((x1, fb[1]), (x2, fb[1]))
    down("R4302", x1 + 3 * G, fb[1])
    tag(fb[0] + 0.3 * G, fb[1], "FB_9V", size=0.8, up=False)
    down("C4302", x3, y)
    tag(nr[0] + 0.3 * G, nr[1], "NR_43", size=0.8, up=False)
    W(nr, (nr[0] + 2 * G, nr[1]))
    down("C4303", nr[0] + 2 * G, nr[1])
    finish(u)
    about(u, "TPS7A4901, 9 V for the loop filter's op amp, which tunes the oscillator with up to 5.5 V.", cols=36, dx=-6 * G, dy=3 * G)
    small("U44", "3V3_PLL", 68.58, 205.74, "LP5907, 3.3 V: the synthesizer and the crystal oscillator.")
    small("U45", "3V0_VCO", 170.18, 205.74, "LP5907, 3.0 V: the oscillator alone. 6.5 uV of noise on a supply that would tune it.")
    small("U46", "3V3_D", 271.78, 205.74, "LP5907, 3.3 V: the switches, the attenuator, the I2C parts.")
    for k, net in enumerate(("V6", "V12F", "5V_PA", "5V_RX", "9V0", "3V3_PLL", "3V0_VCO", "3V3_D", "GND")):
        xt = 45.72 + 9 * G * k
        tp("TP%d" % (k + 1), xt, 256.54)
        supply(net, xt, 256.54 + G, rot=0 if net == "GND" else 180)
        W((xt, 256.54), (xt, 256.54 + G))
    for k, (ref, says) in enumerate((("SH1", "transmitter"), ("SH2", "synthesizer"), ("SH3", "receivers"))):
        u = chip(ref, 330.2 + 11 * G * k, 203.2)
        grounds(u, ["1"])
        finish(u)
