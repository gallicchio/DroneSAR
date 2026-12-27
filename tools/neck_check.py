#!/usr/bin/env python3
"""The narrowest place of every supply region: a net that hangs on a strip passes KiCad's rules and loses next to nothing in the resistor network.

    ~/.local/micromamba/envs/em/bin/python tools/neck_check.py [BOARD ...]      (default: both boards) exit 1 on a neck under its limit
    ... tools/neck_check.py prove                                               cuts a notch into a region of each board and sees that it is found

Found by a reviewer of the digitizer, 2026-12-25: its 1.1 V region was two rectangles that met beside a via, and the FPGA's whole core current went through 0.13 mm of
copper. KiCad's rule for it (min_connection) was 0, and sim/digitizer_supply_drop.py gave 11 mV of 20 allowed: a short strip has little resistance. A strip that is etched a little
too far has none at all.

Each region of a supply as KiCad filled it is made smaller from all sides until the vias and pads in it no longer hang together. The width at which two or more of them come off is the
neck. Then the way of every current from its source to each load is followed through tracks, pads, pours and vias, and the widest strip that gets through is held against 0.5 mm an ampere of inner copper (half that on the outer layers, which are twice as thick)
(after CostasLink-FMC's tool of the same name). Limit: 0.5 mm, or 0.5 mm for each ampere in AMPS or the circuit's model where that is more. A single via in a corner is let off down to 0.25 mm, and printed.
"""
import os
import sys

from shapely.geometry import Point, Polygon, box
from shapely.ops import nearest_points

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from sexp import kid, kids, parse, val                                  # noqa: E402

BOARDS = [os.path.join(ROOT, *p) for p in (("head", "hardware", "DroneSAR-C.kicad_pcb"), ("digitizer", "hardware", "DroneSAR-D.kicad_pcb"))]
AMPS = {"VBAT": 1.0, "VIN": 1.0, "VIN_F": 1.0, "VIN_P": 1.0, "V6": 2.0, "V6_S": 1.5, "V6H": 1.5, "5V_PA": 0.8, "1V1": 1.0, "3V3": 0.8, "5V_RX": 0.8}      # the most, estimates of docs/
SMALL, LONE, STEP, UPTO = 0.5, 0.25, 0.02, 2.0
FIELD, BALL = {"DroneSAR-D.kicad_pcb": "U10"}, 0.15                      # among a ball grid's vias no gap is wider than the pitch leaves (0.8 mm less the via and two clearances): there each gap needs
#                                                                         BALL, and what they carry together is held against 2 A/mm by sim/digitizer_supply_drop.py
BRANCH = 15.0                                                           # mm2: a smaller piece feeds one part, not the net


def read(path):
    """[(net, layer, polygon, [points where current comes or goes])] of every filled piece of every zone that is no ground."""
    d = parse(open(path, encoding="utf-8").read())[0]
    f = lambda n, i: float(val(n, i))                                   # noqa: E731
    name = lambda n: val(kid(n, "net"), len(kid(n, "net")) - 1) if kid(n, "net") else val(kid(n, "net_name")) if kid(n, "net_name") else ""      # noqa: E731
    at = {}
    for v in kids(d, "via"):
        at.setdefault(name(v), []).append((None, f(kid(v, "at"), 1), f(kid(v, "at"), 2)))
    import math
    for fp in kids(d, "footprint"):
        q = kid(fp, "at")
        a = math.radians(f(q, 3)) if len(q) > 3 else 0.0
        for p in kids(fp, "pad"):
            x, y = f(kid(p, "at"), 1), f(kid(p, "at"), 2)
            lay = kid(p, "layers")
            on = {val(lay, i) for i in range(1, len(lay))}
            at.setdefault(name(p), []).append((None if "*.Cu" in on else on, f(q, 1) + x * math.cos(a) + y * math.sin(a), f(q, 2) - x * math.sin(a) + y * math.cos(a)))
    out = []
    for z in kids(d, "zone"):
        net = name(z)
        if net in ("GND", ""):
            continue
        for p in kids(z, "filled_polygon"):
            layer = val(kid(p, "layer"))
            g = Polygon([(f(q, 1), f(q, 2)) for q in kids(kid(p, "pts"), "xy")]).buffer(0)
            pts = [Point(x, y) for on, x, y in at.get(net, []) if (on is None or layer in on) and g.buffer(0.05).contains(Point(x, y))]
            out.append((net, layer, g, pts))
    return out


def field(path):
    """The ball grid's own ground: the box round the middles of its pads, half a pitch wider."""
    ref = FIELD.get(os.path.basename(path))
    at = [j[2].centroid for js in copper(path)[1].values() for j in js if j[0] and j[0].split(".")[0] == ref] if ref else []
    return box(min(p.x for p in at) - 0.4, min(p.y for p in at) - 0.4, max(p.x for p in at) + 0.4, max(p.y for p in at) + 0.4) if at else None


def amps(path):
    """({net: A}, [rails whose loads in WAYS add up to less than the circuit's own model gives the rail]). The more of two: AMPS, and the model, typical.
    Until 2026-12-26 AMPS alone was asked, one list for both boards, and it was short on three rails (a lesson of CostasLink-FMC's and ECP5-white-rabbit's: a table kept by hand grows old)."""
    import json
    model = os.path.join(os.path.dirname(os.path.dirname(path)), "build", "model.json")
    model = json.load(open(model))["amps"] if os.path.exists(model) else {}
    listed = {net: sum(loads.values()) for net, (_src, loads) in WAYS.get(os.path.basename(path), {}).items()}
    most = {net: max(AMPS.get(net, 0.0), model.get(net, 0.0)) for net in set(AMPS) | set(model)}
    if not model:
        return most, ["no model beside this board (%s): run its circuit.py" % path]
    return most, ["%s: its loads in WAYS add up to %.2f A and the circuit's model gives %.2f" % (net, a, model[net]) for net, a in sorted(listed.items()) if model.get(net, 0.0) > a + 0.005]


def neck(g, pts, balls=None):
    """(width at which two or more points come off, where), (the same for one point alone); None where it holds to UPTO. balls: a field in which only BALL is asked."""
    many = one = None
    w = STEP
    while w <= UPTO and not many:
        s = g.buffer(-w / 2)
        parts = [q for q in (s.geoms if s.geom_type == "MultiPolygon" else [s]) if not q.is_empty]
        groups = {}
        for p in pts:                                                   # a point goes with the piece it still touches; a point whose own copper is gone is no neck between others
            near = sorted((q.distance(p), k) for k, q in enumerate(parts))
            if near and near[0][0] <= w / 2 + 0.25:
                groups.setdefault(near[0][1], []).append(p)
        if len(groups) > 1:
            order = sorted(groups, key=lambda k: -len(groups[k]))
            for k in order[1:]:
                a = nearest_points(parts[order[0]], parts[k])[1]
                if balls and w > BALL + 1e-9 and balls.contains(a):
                    continue
                if len(groups[k]) > 1:
                    many = many or (w, a.x, a.y, len(groups[k]))
                else:
                    one = one or (w, a.x, a.y, 1)
        w += STEP
    return many, one


def check(path, talk=True, regions=None):
    bad, balls = 0, field(path)
    most, short = amps(path)
    for s in short:
        print("  SHORT  " + s)
        bad += 1
    for net, layer, g, pts in sorted(regions or read(path), key=lambda r: (r[0], -r[2].area)):
        many, one = neck(g, pts, balls)
        want = max(SMALL, 0.5 * most.get(net, 0.0)) if g.area > BRANCH else SMALL
        fault = bool(many and many[0] < want - 1e-9) or bool(one and one[0] < LONE)
        bad += fault
        if talk and (fault or many or one):
            say = ["%.2f mm at (%.2f, %.2f), %d of %d points behind it" % (q[0], q[1], q[2], q[3], len(pts)) for q in (many, one) if q]
            print("  %-6s %-9s %-7s %6.1f mm2: %s%s" % ("NECK" if fault else "", net, layer, g.area, "; ".join(say), " (%.2f asked)" % want if fault else ""))
    print("%s: %d necks under their limit" % (os.path.basename(path), bad))
    return bad


# The way of every current: {net: ({source pads}, {load: the most amperes, estimates of sim/digitizer_power.py and docs/HEAD_INTERFACE.md})}. A net that touches a coil, a bead, a fuse, a
# power switch or a regulator and stands neither here nor in NO_POWER fails the check: a list kept by hand hides what it forgot (CostasLink-FMC, 2026-12-24).
WAYS = {
    "DroneSAR-D.kicad_pcb": {
        "VIN": (["J1.2"], {"F1": 1.7}), "VIN_F": (["F1.2"], {"Q1": 1.7}), "VIN_P": (["Q1.3"], {"R102": 1.7}), "VBAT": (["R102.2"], {"U1": 1.7, "D1": 2.0, "F2": 0.05}),
        "VBAT_H": (["F2.2"], {"J2": 0.05}), "U1_SW": (["U1.8"], {"L1": 2.8, "D2": 2.0}), "V6": (["L1.2"], {"FB1": 2.0, "U2": 0.6, "U3": 0.25}), "V6_S": (["FB1.2"], {"U7": 2.0}),
        "V6H": (["U7.6"], {"J2": 2.0}), "U2_SW": (["U2.2"], {"L2": 1.0}), "U3_SW": (["U3.2"], {"L3": 1.0}), "1V1": (["L3.2"], {"U10": 1.0}),
        "3V3": (["L2.2"], {"U4": 0.18, "U5": 0.05, "U6": 0.12, "U10": 0.1, "U50": 0.1, "FB40": 0.2, "FB30": 0.06, "FB50": 0.1, "D6": 0.18}),
        "U40_SW": (["U40.30"], {"L40": 0.3}), "1V0": (["L40.2"], {"U40": 0.3}), "3V3_ETH": (["FB40.2"], {"U40": 0.2}), "3V3_USB": (["FB50.2"], {"U50": 0.1}), "1V8_USB": (["U50.49"], {"U50": 0.1}),
        "GNSS_VCC": (["D6.1"], {"J5": 0.18}), "1V8A": (["U4.5"], {"FB21": 0.09, "FB22": 0.09}), "1V8A_A": (["FB21.2"], {"U21": 0.09}), "1V8A_B": (["FB22.2"], {"U22": 0.09}),
        "1V8D": (["U5.5"], {"U10": 0.02, "U21": 0.02, "U22": 0.02}), "2V5": (["U6.5"], {"FB20": 0.06, "U10": 0.06}), "2V5_CLK": (["FB20.2"], {"U20": 0.06}),
        "3V3_DRV": (["FB30.2"], {"U31": 0.002, "U32": 0.002, "U33": 0.002, "U34": 0.002})},
    "DroneSAR-C.kicad_pcb": {
        "V6": (["J20.37", "J20.38", "J20.39"], {"U41": 1.0, "U42": 1.0}), "5V_PA": (["U41.1", "U41.20"], {"U12.18": 0.75, "U12.9": 0.25}),        # 1.0 A at most: pins 18 and 19 the output stage's, pin 9 the rest (the split is an estimate)
        "5V_RX": (["U42.1", "U42.20"], {"U22": 0.25, "U32": 0.25, "L2101": 0.1, "L3101": 0.1, "L401": 0.1, "U44": 0.07, "U45": 0.03, "U46": 0.02, "U23": 0.02, "U24": 0.02, "U33": 0.02, "U34": 0.02})}}
NO_POWER = {"DroneSAR-D.kicad_pcb": ("I1_", "Q1_", "I2_", "Q2_")}       # the echoes' filter coils, and Q1's gate
PIECE = 0.10                                                            # mm: the least of any way, whatever its current


def copper(path):
    """{net: {layer: [shapes]}}, {net: [(pad's name or None for a via, layers or None for all, shape)]}: everything that carries a net's current."""
    import math
    from shapely.affinity import rotate, translate
    from shapely.geometry import LineString
    d = parse(open(path, encoding="utf-8").read())[0]
    f = lambda n, i: float(val(n, i))                                   # noqa: E731
    name = lambda n: val(kid(n, "net"), len(kid(n, "net")) - 1) if kid(n, "net") else val(kid(n, "net_name")) if kid(n, "net_name") else ""      # noqa: E731
    lay, joints = {}, {}
    for s in kids(d, "segment"):
        lay.setdefault(name(s), {}).setdefault(val(kid(s, "layer")), []).append(
            LineString([(f(kid(s, "start"), 1), f(kid(s, "start"), 2)), (f(kid(s, "end"), 1), f(kid(s, "end"), 2))]).buffer(f(kid(s, "width"), 1) / 2))
    for a in kids(d, "arc"):
        lay.setdefault(name(a), {}).setdefault(val(kid(a, "layer")), []).append(LineString([(f(kid(a, k), 1), f(kid(a, k), 2)) for k in ("start", "mid", "end")]).buffer(f(kid(a, "width"), 1) / 2))
    for v in kids(d, "via"):
        joints.setdefault(name(v), []).append((None, None, Point(f(kid(v, "at"), 1), f(kid(v, "at"), 2)).buffer(f(kid(v, "size"), 1) / 2)))
    for z in kids(d, "zone"):
        for p in kids(z, "filled_polygon"):
            lay.setdefault(name(z), {}).setdefault(val(kid(p, "layer")), []).append(Polygon([(f(q, 1), f(q, 2)) for q in kids(kid(p, "pts"), "xy")]).buffer(0))
    for fp in kids(d, "footprint"):
        q = kid(fp, "at")
        ref = [val(p, 2) for p in kids(fp, "property") if val(p, 1) == "Reference"][0]
        a = math.radians(f(q, 3)) if len(q) > 3 else 0.0
        for p in kids(fp, "pad"):
            t = kid(p, "at")
            x, y, turn = f(t, 1), f(t, 2), f(t, 3) if len(t) > 3 else 0.0
            w, h = f(kid(p, "size"), 1), f(kid(p, "size"), 2)
            g = translate(rotate(box(-w / 2, -h / 2, w / 2, h / 2), -turn, origin=(0, 0)), f(q, 1) + x * math.cos(a) + y * math.sin(a), f(q, 2) - x * math.sin(a) + y * math.cos(a))
            on = {val(kid(p, "layers"), i) for i in range(1, len(kid(p, "layers")))}
            on = None if "*.Cu" in on else {k for k in on if k.endswith(".Cu")}
            if on is None or on:
                joints.setdefault(name(p), []).append(("%s.%s" % (ref, val(p, 1)), on, g))
    return lay, joints


def widest(lay, joints, sources, load, upto=3.0):
    """The widest strip that gets from a source's pad to a pad of the load, through tracks, pours and vias. A pad or a via is a joint: a strip reaches it that touches its edge."""
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    layers = set(lay) | {k for j in joints for k in (j[1] or ())} | {"F.Cu", "B.Cu"}
    whole = {k: unary_union(lay.get(k, []) + [g for _n, on, g in joints if on is None or k in on]) for k in layers}
    pads = {k: g for k, g in enumerate(j[2] for j in joints)}
    want = [k for k, j in enumerate(joints) if j[0] and load in (j[0], j[0].split(".")[0]) and j[0] not in sources]
    root = [k for k, j in enumerate(joints) if j[0] in sources]
    if not want or not root:
        return None

    def joined(w):
        up = {}

        def find(q):
            while up.setdefault(q, q) != q:
                q = up[q]
            return q
        for layer, g in whole.items():
            half = w / 4 if layer in ("F.Cu", "B.Cu") else w / 2          # 35 um outside, 15 inside: half the width carries the same
            e = g.buffer(-half + 1e-6)
            parts = [q for q in (e.geoms if e.geom_type == "MultiPolygon" else [e]) if not q.is_empty]
            tree = STRtree(parts) if parts else None
            for k, j in enumerate(joints):
                if tree is not None and (j[1] is None or layer in j[1]):
                    for i in tree.query(pads[k], predicate="dwithin", distance=half + 0.01):
                        up[find((layer, int(i)))] = find(k)
        return {find(k) for k in want} & {find(k) for k in root}
    lo, hi = 0.0, upto
    if joined(upto):
        return upto
    while hi - lo > 0.02:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if joined(mid) else (lo, mid)
    return lo


def _way(job):
    path, net, src, load, amps = job
    lay, joints = _way.read.setdefault(path, None) or _way.read.update({path: copper(path)}) or _way.read[path]
    side = lambda g: min(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]) if g.area else 0.0          # noqa: E731
    pin = lambda ok: sum(side(j[2]) for j in joints.get(net, []) if j[0] and ok(j[0]))                       # noqa: E731
    return net, load, amps, widest(lay.get(net, {}), joints.get(net, []), src, load), 2 * min(pin(lambda q: q in src), pin(lambda q: load in (q, q.split(".")[0]) and q not in src) or 9)


_way.read = {}


def ways(path, talk=True, table=None):
    """Every way of WAYS on this board, and no heavy net left out."""
    import concurrent.futures
    table = table or WAYS[os.path.basename(path)]
    _lay, joints = copper(path)
    bad = 0
    for net, js in sorted(joints.items()):
        heavy = sorted({j[0].split(".")[0] for j in js if j[0] and (j[0].split(".")[0].rstrip("0123456789") in ("L", "FB", "F") or j[0].split(".")[0] in ("Q1", "D2", "D6", "R102"))})
        if heavy and net not in table and net not in ("GND", "") and not net.startswith(NO_POWER.get(os.path.basename(path), ())) and "DroneSAR-D" in path:
            print("  NOT LISTED %s, at %s: give its current in WAYS or a reason in NO_POWER" % (net, " ".join(heavy)))
            bad += 1
    jobs = [(path, net, src, load, amps) for net, (src, loads) in table.items() for load, amps in loads.items()]
    with concurrent.futures.ProcessPoolExecutor(6) as ex:
        for net, load, amps, w, pin in ex.map(_way, jobs):
            want = max(PIECE, min(0.5 * amps, 0.9 * pin))               # a way need not be wider than the pins at its ends: those are the maker's
            fault = w is None or w < want - 0.011
            bad += fault
            if talk or fault:
                print("  %-6s %-9s to %-5s %.2f A: %s (%.2f asked)" % ("THIN" if fault else "", net, load, amps, "no way found" if w is None else "%.2f mm%s" % (w, " or more" if w >= 3 else ""), want))
    print("%s: %d ways, %d too thin or missing" % (os.path.basename(path), len(jobs), bad))
    return bad


def prove():
    """A notch across the widest region of each board, all but 0.2 mm: found?"""
    missed = 0
    for path in BOARDS:
        net, layer, g, pts = max((r for r in read(path) if len(r[3]) > 5 and r[2].area < 500), key=lambda r: r[2].area)
        xs = sorted(p.x for p in pts)
        x = (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2
        cut = g.intersection(box(x - 0.1, -1e3, x + 0.1, 1e3))
        lo, hi = cut.bounds[1], cut.bounds[3]
        g2 = g.difference(box(x - 0.1, lo - 1, x + 0.1, hi - 0.2))
        g2 = max(g2.geoms, key=lambda q: q.area) if g2.geom_type == "MultiPolygon" else g2
        n = check(path, False, [(net, layer, g2, pts)])
        print("%s  %s %s on %s cut to 0.2 mm" % ("found " if n else "MISSED", os.path.basename(path), net, layer))
        missed += not n
    global copper
    whole, path = copper, BOARDS[1]
    table = {k: v for k, v in WAYS[os.path.basename(path)].items() if k in ("GNSS_VCC", "VIN_F")}

    def cut(q):                                                         # the GNSS supply's pour, all but 0.05 mm of it, between the diode and the jack
        lay, joints = whole(q)
        a, b = (next(g for n, _on, g in joints["GNSS_VCC"] if n == k).centroid for k in ("D6.1", "J5.1"))
        tall = abs(a.y - b.y) > abs(a.x - b.x)
        m = (a.y + b.y) / 2 if tall else (a.x + b.x) / 2
        for layer, v in lay["GNSS_VCC"].items():
            for k, g in enumerate(v):
                x0, y0, x1, y1 = g.bounds
                v[k] = g.difference(box(x0 - 1, m - 0.1, x1 - 0.05, m + 0.1) if tall else box(m - 0.1, y0 - 1, m + 0.1, y1 - 0.05))
        return lay, joints
    import contextlib
    import io
    for text, fn, want in (("the GNSS supply's pour cut to 0.05 mm", cut, "THIN   GNSS_VCC"), ("a table that has forgotten the battery's nets", whole, "NOT LISTED VBAT,")):
        copper, out = fn, io.StringIO()
        with contextlib.redirect_stdout(out):
            ways(path, False, table)
        ok = want in out.getvalue()
        print("%s  %s" % ("found " if ok else "MISSED", text))
        missed += not ok
    copper = whole
    keep = WAYS["DroneSAR-C.kicad_pcb"]["5V_PA"]
    WAYS["DroneSAR-C.kicad_pcb"]["5V_PA"] = (keep[0], {"U12.18": 0.7})  # as it stood until 2026-12-26
    ok = any(s.startswith("5V_PA:") for s in amps(BOARDS[0])[1])
    WAYS["DroneSAR-C.kicad_pcb"]["5V_PA"] = keep
    ok = ok and not amps(BOARDS[0])[1]
    print("%s  a table with less than the circuit's own current" % ("found " if ok else "MISSED"))
    missed += not ok
    return missed


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(1 if (prove() if a == ["prove"] else sum([check(p) + ways(p) for p in (a or BOARDS)])) else 0)
