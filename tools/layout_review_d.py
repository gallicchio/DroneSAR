#!/usr/bin/env python3
"""The digitizer's finished board held against the layout sections of its parts' data sheets: each rule, what the file has (measured here, not typed), and
whether it differs.

    ~/.local/micromamba/envs/em/bin/python tools/layout_review_d.py [BOARD]       writes digitizer/docs/LAYOUT_REVIEW.md; exits 1 when a number leaves the limit set for it here

Distances are from pad edge to pad edge on the copper as drawn; an area is that of the filled pour. The limits are ours: the makers say "close" and give few numbers. They
are set a little over what the first routed board had, so that a later change that moves a part away is seen.
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "digitizer", "gen"), os.path.join(ROOT, "sim", "em_lib"), HERE]
import board_info as BI                                                 # noqa: E402
import circuit                                                          # noqa: E402
import board_geom                                                       # noqa: E402
from shapely.geometry import LineString, Point                          # noqa: E402
from shapely.ops import unary_union                                     # noqa: E402

OUT = os.path.join(BI.ROOT, "docs", "LAYOUT_REVIEW.md")
C = circuit.build()
args = [a for a in sys.argv[1:] if not a.startswith("-")]
B = board_geom.Board(args[0] if args else BI.PCB)
PADS = {}
for p in B.items["pads"]:
    PADS.setdefault(p[0], []).append(p)
VIAS, TRACKS, FILLS = B.items["vias"], B.items["tracks"], B.items["fills"]
bad = []


def pads(ref, name):
    """The pads of a pin by its name in the circuit, or by its number."""
    nums = {str(q.num) for q in C.parts[ref].type.pins if q.name == name} or {str(name)}
    got = [p for p in PADS[ref] if str(p[1]) in nums]
    if not got:
        raise SystemExit("%s has no pad %s" % (ref, name))
    return got


def on_net(ref, net):
    return [p for p in PADS[ref] if p[2] == net]


def gap(a, b):
    return min(p[4].distance(q[4]) for p in a for q in b)


def to(ref, name, part, net=None):
    """From a chip's pin to the pad of `part` on the same net."""
    a = pads(ref, name)
    return gap(a, on_net(part, net or a[0][2]))


def vias_in(ref, name, net="GND"):
    g = unary_union([p[4] for p in pads(ref, name)])
    return sum(1 for v in VIAS if v[4] == net and g.contains(Point(v[0], v[1])))


def ground_via(ref):
    """From a part's ground pad to the nearest ground via."""
    return min(p[4].distance(Point(v[0], v[1])) for p in on_net(ref, "GND") for v in VIAS if v[4] == "GND")


def area(net, layer="F.Cu"):
    return sum(g.area for l, n, g in FILLS if n == net and l == layer)


def length(net):
    return sum(math.hypot(x1 - x0, y1 - y0) for l, n, x0, y0, x1, y1, w in TRACKS if n == net)


def foreign(ref, names, layers=("In1.Cu", "In4.Cu")):
    """How much of the pins' own area has the plane under it."""
    g = unary_union([p[4] for n in names for p in pads(ref, n)])
    return {l: 100 * unary_union([f for a, n, f in FILLS if a == l and n == "GND"]).intersection(g).area / g.area for l in layers}


def mm(what, got, limit):
    """A length in words; over its limit it is a fault."""
    if got > limit:
        bad.append("%s: %.2f mm, over the %.1f set here" % (what, got, limit))
    return "%s %.1f" % (what, got)


def least(what, got, limit):
    if got < limit:
        bad.append("%s: %s, under the %s set here" % (what, got, limit))
    return "%s %d" % (what, got)


def rows():
    y = lambda s, why="": ("as asked" if s else "**differs**") + (": " + why if why else "")       # noqa: E731
    yield "TPS54560 (U1, 6 V)", "tps54560 11.2, page 37", [
        ("VIN bypassed to ground, small loop from the capacitor over VIN to the catch diode's anode",
         ", ".join([mm("C104 (100 nF) to VIN", to("U1", "VIN", "C104"), 1.0), mm("C102 (4.7 uF) to VIN", to("U1", "VIN", "C102"), 6.0), mm("C104's ground to D2's anode", gap(on_net("C104", "GND"), on_net("D2", "GND")), 12.0)]) + " mm",
         y(True, "the diode's return runs in In1, 0.1 mm under the loop")),
        ("GND pin tied to the PowerPAD; PowerPAD to the planes by several vias", "%s; the pin %.1f mm from the pad" % (least("vias in the pad:", vias_in("U1", "EP"), 9), gap(pads("U1", "GND"), pads("U1", "EP"))), y(True)),
        ("diode and coil close to SW, the switched copper small", ", ".join([mm("D2 to SW", to("U1", "SW", "D2"), 5.0), mm("L1 to SW", to("U1", "SW", "L1"), 5.0)]) + " mm; U1_SW's pour %.0f mm2" % area("U1_SW"), y(True, "the area is what 3 A and two 5 mm parts ask")),
        ("RT resistor as close as possible, short", mm("R116 to RT/CLK", to("U1", "RT/CLK", "R116"), 1.5) + " mm; the node's copper %.1f mm" % length("U1_RT"), y(True)),
        ("COMP, FB, BOOT parts at their pins (figure 62)", ", ".join([mm("R115", to("U1", "COMP", "R115"), 1.5), mm("R114", to("U1", "FB", "R114"), 2.0), mm("C111 to BOOT", to("U1", "BOOT", "C111"), 2.0)]) + " mm", y(True)),
        ("top-side ground area to carry heat at full load", "%.0f mm2 of ground on the lower face within 12 mm of U1" % near_ground("U1", 12), y(True, "2 A of the 5 A it can give")),
    ]
    for u, n, l, rail in (("U2", "2", "L2", "3V3"), ("U3", "3", "L3", "1V1")):
        yield "TPS62913 (%s, %s)" % (u, "3.3 V" if u == "U2" else "1.1 V"), "tps62913 10.1, pages 30 and 31", [
            ("input capacitors as close as possible to VIN and PGND, without vias", ", ".join([mm("C%s03 (100 nF) to VIN" % n, to(u, "VIN", "C%s03" % n), 1.0), mm("its ground to PGND", gap(on_net("C%s03" % n, "GND"), pads(u, "PGND")), 2.5),
                                                                                              mm("C%s02 (22 uF) to VIN" % n, to(u, "VIN", "C%s02" % n), 2.5), mm("its ground to PGND", gap(on_net("C%s02" % n, "GND"), pads(u, "PGND")), 6.0)]) + " mm", y(True)),
            ("coil close to SW, the switched copper small", mm("%s to SW" % l, to(u, "SW", l), 1.5) + " mm; pour %.1f mm2" % area(u + "_SW"), y(True)),
            ("output capacitor's ground close to PGND, coil to capacitor short", ", ".join([mm("%s to the nearest of the three" % l, min(gap(on_net(l, rail), on_net("C%s0%d" % (n, k), rail)) for k in (4, 5, 6)), 3.0), mm("to C%s04" % n, gap(on_net(l, rail), on_net("C%s04" % n, rail)), 5.0), mm("C%s04's ground to PGND" % n, gap(on_net("C%s04" % n, "GND"), pads(u, "PGND")), 6.0)]) + " mm", y(True)),
            ("VO directly to the first output capacitor", "a line of its own, %.1f mm from pin to C%s04" % (gap(pads(u, "VO"), on_net("C%s04" % n, rail)), n), y(True)),
            ("NR/SS, VO, FB short and away from SW", ", ".join([mm("C%s01 to NR/SS" % n, to(u, "NR/SS", "C%s01" % n), 2.5), mm("R%s06 to FB" % n, to(u, "FB", "R%s06" % n), 1.5)]) + " mm; the FB node's copper %.1f mm" % length(u + "_FB"), y(True)),
            ("PSNS straight to the ground plane by a via", "ground via %.2f mm from the pad's edge" % min(p[4].distance(Point(v[0], v[1])) for p in pads(u, "PSNS") for v in VIAS if v[4] == "GND"), y(True)),
            ("second filter near the load; the feedback's top taken after it", "no second filter: the beads stand at each load (FB1, FB30, FB40, FB50), outside the loop", y(False, "nothing on this rail asks for 10 uV; the converters have their own regulators")),
        ]
    yield "TPS259470 (U7, the head's switch)", "tps259470 11.1, page 60", [
        ("0.1 uF or more between IN and GND, closest to the pins", ", ".join([mm("C703 (100 nF) to IN", to("U7", "IN", "C703"), 1.0), mm("C701 (22 uF) to IN", to("U7", "IN", "C701"), 1.5)]) + " mm", y(True)),
        ("1 uF or more at OUT, physically close", mm("C706 (22 uF) to OUT", to("U7", "OUT", "C706"), 4.0) + " mm", y(True)),
        ("RILM, CdVdt, CITIMER as short as possible; ILM under 50 pF", ", ".join([mm("R701", to("U7", "ILM", "R701"), 1.0), mm("C704", to("U7", "DVDT", "C704"), 1.5), mm("C705", to("U7", "ITIMER", "C705"), 4.0)]) + " mm; ILM's copper %.1f mm" % length("U7_ILM"),
         y(True, "C705's line goes under V6H by two vias: beside it, it cut that pour and cost 100 mV")),
        ("a separate quiet ground island, joined at one point", "one ground plane, %d ground vias within 3 mm" % sum(1 for v in VIAS if v[4] == "GND" and min(p[4].distance(Point(v[0], v[1])) for p in PADS["U7"]) < 3), y(False, "the plane is whole there, and 1.5 A over a square of 15 um copper is 1.7 mV")),
        ("IN and OUT to as much copper as possible", "V6_S %.0f mm2, V6H %.0f mm2 on the lower face" % (area("V6_S"), area("V6H")), y(True, "0.06 W at 1.5 A and 28 mohm")),
        ("Schottky diode at OUT against negative transients of an inductive load", "none", y(False, "the load is a board 11 mm away with capacitors of its own, no coil and no cable")),
    ]
    amps = ("U31", "U32", "U33", "U34")
    yield "THS4521 (U31 to U34)", "ths4521 11.1, page 51", [
        ("feedback short and direct", mm("the farthest of eight resistors from its pins", max(to(u, i, "R%s%d2" % (u[1:], k)) for u in amps for k, i in ((1, "VIN+"), (2, "VIN-"))), 2.0) + " mm", y(True, "four cells alike, but that U31's lower loop stands 0.56 mm further west, clear of the screw H4")),
        ("planes removed under input and output pins", "ground under them: %.0f %% in In1" % min(foreign(u, ["VIN+", "VIN-", "VOUT+", "VOUT-"])["In1.Cu"] for u in amps), y(False, "computed: 2 pF there turns the phase margin by 1 degree at a gain of a quarter and the band's edge by 0.03 dB; a hole would cut the return of the pair beside it")),
        ("an output resistor at each output pin", mm("the farthest", max(min(to(u, o, "R%s%d3" % (u[1:], k)) for k, o in ((1, "VOUT+"), (2, "VOUT-"))) for u in amps), 3.5) + " mm", y(True, "47 ohm")),
        ("two 0.1 uF at the supply pins", mm("one 100 nF, the farthest", max(to(u, "VS+", "C%s01" % u[1:]) for u in amps), 1.5) + " mm", y(False, "one each: the second is for the negative supply, here ground")),
        ("two 10 uF within an inch, may be shared", mm("C3001 (10 uF, shared), from the farthest", max(to(u, "VS+", "C3001") for u in amps), 25.4) + " mm", y(False, "one, on a plane region")),
        ("0.22 uF from VOCM to ground near the pin", mm("100 nF, the farthest", max(to(u, "VOCM", "C%s02" % u[1:]) for u in amps), 5.0) + " mm, and C3002 (4.7 uF) shared", y(False, "100 nF for 220: the 4.7 uF behind it carries the low end")),
    ]
    adcs = ("U21", "U22")
    yield "AD9251 (U21, U22)", "ad9251, page 35", [
        ("AVDD and DRVDD apart, or a bead between them", "two regulators (U4, U5), and a bead for each converter's AVDD", y(True)),
        ("decoupling close to the pins", mm("the farthest 100 nF from the pin it serves", max(min(gap([p], on_net(r, p[2])) for r in PADS if re.fullmatch(r"C%s\d\d" % u[1:], r) and on_net(r, p[2])) for u in adcs for p in PADS[u] if p[2] in ("1V8A_A", "1V8A_B", "1V8D")), 5.0) + " mm", y(True)),
        ("paddle on ground, several vias, filled", least("vias in U21's paddle:", vias_in("U21", "GND"), 9) + ", " + least("U22's:", vias_in("U22", "GND"), 9), y(True, "every via of the board is filled and capped")),
        ("VCM 0.1 uF, VREF 1 uF with 0.1 uF, RBIAS 10 kohm at the pins", ", ".join(mm(w, max(to(u, p, r % u[1:]) for u in adcs), 2.0) for w, p, r in (("VCM", "VCM", "C%s13"), ("VREF", "VREF", "C%s12"), ("RBIAS", "RBIAS", "R%s01"))) + " mm", y(True)),
        ("the serial port still while the converter works", "a rule for the FPGA's logic", y(True, "docs/DIGITIZER.md; nothing in copper")),
    ]
    yield "CDCLVD1204 (U20)", "cdclvd1204 11.1, pages 15 and 16", [
        ("a pattern of vias in the thermal land", least("vias in U20's land:", vias_in("U20", "EP"), 4), y(True)),
        ("supply capacitors at the VCC pins (10.2)", mm("the farthest pin from its 100 nF", max(min(gap([p], on_net(r, "2V5_CLK")) for r in ("C2002", "C2003")) for p in pads("U20", "VCC")), 2.5) + " mm", y(True)),
        ("100 ohm at the input, and at each receiver", ", ".join([mm("R2001 to INP0", to("U20", "INP0", "R2001"), 4.0), mm("R2006 to the FPGA's ball", to("U10", "CLK50P", "R2006"), 6.0),
                                                                  mm("R2011 to U21's capacitor", gap(on_net("R2011", "CKA_P"), on_net("C2011", "CKA_P")), 3.0), mm("R2021 to U22's", gap(on_net("R2021", "CKB_P"), on_net("C2021", "CKB_P")), 3.0)]) + " mm",
         y(True, "the head's clock runs through R2001's pads to the pins")),
    ]
    yield "RTL8211F (U40)", "rtl8211f 9.1, page 51 (the maker's Layout Guide itself was not to be had)", [
        ("1.0 V to DVDD10 and AVDD10 alone", "pads on 1V0: " + ", ".join(sorted({p[0] for ref in PADS for p in PADS[ref] if p[2] == "1V0"})), y(True)),
        ("low-ESR output capacitor; supply capacitors at the pins", ", ".join([mm("L40 to REG_OUT", to("U40", "REG_OUT", "L40"), 2.0), mm("the farthest supply pin from a capacitor", max(min(gap([p], on_net(r, p[2])) for r in PADS if r[0] == "C" and on_net(r, p[2])) for n in ("AVDD33", "DVDD33", "AVDD10", "DVDD10", "DVDD_RG") for p in pads("U40", n)), 2.5)]) + " mm (some stand on the other face, behind the pin)", y(True)),
        ("the paddle on ground", least("vias in U40's paddle:", vias_in("U40", "EP"), 9), y(True)),
        ("RSET and the crystal at their pins (ECP5-2ADC-2DAC's working layout)", ", ".join([mm("R4032", to("U40", "RSET", "R4032"), 2.0), mm("Y2", max(to("U40", "XTAL_IN", "Y2"), to("U40", "XTAL_OUT", "Y2")), 6.0)]) + " mm", y(True)),
        ("RGMII lines alike, with the delay inside the chip", "see tools/net_lengths_d.py", y(True)),
    ]
    balls = {}
    for p in PADS["U10"]:
        if p[2] in ("1V1", "2V5", "3V3", "1V8D"):
            balls.setdefault(p[2], []).append(min(gap([p], on_net(r, p[2])) for r in PADS if r[0] == "C" and on_net(r, p[2])))
    yield "ECP5 (U10)", "FPGA-TN-02038-2.1, sections 15 and 16", [
        ("15.1, 1.1.1: all power from planes, a plane for the core", "1.1, 3.3 and 1.8 V are regions of In2; 2.5 V is a 0.3 mm line", y(False, "2.5 V: 0.09 A, 5 mV lost of 20 allowed (sim/digitizer_supply_drop.py)")),
        ("15.2: a 100 nF at every power pin", "; ".join("%s %d balls, %d capacitors, farthest %.1f mm" % (n, len(v), sum(1 for r in PADS if re.fullmatch(r"C10\d\d", r) and on_net(r, n)), max(v)) for n, v in sorted(balls.items())),
         y(False, "15 of them stand on the other face across a ball and its ground ball; not every ball has its own")),
        ("15.4: fast lines five widths from others", "inside a bus down to 0.13 mm; from the receivers' lines the nearest fast line is %.1f mm (%s to %s), the converters' own pins left out" % nearest(), y(False, "the lines of a bus change together and are read half a period later; the nearest to a receiver's line is the FPGA's clock pair, 0.1 mm over its plane and at the converters' own rate, so what it leaves is a constant")),
        ("15.5: a ground via where a fast line changes sides", "tools/ground_check_d.py: every one within 2 mm", y(True)),
        ("15.7: pairs matched to 0.13 mm", "tools/net_lengths_d.py: 0.6 to 1.5 mm", y(False, "1.5 mm is 9 ps on a 50 MHz clock with edges of 300 ps")),
        ("3.1: pulls on the configuration pins", "PROGRAMN, INITN, DONE 4.7 k up; CFG 010 tied; FL_CS, D2, D3 10 k up", y(True)),
        ("6.4: clocks on PCLKT pins", "gen/fpga.py checks each ball", y(True)),
        ("8.1, 8.2: TCK down; TDI, TMS, TDO up", "TCK 4.7 k down, TDI and TMS 4.7 k up; TDO none", y(False, "TDO: the chip drives it whenever it is read")),
    ]


def nearest():
    """The least distance between a receiver's line and a fast digital one on the same layer: (mm, one, other). Not a converter's inputs against its own clock and
    data, whose pins stand side by side."""
    analog, fast = re.compile(r"^[IQ][12](P|N|_[XORA]?[PN]+)$"), re.compile(r"^(AD[AB]_|U2[12]_(D\d|OR|DCO)|ETH_|PHY_|FL_|CLK|CK[AB]_|USB|SCK|TCK)")
    got = {k: [(l, n, LineString([(a, b), (c, d)]).buffer(w / 2)) for l, n, a, b, c, d, w in TRACKS if k.match(n or "")] for k in (analog, fast)}
    own = lambda n, m: re.search(r"_A[PN]$", n) and re.match(r"CK[AB]_|U2[12]_", m)            # noqa: E731
    return min((g.distance(h), n, m) for l, n, g in got[analog] for k, m, h in got[fast] if k == l and not own(n, m))


def near_ground(ref, r):
    hull = unary_union([p[4] for p in PADS[ref]]).centroid.buffer(r)
    return sum(g.intersection(hull).area for l, n, g in FILLS if n == "GND" and l == "F.Cu")


def main():
    text = ["# The digitizer's board against the data sheets' layout sections", "",
            "Written by `tools/layout_review_d.py` from the board's file: the distances are measured, pad edge to pad edge in mm. Computed and drawn, not built.", ""]
    n = m = 0
    for block, source, rs in rows():
        text += ["## " + block, "", "Rules: " + source + ".", "", "| the maker's rule | this board | |", "|---|---|---|"]
        text += ["| %s | %s | %s |" % r for r in rs] + [""]
        n, m = n + len(rs), m + sum("differs" in r[2] for r in rs)
    text += ["%d rules, %d of them not followed, each with its reason." % (n, m)]
    if bad:
        text += ["", "**Outside the limits set in the script:** " + "; ".join(bad)]
    if not args:
        open(OUT, "w").write("\n".join(text) + "\n")
    else:
        print("\n".join(text))
    print("layout review: %d rules, %d not followed with a reason, %d numbers outside their limit" % (n, m, len(bad)))
    for b in bad:
        print("  FAULT " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
