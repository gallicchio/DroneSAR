#!/usr/bin/env python3
"""What the panel's tolerances do to its match, each alone and the worst of them together. COMPUTED, nothing measured.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/sim/tol_join.py            both jacks: every case that is solved, then the sums
    $PY antenna/sim/tol_join.py x          the 10 GHz trial panel: its patch board 0.1 mm thinner or thicker

The method is join.py's (its `tol` command): one patch is solved with one thing changed (solve_panel.py patch, or tol_solve.py patch for what that
cannot change), the change of the impedance at its slot is added to the slot impedance that the whole panel has, and the solved feed carries it to
the jack. What this adds to join.py: the cases of 2026-12-28 (FR-4 of 4.2, the patch board's thickness, solder mask, both boards moved by the
screws' play), how far each moves the band in which the return loss is 14 dB, and the sums. A sum adds the changes of impedance, which is right for
small changes and is NOT a solve of the panel with everything changed at once."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import join                                             # noqa: E402

F = np.arange(5.30, 6.3001, 0.001)                      # GHz
LO, HI = 5.650, 5.925                                   # the band
FEEDS = {"H": ("f_w072_H", "b_w072_H", "p_q_H"), "V": ("f_w2_V", "b_w2_V", "p_q_V")}       # the feed forward and backward, the panel whole: the final copper
# (what, the case's name with %s for the jack, which way it counts in the sums: +1 moves the band up, -1 down, 0 not counted)
CASES = [("air 0.1 mm less (2.9)", "v_%s_gaplo", +1), ("air 0.1 mm more (3.1)", "v_%s_gaphi", -1),
         ("air 0.2 mm less (2.8)", "v_%s_gap28", 0), ("air 0.2 mm more (3.2)", "v_%s_gap32", 0),
         ("FR-4 of 4.7 where 4.4 is assumed", "v_%s_fr47", -1), ("FR-4 of 4.2", "tol_p%s_fr42", +1),
         ("patch board 0.7 mm thick, not 0.6", "tol_p%s_tp07", -1), ("patch board 0.5 mm thick", "tol_p%s_tp05", +1),
         ("solder mask of 0.03 mm on the patch board and the ground", "tol_p%s_mask", -1),
         ("the same mask on the ground plane and in the slots alone", "tol_p%s_maskg", 0),
         ("RO4350B 3.61", "v_%s_erlo", 0), ("RO4350B 3.71", "v_%s_erhi", 0),
         ("patch board 0.2 mm along x", "v_%s_px", 0), ("patch board 0.2 mm along y", "v_%s_py", 0),
         ("patch board 0.4 mm along x and 0.4 along y", "tol_p%s_pxy", 0),
         ("FR-4 of 4.7 and 0.2 mm less air, solved together", "tol_p%s_fr47_g28", 0), ("FR-4 of 4.2 and 0.2 mm more air, solved together", "tol_p%s_fr42_g32", 0),
         ("patch board 0.7 mm thick and the air set to 2.75, solved together", "tol_p%s_tp07_g275", 0), ("patch board 0.5 mm thick and the air set to 3.25, solved together", "tol_p%s_tp05_g325", 0),
         ("patch board 0.45 mm thick and the air set to 3.375, solved together", "tol_p%s_tp045_g3375", 0)]
# does adding the changes of impedance give what solving both together gives? (the two together, the two alone)
TOGETHER = [("tol_p%s_fr47_g28", ("v_%s_fr47", "v_%s_gap28")), ("tol_p%s_fr42_g32", ("tol_p%s_fr42", "v_%s_gap32"))]
# the shims: what the air can be set to afterwards (docs/ANTENNA.md, "How to trim a built panel")
SHIMS = [("0.2 mm less air", "v_%s_gap28"), ("0.1 mm less air", "v_%s_gaplo"), ("the air as it is", None), ("0.1 mm more air", "v_%s_gaphi"), ("0.2 mm more air", "v_%s_gap32")]
SOLVER = 0.046                                          # GHz: the most the solver may read low (docs/ANTENNA.md, anchor.py): a built panel sits this much higher


def there(name):
    return os.path.exists(os.path.join(join.OUT, name + ".json"))


def edges(g, level=-14.0):
    """The stretch about mid-band in which the reflection g (dB) is under the level: (from, to) in GHz, or None if mid-band itself is not."""
    ok = g < level
    i = int(np.argmin(abs(F - (LO + HI) / 2)))
    if not ok[i]:
        return None
    a = b = i
    while a > 0 and ok[a - 1]:
        a -= 1
    while b < len(F) - 1 and ok[b + 1]:
        b += 1
    return F[a], F[b]


def fit(z, base):
    """By how much the patch's impedance curve has moved along the frequency axis: the shift of the base curve that fits it best from 5.5 to 6.1 GHz, MHz."""
    m, best = (F > 5.5) & (F < 6.1), None
    for d in np.arange(-0.150, 0.1501, 0.001):
        zs = np.interp(F - d, F, base.real) + 1j * np.interp(F - d, F, base.imag)
        e = np.sum(abs(zs[m] - z[m]) ** 2)
        if best is None or e < best[0]:
            best = (e, d)
    return best[1] * 1e3


def moved(v, d):
    """A curve over F, moved up in frequency by d GHz."""
    return np.interp(F - d, F, v.real) + 1j * np.interp(F - d, F, v.imag)


def line(what, g, e0=None, shift=None):
    band = (F >= LO - 1e-9) & (F <= HI + 1e-9)
    e = edges(g)
    worst = -g[band].max()
    at = F[band][int(np.argmax(g[band]))]
    s = "| %s | %s | %.1f dB at %.3f | " % (what, "" if shift is None else "%+.0f MHz" % shift, worst, at)
    if e is None:
        return s + "not 14 dB at mid-band | | |"
    s += "%.3f to %.3f GHz | %.0f up, %.0f down |" % (e[0], e[1], (LO - e[0]) * 1e3, (e[1] - HI) * 1e3)
    return s + (" %+.0f, %+.0f |" % ((e[0] - e0[0]) * 1e3, (e[1] - e0[1]) * 1e3) if e0 else " |")


BOTH = {}                                                # {which sum: {which shim: {jack: worst return loss in the band}}}


def main():
    for n in "HV":
        fw, bw, whole = FEEDS[n]
        r = join.load(whole)
        feed = join.Feed(fw, bw, n, F)
        z0, base = feed.slots(join.at(r["s11"], r, F)), join.patch("v_%s_base" % n, F)
        g0 = join.db(feed.jack(z0))
        e0 = edges(g0)
        print("\n**The %s jack.** The band is %.3f to %.3f GHz; \"room\" is how far the 14 dB stretch may still move up, or down, before an end of the band falls out of it.\n" % (n, LO, HI))
        print("| | the patch's curve moves by | worst return loss in the band | 14 dB from, to | room | its ends move by |\n|---|---|---|---|---|---|")
        print(line("as drawn", g0))
        dz, missing = {}, []
        for what, name, way in CASES:
            name = name % n
            if not there(name):
                missing.append(name)
                continue
            z = join.patch(name, F)
            dz[name] = (z - base, way, what)
            print(line(what, join.db(feed.jack(z0 + z - base)), e0, fit(z, base)))
        if there("tol_p%s_base" % n):                                               # the same patch through tol_solve.py: should be v_*_base again
            z = join.patch("tol_p%s_base" % n, F)
            print(line("(the base again through tol_solve.py: should be as drawn)", join.db(feed.jack(z0 + z - base)), e0, fit(z, base)))
        for sign, word in ((+1, "up"), (-1, "down")):
            parts = [(d, what) for d, way, what in dz.values() if way == sign]
            if not parts:
                continue
            zz = z0 + sum(d for d, _ in parts)
            names = "; ".join(w for _, w in parts)
            print(line("**everything that moves it %s, together**: %s" % (word, names), join.db(feed.jack(zz)), e0))
            if sign > 0:                                                            # and the solver reading low: the built panel higher still
                print(line("the same, and the solver %.0f MHz low" % (SOLVER * 1e3), join.db(moved(feed.jack(zz), SOLVER)), e0))
        for both, alone in TOGETHER:
            if there(both % n) and all(there(q % n) for q in alone):
                zz = z0 + sum(join.patch(q % n, F) - base for q in alone)
                print(line("(%s and %s as a sum of the two alone: against the row solved together)" % tuple(q % n for q in alone), join.db(feed.jack(zz)), e0))
        # each sum again with the air set afterwards: the best that shims can make of it
        for sign, word in ((+1, "up"), (-1, "down")):
            parts = [d for nm, (d, way, what) in dz.items() if way == sign and "gap" not in nm]
            if not parts:
                continue
            for d_f, tag in ((0.0, ""), (SOLVER, ", and the solver %.0f MHz low" % (SOLVER * 1e3))) if sign > 0 else ((0.0, ""),):
                best = None
                for what, name in SHIMS:
                    if name and not there(name % n):
                        continue
                    zz = z0 + sum(parts) + (join.patch(name % n, F) - base if name else 0)
                    g = join.db(moved(feed.jack(zz), d_f))
                    w = -g[(F >= LO - 1e-9) & (F <= HI + 1e-9)].max()
                    BOTH.setdefault("everything but the air that moves it %s%s" % (word, tag), {}).setdefault(what, {})[n] = w
                    if best is None or w > best[0]:
                        best = (w, what, g)
                print(line("**everything but the air that moves it %s%s, then trimmed with %s**" % (word, tag, best[1]), best[2], e0))
        if missing:
            print("\nnot solved: " + ", ".join(missing))
    if BOTH:
        print("\n**One set of shims serves both jacks.** The worst return loss in the band, H / V, dB, for each sum and each setting of the air afterwards:\n")
        print("| | " + " | ".join(w for w, _ in SHIMS) + " | the best for both |\n|---|" + "---|" * (len(SHIMS) + 1))
        for k, v in BOTH.items():
            cells = ["%.1f / %.1f" % (v[w]["H"], v[w]["V"]) if w in v and len(v[w]) == 2 else "" for w, _ in SHIMS]
            ok = {w: min(q.values()) for w, q in v.items() if len(q) == 2}
            w = max(ok, key=ok.get) if ok else None
            print("| %s | " % k + " | ".join(cells) + " | %s |" % ("%s: %.1f dB" % (w, ok[w]) if w else ""))


def xband():
    """The trial panel at 10.0 to 10.5 GHz: the same sum with its own pieces (py_f, py_b: the feed; pz_whole: the panel; pzp: one patch)."""
    f = np.arange(9.2, 11.3001, 0.005)
    band = (f > 9.999) & (f < 10.501)
    print("| jack | patch board | the patch's curve moves by | worst return loss, 10.0 to 10.5 GHz | at 10, 10.25, 10.5 |\n|---|---|---|---|---|")
    for n in "HV":
        fd, r = join.Feed("py_f" + n, "py_b" + n, n, f), join.load("pz_whole_" + n)
        z0, b = fd.slots(join.at(r["s11"], r, f)), join.patch("pzp_%s_base" % n, f)
        for what, k in (("0.4 mm, air 1.7, as drawn", None), ("0.3 mm", "tp03"), ("0.3 mm, and the air set to 1.95", "tp03_g195"), ("0.5 mm", "tp05")):
            z = join.patch("pzp_%s_%s" % (n, k), f) if k else b
            m = (f > 9.6) & (f < 10.9)
            d = min((np.sum(abs(np.interp(f - q, f, b.real) + 1j * np.interp(f - q, f, b.imag) - z)[m] ** 2), q) for q in np.arange(-0.5, 0.501, 0.005))[1]
            g = join.db(fd.jack(z0 + z - b))
            print("| %s | %s | %+.0f MHz | %.1f dB | %s |" % (n, what, d * 1e3, -g[band].max(), ", ".join("%.1f" % -np.interp(q, f, g) for q in (10.0, 10.25, 10.5))))


if __name__ == "__main__":
    xband() if "x" in sys.argv[1:] else main()
