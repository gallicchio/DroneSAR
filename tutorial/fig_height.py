#!/usr/bin/env python3
"""The tutorial's figures about height: python3 tutorial/fig_height.py [layover fringes voxels]  -> docs/images/sar/
From the sixteen simulated passes (radar.py passes)."""
import math
import os
import sys

import draw as D
import numba as nb
import numpy as np

import radar as R
from draw import AQUA, BLUE, ECHO, INK, ORANGE, SENT, SOFT, plt
from fig_phase import level

KK = 4 * math.pi / R.LAM


def passes():
    d = np.load(os.path.join(R.BUILD, "passes.npz"))
    return d["stack"].astype(complex), d["x"], d["y"], d["h"]


def layover():
    """Why the barn leans towards the drone in the image: equal distance is a circle round the track."""
    d = np.load(os.path.join(R.BUILD, "image.npz"))
    im, x, y = d["img"][0], d["x"], d["y"]
    (y0, y1), e, g = R.BARN["y"], R.BARN["eave"], R.BARN["ridge"]
    ym = (y0 + y1) / 2
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.8, 5.6), dpi=D.DPI, sharex=True, height_ratios=[1.25, 1], layout="constrained")
    lands = lambda yy, zz: math.sqrt(math.hypot(R.Y0 + yy, R.H - zz) ** 2 - R.H ** 2) - R.Y0      # noqa: E731
    a.fill_between([-12, 36], -1.2, 0, color="#a9835a", alpha=0.45, lw=0), a.plot([-12, 36], [0, 0], color="#6d5030", lw=1.2)
    a.fill([y0, y0, ym, y1, y1], [0, e, g, e, 0], color="#d9b0a6", ec="#8c2f22", lw=1.6)
    end = ym + g / (R.H - g) * (R.Y0 + ym)
    a.fill([ym, end, y1, y1], [g, 0, 0, e], color="#3c3c3c", alpha=0.18, lw=0)
    a.text(20, 1.5, "in shadow: no echo", ha="center", color=INK)
    for (yy, zz), name in (((y0, e), "eave"), ((y0, 0), "wall meets ground"), ((ym, g), "ridge")):
        q = lands(yy, zz)
        rr = math.hypot(R.Y0 + yy, R.H - zz)
        z = np.linspace(0, 11, 50)
        a.plot(np.sqrt(rr ** 2 - (R.H - z) ** 2) - R.Y0, z, color=ECHO, lw=1.3, ls=(0, (5, 3)))
        a.plot(yy, zz, "o", color=ECHO, ms=7, mec="white", mew=1.2)
        b.axvline(q, color=ECHO, lw=1.3, ls=(0, (5, 3)))
    a.annotate("eave", (y0, e), (y0 - 0.5, e - 0.25), color=INK, ha="right"), a.annotate("ridge", (ym, g), (ym + 0.6, g + 0.35), color=INK), a.annotate("wall", (y0, 0), (y0 + 0.4, 0.4), color=INK)
    s = R.GRAZE
    a.annotate("", (-3.5, 9.0), (-3.5 - 5 * math.cos(s), 9.0 + 5 * math.sin(s) - 0.3), arrowprops=dict(arrowstyle="-|>", color=SENT, lw=1.8))
    a.text(-9.5, 7.2, "from the drone,\n300 m away and\n110 m up", va="top")
    a.text(9.6, 10.2, "dashed: equal distance from the drone", color=SOFT)
    a.set(ylim=(-1.2, 11.5), ylabel="height, m", aspect="equal", title="A slice through the barn, across the track, to scale")
    X = (x > -32) & (x < -14)
    p = 10 * np.log10((np.abs(im[:, X]) ** 2).mean(1)) - level(im, x, y)
    b.plot(y, p, color=INK, lw=1.8)
    b.set(xlim=(-12, 36), ylim=(-38, 30), xlabel="across the track, m", ylabel="dB over grass", title="What the image shows there, H: eave first, then the wall, then the ridge, then nothing")
    b.grid(axis="y"), b.set_axisbelow(True)
    D.png("layover", fig, colours=128)
    print("in the image: eave %.2f m, wall %.2f m, ridge %.2f m; the shadow ends at %.1f m" % (lands(y0, e), lands(y0, 0), lands(ym, g), end))


def fringes():
    """Two passes, one above the other: the difference of phase of their images is height."""
    from scipy.ndimage import uniform_filter
    s, x, y, h = passes()

    def pair(i, j):
        c = s[i] * s[j].conj()
        f = lambda q: uniform_filter(q.real, (9, 7)) + 1j * uniform_filter(q.imag, (9, 7)) if np.iscomplexobj(q) else uniform_filter(q, (9, 7))   # noqa: E731
        z = f(c)
        coh = np.abs(z) / np.sqrt(f(np.abs(s[i]) ** 2) * f(np.abs(s[j]) ** 2))
        # radians for a metre of height: a point one metre up that pass j sees at the distance of this spot of the ground
        Yq = R.Y0 + y
        rj = np.hypot(Yq, h[j])
        yt = np.sqrt(rj ** 2 - (h[j] - 1.0) ** 2)
        slope = KK * (np.hypot(yt, h[i] - 1.0) - np.hypot(Yq, h[i]))
        return np.angle(z), coh, slope[:, None]
    (p, coh, k), (p2, coh2, k2) = pair(9, 5), pair(8, 6)
    amb, amb2 = 2 * np.pi / abs(k[len(y) // 2, 0]), 2 * np.pi / abs(k2[len(y) // 2, 0])
    print("a turn is %.2f m of height at %.1f m between the passes, %.2f m at %.1f m" % (amb, h[9] - h[5], amb2, h[8] - h[6]))
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12.0, 4.5), dpi=D.DPI, width_ratios=[1.2, 0.2, 1.15], layout="constrained")
    cm = plt.get_cmap("twilight_shifted")
    pw = uniform_filter(np.abs(s[9]) ** 2, (9, 7))
    ok = np.clip((10 * np.log10(pw) - level(s[9], x, y) + 13) / 6, 0, 1)[..., None]
    col = cm((p * np.sign(k) / (2 * np.pi)) % 1.0)[..., :3]
    a.imshow(col * ok + 0.55 * (1 - ok), origin="lower", extent=(x[0], x[-1], y[0], y[-1]), interpolation="bilinear")
    a.set(xlim=(-45, 45), ylim=(-35, 35), xlabel="along the track, m", ylabel="across the track, m", title="The phase between two passes %.1f m apart in height" % (h[9] - h[5]))
    for sp in a.spines.values():
        sp.set_visible(False)
    box = dict(fc=(1, 1, 1, 0.82), ec="none", pad=1.6)
    a.text(24, 31.5, "mound, 4 m high", ha="center", bbox=box, fontsize=10), a.text(-23, 17, "shadow", ha="center", bbox=box, fontsize=10), a.text(-23, -5.0, "barn", ha="center", bbox=box, fontsize=10)
    a.plot([24, 24], [-3, 29], color=INK, lw=1.2, ls=(0, (5, 4)))
    q = np.arange(-1, 1, 0.01)
    X, Y = np.meshgrid(q, q)
    rr = np.hypot(X, Y)
    dial = cm((np.arctan2(Y, X) / (2 * np.pi)) % 1.0)
    dial[..., 3] = ((rr < 1) & (rr > 0.55)).astype(float)
    b.imshow(dial, origin="lower", extent=(-1, 1, -1, 1))
    b.set(xlim=(-1.75, 1.75), ylim=(-1.75, 1.75), aspect="equal"), b.axis("off")
    for ang, t in ((0, "0"), (90, "%.1f" % (amb / 4)), (180, "%.1f" % (amb / 2)), (270, "%.1f" % (amb * 3 / 4))):
        b.text(1.4 * math.cos(math.radians(ang)), 1.35 * math.sin(math.radians(ang)), t, ha="center", va="center", color=SOFT, fontsize=10)
    b.text(0, 0, "m", ha="center", va="center", color=SOFT, fontsize=10)
    # height along the dashed line, from the pair that is nearer together
    i = np.argmin(abs(x - 24))
    turn = 2 * np.pi / abs(k2)                          # for each row its own: farther away a turn is more height
    z = (p2 / k2) % turn
    z = np.where(z > turn - 1.2, z - turn, z)[:, i]
    place = np.sqrt(np.hypot(R.Y0 + y, h[6]) ** 2 - (h[6] - z) ** 2) - R.Y0                      # where a point of that height and distance stands
    m = (y > -3) & (y < 29.5)
    good = m & (coh2[:, i] > 0.55)
    yy = np.linspace(-3, 34, 200)
    c.plot(yy, R.ground(24.0, yy), color="#bdbdbd", lw=5, label="the mound as it is")
    c.plot(place[good][::2], z[good][::2], "o", ms=5, color=BLUE, mec="white", mew=0.6, label="height from the phase")
    c.set(xlim=(-3, 34), ylim=(-1.0, 6), xlabel="across the track, m", ylabel="height, m", title="Along the dashed line, from a pair %.1f m apart" % (h[8] - h[6]))
    c.grid(axis="y"), c.set_axisbelow(True), c.legend(loc="upper right")
    err = z[good] - R.ground(24.0, place[good])
    print("along the line: %.2f m rms from the true height, %d points of %d steady enough" % (np.sqrt(np.mean(err ** 2)), good.sum(), m.sum()))
    D.png("fringes", fig, colours=250)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _arc(s, dy, ylo, h, zz, Y0, H, kk, rvp):
    """For every spot of the ground image and every height: the sixteen images' values where that point falls in each, turned back by its distance and added."""
    n, ny, nx = s.shape
    out = np.zeros((ny, nx, len(zz)), np.float32)
    for j in nb.prange(ny):
        r0 = np.sqrt((Y0 + ylo + j * dy) ** 2 + H * H)
        for m in range(len(zz)):
            u = r0 * r0 - (H - zz[m]) ** 2
            if u <= 0:
                continue
            Yt = np.sqrt(u)
            for i in range(nx):
                acc = 0j
                for q in range(n):
                    rq = np.sqrt(Yt * Yt + (h[q] - zz[m]) ** 2)
                    f = (np.sqrt(rq * rq - h[q] * h[q]) - Y0 - ylo) / dy
                    k = int(np.floor(f))
                    if k < 0 or k + 1 >= ny:
                        continue
                    v = (1 - (f - k)) * s[q, k, i] + (f - k) * s[q, k + 1, i]
                    acc += v * np.exp(-1j * (kk * rq - rvp * rq * rq))
                out[j, i, m] = (acc.real ** 2 + acc.imag ** 2) / n ** 2
    return out


def cloud():
    """Points in space from the sixteen passes: along each arc of equal distance the heights that answer."""
    s, x, y, h = passes()
    rvp = 4 * math.pi * R.K / R.C ** 2                  # the small quadratic term of a sweep's phase
    r = np.hypot(R.Y0 + y[None, :], h[:, None])
    s = s * np.exp(1j * (KK * r - rvp * r * r))[..., None]                         # each image's fast phase over the ground put back: smooth enough to interpolate
    zz = np.arange(-2.4, 10.4, 0.15)
    p = _arc(s, y[1] - y[0], y[0], h, zz, R.Y0, R.H, KK, rvp)
    g = 10 ** (level(np.abs(s).mean(0), x, y) / 10)
    top = p.max(2, keepdims=True)
    peak = np.zeros(p.shape, bool)
    peak[..., 1:-1] = (p[..., 1:-1] >= p[..., :-2]) & (p[..., 1:-1] > p[..., 2:]) & (p[..., 1:-1] > 0.4 * top[..., 1 - 1:1]) & (p[..., 1:-1] > 0.8 * g)
    j, i, m = np.nonzero(peak)
    z = zz[m]
    Y = np.sqrt(np.hypot(R.Y0 + y[j], R.H) ** 2 - (R.H - z) ** 2) - R.Y0
    return np.stack([x[i], Y, z], 1), 10 * np.log10(p[peak] / g)


@nb.njit(fastmath=True, cache=True)
def _beads(img, zb, px, dep, rad, col):
    h, w = zb.shape
    for n in range(len(px)):
        r = rad[n]
        for j in range(max(0, int(px[n, 1] - r)), min(h, int(px[n, 1] + r) + 2)):
            for i in range(max(0, int(px[n, 0] - r)), min(w, int(px[n, 0] + r) + 2)):
                u, v = (i - px[n, 0]) / r, (j - px[n, 1]) / r
                q = 1 - u * u - v * v
                if q <= 0:
                    continue
                d = dep[n] - np.sqrt(q) * 0.2
                if d < zb[j, i]:
                    zb[j, i] = d
                    s = 0.42 + 0.58 * max(0.0, -0.45 * u - 0.62 * v + 0.64 * np.sqrt(q))
                    for k in range(3):
                        img[j, i, k] = col[n, k] * s


def voxels():
    pts, db = cloud()
    x0, x1 = R.BARN["x"]
    ym = sum(R.BARN["y"]) / 2
    for name, m, want in (("ridge", (pts[:, 0] > x0) & (pts[:, 0] < x1) & (abs(pts[:, 1] - ym) < 1.2) & (pts[:, 2] > 5.5), R.BARN["ridge"]),
                          ("eave", (pts[:, 0] > x0) & (pts[:, 0] < x1) & (abs(pts[:, 1] - R.BARN["y"][0]) < 0.8) & (pts[:, 2] > 3) & (pts[:, 2] < 6.2), R.BARN["eave"]),
                          ("grass", (abs(pts[:, 0] - 25) < 15) & (abs(pts[:, 1] + 3) < 3), 0.0)):
        w = 10 ** (db[m] / 10)
        c = np.sum(w * pts[m, 2]) / w.sum()
        print("%-6s %5d points, height %.2f m (true %.1f), spread %.2f m" % (name, m.sum(), c, want, np.sqrt(np.sum(w * (pts[m, 2] - c) ** 2) / w.sum())))
    keep = (abs(pts[:, 0]) < 45) & (abs(pts[:, 1]) < 34.5) & (pts[:, 2] > -1.6)
    pts, db = pts[keep], db[keep]
    print("%d points" % len(pts))
    cm = plt.get_cmap("viridis")
    col = cm(np.clip((pts[:, 2] - 0.6) / 8.5, 0, 1))[:, :3]
    col[pts[:, 2] < 0.8] = 0.62
    size = np.where(pts[:, 2] < 0.8, 0.17, 0.27) * (1 + np.clip(db, 0, 20) / 40)
    W, H, SS = 760 * D.K, 380 * D.K, 2
    w, h = W * SS, H * SS
    edges = truth()
    fig = plt.figure(figsize=(W / D.DPI, 0.5), dpi=D.DPI)
    fig.text(0.012, 0.45, "Points found in space from sixteen passes. Thin lines: the barn and trees as they are", fontsize=11, va="center")
    ax = fig.add_axes((0.825, 0.50, 0.15, 0.22))
    ax.imshow(np.linspace(0, 1, 100)[None], aspect="auto", cmap=cm, extent=(0.6, 9.1, 0, 1))
    ax.set(yticks=[], xticks=[2, 5, 8]), ax.set_xticklabels(["2 m", "5", "8 m high"], fontsize=9)
    for sp in ax.spines.values():
        sp.set_visible(False)
    head = D.shot(fig)
    frames = []
    for f in range(48):
        az = math.radians(-90 + 34 * math.sin(2 * math.pi * f / 48))
        el = math.radians(27)
        at = np.array([0, -1.0, 1.5])
        eye = at + 112 * np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        fw = (at - eye) / np.linalg.norm(at - eye)
        rt = np.cross(fw, [0, 0, 1])
        rt /= np.linalg.norm(rt)
        up = np.cross(rt, fw)
        F = 1.32 * w
        proj = lambda q: (np.stack([w / 2 + F * ((q - eye) @ rt) / ((q - eye) @ fw), h / 2 - F * ((q - eye) @ up) / ((q - eye) @ fw)], 1), (q - eye) @ fw)   # noqa: E731,B023
        img, zb = np.full((h, w, 3), 0.97), np.full((h, w), 1e9)
        px, dep = proj(pts)
        _beads(img, zb, px, dep, F * size / dep, col)
        img = img.reshape(H, SS, W, SS, 3).mean((1, 3))
        fig2 = plt.figure(figsize=(W / D.DPI, H / D.DPI), dpi=D.DPI)
        a = fig2.add_axes((0, 0, 1, 1))
        a.imshow(img), a.set(xlim=(0, W), ylim=(H, 0)), a.axis("off")
        for e in edges:
            q, _ = proj(e)
            a.plot(q[:, 0] / SS, q[:, 1] / SS, color=INK, lw=0.8, alpha=0.75)
        frames.append(np.vstack([head, D.shot(fig2)]))
        plt.close(fig2)
    D.gif("voxels", frames, fps=10, colours=48, dither="none")


def truth():
    (x0, x1), (y0, y1), e, r = R.BARN["x"], R.BARN["y"], R.BARN["eave"], R.BARN["ridge"]
    ym = (y0 + y1) / 2
    out = []
    for x in (x0, x1):
        out.append(np.array([(x, y0, 0), (x, y0, e), (x, ym, r), (x, y1, e), (x, y1, 0), (x, y0, 0)], float))
    for y, z in ((y0, 0), (y0, e), (ym, r), (y1, e), (y1, 0)):
        out.append(np.array([(x0, y, z), (x1, y, z)], float))
    t = np.linspace(0, 2 * np.pi, 40)
    for tx, ty, top, c in R.TREES:
        out.append(np.stack([tx + c * np.cos(t), ty + 0 * t, top - 1.25 * c + 1.25 * c * np.sin(t)], 1))
        out.append(np.stack([tx + c * np.cos(t), ty + c * np.sin(t), top - 1.25 * c + 0 * t], 1))
    return out


ALL = dict(layover=layover, fringes=fringes, voxels=voxels)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
