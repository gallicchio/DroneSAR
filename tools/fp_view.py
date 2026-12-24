#!/usr/bin/env python3
"""Draw footprints straight from their files, to compare by eye with the makers' drawings.

    python tools/fp_view.py out.png a.kicad_mod b.kicad_mod ...        (needs matplotlib)

Copper brown, holes white, mask green and paste blue where a pad is only that; top view, y down, millimetres.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                         # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle               # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sexp                                                             # noqa: E402


def words(node):
    """A node's own atoms after its name, as strings."""
    out = []
    for v in node[1:]:
        while isinstance(v, tuple):
            v = v[-1]
        if isinstance(v, str):
            out.append(v.strip('"'))
    return out


def nums(node, n=2):
    return [float(v) for v in words(node)[:n]]


def draw(a, path):
    t = sexp.parse(open(path).read())[0]
    for p in sexp.kids(t, "pad"):
        num, kind, shape = (words(p) + ["", "", ""])[:3] if len(words(p)) > 2 else [""] + words(p)[:2]
        (x, y), (w, h) = nums(sexp.kid(p, "at")), nums(sexp.kid(p, "size"))
        lay = " ".join(words(sexp.kid(p, "layers")))
        if shape == "custom":
            poly = sexp.kids(sexp.kid(p, "primitives"), "gr_poly")[0]
            a.add_patch(Polygon([nums(q) for q in sexp.kids(sexp.kid(poly, "pts"), "xy")], fc="#d98b6a", ec="k", lw=.6))
        elif kind == "thru_hole":
            a.add_patch(Circle((x, y), w / 2, fc="#c9a94a", ec="k", lw=.5))
            a.add_patch(Circle((x, y), nums(sexp.kid(p, "drill"), 1)[0] / 2, fc="w", ec="k", lw=.5))
        elif "Cu" in lay:
            a.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="#d98b6a", ec="k", lw=.6))
        else:
            a.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="none", ec="b" if "Paste" in lay else "g", lw=1, ls="--"))
        if num and (kind != "thru_hole" or w > 1):
            a.text(x, y, num, ha="center", va="center", fontsize=9, zorder=9)
    for l in sexp.kids(t, "fp_line"):
        s, e = nums(sexp.kid(l, "start")), nums(sexp.kid(l, "end"))
        a.plot([s[0], e[0]], [s[1], e[1]], color="0.5", lw=.7)
    for c in sexp.kids(t, "fp_circle"):
        a.plot(*nums(sexp.kid(c, "center")), "k.", ms=5)
    a.set_aspect("equal")
    a.autoscale_view()
    a.invert_yaxis()
    a.set_title(os.path.basename(path)[:-10], fontsize=8)


def main():
    out, files = sys.argv[1], sys.argv[2:]
    cols = min(3, len(files))
    rows = -(-len(files) // cols)
    fig, ax = plt.subplots(rows, cols, figsize=(4.4 * cols, 4.4 * rows), squeeze=False)
    for a, f in zip(ax.flat, files):
        draw(a, f)
    plt.tight_layout()
    plt.savefig(out, dpi=75)


if __name__ == "__main__":
    main()
