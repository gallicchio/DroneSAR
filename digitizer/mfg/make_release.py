#!/usr/bin/env python3
"""The digitizer's manufacturing release, for JLCPCB: everything to upload, in one folder. It orders nothing.

    python3 digitizer/mfg/make_release.py [--boards N] [--assembled N] [--refresh]      (default 5 and 2, JLCPCB's least; --refresh asks every stock again)
    python3 digitizer/mfg/make_release.py --stale                                       is the release in the folder made from the board, and by the scripts, as they are now?
    python3 digitizer/mfg/make_release.py --shelf                                       the parts of which JLCPCB has few, asked now (tools/consign.py calls it)

Writes digitizer/mfg/release/ (ignored by git: made again on the day of the order):

    DroneSAR-D_gerbers.zip              Gerbers and drill files, IMPEDANCE_TABLE.txt and PANEL_REQUEST.txt
    DroneSAR-D_bom.csv                  one line per JLCPCB code
    DroneSAR-D_cpl_jlcpcb_upload.csv    the placements to upload: turned and moved to JLCPCB's own drawings of the parts
    DroneSAR-D_cpl_kicad_native.csv     the same as KiCad has them, for reference: not uploaded
    PLACEMENT_CHECKS.txt                what to look at in JLCPCB's placement preview, the back side last
    PREVIEW_top.png, _bottom.png        what that preview should show, drawn from the upload file and JLCPCB's own drawings
    FOOTPRINT_CHECK.txt                 JLCPCB's drawing of every part laid on the board's pads: turn, move, worst pad; then the holes each part wants
    DroneSAR-D_assembly_*.pdf           every designator
    cost_estimate.csv                   stock and price per code, with the time asked
    FABRICATION_NOTES.txt               JLCPCB's order form line by line, what to do before and after it, the cost both ways
    made_from.txt                       the board file's sha256, and one over the scripts (tools/release_age.py)

JLCPCB's Top is F.Cu, the board's LOWER face in the stack: nearly every part. Its Bottom is B.Cu: 27 capacitors and the head's socket.

The code is the head's (head/mfg/make_release.py, imported and pointed at this board) wherever it fits; the placements are placement_check.py's, the form
order_form_d.py's. The files are built in digitizer/build/mfg/ and replace the last release only when every check has passed; all faults are listed at once.
It stops on what the head's stops on (no code, a code whose description disagrees with the value or the package, a rating below the circuit's, no filled
zones, the rule check, a hole the board lacks, a wrong stack-up in the job file, notes that do not follow the form, no impedance table), and also when
  - the board file is not the committed one, changed during the run, or is not the board of the circuit (parts, footprints, codes, nets of the pads);
  - JLCPCB's record of a code names another maker's number than the circuit;
  - JLCPCB's drawing of a part does not lie on the board's pads as the finished upload file places it, or a + lies on a -; or the check of that is blind to
    a part turned, moved off, or not moved to their zero;
  - vias stand in solder pads and the notes do not order every via filled and capped (IPC-4761 type VII), in the form's field and in the remark;
  - fewer parts are free to order than the order needs.
prove_release.py plants faults and sees each one stop it.
"""
import collections
from concurrent import futures
import csv
import datetime
import hashlib
import importlib.util
import math
import os
import re
import shutil
import subprocess
import sys
import types
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
HEAD_MFG = os.path.join(REPO, "head", "mfg")
# This board's modules first, by name: the head's code puts its own folders in front of the path when it is imported, and `import circuit` after that is the head's.
sys.path[:0] = [os.path.join(ROOT, "gen"), os.path.join(REPO, "tools")]
import board_info as BI                                                 # noqa: E402
import circuit as CI                                                    # noqa: E402
import dstack as DS                                                     # noqa: E402
from fp_geometry_d import foot                                          # noqa: E402

BI.STACKUP = DS.NAME
W, H_MM, PAGE = 100.0, 66.0, (150.0, 92.0)                              # gen/dplace.py: the outline, and where its upper left corner is on KiCad's page
sys.modules["stack"] = types.SimpleNamespace(STACKUP=DS.LAYERS, THICKNESS=round(sum(t for *_, t in DS.LAYERS), 4), LINE_W=DS.LINE, LINE_GAP=0.2, VIA_D=DS.VIA_FINE[0])
sys.modules["rfplan"] = types.SimpleNamespace(W=W, H=H_MM, RF=())
sys.path.insert(0, HEAD_MFG)
_spec = importlib.util.spec_from_file_location("head_release", os.path.join(HEAD_MFG, "make_release.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
import footprint_check as FC                                            # noqa: E402
import jlc_api                                                          # noqa: E402
import release_age                                                      # noqa: E402
import parts_survey                                                     # noqa: E402
import kienv                                                            # noqa: E402
import check_order_notes                                                # noqa: E402
from sexp import parse, kids, kid, val                                  # noqa: E402
sys.path.insert(0, HERE)
import order_form_d as OF                                               # noqa: E402
import placement_check as PC                                            # noqa: E402

for _m in (H.CI, H.BI, CI, BI):
    assert os.path.dirname(os.path.abspath(_m.__file__)) == os.path.realpath(os.path.join(ROOT, "gen")) or os.path.samefile(os.path.dirname(_m.__file__), os.path.join(ROOT, "gen")), _m.__file__
NAME = BI.NAME
SIDE = os.path.join(ROOT, "build", "mfg")
FC.UA = jlc_api.UA                                                      # a plain client name; the head's copy of the file calls itself a browser
H.ROOT = ROOT                                                           # its scratch files go to digitizer/build
H.HAND, H.DNP = {}, {r for r, p in CI.build().parts.items() if p.dnp}
H.VOLTS = dict({n: 26.0 for n in ("VIN", "VIN_F", "VIN_P", "VBAT", "VBAT_H", "U1_SW")}, V6=6.5, V6_S=6.5, V6H=6.5)          # the most a rail has; every other net 5.25 V or less

# Every part with leads through the board, by footprint: who solders it, and why. One that is not here stops the release until somebody has decided.
THROUGH = {"XT60PW": "JLCPCB. The battery's plug: two 2.9 mm pins on wide copper want a hot iron for a long time, and a cold joint here is the one that burns",
           "PinSocket_2x20": "JLCPCB, because the bottom is assembled for the capacitors anyway. Its joints are among small parts: with a fine tip, whoever does it",
           "RJ45": "JLCPCB. Keyed by its two posts, so it cannot stand wrong",
           "USB_C": "JLCPCB, with the surface parts: its four stakes are soldered by the paste in their slots",
           "PinHeader": "JLCPCB. A header of its own length, cents; either way round"}
FEW = 1000                                              # fewer free than this: tools/consign.py shows it
NEAR = 3.0                                                              # mm from the edge within which a surface-mounted part forbids a tab beside it
TAB = 5.0                                                               # mm: a stretch shorter than this takes none


# ---- the board, read ------------------------------------------------------------------------------------------------------------------------------------
def read(pcb):
    """What the release needs of a board file, from the file."""
    text = open(pcb, encoding="utf-8").read()
    doc = parse(text)[0]
    bodies = PC.bodies(pcb)
    fps, _ = FC.read_board(pcb)
    f = lambda n, i: float(val(n, i))                                   # noqa: E731
    aux = kid(kid(doc, "setup"), "aux_axis_origin")
    nets = {}
    for fp in kids(doc, "footprint"):
        ref = next(val(p, 2) for p in kids(fp, "property") if val(p, 1) == "Reference")
        for p in kids(fp, "pad"):
            if val(p, 1):
                nets.setdefault((ref, val(p, 1)), set()).add(val(kid(p, "net"), len(kid(p, "net")) - 1) if kid(p, "net") else "")
    tracks = [(val(kid(s, "net"), 1), f(kid(s, "width"), 1), val(kid(s, "layer")), (f(kid(s, "start"), 1), f(kid(s, "start"), 2)), (f(kid(s, "end"), 1), f(kid(s, "end"), 2))) for s in kids(doc, "segment")]
    vias = [(f(kid(v, "at"), 1), f(kid(v, "at"), 2), f(kid(v, "size"), 1), f(kid(v, "drill"), 1)) for v in kids(doc, "via")]
    said = {k: val(kid(kid(doc, "setup"), k), 1) for k in ("filling", "capping") if kid(kid(doc, "setup"), k)}
    fills = [[(f(p, 1), f(p, 2)) for p in kids(kid(q, "pts"), "xy")] for z in kids(doc, "zone") for q in kids(z, "filled_polygon")]
    return dict(pcb=pcb, sha=hashlib.sha256(open(pcb, "rb").read()).hexdigest(), fps={q["ref"]: q for q in fps}, bodies=bodies, aux=(f(aux, 1), f(aux, 2)), nets=nets, tracks=tracks, vias=vias, fills=fills, said=said)


def committed(B):
    """The board must be the one git holds: a file that someone is still working on, or an old one, is not ordered."""
    r = subprocess.run(["git", "-C", REPO, "show", "HEAD:digitizer/hardware/%s.kicad_pcb" % NAME], capture_output=True)
    if r.returncode or hashlib.sha256(r.stdout).hexdigest() != B["sha"]:
        return ["the board file is not the committed one (%s...): an old copy, or not finished" % B["sha"][:12]]
    return []


def same_circuit(B, codes):
    """The board and the netlist against the circuit itself: parts, footprints, codes, and the net of every pad."""
    C, bad = CI.build(), []
    here = {r for r in B["fps"] if not re.fullmatch(r"H\d+", r)}
    bad += ["%s is %s" % (r, "on the board and not in the circuit" if r in here else "in the circuit and not on the board") for r in sorted(here ^ set(C.parts))]
    for r in sorted(here & set(C.parts)):
        p = C.parts[r]
        if foot(p).split(":")[-1] != B["fps"][r]["short"]:
            bad.append("%s stands on %s, the circuit has %s" % (r, B["fps"][r]["short"], foot(p)))
        want = p.type.lcsc
        if codes.get(r, "") != (want or ""):
            bad.append("%s has the code %s, the circuit %s" % (r, codes.get(r), want))
        for n in sorted({n for q, n in B["nets"] if q == r}):
            on, want = B["nets"][(r, n)], p.net.get(n)
            if on != {want or ""} and not (want is None and all(x.startswith("unconnected-") for x in on)):
                bad.append("%s pad %s is on %s, the circuit has %s" % (r, n, "/".join(sorted(on)), want))
    return bad


def rules(B):
    """KiCad's rules, on the board itself with the sheets' parity, or on a copy."""
    itself = os.path.samefile(B["pcb"], BI.PCB)
    r = subprocess.run([sys.executable, os.path.join(REPO, "tools", "pcb_check_d.py")] + ([] if itself else ["--file", B["pcb"]]), capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["?"])[-1]
    return ([] if r.returncode == 0 else ["KiCad's rules (tools/pcb_check_d.py): " + "; ".join(x.strip() for x in r.stdout.splitlines() if "FAULT" in x or "error" in x)[:600] + r.stderr[-200:]]), last


def lines_measured(B):
    """The controlled lines of the finished board for the impedance table, and the pairs' nets. It stops if a pair is not of its width or a line runs elsewhere."""
    pairs = {n % q if "%s" in n else n + q for n in DS.PAIRS for q in "PN"}
    usb = {n for n, *_ in B["tracks"] if re.match(r"USB_[DJ][PM]$", n)}
    mm, other = collections.Counter(), collections.Counter()
    for net, w, layer, a, b in B["tracks"]:
        kind = "pair" if net in pairs else "usb" if net in usb else "line" if net not in DS.RAILS and net != "GND" else None
        if not kind:
            continue
        want = {"pair": DS.PAIR[0], "usb": DS.PAIR_USB[0], "line": DS.LINE}[kind]
        if abs(w - want) < 0.002:
            mm[(kind, layer)] += math.dist(a, b)
        elif kind != "line":
            other[net] += math.dist(a, b)
    bad = ["%s has %.1f mm of another width than its pair's" % x for x in other.items() if x[1] > 1.0]
    bad += ["a controlled pair runs on %s" % l for k, l in mm if k != "line" and l not in ("F.Cu", "B.Cu")]
    ref = {"F.Cu": ("F.Cu (L1)", "In1.Cu (L2)"), "B.Cu": ("B.Cu (L6)", "In4.Cu (L5)")}
    rows = [(what, ohm, *ref[l], w, gap, mm[(k, l)], "") for k, what, ohm, w, gap in (("line", "single", 50, DS.LINE, 0), ("pair", "differential", 100, *DS.PAIR), ("usb", "differential, USB", 90, *DS.PAIR_USB))
            for l in ("F.Cu", "B.Cu") if mm[(k, l)] > 0.5]
    lack = [n for n in pairs if not any(t[0] == n for t in B["tracks"])]
    bad += ["no track of the pair's net %s: gen/dstack.py names one that the board has not" % n for n in lack]
    return rows, [(100, " ".join(sorted(pairs))), (90, " ".join(sorted(usb)))], bad


def edges(B, placed):
    """{"copper": least from the outline to copper, "overhang": what stands past an edge, "tabs": the free stretches of the two long edges}."""
    x0, y0 = PAGE
    near = lambda x, y: min(x - x0, y - y0, x0 + W - x, y0 + H_MM - y)  # noqa: E731
    copper = min([near(*p) for q in B["fills"] for p in q] + [near(*p) - t[1] / 2 for t in B["tracks"] for p in t[3:5]])
    over, taken, close = [], {"top": [], "bottom": []}, []
    for ref in placed:
        q = B["bodies"][ref].get("fab") or B["bodies"][ref]["crt"]
        a, b, c, d = q[0] - x0, q[1] - y0, q[2] - x0, q[3] - y0
        for edge, past in (("left", -a), ("right", c - W), ("top", -b), ("bottom", d - H_MM)):
            if past > 0.2:
                over.append((ref, past, edge, b, d) if edge in ("left", "right") else (ref, past, edge, a, c))
        surface = any(p["type"] == "smd" for p in B["fps"][ref]["pads"])
        for edge, gap in (("top", b), ("bottom", H_MM - d)):
            if gap < NEAR and surface:
                taken[edge].append((a - 2.0, c + 2.0))
                close += [gap] * (gap > 0.05)                           # one that is flush with the edge is a connector's mouth
    bad = ["%s stands %.1f mm past the %s edge, where a rail is to be" % o[:3] for o in over if o[2] in ("top", "bottom")]
    tabs = []
    for edge in ("top", "bottom"):
        at, free = 2.0, []                                              # the corners are round, 2 mm
        for a, c in sorted(taken[edge]) + [(W - 2.0, W)]:
            if a - at >= TAB:
                free.append((edge, at, a))
            at = max(at, c)
        if not free or max(z for _, _, z in free) - min(a for _, a, _ in free) < 40.0:
            bad.append("the %s edge has no two places 40 mm apart for a rail's tabs: %s" % (edge, free))
        tabs += free
    return dict(copper=copper, part_gap=min(close), overhang=[(r, p, e, a, b) for r, p, e, a, b in sorted(over)], tabs=tabs), bad


def vias_in_pads(B):
    """How many via holes stand in a pad that is soldered, and the pads."""
    at = collections.defaultdict(list)
    for x, y, _, d in B["vias"]:
        at[(int(x // 5), int(y // 5))].append((x, y, d))
    hit = set()
    for ref, fp in B["fps"].items():
        if re.match(r"(TP|H)\d+$", ref):
            continue
        for p in fp["pads"]:
            if p["type"] != "smd" or not any(l.endswith(".Paste") for l in p["layers"]):
                continue
            x, y = FC.to_board(p["x"], p["y"], fp["at"], fp["layer"])
            a = math.radians(p["rot"])
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for vx, vy, d in at[(int(x // 5) + i, int(y // 5) + j)]:
                        u, v = (vx - x) * math.cos(a) - (vy - y) * math.sin(a), (vx - x) * math.sin(a) + (vy - y) * math.cos(a)
                        if abs(u) < p["w"] / 2 + d / 2 - 0.02 and abs(v) < p["h"] / 2 + d / 2 - 0.02:
                            hit.add((vx, vy, d, ref))
    return hit


# ---- the parts -----------------------------------------------------------------------------------------------------------------------------------------
def values(smt, refresh):
    """What JLCPCB's record says of each code against the circuit: the maker's number, value, package, ratings."""
    C, bad = CI.build(), []
    norm = lambda s: re.sub(r"[\s\-_/().]+", "", s or "").upper()       # noqa: E731
    H.PKG = {r["fp"]: m.group(1) for r in smt for m in [re.search(r"_(0402|0603|0805|1206|1210)_", r["fp"].replace("_BGA", "_0402_"))] if m}
    wrong, unasked = H.code_value_check(smt, refresh)
    bad += wrong + unasked
    done = set()
    for r in smt:
        want = C.parts[r["ref"]].type.mpn
        if (r["lcsc"], want, r["value"]) in done:                       # not the code alone: a wrong part can carry a code that is right elsewhere on the board
            continue
        done.add((r["lcsc"], want, r["value"]))
        p = jlc_api.by_code(r["lcsc"])[0] or {}
        if norm(want) != norm(p.get("componentModelEn")):
            bad.append("%s (%s): the circuit says %s, JLCPCB's record %s" % (r["ref"], r["lcsc"], want, p.get("componentModelEn")))
        d = p.get("describe") or ""
        if r["fp"].startswith("CP_") and not (re.search(r"\b100uF", d) and re.search(r"\b50V", d)):
            bad.append("%s (%s): 100 uF and 50 V are asked; JLCPCB says %s" % (r["ref"], r["lcsc"], d[:90]))
        if r["fp"].startswith("L_") and r["ref"].startswith("L"):
            m = re.match(r"(\d+)u(\d*)", r["value"])
            if not m or not re.search(r"(?<![\d.])%s(\.0+)?[uµ]H" % re.escape(("%s.%s" % m.groups()).rstrip(".")), d):
                bad.append("%s %s (%s): JLCPCB says %s" % (r["ref"], r["value"], r["lcsc"], d[:90]))

    def ask(c):                                                         # JLCPCB writes NP0 for what the check calls C0G
        p = dict(jlc_api.by_code(c)[0] or {})
        p["describe"] = (p.get("describe") or "").replace("NP0", "C0G")
        return p
    # "10m" is ten milliohm here, and mega in the head's reading, which takes no account of capitals
    milli = [dict(r, value="0R%s" % r["value"][:-1].zfill(3)) if re.fullmatch(r"\d+m", r["value"]) and r["fp"].startswith("R_") else r for r in smt]
    return bad + H.ratings(milli, C, ask)


ask, supply = parts_survey.fresh, parts_survey.supply    # the same question for both boards since 2026-12-28


def ahead():
    """{code: (maker's number, how far it is)} of the parts on this board that come from Jason's own library at JLCPCB (dlib.AHEAD)."""
    return {p.type.lcsc: (p.type.mpn, CI.D.AHEAD[p.type.mpn]) for p in CI.build().parts.values() if p.type.mpn in CI.D.AHEAD and not p.dnp}


def stock(smt, assembled):
    """[faults], [the parts of which there are few]."""
    bad, few, ours = [], [], ahead()
    for c, n in collections.Counter(r["lcsc"] for r in smt).items():
        if c in ours:                                                   # from Jason's own library at JLCPCB: the notes say to wait for it
            continue
        p, ts, free, buy = supply(c, n, assembled)
        what = "%s %s (%s): %d free of %d on the shelf, %d to buy, asked %s" % (c, p.get("componentModelEn"), ",".join(r["ref"] for r in smt if r["lcsc"] == c), free, p.get("stockCount") or 0, buy,
                                                                                ts[:16].replace("T", " "))
        if free < buy:
            bad.append("not enough to be had: " + what)
        elif free < max(100, 10 * buy):
            few.append(what)
    return bad, few


# ---- cost ----------------------------------------------------------------------------------------------------------------------------------------------
def money(B, smt, sides, boards, assembled):
    """[(line, US$)], the lines of cost_estimate.csv, how many codes are Extended. sides 1: the bottom's parts are left out, for a hand to solder."""
    F, k, on = H.FEES, W * H_MM / 100 / H.ECP5_AREA * boards / 5.0, [r for r in smt if sides == 2 or r["side"] == "top"]
    rows = [(n, v * k if grows else v) for n, v, grows in H.PCB_LINES] + [("impedance control +-10 % (an 8-layer quote, 2026-12-01)", 33.08)]
    parts, ext, lines = 0.0, 0, []
    for c, n in sorted(collections.Counter(r["lcsc"] for r in on).items(), key=lambda t: -t[1]):
        p, ts = jlc_api.by_code(c)
        buy = max(n * assembled + int(p.get("lossNumber") or 0), int(p.get("leastPatchNumber") or 0))
        price, lib = jlc_api.unit_price(p, buy), jlc_api.library_type(p)
        ext += lib == "Extended"
        parts += price * buy
        lines.append([c, n, lib, min(p.get("stockCount") or 0, p.get("canPresaleNumber") if p.get("canPresaleNumber") is not None else 10 ** 9), buy, "%.4f" % price, "%.2f" % (price * buy), ts, p.get("componentModelEn")])
    pads = lambda kind: sum(p["type"] == kind and bool(p["number"]) for r in on for p in B["fps"][r["ref"]]["pads"])          # noqa: E731
    smd, tht = pads("smd"), pads("thru_hole")
    rows += [("assembly: setup and stencil, %d side%s" % (sides, "s" * (sides - 1)), sides * (F["setup"] + F["stencil"])), ("parts for %d boards, %d codes" % (assembled, len(lines)), parts * F["markup"]),
             ("feeders, %d Extended codes" % ext, ext * F["feeder"]), ("placing %d surface pads a board" % smd, (smd * F["smt_pad"] + F["smt_board"]) * assembled),
             ("through-hole: %d joints a board, labour, fixture" % tht, F["hand_labour"] + tht * F["tht_joint"] * assembled + F["fixture"]),
             ("X-ray, packaging, taking the rails off", F["xray"] * assembled + F["small"] + F["depanel"])]
    rows = [(n, round(v, 2)) for n, v in rows]
    goods = sum(v for _, v in rows)
    rows += [("US duty, 35 % (JLCPCB collects it)", round(goods * H.DUTY, 2)), ("shipping, est.", H.SHIPPING)]
    return rows + [("TOTAL", round(sum(v for _, v in rows), 2))], lines, ext


# ---- the files -----------------------------------------------------------------------------------------------------------------------------------------
def write_cpl(out, smt, B, decided):
    """Both placement files, and {ref: how far it was moved to JLCPCB's zero}."""
    moved = {}
    for name, theirs in ((NAME + "_cpl_jlcpcb_upload.csv", True), (NAME + "_cpl_kicad_native.csv", False)):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for r in smt:
                x, y, rot = r["x"], r["y"], r["rot"]
                if theirs:
                    fp = B["fps"][r["ref"]]
                    x, y, rot = PC.place(r, fp, decided[(r["lcsc"], fp["short"], r["side"] == "bottom")])
                    if math.hypot(x - r["x"], y - r["y"]) > 1e-6:
                        moved[r["ref"]] = (x - r["x"], y - r["y"])
                w.writerow([r["ref"], "%.3fmm" % x, "%.3fmm" % y, r["side"].capitalize(), "%g" % round(rot, 3)])
    return moved


def read_upload(out):
    """The two files that JLCPCB reads, read back: {ref: placement}, {ref: code}."""
    up = {}
    for r in csv.DictReader(open(os.path.join(out, NAME + "_cpl_jlcpcb_upload.csv"), encoding="utf-8")):
        if r["Designator"] in up:
            raise SystemExit("FAILED: %s stands twice in the placement file" % r["Designator"])
        up[r["Designator"]] = dict(X=float(r["Mid X"][:-2]), Y=float(r["Mid Y"][:-2]), R=float(r["Rotation"]), side=r["Layer"].lower())
    codes = {}
    for r in csv.DictReader(open(os.path.join(out, NAME + "_bom.csv"), encoding="utf-8")):
        for q in r["Designator"].split(","):
            codes[q] = r["LCSC Part #"]
    return up, codes


def gaps(B, ref):
    """How far a part's body is inside each edge, mm; less than nothing: past it."""
    q = B["bodies"][ref].get("fab") or B["bodies"][ref]["crt"]
    return dict(left=q[0] - PAGE[0], right=PAGE[0] + W - q[2], top=q[1] - PAGE[1], bottom=PAGE[1] + H_MM - q[3])


def opening(B, ref):
    """Where a connector stands and opens, in words, from the board."""
    fp, g = B["fps"][ref], gaps(B, ref)
    edge = min(g, key=g.get)
    if fp["short"].startswith("PinHeader"):
        return "%d pins in a row along the %s edge" % (len(PC.spots(fp)), edge.upper())
    t = "the opening %s the %s edge" % (("%.1f mm past" % -g[edge]) if g[edge] < -0.2 else ("%.1f mm inside" % g[edge]) if g[edge] > 0.2 else "flush with", edge.upper())
    if fp["short"].startswith("XT60"):                                  # the battery: which of its two pins is not ground
        at = {next(iter(B["nets"][(ref, p["number"])])) == "GND": FC.to_board(p["x"], p["y"], fp["at"], fp["layer"]) for p in PC.copper(fp) if p["number"]}
        d = (at[False][0] - at[True][0], at[False][1] - at[True][1])
        t += "; the + pin is the %s one" % ((("RIGHT" if d[0] > 0 else "LEFT") if abs(d[0]) > abs(d[1]) else ("LOWER" if d[1] > 0 else "UPPER")))
    return t


def leads(B, smt):
    """[(ref, who solders it and why)] of every part with leads through the board."""
    out = []
    for r in smt:
        fp = B["fps"][r["ref"]]
        if any(p["type"] == "thru_hole" and p["number"] for p in fp["pads"]):
            who = [v for k, v in THROUGH.items() if fp["short"].startswith(k)]
            if not who:
                raise SystemExit("FAILED: %s (%s) has leads through the board and make_release.THROUGH does not say who solders them" % (r["ref"], fp["short"]))
            out.append((r["ref"], who[0]))
    return out


def joints_near(B, ref):
    """(mm, part): the surface pad that comes nearest to a joint of a part soldered from the other face."""
    fp = B["fps"][ref]
    face = "F.Cu" if fp["layer"] == "B.Cu" else "B.Cu"
    best = (99.0, "")
    for p in PC.copper(fp):
        x, y = FC.to_board(p["x"], p["y"], fp["at"], fp["layer"])
        hx, hy = PC.box(dict(p, rot=p["rot"] + fp["at"][2]))
        for q in B["fps"].values():
            if q["layer"] != face or re.match(r"(TP|H)\d+$", q["ref"]):
                continue
            for k in PC.copper(q):
                a, b = FC.to_board(k["x"], k["y"], q["at"], q["layer"])
                u, v = PC.box(dict(k, rot=k["rot"] + q["at"][2]))
                best = min(best, (math.hypot(max(abs(a - x) - u - hx, 0), max(abs(b - y) - v - hy, 0)), q["ref"]))
    return best


def placement_checks(out, smt, B, decided, moved, users):
    where = lambda r: "(%.1f, %.1f)" % (r["x"], H_MM - r["y"])          # noqa: E731
    by = {r["ref"]: r for r in smt}
    L = ["%s rev %s: PLACEMENT CHECKS for JLCPCB's preview" % (NAME, BI.REV), "",
         "PREVIEW_top.png and PREVIEW_bottom.png are what it should show: JLCPCB's drawings (red, pin 1 orange) where the upload file puts them, on our pads (grey).",
         "Top in the preview is F.Cu, the board's lower face in the stack. Places are mm from the left and from the top edge of the drawing.",
         "None of these parts has been seen in a preview of this board. Every turn below comes from JLCPCB's own drawing of the code (FOOTPRINT_CHECK.txt), and the",
         "finished file was laid on the board again. So the preview should show no fault; what it shows else is worth more than what is written here.", "",
         "1. THE CONNECTORS: which way each one opens", ""]
    faces = {r: opening(B, r) for r in by if r.startswith("J") and by[r]["side"] == "top"}
    for r in sorted(faces):
        L.append("  %-5s %-14s %s" % (r, where(by[r]), faces[r]))
    L += ["", "2. PARTS WITH A DIRECTION: pin 1, or the + end, where the board's print has its mark", ""]
    for (code, short, back), d in sorted(decided.items(), key=lambda t: users[t[0]][0]):
        fp0 = B["fps"][users[(code, short, back)][0]]
        if back or users[(code, short, back)][0] in faces or len(PC.spots(fp0)) < 3 and not PC.our_plus(fp0):
            continue
        for ref in users[(code, short, back)]:
            fp, plus = B["fps"][ref], PC.our_plus(B["fps"][ref])
            q = next((p for p in PC.copper(fp) if p["number"] in ((plus or "1"), "A1")), None)
            x, y = PC.turned(q["x"], q["y"], fp["at"][2])
            side = (("top" if y < 0 else "bottom") if abs(y) > 0.3 else "") + ((" " if abs(y) > 0.3 else "") + ("left" if x < 0 else "right") if abs(x) > 0.3 else "")
            L.append("  %-5s %-14s %-16s %s %s" % (ref, where(by[ref]), by[ref]["value"][:16], "its + end:" if plus else "pin %s:" % q["number"], side))
    L += ["", "3. MOVED to where JLCPCB's drawing has its zero (x right, y up): each must sit squarely on its pads", ""]
    L += ["  %-5s %-14s moved %+.2f, %+.2f mm" % (r, where(by[r]), *moved[r]) for r in sorted(moved)]
    low_all = [r for r in smt if r["side"] == "bottom"]
    sock = next(r for r in low_all if r["fp"].startswith("PinSocket"))
    above = set()                                                       # the chips of the top that stand over the bottom's small parts
    for r in low_all:
        x, y = B["aux"][0] + r["x"], B["aux"][1] - r["y"]
        above |= {"%s (%s)" % (s["ref"], s["value"]) for s in smt if s["side"] == "top" and s["ref"].startswith("U") for q in [B["bodies"][s["ref"]].get("crt") or B["bodies"][s["ref"]]["fab"]]
                  if r is not sock and q[0] <= x <= q[2] and q[1] <= y <= q[3]}
    L += ["", "4. THE BOTTOM: turn the preview over", "",
          "  %d parts: %s, the socket for the head, its %d pins on the two rows of holes; and %d of two pads, under these on the top: %s:" % (len(low_all), sock["ref"], len(PC.spots(B["fps"][sock["ref"]])), len(low_all) - 1, ", ".join(sorted(above)))]
    low = [r["ref"] for r in low_all if r["ref"] != sock["ref"]]
    L += ["  " + " ".join(low[i:i + 14]) for i in range(0, len(low), 14)]
    low = [r for r in smt if r["side"] == "bottom"]
    if all(r["rot"] % 90 == 0 and (r["lcsc"] in PC.BY_PLACE or len(PC.spots(B["fps"][r["ref"]])) == 2 and not PC.our_plus(B["fps"][r["ref"]])) for r in low):
        L += ["  All stand at right angles and are the same after a half turn, so how JLCPCB mirrors the bottom's angles changes none of them. Each must lie along its pads."]
    else:
        L += ["  Some have a direction: the mirror of the bottom's angles matters here (jlc_rotation.BOTTOM_FLIP). Look at each one's pin 1."]
    open(os.path.join(out, "PLACEMENT_CHECKS.txt"), "w").write("\n".join(L) + "\n")


def notes(out, B, smt, by, edge, table, pairs, boards, assembled, drc, few, gfiles, seen):
    two, lines, ext = money(B, smt, 2, boards, assembled)
    one, _, _ = money(B, smt, 1, boards, assembled)
    with open(os.path.join(out, "cost_estimate.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["LCSC", "a board", "library", "free stock", "to buy for %d" % assembled, "unit US$", "US$", "asked", "part"])
        w.writerows(lines)
    holes = H.drilled(os.path.join(out, "gerbers"))
    total, bottom = sum(holes.values()), sum(r["side"] == "bottom" for r in smt)
    b = facts(B, smt, edge, table, pairs, boards, assembled)
    m2 = total / (W * H_MM * 1e-6)
    sock = next(r["ref"] for r in smt if r["fp"].startswith("PinSocket"))
    N = ["%s rev %s: FABRICATION NOTES (written %s; design date %s)" % (NAME, BI.REV, datetime.date.today().isoformat(), BI.DATE), "",
         "BEFORE THE FORM: every %spart is free to order at JLCPCB in the numbers needed." % ("other " if ahead() else "")]
    if ahead():
        N[-1:] = ["BEFORE THE FORM: what is named here is bought ahead. Wait until it lies in the account's Parts Manager, under My parts lib; on the parts page take it from",
                  "  there, and no more than the boards need:"] + ["    %-18s %s: %s" % (m, c, w) for c, (m, w) in sorted(ahead().items())] + ["  " + N[-1][17:].capitalize()]
    N += ["", "THE ORDER FORM, line by line", ""] + OF.lines(b)
    N += ["3. The parts page must say %d codes (%d of them Extended) for %d placements, all confirmed, no shortage. Nothing is left for a hand to solder." % (len(by), ext, len(smt)),
          "4. The placement preview: hold it against PLACEMENT_CHECKS.txt, the bottom too. Stop if a part stands off its pads or is turned.",
          "5. The production file, when it comes: all %s mm holes are filled and capped; no hole of %g mm or more is. The rails stand on the two %g mm edges, with a" % (" and ".join("%.2f" % d for d in b["via_holes"]), b["lead_hole"], W),
          "   routed gap and no V-cut, their tabs where PANEL_REQUEST.txt (in the zip) allows them. If not, do not confirm: send them that text.",
          "6. The cart: %d holes, %.0f thousand a square metre. Over 150 thousand JLCPCB adds a charge, and it may add one for 0.20 mm holes: read both there." % (total, m2 / 1000), "",
          "THROUGH-HOLE PARTS: who solders them"] + ["    %s  %s" % x for x in sorted(leads(B, smt))]
    N += ["", "IF JLCPCB ASKS", "    Their Top is F.Cu, with %d of the %d parts. The bottom has %d." % (len(smt) - bottom, len(smt), bottom),
          "    Past the edge, as is meant: " + "; ".join("%s, %.1f mm past the %s edge" % o[:3] for o in edge["overhang"]) + ".",
          "    %s is a socket on the bottom, soldered on the top; its nearest neighbour there is %s, %.2f mm from a joint. JLCPCB's drawing counts its rows the other way round: it has no number on it."
          % ((sock,) + joints_near(B, sock)[::-1])]
    if "no" in B["said"].values():
        N.append("    The board file's own setup says %s: no Gerber file carries that, and the form's Via Covering decides." % ", ".join("%s %s" % x for x in sorted(B["said"].items())))
    N += [
          "    Holes by tool, mm: " + ", ".join("%s %g x %d" % (k[0], k[1], n) for k, n in sorted(holes.items())) + ".", ""]
    N += ["COST, US$, estimated for %d boards of which %d assembled" % (boards, assembled), "  %-60s %12s %12s" % ("", "both sides", "top alone")]
    a, z = dict(two), dict(one)
    pairup = list(zip(two, one))
    N += ["  %-60s %12.2f %12.2f" % (x[0].replace("2 sides", "a side or two"), x[1], y[1]) for x, y in pairup]
    N += ["  a working board: %.0f. The second side is %.0f of it all." % (a["TOTAL"] / assembled, a["TOTAL"] - z["TOTAL"]),
          "  RECOMMENDED: both sides. The top alone leaves the socket and %d capacitors to a hand, %d of them 0402 between the vias under a ball grid that is already" % (bottom - 1, sum(B["fps"][r["ref"]]["short"] == "C_0402_BGA" for r in smt)),
          "  soldered, on lands made for paste: one bridge there shorts a supply of the FPGA.",
          "  Fees: a real cart of 2026-10-09 for six layers, scaled to this board's area. Not in it: the two charges of step 6. The table is cost_estimate.csv.", ""]
    N += ["FEW AT JLCPCB (under 100, or under ten times what is bought):"] + (["  " + t for t in few] or ["  none"]) + [""]
    N += ["CHECKS PASSED: the board is the committed one and the circuit's; KiCad's rules (%s); every code's record names the circuit's part, value, package and rating;" % drc,
          "JLCPCB's drawing of every part, placed by the upload file, lies on the board's pads, + on +; %d faults planted in that file were all seen; no part wants a hole the board lacks." % seen,
          "Files in the zip: " + ", ".join(gfiles)]
    text = "\n".join(N) + "\n"
    open(os.path.join(out, "FABRICATION_NOTES.txt"), "w").write(text)
    return text


def facts(B, smt, edge, table, pairs, boards, assembled):
    small = sorted({v[3] for v in B["vias"]})
    leads = [p["drill"] for r in smt for p in B["fps"][r["ref"]]["pads"] if p["type"] == "thru_hole"]
    return dict(name=NAME, rev=BI.REV, zip=NAME + "_gerbers.zip", bom=NAME + "_bom.csv", cpl=NAME + "_cpl_jlcpcb_upload.csv", w=W, h=H_MM, boards=boards, assembled=assembled, stackup=DS.NAME,
                thickness=sum(t for *_, t in DS.LAYERS), via_holes=small, lead_hole=min(leads), in_pads=len({v[:2] for v in vias_in_pads(B)}), copper=edge["copper"], part_gap=edge["part_gap"], past=max(o[1] for o in edge["overhang"]),
                overhang=edge["overhang"], tabs=edge["tabs"], lines=table, pair_nets=pairs, fill=0.2, bottom=sum(r["side"] == "bottom" for r in smt),
                vias=", ".join("%g in %g" % (h, d) for d, h in sorted({(v[2], v[3]) for v in B["vias"]}, reverse=True)) + " mm")


def check_notes(out, b):
    """What is uploaded, not what was meant to be in it."""
    text = open(os.path.join(out, "FABRICATION_NOTES.txt"), encoding="utf-8").read()
    with zipfile.ZipFile(os.path.join(out, NAME + "_gerbers.zip")) as z:
        names = z.namelist()
    bad, open_ = check_order_notes.check(text, names)
    want = [NAME + "-" + l.replace(".", "_") for l in H.GERBER_LAYERS.split(",")]
    lack = [w for w in want if not any(n.startswith(w) for n in names)] + [s for s in ("-PTH.drl", "-NPTH.drl", "PANEL_REQUEST.txt") if not any(n.endswith(s) for n in names)]
    return ["the order form: " + x for x in bad + open_ + OF.vias_said(text, b)] + ["the Gerber zip lacks " + x for x in lack]


# ---- all of it -----------------------------------------------------------------------------------------------------------------------------------------
def build(*a, **k):
    """build_it with four hands. Leaving the block waits for what still runs, also when a fault has stopped the release: the next one then finds the folder its own."""
    with futures.ThreadPoolExecutor(4) as beside:
        return build_it(beside, *a, **k)


def build_it(beside, boards=5, assembled=2, refresh=False, pcb=None, netlist=None, out=None, plant=None, quiet=False):
    """Everything, into `out`; raises SystemExit with every fault found. pcb, netlist: other files (prove_release.py). plant(stage, out, smt): called before the
    codes are looked at ("parts"), after the files are written and before they are checked ("files"), to put a fault in."""
    pcb, out, plant = os.path.abspath(pcb or BI.PCB), out or os.path.join(SIDE, "release"), plant or (lambda *a: None)
    H.PCB = FC.PCB = pcb
    H.NETLIST, H.OUT = netlist or BI.NETLIST, out
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    faults = []

    def gather(what, fn, *a, default=None):
        try:
            return fn(*a)
        except SystemExit as e:
            faults.append(str(e).replace("FAILED: ", ""))
        except Exception as e:                                          # noqa: BLE001 - a check that cannot be made is a fault, not a pass
            faults.append("%s could not be done: %s: %s" % (what, type(e).__name__, str(e)[:200]))
        return default

    # The gates that are programs of their own run beside the rest and are asked for their answer where it is needed (87 s one after another, 2026-12-26)
    B = read(pcb)
    faults += committed(B) + [q for q in release_age.printed(BI.PCB, read=pcb) if "prints" in q]
    if not B["fills"]:
        faults.append("the board file has no filled zones")
    ruled = beside.submit(rules, B)
    rows = H.components()
    faults += ["%s has no code" % r["ref"] for r in rows if r["cls"] == "nocode"]
    faults += same_circuit(B, {r["ref"]: r["lcsc"] for r in rows if r["lcsc"]})
    lost = sorted({r["ref"] for r in rows} - set(B["fps"]))
    if lost:                                                            # the rest asks where each part stands
        raise SystemExit("FAILED:\n  " + "\n  ".join(faults + ["in the netlist and not on the board: " + " ".join(lost)]))
    plant("parts", out, rows)
    smt, by = H.write_bom([r for r in rows if r["cls"] == "smt"])
    os.remove(os.path.join(out, "hand_solder.csv"))                     # nothing is left for a hand
    gather("asking JLCPCB", ask, [r["lcsc"] for r in smt], default=None)
    faults += gather("reading JLCPCB's records", values, smt, refresh, default=[])
    short, few = gather("asking the stock", stock, smt, assembled, default=([], []))
    faults += short
    # the placements
    decided, users = {}, collections.defaultdict(list)
    for r in smt:
        fp = B["fps"][r["ref"]]
        key = (r["lcsc"], fp["short"], r["side"] == "bottom")
        users[key].append(r["ref"])
        if key not in decided:
            decided[key] = gather("laying down " + r["lcsc"], PC.decide, r["lcsc"], fp)
    bad, drc = gather("KiCad's rules", ruled.result, default=([], ""))
    faults += bad
    if any(d is None for d in decided.values()):                        # without a drawing no file: say all that is known and stop
        raise SystemExit("FAILED:\n  " + "\n  ".join(faults))
    moved = write_cpl(out, smt, B, decided)
    verdict = gather("the footprint check", H.footprint_check, False)
    fc = os.path.join(out, "FOOTPRINT_CHECK.txt")
    old = open(fc, encoding="utf-8").read() if os.path.exists(fc) else ""
    open(fc, "w", encoding="utf-8").write("\n".join(PC.table(decided, users)) + "\n\nTHE HOLES EACH PART WANTS, AND THE HEAD'S OWN COMPARISON (head/mfg/footprint_check.py; its fit is by the names JLCPCB uses)\n\n" + old)
    gather("every footprint against its part", H.lands, fc, pcb, os.path.join(ROOT, "gen", "lands.json"))
    # the board's files
    table, pairs, bad = lines_measured(B)
    faults += bad
    edge, bad = edges(B, [r["ref"] for r in smt])
    faults += bad
    b = facts(B, smt, edge, table, pairs, boards, assembled)
    H.order_form, H.controlled, H.rails = types.SimpleNamespace(panel_request=lambda _: OF.panel_request(b), impedance_table=lambda _: OF.impedance_table(b)), dict, dict
    zpath, gfiles = H.export_gerbers()
    gather("the Gerber job file", H.job_file, os.path.join(out, "gerbers"))
    masked, tested = beside.submit(H.mask, zpath), beside.submit(H.plotted, zpath, "digitizer")
    under = gather("what runs under metal", H.metal, "digitizer") if pcb == os.path.abspath(BI.PCB) else ""      # it reads the board of the repository, not a copy with a fault
    placement_checks(out, smt, B, decided, moved, users)
    plant("files", out, smt)
    # the files, read back
    up, codes = gather("reading the upload files back", read_upload, out, default=({}, {}))
    faults += ["%s is on the board and not in the %s" % (r["ref"], n) for r in smt for n, f in (("placement file", up), ("parts list", codes)) if r["ref"] not in f]
    wrong = PC.judge(up, codes, B["fps"], B["bodies"], B["aux"])
    faults += ["the upload file: " + w for w in wrong]
    for side in ("top", "bottom"):
        PC.sketch(os.path.join(out, "PREVIEW_%s.png" % side), up, codes, B["fps"], PAGE, (W, H_MM), B["aux"], side)
    missed, seen = PC.blind(up, codes, B["fps"], B["bodies"], B["aux"], moved) if not wrong else ([], 0)
    faults += ["the placement check is blind to " + m for m in missed]
    dams, tester = gather("the solder mask", masked.result), gather("the plotted files against the circuit", tested.result)
    if faults:                                                          # the notes would say that these passed
        raise SystemExit("FAILED:\n  " + "\n  ".join(faults))
    text = notes(out, B, smt, by, edge, table, pairs, boards, assembled, drc, few, gfiles, seen)
    plant("notes", out, smt)
    faults += check_notes(out, b)
    if hashlib.sha256(open(pcb, "rb").read()).hexdigest() != B["sha"]:
        faults.append("the board file changed while the release was made")
    if faults:
        raise SystemExit("FAILED:\n  " + "\n  ".join(faults))
    open(os.path.join(out, "made_from.txt"), "w").write(release_age.stamp("digitizer", B["sha"]))
    if not quiet:
        print(text)
        print("land patterns: %s" % verdict[0])
        print(dams)
        print(tester)
        print(under)
    return out


def stale():
    """Is the release in the folder made from the board, and by the scripts, as they are now?"""
    old = release_age.old("digitizer", BI.RELEASE, BI.PCB)
    print("no release in the folder" if old is None else "MAKE THE RELEASE AGAIN before it is ordered: " + old if old else "the release is of this board and of these scripts")
    return 0 if old == "" else 1


def shelf(boards=2):
    """The parts of which JLCPCB has few, asked now: tools/consign.py prints this under the head's."""
    codes = collections.Counter(p.type.lcsc for r, p in CI.build().parts.items() if p.type.prefix != "TP" and not p.dnp)
    ask(codes)
    ours = ahead()
    for c, n in sorted(codes.items()):
        p, ts, free, buy = supply(c, n, boards)
        if c in ours:
            print("%-10s %-15s %-8s %s; free at JLCPCB: %d" % (("CHECK", ours[c][0], c, ours[c][1], free)))
            continue
        if free < max(FEW, 20 * buy):
            print("%-10s %-15s %-8s %d free at JLCPCB, %d to buy, asked %s%s" % ("shelf ok" if free >= buy else "NEEDED", p.get("componentModelEn"), c, free, buy, ts[:16].replace("T", " "),
                                                                                "" if free >= buy else ". Buy and consign it, or change it"))
    return 0


def main(argv):
    H.options(argv, ("--boards", "--assembled"), ("--stale", "--shelf", "--refresh"))
    if "--stale" in argv:
        return stale()
    if "--shelf" in argv:
        return shelf()
    n = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d   # noqa: E731
    out = build(n("--boards", 5), n("--assembled", 2), "--refresh" in argv)
    if os.path.isdir(BI.RELEASE):
        shutil.rmtree(BI.RELEASE)
    shutil.move(out, BI.RELEASE)
    print("release in", os.path.relpath(BI.RELEASE, REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
