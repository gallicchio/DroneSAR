#!/usr/bin/env python3
"""A straight piece of each of the feed's lines in 3D, on the panel's own kind of mesh: what impedance and wavelength does the solver give it?
A minute each: nice -n 19 ~/.local/micromamba/envs/em/bin/python antenna/sim/straight.py [w=1.12] [edge=0.15] [nz=3] [gnd=1]
Compare feed.py (formulas) and lines.py (2D, with copper's thickness and mask)."""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import feed                                             # noqa: E402
import panel                                            # noqa: E402
from solve_panel import Mesh                            # noqa: E402

C0 = 299.792458


def solve(w, edge, nz, length=70.0):
    from CSXCAD import ContinuousStructure
    from CSXCAD.SmoothMeshLines import SmoothMeshLines
    from openEMS import openEMS
    p = panel.P
    path = os.path.join(os.environ.get("EM_SCRATCH") or os.path.join(HERE, "out"), "straight_%g_%g_%d_%d" % (w, edge, nz, os.getpid()))
    shutil.rmtree(path, ignore_errors=True)
    fd = openEMS(EndCriteria=1e-4)
    fd.SetGaussExcite(5.7875e9, 2.5e9)
    fd.SetBoundaryCond(["PML_8", "PML_8", "MUR", "MUR", "MUR", "MUR"])
    cs = ContinuousStructure()
    fd.SetCSX(cs)
    g = cs.GetGrid()
    g.SetDeltaUnit(1e-3)
    Y = Mesh(edge)
    Y.edge(-w / 2, -1), Y.edge(w / 2, 1), Y.line(0.0)
    y = Y.fill(-6, 6, 0.6, 2.0, 10)
    x = np.arange(-length / 2, length / 2 + 0.01, 0.6)
    h = p["h"]
    z = SmoothMeshLines(np.array(sorted(set(np.linspace(0, h, nz + 1)) | {-10.0, 12.0})), 2.0, 1.4)
    for n, v in zip("xyz", (x, y, z)):
        g.AddLine(n, v)
    sub = cs.AddMaterial("sub", epsilon=p["er"])
    sub.AddBox([x[0], y[0], 0], [x[-1], y[-1], h], priority=1)
    m = cs.AddMetal("metal")
    m.AddBox([x[0], y[0], 0], [x[-1], y[-1], 0], priority=10)                        # the ground plane; the line lies on the other face
    port = [None, None]
    a, b = x[0], x[-1]
    port[0] = fd.AddMSLPort(1, m, [a, -w / 2, h], [0, w / 2, 0], "x", "z", excite=-1, FeedShift=12 * 0.6, MeasPlaneShift=length / 3, priority=20)
    port[1] = fd.AddMSLPort(2, m, [b, -w / 2, h], [0, w / 2, 0], "x", "z", MeasPlaneShift=length / 3, priority=20)
    os.makedirs(path)
    fd.Run(path, cleanup=True, verbose=0, numThreads=int(os.environ.get("EM_THREADS", "1")))
    f = np.array([5.65e9, 5.7875e9, 5.925e9])
    port[0].CalcPort(path, f)
    z0 = np.real(port[0].Z_ref) * np.ones(3)
    lam = 2 * np.pi / np.real(port[0].beta) * (1e3 if np.real(port[0].beta)[1] < 1e4 else 1)
    shutil.rmtree(path, ignore_errors=True)
    z1, gm = feed.gamma(w, p, 5.7875)
    print("%.2f mm, edge %.2f, %d cells through the board (%d x %d x %d): %.1f ohm, wavelength %.2f mm at 5.7875 GHz; the formulas: %.1f ohm, %.2f mm" % (
        w, edge, nz, len(x), len(y), len(z), z0[1], lam[1], z1, 2 * np.pi / gm.imag), flush=True)


if __name__ == "__main__":
    k = dict(a.split("=") for a in sys.argv[1:])
    for w in ([float(k["w"])] if "w" in k else [panel.P["w50"], panel.P["w35"], panel.P["w71"]]):
        solve(w, float(k.get("edge", 0.15)), int(k.get("nz", 3)))
