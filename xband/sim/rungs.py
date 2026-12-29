#!/usr/bin/env python3
"""The coupon's four rungs solved whole, jack to jack, as the network analyzer will see them; then the jacks are taken out again (xband/measure/trl.py) and the line
that is left is held against the line that was put in. COMPUTED, NOT MEASURED. A rehearsal: it asks whether 10 mm of line are enough, whether the two jacks of the short rungs
talk to each other past the line, and whether the sum works on something that nobody made up to suit it.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/sim/rungs.py run THRU|LINE|LONG|REFLECT [gap=0.25 ...]     5 to 20 minutes each
    $PY xband/sim/rungs.py show                       the files for trl.py are written to xband/build/rehearsal, and what it makes of them

The dielectrics have the loss of the 2D solver's materials at 10 GHz (tan d 0.02, as a conductivity), the copper has none: so the loss to be found is the dielectrics' part, 0.0295 dB/mm of 0.0417
at 10 GHz. The mesh is launch.py's.
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import launch as LA                                                     # noqa: E402  (sets the paths)
from launch import C, LS, NPML, OUT, ROOT, TMP, YE, ZB0, ZB1, ZF0, ZF1, ZPL, ER, F_MAX      # noqa: E402

TAND, F_T = 0.02, 10.25e9
KEYS = {"THRU": "thru", "LINE": "line", "LONG": "long", "REFLECT": "open1"}


def run(name, kv):
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    J, p, fine = C.JACK, dict(C.P), float(kv.pop("fine", 0.05))
    p.update({k: float(v) for k, v in kv.items()})
    both = name != "REFLECT"
    L = 2 * C.HALF + (dict(C.RUNGS)[name] or 0.0)                       # the board's width at this rung
    sim = os.path.join(TMP, "rung_%s_%d" % (name, os.getpid()))
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(sim)
    F = openEMS(NrTS=200000, EndCriteria=1e-4 if name == "LONG" else 1e-5)
    F.SetGaussExcite(F_MAX / 2, F_MAX / 2, dc_free=True)
    F.SetBoundaryCond(["PML_%d" % NPML] * 6)
    G = ContinuousStructure()
    F.SetCSX(G)
    pec = G.AddMetal("PEC")
    zc, ro, ri = ZF1 + J["pin_d"] / 2, 0.42, J["pin_d"] / 2
    ends = [(0.0, 1)] + ([(L, -1)] if both else [])
    X0, X1 = -6.0, L + (6.0 if both else 4.0)
    Yb = 7.0                                                            # half a rung's width, 14 mm: the next rung's ground would go on, and here it ends
    kap = lambda m: 2 * np.pi * F_T * 8.854e-12 * ER[m] * TAND          # noqa: E731    S/m
    for k, (a, b, m) in enumerate(LS.SLABS):
        G.AddMaterial("d%d" % k, epsilon=ER[m], kappa=kap(m)).AddBox([0, -Yb, a], [L, Yb, b], priority=1)
    mask = G.AddMaterial("mask", epsilon=ER["mask"], kappa=kap("mask"))
    for a, b in ((ZB0, ZB1), (ZF0, ZF1)):
        mask.AddBox([0, -Yb, a], [L, Yb, b], priority=2)
    q = np.array(C.line(p, L if both else C.HALF, both)).T
    pec.AddLinPoly([list(q[0]), list(q[1])], norm_dir="z", elevation=ZF0, length=ZF1 - ZF0, priority=12)
    g, w, e = p["w"] / 2 + p["gap"], p["w"] / 2, p["edge"]
    for s in (-1, 1):
        a, b = sorted((s * g, s * (Yb - e)))
        pec.AddBox([e, a, ZF0], [L - e, b, ZF1], priority=10)
    if not both:
        pec.AddBox([C.HALF + p["gap"], -g, ZF0], [L - e, g, ZF1], priority=10)
    for l in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        pec.AddBox([e, -Yb + e, ZPL[l]], [L - e, Yb - e, ZPL[l]], priority=10)
    fx = C.fence(p, L, True)
    via = [(x, s * p["fence_y"]) for x in fx for s in (-1, 1)] + ([] if both else [(C.HALF + 0.95, 0.0)])
    via += C.stitch(L)
    for x, y in via:
        pec.AddCylinder([x, y, ZB0], [x, y, ZF1], radius=0.125, priority=20)
    for x, y, d, _ in C.holes(p, L, both):
        pec.AddCylinder([x, y, ZF1 - J["leg_len"]], [x, y, ZF1], radius=d / 2, priority=20)
    ptfe = G.AddMaterial("PTFE", epsilon=2.05)
    for x, s in ends:
        far = x - s * 6.0
        pec.AddCylinder([x - s * J["flange_t"], 0, zc], [x, 0, zc], radius=J["flange_d"] / 2, priority=30)
        for v in (-1, 1):
            a, b = sorted((v * J["slot"] / 2, v * 3.0))
            u = sorted((x, x + s * J["shelf_len"]))
            pec.AddBox([u[0], a, ZF1], [u[1], b, ZF1 + J["shelf_h"]], priority=30)
        ptfe.AddCylinder([far, 0, zc], [x, 0, zc], radius=ro, priority=35)
        pec.AddCylinder([far, 0, zc], [x + s * J["pin_len"], 0, zc], radius=ri, priority=57)
    # ---- mesh: launch.py's, and a line through every barrel: a barrel between two mesh lines is not there, and nothing says so (the first run had lost all of stitch())
    def keep(v, least):
        out = []
        for a in v:
            if all(abs(a - b) > least for b in out):
                out.append(a)
        return out
    t, u = fine / 3, fine * 2 / 3
    ys = [0.0]
    for s in (-1, 1):
        ys += [s * v for v in (w - t, w + u, g - u, g + t, ri, ro, ro + 0.15, J["slot"] / 2, p["fence_y"], J["leg_y"] - 0.57, J["leg_y"] + 0.57, 3.5, 6.0, 3.0, Yb - e, Yb, Yb + 4.0)]
    xs = [X0, X1] + ([] if both else [C.HALF - t, C.HALF + u, C.HALF + p["gap"], L - e, L])
    for x, s in ends:
        xs += [x + s * v for v in [-J["flange_t"], 0.0, p["start"], e, J["pin_len"], J["shelf_len"]] + [q + k * 0.57 for q in J["leg_x"] for k in (-1, 1)]]
    xs += [x for x in fx]
    zs = [ZB0, ZB1, ZF0, ZF1, zc, zc + ri, zc + ro, zc - ro, zc + ro + 0.15, ZF1 + J["shelf_h"], ZF1 + 5.0, ZB0 - 4.5] + [ZPL[l] for l in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu")]
    near = lambda v: any(-0.6 <= s * (v - x) <= 1.4 for x, s in ends) or (not both and abs(v - C.HALF) < 0.4)        # noqa: E731
    X = LS.grade(keep(xs, 0.05), lambda v: 0.12 if near(v) else 0.25, merge=0.3)
    Y = LS.grade(keep(ys, 0.55 * fine), lambda v: fine if abs(v) < 0.75 else (0.15 if abs(v) < 2 else 0.35), merge=0.3)
    Z = LS.grade(keep(zs, 0.03), lambda v: 0.055 if ZPL["In1.Cu"] - 0.02 <= v <= zc + 0.6 else (0.12 if ZB0 <= v <= ZF1 + 1 else 0.35), merge=0.3)
    xa, ya = np.array(X), np.array(Y)
    lost = [(round(x, 2), y) for x, y in via if not any(np.hypot(a - x, b - y) < 0.1251 for a in xa[abs(xa - x) < 0.1251] for b in ya[abs(ya - y) < 0.1251])]
    assert not lost, "%d of %d vias fall between the mesh lines: %s" % (len(lost), len(via), lost[:6])
    m = G.GetGrid()
    m.SetDeltaUnit(1e-3)
    for a, v in (("x", X), ("y", Y), ("z", Z)):
        m.SetLines(a, v)
    print("%s: %s = %.2f M cells, least %.3f %.3f %.3f" % (name, [len(X), len(Y), len(Z)], len(X) * len(Y) * len(Z) / 1e6, *[np.diff(v).min() for v in (X, Y, Z)]), flush=True)
    ports = {}
    for k, (x, s) in enumerate(ends, 1):                                # the plane that is read: 2.8 mm outside the board's edge, the same at every jack
        ports[k] = F.AddCoaxialPort(k, pec, None, [x - s * 6.0, 0, zc], [x - s * J["flange_t"], 0, zc], "x", ri, ro, ro + 0.35, excite=int(k == 1), FeedShift=2.4, MeasPlaneShift=3.2, priority=40)
    T = time.time()
    F.Run(sim, cleanup=True, numThreads=int(os.environ.get("EM_THREADS", "4")), verbose=0)
    f = np.arange(0.5e9, F_MAX + 1, 0.05e9)
    out = {}
    for k, prt in ports.items():
        prt.CalcPort(sim, f)
        out["u%d" % k], out["i%d" % k], out["z%d" % k] = np.array(prt.uf_tot), np.array(prt.if_tot), np.array(prt.Z_ref) * np.ones(len(f))
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, "rung_%s.npz" % name), f=f, info=json.dumps(dict(seconds=round(time.time() - T), fine=fine, L=L)), **out)
    print("%s: %d s" % (name, time.time() - T))


def show():
    sys.path.insert(0, os.path.join(ROOT, "xband", "measure"))
    import trl
    folder = os.path.join(ROOT, "xband", "build", "rehearsal")
    os.makedirs(folder, exist_ok=True)
    d = {n: np.load(os.path.join(OUT, "rung_%s.npz" % n)) for n in KEYS}
    f = d["THRU"]["f"]
    mid = (f > 4e9) & (f < 16e9)
    z = float(abs(np.median(np.real(d["THRU"]["u2"] / d["THRU"]["i2"])[mid])))      # the coax in this mesh: v over i of what runs out at the far end
    sg = np.sign(np.median(np.real(d["THRU"]["u2"] / d["THRU"]["i2"])[mid]))
    print("the coax in this mesh: %.1f ohm; every S below is to that" % z)
    for n, key in KEYS.items():
        q = d[n]
        a = q["u1"] + z * q["i1"]
        s11 = (q["u1"] - z * q["i1"]) / a
        if n == "REFLECT":
            trl.write(os.path.join(folder, "open1.s1p"), f / 1e9, s11)
            trl.write(os.path.join(folder, "open2.s1p"), f / 1e9, s11)
            continue
        s21 = (q["u2"] + sg * z * q["i2"]) / a
        trl.write(os.path.join(folder, key + ".s2p"), f / 1e9, np.array([[s11, s21], [s21, s11]]).transpose(2, 0, 1))      # a rung is the same from both ends
        k = np.argmin(abs(f - 10.25e9))
        print("%-5s at 10.25 GHz: return loss %.1f dB, through %.2f dB" % (n, -20 * np.log10(abs(s11[k])), 20 * np.log10(abs(s21[k]))))
    r = trl.solve(trl.read(folder))
    trl.report(r)
    np.savez_compressed(os.path.join(OUT, "rehearsal.npz"), f=r["f"], eeff=r["eeff"], db_mm=r["db_mm"], eeff_short=r["eeff_short"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"]:
        run(a[1], dict(q.split("=") for q in a[2:]))
    elif a == ["show"]:
        show()
    else:
        print(__doc__)
