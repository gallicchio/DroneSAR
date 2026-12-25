#!/usr/bin/env python3
"""How a radar wave comes back from the ground, solved: Maxwell's equations on a grid (FDTD) in a vertical slice 3 m wide, at the radar's own wavelength of 5.2 cm.
SIMULATED. In a slice everything is the same along the track, so a corner here is a wall that meets the ground.

    python3 tutorial/bounce.py [smooth_H rough_H wall_H wall_V ...]     -> tutorial/build/bounce_*.npz, and how much goes where (10 s each)

The wave comes in from the upper left, 21.5 degrees above the horizon, as from a drone 110 m up and 300 m away. It is a packet of five waves; the radar's own, once
its sweep is compressed, is 22 waves long (0.57 m there and back): the short one is easier to follow. It is put into the air as it is at one moment, E and H of every
plane wave in it, and Maxwell's equations do the rest. Ground: damp soil (radar.SOIL). The wall: metal.
"H" is the field across the slice (along the track), "V" the field in the slice. The flat ground is the check: Fresnel's equations say what it reflects.
"""
import math
import os
import sys

for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
import numba as nb                                      # noqa: E402
import numpy as np                                      # noqa: E402

import radar as R                                       # noqa: E402

D = R.LAM / 20                                          # cell
W, HT, SOIL = 3.0, 1.42, 0.24                           # m: width, height, and how much of it is ground
NX, NZ = int(W / D), int(HT / D)
CT = 0.70                                               # Courant number (0.707 is the limit)
DT = CT * D / R.C
PML = 20
E0 = 8.8541878128e-12
EPS, SIG = R.SOIL.real, -R.SOIL.imag * 2 * math.pi * R.FC * E0
HIT, WALL = 1.72, 1.98                                  # m, where the packet's middle meets the ground; where the wall stands
START = 1.30                                            # m along the ray before that


def scene(kind, rng):
    x, z = (np.arange(NX) + 0.5) * D, (np.arange(NZ) + 0.5) * D
    top = np.full(NX, SOIL)
    if kind == "rough":                                 # 9 mm rms, ripples down to 2 cm: what answers is the part of it with a period of half a wave along the ground, 2.8 cm
        k = np.fft.rfftfreq(NX, D) * 2 * math.pi
        s = np.fft.irfft(np.fft.rfft(rng.standard_normal(NX)) * np.exp(-(k * 0.02) ** 2 / 8), NX)
        top = SOIL + 0.009 * s / s.std()
    soil = z[None, :] < top[:, None]
    metal = np.zeros((NX, NZ), bool)
    if kind == "wall":
        metal = ((x > WALL) & (x < WALL + 0.05))[:, None] & ((z > SOIL - 0.08) & (z < SOIL + 0.85))[None, :]
    return np.where(soil, EPS, 1.0), np.where(soil, SIG, 0.0), metal, top


@nb.njit(parallel=True, fastmath=True, cache=True)
def _psi(psi, u, v, a, b, px, pz, bx, cx, bz, cz):
    """The field across the slice from the two in it; the edges swallow what reaches them (convolutional PML)."""
    nx, nz = psi.shape
    for i in nb.prange(1, nx - 1):
        for k in range(1, nz - 1):
            dx, dz = v[i, k] - v[i - 1, k], u[i, k] - u[i, k - 1]
            px[i, k] = bx[i] * px[i, k] + cx[i] * dx
            pz[i, k] = bz[k] * pz[i, k] + cz[k] * dz
            psi[i, k] = a[i, k] * psi[i, k] + b[i, k] * (dx + px[i, k] + dz + pz[i, k])


@nb.njit(parallel=True, fastmath=True, cache=True)
def _uv(psi, u, v, au, bu, av, bv, qx, qz, bx, cx, bz, cz):
    nx, nz = psi.shape
    for i in nb.prange(nx - 1):
        for k in range(nz - 1):
            dz, dx = psi[i, k + 1] - psi[i, k], psi[i + 1, k] - psi[i, k]
            qz[i, k] = bz[k] * qz[i, k] + cz[k] * dz
            qx[i, k] = bx[i] * qx[i, k] + cx[i] * dx
            u[i, k] = au[i, k] * u[i, k] + bu[i, k] * (dz + qz[i, k])
            v[i, k] = av[i, k] * v[i, k] + bv[i, k] * (dx + qx[i, k])


def edges(n):
    d = np.zeros(n)
    q = (np.arange(PML, 0, -1) - 0.5) / PML
    d[:PML], d[-PML:] = q, q[::-1]
    s = d ** 3 * 0.8 * 4 / (376.73 * D)
    al = 0.02 * 2 * math.pi * R.FC * E0
    b = np.exp(-(s + al) / E0 * DT)
    return b, np.where(s > 0, s / (s + al) * (b - 1), 0.0)


def packet():
    """psi at time 0 and u, v half a step earlier, for a packet that goes down to the right in empty air.
    The equations: d psi = v,x + u,z; d u = psi,z; d v = psi,x (times c). So a plane wave exp(i(k r - w t)) has u = -kz/|k| psi, v = -kx/|k| psi."""
    x, z = np.meshgrid((np.arange(NX) + 0.5) * D, (np.arange(NZ) + 0.5) * D, indexing="ij")
    g = R.GRAZE
    dx, dz = math.cos(g), -math.sin(g)
    x0, z0 = HIT - START * dx, SOIL - START * dz
    s, c = (x - x0) * dx + (z - z0) * dz, -(x - x0) * dz + (z - z0) * dx
    env = np.exp(-s ** 2 / (2 * (5 * R.LAM / 2.355) ** 2)) * np.exp(-(c / 0.27) ** 4)
    f = np.fft.fft2(env * np.exp(2j * math.pi / R.LAM * s))
    kx, kz = np.meshgrid(2 * np.pi * np.fft.fftfreq(NX, D), 2 * np.pi * np.fft.fftfreq(NZ, D), indexing="ij")
    k = np.hypot(kx, kz) + 1e-9
    back = np.exp(1j * k * R.C * DT / 2)
    u = np.fft.ifft2(-kz / k * f * back * np.exp(0.5j * kz * D)).real
    v = np.fft.ifft2(-kx / k * f * back * np.exp(0.5j * kx * D)).real
    return np.fft.ifft2(f).real, u, v


def run(kind, pol, seed=11, frames=60):
    eps, sig, metal, top = scene(kind, np.random.default_rng(seed))
    psi, u, v = packet()
    mem = [np.zeros((NX, NZ)) for _ in range(4)]
    (bx, cx), (bz, cz) = edges(NX), edges(NZ)
    one = np.ones((NX, NZ))

    def slow(e, s):                                     # what matter does to E: slower, and lossy
        q = s * DT / (2 * e * E0)
        return (1 - q) / (1 + q), CT / e / (1 + q)
    if pol == "H":                                      # psi is E, across the slice; u and v are H in it
        a, b = slow(eps, sig)
        a, b = np.where(metal, 0, a), np.where(metal, 0, b)
        au = av = one
        bu = bv = one * CT
    else:                                               # psi is H, across the slice; u and v are E in it, on the cells' sides
        a, b = one, one * CT
        ez, sz = eps.copy(), sig.copy()
        ez[:, :-1], sz[:, :-1] = (eps[:, 1:] + eps[:, :-1]) / 2, (sig[:, 1:] + sig[:, :-1]) / 2
        ex, sx = eps.copy(), sig.copy()
        ex[:-1], sx[:-1] = (eps[1:] + eps[:-1]) / 2, (sig[1:] + sig[:-1]) / 2
        (au, bu), (av, bv) = slow(ez, sz), slow(ex, sx)
        mu, mv = metal.copy(), metal.copy()
        mu[:, :-1] |= metal[:, 1:]
        mv[:-1] |= metal[1:]
        au, bu, av, bv = np.where(mu, 0, au), np.where(mu, 0, bu), np.where(mv, 0, av), np.where(mv, 0, bv)
    steps = int(2.72 / R.C / DT)
    keep = set(np.linspace(0, steps - 1, frames).astype(int))
    out, t = [], []
    look = steps - 1 if kind == "wall" else int((START + 0.72) / R.C / DT)      # when all of the packet has met the ground and none has left the picture
    for n in range(steps):
        if n in keep:
            out.append(psi[::2, ::2].astype(np.float32)), t.append(n * DT)
        _uv(psi, u, v, au, bu, av, bv, mem[0], mem[1], bx, cx, bz, cz)
        _psi(psi, u, v, a, b, mem[2], mem[3], bx, cx, bz, cz)
        if n == look:
            seen = ways(psi, u, v)
    return np.array(out), np.array(t), top, metal, seen


def ways(psi, u, v):
    """The energy of a field in the air by the way it runs, 0 degrees to the right, 90 up, 180 back to the left. psi alone cannot tell a wave from the one running
    against it; psi with u and v can."""
    air = np.arange(NZ)[None, :] * D > SOIL + 0.03
    n = (2048, 1024)
    p, a, b = (np.fft.fft2(q * air, n) for q in (psi, u, v))
    kx, kz = np.meshgrid(2 * np.pi * np.fft.fftfreq(n[0], D), 2 * np.pi * np.fft.fftfreq(n[1], D), indexing="ij")
    k = np.hypot(kx, kz) + 1e-9
    a, b = a * np.exp(-0.5j * kz * D), b * np.exp(-0.5j * kx * D)
    e = np.abs(p - (kz * a + kx * b) / k) ** 2 / 4      # the part that runs along +k
    band = (k * R.LAM / 2 / np.pi > 0.6) & (k * R.LAM / 2 / np.pi < 1.4)
    return np.degrees(np.arctan2(kz, kx))[band], e[band]


def main(which):
    rh, rv = R.fresnel()
    g = math.degrees(R.GRAZE)
    print("Fresnel at %.1f degrees: H %.3f, V %.3f in amplitude; %.1f %% and %.1f %% of the energy" % (g, abs(rh), abs(rv), 100 * abs(rh) ** 2, 100 * abs(rv) ** 2))
    a, e = ways(*packet())
    e0 = e.sum()
    want = {p: 100 * sum(w * abs(R.fresnel(math.radians(-q))[i]) ** 2 for q, w in zip(a[::3], e[::3]) if -60 < q < -1) / e[::3].sum() for i, p in enumerate("HV")}
    print("over the packet's own spread of angles: H %.1f %%, V %.1f %%; the packet runs the right way: %.1f %%" % (want["H"], want["V"], 100 * e[abs(a + g) < 15].sum() / e0))
    for w in which:
        kind, pol = w.split("_")
        f, t, top, metal, (a, e) = run(kind, pol)
        print("%-9s on to the right: %5.1f %%; back towards the drone within 6 degrees: %6.2f %%; everywhere above ground: %5.1f %%" % (
            w, 100 * e[(a > 0) & (a < 90)].sum() / e0, 100 * e[abs(a - 180 + g) < 6].sum() / e0, 100 * e.sum() / e0), flush=True)
        np.savez(os.path.join(R.BUILD, "bounce_%s.npz" % w), f=f, t=t, top=top[::2], metal=metal[::2, ::2], d=2 * D)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["smooth_H", "smooth_V", "rough_H", "rough_V", "wall_H", "wall_V"]))
