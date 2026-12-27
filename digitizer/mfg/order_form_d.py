"""What to select at JLCPCB for the digitizer, line by line in the form's own order, and the two texts that go into the Gerber zip. make_release.py computes what
the board decides and passes it in `b`; the rest is chosen here with its reason. The lines themselves are written by the head's order_form.lines(), and
tools/check_order_notes.py holds the result against the form of 2026-12-24.
"""
import re

import order_form as HEAD

LIMIT = 200


def remark(b):
    """The holes: the field Via Covering says how, this says which and why. IPC-4761 type VII is filled with resin and plated over, JLCPCB's "Epoxy Filled & Capped"."""
    return ("Fill and cap ALL %s mm vias, IPC-4761 type VII: %d stand in solder pads. Holes of %g mm and more take leads: leave them open. "
            "Controlled lines: IMPEDANCE_TABLE.txt in the zip." % (" and ".join("%.2f" % d for d in b["via_holes"]), b["in_pads"], b["lead_hole"]))


def vias_said(text, b):
    """[faults]: a board with holes in its solder pads is ordered filled and capped, in the form's field and in the remark, for every size of via it has."""
    if not b["in_pads"]:
        return []
    line = lambda f: next((l for l in text.splitlines() if re.match(r"[\s>]*%s \.\." % f, l)), "")        # noqa: E731
    bad = [] if re.search(r"\.\. Epoxy Filled & Capped\b", line("Via Covering")) else ["%d vias stand in solder pads and Via Covering is not Epoxy Filled & Capped" % b["in_pads"]]
    said = line("PCB Remark")
    return bad + ["%d vias stand in solder pads and the PCB Remark does not say \"%s\"" % (b["in_pads"], w) for w in ["Fill and cap ALL", "IPC-4761 type VII"] + ["%.2f" % d for d in b["via_holes"]] if w not in said]


def rails_remark(b):
    return ("Rails on the two %g mm edges only, tabs with a routed gap, NO V-cut (parts %.1f mm from the edge). Connectors stand %.0f mm past the left edge: "
            "no rail there. Tabs only where PANEL_REQUEST.txt says." % (b["w"], b["part_gap"], b["past"]))


def panel_request(b):
    t = ["%s rev %s: PANEL REQUEST (Edge Rails/Fiducials: Added by JLCPCB)" % (b["name"], b["rev"]), "",
         "Seen from the Top side (F.Cu), as the Gerber files draw it; mm from the left end of the edge. Board %g x %g mm." % (b["w"], b["h"]), "",
         "Rails on the two %g mm edges only (top and bottom of the drawing). None on the %g mm edges:" % (b["w"], b["h"])]
    t += ["  %s stands %.1f mm past the %s edge, from %.1f to %.1f mm below the top edge" % r for r in b["overhang"]]
    t += ["", "Joined by tabs with a routed gap of 2 mm. No V-cut: a connector's mouth is at the bottom edge, and soldered parts stand %.1f mm from the edges, copper %.2f mm." % (b["part_gap"], b["copper"]),
          "Tabs only in these stretches. Elsewhere small soldered parts stand within 3 mm of the edge, or a connector's mouth is at it:"]
    t += ["  %-7s %5.1f to %5.1f" % s for s in b["tabs"]]
    return t + ["", "Remove the rails before delivery."]


def impedance_table(b):
    """b["lines"]: [(kind, layer, reference, width, gap in the pair, mm on the board, nets)], measured on the board."""
    t = ["%s rev %s: IMPEDANCE TABLE" % (b["name"], b["rev"]), "",
         "Stack-up %s. Impedance control +-10%%. Every controlled line is on an outer layer over a solid ground plane, with ground fill" % b["stackup"],
         "%.2f mm or more to its sides." % b["fill"], "",
         "  %-22s %-12s %-14s %-9s %-9s %-12s %s" % ("kind", "layer", "reference", "width mm", "gap mm", "ohm", "mm on this board")]
    for kind, ohm, layer, ref, w, gap, mm, nets in b["lines"]:
        t.append("  %-22s %-12s %-14s %-9.2f %-9s %-12s %.0f" % (kind, layer, ref, w, "%.2f" % gap if gap else "-", "%d +-10%%" % ohm, mm))
    t += ["", "The pairs' nets: " + "; ".join("%d ohm: %s" % (ohm, nets) for ohm, nets in b["pair_nets"])]
    return t + ["Every 0.15 mm line on F.Cu and B.Cu is a 50 ohm line by its width; those on In3.Cu (L4) are slow and not controlled.",
                "Please ask before a width or a gap is changed: lines pass between the balls of a 0.8 mm BGA with 0.1 mm to spare.",
                "Where a pair opens at a pin or a pad it is not controlled."]


def form(b):
    """[(section, [(field, value, the form's default if this is not it, why)])], as the head's."""
    no = lambda *f: [(x, "No", None, "") for x in f]                    # noqa: E731
    text, rails = remark(b), rails_remark(b)
    for name, t in (("PCB remark", text), ("Assembly remark", rails)):
        if len(t) > LIMIT:
            raise SystemExit("FAILED: the %s has %d characters, the box takes %d" % (name, len(t), LIMIT))
    return [
        ("PCB", [
            ("Base Material", "FR-4", None, ""),
            ("Layers", "6", "2", "in the row High Precision PCB"),
            ("Dimensions", "%g x %g mm" % (b["w"], b["h"]), None, "the form reads it from the zip: check it"),
            ("PCB Qty", "%d" % b["boards"], None, ""),
            ("Product Type", "Industrial/Consumer electronics", None, "")]),
        ("PCB Specifications", [
            ("Different Design", "1", None, ""),
            ("Delivery Format", "Single PCB", None, ""),
            ("PCB Thickness", "1.6mm", None, ""),
            ("PCB Color", "Green", None, ""),
            ("Silkscreen", "White", None, ""),
            ("Material Type", "FR4 TG135", None, "if the form changes it to TG155 by itself, leave that"),
            ("Surface Finish", "ENIG", "OSP", "flat lands for the 0.4 mm pitch and the balls"),
            ("Gold Thickness", '1 U"', None, "")]),
        ("High-spec Options", [
            ("Outer Copper Weight", "1 oz", None, ""),
            ("Inner Copper Weight", "0.5 oz", None, ""),
            ("Specify Layer Sequence", "No", None, ""),
            ("Specify Stackup", "Yes", "No", ""),
            ("Layer Stackup", b["stackup"], "No requirement", "NOT the -7628 the head takes. Its reminder \"actual thickness is %.4f mm\": answer Yes" % b["thickness"]),
            ("Impedance Control", "+-10%", "No requirement", "the table it asks for is IMPEDANCE_TABLE.txt, in the zip"),
            ("Impedance Test Report", "No", None, ""),
            ("Via Covering", "Epoxy Filled & Capped", None, "check it: IPC-4761 type VII, %d vias stand in pads. Free on six layers" % b["in_pads"]),
            ("Via Plating Method (only if the form shows it)", "Not Specified", None, "a row of the four-layer form"),
            ("Min via hole size/diameter", HEAD.via_option(min(b["via_holes"])), "0.3mm/(0.4/0.45mm)", "ours: %s. It may cost extra" % b["vias"]),
            ("Board Outline Tolerance", "+-0.2mm (Regular)", None, ""),
            ("Confirm Production file", "Yes", "No", "look there for the filled holes and the tabs, step 5"),
            ("Mark on PCB", "Remove Mark", None, ""),
            ("Electrical Test", "Flying Probe Fully Test", None, "")]
            + no("Gold Fingers", "Castellated Holes", "Press-Fit Hole", "Edge Plating", "Blind Slots", "UL Marking", "Backdrill", "Humidity Indicator Card") + [
            ("PCB Remark", '"%s"' % text, "empty", "%d of 200 characters: paste what stands between the quotes" % len(text))]),
        ("PCB Assembly", [
            ("PCB Assembly", "On", "Off", ""),
            ("PCBA Type", "Standard", "Economic", ""),
            ("Assembly Side", "Both Sides", "Top Side", "%d parts on the bottom" % b["bottom"]),
            ("PCBA Qty", "%d" % b["assembled"], "%d" % b["boards"], ""),
            ("Edge Rails/Fiducials", "Added by JLCPCB", None, "how and where: the Assembly remark below"),
            ("Confirm Parts Placement", "Yes", "No", "they show the placement before they solder"),
            ("Stencil Storage", "No", None, ""),
            ("Fixture Storage", "No", None, ""),
            ("Parts Selection", "By Customer (Self-Service)", None, "")]),
        ("Advanced Options, row by row, left then right", [
            ("Bake Components", "Yes", "No", "the FPGA, the converters and the Ethernet chip come loose and draw moisture; $8 by JLCPCB's terms, read 2026-12-26 by another board"), ("Photo Confirmation", "No", None, ""),
            ("Board Cleaning", "No", None, ""), ("Conformal Coating", "No", None, ""),
            ("Packaging", "Antistatic bubble film", None, ""), ("Special stencil", "No", None, ""),
            ("Depanel boards & edge rail before delivery", "Yes", "No", "the connectors' edges must be free"), ("Solder Paste", "High temp.", None, "lead-free"),
            ("Flying Probe Test", "No", None, ""), ("Nitrogen reflow soldering", "No", None, ""),
            ("Function test", "No", None, ""), ("Assembly remark", '"%s"' % rails, "No", "%d characters: paste what stands between the quotes" % len(rails))]),
        ("Stencil", [("Stencil", "Off", None, "the assembly makes its own")]),
        ("NEXT: the page Bill of Materials", [
            ("BOM", b["bom"], None, ""),
            ("CPL", b["cpl"], None, "not the _kicad_native one")]),
    ]


def lines(b):
    return HEAD.lines(b, form(b))
