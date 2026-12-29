#!/usr/bin/env python3
"""The tutorial's figures about one echo, its phase, and how the sweeps are added up. All from simulated samples (tutorial/radar.py).

    python3 tutorial/fig_phase.py [sweep phase rings walk compare hero ...]       -> docs/images/sar/"""
import math
import os
import sys

import numpy as np

import draw as D
import radar as R
from draw import AQUA, BLUE, ECHO, INK, LINE, ORANGE, SENT, SOFT, plt

TURN = R.LAM / 2                                        # m of distance for one turn of phase: 25.9 mm


def corner(x=0.0, y=0.0, z=0.0):
    return np.array([[x, y, z]]), np.array([[1, 0, 1]], complex) * math.sqrt(R.CORNER)


def sweep():
    """One sweep: a delay becomes a tone, the tone a distance."""
    P, S, W = R.farm()
    d = np.load(os.path.join(R.BUILD, "samples.npz"))
    s = d["a"][0, len(d["xh"]) // 2]
    prof = np.abs(R.profiles(s[None, None].astype(complex))[0, 0]) ** 2 * 1000
    r = R.distance()
    fig = plt.figure(figsize=(11, 7.4), dpi=D.DPI, layout="constrained")
    ax = fig.subplot_mosaic([["f", "z", "iq"], ["raw", "raw", "raw"], ["p", "p", "p"]], height_ratios=[1.05, 0.62, 1.15], width_ratios=[1, 1.05, 1.2])
    tau = 2 * R.R0 / R.C * 1e6
    a = ax["f"]
    a.plot([0, 1000], [R.F0 / 1e6, R.F1 / 1e6], color=SENT)
    a.plot([0 + tau, 1000], [R.F0 / 1e6, R.F1 / 1e6 - tau * .265], color=ECHO, lw=1, ls=(0, (4, 3)))
    a.plot([500], [R.FC / 1e6], "s", mfc="none", mec=INK, ms=9)
    a.set(title="1  Sent: one sweep", xlabel="time, µs", ylabel="frequency, MHz", xticks=[0, 500, 1000], yticks=[5655, 5787.5, 5920])
    a.set_yticklabels(["5655", "5787.5", "5920"])
    a.annotate("magnified →", (540, 5784), color=SOFT, fontsize=9.5, va="center")
    a = ax["z"]
    t = np.array([499, 507.0])
    f = lambda t: R.F0 / 1e6 + R.BW / 1e6 * t / 1000                              # noqa: E731
    a.plot(t, f(t), color=SENT)
    a.plot(t, f(t - tau), color=ECHO)
    x0 = 503.5
    a.annotate("", (x0, f(x0)), (x0, f(x0 - tau)), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2, shrinkA=0, shrinkB=0))
    a.annotate("", (x0, f(x0)), (x0 + tau, f(x0)), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2, shrinkA=0, shrinkB=0))
    thin = dict(arrowstyle="-", color="#9c9c9c", lw=0.9, shrinkB=2)
    a.annotate("%.2f µs late" % tau, (x0 + tau / 2, f(x0)), (501.4, 5789.05), ha="center", arrowprops=thin)
    a.annotate("%.0f kHz lower" % (R.K * tau * 1e-6 / 1e3), (x0, f(x0 - tau / 2)), (505.4, 5787.1), ha="center", arrowprops=thin)
    a.text(499.6, f(499.6) + 0.16, "sent", ha="center"), a.text(501.6, f(499.6) - 0.36, "echo", ha="center")
    a.set(title="2  Its echo from 300 m is late", xlabel="time, µs", ylabel="frequency, MHz", xticks=[499, 501, 503, 505, 507])
    a = ax["iq"]
    t = np.linspace(0, 8, 1200)
    ph = 2 * np.pi * (R.K * tau * 1e-6 * t * 1e-6) + 0.6
    a.plot(t, np.cos(ph), color="#0d6b52"), a.plot(t, np.sin(ph), color="#5fae93")            # both are the tone: two greens, as in the second tutorial
    a.text(8.1, np.cos(ph[-1]), "I", va="center"), a.text(8.1, np.sin(ph[-1]), "Q", va="center")
    a.set(title="3  Mixed together: a 530 kHz tone", xlabel="time, µs", yticks=[], ylim=(-1.25, 1.25))
    a = ax["raw"]
    t = (np.arange(R.N)) / R.N * 1000
    a.plot(t, s.real * 1e6, color=AQUA, lw=0.7)
    a.set(title="4  What one sweep over the whole farm gives (I shown; thinned to %d samples): every echo's tone on top of the others" % R.N, xlabel="time, µs", ylabel="voltage, relative", xlim=(0, 1000))
    a = ax["p"]
    m = (r > 255) & (r < 340)
    a.plot(r[m], 10 * np.log10(prof[m]), color=AQUA, lw=1.6)
    a.set(title="5  Its Fourier transform: the pitch of a tone is a distance (the simulated farm lies between 267 and 338 m)", xlabel="distance from the drone, m", ylabel="dBm at the antenna", xlim=(255, 340))
    a.set_ylim(-160, -78)
    a.grid(axis="y"), a.set_axisbelow(True)
    slant = lambda y, z=0.0: math.hypot(R.Y0 + y, R.H - z)                         # noqa: E731
    for y, z, name, up in ((R.FENCE, 0.9, "fence", 6), (-24.0, 0.5, "reflector, trees", 6), (R.TRACTOR[1] - 1, 0, "tractor", 6), (R.BARN["y"][0], 0, "barn", 6), (13.0, .5, "reflector", 6)):
        q = slant(y, z)
        v = 10 * np.log10(prof[(r > q - .6) & (r < q + .6)].max())
        a.annotate(name, (q, v), (q, v + up), ha="center", fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color="#9c9c9c", lw=0.8, shrinkB=2))
    D.png("sweep", fig, colours=128)


def phase():
    """One reflector, 16 m of flight: the size of its echo says nothing, its phase turns four times there and four times back."""
    P, S = corner()
    xs = R.track(16.0)
    prof = R.profiles(R.samples(P, S[:, :1] * R.GH, xs, rng=np.random.default_rng(5)))[0]
    r = R.distance()
    rr = np.sqrt(xs ** 2 + R.R0 ** 2)
    val = np.array([np.interp(q, r, p.real) + 1j * np.interp(q, r, p.imag) for q, p in zip(rr, prof * 1)])
    # the bins between are filled by linear interpolation of a smooth function: 8 bins to a cell
    val /= abs(val).max()
    turns = 2 * (rr - R.R0) / R.LAM
    top = np.abs(prof).max()
    frames = []
    fig = plt.figure(figsize=(9.6, 6.0), dpi=D.DPI)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1], left=0.075, right=0.97, top=0.93, bottom=0.095, wspace=0.2, hspace=0.42)
    a, b, c, d = (fig.add_subplot(g) for g in gs)
    a.set(title="From above: the drone passes a corner reflector 300 m away", xlim=(-10, 10), ylim=(-0.2, 1.3), xlabel="along the track, m", yticks=[], xticks=[-8, -4, 0, 4, 8])
    a.spines["left"].set_visible(False)
    a.plot([-8, 8], [0, 0], color=LINE, lw=3)
    a.plot(0, 1, marker="^", ms=13, color=ORANGE, clip_on=False), a.text(0.5, 1.0, "reflector", va="center")
    a.plot([0, 0], [0, 1], color="#9c9c9c", lw=0.9, ls=(0, (6, 4)))
    ray, = a.plot([], [], color=SENT, lw=1.4)
    craft, = a.plot([], [], "o", ms=12, color=SENT)
    say = a.text(-9.8, 0.58, "", fontsize=12, linespacing=1.6)
    b.set(title="The echo as an arrow", xlim=(-1.3, 1.3), ylim=(-1.3, 1.3), xticks=[], yticks=[], aspect="equal")
    for sp in b.spines.values():
        sp.set_visible(False)
    th = np.linspace(0, 2 * np.pi, 200)
    b.plot(np.cos(th), np.sin(th), color="#cfcfcf", lw=1), b.plot([-1.15, 1.15], [0, 0], color=LINE, lw=1), b.plot([0, 0], [-1.15, 1.15], color=LINE, lw=1)
    b.text(1.18, 0, "I", va="center", color=SOFT), b.text(0, 1.18, "Q", ha="center", color=SOFT)
    arrow = b.annotate("", (1, 0), (0, 0), arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.8", color=ORANGE, lw=3, shrinkA=0, shrinkB=0))
    m = (r > 296.5) & (r < 303.5)
    c.set(title="Its size over distance: hardly moves", xlim=(297, 303), ylim=(0, 1.12), xlabel="distance, m", yticks=[])
    c.spines["left"].set_visible(False)
    c.plot(r[m], np.abs(prof[len(xs) // 2][m]) / top, color="#cfcfcf", lw=1.6)
    line, = c.plot([], [], color=ORANGE)
    c.text(301.0, 0.62, "the whole pass shifts\nit by %.2f m" % (turns[0] * TURN), color=SOFT, fontsize=10, va="center")
    d.set(title="Its phase: a parabola", xlim=(-8.3, 8.3), ylim=(-0.25, 4.6), xlabel="along the track, m", ylabel="turns")
    d.grid(axis="y"), d.set_axisbelow(True)
    d.plot(xs, turns, color="#cfcfcf", lw=1.6)
    trail, = d.plot([], [], color=ORANGE)
    dot, = d.plot([], [], "o", ms=9, color=ORANGE, mec="white", mew=1.5)
    un = np.unwrap(np.angle(val)) / (2 * np.pi)
    un -= un[len(un) // 2] - turns[len(turns) // 2]
    for i in np.linspace(0, len(xs) - 1, 64).astype(int):
        ray.set_data([xs[i], 0], [0, 1]), craft.set_data([xs[i]], [0])
        say.set_text("R = %.3f m\n%.1f mm more than at the\nnearest point, there and\nback %.2f wavelengths" % (rr[i], (rr[i] - R.R0) * 1000, turns[i]))
        z = val[i] * np.exp(-1j * np.angle(val[len(val) // 2]))
        arrow.xy = (z.real, z.imag)
        line.set_data(r[m], np.abs(prof[i][m]) / top)
        trail.set_data(xs[:i + 1], un[:i + 1]), dot.set_data([xs[i]], [un[i]])
        frames.append(D.shot(fig))
    print("phase over the pass: %.2f turns by geometry, %.2f from the samples" % (turns[0], un[0]))
    D.gif("phase", frames, fps=10, colours=64, dither="none")


def rings():
    """What each sweep says about the ground near the reflector, and their sum: interference, done by the computer."""
    P, S = corner()
    xs = R.track(40.0)[::24]
    prof = R.profiles(R.samples(P, S[:, :1] * R.GH, xs, rng=np.random.default_rng(5)))
    x, y = np.arange(-1.5, 1.5001, 0.0125), np.arange(-0.10, 0.10001, 0.002)
    X, Y = np.meshgrid(x, y)
    Q = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1)
    each = np.stack([R.focus(prof[:, i:i + 1], xs[i:i + 1], Q, window=False)[0].reshape(X.shape) for i in range(len(xs))])
    each /= np.abs(each).max()                          # its phase at a spot: 4 pi / lambda times (the reflector's distance less the spot's). The picture is its real part
    fig = plt.figure(figsize=(9.6, 6.1), dpi=D.DPI)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.5, 1], height_ratios=[1, 1], left=0.075, right=0.975, top=0.93, bottom=0.095, wspace=0.17, hspace=0.42)
    a, b, c, d = (fig.add_subplot(g) for g in gs)
    ex = (x[0], x[-1], y[0] * 100, y[-1] * 100)
    kw = dict(extent=ex, origin="lower", aspect="auto", cmap=field_map(), vmin=-1, vmax=1)
    i1, i2 = a.imshow(each[0].real, **kw), c.imshow(each[0].real, **kw)
    for q in (a, c):
        q.set(ylabel="across, cm"), q.plot(0, 0, marker="+", ms=16, mew=2, color=INK)
    c.set_xlabel("along the track, m")
    a.set_title("One echo: rings round the drone, 2.8 cm apart")
    t2 = c.set_title("")
    b.set(xlim=(-22, 22), ylim=(-0.25, 1.35), yticks=[], title="Where the drone is"), b.spines["left"].set_visible(False)
    b.set_xlabel("along the track, m")
    b.plot(0, 1, marker="^", ms=12, color=ORANGE)
    b.plot([-20, 20], [0, 0], color=LINE, lw=3)
    flown, = b.plot([], [], color=SENT, lw=3)
    craft, = b.plot([], [], "o", ms=11, color=SENT)
    ray, = b.plot([], [], color=SENT, lw=1.2)
    d.set(xlim=(x[0], x[-1]), ylim=(0, 1.08), yticks=[0, 0.5, 1], xlabel="along the track, m", title="The sum's size, along the track")
    d.grid(axis="y"), d.set_axisbelow(True)
    cut, = d.plot([], [], color=ORANGE)
    row = len(y) // 2
    frames = []
    for n in np.unique(np.round(np.linspace(1, len(xs), 44)).astype(int)):
        s = each[:n].mean(0)
        i1.set_data(each[n - 1].real), i2.set_data(s.real)
        t2.set_text("The sum of the first %d, %.0f m of track" % (min(n * 24, len(R.track(40.0))), xs[n - 1] - xs[0]))
        flown.set_data([xs[0], xs[n - 1]], [0, 0]), craft.set_data([xs[n - 1]], [0]), ray.set_data([xs[n - 1], 0], [0, 1])
        cut.set_data(x, np.abs(s[row]))
        frames.append(D.shot(fig))
    D.gif("rings", frames, fps=7, colours=64, dither="none", hold=10)


def field_map(n=17):
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("field", ["#0f4a96", "#338ced", "#9dc8f7", "#f7f7f7", "#f6b3a8", "#ec4647", "#8f1d22"], N=n)


def walk():
    """The arrows of 40 m of track laid head to tail: as they come, and with a place's distances undone."""
    P, S = corner()
    xs = R.track(40.0)
    prof = R.profiles(R.samples(P, S[:, :1] * R.GH, xs, rng=np.random.default_rng(5)))
    sums = []
    for px in (0.0, 0.0, 0.25, 1.0):
        one = np.array([R.focus(prof[:, i:i + 1], xs[i:i + 1], np.array([[px, 0.0, 0.0]]), window=False)[0, 0] for i in range(0, len(xs), 6)])
        if not sums:                                    # the distance's phase put on again: the echoes as received
            one = one * np.exp(4j * np.pi * (np.hypot(xs[::6], R.R0) - R.R0) / R.LAM)
        sums.append(one)
    n, size = len(sums[0]), np.abs(sums[1]).mean()
    turn = np.exp(-1j * np.angle(sums[1].sum()))
    ones = [s * turn / size for s in sums]
    sums = [np.concatenate([[0], np.cumsum(s) / n]) for s in ones]
    names = ("As received", "Undone for the\nreflector's place", "Undone for a place\n0.25 m beside it", "Undone for a place\n1 m beside it")
    fig, ax = plt.subplots(2, 4, figsize=(9.6, 5.0), dpi=D.DPI, height_ratios=[1, 2.0])
    fig.subplots_adjust(left=0.01, right=0.99, top=0.83, bottom=0.02, wspace=0.05, hspace=0.12)
    lines, tips, txt, now = [], [], [], []
    for k, name in enumerate(names):
        a, b = ax[0, k], ax[1, k]
        for q in (a, b):
            q.set(aspect="equal", xticks=[], yticks=[])
            for sp in q.spines.values():
                sp.set_visible(False)
        th = np.linspace(0, 2 * np.pi, 100)
        a.set(xlim=(-2.1, 2.1), ylim=(-1.1, 1.1)), a.plot(np.cos(th), np.sin(th), color="#cfcfcf", lw=1)
        a.set_title(name, loc="center")
        now.append(a.annotate("", (1, 0), (0, 0), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.6", color=ORANGE, lw=2.4, shrinkA=0, shrinkB=0)))
        lo, z = -0.12 if k == 1 else -0.6, 5 if k in (0, 3) else 1
        b.set(xlim=(lo / z, (lo + 1.2) / z), ylim=(-0.62 / z, 0.52 / z))
        b.plot(0, 0, "o", ms=5, color="#9c9c9c")
        lines.append(b.plot([], [], color="#8a8a8a", lw=1.5)[0])
        tips.append(b.annotate("", (0, 0), (0, 0), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.6", color=INK, lw=2.2, shrinkA=0, shrinkB=0)))
        txt.append(b.text((lo + 0.6) / z, -0.58 / z, "", fontsize=12, ha="center"))
    head = fig.text(0.012, 0.955, "", fontsize=12, color=SOFT)
    frames = []
    for k in np.unique(np.round(np.linspace(1, n, 72)).astype(int)):
        for ar, ln, tp, tx, s, o in zip(now, lines, tips, txt, sums, ones):
            ar.xy = (o[k - 1].real, o[k - 1].imag)
            ln.set_data(s[:k + 1].real, s[:k + 1].imag)
            tp.xy = (s[k].real, s[k].imag)
            tx.set_text("sum: %.0f %%%s" % (100 * abs(s[k]), "  (drawn 5 × larger)" if tx in (txt[0], txt[3]) else ""))
        head.set_text("Above: the echo of the moment. Below: %4.1f m of track, its echoes laid head to tail" % (k * 6 * R.STEP))
        frames.append(D.shot(fig))
    print("sums at the end:", [round(float(abs(s[-1])), 3) for s in sums])
    D.gif("walk", frames, fps=10, colours=48, dither="none", hold=14)


def db(img, ref=None, lo=-32, hi=8):
    p = 20 * np.log10(np.abs(img) + 1e-30)
    ref = 10 * math.log10(np.mean(np.abs(img) ** 2)) if ref is None else ref
    return np.clip((p - ref - lo) / (hi - lo), 0, 1), ref


def level(img, x, y):
    """The mean power of the open grass in dB: the pictures' grey."""
    X, Y = np.meshgrid(x, y)
    m = (X > 8) & (X < 40) & (Y > -30.5) & (Y < -27)
    return 10 * math.log10(np.mean(np.abs(img[m]) ** 2))


def matrix():
    """What the recorder holds after the pass, every sweep's transform beside the next: sizes, and round one reflector the phase."""
    d = np.load(os.path.join(R.BUILD, "samples.npz"))
    xh, r = d["xh"], R.distance()
    p = R.profiles(d["a"][:1, ::6].astype(complex))[0]
    m = (r > 266) & (r < 339)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.0, 4.4), dpi=D.DPI, width_ratios=[1.25, 1, 0.24], layout="constrained")
    v = 20 * np.log10(np.abs(p[:, m]).T + 1e-30)
    a.imshow(v, origin="lower", aspect="auto", extent=(xh[0], xh[-1], 266, 339), cmap="gray", vmin=np.percentile(v, 2), vmax=np.percentile(v, 99.7))
    a.set(title="Sizes: only stripes, every thing at its distance", xlabel="where the drone was, m", ylabel="distance, m")
    cx, cy = R.CORNERS[1]                               # alone, the reflector behind the lane
    P, S = corner(cx, cy, 0.5)
    xs = R.track(40.0)
    q = R.profiles(R.samples(P, S[:, :1] * R.GH, xs, rng=np.random.default_rng(5))[:, ::6])[0]
    near = math.hypot(R.Y0 + cy, R.H - 0.5)
    m = (r > near - 1.0) & (r < near + 1.6)
    q = q[:, m] * np.exp(-4j * np.pi * near / R.LAM)
    col = plt.get_cmap("twilight_shifted")((np.angle(q).T / (2 * np.pi)) % 1.0)[..., :3]
    w = np.clip(np.abs(q).T / np.abs(q).max() * 1.6, 0, 1)[..., None]
    b.imshow(col * w + (1 - w), origin="lower", aspect="auto", extent=(xs[0], xs[-1], near - 1.0, near + 1.6), interpolation="bilinear")
    b.plot(xs, np.hypot(xs - cx, near), color=INK, lw=1, ls=(0, (5, 4)))
    b.set(title="One reflector alone, its phase as colour", xlabel="where the drone was, m", ylabel="distance, m", ylim=(near - 1.0, near + 1.6))
    k = np.arange(-1, 1, 0.01)
    X, Y = np.meshgrid(k, k)
    rr = np.hypot(X, Y)
    dial = plt.get_cmap("twilight_shifted")((np.arctan2(Y, X) / (2 * np.pi)) % 1.0)
    dial[..., 3] = ((rr < 1) & (rr > 0.55)).astype(float)
    c.imshow(dial, origin="lower", extent=(-1, 1, -1, 1))
    c.set(xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect="equal"), c.axis("off")
    for ang, s in ((0, "0"), (90, "¼"), (180, "½"), (270, "¾")):
        c.text(1.33 * math.cos(math.radians(ang)), 1.33 * math.sin(math.radians(ang)), s, ha="center", va="center", color=SOFT)
    c.text(0, 0, "turn", ha="center", va="center", color=SOFT, fontsize=9)
    D.png("matrix", fig, colours=250)


def compare():
    """The same samples three times: sizes only; with phase; with phase and a track that is wrong by a centimetre."""
    d = np.load(os.path.join(R.BUILD, "samples.npz"))
    p, xh = R.profiles(d["a"][:1].astype(complex)), d["xh"]
    x, y, Q = R.grid()
    s = np.linspace(0, 1, len(xh))
    rng = np.random.default_rng(2)
    wander = sum(rng.normal() / k * np.sin(2 * math.pi * k * s + rng.uniform(0, 6.28)) for k in range(1, 7))
    wander *= 0.010 / wander.std()
    sh = (len(y), len(x))
    shots = [("Sizes only, phase thrown away", R.focus(p, xh, Q, phase=False)[0].reshape(sh)), ("With the phase", R.focus(p, xh, Q)[0].reshape(sh)),
             ("With the phase, but the drone believed\n1 cm (rms) from where it was", R.focus(p, xh, Q, ys=wander)[0].reshape(sh))]
    fig, ax = plt.subplots(1, 3, figsize=(12.6, 4.15), dpi=D.DPI, sharey=True, layout="constrained")
    for a, (name, im) in zip(ax, shots):
        g, _ = db(im, level(im, x, y), -20 if "only" in name else -26, 14 if "only" in name else 16)
        a.imshow(g, origin="lower", extent=(x[0], x[-1], y[0], y[-1]), cmap="gray", vmin=0, vmax=1, interpolation="lanczos")
        a.set_title(name, fontsize=12), a.set_xlabel("along the track, m")
        for sp in a.spines.values():
            sp.set_visible(False)
    for u, v, words in ((-23, 17, "shadow of\nthe barn"), (-30, -16, "pond"), (3.5, 20, "lane"), (24, 7.5, "shadows of six trees")):
        ax[1].text(u, v, words, color="white", fontsize=10, ha="center", va="center", linespacing=1.15, bbox=dict(fc=(0, 0, 0, 0.55), ec="none", pad=1.6))
    ax[0].set_ylabel("across the track, m")
    D.png("compare", fig)


def twice():
    """The same sum in both directions of the picture: across a sweep it is the frequency that is changed step by step, across a flight the place. In both a thing one cell beside the asked spot
    turns its arrows once round, and they cancel. The arrows and the curves are the sums themselves, with every step weighed alike."""
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    fig.text(0.03, 0.952, "The same sum, done twice: sharp in distance by the sweep, sharp along the track by the flight", fontsize=16, weight="semibold", va="center")
    fig.text(0.03, 0.906, "Ask one spot: turn every echo back by the phase that a thing there would have, and add. If it is there, the arrows agree. One cell beside it they go once round, and cancel.", fontsize=11, color=SOFT, va="center")
    fig.text(0.985, 0.018, "computed for this radar: 265 MHz, 40 m of track, 300 m away; no fading at the ends, which would make both peaks 1.44 times as wide", fontsize=9.5, color=SOFT, ha="right", va="center")
    cell_r, cell_x = R.C / (2 * R.BW), R.LAM * R.R0 / (2 * R.AP)
    f, xs = np.linspace(R.F0, R.F1, 1500), np.linspace(-R.AP / 2, R.AP / 2, 3636)
    by_r = lambda d: np.exp(4j * np.pi * d * (f - R.FC) / R.C)                                   # noqa: E731  what is left of a thing's phase when it stands d beside the spot that is asked
    by_x = lambda d: np.exp(4j * np.pi * (np.hypot(R.R0, xs) - np.hypot(R.R0, xs - d)) / R.LAM)  # noqa: E731
    for x0, name, step, unit, u, ph, cell, colour, formula, ask, where in (
            (0.075, "One sweep: 265 MHz", "the frequency, MHz", 1e6, f, by_r, cell_r, SENT, r"$\Delta R=\frac{c}{2B}$", "nearer or farther", "farther"),
            (0.560, "One flight: 40 m", "the drone's place along the track, m", 1.0, xs, by_x, cell_x, ECHO, r"$\Delta x=\frac{\lambda R}{2L}$", "to the left or right", "to its left")):
        w = 0.41
        fig.text(x0, 0.838, name, fontsize=14.5, weight="semibold", color=colour, va="center")
        a = fig.add_axes((x0, 0.485, w, 0.315))
        v = u / unit
        wide = 1.09 * (v[-1] - v[0])
        a.set(xlim=(v[0] - 0.045 * (v[-1] - v[0]), v[-1] + 0.045 * (v[-1] - v[0])), ylim=(-0.25, 2.95), yticks=[], xlabel="what is changed step by step: " + step)
        a.spines["left"].set_visible(False)
        at = np.linspace(0, len(u) - 1, 11).astype(int)
        q = 0.32 * wide * (0.315 * 7.2 / 3.2) / (w * 12.8)                                       # as long across as it is up, on the paper
        for y, d, words in ((2.05, 0.0, "a thing at the spot: every arrow the same way"), (0.55, cell, "a thing %.2f m %s: once round" % (cell, where))):
            for k, c in zip(at, ph(d)[at] * 1j):
                a.annotate("", (v[k] + q * c.real, y + 0.32 * c.imag), (v[k] - q * c.real, y - 0.32 * c.imag), arrowprops=dict(arrowstyle="-|>", color=colour if d == 0 else INK, lw=2.2, shrinkA=0, shrinkB=0, mutation_scale=13))
            a.text(v[0] - q, y + 0.55, words, fontsize=11.5, color=INK, va="center")
        b = fig.add_axes((x0, 0.095, w, 0.265))
        d = np.linspace(-3.2, 3.2, 801) * cell
        b.plot(d, [abs(ph(e).mean()) for e in d], color=colour, lw=2.8)
        b.axhline(0, color=LINE, lw=0.9, zorder=0)
        b.plot([0, 0], [0, 1], color=INK, lw=0.9, ls=(0, (3, 3)))
        b.annotate("", (cell, 0.0), (0, 0.0), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1.6, shrinkA=0, shrinkB=0))
        b.text(3.15 * cell, 0.70, formula[:-1] + r"=%.2f\,\mathrm{m}$" % cell, fontsize=19, color=INK, va="center", ha="right")
        b.set(xlim=(d[0], d[-1]), ylim=(-0.06, 1.08), yticks=[0, 1], yticklabels=["0", "all"], ylabel="length of the sum", xlabel="how far beside the spot the thing stands (%s), m" % ask)
    D.png("twice", fig)


ALL = dict(sweep=sweep, phase=phase, rings=rings, walk=walk, matrix=matrix, compare=compare, twice=twice)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
