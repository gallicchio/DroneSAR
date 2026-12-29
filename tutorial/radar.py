#!/usr/bin/env python3
"""The radar of the tutorial: a farm that does not exist, the I/Q samples DroneSAR would record while flying past it, and the image they make.
SIMULATED: no radar has flown. The waveform, the geometry and the antennas are this design's own numbers.

    python3 tutorial/radar.py test      is the arithmetic right? (against a direct sum, and against the radar equation; 20 s)
    python3 tutorial/radar.py           one pass of 40 m: its samples and its images -> tutorial/build/samples.npz, image.npz (50 s on 6 threads)
    python3 tutorial/radar.py passes    sixteen passes at different heights -> tutorial/build/passes.npz (5 minutes)

What is in it: every scatterer's distance to the drone at every sweep, the sweep's tone for it, the four polarizations, shadows, thermal noise.
What is not: the antenna pattern across this small scene, leakage, phase noise, wind in the trees, echoes that bounce more than twice, the 5 mm the drone
moves during a sweep. How strongly each thing on the farm reflects was chosen (`farm`), within what is usual at 5 cm; the ground's own is sim/system_budget.py's estimate.

Axes: x along the track, y across it on the ground (the radar looks towards +y), z up; metres.
Sign: the tone is (sent) x conj(received), so an echo from distance R has the phase + 4 pi R / lambda.
"""
import math
import os
import sys

for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "6")
import numba as nb                                      # noqa: E402
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
os.makedirs(BUILD, exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "sim"))
import system_budget as B                               # noqa: E402

C = B.C
F0, F1, T = B.P["f_lo"], B.P["f_hi"], B.P["t_sweep"]
PRI = T + B.P["t_gap"]                                  # from sweep to sweep; H and V take turns
BW, FC = F1 - F0, (F0 + F1) / 2
K, LAM = BW / T, C / FC
V, H = B.P["v"], B.P["h"]
R0 = 300.0                                              # m, slant range of the scene's middle
Y0 = math.sqrt(R0 ** 2 - H ** 2)                        # m, on the ground
GRAZE = math.asin(H / R0)
N = 800                                                 # I/Q pairs a sweep after filtering down to 0.8 MS/s: room for everything nearer than 450 m
PT, NF = 0.100, 10 ** 0.46                              # W at the antenna jack; noise figure at that power (sim/system_budget.py)
GH, GV = 10 ** 1.39, 10 ** 1.34                         # the panel's gain, H and V (antenna/PANEL_NUMBERS.md)
STEP = 2 * PRI * V                                      # m flown between two sweeps of the same polarization: 11 mm
AP = 40.0                                               # m of track used for the farm's image
CH = ("HH", "HV", "VV")
NOISE = B.K * B.T0 * NF * N / T                         # W in one sample


# ---------------------------------------------------------------- the farm
BARN = dict(x=(-34.0, -12.0), y=(2.0, 13.0), eave=5.0, ridge=8.0)
TREES = [(9.0, -21.0, 7.5, 2.6), (15.5, -19.5, 8.8, 3.1), (22.5, -20.5, 7.0, 2.5), (28.5, -19.0, 9.2, 3.2), (35.5, -20.5, 8.0, 2.8), (41.0, -19.0, 6.5, 2.3)]    # x, y, top, crown radius
POND = (-30.0, -16.0, 10.0, 6.0)
MOUND = (24.0, 20.0, 4.0, 7.0)                          # x, y, height, sigma
LANE = ((-3.5, -36.0), (3.5, 36.0), 2.0)                # from, to, half width
CORNERS = [(-12.0, -24.0), (7.0, 13.0), (42.0, -29.0)]  # trihedral corner reflectors, 30 cm
DIHEDRALS = [(5.0, -28.0, 0.0), (-23.0, -28.0, 45.0)]   # two plates meeting in a horizontal edge, 20 cm; the second turned by 45 degrees about the line of sight
CORNER = 4 * math.pi * 0.30 ** 4 / (3 * LAM ** 2)       # m2
DIHEDRAL = 8 * math.pi * 0.20 ** 4 / LAM ** 2           # m2
SOIL = 8.0 - 1j * 0.08 / (2 * math.pi * FC * 8.854e-12)  # relative permittivity of damp soil at this frequency: a usual figure, not measured
TRACTOR = (-1.0, -8.0, 4.4, 2.0, 2.3)
FENCE = -32.0
HALF = (46.0, 36.0)                                     # half the scene, along and across


def fresnel(graze=GRAZE, eps=SOIL):
    """What flat ground reflects, as amplitudes for H and V (metal: -1 and +1). At this radar's angle V is almost at Brewster's."""
    c, q = math.sin(graze), np.sqrt(eps - math.cos(graze) ** 2)
    return (c - q) / (c + q), (eps * c - q) / (eps * c + q)


def ground(x, y):
    return MOUND[2] * np.exp(-((x - MOUND[0]) ** 2 + (y - MOUND[1]) ** 2) / (2 * MOUND[3] ** 2))


def roof(x, y):
    """Height of the barn's roof there, 0 beside it."""
    (x0, x1), (y0, y1) = BARN["x"], BARN["y"]
    mid = (y0 + y1) / 2
    h = BARN["eave"] + (BARN["ridge"] - BARN["eave"]) * (1 - abs(y - mid) / ((y1 - y0) / 2))
    return np.where((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1), h, 0.0)


def lane(x, y):
    (ax, ay), (bx, by), w = LANE
    L = math.hypot(bx - ax, by - ay)
    return abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / L < w


def pond(x, y):
    return ((x - POND[0]) / POND[2]) ** 2 + ((y - POND[1]) / POND[3]) ** 2 < 1


def lit(px, py, pz, drone=H):
    """How much of the wave reaches a point, one way, in amplitude: 0 behind the barn or the mound, 0.35 through a crown."""
    y = Y0 + py
    out = np.ones(len(px))
    for s in np.linspace(0.02, 40.0, 200):              # back along the line to the drone (taken straight across the track)
        q = py - s
        z = pz + (drone - pz) * s / y
        solid = (z < np.maximum(roof(px, q), ground(px, q)) - 0.05) & (s > 0.3)
        out[solid] = 0
        for tx, ty, top, r in TREES:
            if s > 1.0:
                m = ((px - tx) / r) ** 2 + ((q - ty) / r) ** 2 + ((z - (top - 1.25 * r)) / (1.25 * r)) ** 2 < 1
                out[m] = np.minimum(out[m], 0.35)
    return out


def farm(seed=7):
    """Scatterers: places (n, 3) with y counted from the scene's middle, scattering amplitudes (n, 3) for HH, HV, VV in metres (|S|^2 is the cross-section),
    and what each belongs to."""
    rng = np.random.default_rng(seed)
    cn = lambda *n: (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / math.sqrt(2)       # noqa: E731
    P, S, W = [], [], []

    def add(p, s, name):
        P.append(np.asarray(p, float)), S.append(np.asarray(s, complex)), W.append(np.full(len(p), name, dtype="U8"))

    # the ground: a scatterer at random in every 0.22 m square. Speckle comes of itself: some ten of them share a cell of the image
    d = 0.22
    gx, gy = np.meshgrid(np.arange(-HALF[0], HALF[0], d), np.arange(-HALF[1], HALF[1], d), indexing="ij")
    x, y = (q.ravel() + rng.uniform(0, d, q.size) for q in (gx, gy))
    keep = roof(x, y) == 0
    x, y = x[keep], y[keep]
    s0 = 10 ** (B.P["gamma_db"] / 10) * math.sin(GRAZE) * np.ones(len(x))
    s0[lane(x, y)] *= 10 ** -1.4                        # asphalt: smooth beside 5 cm
    s0[pond(x, y)] *= 10 ** -3.0                        # still water: a mirror
    slope = np.gradient(ground(x[:, None], y[:, None] + np.array([-.1, 0, .1])), 0.1, axis=1)[:, 1]
    s0 *= np.clip(np.sin(GRAZE + np.arctan(slope)) / math.sin(GRAZE), 0.05, None) ** 1.5
    a = np.sqrt(s0 * d * d)
    both, x2 = cn(len(x)), 10 ** (B.P["cross_db"] / 20)
    s = np.stack([a * 0.9 * (0.94 * both + 0.33 * cn(len(x))), a * x2 * cn(len(x)), a * 1.1 * (0.94 * both + 0.33 * cn(len(x)))], 1)
    add(np.stack([x, y, ground(x, y)], 1), s, "ground")

    # two bounces, ground and an upright thing of metal: HH = r_h x -1, VV = -(r_v x 1), the last sign because the wave comes back the other way round
    rh, rv = fresnel()

    def twice(c, cross):
        k = len(c)
        return np.stack([-rh * c, cross * cn(k) * abs(c), -rv * c + 0.05 * cn(k) * abs(c)], 1)

    # the barn: its iron wall and the yard in front of it make a corner that sends everything back
    (x0, x1), (y0, y1) = BARN["x"], BARN["y"]
    n = int((x1 - x0) / 0.1)
    x = np.linspace(x0, x1, n) + rng.normal(0, 0.02, n)
    c = cn(n) * math.sqrt(0.35)
    add(np.stack([x, np.full(n, y0), np.zeros(n)], 1), twice(c, 0.08), "wall")
    n = 7000                                            # corrugated iron, both slopes, and the ridge and the eave
    x, y = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)
    c = cn(n) * math.sqrt((x1 - x0) * (y1 - y0) / n * 10 ** -1.6)
    add(np.stack([x, y, roof(x, y)], 1), np.stack([c, 0.2 * cn(n) * abs(c), c * 0.9], 1), "roof")
    for yy, zz, q in (((y0 + y1) / 2, BARN["ridge"], 0.05), (y0, BARN["eave"], 0.03)):
        n = int((x1 - x0) / 0.1)
        c = cn(n) * math.sqrt(q)
        add(np.stack([np.linspace(x0, x1, n), np.full(n, yy), np.full(n, zz)], 1), np.stack([c, 0.05 * cn(n) * math.sqrt(q), 0.6 * c], 1), "roof")

    # trees: twigs and leaves are short wires pointing every way; each answers only along itself, so what comes back is partly crossed
    vert = np.array([0.0, math.sin(GRAZE), math.cos(GRAZE)])                       # the V field's direction at the scene
    for tx, ty, top, r in TREES:
        n = 1800
        u = rng.standard_normal((n, 3))
        u *= (rng.uniform(0, 1, n) ** (1 / 2.2) / np.linalg.norm(u, axis=1))[:, None]
        p = np.array([tx, ty, top - 1.25 * r]) + u * np.array([r, r, 1.25 * r])
        w = rng.standard_normal((n, 3))
        w /= np.linalg.norm(w, axis=1)[:, None]
        h, v = w[:, 0], w @ vert
        c = cn(n) * math.sqrt(math.pi * r * r * 10 ** -0.75 / n) * 2.2 * np.exp(0.35 * (-u[:, 1] - 1))      # the near side answers most
        add(p, np.stack([c * h * h, c * h * v, c * v * v], 1), "trees")
        c = cn(6) * math.sqrt(0.05)
        add(np.stack([tx + rng.normal(0, .1, 6), ty + rng.normal(0, .1, 6), np.zeros(6)], 1), twice(c, 0.1), "trees")

    # a fence along the track: wires that lie along H, posts that stand along V
    x = np.arange(-HALF[0], HALF[0], 0.12)
    for z in (0.5, 0.9, 1.3):
        add(np.stack([x + rng.normal(0, .02, len(x)), np.full(len(x), FENCE), np.full(len(x), z)], 1), np.stack([cn(len(x)) * math.sqrt(0.006), 0 * x, 0 * x], 1), "fence")
    x = np.arange(-HALF[0] + 1, HALF[0], 3.0)
    add(np.stack([x, np.full(len(x), FENCE), np.zeros(len(x))], 1), np.stack([-rh * 0.25 + 0 * x, 0 * x, -rv + 0 * x], 1) * math.sqrt(0.12) * np.exp(2j * np.pi * rng.uniform(size=len(x)))[:, None], "fence")

    # a tractor: a side that makes a corner with the lane, and nooks that send back like small corner reflectors
    tx, ty, lx, ly, hz = TRACTOR
    n = 40
    c = cn(n) * math.sqrt(3.0 / n)
    add(np.stack([rng.uniform(tx - lx / 2, tx + lx / 2, n), np.full(n, ty - ly / 2), np.zeros(n)], 1), twice(c, 0.1), "tractor")
    n = 14
    c = cn(n) * math.sqrt(2.0 / n)
    add(np.stack([rng.uniform(tx - lx / 2, tx + lx / 2, n), rng.uniform(ty - ly / 2, ty + ly / 2, n), rng.uniform(0.5, hz, n)], 1), np.stack([c, 0.3 * cn(n) * abs(c), c], 1), "tractor")

    P, S, W = np.concatenate(P), np.concatenate(S), np.concatenate(W)
    a = lit(P[:, 0], P[:, 1], P[:, 2])
    S = S * (a ** 2)[:, None]                           # there and back
    keep = a > 0
    P, S, W = P[keep], S[keep], W[keep]
    q = np.array([(cx, cy, 0.5) for cx, cy in CORNERS])                            # the reflectors stand on short legs
    P = np.concatenate([P, q])
    S = np.concatenate([S, np.tile(np.array([1, 0, 1], complex) * math.sqrt(CORNER), (len(q), 1))])
    W = np.concatenate([W, np.full(len(q), "corner", dtype="U8")])
    for dx, dy, turn in DIHEDRALS:                      # upright HH = -VV and no HV; turned by 45 degrees all of it is HV
        a = math.radians(2 * turn)
        P = np.concatenate([P, [[dx, dy, 0.5]]])
        S = np.concatenate([S, np.array([[math.cos(a), math.sin(a), -math.cos(a)]], complex) * math.sqrt(DIHEDRAL)])
        W = np.concatenate([W, ["dihedral"]])
    return P, S, W


# ---------------------------------------------------------------- the samples
KW, KB = 8, 2.3 * 8                                     # width and shape of the kernel that places a tone between the bins of the fine transform


@nb.njit(fastmath=True, cache=True)
def _i0(x):
    """The modified Bessel function of order 0 (Abramowitz and Stegun 9.8.1, 9.8.2)."""
    if x < 3.75:
        t = (x / 3.75) ** 2
        return 1 + t * (3.5156229 + t * (3.0899424 + t * (1.2067492 + t * (0.2659732 + t * (0.0360768 + t * 0.0045813)))))
    t = 3.75 / x
    return math.exp(x) / math.sqrt(x) * (0.39894228 + t * (0.01328592 + t * (0.00225319 + t * (-0.00157565 + t * (0.00916281 + t * (
        -0.02057706 + t * (0.02635537 + t * (-0.01647633 + t * 0.00392377))))))))


@nb.njit(parallel=True, fastmath=True, cache=True)
def _tones(xs, ys, zs, P, A, M):
    """For every sweep the spectrum of all the echoes' tones, on M fine bins. A: amplitude (channel, scatterer)."""
    out = np.zeros((A.shape[0], len(xs), M), np.complex128)
    kf = 2 * math.pi * 2 / C
    i0 = 1.0 / _i0(KB)
    for s in nb.prange(len(xs)):
        g = np.zeros((A.shape[0], M), np.complex128)
        for i in range(P.shape[0]):
            r = math.sqrt((xs[s] - P[i, 0]) ** 2 + (Y0 + P[i, 1] - ys[s]) ** 2 + (zs[s] - P[i, 2]) ** 2)
            tau = 2 * r / C
            ph = kf * FC * r - math.pi * K * tau * tau
            c = complex(math.cos(ph), math.sin(ph))
            f = BW * tau * M / N                        # turns a sweep, in fine bins
            k0 = int(math.floor(f)) - KW // 2 + 1
            for k in range(k0, k0 + KW):
                u = (k - f) / (KW / 2)
                q = 1 - u * u
                if q <= 0:
                    continue
                w = _i0(KB * math.sqrt(q)) * i0
                for a in range(A.shape[0]):
                    g[a, k % M] += A[a, i] * c * w
        out[:, s] = g
    return out


def samples(P, S, xs, h=H, gain=1.0, rng=None, ys=None, zs=None):
    """I/Q samples (channel, sweep, N) in square roots of a watt at the antenna jack: what the converters see, less the receiver's gain.
    The tone's time is counted from the middle of the sweep. ys, zs: where the drone was across the track and in height, for a flight that is not the straight line y = 0, z = h."""
    M = 2 * N
    ys, zs = (np.zeros(len(xs)) if ys is None else np.asarray(ys, float)), (np.full(len(xs), float(h)) if zs is None else np.asarray(zs, float))
    r = np.sqrt((Y0 + P[:, 1]) ** 2 + (h - P[:, 2]) ** 2)
    a = math.sqrt(PT * LAM ** 2 / (4 * math.pi) ** 3) / r ** 2 * gain
    spec = _tones(np.asarray(xs, float), ys, zs, P, (S.T * a).astype(np.complex128).copy(), M)
    n = np.arange(N) - N // 2
    z = np.sqrt(KB ** 2 - (math.pi * KW * n / M) ** 2 + 0j)
    window = (KW * np.sinh(z) / z / np.i0(KB)).real     # what the kernel does to the samples, taken off again
    t = np.fft.ifft(spec, axis=2) * M
    out = np.concatenate([t[:, :, M - N // 2:], t[:, :, :N // 2]], 2) / window
    if rng is not None:
        out += math.sqrt(NOISE / 2) * (rng.standard_normal(out.shape) + 1j * rng.standard_normal(out.shape))
    return out


# ---------------------------------------------------------------- range, then the image
PAD = 8


def profiles(data, pad=PAD):
    """Every sweep's Fourier transform: bin k is the distance k c / (2 B pad). The time is counted from the middle, so a target's phase is its distance's."""
    w = np.hanning(N + 1)[:N]
    z = np.zeros(data.shape[:-1] + (N * pad,), complex)
    d = data * w / w.sum()
    z[..., :N // 2], z[..., -(N // 2):] = d[..., N // 2:], d[..., :N // 2]
    return np.fft.fft(z, axis=-1)


def distance(pad=PAD):
    return np.arange(N * pad) * C / (2 * BW * pad)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _focus(prof, xs, ys, zs, w, Q, pad, phase):
    out = np.zeros((prof.shape[0], Q.shape[0]), np.complex128)
    scale = 2 * BW * pad / C
    k = 4 * math.pi / LAM
    for q in nb.prange(Q.shape[0]):
        acc = np.zeros(prof.shape[0], np.complex128)
        for s in range(len(xs)):
            if w[s] == 0:
                continue
            r = math.sqrt((Q[q, 0] - xs[s]) ** 2 + (Y0 + Q[q, 1] - ys[s]) ** 2 + (Q[q, 2] - zs[s]) ** 2)
            f = r * scale
            i = int(f)
            u = f - i
            tau = 2 * r / C
            ph = -k * r + math.pi * K * tau * tau
            c = complex(math.cos(ph), math.sin(ph)) * w[s] if phase else complex(w[s], 0)
            for a in range(prof.shape[0]):
                v = (1 - u) * prof[a, s, i] + u * prof[a, s, i + 1]
                acc[a] += v * c if phase else complex(abs(v) * w[s], 0)
        out[:, q] = acc
    return out


def focus(prof, xs, Q, h=H, ys=None, zs=None, window=True, pad=PAD, phase=True):
    """The image at the points Q (n, 3) from the profiles (channel, sweep, bin): for each point, each sweep's answer at that distance, its phase turned back by the
    distance's own, added up. phase=False adds sizes only."""
    n = len(xs)
    w = np.hanning(n + 2)[1:-1] if window else np.ones(n)
    ys = np.zeros(n) if ys is None else ys
    zs = np.full(n, float(h)) if zs is None else zs
    return _focus(prof, np.asarray(xs, float), np.asarray(ys, float), np.asarray(zs, float), w / w.sum(), np.asarray(Q, float), pad, phase)


def grid(dx=0.25, dy=0.25, z=0.0, half=(45.0, 35.0)):
    x, y = np.arange(-half[0], half[0] + 1e-9, dx), np.arange(-half[1], half[1] + 1e-9, dy)
    X, Y = np.meshgrid(x, y)
    return x, y, np.stack([X.ravel(), Y.ravel(), np.full(X.size, z)], 1)


def track(length=AP, first=0):
    """Where the drone is at each sweep of one polarization; the other's fall half way between (first=1)."""
    n = int(round(length / STEP))
    return (np.arange(n) - (n - 1) / 2) * STEP + first * STEP / 2


def record(P, S, length=AP, h=H, seed=1):
    """One pass: H sweeps heard as HH and VH (first who listens, then who sends), V sweeps heard as VV (and HV, which is the same as VH, not kept). -> profiles by channel and the places."""
    rng = np.random.default_rng(seed)
    xh, xv = track(length), track(length, 1)
    a = samples(P, S[:, :2] * np.array([GH, math.sqrt(GH * GV)]), xh, h, rng=rng)
    b = samples(P, S[:, 2:] * GV, xv, h, rng=rng)
    return a, b, xh, xv


def image(a, b, xh, xv, Q, **kw):
    """(HH, HV, VV) at the points, the antennas' gains taken off."""
    o = np.concatenate([focus(profiles(a), xh, Q, **kw), focus(profiles(b), xv, Q, **kw)])
    return o / np.array([GH, math.sqrt(GH * GV), GV])[:, None]


# ---------------------------------------------------------------- checks
def test():
    ok = True
    rng = np.random.default_rng(3)
    P = np.stack([rng.uniform(-40, 40, 30), rng.uniform(-30, 30, 30), rng.uniform(0, 9, 30)], 1)
    S = np.ones((30, 1), complex)
    xs = np.array([-20.0, 0.3, 17.0])
    fast = samples(P, S, xs)[0]
    t = (np.arange(N) - N // 2) * T / N
    r = np.sqrt((xs[:, None] - P[:, 0]) ** 2 + (Y0 + P[:, 1]) ** 2 + (H - P[:, 2]) ** 2)
    a = math.sqrt(PT * LAM ** 2 / (4 * math.pi) ** 3) / ((Y0 + P[:, 1]) ** 2 + (H - P[:, 2]) ** 2)
    tau = 2 * r / C
    slow = np.einsum("i,sit->st", a, np.exp(2j * np.pi * (FC * tau[..., None] + K * tau[..., None] * t - K * tau[..., None] ** 2 / 2)))
    e = abs(fast - slow).max() / abs(slow).max()
    print("samples against a direct sum over 30 targets: worst difference %.1e" % e)
    ok &= e < 1e-5
    # one corner reflector: place, width, level over noise
    P, S = np.array([[3.0, 5.0, 0.0]]), np.array([[1, 0, 1]], complex) * math.sqrt(CORNER)
    a, b, xh, xv = record(P, S, 16.0)
    fine = np.arange(-1.5, 1.5, 0.02)
    cut = image(a, b, xh, xv, np.stack([3 + fine, 5 + 0 * fine, 0 * fine], 1))
    down = image(a, b, xh, xv, np.stack([3 + 0 * fine, 5 + fine, 0 * fine], 1))
    from image import width
    r = math.sqrt((Y0 + 5) ** 2 + H ** 2)
    wx, wy = width(cut[0], 0.02), width(down[0], 0.02)
    tx, ty = 1.44 * LAM * r / (2 * 16.0), 1.44 * C / (2 * BW) * r / (Y0 + 5)
    print("a corner reflector, 16 m of track: %.2f m along (theory %.2f), %.2f m across on the ground (theory %.2f), peak %.2f m from its place" % (
        wx, tx, wy, ty, math.hypot(fine[np.argmax(abs(cut[0]))], fine[np.argmax(abs(down[0]))])))
    ok &= abs(wx / tx - 1) < 0.05 and abs(wy / ty - 1) < 0.05
    want = math.sqrt(PT * LAM ** 2 * CORNER / (4 * math.pi) ** 3) / r ** 2
    got = np.abs(cut).max(1)
    print("its amplitude over the radar equation's: HH %.3f, VV %.3f; HH against VV in phase: %.1f degrees; HV %.0f dB down" % (
        got[0] / want, got[2] / want, np.degrees(np.angle(cut[0, 75] / cut[2, 75])), 20 * math.log10(got[0] / got[1])))
    ok &= abs(got[0] / want - 1) < 0.02 and abs(got[2] / want - 1) < 0.02
    quiet = image(*record(P, S * 0, 16.0), grid(0.7, 0.7)[2])
    snr = 10 * np.log10(got[0] ** 2 / np.mean(abs(quiet[0]) ** 2))
    n = len(xh)
    th = 10 * np.log10((want * GH) ** 2 * T * n / (B.K * B.T0 * NF) / 1.5 ** 2)
    print("over the noise: %.1f dB; radar equation %.1f dB" % (snr, th))
    ok &= abs(snr - th) < 1.0
    print("ok" if ok else "WRONG")
    return 0 if ok else 1


HEIGHTS = H + (np.arange(16) - 7.5) * 0.60              # m, the sixteen passes for the picture in three dimensions


def main():
    import time
    t0 = time.time()
    P, S, W = farm()
    print("%d scatterers: %s" % (len(P), {k: int((W == k).sum()) for k in np.unique(W)}))
    a, b, xh, xv = record(P, S)
    np.savez(os.path.join(BUILD, "samples.npz"), a=a.astype(np.complex64), b=b.astype(np.complex64), xh=xh, xv=xv)
    print("%d sweeps of each polarization, %.0f s; %.0f s of work" % (len(xh), len(xh) * 2 * PRI, time.time() - t0))
    x, y, Q = grid()
    img = image(a, b, xh, xv, Q).reshape(3, len(y), len(x))
    np.savez(os.path.join(BUILD, "image.npz"), img=img, x=x, y=y)
    print("one image %.0f s" % (time.time() - t0))
    return 0


def passes():
    """The farm from sixteen heights, H sent and H heard, each focused on the plane z = 0: a straight track cannot tell points of one circle round itself apart, so
    (x, distance) is all that one pass has to say."""
    import time
    t0 = time.time()
    P, S, W = farm()
    yy, xx = np.arange(-48.0, 38.01, 0.25), np.arange(-45.0, 45.01, 0.30)
    X, Y = np.meshgrid(xx, yy)
    Q = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1)
    stack, xh = [], track()
    for i, h in enumerate(HEIGHTS):
        o = focus(profiles(samples(P, S[:, :1] * GH, xh, h, rng=np.random.default_rng(100 + i))), xh, Q, h=h)[0] / GH
        stack.append(o.reshape(len(yy), len(xx)).astype(np.complex64))
        print("pass %2d at %.1f m, %.0f s" % (i, h, time.time() - t0), flush=True)
    np.savez(os.path.join(BUILD, "passes.npz"), stack=np.array(stack), x=xx, y=yy, h=HEIGHTS)
    return 0


if __name__ == "__main__":
    sys.exit(test() if "test" in sys.argv else passes() if "passes" in sys.argv else main())
