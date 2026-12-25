#!/usr/bin/env python3
"""A split of the feed solved in 3D by itself: a 50 ohm line, the wide quarter wave, the bar that carries both halves away. How long must the
quarter wave be drawn? Twenty seconds each: nice -n 19 ~/.local/micromamba/envs/em/bin/python antenna/sim/split.py [q35=7.45,8.3,8.75,9.2] [edge=0.15]

Why: in a T the wide arm's line does not begin at the bar's middle but about 1.3 mm out, and a circuit that puts it at the middle draws the
transformer too short. Every port is a matched line (openEMS's microstrip port), whose own reflection is under -50 dB."""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import panel                                            # noqa: E402
from solve_panel import Mesh                            # noqa: E402


def solve(q35, edge, w35, arm=35.0, stem=50.0, nz=3):
    from CSXCAD import ContinuousStructure
    from CSXCAD.SmoothMeshLines import SmoothMeshLines
    from openEMS import openEMS
    p = panel.P
    h = p["h"]
    path = os.path.join(os.environ.get("EM_SCRATCH") or os.path.join(HERE, "out"), "split_%d" % os.getpid())
    shutil.rmtree(path, ignore_errors=True)
    fd = openEMS(EndCriteria=1e-4)
    fd.SetGaussExcite(5.7875e9, 2.5e9)
    fd.SetBoundaryCond(["PML_8", "PML_8", "MUR", "PML_8", "MUR", "MUR"])
    cs = ContinuousStructure()
    fd.SetCSX(cs)
    g = cs.GetGrid()
    g.SetDeltaUnit(1e-3)
    a, b = p["w50"] / 2, w35 / 2
    X, Y = Mesh(edge), Mesh(edge)
    X.edge(-b, -1), X.edge(b, 1), X.edge(-a, -1), X.edge(a, 1), X.line(0.0)
    Y.edge(-a, -1), Y.edge(a, 1), Y.line(0.0), Y.edge(q35, 1)
    x, y = X.fill(-arm, arm, 0.6, 0.6, 0.61), Y.fill(-8, stem, 0.6, 1.5, 0.61)
    z = SmoothMeshLines(np.array(sorted(set(np.linspace(0, h, nz + 1)) | {-10.0, 12.0})), 2.0, 1.4)
    for n, v in zip("xyz", (x, y, z)):
        g.AddLine(n, v)
    sub = cs.AddMaterial("sub", epsilon=p["er"])
    sub.AddBox([x[0], y[0], 0], [x[-1], y[-1], h], priority=1)
    m = cs.AddMetal("metal")
    m.AddBox([x[0], y[0], 0], [x[-1], y[-1], 0], priority=10)
    m.AddBox([-15, -a, h], [15, a, h], priority=10)
    m.AddBox([-b, 0, h], [b, q35, h], priority=10)
    m.AddBox([-a, q35, h], [a, stem - 20, h], priority=10)
    po = [fd.AddMSLPort(1, m, [-a, y[-1], h], [a, 16, 0], "y", "z", excite=-1, FeedShift=9, MeasPlaneShift=20, priority=20),
          fd.AddMSLPort(2, m, [x[0], -a, h], [-10, a, 0], "x", "z", MeasPlaneShift=14, priority=20),
          fd.AddMSLPort(3, m, [x[-1], -a, h], [10, a, 0], "x", "z", MeasPlaneShift=14, priority=20)]
    os.makedirs(path)
    fd.Run(path, cleanup=True, verbose=0, numThreads=int(os.environ.get("EM_THREADS", "1")))
    f = np.linspace(5.4e9, 6.2e9, 9)
    for q in po:
        q.CalcPort(path, f)
    s = 20 * np.log10(np.abs(po[0].uf_ref / po[0].uf_inc))
    shutil.rmtree(path, ignore_errors=True)
    print("quarter wave drawn %.2f mm long, %.2f wide (edge %.2f): return loss %s dB at 5.4, 5.6, 5.8, 6.0, 6.2 GHz" % (
        q35, w35, edge, " ".join("%.1f" % -v for v in s[::2])), flush=True)


if __name__ == "__main__":
    k = dict(a.split("=") for a in sys.argv[1:])
    for q in (k.get("q35") or "7.45,8.3,8.75,9.2").split(","):
        for w in (k.get("w35") or "%g" % panel.P["w35"]).split(","):
            solve(float(q), float(k.get("edge", 0.15)), float(w))
