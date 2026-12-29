#!/usr/bin/env python3
"""The RF gates of the shared list that no script of the head asked until 2026-12-26 (ai-pcb-design, guide/verification/gates.md, by its numbers), measured on the filled board.

    ~/.local/micromamba/envs/em/bin/python tools/rf_gates.py [--planted]        5 s; --planted: nine faults in copies in memory, each must be found. Exit 1 on a fault

21  every exposed pad has its ground holes: as many as HOLES says, its footprint's own ones counted.
24  no RF net is much longer than the shortest tree through its pads: 1.5 times, or 10 mm.
26  every supply pin of an RF chip has a capacitor to ground close by, edge to edge.   28  every choke has its small capacitor at its cold end
    (its own resonance: head/docs/GATES.md).
30  no place of a ground pour is far from a ground via: 1.8 mm within 10 mm of an RF line (a fourteenth of a wave), 4 mm elsewhere (a sixth). Where the board has no room for one, a
    share is allowed, and the farthest is bounded.
32  the ground vias along each RF line, counted. The guide asks 1.5 a millimetre; this board's lines were drawn for one every 2.4 mm on each side, and FENCE is the least that gives.
33  the baseband and the tuning voltage have ground, whole, on the next copper layer above or below.
36  (from the field solve of 2026-12-28) no pad on an RF line is a much larger plate over the ground below it than a line of its length would be: PAD_C,
    or it is in PAD_OK with its reason. The harmonic filter's lands were 0.35 pF over In1 where its data sheet's board gives 0.12; In1 is open under them since.
Its sisters: tools/ground_check.py (22, 27, 32's gaps and planes), sim/as_laid.py (25), sim/level_plan.py (31), sim/can_modes.py (29's cavities), tools/plotted.py (34).
"""
import collections
import math
import os
import re
import sys

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "head", "gen"), os.path.join(ROOT, "sim", "em_lib"), HERE]
import board_geom                                                       # noqa: E402
import circuit                                                          # noqa: E402

LAYERS = board_geom.CU
HOLES = {"U1": 9, "U2": 9, "U4": 3, "U11": 9, "U12": 25, "U13": 9, "U21": 3, "U22": 9, "U23": 4, "U24": 4, "U31": 3, "U32": 9, "U33": 4, "U34": 4, "U41": 9, "U42": 9, "U43": 4}
#                                                         ground holes in each exposed pad, by its data sheet's drawing or what its size holds; a chip with such a pad that is not here is a fault
RATIO, EXTRA = 1.5, 10.0                                # gate 24
PIN_C, COLD_C = 1.25, 0.5                               # mm, edge to edge: a supply pin's capacitor, a choke's
RF_CHIPS = ("U1", "U2", "U4", "U11", "U12", "U13", "U21", "U31", "U22", "U32")
CHOKES = ("L401", "L2101", "L3101")
NEAR, NEAR_MAX, FAR_MAX = 10.0, 1.8, 4.0                # gate 30
ROOM, ROOM_FAR, WORST = 0.075, 0.03, 6.5                # the share of a layer's pour that may lie farther, near RF and elsewhere; mm, the farthest of all but the corners
CORNER = 8.0                                            # mm: in the board's four corners stand the screws, and no via under their heads
FENCE, FENCE_WIDE, RUN = 0.5, 1.6, 5.5                  # vias a millimetre, within so many mm, on lines longer than this
QUIET = r"A[23][34]_.*|[IQ][12](P|N|_HI|_LO)|VTUNE|LF_.*|CP|MON_TUNE"
PAD_C = 0.05                                            # pF more than a line: alone it returns 27 dB at 5.8 GHz
BENEATH = 0.97                                          # of an opening's area that must be ground on the layer below it
FRAME = 0.5                                             # mm from a hand-soldered frame's land to a via that is not ground (head/gen/copper.py, signals_only)
PAD_OK = {}                                             # "REF.PIN": why it may
COVER, OWN = 0.95, 0.35                                 # of a line's area; mm of opening round its own via's or pin's copper


def seg(t):
    return LineString([(t[2], t[3]), (t[4], t[5])])


def check(I, c, say=print):
    faults = []
    RF = set(circuit.rf_nets(c))
    pads = collections.defaultdict(list)
    for p in I["pads"]:
        pads[p[2]].append(p)
    vias = [v for v in I["vias"] if v[4] == "GND"]
    holes = [Point(v[0], v[1]) for v in vias] + [p[4].centroid for p in I["pads"] if p[2] == "GND" and p[5]]
    # 21
    got = []
    with_pad = {r for r, p in c.parts.items() if r[0] == "U" and re.search(r"EP|QFN|DFN", p.type.footprint)}
    if with_pad != set(HOLES):
        faults.append("21: the table of exposed pads and the circuit differ: %s" % ", ".join(sorted(with_pad ^ set(HOLES))))
    for r in sorted(with_pad & set(HOLES), key=lambda r: int(r[1:])):
        ep = max((p[4] for p in pads["GND"] if p[0] == r and not p[5]), key=lambda g: g.area)
        n = sum(ep.buffer(0.01).contains(h) for h in holes)
        got.append("%s %d" % (r, n))
        if n < HOLES[r]:
            faults.append("21: %s's exposed pad of %.1f mm2 has %d ground holes, not %d" % (r, ep.area, n, HOLES[r]))
    say("21 exposed pads, ground holes: " + ", ".join(got))
    # 24
    laid = collections.defaultdict(float)
    for t in I["tracks"]:
        laid[t[1]] += math.hypot(t[4] - t[2], t[5] - t[3])
    rows = []
    for n in sorted(RF):
        left = [p[4].centroid for p in pads[n]]
        if len(left) < 2:
            continue
        tree, short = [left.pop(0)], 0.0
        while left:
            d, k = min((min(a.distance(b) for a in tree), i) for i, b in enumerate(left))
            short += d
            tree.append(left.pop(k))
        rows.append((laid[n] / max(short, 0.1), n, laid[n], short))
        if laid[n] > RATIO * short + 1.0 or laid[n] > short + EXTRA:
            faults.append("24: %s is %.1f mm where %.1f would do" % (n, laid[n], short))
    say("24 RF nets against the shortest tree: " + ", ".join("%s %.1f for %.1f mm" % r[1:] for r in sorted((r for r in rows if r[2] > 3), reverse=True)[:4]))

    # 26, 28
    def nearest(ref, num, net):
        me = [p[4] for p in pads[net] if p[0] == ref and p[1] == num]
        return min(((m.distance(p[4]), p[0]) for m in me for p in pads[net] if p[0][0] == "C" and "GND" in c.parts[p[0]].net.values()), default=(99.0, "none"))
    supplies = set(c.rails) | {"PA_V1"}
    far = []
    for r in RF_CHIPS:
        for num, net in c.parts[r].net.items():
            if net in supplies and net != "GND":
                d, cap = nearest(r, num, net)
                far.append((d, "%s.%s %s %.2f mm" % (r, num, cap, d)))
                if d > PIN_C:
                    faults.append("26: %s.%s (%s) is %.2f mm from its nearest capacitor, %s" % (r, num, net, d, cap))
    say("26 RF chips' supply pins, %d; farthest from a capacitor: %s" % (len(far), ", ".join(t for _, t in sorted(far, reverse=True)[:3])))
    cold = []
    for r in CHOKES:
        num, net = next((k, v) for k, v in c.parts[r].net.items() if v in c.rails)
        d, cap = nearest(r, num, net)
        cold.append("%s %s (%s) %.2f mm" % (r, cap, c.parts[cap].value if cap in c.parts else "?", d))
        if d > COLD_C or c.parts[cap].value != "100p":
            faults.append("28: %s's cold end: the nearest capacitor is %s at %.2f mm, and 100p is asked within %.1f" % (r, cap, d, COLD_C))
    say("28 chokes' cold ends: " + ", ".join(cold))
    # 30
    rf = unary_union([seg(t).buffer(t[6] / 2) for t in I["tracks"] if t[1] in RF] + [p[4] for n in RF for p in pads[n]])
    ox, oy = min(f[2].bounds[0] for f in I["fills"]), min(f[2].bounds[1] for f in I["fills"])
    ex, ey = max(f[2].bounds[2] for f in I["fills"]), max(f[2].bounds[3] for f in I["fills"])
    X, Y = np.meshgrid(np.arange(ox + 0.1, ex, 0.3), np.arange(oy + 0.1, ey, 0.3))
    P = shapely.points(X.ravel(), Y.ravel())
    tree = shapely.STRtree(holes)
    _, d = tree.query_nearest(P, return_distance=True, all_matches=False)
    shapely.prepare(rf)
    near = shapely.distance(rf, P) < NEAR
    x, y = X.ravel(), Y.ravel()
    corner = np.hypot(np.minimum(x - ox, ex - x), np.minimum(y - oy, ey - y)) < CORNER
    line = []
    for L in LAYERS:
        g = unary_union([f[2] for f in I["fills"] if f[0] == L and f[1] == "GND"])
        shapely.prepare(g)
        on = shapely.contains(g, P)
        a, b = (d[on & near] > NEAR_MAX).mean(), (d[on & ~near] > FAR_MAX).mean() if (on & ~near).any() else 0.0
        most = d[on & ~corner].max()
        line.append("%s %.1f %% and %.1f %%, most %.1f mm" % (L[:-3], 100 * a, 100 * b, most))
        if a > ROOM or b > ROOM_FAR or most > WORST:
            faults.append("30: %s: %.1f %% of the ground near RF is over %.1f mm from a via, %.1f %% elsewhere over %.1f, the farthest %.1f" % (L, 100 * a, NEAR_MAX, 100 * b, FAR_MAX, most))
    say("30 ground farther from a via than allowed, near RF and elsewhere: " + "; ".join(line))
    # 32
    V, dens = shapely.points([(h.x, h.y) for h in holes]), []
    for n in RF:
        if laid[n] > RUN:
            l = unary_union([seg(t) for t in I["tracks"] if t[1] == n])
            dens.append(((shapely.distance(l, V) < FENCE_WIDE).sum() / laid[n], n))
            if dens[-1][0] < FENCE:
                faults.append("32: %s has %.2f ground vias a millimetre beside it" % (n, dens[-1][0]))
    say("32 ground vias a millimetre of line, the fewest: " + ", ".join("%s %.2f" % (n, v) for v, n in sorted(dens)[:4]))
    # 33
    G = {L: unary_union([f[2] for f in I["fills"] if f[0] == L and f[1] == "GND"] + [Point(v[0], v[1]).buffer(v[2] / 2) for v in vias]) for L in LAYERS}
    worst = []
    for n in sorted({t[1] for t in I["tracks"] if t[1] and re.fullmatch(QUIET, t[1])}):
        for L in LAYERS:
            ts = [seg(t).buffer(t[6] / 2, cap_style="flat") for t in I["tracks"] if t[1] == n and t[0] == L]
            if not ts:
                continue
            u, k = unary_union(ts), LAYERS.index(L)
            if 0 < k < len(LAYERS) - 1:                 # an inner run ends at its own vias and plated pins, and every plane is open round those
                u = u.difference(unary_union([p[4].buffer(OWN) for p in pads[n] if p[5]] + [Point(v[0], v[1]).buffer(v[2] / 2 + OWN) for v in I["vias"] if v[4] == n]))
            f, by = max((u.intersection(G[M]).area / u.area, M) for M in [LAYERS[j] for j in (k - 1, k + 1) if 0 <= j < len(LAYERS)])
            worst.append((f, "%s on %s %.0f %%" % (n, L[:-3], 100 * f)))
            if f < COVER and u.area * (1 - f) > 0.05:
                faults.append("33: %s on %s has ground beside it on %s for %.0f %% only" % (n, L, by, 100 * f))
    say("33 baseband and tuning lines, %d runs; least ground next to one: %s" % (len(worst), ", ".join(t for _, t in sorted(worst)[:4])))
    # 36
    import stack
    h = next(t_ for _, k_, t_ in stack.STACKUP if k_ == "prepreg")
    plate = 8.854e-3 * stack.ER["prepreg"] / h          # pF for a mm2, pad to plane
    line_c = 1e9 * math.sqrt(stack.LINE_EEFF_AT[6e9]) / (stack.LINE_Z0 * 299792458.0)      # pF for a mm of the 50 ohm line
    under = {"F.Cu": G["In1.Cu"], "B.Cu": G["In4.Cu"]}
    wide = []
    for p in I["pads"]:
        if p[2] in RF and not p[5]:
            for L, g in under.items():
                if L in p[3]:
                    x0, y0, x1, y1 = p[4].bounds
                    more = plate * p[4].intersection(g).area - line_c * min(x1 - x0, y1 - y0)
                    wide.append((more, "%s.%s" % (p[0], p[1])))
                    if more > PAD_C and wide[-1][1] not in PAD_OK:
                        faults.append("36: %s on %s is %.2f pF more over the ground below than a line of its length: open the plane under it, or say in PAD_OK why not" % (
                            wide[-1][1], p[2], more))
    import rfplan
    from shapely.geometry import box
    beneath = []
    for name, b in rfplan.openings():                   # where In1 is open on purpose, In2 is what the copper above sees
        q = box(*b)
        beneath.append((q.intersection(G["In2.Cu"]).area / q.area, name))
        if beneath[-1][0] < BENEATH:
            faults.append("36: under the opening at %s In2 is ground for %.0f %% only" % (name, 100 * beneath[-1][0]))
    say("36 openings in In1 made on purpose: %d; ground on In2 under them, least: %s" % (len(beneath), ", ".join("%s %.0f %%" % (n, 100 * f) for f, n in sorted(beneath)[:3])))
    say("36 pads on RF lines as plates over the ground below, pF more than a line: %s; allowed with a reason: %s" % (
        ", ".join("%s %+.2f" % (r, m) for m, r in sorted(wide, reverse=True)[:4]), ", ".join(sorted(PAD_OK)) or "none"))
    # by hand
    lands = shapely.union_all([p[4] for p in I["pads"] if p[0] in ("SH1", "SH2", "SH3")])
    d = sorted((lands.distance(Point(v[0], v[1])) - v[2] / 2, v[4]) for v in I["vias"] if v[4] != "GND")
    say("by hand: the shield frames' lands: the nearest vias that are not ground stand %s from them" % ", ".join("%.2f mm (%s)" % x for x in d[:3]))
    faults += ["by hand: a via of %s stands %.2f mm from a shield frame's land, which is soldered by hand: %.1f is asked" % (n, x, FRAME) for x, n in d if x < FRAME]
    return faults


def planted(I, c):
    """[(what, a copy of the items with it)]"""
    out = []

    def with_(what, **kw):
        J = dict(I)
        J.update(kw)
        out.append((what, J))
    u22 = next(p[4] for p in I["pads"] if p[0] == "U22" and p[2] == "GND" and p[4].area > 3)
    with_("21", vias=[v for v in I["vias"] if not (v[4] == "GND" and u22.contains(Point(v[0], v[1])) and v[0] > u22.centroid.x - 0.2)])
    t = next(t for t in I["tracks"] if t[1] == "TX_V")
    with_("24", tracks=I["tracks"] + [(t[0], t[1], t[2], t[3], t[2] + 6, t[3], t[6]), (t[0], t[1], t[2] + 6, t[3], t[2], t[3], t[6])])

    def away(refs, d):
        return [p[:4] + (shapely.affinity.translate(p[4], d, 0),) + p[5:] if p[0] in refs else p for p in I["pads"]]
    with_("26", pads=away({"C1202"}, 3.0))
    with_("28", pads=away({"C2104"}, 2.0))
    b = [min(f[2].bounds[k] for f in I["fills"]) for k in (0, 1)]
    with_("30", vias=[v for v in I["vias"] if not (v[4] == "GND" and 45 < v[0] - b[0] < 60 and 1 < v[1] - b[1] < 14)])
    a = next(t for t in I["tracks"] if t[1] == "VTUNE")
    hole = LineString([(a[2], a[3]), (a[4], a[5])]).buffer(1.0)
    k = LAYERS.index(a[0])
    beside = {LAYERS[j] for j in (k - 1, k + 1) if 0 <= j < len(LAYERS)}
    with_("33", fills=[(f[0], f[1], f[2].difference(hole)) if f[0] in beside else f for f in I["fills"]])
    land = next(p[4] for p in I["pads"] if p[0] == "FL2" and p[2] == "PA_F")
    with_("36", fills=I["fills"] + [("In1.Cu", "GND", land.buffer(0.1))])
    strip = land.buffer(0.3).intersection(LineString([(land.centroid.x - 2, land.centroid.y - 2), (land.centroid.x + 2, land.centroid.y + 2)]).buffer(0.15))
    with_("36", fills=[(f[0], f[1], f[2].difference(strip)) if f[0] == "In2.Cu" else f for f in I["fills"]])
    frame = next(p[4] for p in I["pads"] if p[0] == "SH2")
    v = next(v for v in I["vias"] if v[4] == "SCK_R")
    with_("by hand", vias=I["vias"] + [(frame.bounds[0] - 0.4, frame.centroid.y) + tuple(v[2:])])
    return out


def main():
    c = circuit.build()
    B = board_geom.Board(os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb"))
    faults = check(B.items, c)
    for f in faults:
        print("   FAULT " + f)
    print("rf gates: %d faults" % len(faults))
    unseen = 0
    if "--planted" in sys.argv:
        for what, J in planted(B.items, c):
            new = [f for f in check(J, c, say=lambda *_: None) if f.startswith(what + ":") and f not in faults]
            print("   planted at gate %s: %s" % (what, "found: " + new[0][4:] if new else "NOT FOUND"))
            unseen += not new
        print("planted: %d not found" % unseen)
    return 1 if faults or unseen else 0


if __name__ == "__main__":
    sys.exit(main())
