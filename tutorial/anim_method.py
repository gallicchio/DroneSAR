#!/usr/bin/env python3
"""Films for the first tutorial that explain an idea on made-up, small examples: python3 tutorial/anim_method.py [pair slits selfcal]
docs/images/sar/NAME.gif, docs/slides/NAME.mp4. Everything drawn is computed; the numbers are the radar's own (tutorial/radar.py)."""
import math
import sys

import matplotlib.pyplot as plt
import numpy as np

import diagram as G
import draw as D
import radar as R

A_, B_ = D.ORANGE, "#8c3a06"                             # the two reflectors: both are echoes, so both are of the echo's colour, light and dark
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


def slits_numbers():
    """What the film and the README say: stripes of two places APART_1 m apart, the spacing at which the last false stripe leaves the beam, the spot."""
    beam = 2 * R.R0 * math.tan(math.radians(17.5))
    return dict(beam=beam, stripes=R.LAM * R.R0 / 2, close=R.LAM / (4 * math.sin(math.radians(17.5))), spot=R.LAM * R.R0 / (2 * R.AP), dish=2 * R.AP)


def slits():
    """One place on the track, two, forty, and then the gaps between them filled: one broad beam, two slits' stripes, a grating's, and a lens. Along the ground at 300 m: how well the echoes that a thing at the
    middle gave agree with a thing at each other place. All computed, near field and all."""
    num, k = slits_numbers(), 4 * math.pi / R.LAM
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "From two slits to a lens: how a flight sharpens a broad beam", "One thing stands on the ground, 300 m from the track. Ask of every other place: could these echoes have come from here?", x=0.03,
           foot="computed: the sum of one reflector's echoes, turned back for each place; its size as a share of the longest it could be, times the panel's own beam")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=D.ORANGE, va="center")
    a = fig.add_axes((0.06, 0.685, 0.72, 0.125))                  # the track
    a.set_xlim(-22, 22), a.set_ylim(-1, 1), a.set_yticks([]), a.spines["left"].set_visible(False)
    a.set_xlabel("places on the track where an echo was taken, m", labelpad=1)
    a.plot([-20, 20], [0, 0], color=SOFT, lw=1.0, ls=(0, (4, 3)), zorder=1)
    dots, = a.plot([], [], "|", ms=22, mew=2.0, color=D.BLUE, zorder=3)
    many = fig.text(0.80, 0.775, "", fontsize=19, weight="semibold", color=D.BLUE, va="center")
    apart = fig.text(0.80, 0.72, "", fontsize=12, color=INK, va="center")
    g = fig.add_axes((0.06, 0.525, 0.72, 0.075))                    # the ground, as bright as the sum
    g.set_yticks([]), g.set_xticks([])
    for q in g.spines.values():
        q.set_visible(True), q.set_color(LINE_)
    from matplotlib.colors import LinearSegmentedColormap
    glow = LinearSegmentedColormap.from_list("ground", ["#ffffff", "#fbd3bf", D.ORANGE, "#a83b08"])
    strip = g.imshow(np.zeros((1, 10)), aspect="auto", cmap=glow, vmin=0, vmax=1, extent=(-110, 110, 0, 1), interpolation="nearest")
    fig.text(0.80, 0.5625, "the ground, 300 m away:\nthe darker, the more likely", fontsize=12, color=INK, va="center", linespacing=1.4)
    e = fig.add_axes((0.06, 0.115, 0.72, 0.385))
    e.set_ylim(0, 1.12), e.set_yticks([]), e.spines["left"].set_visible(False)
    e.set_xlabel("place along the ground, m", labelpad=1)
    env, = e.plot([], [], color=SOFT, lw=1.2, ls=(0, (4, 3)))
    line, = e.plot([], [], color=INK, lw=1.8)
    beam = e.text(0, 0, "", fontsize=11, color=SOFT, va="bottom", ha="left")
    says = fig.text(0.80, 0.31, "", fontsize=13.5, color=INK, va="center", linespacing=1.5)
    out = []
    here = {}

    def look(xs, wide=110.0, words=None, told=None):
        if told is not None:
            says.set_text(told)
        key = (len(xs), float(xs[0]), float(xs[-1]), float(np.sum(xs[::2])), wide)
        if here.get("key") != key:
            here["key"] = key
            p = np.linspace(-wide, wide, 2601)
            tot = np.zeros(p.size, complex)
            for part in np.array_split(xs, max(1, len(xs) // 100)):
                tot += np.exp(1j * k * (np.hypot(R.R0, part)[:, None] - np.hypot(R.R0, part[:, None] - p))).sum(0)
            one = 10 ** (-0.30103 * (np.degrees(np.arctan(p / R.R0)) / 17.5) ** 2)
            v = np.abs(tot) / len(xs) * one
            line.set_data(p, v), env.set_data(p, one)
            strip.set_data(v[None]), strip.set_extent((-wide, wide, 0, 1))
            e.set_xlim(-wide, wide), g.set_xlim(-wide, wide)
            dots.set_data(xs, np.zeros(len(xs)))
            dots.set_markeredgewidth(2.0 if len(xs) < 90 else 1.0)
            many.set_text("1 place" if len(xs) == 1 else "%d places" % len(xs))
        state.set_text(words)
        out.append(D.shot(fig))

    beam.set_position((46, 0.90)), beam.set_text("the panel's own beam")
    w = "1  One echo tells the distance and nothing else. The thing may stand anywhere in the panel's beam: %.0f m of ground." % (round(num["beam"], -1))
    for _ in range(D.reading(w)):
        look(np.array([0.0]), words=w, told="one slit:\na broad patch of light")
    w = "2  Take a second echo a metre further on, and add the two with their phases. Two slits, there and back: stripes, one every %.1f m." % num["stripes"]
    apart.set_text("1 m apart")
    for _ in range(D.reading(w) + 6):
        look(np.array([-0.5, 0.5]), words=w, told="two slits:\nthe thing is here,\nor here, or here")
    w = "3  Move the two places apart, and the stripes draw together: their spacing is the wavelength times 300 m, over twice the gap."
    for gap in [1.0, 1.2, 1.4, 1.7, 2.0, 2.4, 2.8, 3.3, 4.0, 4.0, 4.0, 3.3, 2.8, 2.4, 2.0, 1.7, 1.4, 1.2]:        # in steps: a picture that is new in every frame makes the page's GIF three times as large
        apart.set_text("%.1f m apart" % gap)
        for _ in range(int(math.ceil(D.reading(w) / 18))):
            look(np.array([-gap / 2, gap / 2]), words=w, told="finer stripes,\nand more of them")
    w = "4  More places, a metre apart. The stripes sharpen and stay where they were: a grating. One is true, the others are copies."
    apart.set_text("1 m apart")
    counts = np.unique(np.round(np.geomspace(2, 40, 30)).astype(int))
    for m in counts:
        for _ in range(max(2, int(math.ceil((D.reading(w) + 8) / len(counts))))):
            look(np.arange(m) - (m - 1) / 2, words=w, told="a grating:\nsharp stripes,\nall but one false")
    w = "5  Fill the gaps. Whenever the places are twice as close, the nearest copies stand twice as far off."
    gap, xs = 1.0, np.arange(40) - 19.5
    for turn in range(4):
        between = xs + gap / 2
        steps = 14 if turn < 2 else 10
        for q in np.linspace(0, 1, steps):
            m = int(round(q * len(between)))
            apart.set_text(("1 m apart, gaps filling" if turn == 0 else "%.0f cm apart, gaps filling" % (gap * 100)) if q < 1 else "%.*f cm apart" % (0 if gap > 0.2 else 1, gap * 50))
            look(np.sort(np.concatenate([xs, between[:m]])), words=w, told="copies %.0f m off" % (num["stripes"] / gap) if q < 1 else "copies %.0f m off" % (2 * num["stripes"] / gap))
        for _ in range(8):
            look(np.sort(np.concatenate([xs, between])), words=w)
        xs, gap = np.sort(np.concatenate([xs, between])), gap / 2
    close = 0.040
    xs = np.arange(-R.AP / 2, R.AP / 2 + 1e-9, close)
    apart.set_text("%.0f cm apart" % (close * 100))
    w = "6  Closer than %.0f mm, and wherever the thing stands no copy is left in the beam. That is why the radar sends so many sweeps." % (num["close"] * 1000)
    for _ in range(D.reading(w)):
        look(xs, words=w, told="no copy left")
    w = "7  Look closer: the spot is %.1f m wide, as from an antenna %.0f m long. The slits were open one after another; the phases were kept." % (num["spot"], num["dish"])
    frames = D.reading(w)
    beam.set_text("")
    for i in range(frames):
        look(xs, 110.0 * (1.6 / 110.0) ** min(1.0, i // 3 * 3 / (0.45 * frames)), w, "a lens, %.0f m long,\nmade after the flight" % R.AP)
    plt.close(fig)
    D.gif("slits", out, fps=12, colours=96, dither="none", hold=36)
    return out


def selfcal_data(pictures=14):
    """One flight in wind and a receiver without a base station, from processing/selfcal.py (kept in processing/build; made there in a minute if it is missing): the track's error,
    what the echoes find round by round, one reflector's answers, and the picture on the way from the first round to the last."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(R.HERE), "processing"))
    import flight as F
    import selfcal as S
    rounds, echoes = os.path.join(S.BUILD, "selfcal_rounds.npz"), os.path.join(S.BUILD, "selfcal_echoes_%g_%d.npz" % (S.WIND, S.SEED))
    if not (os.path.exists(rounds) and os.path.exists(echoes)):
        S.farm([S.ROUNDS])
    d, prof = np.load(rounds), np.load(echoes)["prof"].astype(complex)
    b, ph = d["believed"], d["ph"]
    n = len(b)
    w = np.hanning(n + 2)[1:-1]
    mm = R.LAM / (4 * math.pi) * 1e3
    err = S.level(F.apart(b, d["true"]) * 1e3, w)
    at = R.CORNERS[1]
    s = S._answers(prof, b[:, 0].copy(), b[:, 1].copy(), b[:, 2].copy(), np.array([[at[0], at[1], 0.5]]), R.PAD)[0]
    # what this one reflector says by itself: its answers in heaps of 40, the turning of each against the mean
    heap = 40
    q = s[:n // heap * heap].reshape(-1, heap).mean(1)
    say = -np.unwrap(np.angle(q)) * mm
    k = np.arange(len(say)) * heap + heap / 2
    say -= np.polyval(np.polyfit(k, say - np.interp(k, np.arange(n), err), 1), k)       # its own place is not known to a millimetre either: that is a steady drift, and moves the picture only
    x, y = np.arange(-26, 32.01, 0.12), np.arange(-34, 19.41, 0.12)
    X, Y = np.meshgrid(x, y)
    Q = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    way = np.linspace(0, len(ph) - 1, pictures)
    phs = [ph[int(u)] * (1 - u % 1) + ph[min(int(u) + 1, len(ph) - 1)] * (u % 1) for u in way]
    # a steady drift of the phase moves the picture along the track and blurs nothing: it is taken off here, so that the reflector stays where it is, for the eye
    chains = [S.own_slope((s * np.exp(-1j * p))[None], w, 8.0, 321)[0] for p in phs]
    turned = [c / s for c in chains]
    ims = [np.abs(R.focus((prof * p[:, None])[None], b[:, 0], Q, ys=b[:, 1], zs=b[:, 2])[0].reshape(X.shape)) for p in turned]
    kept = os.path.join(R.BUILD, "selfcal_film.npz")
    np.savez(kept, x=x, y=y, at=np.array(at), err=err, say=say, k=k, chains=np.array(chains), found=np.array([-p * mm for p in phs]), ims=np.array(ims, np.float32),
             left=np.array([S.blur(p, d["true"], b) for p in phs]), xs=np.linspace(-R.AP / 2, R.AP / 2, n))
    return np.load(kept)


def selfcal():
    """The drone is not quite where its receiver says. One reflector's arrows bend, its spot smears; the way they bend is the path's error; taken off, the picture sharpens."""
    d = selfcal_data()
    xs, err, chains, ims = d["xs"], d["err"], d["chains"], d["ims"]
    n = len(xs)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "The drone's path, found in the echoes",
           "A picture needs the path to 3 mm. A satellite receiver alone does not give that; the brightest things on the ground do. Radio astronomers call it self-calibration.", x=0.03,
           foot="simulated: the farm 300 m away, a flight in wind, a receiver without a base station")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=D.ORANGE, va="center")
    # the error
    a = fig.add_axes((0.065, 0.50, 0.41, 0.27))
    a.set_xlim(-20, 20), a.set_ylim(min(err.min(), -12) - 5, err.max() + 15)
    a.set_ylabel("distance believed\ntoo long by, mm", fontsize=11), a.set_xlabel("along the track, m", labelpad=1)
    a.axhspan(-3.2, 3.2, color="#eef1f4", zorder=0), a.text(-19.6, -3.9, "what the picture can bear", fontsize=10, color=SOFT, ha="left", va="top")
    true, = a.plot([], [], color=INK, lw=2.0, zorder=3)
    lab = a.text(0.985, 0.955, "", fontsize=11, color=INK, va="top", ha="right", transform=a.transAxes)
    dots, = a.plot([], [], "o", ms=4.2, color=A_, alpha=0.75, ls="", zorder=4)
    found, = a.plot([], [], color=A_, lw=3.4, zorder=5, alpha=0.9)
    # one reflector's arrows
    b = fig.add_axes((0.065, 0.075, 0.41, 0.31))
    b.set_xlim(-0.06, 1.04), b.set_aspect("equal", adjustable="box"), b.axis("off")
    half = 0.5 * 1.10 * (0.31 * 7.2) / (0.41 * 12.8)
    b.set_ylim(-half, half)
    fig.text(0.065, 0.402, "the ringed reflector's 3636 arrows, laid head to tail", fontsize=11.5, weight="semibold", color=INK, va="center")
    b.plot([0, 1], [-half * 0.86] * 2, color=SOFT, lw=1.2), b.text(0.5, -half * 0.82, "all in step", fontsize=10.5, color=SOFT, ha="center", va="bottom")
    chain, = b.plot([], [], color=A_, lw=3.0, solid_capstyle="round")
    total, = b.plot([], [], color=INK, lw=1.2, ls=(0, (4, 3)))
    size = b.text(0.5, half * 0.80, "", fontsize=12, weight="semibold", color=INK, ha="center", va="center")
    full = np.abs(chains[0]).sum()

    def arrows(u, m):
        z = np.concatenate([[0], np.cumsum(chains[u])]) / full
        z = z * np.exp(-1j * np.angle(z[-1]))
        lift = (z.imag.max() + z.imag.min()) / 2
        q = z[:m + 1]
        chain.set_data(q.real, q.imag - lift)
        total.set_data([0, q[-1].real], [-lift, q[-1].imag - lift])
        size.set_text("the sum: %.0f %% of what it could be" % (100 * abs(z[-1])) if m == n else "")
        return abs(z[-1])
    # the picture
    c = fig.add_axes((0.525, 0.075, 0.445, 0.725))
    ex = (d["x"][0], d["x"][-1], d["y"][0], d["y"][-1])
    ref = np.median(ims[-1][ims[-1] > np.percentile(ims[-1], 20)])
    look = lambda im: np.clip((20 * np.log10(im / ref + 1e-9) + 17) / 42, 0, 1)                          # noqa: E731
    shown = c.imshow(look(ims[0]), origin="lower", extent=ex, cmap="gray", vmin=0, vmax=1, interpolation="lanczos", aspect="auto")
    c.set_xticks([]), c.set_yticks([])
    for sp in c.spines.values():
        sp.set_visible(False)
    D.scale(c, at=(0.44, 0.085))
    px, py = d["at"]
    c.add_patch(plt.Circle((px, py), 2.1, fill=False, ec=A_, lw=2.0))
    lens = c.inset_axes((0.012, 0.755, 0.26, 0.235))       # the reflector itself, larger, in the barn's shadow
    lens.set_xticks([]), lens.set_yticks([])
    for sp in lens.spines.values():
        sp.set_visible(True), sp.set_color(A_), sp.set_linewidth(2.0)
    wide = 1.9
    high = wide * (0.235 * 0.725 * 7.2) / (0.26 * 0.445 * 12.8)
    near = lens.imshow(look(ims[0]), origin="lower", extent=ex, cmap="gray", vmin=0, vmax=1, interpolation="lanczos", aspect="auto")
    lens.set_xlim(px - wide, px + wide), lens.set_ylim(py - high, py + high)
    c.plot([px - 2.1, ex[0] + 0.272 * (ex[1] - ex[0])], [py, py], color=A_, lw=1.2)
    out = []

    def shot(words):
        state.set_text(words)
        out.append(D.shot(fig))

    def error(m):
        true.set_data(xs[:m], err[:m])
        j = max(0, min(m, n) - 1)
        lab.set_text("the path's error, less a steady drift" if j > 5 else "")
    w1 = "1  A satellite receiver alone is metres off, which only shifts the picture. What blurs it is that the error changes: by %.0f cm in these 8 seconds." % ((err.max() - err.min()) / 10)
    arrows(0, 0)
    for m in np.linspace(1, n, D.reading(w1) - 4).astype(int):
        error(m)
        shot(w1)
    out += [out[-1]] * 6
    lab.set_text("the path's error, less a steady drift: in a real flight nobody knows it")
    w2 = "2  So every echo is turned back by a slightly wrong distance: the ringed reflector's arrows bend, their sum is short, its spot is smeared."
    for m in np.linspace(1, n, D.reading(w2) - 10).astype(int):
        arrows(0, m)
        shot(w2)
    out += [out[-1]] * 14
    w3 = "3  But a thing that stands still should give arrows that all point one way. How far each is turned says how wrong the path was there."
    k, say = d["k"], d["say"]
    for m in np.linspace(1, len(k), D.reading(w3) - 8).astype(int):
        dots.set_data(np.interp(k[:m], np.arange(n), xs), say[:m])
        shot(w3)
    out += [out[-1]] * 12
    w4 = "4  Ask the brightest spots all together, take off every sweep what they agree on, and make the picture again. The arrows straighten."
    dots.set_alpha(0.25)
    each = max(4, int(math.ceil((D.reading(w4) + 10) / len(ims))))
    for u in range(len(ims)):
        found.set_data(xs, d["found"][u])
        arrows(u, n)
        shown.set_data(look(ims[u])), near.set_data(look(ims[u]))
        for _ in range(each):
            shot(w4)
    w5 = "5  Again, until nothing changes. But for a steady drift, which moves the picture only, the path is right to %.1f mm: it was in the echoes." % d["left"][-1]
    for _ in range(D.reading(w5)):
        shot(w5)
    plt.close(fig)
    D.gif("selfcal", out, fps=12, colours=96, dither="none", hold=36)
    return out


ALL = dict(pair=pair, slits=slits, selfcal=selfcal)

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
