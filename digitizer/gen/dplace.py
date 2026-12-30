#!/usr/bin/env python3
"""Where every part of the digitizer stands.

    python3 digitizer/gen/dplace.py                 check the places kept in gen/place/at.json: overlaps, distances, the connector against the head
    python3 digitizer/gen/dplace.py solve [SEEDS]   place the free parts again (a C++ annealer, a minute a seed, three at a time) and keep the cheapest
    python3 digitizer/gen/dplace.py polish [SEEDS]  the same from the places there are, cold: small moves only

**The frame.** All parts but the head's connector stand on the board's LOWER face in the stack. In KiCad that face is F.Cu, so the board is drawn as seen
from below, turned over about its east-west axis: x runs from the west edge as in docs/HEAD_INTERFACE.md, and y from the SOUTH edge towards the north
(y = 58 - the interface's y; the board's own south edge is at SOUTH). The connector alone is on B.Cu, the upper face. So west is left on the page and north is down.

What is fixed by hand (FIXED, cells()) is what the board's use, its cables or its signal paths decide; what the annealer places is held by springs to
the very pin each part serves (springs()) and by its nets.
"""
import concurrent.futures
import fnmatch
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
import circuit                                                          # noqa: E402
from fp_geometry_d import OUT as GEOMETRY, foot                         # noqa: E402

W, H = 100.0, 58.0
SOUTH = -8.0                                                            # the board reaches 8 mm further south than the head: see docs/DIGITIZER.md, the layout
HOLES = [(3.5, 3.5), (96.5, 3.5), (3.5, 54.5), (96.5, 54.5)]            # as the head's
KEPT = os.path.join(HERE, "place", "at.json")
EXE = os.path.join(BI.ROOT, "build", "anneal")

# ---- the head's connector: pin 1 at 90.2 mm from the west and 54.74 from the north seen from above, pin 2 inboard, pitch 2.54 westwards (docs/HEAD_INTERFACE.md)
J2_PIN1 = (90.2, H - 54.74)


def j2_pin(n):
    k, inner = (n - 1) // 2, (n + 1) % 2
    return J2_PIN1[0] - 2.54 * k, J2_PIN1[1] + 2.54 * inner


# ---- fixed by hand: x, y, turn (KiCad's, counterclockwise) --------------------------------------------------------------------------------------
XT60_OVER, RJ45_OVER = 5.0, 1.0                                         # how far each mouth stands past the west edge
FIXED = {
    "J1": (16.35 - XT60_OVER, 19.1, 90),                                # west edge, south half
    "J3": (10.92 - RJ45_OVER, 42.2, 90),                                # west edge, north half
    "J5": (13.4, SOUTH + 3.05, 180), "J6": (25.9, SOUTH + 3.05, 180),                   # GNSS and autopilot, south edge
    "J4": (28.4, H - 3.675, 0), "D5": (28.4, 46.9, 90),                                         # USB-C, north edge
    "J8": (36.2, SOUTH + 2.2, 90), "J7": (62.7, SOUTH + 2.2, 90),                      # programming, spare lines: bench use only
    "U10": (60.5, 33.0, 180),                                           # converters' banks to the east, Ethernet's to the west
    "U22": (77.6, 19.0, 270), "U21": (77.6, 41.0, 270),                 # analog side to the east, data to the FPGA's corner
    "U20": (74.0, 10.4, 270),
    "U40": (30.0, 40.6, 0), "U50": (50.6, 49.6, 0),
    "C5012": (42.88, 47.1, 180), "R5005": (42.88, 48.15, 180), "C5013": (42.88, 50.3, 180), "C5002": (42.88, 51.3, 180),
    "R5002": (45.75, 56.95, 180), "R5003": (47.8, 56.95, 0), "C5022": (49.8, 56.95, 0), "C5023": (53.4, 56.95, 180),     # the USB pair leaves between the middle two
    "U11": (58.5, 19.23, 90),
    "C2207": (76.9, 13.3, 0),                                           # between the two clocks of the converters
    "C1041": (69.88, 32.1, 0), "C1045": (69.88, 33.2, 180), "C1044": (69.88, 34.3, 0), "C1009": (69.88, 35.4, 0), "C1003": (69.88, 36.5, 0),       # 1.8 V in one row, 1.1 V in the next: as their planes lie
    # the battery's way in: fuse, reverse-polarity transistor, shunt, suppressor
    "F1": (16.35, 11.0, 0), "Q1": (23.5, 7.9, 180), "R102": (31.2, 6.5, 270), "D1": (36.2, 3.6, 90), "C101": (8.9, 28.1, 180), "U8": (26.1, 13.75, 0),
}
# the 6 V converter, round U1: what carries its edges stands together. The capacitor's ground is beside the diode's anode, the diode's cathode beside SW
U1_AT = (24.4, 27.5)
U1_CELL = {"U1": (0, 0, 0), "C111": (0, -3.72, 0), "D2": (-0.6, -7.95, 180), "C104": (-4.62, -1.6, 90), "C102": (-6.65, -2.2, 90), "C103": (-9.1, -2.2, 90), "L1": (8.55, -2.9, 270),
           "C112": (14.8, -4.0, 0), "C113": (14.8, -0.6, 0), "C114": (14.8, 2.8, 0), "C115": (8.55, 3.4, 0),                              # its output, beside the choke's end
           "C117": (4.39, -0.85, 90), "R115": (4.39, 1.09, 270), "C116": (4.39, 3.03, 270), "R114": (1.65, 3.4, 0), "R113": (-0.4, 3.4, 0),    # feedback and compensation, at pins 5 and 6
           "R111": (-4.79, 0.72, 0), "R112": (-4.79, 1.76, 180), "R116": (-2.45, 3.4, 0), "C118": (-4.42, 3.4, 0)}                            # start voltage and frequency, at pins 3 and 4


def point_cell(u, k):
    """A TPS62913 with what carries its edges, in U's own frame."""
    return {u: (0, 0, 0), "C%d03" % k: (2.15, 0.22, 270), "C%d02" % k: (4.45, 0.3, 270), "L%d" % k: (-4.6, 0.5, 180), "C%d04" % k: (0.1, 2.75, 0)}


GROUPS = {"U2": point_cell("U2", 2), "U3": point_cell("U3", 3)}         # moved and turned as one piece
DRIVER_X = 92.6
DRIVERS = {"U34": 13.5, "U32": 24.4, "U33": 35.3, "U31": 46.2}          # Q2, I2, Q1, I1: opposite their converter's pins


def turned(cell, x, y, turn):
    """A cell's places on the board: ref -> (x, y, turn)."""
    a = math.radians(turn)
    c, s = round(math.cos(a)), round(math.sin(a))
    return {r: (round(x + dx * c + dy * s, 4), round(y - dx * s + dy * c, 4), (rot + turn) % 360) for r, (dx, dy, rot) in cell.items()}


def cells():
    """The four drivers, laid alike: inputs from the east, outputs to the west, the feedback of each side straight over its two pins."""
    at = {}
    for u, y in DRIVERS.items():
        n = u[1:]
        for ref, dx, dy, turn in (("U%s", 0, 0, 270), ("C%s01", 0, -3.74, 0), ("C%s02", 0, 3.74, 180), ("R%s22", -0.57, -4.78, 180), ("C%s21", 1.38, -4.78, 0), ("R%s12", -0.57, 4.78, 180),
                                  ("C%s11", 1.38, 4.78, 0), ("R%s21", 2.75, -2.1, 180), ("R%s11", 2.75, 2.1, 180), ("R%s13", -2.75, -2.1, 180), ("R%s23", -2.75, 2.1, 180),
                                  ("L%s11", -5.55, -2.1, 180), ("L%s21", -5.55, 2.1, 180), ("C%s31", -6.61, 0, 270)):
            at[ref % n] = (DRIVER_X + dx, y + dy, turn)
    for ref in ("R3112", "C3111"):                                      # beside a screw hole: this one feedback stands 0.56 mm further west than in the other three cells
        at[ref] = (at[ref][0] - 0.56,) + at[ref][1:]
    at.update(turned(U1_CELL, *U1_AT, 0))
    return at


# On the upper face, straight behind what they serve: a capacitor across a supply ball and the ground ball beside it (each ball has a filled via, 0.8 mm
# apart as the capacitor's two ends are), and the four that found no room among the converters' data resistors.
UNDER = {"C1004": "L10 K10", "C1002": "L9 K9", "C1005": "L8 K8", "C1006": "G9 H9", "C1007": "G7 G8", "C1012": "L7 K7", "C1013": "G11 G10", "C1023": "L6 K6", "C1024": "J11 J10", "C1025": "H11 H10",
         "C1026": "F7 F8", "C1027": "F10 F9", "C1028": "P10 N10", "C1042": "J7 J8", "C1043": "H7 H8"}
BEHIND = {"C2109": ("U21", "28", 0), "C2110": ("U21", "37", 90), "C2209": ("U22", "28", 0), "C2210": ("U22", "37", 90),
          # the Ethernet chip's: its left side is full of pairs, its right of data lines
          "C4002": ("U40", "3", 0), "C4003": ("U40", "8", 0), "C4012": ("U40", "11", 180), "C4004": ("U40", "21", 180), "C4021": ("U40", "28", 180, 0.44), "C4013": ("U40", "29", 0, 0.5),
          "C4005": ("U40", "38", 90), "C4014": ("U40", "40", 90, 0, 0.22)}         # (how much further from the pin, and to the left of that way)
UNDER_FP = BI.NAME + ":C_0402_BGA"                                      # the same capacitor on pads that keep 0.3 mm from their neighbours' at the balls' pitch


def ball(num):
    x, y, _ = FIXED["U10"]
    return round(x + 6 - 0.8 * (int(num[1:]) - 1), 3), round(y + 6 - 0.8 * "ABCDEFGHJKLMNPRT".index(num[0]), 3)


def back(c, F):
    """The parts on the upper face: ref -> (x, y, turn, "B"); turn is the way from pad 1 to pad 2 as drawn, counterclockwise from +x."""
    at = {}
    for r, two in UNDER.items():
        (x0, y0), (x1, y1) = map(ball, two.split())
        at[r] = (round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3), int(round(math.degrees(math.atan2(y0 - y1, x1 - x0)))) % 360, "B")
    for r, (u, pin, turn, *more) in BEHIND.items():
        b = pad_boxes(u, c, F, FIXED[u])[pin][0]
        a = math.radians(turn)
        out, left = (list(more) + [0, 0])[:2]
        out += 0.48
        at[r] = (round((b[0] + b[2]) / 2 + out * math.cos(a) - left * math.sin(a), 3), round((b[1] + b[3]) / 2 - out * math.sin(a) - left * math.cos(a), 3), turn, "B")
    return at


def footprint(ref, part):
    f = foot(part)
    if (ref in UNDER) != (f == UNDER_FP):
        raise SystemExit("%s: circuit.BEHIND_FPGA and dplace.UNDER do not name the same capacitors" % ref)
    return f


LAMPS = {"D11": 0, "D12": 1, "D13": 2, "D14": 3, "D15": 4}
SCREW = 4.0                                                             # no copper but ground nearer to a mounting hole's middle, on either outer face: a 7 mm washer, and half a millimetre for its play
KEEP = [(x - SCREW, y - SCREW, x + SCREW, y + SCREW) for x, y in HOLES] + [(0.4, 28.6, 2.8, 31.0), (97.0, -3.7, 99.6, -1.1), (69.6, 54.6, 72.0, 57.0),      # screws; three fiducials
                                                                      (20.9, 37.0, 26.3, 46.6),
                                                                      (43.1, 6.9, 45.2, 8.2),
                                                                      (96.4, 9.6, 99.7, 50.0), (79.5, 6.9, 91.0, 9.4), (86.3, -6.8, 96.7, -4.2)]        # the Ethernet pairs' way, the head's 6 V from its switch to J2, the inputs' two lanes, the layer markers
FIDUCIALS = [(1.6, 29.8), (98.3, -2.4), (70.8, 55.8)]
MARKERS = (86.5, -6.6, 96.5, -4.4)                                      # the layers' numbers, 1 to 6, each in its own copper: nothing else on any layer here
MARGIN = {"U10": 0.3, "U21": 0.25, "U22": 0.25, "U40": 0.3, "U50": 0.3, "U20": 0.3, "U60": 0.2, "J8": 0.1, "J7": 0.1}


def region(ref, block):
    """The rectangle a free part must stay in."""
    n = int(re.sub(r"\D", "", ref))
    if ref.startswith("TP"):
        return 8, SOUTH + 0.5, 86, 57.4
    if ref == "FB21":                                                   # both converters' ferrites on the 1.8 V regulator's side, between them
        return 80, 33.5, 88, 37
    if ref == "FB22":
        return 80, 24.5, 88, 28
    if ref in ("FB30", "C3001", "R3001", "R3002", "C3002"):             # the drivers' supply and their middle voltage: between two chokes, not in the inputs' way at the east edge
        return 85.0, 17.2, 91.0, 21.9
    if block == "power":
        if ref == "U4" or n // 100 == 4:                                # 1.8 V for the converters' analog side: beside them
            return 79.5, 26.5, 88, 36.5
        if ref == "U6" or n // 100 == 6:                                # 2.5 V: the clock buffer and two balls
            return 58, -3.6, 80, 2.1                                    # (south of J2: the four inputs pass where it would else stand)
        if ref == "U5" or n // 100 == 5:
            return 69, 27, 81, 36.5
        if ref in ("U2", "U3", "L2", "L3") or n // 100 in (2, 3) and n > 3:
            return 20.8, SOUTH + 0.5, 55.5, 46
        return 14, -2, 46.5, 33.8
    if block == "head supply":
        return 32.2, SOUTH + 0.5, 62, 22
    if block == "ethernet":
        return 0.5, 27, 52.5, 57.5
    if block == "usb":
        return 20.8, 41, 64, 57.6
    if block == "clock":
        return 64, -1.0, 88, 40
    if block == "converters":
        return 67.5, 7.0, 88, 53
    return 0.5, SOUTH + 0.5, 99.5, 57.5


PLANES = {"GND", "3V3", "1V1", "1V8D", "2V5", "1V8A"}                   # reached through a pad's own via: no pull
WEIGHTS = {"VIN*": 3, "VBAT": 1.5, "U1_SW": 4, "V6": 0.6, "V6_S": 1, "V6H": 1, "U?_SW": 4, "U40_SW": 4, "1V0": 0.5, "1V8_USB": 0.4, "3V3_USB": 0.4, "3V3_ETH": 0.4, "1V8A_?": 0.4,
           "VOCM": 0.2, "3V3_DRV": 0.2, "2V5_CLK": 0.6, "MDI*": 2, "Y?_*": 3, "ETH_*": 1.0, "ETH_RST": 0.3, "PHYRSTB": 0.3, "ETH_INT": 0.3, "ETH_LED?": 0.3, "ETH_MD*": 0.5, "PHY_*": 1.2, "AD?_*": 1.0, "U2?_D*": 2, "U2?_OR": 2,
           "CK*": 1.5, "CLK*": 1.0, "CLK_SEL": 0.2, "TEST_CLK": 0.3, "MON_*": 0.15, "M_*": 0.6, "LED*": 0.3, "IMU_*": 0.5, "GNSS_*": 0.3, "J5_*": 0.8, "J6_*": 0.8, "U64_A": 1, "IO?": 0.2, "X?": 0.2, "UART*": 0.3,
           "SYNC?": 0.3, "HEAD_*": 0.3, "DRV_EN": 0.1, "ADC_*": 0.4, "VBAT_H": 0.5, "USB_*": 2, "USB_RST": 0.3, "VBUS": 0.6, "CC?": 1, "TCK": 0.5, "T??": 0.4, "FT_*": 1, "FL_*": 1, "EE_*": 0.6}


def springs():
    """(part, pad, the part it serves, the pin it serves, weight). A bypass capacitor to its own pin, a resistor to the pin that drives it."""
    s = []

    def to(chip, w, **parts):
        for ref, pin in parts.items():
            s.append((ref, "1", chip, str(pin), w))
    # battery to 6 V: the loop C104/C103, U1, D2 is the one with the edges
    to("U1", 5, C104=2, D2=8)
    to("U1", 4, C102=2, C103=2, C111=1, L1=8, R113=5, R114=5, R115=6, C117=6, R116=4)
    s += [("C111", "2", "U1", "8", 3), ("R112", "1", "U1", "3", 3), ("R111", "2", "U1", "3", 3), ("C118", "2", "U1", "4", 3), ("C116", "1", "R115", "2", 3), ("C102", "2", "D2", "2", 2), ("C104", "2", "D2", "2", 3),
          ("R114", "1", "U1", "5", 3), ("R113", "2", "U1", "5", 3), ("R101", "1", "Q1", "1", 2), ("D3", "2", "Q1", "1", 2), ("D1", "1", "R102", "2", 1.5), ("C101", "1", "R102", "2", 1)]
    s += [("C%d" % k, "1", "L1", "2", 3) for k in (112, 113, 114, 115)]
    s += [("R801", "2", "U8", "10", 3), ("R802", "2", "U8", "8", 3), ("C801", "1", "U8", "10", 3), ("C801", "2", "U8", "9", 3), ("C802", "1", "U8", "6", 4)]
    for u, k in (("U2", 2), ("U3", 3)):
        c = "C%d" % k
        to(u, 5, **{c + "03": 6, "L%d" % k: 2})
        s += [(c + "03", "2", u, "7", 4), (c + "02", "1", u, "6", 4), (c + "02", "2", u, "4", 2), (c + "04", "1", u, "3", 3), (c + "05", "1", "L%d" % k, "2", 2), (c + "06", "1", "L%d" % k, "2", 1.5), (c + "04", "2", u, "4", 2),
              (c + "01", "1", u, "8", 4), ("R%d04" % k, "1", u, "10", 4), ("R%d05" % k, "2", u, "9", 4), ("R%d06" % k, "1", u, "9", 4), ("R%d01" % k, "2", u, "1", 2), ("R%d02" % k, "1", u, "1", 2), ("R%d03" % k, "2", u, "1", 2), (c + "07", "2", "R%d03" % k, "1", 3)]
    for u in "456":
        s += [("C%s01" % u, "1", "U" + u, "1", 4), ("C%s02" % u, "1", "U" + u, "5", 4)]
    s += [("FB1", "2", "U7", "5", 1.5), ("C703", "1", "U7", "5", 5), ("C701", "1", "U7", "5", 3), ("C702", "1", "U7", "5", 2.5), ("C706", "1", "U7", "6", 4), ("C704", "1", "U7", "7", 3), ("R701", "1", "U7", "9", 4), ("R6135", "1", "U7", "9", 4),
          ("C705", "1", "U7", "10", 3), ("R702", "2", "U7", "2", 3), ("R703", "1", "U7", "2", 3), ("R704", "1", "U7", "1", 1), ("R705", "2", "U7", "4", 1), ("C706", "1", "J2", "38", 2), ("U7", "6", "J2", "38", 3), ("F2", "2", "J2", "40", 2)]
    s += [("R711", "1", "J2", "23", 0.3), ("R721", "1", "J2", "27", 0.3), ("R731", "1", "J2", "28", 0.3)]
    # clocks
    to("U20", 4, C2002=5, C2003=5, C2001=5, C2004=8, R2001=6, R2003=2)
    s += [("R2001", "2", "U20", "7", 4), ("R2002", "2", "U20", "2", 1), ("R2004", "2", "U20", "3", 2), ("R2005", "1", "U20", "3", 2), ("FB20", "2", "U20", "5", 1), ("R2006", "1", "U10", "K1", 3), ("R2006", "2", "U10", "K2", 3)]
    for u, k in (("U21", 21), ("U22", 22)):
        n = str(k)
        a = "20" + ("1" if k == 21 else "2")
        s += [("C%s1" % a, "2", u, "1", 4), ("C%s2" % a, "2", u, "2", 4), ("R%s1" % a, "1", "C%s1" % a, "1", 3), ("R%s1" % a, "2", "C%s2" % a, "1", 3)]
        for c, pin, w in (("02", 49, 5), ("03", 54, 5), ("04", 60, 5), ("05", 64, 5), ("07", 10, 5), ("08", 19, 5), ("09", 28, 8), ("10", 37, 8), ("06", 28, 1.5), ("01", 50, 1.5), ("11", 55, 3), ("12", 55, 5), ("13", 57, 4)):
            s.append(("C" + n + c, "1", u, str(pin), w))
        s += [("R" + n + "01", "1", u, "58", 5), ("R" + n + "02", "2", u, "46", 1), ("FB" + n, "2", u, "64" if k == 21 else "49", 0.8), ("FB" + n, "1", "U4", "5", 1.5)]
        for j, pin in enumerate((27, 29, 30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 42, 43, 24)):
            s.append(("R%s%d" % (n, 11 + j), "1", u, str(pin), 4))
    s += [("C3001", "1", "FB30", "2", 1.5), ("C3002", "1", "R3002", "1", 2), ("R3001", "2", "R3002", "1", 2), ("R3002", "1", "U32", "2", 0.5), ("FB30", "2", "U32", "3", 0.5)]
    # the FPGA: capacitors stand round it, none can stand under it (one face only): each edge gets some of every supply
    for c, ball in dict(C1001="L10", C1002="L9", C1003="G6", C1004="L10", C1005="L9", C1006="L8", C1007="G9", C1008="G7", C1009="G6", C1011="L7", C1012="L7", C1013="G11", C1021="K11", C1022="P10", C1023="P10",
                        C1024="L11", C1025="L6", C1026="K11", C1027="J11", C1028="H11", C1029="F11", C1030="F10", C1031="F7", C1041="J6", C1042="J6", C1043="J7", C1044="H6", C1045="H7").items():
        s.append((c, "1", "U10", ball, 2.5))
    s += [("C1101", "1", "U11", "8", 4), ("R1010", "1", "U10", "N9", 2.5), ("R1012", "2", "R1010", "1", 1.5), ("R1013", "2", "U11", "5", 2.5), ("R1014", "2", "U11", "2", 4), ("C1201", "1", "Y1", "4", 4), ("R1011", "1", "Y1", "3", 4), ("Y1", "3", "U10", "C8", 3), ("C1050", "1", "U10", "R9", 0.5)]
    # Ethernet: a series resistor stands at the pin that drives
    for r, ball in dict(R4001="C16", R4002="B16", R4003="B15", R4004="C15", R4005="E15", R4006="D16").items():
        s.append((r, "1", "U10", ball, 3))
    to("U40", 3.5, R4007=25, R4008=24, R4009=23, R4010=22, R4011=26, R4012=27, R4032=39)
    to("U40", 5, C4002=3, C4003=8, C4004=21, C4012=11, C4013=29, C4014=40, C4021=28, L40=30)
    s += [("C4005", "1", "U40", "38", 7), ("C5012", "1", "U50", "4", 7), ("C4001", "1", "L40", "2", 4), ("C4011", "1", "U40", "29", 2), ("FB40", "2", "U40", "40", 0.8), ("Y2", "1", "U40", "36", 3), ("Y2", "3", "U40", "37", 3), ("C4041", "1", "Y2", "1", 3), ("C4042", "1", "Y2", "3", 3),
          ("C4051", "1", "J3", "1", 3), ("R4023", "2", "U40", "25", 1), ("R4024", "2", "U40", "24", 1), ("R4025", "2", "U40", "22", 1)]
    # USB
    to("U50", 5, C5001=49, C5002=12, C5003=37, C5004=64, C5013=9, C5022=20, C5023=31, C5024=42, C5025=56, R5005=6, R5001=16, R5002=17, R5003=19)
    s += [("C5011", "1", "U50", "4", 2), ("C5021", "1", "U50", "50", 3), ("Y3", "1", "U50", "2", 3), ("Y3", "3", "U50", "3", 3), ("C5031", "1", "Y3", "1", 3), ("C5032", "1", "Y3", "3", 3), ("R5004", "1", "U10", "M10", 2.5),
          ("D5", "1", "J4", "A7", 4), ("D5", "3", "J4", "A6", 4), ("C5201", "1", "D5", "5", 3), ("R5201", "1", "J4", "A5", 2), ("R5202", "1", "J4", "B5", 2), ("C5101", "1", "U51", "6", 4), ("FB50", "2", "U50", "4", 0.8),
          ("U51", "3", "U50", "61", 1)]
    s += [("C6001", "1", "J5", "1", 2), ("D6", "1", "J5", "1", 1), ("C6401", "1", "U64", "5", 4), ("C6011", "1", "U60", "8", 4), ("C6012", "1", "U60", "5", 4), ("C6101", "1", "U61", "8", 4), ("C6102", "1", "U62", "8", 4), ("C6301", "1", "U63", "6", 4)]
    for r, u, pins in (("61", "U61", (4, 5, 6, 7)), ("61", "U62", (4, 5, 6, 7))):
        first = 11 if u == "U61" else 32
        for k, pin in enumerate(pins):
            c = ("C6111", "C6112", "C6113", "C6131")[k] if u == "U61" else "C613%d" % (2 + k)
            s.append((c, "1", u, str(pin), 2.5))
    s += [(t, "1", u, p, 1.2) for t, u, p in (("TP1", "FB1", "1"), ("TP2", "C706", "1"), ("TP3", "C205", "1"), ("TP4", "C306", "1"), ("TP5", "C402", "1"), ("TP6", "C502", "1"), ("TP7", "C602", "1"), ("TP8", "C4001", "1"))]
    s = [q for q in s if q[0] not in UNDER and q[0] not in BEHIND]
    for ref, led in (("R1311", "D11"), ("R1321", "D12"), ("R1331", "D13"), ("R1341", "D14"), ("R1351", "D15")):
        s.append((ref, "2", led, "2", 3))
    return s


def load():
    c = circuit.build()
    F = json.load(open(GEOMETRY))
    for r, p in c.parts.items():
        p.ref = r
    return c, F


def fixed(c):
    at = dict(FIXED, **cells())
    for r, k in LAMPS.items():
        at[r] = (60.9 + 1.9 * k, 56.1, 270)
    return at


def turn(q, rot):
    for _ in range(int(round(rot / 90)) % 4):
        q = (q[1], -q[2], q[3], -q[0])
    return q


def court(ref, c, F, at, margin=0.0):
    x, y, rot = at[:3]
    q = turn(F[footprint(ref, c.parts[ref])]["court"], rot)
    return x + q[0] - margin, y + q[1] - margin, x + q[2] + margin, y + q[3] + margin


J2_COURT = (j2_pin(39)[0] - 1.1, J2_PIN1[1] - 1.1, J2_PIN1[0] + 1.1, J2_PIN1[1] + 2.54 + 1.1)       # its pins come through on this face


def job(c, F, seed, iters, T0, start=None):
    """The annealer's input. A group is one body to it, with all its parts' pads; its outline is the box round theirs."""
    inside = {r: g for g, cell in GROUPS.items() for r in cell}
    bodies = [r for r in c.parts if inside.get(r, r) == r and r not in UNDER and r not in BEHIND]
    L, padno, nets = [], {}, {}
    hand = fixed(c)
    for r, p in c.parts.items():
        for n in p.net.values():
            if n and n not in PLANES:
                nets.setdefault(n, set()).add(r)
    live = {n: k for k, n in enumerate(sorted(n for n, v in nets.items() if len(v) > 1))}

    def net(r, num):
        d = c.parts[r].net
        return live.get(d.get(num, d.get(int(num) if num.isdigit() else num)), -1)
    for i, r in enumerate(bodies):
        x, y, rot = hand.get(r) or (start or {}).get(r) or (-999, -999, 0)
        m, reg = MARGIN.get(r, 0.03), region(r, c.parts[r].block)
        if r == "J2":
            L.append("1 %.3f %.3f %.3f %.3f 0 0 0 40 0 -8 100 58" % J2_COURT)
            for n in range(1, 41):
                padno.setdefault((r, str(n)), []).append((i, n - 1))
                L.append("%.4f %.4f 1.7 1.7 %d" % (*j2_pin(n), net(r, str(n))))
            continue
        cell = GROUPS.get(r) or {r: (0, 0, 0)}
        boxes = [court(q, c, F, at) for q, at in cell.items()]
        pads = []
        for q, at in cell.items():
            for num, bs in pad_boxes(q, c, F, at).items():
                for s in bs if num else ():
                    padno.setdefault((q, num), []).append((i, len(pads)))
                    pads.append("%.4f %.4f %.4f %.4f %d" % ((s[0] + s[2]) / 2, (s[1] + s[3]) / 2, s[2] - s[0], s[3] - s[1], net(q, num)))
        q = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
        L.append("%d %.3f %.3f %.3f %.3f %.3f %.3f %d %d %.3f %.3f %.3f %.3f" % (r in hand, q[0] - m, q[1] - m, q[2] + m, q[3] + m, x, y, int(round(rot / 90)) % 4, len(pads), *reg))
        L += pads
    for x0, y0, x1, y1 in KEEP:
        L.append("1 %.3f %.3f %.3f %.3f 0 0 0 0 0 -8 100 58" % (x0, y0, x1, y1))
    out = ["%d %g %g" % (seed, iters, T0), str(len(bodies) + len(KEEP))] + L + [str(len(live))]
    for n in sorted(live, key=live.get):
        out.append("%.3f" % next((v for k, v in WEIGHTS.items() if fnmatch.fnmatchcase(n, k)), 0.6))
    S = ["%d %d %d %d %.3f" % (*padno[(a, pa)][0], *padno[(b, pb)][0], w) for a, pa, b, pb, w in springs()]
    return "\n".join(out + [str(len(S))] + S + ["0"]) + "\n", bodies


def run(text):
    r = subprocess.run(["nice", "-n", "19", EXE], input=text, text=True, capture_output=True, check=True)
    rows = r.stdout.splitlines()
    return [float(v) for v in rows[0].split()], [tuple(float(v) for v in x.split()) for x in rows[1:]]


def solve(seeds, T0, iters, start=None, first=0):
    c, F = load()
    src = os.path.join(HERE, "place", "anneal.cpp")
    if not os.path.exists(EXE) or os.path.getmtime(EXE) < os.path.getmtime(src):
        subprocess.run(["g++", "-O3", "-march=native", "-o", EXE, src], check=True)
    jobs = [job(c, F, first + k + 1, iters, T0, start) for k in range(seeds)]
    best = None
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        for k, (cost, rows) in enumerate(ex.map(run, [j[0] for j in jobs])):
            print("seed %d: nets and springs %.0f, overlap %.2f, outside %.2f" % (first + k + 1, *cost), flush=True)
            score = cost[0] + 60 * (cost[1] + cost[2])
            if best is None or score < best[0]:
                best = (score, rows, jobs[k][1])
    at = {}
    for r, (x, y, rot) in zip(best[2], best[1]):
        if r != "J2":
            at.update({q: list(v) for q, v in turned(GROUPS.get(r) or {r: (0, 0, 0)}, x, y, int(rot) * 90).items()})
    with open(KEPT, "w") as f:
        f.write("{\n" + ",\n".join('"%s": %s' % (r, json.dumps(q)) for r, q in at.items()) + "\n}\n")
    return at


def places():
    """ref -> (x, y, turn) of every part on the lower face; what is fixed by hand comes from this file, the rest from at.json."""
    c, F = load()
    at = {r: tuple(q) for r, q in json.load(open(KEPT)).items()}
    at.update(fixed(c))
    at.update(back(c, F))
    missing = [r for r in c.parts if r not in at and r != "J2"]
    if missing:
        raise SystemExit("no place for %s: python3 digitizer/gen/dplace.py polish" % " ".join(missing))
    return c, F, {r: at[r] for r in c.parts if r != "J2"}


def pad_boxes(ref, c, F, at):
    x, y, rot = at[:3]                                                  # (a two-ended part on the back has its ends where the same turn puts them on the front)
    out = {}
    for a in F[footprint(ref, c.parts[ref])]["pads"]:
        q = turn(a[3:7], rot)
        out.setdefault(a[0], []).append((x + q[0], y + q[1], x + q[2], y + q[3]))
    return out


def gap(a, b):
    return math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))


def check(verbose=True):
    c, F, at = places()
    bad = []
    boxes = {r: court(r, c, F, q) for r, q in at.items()}
    boxes["J2"] = J2_COURT
    upper = {r for r, q in at.items() if len(q) > 3}
    through = {"J1", "J2", "J3", "J7", "J8"}
    refs = list(boxes)
    for i, r in enumerate(refs):
        a = boxes[r]
        if r not in ("J1", "J3", "J4", "J5", "J6", "J2") and (a[0] < 0.3 or a[1] < SOUTH + 0.3 or a[2] > W - 0.3 or a[3] > H - 0.3):
            bad.append("%s stands over the edge" % r)
        for q in refs[i + 1:]:
            b = boxes[q]
            if (r in upper) != (q in upper) and not through & {r, q} or {r, q} <= set(UNDER):       # (those have their own spacing: 0.3 mm between pads)
                continue
            w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if w > 0.02 and h > 0.02:
                bad.append("%s and %s overlap by %.2f x %.2f" % (r, q, w, h))
        for x, y in HOLES:
            d = math.hypot(max(0, a[0] - x, x - a[2]), max(0, a[1] - y, y - a[3]))
            if d < (4.0 if r in upper else 3.35) and r != "J3":                                  # the washer of an M3 screw is 7 mm, and a courtyard is 0.2 mm more than its part; the jack's own body stops 0.7 mm short of it
                bad.append("%s stands %.2f mm from a screw's middle" % (r, d))
    far = []
    for a, pa, b, pb, w in springs():
        if b == "J2":
            x, y = j2_pin(int(pb))
            q = [(x - .85, y - .85, x + .85, y + .85)]
        else:
            q = pad_boxes(b, c, F, at[b])[pb]
        d = min(gap(p, s) for p in pad_boxes(a, c, F, at[a])[pa] for s in q)
        lim = 12 if a == "R5004" else 2.0 if a in ("R2101", "R2201") else 9.5 if b == "U10" else 5.0 if a == "C103" else 3.2 if a == "R206" else 4.2 if (a, b) in (("D2", "U1"), ("L1", "U1")) else 1.6 if w >= 5 else 3.0 if w >= 4 else 5.0 if w >= 2.5 else 1e9
        if d > lim:
            far.append("%s.%s is %.1f mm from %s.%s (wanted under %.1f)" % (a, pa, d, b, pb, lim))
    if verbose:
        area = sum((b[2] - b[0]) * (b[3] - b[1]) for r, b in boxes.items())
        print("%d parts, their outlines %.0f mm2 of %.0f" % (len(at) + 1, area, W * (H - SOUTH)))
        print("\n".join(bad + far) or "no overlap, every small part near its pin")
    return bad, far


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["solve"]:
        solve(int(a[1]) if len(a) > 1 else 3, 12, 60000, first=int(a[2]) if len(a) > 2 else 0)
    elif a[:1] == ["polish"]:
        at = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
        solve(int(a[1]) if len(a) > 1 else 3, 0.6, 40000, start=at)
    b, f = check()
    sys.exit(bool(b))
