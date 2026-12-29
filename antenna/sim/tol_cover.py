#!/usr/bin/env python3
"""A feed line of the panel with printed plastic lying on it, or standing a little off it: impedance and wavelength from a 2D field solve of the
cross-section (sim/em_lib/xsec.py, as antenna/sim/lines.py uses it). COMPUTED. The plastic's permittivity is an ESTIMATE (printed PETG, 2.5 to 3.0).

    ~/.local/micromamba/envs/em/bin/python antenna/sim/tol_cover.py          a quarter of an hour on one thread

Why: the pod's arm (mech/pod.py, arm()) lies on the feed board's back over the V network's line down the left side. The 3D solve of it is
tol_solve.py feed NAME drive=2 arms=1; this is the same question for one line, and it can ask about a gap of 0.1 mm, which the 3D mesh cannot hold."""
import contextlib
import io
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "sim", "em_lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import xsec                                             # noqa: E402
import panel                                            # noqa: E402

P = panel.P
xsec.MATERIALS["ro"] = dict(er=P["er"], tand=P["tand"], f_ref=1e10)
F0 = P["f0"] * 1e9
BOARD = [("F.Cu", "cu", 0.035, "mask", "up"), ("d", "d", P["h"], "ro", None), ("B.Cu", "cu", 0.035, "mask", "down")]


def solve(w, er=None, gap=0.0, thick=4.0):
    """The line w wide, solder mask on it; over that `gap` mm of air and then `thick` mm of plastic of permittivity er (None: open air)."""
    xsec.MATERIALS["cover"] = dict(er=er or 1.0, tand=0.02 if er else 0.0, f_ref=1e10)
    stack = list(BOARD)
    span = ("F.Cu", "B.Cu")
    if er:
        stack = [("cover", "d", thick, "cover", None)] + ([("gap", "d", gap, "air", None)] if gap else []) + stack
        span = ("cover", "B.Cu")
    X = xsec.Section(mask=True, stack=stack, span=span)
    X.trace("F.Cu", -w / 2, w / 2, "S1")
    X.plane("B.Cu")
    with contextlib.redirect_stdout(io.StringIO()):
        return X.solve().at(F0)


def main():
    print("| line | over it | impedance | the wave on it | against the bare line |\n|---|---|---|---|---|", flush=True)
    for what, w in (("50 ohm, 1.12 mm", P["w50"]), ("V's narrow quarter wave, 0.80 mm", P["w71v"])):
        a = solve(w)
        lam = lambda r: 299.792458 / P["f0"] / np.sqrt(r["eeff"])                  # noqa: E731
        print("| %s | air | %.1f ohm | %.2f mm | |" % (what, a["z0"], lam(a)), flush=True)
        cases = [(2.8, 0.0), (2.5, 0.0), (3.0, 0.0), (2.8, 0.05), (2.8, 0.1), (2.8, 0.2), (2.8, 0.5), (2.8, 1.0), (2.8, 1.5)] if w == P["w50"] else [(2.8, 0.0), (2.8, 0.2)]
        for er, gap in cases:
            b = solve(w, er, gap)
            print("| | plastic of %.1f, %s | %.1f ohm | %.2f mm | %.1f %% slower, %.1f %% less impedance |" % (
                er, "on it" if not gap else "%.2f mm off it" % gap, b["z0"], lam(b), 100 * (np.sqrt(b["eeff"] / a["eeff"]) - 1), 100 * (1 - b["z0"] / a["z0"])), flush=True)


if __name__ == "__main__":
    main()
