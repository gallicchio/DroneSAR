#!/usr/bin/env python3
"""Solved copper joined to the chips that stand on it.

    ~/.local/micromamba/envs/em/bin/python sim/field/cascade.py        the two filter models against the data sheet's table, and the join's own test
                                                         fit: find the ladders' values again (a minute)

A field solve gives the copper between ports; at a chip's pins the port is 50 ohm. This file puts the chip there instead: a block of S-parameters
from its data sheet, joined to the copper's block port by port. Three things are here.

1. connect(): any number of blocks, joined at pairs of ports; what is left over are the outer ports. It also gives the wave that runs into every
   joined port, which is what a picture of the field needs (the field of the whole is the sum of each driven run's field times that wave).
2. The harmonic filter (LFCN-6000+). Its data sheet gives loss and VSWR at eleven frequencies and nothing of its inside or its phase. Two ladders
   of seven branches are fitted to that table, one that begins with a capacitor to ground and one that begins with an inductor in the line. Both
   repeat the table; they answer differently to capacitance added at their ends, and the difference is the honest width of the answer.
   **Neither is the maker's model.** The table was measured on the maker's board (TB-270) and holds that board's lands.
3. The four-way switch (PE42442) as a block of five ports with the data sheet's loss, isolation and return loss and phases that nobody knows:
   they are drawn at random, as sim/as_laid.py does, and the answers are given as a middle and a range.
"""
import sys

import numpy as np

Z0 = 50.0


def db(x):
    return 20 * np.log10(np.abs(x) + 1e-30)


# ---- the join
def connect(blocks, links, ext):
    """blocks: {name: S[nf, n, n]}; links: [((block, i), (block, j)), ...] with i, j counted from 0; ext: [(block, i), ...] the outer ports in order.
    Returns (S[nf, ne, ne], waves): waves(a) with a[nf, ne] (or [ne]) the waves sent into the outer ports gives {(block, i): wave running INTO that port
    of that block} for every port of every block. All ports have the same reference (50 ohm)."""
    names = list(blocks)
    off, n = {}, 0
    for b in names:
        off[b] = n
        n += blocks[b].shape[-1]
    nf = max(np.asarray(blocks[b]).shape[0] if np.asarray(blocks[b]).ndim == 3 else 1 for b in names)
    S = np.zeros((nf, n, n), complex)
    for b in names:
        s = np.asarray(blocks[b], complex)
        k = s.shape[-1]
        S[:, off[b]:off[b] + k, off[b]:off[b] + k] = s
    g = lambda p: off[p[0]] + p[1]                                      # noqa: E731
    P = np.zeros((n, n))
    used = set()
    for a, b in links:
        i, j = g(a), g(b)
        assert i not in used and j not in used and i != j, (a, b)
        used |= {i, j}
        P[i, j] = P[j, i] = 1
    E = np.zeros((n, len(ext)))
    for c, p in enumerate(ext):
        assert g(p) not in used, p
        used.add(g(p))
        E[g(p), c] = 1
    # a port that is neither joined nor outer is left matched: nothing runs into it
    M = np.linalg.solve(np.eye(n)[None] - S @ P[None], S @ E[None])    # waves leaving every port, for a unit wave into each outer port
    Sx = E.T[None] @ M

    def waves(a):
        a = np.asarray(a, complex)
        a = np.broadcast_to(a, (nf, len(ext)))
        bb = np.einsum("fnc,fc->fn", M, a)
        ain = bb @ P.T + a @ E.T
        return {(b, i): ain[:, off[b] + i] for b in names for i in range(np.asarray(blocks[b]).shape[-1])}
    return Sx, waves


def abcd_to_s(A):
    a, b, c, d = A[:, 0, 0], A[:, 0, 1], A[:, 1, 0], A[:, 1, 1]
    den = a + b / Z0 + c * Z0 + d
    return np.array([[(a + b / Z0 - c * Z0 - d) / den, 2 * (a * d - b * c) / den], [2 / den, (-a + b / Z0 - c * Z0 + d) / den]]).transpose(2, 0, 1)


def chain(els, f):
    """els: [("shunt", Y(f)) or ("series", Z(f))]: the two-port's S[nf, 2, 2]."""
    A = np.tile(np.eye(2, dtype=complex), (len(f), 1, 1))
    for kind, v in els:
        m = np.tile(np.eye(2, dtype=complex), (len(f), 1, 1))
        m[:, 1 if kind == "shunt" else 0, 0 if kind == "shunt" else 1] = v
        A = A @ m
    return abcd_to_s(A)


def shunt_c(f, c):
    """A capacitance to ground at one port, as a two-port to put before a block (c may be negative: taking one off)."""
    return chain([("shunt", 2j * np.pi * f * c)], f)


def one_port(gamma, nf=1):
    return np.full((nf, 1, 1), gamma, complex) if np.ndim(gamma) == 0 else np.asarray(gamma, complex).reshape(-1, 1, 1)


# ---- LFCN-6000+: the data sheet's table of typical values (frequency in GHz, insertion loss in dB, VSWR)
LFCN_TABLE = [(1.0, 0.10, 1.03), (3.0, 0.19, 1.07), (5.0, 0.57, 1.37), (6.0, 0.75, 1.24), (6.8, 2.80, 3.31), (8.0, 21.90, 15.96),
              (8.72, 44.10, 17.22), (10.0, 58.33, 19.76), (12.0, 30.77, 15.26)]


def _ladder(p, f, first):
    """Seven branches, the same from both ends. first="C": C1 to ground, (L2 with C2 across it) in the line, C3 to ground, (L4 with C4 across it), and
    back. first="L": L1 in the line, (L2 and C2 in series) to ground, L3 in the line, (L4 and C4 in series) to ground, and back.
    p: the values in nH and pF, then the inductors' Q at 6 GHz (their loss resistance grows as the root of the frequency)."""
    w = 2j * np.pi * f
    q = p[-1]
    rl = lambda L: 2 * np.pi * 6e9 * L / q * np.sqrt(f / 6e9)           # noqa: E731
    zl = lambda L: w * L + rl(L)                                        # noqa: E731
    if first == "C":
        c1, l2, c2, c3, l4, c4 = p[0] * 1e-12, p[1] * 1e-9, p[2] * 1e-12, p[3] * 1e-12, p[4] * 1e-9, p[5] * 1e-12
        t2, t4 = 1 / (1 / zl(l2) + w * c2), 1 / (1 / zl(l4) + w * c4)
        els = [("shunt", w * c1), ("series", t2), ("shunt", w * c3), ("series", t4), ("shunt", w * c3), ("series", t2), ("shunt", w * c1)]
    else:
        l1, l2, c2, l3, l4, c4 = p[0] * 1e-9, p[1] * 1e-9, p[2] * 1e-12, p[3] * 1e-9, p[4] * 1e-9, p[5] * 1e-12
        y2, y4 = 1 / (zl(l2) + 1 / (w * c2)), 1 / (zl(l4) + 1 / (w * c4))
        els = [("series", zl(l1)), ("shunt", y2), ("series", zl(l3)), ("shunt", y4), ("series", zl(l3)), ("shunt", y2), ("series", zl(l1))]
    return chain(els, f)


# what lfcn_fit() found (2026-12-28), kept so that it need not be found again each time (a minute): nH and pF in the ladder's order, then Q
_FIT = {"C": np.array([0.3185, 1.1476, 0.24331, 0.34467, 0.26832, 1.4106, 38.67]),
        "L": np.array([0.70139, 0.82626, 0.38499, 0.87775, 1.2621, 0.20675, 38.935])}


def lfcn_fit(first, again=False):
    """The ladder's values that repeat the table best (least squares over many starts; the stop band is weighed lightly)."""
    if first in _FIT and not again:
        return _FIT[first]
    from scipy.optimize import least_squares
    T = np.array(LFCN_TABLE)
    f = T[:, 0] * 1e9
    rl_t = -20 * np.log10((T[:, 2] - 1) / (T[:, 2] + 1))

    def res(p):
        s = _ladder(p, f, first)
        il, rl = -db(s[:, 1, 0]), -db(s[:, 0, 0])
        wi = np.where(T[:, 0] <= 6.0, 0.05, np.where(T[:, 0] <= 6.8, 0.15, 4.0))
        wr = np.where(T[:, 0] <= 6.8, 1.0, 1e3)
        return np.concatenate([(np.minimum(il, 70) - T[:, 1]) / wi, (np.minimum(rl, 40) - np.minimum(rl_t, 40)) / wr * (T[:, 0] >= 3)])
    rng = np.random.default_rng(1)
    best = None
    for _ in range(300):
        if first == "C":
            x0 = np.array([0.4, 1.3, 0.25, 0.9, 1.3, 0.3, 40]) * rng.uniform(0.5, 1.8, 7)
        else:
            x0 = np.array([1.0, 0.6, 0.5, 2.0, 0.5, 0.45, 40]) * rng.uniform(0.5, 1.8, 7)
        try:
            r = least_squares(res, x0, bounds=([0.02] * 6 + [8], [6] * 6 + [200]), max_nfev=300)
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    _FIT[first] = best.x
    return best.x


def lfcn(f, first="C"):
    """S[nf, 2, 2] of the fitted ladder."""
    return _ladder(lfcn_fit(first), np.asarray(f, float), first)


def flat_two_port(f, loss_db, rl_db, ph21, ph11, ph22):
    """A two-port known only by its loss and its return loss: phases as given (radians)."""
    s = np.zeros((len(f), 2, 2), complex)
    s[:, 0, 1] = s[:, 1, 0] = 10 ** (-loss_db / 20) * np.exp(1j * ph21)
    s[:, 0, 0], s[:, 1, 1] = 10 ** (-rl_db / 20) * np.exp(1j * ph11), 10 ** (-rl_db / 20) * np.exp(1j * ph22)
    return s


# ---- PE42442 at 6 GHz (its data sheet's table): loss 1.90 typical and 2.35 at most; isolation common to an off throw 32 typical, 27 at least;
# throw to throw 32 typical, 29 at least; return loss 12 dB at the port that is on, 19 dB at one that is off (it ends off throws in 50 ohm).
PE42442 = dict(loss=1.90, iso_c=32.0, iso_x=32.0, rl_on=12.0, rl_off=19.0)
PE42442_WORST = dict(loss=2.35, iso_c=27.0, iso_x=29.0, rl_on=12.0, rl_off=19.0)


def switch(nf, on, rng, spec=PE42442, throws=4):
    """S[nf, 1 + throws, 1 + throws]: port 0 the common pin, then the throws; `on` (1 to throws) is the one switched through. Every phase is drawn."""
    n = 1 + throws
    ph = np.exp(2j * np.pi * rng.uniform(size=(n, n)))
    ph = np.triu(ph) + np.triu(ph, 1).T
    s = np.zeros((n, n), complex)
    for i in range(n):
        for j in range(n):
            if i == j:
                m = spec["rl_on"] if i in (0, on) else spec["rl_off"]
            elif {i, j} == {0, on}:
                m = spec["loss"]
            elif 0 in (i, j):
                m = spec["iso_c"]
            else:
                m = spec["iso_x"]
            s[i, j] = 10 ** (-m / 20) * ph[i, j]
    return np.tile(s, (nf, 1, 1))


def main():
    f = np.arange(1e9, 12.01e9, 0.05e9)
    T = np.array(LFCN_TABLE)
    for first in "CL":
        p = lfcn_fit(first, again="fit" in sys.argv[1:])
        s = _ladder(p, T[:, 0] * 1e9, first)
        print("\nLFCN-6000+ as a ladder that begins with %s: %s, Q %.0f" % ("a capacitor to ground" if first == "C" else "an inductor in the line",
                                                                              " ".join("%.3g" % v for v in p[:-1]), p[-1]))
        print("  GHz   loss: table, ladder   return loss: table, ladder")
        for (fg, il, vs), q in zip(LFCN_TABLE, s):
            print("  %5.2f   %6.2f %6.2f        %5.1f %5.1f" % (fg, il, -db(q[1, 0]), -20 * np.log10((vs - 1) / (vs + 1)), -db(q[0, 0])))
        for c in (0.1e-12, 0.2e-12, 0.3e-12):
            sx, _ = connect({"a": shunt_c(f, c), "f": lfcn(f, first), "b": shunt_c(f, c)}, [(("a", 1), ("f", 0)), (("f", 1), ("b", 0))], [("a", 0), ("b", 1)])
            k = [int(np.argmin(abs(f - g))) for g in (5.65e9, 5.8e9, 5.925e9)]
            print("  with %.1f pF more at each end: loss %s dB, return loss %s dB at 5.65, 5.8, 5.925 GHz" % (
                c * 1e12, " ".join("%.2f" % -db(sx[i, 1, 0]) for i in k), " ".join("%.1f" % -db(sx[i, 0, 0]) for i in k)))
    # the join's own test: two lines of 30 and 60 degrees in a row are one of 90
    th = lambda t: np.array([[[0, np.exp(-1j * t)], [np.exp(-1j * t), 0]]])        # noqa: E731
    sx, wv = connect({"a": th(np.pi / 6), "b": th(np.pi / 3)}, [(("a", 1), ("b", 0))], [("a", 0), ("b", 1)])
    assert abs(sx[0, 1, 0] - np.exp(-1j * np.pi / 2)) < 1e-12 and abs(sx[0, 0, 0]) < 1e-12
    assert abs(wv([1, 0])[("b", 0)][0] - np.exp(-1j * np.pi / 6)) < 1e-12
    print("\nThe join's test passes.")


if __name__ == "__main__":
    main()
