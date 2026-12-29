#!/usr/bin/env python3
"""What the coupon's lines are, with the jacks taken out: thru, reflect, line (TRL; Engen and Hoer, 1979).

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/measure/trl.py FOLDER          FOLDER holds thru.s2p, line.s2p, long.s2p, open1.s1p, open2.s1p (as vna_measure.py writes them)
    $PY xband/measure/trl.py test            on measurements made up here, with jacks, noise and jacks that do not repeat; and with planted faults (2 s)

Why it works, in four lines. A measurement of a line between two jacks is M = A L B: jack, line, jack, as matrices that chain. The thru is T = A B. So
M T^-1 = A L A^-1, and that has the same eigenvalues as L whatever A is: exp(-g l) and exp(+g l). The line's loss and its wavelength come out of a sum in which the
jacks have dropped out, without ever knowing them. That is all that the head's design needs from this board. The eigenvectors and the open end then give the jacks too.

What comes out: eeff (the wave's slowness squared) and dB/mm of the 0.32 mm line, from 0.5 to 20 GHz, and each jack with its 10 mm of line.
"""
import os
import sys

import numpy as np

C0 = 299.792458                                                         # mm GHz
D_LINE, D_LONG, HALF = 4.1, 60.0, 10.0                                  # mm: xband/gen/coupon.py (test asks that they are the same)
FIRST = (4.0, 16.0)                                                     # GHz: where the short line is far from 0 and 180 degrees


def touchstone(path):
    """(f in GHz, S) of a .s1p or .s2p: any unit, RI, MA or DB."""
    n = int(path[-2])
    unit, form, rows = 1.0, "MA", []
    for ln in open(path):
        ln = ln.split("!")[0].strip()
        if ln.startswith("#"):
            w = ln.upper().split()
            unit = {"HZ": 1e-9, "KHZ": 1e-6, "MHZ": 1e-3, "GHZ": 1.0}[w[1]]
            form = w[3]
            assert float(w[5]) == 50.0, "%s: reference %s ohm, not 50" % (path, w[5])
        elif ln:
            rows += [float(q) for q in ln.split()]
    a = np.array(rows).reshape(-1, 1 + 2 * n * n)
    u, v = a[:, 1::2], a[:, 2::2]
    s = u + 1j * v if form == "RI" else (u if form == "MA" else 10 ** (u / 20)) * np.exp(1j * np.radians(v))
    return a[:, 0] * unit, s[:, 0] if n == 1 else np.stack([s[:, [0, 2]], s[:, [1, 3]]], axis=1)      # a .s2p is 11 21 12 22


def write(path, f, s):
    n = 1 if s.ndim == 1 else 2
    cols = [s] if n == 1 else [s[:, 0, 0], s[:, 1, 0], s[:, 0, 1], s[:, 1, 1]]
    with open(path, "w") as h:
        h.write("# GHz S RI R 50\n")
        for k, q in enumerate(f):
            h.write("%.6f %s\n" % (q, " ".join("%.9f %.9f" % (c[k].real, c[k].imag) for c in cols)))


def chain(S):
    """S to T, where [b1, a1] = T [a2, b2]: matrices that multiply in the order of the things."""
    s11, s12, s21, s22 = S[:, 0, 0], S[:, 0, 1], S[:, 1, 0], S[:, 1, 1]
    return np.array([[-(s11 * s22 - s12 * s21), s11], [-s22, np.ones(len(s11))]]).transpose(2, 0, 1) / s21[:, None, None]


def back(T):
    t11, t12, t21, t22 = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]
    return np.array([[t12 / t22, (t11 * t22 - t12 * t21) / t22], [1 / t22, -t21 / t22]]).transpose(2, 0, 1)


LOSS = 0.004                                                            # dB per mm and GHz: a rough guess, only to tell the wave that shrinks from the one that grows


def gamma(f, thru, m, mm, first=None):
    """(g = a + jb per mm, eigenvectors): which of the two eigenvalues is exp(-g l) is told by its phase and its size against a guess, and the turns are counted with it.
    By phase alone it cannot be told where the piece is a whole number of half waves long: there the two differ only in that one shrinks and one grows."""
    Q = chain(m) @ np.linalg.inv(chain(thru))
    ev, vec = np.linalg.eig(Q)
    guess = first if first is not None else 1j * 2 * np.pi * f / C0 * np.sqrt(3.2) + LOSS * f / 8.685889638
    ep = np.exp(-guess * mm)
    swap = abs(ev[:, 0] - ep) + abs(ev[:, 1] - 1 / ep) > abs(ev[:, 1] - ep) + abs(ev[:, 0] - 1 / ep)
    ev[swap], vec[swap] = ev[swap][:, ::-1], vec[swap][:, :, ::-1]
    e = np.sqrt(ev[:, 0] / ev[:, 1])                                    # both say exp(-g l): their mean, in which errors of the two ends partly cancel
    e = np.where(abs(e - ep) < abs(e + ep), e, -e)
    ph = np.angle(e / ep) + np.angle(ep) - 0.0
    turns = np.round(((guess * mm).imag + ph) / 2 / np.pi)
    return (-np.log(abs(e)) + 1j * (2 * np.pi * turns - ph)) / mm, vec


def solve(d):
    """d: f, thru, line, long, open1, open2. The two-step sum: the short line finds the wavelength without doubt, the long one its loss."""
    f = d["f"]
    g1, vec = gamma(f, d["thru"], d["line"], D_LINE)
    ok = (f > FIRST[0]) & (f < FIRST[1])
    n = np.median(g1.imag[ok] * C0 / 2 / np.pi / f[ok])                 # the index from the short line: good to some 1 %, which counts the long line's turns
    g, _ = gamma(f, d["thru"], d["long"], D_LONG, first=1j * 2 * np.pi * f / C0 * n + LOSS * f / 8.685889638)
    n, a = np.median(g.imag[ok] * C0 / 2 / np.pi / f[ok]), np.median(g.real[ok] / f[ok])       # once more with the long line's own answer for a guess
    g, _ = gamma(f, d["thru"], d["long"], D_LONG, first=(1j * 2 * np.pi / C0 * n + a) * f)
    out = dict(f=f, eeff=(g.imag * C0 / 2 / np.pi / f) ** 2, db_mm=8.685889638 * g.real, eeff_short=(g1.imag * C0 / 2 / np.pi / f) ** 2)
    # the jacks: A = [[a, b], [c, 1]] r; b and a/c are the eigenvectors' ratios
    vec = vec / vec[:, 1:2, :]
    ac, b = vec[:, 0, 0], vec[:, 0, 1]
    T = chain(d["thru"])
    r22 = T[:, 1, 1]
    dd, e, ff = T[:, 0, 0] / r22, T[:, 0, 1] / r22, T[:, 1, 0] / r22
    ca = 1 / ac
    gam = (ff - dd * ca) / (1 - e * ca)
    ba = (e - b) / (dd - b * ff)                                        # beta over alpha of the far jack
    aal = (dd - b * ff) / (1 - e * ca)
    w1, w2 = d["open1"], d["open2"]
    abal = (w1 - b) * (1 + w2 * ba) / ((w2 + gam) * (1 - w1 * ca))
    a = np.sqrt(aal * abal)
    refl = (w1 - b) / (a * (1 - w1 * ca))
    want = np.exp(-2 * g * 0.0)                                         # an open end at the plane reflects near +1
    a = np.where(abs(refl - want) < abs(refl + want), a, -a)
    c = a * ca
    out["jack1"] = back(np.array([[a, b], [c, np.ones(len(a))]]).transpose(2, 0, 1))       # its s11 is what a source sees of it; s21 s12 holds only as a product
    return out


def read(folder):
    d = {}
    for n in ("thru.s2p", "line.s2p", "long.s2p", "open1.s1p", "open2.s1p"):
        f, s = touchstone(os.path.join(folder, n))
        d.setdefault("f", f)
        assert len(f) == len(d["f"]) and np.allclose(f, d["f"]), "%s has other frequencies than thru.s2p" % n
        d[n[:-4]] = s
    return d


def report(r):
    print("  GHz    eeff    eeff of the short line    dB/mm    the jack with 10 mm of line: return loss, dB")
    for q in (1, 2, 5.8, 8, 10, 10.25, 10.5, 12, 15, 18):
        if r["f"][0] <= q <= r["f"][-1]:
            k = np.argmin(abs(r["f"] - q))
            m = abs(r["f"] - r["f"][k]) <= 0.15
            print("  %5.2f  %.3f   %s                   %.4f   %.1f" % (r["f"][k], np.median(r["eeff"][m]), "%.3f" % np.median(r["eeff_short"][m]) if 2.3 < q < 18.1 else "  -  ",
                                                                          np.median(r["db_mm"][m]), -20 * np.log10(np.sqrt(np.mean(abs(r["jack1"][m, 0, 0]) ** 2)))))


# ---------------------------------------------------------------------------------------------- the test
def truth(f):
    """The computed line (sim/em_lib/xsec.py, 0.32 mm, 0.25 mm gaps, mask): eeff and dB/mm."""
    q = [1, 3, 5.8, 8, 10, 10.25, 12, 20]
    return np.interp(f, q, [3.2925, 3.2372, 3.2061, 3.191, 3.1805, 3.1794, 3.1721, 3.150]), np.interp(f, q, [0.0055, 0.0144, 0.0258, 0.0342, 0.0417, 0.0426, 0.0489, 0.077])


def made_up(f, seed=1, noise=1e-3, repeat=0.02, z=50.7, eeff=None, db=None):
    """Five measurements: jacks with a capacitance and an inductance each a little different at every end (repeat), the line of truth(), noise."""
    rng = np.random.default_rng(seed)
    ee, dbm = truth(f)
    ee, dbm = ee if eeff is None else eeff, dbm if db is None else db
    g = dbm / 8.685889638 + 1j * 2 * np.pi * f / C0 * np.sqrt(ee)
    w = 2 * np.pi * f * 1e9

    def abcd(*m):
        out = np.tile(np.eye(2, dtype=complex), (len(f), 1, 1))
        for q in m:
            out = out @ np.array([[q[0], q[1]], [q[2], q[3]]]).transpose(2, 0, 1)
        return out
    one, nil = np.ones(len(f), complex), np.zeros(len(f), complex)

    def ln(mm):
        return np.cosh(g * mm), z * np.sinh(g * mm), np.sinh(g * mm) / z, np.cosh(g * mm)

    def jack():
        c, le = 0.06e-12 * (1 + repeat * rng.normal()), 0.09e-9 * (1 + repeat * rng.normal())
        t = np.exp(1j * w * 0.05e-9)                                    # some coax
        t = (t + 1 / t) / 2, 50 * (t - 1 / t) / 2, (t - 1 / t) / 2 / 50, (t + 1 / t) / 2
        return [t, (one, 1j * w * le, nil, one), (one, nil, 1j * w * c, one)]

    def s(M):
        a, b, c, d = M[:, 0, 0], M[:, 0, 1] / 50, M[:, 1, 0] * 50, M[:, 1, 1]
        n = a + b + c + d
        return np.array([[(a + b - c - d) / n, 2 * (a * d - b * c) / n], [2 / n, (-a + b - c + d) / n]]).transpose(2, 0, 1)

    def nz(x):
        return x + noise * (rng.normal(size=x.shape) + 1j * rng.normal(size=x.shape)) / np.sqrt(2)
    d = dict(f=f)
    for n, mm in (("thru", 0.0), ("line", D_LINE), ("long", D_LONG)):
        d[n] = nz(s(abcd(*jack(), ln(2 * HALF + mm), *jack()[::-1])))
    for n in ("open1", "open2"):                                        # an open end with its stray field: 0.02 pF
        M = abcd(*jack(), ln(HALF))
        y = 1j * w * 0.02e-12
        zin = (M[:, 0, 0] + M[:, 0, 1] * y) / (M[:, 1, 0] + M[:, 1, 1] * y)
        d[n] = nz((zin - 50) / (zin + 50))
    return d


def test():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen"))
    import tempfile
    import coupon as C
    k = dict(C.RUNGS)
    assert (k["LINE"], k["LONG"], C.HALF) == (D_LINE, D_LONG, HALF), "the lengths here are not the board's"
    f = np.arange(0.5, 20.001, 0.05)
    b = (f > 9.9) & (f < 10.6)
    ee, db = truth(f)
    bad = []

    def off(d):
        r = solve(d)
        return np.median(r["eeff"][b] - ee[b]), np.median(r["db_mm"][b] / db[b] - 1), r
    e, a, r = off(made_up(f, noise=0, repeat=0))
    print("no noise, jacks all alike:         eeff off by %.1e, loss by %.1e" % (e, a))
    if abs(e) > 1e-6 or abs(a) > 1e-6:
        bad.append("the sum is not exact")
    J = made_up(f, noise=0, repeat=0)
    # the jack found, against the jack put in, seen from its own end: the thru closed again from two of them
    A = chain(r["jack1"])
    print("the open end's own reflection at 10 GHz comes out as an open: ", end="")
    w1 = J["open1"]
    j = r["jack1"]
    p = (w1 - j[:, 0, 0]) / (j[:, 0, 1] * j[:, 1, 0] + j[:, 1, 1] * (w1 - j[:, 0, 0]))
    want = -2 * np.degrees(np.arctan(2 * np.pi * f * 1e9 * 0.02e-12 * 50.7))
    err = np.max(abs(np.degrees(np.angle(p[b])) - want[b]))
    print("%.1f degrees, put in %.1f" % (np.degrees(np.angle(p[b]))[0], want[b][0]))
    if err > 0.5 or not np.all(np.isfinite(A)):
        bad.append("the jacks come out wrong")
    es, As = zip(*[off(made_up(f, seed=q))[:2] for q in range(40)])
    print("noise at -60 dB, jacks 2 %% apart:   eeff off by %.4f rms, loss by %.1f %% rms (40 boards)" % (np.sqrt(np.mean(np.square(es))), 100 * np.sqrt(np.mean(np.square(As)))))
    if np.sqrt(np.mean(np.square(As))) > 0.03:
        bad.append("the loss is not found to 3 %")
    worst = 0.0                                                         # every frequency by itself, not the band's middle value: where 60 mm are whole half waves a wrong root gives a loss below nothing
    wide = (f > 3) & (f < 18)
    for x in (2.9, 3.16, 3.4):
        g = solve(made_up(f, noise=0, repeat=0.05, eeff=np.full(len(f), x)))
        worst = max(worst, np.max(abs(g["db_mm"][wide] - db[wide]) * D_LONG))
    print("one frequency at a time, 3 to 18 GHz: the 60 mm's loss off by %.2f dB at most (jacks 5 %% apart)" % worst)
    if worst > 0.25:
        bad.append("a wrong root at some frequency")
    for x in (2.7, 3.6, 4.2):                                           # a line far from the guess
        g = solve(made_up(f, eeff=np.full(len(f), x)))
        if abs(np.median(g["eeff"][b]) - x) > 0.02:
            bad.append("eeff %.1f read as %.2f" % (x, np.median(g["eeff"][b])))
    print("lines of eeff 2.7, 3.6 and 4.2 read right: %s" % (not any("read as" in q for q in bad)))
    with tempfile.TemporaryDirectory() as t:                            # through files, as they will come
        d = made_up(f)
        for n in ("thru", "line", "long"):
            write(os.path.join(t, n + ".s2p"), f, d[n])
        for n in ("open1", "open2"):
            write(os.path.join(t, n + ".s1p"), f, d[n])
        q = solve(read(t))
        if abs(np.median(q["db_mm"][b]) - np.median(solve(d)["db_mm"][b])) > 1e-6:
            bad.append("the files do not read back")
    print("planted faults:")
    d = made_up(f)
    for what, ch in (("line and long exchanged", dict(line=d["long"], long=d["line"])), ("the thru measured twice, for the line too", dict(line=d["thru"])),
                     ("the long rung with 0.1 dB more in a jack", dict(long=d["long"] * 10 ** (-0.1 / 20)))):
        with np.errstate(all="ignore"):                                 # two equal lines divide by nothing: that is the fault
            g = solve(dict(d, **ch))
        e, a = np.median(g["eeff"][b] - ee[b]), np.median(g["db_mm"][b] / db[b] - 1)
        same = np.median(abs(g["eeff"][b] - g["eeff_short"][b]))
        print("  %-44s eeff off by %+.3f, loss by %+.0f %%, the two lines differ by %.3f in eeff" % (what, e, 100 * a, same))
        if what.startswith("the long rung"):
            if not 0.01 < a < 0.08:
                bad.append("0.1 dB in a jack should read as some 4 % of loss")
        elif same < 0.1:
            bad.append("not seen: " + what)
    print("\nwhat it prints, on the made-up board:")
    report(solve(made_up(f)))
    print("ok" if not bad else "FAULTS: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        sys.exit(test())
    elif len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        report(solve(read(sys.argv[1])))
    else:
        print(__doc__)
