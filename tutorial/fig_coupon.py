#!/usr/bin/env python3
"""How a line is measured through jacks that nobody knows: python3 tutorial/fig_coupon.py -> docs/images/xband/coupon.png, docs/slides/coupon.svg.
The board is xband/gen/board.py's own; the curves are the rehearsal's (xband/sim/rungs.py show: the four rungs solved whole, then the jacks taken out)."""
import os
import sys

import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

import diagram as G
import draw as D
import radar as R
from diagram import BITS, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

ROOT = os.path.dirname(R.HERE)
sys.path.insert(0, os.path.join(ROOT, "xband", "gen"))
sys.path.insert(0, os.path.join(ROOT, "xband", "measure"))
import board as XB                                                      # noqa: E402
import coupon as XC                                                     # noqa: E402
import trl                                                              # noqa: E402

OUT = os.path.join(ROOT, "docs", "images", "xband")
JACK, COPPER, EDGE = "#d9b25f", "#eef3ef", "#8d9a93"


def chain(ax, x, y, items, h=5.6):
    """Boxes that touch, left to right: [(text, width, colour)]. Returns the right end."""
    for s, w, c in items:
        ax.add_patch(FancyBboxPatch((x + 0.25, y - h / 2), w - 0.5, h, boxstyle="round,pad=0,rounding_size=0.9", fc=G.TINT.get(c, "#f8efd9"), ec=c, lw=1.6, zorder=3))
        ax.text(x + w / 2, y - 0.1, s, ha="center", va="center", fontsize=11, weight="semibold", color=INK, zorder=4)
        x += w
    return x


def main():
    fig, ax = G.canvas()
    G.head(fig, "Measuring a line through plugs that nobody knows", "Two lengths of the same line between the same jacks: what differs between them is line alone. The coupon for the 10 GHz radar", x=0.045,
           foot="DroneSAR \u00b7 the coupon's four lines solved in 3D, computed, not measured")
    # ---- the board
    s, x0, y0 = 0.80, 12.5, 24.0
    at = lambda x, y: (x0 + s * x, y0 + s * y)                          # noqa: E731
    ax.add_patch(Polygon([at(*q) for q in XB.OUTLINE], closed=True, fc=COPPER, ec=EDGE, lw=1.4, zorder=1))
    name = {"THRU": "thru", "REFLECT": "open end", "LINE": "+ 4.1 mm", "LONG": "+ 60 mm"}
    for n in XB.Y:
        ax.add_patch(Polygon([at(*q) for q in XB.signal(n)], closed=True, fc=SWEEP, ec=SWEEP, lw=1.6, zorder=3))
        for x in ([XC.HALF] if n in ("THRU", "REFLECT") else [XC.HALF, XB.W[n] - XC.HALF]):
            a, b = at(x, XB.Y[n] - 3.4), at(x, XB.Y[n] + 3.4)
            ax.plot([a[0], b[0]], [a[1], b[1]], color=ECHO, lw=1.5, ls=(0, (2, 1.4)), zorder=4)
        xm = {"LONG": 40.0, "LINE": 12.05}.get(n, 10.0)
        ax.text(*at(xm, XB.Y[n] - 5.2), name[n], ha="center", va="center", fontsize=9.5, color=INK, zorder=5)
    for _, n, x, y, t in XB.jacks():
        u = 1 if t else -1
        for a, b, h in ((0.0, 1.65, 6.3), (1.65, 9.5, 4.6)):
            p, q = at(x + u * a, y - h / 2), at(x + u * b, y + h / 2)
            ax.add_patch(Rectangle((min(p[0], q[0]), p[1]), abs(q[0] - p[0]), q[1] - p[1], fc=JACK, ec="#a98536", lw=0.8, zorder=2))
    G.note(ax, 50.0, 57.5, "Orange: 10 mm in from each jack.\nUp to there all seven ends are alike,\njack, solder and line.", ha="left", size=10)
    # ---- the sum
    X = 92.0
    G.note(ax, X, 73.5, "What the analyzer sees of the long line, and of the short", ha="left", size=10.5, colour=INK, weight="semibold")
    e = chain(ax, X, 67.5, [("jack A", 13, JACK), ("60 mm of line", 24, SWEEP), ("jack B", 13, JACK)])
    G.note(ax, e + 1.5, 67.5, "= M", ha="left", size=12, colour=INK)
    chain(ax, X, 60.5, [("jack A", 13, JACK)])
    chain(ax, X + 37, 60.5, [("jack B", 13, JACK)])
    ax.plot([X + 13, X + 37], [60.5, 60.5], color=SOFT, lw=1.2, ls=(0, (2, 2)), zorder=2)
    G.note(ax, X + 25, 62.0, "nothing between", size=9)
    G.note(ax, e + 1.5, 60.5, "= T", ha="left", size=12, colour=INK)
    G.note(ax, X, 53.5, "Undo the short one, and jack B is gone; jack A stands on both sides", ha="left", size=10.5, colour=INK, weight="semibold")
    e = chain(ax, X, 47.5, [("jack A", 13, JACK), ("60 mm of line", 24, SWEEP), ("A undone", 13, JACK)])
    G.note(ax, e + 1.5, 47.5, "= M T$^{-1}$", ha="left", size=12, colour=INK)
    G.note(ax, X, 39.6, "Between a thing and its undoing a matrix keeps its eigenvalues.\nThose of M T$^{-1}$ are the line's: what 60 mm take from a wave,\nand how far they turn it. No jack is left in them.", ha="left", size=10)
    # ---- what comes of it
    d, r = trl.read(os.path.join(ROOT, "xband", "build", "rehearsal")), np.load(os.path.join(ROOT, "xband", "sim", "results", "rehearsal.npz"))
    f = d["f"]
    m = (f >= 2.0) & (f <= 18.0)
    p = fig.add_axes((0.632, 0.125, 0.335, 0.225))
    raw = (abs(d["thru"][:, 1, 0]), abs(d["long"][:, 1, 0]))
    p.plot(f[m], (20 * np.log10(raw[0] / raw[1]) / trl.D_LONG * 10)[m], color=JACK, lw=2.0)
    p.plot(f[m], r["db_mm"][m] * 10, color=SWEEP, lw=2.6)
    p.set(xlim=(2, 18), ylim=(0, 0.6), xlabel="GHz")
    p.set_title("lost in 10 mm of line, dB: 0.30 put in at every frequency", fontsize=10, loc="left", color=INK)
    p.spines[["top", "right"]].set_visible(False)
    p.grid(color="#e6e8ea", lw=0.8), p.set_axisbelow(True)
    i = np.argmin(abs(f - 15.0))
    p.text(3.0, 0.55, "one simply taken from the other", color="#96732a", fontsize=9.5, va="top")
    p.text(3.0, 0.45, "the jacks taken out", color=SWEEP, fontsize=9.5, va="top", weight="semibold")
    G.note(ax, 6.0, 13.0, "The open end is the \"reflect\": it finds the jacks themselves, which the loss does not need.\nThe same three pieces, thru, reflect and line, take the cables out of a cryostat's wiring:\nat the cold end of a dilution refrigerator, Ranzani and others, 2013.", ha="left", size=10)
    G.save(fig, "coupon", OUT)
    return i


if __name__ == "__main__":
    main()
