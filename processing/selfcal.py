#!/usr/bin/env python3
"""Autofocus: the drone's path mended by the echoes themselves. Radio astronomers know it as self-calibration, with the phases only: there each antenna of an array has one unknown
phase, here each sweep has one, since the drone was not quite where its track says.

    python3 processing/selfcal.py [NAME ...]  the farm seen from a flight in wind (processing/flight.py), focused with nine tracks, before and after (two minutes; names split it: SAY has them)
    python3 processing/selfcal.py bare WHAT   without the reflectors; without buildings; grass alone (WHAT: reflectors, buildings, trees; a minute each)
    python3 processing/selfcal.py table       the results as a table, and into results/selfcal.json
    python3 processing/selfcal.py test        a known error put in, and found again (20 s)

How: focus with the track as it is. Take the brightest spots of the image. Of each, look at every sweep's answer, turned back for that spot. If the track were right, a lone bright
thing would answer with one and the same phase all along; what it does instead is the track's error, seen from there, plus whatever else lies near. All spots share the track's
error and nothing else, so their answers are added, each weighed by its own size and turned by its own phase, and smoothed along the flight. That sum's phase is the error. Mend,
focus again, and go round. How much to smooth, and how much to believe, the spots say themselves: they are asked in two halves, and only what the halves agree on is taken. (An
autofocus that believes itself makes a good track worse over bare grass: from 1.8 mm to 2.8, the first version of this one.)

What it cannot see: a steady drift (it moves the picture and blurs nothing), and which way across the line of sight the drone was off (the scene is small and far, so all spots see
nearly the same error)."""
import json
import math
import os
import sys

import numba as nb
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tutorial"))
sys.path.insert(0, HERE)
import flight as F                                                      # noqa: E402
import radar as R                                                       # noqa: E402

BUILD = os.path.join(HERE, "build")


@nb.njit(parallel=True, fastmath=True, cache=True)
def _answers(prof, xs, ys, zs, Q, pad):
    """Every sweep's answer at the points Q, its phase turned back by the distance's own: (point, sweep)."""
    out = np.zeros((Q.shape[0], len(xs)), np.complex128)
    scale, k = 2 * R.BW * pad / R.C, 4 * math.pi / R.LAM
    for q in nb.prange(Q.shape[0]):
        for s in range(len(xs)):
            r = math.sqrt((Q[q, 0] - xs[s]) ** 2 + (R.Y0 + Q[q, 1] - ys[s]) ** 2 + (Q[q, 2] - zs[s]) ** 2)
            f = r * scale
            i = int(f)
            u, tau = f - i, 2 * r / R.C
            ph = -k * r + math.pi * R.K * tau * tau
            out[q, s] = ((1 - u) * prof[s, i] + u * prof[s, i + 1]) * complex(math.cos(ph), math.sin(ph))
    return out


def spots(im, x, y, most=150, apart=1.0):
    """The brightest places of an image (y, x), no two nearer than `apart` metres."""
    a = np.abs(im).copy()
    keep = []
    d = int(round(apart / (x[1] - x[0])))
    for _ in range(most):
        j, i = np.unravel_index(np.argmax(a), a.shape)
        keep.append((x[i], y[j], 0.0))
        a[max(0, j - d):j + d + 1, max(0, i - d):i + d + 1] = 0
    return np.array(keep)


def smoothed(c, width):
    """Along the flight: a bell of that many sweeps."""
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(c.real, width / 2.355, mode="nearest") + 1j * gaussian_filter1d(c.imag, width / 2.355, mode="nearest")


def own_slope(g, w, most=1.5, steps=61):
    """A spot of the image's grid lies up to half a step beside the thing itself, and that is a steady turning of its answers along the flight, another for each spot. Each is found
    (the turning at which its own sum is largest) and taken off."""
    n = g.shape[1]
    f = np.linspace(-most, most, steps)                 # turns over the flight; one turn is one cell of the image
    u = (np.arange(n) - n / 2) / n
    a = np.abs((g * w) @ np.exp(-2j * np.pi * np.outer(u, f)))
    i = np.clip(a.argmax(1), 1, steps - 2)
    k = np.arange(len(g))
    lo, mid, hi = a[k, i - 1], a[k, i], a[k, i + 1]
    best = f[i] + 0.5 * (lo - hi) / (lo - 2 * mid + hi) * (f[1] - f[0])
    return g * np.exp(-2j * np.pi * np.outer(best, u))


def level(ph, w):
    """A phase over the flight without its mean and steady drift: those move the picture, and the track knows better than the echoes where it was."""
    n = np.arange(len(ph)) - len(ph) / 2
    A = np.stack([np.ones(len(ph)), n], 1)
    return ph - A @ np.linalg.lstsq(A * w[:, None], ph * w, rcond=None)[0]


WIDTHS = (30, 45, 70, 100, 150, 250, 400, 700)


MORE = 1.003                                             # by how much sharper the bold way's picture must be. Tried on 19 pairs (four scenes, up to six tracks): it never took the worse of the two


def careful(g, w):
    """What to add to the phases: how much to smooth and how much to believe, asked of two halves of the spots. None: they agree on nothing, leave the track alone."""
    best = (0.0, None)
    for width in WIDTHS:                                # every other spot, and the rest: two answers that share the track's error and no noise
        a, b = (smoothed(g[q::2].sum(0), width) for q in (0, 1))
        step = level(np.unwrap(np.angle(a + b)), w)
        differ = level(np.unwrap(np.angle(a * b.conj())), w) / 2
        size, noise = (w * step ** 2).sum(), (w * differ ** 2).sum()
        if size - 2 * noise > best[0]:                  # what is gained: the error taken away less the noise brought in
            best = (size - 2 * noise, step * (1 - noise / size))
    return best[1]


def bold(g, w, width):
    """What to add to the phases, by the change from sweep to sweep (phase-gradient autofocus: Wahl, Eichel, Ghiglia, Jakowatz, 1994). Each spot's answers are smoothed by themselves;
    then the turning from one sweep to the next is asked of all of them together, and the turnings are added up. No spot's own phase matters, and no whole turn can be lost."""
    from scipy.ndimage import gaussian_filter1d
    s = gaussian_filter1d(g.real, width / 2.355, axis=1, mode="nearest") + 1j * gaussian_filter1d(g.imag, width / 2.355, axis=1, mode="nearest")
    turn = np.angle((s[:, :-1].conj() * s[:, 1:]).sum(0))
    return level(np.concatenate([[0.0], np.cumsum(turn)]), w)


def find(prof, track, x, y, Q, rounds=8, tell=None, pad=R.PAD):
    """The phase that every sweep is off by, from the echoes: prof (sweep, bin), track (sweep, 3) as it is believed. -> (phases, the images' sharpness round by round).
    Twice: carefully from the track as it is; and boldly first, believing the 150 brightest spots whatever they say, then carefully from there. The bold way finds an error of many
    turns, and spoils a good track over bare ground: it is kept only if its picture is the sharper one. tell: a list that gets (phases, image) of every round of the way kept.
    pad: how finely the profiles are laid out, as radar.focus takes it."""
    n = len(track)
    w = np.hanning(n + 2)[1:-1]
    xs, ys, zs = (track[:, q].copy() for q in range(3))

    def way(ph, plan):
        kept = []
        for width in plan:
            im = R.focus((prof * np.exp(-1j * ph)[:, None])[None], xs, Q, ys=ys, zs=zs, pad=pad)[0].reshape(len(y), len(x))
            kept.append((ph.copy(), im))
            s, was = _answers(prof, xs, ys, zs, spots(im, x, y, 150 if width else 1000), pad), ph
            for _ in range(5):
                g = own_slope(s * np.exp(-1j * ph), w)  # turned back by what is known already, so that the bell sees only what is left
                mean = (g * w).sum(1) / w.sum()
                rest = (np.abs(g - mean[:, None]) ** 2 * w).sum(1) / w.sum()              # what of its answers is not one steady echo: clutter, a second thing beside it
                g *= (mean.conj() / rest)[:, None] if not width else (1 / np.sqrt((np.abs(g) ** 2).mean(1)))[:, None]
                step = bold(g, w, width) if width else careful(g, w)
                if step is None:
                    break
                ph = level(ph + step, w)
            if not width and np.std(ph - was) < 0.02:   # a tenth of a millimetre: no other round is needed
                break
        im = R.focus((prof * np.exp(-1j * ph)[:, None])[None], xs, Q, ys=ys, zs=zs, pad=pad)[0].reshape(len(y), len(x))
        return kept + [(ph, im)]
    plain = way(np.zeros(n), (0,) * rounds)
    first = way(np.zeros(n), (50, 70, 100, 150, 250))
    other = first[:-1] + way(first[-1][0], (0,) * (rounds // 2))
    kept = other if sharpness(other[-1][1]) > MORE * sharpness(plain[-1][1]) else plain
    if tell is not None:
        tell.extend(kept)
    return kept[-1][0], [sharpness(im) for _, im in kept]


def sharpness(im):
    """The mean power over the square of the mean size: 1.27 (4 over pi) for grain alone, more the more the power is gathered in few places and the darker the shadows are. (The usual
    measure, the mean of the squared powers, hangs on the few brightest spots and on how they fall into the image's grid: it preferred a picture with ghosts in the barn's shadow.)"""
    a = np.abs(im)
    return float((a ** 2).mean() / a.mean() ** 2)


def scene(track, seed=1, without=()):
    """The farm's echoes, H sent and H heard, for a flight along that track (sweep, 3), with the receiver's noise. without: kinds of things left out."""
    P, S, W = R.farm()
    keep = ~np.isin(W, without)
    P, S = P[keep], S[keep]
    d = R.samples(P, S[:, :1] * R.GH, track[:, 0], rng=np.random.default_rng(seed), ys=track[:, 1], zs=track[:, 2])
    return R.profiles(d)[0]


def at_sweeps(t, track, n=None):
    """A track given at the motion sensor's times, at the middles of the H sweeps."""
    from scipy.interpolate import CubicSpline
    n = n or int(round(R.AP / R.STEP))
    ts = (np.arange(n) - (n - 1) / 2) * 2 * R.PRI
    return CubicSpline(t, track)(ts), ts


def blur(ph, true, believed):
    """What is left of the track's error in distance after the phases found, mm rms over the flight, weighed as the image weighs the sweeps."""
    w = np.hanning(len(ph) + 2)[1:-1]
    left = level(-F.apart(believed, true) * 4 * math.pi / R.LAM, w) - ph          # where the drone is believed too far off, the phase turned back was too much
    for _ in range(4):                                  # a whole turn more or less is no error: what counts is how far the sweeps are from being in step
        z = own_slope(np.exp(1j * left)[None], w, 8.0, 321)[0]
        left = np.angle(z * np.exp(-1j * np.angle((z * w).sum())))
    return float(np.sqrt((w * left ** 2).sum() / w.sum()) * R.LAM / (4 * math.pi) * 1e3)


def corner(prof, track, ph, which=1):
    """One corner reflector's own response: its peak and its width along the track at half power, on a fine grid."""
    cx, cy = R.CORNERS[which]
    x = np.arange(-3, 3.0001, 0.02)
    y = np.arange(-0.6, 0.6001, 0.1)
    X, Y = np.meshgrid(cx + x, cy + y)
    Q = np.stack([X.ravel(), Y.ravel(), np.full(X.size, 0.5)], 1)
    a = np.abs(R.focus((prof * np.exp(-1j * ph)[:, None])[None], track[:, 0], Q, ys=track[:, 1], zs=track[:, 2])[0].reshape(X.shape)) ** 2
    j, i = np.unravel_index(np.argmax(a), a.shape)
    row = a[j]
    up = np.flatnonzero(row >= row[i] / 2)
    return float(10 * np.log10(a[j, i])), float(x[up[-1]] - x[up[0]]), float(x[i])


def test():
    """A flight that is straight, focused with a track that is wrong by a known wave: is it found?"""
    n = int(round(R.AP / R.STEP))
    true = np.stack([R.track(), np.zeros(n), np.full(n, R.H)], 1)
    prof = scene(true)
    x, y, Q = R.grid(0.3, 0.3)
    s = np.linspace(-1, 1, n)
    ok = True
    for name, e in (("a parabola of 10 mm", 0.010 * s ** 2), ("one wave of 5 mm and three of 2", 0.005 * np.sin(math.pi * s + 0.4) + 0.002 * np.sin(3 * math.pi * s)), ("nothing", 0 * s)):
        wrong = true + e[:, None] * np.array([0.0, math.cos(R.GRAZE), -math.sin(R.GRAZE)])
        ph, sharp = find(prof, wrong, x, y, Q)
        before, after = blur(0 * ph, true, wrong), blur(ph, true, wrong)
        good = after < 0.6
        ok &= good
        print("%-34s blur %.2f mm before, %.2f after; sharpness %.2f to %.2f   %s" % (name, before, after, sharp[0], sharp[-1], "ok" if good else "WRONG"))
    return 0 if ok else 1


WIND, SEED = 4.0, 7                                      # the flight of the record: of eight, the one whose errors are nearest their mean


def tracks(wind=WIND, seed=SEED):
    """One flight, and what may be believed of it: name -> (sweep, 3) at the H sweeps' middles; "true" is where it was."""
    f = F.fly(wind, seed)
    t, true = f["t"], F.at(f, F.ARM_RADAR)
    rough = dict(rate=1.0, white=(0.012, 0.024), slow=(0.024, 0.045), tau=5.0)
    out = dict(true=at_sweeps(t, true)[0])
    n = len(out["true"])
    out["line"] = np.stack([R.track(), np.full(n, F.ARM_RADAR[1]), np.full(n, R.H + F.ARM_RADAR[2])], 1)       # the line it was told to fly, at the speed it was told
    for name, gnss, more in (("fix", F.FIXED, {}), ("alone", F.ALONE, {}), ("rough", dict(F.FIXED, **rough), dict(shake=10.0, arm_off=0.01, soft=2.0))):
        rec = F.sense(f, seed, gnss=gnss, **more)
        out[name] = at_sweeps(t, F.spline(rec) + F.ARM_RADAR)[0]
        out[name + "~"] = at_sweeps(t, F.eased(rec) + F.ARM_RADAR)[0]
        p, m = F.smooth(rec)
        out[name + "+sensor"] = at_sweeps(t, p + m @ F.ARM_RADAR)[0]
    return out


SAY = [("true", "where it truly was"), ("fix+sensor", "receiver with a base, and motion sensor"), ("fix~", "receiver with a base, a curve near its fixes"), ("fix", "receiver with a base, a curve through them"), ("rough+sensor", "every estimate of the sensors at its worst"),
       ("alone+sensor", "receiver without a base, and motion sensor"), ("alone~", "receiver without a base, near its fixes"), ("alone", "receiver without a base, through them"), ("line", "nothing: the line it was told to fly")]


def farm(names=None, wind=WIND, seed=SEED):
    """The farm from one flight, focused with each of its tracks, before and after autofocus; kept in build/selfcal_NAME.npz for the pictures."""
    os.makedirs(BUILD, exist_ok=True)
    tr = tracks(wind, seed)
    kept = os.path.join(BUILD, "selfcal_echoes_%g_%d.npz" % (wind, seed))
    if not os.path.exists(kept) or not np.array_equal(np.load(kept)["track"], tr["true"]):          # the echoes belong to one path: when the flight's model changes, they are made again
        part = "%s.%d.npz" % (kept, os.getpid())
        np.savez(part, prof=scene(tr["true"]).astype(np.complex64), track=tr["true"])
        os.replace(part, kept)
    prof = np.load(kept)["prof"].astype(complex)
    x, y, Q = R.grid(0.3, 0.3)
    n = np.zeros(len(prof))
    best = [corner(prof, tr["true"], n, q) for q in range(3)]
    for name, say in SAY:
        if names and name not in names:
            continue
        # a track may be metres off as a whole, which moves the picture; it is put back by its mean here so that the same ground is looked at
        believed = tr[name] - (tr[name] - tr["true"]).mean(0) * (1.0 if name.startswith("alone") else 0.0)
        tell = []
        ph, sharp = find(prof, believed, x, y, Q, tell=tell)
        if name == ROUNDS:
            np.savez(os.path.join(BUILD, "selfcal_rounds.npz"), ph=np.array([p for p, _ in tell]), im=np.array([i for _, i in tell]).astype(np.complex64), x=x, y=y, believed=believed, true=tr["true"])
        ims = [R.focus((prof * np.exp(-1j * q)[:, None])[None], believed[:, 0], Q, ys=believed[:, 1], zs=believed[:, 2])[0].reshape(len(y), len(x)) for q in (n, ph)]
        got = [[corner(prof, believed, u, q) for q in range(3)] for u in (n, ph)]
        loss = [[g[q][0] - best[q][0] for q in range(3)] for g in got]
        res = dict(name=name, say=say, wind=wind, seed=seed, blur=[blur(n, tr["true"], believed), blur(ph, tr["true"], believed)], loss=loss, width=[[g[q][1] for q in range(3)] for g in got])
        print("%-46s in step to %5.2f -> %5.2f mm   reflectors %s -> %s dB   widest %.2f -> %.2f m" % (
            say, *res["blur"], " ".join("%5.1f" % v for v in loss[0]), " ".join("%5.1f" % v for v in loss[1]), max(res["width"][0]), max(res["width"][1])), flush=True)
        np.savez(os.path.join(BUILD, "selfcal_%s.npz" % name), ph=ph, before=ims[0].astype(np.complex64), after=ims[1].astype(np.complex64), x=x, y=y, true=tr["true"], believed=believed, res=json.dumps(res))
    return 0


ROUNDS = "alone~"                                        # the track whose rounds are kept for the film, tutorial/anim_method.py
LESS = dict(reflectors=("corner", "dihedral"), buildings=("corner", "dihedral", "wall", "roof", "tractor", "fence"), trees=("corner", "dihedral", "wall", "roof", "tractor", "fence", "trees"))
LEFT = dict(reflectors="no reflectors: barn, fence, tractor, trees, grass", buildings="trees and grass only", trees="grass only")


def bare(what, wind=WIND, seed=SEED, names=("rough+sensor", "fix~", "alone~", "line")):
    """Does it work where nobody has put reflectors? The same flight over the farm without them; without buildings; over grass alone."""
    tr = tracks(wind, seed)
    prof = scene(tr["true"], without=LESS[what])
    x, y, Q = R.grid(0.3, 0.3)
    out = []
    for name in names:
        believed = tr[name] - (tr[name] - tr["true"]).mean(0) * (1.0 if name.startswith("alone") else 0.0)
        ph, _ = find(prof, believed, x, y, Q)
        out.append(dict(left=LEFT[what], name=name, blur=[blur(0 * ph, tr["true"], believed), blur(ph, tr["true"], believed)]))
        print("%-52s %-46s in step to %5.2f -> %5.2f mm" % (LEFT[what], dict(SAY)[name], *out[-1]["blur"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "selfcal_bare_%s.json" % what), "w"), indent=1)
    return 0


def table():
    """The farm's results once more, from what is kept."""
    rows = [json.loads(str(np.load(os.path.join(BUILD, "selfcal_%s.npz" % n))["res"])) for n, _ in SAY]
    json.dump(rows, open(os.path.join(HERE, "results", "selfcal.json"), "w"), indent=1)
    print("| the track | sweeps in step to, before | after | a reflector's peak, before | after |\n|---|---|---|---|---|")
    for r in rows:
        print("| %s | %.1f mm | %.1f mm | %.1f dB | %.1f dB |" % (r["say"], *r["blur"], np.mean(r["loss"][0]), np.mean(r["loss"][1])))
    return 0


if __name__ == "__main__":
    sys.exit(test() if sys.argv[1:] == ["test"] else table() if sys.argv[1:] == ["table"] else bare(sys.argv[2]) if sys.argv[1:2] == ["bare"] else farm(sys.argv[1:]))
