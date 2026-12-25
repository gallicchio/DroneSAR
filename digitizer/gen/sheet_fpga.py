#!/usr/bin/env python3
"""The FPGA by itself: how it is programmed, its own oscillator, its lamps and its spare pins."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the FPGA: memory, JTAG, lamps, spare pins"
SAYS = "An ECP5 with 24 k logic cells, its memory, JTAG, its own 25 MHz, four lamps and eight spare pins. Its other pins are on the sheets they serve."


def draw(c):
    title(20.32, 20.32, "The FPGA by itself: it reads its design from the memory at power-up, or takes one by JTAG")
    y = 53.34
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
    decouple(u, ["VCC"], ["C1101"], first=6 * G)
    finish(u)
    finish(f)
    finish(j)
    # its own clock, the lamps, the row of spare pins
    y2 = 185.42
    f2 = fpga_unit("clock, lamps, spare pins", 137.16, y2, pin="CLK25")
    q = xy(f2, "CLK25")
    x = chip("Y1", 78.74, y2, pin="OUT")
    o = xy(x, "OUT")
    e = ser("R1011", *o, lead=4 * G, text="inline")
    tag(o[0] + 0.5 * G, y2, "Y1_OUT", size=0.8)
    W(e, q)
    tag(e[0] + G, y2, "CLK25", size=0.8)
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
    sig(20.32, y2 + 5 * G, "25 MHz: Ethernet, and a watch on the head's clock", cols=26)
    sig(xy(j, "X1")[0] + 14 * G, y2 + 13 * G, "3.3 V only, and nothing may drive these while the board has no supply: this side of the FPGA does not stand it. 100 ohm a pin, for a slip of the probe.", cols=26)
    note(314.96, 55.88, "LFE5U-25F, 256 balls: as on ECP5-2ADC-2DAC, whose configuration this is. On these sheets the chip is drawn in twelve parts, each beside what it serves, so that "
         "its lines are wires and not names to look for on another page. Its supplies have a sheet of their own.\n"
         "- CFG = 010: it is the master and reads its memory over the serial port.\n"
         "- W25Q128, 128 Mbit: one design takes less than 6, and the rest is free.\n"
         "- 4.7 k lifts PROGRAMN, INITN and DONE. A low on PROGRAMN makes it start again: the 100 nF is there so that a spark does not.\n"
         "- 1 k on the clock and 10 k on the data lines: Lattice asks for them (fpga-tn-02039), so that nothing floats before it wakes.\n"
             "- 33 ohm in the memory's clock, at the FPGA: one clean edge and no echo.", cols=44)
    note(314.96, 154.94, "D11 to D13 green, D14 red: the FPGA's design says what they mean. D15 is 3.3 V itself.", cols=44)
