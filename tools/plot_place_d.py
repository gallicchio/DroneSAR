#!/usr/bin/env python3
"""The digitizer's placement as a picture, before there is a board: every outline and pad, and the straight lines of the nets asked for.

    python tools/plot_place_d.py OUT.png [x0 y0 x1 y1] [net patterns ...]        (needs matplotlib)
"""
import fnmatch
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection, LineCollection
from matplotlib.patches import Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "digitizer", "gen"))
import dplace as D                                                      # noqa: E402

COLOUR = {"power": "#e8b4a0", "head supply": "#f0c890", "clock": "#c0a0e0", "receivers": "#a0d8b0", "converters": "#a8c8f0", "fpga": "#d0d0d0", "ethernet": "#90d0d8", "usb": "#e0d890", "navigation": "#f0a8c8", "housekeeping": "#c8d8a0", "head": "#ffffff"}


def main():
    a = sys.argv[2:]
    box = [float(v) for v in a[:4]] if len(a) >= 4 and a[0].replace(".", "").replace("-", "").isdigit() else [0, D.SOUTH, D.W, D.H]
    pats = a[4:] if box != [0, D.SOUTH, D.W, D.H] or a[:1] == ["0"] else a
    c, F, at = D.places()
    k = 18.0 / max(box[2] - box[0], (box[3] - box[1]))
    fig, ax = plt.subplots(figsize=(k * (box[2] - box[0]), k * (box[3] - box[1])))
    pads, cols, where = [], [], {}
    for r, q in at.items():
        b = D.court(r, c, F, q)
        ax.add_patch(Rectangle(b[:2], b[2] - b[0], b[3] - b[1], fc=COLOUR.get(c.parts[r].block, "#eee"), ec="#666", lw=0.5))
        for num, bs in D.pad_boxes(r, c, F, q).items():
            n = c.parts[r].net.get(num, c.parts[r].net.get(int(num)) if num.isdigit() else None)
            for s in bs:
                pads.append(Rectangle(s[:2], s[2] - s[0], s[3] - s[1])); cols.append("#333" if n == "GND" else "#c03030" if n in D.PLANES else "#3060c0")
                if n:
                    where.setdefault(n, []).append(((s[0] + s[2]) / 2, (s[1] + s[3]) / 2))
        if box[0] <= q[0] <= box[2] and box[1] <= q[1] <= box[3]:
            ax.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r, ha="center", va="center", fontsize=min(11, 1.9 * k * min(8, b[2] - b[0]) / len(r) * 5), zorder=5)
    p = c.parts["J2"]
    for n in range(1, 41):
        x, y = D.j2_pin(n)
        pads.append(Rectangle((x - .85, y - .85), 1.7, 1.7)); cols.append("#b0b0b0")
        where.setdefault(p.net.get(str(n)) or p.net.get(n), []).append((x, y))
    ax.add_collection(PatchCollection(pads, facecolor=cols, alpha=0.55, lw=0))
    lines = []
    for n, pts in where.items():
        if any(fnmatch.fnmatchcase(n, q) for q in pats):
            left = pts[1:]; done = [pts[0]]
            while left:
                d, i, j = min(((u[0] - v[0]) ** 2 + (u[1] - v[1]) ** 2, i, j) for i, u in enumerate(done) for j, v in enumerate(left))
                lines.append([done[i], left[j]]); done.append(left.pop(j))
    ax.add_collection(LineCollection(lines, colors="#c000c0", lw=0.7))
    for x, y in D.HOLES:
        ax.add_patch(plt.Circle((x, y), 1.6, fc="white", ec="k")); ax.add_patch(plt.Circle((x, y), 3.5, fc="none", ec="k", ls=":"))
    ax.add_patch(Rectangle((0, D.SOUTH), D.W, D.H - D.SOUTH, fc="none", ec="k", lw=1.5))
    ax.set_xlim(box[0] - 1, box[2] + 1); ax.set_ylim(box[3] + 1, box[1] - 1); ax.set_aspect("equal")
    fig.tight_layout(); fig.savefig(sys.argv[1], dpi=100)


main()
