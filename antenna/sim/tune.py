#!/usr/bin/env python3
"""What a patch looks like to its line inside the panel, and which change of it mends the jack's match. COMPUTED; minutes of arithmetic instead of
an hour's solve for every try: ~/.local/micromamba/envs/em/bin/python antenna/sim/tune.py LAUNCH WHOLE_CASE [...]

The solved jack (solve_panel.py launch) is a two-port: taken off a solved panel it leaves the network at the jack's tee. The network as a circuit
(gen/feed.py) is then run backwards for the one impedance that, at all four slots, gives what was solved. That is the patch as the panel has it: its
neighbours, the wider ground and the posts included. Two things about it can be changed without a new shape: the open stub past the slot (a reactance in
series) and the patch's resonant length (its curve moves in frequency)."""
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402
from scipy.optimize import fsolve                       # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import feed                                             # noqa: E402
import panel                                            # noqa: E402

OUT = os.path.join(HERE, "results")
cx = lambda v: np.array([complex(*q) for q in v])                                   # noqa: E731
db = lambda g: 20 * np.log10(np.abs(g) + 1e-9)                                      # noqa: E731


class Launch:
    """The jack to the tee as a two-port, from a solved launch that ends in 50 ohm after a piece of line, which is taken off again."""

    def __init__(self, name):
        r = json.load(open(os.path.join(OUT, name + ".json")))
        self.f, s11, s21 = np.array(r["f"]) / 1e9, cx(r["s11"]), cx(r["ends"][0]["s"])
        e = r["ends"][0]
        x1, xv = -16.5, -r["p"]["lam"] / 4
        g = np.array([feed.gamma(r["p"]["w50"], r["p"], q)[1] for q in self.f])
        rot = np.exp(g * abs(x1 - xv))
        self.s11, self.s21 = s11, s21 * rot
        self.s22 = -np.conj(s11) * self.s21 / np.conj(self.s21)                     # as if without loss
        del e

    def at(self, f):
        return [np.interp(f, self.f, a.real) + 1j * np.interp(f, self.f, a.imag) for a in (self.s11, self.s21, self.s22)]

    def tee(self, s, f):
        """the reflection at the tee that makes s at the jack"""
        a, b, c = self.at(f)
        return (s - a) / (b ** 2 + c * (s - a))

    def jack(self, g, f):
        a, b, c = self.at(f)
        return a + b ** 2 * g / (1 - c * g)


def inside(case, L, f):
    """The slot's impedance in the panel, at the frequencies f, from a solved whole panel."""
    r = json.load(open(os.path.join(OUT, case + ".json")))
    p, n = dict(panel.P, **r["p"]), "HV"[int(r["s"]["drive"]) - 1]
    fr, s = np.array(r["f"]) / 1e9, cx(r["s11"])
    s = np.interp(f, fr, s.real) + 1j * np.interp(f, fr, s.imag)
    g = L.tee(s, f)
    zt = 50 * (1 + g) / (1 - g)
    zp = np.zeros(len(f), complex)
    guess = feed.back(*(lambda a: (a[0], a[1]))(feed.patch("AB"["HV".index(n)], f)), p, f)
    for i, q in enumerate(f):
        def off(v):
            z = feed.networks(p, np.array([q]), {n: np.array([v[0] + 1j * v[1]])})[0][n][0]
            d = (z - zt[i]) / (z + 50) / (zt[i] + 50) * 100                         # the difference as reflections
            return [d.real, d.imag]
        x0 = zp[i - 1] if i else guess[i]
        v, info, ok, why = fsolve(off, [x0.real, x0.imag], full_output=True)
        zp[i] = v[0] + 1j * v[1]
        if ok != 1:
            zp[i] = np.nan
    return n, p, zp, guess, s


def main(argv):
    L = Launch(argv[0])
    f = np.arange(5.40, 6.2001, 0.025)
    band = (f >= 5.65 - 1e-9) & (f <= 5.925 + 1e-9)
    fine = np.arange(5.65, 5.9251, 0.0125)
    for case in argv[1:]:
        n, p, zp, one, s = inside(case, L, f)
        print("%s: the %s slot's impedance, in the panel / alone" % (case, n))
        for q in (5.45, 5.55, 5.65, 5.7, 5.75, 5.8, 5.85, 5.925, 6.05):
            i = int(np.argmin(abs(f - q)))
            print("   %.3f GHz  %4.0f%+4.0fj / %4.0f%+4.0fj ohm" % (f[i], zp[i].real, zp[i].imag, one[i].real, one[i].imag))
        zi = lambda q: np.interp(q, f, zp.real) + 1j * np.interp(q, f, zp.imag)       # noqa: B023, E731

        def jack(dx, k):
            z = zi(fine / k) + 1j * dx                                              # noqa: B023
            t = feed.networks(p, fine, {n: z})[0][n]                                # noqa: B023
            return -db(L.jack((t - 50) / (t + 50), fine)).max()
        print("   as solved %.1f dB at worst in the band; the circuit gives back %.1f" % (-db(s[band]).max(), jack(0, 1)))
        best = sorted(((jack(dx, k), dx, k) for dx in range(-40, 41, 5) for k in np.arange(0.97, 1.0301, 0.005)), reverse=True)[:1]
        print("   worst return loss at the jack, by what is added to the slot's reactance (ohm) and how far the patch's curve moves up")
        ks = (0.98, 0.99, 1.0, 1.01, 1.02, 1.03)
        print("          " + "".join("%8.1f %%" % (100 * k - 100) for k in ks))
        for dx in range(-30, 31, 10):
            print("   %+4d j  " % dx + "".join("%8.1f  " % jack(dx, k) for k in ks))
        print("   best: %.1f dB with %+d ohm and %+.1f %%" % (best[0][0], best[0][1], 100 * best[0][2] - 100))


if __name__ == "__main__":
    main(sys.argv[1:])
