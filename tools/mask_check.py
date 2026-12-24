#!/usr/bin/env python3
"""The strip of solder mask between two openings, for every pair of neighbouring pads: is there one, and will the fab keep it?

    ~/.local/micromamba/envs/em/bin/python tools/mask_check.py [BOARD] [--least 0.10] [-v]

JLCPCB opens the mask one to one with the pads and keeps a strip ("dam", "bridge") only where it is 0.10 mm wide or more (green,
1 oz; their capability page as read for ai-pcb-design, guide/manufacturing, 2026-12). A narrower strip is left out, and the two
pads then stand in one opening: on a fine-pitch part nothing holds the solder apart. KiCad's own rule check does not ask this
unless the board sets a least width, and this board's footprints enlarge some openings by a margin of their own.

An opening is the pad's shape grown by its own solder_mask_margin, or the footprint's, or the board's pad_to_mask_clearance.
Reported: every pair of openings of different pads nearer than --least (a fault if the two pads are of different nets: one
opening over two nets; a note if they are of the same net), and the narrowest strips of all, with the parts they belong to.
Exit 1 on a fault. What it does not see: openings drawn on the mask layer by hand (none on this board: it says how many
graphic items the mask layers hold), and vias, which are covered here.

It asks one thing of the paste layer too: a part that the assembler does not place (marked not fitted, or left out of the
position file because it is soldered by hand) has no paste on its lands. Paste reflowed with no part on it is a dome: across the
two lands of an unfitted 0402 it can bridge, and on an edge jack's lands it keeps the board out of the jack's slot.
"""
import argparse
import collections
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "head", "gen"), os.path.join(HERE, "..", "sim", "em_lib")]
import board_frame                                                                                         # noqa: E402
import board_geom as G                                                                                     # noqa: E402
from sexp import kids, kid, val, head                                                                      # noqa: E402
from shapely import affinity                                                                               # noqa: E402
from shapely.geometry import LineString, Point, Polygon                                                    # noqa: E402
from shapely.strtree import STRtree                                                                        # noqa: E402


def openings(path):
    """[(side, ref, pad, net, polygon, margin)] and the count of graphic items on the mask layers."""
    root = board_frame.parse(path)[0]
    setup = kid(root, "setup")
    board_margin = float(val(kid(setup, "pad_to_mask_clearance"))) if setup and kid(setup, "pad_to_mask_clearance") else 0.0
    out, drawn = [], 0
    for n in root[1:]:
        if not isinstance(n, list):
            continue
        if head(n) in ("gr_poly", "gr_rect", "gr_circle", "gr_line", "gr_arc") and kid(n, "layer") and "Mask" in val(kid(n, "layer")):
            drawn += 1
        if head(n) != "footprint":
            continue
        X, Y = G._xy(kid(n, "at"))
        at = kid(n, "at")
        th = float(val(at, 3)) if len(at) > 3 else 0.0
        ref = next((val(p, 2) for p in kids(n, "property") if val(p, 1) == "Reference"), "")
        fp_margin = float(val(kid(n, "solder_mask_margin"))) if kid(n, "solder_mask_margin") else None
        for g in kids(n, "fp_poly") + kids(n, "fp_rect") + kids(n, "fp_circle"):
            if kid(g, "layer") and "Mask" in val(kid(g, "layer")):
                drawn += 1
        for p in kids(n, "pad"):
            ly = kid(p, "layers")
            names = [val(ly, i) for i in range(1, len(ly))]
            sides = [s for s, keys in (("top", ("F.Mask", "*.Mask")), ("bottom", ("B.Mask", "*.Mask"))) if any(k in names for k in keys)]
            if not sides:
                continue
            pat = kid(p, "at")
            px, py = float(val(pat, 1)), float(val(pat, 2))
            pr = float(val(pat, 3)) if len(pat) > 3 else 0.0
            sz = kid(p, "size")
            sx, sy = float(val(sz, 1)), float(val(sz, 2))
            rr = float(val(kid(p, "roundrect_rratio"))) if kid(p, "roundrect_rratio") else 0.0
            prims = []
            if kid(p, "primitives"):
                for g in kid(p, "primitives")[1:]:
                    if isinstance(g, list) and head(g) == "gr_poly":
                        xy = [G._xy(q) for q in kid(g, "pts")[1:] if isinstance(q, list) and head(q) == "xy"]
                        if len(xy) >= 3:
                            prims.append(Polygon(xy).buffer(0))
                    elif isinstance(g, list) and head(g) == "gr_circle":
                        c, e = G._xy(kid(g, "center")), G._xy(kid(g, "end"))
                        prims.append(Point(c).buffer(math.hypot(e[0] - c[0], e[1] - c[1]), 16))
                    elif isinstance(g, list) and head(g) == "gr_line":
                        s, e = G._xy(kid(g, "start")), G._xy(kid(g, "end"))
                        prims.append(LineString([s, e]).buffer(float(val(kid(g, "width"))) / 2, 8))
            shp = G._pad_shape(val(p, 3), sx, sy, rr, prims)
            shp = affinity.rotate(shp, -pr, origin=(0, 0))
            cx, cy = G._rot(px, py, th)
            shp = affinity.translate(shp, X + cx, Y + cy)
            m = float(val(kid(p, "solder_mask_margin"))) if kid(p, "solder_mask_margin") else (fp_margin if fp_margin is not None else board_margin)
            if m:
                shp = shp.buffer(m, join_style=2)
            net = val(kid(p, "net")) if kid(p, "net") else ""
            if isinstance(net, list):
                net = str(net)
            for s in sides:
                out.append((s, ref, val(p, 1), net, shp, m))
    return out, drawn


def pasted_and_unplaced(path):
    """[(ref, why, pads with paste)] for footprints the assembler does not place."""
    doc = board_frame.parse(path)[0]
    words = lambda node: [val(node, i) for i in range(1, len(node))] if node else []
    out = []
    for fp in kids(doc, "footprint"):
        ref = next((val(p, 2) for p in kids(fp, "property") if val(p) == "Reference"), "?")
        attr = words(kid(fp, "attr"))
        why = "not fitted" if "dnp" in attr else "soldered by hand" if "exclude_from_pos_files" in attr else None
        if why is None:
            continue
        n = sum(1 for p in kids(fp, "pad") if any(str(l).endswith(".Paste") for l in words(kid(p, "layers"))))
        if n:
            out.append((ref, why, n))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board", nargs="?", default=os.path.join(HERE, "..", "head", "hardware", "DroneSAR-C.kicad_pcb"))
    ap.add_argument("--least", type=float, default=0.10)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    ops, drawn = openings(a.board)
    if not ops:
        sys.exit("mask check: no openings read: nothing was measured")
    faults, notes, strips = [], [], []
    for side in ("top", "bottom"):
        L = [o for o in ops if o[0] == side]
        tree = STRtree([o[4] for o in L])
        for i, o in enumerate(L):
            for j in tree.query(o[4].buffer(0.3)):
                if j <= i:
                    continue
                q = L[j]
                if (o[1], o[2]) == (q[1], q[2]):
                    continue
                d = o[4].distance(q[4])
                if d >= 0.3:
                    continue
                c = o[4].centroid
                row = (d, side, "%s.%s %s" % (o[1], o[2], o[3]), "%s.%s %s" % (q[1], q[2], q[3]), c.x, c.y)
                if d < a.least - 1e-9:
                    (faults if o[3] != q[3] else notes).append(row)
                elif o[3] != q[3]:
                    strips.append(row)
    strips.sort()
    by = collections.OrderedDict()
    for d, side, p, q, x, y in strips:
        by.setdefault((p.split(".")[0], q.split(".")[0]), (d, side, p, q, x, y))
    say = lambda r: "  %.3f mm  %-6s %-22s %-22s at (%.2f, %.2f)" % r
    for r in sorted(faults):
        print("FAULT no strip of mask will be kept:" + say(r))
    if a.v:
        for r in sorted(notes):
            print("note  one opening, one net:        " + say(r))
    print("narrowest strips between pads of different nets, one line a pair of parts:")
    for r in list(by.values())[:12 if not a.v else 40]:
        print(say(r))
    print("mask check: %d openings (%d with a margin of their own), %d drawn by hand; %d pairs under %.2f mm of different nets, "
          "%d of one net; the narrowest strip kept is %.3f mm"
          % (len(ops), sum(1 for o in ops if o[5]), drawn, len(faults), a.least, len(notes), strips[0][0] if strips else float("nan")))
    pasted = pasted_and_unplaced(a.board)
    for ref, why, n in pasted:
        print("FAULT paste where no part is placed: %s (%s) has paste on %d pads" % (ref, why, n))
    print("paste: %d parts that the assembler does not place have paste on their lands" % len(pasted))
    sys.exit(1 if faults or pasted else 0)


main()
