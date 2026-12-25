#!/usr/bin/env python3
"""The narrowest place of every supply region: a net that hangs on a strip passes KiCad's rules and loses next to nothing in the resistor network.

    ~/.local/micromamba/envs/em/bin/python tools/neck_check.py [BOARD ...]      (default: both boards) exit 1 on a neck under its limit
    ... tools/neck_check.py prove                                               cuts a notch into a region of each board and sees that it is found

Found by a reviewer of the digitizer, 2026-12-25: its 1.1 V region was two rectangles that met beside a via, and the FPGA's whole core current went through 0.13 mm of
copper. KiCad's rule for it (min_connection) was 0, and sim/digitizer_supply_drop.py gave 11 mV of 20 allowed: a short strip has little resistance. A strip that is etched a little
too far has none at all.

Each region of a supply as KiCad filled it is made smaller from all sides until the vias and pads in it no longer hang together. The width at which two or more of them come off is the
neck. Limit: 0.5 mm, or 0.5 mm for each ampere in AMPS where that is more. A single via in a corner is let off down to 0.25 mm, and printed.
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


def neck(g, pts):
    """(width at which two or more points come off, where), (the same for one point alone); None where it holds to UPTO."""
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
                if len(groups[k]) > 1:
                    many = many or (w, a.x, a.y, len(groups[k]))
                else:
                    one = one or (w, a.x, a.y, 1)
        w += STEP
    return many, one


def check(path, talk=True, regions=None):
    bad = 0
    for net, layer, g, pts in sorted(regions or read(path), key=lambda r: (r[0], -r[2].area)):
        many, one = neck(g, pts)
        want = max(SMALL, 0.5 * AMPS.get(net, 0.0)) if g.area > BRANCH else SMALL
        fault = bool(many and many[0] < want - 1e-9) or bool(one and one[0] < LONE)
        bad += fault
        if talk and (fault or many or one):
            say = ["%.2f mm at (%.2f, %.2f), %d of %d points behind it" % (q[0], q[1], q[2], q[3], len(pts)) for q in (many, one) if q]
            print("  %-6s %-9s %-7s %6.1f mm2: %s%s" % ("NECK" if fault else "", net, layer, g.area, "; ".join(say), " (%.2f asked)" % want if fault else ""))
    print("%s: %d necks under their limit" % (os.path.basename(path), bad))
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
    return missed


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(1 if (prove() if a == ["prove"] else sum([check(p) for p in (a or BOARDS)])) else 0)
