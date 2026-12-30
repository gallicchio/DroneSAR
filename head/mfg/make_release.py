#!/usr/bin/env python3
"""The manufacturing release, for JLCPCB: everything to upload, in one folder.

    python3 head/mfg/make_release.py [--boards N] [--assembled N] [--refresh]

--boards is the number of bare boards ordered (JLCPCB's minimum, 5), --assembled how many of them JLCPCB fits parts to (their
minimum, 2). Writes head/mfg/release/ (ignored by git: built again on the day of the order):

    DroneSAR-C_gerbers.zip              Gerbers and drill files, IMPEDANCE_TABLE.txt and PANEL_REQUEST.txt
    DroneSAR-C_bom.csv                  one line per LCSC code
    DroneSAR-C_cpl_jlcpcb_upload.csv    the placements to upload: turned and moved to JLCPCB's own drawings of the parts
    DroneSAR-C_cpl_kicad_native.csv     the same as KiCad has them, for reference: not uploaded
    PLACEMENT_CHECKS.txt             the parts to look at in JLCPCB's placement preview
    FOOTPRINT_CHECK.txt              each part's land pattern at JLCPCB against the board's copper
    DroneSAR-C_assembly_*.pdf           every designator
    cost_estimate.csv                stock and price per code, with the time asked
    FABRICATION_NOTES.txt            JLCPCB's order form line by line (order_form.py), then what to do before and after it, and the total

It stops if a part has no code, a code's description disagrees with the schematic's value or package, the board has no filled
zones, the rule check is not clean, a part wants a hole that the board lacks, JLCPCB's drawing of a part cannot be read and
nobody has compared it by hand (READ_BY_HAND), a rating is below what the circuit asks (ratings()), the Gerber job file has
another stack-up than gen/stack.py, or the notes do not follow JLCPCB's order form line by line with a remark of 200 characters at most, or they choose
impedance control and the zip has no impedance table (tools/check_order_notes.py; Jason, 2026-12-24). It orders nothing. After BenchRF's mfg/make_release.py.
"""
import collections, csv, datetime, json, math, os, re, shutil, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "tools"))
sys.path.insert(0, os.path.join(ROOT, "gen"))
import kienv, jlc_api, jlc_rotation, order_form, check_order_notes, release_age, fit_pdf, parts_survey  # noqa: E401
import circuit as CI
import lib
import board_info as BI
import stack as ST
import rfplan as RP
from sexp import parse, kids, kid, val

NAME = BI.NAME
PCB = BI.PCB
NETLIST = BI.NETLIST
OUT = BI.RELEASE
GERBER_LAYERS = ("F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts")
NOT_PARTS = ("TP", "H")                        # bare pads and holes: nothing to place
# JLCPCB publishes no land pattern for these: what was compared instead, by a person or in a review
READ_BY_HAND = {"C42394535": "the jack: gen/launch_geom.py's land is Amphenol's own drawing, 132322",
                "C5153974": "FRC0402F5360TS, a 0402 resistor of the same series and land as the other FRC0402 of this board"}
CIRCUIT = CI.build()
HAND = {r: lib.HAND[p.type.mpn] for r, p in CIRCUIT.parts.items() if p.type.mpn in lib.HAND}         # the shields and the edge jacks: by hand after assembly
HAND["J20"] = "2x20 header, on the back: a second assembly side costs more than soldering it"
DNP = {r for r, p in CIRCUIT.parts.items() if p.dnp}


def run(args):
    return kienv.run_cli(args)


# ---------------------------------------------------------------------------
def components():
    """Every part, from the board (where and which way) and the netlist (its
    LCSC code), classed smt / hand / none."""
    doc = parse(open(NETLIST, encoding="utf-8").read())[0]
    code, value = {}, {}
    for c in kids(kid(doc, "components"), "comp"):
        ref = val(kid(c, "ref"))
        value[ref] = val(kid(c, "value"))
        fl = kid(c, "fields")
        for f in kids(fl, "field") if fl else []:
            if val(kid(f, "name")) == "LCSC" and len(f) > 2:
                code[ref] = val(f, 2)
    own = tempfile.TemporaryDirectory(prefix="pos-")                    # head/build/pos.csv was one file for both boards' releases: one that read while another wrote saw no parts (2026-12-26)
    pos = os.path.join(own.name, "pos.csv")
    run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
         "--use-drill-file-origin", "-o", pos, PCB])
    rows = []
    for r in csv.DictReader(open(pos, encoding="utf-8")):
        ref = r["Ref"]
        if ref.startswith(NOT_PARTS) and re.match(r"^(TP|H)\d+$", ref):
            cls = "none"
        elif ref in DNP:
            cls = "none"
        elif ref in HAND:
            cls = "hand"
        elif not code.get(ref):
            cls = "nocode"
        else:
            cls = "smt"
        rows.append(dict(ref=ref, value=value.get(ref, r["Val"]), fp=r["Package"], lcsc=code.get(ref, ""),
                         x=float(r["PosX"]), y=float(r["PosY"]), rot=float(r["Rot"]) % 360.0,
                         side=r["Side"], cls=cls))
    rows.sort(key=lambda r: (re.sub(r"\d+", "", r["ref"]), int(re.sub(r"\D", "", r["ref"]) or 0)))
    return rows


def write_bom(rows):
    smt = [r for r in rows if r["cls"] == "smt"]
    by = collections.defaultdict(list)
    for r in smt:
        by[r["lcsc"]].append(r)
    with open(os.path.join(OUT, NAME + "_bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for c, group in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            values = list(dict.fromkeys(g["value"] for g in group))      # J3 "SWD" and J4 "UART": one part
            w.writerow(["/".join(values), ",".join(g["ref"] for g in group), group[0]["fp"], c])
    with open(os.path.join(OUT, "hand_solder.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Footprint", "Why"])
        listed = set()
        for r in rows:
            if r["cls"] == "hand":
                w.writerow([r["ref"], r["value"], r["fp"], HAND[r["ref"]]])
                listed.add(r["ref"])
        # the board leaves a hand-soldered part out of KiCad's position file, which `rows` is read from: the three shield frames were
        # in no list of the release until a reviewer of the order's files missed them (2026-12-24). The list is the circuit's.
        for ref in sorted(set(HAND) - listed, key=lambda s: (re.sub(r"\d+", "", s), int(re.sub(r"\D", "", s) or 0))):
            p = CIRCUIT.parts[ref]
            w.writerow([ref, p.type.mpn or p.value, p.type.footprint.split(":")[-1], HAND[ref]])
    return smt, by


def holes_in_pads():
    """Plated holes that stand in a surface pad of a footprint, by diameter: {mm: holes}. The drill file calls them component holes,
    not vias, so "fill the vias" does not name them, and paste is printed on to them."""
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    out = collections.Counter()
    for fp in kids(doc, "footprint"):
        pads = kids(fp, "pad")
        smd = {val(p, 1) for p in pads if val(p, 2) == "smd"}
        for p in pads:
            if val(p, 2) == "thru_hole" and val(p, 1) in smd:
                d = kid(p, "drill")
                out[min(float(v) for v in (val(d, i) for i in range(1, len(d))) if re.match(r"^[\d.]+$", str(v)))] += 1
    return out


PAGE = (150.0, 100.0)                               # gen/board.py's ORIGIN: where the board's corner is on KiCad's page


def past_the_edge(smt):
    """(mm, part): the placed part whose pad comes nearest the outline, and how near (a pad's half diagonal off its centre: an
    under-estimate). At 0 or less the part stands on the edge or past it, and a rail cannot stand there."""
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    placed, best = {r["ref"] for r in smt}, (1e9, "")
    nums = lambda node: [float(val(node, i)) for i in range(1, len(node)) if re.match(r"^-?[\d.]+$", str(val(node, i)))]
    for fp in kids(doc, "footprint"):
        ref = next((val(p, 2) for p in kids(fp, "property") if val(p) == "Reference"), None)
        if ref not in placed:
            continue
        at = nums(kid(fp, "at"))
        a = math.radians(at[2] if len(at) > 2 else 0.0)
        for p in kids(fp, "pad"):
            q, size = nums(kid(p, "at")), nums(kid(p, "size"))
            x = at[0] + q[0] * math.cos(a) + q[1] * math.sin(a) - PAGE[0]
            y = at[1] - q[0] * math.sin(a) + q[1] * math.cos(a) - PAGE[1]
            best = min(best, (min(x, y, RP.W - x, RP.H - y) - math.hypot(*size[:2]) / 2, ref))
    return best


def datum_shift(r, fits):
    """How far to move one placement in the JLCPCB CPL (x right, y up, mm).

    JLCPCB puts THEIR library part's origin at the CPL's position.  Where that
    is not KiCad's origin, the part lands off its pads by the difference:
    every USB-C so far, 1.3-1.6 mm towards its pad row, hanging off the board
    in the preview until moved by hand.  mfg/footprint_check.py fits their
    land pattern onto ours and finds where their origin sits in our footprint
    (dx, dy); here that point is carried onto the board.  Only past
    DATUM_OK, and only when the fit is good, so fitting noise moves nothing."""
    import footprint_check as FC
    fit = fits.get((r["lcsc"], r["side"] == "bottom"))
    if not fit or math.hypot(fit["dx"], fit["dy"]) <= FC.DATUM_OK or fit["worst"] > FC.LAND_OK:
        return 0.0, 0.0
    if r["side"] != "top":
        raise SystemExit("FAILED: %s has a datum offset on the bottom side, which this does not handle" % r["ref"])
    a = math.radians(r["rot"])                   # KiCad: counter-clockwise, in a y-down world
    sx = fit["dx"] * math.cos(a) + fit["dy"] * math.sin(a)
    sy = -fit["dx"] * math.sin(a) + fit["dy"] * math.cos(a)
    return round(sx, 3), round(-sy, 3)           # the CPL's y points up


def correction(r, fits):
    """(degrees, how it is known): a reading from a preview or a built board first, else JLCPCB's own drawing laid on ours by
    pin number (mfg/footprint_check.py)."""
    deg, conf, why = jlc_rotation.correction(r["fp"], r["lcsc"])
    if conf not in ("none", "unknown", "") and (deg or conf != "predicted") and why:
        return deg, conf
    fit = fits.get((r["lcsc"], False))
    return ((360 - fit["deg"]) % 360, "by pin number") if fit else (deg, "NOT KNOWN")


def laid_down(smt, fits):
    """Every placement's rotation as it will be uploaded, against JLCPCB's own drawing of that code laid on the board's pads pin
    for pin. A reading kept per package is not enough: JLCPCB draws the LP5907-3.0 (C475492) lying down and the LP5907-3.3
    (C80670) upright, both "SOT-23-5", and the package's reading of 180 put U45 a quarter turn off its pads until a reviewer of
    the order's files laid the drawings down (2026-12-24). Parts of three pads or more whose drawing fits by pad number: the
    number says which pad is which. Two-pad parts are left to PLACEMENT_CHECKS.txt: a number does not say where a diode's
    cathode is. Returns the faults."""
    bad = []
    for r in smt:
        fit = fits.get((r["lcsc"], r["side"] == "bottom"))
        if not fit or fit.get("how") != "by name" or fit.get("n", 0) < 3 or fit["worst"] > FC_LAND_WARN:
            continue
        used, want = correction(r, fits)[0] % 360, (360 - fit["deg"]) % 360
        if used != want:
            bad.append("%s (%s, %s): the upload turns it by %d, and JLCPCB's own drawing of this code fits the board's pads at %d "
                       "(%d pads by number, worst %.2f mm). Give the code its own line in jlc_rotation.JLC_ROTATION_BY_PART"
                       % (r["ref"], r["lcsc"], r["fp"], used, want, fit["n"], fit["worst"]))
    return bad


FC_LAND_WARN = 0.50                                 # footprint_check.LAND_WARN: a drawing that fits worse than this decides nothing


def seen(r):
    """Has this part been read in a placement preview, with THIS code? A reading of its footprint on another board, with another
    code, is not one: it is what called U45 "read right in a preview already" (2026-12-24)."""
    by = jlc_rotation.JLC_ROTATION_BY_PART.get(r["lcsc"])
    return jlc_rotation.symmetric(r["fp"]) or (by is not None and by[1] != "predicted")


def write_cpl(smt, fits):
    unchecked = collections.OrderedDict()           # LCSC code -> its placements, never seen in a preview
    moved = []                                      # (row, dx, dy): placements moved to JLCPCB's origin
    for name, corrected in ((NAME + "_cpl_jlcpcb_upload.csv", True), (NAME + "_cpl_kicad_native.csv", False)):
        with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for r in smt:
                rot = (r["rot"] + correction(r, fits)[0]) % 360 if corrected else r["rot"]
                x, y = r["x"], r["y"]
                if corrected:
                    # a part on the back counts as unchecked even where its correction was read on
                    # top (rev A placed nothing on the back): there the mirror rule applies too
                    if not seen(r) or (
                            r["side"] == "bottom" and not jlc_rotation.symmetric(r["fp"])):
                        unchecked.setdefault(r["lcsc"], []).append(r)
                    dx, dy = datum_shift(r, fits)
                    if dx or dy:
                        moved.append((r, dx, dy))
                        x, y = x + dx, y + dy
                w.writerow([r["ref"], "%.3fmm" % x, "%.3fmm" % y, r["side"].capitalize(), "%g" % rot])
    return unchecked, moved


def placement_checks(rows, unchecked, fits, moved):
    """What to look at in JLCPCB's 'Confirm parts placement' preview, part by part.
    `fits` is mfg/footprint_check.py's FITS: the turn that laid JLCPCB's drawing
    of each part on our footprint, by pin number, printed as a cross-check."""
    L = ["%s rev %s: PLACEMENT CHECKS for JLCPCB's preview" % (NAME, BI.REV), ""]
    if moved:
        L += ["MOVED in %s_cpl_jlcpcb_upload.csv to where JLCPCB's library puts the part's" % NAME,
              "origin (their drawing's zero is not KiCad's; FOOTPRINT_CHECK.txt's 'datum').  In the",
              "preview each should sit squarely on its pads.  If one sits off them by about the same",
              "distance the other way, their library has changed: say so, and it goes into the code.", ""]
        for r, dx, dy in moved:
            L.append("  %-6s %-10s %-44s moved (%+.3f, %+.3f) mm (x right, y up)"
                     % (r["ref"], r["lcsc"], r["fp"][:44], dx, dy))
        L.append("")
    L += [
         "The CPL's rotations are KiCad's plus mfg/jlc_rotation.py's corrections.  Any part",
         "listed below has not yet been seen right in a preview: its correction is PREDICTED",
         "from JLCPCB's own drawing of the part, by pin number or by polarity mark",
         "(jlc_rotation.py says how; the method has been right on every top-side part read",
         "so far, GPiBridge's eleven included).  In the preview, check each one's pin 1 or",
         "polarity mark (JLCPCB's dot) against the board, write down any part that is wrong",
         "and by how much, and put what you saw into jlc_rotation.py.", "",
         "Not yet seen right in a preview:"]
    look = {
        "RP2350A_QFN-60_7x7mm_P0.4mm_RPi": "pin 1 at the bottom-right corner (the chip is turned 180), by the silk dot",
        "SOIC-20W_7.5x12.8mm_P1.27mm": "pin 1 bottom left, by the silk triangle; U2 and U3 face the same way",
        "SOT-23": "pin 1 by the silk triangle",
        "SOT-23-3": "pin 1 by the silk triangle",
        "LED_0805_2012Metric": "cathode (pad 1) to the LEFT, inside the silk bracket",
        "L_Abracon_AOTA-B201610_RPi": "the white dot on the RIGHT pad (pad 1, +1V1), by the silk dot, as on "
                                      "Raspberry Pi's own boards",
        "JST_SH_BM03B-SRSS-TB_1x03-1MP_P1.00mm_Vertical": "the opening faces up; pin 1 at the top, by the silk step",
    }
    for code, group in unchecked.items():
        fp = group[0]["fp"]
        (corr, conf), why = correction(group[0], fits), jlc_rotation.correction(fp, code)[2]
        L.append("  %-8s %-12s %-10s %s" % (", ".join(g["ref"] for g in group),
                                          "/".join(dict.fromkeys(g["value"] for g in group)), code, fp))
        L.append("      correction %d (%s)%s" % (corr, conf, ": " + why if why else ""))
        if group[0]["side"] == "bottom":
            L.append("      ON THE BACK: KiCad's angle is mirrored first (180 - angle: jlc_rotation.BOTTOM_FLIP,")
            L.append("      read on ECP5-2ADC-2DAC's back), then corrected; JLCPCB's bottom preview shows it")
        fit = fits.get((code, group[0]["side"] == "bottom"))
        if fit:
            turn = "as drawn" if fit["deg"] == 0 else ("turned 180" if fit["deg"] == 180 else
                                                       "turned %d clockwise" % fit["deg"])
            by_pins = (360 - fit["deg"]) % 360
            L.append("      JLCPCB's drawing lies on ours %s (by pin number, %d pads, worst %.2f mm): %s"
                     % (turn, fit["n"], fit["worst"],
                        "agrees" if by_pins == corr else "would say %d, see above" % by_pins))
        else:
            L.append("      JLCPCB has no drawing of it: nothing was compared. Look at it in the preview")
        if fp in look:
            L.append("      look for: %s" % look[fp])
    if not unchecked:
        L.append("  (none: every polarized part's rotation has been read in a preview)")
    read = [r["ref"] for r in rows if r["cls"] == "smt" and not jlc_rotation.symmetric(r["fp"])
            and seen(r) and r["side"] != "bottom"]
    L += ["", "Read right in a preview already, with this code: " + (" ".join(sorted(read, key=lambda x: (re.sub(r"\d+", "", x),
                                                                                       int(re.sub(r"\D", "", x) or 0)))) or "none"),
          "No orientation to get wrong (two pads, or symmetric): " + ", ".join(
              sorted({r["fp"] for r in rows if r["cls"] == "smt" and jlc_rotation.symmetric(r["fp"])}))]
    open(os.path.join(OUT, "PLACEMENT_CHECKS.txt"), "w").write("\n".join(L) + "\n")
    return L


def rails():
    """What JLCPCB's rails meet on the two long edges, from the finished board: {"copper": mm from the outline to the nearest copper on any edge,
    "zones": [(edge, from, to, parts)] where no tab may stand: 3 mm either side of a pad within 1 mm of the edge}. The short edges get no rail: the
    receive jacks' lands and a track are on the right one, with ceramic capacitors 0.6 mm from it that a breaking tab would bend."""
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    f = lambda n, i: float(val(n, i))                                   # noqa: E731
    near = lambda x, y: min(x - PAGE[0], y - PAGE[1], PAGE[0] + RP.W - x, PAGE[1] + RP.H - y)      # noqa: E731
    copper = min(near(f(pt, 1), f(pt, 2)) for z in kids(doc, "zone") for p in kids(z, "filled_polygon") for pt in kids(kid(p, "pts"), "xy"))
    copper = min([copper] + [near(f(kid(s, e), 1), f(kid(s, e), 2)) - f(kid(s, "width"), 1) / 2 for s in kids(doc, "segment") for e in ("start", "end")])
    zones = []
    for fp in kids(doc, "footprint"):
        ref = next((val(p, 2) for p in kids(fp, "property") if val(p) == "Reference"), "")
        at = kid(fp, "at")
        a = math.radians(f(at, 3) if len(at) > 3 else 0.0)
        for p in kids(fp, "pad"):
            if val(p, 2) == "np_thru_hole":
                continue
            q, s = kid(p, "at"), kid(p, "size")
            t = math.radians(f(q, 3) if len(q) > 3 else 0.0)            # a pad's angle is the page's, not the footprint's
            x = f(at, 1) + f(q, 1) * math.cos(a) + f(q, 2) * math.sin(a) - PAGE[0]
            y = f(at, 2) - f(q, 1) * math.sin(a) + f(q, 2) * math.cos(a) - PAGE[1]
            hx = (abs(f(s, 1) * math.cos(t)) + abs(f(s, 2) * math.sin(t))) / 2
            hy = (abs(f(s, 1) * math.sin(t)) + abs(f(s, 2) * math.cos(t))) / 2
            for edge, gap in (("top", y - hy), ("bottom", RP.H - y - hy)):
                if gap < 1.0:
                    zones.append([edge, x - hx - 3.0, x + hx + 3.0, {ref}])
    out = []
    for z in sorted(zones, key=lambda z: (z[0], z[1])):
        if out and out[-1][0] == z[0] and z[1] <= out[-1][2]:
            out[-1][2], out[-1][3] = max(out[-1][2], z[2]), out[-1][3] | z[3]
        else:
            out.append(z)
    for edge in ("top", "bottom"):                                      # there must be room for the tabs: two of 5 mm with 40 mm between them
        free = RP.W - sum(min(z[2], RP.W) - max(z[1], 0.0) for z in out if z[0] == edge)
        if free < 50.0:
            raise SystemExit("FAILED: only %.0f mm of the %s edge are free for a rail's tabs" % (free, edge))
    return dict(copper=copper, zones=[(e, max(a, 0.0), min(b, RP.W), ", ".join(sorted(w))) for e, a, b, w in out])


def controlled():
    """The finished board's 50 ohm track by layer, mm. It stops if any of it lies on an inner layer or if a line is mostly of another width."""
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    names = {val(n, 1): val(n, 2) for n in kids(doc, "net")}
    out, other = collections.Counter(), 0.0
    for s in kids(doc, "segment"):
        net = val(kid(s, "net"), 1)
        if names.get(net, net) not in RP.RF:
            continue
        a, b = kid(s, "start"), kid(s, "end")
        mm = math.hypot(float(val(a, 1)) - float(val(b, 1)), float(val(a, 2)) - float(val(b, 2)))
        if abs(float(val(kid(s, "width"))) - ST.LINE_W) < 0.005:
            out[val(kid(s, "layer"))] += mm
        else:
            other += mm
    if set(out) - {"F.Cu", "B.Cu"} or other > 5.0:
        raise SystemExit("FAILED: the 50 ohm lines are not as the impedance table says: %s, %.1f mm of other widths" % (dict(out), other))
    return out


def export_gerbers():
    gerb = os.path.join(OUT, "gerbers")
    if os.path.isdir(gerb):
        shutil.rmtree(gerb)
    os.makedirs(gerb)
    run(["pcb", "export", "gerbers", "-o", gerb, "--layers", GERBER_LAYERS, "--no-protel-ext",
         "--subtract-soldermask", "--use-drill-file-origin", PCB])
    run(["pcb", "export", "drill", "-o", gerb + os.sep, "--format", "excellon", "--drill-origin", "plot",
         "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-separate-th",
         "--generate-map", "--map-format", "gerberx2", PCB])
    b = dict(name=NAME, rev=BI.REV, stackup=BI.STACKUP, line_w=ST.LINE_W, line_gap=ST.LINE_GAP, rf=controlled(), w=RP.W, h=RP.H, rails=rails())
    open(os.path.join(gerb, "PANEL_REQUEST.txt"), "w").write("\n".join(order_form.panel_request(b)) + "\n")
    open(os.path.join(gerb, "IMPEDANCE_TABLE.txt"), "w").write("\n".join(order_form.impedance_table(b)) + "\n")
    zpath = os.path.join(OUT, NAME + "_gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(gerb)):
            z.write(os.path.join(gerb, fn), fn)
    for side, layers, mirror in (("top", "F.Fab,F.Silkscreen,Edge.Cuts", False),
                                 ("bottom", "B.Fab,B.Silkscreen,Edge.Cuts", True)):
        p = os.path.join(OUT, "%s_assembly_%s.pdf" % (NAME, side))
        run(["pcb", "export", "pdf", "-o", p, "--layers", layers, "--mode-single", "--exclude-value"]
            + (["--mirror"] if mirror else []) + [PCB])
        fit_pdf.fit(p, p, caption="%s rev %s, assembly, %s, %s. Scale {scale} to 1" % (NAME, BI.REV, side + (" (seen from the back)" if mirror else ""), BI.DATE))
        if not fit_pdf.check(p):
            raise SystemExit("FAILED: %s does not fill its page" % p)
    return zpath, sorted(os.listdir(gerb))


# ---------------------------------------------------------------------------
PKG = {"R_0402_1005Metric": "0402", "C_0402_1005Metric": "0402", "C_0603_1608Metric": "0603",
       "R_0402_RPi": "0402", "C_0402_RPi": "0402", "C_0402_RPi_wide": "0402", "LED_0805_2012Metric": "0805"}
UNIT = {"p": ["pF"], "n": ["nF"], "u": ["uF", "µF"], "r": ["Ω"], "k": ["kΩ"], "m": ["MΩ"],
        "uh": ["uH", "µH"]}


def code_value_check(smt, refresh):
    """Every code's JLCPCB description must carry the schematic's value and
    package.  Returns the offenders, and the parts that could not be asked."""
    seen, bad, unasked = set(), [], []
    for r in smt:
        key = (r["lcsc"], r["value"], r["fp"])
        if key in seen:
            continue
        seen.add(key)
        try:
            p, ts = jlc_api.by_code(r["lcsc"], refresh=refresh)
        except Exception as e:
            unasked.append("%s (%s): %s" % (r["lcsc"], r["value"], e))
            continue
        if not p:
            bad.append("%s (%s): JLCPCB does not know it" % (r["lcsc"], r["value"]))
            continue
        desc = " ".join(str(p.get(k) or "") for k in ("describe", "componentModelEn", "componentSpecificationEn",
                                                     "componentTypeEn", "erpComponentName")).lower()
        want = PKG.get(r["fp"])
        if want and want not in desc:
            bad.append("%s (%s %s): JLCPCB says %s" % (r["lcsc"], r["value"], want, desc[:80]))
            continue
        v = r["value"].lower().replace("µ", "u")
        m = re.match(r"^([\d.]+)\s*(p|n|u|k|m|uh)?(\b|$)", v)
        if r["fp"].startswith(("R_", "C_")) and m:
            num, u = m.group(1), (m.group(2) or "r")
            units = UNIT["uh" if u == "uh" else u] if not r["fp"].startswith("C_") or u != "r" else ["F"]
            if r["fp"].startswith("C_"):
                units = {"p": ["pF"], "n": ["nF"], "u": ["uF", "µF"]}.get(u, ["F"])
            if not any((num + sep + un).lower() in desc for un in units for sep in ("", " ")):
                bad.append("%s (%s): JLCPCB says %s" % (r["lcsc"], r["value"], desc[:80]))
    return bad, unasked


OHM = {"r": 1.0, "k": 1e3, "m": 1e6}
VOLTS = {"V6": 6.5, "V12": 26.0, "V12F": 26.0, "9V0": 9.5}          # V: the most a rail may have; every other net of the board is 5 V or less
STANDARDS = ()


def asked(value):
    """A value as the schematic writes it, in ohm or farad: 4k7, 24R9, 1M1, 100n, 4u7, 10n 50V, 4x10k."""
    v = value.split()[0].lower().split("x")[-1]
    m = re.match(r"^(\d+)([rkmpnu])(\d*)$", v)
    if not m:
        return None
    x = float(m.group(1) + "." + (m.group(3) or "0"))
    return x * (OHM.get(m.group(2)) or {"p": 1e-12, "n": 1e-9, "u": 1e-6}[m.group(2)])


def stated(desc, unit):
    """The same out of JLCPCB's description: '4.7kΩ', '470mΩ', '10nF'."""
    m = re.search("([\\d.]+)\\s*([kMm]?)Ω" if unit == "ohm" else "([\\d.]+)\\s*([pnuµ])F\\b", desc)
    return m and float(m.group(1)) * {"": 1.0, "m": 1e-3, "k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6}[m.group(2)]


def volts_on(ref, C):
    """The most DC a two-pin part can have across it."""
    return max(VOLTS.get(n, 5.25) for n in C.parts[ref].net.values())


def ratings(smt, C=None, ask=None):
    """Value, tolerance, voltage, dielectric and power of every resistor and capacitor, from JLCPCB's own description of the code
    ordered. Returns the offenders."""
    C, ask, bad, done = C or CI.build(), ask or (lambda c: jlc_api.by_code(c)[0]), [], {}
    for r in smt:
        kind = {"R_": "ohm", "C_": "farad"}.get(r["fp"][:2])
        if not kind:
            continue
        d = done.setdefault(r["lcsc"], (ask(r["lcsc"]) or {}).get("describe") or "")
        want, got = asked(r["value"]), stated(d, kind)
        say = lambda t: bad.append("%s %s (%s): %s; JLCPCB says %s" % (r["ref"], r["value"], r["lcsc"], t, d[:90]))        # noqa: E731,B023
        if want is None or got is None or abs(got - want) > 1e-6 * abs(want):
            say("the value reads %s, the schematic asks %s" % (got, want))
            continue
        if want == 0:                                   # a link: it has no tolerance, and nothing here asks it for power
            continue
        tol = re.search("\u00b1([\\d.]+)%", d)
        most = 0.1 if "0.1%" in r["value"] else 5.0 if r["fp"].startswith("R_Array") else 1.0 if kind == "ohm" else 20.0
        if want < 10e-12 and not tol:                   # JLCPCB leaves a tolerance in pF out: it is a letter of the part number, "1H5R6B" or "...R20W": B 0.1, C 0.25, W 0.05 pF
            if not re.search(r"R\d+[WBC]|\dR\d[WBC]", (ask(r["lcsc"]) or {}).get("componentModelEn") or ""):
                say("no tolerance to be read from the part number")
        elif not tol or float(tol.group(1)) > most:
            say("tolerance over %g %%" % most)
        if kind == "farad":
            v = re.search(r"(?<![\d.])([\d.]+)V\b", d)
            need = volts_on(r["ref"], C) * (1.9 if want > 0.5e-6 else 1.3)     # a large X5R loses half its value near its rating
            if not v or float(v.group(1)) < min(need, 10.0 if need < 12 else need):
                say("rated under %.0f V" % need)
            if want < 0.9e-9 and "C0G" not in d or want >= 0.9e-9 and not re.search("X[57]R|C0G", d):
                say("dielectric")
        elif r["value"] in STANDARDS:
            mw = re.search(r"([\d.]+)mW", d)
            if not mw or float(mw.group(1)) < (63 if r["value"] == "100R 0.1%" else 100):      # Vishay's sheet: 105 mW in "power" operation
                say("power")
    return bad


def job_file(gerb):
    """The Gerber job file's stack-up and revision against gen/stack.py's."""
    d = json.load(open(os.path.join(gerb, NAME + "-job.gbrjob"), encoding="utf-8"))
    got = [round(q["Thickness"], 4) for q in d["MaterialStackup"] if q["Type"] in ("Copper", "Dielectric")]
    want = [t for _, _, t in ST.STACKUP]
    g = d["GeneralSpecs"]
    if got != want or g["Finish"] != "ENIG" or g["ProjectId"]["Revision"] != BI.REV:
        raise SystemExit("FAILED: the Gerber job file says stack-up %s, finish %s, revision %s" % (got, g["Finish"], g["ProjectId"]["Revision"]))


def drilled(gerb):
    """Holes in the two drill files, by tool: {(file, mm): holes}."""
    out = collections.Counter()
    for fn in sorted(os.listdir(gerb)):
        if fn.endswith(".drl"):
            tools, now = {}, None
            for l in open(os.path.join(gerb, fn), encoding="utf-8"):
                m = re.match(r"T(\d+)C([\d.]+)", l)
                if m:
                    tools[m.group(1)] = float(m.group(2))
                elif re.match(r"T\d+\s*$", l):
                    now = tools.get(l.strip()[1:])
                elif l.startswith("X") and now:
                    out[(fn.split("-")[-1][:-4], now)] += 1
    return out


def pad_counts():
    """Solder joints per part, (SMD pads, through-hole pads): JLCPCB charges assembly
    by the joint, and through-hole joints as hand work, with a fee of their own."""
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    out = {}
    for fp in kids(doc, "footprint"):
        ref = next((val(p, 2) for p in kids(fp, "property") if val(p) == "Reference"), None)
        pads = kids(fp, "pad")
        smd = {val(p, 1) for p in pads if val(p, 2) == "smd"}
        # a plated hole numbered like an SMD pad is a via in that pad (the
        # RP2354A's exposed pad has nine), not a lead to solder
        out[ref] = (sum(1 for p in pads if val(p, 2) == "smd"),
                    sum(1 for p in pads if val(p, 2) == "thru_hole" and val(p, 1) not in smd))
    return out


def lands(report, pcb, table):
    """Has every footprint been compared with its part, by JLCPCB's drawing in the report or by the maker's outline in the table? What nothing has
    compared stops the release (a sent-in oscillator stood turned on two other boards, 2026-12-26). The answer goes under the report."""
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(ROOT), "tools", "check_lands.py"), pcb, table, "--report", report], capture_output=True, text=True)
    text = (r.stdout + r.stderr).strip()
    open(report, "a", encoding="utf-8").write("\nEVERY FOOTPRINT AGAINST ITS PART (tools/check_lands.py; the makers' outlines are in %s)\n\n%s\n" % (os.path.basename(table), text))
    if r.returncode:
        raise SystemExit("FAILED: footprints against their parts:\n  " + text.replace("\n", "\n  "))
    return text.split("\n")[0]


def mask(zpath):
    """The solder mask as plotted: the strip between two openings, and copper beside an opening (tools/mask_dams.py), after the same tool has found its planted faults
    in the same plots. KiCad's rules see only a part of this: 137 places beside the digitizer's balls passed them (2026-12-26). Returns the tool's line."""
    run = [subprocess.Popen([sys.executable, os.path.join(os.path.dirname(ROOT), "tools", "mask_dams.py"), zpath] + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
           for more in ([], ["--planted"])]
    (said, _), (proof, _) = [p.communicate() for p in run]
    last = (said.splitlines() or ["it said nothing"])[-1]
    if run[0].returncode or not last.startswith("mask_dams: ok"):
        raise SystemExit("FAILED: the solder mask: " + "\n  ".join([last] + [x for x in said.splitlines() if x.startswith("FAIL")][:3]))
    if run[1].returncode:
        raise SystemExit("FAILED: the mask check does not find its planted faults: " + (proof.splitlines() or ["it said nothing"])[-1])
    return last


def plotted(zpath, board):
    """The plotted copper, joined by the plotted drills, against the circuit: what a tester at the factory would say (tools/plotted.py), after the same tool has found its
    planted faults in the same plots. Everything before it reads KiCad's file; this reads what is sent. Returns the tool's lines as one."""
    run = [subprocess.Popen([sys.executable, os.path.join(os.path.dirname(ROOT), "tools", "plotted.py"), board, zpath] + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
           for more in ([], ["--planted"])]
    (said, _), (proof, _) = [p.communicate() for p in run]
    if run[0].returncode or "FAULTS" in said or said.count(" ok ") < 9:
        raise SystemExit("FAILED: the plotted files against the circuit:\n  " + "\n  ".join(said.splitlines()[:25] or ["it said nothing"]))
    if run[1].returncode:
        raise SystemExit("FAILED: the check of the plotted files does not find its planted faults:\n  " + "\n  ".join(proof.splitlines()[:9] or ["it said nothing"]))
    return "plotted: ok: nets, necks, gaps, holes, rings, edge, mask, paste and parts of the plotted files, against the circuit; " + (proof.splitlines() or [""])[0].split(": ")[-1]


def metal(board):
    """Nothing but ground, or copper under ink, below a connector's metal (tools/under_metal.py). Returns its line for this board."""
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(ROOT), "tools", "under_metal.py")], capture_output=True, text=True)
    if r.returncode or board + ":" not in r.stdout:
        raise SystemExit("FAILED: under the connectors' metal:\n  " + (r.stdout.strip() or "it said nothing").replace("\n", "\n  "))
    return "under metal: " + next(x for x in r.stdout.splitlines() if x.startswith(board + ":"))


def options(argv, with_number, alone):
    """A word this script does not know stops it: "--board 10" for "--boards 10" would otherwise order five and say nothing."""
    k = 0
    while k < len(argv):
        if argv[k] in with_number and k + 1 < len(argv) and argv[k + 1].isdigit():
            k += 2
        elif argv[k] in alone:
            k += 1
        else:
            raise SystemExit("not known here: %s. Known: %s" % (" ".join(argv[k:k + 2]), " ".join([w + " N" for w in with_number] + list(alone)) or "nothing"))


def judged():
    """The finished upload file, read back and laid on the board by the digitizer's judge (digitizer/mfg/placement_check.py), which shares nothing with what wrote it:
    every pad of JLCPCB's drawing on our copper of the same number, + over +, middle over middle. Then the same file with every part turned and moved, which it must
    see. Until 2026-12-26 this board's file had no such reader, and a diode's direction was left to the eye."""
    sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "digitizer", "mfg"))
    import footprint_check as FC
    import placement_check as PC
    up = {r["Designator"]: dict(X=float(r["Mid X"][:-2]), Y=float(r["Mid Y"][:-2]), R=float(r["Rotation"]), side=r["Layer"].lower())
          for r in csv.DictReader(open(os.path.join(OUT, NAME + "_cpl_jlcpcb_upload.csv"), encoding="utf-8"))}
    codes = {q: r["LCSC Part #"] for r in csv.DictReader(open(os.path.join(OUT, NAME + "_bom.csv"), encoding="utf-8")) for q in r["Designator"].split(",")}
    if set(up) != set(codes):
        raise SystemExit("FAILED: in one of the two upload files only: " + ", ".join(sorted(set(up) ^ set(codes))))
    left = {r for r in up if codes[r] in READ_BY_HAND}
    here = {r: w for r, w in up.items() if r not in left}
    fps = {q["ref"]: q for q in FC.read_board(PCB)[0]}
    aux = tuple(float(v) for v in re.search(r"\(aux_axis_origin ([-\d.]+) ([-\d.]+)\)", open(PCB, encoding="utf-8").read()).groups())
    bodies = PC.bodies(PCB)
    wrong = PC.judge(here, codes, fps, bodies, aux)
    if wrong:
        raise SystemExit("FAILED: the upload file, laid on the board:\n  " + "\n  ".join(wrong))
    native = {r["Designator"]: r for r in csv.DictReader(open(os.path.join(OUT, NAME + "_cpl_kicad_native.csv"), encoding="utf-8"))}
    zero = {r: (w["X"] - float(native[r]["Mid X"][:-2]), w["Y"] - float(native[r]["Mid Y"][:-2])) for r, w in here.items()}
    blind, seen = PC.blind(here, codes, fps, bodies, aux, {r: z for r, z in zero.items() if math.hypot(*z) > 1e-6})
    if blind:
        raise SystemExit("FAILED: the judge of the upload file is blind to: " + "; ".join(blind[:9]))
    return "upload file: %d parts laid on the board from JLCPCB's drawings, none wrong; %d planted turns and shifts seen; %d parts without a drawing: %s" % (len(here), seen, len(left), ", ".join(sorted(left)) or "none")


def footprint_check(refresh):
    """Does each ordered part fit its copper?  JLCPCB's own land patterns
    (from EasyEDA) against the board; a part wanting a hole the board lacks
    stops the release."""
    import footprint_check as FC
    try:
        nbad, text = FC.report(os.path.join(OUT, NAME + "_bom.csv"), refresh, False)
    except Exception as e:
        return "not run: %s" % e, {}
    open(os.path.join(OUT, "FOOTPRINT_CHECK.txt"), "w").write("\n".join(text) + "\n")
    lost = [l.split()[1] for l in text if l.startswith("  ?  ")] + [text[i - 1].split()[1] for i, l in enumerate(text) if l.startswith("       NOFP")]
    unread = sorted(set(lost) - set(READ_BY_HAND))
    if unread:
        raise SystemExit("FAILED: no land pattern to compare for " + ", ".join(unread) + ": compare the data sheet's, then list it in READ_BY_HAND")
    hard = [l.strip() for l in text if l.startswith("       HOLE")]       # a problem line, not the legend
    if hard:
        raise SystemExit("FAILED: a part wants a hole the board does not have:\n  " + "\n  ".join(hard))
    return ("no part wants a hole; %d note(s) to read; %d not at JLCPCB: %s"
            % (sum(1 for l in text if l.startswith(("       land", "       datum", "       PADS"))), len(set(lost)),
               "; ".join("%s, %s" % (c, READ_BY_HAND[c]) for c in sorted(set(lost))) or "none"), FC.FITS)


def drc_clean():
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(ROOT), "tools", "pcb_check.py")], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout.strip().splitlines() or ["?"])[-1]


def filled_zones():
    return open(PCB, encoding="utf-8").read().count("(filled_polygon")


# what JLCPCB charges, read off ECP5-2ADC-2DAC's cart of 2026-10-09: the same six-layer stack-up, 5 boards of 15.8 x 11.9 cm,
# ENIG, assembled (CostasLink-FMC's mfg/cost_estimate.py keeps the lines). (line, US$ for 5, grows with area and count)
ECP5_AREA = 15.8 * 11.9
PCB_LINES = (("engineering fee, six layers", 33.00, False), ("board", 13.20, True), ("confirm production file", 1.05, False),
             ("surface finish, ENIG", 19.00, True), ("stack-up fee, " + BI.STACKUP, 33.08, True), ("material", 3.81, True))
FEES = dict(setup=25.75, stencil=8.27, markup=1.0066, feeder=2.7006, smt_pad=0.0017, smt_board=1.4873, hand_labour=3.61,
            tht_joint=0.0157, fixture=16.54, xray=1.65, small=0.63, depanel=2.32)      # setup and stencil: half of its two sides'
DUTY, SHIPPING = 0.35, 35.0                             # collected by JLCPCB (DDP); UPS, est. 25 to 40


def short(smt, assembled, supply=parts_survey.supply):
    """The parts of which JLCPCB has fewer free than the order takes, but for those that are sent in. The digitizer's release has asked this since 2026-12-25; this one only listed the thin
    ones in its notes, until a bead of the digitizer went from 11,605 free to none in two days (2026-12-28)."""
    sent, out = {i.type.lcsc for i in CI.build().parts.values() if i.type.mpn in lib.CONSIGN}, []
    for c, n in collections.Counter(r["lcsc"] for r in smt if r["lcsc"] not in sent).items():
        p, ts, free, buy = supply(c, n, assembled)
        if free < buy:
            out.append("%s %s (%s): %d free of %d on the shelf, %d to buy, asked %s" % (c, p.get("componentModelEn"), ",".join(r["ref"] for r in smt if r["lcsc"] == c), free, p.get("stockCount") or 0, buy,
                                                                                    ts[:16].replace("T", " ")))
    return out


def money(smt, boards, assembled, refresh):
    """[(line, US$)] of an order, the total last; and per code its line for cost_estimate.csv."""
    k = RP.W * RP.H / 100 / ECP5_AREA * boards / 5.0
    rows = [(n, v * k if grows else v) for n, v, grows in PCB_LINES]
    cnt = collections.Counter(r["lcsc"] for r in smt)
    parts, ext, lines, thin, own = 0.0, 0, [], [], 0.0
    ours = {i.type.lcsc for i in CI.build().parts.values() if i.type.mpn in lib.CONSIGN}
    for c, n in sorted(cnt.items(), key=lambda t: -t[1]):
        p, ts = jlc_api.by_code(c, refresh=refresh)
        buy = max(n * assembled + int(p.get("lossNumber") or 0), int(p.get("leastPatchNumber") or 0))
        price, lt = jlc_api.unit_price(p, buy), jlc_api.library_type(p)
        free = min(int(p.get("stockCount") or 0), int(p.get("canPresaleNumber") if p.get("canPresaleNumber") is not None else 10 ** 9))
        ext += lt not in ("Basic", "Preferred")
        parts += price * buy
        own += price * buy * (c in ours)
        if free < 3 * buy and c not in ours:
            thin.append("%s %s: %d free, %d to buy" % (c, p.get("componentModelEn", ""), free, buy))
        lines.append([c, n, lt, free, buy, "%.4f" % price, "%.2f" % (price * buy), ts, p.get("componentModelEn", "")])
    pads = pad_counts()
    smd = sum(pads.get(r["ref"], (2, 0))[0] for r in smt)
    tht = sum(pads.get(r["ref"], (2, 0))[1] for r in smt)
    F = FEES
    rows += [("assembly: setup and stencil, one side", F["setup"] + F["stencil"]), ("parts for %d boards (the table's sum x %.4f)" % (assembled, F["markup"]), parts * F["markup"]),
             ("feeders, %d Extended codes at %.4f" % (ext, F["feeder"]), ext * F["feeder"]),
             ("placing %d pads a board" % smd, (smd * F["smt_pad"] + F["smt_board"]) * assembled),
             ("hand work, X-ray, fixture, rails", F["hand_labour"] + tht * F["tht_joint"] * assembled + F["fixture"] + F["xray"] * assembled
              + F["small"] + F["depanel"])]
    rows = [(n, round(v, 2)) for n, v in rows]          # the total is of the lines as printed
    goods = sum(v for _, v in rows)
    rows += [("US duty, 35 % (JLCPCB collects it)", round(goods * DUTY, 2)), ("shipping, est.", SHIPPING)]
    return rows + [("TOTAL", sum(v for _, v in rows))], lines, thin, ext, own


def notes(smt, by, fits, unchecked, moved, boards, assembled, refresh, drc, nf, fp_verdict, gfiles):
    rows, lines, thin, ext, own = money(smt, boards, assembled, refresh)
    with open(os.path.join(OUT, "cost_estimate.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["LCSC", "a board", "library", "free stock", "to buy for %d" % assembled, "unit US$", "US$", "asked", "part"])
        w.writerows(lines)
    holes = drilled(os.path.join(OUT, "gerbers"))
    vias = sum(holes.values())
    inpad = holes_in_pads()
    small = sum(n for (kind, d), n in holes.items() if kind == "PTH" and d <= max(inpad or [0]) + 1e-6)
    sizes = " and ".join("%.2f" % d for d in sorted({d for (kind, d) in holes if kind == "PTH" and d <= max(inpad or [0]) + 1e-6}))
    edge = past_the_edge(smt)
    if edge[0] < 0.2:
        raise SystemExit("FAILED: %s, which JLCPCB places, has a pad %.2f mm from the outline: say in the notes where the rails may stand" % (edge[1], edge[0]))
    by_hand = sorted(HAND, key=lambda s: (re.sub(r"\d+", "", s), int(re.sub(r"\D", "", s) or 0)))
    per_m2 = vias / (RP.W * RP.H * 1e-6)
    plated = [d for (kind, d) in holes if kind == "PTH"]
    b = dict(zip=NAME + "_gerbers.zip", bom=NAME + "_bom.csv", cpl=NAME + "_cpl_jlcpcb_upload.csv", w=RP.W, h=RP.H, boards=boards, assembled=assembled, stackup=BI.STACKUP,
             thickness=ST.THICKNESS, min_hole=min(plated), via_pad=ST.VIA_D, sizes=sizes, in_pads=sum(inpad.values()), rails=rails())
    N = ["%s rev %s: FABRICATION NOTES (written %s; design date %s)" % (NAME, BI.REV, datetime.date.today().isoformat(), BI.DATE), "",
         "BEFORE THE FORM: these parts were bought ahead. Wait until all of them lie in the account's Parts Manager, under My parts lib;",
         "  on the parts page take them from there, not from the shelf, and no more than the boards need:",
         ] + ["    %-16s %s" % (m, w) for m, w in sorted(lib.CONSIGN.items())] + ["", "THE ORDER FORM, line by line", ""] + order_form.lines(b)
    N += ["3. The parts page must say %d codes (%d of them Extended) for %d placements, all confirmed, no shortage." % (len(by), ext, len(smt)),
          "   Not in those files and soldered by hand afterwards (hand_solder.csv): %s." % ", ".join(by_hand),
          "4. The placement preview: hold every part in PLACEMENT_CHECKS.txt against it. Stop if a part stands off its pads or is turned.",
          "5. The production file, when it comes: all %d plated holes of %s mm are filled and capped, the %d in pads among them." % (small, sizes, sum(inpad.values())),
          "   The rails stand on the two %g mm edges, joined by tabs with a routed gap, no V-cut, and no tab stands at the lands of J1 and J2." % RP.W,
          "   If it shows a V-cut or a rail on a %g mm edge, do not confirm: send them PANEL_REQUEST.txt, which is in the zip." % RP.H,
          "6. The cart: %d drilled holes, %.0f thousand a square metre. Over 150 thousand JLCPCB adds a charge: read it there." % (vias, per_m2 / 1000), "",
          "IF JLCPCB ASKS",
          "  Pads that meet the board's edge are meant to: the four end-launch jacks'.",
          "  Nothing they place stands on the outline: the nearest pad is %s's, %.1f mm inside." % (edge[1], edge[0]),
          "  Their tolerance of 10 %% on %.2f mm reaches %.2f mm before the mask: the remark asks for 1.70 at most, because the jacks' slot is 1.73." % (ST.THICKNESS, 1.1 * ST.THICKNESS),
          "  Holes by tool, mm: " + ", ".join("%s %g x %d" % (k[0], k[1], n) for k, n in sorted(holes.items())) + ".", "",
          "BY HAND, AFTERWARDS",
          "  The four end-launch jacks and the header go on first; the three shield frames after the receivers and the synthesizer have",
          "  been tested without their covers. The frames' lands join the ground pour without spokes: hot air or a preheated board.", ""]
    N += ["COST, US$, estimated for %d boards of which %d assembled" % (boards, assembled)]
    N += ["  %-46s %9.2f" % r for r in rows]
    N += ["  a working board: %.0f" % (rows[-1][1] / assembled), "  Fees: a real cart for the same stack-up, 2026-10-09, scaled to this board's area. Not in it: the drilling charge.",
          "  In it: %.0f, before duty, for the parts bought ahead, at today's catalogue prices. They are paid: the cart should not ask for them again." % own,
          "  The table is cost_estimate.csv; its sum is multiplied by what that cart added to its own parts.", ""]
    N += ["THIN STOCK (less than three times what this order buys):"] + (["  " + t for t in thin] or ["  none"]) + [""]
    N += ["WATCH (Jason, 2026-12-24: the amplifier stays as it is unless a better one is in stock right before the build):"] + watch(refresh) + [""]
    N += ["Checks passed: DRC clean (%s); %d filled zone polygons; every part has a code whose description matches its value and" % (drc, nf),
          "package. Land patterns: %s (FOOTPRINT_CHECK.txt)." % fp_verdict, "Files: " + ", ".join(gfiles)]
    open(os.path.join(OUT, "FABRICATION_NOTES.txt"), "w").write("\n".join(N) + "\n")
    with zipfile.ZipFile(os.path.join(OUT, NAME + "_gerbers.zip")) as z:           # what is uploaded, not what was meant to be in it
        bad, open_ = check_order_notes.check("\n".join(N) + "\n", z.namelist())
    if bad or open_:                                                    # a field left open is a fault here: this board's form shows them all
        raise SystemExit("FAILED: FABRICATION_NOTES.txt does not follow JLCPCB's order form of %s:\n  " % check_order_notes.FORM_DATE + "\n  ".join(bad + open_))
    return N


# Amplifiers the review of 2026-12-24 named as nearer to what a steady 0.1 to 0.25 W needs than the linear 1 W part on the board. None was in
# stock then and NONE OF THEIR DATA SHEETS HAS BEEN READ: stock here is a reason to read one, not to fit it. Wanted: a saturated output of
# 24 to 27 dBm at 5.65 to 5.925 GHz, and under 1 W from the supply at 250 mW out (the part fitted takes 3.3 W). A change of amplifier is a
# change of the transmitter's corner of the board: docs/PARTS.md, "For a second version".
WATCH = ("HMC406MS8G", "HMC407MS8G", "SE5003L1", "SKY85402")


def watch(refresh=False):
    out = []
    for kw in WATCH:
        try:
            rows = jlc_api.search(kw, page_size=20, refresh=refresh)[0]
        except Exception as e:                          # the network: say so and go on, this is not a gate
            out.append("  %s: not asked (%s)" % (kw, str(e)[:60]))
            continue
        hit = [(r.get("componentCode"), r.get("componentModelEn"), r.get("stockCount") or 0) for r in rows
               if kw.lower() in (r.get("componentModelEn") or "").lower()]
        n = sum(h[2] for h in hit)
        out.append("  %-12s %s" % (kw, "IN STOCK: " + ", ".join("%s %s %d" % h for h in hit if h[2]) + ". Read its data sheet before the order."
                                   if n else "none in stock" + ("" if hit else " (not listed)")))
    return out


def main(argv):
    boards = int(argv[argv.index("--boards") + 1]) if "--boards" in argv else 5
    assembled = int(argv[argv.index("--assembled") + 1]) if "--assembled" in argv else 2
    refresh = "--refresh" in argv
    options(argv, ("--boards", "--assembled"), ("--refresh",))
    global OUT                                                            # made aside, and put in the old one's place when all has passed: a release that fails leaves the good one
    final, OUT = OUT, os.path.join(ROOT, "build", "release")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    old = release_age.printed(PCB)
    if old:
        raise SystemExit("FAILED: " + "; ".join(old))
    nf = filled_zones()
    if not nf:
        raise SystemExit("FAILED: the board file has no filled zones (run gen/board.py)")
    ok, drc = drc_clean()
    if not ok:
        raise SystemExit("FAILED: DRC is not clean: %s (tools/pcb_check.py)" % drc)
    rows = components()
    nocode = [r["ref"] for r in rows if r["cls"] == "nocode"]
    if nocode:
        raise SystemExit("FAILED: parts without an LCSC code: %s" % ", ".join(nocode))
    smt, by = write_bom(rows)
    parts_survey.fresh({r["lcsc"] for r in smt})
    bad, unasked = code_value_check(smt, refresh)
    bad += ratings(smt)
    if bad or unasked:
        raise SystemExit("FAILED: LCSC codes that do not match the schematic, or were not answered for:\n  " + "\n  ".join(bad + unasked))
    gone = short(smt, assembled)
    if gone:
        raise SystemExit("FAILED: not enough to be had: buy and send it, or change it:\n  " + "\n  ".join(gone))
    def one_less(c, n, b):                                                # and would it be seen?
        p, ts, _, buy = parts_survey.supply(c, n, b)
        return p, ts, buy - 1, buy
    if not short(smt, assembled, one_less):
        raise SystemExit("FAILED: the check of the shelf does not find a part that is one short")
    fp_verdict, fits = footprint_check(refresh)          # before the CPL: it says where JLCPCB's origins are
    print(lands(os.path.join(OUT, "FOOTPRINT_CHECK.txt"), PCB, os.path.join(ROOT, "gen", "lands.json")))
    wrong = laid_down(smt, fits)
    if wrong:
        raise SystemExit("FAILED: rotations that JLCPCB's own drawings contradict:\n  " + "\n  ".join(wrong))
    unchecked, moved = write_cpl(smt, fits)
    zpath, gfiles = export_gerbers()
    print(mask(zpath))
    print(plotted(zpath, "head"))
    print(metal("head"))
    print(judged())
    job_file(os.path.join(OUT, "gerbers"))
    placement_checks(rows, unchecked, fits, moved)
    print("\n".join(notes(smt, by, fits, unchecked, moved, boards, assembled, refresh, drc, nf, fp_verdict, gfiles)))
    with open(os.path.join(OUT, "made_from.txt"), "w") as f:              # head/build.py compares it with the board and with these scripts
        f.write(release_age.stamp("head", release_age.sha(PCB)))
    if os.path.isdir(final):
        shutil.rmtree(final)
    shutil.move(OUT, final)
    print("release in", os.path.relpath(final, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
