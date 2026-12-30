#!/usr/bin/env python3
"""The way out for the numbers: gigabit Ethernet to the recorder."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "Ethernet to the recorder"
SAYS = "A gigabit to the Raspberry Pi: the transceiver that works on ECP5-2ADC-2DAC, and a jack with its transformers inside."


def draw(c):
    title(20.32, 20.32, "Ethernet: what the radar heard leaves here, thinned out by the FPGA, at a gigabit")
    y = 106.68
    section(64.77, 43.18, 264.16, 88.26, "ITS SUPPLIES", "3.3 V in, 1.0 V from a converter in U40")
    section(15.24, 89.53, 138.43, 246.38, "FOUR BITS ON EACH EDGE", "RGMII, 125 MHz")
    section(140.97, 89.53, 264.16, 246.38, "BITS TO WIRES AND BACK", low=True)
    section(266.7, 89.53, 403.86, 201.93, "THE JACK", "with its transformers inside")
    section(266.7, 204.47, 403.86, 250.19, "READ ONCE, AS ITS RESET LIFTS")
    f = fpga_unit("Ethernet", 60.96, y, pin="ETH_TXC")
    u = chip("U40", 147.32, y, pin="TXC")
    x0 = xy(f, "ETH_TXC")[0]
    for s in ("TXC", "TXCTL", "TXD0", "TXD1", "TXD2", "TXD3", "RXC", "RXCTL", "RXD0", "RXD1", "RXD2", "RXD3"):
        a, b = xy(f, "ETH_" + s), xy(u, s)
        assert abs(a[1] - b[1]) < 0.01, s
        near = 5 * G if s[0] == "T" else 17 * G                          # the resistor stands at the end that drives
        e = ser(one("ETH_" + s, "PHY_" + s), *a, lead=near, text="inline", fsize=0.9)
        W(e, b)
        tag(a[0] + 0.5 * G, a[1], "ETH_" + s, size=0.8)
        tag((e[0] + 0.5 * G) if s[0] == "T" else (e[0] + 0.3 * G), a[1], "PHY_" + s, size=0.8)
    for s, part in (("MDC", None), ("MDIO", "R4021"), ("INT", "R4022"), ("RST", "R4031")):
        a, b = xy(f, "ETH_" + s), xy(u, {"INT": "INTB", "RST": "PHYRSTB"}.get(s, s))
        if s == "RST":                                                   # 330 ohm at the FPGA's end, before the capacitor
            e = ser("R4037", *a, lead=5 * G, text="inline", fsize=0.9)
            W(e, b)
            tag(e[0] + 0.3 * G, a[1], "PHYRSTB", size=0.8)
        else:
            W(a, b)
        tag(a[0] + 0.5 * G, a[1], "ETH_" + s, size=0.8)
        if part:
            up(part, a[0] + 14 * G, a[1], rise=0)
    down("C4031", a[0] + 20 * G, a[1], drop=0)
    # to the jack
    j = chip("J3", 281.94, y, pin="MDI0+")
    for k in range(4):
        for s, t in (("+", "P"), ("-", "N")):
            a, b = xy(u, "MDI%d%s" % (k, s)), xy(j, "MDI%d%s" % (k, s))
            assert abs(a[1] - b[1]) < 0.01
            W(a, b)
            tag(a[0] + 0.5 * G, a[1], "MDI%d%s" % (k, t), size=0.8)
    for pin, rest, ser_, end, net in (("LED1", "R4033", "R4035", "LEDG_A", "J3_G"), ("LED2", "R4034", "R4036", "LEDY_A", "J3_Y")):
        a, b = xy(u, pin), xy(j, end)
        assert abs(a[1] - b[1]) < 0.01
        n = (a[0] + 7 * G, a[1])
        W(a, n)
        down(rest, *n, drop=0)
        e = ser(ser_, *n, lead=5 * G, text="inline")
        W(e, b)
        tag(a[0] + 0.5 * G, a[1], "ETH_" + pin, size=0.8)
        tag(e[0] + 0.5 * G, a[1], net, size=0.8)
    a = xy(u, "LED0")
    n = (a[0] + 16 * G, a[1])
    W(a, n)
    tag(a[0] + 0.5 * G, a[1], "ETH_LED0", size=0.8)
    up("R4026", *n, rise=0)
    q = xy(j, "TCT")
    W(q, (q[0] - 4 * G, q[1]))
    tag(q[0] - 3 * G, q[1], "J3_CT", size=0.8)
    down("C4051", q[0] - 4 * G, q[1], drop=0)
    grounds(j, ["10", "SH"])
    finish(j)
    finish(f)
    # its supplies: 3.3 V behind a bead, 3.3 V for the lines to the FPGA, and 1.0 V that it makes itself, with a coil
    yb = decouple(u, ["11", "40", "29"], ["C4012", "C4013", "C4014", "C4011"], side=-1, first=5 * G, rise=7 * G)
    e = ser("FB40", xy(u, "11")[0] - 21 * G, yb, dx=-1, lead=0, text="below")
    W((xy(u, "11")[0] - 17 * G, yb), (xy(u, "11")[0] - 21 * G, yb))
    flag("3V3", *e)
    decouple(u, ["28"], ["C4021"], side=-1, first=6 * G, rise=15 * G)
    pins = ["3", "8", "38", "21"]
    y1 = decouple(u, pins, ["C4002", "C4003", "C4004", "C4005", "C4001"], side=1, first=7 * G, rise=7 * G)
    q = xy(u, "REG_OUT")
    yt = y1 - 6 * G
    W(q, (q[0], yt))
    side_tag(q[0], yt + 2 * G, "U40_SW")
    x1 = xy(u, "21")[0] + 3 * G                                          # the coil's far end comes down on the bar
    e = ser("L40", q[0], yt, lead=2 * G, text="inline")
    W(e, (x1, yt), (x1, y1))
    tee(x1, y1)
    q = xy(u, "RSET")
    down("R4032", *q, text="left")
    side_tag(q[0], q[1] + 1.27, "U40_RSET", right=False)
    # its crystal
    a, b = xy(u, "XTAL_IN"), xy(u, "XTAL_OUT")
    cr = chip("Y2", a[0] + 7 * G, (a[1] + b[1]) / 2, rot=270, mirror="y", ref_at=(a[0] + 5.2 * G, a[1] + 4.8), val_at=(a[0] + 5.2 * G, a[1] + 7.0), justify="right")
    for net, q, part, how in (("Y2_A", a, "C4041", "inline"), ("Y2_B", b, "C4042", "below")):
        p = [cr.pin(n_) for n_ in "13" if abs(cr.pin(n_)[1] - q[1]) < 0.01][0]
        W(q, p)
        tag(q[0] + 0.5 * G, q[1], net, size=0.8, up=net == "Y2_A")
        e = ser(part, *p, lead=3 * G, text=how)
        gnd(e[0], e[1], rot=90)
        J(*p)
    for pin in ("2", "4"):
        p = cr.pin(pin)
        W(p, (p[0] + G, p[1]))
        gnd(p[0] + G, p[1], rot=90)
    finish(u)
    # what it reads on its receive lines when its reset lifts
    xs, ys = 292.1, 213.36
    for k, (net, part, what) in enumerate((("PHY_RXD0", "R4023", ("receive clock", "2 ns late")), ("PHY_RXD1", "R4024", ("transmit clock", "2 ns late")), ("PHY_RXD3", "R4025", ("address 1", "")))):
        x = xs + 13 * G * k
        port(x - 2 * G, ys + 5 * G, net, face="left", size=1.0)
        W((x - 2 * G, ys + 5 * G), (x, ys + 5 * G))
        up(part, x, ys + 5 * G, rise=0)
        for i, w_ in enumerate(what):
            if w_:
                word(x - 7 * G, ys + (6.6 + 0.9 * i) * G, w_)
    sig(97.79, 92.71, "3.3 V LOGIC\na gigabit a second each way", cols=30)
    sig(212.09, 92.71, "FOUR PAIRS, 100 ohm EACH\n125 million symbols a second on every one, both ways at once", cols=36)
    note(205.74, 220.98, "U40, RTL8211F, as on ECP5-2ADC-2DAC, where it runs.\n- LED0 high, LED1 and LED2 low at its reset: its lines to the FPGA run from 3.3 V.\n- Its sheet asks 10 ms of reset. 4.7 k and 4.7 uF make some 20; then the FPGA makes 20 more. 330 ohm lets its pin empty that capacitor gently.", cols=44)
    note(335.28, 157.48, "J3, HR911130A. A transformer in each pair: no wire of a pair joins the two ends. Ground at C4051 takes what both wires of a pair have in common.", cols=50)
    warn(207.01, 48.26, "THIS CONVERTER KEEPS NO CLOCK OF OURS\nIts ripple does not go with the average sweep: the first suspect for a line among the echoes.", cols=42)
    warn(335.28, 181.61, "NOT PROVEN YET\nIts 14 pins are read, twice, from its maker's drawing. No board of ours has used it: try one in the bare board first.\nIts green lamp says 100 Mb/s, its yellow 1000: at full speed the green stays dark.", cols=50)
    why(320.04, 99.06, "WHY A JACK WITH TRANSFORMERS\nA separate one takes as much room again.", cols=60)
    why(269.24, 236.22, "WHY THE CHIP DELAYS BOTH CLOCKS BY 2 ns\nThe edge of the clock then stands in the middle of the data, and the tracks need not be drawn longer for it.", cols=78)
    why(17.78, 251.46, "WHY 22 ohm IN EVERY LINE, AT THE END THAT DRIVES\n"
        "An edge that leaves on a 50 ohm track meets nothing at its end, comes back, and would run up and down. The resistance of the driver and these 22 ohm together come near the track's 50: what comes back is swallowed on arrival.", cols=80, size=1.7)
    why(269.24, 45.72, "WHY ETHERNET AND NOT USB OR A CARD ON THIS BOARD\n"
        "26 megabytes a second, as long as the flight lasts. Any computer records that from a cable: a laptop on the bench, a Raspberry Pi in the air. And the transformers keep "
        "the noise on the computer's ground off the pairs.", cols=76, size=1.7)
