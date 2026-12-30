#!/usr/bin/env python3
"""The connections said a second time, by pin number and from the data sheets, so that a wrong name in circuit.py or dlib.py meets something that differs.

Written because tools/prove_digitizer.py (2026-12-24) planted 45 faults and the rules on levels and supplies missed 17: a USB pair crossed, a clock crossed,
an Ethernet bit on the wrong line. Each is a good circuit electrically and a dead board.

WIRES: (part, pin, part, pin, how many two-pin parts lie between). The count finds a crossed pair: across its termination there is one part more.
"""
import fpga
import model

_AD = [27, 29, 30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 42, 43, 24]                          # ad9251 table 8: D0A to D13A, ORA, DCOA
_UA = "B1 C1 B2 H2 D1 F1 C3 E1 G1 E3 D3 C2 G2 F5 J2 J1".split()
_UB = "R2 T3 R1 T2 R4 P1 N1 L3 M2 K4 N3 L2 L1 P2 M3 M1".split()

WIRES = [
    # the head's 50 MHz (HEAD_INTERFACE pins 17, 18) to the buffer, its copies to the converters and the FPGA (cdclvd1204 figure 4-1; ad9251 pins 1, 2)
    ("J2", 17, "U20", 6, 0), ("J2", 18, "U20", 7, 0), ("U20", 9, "U21", 1, 1), ("U20", 10, "U21", 2, 1), ("U20", 11, "U22", 1, 1), ("U20", 12, "U22", 2, 1),
    ("U20", 13, "U10", "K1", 0), ("U20", 14, "U10", "K2", 0),
    # the configuration memory (w25q128 SOIC: 1 CS, 2 IO1, 3 IO2, 5 IO0, 6 CLK, 7 IO3; the FPGA's side is its pinout file's bank 8)
    ("U11", 1, "U10", "N8", 0), ("U11", 2, "U10", "T7", 0), ("U11", 3, "U10", "M7", 0), ("U11", 5, "U10", "T8", 0), ("U11", 6, "U10", "N9", 1), ("U11", 7, "U10", "N7", 0),
    # the USB chip in its JTAG mode: ADBUS0 TCK, 1 to TDI, 2 from TDO, 3 TMS (ds_ft2232h table 3.5); its DM is pin 7 and DP pin 8
    ("U50", 16, "U10", "T10", 1), ("U50", 17, "U10", "R11", 1), ("U50", 18, "U10", "M10", 1), ("U50", 19, "U10", "T11", 1),
    ("U50", 7, "J4", "A7", 1), ("U50", 8, "J4", "A6", 1), ("U50", 7, "J4", "B7", 1), ("U50", 8, "J4", "B6", 1),
    ("U50", 38, "U10", "F12", 0), ("U50", 39, "U10", "E15", 0), ("U51", 1, "U50", 61, 1), ("U51", 3, "U50", 61, 0), ("U51", 4, "U50", 62, 0), ("U51", 5, "U50", 63, 0),
    # Ethernet: the four pairs (rtl8211f pins 1 to 10; hr911130a pins 2, 3, 4, 7, 5, 6, 8, 9), then RGMII
    ("U40", 1, "J3", 2, 0), ("U40", 2, "J3", 3, 0), ("U40", 4, "J3", 4, 0), ("U40", 5, "J3", 7, 0), ("U40", 6, "J3", 5, 0), ("U40", 7, "J3", 6, 0),
    ("U40", 9, "J3", 8, 0), ("U40", 10, "J3", 9, 0),
    ("U40", 18, "U10", "E14", 1), ("U40", 17, "U10", "D14", 1), ("U40", 16, "U10", "B16", 1), ("U40", 15, "U10", "B15", 1), ("U40", 19, "U10", "E16", 1),
    ("U40", 20, "U10", "F16", 1), ("U40", 25, "U10", "F15", 1), ("U40", 24, "U10", "D16", 1), ("U40", 23, "U10", "C16", 1), ("U40", 22, "U10", "C15", 1),
    ("U40", 26, "U10", "G16", 1), ("U40", 27, "U10", "K16", 1), ("U40", 13, "U10", "G15", 0), ("U40", 14, "U10", "R16", 0), ("U40", 12, "U10", "J15", 1),
    # the converters' serial port (ad9251: 45 clock, 44 data, 46 select)
    ("U21", 45, "U10", "F4", 0), ("U22", 45, "U10", "F4", 0), ("U21", 44, "U10", "G5", 0), ("U22", 44, "U10", "G5", 0), ("U21", 46, "U10", "F3", 0), ("U22", 46, "U10", "R3", 0),
    # the motion sensor (ism330dhcx table 1: 1 data out, 12 select, 13 clock, 14 data in)
    ("U60", 1, "U10", "N16", 0), ("U60", 12, "U10", "J16", 0), ("U60", 13, "U10", "M15", 0), ("U60", 14, "U10", "M16", 0),
    # the two plugs, numbered as an autopilot's: 2 is what the plug's owner on that side sends (J6), or what this board sends (J5)
    ("J5", 2, "U10", "C9", 1), ("J5", 3, "U10", "B7", 1), ("J5", 4, "U10", "A11", 1), ("J5", 5, "U10", "B13", 1), ("J6", 2, "U64", 2, 1), ("U64", 4, "U10", "A14", 0),
    # the two small converters' clock: through a capacitor and a resistor, so two parts (tps62913 table 5-1, pin 1)
    ("U10", "A15", "U2", 1, 2), ("U10", "E13", "U3", 1, 2),
    # the battery monitor across the shunt: IN+ (10) on the transistor's source, IN- (9) on what the converter takes
    ("U8", 10, "Q1", 3, 1), ("U8", 9, "U1", 2, 1)]
WIRES += [("U21", a, "U10", b, 1) for a, b in zip(_AD, _UA)] + [("U22", a, "U10", b, 1) for a, b in zip(_AD, _UB)]

# (part, pin, resistance, to): what a pin is set by. 0 is a direct connection
SET = [("U40", 25, 4700, "3V3"), ("U40", 24, 4700, "3V3"), ("U40", 22, 4700, "3V3"), ("U40", 32, 4700, "3V3"), ("U40", 33, 4700, "GND"), ("U40", 34, 4700, "GND"),
       ("U40", 39, 2490, "GND"), ("U40", 12, 4700, "3V3"), ("U50", 6, 12000, "GND"), ("U50", 13, 0, "GND"), ("U1", 4, 200000, "GND"), ("U2", 10, 9310, "GND"),
       ("U3", 10, 9310, "GND"), ("U10", "T10", 4700, "GND"), ("U10", "R9", 4700, "3V3"), ("U10", "T9", 4700, "3V3"), ("U10", "P9", 4700, "3V3"), ("J4", "A5", 5100, "GND"),
       ("J4", "B5", 5100, "GND"), ("U60", 12, 10000, "3V3"), ("U60", 2, 0, "GND"), ("U60", 3, 0, "GND")]
for _u in ("U21", "U22"):                                                # ad9251: 56 SENSE low is its own 1.0 V reference, 47 OEB and 48 PDWN low is on, 58 RBIAS
    SET += [(_u, 56, 0, "GND"), (_u, 47, 0, "GND"), (_u, 48, 0, "GND"), (_u, 3, 0, "GND"), (_u, 58, 10000, "GND")]
SET += [("U21", 46, 10000, "1V8D"), ("U22", 46, 10000, "1V8D")]

# (diode, the net its anode is on, the net its cathode is on)
DIODES = [("D1", "GND", "VBAT"), ("D2", "GND", "U1_SW"), ("D3", "Q1_G", "VIN_P"), ("D6", "3V3", "GNSS_VCC")]

# (part, one net, another net): what must stand between them, or a line floats, a pair rings or a filter is missing. None: any value
BETWEEN = [("100R", "CLKP", "CLKN"), ("100R", "CLK50P", "CLK50N"), ("100R", "CKA_P", "CKA_N"), ("100R", "CKB_P", "CKB_N"), ("100k", "MISO", "GND"), ("100k", "RAMP_FLAG", "GND"),
           ("100k", "LOCK", "GND"), ("100k", "Q1_G", "GND"), ("10m", "VIN_P", "VBAT"), ("10u", "U1_SW", "V6"), ("4u7", "U2_SW", "3V3"), ("2u2", "U3_SW", "1V1"),
           ("3n3", "SYNC3", "U2_SY"), ("3n3", "SYNC1", "U3_SY"),
           ("4k7", "3V3", "TMS"), ("4k7", "3V3", "TDI"), ("10k", "3V3", "FL_CS"), ("10k", "3V3", "FL_D2"), ("10k", "3V3", "FL_D3"), ("4k7", "VBUS", "USB_RST"), ("10k", "USB_RST", "GND"),
           ("10k", "3V3", "EE_DO"), ("10k", "3V3", "EE_CLK"), ("10k", "3V3", "EE_CS"), ("100k", "GNSS_RX", "3V3"), ("100k", "GNSS_PPS", "GND"), ("100k", "U64_A", "3V3"),
           ("2u2 power", "U40_SW", "1V0"), ("330R", "ETH_RST", "PHYRSTB"), ("4u7", "PHYRSTB", "GND")]
for _rail, _node in (("V6", "M_V6"), ("V6H", "M_V6H"), ("3V3", "M_3V3")):
    BETWEEN += [("100k", _rail, _node), ("49k9", _node, "GND")]
BETWEEN += [("100k", _r, _n) for _r, _n in (("1V1", "M_1V1"), ("1V8A", "M_1V8A"), ("1V8D", "M_1V8D"), ("2V5", "M_2V5"), ("U7_ILM", "M_ILM"))]
PULLED_ELSEWHERE = {"SDA": "on the head", "SCL": "on the head", "PHYRSTB": "", "ETH_RST": "", "DONE": "", "INITN": ""}

# small chips whole, pin number to net, read again from each data sheet's own table or figure
PINS = {
    "U1": {1: "U1_BOOT", 2: "VBAT", 3: "U1_EN", 4: "U1_RT", 5: "U1_FB", 6: "U1_COMP", 7: "GND", 8: "U1_SW", 9: "GND"},              # tps54560 section 6
    "U2": {1: "U2_EN", 2: "U2_SW", 3: "3V3", 4: "GND", 5: None, 6: "V6", 7: "GND", 8: "U2_SS", 9: "U2_FB", 10: "U2_CONF"},         # tps62913 table 5-1
    "U3": {1: "U3_EN", 2: "U3_SW", 3: "1V1", 4: "GND", 5: None, 6: "V6", 7: "GND", 8: "U3_SS", 9: "U3_FB", 10: "U3_CONF"},
    "U7": {1: "HEAD_EN", 2: "U7_OVLO", 3: None, 4: "HEAD_FLT", 5: "V6_S", 6: "V6H", 7: "U7_DVDT", 8: "GND", 9: "U7_ILM", 10: "U7_ITIMER"},      # tps259470 table 5-1
    "U20": {1: "GND", 2: "U20_SEL", 3: "TEST_CLK_D", 4: "U20_VREF", 5: "2V5_CLK", 8: "U20_VREF"},                                  # cdclvd1204 table 4-1
    "Y1": {1: "3V3", 2: "GND", 3: "Y1_OUT", 4: "3V3"}, "Y2": {1: "Y2_A", 2: "GND", 3: "Y2_B", 4: "GND"}, "Y3": {1: "Y3_A", 2: "GND", 3: "Y3_B", 4: "GND"},
    "J7": {1: "3V3", 2: "TCK", 3: "TMS", 4: "TDI", 5: "TDO", 6: "USB_RST", 7: "GND"},
    "J3": {1: "J3_CT", 10: "GND", 11: "J3_G", 12: "GND", 13: "GND", 14: "J3_Y"},
    "U40": {28: "3V3", 29: "3V3_ETH", 30: "U40_SW", 31: "ETH_INT", 32: "ETH_LED0", 33: "ETH_LED1", 34: "ETH_LED2", 36: "Y2_A", 37: "Y2_B"},
    "U50": {2: "Y3_A", 3: "Y3_B", 4: "3V3_USB", 9: "3V3_USB", 14: "USB_RST", 49: "1V8_USB", 50: "3V3"},
    "U8": {1: "GND", 2: "GND", 4: "MON_SDA", 5: "MON_SCL", 6: "3V3", 8: "VBAT"},                                                    # ina237 table 5-1, DGS
    "U61": {1: "GND", 4: "M_V6", 5: "M_V6H", 6: "M_3V3", 7: "M_1V1", 9: "MON_SDA", 10: "MON_SCL"},                                 # ads1115 section 6, DGS
    "U62": {1: "3V3", 4: "M_1V8A", 5: "M_1V8D", 6: "M_2V5", 7: "M_ILM", 9: "MON_SDA", 10: "MON_SCL"},
    "U63": {1: "MON_SCL", 2: "GND", 3: "MON_SDA", 6: "3V3"},                                                                         # 24aa025e48 page 1, SOT-23
    "D5": {1: "USB_JM", 6: "USB_DM", 3: "USB_JP", 4: "USB_DP", 2: "GND", 5: "VBUS"}, "J4": {"A5": "CC1", "B5": "CC2", "A4": "VBUS", "B9": "VBUS"}}
for _u in ("U31", "U32", "U33", "U34"):
    PINS[_u] = {2: "VOCM", 3: "3V3_DRV", 6: "GND", 7: "DRV_EN"}          # ths4521 section 6, DGK

THROUGH = {"D5": {"1": "6", "6": "1", "3": "4", "4": "3"}}               # a protector that a line passes through


def hops(c, a, b):
    """The fewest two-pin parts between two nets, not passing through a supply or ground; None if they are not joined."""
    seen, layer, n = {a}, [a], 0
    while layer and n <= 3:
        if b in seen:
            return n
        nxt = []
        for net in layer:
            if net != a and (net in c.rails or net in c.derived or net == "GND") or net == "GND":
                continue
            for ref, num in c.nets.get(net, []):
                p = c.parts[ref]
                if ref in THROUGH:
                    other = p.net.get(THROUGH[ref].get(num))
                elif len(p.type.pins) == 2 and p.type.prefix in ("R", "C", "L", "FB") and not p.dnp:
                    other = [v for k, v in p.net.items() if k != num][0]
                else:
                    continue
                if other is not None and other not in seen:
                    seen.add(other)
                    nxt.append(other)
        layer, n = nxt, n + 1
    return None


def problems(c):
    out = []
    at = lambda ref, pin: c.parts[ref].net.get(str(pin)) if ref in c.parts else None
    for r1, p1, r2, p2, want in WIRES:
        a, b = at(r1, p1), at(r2, p2)
        got = None if None in (a, b) else hops(c, a, b)
        if got != want:
            out.append("%s pin %s and %s pin %s should be joined through %d parts, and are %s"
                       % (r1, p1, r2, p2, want, "not joined" if got is None else "joined through %d" % got))
    for ref, pin, ohm, to in SET:
        net = at(ref, pin)
        rs = [model.ohms(p.value) for p in c.parts.values() if p.type.prefix == "R" and not p.dnp and len(p.type.pins) == 2 and sorted(map(str, p.net.values())) == sorted((str(net), to))]
        if (net != to) if ohm == 0 else rs != [ohm]:
            out.append("%s pin %s should have %s to %s, and has %s" % (ref, pin, "%d ohm" % ohm if ohm else "a direct connection", to, rs or net))
    for value, a, b in BETWEEN:
        if not any(p.type.value.split()[0] == value.split()[0] and not p.dnp and sorted(map(str, p.net.values())) == sorted((a, b)) for p in c.parts.values() if len(p.type.pins) == 2):
            out.append("a %s should stand between %s and %s" % (value, a, b))
    for ref, want in PINS.items():
        for pin, net in want.items():
            if at(ref, pin) != net:
                out.append("%s pin %s should be on %s and is on %s" % (ref, pin, net, at(ref, pin)))
    for sig, (ball, d) in fpga.USE.items():
        if at("U10", ball) != sig:
            out.append("the FPGA's ball %s should carry %s and carries %s" % (ball, sig, at("U10", ball)))
    # a node declared as a filtered copy of a supply has something that joins it to one
    for node in c.derived:
        ok = any(node in p.net.values() and any(v != node and (v in c.rails or v in c.derived) for v in p.net.values())
                 for p in c.parts.values() if p.type.prefix in ("R", "L", "FB", "F", "Q", "D") and not p.dnp and "GND" not in p.net.values())
        if not ok:
            out.append("%s is declared as a filtered supply and nothing feeds it" % node)
    # an open-drain line has a resistor that lifts it
    for net, nodes in c.nets.items():
        if net in PULLED_ELSEWHERE or net in c.rails or not any(c.pin(r, n).kind == model.OD for r, n in nodes):
            continue
        if not any(c.parts[r].type.prefix == "R" and any(v in c.rails for v in c.parts[r].net.values() if v) for r, n in nodes):
            out.append("%s is open drain and nothing lifts it" % net)
    for ref, a, k in DIODES:
        got = {q.name: c.parts[ref].net[str(q.num)] for q in c.parts[ref].type.pins}
        if (got.get("A"), got.get("K")) != (a, k):
            out.append("%s should have its anode on %s and its cathode on %s" % (ref, a, k))
    return out
