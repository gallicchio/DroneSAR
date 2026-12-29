#!/usr/bin/env python3
"""What the two converters share: the clock, the serial port, the common mode and the drivers' supply."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "one clock, and what the converters share"
SAYS = "The head's 50 MHz, copied to both converters and the FPGA; the converters' serial port, the drivers' 1.07 V and their supply."


def draw(c):
    title(20.32, 20.32, "One clock: what samples and what counts run from the head's 50 MHz, so that every sample has a fixed place in the sweep")
    x, y = 45.72, 73.66
    section(15.24, 43.18, 205.74, 187.96, "ONE CLOCK IN, FOUR ALIKE OUT")
    section(208.28, 43.18, 403.86, 187.96, "THE FPGA COUNTS BY IT", "and commands the converters")
    section(160.02, 190.5, 222.25, 248.92, "THE MIDDLE VOLTAGE")
    section(224.79, 190.5, 297.18, 248.92, "THE DRIVERS' SUPPLY")
    u = chip("U20", 134.62, y, pin="INP0")
    p, n = xy(u, "INP0"), xy(u, "INN0")
    for net, q in (("CLKP", p), ("CLKN", n)):
        port(x, q[1], net, face="left", shape="input")
        W((x, q[1]), q)
    xr = p[0] - 12 * G
    V("R2001", xr, (p[1] + n[1]) / 2, text="left")
    for q in (p, n):
        W((xr, q[1]), (xr, (p[1] + n[1]) / 2 + (3.81 if q is n else -3.81)))
    # its supply, behind a bead
    yb = decouple(u, ["VCC"], ["C2002", "C2003", "C2001"], side=-1, rise=4 * G)
    e = ser("FB20", xy(u, "VCC")[0] - 12 * G, yb, dx=-1, lead=4 * G, text="below")
    flag("2V5", *e)
    grounds(u, ["1", "17"])
    # out: the FPGA's copy, across to its unit
    f = fpga_unit("clock and the converters' port", 266.7, xy(u, "OUTP2")[1], pin="CLK50P")
    for net, pin in (("CLK50P", "OUTP2"), ("CLK50N", "OUTN2")):
        W(xy(u, pin), xy(f, net))
        tag(xy(u, pin)[0] + 0.5 * G, xy(u, pin)[1], net, size=0.8, up=net[-1] == "P")
    a, b = xy(f, "CLK50P"), xy(f, "CLK50N")
    xr = a[0] - 4 * G
    V("R2006", xr, (a[1] + b[1]) / 2, text="left")
    for q in (a, b):
        W((xr, q[1]), (xr, (a[1] + b[1]) / 2 + (3.81 if q is b else -3.81)))
    for k, t in ((0, "A"), (1, "B")):
        for s, l in (("P", "P"), ("N", "N")):
            q = xy(u, "OUT%s%d" % (s, k))
            W(q, (q[0] + 2 * G, q[1]))
            port(q[0] + 2 * G, q[1], "CK%s_%s" % (t, l), shape="output", size=1.0)
        word(q[0] + 6.8 * G, q[1] - 1.5, "to receiver %d" % (k + 1))
    # the bench's clock and the choice between the two, back from the FPGA
    y1, y2 = 149.86, 167.64
    q, r = xy(f, "TEST_CLK"), xy(u, "INP1")
    xa = q[0] - 5 * G
    e = (r[0] - 9 * G, y1)
    W(q, (xa, q[1]), (xa, y1), (e[0] + 14 * G, y1))
    tag(q[0] - 4 * G, q[1], "TEST_CLK", size=0.8)
    z = ser("R2004", e[0] + 14 * G, y1, dx=-1, lead=0, text="inline")
    W(z, e)
    W(e, (e[0], r[1]), r)
    tag(e[0] + 4 * G, r[1], "TEST_CLK_D", size=0.8)
    down("R2005", *e, text="left")
    q, r = xy(f, "CLK_SEL"), xy(u, "IN_SEL")
    xa = q[0] - 2 * G
    e = (r[0] - 14 * G, y2)
    W(q, (xa, q[1]), (xa, y2), (e[0] + 14 * G, y2))
    tag(xa - 9 * G, y2, "CLK_SEL", size=0.8)
    z = ser("R2002", e[0] + 14 * G, y2, dx=-1, lead=0, text="inline")
    W(z, e)
    W(e, (e[0], r[1]), r)
    tag(e[0] + 4 * G, r[1], "U20_SEL", size=0.8)
    down("R2003", *e, text="left")
    # the second input's other leg: its own reference
    q, r = xy(u, "INN1"), xy(u, "VAC_REF")
    m = (q[0] - 5.5 * G, q[1])
    W(q, m)
    W(r, (m[0], r[1]), m)
    down("C2004", m[0], r[1], drop=G, text="left")
    tag(q[0] - 2.6 * G, q[1], "U20_VREF", size=0.8)
    # the converters' port and the drivers' enable
    for net in ("ADC_SCLK", "ADC_SDIO", "ADC_CSA", "ADC_CSB"):
        q = xy(f, net)
        W(q, (q[0] + 2 * G, q[1]))
        port(q[0] + 2 * G, q[1], net, shape="bidirectional" if net == "ADC_SDIO" else "output", size=1.0)
    q = xy(f, "DRV_EN")
    m = (q[0] + 4 * G, q[1])
    W(q, m)
    down("R3003", *m)
    W(m, (m[0] + 7 * G, m[1]))
    port(m[0] + 7 * G, m[1], "DRV_EN", shape="output", size=1.0)
    finish(f)
    finish(u)
    # the common mode and the drivers' supply
    y = 220.98
    flag("1V8A", 172.72, y - 5.5 * G)
    t, b = V("R3001", 172.72, y - 3 * G)
    W((172.72, y - 5.5 * G), t)
    m = (172.72, y)
    W(b, m)
    down("R3002", *m)
    k = (m[0] + 6 * G, y)
    W(m, k)
    down("C3002", *k)
    W(k, (k[0] + 6 * G, y))
    port(k[0] + 6 * G, y, "VOCM", shape="output")
    flag("3V3", 233.68, y)
    e = ser("FB30", 233.68, y, lead=G, text="below")
    m = (e[0] + 6 * G, y)
    W(e, m)
    down("C3001", *m)
    W(m, (m[0] + 5 * G, y))
    flag("3V3_DRV", m[0] + 5 * G, y)
    # words
    sig(24.13, 88.9, "FROM THE HEAD\n50 MHz, LVDS: 0.35 V about 1.2 V, on 100 ohm", cols=26)
    sig(210.82, 53.34, "THE SAME 50 MHz\nwhat the FPGA counts by", cols=24)
    why(24.13, 53.34, "WHY A CHIP BETWEEN\nEach converter needs the clock clean to some ten picoseconds, on a line that ends in it alone.", cols=30)
    note(17.78, 116.84, "U20, CDCLVD1204: two inputs, four outputs.\n- IN_SEL low is the head's clock.\n- 120 over 240 ohm brings the FPGA's 3.3 V down to 2.2, 1.2 k over 2.7 k to 2.3: "
         "its inputs may not pass its 2.5 V supply.\n- The second input is one wire, so its other leg rests on the chip's own reference.", cols=38)
    why(121.92, 154.94, "WHY A SECOND CLOCK, FROM THE FPGA\nSo that the board can be tried with no head on it. In use it is off.", cols=58)
    note(266.7, 121.92, "The FPGA ends its pair outside, in R2006: its own termination wants a bank at 2.5 V, and this one is at 1.8 V for the converters.", cols=60)
    note(266.7, 139.7, "SCLK and SDIO go to both converters, and each has a select of its own.", cols=60)
    warn(320.04, 139.7, "DRV_EN LOW IS OFF\nThe drivers must not push into converters that have no supply. R3003 holds them off until the FPGA runs.", cols=44)
    warn(266.7, 160.02, "THE SERIAL PORT IS SILENT WHILE RECORDING\nIts edges would be in the samples.", cols=50)
    sig(162.56, 238.76, "VOCM, 1.07 V: over the drivers' least of 1.0 V, within the converters' 0.5 to 1.3.", cols=44, size=1.27)
    note(227.33, 238.76, "A bead between the drivers and the logic's 3.3 V.", cols=40)
    why(17.78, 193.04, "WHY THE CONVERTERS NEVER GET THEIR CLOCK FROM THE FPGA\n"
        "A sample taken a little late is a sample of a little later signal. An FPGA's own clocks tremble by tens of picoseconds with whatever its logic is doing, and that tremble would be written into every sample. "
        "So the crystal on the head goes to the converters by way of one quiet chip, and the FPGA only listens to it.", cols=80, size=1.7)
    why(17.78, 233.68, "WHY THE HEAD'S CRYSTAL AND NOT ONE OF OUR OWN\n"
        "The same crystal makes the sweep. So sample 1,000 is always the same place in the sweep, and two sweeps can be added number by number. Two crystals would drift apart by parts in a million, "
        "and the image is made of phases.", cols=80, size=1.7)
