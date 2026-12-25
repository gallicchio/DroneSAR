#!/usr/bin/env python3
"""The feed board's lines from a 2D field solve of their cross-section (sim/em_lib/xsec.py), with the copper's thickness, the solder mask
and the losses that the panel's 3D model leaves out: ~/.local/micromamba/envs/em/bin/python antenna/sim/lines.py  (several minutes on one thread).
Quasi-static: at 5.8 GHz on 0.5 mm the true permittivity is about 1.5 % higher (Kirschning and Jansen), the wavelength 0.7 % shorter."""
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

xsec.MATERIALS["ro"] = dict(er=panel.P["er"], tand=panel.P["tand"], f_ref=1e10)
STACK = [("F.Cu", "cu", 0.035, "mask", "up"), ("d", "d", panel.P["h"], "ro", None), ("B.Cu", "cu", 0.035, "mask", "down")]
F0 = panel.P["f0"] * 1e9


def solve(strips, mask, cop=0.0):
    """strips: (from, to, net) on the line's layer; the other layer is all ground."""
    X = xsec.Section(mask=mask, stack=STACK)
    for a, b, n in strips:
        X.trace("F.Cu", a, b, n)
    X.plane("B.Cu")
    with contextlib.redirect_stdout(io.StringIO()):
        return X.solve().at(F0)


def main():
    p = panel.P
    print("| line | solder mask | impedance | wavelength (quasi-static, less 0.7 %) | loss at 5.79 GHz: copper + dielectric |\n|---|---|---|---|---|")
    for what, w in (("50 ohm", p["w50"]), ("35.4 ohm", p["w35"]), ("70.7 ohm", p["w71"]), ("the stubs to ground", p["wdc"])):
        for m in (True, False):
            r = solve([(-w / 2, w / 2, "S1")], m)
            print("| %s, %.2f mm | %s | %.1f ohm | %.2f mm | %.3f + %.3f dB/cm |" % (what, w, "over it" if m else "none", r["z0"], 299.792458 / p["f0"] / np.sqrt(r["eeff"]) * 0.993,
                                                                                  10 * r["ac_db_mm"], 10 * r["ad_db_mm"]))
    w, g = p["wc"] / 2, p["gc"]
    for m in (True, False):
        r = solve([(-w, w, "S1"), (-2.9, -w - g, "GND"), (w + g, 2.9, "GND")], m)
        print("| the jack's coplanar line, %.2f mm, gaps %.2f mm | %s | %.1f ohm | %.2f mm | %.3f + %.3f dB/cm |" % (
            2 * w, g, "over it" if m else "none", r["z0"], 299.792458 / p["f0"] / np.sqrt(r["eeff"]) * 0.993, 10 * r["ac_db_mm"], 10 * r["ad_db_mm"]))


if __name__ == "__main__":
    main()
