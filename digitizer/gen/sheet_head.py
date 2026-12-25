#!/usr/bin/env python3
"""The head's forty pins: its 6 V behind a switch, the FPGA's lines to it, its echoes and its clock."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the head's connector and its supply"
SAYS = "Forty pins to the radio head. Its 6 V comes on when the FPGA asks, with a limit of 2.5 A; its control lines, echoes and clock."


def draw(c):
    title(20.32, 20.32, "The head: dark until the FPGA switches its 6 V on, and every line named here is a wire to one pin of the connector")
    y = 58.42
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
    finish(j, shapes={"CLKP": "input", "CLKN": "input"})
    x = xy(j, "CLKP")[0] + 9 * G
    yy = xy(j, "1")[1]
    sig(x, yy, "Echoes, four pairs: each leg is 50 ohm behind 3.3 nF, about 0 V. To the two converters, one receiver each.", cols=28)
    sig(x, xy(j, "CLKP")[1] - G, "50 MHz, LVDS: the head owns the clock. 100 ohm at the fan-out ends it.", cols=28)
    sig(v[0] - 20 * G, y + 7 * G, "5.85 to 6.27 V, 0.8 A with the amplifier asleep, 1.5 A with 250 mW sent, 2 A at most (budget)", cols=30)
    sig(xy(p, "SCK")[0] + 6 * G, y0 - 9 * G, "3.3 V logic. On the head each line it takes has 330 ohm in series and 10 k to ground; SDA and SCL are open drain, with their pull-ups there.", cols=30)
    note(20.32, 127.0, "TPS259470, a switch with a current limit: nothing on the head is alive until the FPGA says so, and a short there does not take this board "
         "down with it.\n"
         "- Limit 2.5 A (3334 / 1.33 k).\n- Off above 6.4 to 6.9 V: the head stands 7.0. It then waits for less than 6.0 V and raises no flag, so the FPGA must take HEAD_EN low and lift it again.\n- 3.3 nF makes the 6 V rise in 10 ms, 27 at the slowest; 2.2 nF lets a short peak pass.\n"
         "- 10 k holds HEAD_EN low while the FPGA is not configured.\n"
         "- FB1 keeps the converter's edges from the head; the capacitors after it feed the amplifier's steps.", cols=46)
    note(20.32, 210.82, "Rules for the FPGA's design (docs/HEAD_INTERFACE.md): HEAD_EN first, and only 30 ms later may a line to the head go high, since a chip without supply "
         "takes no voltage at its inputs. SDA and SCL are lifted on the head. With the head off, 100 k holds the three lines that come back.", cols=46)
    note(x - 9 * G, k[1] - 13 * G, "Pin 40 is the battery itself, for the head's tuning supply: 5 to 10 mA. It is live whenever the battery is. F2 holds 50 mA and opens above 150: a short to the pin next to it heats F2, and it comes back when it is cold.", cols=40)
