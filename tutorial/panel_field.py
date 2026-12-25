#!/usr/bin/env python3
"""The field in and round the antenna panel while it sends, kept in the whole volume: the pictures of the tutorial are drawn from it. COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    EM_THREADS=3 nice -n 19 $PY tutorial/panel_field.py H        the H jack driven (15 to 40 minutes), V: the other
    -> tutorial/build/panel_H.npz: E and H at 5787.5 MHz on the solver's own cells (z = 0 is the ground plane with the slots, the patches stand at about 3.1 mm),
       as peak phasors with exp(+j w t), for a wave of 1 W into the jack

The panel, the mesh and the ports are antenna/sim/solve_panel.py's: this file only adds two records to that solve and writes nothing into antenna/."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
os.makedirs(BUILD, exist_ok=True)
os.environ["EM_SCRATCH"] = os.path.join(BUILD, "em")
os.makedirs(os.environ["EM_SCRATCH"], exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "antenna", "sim"))
import numpy as np                                      # noqa: E402
import solve_panel as P                                 # noqa: E402

F = 5.7875e9
M = 5.0                                                 # mm round the panel: as the solver's own box


def main(which):
    P.OUT = os.path.join(BUILD, "em")                   # its results go here and not into antenna/
    old = P.build

    def build(mode, s, p):
        out = old(mode, s, p)
        csx, half, top = out[1], p["size"] / 2, p["gap"] + p["tp"]
        for name, kind in (("volE", 10), ("volH", 11)):
            d = csx.AddDump(name, dump_type=kind, file_type=1, frequency=[F], dump_mode=2, opt_resolution=[0.9, 0.9, 0.35])
            d.AddBox([-half - M, -half - M, -M - 11.0], [half + M, half + M, top + M])
        return out

    def fields(path, name, inc, f):
        import h5py
        a = (np.interp(F, f, inc.real) + 1j * np.interp(F, f, inc.imag)) / np.sqrt(50.0)
        keep = {}
        for k in "EH":
            with h5py.File(os.path.join(path, "vol%s.h5" % k), "r") as h:
                for ax in "xyz":
                    keep[ax] = np.array(h["Mesh"][ax]) * 1e3
                fd = h["FieldData/FD"]
                v = np.array(fd["f0"]) if "f0" in fd else np.array(fd["f0_real"]) + 1j * np.array(fd["f0_imag"])
            keep[k] = (v / a * np.sqrt(2.0)).astype(np.complex64)                       # |a|^2 / 2 is the power: this makes it 1 W
        np.savez(os.path.join(BUILD, "panel_%s.npz" % which), f=F, **keep)
        print("panel_%s.npz:" % which, {k: v.shape for k, v in keep.items()})

    P.build, P.fields = build, fields
    s, p = P.case(["drive=%d" % (1 + "HV".index(which)), "edge=0.1", "fine=0.9", "coarse_div=14", "slot_fine=0.35", "end=0.002"])      # as antenna/sim/results/p_q_*.json
    P.solve("whole", "tut_" + which, s, p)
    shutil.rmtree(os.path.join(BUILD, "em", "tut_" + which), ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1])
