#!/usr/bin/env python3
"""The third tutorial's film: python3 tutorial/anim_board.py [journey]  -> docs/images/board/journey.gif and docs/slides/journey.mp4 (two minutes).
One sweep's way round the head's own copper: the clock, the sweep out to the jacks and across to the mixers, the echo in, the tone away to the digitizer.
The copper is the board's (tutorial/board_shapes.py); the order in which it lights is the distance along the copper from where each signal begins, found here.
It shows where things go, not how fast: on the board the sweep is everywhere within a nanosecond."""
import os
import sys

import numpy as np
import scipy.ndimage as ndi
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra

import diagram as G
import draw as D
import fig_board as FB
from diagram import CLOCK, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

X0, YTOP, SC = 14.0, 78.6, 1.30                          # the board on a canvas of 160 by 90: where its north-west corner is, and units for each millimetre
GREY = "#c3c9cf"
GROUPS = {                                               # what lights together: (the copper, as fig_board.board() paints it), where it begins, chips it passes through
    "clock": dict(show=[("F.Cu clock", CLOCK, 1.0), ("In2.Cu clock", CLOCK, 0.38)], start=["Y1"], through=["Y1", "U6", "U1"]),
    "sweep": dict(show=[("F.Cu loop", "#7fb2ee", 1.0), ("F.Cu sweep", SWEEP, 1.0), ("B.Cu sweep", SWEEP, 0.38)], start=["U2"], through=["U2", "U4", "FL1", "U11", "U12", "FL2", "U13", "U1", "U3", "T20", "T30"]),
    "cal": dict(show=[("F.Cu cal", SWEEP, 1.0), ("B.Cu cal", SWEEP, 0.38)], start=[(21.0, 16.6, 22.2, 17.6)], through=["U14"]),     # on the back: kept apart, or it would light where it only passes under
    "echo": dict(show=[("F.Cu echo", ECHO, 1.0)], start=["J3", "J4"], through=["FL20", "FL30", "U21", "U31", "T21", "T31"]),
    "tone": dict(show=[("F.Cu tone", TONE, 1.0), ("In2.Cu tone", TONE, 0.38), ("In3.Cu tone", TONE, 0.38)], start=["U22", "U32"], through=["U22", "U32", "U23", "U24", "U33", "U34"]),
}
# seconds: when each begins and how long its front takes; and the words under the title meanwhile
PLAN = [("clock", 1.6, 1.6, "1  One clock, 50 MHz: to the synthesizer here, and down the connector to the converters on the other board"),
        ("sweep", 3.8, 5.2, "2  The oscillator makes the sweep. It is split: west to the power amplifier and out by a jack; east to both mixers"),
        ("cal", 9.6, 2.0, "3  A small sample of what is sent goes along the back of the board to a switch between the receive jacks: for calibration"),
        ("echo", 12.2, 2.4, "4  Microseconds later the echoes come in at the east edge, a million million times weaker: filter, amplifier, mixer"),
        ("tone", 15.2, 4.2, "5  Each mixer gives the tone, as I and Q: amplified, filtered, and away inside the board to the digitizer")]
END = 20.2


def picture(S, colours, caption=""):
    """The board with the given copper in colour (colours[key] = (colour, alpha)) and all other signal copper grey; (h, w, 3) bytes."""
    fig, ax = G.canvas()
    F = FB.Frame(ax, X0, YTOP, SC)
    (xa, ya), (xb, yb) = F.xy(0, FB.BH), F.xy(FB.BW, 0)
    ax.add_patch(FB.FancyBboxPatch((xa, ya), xb - xa, yb - ya, boxstyle="round,pad=0,rounding_size=%.2f" % (1.5 * SC), fc=FB.BASE, ec=FB.EDGE, lw=1.4, zorder=1))
    cu = S["copper"]
    for k in ("F.Cu other", "F.Cu supply"):
        F.poly(cu.get(k, []), FB.COPPER, z=2)
    for g in GROUPS.values():
        for key, colour, alpha in g["show"]:
            c, al = colours.get(key, (GREY, 1.0 if alpha == 1.0 else 0.0))
            if al:
                F.poly(cu.get(key, []), c, z=3 if alpha == 1.0 else 2.5, alpha=al)
    for r in FB.CHIPS:
        FB.chip(F, S, r)
    FB.frames(F, S, dict(SH1=(8.5, 3), SH2=(62.0, 3), SH3=(80.0, 3)), size=8.2)
    for s, x, y, ha, colour in FB.PATH:
        FB.label(F, x, y, s, ha=ha, color=colour if colour != CLOCK else INK, fontsize=9.6 if len(s) > 1 else 11, weight="regular" if len(s) > 1 else "semibold", linespacing=1.15)
    for s, y in (("H", 11.5), ("V", 29.5)):
        F.text(101.6, y, s, fontsize=11, weight="semibold", ha="left", va="center")
    F.text(104.6, 20.5, "from the receive panel", fontsize=9.6, rotation=90, ha="center", va="center")
    ax.text(14.2, 86.4, "One sweep's way round the board", fontsize=15, weight="semibold", va="center")
    ax.text(144.0, 86.4, "DroneSAR-C, 100 \u00d7 58 mm, its own copper", fontsize=11, color=SOFT, va="center", ha="right")
    ax.text(14.2, 81.9, caption, fontsize=11.2, color=INK, va="center")
    ax.text(144.0, 1.6, "the order shows where each signal goes, not its speed: on the board all of this takes a nanosecond", fontsize=8.6, color="#9a9a9a", ha="right", va="center")
    img = D.shot(fig)
    plt.close(fig)
    return img, F


def px(F, shape, x, y):
    """Board millimetres to the picture's (row, column)."""
    u, v = F.xy(x, y)
    return int(round(shape[0] - v * shape[0] / 90.0)), int(round(u * shape[1] / 160.0))


def distances(S, F, grey, lit, g):
    """For every pixel that this group's colour changes: how far along the copper it lies from where the signal begins, in mm. Chips on the way count as copper."""
    diff = np.any(lit != grey, axis=2)
    ppm = SC * grey.shape[1] / 160.0                      # pixels for each millimetre
    conn = ndi.binary_dilation(diff, iterations=max(2, int(round(0.45 * ppm))))
    for r in g["through"]:
        b = S["parts"][r]["box"]
        (r0, c0), (r1, c1) = px(F, grey.shape, b[0], b[1]), px(F, grey.shape, b[2], b[3])
        conn[min(r0, r1):max(r0, r1) + 1, min(c0, c1):max(c0, c1) + 1] = True
    step = 2 if grey.shape[1] > 1600 else 1                # the graph on every second pixel: enough for an order of lighting
    small = conn[::step, ::step]
    idx = -np.ones(small.shape, int)
    idx[small] = np.arange(small.sum())
    rows, cols, w = [], [], []
    for dr, dc, d in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, 1.4142), (1, -1, 1.4142)):
        a = idx[max(0, -dr):small.shape[0] - max(0, dr), max(0, -dc):small.shape[1] - max(0, dc)]
        b = idx[max(0, dr):, max(0, dc):small.shape[1] + min(0, dc) if dc < 0 else None][:a.shape[0], :a.shape[1]]
        ok = (a >= 0) & (b >= 0)
        rows.append(a[ok]), cols.append(b[ok]), w.append(np.full(ok.sum(), d * step / ppm))
    n = int(small.sum())
    graph = sp.csr_matrix((np.concatenate(w), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    src = []
    for r in g["start"]:
        b = S["parts"][r]["box"] if isinstance(r, str) else r         # a part, or a rectangle in board millimetres
        (r0, c0), (r1, c1) = px(F, grey.shape, b[0], b[1]), px(F, grey.shape, b[2], b[3])
        box = idx[min(r0, r1) // step:max(r0, r1) // step + 1, min(c0, c1) // step:max(c0, c1) // step + 1]
        src += list(box[box >= 0])
    if not src:
        raise SystemExit("no copper of this kind where it should begin: %s" % g["start"])
    d = dijkstra(graph, directed=False, indices=src, min_only=True)
    far = np.nanmax(d[np.isfinite(d)])
    d[~np.isfinite(d)] = far                              # copper of this kind that the way does not reach lights with the last of it
    field = np.full(small.shape, np.inf)
    field[small] = d
    field = np.kron(field, np.ones((step, step)))[:grey.shape[0], :grey.shape[1]] if step > 1 else field
    return np.where(diff, field, np.inf), float(far)


def journey():
    S = FB.shapes()
    grey, F = picture(S, {})
    lit, dist = {}, {}
    for name, g in GROUPS.items():
        lit[name], _ = picture(S, {k: (c, a) for k, c, a in g["show"]})
        dist[name], far = distances(S, F, grey, lit[name], g)
        g["far"] = far
        print("   %-6s reaches %.0f mm" % (name, far), flush=True)
    captions = {name: picture(S, {}, cap)[0] for name, _, _, cap in PLAN}
    captions[""] = picture(S, {}, "Follow one sweep. Each colour is one kind of signal, on the board's own copper")[0]
    fps, tail = 24, 2.6                                   # mm of brightening behind the front
    small = []

    def frames():
        for i in range(int(END * fps)):
            t = i / fps
            now = [p for p in PLAN if t >= p[1] - 0.6]
            f = captions[now[-1][0] if now else ""].copy()
            for name, t0, dur, _ in PLAN:
                if t < t0:
                    continue
                front = (t - t0) / dur * (GROUPS[name]["far"] + tail)
                d = dist[name]
                m = d <= front
                f[m] = lit[name][m]
                edge = m & (d > front - tail)
                if edge.any():
                    k = (1 - (front - d[edge]) / tail)[:, None] * 0.55
                    f[edge] = (f[edge] + (255 - f[edge]) * k).astype(np.uint8)
            if i % 2 == 0:
                h, w = f.shape[0] // D.K * D.K, f.shape[1] // D.K * D.K
                small.append(f[:h, :w].reshape(h // D.K, D.K, w // D.K, D.K, 3).mean((1, 3)).round().astype(np.uint8) if D.K > 1 else f)
            yield f

    if D.K > 1:
        D.film("journey", frames(), fps)
    else:
        for _ in frames():
            pass
    k, D.K = D.K, 1                                       # the halving is done above, frame by frame
    D.gif("journey", small, fps=fps // 2, colours=96, dither="none", hold=30, folder=FB.OUT, film_too=False)
    D.K = k
    return small


ALL = dict(journey=journey)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
