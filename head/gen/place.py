"""Where every part of DroneSAR-C stands. Board millimetres: (0, 0) is the north-west corner seen from the top, x east, y south.

    TX_H   TX_V                                  the transmitter's jacks, north edge
  +--o-------o--------------------------------+
  | [ transmitter ]  [ synthesizer ] [ rx 1   o   receiver 1, east edge
  | [ BMI-S-205   ]  [ BMI-S-203   ] [ rx 2   o   receiver 2
  |  regulators       clock, slow     bench jacks
  +-----------------[ 2 x 20 pins, on the back ]

The signal walks through the parts in the schematic's order: oscillator and buffer down the synthesizer's west side, the star, then west
through attenuator and amplifier, or east to the two mixers. Each can's RF lines pass its wall in one of the notches between its feet.
`put` places a part by its centre, `hang` a two-pin part by one of its pads: the pad stands on a point (a line, a pin's exit) and the part
points away from it. Geometry is KiCad's own (tools/fp_geometry.py); nothing here is a remembered size.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GEOM = json.load(open(os.path.join(os.path.dirname(HERE), "build", "fp_geometry.json")))
import sys                                                              # noqa: E402
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
import circuit                                                          # noqa: E402

W, H = 100.0, 58.0
HOLES = [(3.5, 3.5), (96.5, 3.5), (3.5, 54.5), (96.5, 54.5)]
HOLE_KEEP = 3.5
P = {}                                                  # ref: (x, y, turn), KiCad's turn: anticlockwise, degrees
BACK = {"J20"}                                          # on the back: the digitizer is under this board
_C = circuit.build()
STOCK = {("R", "0402"): "Resistor_SMD:R_0402_1005Metric", ("C", "0402"): "Capacitor_SMD:C_0402_1005Metric",
         ("L", "0402"): "Inductor_SMD:L_0402_1005Metric", ("C", "0603"): "Capacitor_SMD:C_0603_1608Metric",
         ("R", "0603"): "Resistor_SMD:R_0603_1608Metric", ("R", "0805"): "Resistor_SMD:R_0805_2012Metric",
         ("C", "0805"): "Capacitor_SMD:C_0805_2012Metric", ("C", "1206"): "Capacitor_SMD:C_1206_3216Metric"}


def fpid(ref):
    t = _C.parts[ref].type
    return STOCK.get((t.prefix, t.footprint), t.footprint)


def geom(ref):
    return GEOM[fpid(ref)]


def turn(p, a, back=False):
    """A footprint's own point on the board, as KiCad turns it. On the back KiCad mirrors x first."""
    x, y = (-p[0], p[1]) if back else p
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x * c + y * s, -x * s + y * c


def put(ref, x, y, a=0):
    assert ref in _C.parts, ref
    assert ref not in P, "%s placed twice" % ref
    P[ref] = (round(x, 4), round(y, 4), a % 360)


def local(ref, num):
    """A pad's place in its footprint; the largest of its number (a paddle, not its vias)."""
    c = [p for p in geom(ref)["pads"] if p["n"] == str(num)]
    q = max(c, key=lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))
    return q["at"]


def pin(ref, num):
    x, y, a = P[ref]
    dx, dy = turn(local(ref, num), a, ref in BACK)
    return x + dx, y + dy


SIDE = {"R": 0, "U": 90, "L": 180, "D": 270}


def hang(ref, num, at, way):
    """Pad `num` of a two-pin part on the point `at`; the part extends to the Right, Up, Left or Down of it."""
    a = SIDE[way] if str(num) == "1" else SIDE[way] + 180
    dx, dy = turn(local(ref, num), a)
    put(ref, at[0] - dx, at[1] - dy, a)


def other(ref, num):
    return pin(ref, 2 if str(num) == "1" else 1)


def net_pad(ref, net):
    return next(n for n, v in _C.parts[ref].net.items() if v == net)


def shunt(ref, net, at, way):
    """A part from a line to somewhere: the pad that is on `net` stands on the line."""
    hang(ref, net_pad(ref, net), at, way)


# ---- the shield frames: centre, turn. Their feet stand on lands 1 mm wide; the gaps between are where lines cross
CANS = {"SH1": (19.85, 21.2, 0), "SH2": (53.1, 21.0, 0), "SH3": (80.0, 20.5, 90)}


def jacks():
    put("J1", 10.85, 0, 90)                             # H
    put("J2", 28.85, 0, 90)                             # V
    put("J3", W, 11.5, 0)
    put("J4", W, 29.5, 0)
    put("J20", 90.2, 54.74, 270)                        # on the back: pin 1 at the east end


def shunts(at, up=None, down=None):
    """Two parts on one point of a line that runs east-west, one each way: their pads stand off its middle and touch its edges."""
    for r, net, s in ((up, None, -1), (down, None, 1)):
        if r:
            ref, net = r
            shunt(ref, net, (at[0], at[1] + 0.42 * s), "U" if s < 0 else "D")


def synthesizer():
    """The oscillator, a pad, the buffer and the filter down the west side, then east to the star; the loop round the synthesizer chip east of it."""
    x = 45.85                                           # the line down from the oscillator
    put("U2", x - 0.25, 11.9, 270)
    shunt("R201", "VCO", (x, 15.0), "L")
    shunt("R202", "VCO", (x, 15.95), "D")
    shunt("R203", "BUF_IN", (x, 17.9), "L")
    shunt("C402", "BUF_IN", (x, 18.8), "D")
    shunt("C401", "LNA4_I", (x, 20.5), "L")
    put("U4", x - 0.25, 22.4, 270)
    shunt("R401", "LNA4_B", (47.45, 21.5), "R")
    shunt("C403", "5V_RX", (48.5, 22.5), "D")
    shunt("L401", "LNA4_O", (x, 24.2), "L")
    shunt("C404", "5V_RX", (44.05, 24.8), "D")
    shunt("C405", "5V_RX", (43.1, 24.8), "D")
    shunt("C406", "LNA4_O", (x, 25.1), "D")
    y = 26.9                                            # then east
    shunt("C407", "BUF_OUT", (x + 0.75, y + 0.35), "D")
    put("FL1", x + 2.6, y, 0)
    s = x + 3.95                                        # SYN
    shunts((s, y), up=("R501", "SYN"), down=("R503", "SYN"))
    shunt("R411", "SYN", (s + 0.95, y), "R")
    mx = other("R411", net_pad("R411", "SYN"))[0]
    shunt("R413", "STAR_41", (mx + 0.95, y), "R")
    shunt("R412", "STAR_41", (mx + 0.1, y + 0.8), "D")

    put("U1", 57.2, 19.4, 0)
    shunt("C501", "FIN", (54.1, 19.2), "L")
    shunt("R502", "FIN_T", (52.35, 19.0), "U")
    shunt("C502", "FIN_N", (54.1, 20.35), "L")
    shunt("R504", "FIN_R", (52.35, 20.55), "D")
    shunt("C111", "3V3_PLL", (54.1, 21.35), "L")        # pin 6
    shunt("C112", "3V3_PLL", (55.35, 22.75), "D")       # pins 7 and 8
    shunt("C113", "3V3_PLL", (56.15, 22.75), "D")
    shunt("C102", "OSCIN", (57.0, 22.75), "D")
    shunt("C103", "OSCIN_N", (57.85, 22.75), "D")
    shunt("R104", "REF_N", (58.8, 23.7), "R")
    shunt("C114", "3V3_PLL", (60.4, 17.85), "R")        # pin 18
    shunt("C115", "3V3_PLL", (59.1, 16.2), "U")         # pin 19
    shunt("C116", "3V3_PLL", (60.0, 16.2), "U")
    shunt("C118", "5V_CP", (56.99, 16.2), "U")          # pin 22
    shunt("C117", "5V_CP", (58.0, 15.65), "U")          # room below it for the vias of pins 20 and 21
    shunt("R112", "PLL_CE", (60.5, 21.2), "R")
    # the loop: charge pump, op amp, tuning voltage
    put("U3", 53.1, 11.75, 180)
    shunt("R301", "CP", (56.2, 16.25), "U")
    shunt("C301", "CP", (55.3, 16.35), "L")
    shunt("R302", "LF_IN", (55.1, 15.0), "L")
    shunt("C302", "LF_Z", (53.1, 15.15), "L")
    shunt("C303", "LF_IN", (53.2, 16.5), "L")
    shunt("R303", "VTUNE", (48.95, 11.35), "D")
    shunt("C304", "VTUNE", (48.95, 10.45), "U")
    shunt("C306", "9V0", (49.95, 14.75), "D")
    shunt("C201", "3V0_VCO", (48.6, 13.6), "D")          # room beside it for the op amp's supply
    shunt("C202", "3V0_VCO", (47.6, 15.1), "D")
    shunt("C305", "LF_REF", (58.0, 11.2), "R")
    shunt("R304", "LF_REF", (58.0, 12.2), "R")
    shunt("R305", "LF_REF", (58.0, 10.2), "R")
    shunt("R111", "5V_CP", (60.1, 13.2), "R")
    # its two regulators
    put("U44", 62.2, 30.9, 0)
    shunt("C4401", "5V_RX", (59.6, 29.7), "D")
    shunt("C4402", "3V3_PLL", (64.6, 30.0), "D")
    put("U45", 55.6, 30.9, 0)
    shunt("C4501", "5V_RX", (53.0, 30.0), "D")
    shunt("C4502", "3V0_VCO", (58.0, 30.0), "D")


def _monitor():
    shunt("R5311", "LF_OUT", (51.3, 17.5), "L")


def transmitter():
    """West through the 8 dB pad and the attenuator, up to the amplifier, west again, and north through filter and switch to the jacks."""
    y = 29.5
    shunt("R1101", "TX_A", (37.3, y), "U")
    shunt("R1102", "TX_A", (36.5, y), "L")
    shunt("R1103", "TX_B", (34.7, y), "U")
    put("U11", 31.7, y + 0.75, 180)
    shunt("C1102", "3V3_D", (35.0, 31.0), "R")
    shunt("C1101", "3V3_D", (35.0, 32.0), "R")
    pa = (24.0, 24.6)
    put("U12", *pa, 180)
    shunt("C1201", "PA_IN", (26.95, pa[1]), "R")
    shunt("C1209", "PA_OUT", (21.05, pa[1]), "L")
    shunt("C1205", "5V_PA", (24.0, 27.7), "D")          # pin 18: 220 pF damped by 2 ohm, 10 uF
    shunt("R1202", "PA_D1", (24.0, 29.5), "D")
    shunt("C1204", "5V_PA", (22.7, 28.0), "L")
    shunt("C1203", "5V_PA", (24.85, 27.7), "D")
    shunt("C1202", "PA_V1", (25.7, 27.7), "D")
    shunt("R1201", "PA_V1", (26.55, 27.7), "D")
    shunt("C1207", "5V_PA", (23.6, 21.5), "U")          # pin 9
    shunt("R1203", "PA_D2", (23.6, 19.7), "U")
    shunt("C1206", "5V_PA", (25.1, 21.2), "R")
    shunt("C1208", "PA_DET", (22.7, 21.5), "U")
    shunt("R1204", "PA_DET", (21.8, 21.5), "U")
    sw = (18.4, 14.6)
    put("U13", *sw, 180)
    x = sw[0] + 0.25
    put("FL2", x, 20.1, 90)
    shunt("R1301", "TX_SW", (x, 17.45), "L")
    shunt("C1302", "3V3_D", (15.1, 14.85), "L")
    shunt("C1301", "3V3_D", (15.1, 15.8), "L")
    shunt("R1302", "TX_NC", (19.4, 11.75), "R")
    for ref, jack in (("C1303", "J1"), ("C1304", "J2")):
        shunt(ref, _C.parts[jack].net["1"], (P[jack][0], 6.3), "D")
    for ref, jack, s in (("R1303", "J1", -1), ("R1304", "J2", 1)):       # what lets a charged antenna down: its pad stands off the line's middle and touches its edge
        shunt(ref, _C.parts[jack].net["1"], (P[jack][0] + 0.42 * s, 5.2), "L" if s < 0 else "R")
    y = pin("U13", net_pad("U13", "TX_LOAD"))[1]        # the load: a ladder along one straight line, and the calibration's tap at its first rung
    shunts((21.6, y), up=("R1401", "TX_LOAD"), down=("R1403", "TX_LOAD"))
    put("R1402", 21.6 + 1.31, y, 0)
    shunts((21.6 + 2.62, y), up=("R1405", "LOAD_A"))
    put("R1406", 21.6 + 3.93, y, 0)
    shunts((21.6 + 5.24, y), up=("R1407", "LOAD_B"))
    shunt("C1401", "CAL_A", (21.6, 17.9), "D")
    put("U52", 14.5, 28.6, 0)                           # 6 mm from the amplifier's edge, west of the line to the filter
    shunt("C5201", "3V3_D", (16.61, 26.4), "U")


def receiver(k):
    """West from the jack: filter, amplifier, balun, mixer; the mixer's oscillator comes to meet it. The I amplifier north of the line, Q south."""
    n, y = 10 * (k + 1), 11.5 if k == 1 else 29.5
    m, u = n + 2, n + 1
    ant = "ANT_R%d" % k
    if k == 1:                                          # the calibration comes from between the receivers
        shunts((94.95, y), up=("D%d" % n, ant))
        shunts((94.1, y), down=("R1431", ant))
    else:
        shunts((94.95, y), down=("D%d" % n, ant))
        shunts((94.1, y), up=("R1432", ant))
    put("FL%d" % n, 90.75, y, 180)
    shunt("C%d02" % u, "RX%d_F" % k, (89.38, y), "L")
    shunt("C%d01" % u, "LNA%d_I" % u, (87.6, y), "U")
    put("U%d" % u, 85.9, y - 0.25, 180)
    shunt("L%d01" % u, "LNA%d_O" % u, (83.95, y), "D")
    shunt("C%d06" % u, "LNA%d_O" % u, (83.2, y), "L")
    shunt("C%d07" % u, "RX%d_A" % k, (81.5, y), "U")
    shunt("C%d04" % u, "5V_RX", (83.1, y + 1.45), "L")
    shunt("C%d05" % u, "5V_RX", (83.1, y + 2.35), "L")
    shunt("R%d01" % u, "LNA%d_B" % u, (86.9, y + 1.35), "L")
    shunt("C%d03" % u, "5V_RX", (85.8, y + 2.3), "R")
    yc = y + 0.275
    put("T%d" % n, 80.45, yc, 180)
    shunt("C%d01" % m, "RX%d_BP" % k, (79.45, yc - 0.6), "L")
    shunt("C%d02" % m, "RX%d_BN" % k, (79.45, yc + 0.6), "L")
    put("U%d" % m, 75.6, yc, 270)
    shunt("C%d04" % m, "LO%d_BN" % k, (71.75, yc - 0.6), "R")
    shunt("C%d03" % m, "LO%d_BP" % k, (71.75, yc + 0.6), "R")
    put("T%d" % (n + 1), 70.7, yc, 0)
    shunt("C%d21" % m, "5V_RX", (74.1, yc - 3.0), "L")  # VCC1, VCC2, VCC3: 100 pF nearest, then 100 nF
    shunt("C%d11" % m, "5V_RX", (74.1, yc - 3.9), "L")
    shunt("C%d22" % m, "5V_RX", (74.1, yc + 3.0), "L")
    shunt("C%d12" % m, "5V_RX", (74.1, yc + 3.9), "L")
    shunt("C%d23" % m, "5V_RX", (78.2, yc - 1.75), "R")
    shunt("C%d13" % m, "5V_RX", (78.2, yc - 2.7), "R")
    if_amplifier("U%d" % (n + 3), "I%d" % k, 85.6, y - 5.7)
    if_amplifier("U%d" % (n + 4), "Q%d" % k, 85.6, y + 6.1)


def if_amplifier(ref, name, x, y):
    """The feedback, the capacitor across the inputs and the last resistors at the amplifier's pins; what couples in stands west of them."""
    n = ref[1:]
    a = "A" + n
    put(ref, x, y, 0)
    for k, s, inp, leg in ((1, -1, "P", "HI"), (2, 1, "N", "LO")):
        i = "%s_I%s" % (a, inp)
        shunt("C%s0%d" % (n, k), "%s_%s" % (name, leg), (x - 8.0, y + 0.8 * s), "R")
        shunt("R%s0%d" % (n, k), "%s_C%d" % (a, k), (x - 5.4, y + 0.8 * s), "R")
        shunt("R%s1%d" % (n, k), i, (x - 3.45, y + 1.72 * s), "R")
        shunt("C%s1%d" % (n, k), i, (x - 3.45, y + 2.6 * s), "R")
    shunt("C%s24" % n, a + "_IP", (x - 2.85, y - 0.48), "D")
    shunt("R%s31" % n, a + "_OP", (x + 2.95, y + 0.55), "R")
    shunt("R%s32" % n, a + "_ON", (x + 2.95, y - 0.55), "R")
    shunt("C%s21" % n, a + "_CM", (x + 2.75, y + 1.6), "R")
    shunt("C%s22" % n, "5V_RX", (x + 0.1, y + 2.6), "R")
    shunt("C%s23" % n, "5V_RX", (x + 2.75, y + 2.6), "R")


def mixers_oscillator():
    """The second star, in the middle between the two mixers."""
    shunt("R421", "LO", (69.1, 22.55), "U")
    shunt("R422", "STAR_42", (69.1, 20.55), "U")
    shunt("R423", "STAR_42", (70.05, 21.1), "R")


def calibration():
    """The chopper and its star between the receivers' jacks, outside every can."""
    y = 20.5
    put("U14", 98.0, y, 0)
    shunt("C1403", "CAL_C", (96.75, y - 0.45), "L")
    shunt("R1411", "CAL_D", (95.0, y - 0.45), "L")
    shunt("R1412", "STAR_141", (94.0, y - 1.35), "U")
    shunt("R1413", "STAR_141", (94.0, y + 0.45), "D")
    shunt("C1402", "CAL_P", (96.75, y + 0.6), "D")
    shunt("R1404", "CAL_Q", (95.9, y + 1.55), "D")
    shunt("C1405", "CHOP_N", (98.7, y - 1.35), "U")
    shunt("C1404", "CHOP", (98.7, y + 1.5), "D")
    for k, s in ((1, -1), (2, 1)):
        yk = 11.5 if k == 1 else 29.5
        shunt("R%d" % (1420 + k), "CAL_%d" % k, (93.95, yk - 2.5 * s), "R")
    put("U15", 97.2, 16.6, 0)
    shunt("C1501", "3V3_D", (99.05, 16.3), "D")         # beside pin 5


def if_outputs():
    """Where the echoes leave: the last capacitor and resistor of each leg, its bench jack, the connector's pins under them."""
    for name, ref, x, jack in (("I1", "23", 89.5, "J7"), ("Q1", "24", 83.2, "J8"), ("I2", "33", 76.9, "J9"), ("Q2", "34", 70.6, "J10")):
        for k, leg, xc, xr in ((1, "P", -2.2, 0.95), (2, "N", -0.55, 1.85)):
            shunt("C%s3%d" % (ref, k), "A%s_H%s" % (ref, leg), (x + xc, 41.2), "D")
            shunt("R%s4%d" % (ref, k), name + leg, (x + xr, 42.75), "U")
        put(jack, x, 46.25, 0)


def clock():
    put("Y1", 55.6, 38.0, 0)
    shunt("C101", "3V3_PLL", (53.1, 37.17), "L")        # beside pin 4
    shunt("R101", "XO", (58.6, 39.6), "R")
    shunt("R102", "XO_R", (60.4, 38.6), "U")
    shunt("R103", "REF_D", (61.4, 36.4), "D")
    put("U6", 65.6, 42.2, 0)
    shunt("C601", "3V3_D", (62.9, 40.4), "D")
    put("U7", 51.2, 40.8, 180)
    shunt("C701", "3V3_D", (49.2, 42.4), "R")
    shunt("R701", "CLK_Y", (48.8, 40.2), "U")
    shunt("C702", "CLK_S", (47.75, 39.25), "L")
    put("J6", 42.6, 37.4, 0)
    put("J5", 48.85, 36.6, 0)
    put("U46", 61.2, 43.9, 180)
    shunt("C4601", "5V_RX", (63.8, 44.8), "D")
    shunt("C4602", "3V3_D", (58.6, 44.4), "D")


def digital():
    """Each line's 330 ohm over its connector pin, with its 10 k behind it."""
    col = {}
    for num, name in _C.parts["J20"].net.items():
        if int(num) >= 21 and name not in ("GND", "V6", "V12", "SDA", "SCL"):
            col[name] = pin("J20", num)[0] + (-0.58 if int(num) % 2 else 0.58)
    for k, net in enumerate(circuit.REST):
        shunt("R20%d1" % (k + 1), net, (col[net], 49.6), "U")
        shunt("R20%d2" % (k + 1), net + "_R", (col[net], 47.75), "U")
    for k, net in enumerate(("MISO", "RAMP_FLAG", "LOCK")):
        shunt("R21%d1" % (k + 1), net, (col[net], 49.6), "U")
    put("U51", 46.8, 47.4, 0)
    shunt("C5101", "3V3_D", (49.4, 46.0), "U")
    shunt("R5101", "SDA", (49.0, 49.4), "R")
    shunt("R5102", "SCL", (43.0, 49.0), "U")
    put("U53", 42.6, 44.2, 0)
    shunt("C5301", "3V3_D", (46.2, 44.2), "R")
    for k, net in enumerate(("MON_TUNE", "MON_V6", "MON_9V")):
        if k:                                           # R5311 stands at the op amp, so that what crosses the board is behind its resistance
            shunt("R53%d1" % (k + 1), net, (39.0 - 1.15 * k, 47.9), "D")
        shunt("R53%d2" % (k + 1), net, (39.0 - 1.15 * k, 46.9), "U")
        shunt("C53%d1" % (k + 1), net, (35.55 - 1.15 * k, 46.9), "U")


def power():
    for ref, x, rail in (("U41", 14.5, "5V_PA"), ("U42", 32.0, "5V_RX")):
        n, y = ref[1:], 41.0
        put(ref, x, y, 0)
        shunt("C%s01" % n, "V6", (x + 4.1, y - 2.6), "R")
        shunt("C%s02" % n, rail, (x - 4.1, y - 2.6), "L")
        shunt("C%s03" % n, rail, (x - 4.1, y - 0.4), "L")
        shunt("C%s04" % n, "NR_" + n, (x + 3.7, y - 0.2), "R")
    shunt("R4101", "SET32_41", (13.0, 44.4), "L")      # under the regulator's south row: the two that choose the amplifier's 5.0 or 3.4 V
    shunt("R4102", "SET16_41", (14.6, 44.4), "R")
    put("D1", 35.0, 54.6, 0)
    put("D2", 34.4, 51.0, 180)
    put("R4003", 39.4, 51.0, 0)                          # between pin 40 and the suppressor: the battery's lead ends here
    shunt("C4001", "V6", (29.6, 54.8), "L")
    shunt("C4002", "V6", (29.6, 52.2), "L")
    shunt("C4003", "V12F", (29.5, 50.0), "L")
    put("U43", 21.5, 47.8, 0)
    shunt("C4301", "V12F", (25.8, 46.8), "R")
    shunt("C4303", "NR_43", (25.6, 48.3), "R")
    shunt("C4302", "9V0", (17.2, 45.8), "L")
    shunt("C4304", "9V0", (17.3, 47.5), "D")
    shunt("R4301", "9V0", (16.4, 47.5), "D")
    shunt("R4302", "FB_9V", (16.4, 49.4), "D")
    for k in range(9):
        put("TP%d" % (k + 1), 7.7 + 2.2 * k, 55.9, 0)


def feet(ref):
    """The four strips a can's foot stands on, notches and all: (x0, y0, x1, y1)."""
    x, y, a = CANS[ref]
    q = [turn(p, a) for p, _, _ in geom_pads(ref)]
    x0, x1, y0, y1 = min(p[0] for p in q) + x, max(p[0] for p in q) + x, min(p[1] for p in q) + y, max(p[1] for p in q) + y
    m = 0.7
    return [(x0 - m, y0 - m, x1 + m, y0 + m), (x0 - m, y1 - m, x1 + m, y1 + m), (x0 - m, y0 - m, x0 + m, y1 + m), (x1 - m, y0 - m, x1 + m, y1 + m)]


def geom_pads(ref):
    return [(p["at"], p["box"], p["n"]) for p in geom(ref)["pads"]]


def everything():
    for ref, at in CANS.items():
        put(ref, *at)
    jacks()
    synthesizer()
    _monitor()
    transmitter()
    receiver(1)
    receiver(2)
    mixers_oscillator()
    calibration()
    if_outputs()
    clock()
    digital()
    power()


everything()
