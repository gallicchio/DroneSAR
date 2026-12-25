#!/usr/bin/env python3
"""The USB cable: JTAG for the FPGA and a serial line."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "USB: programming and a serial line"
SAYS = "One cable to load the FPGA and to talk to it on the bench. It feeds nothing here, and with no cable the chip stays in reset, off the JTAG lines."


def draw(c):
    title(20.32, 20.32, "USB, for the bench: it programs the FPGA and carries a serial line; in flight, with no cable, it sleeps")
    y = 81.28
    j = chip("J4", 58.42, y, pin="A6")
    d = chip("D5", 96.52, y, pin="B1")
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
    e = ser("R5101", *q, dx=-1, lead=10 * G, text="inline")
    tag(q[0] - 3 * G, q[1], "EE_DO", size=0.8)
    up("R5102", q[0] - 7 * G, q[1], rise=0)
    x = e[0] - 2 * G
    W(e, (x, q[1]), (x, xy(m, "DI")[1]))
    tee(x, xy(m, "DI")[1])
    decouple(m, ["VCC"], ["C5101"], side=1, first=5 * G)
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
    sig(81.28, y - 12 * G, "VBUS, 4.4 to 5.5 V: used for the reset and nothing else", cols=30)
    sig(121.92, y + 6 * G, "480 Mb/s, 90 ohm between the two", cols=20)
    sig(276.86, y, "JTAG, 3.3 V, to the FPGA (its own sheet) and J7", cols=24)
    note(20.32, 175.26, "J4, USB-C. 5.1 k from each CC pin to ground asks for 5 V, whichever way the plug is turned. The board takes its power from the battery alone.", cols=46)
    note(76.2, 198.12, "FT2232H: channel A is JTAG, channel B the serial line.\n"
         "- USB_RST comes from the cable: 4.7 k over 10 k makes 3.4 V of its 5. No cable, no reset lifted: the chip lets go of TCK, TMS and TDI, and a programmer on J7 has them.\n"
         "- VPHY and VPLL are 3.3 V pins. On 1.8 V, the core's supply, the chip never attaches.\n"
         "- 12 k on REF sets the size of the USB signal.", cols=66)
    note(248.92, 210.82, "93LC56B keeps the chip's name and which channel does what. DO and DI share one line, so 2.2 k stands between them: the chip can win over the memory. R5102 lifts DO itself: behind the 2.2 k a zero would not come under the 0.8 V that the chip asks for.", cols=60)
