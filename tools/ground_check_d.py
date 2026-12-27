#!/usr/bin/env python3
"""The digitizer's ground, on the filled copper: what KiCad's rules do not ask. (tools/ground_check.py is the head's, built round its 50 ohm lines.)

    ~/.local/micromamba/envs/em/bin/python tools/ground_check_d.py [BOARD]          exits 1 on a fault

1. No ground copper stands alone: every filled piece on every layer has a ground via or a ground pad with a hole on it.
2. Every ground pad of a part has a ground via within REACH of its edge.
3. Beside every via by which a fast line changes sides stands a ground via within BESIDE: its return current changes from In1 to In4 there.
4. Under a fast line on the front lies In1, over one on the back In4: at least COVER of the line's length has solid ground there.
   (The head's serial clock and strobes run on In3 and are not among the fast: 8.3 MHz, gateware/README.md, with the FPGA's slow edges.)
5. The two ground planes are whole: one piece each, and no hole in them longer than SLOT that a fast line crosses.
6. On both outer faces nothing but ground lies within SCREW of a mounting hole's middle: a 7 mm washer, and half a millimetre for its play. Solder mask is no insulation under a screw.
   Inside the board nothing but ground lies within WALL of the hole's wall: a thread that cuts into the wall would join a plane to the screw, which is at ground.
   (Asked of the outer faces alone until 2026-12-26: the 3.3 V plane stood 0.21 mm off. BenchPower and BenchRF had it too.)

    ... ground_check_d.py prove          plants a line, a pad, a via, a pour and a plane beside the screws and sees that 6 finds each
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "head", "gen"), os.path.join(ROOT, "sim", "em_lib"), HERE]
import board_geom                                                       # noqa: E402
from shapely.geometry import LineString, Point, Polygon                 # noqa: E402
from shapely.ops import unary_union                                     # noqa: E402
from shapely.strtree import STRtree                                     # noqa: E402

FAST = re.compile(r"^(CLK(P|N|50[PN]|25)$|CK[AB]_|AD[AB]_|U2[12]_D|U2[12]_OR|ETH_[RT]X|PHY_|MDI|USB_[DJ]|FL_CLK)")
REACH, BESIDE, COVER, SLOT = 0.6, 2.0, 0.90, 5.0
SCREW = 4.0                                                             # mm, as digitizer/gen/dplace.py's
DRILL, WALL = 1.6, 0.45                                                 # mm: the hole's radius; the board asks 0.5
OUTER = {"F.Cu", "B.Cu"}
TIED = {"U21.47", "U21.48", "U22.47", "U22.48"}                         # static inputs of the converters, tied to their paddle by a short track
PLANE = {"F.Cu": "In1.Cu", "B.Cu": "In4.Cu"}


def screws(B):
    """What lies too near a mounting hole on an outer face."""
    holes = [p[4].centroid for p in B.items["pads"] if re.match(r"H\d+$", p[0])]
    out = [] if len(holes) == 4 else ["%d mounting holes found, not 4" % len(holes)]
    near = [("a line of " + t[1], t[1], {t[0]}, LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2)) for t in B.items["tracks"]] + \
           [("a via of " + v[4], v[4], OUTER, Point(v[0], v[1]).buffer(v[2] / 2)) for v in B.items["vias"]] + \
           [("%s.%s" % p[:2], p[2], set(p[3]), p[4]) for p in B.items["pads"] if not re.match(r"H\d+$", p[0])] + \
           [("a pour of " + net, net, {la}, g) for la, net, g in B.items["fills"]]
    for h in holes:
        for what, net, lays, g in near:
            if net != "GND" and any(la in OUTER or "*" in la for la in lays) and g.distance(h) < SCREW - 0.001:
                out.append("%s is %.2f mm from the middle of the screw hole at (%.1f, %.1f)" % (what, g.distance(h), h.x, h.y))
            elif net != "GND" and g.distance(h) < DRILL + WALL:
                out.append("%s, on %s, is %.2f mm from the wall of the screw hole at (%.1f, %.1f)" % (what, "/".join(sorted(lays)), g.distance(h) - DRILL, h.x, h.y))
    return out


def prove(path):
    B = board_geom.Board(path)
    if screws(B):
        print("the board itself has a fault: " + screws(B)[0])
        return 1
    h = [p[4].centroid for p in B.items["pads"] if re.match(r"H\d+$", p[0])]
    plant = [("tracks", ("B.Cu", "I1P", h[0].x + 3.9, h[0].y - 5, h[0].x + 3.9, h[0].y + 5, 0.15)), ("vias", (h[1].x - 4.1, h[1].y, 0.45, 0.25, "X", ("F.Cu", "B.Cu"))),
             ("pads", ("C1", "2", "X", ("F.Cu",), Point(h[2].x, h[2].y - 4.1).buffer(0.3), 0.0, "smd", (0, 0), 0)), ("fills", ("F.Cu", "V6", Point(h[3].x + 5, h[3].y).buffer(1.2))),
             ("fills", ("In2.Cu", "V6", Point(h[0].x, h[0].y).buffer(9).difference(Point(h[0].x, h[0].y).buffer(DRILL + 0.21))))]
    missed = 0
    for kind, item in plant:
        B.items[kind].append(item)
        hit = screws(B)
        B.items[kind].pop()
        missed += len(hit) != 1
        print("  %-7s %s" % (kind, "found: " + hit[0] if hit else "MISSED"))
    print("%d planted, %d missed" % (len(plant), missed))
    return 1 if missed else 0


def main():
    path = os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
    if sys.argv[1:] == ["prove"]:
        return prove(path)
    path = sys.argv[1] if len(sys.argv) > 1 else path
    B, bad = board_geom.Board(path), []
    gv = [Point(v[0], v[1]) for v in B.items["vias"] if v[4] == "GND"] + [p[4].centroid for p in B.items["pads"] if p[2] == "GND" and p[5]]
    gt = STRtree(gv)
    fills = collections.defaultdict(list)
    for layer, net, g in B.items["fills"]:
        if net == "GND":
            fills[layer] += [q for q in getattr(g, "geoms", [g])]
    n = 0
    legs = [p[4] for p in B.items["pads"] if p[2] == "GND" and p[5]]
    for layer, ps in sorted(fills.items()):
        for q in ps:
            n += 1
            if not any(q.buffer(0.02).contains(gv[k]) or q.distance(gv[k]) < 0.25 for k in gt.query(q.buffer(0.3))) and not any(q.intersects(s) for s in legs):
                c = q.representative_point()
                bad.append("ground copper joined to nothing: %s, %.2f mm2 at (%.2f, %.2f)" % (layer, q.area, c.x, c.y))
    pads = 0
    for p in B.items["pads"]:
        if p[2] != "GND" or p[5]:
            continue
        pads += 1
        d = min((p[4].distance(gv[k]) for k in gt.query(p[4].buffer(3))), default=9)
        if d > (2.0 if "%s.%s" % (p[0], p[1]) in TIED else REACH):
            bad.append("%s.%s: its nearest ground via is %.2f mm off" % (p[0], p[1], d))
    far, turns = [], 0
    for v in B.items["vias"]:
        if v[4] and FAST.search(v[4]):
            turns += 1
            q = Point(v[0], v[1])
            d = q.distance(gv[gt.nearest(q)])
            far.append((d, v[4], v[0], v[1]))
            if d > BESIDE:
                bad.append("%s changes sides at (%.2f, %.2f), %.2f mm from the nearest ground via" % (v[4], v[0], v[1], d))
    planes = {la: unary_union(fills[la]) for la in PLANE.values()}
    for la, g in planes.items():
        k = len(getattr(g, "geoms", [g]))
        if k > 1:
            bad.append("%s is in %d pieces" % (la, k))
    lines = collections.defaultdict(list)
    for t in B.items["tracks"]:
        if t[1] and FAST.search(t[1]) and t[0] in PLANE:
            lines[t[1], t[0]].append(LineString([(t[2], t[3]), (t[4], t[5])]))
        elif t[1] and FAST.search(t[1]):
            bad.append("%s runs on %s, beside the supplies, at (%.2f, %.2f)" % (t[1], t[0], t[2], t[3]))
    rows, worst = [], []
    ends = collections.defaultdict(list)                                # a line's own holes are open in both planes: not a fault of the ground
    for v in B.items["vias"]:
        ends[v[4]].append(Point(v[0], v[1]).buffer(0.55))
    for p in B.items["pads"]:
        if p[5]:
            ends[p[2]].append(p[4].buffer(0.35))
    for (net, la), ls in lines.items():
        u = unary_union(ls).difference(unary_union(ends[net]))
        off = u.difference(planes[PLANE[la]])
        if u.length < 0.5:
            continue
        rows.append((1 - off.length / u.length, net, la, u.length))
        for s in getattr(off, "geoms", [off]):
            if s.length > 0:
                worst.append((s.length, net, la, s.centroid.x, s.centroid.y))
        if rows[-1][0] < COVER:
            bad.append("%s on %s: ground under only %.0f %% of its %.1f mm" % (net, la, 100 * rows[-1][0], u.length))
    holes = []
    for la, g in planes.items():
        for q in getattr(g, "geoms", [g]):
            for h in q.interiors:
                r = Polygon(h)
                x0, y0, x1, y1 = r.bounds
                if max(x1 - x0, y1 - y0) > SLOT:
                    over = sorted({net for (net, l2), ls in lines.items() if PLANE[l2] == la and any(s.intersects(r.buffer(-0.3)) for s in ls)})
                    holes.append((max(x1 - x0, y1 - y0), la, (x0 + x1) / 2, (y0 + y1) / 2, over))
                    if over:
                        bad.append("%s has a hole of %.1f mm at (%.1f, %.1f) that these cross: %s" % (la, holes[-1][0], holes[-1][2], holes[-1][3], " ".join(over)))
    bad += screws(B)
    for b in bad:
        print("  FAULT " + b)
    print("ground check: %d pieces of ground, %d ground pads, %d changes of side by fast lines (farthest ground via %.2f mm, %s)" % (n, pads, turns, *(max(far)[:2] if far else (0, "none"))))
    print("   under the %d fast lines: least ground %.0f %% (%s); longest stretch without %.2f mm (%s on %s at (%.1f, %.1f))" %
          (len(rows), 100 * min(rows)[0], min(rows)[1], *(max(worst) if worst else (0, "", "", 0, 0))) if rows else "   no fast lines")
    print("   holes over %g mm in the planes: %s" % (SLOT, ", ".join("%.1f mm in %s at (%.1f, %.1f)" % h[:4] for h in sorted(holes, reverse=True)) or "none"))
    print("   %d faults" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
