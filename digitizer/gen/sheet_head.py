#!/usr/bin/env python3
"""The head's forty pins: its 6 V behind a switch, the FPGA's lines to it, its echoes and its clock."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the head's connector and its supply"
SAYS = "Forty pins to the radio head. Its 6 V comes on when the FPGA asks, with a limit of 2.5 A; its control lines, echoes and clock."


def draw(c):
    title(20.32, 20.32, "The head: dark until the FPGA switches its 6 V on, and every line named here is a wire to one pin of the connector")
    y = 58.42
    section(15.24, 43.18, 403.86, 120.65, "THE HEAD'S 6 V, SWITCHED", "bead  ->  switch with a limit  ->  three pins")
    section(15.24, 123.19, 231.14, 250.19, "THE FPGA COMMANDS THE HEAD")
    section(233.68, 123.19, 403.86, 250.19, "FORTY PINS")
    # 6 V: a bead, capacitors, the switch
    flag("V6", 27.94, y)
    a = ser("FB1", 27.94, y, lead=G, text="below")
    for k, cap in enumerate(("C701", "C702", "C703")):
        p = (45.72 + 5 * k * G, y)
        W(a, p)
        down(cap, *p)
        a = p
    u = chip("U7", 116.84, y, pin="IN")
    f = (a[0] + 5 * G, y)
    W(a, f)
    flag("V6_S", *f)
    d = (f[0] + 4 * G, y)
    W(f, d)
    W(d, xy(u, "IN"))
    ov, en, flt, o = (xy(u, p) for p in ("OVLO", "EN/UVLO", "FLT", "OUT"))
    m = (d[0], ov[1])                                                    # the overvoltage trip: a divider of what comes in
    t, b = V("R702", d[0], (y + ov[1]) / 2, text="left")
    W(d, t)
    W(b, m)
    W(m, ov)
    down("R703", *m, text="left")
    tag(m[0] + G, m[1], "U7_OVLO", size=0.8)
    # what its limit, its ramp and its patience are set by
    for pin, part, name in (("ILM", "R701", "U7_ILM"), ("DVDT", "C704", "U7_DVDT"), ("ITIMER", "C705", "U7_ITIMER")):
        q = xy(u, pin)
        down(part, *q, drop=1.5 * G)
        if pin == "ILM":
            tee(q[0], q[1] + 1.27)
            W((q[0], q[1] + 1.27), (q[0] - 2 * G, q[1] + 1.27))
            port(q[0] - 2 * G, q[1] + 1.27, name, face="left", shape="output", size=1.0)
        else:
            side_tag(q[0], q[1] + 1.27, name)
    finish(u, skip=["EN/UVLO", "FLT", "OUT"])
    # the FPGA below it, the connector beside that, and between them nothing but wires
    y0 = 149.86
    p = fpga_unit("the head", 170.18, y0, pin="SCK")
    j = chip("J2", 243.84, y0, pin="SCK")
    for k, net in enumerate(HEAD_LINES + HEAD_BACK):
        a, b = xy(p, net), xy(j, net)
        W(a, b)
        tag(a[0] + 0.5 * G, a[1], net, size=0.8)
        if net in HEAD_BACK:
            down("R7%d1" % (HEAD_BACK.index(net) + 2 - 1), a[0] + 12 * G, a[1], drop=0)
    # on, and what is wrong
    a = xy(p, "HEAD_EN")
    xe = a[0] - 5.5 * G
    W(a, (xe, a[1]), (xe, en[1]), en)
    tag(xe + G, en[1], "HEAD_EN", size=0.8)
    down("R704", xe, a[1])
    b = xy(p, "HEAD_FLT")
    xf, yf = b[0] - 1.5 * G, y0 - 7 * G
    W(b, (xf, b[1]), (xf, yf), (flt[0] + 3 * G, yf), (flt[0] + 3 * G, flt[1]), flt)
    up("R705", flt[0] + 3 * G, flt[1])
    side_tag(flt[0] + 3 * G, flt[1] + 5 * G, "HEAD_FLT")
    # 6 V to the connector
    vs = [xy(j, n) for n in ("37", "38", "39")]
    yb = vs[0][1] - 2 * G
    bar(vs, yb, vertical=False)
    v = (vs[0][0], y)
    W(o, v)
    W(v, (v[0], yb))
    flag("V6H", *v)
    down("C706", v[0] - 8 * G, y)
    # the battery itself, through a small fuse that comes back
    q = xy(j, "V12")
    k = (q[0], q[1] - 4 * G)
    W(q, k)
    tag(k[0] + 0.5 * G, k[1], "VBAT_H", size=0.8)
    e = ser("F2", *k, lead=6 * G, text="below")
    W(e, (e[0] + G, e[1]))
    flag("VBAT", e[0] + G, e[1])
    grounds(j, [str(n) for n, s in sorted(circuit.H.HEADER.items()) if s == "GND"])
    finish(p)
    finish(j, shapes={"CLKP": "output", "CLKN": "output"})
    x = xy(j, "CLKP")[0] + 9 * G
    yy = xy(j, "1")[1]
    sig(x, yy, "ECHOES, FOUR PAIRS\nEach leg 50 ohm behind 3.3 nF, about 0 V. A converter for each receiver", cols=36)
    sig(x, xy(j, "CLKP")[1] - G, "THE HEAD OWNS THE CLOCK\n50 MHz, LVDS; 100 ohm at the fan-out ends it", cols=36)
    sig(v[0] - 24 * G, y + 6 * G, "TO THE HEAD\n5.79 to 6.29 V: 0.8 A with the amplifier asleep, 1.5 A with 250 mW sent, 2 A at most (budget)", cols=34)
    sig(185.42, 134.62, "3.3 V LOGIC\nthe nine orders: 330 ohm in series, 10 k to ground, on the head", cols=26)
    sch.SIZE = 1.5
    why(284.48, 48.26, "WHY THE HEAD HAS A SWITCH\n"
        "- Nothing there is alive until the FPGA says so: a transmitter should not wake by itself.\n"
        "- A short on the head does not take this board down with it, and this board can say what happened.\n"
        "- The head stands 7.0 V. Over 6.4 to 6.9 V the switch opens, whatever the converter does.", cols=70)
    note(284.48, 81.28, "U7, TPS259470. Limit 2.5 A (3334 / 1.33 k). 3.3 nF makes the 6 V rise in 10 ms, 27 at the slowest; 2.2 nF lets a short peak pass. "
         "FB1 keeps the converter's edges from the head, and the capacitors behind it feed the amplifier's steps.", cols=70)
    note(195.58, 97.79, "ILM is also a meter: its voltage follows the head's current, and the monitor reads it.", cols=44)
    warn(284.48, 101.6, "AFTER AN OVERVOLTAGE IT RAISES NO FLAG\nand may stay open until the FPGA takes HEAD_EN low and lifts it again. Nothing does that by itself: the host sees the head's clock gone and has to ask.", cols=70)
    warn(17.78, 134.62, "HEAD_EN FIRST, THE REST 30 ms LATER\nA chip with no supply takes no voltage at its inputs. So no line to the head goes high before the head is up. The rule is kept in logic "
         "(gateware/rtl/house.v waits, core.v opens the lines).", cols=46)
    why(17.78, 168.91, "WHY 10 k AND 100 k TO GROUND\nUntil the FPGA is configured it drives nothing. 10 k holds the head off. With the head off its three answers float: 100 k holds those.", cols=46)
    why(17.78, 200.66, "WHY SDA AND SCL ARE LIFTED ON THE HEAD\nThe bus is alive when the head is, and dead with it.", cols=46)
    why(17.78, 223.52, "WHY WIRES AND NOT NAMES\nEvery line here is drawn from the FPGA's ball to the connector's pin: the way to follow it is with a finger.", cols=46)
    warn(x, 182.88, "PIN 40 IS THE BATTERY, ALWAYS LIVE\nUp to 25 V, for the head's tuning voltage: 5 mA, never over 10. F2 holds 50 mA and opens over 150; cold again, it closes.", cols=36)
