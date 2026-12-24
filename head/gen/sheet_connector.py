#!/usr/bin/env python3
"""The digitizer's connector, the resistors on its lines, and the I2C parts."""
import sch
from circuit import REST
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
TITLE = "the digitizer's connector and housekeeping"
SAYS = "Forty pins to the digitizer, each control line held low at rest; a serial number, a thermometer, a slow ADC."


def draw(c):
    title(20.32, 20.32, "The connector: with nothing plugged in, or an FPGA that is not awake yet, every line rests where nothing is sent")
    j = chip("J20", 76.2, 86.36)
    finish(j, size=1.0)
    word(48.26, 41.0, "Pin 1 is top left. docs/HEAD_INTERFACE.md has levels and timing.")
    # the lines that come in
    x0, y0 = 172.72, 45.72
    for k, net in enumerate(REST):
        x, y = x0 + (k // 5) * 48 * G, y0 + (k % 5) * 6.5 * G
        port(x, y, net, face="left", shape="input", size=1.0)
        e = ser("R20%d1" % (k + 1), x, y, lead=2 * G, text="inline")
        n = (e[0] + 3 * G, y)
        W(e, n)
        down("R20%d2" % (k + 1), *n)
        W(n, (n[0] + 7 * G, y))
        port(n[0] + 7 * G, y, net + "_R", shape="output", size=1.0)
    x = x0
    y1 = y0 + 5 * 6.5 * G + 2 * G
    for k, net in enumerate(("MISO", "RAMP_FLAG", "LOCK")):
        y = y1 + 4 * G * k
        port(x, y, net + "_R", face="left", shape="input", size=1.0)
        e = ser("R21%d1" % (k + 1), x, y, lead=2 * G, text="inline")
        W(e, (e[0] + 2 * G, y))
        port(e[0] + 2 * G, y, net, shape="output", size=1.0)
    note(x0 + 40 * G, y1 - 6 * G, "330 ohm in every line that comes in: if the digitizer drives it while this board has no supply, no more than 8 mA goes into a chip that is off. 10 k to "
         "ground holds the line until the FPGA is configured: the amplifier off, the switch on the dummy load.", cols=58)
    # I2C
    y = 193.04
    e = chip("U51", 60.96, y, pin="SCL")
    decouple(e, ["VCC"], ["C5101"], side=+1, rise=5 * G)
    finish(e, size=1.0)
    about(e, "24AA025E48: a serial number no other board has, and 256 bytes for this head's calibration. Address 0x50.", cols=36)
    t = chip("U52", 149.86, y, pin="SCL")
    decouple(t, ["V+"], ["C5201"], side=+1, rise=5 * G)
    finish(t, size=1.0)
    about(t, "TMP1075, beside the power amplifier. Address 0x48.", cols=36)
    a = chip("U53", 238.76, y, pin="SCL")
    decouple(a, ["VDD"], ["C5301"], side=-1, rise=5 * G)
    q = xy(a, "ADDR")
    W(q, (q[0] - 4 * G, q[1]))
    flag("3V3_D", q[0] - 4 * G, q[1], rot=270)
    q = xy(a, "AIN0")
    W(q, (q[0] + 3 * G, q[1]))
    port(q[0] + 3 * G, q[1], "PA_DET", shape="input", size=1.0)
    finish(a, skip=["AIN1", "AIN2", "AIN3"], size=1.0)
    for k, (pin, src, node) in enumerate((("AIN1", "LF_OUT", "MON_TUNE"), ("AIN2", "V6", "MON_V6"), ("AIN3", "9V0", "MON_9V"))):
        q = xy(a, pin)
        c1, r2 = (q[0] + 6 * G, q[1]), (q[0] + 12 * G, q[1])
        W(q, c1)
        W(c1, r2)
        tag(q[0] + 0.5 * G, q[1], node, size=0.8)
        down("C53%d1" % (k + 1), *c1)
        down("R53%d2" % (k + 1), *r2)
        e = ser("R53%d1" % (k + 1), *r2, lead=4 * G, text="inline")
        if sch.is_supply(src):
            flag(src, e[0], e[1], rot=90)
        else:
            W(e, (e[0] + G, e[1]))
            port(e[0] + G, e[1], src, shape="input", size=1.0)
    about(a, "ADS1115, 16 bits, slow. Address 0x49. It reads the amplifier's power, the tuning voltage (the loop's health in one number) and two supplies, the last "
             "three divided by three.", cols=40, dx=-14 * G, dy=2 * G)
    for k, (r, net) in enumerate((("R5101", "SDA"), ("R5102", "SCL"))):
        x = 335.28 + 8 * G * k
        port(x, 160.02, net, face="down", shape="bidirectional", size=1.0)
        up(r, x, 160.02, rise=0)
