"""What to select at JLCPCB, line by line in the form's own order: make_release.py writes it into FABRICATION_NOTES.txt.

tools/check_order_notes.py (a copy of ai-pcb-design/tools/order_form/, form of 2026-12-24) holds the order of the fields, and the release stops when a line
is missing or stands elsewhere, or a remark is over the box's 200 characters. Jason, 2026-12-24: "If it goes line by line, saying what should be selected, I'm
less likely to mess it up." After wireless-white-rabbit's mfg/order_form.py.

What the board decides is computed by make_release.py and passed in `b`; the rest is chosen here, with its reason.
"""
# the form's own steps for "Min via hole size/diameter": (hole, pads), mm (DroneChirp-TXR mfg/fab_notes.py)
VIA_OPTIONS = [(0.3, "0.4/0.45"), (0.25, "0.35/0.4"), (0.2, "0.3/0.35"), (0.15, "0.25/0.3"), (0.1, "0.2/0.25")]


def via_option(hole):
    for h, pads in VIA_OPTIONS:
        if hole >= h - 1e-6:
            return "%gmm/(%smm)" % (h, pads)
    raise SystemExit("FAILED: a plated hole of %g mm is smaller than the order form offers" % hole)


def remark(b):
    """One box for both things the form has no field for. (Until 2026-12-24 they were two texts of 480 characters together, for a box that takes 200.)"""
    return ("Fill and cap ALL %s mm plated holes, also the %d drilled as component holes (in pads, under paste). "
            "Finished edge 1.45-1.70 mm thick over copper and mask: a 1.73 mm jack clamps it." % (b["sizes"], b["in_pads"]))


V_CUT = 0.4                                                             # mm: JLCPCB's least from copper to a V-cut's line (their capabilities page)


def rails_remark(b):
    """How JLCPCB's rails are to be joined. b["rails"] is make_release.rails()."""
    r = b["rails"]
    if r["copper"] >= V_CUT and not r["zones"]:
        return ""
    return ("Edge rails on the two %g mm edges only, joined by tabs with a routed gap, NO V-cut: copper is %.1f mm from the edge. "
            "No tab within 3 mm of pads that reach the edge (edge connectors, fitted later)." % (b["w"], r["copper"]))


def panel_request(b):
    """The same in full, as a text in the Gerber zip: the remark has room for no figures."""
    r = b["rails"]
    t = ["%s rev %s: PANEL REQUEST (Edge Rails/Fiducials: Added by JLCPCB)" % (b["name"], b["rev"]), "",
         "Rails on the two %g mm edges only (top and bottom of the drawing), none on the %g mm edges." % (b["w"], b["h"]),
         "Joined by tabs with a routed gap. No V-cut: copper comes to %.2f mm of the outline, and some pads reach it." % r["copper"],
         "No tab in these stretches, mm from the left end of the edge, seen from the top side:"]
    t += ["  %-7s %5.1f to %5.1f   (%s)" % (e, a, z, who) for e, a, z, who in r["zones"]]
    return t + ["Those pads are for edge connectors, which we solder ourselves after the rails are off: the edge must be clean there.",
                "Remove the rails before delivery."]


def form(b):
    """[(section, [(field, value, the form's default if this is not it, why)])]"""
    no = lambda *f: [(x, "No", None, "") for x in f]                    # noqa: E731
    via = via_option(b["min_hole"])
    text, rails = remark(b), rails_remark(b)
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
            ("PCB Thickness", "1.6mm", None, "no thicker: the edge jacks' slot is 1.73 mm"),
            ("PCB Color", "Green", None, ""),
            ("Silkscreen", "White", None, ""),
            ("Material Type", "FR4 TG135", None, "if the form changes it to TG155 by itself, leave that"),
            ("Surface Finish", "ENIG", "OSP", ""),
            ("Gold Thickness", '1 U"', None, "")]),
        ("High-spec Options", [
            ("Outer Copper Weight", "1 oz", None, ""),
            ("Inner Copper Weight", "0.5 oz", None, ""),
            ("Specify Layer Sequence", "No", None, ""),
            ("Specify Stackup", "Yes", "No", ""),
            ("Layer Stackup", b["stackup"], "No requirement", "its reminder \"actual thickness is %.4f mm, not 1.6\": answer Yes, the jacks fit it" % b["thickness"]),
            ("Impedance Control", "+-10%", "No requirement", "the table it asks for is IMPEDANCE_TABLE.txt, in the zip"),
            ("Impedance Test Report", "No", None, ""),
            ("Via Covering", "Epoxy Filled & Capped", None, "check it: vias stand in pads. Free on six layers"),
            ("Via Plating Method (only if the form shows it)", "Not Specified", None, "a row of the four-layer form"),
            ("Min via hole size/diameter", via, None if via.startswith("0.3mm") else "0.3mm/(0.4/0.45mm)", "ours are %g mm in %g mm" % (b["min_hole"], b["via_pad"])),
            ("Board Outline Tolerance", "+-0.2mm (Regular)", None, ""),
            ("Confirm Production file", "Yes", "No", "look there for the filled holes, step 5"),
            ("Mark on PCB", "Remove Mark", None, ""),
            ("Electrical Test", "Flying Probe Fully Test", None, "")]
            + no("Gold Fingers", "Castellated Holes", "Press-Fit Hole", "Edge Plating", "Blind Slots", "UL Marking", "Backdrill", "Humidity Indicator Card") + [
            ("PCB Remark", '"%s"' % text, "empty", "%d of 200 characters: paste what stands between the quotes" % len(text))]),
        ("PCB Assembly", [
            ("PCB Assembly", "On", "Off", ""),
            ("PCBA Type", "Standard", "Economic", ""),
            ("Assembly Side", "Top Side", None, ""),
            ("PCBA Qty", "%d" % b["assembled"], "%d" % b["boards"], ""),
            ("Edge Rails/Fiducials", "Added by JLCPCB", None, "how and where: the Assembly remark below"),
            ("Confirm Parts Placement", "Yes", "No", "they show the placement before they solder"),
            ("Stencil Storage", "No", None, ""),
            ("Fixture Storage", "No", None, ""),
            ("Parts Selection", "By Customer (Self-Service)", None, "")]),
        ("Advanced Options, row by row, left then right", [
            ("Bake Components", "Yes", "No", "the mixers, the oscillator and the amplifier come loose and draw moisture; $8 by JLCPCB's terms, read 2026-12-26 by another board"), ("Photo Confirmation", "No", None, ""),
            ("Board Cleaning", "No", None, ""), ("Conformal Coating", "No", None, ""),
            ("Packaging", "Antistatic bubble film", None, ""), ("Special stencil", "No", None, ""),
            ("Depanel boards & edge rail before delivery", "Yes", "No", "the edge jacks need the bare edge"), ("Solder Paste", "High temp.", None, "lead-free"),
            ("Flying Probe Test", "No", None, ""), ("Nitrogen reflow soldering", "No", None, ""),
            ("Function test", "No", None, ""), ("Assembly remark", '"%s"' % rails, "No", "%d characters: paste what stands between the quotes" % len(rails)) if rails else ("Assembly remark", "No", None, "")]),
        ("Stencil", [("Stencil", "Off", None, "the assembly makes its own")]),
        ("NEXT: the page Bill of Materials", [
            ("BOM", b["bom"], None, ""),
            ("CPL", b["cpl"], None, "not the _kicad_native one")]),
    ]


def lines(b, asked=None):
    """asked: another board's form() (digitizer/mfg/order_form_d.py); None is the head's."""
    out = ["1. Upload %s." % b["zip"], "2. Set the form from top to bottom. A line marked >> is not the form's default.", ""]
    for section, rows in asked or form(b):
        out.append("  " + section)
        for field, value, default, why in rows:
            say = " ".join(x for x in ("NOT %s." % default if default else "", why) if x)
            head = "  %s %s %s  " % (">>" if default else "  ", field + " " + "." * (46 - len(field)), value)
            if len(value) > 60:                                         # a remark: its text alone on the line, the reason under it
                out += [head.rstrip()] + ["  %53s%s" % ("", say)] * bool(say)
            else:
                out += [(head.ljust(85) + say).rstrip()]
        out.append("")
    return out


def impedance_table(b):
    """The text JLCPCB needs beside "+-10%": which lines are controlled. b["rf"]: {layer: mm of 50 ohm track}, measured on the board."""
    t = ["%s rev %s: IMPEDANCE TABLE" % (b["name"], b["rev"]), "",
         "Stack-up %s. Impedance control +-10%%. Coplanar lines with ground on both sides and a ground plane under them." % b["stackup"], "",
         "  layer    reference layer    width mm    gap to ground mm    single-ended ohm    length on this board mm"]
    for layer, ref in (("F.Cu (L1)", "In1.Cu (L2)"), ("B.Cu (L6)", "In4.Cu (L5)")):
        t.append("  %-8s %-18s %-11.2f %-19.2f 50 +-10%%             %.0f" % (layer, ref, b["line_w"], b["line_gap"], b["rf"][layer.split()[0]]))
    return t + ["", "No other track is controlled. Please do not change a width or a gap without asking: the lines also carry matched parts.",
                "The gap closes at the pads of parts; short necks at pads are not controlled."]
