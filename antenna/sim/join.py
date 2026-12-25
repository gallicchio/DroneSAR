#!/usr/bin/env python3
"""The solved feed joined to the solved patches: which of the two sets the match at a jack, and how far it moves with what cannot be held. COMPUTED.
    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/sim/join.py H|V FORWARD BACKWARD QUAD [WHOLE]     the parts, joined, against the panel solved whole
    $PY antenna/sim/join.py H|V FORWARD BACKWARD QUAD WHOLE tol   with the permittivity, the air gap, the patch board's place and the mesh changed (v_*; u1_*, u2_*, m3_* the meshes: one patch each)

FORWARD: solve_panel.py feed, driven at the jack; BACKWARD: the same with ends=1, driven from the four slots' places together, as the patches do;
QUAD: solve_panel.py quad, the four patches without a feed, all driven. The feed is then a two-port between the jack and "four slots alike": S11 and
S21 from the first solve, S22 and S12 from the second, and S12 = S21 is the check. A circuit of ideal lines did not do here: it had the V feed's
reflection at the band's lower edge wrong by 10 dB, and trims made with it went the wrong way."""
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import feed                                             # noqa: E402
import panel                                            # noqa: E402

OUT = os.path.join(HERE, "results")
db = lambda g: 20 * np.log10(np.abs(g) + 1e-9)                                      # noqa: E731
gam = lambda z: (z - 50) / (z + 50)                                                # noqa: E731
imp = lambda g: 50 * (1 + g) / (1 - g)                                             # noqa: E731
sign = lambda at, n: at["HV".index(n)]                                             # noqa: E731    mirrored patches are fed in opposite sense
BAND = np.arange(5.650, 5.9251, 0.0125)
SHOW = np.array([5.50, 5.60, 5.65, 5.70, 5.75, 5.80, 5.85, 5.90, 5.925, 6.00, 6.10])


def load(n):
    return json.load(open(os.path.join(OUT, n + ".json")))


def at(v, r, f):
    v, fr = np.array([complex(*q) for q in v]), np.array(r["f"]) / 1e9
    return np.interp(f, fr, v.real) + 1j * np.interp(f, fr, v.imag)


class Feed:
    def __init__(self, forward, backward, n, f):
        r, q = load(forward), load(backward)
        self.s11, self.s21 = at(r["s11"], r, f), sum(at(e["s"], r, f) * sign(e["at"], n) for e in r["ends"]) / 2
        a = sum(at(e["a"], q, f) * sign(e["at"], n) for e in q["each"]) / 2
        self.s22 = sum(at(e["b"], q, f) * sign(e["at"], n) for e in q["each"]) / 2 / a
        self.s12 = at(q["jack"], q, f) / a

    def jack(self, z):
        g = gam(z)
        return self.s11 + self.s12 * self.s21 * g / (1 - self.s22 * g)

    def slots(self, s):
        """what the four slots must show, all alike, to make s at the jack"""
        d = s - self.s11
        return imp(d / (self.s12 * self.s21 + d * self.s22))


def patch(name, f):
    """The impedance at the slot's middle: the mean of a quad's four, or one patch's."""
    r = load(name)
    p = dict(panel.P, **r["p"])
    v = list(r["each"].values()) if "each" in r else [r["s11"]]
    return sum(feed.back(imp(at(q, r, f)), r["way"], p, f) for q in v) / len(v)


def main(argv):
    n, fw, bw, qd = argv[:4]
    F, z = Feed(fw, bw, n, SHOW), patch(qd, SHOW)
    row = lambda t, v: print("%-34s" % t + " ".join("%8s" % q for q in v))         # noqa: E731
    cz = lambda v: ["%.0f%+.0fj" % (q.real, q.imag) for q in v]                    # noqa: E731
    cd = lambda v: ["%.1f" % -q for q in db(v)]                                    # noqa: E731
    print("%s. S12 against S21 of the solved feed: they differ by %.3f at most" % (n, abs(F.s12 - F.s21).max()))
    row("GHz", ["%.3f" % q for q in SHOW])
    row("the feed alone, at the jack, dB", cd(F.s11))
    row("the feed alone, from the slots, dB", cd(F.s22))
    row("a slot, four patches driven, ohm", cz(z))
    row("joined: at the jack, dB", cd(F.jack(z)))
    if len(argv) > 4:
        r = load(argv[4])
        s = at(r["s11"], r, SHOW)
        row("solved whole, dB", cd(s))
        row("  a slot, as that has it, ohm", cz(F.slots(s)))
    if argv[5:] == ["tol"]:
        B = lambda k: Feed(fw, bw, n, BAND * k).jack                               # noqa: E731    a permittivity off by 1 % makes the lines 0.44 % slower (feed.gamma)
        z0, base = Feed(fw, bw, n, BAND).slots(at(r["s11"], r, BAND)), patch("v_%s_base" % n, BAND)      # the slots as the whole panel has them
        lam = lambda er: feed.gamma(panel.P["w50"], dict(panel.P, er=er), 5.7875)[1].imag      # noqa: E731
        print("\nreturn loss at the jack, the worst in the band and where: the feed scaled with its lines' speed, the patch solved alone (its change added to the panel's)")
        for t, k in (("as drawn", None), ("permittivity 3.61", "erlo"), ("permittivity 3.71", "erhi"), ("air 2.9 mm", "gaplo"), ("air 3.1 mm", "gaphi"), ("air 2.8 mm", "gap28"),
                     ("air 3.2 mm", "gap32"), ("the patch board's FR-4 4.7, not 4.4", "fr47"),
                     ("patch board 0.2 mm along x", "px"), ("patch board 0.2 mm along y", "py"),
                     ("the patch's mesh 1.4 times finer", "u2_"), ("the patch's mesh twice as fine", "m3_")):
            er = {"erlo": 3.61, "erhi": 3.71}.get(k, panel.P["er"])
            name = k and (k + n if k.endswith("_") else "v_%s_%s" % (n, k))
            if k and not os.path.exists(os.path.join(OUT, name + ".json")):
                print("  %-34s not solved" % t)
                continue
            zz = z0 + (patch(name, BAND) - (patch("u1_" + n, BAND) if k.endswith("_") else base) if k else 0)
            g = db(B(lam(er) / lam(panel.P["er"]))(zz))
            i = int(np.argmax(g))
            print("  %-34s %5.1f dB at %.3f GHz; at 5.650 / 5.7875 / 5.925: %.1f / %.1f / %.1f" % (t, -g[i], BAND[i], *(-np.interp(q, BAND, g) for q in (5.65, 5.7875, 5.925))))


if __name__ == "__main__":
    main(sys.argv[1:])
