#!/usr/bin/env python3
"""Where the aircraft was: the GNSS module's plug, the motion sensor, and the autopilot listened to."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "where the aircraft was"
SAYS = "A GNSS module on a cable, with its time pulse; a motion sensor on the board; the autopilot's own stream, listened to and never answered."


def draw(c):
    title(20.32, 20.32, "Where the aircraft was, and when: without this the echoes are sweeps and not an image")
    y = 66.04
    xf = 259.08
    f = fpga_unit("navigation", xf, y, pin="GNSS_TX")
    # the GNSS module
    j = chip("J5", 48.26, y, pin="TX", mirror="y")
    for k, (net, pin) in enumerate((("GNSS_TX", "TX"), ("GNSS_RX", "RX"), ("GNSS_PPS", "PPS"), ("GNSS_MARK", "MARK"))):
        q = xy(j, pin)
        e = ser("R600%d" % (k + 1), *q, lead=26 * G, text="inline")
        W(e, xy(f, net))
        tag(q[0] + 0.5 * G, q[1], "J5_" + pin, size=0.8)
        tag(e[0] + G, q[1], net, size=0.8)
    up("R6005", 200.66, xy(f, "GNSS_RX")[1], rise=0)
    down("R6006", 200.66, xy(f, "GNSS_PPS")[1], drop=0)
    q = xy(j, "VCC")
    a = (q[0] + 7 * G, q[1])
    W(q, a)
    tag(q[0] + 0.5 * G, q[1], "GNSS_VCC", size=0.8)
    down("C6001", *a, drop=0)
    e = ser("D6", *a, lead=6 * G, text="above", flip=True)
    W(e, (e[0] + 2 * G, e[1]))
    flag("3V3", e[0] + 2 * G, e[1])
    finish(j)
    # the autopilot, listened to
    q = xy(f, "AP_RX")
    j = chip("J6", 48.26, q[1], pin="TX", mirror="y")
    t = xy(j, "TX")
    e = ser("R6401", *t, lead=10 * G, text="inline")
    tag(t[0] + 0.5 * G, t[1], "J6_TX", size=0.8)
    n = (e[0] + 6 * G, q[1])
    W(e, n)
    up("R6402", *n, rise=0)
    u = chip("U64", n[0] + 12 * G, q[1], pin="A")
    W(n, xy(u, "A"))
    tag(n[0] + 4 * G, n[1], "U64_A", size=0.8)
    W(xy(u, "Y"), q)
    tag(xy(u, "Y")[0] + 6 * G, q[1], "AP_RX", size=0.8)
    decouple(u, ["VCC"], ["C6401"], side=1, first=6 * G)
    finish(u)
    finish(j)
    # the motion sensor
    u = chip("U60", 154.94, xy(f, "IMU_CS")[1], pin="CS", mirror="y")
    for s in ("CS", "SCK", "SDI", "SDO", "INT1", "INT2"):
        a, b = xy(u, s), xy(f, "IMU_" + s)
        W(a, b)
        tag(a[0] + 0.5 * G, a[1], "IMU_" + s, size=0.8)
    up("R6007", 200.66, xy(f, "IMU_CS")[1], rise=0)
    decouple(u, ["VDD", "VDDIO"], ["C6011", "C6012"], side=-1, first=5 * G)
    grounds(u, ["2", "3", "6", "7"])
    finish(u)
    finish(f)
    sig(99.06, y - 11.5 * G, "3.0 V or so behind D6, 130 mA (estimated: module and antenna)", cols=34)
    sig(66.04, y + 23 * G, "3.3 V: a serial line each way, PPS one edge a second", cols=40)
    note(304.8, 58.42, "J5, a ZED-F9P module on a cable (JST GH, six ways).\n"
         "- PPS, its time pulse, puts the board's 50 MHz on GPS time.\n"
         "- MARK goes the other way: the module times an edge of ours. That checks the time pulse, and costs one wire.\n"
         "- D6 lets a module on its own USB run without feeding this board.\n"
         "- 330 ohm in each line: the module may be alive while this board is dark.\n"
         "- 100 k holds RX and PPS at rest with no module there.", cols=50)
    note(304.8, 139.7, "J6, the autopilot's telemetry plug, and only its transmit line. The other four pins are open, so nothing here can speak to the aircraft, whatever the FPGA does.\n"
         "- 4.7 k and a buffer that takes 5.5 V with no supply: the autopilot sees one input, alive or dead.", cols=50)
    note(142.24, 228.6, "ISM330DHCX: acceleration and rotation, for the motion between two GNSS fixes.\n"
         "- INT1 and INT2 say when a sample is ready; the FPGA can then write down its 50 MHz count.", cols=56)
