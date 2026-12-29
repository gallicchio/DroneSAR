#!/usr/bin/env python3
"""The USB cable: JTAG for the FPGA and a serial line."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "USB: programming and a serial line"
SAYS = "One cable to load the FPGA and to talk to it on the bench. It feeds nothing here, and with no cable the chip stays in reset, off the JTAG lines."


def draw(c):
    title(20.32, 20.32, "USB, for the bench: it programs the FPGA and carries a serial line; in flight, with no cable, it sleeps")
    y = 96.52
    section(15.24, 43.18, 125.73, 227.33, "THE CABLE", "plug  ->  spark guard")
    section(128.27, 43.18, 273.05, 227.33, "USB  ->  JTAG AND A SERIAL LINE")
    section(275.59, 43.18, 403.86, 138.43, "THE FPGA'S END")
    section(275.59, 139.7, 403.86, 227.33, "ITS NAME AND ITS SETTINGS", low=True)
    j = chip("J4", 55.88, y, pin="A6")
    d = chip("D5", 88.9, y, pin="B1")
    u = chip("U50", 175.26, y, pin="DP")
    # the pair: each of the connector's two rows, the protector, the chip
    for (a, b), net, pin, pout, out, end, s in ((("A6", "B6"), "USB_JP", "B1", "B2", "USB_DP", "DP", 0), (("B7", "A7"), "USB_JM", "A1", "A2", "USB_DM", "DM", 1)):
        p, q = xy(j, a), xy(j, b)
        t = xy(d, pin)
        assert abs(p[1] - t[1]) < 0.01, (net, p, t)
        x = p[0] + 2 * G
        W(p, (x, p[1]), t)
        W(q, (x, q[1]), (x, p[1]))
        tee(x, p[1])
        tag(x + 2 * G, p[1], net, size=0.8, up=not s)
        W(xy(d, pout), xy(u, end))
        tag(xy(d, pout)[0] + 2 * G, xy(d, pout)[1], out, size=0.8, up=not s)
    v = [xy(j, n) for n in ("A4", "A9", "B4", "B9")]
    xv = v[0][0] + 2 * G
    bar(v, xv, vertical=True)
    W((xv, v[0][1]), (xv, v[0][1] - 3 * G), (xv + 4 * G, v[0][1] - 3 * G))
    flag("VBUS", xv, v[0][1] - 3 * G)
    down("C5201", xv + 4 * G, v[0][1] - 3 * G, drop=0)
    for pin, net, part in (("A5", "CC1", "R5201"), ("B5", "CC2", "R5202")):
        q = xy(j, pin)
        e = (q[0] + 4 * G, q[1])
        W(q, e)
        down(part, *e, drop=0)
        tag(q[0] + 0.5 * G, q[1], net, size=0.8)
    grounds(j, ["A1", "A12", "B1", "B12", "SH"])
    finish(j)
    finish(d)
    # its reset, from the cable's own 5 V
    q = xy(u, "RESET")
    n = (q[0] - 10 * G, q[1])
    W(q, n)
    up("R5006", *n, rise=0)
    down("R5007", *n)
    J(*n)
    tag(q[0] - 7 * G, q[1], "USB_RST", size=0.8)
    q = xy(u, "REF")
    W(q, (q[0] - 4 * G, q[1]))
    down("R5005", q[0] - 4 * G, q[1], drop=0)
    tag(q[0] - 3 * G, q[1], "U50_REF", size=0.8)
    a, b = xy(u, "OSCI"), xy(u, "OSCO")
    cr = chip("Y3", a[0] - 6 * G, (a[1] + b[1]) / 2, rot=270, ref_at=(a[0] - 4.2 * G, a[1] + 4.8), val_at=(a[0] - 4.2 * G, a[1] + 7.0), justify="left")
    for pin, q, part in (("1", a, "C5031"), ("3", b, "C5032")):
        p = cr.pin(pin)
        assert abs(p[1] - q[1]) < 0.01
        W(q, p)
        tag(q[0] - 3 * G, q[1], netof("Y3", pin), size=0.8, up=pin == "1")
        e = ser(part, *p, dx=-1, lead=3 * G, text="inline" if pin == "1" else "below")
        gnd(e[0], e[1], rot=270)
        J(*p)
    for pin in ("2", "4"):                                               # its case
        p = cr.pin(pin)
        W(p, (p[0] - G, p[1]))
        gnd(p[0] - G, p[1], rot=270)
    # right side: JTAG, the serial line, its settings
    for net, part in (("TCK", "R5001"), ("TDI", "R5002"), ("TMS", "R5003"), ("TDO", "R5004")):
        q = xy(u, net)
        tag(q[0] + 0.5 * G, q[1], "FT_" + net, size=0.8)
        e = ser(part, *q, lead=5 * G, text="inline")
        W(e, (e[0] + 3 * G, e[1]))
        port(e[0] + 3 * G, e[1], net, shape="input" if net == "TDO" else "output")
    f = fpga_unit("the serial line", 304.8, xy(u, "TXD")[1], pin="UART_TXD")
    for s in ("TXD", "RXD", "RTS"):
        W(xy(u, s), xy(f, "UART_" + s))
        tag(xy(u, s)[0] + 0.5 * G, xy(u, s)[1], "UART_" + s, size=0.8)
    m = chip("U51", 304.8, xy(u, "EEDATA")[1], pin="DI")
    for k, (pin, net, end, part) in enumerate((("EEDATA", "EE_DATA", "DI", None), ("EECLK", "EE_CLK", "CLK", "R5103"), ("EECS", "EE_CS", "CS", "R5104"))):
        q = xy(u, pin)
        W(q, xy(m, end))
        tag(q[0] + 0.5 * G, q[1], net, size=0.8)
        if part:
            up(part, q[0] + 8 * G, q[1], rise=0)
    q = xy(m, "DO")
    e = ser("R5101", *q, dx=-1, lead=8 * G, text="inline")
    tag(q[0] - 3 * G, q[1], "EE_DO", size=0.8)
    up("R5102", q[0] - 6 * G, q[1], rise=0)
    x = e[0] - 2 * G
    W(e, (x, q[1]), (x, xy(m, "DI")[1]))
    tee(x, xy(m, "DI")[1])
    decouple(m, ["VCC"], ["C5101"], side=1, first=5 * G, rise=2 * G)
    finish(m)
    finish(f)
    # its supplies: 3.3 V, the same behind a bead for what is analog in it, and 1.8 V that it makes for itself
    yb = decouple(u, ["4", "9"], ["C5012", "C5013", "C5011"], side=-1, first=6 * G, rise=4 * G)
    e = ser("FB50", xy(u, "4")[0] - 18 * G, yb, dx=-1, lead=0, text="below")
    W((xy(u, "4")[0] - 14 * G, yb), (xy(u, "4")[0] - 18 * G, yb))
    flag("3V3", *e)
    decouple(u, ["50", "20", "31", "42", "56"], ["C5022", "C5023", "C5024", "C5025", "C5021"], side=1, rise=11 * G)
    decouple(u, ["49", "12", "37", "64"], ["C5002", "C5003", "C5004", "C5001"], side=1, first=5 * G, rise=3 * G)
    grounds(u, [str(k) for k in (1, 5, 10, 11, 15, 25, 35, 47, 51)])
    finish(u)
    sig(78.74, 58.42, "VBUS\n4.4 to 5.5 V: it lifts the reset, and nothing here runs from it", cols=28)
    sig(78.74, 121.92, "480 Mb/s\n90 ohm between the two", cols=22)
    sig(278.13, 58.42, "JTAG, 3.3 V\nto the FPGA (its own sheet) and J7", cols=30)
    note(17.78, 160.02, "J4, USB-C. 5.1 k from each CC pin to ground asks for 5 V, whichever way the plug is turned.", cols=50)
    why(17.78, 177.8, "WHY USB DOES NOT FEED THE BOARD\nThe radar at work takes 14 W and a plain port gives 2.5. And two supplies on one board want something that decides between them. The battery's plug is the only way in, on the bench too.", cols=50)
    why(17.78, 204.47, "WHY D5\nA finger that touches the plug first can carry some kilovolts. D5 takes it to ground before the chip sees it.", cols=50)
    note(130.81, 180.34, "U50, FT2232H: channel A is JTAG, channel B the serial line.\n- VPHY and VPLL want 3.3 V.\n- 12 k on REF sets the size of the USB signal.", cols=34)
    why(226.06, 187.96, "WHY ITS RESET COMES FROM THE CABLE\n4.7 k over 10 k make 3.4 V of the cable's 5. No cable, no reset lifted: the chip lets go of TCK, TMS and TDI, and a programmer on J7 has them. With the cable in, the two would push against each other.", cols=36)
    note(278.13, 73.66, "The serial line is the way in when Ethernet is what does not work.", cols=38)
    note(332.74, 190.5, "U51, 93LC56B: who the chip is, and which channel does what.", cols=40)
    note(332.74, 205.74, "DO and DI share one line: behind 2.2 k the chip can win over the memory. R5102 lifts DO itself; behind the 2.2 k a zero would not come under the 0.8 V that the chip asks.", cols=46)
    why(17.78, 232.41, "WHY THREE THINGS HERE ARE NOT AS ON ECP5-2ADC-2DAC\n"
        "That board had three mistakes in this corner. Until it was mended its chip never attached, for two reasons: 1.8 V on pins that want 3.3, and D+ and D- exchanged. And the memory's pull-up stood on the wrong side of the 2.2 k, "
        "which nobody noticed until this board was reviewed. A board that has been used is the best reviewer of the next one.", cols=80, size=1.8)
