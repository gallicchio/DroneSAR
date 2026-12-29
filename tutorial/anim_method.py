#!/usr/bin/env python3
"""Films for the first tutorial that explain an idea on made-up, small examples: python3 tutorial/anim_method.py [pair]
docs/images/sar/NAME.gif, docs/slides/NAME.mp4. Everything drawn is computed; the numbers are the radar's own (tutorial/radar.py)."""
import math
import sys

import matplotlib.pyplot as plt
import numpy as np

import diagram as G
import draw as D
import radar as R

A_, B_ = D.ORANGE, D.VIOLET                               # the two reflectors
INK, SOFT, LINE_ = D.INK, D.SOFT, D.LINE
APART = 5.0                                               # m between them, along the track
XA, XB = -APART / 2, APART / 2


def pair_numbers():
    """What the film and the README say: how much the two distances ever differ, against a cell of distance; how often the arrow of the wrong one turns over the flight; how wide a peak is."""
    x = np.linspace(-R.AP / 2, R.AP / 2, 2001)
    ra, rb = np.hypot(R.R0, x - XA), np.hypot(R.R0, x - XB)
    return dict(differ=float(np.abs(ra - rb).max()), cell=R.C / (2 * R.BW), turns=float(np.ptp(2 * (ra - rb)) / R.LAM), wide=R.LAM * R.R0 / (2 * R.AP))


def pair():
    """Two reflectors at the same distance, 5 m apart along the track: one sweep has one peak for both. As the drone passes, their arrows turn at different moments; turned back
    for the place of one, its arrows line up and the other's curl up. Then for the other; then for every place along the track. Drawn: each echo alone, and the sum, which is what is measured."""
    num = pair_numbers()
    k = 4 * math.pi / R.LAM
    n = int(round(R.AP / R.STEP))
    xs = np.linspace(-R.AP / 2, R.AP / 2, n)
    dist = lambda place: np.hypot(R.R0, xs - place)       # noqa: E731
    sa, sb = np.exp(1j * (k * (dist(XA) - R.R0) + 0.6)), np.exp(1j * (k * (dist(XB) - R.R0) + 0.6 + k * (dist(XA) - dist(XB))[-1]))      # in step in the last sweep, which stays in view
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Two things at one distance: the flight tells them apart",
           "A sweep sorts echoes by distance and by nothing else. What A and B do not share is when their distance changes as the drone flies past.", x=0.03,
           foot="computed for two equal reflectors %.0f m away, %.0f m of track; the distance is not drawn to scale" % (R.R0, R.AP))
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=D.ORANGE, va="center")
    # the ground from above
    a = fig.add_axes((0.05, 0.47, 0.42, 0.325))
    a.set_xlim(-22, 22), a.set_ylim(-0.42, 1.28), a.set_yticks([])
    for s in ("left",):
        a.spines[s].set_visible(False)
    a.set_xlabel("along the track, m", labelpad=1)
    a.plot([-20, 20], [0, 0], color=SOFT, lw=1.2, ls=(0, (4, 3)))
    a.text(-21.5, 0.5, "%.0f m" % R.R0, fontsize=11, color=SOFT, va="center")
    for x, c, s in ((XA, A_, "A"), (XB, B_, "B")):
        a.plot([x], [1.0], "o", ms=12, color=c, zorder=5), a.text(x, 1.10, s, fontsize=13, weight="semibold", color=c, ha="center", va="bottom")
    rays = [a.plot([], [], color=c, lw=1.6, alpha=0.8)[0] for c in (A_, B_)]
    drone, = a.plot([], [], marker=(3, 0, -90), ms=15, color=INK, ls="", zorder=6)
    ray_text = a.text(21.5, 1.13, "", fontsize=11, color=INK, ha="right", va="center", linespacing=1.4)
    # one sweep, sorted by distance
    b = fig.add_axes((0.56, 0.50, 0.41, 0.28))
    b.set_xlim(R.R0 - 6, R.R0 + 6), b.set_ylim(0, 2.6), b.set_yticks([])
    b.set_xlabel("distance, m", labelpad=1)
    b.set_title("the newest sweep, sorted by distance", loc="left", fontsize=11.5, weight="semibold", pad=6)
    peak, = b.plot([], [], color=INK, lw=2.2)
    b.text(R.R0 + 2.0, 1.75, "one peak for both: they\nnever differ by more than\n%.2f m, and a cell is %.2f m.\nIt flickers: the two beat." % (num["differ"], num["cell"]), fontsize=10.5, color=SOFT, va="center", linespacing=1.3)
    rr = np.linspace(R.R0 - 6, R.R0 + 6, 900)
    # how the arrows turn
    c1 = fig.add_axes((0.05, 0.245, 0.42, 0.105)), fig.add_axes((0.05, 0.105, 0.42, 0.105))
    fig.text(0.05, 0.378, "each one's arrow, seen from the side", fontsize=11.5, weight="semibold", color=INK, va="center")
    waves = []
    for ax, s, col, name, x0 in ((c1[0], sa, A_, "A", XA), (c1[1], sb, B_, "B", XB)):
        ax.set_xlim(-22, 22), ax.set_ylim(-1.35, 1.35), ax.set_yticks([])
        ax.axhline(0, color=LINE_, lw=0.8, zorder=0)
        ax.axvline(x0, color=col, lw=1.0, ls=(0, (3, 3)))
        ax.text(-21.8, 0.0, name, fontsize=12, weight="semibold", color=col, va="center", ha="left")
        waves.append((ax.plot([], [], color=col, lw=1.3)[0], s.real))
    c1[0].set_xticklabels([]), c1[1].set_xlabel("along the track, m", labelpad=1)
    # the sums
    d = fig.add_axes((0.56, 0.085, 0.41, 0.305))
    d.set_xlim(-0.40, 1.08), d.set_ylim(-0.30, 0.30), d.set_aspect("equal", adjustable="box"), d.axis("off")
    title_d = fig.text(0.56, 0.41, "", fontsize=11.5, weight="semibold", color=INK, va="center")
    path = [d.plot([], [], color=c, lw=w, zorder=z, solid_capstyle="round")[0] for c, w, z in ((A_, 3.0, 4), (B_, 3.0, 5))]
    ends = [d.text(0, 0, "", fontsize=11.5, weight="semibold", color=c, va="center") for c in (A_, B_)]
    lens = fig.add_axes((0.565, 0.125, 0.095, 0.169))     # the wrong one's sum again, magnified
    half = 0.0086
    larger = (0.095 * 12.8 / (2 * half)) / min(0.41 * 12.8 / 1.48, 0.305 * 7.2 / 0.60)
    lens.set_xlim(-half, half), lens.set_ylim(-half, half), lens.set_xticks([]), lens.set_yticks([]), lens.set_aspect("equal")
    for s in lens.spines.values():
        s.set_visible(True), s.set_color(SOFT), s.set_linewidth(1.0)
    curl, = lens.plot([], [], lw=1.6)
    tip, = lens.plot([], [], "o", ms=7, color=INK)
    lens_text = fig.text(0.565, 0.107, "", fontsize=10.5, color=SOFT, ha="left", va="center")
    lens.set_visible(False)
    # the image along the track
    e = fig.add_axes((0.56, 0.105, 0.41, 0.26))
    e.set_xlim(-8, 8), e.set_ylim(0, 1.25), e.set_yticks([]), e.set_xlabel("place asked for, m along the track", labelpad=1)
    line, = e.plot([], [], color=INK, lw=2.0)
    marks = [e.text(x, 1.04, s, fontsize=13, weight="semibold", color=c, ha="center", va="bottom", alpha=0) for x, c, s in ((XA, A_, "A"), (XB, B_, "B"))]
    e.set_visible(False)
    places = np.linspace(-8, 8, 1601)
    image = np.array([abs(np.mean((sa + sb) * np.exp(-1j * k * (dist(p) - R.R0)))) for p in places])
    out = []

    def fly(i):
        x = xs[i]
        drone.set_data([x], [0.0])
        for r, x0 in zip(rays, (XA, XB)):
            r.set_data([x, x0], [0.05, 0.97])
        ra, rb = math.hypot(R.R0, x - XA), math.hypot(R.R0, x - XB)
        ray_text.set_text("A: %.2f m\nB: %.2f m" % (ra, rb))
        u = [(rr - r) / num["cell"] for r in (ra, rb)]
        win = [np.sinc(v) + 0.5 * (np.sinc(v - 1) + np.sinc(v + 1)) for v in u]                # a tone under a Hann window, as in the image
        peak.set_data(rr, np.abs(sa[i] * win[0] + sb[i] * win[1]))
        for ln, s in waves:
            ln.set_data(xs[:i + 1], s[:i + 1])

    def sums(place, m, names=True):
        back = np.exp(-1j * k * (dist(place) - R.R0))
        for ln, t, s, name in zip(path, ends, (sa, sb), ("A", "B")):
            w = np.concatenate([[0], np.cumsum(s * back)]) / n
            w = w * np.exp(-1j * np.angle(w[-1] if abs(w[-1]) > 0.5 else 1))                 # the right one laid level, for the eye; a turn of the whole sum changes nothing
            q = w[:m + 1]
            ln.set_data(q.real, q.imag)
            straight = abs(place - (XA if name == "A" else XB)) < 0.01
            if straight:
                t.set_position((q[-1].real + 0.03, q[-1].imag)), t.set_text("%s: %d arrows in a row" % (name, m) if m < n else name)
                t.set_ha("left" if q[-1].real < 0.55 else "right"), t.set_position((q[-1].real + (0.03 if q[-1].real < 0.55 else 0), q[-1].imag + (0 if q[-1].real < 0.55 else 0.05)))
            else:
                t.set_text("")
                curl.set_data(q.real - w.real.mean(), q.imag - w.imag.mean()), curl.set_color(ln.get_color())
                tip.set_data([q[-1].real - w.real.mean()], [q[-1].imag - w.imag.mean()])
                lens.set_visible(True), lens_text.set_text("%s, %.0f times larger: turn %d" % (name, larger, 1 + int(num["turns"] * m / n)))

    def shot(words):
        state.set_text(words)
        out.append(D.shot(fig))

    fly(0)
    w1 = "1  A and B are both %.0f m away, %.0f m apart along the track. In every sweep they are one peak." % (R.R0, APART)
    for _ in range(20):
        shot(w1)
    w2 = "2  Fly past. An echo's arrow turns as its distance changes, and stands still when the drone is abreast: A's first, then B's."
    for i in np.linspace(0, n - 1, D.reading(w2) + 16).astype(int):
        fly(i)
        shot(w2)
    title_d.set_text("every sweep turned back for A's place, and laid head to tail")
    w3 = "3  Work out how the arrow of a thing at A must have turned, and turn every sweep back by that. A's arrows line up; B's still turn."
    for m in np.linspace(1, n, D.reading(w3) - 20).astype(int):
        sums(XA, m)
        shot(w3)
    out += [out[-1]] * 20
    title_d.set_text("the same sweeps turned back for B's place")
    w4 = "4  The same recording once more, turned back for B's place. Now B's arrows line up, and A's curl up to nothing."
    for m in np.linspace(1, n, D.reading(w4) - 20).astype(int):
        sums(XB, m)
        shot(w4)
    out += [out[-1]] * 20
    for q in (*path, *ends, lens, lens_text):
        q.set_visible(False)
    e.set_visible(True)
    title_d.set_text("how long the sum is, for each place along the track")
    w5 = "5  Do so for every place along the track: two peaks, %.0f m apart, each %.1f m wide. That is the picture's second direction." % (APART, num["wide"])
    for j in np.linspace(1, len(places), D.reading(w5) - 24).astype(int):
        line.set_data(places[:j], image[:j])
        for t, x in zip(marks, (XA, XB)):
            t.set_alpha(1.0 if places[j - 1] > x + 0.3 else 0.0)
        shot(w5)
    plt.close(fig)
    D.gif("pair", out, fps=12, colours=64, dither="none", hold=36)
    return out


ALL = dict(pair=pair)

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
