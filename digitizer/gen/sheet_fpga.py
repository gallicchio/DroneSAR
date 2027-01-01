#!/usr/bin/env python3
"""The FPGA by itself: how it is programmed, its own oscillator, its lamps and its spare pins."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the FPGA: memory, JTAG, lamps, spare pins"
SAYS = "An ECP5 with 44 k logic cells, its memory, JTAG, its own 25 MHz, four lamps and eight spare pins. Its other pins are on the sheets they serve."


def draw(c):
    title(20.32, 20.32, "The FPGA by itself: it reads its design from the memory at power-up, or takes one by JTAG")
    y = 62.23
    section(15.24, 40.64, 299.72, 175.26, "IT LOADS ITSELF", "memory  ->  FPGA;  or a programmer on J7")
    section(15.24, 176.53, 134.62, 271.78, "ITS OWN CLOCK")
    section(137.16, 176.53, 297.18, 271.78, "LAMPS, AND EIGHT PINS TO SPARE", low=True)
    j = chip("J7", 45.72, y, pin="TCK")
    f = fpga_unit("configuration", 137.16, y, pin="TCK")
    for k, net in enumerate(("TCK", "TMS", "TDI", "TDO")):
        a, b = xy(j, net), xy(f, net)
        W(a, b)
        tag(a[0] + 0.5 * G, a[1], net, size=0.8)
    down("R1009", 104.14, y, drop=0)
    for net, part in (("TMS", "R1004"), ("TDI", "R1005")):
        up(part, 119.38, xy(f, net)[1], rise=0)
    word(66.04, y - 1.5, "the USB chip drives these too, through 33 ohm, when its cable is in")
    for net, part in (("PROGRAMN", "R1001"), ("INITN", "R1002"), ("DONE", "R1003")):
        q = xy(f, net)
        e = (119.38, q[1])
        W(q, e)
        up(part, *e, rise=0)
        tag(q[0] - 4 * G, q[1], net, size=0.8)
    q = xy(f, "PROGRAMN")
    W((119.38, q[1]), (104.14, q[1]))
    down("C1050", 104.14, q[1], drop=0)
    # the memory
    u = chip("U11", 256.54, y, pin="CLK")
    q = xy(f, "CCLK")
    e = ser("R1010", *q, lead=18 * G, text="inline")
    up("R1012", q[0] + 14 * G, y, rise=0)
    tag(q[0] + 0.5 * G, y, "FL_CLK", size=0.8)
    W(e, xy(u, "CLK"))
    tag(e[0] + 2 * G, y, "FL_CLK_R", size=0.8)
    for net, pin, part in (("FL_CS", "CS", "R1006"), ("FL_D0", "IO0", "R1013"), ("FL_D1", "IO1", "R1014"), ("FL_D2", "IO2", "R1007"), ("FL_D3", "IO3", "R1008")):
        a = xy(f, net)
        W(a, xy(u, pin))
        tag(a[0] + 0.5 * G, a[1], net, size=0.8)
        if part:
            up(part, a[0] + 14 * G, a[1], rise=0)
    decouple(u, ["VCC"], ["C1101"], first=6 * G, rise=2 * G)
    finish(u)
    finish(f)
    finish(j)
    # its own clock, the lamps, the row of spare pins
    y2 = 193.04
    f2 = fpga_unit("clock, lamps, spare pins", 137.16, y2, pin="CLK25")
    q = xy(f2, "CLK25")
    ye = y2 + 8 * G
    x = chip("Y1", 78.74, ye, pin="OUT")
    o = xy(x, "OUT")
    e = ser("R1011", *o, lead=4 * G, text="inline")
    tag(o[0] + 0.5 * G, ye, "Y1_OUT", size=0.8)
    W(e, (e[0] + 4 * G, ye), (e[0] + 4 * G, y2), q)
    tag(e[0] + 5 * G, y2, "CLK25", size=0.8)
    decouple(x, ["VDD", "EN"], ["C1201"], side=-1, first=6 * G)
    finish(x)
    xl = xy(f2, "LED1")[0]
    for k in range(4):
        q = xy(f2, "LED%d" % (k + 1))
        tag(q[0] + 0.5 * G, q[1], "LED%d" % (k + 1), size=0.8)
        e = ser("R13%d1" % (k + 1), *q, lead=4 * G, text="inline")
        tag(e[0] + 0.5 * G, e[1], "LED%d_A" % (k + 1), size=0.8)
        e = ser("D1%d" % (k + 1), *e, lead=4 * G, text="below", fsize=0.9)
        gnd(e[0], e[1], rot=90)
    yp = y2 - 4 * G
    flag("3V3", xl + 3 * G, yp)
    e = ser("R1351", xl + 3 * G, yp, lead=G, text="inline")
    tag(e[0] + 0.5 * G, yp, "LEDP_A", size=0.8)
    e = ser("D15", *e, lead=4 * G, text="below", fsize=0.9)
    gnd(e[0], e[1], rot=90)
    j = chip("J8", xl + 24 * G, xy(f2, "IO1")[1], pin="X1")
    for k in range(1, 9):
        q = xy(f2, "IO%d" % k)
        tag(q[0] + 0.5 * G, q[1], "IO%d" % k, size=0.8)
        e = ser("R14%d1" % k, *q, lead=4 * G, text="inline", fsize=0.9)
        W(e, xy(j, "X%d" % k))
        tag(e[0] + 0.5 * G, e[1], "X%d" % k, size=0.8)
    finish(j)
    finish(f2)
    sig(17.78, 226.06, "25 MHz", cols=16)
    why(17.78, 238.76, "WHY THE FPGA HAS A CRYSTAL OF ITS OWN\n"
        "The radar counts by the head's 50 MHz, and the head may be off, or not there. Ethernet has to run all the same, and somebody has to notice when the head's clock stops: this one does both, "
        "and touches no sample.", cols=68, size=1.5)
    warn(238.76, 182.88, "3.3 V ONLY, AND NOTHING WHILE THE BOARD IS OFF\nThis side of the FPGA does not stand it. 100 ohm a pin, for a slip of the probe.", cols=38)
    note(238.76, 199.39, "D11: the 50 MHz is there (slow blink: only this board is awake). D12: sweeps. D13: data go out. D14, red: a fault. D15 is the 3.3 V itself.", cols=38)
    sch.SIZE = 1.5
    X = 302.26
    why(X, 45.72, "WHY AN FPGA, AND THIS ONE\n"
        "Four converters pour out 350 megabytes a second, in step with the sweep, without a pause. A processor cannot promise that; wires and counters can. The ECP5 is large enough, its tools are free and open, and "
        "ECP5-2ADC-2DAC had proven its memory, JTAG and Ethernet.", cols=66)
    note(X, 83.82, "U10, LFE5U-45F, 256 balls, 44 k logic cells. On these sheets it is drawn in twelve parts, each beside what it serves, so that its lines are wires and not names to look for on another page.", cols=66)
    note(X, 107.95, "- CFG = 010: it is the master, and reads U11 over a serial port.\n"
         "- U11, W25Q128, 128 Mbit: one design takes less than 9.\n"
         "- 4.7 k lifts PROGRAMN, INITN and DONE. A low on PROGRAMN makes it start again; 100 nF keep a spark from doing so.\n"
         "- 1 k on the clock and 10 k on the data, as Lattice asks (FPGA-TN-02039): nothing floats before it wakes.\n"
         "- 33 ohm on the way of the memory's clock: one clean edge.", cols=66)
    why(X, 158.75, "WHY JTAG HAS A PLUG AND THE USB CHIP\n"
        "The USB chip is the easy way. The plug is the way that is left when the USB chip is what does not work: pull the USB cable, or ground pin 6 of J7, which holds that chip in reset.", cols=66)
    why(X, 185.42, "WHY EIGHT PINS GO NOWHERE\n"
        "The first board has questions nobody has thought of. A pin that can carry any inner signal out to a scope answers most of them.", cols=66)
