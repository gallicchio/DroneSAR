#!/usr/bin/env python3
"""The digitizer's connector, the resistors on its lines, and the I2C parts."""
import sch
from circuit import REST
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
TITLE = "the digitizer's connector and housekeeping"
SAYS = "Forty pins to the digitizer, each control line held low at rest; a serial number, a thermometer and a slow converter that say which head this is and how it feels."


def draw(c):
    title(20.32, 20.32, "The connector: with nothing plugged in, or an FPGA that is not awake yet, every line rests where nothing is sent")
    section(15.24, 43.18, 127.0, 147.32, "CONNECTOR", "echoes up, orders down")
    section(129.54, 43.18, 320.04, 147.32, "NINE LINES THAT COME IN", "330 ohm in the way, 10 k to the ground")
    section(322.58, 43.18, 403.86, 147.32, "THREE THAT GO OUT")
    section(15.24, 149.86, 403.86, 248.92, "HOUSEKEEPING", "which head is this, how warm is it, does its loop hold, how much does it send?")
    j = chip("J20", 71.12, 83.82)
    finish(j, size=1.0)
    # the lines that come in
    x0, y0 = 149.86, 58.42
    for k, net in enumerate(REST):
        x, y = x0 + (k // 5) * 36 * G, y0 + (k % 5) * 6.5 * G
        port(x, y, net, face="left", shape="input", size=1.0)
        e = ser("R20%d1" % (k + 1), x, y, lead=2 * G, text="inline")
        n = (e[0] + 3 * G, y)
        W(e, n)
        down("R20%d2" % (k + 1), *n)
        W(n, (n[0] + 7 * G, y))
        port(n[0] + 7 * G, y, net + "_R", shape="output", size=1.0)
    x = 342.9
    y1 = y0
    for k, net in enumerate(("MISO", "RAMP_FLAG", "LOCK")):
        y = y1 + 4 * G * k
        port(x, y, net + "_R", face="left", shape="input", size=1.0)
        e = ser("R21%d1" % (k + 1), x, y, lead=2 * G, text="inline")
        W(e, (e[0] + 2 * G, y))
        port(e[0] + 2 * G, y, net, shape="output", size=1.0)
    # I2C
    y = 185.42
    e = chip("U51", 48.26, y, pin="SCL")
    decouple(e, ["VCC"], ["C5101"], side=+1, rise=5 * G)
    finish(e, size=1.0)
    t = chip("U52", 129.54, y, pin="SCL")
    decouple(t, ["V+"], ["C5201"], side=+1, rise=5 * G)
    finish(t, size=1.0)
    a = chip("U53", 243.84, y, pin="SCL")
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
    for k, (r, net) in enumerate((("R5101", "SDA"), ("R5102", "SCL"))):
        x = 365.76 + 8 * G * k
        port(x, 175.26, net, face="down", shape="bidirectional", size=1.0)
        up(r, x, 175.26, rise=0)
    why(17.78, 116.84, "WHY AN ORDINARY HEADER\n"
        "The fastest thing here is a 50 MHz pair; the echoes fade from 5.6 MHz on. Pins 2.54 mm apart take a laboratory's loose leads, so this board can be tried before its digitizer exists. "
        "A finer one would save 20 mm and cost that.", cols=74)
    warn(17.78, 135.89, "PIN 40 IS THE BATTERY, UP TO 25 V. This is not a Raspberry Pi's header.", cols=78)
    why(228.6, 118.11, "WHY TWO RESISTORS IN EACH\n"
        "10 k: with nothing plugged in, or an FPGA not awake yet, each line rests where nothing is sent.\n"
        "330 ohm: a line driven while this board has no supply pushes 10 mA at most into a sleeping chip.", cols=70)
    warn(228.6, 134.62, "NO LINE HIGH WHILE THIS BOARD HAS NO POWER\n"
         "SCK, MOSI, PLL_LE, RAMP_TRIG and PA_EN end in chips that do not allow it, and the 330 ohm bound the current but do not make it right. Both controllers keep the rule in logic, and it is "
         "tested; a buffer here would be the other way.", cols=78)
    note(325.12, 91.44, "All three float until the synthesizer has been programmed: do not believe LOCK before that.", cols=50)
    note(17.78, 215.9, "U51, 24AA025E48, address 0x50: a number that no other board has, and 128 bytes for this head's own label: its number, and the attenuator's settings that give 100 and 250 mW on it.", cols=54)
    why(17.78, 233.68, "WHY THE LABEL IS ON THE BOARD\nChange the head and the right numbers come with it.", cols=60)
    note(111.76, 215.9, "U52, TMP1075, address 0x48: beside the power amplifier.", cols=44)
    warn(111.76, 228.6, "85 C HERE: STOP SENDING\nThe amplifier's inside is then near its limit (sim/plate.py).", cols=50)
    note(182.88, 170.18, "U53, ADS1115, 16 bits, slow, address 0x49. It wakes with the wrong range and input: set +-4.096 V, one input to ground.\n"
         "- AIN0: the amplifier's own detector.\n"
         "- AIN1: a third of the tuning voltage, the loop's health in one number: the sweep's mean, some 3 to 5 V on a typical part. LOCK says whether it holds.\n"
         "- AIN2, AIN3: a third of the 6 V and of the 9 V.", cols=40)
    warn(337.82, 203.2, "SILENT WHILE A SWEEP RUNS\nThe edges on these two wires would be echoes. One look at the thermometer in ten seconds spoils one sweep in nine thousand.", cols=48)
    note(337.82, 226.06, "R5101 and R5102 are the bus's only pull-ups, so it lies low when the head has no power.", cols=48)
    why(17.78, 251.46, "WHY THE CUT BETWEEN THE TWO BOARDS IS HERE\n"
        "Everything at 5.8 GHz is on this side, everything that counts and switches on the other. What crosses is slow, few and written down (docs/HEAD_INTERFACE.md: levels, order, timing), so either "
        "side can be changed or tested alone: a head for another band needs only to keep to that page.", cols=80, size=1.8)
