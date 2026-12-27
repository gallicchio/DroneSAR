"""JLCPCB's own drawing of every part, laid on this board's copper: how each placement is turned and moved for them, and whether the file that is
uploaded puts every part on its pads. make_release.py calls it.

Two halves that do not share an answer:

  decide()    makes the placement. A part of three pads or more is turned as the pad NUMBERS say. A part of two pads that has a direction is turned as the
              + and - in JLCPCB's drawing say, and a person's or an agent's reading of the same drawing (EYE) must agree. Then the part is moved: JLCPCB puts
              the zero of THEIR drawing where the file says, and that is not always KiCad's.
  judge()     reads the finished upload file and nothing else of the above: every pad of JLCPCB's drawing, placed by the file, must lie on our copper of the
              same number; + over +; the middle of their body over the middle of ours. blind() plants faults in that file and lists what judge() missed.

cover(), best_shift(), marks() and the bottom side's mirror are from BenchPower's mfg/footprint_check.py and mfg/release_checks.py (Jason's, 2026-12): the
head's datum_shift() moves nothing when one pad is drawn longer than ours, which here would have left Q1 1.8 mm off its pads.
"""
import collections
import json
import math
import re
import subprocess

import footprint_check as FC
import jlc_rotation
import kienv

GAIN = 0.10             # so much more of a pad must lie on ours before a part is moved for it
LEAST = 0.40            # of each pad of theirs on ours. The least of a part that is placed right on this board: see the release's table
MIDDLE = 0.50           # mm between the middle of their whole drawing and of our courtyard (ai-pcb-design: 0.3 at most when right, 1.3 when wrong)
TURNS = (0, 90, 180, 270)

# JLCPCB's pad names that mean one of ours: {code: ((their pattern, ours), ...)}. Without them only the lamps' four pads of the Ethernet jack are compared.
NAMES = {"C54408": ((r"P(\d+)", r"\1"), (r"SHIELD\d", "SH")),
         "C3025063": ((r"([AB]\d+)-?[AB]\d+", r"\1"), (r"[1-4]", "SH")),
         "C133065": ((r"[78]", "MP"),),
         "C98732": ((r"[34]", ""),)}
# compared by place and not by number, with the reason
BY_PLACE = {"C5124634": "a 2x20 socket has no number on it; JLCPCB counts its two rows the other way round",
            "C5137198": "the head's MMCX jack: JLCPCB calls its legs 1 to 4 and its pin 5"}
SQUARE = ("C5137198",)      # the same at every quarter turn
# Which way round the parts of two pads stand, read off JLCPCB's drawing by eye (2026-12-25): the turn from KiCad's drawing to theirs, and what was seen.
EYE = {"C12624": (0, "their - and the triangle's bar at the left, over pad 1; the outline's cut corners are at that end"),
       "C2286": (0, "their - at the left, where their pad is called 2; the cut corners are at that end, as in the green lamp's drawing. By pad number it would be 180, and dark"),
       "C406217": (0, "the bar across the body and their - at the left, over pad 1"),
       "C85100": (0, "the bar across the body and their - at the left, over pad 1"),
       "C8598": (0, "their - and the triangle's bar at the left, over pad 1"),
       "C173429": (0, "the bar across the body and their - at the left, over pad 1"),
       "C46550415": (0, "their + and the outline's cut corners at the left, over pad 1")}


GEOMETRY = """
import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; out = {}
for f in b.GetFootprints():
    o = {}
    for name, layers in (("fab", (pcbnew.F_Fab, pcbnew.B_Fab)), ("crt", (pcbnew.F_CrtYd, pcbnew.B_CrtYd))):
        bb = None
        for g in f.GraphicalItems():
            if g.GetLayer() in layers and g.GetClass() == "PCB_SHAPE":
                q = g.GetBoundingBox(); q.Inflate(-(g.GetWidth() // 2))
                bb = q if bb is None else (bb.Merge(q), bb)[1]
        if bb: o[name] = [round(mm(v), 3) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]
    out[f.GetReference()] = o
print("JSON" + json.dumps(out))
"""


def bodies(pcb):
    """{ref: {"fab": box, "crt": box}} of a board file, mm on KiCad's page."""
    r = subprocess.run(kienv.python() + ["-c", GEOMETRY, pcb], capture_output=True, text=True)
    return json.loads(next(x for x in r.stdout.splitlines() if x.startswith("JSON"))[4:])


# ---- geometry ------------------------------------------------------------------------------------------------------------------------------------------
def turned(x, y, deg):
    """KiCad's rotation of a footprint's point: counterclockwise on the screen, y down."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def box(p):
    a = math.radians(p["rot"])
    c, s = abs(math.cos(a)), abs(math.sin(a))
    return (p["w"] * c + p["h"] * s) / 2, (p["w"] * s + p["h"] * c) / 2


def copper(fp):
    """Its pads in the footprint's own frame. The file's angle of a pad has the footprint's own angle in it: taken as it stands, every oblong pad of a part that is
    turned by 90 lies across its place, and ten codes of this board "fitted" at none of the four turns (BenchPower's zero_of() has this still)."""
    return [dict(p, rot=p["rot"] - fp["at"][2]) for p in fp["pads"] if p["type"] != "np_thru_hole" and any(x.endswith(".Cu") for x in p["layers"])]


def spots(fp):
    return {(round(p["x"], 2), round(p["y"], 2)) for p in copper(fp)}


def cover(theirs, ours, by_name=True):
    """How much of each pad they draw lies on ours of the same number (by_name False: on any of ours), of what could: the least over the pads, 0 to 1.
    Not the distance of the centres: a lead drawn with a longer pad has its centre 0.3 mm out and lies on its land all the same."""
    least = None
    for j in theirs:
        ju, jv = box(j)
        best = None
        for k in ours:
            if by_name and k["number"] != j["number"]:
                continue
            ku, kv = box(k)
            w = min(j["x"] + ju, k["x"] + ku) - max(j["x"] - ju, k["x"] - ku)
            h = min(j["y"] + jv, k["y"] + kv) - max(j["y"] - jv, k["y"] - kv)
            c = max(w, 0) * max(h, 0) / (4 * min(ju * jv, ku * kv) or 1.0)
            best = c if best is None else max(best, c)
        best = best or 0.0                                              # a pad of theirs whose number we have not: nothing under it
        least = best if least is None else min(least, best)
    return least


def best_shift(theirs, ours, by_name=True):
    """(dx, dy, cover there, cover unmoved). Tried: no shift, each pad's own way to ours, the mean of those ways; the smallest that covers within 0.02 of the best."""
    ways = []
    for j in theirs:
        near = [k for k in ours if not by_name or k["number"] == j["number"]]
        if near:
            k = min(near, key=lambda k: math.hypot(k["x"] - j["x"], k["y"] - j["y"]))
            ways.append((k["x"] - j["x"], k["y"] - j["y"]))
    now = cover(theirs, ours, by_name)
    if not ways:
        return 0.0, 0.0, now, now
    tries = [(0.0, 0.0), (sum(w[0] for w in ways) / len(ways), sum(w[1] for w in ways) / len(ways))] + ways
    got = [(cover([dict(p, x=p["x"] + w[0], y=p["y"] + w[1]) for p in theirs], ours, by_name), w) for w in tries]
    top = max(c for c, _ in got)
    c, w = min((g for g in got if g[0] >= top - 0.02), key=lambda g: math.hypot(*g[1]))
    return w[0], w[1], c, now


# ---- JLCPCB's drawing ----------------------------------------------------------------------------------------------------------------------------------
def drawing(code):
    """Their land pattern with our names for its pads. A part without one stops the release: compare the maker's drawing by hand, and write it down here."""
    lp, _ = FC.land_pattern(code)
    if not lp or not lp["pads"]:
        raise SystemExit("FAILED: JLCPCB has no drawing of %s: nothing says how it will be placed" % code)
    for p in lp["pads"]:
        for theirs, ours in NAMES.get(code, ()):
            if re.fullmatch(theirs, p["number"]):
                p["number"] = re.sub(theirs, ours, p["number"])
                break
    return lp


def picture(code):
    return next(r for r in FC.svgs(code)[0] if isinstance(r.get("svg"), str) and 'c_partid="part_pad"' in r["svg"])


def middle(code):
    """The middle of their whole drawing, mm from its zero (y down)."""
    b, (ox, oy) = picture(code)["bbox"], drawing(code)["origin"]
    return (b["x"] + b["width"] / 2 - ox) * FC.UNIT, (b["y"] + b["height"] / 2 - oy) * FC.UNIT


def marks(code):
    """Where the + and the - stand in their drawing (its layer 12), mm from its zero, y down; None for one it has not."""
    ox, oy = drawing(code)["origin"]
    level, upright = [], []
    for m in re.finditer(r"<(?:polyline|path)\b[^>]*>", picture(code)["svg"].split("</style>", 1)[-1]):
        a = FC._attrs(m.group(0))
        if a.get("layerid") != "12":
            continue
        q = [float(v) for v in re.findall(r"-?\d+\.?\d*", a.get("points") or a.get("d") or "")]
        xs, ys = [(v - ox) * FC.UNIT for v in q[0::2]], [(v - oy) * FC.UNIT for v in q[1::2]]
        if not xs or not ys:
            continue
        w, h, mid = max(xs) - min(xs), max(ys) - min(ys), ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        if 0.2 < w < 3.2 and h < 0.4 * w:
            level.append(mid)
        elif 0.2 < h < 3.2 and w < 0.4 * h:
            upright.append(mid)
    plus = [p for p in level if any(math.dist(p, q) < 0.12 for q in upright)]
    minus = [p for p in level if p not in plus]
    return (plus[0] if len(plus) == 1 else None), (minus[0] if len(minus) == 1 else None)


def our_plus(fp):
    """The number of our + pad where the footprint has a direction and two pads, as KiCad numbers them; None where it has none."""
    return "1" if fp["short"].startswith("CP_") else "2" if fp["short"].startswith(("D_", "LED_")) and len(spots(fp)) == 2 else None


# ---- the placement -------------------------------------------------------------------------------------------------------------------------------------
def laid(lp, fp, deg):
    """Their pads turned onto our footprint as the board's file stores it (the lower face is stored mirrored)."""
    at = FC.placed([(p["x"], p["y"]) for p in lp["pads"]], deg, fp["layer"].startswith("B."))
    return [dict(p, x=x, y=y, rot=p["rot"] + deg) for p, (x, y) in zip(lp["pads"], at)]


def decide(code, fp):
    """{"turn": what is added to KiCad's angle, "zero": where their zero stands in our footprint, "how", "cover", "miss", "n"} of one code on one footprint."""
    lp, ours, plus = drawing(code), copper(fp), our_plus(fp)
    few, by_name = len(spots(fp)) < 3, code not in BY_PLACE and len(spots(fp)) >= 3
    got = {}
    for deg in TURNS:
        theirs = laid(lp, fp, deg)
        dx, dy, there, now = best_shift(theirs, ours, by_name)
        if there >= LEAST:
            got[deg] = (there, dx, dy, now)
    if not got:
        raise SystemExit("FAILED: %s: JLCPCB's drawing (%s) lies on %s at none of the four turns" % (code, lp["package"], fp["short"]))
    if by_name and len(got) > 1:
        raise SystemExit("FAILED: %s lies on %s by number at %s: the numbers decide nothing" % (code, fp["short"], sorted(got)))
    how = "by number"
    if by_name:
        deg = next(iter(got))
    elif not few:
        best = max(v[0] for v in got.values())
        deg = min(d for d, v in got.items() if v[0] >= best - 0.02)
        how = "by place: " + BY_PLACE[code]
    elif plus is None:
        best = max(v[0] for v in got.values())
        deg = min(d for d, v in got.items() if v[0] >= best - 0.02)
        how = "either way round"
        if any(marks(code)) or code in EYE:
            raise SystemExit("FAILED: %s: JLCPCB's drawing has a + or a -, our %s no direction" % (code, fp["short"]))
    else:
        if code not in EYE:
            raise SystemExit("FAILED: %s has a direction: look at JLCPCB's drawing of it and write what is seen into EYE" % code)
        signs = marks(code)
        if not any(signs):
            raise SystemExit("FAILED: %s has a direction and no + or - was found in JLCPCB's drawing" % code)
        ways = []
        for d in got:
            on = [None if m is None else min(ours, key=lambda k: math.dist((k["x"] - got[d][1], k["y"] - got[d][2]), FC.placed([m], d, fp["layer"].startswith("B."))[0]))["number"] for m in signs]
            if on[0] in (plus, None) and on[1] != plus:
                ways.append(d)
        if ways != [(360 - EYE[code][0]) % 360]:
            raise SystemExit("FAILED: %s: the marks in JLCPCB's drawing say %s and the eye's reading %d (%s)" % (code, ways, EYE[code][0], EYE[code][1]))
        deg = ways[0]
        how = "by the marks (%s), and by eye: %s" % (" and ".join(s for s, m in zip("+-", signs) if m), EYE[code][1])
    there, dx, dy, now = got[deg]
    if there <= now + GAIN and math.hypot(dx, dy) < 0.15:               # the drawings' own scatter moves nothing. What a pad loses decides, not the distance:
        dx = dy = 0.0                                                   # 0.09 mm is half the width of U2's lands, and nothing to J3's
    theirs = laid(lp, fp, deg)
    near = [min((math.hypot(k["x"] - p["x"] - dx, k["y"] - p["y"] - dy) for k in ours if not by_name or k["number"] == p["number"]), default=9.9) for p in theirs]
    turn = (360 - deg) % 360
    known = jlc_rotation.JLC_ROTATION_BY_PART.get(code)
    if known and known[1] != "predicted" and known[0] != turn:
        raise SystemExit("FAILED: %s was read as %d in a real preview (%s) and the drawing says %d" % (code, known[0], known[2], turn))
    package = jlc_rotation.JLC_ROTATION.get(jlc_rotation.base(fp["short"]))
    return dict(turn=turn, zero=(dx, dy), how=how, cover=cover([dict(p, x=p["x"] + dx, y=p["y"] + dy) for p in theirs], ours, by_name), miss=max(near), n=len(theirs),
                package=lp["package"], other=package[0] if package and package[0] != turn else None)


def place(row, fp, d):
    """(x, y, rotation) for JLCPCB, from KiCad's (x right, y up). The lower face: 180 less KiCad's angle, then the part's own turn (jlc_rotation.BOTTOM_FLIP)."""
    sx, sy = turned(*d["zero"], fp["at"][2])
    native = (180.0 - row["rot"]) % 360 if row["side"] == "bottom" else row["rot"]
    return row["x"] + sx, row["y"] - sy, (native + d["turn"]) % 360


# ---- the judge -----------------------------------------------------------------------------------------------------------------------------------------
def on_board(x, y, row, aux):
    """A point of their drawing where the upload file puts it, board mm (y down). Upper: turned counterclockwise. Lower: turned so in the view from below, seen
    through the board."""
    u, v = turned(x, y, row["R"])
    return aux[0] + row["X"] + (u if row["side"] == "top" else -u), aux[1] - row["Y"] + v


def judge(upload, codes, fps, bodies, aux, only=None):
    """[faults] of the upload file. upload: {ref: {"X", "Y", "R", "side"}}, codes: {ref: code}, both as read back from the two files JLCPCB is sent."""
    bad = []
    for ref, row in upload.items():
        if only is not None and ref not in only:
            continue
        fp, code = fps.get(ref), codes.get(ref)
        if not fp or not code:
            bad.append("%s stands in the placement file and %s" % (ref, "not on the board" if not fp else "has no code in the parts list"))
            continue
        if (row["side"] == "bottom") != fp["layer"].startswith("B."):
            bad.append("%s is on the board's other face" % ref)
            continue
        lp = drawing(code)
        theirs = []
        for p in lp["pads"]:
            x, y = on_board(p["x"], p["y"], row, aux)
            theirs.append(dict(p, x=x, y=y, rot=p["rot"] + row["R"]))
        ours = []
        for p in copper(fp):
            x, y = FC.to_board(p["x"], p["y"], fp["at"], fp["layer"])
            ours.append(dict(p, x=x, y=y, rot=p["rot"] + fp["at"][2]))
        by_name = len(spots(fp)) >= 3 and code not in BY_PLACE
        dx, dy, there, now = best_shift(theirs, ours, by_name)
        if now < LEAST:
            bad.append("%s (%s): a pad of JLCPCB's drawing lies %s" % (ref, code, "%.0f %% on ours" % (100 * now) if now else "nowhere on ours" + (" of its number" if by_name else "")))
            continue
        if there > now + GAIN:
            bad.append("%s (%s): JLCPCB's drawing would lie on our pads better %.2f mm away (%.0f %% of the worst pad, now %.0f)" % (ref, code, math.hypot(dx, dy), 100 * there, 100 * now))
        x, y = on_board(*middle(code), row, aux)
        q = bodies[ref].get("crt") or bodies[ref]["fab"]
        off = math.hypot(x - (q[0] + q[2]) / 2, y - (q[1] + q[3]) / 2)
        if off > MIDDLE:
            bad.append("%s (%s): the middle of JLCPCB's drawing stands %.2f mm off the middle of our courtyard" % (ref, code, off))
        plus = our_plus(fp)
        if plus:
            signs = marks(code)
            on = [None if m is None else min(ours, key=lambda k: math.dist((k["x"], k["y"]), on_board(*m, row, aux)))["number"] for m in signs]
            if not any(signs) or on[0] not in (plus, None) or on[1] == plus:
                bad.append("%s (%s): BACKWARDS: JLCPCB's + lies on our pad %s, its - on pad %s; our + is pad %s" % (ref, code, on[0], on[1], plus))
    return bad


def blind(upload, codes, fps, bodies, aux, zero):
    """What judge() does not see of faults planted in this very file, and how many it was shown: every part turned a quarter, a half and three quarters
    (parts of two pads without a direction, and the socket: not the half), every part 0.5 mm off, every part that was moved to their zero by 0.25 mm or more, or
    less where the pads are small, put back."""
    out, shown = [], 0
    cases = [("0.5 mm off", {r: dict(w, X=w["X"] + 0.5) for r, w in upload.items()}, set(upload)),
             ("not moved to JLCPCB's zero", {r: dict(w, X=w["X"] - zero[r][0], Y=w["Y"] - zero[r][1]) for r, w in upload.items() if r in zero}, set(zero))]
    free = {r for r in upload if codes[r] in BY_PLACE or len(spots(fps[r])) < 3 and our_plus(fps[r]) is None}
    square = {r for r in upload if codes[r] in SQUARE}
    for t in (90, 180, 270):
        cases.append(("turned by %d" % t, {r: dict(w, R=(w["R"] + t) % 360) for r, w in upload.items()}, set(upload) - square - (free if t == 180 else set())))
    for what, wrong, refs in cases:
        seen = {b.split(" ")[0] for b in judge(wrong, codes, fps, bodies, aux, refs)}
        shown += len(refs & seen)
        out += ["%s %s" % (r, what) for r in sorted(refs - seen) if what != "not moved to JLCPCB's zero" or math.hypot(*zero[r]) >= 0.25]
    return out, shown


def table(decided, users):
    """The release's text: one line a code and footprint."""
    out = ["JLCPCB'S DRAWING OF EVERY PART LAID ON THE BOARD'S PADS", "",
           "turn: added to KiCad's angle, counterclockwise. moved: their zero from KiCad's, mm in the part's own frame (x right, y down). worst pad: how much of the",
           "pad that lies worst is on our copper, and how far its middle is from ours. n: their pads compared, each with ours of the same number.", ""]
    rows = collections.defaultdict(list)
    for (code, short, back), d in decided.items():
        rows["by number" if d["how"] == "by number" else "place" if d["how"].startswith("by place") else "marks" if d["how"].startswith("by the marks") else "either"].append((code, short, back, d))
    for key, title in (("by number", "THREE PADS OR MORE: the pad numbers decide the turn, and only one of the four turns fits"), ("place", "THREE PADS OR MORE, compared by place"),
                       ("marks", "TWO PADS WITH A DIRECTION: the + and - drawn by JLCPCB, read by the program and by eye"), ("either", "TWO PADS, EITHER WAY ROUND")):
        out += [title, ""]
        for code, short, back, d in sorted(rows[key], key=lambda t: users[t[:3]][0]):
            who = users[(code, short, back)]
            out.append("  %-24s %-10s %-34s turn %3d  moved %-16s worst pad %3.0f %%, %.2f mm  n %d" % (
                ", ".join(who[:4]) + (" +%d" % (len(who) - 4) if len(who) > 4 else ""), code, d["package"][:34], d["turn"], "%+.2f, %+.2f" % d["zero"] if any(d["zero"]) else "no", 100 * d["cover"], d["miss"], d["n"]))
            if key in ("marks", "place"):
                out.append("  %-24s %s" % ("", d["how"]))
            if d["other"] is not None:
                out.append("  %-24s NOTE: jlc_rotation.py has %d for this package, read on another board with another code. This code is drawn otherwise: %d" % ("", d["other"], d["turn"]))
        out.append("")
    return out


def sketch(path, upload, codes, fps, page, size, aux, side, scale=22):
    """What JLCPCB's preview should show of one side, as a picture: our copper pads grey, their drawing of each part red where the upload file puts it, its first
    pad filled. The bottom is drawn as seen from below, as their preview does. Needs Pillow; returns False without it."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    margin = 7.0
    im = Image.new("RGB", (int((size[0] + 2 * margin) * scale), int((size[1] + 2 * margin) * scale)), "white")
    d = ImageDraw.Draw(im)
    fonts = [ImageFont.load_default(size=scale * k) for k in (0.9, 0.4)]

    def at(x, y):
        x -= page[0]
        return ((size[0] - x if side == "bottom" else x) + margin) * scale, (y - page[1] + margin) * scale
    corner = [at(page[0], page[1]), at(page[0] + size[0], page[1] + size[1])]
    d.rectangle([min(c[0] for c in corner), min(c[1] for c in corner), max(c[0] for c in corner), max(c[1] for c in corner)], outline=(0, 110, 0), width=3)

    def pad(x, y, u, v, **kw):
        a, b = at(x - u, y - v), at(x + u, y + v)
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], **kw)
    for fp in fps.values():
        for p in copper(fp):
            if p["type"] == "thru_hole" or fp["layer"].startswith("B.") == (side == "bottom"):
                pad(*FC.to_board(p["x"], p["y"], fp["at"], fp["layer"]), *box(dict(p, rot=p["rot"] + fp["at"][2])), fill=(205, 205, 205))
    names = []
    for ref, row in upload.items():
        if row["side"] != side:
            continue
        lp = drawing(codes[ref])
        ox, oy = lp["origin"]
        for i, p in enumerate(lp["pads"]):
            first = p["number"] in ("1", "A1") and len(lp["pads"]) > 2
            pad(*on_board(p["x"], p["y"], row, aux), *box(dict(p, rot=p["rot"] + row["R"])), outline=(220, 0, 0), width=2, **(dict(fill=(255, 150, 60)) if first else {}))
        for m in re.finditer(r"<(?:polyline|path)\b[^>]*>", picture(codes[ref])["svg"].split("</style>", 1)[-1]):
            a = FC._attrs(m.group(0))
            if a.get("layerid") not in ("3", "12"):
                continue
            for part in re.split(r"[Mm]", a.get("points") or a.get("d") or ""):
                q = [float(v) for v in re.findall(r"-?\d+\.?\d*", re.sub(r"[Aa]\s*[-\d.]+[ ,]+[-\d.]+[ ,]+[-\d.]+[ ,]+\d[ ,]+\d", " ", part))]
                pts = [at(*on_board((x - ox) * FC.UNIT, (y - oy) * FC.UNIT, row, aux)) for x, y in zip(q[0::2], q[1::2])]
                if len(pts) > 1:
                    d.line(pts, fill=(190, 140, 0) if a["layerid"] == "3" else (0, 0, 200), width=2)
        if not re.match(r"[RC]\d", ref) or side == "bottom":
            names.append((ref, at(*on_board(*middle(codes[ref]), row, aux))))
    for ref, (x, y) in names:
        font = fonts[bool(re.match(r"[RC]\d", ref))]
        w = d.textlength(ref, font=font)
        d.text((x - w / 2, y - font.size * 0.6), ref, fill=(0, 0, 0), font=font, stroke_width=font.size // 7, stroke_fill="white")
    im.save(path)
    return True
