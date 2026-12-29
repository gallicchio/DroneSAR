#!/usr/bin/env python3
"""The tutorial's figures of waves on their way: the ground's answer solved (bounce), one sweep out and back over the farm (echo), and the opening one (hero).

    python3 tutorial/fig_waves.py [bounce echo chunks hero]     -> docs/images/sar/
Needs bounce.py, radar.py and stills.py run before; hero needs chunks (30 s, kept in tutorial/build)."""
import math
import os
import sys

import numpy as np

import draw as D
import radar as R
from draw import ECHO, INK, SENT, SOFT, plt


def bounce():
    from fig_phase import field_map
    names = [("smooth_H", "Smooth ground (lane, pond), H", "57 % goes on (Fresnel: 58), nothing comes back"), ("rough_H", "Rough ground (field), H", "a little goes every way: some of it back to the drone"),
             ("wall_H", "Wall on the ground, H", "two mirrors at right angles: 60 % goes straight back"), ("wall_V", "The same wall, V", "Brewster's angle: the ground swallows it, 0.2 % comes back")]
    data = [np.load(os.path.join(R.BUILD, "bounce_%s.npz" % n[0])) for n in names]
    fig, ax = plt.subplots(2, 2, figsize=(9.8, 5.2), dpi=D.DPI)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.945, bottom=0.015, wspace=0.03, hspace=0.17)
    cm, ims = field_map(33), []
    x0, x1, z0, z1 = 0.16, 2.88, 0.10, 1.30
    for a, d, (_, title, note) in zip(ax.flat, data, names):
        q, n = float(d["d"]), d["f"].shape[1:]
        ex = (0, n[0] * q, 0, n[1] * q)
        ims.append(a.imshow(d["f"][0].T, origin="lower", extent=ex, cmap=cm, vmin=-0.8, vmax=0.8, interpolation="bilinear"))
        x = (np.arange(n[0]) + 0.5) * q
        a.fill_between(x, 0, d["top"][:n[0]], color="#a9835a", alpha=0.45, lw=0), a.plot(x, d["top"][:n[0]], color="#6d5030", lw=1.2)
        if d["metal"].any():
            i, k = np.where(d["metal"])
            foot = d["top"][i.min()]                                    # it goes on under the ground; drawn there it would strike the words
            a.fill([i.min() * q, (i.max() + 1) * q, (i.max() + 1) * q, i.min() * q], [foot, foot, (k.max() + 1) * q, (k.max() + 1) * q], color="#4a4d52", lw=0, zorder=3)
        a.set(xlim=(x0, x1), ylim=(z0, z1), xticks=[], yticks=[], aspect="equal")
        a.set_title(title)
        a.text(x0 + 0.05, z0 + 0.045, note, fontsize=10.5, color=INK, va="center")
        for sp in a.spines.values():
            sp.set_visible(False)
        g = R.GRAZE
        a.annotate("", (0.24, 1.17 + 0.0), (0.24 + 0.30 * math.cos(g), 1.17 - 0.30 * math.sin(g)), arrowprops=dict(arrowstyle="-|>", color=SOFT, lw=1.2))
        a.text(0.58, 1.11, "to the drone", color=SOFT, fontsize=10, va="center")
        if a is ax[0, 0]:
            a.plot([x1 - 0.62, x1 - 0.12], [1.2, 1.2], color=INK, lw=1.6), a.text(x1 - 0.37, 1.12, "0.5 m", ha="center", fontsize=10)
    frames = []
    for k in range(0, len(data[0]["f"]), 1):
        for im, d in zip(ims, data):
            im.set_data(d["f"][k].T)
        frames.append(D.shot(fig))
    D.gif("bounce", frames, fps=12, colours=128, dither="none", hold=6)


def farm_echoes():
    """Places that answer, for the eye: strength 0 to 1 by the logarithm of what they send back."""
    out = [((R.BARN["x"][0] + 11, R.BARN["y"][0], 1.0), 1.0), ((R.TRACTOR[0], R.TRACTOR[1], 1.0), 0.6)]
    out += [((x, y, 0.5), 0.6) for x, y in R.CORNERS] + [((R.DIHEDRALS[0][0], R.DIHEDRALS[0][1], 0.5), 0.6)]
    out += [((x, y, top - 1.25 * r), 0.35) for x, y, top, r in R.TREES[::2]]
    out += [((x, R.FENCE, 0.9), 0.35) for x in (-34, -12, 20)]
    rng = np.random.default_rng(1)
    out += [((rng.uniform(-45, 45), rng.uniform(-34, 34), 0.0), 0.14) for _ in range(9)]
    return out


def small(img, w, h):
    from PIL import Image
    return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((w, h), Image.LANCZOS))


def echo():
    """One sweep, squeezed to the shell it amounts to, out and back, with what the receiver has by then."""
    s, craft = D.Still("overview"), D.sprite("craft")
    gain = D.panel_gain("H")
    gain = (gain / gain.max()) ** 0.5
    here = np.array([0, 0, R.H])
    d = np.load(os.path.join(R.BUILD, "samples.npz"))
    prof = np.abs(R.profiles(d["a"][:1, len(d["xh"]) // 2:][:, :1].astype(complex))[0, 0]) ** 2 * 1000
    late = 2 * R.distance() / R.C * 1e6
    W, Hh = 800 * D.K, 500 * D.K
    fig = plt.figure(figsize=(8.0, 1.74), dpi=D.DPI)
    a = fig.add_axes((0.075, 0.29, 0.905, 0.52))
    a.set(xlim=(0, 2.35), ylim=(-135, -88), xlabel="time since the shell left, µs", ylabel="dBm")
    a.xaxis.labelpad, a.yaxis.labelpad = 1, 1
    a.set_yticks([-130, -110, -90]), a.grid(axis="y"), a.set_axisbelow(True)
    line, = a.plot([], [], color=ECHO, lw=1.5)
    now = a.axvline(0, color="#9c9c9c", lw=1)
    say = fig.text(0.075, 0.90, "", fontsize=11, va="center")
    places = [(np.array([x, R.Y0 + y, z]), k) for (x, y, z), k in farm_echoes()]
    base = s.dimmed * 0.88
    frames = []
    for t in np.concatenate([np.linspace(0.03, 2.25, 52)]):
        r = R.C * t * 1e-6
        img = base
        if r < 640:
            shell = 0.20 * D.shell(s, here, r, 2.0, gain=gain) * min(1.5, 150 / r) + 1.5 * D.ring(s, here, r, 3.5, gain) * min(1.0, 330 / r)
            img = D.glow(img, 1.15 * (1 - np.exp(-shell)), SENT)
        amount = np.zeros((s.h, s.w))
        for p, k in places:
            q = r - np.linalg.norm(p - here)
            if q > 0.5:
                amount += k * min(1.6, 110 / (q + 25)) * (0.16 * D.shell(s, p, q, 1.5, up=True) + 0.8 * D.ring(s, p, q, 1.6 + q / 180))
        img = D.glow(img, 1.1 * (1 - np.exp(-amount)), ECHO)
        img = D.paste(img, craft, 0, 0)
        m = late <= t
        line.set_data(late[m], 10 * np.log10(prof[m] + 1e-30)), now.set_xdata([t, t])
        say.set_text("Received so far. The shell is %.0f m away%s" % (r, "; the farm's echoes arrive" if t > 1.78 else "; the echoes are on their way back" if r > 338 else "; it is passing over the farm" if r > 267 else ""))
        frames.append(np.vstack([small(img, W, Hh), D.shot(fig)]))
    D.gif("echo", frames, fps=10, colours=160, dither="bayer:bayer_scale=5", hold=10)


def chunks(n=48):
    """The farm's image from each 0.83 m of track alone, still complex: any longer stretch is a weighed sum of them."""
    d = np.load(os.path.join(R.BUILD, "samples.npz"))
    p, xh = R.profiles(d["a"][:1].astype(complex)), d["xh"]
    x, y, Q = R.grid(0.22, 0.22)
    e = np.linspace(0, len(xh), n + 1).astype(int)
    out = np.stack([R.focus(p[:, i:j], xh[i:j], Q, window=False)[0].reshape(len(y), len(x)) for i, j in zip(e[:-1], e[1:])])
    np.savez(os.path.join(R.BUILD, "chunks.npz"), c=out.astype(np.complex64), x=x, y=y, e=xh[np.minimum(e, len(xh) - 1)])


def hero():
    """The drone flies, and the image of the farm sharpens."""
    s, craft = D.Still("overview"), D.sprite("craft")
    d = np.load(os.path.join(R.BUILD, "chunks.npz"))
    c, e, x, y = d["c"], d["e"], d["x"], d["y"]
    from fig_phase import db, level
    n = len(c)
    W, Hh = 440 * D.K, 342 * D.K
    full = (np.hanning(n + 2)[1:-1, None, None] * c).sum(0) / np.hanning(n + 2).sum()
    ref = level(full, x, y)
    p0 = s.at([[0, 0, R.H]])[0]
    top, hh = 0, s.h                                    # the right-hand part of the photograph, all of its height
    x0, x1 = s.w - int(s.h * W / Hh), s.w
    fig = plt.figure(figsize=(9.0, 0.36), dpi=D.DPI)
    left, right = fig.text(0.004, 0.35, "", fontsize=12.5, weight="medium"), fig.text(0.5095, 0.35, "", fontsize=12.5, weight="medium")
    foot = [s.at([[xx, R.Y0 + yy, 0]])[0] for xx, yy in ((-45, -35), (45, -35), (45, 35), (-45, 35))]
    from matplotlib.path import Path
    gy, gx = np.mgrid[0:s.h, 0:s.w]
    pts = np.stack([gx.ravel(), gy.ravel()], 1)
    frames = []
    for k in range(1, n + 1):
        pos = e[k]
        p = s.at([[pos, 0, R.H]])[0]
        img = s.rgb.copy()
        track = np.array([s.at([[u, 0, R.H]])[0] for u in np.linspace(e[0], pos, 60)])
        for u in track:
            i, j = int(round(u[0])), int(round(u[1]))
            img[max(0, j - D.K):j + D.K, max(0, i - D.K):i + D.K] = 1.0
        hull = np.zeros(s.h * s.w, bool)
        for q in range(4):
            hull |= Path([p, foot[q], foot[(q + 1) % 4]]).contains_points(pts)
        hull |= Path(foot).contains_points(pts)
        hull = hull.reshape(s.h, s.w)
        img[hull] = img[hull] * 0.80 + 0.20 * np.array([0.55, 0.78, 1.0])
        img = D.paste(img, craft, p[0] - p0[0], p[1] - p0[1])
        w = np.hanning(k + 2)[1:-1] if k > 2 else np.ones(k)
        im = (w[:, None, None] * c[:k]).sum(0) / w.sum()
        g, _ = db(im, ref, -24, 17)
        g = np.round(g[::-1] * 26) / 26
        left.set_text("The drone has flown %4.1f m" % (pos - e[0]))
        right.set_text("What its %d echoes make" % (min(round((pos - e[0]) / R.STEP) + 1, len(R.track(R.AP)))))
        pic = np.repeat(small(np.repeat(g[..., None], 3, 2), W, Hh)[..., :1], 3, 2)
        pic = (np.round(pic / 255.0 * 28) / 28 * 255).astype(np.uint8)
        body = np.full((Hh, 900 * D.K, 3), 255, np.uint8)
        body[:, 2 * D.K:2 * D.K + W] = small(img[top:top + hh, x0:x1], W, Hh)
        body[:, 458 * D.K:458 * D.K + W] = pic
        frames.append(np.vstack([D.shot(fig), body]))
    D.gif("hero", frames, fps=8, colours=128, dither="none", hold=20)
    from PIL import Image
    Image.fromarray(frames[-1]).save(os.path.join(R.BUILD, "look", "hero_last.png"))


ALL = dict(bounce=bounce, echo=echo, chunks=chunks, hero=hero)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
