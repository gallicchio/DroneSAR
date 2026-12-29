#!/usr/bin/env python3
"""Where a line's current comes back in the ground plane under it, by frequency: a small solve for the third tutorial's film (anim_board.py back).

    python3 tutorial/return_current.py          solve (2 min on four threads), keep in tutorial/build/return_current.npz, and print the checks
    python3 tutorial/return_current.py test     the checks alone, from what is kept (1 s)
The numbers the README gives are kept in tutorial/return_current.json too, which is in the repository, so that tutorial/check_numbers.py needs no solve.

A piece of this board's first ground plane (In1: 15 um of copper, 0.21 mm under the top) with a line of the board's width over it that goes east and then north.
The line's current goes down into the plane at the far end and must come back to the near end. The plane is cut into squares; between neighbouring squares a
branch with the copper's resistance and its partial inductance, coupled to every parallel branch and to the line (thin-wire formulas, Grover). Solved at each
frequency for the currents in the plane. Quasi-static: good while the piece is small against the wave, here to tens of MHz; above that the pattern stays as it is.

Checks: far up in frequency the current across the line must be the textbook's 1/(1+(y/h)^2) (half of it within the line's height to either side), and the
loop's inductance for a millimetre of line must be near the 50 ohm line's own (Z0 / speed, from head/gen/stack.py).  COMPUTED, NOT MEASURED."""
import json
import math
import os
import sys

import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "head", "gen")]
import stack                                               # noqa: E402

MU0 = 4e-7 * math.pi
D = 0.14e-3                                                # m: one square of the plane
NX, NY = 60, 40                                            # squares: 8.4 by 5.6 mm
H = next(t for n, k, t in stack.STACKUP if k == "prepreg") * 1e-3   # m from the line down to In1
T_CU = next(t for n, k, t in stack.STACKUP if n == "In1.Cu") * 1e-3
RS = 1.72e-8 / T_CU                                        # ohm a square
W = 0.32e-3                                                # m: the 50 ohm line's width (head/gen/rfplan.py)
SRC, BEND, LOAD = (6, 12), (53, 12), (53, 33)              # squares: where the line begins, turns and ends
COL = 30                                                   # the second act's slots cut across the line at this column, one square wide
SLOTS = [(12 - k, 12 + k) for k in (2, 4, 6, 8, 10)] + [(0, 22), (0, 26), (0, 30), (0, 34)]    # from row to row: five across the line's middle, then four open to the edge
SLOT = SLOTS[4]                                            # the one whose numbers the page gives: 2.8 mm, the line over its middle
FREQS = np.logspace(2, 7, 31)
KEEP = os.path.join(HERE, "build", "return_current.npz")
SAID = os.path.join(HERE, "return_current.json")


def mutual(dz, rho, length=D):
    """H between two parallel thin wires of one length, `dz` apart along themselves and `rho` apart across."""
    def F(z):
        return z * np.arcsinh(z / rho) - np.sqrt(z * z + rho * rho)
    return MU0 / (4 * math.pi) * (F(dz + length) + F(dz - length) - 2 * F(dz))


def grid():
    """The branches: (i, j, direction) with direction 0 east and 1 north, each from square (i, j) to its neighbour; and the squares-by-branches matrix of what leaves."""
    bx = [(i, j) for j in range(NY) for i in range(NX - 1)]
    by = [(i, j) for j in range(NY - 1) for i in range(NX)]
    node = lambda i, j: j * NX + i                       # noqa: E731
    rows, cols, vals = [], [], []
    for k, (i, j) in enumerate(bx):
        rows += [node(i, j), node(i + 1, j)]
        cols += [k, k]
        vals += [1, -1]
    for k, (i, j) in enumerate(by):
        rows += [node(i, j), node(i, j + 1)]
        cols += [len(bx) + k] * 2
        vals += [1, -1]
    return np.array(bx), np.array(by), sp.csr_matrix((vals, (rows, cols)), shape=(NX * NY, len(bx) + len(by)))


def line():
    """The line as three wires side by side: [(direction, i, j, offset across in m)] for each piece one square long, in the order the current runs."""
    out = []
    for off in (-W / 3, 0.0, W / 3):
        out += [(0, i, SRC[1], off) for i in range(SRC[0], BEND[0])]
        out += [(1, BEND[0], j, off) for j in range(BEND[1], LOAD[1])]
    return out


def matrices():
    bx, by, A = grid()
    gmd = 0.2235 * (D + T_CU)                              # a flat strip as a wire: its own geometric mean distance

    def block(b, along, across):
        da = np.abs(b[:, along][:, None] - b[:, along][None, :]) * D
        dc = np.abs(b[:, across][:, None] - b[:, across][None, :]) * D
        return mutual(da, np.maximum(dc, gmd))
    Lxx, Lyy = block(bx, 0, 1), block(by, 1, 0)
    mx, my = np.zeros(len(bx)), np.zeros(len(by))
    ln = line()
    for d, i, j, off in ln:                                # each piece of the line carries a third of the current
        if d == 0:
            mx += mutual((bx[:, 0] - i) * D, np.hypot((bx[:, 1] - j) * D - off, H)) / 3
        else:
            my += mutual((by[:, 1] - j) * D, np.hypot((by[:, 0] - i) * D - off, H)) / 3
    # the line's own inductance: every pair of its pieces that run the same way
    arr = np.array(ln)
    ltt = 0.0
    for d in (0, 1):
        p = arr[arr[:, 0] == d]
        al, ac = (p[:, 1], p[:, 2] * D + p[:, 3]) if d == 0 else (p[:, 2], p[:, 1] * D + p[:, 3])
        rho = np.maximum(np.abs(ac[:, None] - ac[None, :]), 0.2235 * (W / 3 + 0.035e-3))
        ltt += mutual((al[:, None] - al[None, :]) * D, rho).sum() / 9
    return bx, by, A, Lxx, Lyy, mx, my, ltt


def solve(f, M, slot=None):
    """Currents in the plane's branches for 1 A in the line, and the loop's impedance as the source sees it."""
    bx, by, A, Lxx, Lyy, mx, my, ltt = M
    w = 2 * math.pi * f
    rx = np.full(len(bx), RS)
    if slot:
        rx[(bx[:, 0] == COL) & (bx[:, 1] >= slot[0]) & (bx[:, 1] <= slot[1])] = 1e9
    Yx = np.linalg.inv(np.diag(rx) + 1j * w * Lxx)
    Yy = np.linalg.inv(RS * np.eye(len(by)) + 1j * w * Lyy)
    nxb = len(bx)
    Ax, Ay = A[:, :nxb], A[:, nxb:]
    G = Ax @ (Ax @ Yx.T).T + Ay @ (Ay @ Yy.T).T              # A Y A^T, the squares' matrix
    emf = np.concatenate([Yx @ (1j * w * mx), Yy @ (1j * w * my)])
    inj = np.zeros(NX * NY, complex)
    node = lambda p: p[1] * NX + p[0]                      # noqa: E731
    inj[node(LOAD)], inj[node(SRC)] = 1.0, -1.0
    rhs = inj + A @ emf
    keep = np.arange(NX * NY) != node(SRC)                 # that square is the zero of the potential
    phi = np.zeros(NX * NY, complex)
    phi[keep] = np.linalg.solve(G[np.ix_(keep, keep)], rhs[keep])
    drop = A.T @ phi
    ib = np.concatenate([Yx @ drop[:nxb], Yy @ drop[nxb:]]) - emf
    z = 1j * w * (ltt + mx @ ib[:nxb] + my @ ib[nxb:]) + phi[node(LOAD)]
    return ib, z


def density(ib):
    """(jx, jy) on the squares, A/m, from the branches' currents."""
    bx, by, _ = grid()
    jx, jy = np.zeros((NY, NX), complex), np.zeros((NY, NX), complex)
    cx, cy = np.zeros((NY, NX)), np.zeros((NY, NX))
    for (i, j), v in zip(bx, ib[:len(bx)]):
        for ii in (i, i + 1):
            jx[j, ii] += v
            cx[j, ii] += 1
    for (i, j), v in zip(by, ib[len(bx):]):
        for jj in (j, j + 1):
            jy[jj, i] += v
            cy[jj, i] += 1
    return jx / cx / D, jy / cy / D


def run():
    M = matrices()
    jx, jy, z = [], [], []
    for f in FREQS:
        ib, zz = solve(f, M)
        a, b = density(ib)
        jx.append(a), jy.append(b), z.append(zz)
        print("%9.0f Hz  %.2f mohm  %.2f nH" % (f, zz.real * 1e3, zz.imag / (2 * math.pi * f) * 1e9), flush=True)
    sx, sy, zs = [], [], []
    for s in SLOTS:
        ib, zz = solve(FREQS[-1], M, slot=s)
        a, b = density(ib)
        sx.append(a), sy.append(b), zs.append(zz)
        print("slot rows %d to %d: %.2f nH" % (s[0], s[1], zz.imag / (2 * math.pi * FREQS[-1]) * 1e9), flush=True)
    os.makedirs(os.path.dirname(KEEP), exist_ok=True)
    np.savez_compressed(KEEP, f=FREQS, jx=np.array(jx), jy=np.array(jy), z=np.array(z), sx=np.array(sx), sy=np.array(sy), zs=np.array(zs))
    with open(SAID, "w") as fh:
        json.dump({k: (v.tolist() if isinstance(v, np.ndarray) else float(v)) for k, v in numbers().items()}, fh, indent=1)
        fh.write("\n")


def said():
    """The numbers as the last solve left them, for the README's check."""
    with open(SAID) as fh:
        return json.load(fh)


def load():
    return np.load(KEEP)


def numbers():
    """What the film and the page say, from what is kept."""
    k = load()
    f, z = k["f"], k["z"]
    ind = z.imag / (2 * math.pi * f) * 1e9                 # nH
    row = SRC[1]
    col = (SRC[0] + COL) // 2                              # a cut across the first leg, between its beginning and the slots' place
    y = (np.arange(NY) - row) * D

    def within(j, reach):
        """Share of the current that crosses the cut within `reach` of the line (the current that goes west, against the line's)."""
        a = -j[:, col].real
        return a[np.abs(y) <= reach + 1e-9].sum() / a.sum()
    v = 299792458.0 / math.sqrt(stack.LINE_EEFF_AT[6e9])
    length = ((BEND[0] - SRC[0]) + (LOAD[1] - BEND[1])) * D
    at = lambda hz: int(np.argmin(np.abs(f - hz)))        # noqa: E731
    more = (k["zs"].imag - z[-1].imag) / (2 * math.pi * f[-1]) * 1e9        # nH that each slot adds
    ohm = 2 * math.pi * 5.8e9 * more * 1e-9
    back = 100 * ohm ** 2 / (ohm ** 2 + (2 * stack.LINE_Z0) ** 2)             # % of the power that a reactance in series with a matched line turns back
    past = np.array([(b - SRC[1]) * D * 1e3 for a, b in SLOTS])               # mm that each slot reaches past the line, to the north
    dl, x58 = more[SLOTS.index(SLOT)], ohm[SLOTS.index(SLOT)]
    return dict(f=f, ind=ind, res=z.real * 1e3, y=y, col=col, per_mm=ind[-1] / (length * 1e3), line_per_mm=stack.LINE_Z0 / v * 1e6, length=length * 1e3,
                half=within(k["jx"][-1], H), wide=within(k["jx"][-1], 3 * H), wide_1mhz=within(k["jx"][at(1e6)], 3 * H), wide_low=within(k["jx"][0], 3 * H),
                slot_nh=dl, slot_mm=(SLOT[1] - SLOT[0]) * D * 1e3, slot_ohm=x58, slot_back=back[SLOTS.index(SLOT)], slot_rl=-10 * math.log10(back[SLOTS.index(SLOT)] / 100),
                more=more, ohm=ohm, back=back, past=past, notch_nh=more[-1], notch_ohm=ohm[-1], notch_back=back[-1], notch_past=past[-1],
                cross=next(float(fa + (fb - fa) * (0.5 * (ind[0] + ind[-1]) - ia) / (ib - ia)) for fa, fb, ia, ib in zip(f, f[1:], ind, ind[1:])
                           if (ia - 0.5 * (ind[0] + ind[-1])) * (ib - 0.5 * (ind[0] + ind[-1])) <= 0), h=H * 1e3, d=D * 1e3)


def test():
    n = numbers()
    bad = []
    print("loop at %.0f Hz: %.2f mohm, %.2f nH; at %.0f MHz: %.2f mohm, %.2f nH; half way down at %.0f kHz" % (
        n["f"][0], n["res"][0], n["ind"][0], n["f"][-1] / 1e6, n["res"][-1], n["ind"][-1], n["cross"] / 1e3))
    print("for a millimetre of line, far up: %.3f nH; the 50 ohm line's own (stack.py): %.3f nH" % (n["per_mm"], n["line_per_mm"]))
    bad += ["the loop's inductance is %.0f %% off the line's own" % (100 * (n["per_mm"] / n["line_per_mm"] - 1))] * int(abs(n["per_mm"] / n["line_per_mm"] - 1) > 0.25)
    for what, got, want in (("within the line's height to either side", n["half"], 2 / math.pi * math.atan(1)), ("within three heights", n["wide"], 2 / math.pi * math.atan(3))):
        print("far up, share of the current %s: %.0f %%; the textbook's: %.0f %%" % (what, 100 * got, 100 * want))
        bad += ["%s: %.0f %% for %.0f %%" % (what, 100 * got, 100 * want)] * int(abs(got - want) > 0.08)
    print("within three heights (%.2f mm) at 1 MHz: %.0f %%; at %.0f Hz: %.0f %%" % (3 * n["h"], 100 * n["wide_1mhz"], n["f"][0], 100 * n["wide_low"]))
    print("a slot of %.1f mm across under the line: %.2f nH more; at 5.8 GHz %.0f ohm in the line, %.1f %% of the power turned back, %.0f dB (an estimate: quasi-static)" % (
        n["slot_mm"], n["slot_nh"], n["slot_ohm"], n["slot_back"], n["slot_rl"]))
    for s, m_, o, b in zip(SLOTS, n["more"], n["ohm"], n["back"]):
        print("   slot rows %2d to %2d: %.2f nH more, %3.0f ohm at 5.8 GHz, %4.1f %% turned back" % (s[0], s[1], m_, o, b))
    print("a notch from the edge that reaches %.1f mm past the line: %.2f nH, %.0f ohm, %.0f %% turned back" % (n["notch_past"], n["notch_nh"], n["notch_ohm"], n["notch_back"]))
    bad += ["the slot adds nothing"] * int(n["slot_nh"] < 0.05)
    for b in bad:
        print("FAULT " + b)
    print("return current: %d faults" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if "test" not in sys.argv[1:]:
        run()
    sys.exit(test())
