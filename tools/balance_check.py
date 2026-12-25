#!/usr/bin/env python3
"""Two gates of the shared guide (ai-pcb-design, guide/verification/gates.md, 16 and 20) that no other script here asks.

    ~/.local/micromamba/envs/em/bin/python tools/balance_check.py [BOARD ...]       both boards; exit 1 on a fault

Copper balance: the share of each layer that is copper, whole and by quarters. A board with much more copper on one side of its middle than on the other bows in the oven. The layers are
compared in pairs, outside with outside and so inward. Limits (ours; JLCPCB prints none): 25 points between the two of a pair, 40 between the quarters of one layer.
Net classes: every pattern of the project file binds at least one net of the board. A pattern that matches nothing is a rule that judges nothing.
"""
import fnmatch
import json
import os
import sys

from shapely.geometry import box
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import neck_check as N                                                  # noqa: E402

PAIRS, PAIR, QUARTER = (("F.Cu", "B.Cu"), ("In1.Cu", "In4.Cu"), ("In2.Cu", "In3.Cu")), 25.0, 40.0


def edge(path):
    d = N.parse(open(path, encoding="utf-8").read())[0]
    p = []
    for kind in ("gr_line", "gr_arc", "gr_rect"):
        for g in N.kids(d, kind):
            if N.val(N.kid(g, "layer")) == "Edge.Cuts":
                p += [(float(N.val(N.kid(g, k), 1)), float(N.val(N.kid(g, k), 2))) for k in ("start", "end")]
    return min(x for x, _y in p), min(y for _x, y in p), max(x for x, _y in p), max(y for _x, y in p)


def check(path):
    lay, joints = N.copper(path)
    x0, y0, x1, y1 = edge(path)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    quarters = [box(x0, y0, xm, ym), box(xm, y0, x1, ym), box(x0, ym, xm, y1), box(xm, ym, x1, y1)]
    bad, share = 0, {}
    print(os.path.basename(path))
    for layer in [k for pair in PAIRS for k in pair]:
        g = unary_union([s for v in lay.values() for s in v.get(layer, [])] + [s for v in joints.values() for _n, on, s in v if on is None or layer in on])
        part = [100 * g.intersection(q).area / q.area for q in quarters]
        share[layer] = sum(part) / 4
        fault = max(part) - min(part) > QUARTER
        bad += fault
        print("  %-6s %-7s %3.0f %% copper; by quarters (north-west, north-east, south-west, south-east as the file is drawn) %s" % ("UNEVEN" if fault else "", layer, share[layer], " ".join("%.0f" % p for p in part)))
    for a, b in PAIRS:
        if abs(share[a] - share[b]) > PAIR:
            bad += 1
            print("  UNEVEN %s against %s: %.0f points" % (a, b, abs(share[a] - share[b])))
    nets = {n for n in set(lay) | set(joints) if n}
    pats = json.load(open(path.replace(".kicad_pcb", ".kicad_pro"))).get("net_settings", {}).get("netclass_patterns") or []
    idle = [p["pattern"] for p in pats if not any(fnmatch.fnmatchcase(n, p["pattern"]) for n in nets)]
    bad += len(idle)
    print("  net classes: %d patterns, %d bind no net%s" % (len(pats), len(idle), ": " + " ".join(idle) if idle else ""))
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum([check(p) for p in (sys.argv[1:] or N.BOARDS)]) else 0)
