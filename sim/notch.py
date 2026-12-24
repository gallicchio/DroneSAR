#!/usr/bin/env python3
"""A 50 ohm line that passes under a shield's wall: what does the metal 0.5 mm above it do, and what gets through the notch?

    ~/.local/micromamba/envs/em/bin/python sim/notch.py        a few seconds

1. The line's cross-section solved with and without a grounded roof at the notch's height: Laplace's equation on squares of 0.01 mm, copper 0.035 mm thick,
   the pour 0.25 mm away on both sides, In1 under it, no solder mask. The wall is 0.2 mm thick, so the line has that impedance for 0.2 mm only.
2. The notch as an opening: a rectangle 3 mm wide in a metal wall carries nothing below c / 2 / 3 mm = 50 GHz. A wave that has to pass it dies away by
   27.3 dB for each width of depth, but the wall is thin, so what counts is the usual rule for a slot, 20 log10(wavelength / twice its length).
COMPUTED, NOT MEASURED."""
import math
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import stack                                                            # noqa: E402

D = 0.01                                                # mm
H, ER, T = 0.21, 4.4, 0.04                              # prepreg 7628, 0.2104 mm; copper 0.035
WIDE = 2.4                                              # mm to each side
NOTCH, WALL, F = 0.5, 0.2, 5.8e9                        # Laird's drawing: notches 0.5 high, 3.0 wide; steel 0.2


def cap(roof, er):
    """F/m of the line with a grounded roof `roof` mm over the laminate."""
    nx, nz = int(round(2 * WIDE / D)) + 1, int(round((H + roof) / D)) + 1
    x = np.arange(nx) * D - WIDE
    z = np.arange(nz) * D
    X, Z = np.meshgrid(x, z, indexing="ij")
    inside = (Z > H - 1e-6) & (Z < H + T + 1e-6)
    w = stack.LINE_W / 2
    line = inside & (np.abs(X) < w + 1e-6)
    gnd = (inside & (np.abs(X) > w + stack.LINE_GAP - 1e-6)) | (Z < 1e-6) | (Z > H + roof - 1e-6)
    v = np.where(line, 1.0, 0.0)
    fixed = line | gnd
    idx = np.arange(nx * nz).reshape(nx, nz)
    eps = lambda zm: np.where(zm < H, er, 1.0)
    # links between neighbours: along z the material between them, along x the mean of the squares above and below
    a = [(idx[:, :-1], idx[:, 1:], eps(z[:-1] + D / 2)[None, :] * np.ones((nx, 1)))]
    a += [(idx[:-1, :], idx[1:, :], ((eps(z - D / 2) + eps(z + D / 2)) / 2)[None, :] * np.ones((nx - 1, 1)))]
    i, j, g = (np.concatenate([q[k].ravel() for q in a]) for k in range(3))
    K = sp.coo_matrix((np.concatenate([g, g, -g, -g]), (np.concatenate([i, j, i, j]), np.concatenate([i, j, j, i]))), shape=(nx * nz,) * 2).tocsr()
    f = fixed.ravel()
    u = v.ravel().copy()
    free = np.nonzero(~f)[0]
    u[free] = spl.spsolve(K[free][:, free].tocsc(), -(K[free][:, np.nonzero(f)[0]] @ u[f]))
    return 8.8541878e-12 * float(u @ (K @ u))


def line(roof):
    c, c0 = cap(roof, ER), cap(roof, 1.0)
    return 1 / (299792458.0 * math.sqrt(c * c0)), c


def main():
    z0, c0 = line(3.0)
    z1, c1 = line(NOTCH)
    print("The line: %.1f ohm in the open, %.1f ohm under the wall, %.0f fF/mm more." % (z0, z1, (c1 - c0) * 1e12))
    k = 2 * math.pi * F * math.sqrt(stack.LINE_EEFF) / 299792458.0
    rl = -20 * math.log10(abs((z1 / z0 - z0 / z1) / 2 * math.sin(k * WALL * 1e-3)))
    print("0.2 mm of that at 5.8 GHz: return loss %.0f dB." % rl)
    print("The notch as a slot 3 mm long: %.0f dB." % (20 * math.log10(299792458.0 / F / 2 / 3e-3)))
    if rl < 35:
        print("the notch is no longer negligible")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
