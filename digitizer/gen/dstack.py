"""The digitizer's copper layers, line widths, vias, net classes and rules, in one place for the board, the router and the checks.

Six layers on JLCPCB's JLC06161H-3313 (1.6 mm, 1 oz outside, 0.5 oz inside):

    F.Cu    0.035    the lower face in the stack: every part, the fast lines, the converters' pours
            0.0994   3313 prepreg
    In1.Cu  0.0152   ground, solid
            0.55     core
    In2.Cu  0.0152   the supplies, each a region (gen/dcopper.py)
            0.1088   2116 prepreg
    In3.Cu  0.0152   slow lines, and ground wherever there is none: 0.11 mm from the supplies, which makes the two a capacitor
            0.55     core
    In4.Cu  0.0152   ground, solid
            0.0994   3313 prepreg
    B.Cu    0.035    the upper face: the head's connector, the rest of the fast lines, ground

Why not the head's JLC06161H-7628, with 0.21 mm under the outer layers: a 50 ohm line there is 0.30 mm wide and will not pass between two balls or two
0.5 mm pins, and every capacitor's loop is twice as high. Here all parts are on one face and none can stand under the FPGA, so the low loops are worth
having. The price: the 100 ohm pairs are 0.12 mm wide, near what JLCPCB etches well (0.10), and lose more; ours are 60 mm long at most.

The widths are from a two-dimensional field solve (ECP5-white-rabbit's sim/pairs.py with this table; computed, not measured): prepreg 4.1, mask 3.8.
The thicknesses are JLCPCB's own table for this stack-up (jlcpcb.com/impedance, read 2026-12-24): 1.5384 mm of copper and dielectric.
"""
import copy
import json
import os

import board_info as BI

NAME = "JLC06161H-3313"
LAYERS = [("F.Cu", "copper", 0.035), ("dielectric 1", "prepreg", 0.0994), ("In1.Cu", "copper", 0.0152), ("dielectric 2", "core", 0.55), ("In2.Cu", "copper", 0.0152),
          ("dielectric 3", "prepreg", 0.1088), ("In3.Cu", "copper", 0.0152), ("dielectric 4", "core", 0.55), ("In4.Cu", "copper", 0.0152), ("dielectric 5", "prepreg", 0.0994), ("B.Cu", "copper", 0.035)]
COPPER = [n for n, k, _ in LAYERS if k == "copper"]
GROUND = ["In1.Cu", "In4.Cu"]
SUPPLY = "In2.Cu"
SIGNAL = ["F.Cu", "In3.Cu", "B.Cu"]
ER = {"prepreg": 4.1, "core": 4.6}
MASK = 0.01
FINISH = "ENIG"

VIA, VIA_FINE = (0.45, 0.25), (0.35, 0.2)                               # diameter, hole; all filled and capped, so either may stand in a pad. The fine one in the balls and in narrow pads
LINE = 0.15                                                             # 50.6 ohm
PAIR = (0.12, 0.20)                                                     # leg, gap: 99.8 ohm
PAIR_USB = (0.14, 0.15)                                                 # 89.1 ohm

LIMITS = {"min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.35, "min_through_hole_diameter": 0.2, "min_via_annular_width": 0.07, "min_microvia_diameter": 0.3,
          "min_microvia_drill": 0.1, "min_hole_clearance": 0.17, "min_hole_to_hole": 0.25, "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12,
          "min_copper_edge_clearance": 0.3, "min_connection": 0.1, "min_resolved_spokes": 1, "solder_mask_clearance": 0.0, "solder_mask_min_width": 0.0, "solder_mask_to_copper_clearance": 0.09}
# solder_mask_to_copper_clearance: JLCPCB's, from an opening to the next track. KiCad's own is 0, which asks nothing; with 0.09 it named 72 of the 137 places of 2026-12-26, so what is
# relied on is the measurement of the plots, tools/mask_dams.py in the release.
# min_connection: KiCad measures the web between any two holes, in the ground planes too, and knows a finding only by the parts beside it, not by the net it is on. At 0.25 mm it stops
# counting at 199 places, webs between neighbouring vias and lines that are 0.12 to 0.15 mm wide by choice; the one true neck of 2026-12-25 (0.14 mm, all of the core's current) stood among
# them as 0.21. So here is only a floor, 0.1 mm everywhere and by the rule below 0.145 on the supplies' layer; the necks are tools/neck_check.py's.
# name, track, clearance, via diameter, via drill, pair width, pair gap
CLASSES = [("Default", 0.15, 0.127, 0.45, 0.25, 0.15, 0.15), ("Pair", PAIR[0], 0.127, 0.45, 0.25, *PAIR), ("USB", PAIR_USB[0], 0.127, 0.45, 0.25, *PAIR_USB), ("Rail", 0.3, 0.127, 0.45, 0.25, 0.3, 0.2)]
PAIRS = ["CLK", "CLK50", "CKA_", "CKB_", "CKA_%sC", "CKB_%sC", "MDI0", "MDI1", "MDI2", "MDI3"]
RAILS = ["VIN", "VIN_F", "VIN_P", "VBAT", "VBAT_H", "V6", "V6_S", "V6H", "3V3", "1V1", "1V8A", "1V8A_A", "1V8A_B", "1V8D", "2V5", "2V5_CLK", "3V3_DRV", "3V3_ETH", "1V0", "3V3_USB", "1V8_USB", "VBUS", "GNSS_VCC",
         "U1_SW", "U2_SW", "U3_SW", "U40_SW"]
PATTERNS = [("USB", "USB_D?"), ("USB", "USB_J?")] + [("Pair", (n if "%s" in n else n + "%s") % q) for n in PAIRS for q in "PN"] + [("Rail", n) for n in RAILS]
DRU = '''(version 1)
# Written by digitizer/gen/dstack.py. Edit that, not this.
(rule "round the holes without plating"
    (constraint hole_clearance (min 0.2mm))
    (condition "A.Pad_Type == 'NPTH, mechanical' && B.Type != 'Pad'"))
(rule "among the FPGA's balls"
    (constraint clearance (min 0.1mm))
    (condition "A.intersectsCourtyard('U10') && A.Type != 'Zone' && B.Type != 'Zone'"))
(rule "the core's plane among the balls' vias: 0.1 mm as for the lines there, so that the strips between them are 0.25 mm wide and not 0.15"
    (constraint clearance (min 0.1mm))
    (condition "A.Type == 'Zone' && A.NetName == '1V1' && A.Layer == 'In2.Cu' && B.Type == 'Via' && B.intersectsCourtyard('U10')"))
(rule "no web of a supply's region is narrower than this; what the webs beside each other carry, tools/neck_check.py and sim/digitizer_supply_drop.py ask"
    (layer "In2.Cu")
    (constraint connection_width (min 0.145mm)))
(rule "the Ethernet jack's courtyard reaches over a screw hole's: the jack is on the lower face, the screw's head and column were checked beside its body (mech/pod.py)"
    (severity ignore)
    (constraint courtyard_clearance (min 0mm))
    (condition "(A.Reference == 'H3' && B.Reference == 'J3') || (A.Reference == 'J3' && B.Reference == 'H3')"))
(rule "among fine-pitch leads"
    (constraint clearance (min 0.1mm))
    (condition "A.intersectsCourtyard('U*') && B.intersectsCourtyard('U*') && A.Type != 'Zone' && B.Type != 'Zone'"))
'''


def apply(pro, filename):
    """This board's limits, net classes, severities and text variables put into a project file's contents, everything else in it kept."""
    pro.setdefault("meta", {"version": 3})["filename"] = filename
    pro["text_variables"] = {"REV": BI.REV, "DATE": BI.DATE}
    ds = pro.setdefault("board", {}).setdefault("design_settings", {})
    ds.setdefault("rules", {}).update(LIMITS)
    ds.setdefault("defaults", {})
    ds["track_widths"] = [0.0, LINE, PAIR[0], 0.3, 0.5]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}] + [{"diameter": a, "drill": b} for a, b in (VIA, VIA_FINE)]
    sev = ds.setdefault("rule_severities", {})
    sev.clear()                                                         # KiCad's own severities, and these:
    sev["lib_footprint_mismatch"] = "ignore"                            # the board's copies have their own joints to the pours and their own silkscreen (gen/dcopper.py, dsilk.py)
    ns = pro.setdefault("net_settings", {})
    ns["classes"] = [{"name": n, "track_width": tw, "clearance": cl, "via_diameter": vd, "via_drill": vr, "diff_pair_width": dw, "diff_pair_gap": dg, "diff_pair_via_gap": dg, "bus_width": 12, "line_style": 0,
                      "microvia_diameter": 0.3, "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6,
                      "priority": 2147483647 if n == "Default" else i} for i, (n, tw, cl, vd, vr, dw, dg) in enumerate(CLASSES)]
    ns.setdefault("meta", {"version": 4})
    ns["netclass_patterns"] = [{"netclass": c, "pattern": p} for c, p in PATTERNS]
    return pro


def write(hw):
    """The project file that is kept, and the rules beside it. The sheets' drawing (draw.py) and the board's (dboard.py) both end with this, so either may run last."""
    path = os.path.join(hw, BI.NAME + ".kicad_pro")
    pro = json.load(open(path)) if os.path.exists(path) else {"schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}, "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}, "sheets": []}
    text = json.dumps(apply(pro, BI.NAME + ".kicad_pro"), indent=2) + "\n"
    open(path, "w").write(text)
    open(os.path.join(hw, BI.NAME + ".kicad_dru"), "w").write(DRU)


def lacks(hw):
    """What the kept project file and rules lack of what is written here: a list of words, empty when they have it all."""
    path = os.path.join(hw, BI.NAME + ".kicad_pro")
    pro = json.load(open(path)) if os.path.exists(path) else {}
    want = apply(copy.deepcopy(pro), BI.NAME + ".kicad_pro")
    bad = ["%s: %s differs from gen/dstack.py" % (BI.NAME + ".kicad_pro", k) for k in want if want[k] != pro.get(k)]
    dru = os.path.join(hw, BI.NAME + ".kicad_dru")
    return bad + (["%s.kicad_dru differs from gen/dstack.py" % BI.NAME] if not os.path.exists(dru) or open(dru).read() != DRU else [])
