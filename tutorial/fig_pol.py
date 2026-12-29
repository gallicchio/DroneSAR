#!/usr/bin/env python3
"""The tutorial's figures about polarization: python3 tutorial/fig_pol.py [turns kinds images]  -> docs/images/sar/, and the table of what each thing on the farm sends back.
From the simulated samples (radar.py); the drawing of the waves (kinds) is geometry, with the scattering matrices written under it."""
import math
import os
import sys

import numpy as np

import draw as D
import radar as R
from draw import AQUA, BLUE, ECHO, INK, SENT, SOFT, plt
from fig_phase import db, level


def turns():
    """Who sends and who listens, sweep by sweep."""
    fig = plt.figure(figsize=(9.8, 2.5), dpi=D.DPI)
    a = fig.add_axes((0.10, 0.2, 0.89, 0.74))
    ms = R.PRI * 1e3
    a.set(xlim=(0, 4 * ms + 0.02), ylim=(-0.1, 3.05), xlabel="time, ms", yticks=[0.4, 1.4, 2.4], xticks=[0, 1.1, 2.2, 3.3, 4.4])
    a.set_yticklabels(["V receiver", "H receiver", "transmitter"], color=INK)
    a.spines["left"].set_visible(False)
    for k in range(4):
        t0, q = k * ms, "HV"[k % 2]
        t1 = t0 + R.T * 1e3
        a.fill([t0, t1, t1, t0], [2.05, 2.05, 2.85, 2.85], color=SENT, alpha=0.16, lw=0)
        a.plot([t0, t1], [2.1, 2.8], color=SENT)
        a.text(t0 + 0.06, 2.62, "sends " + q, fontsize=11.5, weight="medium")
        for row, name in ((1.0, "H"), (0.0, "V")):
            a.fill([t0, t1, t1, t0], [row + .05, row + .05, row + .8, row + .8], color=ECHO, alpha=0.20 if name == q else 0.09, lw=0)
            a.text((t0 + t1) / 2, row + 0.42, name + q, ha="center", va="center", fontsize=14, weight="medium")
    D.png("pol_turns", fig, colours=128)


KINDS = [("Three plates in a corner", [[1, 0], [0, 1]], "both come back alike"), ("Two plates, level edge", [[1, 0], [0, -1]], "V comes back turned over"),
         ("Two plates, turned by 45°", [[0, 1], [1, 0]], "H and V change places"), ("A twig at 45°", [[.5, .5], [.5, .5]], "only the part along the twig")]


def kinds():
    """What four kinds of thing do to a wave sent with its field level (H) or upright (V), drawn along the line of sight."""
    ax_h, ax_v = np.array([0.66, 0.50]), np.array([0.0, 1.0])                       # H goes into the page: drawn aslant
    fig, ax = plt.subplots(2, 4, figsize=(10.4, 5.1), dpi=D.DPI)
    fig.subplots_adjust(left=0.065, right=0.998, top=0.955, bottom=0.115, wspace=0.03, hspace=0.0)
    s = np.linspace(0, 5.2, 130)
    k = 2 * np.pi / 3.4
    art = []
    for j, (name, m, note) in enumerate(KINDS):
        for i, pol in enumerate("HV"):
            a = ax[i, j]
            a.set(xlim=(-0.9, 7.4), ylim=(-2.9, 2.75), xticks=[], yticks=[], aspect="equal")
            for sp in a.spines.values():
                sp.set_visible(False)
            if i == 0:
                a.set_title(name, loc="center", fontsize=11.5)
            if j == 0:
                fig.text(0.006, 0.76 - 0.42 * i, "%s\nsent" % pol, fontsize=13, weight="medium", va="center")
            e_in = np.array([1.0, 0]) if pol == "H" else np.array([0, 1.0])
            e_out = np.array(m, float) @ e_in
            for y0, e, col, way in ((1.35, e_in, SENT, 1), (-1.55, e_out, ECHO, -1)):
                a.plot([0, 5.2], [y0, y0], color="#bdbdbd", lw=1)
                x = 5.6 if way > 0 else -0.45
                a.annotate("", (x, y0), (x - 0.6 * way, y0), arrowprops=dict(arrowstyle="-|>", color="#9c9c9c", lw=1))
                v = e[0] * ax_h + e[1] * ax_v
                ln, = a.plot([], [], color=col, lw=1.8)
                st = [a.plot([], [], color=col, lw=1.0, alpha=0.75)[0] for _ in range(21)]
                art.append((ln, st, v, y0, way))
            thing(a, j)
        fig.text(0.065 + 0.2332 * (j + 0.5), 0.075, note, ha="center", fontsize=11)
        q = np.array(m) * (2 if j == 3 else 1)
        fig.text(0.065 + 0.2332 * (j + 0.5), 0.028, "S = %s" % ("½ " if j == 3 else "") + "[%d  %d;  %d  %d]" % tuple(q.ravel()), ha="center", fontsize=11, color=SOFT)
    frames = []
    for f in range(24):
        w = 2 * np.pi * f / 24
        for ln, st, v, y0, way in art:
            # sent: runs to the right; back: runs to the left, and leaves the thing with the phase the wave came with
            ph = k * s - w if way > 0 else k * (2 * 5.2 - s) - w
            c = np.cos(ph)
            ln.set_data(s + v[0] * c, y0 + v[1] * c)
            for q, l in enumerate(st):
                n = q * 6 + 3
                l.set_data([s[n], s[n] + v[0] * c[n]], [y0, y0 + v[1] * c[n]])
        frames.append(D.shot(fig))
    D.gif("pol_kinds", frames, fps=12, colours=64, dither="none")


def thing(a, j):
    x, y = 6.35, -0.1
    c = dict(color="#8d939b", ec="#4a4d52", lw=1.0)
    if j == 0:
        a.fill([x + .1, x + .75, x + .1], [y + 0.95, y - .15, y - .15], **c), a.fill([x + .75, x + .1, x - .4], [y - .15, y - .15, y - .75], color="#b4b9bf", ec="#4a4d52", lw=1), a.fill([x + .1, x + .1, x - .4], [y + .95, y - .15, y - .75], color="#6f757d", ec="#4a4d52", lw=1)
    if j in (1, 2):
        q = np.array([[-.55, 0], [.55, 0]])
        up, down = np.array([[.45, .8], [-.65, .8]]), np.array([[.25, -.8], [-.85, -.8]])
        r = np.eye(2)
        if j == 2:
            r = np.array([[math.cos(.785), -math.sin(.785)], [math.sin(.785), math.cos(.785)]])
        for p, col in ((up, "#8d939b"), (down, "#b4b9bf")):
            z = np.concatenate([q, p]) @ r.T
            a.fill(x + .1 + z[:, 0], y + z[:, 1], color=col, ec="#4a4d52", lw=1)
    if j == 3:
        a.plot([x - .35, x + .45], [y - .75, y + .85], color="#7a5a34", lw=5, solid_capstyle="round")


def smooth(p, n=3):
    from scipy.ndimage import uniform_filter
    return uniform_filter(p, n)


def images():
    d = np.load(os.path.join(R.BUILD, "image.npz"))
    x, y = d["x"], d["y"]
    far = np.sqrt((R.Y0 + y) ** 2 + R.H ** 2) / R.R0     # an echo's field falls as the square of the distance: taken out, as every radar image does
    hh, hv, vv = d["img"] * far[None, :, None] ** 2
    ex = (x[0], x[-1], y[0], y[-1])
    ref = level(hh, x, y)
    fig, ax = plt.subplots(2, 2, figsize=(10.4, 8.6), dpi=D.DPI, sharex=True, sharey=True, layout="constrained")
    for a, im, name, up in ((ax[0, 0], hh, "HH: H sent, H received", 0), (ax[0, 1], vv, "VV: V sent, V received", 0), (ax[1, 0], hv, "HV and VH: the crossed echo (shown 9 dB brighter)", 9)):
        a.imshow(db(im, ref - up, -24, 17)[0], origin="lower", extent=ex, cmap="gray", vmin=0, vmax=1, interpolation="lanczos")
        a.set_title(name)
    a = ax[1, 1]
    # sums and differences are taken of the complex images: this is phase again. Red: HH and VV against each other; blue: in step; green: crossed
    parts = [abs(hh - vv) / 2 ** .5, 2 ** .5 * abs(hv), abs(hh + vv) / 2 ** .5]
    show = [np.clip((10 * np.log10(smooth(q ** 2) + 1e-30) - ref - lo) / 26, 0, 1) for q, lo in zip(parts, (-10, -15, -9))]
    a.imshow(np.stack(show, 2), origin="lower", extent=ex, interpolation="lanczos")
    a.set_title("Combined: red HH − VV, green crossed, blue HH + VV")
    note = dict(color="white", fontsize=10, ha="center", va="center")
    for q, items in ((ax[0, 0], (("barn: eave,\nwall, ridge", -23, -4.5), ("its shadow", -23, 17), ("pond", -30, -16), ("fence", 26, -34.0), ("tractor", 4.8, -5.2), ("shadows of\nthe trees", 24, -10))),
                     (ax[1, 0], (("trees", 24, -27.5), ("two plates\nturned by 45°", -14, -28))), (ax[0, 1], (("three plates", 14.5, 13), ("two plates", 12.5, -28.6)))):
        for s, u, v in items:
            q.text(u, v, s, **note, bbox=dict(fc=(0, 0, 0, 0.55), ec="none", pad=1.6))
    for s, u, v in (("three plates", 18.5, 13), ("two", 5, -23.8), ("two, turned", -23, -23.8), ("fence: H only", 25, -28.9), ("wall", -23, 9.0)):
        a.text(u, v, s, **note, bbox=dict(fc=(0, 0, 0, 0.55), ec="none", pad=1.6))
    for q in ax.flat:
        q.set(xlim=(-45, 45), ylim=(-35, 35))
        for sp in q.spines.values():
            sp.set_visible(False)
    for q in ax[1]:
        q.set_xlabel("along the track, m")
    for q in ax[:, 0]:
        q.set_ylabel("across the track, m")
    D.png("pol_images", fig)                            # in full colour: a palette would take the few bright points for grey
    table(hh, hv, vv, x, y)


def table(hh, hv, vv, x, y):
    """What each thing sends back, from the images: power against HH, and the phase between HH and VV with how steady it is."""
    X, Y = np.meshgrid(x, y)
    near = lambda cx, cy, r=0.5: (abs(X - cx) < r) & (abs(Y - cy + 0.2) < r)        # noqa: E731
    T = {"three plates": near(*R.CORNERS[1]), "two plates": near(*R.DIHEDRALS[0][:2]), "two plates, turned": near(*R.DIHEDRALS[1][:2]),
         "barn's wall": (X > -33) & (X < -13) & (abs(Y - 2.0) < 0.5), "fence": (abs(Y - R.FENCE + 0.35) < 0.6) & (X > 8), "trees": (Y > -26) & (Y < -22) & (X > 7) & (X < 43),
         "grass": (X > 8) & (X < 40) & (Y > -30.5) & (Y < -27)}
    print("%-20s %8s %8s %8s   %s" % ("", "HH, dB", "VV, dB", "HV, dB", "HH against VV"))
    g = level(hh, x, y)
    for k, m in T.items():
        p = [np.mean(abs(q[m]) ** 2) for q in (hh, vv, hv)]
        c = np.mean(hh[m] * vv[m].conj()) / math.sqrt(p[0] * p[1])
        print("%-20s %8.1f %8.1f %8.1f   %4.0f degrees, coherence %.2f" % (k, *[10 * math.log10(q) - g for q in p], math.degrees(np.angle(c)), abs(c)))


ALL = dict(turns=turns, kinds=kinds, images=images)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
