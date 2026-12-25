#!/usr/bin/env python3
"""The panel's two feed networks as circuits: lines, steps and splits, ended in the patches as the field solver gave them one at a
time (series m). Seconds, before any field solve of the panel. COMPUTED; it knows nothing of what the patches do to each other, of
the bends, of the tees' own corners or of what the lines radiate: the solve of the whole panel does.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/gen/feed.py [key=value ...]              lines, then both networks over the band
    $PY antenna/gen/feed.py worst                        the same with the board and the etch at their corners
"""
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel                                            # noqa: E402

C0 = 299.792458                                         # mm GHz
RESULTS = os.path.join(os.path.dirname(HERE), "sim", "results")
BAND = (5.650, 5.925)


def microstrip(w, h, er, f):
    """Impedance and effective permittivity of a microstrip w wide (thin copper) at f GHz: Hammerstad and Jensen, 1980, with Kirschning
    and Jansen's dispersion of the permittivity, 1982. A percent or so."""
    u = w / h
    a = 1 + np.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + np.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    e0 = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    fu = 6 + (2 * np.pi - 6) * np.exp(-(30.666 / u) ** 0.7528)
    z01 = 376.73 / (2 * np.pi) * np.log(fu / u + np.sqrt(1 + (2 / u) ** 2))
    fh = np.asarray(f, float) * h / 10                                               # GHz cm, as in the paper
    p1 = 0.27488 + (0.6315 + 0.525 / (1 + 0.157 * fh) ** 20) * u - 0.065683 * np.exp(-8.7513 * u)
    p2 = 0.33622 * (1 - np.exp(-0.03442 * er))
    p3 = 0.0363 * np.exp(-4.6 * u) * (1 - np.exp(-(fh / 3.87) ** 4.97))
    p4 = 1 + 2.751 * (1 - np.exp(-(er / 15.916) ** 8))
    pp = p1 * p2 * ((0.1844 + p3 * p4) * 10 * fh) ** 1.5763
    ee = er - (er - e0) / (1 + pp)
    return z01 / np.sqrt(e0), ee


def width(z0, h, er, f):
    lo, hi = 0.02 * h, 20 * h
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if microstrip(mid, h, er, f)[0] > z0 else (lo, mid)
    return mid


def gamma(w, p, f):
    """Impedance, and the propagation constant per mm with the dielectric's and the copper's loss (roughness and finish: 30 % more)."""
    z, ee = microstrip(w, p["h"], p["er"], f)
    beta = 2 * np.pi * f * np.sqrt(ee) / C0
    ad = np.pi * f / C0 * p["er"] / np.sqrt(ee) * (ee - 1) / (p["er"] - 1) * p["tand"]
    rs = np.sqrt(np.pi * f * 1e9 * 4e-7 * np.pi / 5.8e7)
    ac = 1.3 * rs / (z * w)
    return z, ad + ac + 1j * beta


def through(zl, w, length, p, f):
    """What a load looks like through `length` mm of line."""
    z, g = gamma(w, p, f)
    t = np.tanh(g * length)
    return z * (zl + z * t) / (z + zl * t)


def back(zl, length, p, f):
    return through(zl, p["w50"], -length, p, f)


SHIFT = 1.3             # mm: a T's wide arm begins this far out from the bar's middle (solved: sim/split.py). H's trunk is right as drawn, solved whole


def patch(which, f):
    """One patch's impedance at its slot's middle, as solved (series m), moved from the port's plane, 14 mm down the line."""
    r = json.load(open(os.path.join(RESULTS, "m_rect_%s.json" % which)))
    fr = np.array(r["f"]) / 1e9
    s = np.array([complex(*v) for v in r["s11"]])
    s = np.interp(f, fr, s.real) + 1j * np.interp(f, fr, s.imag)
    return 50 * (1 + s) / (1 - s), r["p"]["feed"]


def networks(p, f, loads=None):
    """The two jacks' impedances, and for each patch the wave that reaches it (its phase in degrees against the first one's)."""
    par = lambda a, b: a * b / (a + b)                                              # noqa: E731
    X, Y, q = p["dx"] / 2, p["dy"] / 2, p["lam"] / 4
    zp = {}
    for n, c in (("H", "A"), ("V", "B")):
        z, feed = patch(c, f)
        zp[n] = back(z, feed, p, f)                                                 # at the slot
    if loads:
        zp.update(loads)
    out = {}
    # H: a row's bar, split a quarter wave left of the middle
    la, lb = X - q, X + q
    zb = par(through(zp["H"], p["w50"], la, p, f), through(zp["H"], p["w50"], lb, p, f))
    trunk = Y - p["off"]
    z = through(through(zb, p["w35"], trunk - p["q71"], p, f), p["w71"], p["q71"], p, f)
    stub = through(1e-6 + 0j, p["wdc"], p["qdc"], p, f)
    out["H"] = par(z / 2, stub)
    # V
    arm = X + p["ybar"] - Y - p["tee"]
    zb = through(zp["V"], p["w50"], arm, p, f) / 2
    zb = through(zb, p["w35"], p["q35"] - SHIFT, p, f)
    ls = [p["yout"] - p["ybar"] - p["q35"] + p["xside"] + p["yout"] - s * q - p["q71"] for s in (1, -1)]
    zs = [through(through(zb, p["w50"], v, p, f), p["w71"], p["q71"], p, f) for v in ls]
    out["V"] = par(par(*zs), stub)
    return out, dict(H=trunk + (la + lb) / 2, V=arm + p["q35"] + sum(ls) / 2 + p["q71"])


def report(p, title):
    f = np.arange(5.5, 6.0751, 0.005)
    band = (f >= BAND[0] - 1e-9) & (f <= BAND[1] + 1e-9)
    z, way = networks(p, f)
    out = []
    for n in "HV":
        s = 20 * np.log10(np.abs((z[n] - 50) / (z[n] + 50)))
        k = np.argmin(s)
        out.append("%s jack %.1f dB at worst in the band (best %.0f dB at %.3f GHz)" % (n, -s[band].max(), -s[k], f[k]))
    print("%-46s %s" % (title, "; ".join(out)))
    return z, way


def main(argv):
    worst = "worst" in argv
    p = panel.case([a for a in argv if "=" in a])
    f0 = p["f0"]
    print("# The feed networks as circuits (antenna/gen/feed.py); the patches as solved one at a time\n")
    print("| line | width | impedance | wavelength at %.4f GHz | quarter wave | loss |" % f0)
    print("|---|---|---|---|---|---|")
    for name, z0, key in (("50 ohm", 50.0, "w50"), ("35.4 ohm", 35.36, "w35"), ("70.7 ohm", 70.71, "w71"), ("the stubs to ground", None, "wdc")):
        w = p[key]
        z, g = gamma(w, p, f0)
        lam = 2 * np.pi / g.imag
        ideal = " (%.2f for %.1f)" % (width(z0, p["h"], p["er"], f0), z0) if z0 else ""
        print("| %s | %.2f mm%s | %.1f ohm | %.2f mm | %.2f mm | %.3f dB/cm |" % (name, w, ideal, z, lam, lam / 4, 86.86 * g.real))
    print()
    z, way = report(p, "as drawn")
    a = 86.86 * gamma(p["w50"], p, f0)[1].real / 10
    print("line from jack to patch, the mean of the four: H %.0f mm, %.2f dB; V %.0f mm, %.2f dB" % (way["H"], a * way["H"], way["V"], a * way["V"]))
    f = np.array(BAND)
    lam = 2 * np.pi / gamma(p["w50"], p, f)[1].imag
    print("the half wave that turns a mirrored patch's phase over is %.1f degrees at the band's low edge, %.1f at its high one" % tuple(360 * (p["lam"] / 2) / lam))
    if worst:
        print()
        for er in (3.56, 3.76):
            for dw in (-0.04, 0.04):
                for dh in (0.0,):
                    q = dict(p, er=er)
                    for k in ("w50", "w35", "w71", "wdc"):
                        q[k] = p[k] + dw
                    report(q, "permittivity %.2f, lines %+.0f um" % (er, 1000 * dw))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
