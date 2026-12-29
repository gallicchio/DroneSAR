#!/usr/bin/env python3
"""The head's copper as plain lists of points, for the pictures of the board: $EM tutorial/board_shapes.py  -> tutorial/build/head_shapes.json (2 s).
It reads the board's own file through sim/em_lib/board_geom.py, which needs shapely; the drawing (fig_board.py) then needs only matplotlib.
Every net is put in one of the classes that the circuit's diagram colours: what is sent, what comes back, their difference, the clock; the rest is 'other'. Ground is left out."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "sim", "em_lib"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import board_geom as G                                  # noqa: E402
from shapely.geometry import LineString, Point          # noqa: E402
from shapely.ops import unary_union                     # noqa: E402

PCB = os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
CLASS = (("sweep", r"VCO|BUF_(IN|OUT)|SYN(_J)?|LO(_?[12].*)?|TX_.*|PA_(IN|OUT|F)|ANT_[HV]|FIN.*|LNA4_.*"), ("cal", r"CAL_[ABCDPQ12]"), ("loop", r"CP|LF_.*|VTUNE"),
         ("echo", r"ANT_R[12]|RX[12]_.*|LNA[23]1_.*"), ("tone", r"[IQ][12].*|A[23][34]_.*"), ("clock", r"XO(_R)?|CLK.*|OSCIN.*"), ("supply", r"[0-9]V[0-9]*(_.*)?|V12F?|V6"))


def kind(net):
    for name, pat in CLASS:
        if re.fullmatch(pat, net) and not net.startswith("TX_SEL"):
            return name
    return "other"


def rings(g, tol=0.012):
    out = []
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        p = p.simplify(tol)
        out.append([[[round(x, 3), round(y, 3)] for x, y in r.coords] for r in [p.exterior] + list(p.interiors)])
    return out


def main():
    it = G.Board(PCB).items
    cu = {}

    def add(layer, net, g):
        if net and net != "GND":
            cu.setdefault((layer, kind(net)), []).append(g)
    for (l, net, xa, ya, xb, yb, w) in it["tracks"]:
        add(l, net, LineString([(xa, ya), (xb, yb)]).buffer(w / 2, 6) if (xa, ya) != (xb, yb) else Point(xa, ya).buffer(w / 2, 6))
    for (l, net, g) in it["fills"]:
        add(l, net, g)
    parts = {}
    for (ref, num, net, lays, shp, drill, ptype, c, th) in it["pads"]:
        for l in lays:
            add(l, net, shp)
        b = shp.bounds
        p = parts.setdefault(ref, dict(box=list(b), top="F.Cu" in lays, nets=set()))
        p["box"] = [min(p["box"][0], b[0]), min(p["box"][1], b[1]), max(p["box"][2], b[2]), max(p["box"][3], b[3])]
        p["nets"].add(net)
    for p in parts.values():
        p["nets"] = sorted(n for n in p["nets"] if n)
        p["box"] = [round(v, 3) for v in p["box"]]
    vias = [[round(x, 3), round(y, 3), round(s, 3), net == "GND"] for (x, y, s, d, net, lays) in it["vias"]]
    xs = [v for t in it["tracks"] for v in (t[2], t[4])] + [p["box"][k] for p in parts.values() for k in (0, 2)]
    ys = [v for t in it["tracks"] for v in (t[3], t[5])] + [p["box"][k] for p in parts.values() for k in (1, 3)]
    out = dict(copper={"%s %s" % k: rings(unary_union(v)) for k, v in cu.items()}, parts=parts, vias=vias, extent=[min(xs), min(ys), max(xs), max(ys)],
               lines={n: [[l, round(xa, 3), round(ya, 3), round(xb, 3), round(yb, 3), w] for (l, net, xa, ya, xb, yb, w) in it["tracks"] if net == n]
                      for n in sorted({t[1] for t in it["tracks"] if kind(t[1]) not in ("other", "supply")})})
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    f = os.path.join(HERE, "build", "head_shapes.json")
    json.dump(out, open(f, "w"))
    print("%s: %d parts, %d vias, %d kinds of copper, %.1f MB; extent %s" % (os.path.relpath(f, ROOT), len(parts), len(vias), len(out["copper"]), os.path.getsize(f) / 1e6, [round(v, 1) for v in out["extent"]]))
    for k in sorted(out["copper"]):
        print("   %-16s %4d pieces" % (k, len(out["copper"][k])))


if __name__ == "__main__":
    main()
