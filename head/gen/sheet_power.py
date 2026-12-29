#!/usr/bin/env python3
"""The supplies: two come in, six linear regulators, nothing that switches."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
TITLE = "supplies"
SAYS = "6 V and the battery's 12 to 25 V come in; six linear regulators make six quiet supplies; no switching converter on this board."


def big(ref, rail, x, y):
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


def small(ref, rail, x, y):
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


def draw(c):
    title(20.32, 20.32, "Supplies: every regulator here is linear, because a switching converter's lines would fall among the echoes")
    sch.SIZE = 1.5
    section(15.24, 43.18, 190.5, 116.84, "WHAT COMES IN", "two supplies, each with its bodyguard")
    section(294.64, 43.18, 403.86, 116.84, "9 V, FOR THE TUNING")
    section(15.24, 119.38, 153.67, 205.74, "5 V FOR THE AMPLIFIER ALONE", "0 to 0.9 A, in steps")
    section(156.21, 119.38, 292.1, 205.74, "5 V FOR ALL THE REST", "0.8 A, steady")
    section(294.64, 119.38, 403.86, 205.74, "THREE SHIELDS")
    section(15.24, 208.28, 292.1, 250.19, "THREE SMALL REGULATORS", "from the quiet 5 V, down to what each part wants")
    section(15.24, 252.73, 292.1, 271.78, "NINE PLACES FOR A PROBE", low=True)
    # what comes in
    x, y = 38.1, 63.5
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
    big("U41", "5V_PA", 66.04, 137.16)
    big("U42", "5V_RX", 200.66, 137.16)
    # 9 V
    x, y = 327.66, 63.5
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
    small("U44", "3V3_PLL", 58.42, 226.06)
    small("U45", "3V0_VCO", 149.86, 226.06)
    small("U46", "3V3_D", 241.3, 226.06)
    for k, net in enumerate(("V6", "V12F", "5V_PA", "5V_RX", "9V0", "3V3_PLL", "3V0_VCO", "3V3_D", "GND")):
        xt = 33.02 + 11 * G * k
        tp("TP%d" % (k + 1), xt, 257.81)
        supply(net, xt, 257.81 + G, rot=0 if net == "GND" else 180)
        W((xt, 257.81), (xt, 257.81 + G))
    for k, (ref, says) in enumerate((("SH1", "transmitter"), ("SH2", "synthesizer"), ("SH3", "receivers"))):
        u = chip(ref, 320.04 + 12.5 * G * k, 137.16)
        grounds(u, ["1"])
        finish(u)
        text(320.04 + 12.5 * G * k, 130.81, says, size=1.5, bold=True)
    note(17.78, 83.82, "V6 is 5.7 to 6.5 V, up to 2 A, from the digitizer's converter or a bench supply. The regulators need that bit over 5 V to work with, and every volt more would be heat.\n"
         "V12 is 10.5 to 26 V, 5 mA and never over 10: 12 V on the bench, and in flight the battery itself, 4S to 6S.", cols=48)
    why(101.6, 83.82, "WHY THE BATTERY ITSELF\n"
        "A 4S pack nearly empty is at 12 V, so a steady 12 V would need a second converter on the other board: one more thing that switches beside a receiver. For 5 mA a linear regulator does.", cols=52)
    note(101.6, 104.14, "R4003 takes the motors' ripple off with C4003, and bounds what D2 must carry when a pack is plugged in.", cols=66, size=1.27)
    why(193.04, 45.72, "WHY NOTHING SWITCHES ON THIS BOARD\n"
        "A switching converter is a small transmitter: hundreds of thousands of times a second it lets go of an ampere. That is a pitch, and this radar hears pitch as distance: 500 kHz would be a wall "
        "%.0f m away, in every image.\nA linear regulator turns what is too much into heat and is silent. Here that costs some 1.7 W; the one converter that is needed sits on the other board, in step with the sweep." % (500e3 / N.PER_M), cols=58, size=1.7)
    note(297.18, 109.22, "U43, TPS7A4901, some 21 uV of noise. R4301 and R4302 make 9.1 V of its 1.19. The slowest oscillator asks 8.3 V.", cols=62, size=1.27)
    why(17.78, 189.23, "WHY A 5 V OF ITS OWN\nIts current steps by half an ampere each time it is keyed. On a shared supply the receivers would feel the step.", cols=54)
    note(96.52, 172.72, "U41, TPS7A4700. Each pin that is grounded adds what its name says to 1.4 V: 0.4 and 3.2 make 5.0 V.", cols=36)
    why(91.44, 189.23, "WHY TWO RESISTORS TO CHOOSE\nR4102 for R4101, 0 ohm for the transmitter's R1201: 3.4 V, by an estimate half its heat (BRINGUP, 8b).", cols=42)
    note(158.75, 186.69, "U42, the same regulator: 4 uV of noise. What it lets through is what the mixers and the first amplifiers hear of the rest of the aircraft.", cols=46)
    why(232.41, 175.26, "WHY 4 uV MATTER\nThe buffer and the mixers stand on this supply. A ripple here comes out beside every echo as a pair of false ones.", cols=38)
    why(297.18, 157.48, "WHY THREE SHIELDS AND NOT ONE\n"
        "A closed box rings, like a bottle. One over everything would ring inside the sweep and carry the transmitter to the receivers at that pitch. These ring at 7.0 and 7.9 GHz, over all we send "
        "(sim/can_modes.py, and solved in 3D).", cols=62)
    warn(297.18, 182.88, "ABSORBER UNDER THE COVERS OF SH1 AND SH3\nThe amplifier still has 16 dB of gain where its box, SH1, rings. Without the sheet it may hear itself and howl (BRINGUP, step 8).", cols=62)
    note(76.2, 238.76, "The synthesizer and the crystal.", cols=20)
    why(167.64, 236.22, "THE OSCILLATOR ALONE: a microvolt here is 12 Hz of wobble.", cols=22)
    note(259.08, 238.76, "Logic, clock drivers, switches.", cols=18)
    why(297.18, 212.09, "WHY SIX SUPPLIES AND NOT ONE\n"
        "Parts that share a supply hear each other. So the one that shouts (the amplifier) has its own, the one that must not tremble (the oscillator) has its own, and so has everything that switches between 0 and 1. "
        "Each regulator holds back what comes up its supply: 50 dB and more at low pitches, some 40 at 1 MHz for the small ones.", cols=64, size=1.7)
