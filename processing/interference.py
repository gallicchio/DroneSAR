#!/usr/bin/env python3
"""Somebody else's transmitter in the sweep: found, and weighed out of it.

    python3 processing/interference.py [table]          the farm among a suburb's Wi-Fi and beside its own computer's clocks: the image without, with, and cleaned (half an hour the first time; its pictures are kept in processing/build)
    python3 processing/interference.py test             planted bursts and tones: are they found, is nothing else touched, are the holes filled rightly (half a minute); four planted faults
    python3 processing/focus.py REC TRACK IMAGE.npz clean      a real recording, cleaned before it is focused (some minutes for each channel)
    python3 processing/interference.py look REC [between=SEC,SEC]     a recording made with nothing sent: who else is in the band, how strong, and what that would cost an image

SIMULATED: nobody has flown, and how strong Wi-Fi is over the flying site is not known (docs/reviews/2026-12-24-first-principles.md, finding 2, computes 2 to 13 dB more noise in the image).

What a transmitter does to one sweep. It stands still in frequency while the sweep runs past it, so after the mixer it comes down through the receiver's band and out at the other side: a tone
is heard for some 12 us, a Wi-Fi channel 20 MHz wide for 80. That short piece spreads evenly over all distances, as noise does. It doubles the sweep's noise when the transmitter is as strong
at the jack as the noise of the whole swept band, k T F B = -87 dBm. But the receiver listens to 3.3 MHz at a time and not to 265, and there it stands up to 19 dB over the noise: **what is strong
enough to spoil an image is strong enough to be seen in the sweep.** So it can be taken out.

How it is found (first the steady tones: steady(), then the bursts: find()). The ground looks nearly the same from one sweep to the next (the drone moves a centimetre) and somebody else's radio does not. So each sweep is foretold from the three before it and
the three after it that were sent in the same polarization, and what is left over is looked at in pieces of 4.8 us: sums over 1, 2, 4, 8 and 16 pieces in a row, each against its own threshold. That is
how radio telescopes do it (the idea of SumThreshold: Offringa and others, MNRAS 405 (2010) 155, https://arxiv.org/abs/1002.1957), who foretell from a smooth surface and not from neighbours. A burst also
disturbs what is foretold for its neighbours: so the strongest is taken first, and everything is foretold again without it.

What is done about it (ground(), weigh()). Leaving zeros would do for the noise, but a sweep with a gap answers one echo at many distances, and the strong echoes would smear over the weak: far worse than the
strangers were. So the ground is worked out from all that was measured, each sample trusted as far as it deserves, and stands in where it was hit. Nothing about the flight is put in: how the ground looks in the
plane of distance and direction is read from the recording.
"""
import json
import math
import multiprocessing
import os
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")          # small matrices: more threads would only stand in each other's way
import numpy as np                                      # noqa: E402
import scipy.fft as sf                                  # noqa: E402
from scipy.ndimage import uniform_filter, uniform_filter1d                              # noqa: E402

import chain as CH
import reader as RD

import radar as R                                       # noqa: E402

NEAR = 3                                                # sweeps of one polarization looked at on each side
PIECE = 16                                              # samples in a piece: 4.8 us, 1.3 MHz of the sweep
RUNS = (1, 2, 4, 8, 16)                                 # pieces in a row that are summed
SIGMAS = 6.0                                            # how far over the noise a sum must stand
OFFS = [k for k in range(-NEAR, NEAR + 1) if k]
WORKERS = int(os.environ.get("OMP_NUM_THREADS", "6"))


# ---------------------------------------------------------------- finding and filling
def likeness(x, good):
    """How alike sweeps k apart are: r[k] = mean of conj(x[n]) x[n + k], k = 0 to 2 NEAR, each piece of the sweep by itself and then the middle one of all pieces' answers: strangers sit in some
    pieces, the ground is in all. x[sweep, piece, sample]."""
    z = np.where(good[..., None], x, 0)
    r = np.zeros(2 * NEAR + 1, complex)
    for k in range(2 * NEAR + 1):
        n = (good[:len(z) - k] & good[k:]).sum(0) * x.shape[2]
        v = np.einsum("npt,npt->p", z[:len(z) - k].conj(), z[k:]) / np.maximum(n, 1)
        v = v[n > 0]
        r[k] = np.median(v.real) + 1j * np.median(v.imag)
    return r


def weights(r):
    """For each of the 64 ways in which some of the six neighbours may be missing: the weights that foretell a sweep best from those that are left. -> (w[pattern, 6], left[pattern]);
    bit i set: neighbour OFFS[i] is there. left: the power that stays unforetold, against that with all six there."""
    cov = lambda k: r[k] if k >= 0 else np.conj(r[-k])                  # noqa: E731
    w = np.zeros((1 << len(OFFS), len(OFFS)), np.complex64)
    left = np.full(1 << len(OFFS), r[0].real)
    for p in range(1, 1 << len(OFFS)):
        j = [i for i in range(len(OFFS)) if p >> i & 1]
        A = np.array([[cov(OFFS[b] - OFFS[a]) for b in j] for a in j])  # E conj(x_a) x_b
        b = np.array([cov(-OFFS[a]) for a in j])
        w[p, j] = v = np.linalg.solve(A + 1e-6 * r[0].real * np.eye(len(j)), b)
        left[p] = r[0].real - np.vdot(b, v).real
    return w, left / left[-1]


def foretell(x, good, w):
    """Every piece of every sweep from its neighbours, those left out that are not good. w: from weights(). -> (what is foretold, how much of a sweep that leaves over, against six good neighbours)."""
    w, left = w
    n = len(x)
    pat = np.zeros(good.shape, np.int64)
    for i, k in enumerate(OFFS):
        a, b = max(0, -k), min(n, n - k)
        pat[a:b] |= good[a + k:b + k].astype(np.int64) << i
    out = np.zeros_like(x)
    for i, k in enumerate(OFFS):
        a, b = max(0, -k), min(n, n - k)
        out[a:b] += w[pat[a:b], i][..., None] * np.where(good[a + k:b + k][..., None], x[a + k:b + k], 0)
    return out, left[pat]


def find(xs, sigmas=SIGMAS, rounds=8, runs=RUNS, tell=None):
    """The pieces with somebody else in them. xs: the receivers' samples of one polarization's sweeps, each [sweep, piece, sample]. -> bad[sweep, piece]."""
    bad = np.zeros(xs[0].shape[:2], bool)
    for turn in range(rounds):
        q = 0
        for x in xs:
            f, left = foretell(x, ~bad, weights(likeness(x, ~bad)))
            e = (np.abs(x - f) ** 2).mean(2) / left
            good = np.where(bad, np.nan, e)
            with np.errstate(all="ignore"):
                usual = np.nanmedian(good, 0)
            usual = np.where(np.isfinite(usual), usual, np.nanmedian(usual))
            q = q + e / usual / len(xs)
        spread = 1 / math.sqrt(PIECE * len(xs))                         # of one piece's mean power, about 1, when there is only noise in it
        q = np.where(bad, 1.0, q)
        new = np.zeros_like(bad)
        # a burst leaves a ghost of itself in what is foretold for its neighbours: only the strongest of seven in a row is taken in one turn
        for m in runs:
            level = 1 + sigmas * spread / math.sqrt(m)
            s = sums(q, m, new, level)
            over = s > level * (1 + 1e-6)
            top, whole = np.ones_like(over), sums(q, m, new, np.inf)    # who is strongest is asked of the whole power: by the capped one a burst's ghosts would win
            for k in OFFS:
                a, b = max(0, -k), min(len(q), len(q) - k)
                top[a:b] &= whole[a:b] >= whole[a + k:b + k]
            hit = over & top
            for j in range(m):
                new[:, j:j + hit.shape[1]] |= hit
        new &= ~bad
        if tell:
            tell("turn %d: %d pieces" % (turn + 1, new.sum()))
        if not new.any():
            break
        bad |= new
    wide = bad.copy()                                                   # and the piece on either side: a burst has edges
    wide[:, 1:] |= bad[:, :-1]
    wide[:, :-1] |= bad[:, 1:]
    return wide


def ground(x, trust, turns=60, passes=2, start=None, tell=None):
    """What the ground alone would have written, everywhere. x[sweep, sample]; trust, the same shape: 1 for a sample with nothing in it but ground and noise, less where a stranger adds to the noise (1 / how many
    times as strong as the noise the two are together), 0 for a hole.

    Seen in the plane of pitch (distance) and of change from sweep to sweep (direction), the ground is a small patch: the antenna's beam lets only slow changes through, and noise is everywhere. The picture in that
    plane is sought that fits the samples as well as each can be trusted and is no stronger anywhere than the ground is there (a Wiener filter with weights, solved by conjugate gradients). How strong the ground is
    there is read from the recording itself, first roughly, then from the first answer. A margin round the recording is a hole, so that its two ends need not fit together.
    -> the ground's samples; the mean power of the noise in a sample; what a further call can start from."""
    m0, m1 = 40, 80
    shape = (sf.next_fast_len(x.shape[0] + 2 * m0), sf.next_fast_len(x.shape[1] + 2 * m1))
    at = np.s_[m0:m0 + x.shape[0], m1:m1 + x.shape[1]]
    w = np.zeros(shape, np.float32)
    w[at] = trust
    mine = (trust * x).sum(0) / np.maximum(trust.sum(0), 1e-6)          # what every sweep has alike (the leakage) is set aside: it is large, and not round
    y = np.zeros(shape, np.complex64)
    y[at] = trust * (x - mine)
    F = lambda v: sf.fft2(v, workers=WORKERS, norm="ortho")             # noqa: E731
    B = lambda v: sf.ifft2(v, workers=WORKERS, norm="ortho")            # noqa: E731
    dot = lambda a, b: float(np.vdot(a, b).real)                        # noqa: E731
    Y = F(y)
    far = np.abs(sf.fftfreq(shape[0])) > 0.33                           # changes too fast for the ground: only noise
    share = float(w.mean())
    p = np.abs(Y) ** 2
    noise = float(np.median(np.median(p[far], 0))) / math.log(2) / share
    z = None if start is None else start
    for turn in range(passes):
        if z is None:
            smooth = uniform_filter(p, 5, mode="wrap") / share
            strong = np.where(smooth > 2.5 * noise, smooth - noise, 0)
        else:
            smooth = uniform_filter(np.abs(F(z)) ** 2, 5, mode="wrap")
            strong = np.where(smooth > 0.02 * noise, smooth, 0)         # z is the ground alone
        a = np.sqrt(strong / noise).astype(np.float32)                  # the ground's size over the noise's, cell by cell
        rhs = a * Y
        r0 = dot(rhs, rhs)
        if z is None:
            u, res = np.zeros_like(rhs), rhs.copy()
        else:
            u = np.where(a > 0, F(z) / np.maximum(a, 1e-6), 0).astype(np.complex64)
            res = rhs - u - a * F(w * B(a * u))
        d, rr = res.copy(), dot(res, res)
        for k in range(turns):
            q = d + a * F(w * B(a * d))
            al = rr / dot(d, q)
            u += al * d
            res -= al * q
            rn = dot(res, res)
            d = res + rn / rr * d
            rr = rn
            if rr < 1e-6 * r0:
                break
        z = B(a * u)
        if tell:
            tell("   pass %d: %d steps, left over %.1g" % (turn + 1, k + 1, math.sqrt(rr / r0)))
    return z[at] + mine, noise, z


def sums(q, m, bad, level):
    """The mean of every m pieces in a row; a piece that is known to be bad counts as `level` and no more, or one loud piece would condemn the fifteen beside it."""
    c = np.cumsum(np.pad(np.where(bad, np.minimum(q, level), q), ((0, 0), (1, 0))), 1)
    return (c[:, m:] - c[:, :-m]) / m


def runs_over(q, spread, sigmas=SIGMAS, runs=RUNS):
    """Which pieces belong to a run of 1, 2, 4, 8 or 16 whose mean power stands too far over 1 (SumThreshold's way), and the piece on either side: a burst has edges."""
    bad = np.zeros(q.shape, bool)
    for m in runs:
        level = 1 + sigmas * spread / math.sqrt(m)
        over = sums(q, m, bad, level) > level * (1 + 1e-6)
        for j in range(m):
            bad[:, j:j + over.shape[1]] |= over
    wide = bad.copy()
    wide[:, 1:] |= bad[:, :-1]
    wide[:, :-1] |= bad[:, 1:]
    return wide


def weigh(x, bad, tell=None):
    """One receiver's sweeps of one polarization, x[sweep, sample]: the strangers weighed. bad[sweep, piece]: the first find. The ground is estimated without the bad pieces; what is then left over says how strong the
    stranger is in each piece; and the ground is estimated again, with every sample trusted as far as it deserves. -> (x with only as much of the leftover as is trusted, trust[sweep, piece])."""
    z, _, start = ground(x, np.repeat(~bad, PIECE, 1).astype(np.float32), 50, 2, tell=tell)
    for turns in (50, 300):                                             # the last until it stands still: what is not filled well lies where the ground lies, and the picture sees all of it
        left = (np.abs(x - z) ** 2).reshape(len(x), -1, PIECE).mean(2)
        usual = np.median(left, 0)
        usual = np.maximum(usual, 0.7 * np.median(usual))               # a channel that is busy half of the time has no usual noise of its own
        usual = np.minimum(usual, 1.4 * np.median(usual))
        q = left / usual
        bad = runs_over(q, 1 / math.sqrt(PIECE))
        near = np.maximum(q, uniform_filter1d(q, 3, axis=1, mode="nearest"))
        trust = np.where(bad, 1 / np.maximum(near, 1), 1).astype(np.float32)
        t = np.repeat(trust, PIECE, 1)
        z, _, start = ground(x, t, turns, 1, start, tell)
    return (z + t * (x - z)).astype(np.complex64), trust


def moving(z):
    """Without what is the same over 200 sweeps, which is our own: the leakage, the converters' offsets."""
    return z - uniform_filter1d(z.real, 201, axis=0, mode="nearest") - 1j * uniform_filter1d(z.imag, 201, axis=0, mode="nearest")


def direction(z):
    """The one direction in a window's space that most of the sweeps share. -> (its power over what noise alone would give, the direction h (a sweep is c h^H), its share of all power)."""
    n, width = z.shape
    z = z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-30)
    lam, v = np.linalg.eigh(z.conj().T @ z / n)
    return lam[-1] / max(np.median(lam) * (1 + math.sqrt(width / n)) ** 2, 1e-12), v[:, -1], float(lam[-1])


def steady(xs, width=96, hop=32, over=3.0, most=6):
    """Tones that never go off, taken out of the samples xs in place (each [sweep, sample]). Such a tone comes at the same moment of every sweep and so leaves no good neighbour to fill from. But its shape is
    the same every time too, up to its phase: in what the neighbours do not foretell it is one direction in the space of a window's 96 samples, an eigenvector of their covariance (every sweep counted alike,
    so that a loud burst in a few sweeps makes none). An echo keeps its pitch, a stranger's tone runs through the receiver's whole band: a direction that fills less than a fifth of the band is an echo's, and stays.
    How strong the tone is in each sweep is then read with the weights that pass its shape and as little as possible of all else (minimum variance, Capon): it is heard at the pitches where no echo is,
    and the echoes are left whole. -> [(first sample of the window, receiver, share of the leftover's power, its energy in a sweep: mean over the sweeps of the sum of |sample|^2, its middle's sample)]"""
    found = []
    for rx, x in enumerate(xs):
        y = x[:, :x.shape[1] // PIECE * PIECE].reshape(len(x), -1, PIECE)
        good = np.ones(y.shape[:2], bool)
        left = (y - foretell(y, good, weights(likeness(y, good)))[0]).reshape(len(x), -1)
        starts = range(0, left.shape[1] - width + 1, hop)
        share = [direction(left[:, a:a + width])[0] for a in starts]
        quiet = np.argsort(share)[:max(4, len(starts) // 4)]            # the windows with the least of a direction in them: there is no tone in those, only echoes and noise, which are the same all along the sweep
        cov = sum((lambda z: z.conj().T @ z / len(z))(moving(x[:, starts[i]:starts[i] + width]).astype(complex)) for i in quiet) / len(quiet)
        cov += 1e-4 * np.trace(cov).real / width * np.eye(width)
        for a in starts:
            for _ in range(most):
                much, h, lam = direction(left[:, a:a + width])
                if much < over:
                    break
                band = np.abs(np.fft.fft(h)) ** 2                       # sums to `width`
                if width / (band ** 2).sum() < 0.2:                     # 1: the whole band evenly; 1 / width: one pitch
                    break
                u = np.linalg.solve(cov, h)
                c = moving(x[:, a:a + width]) @ u / np.vdot(h, u)
                x[:, a:a + width] -= (c[:, None] * h.conj()[None]).astype(x.dtype)
                left[:, a:a + width] -= (left[:, a:a + width] @ h)[:, None] * h.conj()[None]
                found.append((a, rx, lam, float(np.mean(np.abs(c) ** 2)), a + float((np.abs(h) ** 2 * np.arange(width)).sum())))
    return found


def clean(rec, how="weigh", tell=None, only=None):
    """Takes strangers out of a reader.Recording, in place: first the steady tones, then the bursts. how: weigh (weigh() above); neighbours (cut out, and filled with what the six neighbours foretell: quick, and good
    while few samples are hit); zero (cut out, the holes left: only to show what that does). only: a list like [("H", 0)] of what was sent and which receiver, if not all four are wanted.
    -> {(sent, receiver): (sweeps, trust[sweep, piece], the steady tones' windows)}."""
    n = rec.x.shape[1] // PIECE * PIECE
    k0, k1, _ = RD.usable()
    a, b = k0 // PIECE, -(-k1 // PIECE)                                 # only what an image uses is looked at
    s = np.s_[a * PIECE:b * PIECE]
    out = {}
    for sent in ("H", "V"):
        k = np.flatnonzero((rec.pol == sent) & rec.sent)
        mine = [rx for rx in (0, 1) if only is None or (sent, rx) in only]
        if len(k) < 4 * NEAR or not mine:
            continue
        xs = [rec.x[k, s, rx].astype(np.complex64) for rx in (0, 1)]
        tone = steady(xs)
        if tell and tone:
            t = RD.usable()[2]
            tell("%s: steady tones found near %s MHz" % (sent, ", ".join("%.0f" % v for v in sorted({round((CH.PLAN.at(t[min(a * PIECE + int(q[4]), n - 1)]) - CH.FS_OUT / 2) / 1e6) for q in tone}))))
        cube = [x.reshape(len(k), -1, PIECE) for x in xs]
        bad = find(cube)
        for rx in mine:
            if how == "weigh":
                y, trust = weigh(xs[rx], bad, tell)
            else:
                f = foretell(cube[rx], ~bad, weights(likeness(cube[rx], ~bad)))[0] if how == "neighbours" else np.zeros_like(cube[rx])
                y, trust = np.where(bad[..., None], f, cube[rx]).reshape(xs[rx].shape), (~bad).astype(np.float32)
            full = rec.x[k, :, rx]
            full[:, s] = y
            rec.x[k, :, rx] = full
            out[sent, rx] = (k, trust, tone)
            if tell:
                tell("sent in %s, receiver %s: %.1f %% of the samples hit, in %.0f %% of the sweeps; %.1f %% of all that was measured is kept" % (
                    sent, "HV"[rx], 100 * (trust < 1).mean(), 100 * (trust < 1).any(1).mean(), 100 * trust.mean()))
    return out


# ---------------------------------------------------------------- strangers to plant
CHANNELS = [5660 + 20 * i for i in range(4)] + [5745 + 20 * i for i in range(5)] + [5845, 5865, 5885]      # MHz: the 20 MHz Wi-Fi channels that the sweep crosses, 132 to 144, 149 to 165, 169 to 177
WIDE = [5690, 5775, 5855]                                # and the 80 MHz ones: 138, 155, 171
FULL = 10 * math.log10(CH.KT * 10 ** (CH.NF_RX / 10) * (CH.PLAN.slope * CH.PLAN.linear) / 1e-3)             # dBm: the noise of the whole swept band


class Guests:
    """Transmitters in the sweep's band. bursts: [(second it begins, seconds it lasts, MHz, width in MHz or 0 for a tone, dBm at the jack)]. The two receivers hear each with a phase of its own."""

    def __init__(self, bursts, seed=1):
        self.b, self.seed = np.array(sorted(bursts), float).reshape(-1, 5), seed
        self.longest = self.b[:, 1].max() if len(self.b) else 0.0

    def __call__(self, s, rx):
        n = CH.PERIOD
        t = np.arange(n) / CH.FS
        x = np.zeros(n, complex)
        begin = s * n / CH.FS
        end = CH.PLAN.lead + CH.PLAN.linear
        fs = CH.PLAN.at(t)
        a, b = np.searchsorted(self.b[:, 0], (begin - self.longest, begin + t[-1]))
        for i in range(a, b):
            t0, dur, mhz, width, dbm = self.b[i]
            if t0 + dur < begin:
                continue
            rng = np.random.default_rng([self.seed, s, rx, i])
            d = fs - mhz * 1e6
            on = (begin + t >= t0) & (begin + t < t0 + dur) & (t < end)
            w = 1e-3 * 10 ** (dbm / 10)
            if width:                                                   # what passes the receiver of a Wi-Fi burst is noise of the burst's density, while the sweep is in its channel
                k = np.flatnonzero(on & (np.abs(d) < width * 0.5e6))
                x[k] += math.sqrt(w / (width * 1e6) * CH.FS / 2) * (rng.standard_normal(len(k)) + 1j * rng.standard_normal(len(k)))
            else:
                k = np.flatnonzero(on & (np.abs(d) < 0.48 * CH.FS))
                x[k] += math.sqrt(w) * np.exp(2j * np.pi * np.cumsum(d)[k] / CH.FS + 1j * rng.uniform(0, 2 * np.pi))
        return x


def suburb(seconds, rise_db=5.4, points=45, duty=0.02, seed=3, width=20.0):
    """Wi-Fi as over a suburb: `points` transmitters, their powers spread by some 8 dB, each on for `duty` of the time in bursts of 0.2 to 2 ms, all scaled together so that the image's noise
    rises by rise_db (5.4: what the review of 2026-12-24 computed for 800 homes to a square kilometre at 2 %). width: MHz of a channel, 20 or 80: the same power, thinner and four times as long in
    each sweep that it meets."""
    rng = np.random.default_rng(seed)
    p = rng.normal(0, 8, points)
    f = rng.choice(CHANNELS if width < 40 else WIDE, points)
    u = ((f[:, None] + (width * np.linspace(-0.45, 0.45, 9) if width >= 40 else np.zeros(1))) * 1e6 - CH.PLAN.at(CH.PLAN.lead)) / (CH.PLAN.slope * CH.PLAN.linear)
    w = (np.sin(np.pi * np.clip(u, 0, 1)) ** 4 / 0.375).mean(1)
    p += 10 * math.log10((10 ** (rise_db / 10) - 1) / (duty * (w * 10 ** (p / 10)).sum())) + FULL
    out = []
    for dbm, mhz in zip(p, f):
        t = rng.exponential(0.0011 / duty)
        while t < seconds:
            dur = rng.uniform(0.2e-3, 2e-3)
            out.append((t, dur, mhz, width, dbm))
            t += dur + rng.exponential(0.0011 / duty)
    return out, p


def clocks(dbm, seconds):
    """Steady tones that are not in step with the head: the harmonics of a computer's 54 MHz crystal and of the Ethernet chip's 25 MHz one that fall into the sweep, each `dbm` at the jack."""
    f = [54.0 * n for n in range(1, 200)] + [25.0005 * n for n in range(1, 400)]
    return [(0.0, seconds, v, 0.0, dbm) for v in f if 5655 < v < 5920]


# ---------------------------------------------------------------- the farm among them
SECONDS = 8.2                                           # a little over the 8 s of the model's flight
CASES = {                                               # name: (what it is, the strangers)
    "suburb": ("a suburb's Wi-Fi: 45 transmitters, each on for 2 % of the time", lambda: suburb(SECONDS)[0]),
    "wide": ("the suburb with channels of 80 MHz and not 20", lambda: suburb(SECONDS, width=80.0)[0]),
    "campus": ("a campus: 60 transmitters, each on for 3.5 % of the time", lambda: suburb(SECONDS, 13.4, 60, 0.035, seed=5)[0]),
    "clocks": ("the pod's own computers: 15 steady tones of -95 dBm at the jack", lambda: clocks(-95.0, SECONDS)),
    "both": ("the suburb and the tones together", lambda: suburb(SECONDS)[0] + clocks(-95.0, SECONDS)),
}
GRASS = ((-44.5, -37.0), (-5.0, 33.0))                  # as compare.py has it


def recording(name, workers=8, **kw):
    """The farm at 300 m with 100 mW, as recorded: name "nothing" (no strangers), "bare" (no strangers, no noise: what the others are held against) or one of CASES."""
    import twin as TW
    if name == "bare":
        kw = dict(thermal=False, leak_noise=False, echo_noise=False, **kw)
    g = Guests(CASES[name][1](), seed=len(name)) if name in CASES else None
    case = TW.Case(300.0, 20.0, guests=g, name="strangers_" + name, **kw)
    path = os.path.join(CH.BUILD, case.name + ".rec")
    if not os.path.exists(path + ".track"):
        TW.make(case, path, workers)
    return RD.Recording(path), RD.load_track(path + ".track")


def picture(rec, track):
    import focus as FO
    x, y, Q = R.grid()
    return FO.image(rec, track, Q, ("HH",))[0][0].reshape(len(y), len(x)), x, y


def job(name, how):
    """One image, kept. how: "" (as recorded) or clean()'s; HH only."""
    path = os.path.join(CH.BUILD, "strangers_%s_%s.npz" % (name, how or "raw"))
    if not os.path.exists(path):
        rec, track = recording(name)
        cut = {}
        if how:
            _, trust, tone = clean(rec, how, tell=print, only=[("H", 0)])["H", 0]
            cut = dict(trust=trust, tones=len(tone))
        img, x, y = picture(rec, track)
        np.savez(path, img=img.astype(np.complex64), x=x, y=y, **cut)
    d = np.load(path)
    return {k: d[k] for k in d}


def table():
    """The noise in the image, against the image without any: mean power over the picture, in dB over what the receiver alone puts there."""
    ref = job("bare", "")
    x, y = ref["x"], ref["y"]
    err = lambda d: float((np.abs(d["img"] - ref["img"]) ** 2).mean())                             # noqa: E731
    own = err(job("nothing", ""))
    box = np.ix_((y >= GRASS[1][0]) & (y <= GRASS[1][1]), (x >= GRASS[0][0]) & (x <= GRASS[0][1]))
    grass = float((np.abs(ref["img"][box]) ** 2).mean())
    db = lambda v: 10 * math.log10(v)                                                              # noqa: E731
    out = dict(grass_over_noise=round(db(grass / own), 1), cases={})
    print("the receiver's own noise lies %.1f dB under the grass (300 m, 100 mW, HH)" % db(grass / own))
    print("| strangers | samples hit | noise in the image, as recorded | weighed | cut out, filled from six neighbours | cut out, the holes left |\n|---|---|---|---|---|---|")
    hows = ("", "weigh", "neighbours", "zero")
    for name, (what, _) in [("nothing", ("nobody", None))] + list(CASES.items()):
        v = {how: round(db(err(job(name, how)) / own), 1) for how in hows}
        d = job(name, "weigh")
        out["cases"][name] = dict(what=what, hit=round(100 * float((d["trust"] < 1).mean()), 1), kept=round(100 * float(d["trust"].mean()), 1), tones=int(d["tones"]), noise={how or "raw": q for how, q in v.items()})
        print("| %s | %.1f %% | %+.1f dB | %+.1f dB | %+.1f dB | %+.1f dB |" % (what, out["cases"][name]["hit"], *[v[how] for how in hows]))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "interference.json"), "w"), indent=1)
    return 0


def look(rec, tell=print):
    """What a recording says about other people's transmitters when nothing was sent and the sweep ran: the listen-only flight, or the bench with the pod's own computers on. All sweeps are taken, whatever their flags.
    -> {receiver: dict(tones=[(MHz, dBm at the jack)], busy=[(MHz, share of the sweeps with somebody there, their mean dBm)], rise=dB that they would add to an image's noise)}. The dBm are counted from the noise,
    which is taken to be the receiver's own: kTB of the whole sweep and its 2.9 dB."""
    k0, k1, t = RD.usable()
    a, b = k0 // PIECE, -(-k1 // PIECE)
    f = (CH.PLAN.at(t[a * PIECE:b * PIECE]) - CH.FS_OUT / 2) / 1e6      # MHz: the middle of what the receiver hears at that moment
    out = {}
    for rx in (0, 1):
        x = moving(rec.x[:, a * PIECE:b * PIECE, rx].astype(np.complex64))
        n = x.shape[1]
        p = (np.abs(x) ** 2).reshape(len(x), -1, PIECE).mean(2)
        noise = np.median(np.percentile(p, 30, axis=0)) / float(np.percentile(np.random.default_rng(1).gamma(PIECE, 1 / PIECE, 20000), 30))
        dbm = lambda e: FULL + 10 * math.log10(max(e, 1e-30) / noise / (CH.FS_OUT * CH.PLAN.linear))        # noqa: E731  a sweep's energy from one transmitter -> its power at the jack
        w = np.hanning(n + 1)[:n].reshape(-1, PIECE).mean(1) ** 2
        rise = 10 * math.log10(max(float((p / noise * w).sum() / w.sum() / len(p)), 1e-3))
        tones = []
        for at, _, _, e, m in sorted(steady([x])):
            if tones and at - tones[-1][2] <= 32:                       # the same tone in the next window
                tones[-1] = [tones[-1][0] + e, tones[-1][1] + e * m, at]
            else:
                tones.append([e, e * m, at])
        tones = [(float(f[min(int(round(m / e)), n - 1)]), dbm(e)) for e, m, _ in tones]
        q = (np.abs(x) ** 2).reshape(len(x), -1, PIECE).mean(2) / noise
        bad = runs_over(q, 1 / math.sqrt(PIECE), 8.0)                   # a list for a person to read: no false names in it
        mid = f.reshape(-1, PIECE).mean(1)
        busy = []
        for mhz in range(5660, 5920, 20):
            k = np.flatnonzero(np.abs(mid - mhz) < 10)
            on = bad[:, k].mean(1) > 0.3
            if len(k) and on.mean() > 0.002:
                busy.append((mhz, float(on.mean()), dbm(float((q[on][:, k] - 1).sum(1).mean()) * PIECE * noise)))
        out[rx] = dict(tones=tones, busy=busy, rise=rise)
        tell("receiver %s: these would add %.1f dB to an image's noise" % ("HV"[rx], rise))
        tell("   steady tones: " + (", ".join("%.0f MHz %.0f dBm" % v for v in tones) or "none"))
        tell("   somebody there now and then: " + (", ".join("%d MHz in %.1f %% of the sweeps, %.0f dBm" % (m, 100 * s, d) for m, s, d in busy) or "nobody"))
    return out


def test():
    """A made-up stretch: 500 sweeps of one polarization, a ground of 400 echoes that turn slowly, our own leakage, noise, and strangers. The cleaner must leave a clean stretch alone, and must bring what is wrong with
    a dirty one, looked at where the ground lies, down near the clean one's noise. Then four faults are planted in the cleaner, each of which must be seen. All side by side."""
    rng = np.random.default_rng(4)
    n, m = 320, 48 * PIECE
    t, u = np.arange(m) / CH.FS_OUT, np.arange(n)
    ground_ = np.zeros((n, m), complex)
    for f, d, a in zip(rng.uniform(-1.25e6, -1.0e6, 400), rng.uniform(-0.2, 0.2, 400), rng.rayleigh(1.0, 400)):      # pitch, turns from sweep to sweep, strength
        ground_ += a * np.exp(2j * np.pi * (d * u[:, None] + f * t[None] + rng.uniform()))
    ground_ *= 8 / np.sqrt((np.abs(ground_) ** 2).mean())                                                          # 18 dB over the noise, as the farm is
    leak = 40 * np.exp(2j * np.pi * -1.6e6 * t)
    cn = lambda shape: (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / math.sqrt(2)              # noqa: E731
    quiet = (ground_ + leak + cn((n, m))).astype(np.complex64)
    burst, tone = np.zeros((n, m), complex), np.zeros((n, m), complex)
    for _ in range(120):
        i, j, long, p = rng.integers(n), rng.integers(m - 260), rng.integers(20, 260), 10 ** rng.uniform(0.3, 3.0)
        burst[i, j:j + long] += math.sqrt(p) * cn(long)
    for at_, p in ((230, 12.0), (520, 5.0)):
        k = np.arange(m) - at_
        chirp = np.exp(1j * np.pi * CH.PLAN.slope * (k / CH.FS_OUT) ** 2) * (np.abs(k) < 0.45 * CH.FS_OUT ** 2 / CH.PLAN.slope)
        tone += math.sqrt(p) * np.exp(2j * np.pi * rng.uniform(size=n))[:, None] * chirp
    truth = ground_ + leak
    P = np.abs(sf.fft2(ground_)) ** 2
    where = uniform_filter(P, 5, mode="wrap") > 1e-4 * P.max()
    seen = lambda e: float((np.abs(sf.fft2(e)) ** 2)[where].sum())                                                 # noqa: E731
    own = seen(quiet - truth)

    def worked(x):
        x = x.astype(np.complex64).copy()
        found = steady([x])
        y, trust = weigh(x, find([x.reshape(n, -1, PIECE)]))
        return 10 * math.log10(seen(y - truth) / own), float((trust < 1).mean()), len(found)

    dirty = quiet + burst + tone
    raw = 10 * math.log10(seen(dirty - truth) / own)
    hit = float((np.abs(burst) ** 2).reshape(n, -1, PIECE).mean(2).__gt__(0.5).mean())
    G = globals()
    whole = G["ground"]

    def blind(x, trust, *r, **k):
        z, nn, st = whole(x, trust, *r, **k)
        return np.where(trust < 1, 0, z), nn, st
    faults = {"": {}, "the steady tones are not looked for": dict(steady=lambda xs, **k: []),
              "nothing is found": dict(find=lambda xs, **k: np.zeros(xs[0].shape[:2], bool), runs_over=lambda q, *r, **k: np.zeros(q.shape, bool)),
              "the holes are left open": dict(ground=blind),
              "everything is suspected": dict(runs_over=lambda q, *r, **k: np.ones(q.shape, bool))}

    def one(what, pipe):                                                # in a process of its own, so a planted fault stays there
        G.update(faults[what])
        pipe.send((worked(quiet), worked(dirty)))
    ctx, got = multiprocessing.get_context("fork"), {}
    jobs = []
    for what in faults:
        p, q = ctx.Pipe(False)
        jobs.append((what, p, ctx.Process(target=one, args=(what, q))))
        jobs[-1][2].start()
    for what, p, pr in jobs:
        got[what] = p.recv()
        pr.join()
    a, b = got.pop("")
    print("clean: %+.2f dB of noise added, %.2f %% of the pieces suspected, %d tones" % (a[0], 100 * a[1], a[2]))
    print("dirty: %+.1f dB as recorded, %+.2f dB cleaned; %.1f %% of the pieces suspected (%.1f %% are hit), tones in %d windows" % (raw, b[0], 100 * b[1], 100 * hit, b[2]))
    judge = lambda q, w: q[0] < 0.3 and q[1] < 0.02 and q[2] == 0 and w[0] < 2.0 and w[2] >= 2                    # noqa: E731
    ok = judge(a, b)
    for what, (u_, v_) in got.items():
        seen_ = not judge(u_, v_)
        print("planted: %-40s clean %+.2f dB, dirty %+.2f dB: %s" % (what, u_[0], v_[0], "found" if seen_ else "NOT FOUND"))
        ok &= seen_
    print("ok" if ok else "FAULT")
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]:
        sys.exit(test())
    if a[:1] == ["job"]:
        job(a[1], a[2] if len(a) > 2 else "")
    elif len(a) in (2, 3) and a[0] == "look":
        look(RD.Recording(a[1], between=tuple(float(v) for v in a[2].split("=")[1].split(",")) if len(a) == 3 else None))
    elif not a or a == ["table"]:
        t0 = time.time()
        table()
        print("%.0f s" % (time.time() - t0))
    else:
        print(__doc__)
        sys.exit(2)
