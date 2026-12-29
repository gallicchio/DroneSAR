#!/usr/bin/env python3
"""Are the corner reflectors points, where they were put, and as bright as the radar equation says? The one measurement that tries the whole radar at once.

    python3 processing/focus.py f4.rec f4.track f4.npz channels=HH selfcal ... profiles=f4.prof.npz       first: every sweep's echoes with its place
    python3 processing/reflectors.py f4.prof.npz f4.fixes LAT,LON,HEIGHT [LAT,LON,HEIGHT ...] [mw=100] [side=0.30]        each reflector's inner corner as the rover measured it
    python3 processing/reflectors.py f4.prof.npz - X,Y,HEIGHT ...                                          the same in the picture's axes: along, across from the line flown, over the ground, m
    python3 processing/reflectors.py test                                                                 with the made flight (processing/build/flown.rec, from flown.py; half a minute)

mw     sent at the jack; side: the reflector's inner edge, m. A trihedral corner of 0.30 m sends back 4 pi a^4 / (3 lambda^2) = 12.6 m2

What is asked of each, and what a wrong answer means:
  place      how far its image lies from where the rover says it stands. The same for all: the base station's own place, or the heading; different for each: the path
  width      along the track lambda r / 2L, times 1.44 for the fading in and out at the ends of the track (L); across it c / 2B on the slant, times 1.44. Wider along: the path; wider across: the sweep is not straight
  sidelobe   the brightest thing on the two lines through the point, beyond its first null and within 4 m: 31 dB down for a perfect radar over nothing; a field's own echoes stand there too
  strength   against P G^2 lambda^2 sigma / (4 pi)^3 r^4 with the computed gains (antenna/PANEL_NUMBERS.md) and leads. All of them low by the same: power, gain or losses; one low: it is not turned toward the radar (5 degrees do not matter)"""
import math
import os
import sys

import numpy as np

import chain as CH
import fixes as FX

import radar as R                                       # noqa: E402

REACH = 4.0                                             # m about the given place


def patch(prof, pos, x, y, z):
    """The complex image at along x, across y (both arrays; y from the line flown), height z."""
    X, Y = np.meshgrid(x, y)
    Q = np.stack([X.ravel(), Y.ravel() - R.Y0, np.full(X.size, z)], 1)
    return R.focus(prof[None].astype(complex), pos[:, 0], Q, ys=pos[:, 1], zs=pos[:, 2], pad=9)[0].reshape(X.shape)


def width(p, step):
    """Between the half-power points of a power cut about its largest value, m, by straight lines between samples."""
    k = int(np.argmax(p))
    h = p[k] / 2
    a = k
    while a > 0 and p[a] > h:
        a -= 1
    b = k
    while b < len(p) - 1 and p[b] > h:
        b += 1
    if p[a] > h or p[b] > h:
        return float("nan")
    return ((b - (h - p[b]) / (p[b - 1] - p[b])) - (a + (h - p[a]) / (p[a + 1] - p[a]))) * step


def one(prof, pos, at, gain, mw, side):
    """One reflector at (along, across from the line flown, height). -> dict"""
    x0, y0, z = at
    u = np.arange(-REACH, REACH + 1e-6, 0.08)
    c = np.abs(patch(prof, pos, x0 + u, y0 + u, z)) ** 2
    j, i = np.unravel_index(np.argmax(c), c.shape)
    edge = min(i, j, len(u) - 1 - i, len(u) - 1 - j) < 3
    x1, y1 = x0 + u[i], y0 + u[j]
    v = np.arange(-0.2, 0.2001, 0.01)
    c = np.abs(patch(prof, pos, x1 + v, y1 + v, z)) ** 2
    j, i = np.unravel_index(np.argmax(c), c.shape)
    x1, y1, top = x1 + v[i], y1 + v[j], float(c[j, i])
    w = np.arange(-REACH, REACH + 1e-6, 0.02)
    along = np.abs(patch(prof, pos, x1 + w, np.array([y1]), z)[0]) ** 2
    across = np.abs(patch(prof, pos, np.array([x1]), y1 + w, z)[:, 0]) ** 2
    near = np.argmin(np.abs(pos[:, 0] - x1))
    r = math.sqrt((pos[near, 0] - x1) ** 2 + (y1 - pos[near, 1]) ** 2 + (pos[near, 2] - z) ** 2)
    span = float(np.ptp(pos[:, 0]))
    ta, tc = 1.44 * R.LAM * r / (2 * span), 1.44 * CH.C / (2 * R.BW) * r / (y1 - pos[near, 1])
    side_db = max(10 * math.log10(max(float(cut[np.abs(w) > 1.5 * t].max()), 1e-30) / top) for cut, t in ((along, ta), (across, tc)))
    rcs = 4 * math.pi * side ** 4 / (3 * R.LAM ** 2)
    want = mw * 1e-3 * R.LAM ** 2 * rcs * gain / (4 * math.pi) ** 3 / r ** 4 / 10 ** (2 * CH.LEAD_LOSS / 10)
    return dict(off=(x1 - x0, y1 - y0), width=(width(along, 0.02), width(across, 0.02)), theory=(ta, tc), side=side_db, strength=10 * math.log10(top / want), range=r, edge=edge)


def places(words, fixes):
    """What the person typed as (along, across from the line flown, height over the ground)."""
    p = np.array([[float(v) for v in w.split(",")] for w in words])
    if p.ndim != 2 or p.shape[1] != 3:
        raise ValueError("a reflector is three numbers with commas between them")
    if fixes == "-":
        return p
    import re
    m = re.search(r"origin=([-\d.]+),([-\d.]+) bearing=([-\d.]+) ground=([-\d.]+)", "".join(line for line in open(fixes) if line.startswith("#")))
    if not m:
        raise ValueError("no axes in %s: the fixes must be fixes.py's own" % fixes)
    la, lo, b, h = (float(v) for v in m.groups())
    enu = FX.level(FX.ecef(p[:, 0], p[:, 1], p[:, 2]), la, lo, h)
    s, c = math.sin(math.radians(b)), math.cos(math.radians(b))
    return np.stack([enu[:, 0] * c - enu[:, 1] * s, enu[:, 0] * s + enu[:, 1] * c, enu[:, 2]], 1)


def judge(got):
    """Sentences about all of them together. -> (lines, good?)"""
    off = np.array([g["off"] for g in got])
    lines, good = [], True

    def say(ok, text):
        nonlocal good
        good &= bool(ok)
        lines.append(("" if ok else "NOT GOOD: ") + text)
    if any(g["edge"] for g in got):
        say(False, "one was not found within %.0f m of its place" % REACH)
        return lines, good
    mean = off.mean(0)
    if len(got) > 1:
        rest = np.hypot(*(off - mean).T).max()
        say(rest < 0.3, "together they lie %.2f m along and %.2f m across from their places (the base station's place, the heading); each then within %.2f m" % (*mean, rest))
    say(np.hypot(*mean) < 3, "the picture is %.2f m off on the map" % np.hypot(*mean))
    a, c = (max(g["width"][k] / g["theory"][k] for g in got) for k in (0, 1))
    say(a < 1.25 and c < 1.25, "the widest is %.2f times the theory along the track and %.2f across" % (a, c))
    s = np.array([g["strength"] for g in got])
    say(np.ptp(s) < 3 and abs(s.mean()) < 3, "strength %.1f dB from the radar equation in the mean, %.1f dB between the weakest and the strongest" % (s.mean(), np.ptp(s)))
    return lines, good


def report(path, fixes, words, mw=100.0, side=0.30, tell=print):
    z = np.load(path)
    at = places(words, fixes)
    G = {"H": R.GH, "V": R.GV}
    good, all_ = True, {}
    for ch in z["names"]:
        ch = str(ch)
        if ch[0] != ch[1]:
            continue                                    # a corner of three plates turns no H into V: there is nothing to see
        got = [one(z[ch + "_prof"], z[ch + "_pos"], p, G[ch[0]] * G[ch[1]], mw, side) for p in at]
        tell("%s   | off its place along, across | width along (theory) | width across (theory) | sidelobe | strength against the radar equation" % ch)
        for k, g in enumerate(got):
            tell("  %d  | %+.2f m, %+.2f m | %.2f m (%.2f) | %.2f m (%.2f) | %.0f dB | %+.1f dB%s" % (k + 1, *g["off"], g["width"][0], g["theory"][0], g["width"][1], g["theory"][1], g["side"], g["strength"], "   NOT FOUND" if g["edge"] else ""))
        lines, ok = judge(got)
        for line in lines:
            tell("  " + line)
        good &= ok
        all_[ch] = got
    return all_, good


def main(argv):
    if argv == ["test"]:
        import test_reflectors
        return test_reflectors.main()
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    words = [a for a in argv if "=" not in a]
    if len(words) < 3:
        print(__doc__)
        return 2
    return 0 if report(words[0], words[1], words[2:], float(opt.get("mw", 100)), float(opt.get("side", 0.30)))[1] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
