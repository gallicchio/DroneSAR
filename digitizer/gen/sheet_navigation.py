#!/usr/bin/env python3
"""Where the aircraft was: the GNSS module's plug, the motion sensor, and the autopilot listened to."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "where the aircraft was"
SAYS = "A GNSS module on a cable, with its time pulse; a motion sensor on the board; the autopilot's own stream, listened to and never answered."


def draw(c):
    title(20.32, 20.32, "Where the aircraft was, and when: without this the echoes are sweeps and not an image")
    y = 76.2
    section(15.24, 43.18, 248.92, 146.05, "WHERE, AND WHEN", "a satellite receiver on a cable")
    section(15.24, 148.59, 133.35, 238.76, "WHAT THE AUTOPILOT SAYS")
    section(135.89, 157.48, 248.92, 238.76, "HOW IT TURNS AND SHAKES")
    section(251.46, 43.18, 299.72, 238.76, "THE FPGA'S END")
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
    ya = q[1] + 7 * G                                                    # its row, lower than the FPGA's pin
    j = chip("J6", 48.26, ya, pin="TX", mirror="y")
    t = xy(j, "TX")
    e = ser("R6401", *t, lead=6 * G, text="inline")
    tag(t[0] + 0.5 * G, t[1], "J6_TX", size=0.8)
    n = (e[0] + 3 * G, ya)
    W(e, n)
    up("R6402", *n, rise=0)
    u = chip("U64", n[0] + 8 * G, ya, pin="A")
    W(n, xy(u, "A"))
    tag(n[0] + 3 * G, n[1], "U64_A", size=0.8)
    o = xy(u, "Y")
    W(o, (134.62, ya), (134.62, q[1]), q)
    tag(139.7, q[1], "AP_RX", size=0.8)
    decouple(u, ["VCC"], ["C6401"], side=1, first=4 * G)
    finish(u)
    finish(j)
    # the motion sensor
    u = chip("U60", 193.04, xy(f, "IMU_CS")[1], pin="CS", mirror="y")
    for s in ("CS", "SCK", "SDI", "SDO", "INT1", "INT2"):
        a, b = xy(u, s), xy(f, "IMU_" + s)
        W(a, b)
        tag(a[0] + 0.5 * G, a[1], "IMU_" + s, size=0.8)
    up("R6007", 226.06, xy(f, "IMU_CS")[1], rise=0)
    decouple(u, ["VDD", "VDDIO"], ["C6011", "C6012"], side=-1, first=5 * G)
    grounds(u, ["2", "3", "6", "7"])
    finish(u)
    finish(f)
    sig(116.84, 55.88, "TO THE RECEIVER\n3.0 V or so behind D6, 130 mA (estimated: module and antenna)", cols=40)
    sig(66.04, 130.81, "3.3 V\na serial line each way; PPS, one edge a second", cols=30)
    note(121.92, 127.0, "J5: a ZED-F9P module, six wires. MARK goes the other way: the module times an edge of ours. 100 k hold RX and PPS at rest with no module there.", cols=52)
    note(191.77, 127.0, "330 ohm in each line: the module may be alive while this board is dark. D6: a module on its own USB does not feed this board.", cols=44)
    warn(48.26, 200.66, "LISTEN ONLY\nOf the autopilot's plug only its transmit line is joined. The other four pins are open, so nothing here can speak to the aircraft, whatever the FPGA does. A check fails if that ever changes.", cols=52)
    note(48.26, 222.25, "4.7 k and a buffer that takes 5.5 V with no supply: the autopilot sees one input, alive or dead.", cols=52)
    note(196.85, 220.98, "U60, ISM330DHCX. INT1 says when a sample is ready, and the FPGA writes down its 50 MHz count.", cols=40)
    sch.SIZE = 1.5
    X = 302.26
    why(X, 45.72, "WHY THE PATH MATTERS MORE THAN THE RADAR\n"
        "The image is made by adding thousands of sweeps in step, and in step means that the way to each spot is known to a sixteenth of a wavelength: 3 mm. No receiver is that good by itself. So two are joined, "
        "and the echoes mend what is left.", cols=66)
    why(X, 80.01, "WHY A SATELLITE RECEIVER AND A MOTION SENSOR\n"
        "The receiver is right on the average and slow: ten measurements a second, each a centimetre off if there is a base station. The sensor is quick, and drifts within seconds. One holds the other.", cols=66)
    why(X, 109.22, "WHY EVERYTHING IS TIMED BY ONE COUNTER\n"
        "PPS, the module's time pulse, is an edge at the start of every second, good to some 30 ns. The FPGA writes down its count at that edge, as it does for each sweep and each motion sample. "
        "Afterwards every one of them can be put on the same clock, however late its message came.", cols=66)
    why(X, 146.05, "WHY A MARK BACK TO THE MODULE\n"
        "It times an edge of ours by its own clock. If the two disagree, one of them is wrong. The check costs one wire; no program asks for it yet.", cols=66)
    why(X, 172.72, "WHY A SENSOR OF OUR OWN, WHEN THE AUTOPILOT HAS ONE\n"
        "It is fixed to the antennas and not to the aircraft, and its samples are timed here. The autopilot's words are recorded too, byte for byte: a second opinion.", cols=66)
