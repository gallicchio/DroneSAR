#!/usr/bin/env python3
"""The third tutorial's films: python3 tutorial/anim_board.py [journey line back walk_in load ring threshold]  -> docs/images/board/journey.gif, line_wave.gif, back.gif, walk_in.gif, load.gif, ring.gif, threshold.gif and docs/slides/NAME.mp4 (two minutes and one).
line: what a 50 ohm line is and what a pad on it does, for a first meeting with transmission lines. back: where the current comes back in the plane, and what a slot costs. load: the end of a line, and why
two resistors that make 50 ohms do not make a load at 5.8 GHz. ring: a lid over a circuit is a box and rings, so the board has three small ones. threshold: an amplifier in such a box is a laser's recipe. walk_in: an echo's wave on receiver 1's own copper. journey:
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
PLAN = [("clock", 4.6, 2.0, "1  One clock, 50 MHz: to the synthesizer here, and to the converters on the other board"),          # each caption stands as long as D.reading() asks
        ("sweep", 9.8, 5.2, "2  The oscillator's sweep is split: west to the power amplifier and one of two jacks, east to both receivers' mixers"),
        ("cal", 16.0, 2.4, "3  A small sample of it goes along the back of the board to a switch between the receive jacks, for calibration"),
        ("echo", 21.9, 2.8, "4  Microseconds later the echoes come in at the east edge, a million million times weaker: filter, amplifier, mixer"),
        ("tone", 27.7, 4.2, "5  Each mixer gives the tone, as I and Q: amplified, filtered, and away inside the board to the digitizer")]
END = 33.6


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
    FB.frames(F, S, FB.FRAME_AT, size=8.2)
    for s, x, y, ha, colour in FB.PATH:
        FB.label(F, x, y, s, ha=ha, color=colour if colour != CLOCK else INK, fontsize=FB.letters(s), weight="regular" if len(s) > 1 else "semibold", linespacing=1.15)
    for s, y in (("H", 11.5), ("V", 29.5)):
        F.text(101.6, y, s, fontsize=11, weight="semibold", ha="left", va="center")
    F.text(104.6, 20.5, "from the receive panel", fontsize=9.6, rotation=90, ha="center", va="center")
    ax.text(14.2, 86.4, "One sweep's way round the board", fontsize=15, weight="semibold", va="center")
    ax.text(144.0, 86.4, "DroneSAR-C, 100 \u00d7 58 mm, its own copper", fontsize=11, color=SOFT, va="center", ha="right")
    ax.text(14.2, 81.9, caption, fontsize=11.2, color=INK, va="center")
    ax.text(144.0, 1.6, "the order shows where each signal goes, not its speed: the sweep crosses the board in a nanosecond", fontsize=8.6, color="#9a9a9a", ha="right", va="center")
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


def line(frames=150):
    """What a 50 ohm line is and what a wider pad on it does, for someone who has not met a transmission line: a wave runs along the strip; where the strip's shape changes,
    part of it turns back. Three scenes: the plain line; a part's pad on it over whole ground; the ground cut away under the pad. The sizes of what turns back are the 3D solve's
    (tutorial/board_numbers.py: cases rx_none and rx_c); the waves are drawn, the reflected one three times too large to be seen at all in the last scene."""
    import board_numbers as BN
    import math
    whole, cut = BN.at_58("rx_none"), BN.at_58("rx_c")
    g_whole, g_cut = 10 ** (-whole[0] / 20), 10 ** (-cut[0] / 20)
    lam = 29.7                                            # mm on this line at 5.8 GHz (fig_layout.py's own solve of the cross-section)
    PINK = "#d6336c"
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "A track is a line: the wave runs along it, and where its shape changes, part turns back",
           "At 5.8 GHz one wavelength on this board is 29 mm. A strip 0.32 mm wide, 0.21 mm above a ground, is a line of 50 ohms: a wave on it meets nothing to turn it back.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    # ---- the line from the side
    s = fig.add_axes((0.125, 0.565, 0.845, 0.215))
    s.set_xlim(0, 60), s.set_ylim(-1.05, 0.72), s.axis("off")
    COPPER, GLASS = "#c98a3c", "#e9efe6"
    s.add_patch(plt.Rectangle((0, -0.92), 60, 0.92, fc=GLASS, ec="none"))
    s.add_patch(plt.Rectangle((0, 0.0), 60, 0.10, fc=COPPER, ec="none"))                       # the strip, seen from the side
    pad = plt.Rectangle((27, 0.0), 6, 0.10, fc=COPPER, ec="none")
    s.add_patch(pad)
    left = plt.Rectangle((0, -0.30), 27, 0.07, fc=COPPER, ec="none")
    right = plt.Rectangle((33, -0.30), 27, 0.07, fc=COPPER, ec="none")
    mid = plt.Rectangle((27, -0.30), 6, 0.07, fc=COPPER, ec="none")
    for r in (left, right, mid):
        s.add_patch(r)
    s.add_patch(plt.Rectangle((0, -0.92), 60, 0.07, fc=COPPER, ec="none"))
    fig.text(0.117, 0.727, "the strip", fontsize=10, color=INK, ha="right", va="center")
    fig.text(0.117, 0.674, "ground,\n0.21 mm below", fontsize=10, color=INK, ha="right", va="center", linespacing=1.1)
    fig.text(0.117, 0.588, "the next\ncopper down", fontsize=10, color=SOFT, ha="right", va="center", linespacing=1.1)
    pad_text = s.text(30, 0.30, "", fontsize=10.5, weight="semibold", color=INK, ha="center", va="bottom")
    hole_text = s.text(34.2, -0.62, "", fontsize=10, color=PINK, ha="left", va="center")
    field = [s.plot([], [], color=SWEEP, lw=1.0, alpha=0.55)[0] for _ in range(60)]
    s.text(59.6, 0.60, "seen from the side; heights drawn four times too large, the pad three times too long", fontsize=8.6, color="#9a9a9a", ha="right", va="center")
    # ---- the waves
    w = fig.add_axes((0.125, 0.215, 0.845, 0.29))
    w.set_xlim(0, 60), w.set_ylim(-1.35, 1.35), w.axis("off")
    w.axhline(0, color="#e7e7e7", lw=0.8, zorder=0)
    w.axvline(30, color=SOFT, lw=0.8, ls=(0, (2, 2)))
    inc, = w.plot([], [], color=SWEEP, lw=2.4)
    ref, = w.plot([], [], color=PINK, lw=2.4)
    tra, = w.plot([], [], color=SWEEP, lw=2.4)
    w.text(1.0, 1.24, "the wave going in", fontsize=10.5, color=SWEEP, ha="left", va="center")
    ref_text = w.text(1.0, -1.24, "", fontsize=10.5, color=PINK, ha="left", va="center")
    w.text(59, 1.24, "what goes on, to the amplifier", fontsize=10.5, color=SWEEP, ha="right", va="center")
    for x in range(0, 61, 10):
        w.text(x, -1.52, "%d mm" % x, fontsize=9.2, color=SOFT, ha="center", va="center", clip_on=False)
    # ---- the account
    c = fig.add_axes((0.125, 0.055, 0.845, 0.05))
    c.set_xlim(0, 100), c.set_ylim(0, 1), c.axis("off")
    on = plt.Rectangle((0, 0.1), 100, 0.8, fc=SWEEP, ec="none")
    back = plt.Rectangle((0, 0.1), 0, 0.8, fc=PINK, ec="none")
    heat = plt.Rectangle((0, 0.1), 0, 0.8, fc="#9aa0a6", ec="none")
    for r in (on, back, heat):
        c.add_patch(r)
    acct = fig.text(0.125, 0.128, "", fontsize=10.5, color=INK, va="center")
    xs_l, xs_r = np.linspace(0, 30, 500), np.linspace(30, 60, 500)
    out = []

    def show(i, gamma, loss_db, has_pad, opening, words):
        ph = 2 * math.pi * i / 22.0
        through = math.sqrt(max(10 ** (-loss_db / 10) - gamma ** 2 * 0, 0)) * math.sqrt(1 - gamma ** 2)
        inc.set_data(xs_l, np.cos(2 * math.pi * xs_l / lam - ph))
        tra.set_data(xs_r, through * np.cos(2 * math.pi * xs_r / lam - ph))
        shown = gamma * (1.0 if gamma > 0.1 else 3.0)
        ref.set_data(xs_l, -shown * np.cos(2 * math.pi * (60 - xs_l) / lam - ph))
        ref.set_alpha(1.0 if gamma > 1e-3 else 0.0)
        ref_text.set_text("" if gamma <= 1e-3 else "what turns back" + ("" if gamma > 0.1 else " (drawn three times too large)"))
        pad.set_height(0.10), pad.set_y(0.0)
        pad.set_alpha(1.0)
        pad.set_height(0.10 + 0.13 * has_pad)
        pad_text.set_text("a part's pad: wider than the strip" if has_pad > 0.5 else "")
        mid.set_alpha(1.0 - opening)
        hole_text.set_text("the ground cut away under the pad" if opening > 0.5 else "")
        for k, ln in enumerate(field):                    # the field between strip and ground: a few lines, as strong as the wave is there
            x = 0.5 + k
            under_pad = 27 <= x <= 33
            deep = -0.85 if (under_pad and opening > 0.5) else -0.23
            a = math.cos(2 * math.pi * x / lam - ph) * (1.0 if x < 30 else through)
            ln.set_data([x, x], [0.0, deep])
            ln.set_alpha(0.12 + 0.6 * abs(a))
            ln.set_color(SWEEP)
        p_back, p_on = 100 * gamma ** 2, 100 * 10 ** (-loss_db / 10)
        back.set_width(p_back), heat.set_x(p_back), heat.set_width(max(100 - p_back - p_on, 0)), on.set_x(100 - p_on), on.set_width(p_on)
        acct.set_text("of the power that comes in (7 mm solved):  %.1f %% turns back  \u00b7  %.1f %% becomes heat in copper and glass  \u00b7  %.1f %% goes on%s" % (
            p_back, max(100 - p_back - p_on, 0), p_on, "   (%.1f dB of every echo won)" % (whole[1] - cut[1]) if opening > 0.99 else ""))
        state.set_text(words)
        out.append(D.shot(fig))

    n1, n2, n3 = 84, 126, frames - 90 + 36              # a wave runs in them all: long enough to be read (D.reading)
    plain = cut[1] + 10 * math.log10(1 - g_cut ** 2)           # dB: what the solved piece loses as heat with the cut, taken as the plain strip's own loss over that length
    i = 0
    for _ in range(n1):
        show(i, 0.0, plain, 0.0, 0.0, "1  The plain line. Every piece of it looks like the last, so the wave has no reason to turn, and none of it does.")
        i += 1
    for k in range(n2):
        e = min(k / 14.0, 1.0)
        show(i, g_whole * e, plain + (whole[1] - plain) * e, e, 0.0,
             "2  A part's pad is wider: at the same voltage it wants more current than the line brings. The two do not fit, and %.0f %% of the power turns back." % (100 * g_whole ** 2))
        i += 1
    for k in range(n3):
        e = min(k / 14.0, 1.0)
        show(i, g_whole + (g_cut - g_whole) * e, whole[1] + (cut[1] - whole[1]) * e, 1.0, e,
             "3  Cut the ground away under the pad. The next copper is three times as far, the pad wants just what the line brings: %.1f %% turns back." % (100 * g_cut ** 2))
        i += 1
    plt.close(fig)
    D.gif("line_wave", out, fps=12, colours=64, dither="none", hold=36, folder=FB.OUT)
    return out


def back(frames=180):
    """Where a line's current comes back, for a first meeting with a ground plane: at 100 Hz it spreads through the plane and takes the short way; from about 1 MHz it
    runs under the line, where the loop is smallest. Then a slot is cut under the line and made longer, and the current must go round. The currents are solved for a
    piece of this board's first ground plane under a line of the board's width (tutorial/return_current.py, which checks itself against the textbook's profile and the
    50 ohm line's own inductance). What the slot costs at 5.8 GHz is an estimate from the inductance it adds."""
    import math
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm
    from matplotlib.patches import Rectangle
    from matplotlib.patheffects import withStroke
    import return_current as RC
    halo = [withStroke(linewidth=3.2, foreground="white")]
    k, n = RC.load(), RC.numbers()
    f, d, h = k["f"], RC.D * 1e3, RC.H * 1e3
    nx, ny = RC.NX, RC.NY
    top = 1 / (math.pi * h)                                # A/mm under the middle of the line, far up, for 1 A
    cmap = LinearSegmentedColormap.from_list("back", ["#ffffff", "#ffd9bf", ECHO, "#9a3d08", "#4a1c02"])
    xs, ys = np.arange(nx) * d, np.arange(ny) * d
    row, col = RC.SRC[1], n["col"]
    yy = (np.arange(ny) - row) * d

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "The current comes back under the line: what lies below a line is part of it",
           "Current runs in loops. Out, it has the line. Back, it has the whole plane, and takes the way that costs least: slowly the least resistance, fast the smallest loop.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.035, 0.115, 0.535, 0.62))
    a.set_aspect("equal")
    a.set_xlim(-d / 2, xs[-1] + d / 2), a.set_ylim(-d / 2, ys[-1] + d / 2)
    a.set_xlabel("a piece of the ground plane, mm"), a.set_yticks([0, 1, 2, 3, 4, 5])
    for sp_ in a.spines.values():
        sp_.set_visible(True), sp_.set_color(SOFT)
    im = a.imshow(np.zeros((ny, nx)), origin="lower", extent=(-d / 2, xs[-1] + d / 2, -d / 2, ys[-1] + d / 2), cmap=cmap, norm=PowerNorm(0.5, 0, top), interpolation="bilinear", zorder=1)
    q = 3
    QX, QY = np.meshgrid(xs[1::q], ys[1::q])
    quiv = a.quiver(QX, QY, np.zeros_like(QX), np.zeros_like(QY), color=INK, scale=34, width=0.0028, headwidth=4.2, headlength=4.6, pivot="mid", zorder=3)
    w = RC.W * 1e3
    (sx, sy), (bx_, by_), (lx, ly) = [(p[0] * d, p[1] * d) for p in (RC.SRC, RC.BEND, RC.LOAD)]
    for xy, ww, hh in (((sx, sy - w / 2), bx_ - sx + w / 2, w), ((bx_ - w / 2, by_ - w / 2), w, ly - by_ + w / 2)):
        a.add_patch(Rectangle(xy, ww, hh, facecolor=SWEEP, alpha=0.16, edgecolor="none", zorder=4))
        a.add_patch(Rectangle(xy, ww, hh, facecolor="none", edgecolor=SWEEP, lw=1.6, zorder=5))
    a.plot([sx, lx], [sy, ly], "o", color=SWEEP, ms=9, mec="white", mew=1.4, zorder=6)
    a.text(sx + 0.1, sy - 0.75, "from the source", color=SWEEP, fontsize=10.5, weight="semibold", ha="center", va="top", zorder=9, path_effects=halo)
    a.text(lx + 0.62, ly + 0.36, "down into the plane", color=SWEEP, fontsize=10.5, weight="semibold", ha="right", va="bottom", zorder=9, path_effects=halo)
    a.annotate("", xy=(sx + 0.75, sy + 0.95), xytext=(sx + 0.05, sy + 0.95), arrowprops=dict(arrowstyle="-|>", color=SWEEP, lw=2.2), zorder=9)
    a.text(sx + 0.88, sy + 0.95, "out, in the line above", color=SWEEP, fontsize=10.5, weight="semibold", va="center", zorder=9, path_effects=halo)
    slot_patch = Rectangle((0, 0), 0, 0, facecolor=INK, edgecolor="white", lw=0.8, zorder=8)
    a.add_patch(slot_patch)
    slot_text = a.text(0, 0, "", color=INK, fontsize=10.5, weight="semibold", ha="left", va="bottom", zorder=9, path_effects=halo)
    fig.text(0.035, 0.775, "From above: the current coming back in the plane (darker: more), and which way it goes", fontsize=11.5, color=INK, weight="semibold", va="bottom")

    b = fig.add_axes((0.655, 0.50, 0.325, 0.235))
    b.set_xlim(yy[0], yy[-1]), b.set_ylim(0, top * 1.12)
    b.set_xlabel("mm to the side of the line"), b.set_ylabel("A per mm, for 1 A")
    b.plot(yy, top / (1 + (yy / h) ** 2), color=SOFT, lw=1.3, ls=(0, (4, 3)))
    b.text(0.985, 0.93, "dashed: the limit,\nfar up in frequency", fontsize=9.6, color=SOFT, transform=b.transAxes, ha="right", va="top", linespacing=1.2)
    prof, = b.plot([], [], color=ECHO, lw=2.4)
    b.axvspan(-w / 2, w / 2, color=SWEEP, alpha=0.16, lw=0)
    fig.text(0.655, 0.775, "Across the line: the current under it", fontsize=11.5, color=INK, weight="semibold", va="bottom")
    share = b.text(0.985, 0.50, "", fontsize=10.8, weight="semibold", color=INK, transform=b.transAxes, ha="right", va="top", linespacing=1.25)

    c = fig.add_axes((0.655, 0.115, 0.325, 0.235))
    c.set_xscale("log")
    c.set_xlim(f[0], f[-1]), c.set_ylim(0, 9.6)
    c.set_xticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7], ["100 Hz", "1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    c.get_xticklabels()[0].set_ha("left"), c.get_xticklabels()[-1].set_ha("right")
    c.set_ylabel("nH"), c.set_yticks([0, 2, 4, 6, 8])
    c.plot(f, n["ind"], color=ECHO, lw=2.4)
    own = n["line_per_mm"] * n["length"]
    c.axhline(own, color=SOFT, lw=1.2, ls=(0, (4, 3)))
    c.text(1.25e2, own - 0.28, "this length of 50 ohm line by itself", fontsize=9.6, color=SOFT, va="top")
    dot, = c.plot([], [], "o", color=INK, ms=7.5, zorder=5, clip_on=False)
    extra, = c.plot([], [], "o", color=INK, ms=7.5, mfc="white", mew=1.8, zorder=6, clip_on=False)
    stem, = c.plot([], [], color=INK, lw=1.6, zorder=4)
    fig.text(0.655, 0.39, "The loop's inductance, as the source sees it", fontsize=11.5, color=INK, weight="semibold", va="bottom")
    loop = c.text(0.03, 0.94, "", fontsize=10.8, weight="semibold", color=INK, transform=c.transAxes, va="top", linespacing=1.25)
    out = []

    def within(jx):
        v = -jx[:, col].real
        return v[np.abs(yy) <= 3 * h + 1e-9].sum() / v.sum()

    def show(jx, jy, freq, ind, text, slot=None):
        m = np.hypot(np.abs(jx), np.abs(jy)) / 1e3
        im.set_data(m)
        u, v = jx.real[1::q, 1::q] / 1e3, jy.real[1::q, 1::q] / 1e3
        s = np.hypot(u, v) + 1e-12
        quiv.set_UVC(u / s, v / s)
        col_ = np.zeros((s.size, 4))
        col_[:, 3] = np.clip((s.ravel() / top) ** 0.45 * 1.5, 0, 0.85) * (s.ravel() > 0.012 * top)
        quiv.set_facecolor(col_), quiv.set_edgecolor(col_)
        prof.set_data(yy, -jx[:, col].real / 1e3)
        share.set_text("within %.1f mm to either side:\n%.0f %% of it" % (3 * h, 100 * within(jx)))
        dot.set_data([freq], [ind])
        if slot is None:
            slot_patch.set_width(0), slot_patch.set_height(0), slot_text.set_text("")
            extra.set_data([], []), stem.set_data([], [])
            loop.set_text("%s: %.1f nH" % ("%.0f Hz" % freq if freq < 999.5 else "%.0f kHz" % (freq / 1e3) if freq < 999.5e3 else "%.0f MHz" % (freq / 1e6), ind))
        else:
            j0, j1 = RC.SLOTS[slot]
            slot_patch.set_xy(((RC.COL + 0.5) * d - 0.07, (j0 - 0.5) * d)), slot_patch.set_width(0.14), slot_patch.set_height((j1 - j0 + 1) * d)
            slot_text.set_position(((RC.COL + 0.5) * d + 0.2, (j1 + 0.5) * d + 0.12)), slot_text.set_text("a slot in the plane")
            more = n["more"][slot]
            extra.set_data([freq], [ind + more]), stem.set_data([freq, freq], [ind, ind + more])
            loop.set_text("with the slot: %.2f nH more\nat 5.8 GHz %.0f ohm in the line:\n%s of the power turns back" % (
                more, n["ohm"][slot], "%.1f %%" % n["back"][slot] if n["back"][slot] < 9.95 else "%.0f %%" % n["back"][slot]))
        state.set_text(text)
        out.append(D.shot(fig))

    jx, jy, ind = k["jx"], k["jy"], n["ind"]
    n1, n2, n3, n4, n5 = 22, 62, 24, 30, 28
    n6 = frames - n1 - n2 - n3 - n4 - n5
    for _ in range(n1):
        show(jx[0], jy[0], f[0], ind[0], "1  At 100 Hz the plane is only a resistor. The current spreads out and takes the short way home, far from the line.")
    for i in range(n2):
        e = (len(f) - 1) * (i + 1) / n2
        i0 = min(int(e), len(f) - 2)
        t_ = e - i0
        show((1 - t_) * jx[i0] + t_ * jx[i0 + 1], (1 - t_) * jy[i0] + t_ * jy[i0 + 1], f[i0] * (f[i0 + 1] / f[i0]) ** t_, (1 - t_) * ind[i0] + t_ * ind[i0 + 1],
             "2  Faster, and the loop's inductance costs more than the copper's resistance. The current moves in under the line, where the loop is smallest.")
    for _ in range(n3):
        show(jx[-1], jy[-1], f[-1], ind[-1], "3  From a few MHz up it is a stripe under the line: half of it within %.2f mm to either side, the line's height. So it is at 5.8 GHz." % h)
    mid = [i for i, s in enumerate(RC.SLOTS) if s[0] > 0]
    edge = [i for i, s in enumerate(RC.SLOTS) if s[0] == 0]
    for i in range(n4):
        s = mid[min(i * len(mid) // (n4 - 8), len(mid) - 1)]
        show(k["sx"][s], k["sy"][s], f[-1], ind[-1], "4  Cut a slot in the plane under the line, and the current must go round its ends. Longer costs more: %.1f mm, %.2f nH." % (
            (RC.SLOTS[s][1] - RC.SLOTS[s][0]) * d, n["more"][s]), slot=s)
    for i in range(n5):
        s = edge[min(i * len(edge) // (n5 - 8), len(edge) - 1)]
        show(k["sx"][s], k["sy"][s], f[-1], ind[-1], "5  A notch from the board's edge leaves one way round, %.1f mm past the line: %.1f nH. Cut right through, and there is no way back." % (
            n["past"][s], n["more"][s]), slot=s)
    for _ in range(n6):
        show(jx[-1], jy[-1], f[-1], ind[-1],
             "6  So the plane under every fast line is whole, but for small openings that a field solver has sized. A script looks at the finished copper.")
    plt.close(fig)
    D.gif("back", out, fps=12, colours=96, dither="none", hold=36, folder=FB.OUT)
    return out


def walk_in(turns=30, each=60):
    """An echo on its way in, on the board's own copper: the voltage between the line and its ground, from the field solved in 3D (tutorial/echo_field.py), one part after another. For a first
    meeting with a wave on a circuit board, and with what a filter, an amplifier, a balun and a mixer each do to it."""
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle
    from matplotlib.patheffects import withStroke
    import echo_field as EF
    k, n = EF.load(), EF.numbers()
    x, y, E, along = k["x"], k["y"], k["E"], k["along"]
    S = FB.shapes()
    halo = [withStroke(linewidth=3.0, foreground="white")]
    DOWN = "#27466b"                                         # the other sign: dark, and not one of the diagrams' colours
    cmap = LinearSegmentedColormap.from_list("ud", [DOWN, "#8fa3ba", "#ffffff", "#f7b98f", ECHO])
    xl, xr, yt, yb = 73.2, 97.55, 8.95, 14.35

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "An echo walks in: on this board a signal is a wave, and every part does one thing to it",
           "The first 24 mm of receiver 1, from above. Colour: the voltage between the copper and the ground plane under it. Slowed down %.0f billion times." % (
               turns / 12 / n["period"] * 1e12 / 1e9), x=0.03,
           foot="DroneSAR \u00b7 the copper solved in 3D from the board's own file, the chips from their data sheets; not measured")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    w = 0.94
    h = w * 12.8 * (yb - yt) / (xr - xl) / 7.2
    a = fig.add_axes((0.03, 0.795 - h, w, h))
    a.set_xlim(xl, xr), a.set_ylim(yb, yt)
    a.set_xticks([]), a.set_yticks([])
    a.set_facecolor(FB.BASE)
    for sp_ in a.spines.values():
        sp_.set_visible(True), sp_.set_color(FB.EDGE), sp_.set_linewidth(1.4)

    def path(polys):
        verts, codes = [], []
        for rings in polys:
            for r in rings:
                verts += [tuple(p) for p in r]
                codes += [FB.Path.MOVETO] + [FB.Path.LINETO] * (len(r) - 2) + [FB.Path.CLOSEPOLY]
        return FB.Path(verts, codes)
    cu = S["copper"]
    for key in cu:
        if key.startswith("F.Cu") and cu[key]:
            a.add_patch(FB.PathPatch(path(cu[key]), fc=FB.COPPER if key not in ("F.Cu echo",) else "white", ec="none", zorder=2))
    rgba = np.zeros((y.size, x.size, 4))
    im = a.imshow(rgba, extent=(x[0], x[-1], y[-1], y[0]), origin="upper", interpolation="bilinear", zorder=3)
    a.add_patch(FB.PathPatch(path(cu["F.Cu echo"]), fc="none", ec=INK, lw=1.1, zorder=4))
    parts = [("FL20", "band filter", None), ("U21", "low-noise\namplifier", None), ("T20", "balun", None), ("U22", "mixer", None)]
    boxes = {}
    for ref, name, _ in parts:
        b = S["parts"][ref]["box"]
        boxes[ref] = b
        a.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc="white", ec=INK, lw=1.8, zorder=6))
    names = {}
    for ref, name, tx, ty in (("FL20", "band filter", 90.75, 10.45), ("U21", "first amplifier", 85.9, 9.75), ("T20", "balun", 80.45, 10.6), ("U22", "mixer", 74.6, 11.77)):
        names[ref] = a.text(tx, ty, name, fontsize=12.5, weight="semibold", color=INK, ha="center", va="center", zorder=9, path_effects=halo)
    a.text(97.35, 10.2, "from the antenna", fontsize=12.5, weight="semibold", color=ECHO, ha="right", va="center", zorder=9, path_effects=halo)
    a.annotate("", xy=(95.55, 9.65), xytext=(97.3, 9.65), arrowprops=dict(arrowstyle="-|>", color=ECHO, lw=2.6), zorder=9)
    a.plot([87.9, 92.9], [14.0, 14.0], color=INK, lw=2.4, zorder=9), a.text(90.4, 13.78, "5 mm", fontsize=10.5, ha="center", va="bottom", zorder=9, path_effects=halo)

    top = 0.795 - h
    b = fig.add_axes((0.03, 0.10, w, top - 0.10 - 0.075), sharex=a)
    b.set_ylim(-1.18, 1.18)
    b.set_yticks([]), b.set_xticks([])
    for s in ("left", "right", "top", "bottom"):
        b.spines[s].set_visible(False)
    b.axhline(0, color="#c9cdd2", lw=1.0, zorder=1)
    for ref in boxes:
        q = boxes[ref]
        b.axvspan(max(q[0], xl), q[2], color="#eef0f2", lw=0, zorder=0)
    fig.text(0.03, top - 0.058, "The same wave as a curve: the voltage along the line (above: orange for plus, blue for minus)", fontsize=11.5, color=INK, weight="semibold", va="bottom")
    scale = 1.0
    curves = [b.plot([], [], color=c, lw=2.8, zorder=4, solid_capstyle="round")[0] for c in (ECHO, ECHO, ECHO)]
    curves[2].set_linestyle((0, (2.2, 1.4)))
    tags = [b.text(77.0, 0, s, fontsize=11, weight="semibold", color=c, ha="right", va="center", zorder=6, alpha=0) for s, c in (("one line of the pair", ECHO), ("the other line, dashed", ECHO))]
    shrunk = b.text(85.2, -1.08, "after the amplifier drawn %.0f times smaller than it is" % n["gain"], fontsize=10.2, color=SOFT, ha="right", va="center", alpha=0, zorder=6)

    def smooth(v):
        v = np.clip(v, 0, 1)
        return v * v * (3 - 2 * v)
    stops = [97.6, boxes["FL20"][2], boxes["U21"][2], boxes["T20"][2] - 0.4, boxes["U22"][2] - 0.2, 72.0]
    said = ["1  An echo comes in from the antenna. From crest to crest its wave is %.0f mm on this board: longer than all you see here, but not by much." % n["wave"],
            "2  The band filter lets 5.15 to 5.93 GHz through and sends the rest back: phones, television, 2.4 GHz Wi-Fi.",
            "3  The first amplifier makes it %.0f times larger. It stands 12 mm from the jack: what is lost before it is lost for good. (Drawn smaller from here on.)" % n["gain"],
            "4  The balun makes two waves of one: nearly alike and nearly opposite (drawn ideal). When one line is up, the other is down.",
            "5  The mixer takes the difference of the two. The echo counts twice; whatever both lines caught on their way cancels."]
    out, f = [], 0
    for s, text in enumerate(said):
        state.set_text(text)
        for ref, r in (("FL20", 1), ("U21", 2), ("T20", 3), ("U22", 4)):
            names[ref].set_color(ECHO if r == s else INK)
        for i in range(max(each, D.reading(text))):
            # each stage lets the wave past one more part; the first arrives from the right
            a0, a1 = (97.9, stops[1]) if s == 0 else (stops[s], stops[s + 1])
            front = a0 + (a1 - 1.0 - a0) * smooth(i / (0.45 * each)) if s < 4 else 72.0
            gate = smooth((x - front) / 0.9)
            v = np.real(E * np.exp(1j * 2 * np.pi * f / turns)) * gate
            c = cmap(0.5 + 0.5 * np.clip(v / (0.62 * scale), -1, 1))
            c[..., 3] = np.clip(np.abs(E) * gate / (0.05 * scale), 0, 1)
            im.set_data(c)
            for j, l in enumerate(curves):
                u = np.real(along[j] * np.exp(1j * 2 * np.pi * f / turns)) / scale
                l.set_data(x, np.where(gate > 0.02, u * gate, np.nan))
            al = smooth((i - 14) / 12) if s == 3 else float(s > 3)
            for j, t_ in enumerate(tags):
                t_.set_alpha(al)
                e = np.nonzero(~np.isnan(along[j + 1]))[0][0]
                up = np.real((along[1] - along[2])[e] * np.exp(1j * 2 * np.pi * f / turns)) >= 0
                t_.set_position((76.8, (0.52 if up else -0.52) * (1 if j == 0 else -1)))
            shrunk.set_alpha(smooth((i - 14) / 12) if s == 2 else float(s > 2))
            out.append(D.shot(fig))
            f += 1
    plt.close(fig)
    D.gif("walk_in", out, fps=12, colours=96, dither="none", hold=20, folder=FB.OUT)
    return out


def load():
    """The end of a line, for someone to whom a resistor is a resistor. Two loads of 50 ohm side by side while the frequency climbs from 0.1 to 5.8 GHz: the wave on the line
    in front of each, and the share of the power that turns back. The reflections are the field solver's at each frequency; the wave's pace is not to scale."""
    import math

    import echo_field as EF
    import board_numbers as BN
    S = BN.load_solves()
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "At 5.8 GHz a resistor is not only a resistor",
           "The dummy load takes the transmitter's power when no antenna is to send. Two ways to make 50 ohms from resistors, both solved in 3D on this board.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    side = {}
    for name, x0, title in (("pair", 0.035, "two of 100 \u03a9, side by side"), ("ladder", 0.525, "a ladder of five small ones: the one on the board")):
        fig.text(x0, 0.797, title, fontsize=12.5, weight="semibold", color=INK, va="center")
        a = fig.add_axes((x0, 0.60, 0.44, 0.175))
        a.set_xlim(0, 44), a.set_ylim(-9.5, 8), a.axis("off")
        line = dict(color=INK, lw=2.2, solid_capstyle="round", zorder=2)

        def shunt(x, text, a=a, line=line):
            a.plot([x, x], [3, 0.5], **line), a.plot([x, x], [-5, -7], **line)
            a.add_patch(plt.Rectangle((x - 1.1, -5), 2.2, 5.5, fc="white", ec=INK, lw=1.8, zorder=3))
            a.plot([x - 1.5, x + 1.5], [-7, -7], color=INK, lw=2.6)
            a.text(x + 1.7, -2.3, text, fontsize=11, color=INK, va="center")

        def series(x, text, a=a):
            a.add_patch(plt.Rectangle((x - 2.4, 1.9), 4.8, 2.2, fc="white", ec=INK, lw=1.8, zorder=3))
            a.text(x, 5.6, text, fontsize=11, color=INK, ha="center", va="center")
        if name == "pair":
            a.plot([0, 34], [3, 3], **line), shunt(27, "100"), shunt(34, "100")
        else:
            a.plot([0, 38], [3, 3], **line), shunt(14, "200"), series(20, "16.5"), shunt(26, "100"), series(32, "22"), shunt(38, "49.9")
        a.annotate("", (9, 5.6), (2, 5.6), arrowprops=dict(arrowstyle="-|>", color=SWEEP, lw=2.2))
        b = fig.add_axes((x0, 0.405, 0.44, 0.175))
        b.set_xlim(-60, 0), b.set_ylim(-2.0, 2.0), b.axis("off"), b.axhline(0, color="#e7e7e7", lw=0.8, zorder=0)
        env = [b.fill_between([0], [0], [0])]
        wave, = b.plot([], [], color=SWEEP, lw=2.4, zorder=3)
        share = fig.text(x0, 0.383, "", fontsize=12.5, weight="semibold", color=INK, va="center")
        side[name] = (b, env, wave, share)
    fig.text(0.475, 0.383, "the voltage along 60 mm of the line before it;\npale: how far it swings", fontsize=9.2, color=SOFT, ha="right", va="center", linespacing=1.15)
    c = fig.add_axes((0.075, 0.10, 0.90, 0.225))
    c.set_xlim(0, 8), c.set_ylim(0, 70), c.set_yticks([0, 25, 50]), c.set_yticklabels(["0", "25 %", "50 %"])
    c.set_xlabel("frequency, GHz", labelpad=1), c.set_ylabel("power that\nturns back", fontsize=10)
    c.axvspan(5.655, 5.920, color="#dbe9fb", lw=0), c.text(5.98, 8.5, "the sweep", fontsize=10.5, color=SOFT, va="center")
    curves = {}
    for name, col in (("pair", INK), ("ladder", "#868e96")):
        f, g, _ = S[name]
        curves[name] = (c.plot([], [], color=col, lw=2.8)[0], c.plot([], [], "o", ms=9, color=col)[0], f, 100 * abs(g) ** 2)
    named = [c.text(4.35, 46, "two side by side", fontsize=11.5, weight="semibold", color=INK, ha="right", va="center", visible=False),
             c.text(4.35, 8.5, "the ladder", fontsize=11.5, weight="semibold", color="#868e96", ha="right", va="center", visible=False)]
    xs = np.linspace(-60, 0, 700)
    lam58 = EF.numbers()["wave"]                          # mm on this line at 5.8 GHz
    out = []

    def show(i, ghz, words):
        k = 2 * math.pi / (lam58 * 5.7875 / ghz)
        ph = 2 * math.pi * i / 26.0
        for name, (b, env, wave, share) in side.items():
            f, g, _ = S[name]
            gam = np.interp(ghz, f, g.real) + 1j * np.interp(ghz, f, g.imag)
            v = np.exp(-1j * k * xs) + gam * np.exp(1j * k * xs)
            env[0].remove()
            env[0] = b.fill_between(xs, -abs(v), abs(v), color=SWEEP, alpha=0.13, lw=0)
            wave.set_data(xs, (v * np.exp(1j * ph)).real)
            back = 100 * abs(gam) ** 2
            share.set_text("%.0f %% of the power turns back" % back if back >= 1.5 else "%.1f %% of the power turns back" % back)
            line, dot, fq, p = curves[name]
            line.set_data(fq[fq <= ghz], p[fq <= ghz]), dot.set_data([ghz], [np.interp(ghz, fq, p)])
        for t in named:
            t.set_visible(ghz > 4.3)
        state.set_text(words)
        out.append(D.shot(fig))

    i = 0
    for _ in range(82):                                   # a wave runs in every scene: long enough to be read (D.reading)
        show(i, 0.1, "1  At 0.1 GHz both are near 50 ohms, as the line is: the wave goes in, becomes heat, and almost nothing comes back.")
        i += 1
    for ghz in np.linspace(0.1, 5.7875, 96):
        show(i, ghz, "2  Faster. A pad is also a capacitor to the ground below it, and a resistor's body with its via is also a coil.")
        i += 1
    for _ in range(86):
        show(i, 5.7875, "3  At 5.8 GHz the pair is 8.6 ohms and a coil of 6.6, not 50: half of the power turns round. No ohmmeter would have told.")
        i += 1
    for _ in range(86):
        show(i, 5.7875, "4  In the ladder each rung takes its share. A fifth reaches the last one, and what turns back there is weakened again.")
        i += 1
    plt.close(fig)
    D.gif("load", out, fps=12, colours=96, dither="none", hold=36, folder=FB.OUT)
    return out


def ring():
    """A lid over a circuit is a box, and a box rings. The field that a small leak at the power amplifier makes under one cover over the whole RF part, while the frequency climbs, and what of it stands at a
    receiver's first amplifier; then the same leak under the three frames the board has. The sum over the box's own modes (flat box, metal walls, the field pointing up), with the board and
    its parts inside as sim/can_modes.py counts them. The loss is a guess (each ring fades in 40 cycles or so), and the walls are drawn perfect: the real ones have notches for the lines."""
    import math

    import board_numbers
    import can_modes as CM
    from matplotlib.colors import LinearSegmentedColormap
    LEAK, Q = "#d6336c", 40.0
    parts = FB.shapes()["parts"]
    mid = lambda r: ((parts[r]["box"][0] + parts[r]["box"][2]) / 2, (parts[r]["box"][1] + parts[r]["box"][3]) / 2)       # noqa: E731
    pa, rx = mid("U12"), mid("U21")
    can = {k: CM.FRAMES[CM.CHOSEN[v]] for k, v in (("SH1", "transmitter"), ("SH2", "synthesizer"), ("SH3", "receivers"))}
    boxes = {}
    for k in can:                                                                        # where the board has them, and which way round
        (cx, cy), (xa, ya, xb, yb) = mid(k), parts[k]["box"]
        a, b, h = can[k]
        a, b = (b, a) if yb - ya > xb - xa else (a, b)
        boxes[k] = (cx - a / 2, cy - b / 2, a, b, h)
    one = (0.4, 1.45) + board_numbers.COVER                                              # one cover over all three

    def field(box, src, x, y, ghz):
        """The upward field in a box at the points x by y (a grid) for a thin source at src; complex."""
        x0, y0, a, b, h = box
        slow = CM.first_mode(a, b, h)
        k2 = (2 * math.pi * ghz / CM.C * slow[0] / slow[1]) ** 2 * (1 - 1j / Q)
        m, n = np.arange(1, 90), np.arange(1, 50)
        X, Y = np.sin(np.outer(x - x0, m) * math.pi / a), np.sin(np.outer(y - y0, n) * math.pi / b)
        s = np.sin(m * math.pi * (src[0] - x0) / a)[:, None] * np.sin(n * math.pi * (src[1] - y0) / b)[None]
        fade = np.exp(-((m[:, None] / 60.0) ** 2 + (n[None] / 33.0) ** 2))                   # the source is as large as the chip, not a line
        c = 4 / (a * b) * s * fade / ((m[:, None] * math.pi / a) ** 2 + (n[None] * math.pi / b) ** 2 - k2)
        return Y @ c.T @ X.T

    f = np.linspace(3.3, 8.0, 941)
    at = lambda box, p: np.array([abs(field(box, pa, np.array([p[0]]), np.array([p[1]]), v)[0, 0]) for v in f])          # noqa: E731
    big = at(one, rx)
    db = lambda v: 20 * np.log10(np.maximum(v, 1e-9) / big.max())                       # noqa: E731
    peaks = [float(f[i]) for i in range(1, len(f) - 1) if big[i] > big[i - 1] and big[i] > big[i + 1]][:3]
    first, mid_frame = (CM.first_mode(*can[k])[1] for k in ("SH1", "SH2"))
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "A lid over a circuit makes a box, and a box rings", "The transmitter's amplifier leaks a little into the space under its cover. Seen from above: the field of that leak, at one frequency after another.", x=0.03,
           foot="computed for flat boxes with perfect walls and the board's parts inside (fitted to two frames solved in 3D); how fast a ring fades is a guess; no notches")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=D.ORANGE, va="center")
    a = fig.add_axes((0.03, 0.385, 0.94, 0.435))
    a.set_xlim(-14.5, 108.5), a.set_ylim(42.2, -0.4), a.set_aspect("equal"), a.axis("off")
    flow = LinearSegmentedColormap.from_list("leak", ["#364fc7", "#aab6ea", "#ffffff", "#f2a9c1", LEAK])
    step = 0.45
    shown, walls = [], []

    def lay(which):
        for q in shown + walls:
            q.remove()
        shown.clear(), walls.clear()
        for x0, y0, w, h, _ in which:
            shown.append(a.imshow(np.zeros((4, 4)), extent=(x0, x0 + w, y0 + h, y0), cmap=flow, vmin=-1, vmax=1, interpolation="bilinear", zorder=1))
            walls.append(a.add_patch(plt.Rectangle((x0, y0), w, h, fc="none", ec="#495057", lw=4.0, zorder=3, joinstyle="round")))
    for p, words, side, col in ((pa, "the amplifier\nthat leaks", "left", LEAK), (rx, "a receiver's\nfirst amplifier", "right", D.ORANGE)):
        a.add_patch(plt.Rectangle((p[0] - 1.4, p[1] - 1.4), 2.8, 2.8, fc="white", ec=INK, lw=1.8, zorder=5))
        x = -1.6 if side == "left" else 95.0
        a.plot([p[0], x], [p[1], p[1]], color=INK, lw=0.9, zorder=4)
        a.text(x + (-0.8 if side == "left" else 0.8), p[1], words, fontsize=11, weight="semibold", color=col, ha="right" if side == "left" else "left", va="center", linespacing=1.25)
    c = fig.add_axes((0.075, 0.105, 0.70, 0.235))
    c.set_xlim(f[0], f[-1]), c.set_ylim(-62, 6), c.set_yticks([-60, -40, -20, 0]), c.set_xlabel("frequency, GHz", labelpad=1), c.set_ylabel("field at the receiver,\ndB under its highest", fontsize=10)
    c.axvspan(5.655, 5.920, color="#dbe9fb", lw=0), c.text(5.62, -59.5, "the sweep", fontsize=10, color=SOFT, ha="right", va="bottom")
    line, = c.plot([], [], color=LEAK, lw=2.4)
    dot, = c.plot([], [], "o", ms=9, color=LEAK, zorder=5)
    here, = c.plot([], [], color=INK, lw=1.4, zorder=4)
    marks = [c.plot([v, v], [-62, -8], color=SWEEP, lw=2.2, ls=(0, (4, 2)), visible=False)[0] for v in (first, mid_frame)]
    marks += [c.text(v, -5, "%.0f \u00d7 %.0f mm" % can[k][:2], fontsize=10, weight="semibold", color=SWEEP, ha="center", va="bottom", visible=False) for v, k in ((first, "SH1"), (mid_frame, "SH2"))]
    says = fig.text(0.795, 0.255, "", fontsize=12, color=INK, va="center", linespacing=1.5)
    clock = fig.text(0.795, 0.13, "", fontsize=19, weight="semibold", color=INK, va="center")
    out, mode = [], {}

    def show(i, ghz, words, told):
        for im, box in zip(shown, mode["boxes"] if i % 2 == 0 or len(out) < 2 else []):      # the field moves in every second picture: half the size on the page
            x0, y0, w, h, _ = box
            if not (x0 < pa[0] < x0 + w and y0 < pa[1] < y0 + h):
                continue
            x, y = np.arange(x0 + step / 2, x0 + w, step), np.arange(y0 + step / 2, y0 + h, step)
            e = field(box, pa, x, y, ghz) / big.max() * 0.9
            im.set_data(np.round(np.tanh((e * np.exp(1j * (2 * math.pi * i / 24.0))).real * 1.25) * 14) / 14)
        if mode["upto"]:
            line.set_data(f[f <= ghz], db(big)[f <= ghz])
        if mode["at"]:
            dot.set_data([ghz], [np.interp(ghz, f, db(big))])
        else:
            here.set_data([ghz, ghz], [-62, -8])
        clock.set_text("%.2f GHz" % ghz), says.set_text(told), state.set_text(words)
        out.append(D.shot(fig))

    i = 0
    lay([one])
    mode.update(boxes=[one], at=True, upto=True)
    w = "1  A lid over a circuit makes a box with metal walls. What leaks into it cannot get out: it runs to and fro."
    for _ in range(D.reading(w)):
        show(i, 3.5, w, "one cover over everything:\nthe pink curve is the field\nat the receiver")
        i += 1
    w = "2  Where half a wave fits along each side, the echoes from the walls fall in step. The box rings from end to end."
    for v in np.concatenate([np.linspace(3.5, peaks[0], 40), np.full(D.reading(w) - 40 + 10, peaks[0])]):
        show(i, v, w, "at %.1f GHz: one half wave\nalong the box" % peaks[0] if v == peaks[0] else "climbing")
        i += 1
    w = "3  Higher, two half waves fit along it, then three. Each time the field fills the whole box, and the receiver stands in it."
    n = D.reading(w) // 2 + 8
    for p, q, t in ((peaks[0], peaks[1], "two"), (peaks[1], peaks[2], "three")):
        for v in np.concatenate([np.linspace(p, q, n // 2), np.full(n - n // 2 + 6, q)]):
            show(i, v, w, "at %.1f GHz: %s half waves\nalong the box" % (q, t) if v == q else "climbing")
            i += 1
    line.set_data(f, db(big))
    mode["upto"] = False
    w = "4  The sweep lies between the second ring and the third. There the field is weaker, but it is there: the lid joins what it was meant to part."
    for u in np.linspace(0, 1, D.reading(w) + 6):
        show(i, 5.655 + 0.265 * u, w, "through the sweep,\n5.66 to 5.92 GHz")
        i += 1
    lay([boxes[k] for k in ("SH1", "SH2", "SH3")])
    mode.update(boxes=[boxes[k] for k in ("SH1", "SH2", "SH3")], at=False)
    line.set_alpha(0.28), dot.set_data([], [])
    w = "5  So the board has three small ones, and two walls between. Drawn perfect here: the real ones have notches, and only the bench can say."
    for u in np.linspace(0, 1, D.reading(w) + 6):
        show(i, 5.655 + 0.265 * u, w, "through the sweep: no box\nrings here. Pale: the one\nlarge lid, to compare")
        i += 1
    w = "6  They ring too, but higher: the smaller the box, the higher its lowest note. The amplifier's rings at %.1f GHz, clear of the sweep." % first
    for q in marks:
        q.set_visible(True)
    for v in np.concatenate([np.linspace(5.92, first, 34), np.full(D.reading(w) - 34 + 8, first)]):
        show(i, v, w, "the amplifier's frame rings\nat %.1f GHz, where the radar\nsends nothing" % first if v == first else "climbing")
        i += 1
    plt.close(fig)
    D.gif("ring", out, fps=12, colours=56, dither="none", hold=36, folder=FB.OUT)
    return dict(peaks=peaks, first=first)


def threshold():
    """An amplifier in a box that rings is a laser's recipe. The transmitter's shield from the side: the amplifier's output fills the box, the box gives a little back to its input, and the bars show what is
    left of a wave after each trip round. As solved in 3D (sim/field/can_loop.json): between matched ends, typical and cold; then with what the filter behind it sends back; then with the absorber under the lid. The trips are drawn one by one:
    in the real box they overlap, and the wave dies or grows smoothly."""
    import json
    LEAK, IRON = "#d6336c", "#495057"
    L = json.load(open(os.path.join(FB.ROOT, "sim", "field", "can_loop.json")))
    best, real, sheet = L["transmitter, 2200"], L["transmitter, filter in place, none, 2200, L"], max((L["transmitter, filter in place, 0.1 mm of EFG3, 2200, %s" % m] for m in "LC"), key=lambda v: v["loop"][1])
    ring_, (g_typ, g_cold) = best["ring"], best["gain"]
    left = [10 ** (v / 10) for v in (best["loop"][0], best["loop"][1], real["loop"][0], sheet["loop"][1])]     # of the power, after one trip
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "An amplifier in a box that rings is a laser's recipe",
           "The power amplifier under its lid, from the side. The box rings at %.1f GHz, above the sweep, and the amplifier still amplifies there." % ring_, x=0.03,
           foot="computed: the shield solved in 3D, the least lossy box, the amplifier's gain from its data sheet; 1 and 2 between matched ends. Drawn trip by trip: in the real box they overlap")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=D.ORANGE, va="center")
    a = fig.add_axes((0.03, 0.045, 0.50, 0.77))
    a.set_xlim(0, 100), a.set_ylim(4, 79), a.axis("off")
    a.add_patch(plt.Rectangle((4, 9), 92, 5, fc="#2f7d4f", ec="none", zorder=1)), a.text(50, 11.4, "the board", fontsize=11, color="white", ha="center", va="center", zorder=2)
    a.plot([8, 8, 92, 92], [14, 72, 72, 14], color="#868e96", lw=6, solid_joinstyle="round", zorder=3)
    a.text(50, 76.6, "the lid", fontsize=11.5, color=SOFT, ha="center", va="center")
    rubber = a.add_patch(plt.Rectangle((9.2, 66.8), 81.6, 3.6, fc=IRON, ec="none", zorder=4, visible=False))
    rubber_name = a.text(50, 68.6, "plastic full of magnetic powder", fontsize=10, color="white", ha="center", va="center", zorder=5, visible=False)
    xs = np.linspace(8, 92, 200)
    shape = np.sin(np.pi * (xs - 8) / 84)
    mid = 48.5
    a.plot([8, 92], [mid, mid], color="#dfe3e8", lw=0.9, zorder=0)
    pale = [a.fill_between([0], [0], [0])]
    wave, = a.plot([], [], color=LEAK, lw=2.6, zorder=2)
    a.add_patch(plt.Polygon([(42, 15.5), (42, 30.5), (57, 23)], closed=True, fc="white", ec=INK, lw=2.4, zorder=6))
    gain = a.text(53.0, 17.4, "", fontsize=11.5, weight="semibold", color=INK, ha="left", va="center", zorder=7)
    a.plot([24, 42], [23, 23], color=INK, lw=2.4, zorder=5), a.plot([57, 76], [23, 23], color=INK, lw=2.4, zorder=5)
    a.text(23, 23, "in", fontsize=11, color=SOFT, ha="right", va="center"), a.text(77, 23, "out", fontsize=11, color=SOFT, ha="left", va="center")
    # the trip: out of the amplifier, up into the box, back down to its input, through it
    u = np.linspace(0, 1, 60)
    way = np.vstack([np.column_stack([57 + 13 * u, 23 + 0 * u])[::3], np.column_stack([50 + 20 * np.cos(np.pi * u), 23 + 34 * np.sin(np.pi * u)]), np.column_stack([30 + 12 * u, 23 + 0 * u])[::3], np.column_stack([42 + 15 * u, 23 + 0 * u])[::3]])
    a.plot(way[:, 0], way[:, 1], color=LEAK, lw=1.2, ls=(0, (3, 3)), alpha=0.7, zorder=1)
    a.annotate("", (48.5, 57), (51.5, 57), arrowprops=dict(arrowstyle="-|>", color=LEAK, lw=1.6), zorder=4)
    ball, = a.plot([], [], "o", color=LEAK, mec="white", mew=1.4, zorder=8)
    c = fig.add_axes((0.60, 0.145, 0.375, 0.445))
    trips = 12
    c.set_xlim(-0.6, trips + 0.6), c.set_xticks(range(0, trips + 1, 2))
    c.set_xlabel("trips round", labelpad=2), c.set_ylabel("power of the wave (1 at the start)", fontsize=10.5)
    c.axhline(1, color="#adb5bd", lw=1.0, ls=(0, (4, 3)), zorder=0)
    most = c.axhline(4, color=INK, lw=1.0, ls=(0, (2, 2)), zorder=0, visible=False)
    most_name = c.text(-0.4, 4.08, "all that the amplifier can give", fontsize=10, color=INK, ha="left", va="bottom", visible=False)
    bars = c.bar(range(trips + 1), [0] * (trips + 1), width=0.72, color=LEAK, zorder=3)
    sums = fig.text(0.60, 0.765, "", fontsize=13, color=INK, va="top", linespacing=1.5)
    keep = fig.text(0.60, 0.635, "", fontsize=16, weight="semibold", color=LEAK, va="center")
    out, i = [], 0

    def show(size, words, k, u):
        """size: the power of the wave now; k trips are done, u of the next."""
        nonlocal i
        swing = 17 * np.sqrt(min(size, 4) / 4)
        pale[0].remove()
        pale[0] = a.fill_between(xs, mid - swing * shape, mid + swing * shape, color=LEAK, alpha=0.12, lw=0, zorder=0)
        wave.set_data(xs, mid + swing * shape * np.cos(2 * np.pi * i / 13.0))
        at = way[int(round(u * (len(way) - 1)))]
        ball.set_data([at[0]], [at[1]]), ball.set_markersize(4 + 15 * np.sqrt(min(size, 4) / 4) if size > 0.004 else 0)
        state.set_text(words)
        out.append(D.shot(fig))
        i += 1

    g_wet = sheet["loop"][1] - sheet["back"]          # the amplifier's gain at the frequency that is the worst one now, lower than the box's own ring
    db = lambda v: "\u2212%.1f dB" % -v if v < 0 else "+%.1f dB" % v                        # noqa: E731
    scenes = [
        (left[0], "1  A little of the amplifier's output comes back to its input by way of the box, and goes round again. Two thirds are left each time: it dies.", g_typ, best["back"], "of the power is left after a trip"),
        (left[1], "2  In the cold the amplifier gives more. At 100 % a wave would never die: the threshold. This is past it, and grows until there is no more to give.", g_cold, best["back"], "of the power is left after a trip"),
        (left[2], "3  The filter behind it sends a part back too. Now even a warm amplifier can pass the threshold. With light this is a laser.", g_typ, real["back"], "of the power after a trip"),
        (left[3], "4  A thin sheet full of magnetic powder under the lid eats the ringing. Of a wave next to nothing is left after one trip, even in the cold.", g_wet, sheet["back"], "of the power is left after a trip")]
    for no, (x, words, g, back, tail) in enumerate(scenes):
        for b in bars:
            b.set_height(0)
        grows = x > 1
        most.set_visible(grows), most_name.set_visible(grows), rubber.set_visible(no == 3), rubber_name.set_visible(no == 3)
        c.set_ylim(0, 4.35 if grows else 1.09), c.set_yticks([0, 1, 2, 3, 4] if grows else [0, 0.25, 0.5, 0.75, 1])
        gain.set_text("\u00d7 %s" % ("%.0f" % 10 ** (g / 10) if g < 30 else "{:,.0f}".format(round(10 ** (g / 10), -2))))
        sums.set_text("the amplifier: %s\nthe way back through the box: %s" % (db(g), db(back)) + ("\n(the worst is at %.1f GHz now)" % sheet["ring"] if no == 3 else ""))
        keep.set_text(("%.0f %% " % (100 * x) if x > 0.02 else "%.1f %% " % (100 * x)) + tail)
        size = 1.0
        each = 9 if no != 3 else 14
        want = D.reading(words) + 14
        n = 0
        for k in range(trips + 1):
            bars[k].set_height(size)
            if k == trips:
                break
            after = min(size * x, 4.0)
            for q in range(each):
                v = (q + 1) / each
                s = size * (after / size) ** v                                             # smoothly from one trip to the next
                show(s, words, k, v)
                n += 1
            size = after
            if no == 3 and k >= 3:
                break
        for _ in range(max(6, want - n)):
            show(size, words, trips, 0 if not grows else (n % each) / each)
            n += 1
    plt.close(fig)
    D.gif("threshold", out, fps=12, colours=64, dither="none", hold=30, folder=FB.OUT)
    return dict(left=left, ring=ring_, gain=(g_typ, g_cold), back=best["back"], sheet=sheet["back"])


ALL = dict(journey=journey, line=line, back=back, walk_in=walk_in, load=load, ring=ring, threshold=threshold)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
