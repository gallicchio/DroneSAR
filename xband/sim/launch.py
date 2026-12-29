#!/usr/bin/env python3
"""The coupon's launch in 3D (openEMS): Amphenol 901-10510-2 on the head's six layers, from its coax to the 50 ohm line. COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/sim/launch.py run NAME [key=value ...]     some minutes; keys: those of coupon.P (relief=0.8,0.6), fine=0.05 (the finest step), pin=0.76 (its length)
    $PY xband/sim/launch.py show [NAME ...]              the launch's own reflection, 1 to 18 GHz

The jack is the maker's drawing: a flange, two shelves lying on the top ground with 1.27 mm between them, four legs through plated holes, a pin of 0.25 mm on the
line. Its inside is taken as plain PTFE coax of 50 ohm (0.25 in 0.84 mm); what the step to the SMA's own size behind it does is the maker's (VSWR 1.26 at most
at 10.5 GHz by the drawing). The copper and the dielectrics have no loss here. The line is driven, the coax ends in the absorber; each side's reference is its
own impedance as the mesh has it, so what is left is the launch.
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for d in ("xband/gen", "head/gen", "sim/em_lib"):
    sys.path.insert(0, os.path.join(ROOT, d))
import coupon as C                                                      # noqa: E402
import launch_sma as LS                                                 # noqa: E402

OUT = os.path.join(HERE, "results")
TMP = os.environ.get("EM_SCRATCH") or os.path.join(ROOT, "xband", "build", "em")
NPML = 8
ZF0, ZF1, ZB0, ZB1, ZPL, ER = LS.ZF0, LS.ZF1, LS.ZB0, LS.ZB1, LS.ZPL, LS.ER
XE, YE, F_MAX = 11.0, 4.6, 20e9                                         # the model's end along the line, its half width


def run(name, kv):
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    p, fine, pin = dict(C.P), 0.05, C.JACK["pin_len"]
    for k, v in kv.items():
        if k == "fine":
            fine = float(v)
        elif k == "pin":
            pin = float(v)
        else:
            assert k in p, k
            p[k] = tuple(float(q) for q in v.split(",")) if "," in v else float(v)
    J = C.JACK
    sim = os.path.join(TMP, "%s_%d" % (name, os.getpid()))
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(sim)
    os.makedirs(OUT, exist_ok=True)
    F = openEMS(NrTS=120000, EndCriteria=1e-4)
    F.SetGaussExcite(F_MAX / 2, F_MAX / 2, dc_free=True)
    F.SetBoundaryCond(["PML_%d" % NPML] * 6)
    G = ContinuousStructure()
    F.SetCSX(G)
    pec = G.AddMetal("PEC")
    zc, ro, ri = ZF1 + J["pin_d"] / 2, 0.42, J["pin_d"] / 2             # the pin lies on the line
    x0, x1 = -6.0, XE + 2.5                                             # coax this far out; the line runs on into the absorber
    for k, (a, b, m) in enumerate(LS.SLABS):
        G.AddMaterial("d%d" % k, epsilon=ER[m]).AddBox([0, -YE - 3, a], [x1, YE + 3, b], priority=1)
    mask = G.AddMaterial("mask", epsilon=ER["mask"])
    mask.AddBox([0, -YE - 3, ZB0], [x1, YE + 3, ZB1], priority=2)
    mask.AddBox([0, -YE - 3, ZF0], [x1, YE + 3, ZF1], priority=2)       # in the gaps beside the line; none on top (the launch's part of it is bare anyway)
    # ---- copper
    q = np.array(C.line(p, x1, False)).T
    pec.AddLinPoly([list(q[0]), list(q[1])], norm_dir="z", elevation=ZF0, length=ZF1 - ZF0, priority=12)
    g = p["w"] / 2 + p["gap"]
    for s in (-1, 1):
        a, b = sorted((s * g, s * (YE + 3)))
        pec.AddBox([p["edge"], a, ZF0], [x1, b, ZF1], priority=10)
    rl, rw = p["relief"]
    for l in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        z = ZPL[l]
        if l == "In1.Cu" and rl > p["edge"]:
            for s in (-1, 1):
                a, b = sorted((s * rw / 2, s * (YE + 3)))
                pec.AddBox([p["edge"], a, z], [rl, b, z], priority=10)
            pec.AddBox([rl, -YE - 3, z], [x1, YE + 3, z], priority=10)
        else:
            pec.AddBox([p["edge"], -YE - 3, z], [x1, YE + 3, z], priority=10)
    for x in C.fence(p, x1, False):
        for s in (-1, 1):
            pec.AddCylinder([x, s * p["fence_y"], ZB0], [x, s * p["fence_y"], ZF1], radius=0.125, priority=20)
    for x, y, d, _ in C.holes(p, x1, False):
        pec.AddCylinder([x, y, ZF1 - J["leg_len"]], [x, y, ZF1], radius=d / 2, priority=20)     # the leg and the solder round it
    # ---- the jack
    fl = pec
    fl.AddCylinder([-J["flange_t"], 0, zc], [0, 0, zc], radius=J["flange_d"] / 2, priority=30)
    for s in (-1, 1):
        a, b = sorted((s * J["slot"] / 2, s * 3.0))
        pec.AddBox([0, a, ZF1], [J["shelf_len"], b, ZF1 + J["shelf_h"]], priority=30)
    G.AddMaterial("PTFE", epsilon=2.05).AddCylinder([x0, 0, zc], [0, 0, zc], radius=ro, priority=35)
    pec.AddCylinder([x0, 0, zc], [pin, 0, zc], radius=ri, priority=57)
    # ---- mesh
    t, u = fine / 3, fine * 2 / 3
    w = p["w"] / 2
    ys = [0.0]
    for s in (-1, 1):
        ys += [s * v for v in (w - t, w + u, g - u, g + t, ri, ro, ro + 0.15, J["slot"] / 2, p["fence_y"], J["leg_y"] - 0.57, J["leg_y"] + 0.57, 3.0, YE, YE + 3)]
    if rl and rw > 0:
        ys += [rw / 2, -rw / 2]
    if p["neck"][0]:
        ys += [p["neck"][1] / 2, -p["neck"][1] / 2]
    xs = [x0, -J["flange_t"], 0.0, p["start"], p["edge"], pin, J["shelf_len"], XE, x1] + [v + k * 0.125 for v in C.fence(p, 6.0, False) for k in (-1, 1)] + [v + k * 0.57 for v in J["leg_x"] for k in (-1, 1)]
    if rl:
        xs.append(rl)
    if p["neck"][0]:
        xs += [p["neck"][0], p["neck"][0] + 0.15]
    zs = [ZB0, ZB1, ZF0, ZF1, zc, zc + ri, zc + ro, zc - ro, zc + ro + 0.15, ZF1 + J["shelf_h"], ZF1 + 4.5, ZB0 - 4.0] + [ZPL[l] for l in ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu")]
    def keep(v, least):                                                 # the first of two that are closer than this
        out = []
        for a in v:
            if all(abs(a - b) > least for b in out):
                out.append(a)
        return out
    ys, zs = keep(ys, 0.55 * fine), keep(zs, 0.03)
    X = LS.grade(xs, lambda v: 0.12 if -0.6 <= v <= 1.4 else 0.25, merge=0.3)
    Y = LS.grade(ys, lambda v: fine if abs(v) < 0.75 else (0.15 if abs(v) < 2 else 0.35), merge=0.3)
    Z = LS.grade(zs, lambda v: 0.055 if ZPL["In1.Cu"] - 0.02 <= v <= zc + 0.6 else (0.12 if ZB0 <= v <= ZF1 + 1 else 0.35), merge=0.3)
    m = G.GetGrid()
    m.SetDeltaUnit(1e-3)
    for a, v in (("x", X), ("y", Y), ("z", Z)):
        m.SetLines(a, v)
    cells = len(X) * len(Y) * len(Z)
    # ---- ports: 1 the coax, 2 the line, driven
    ports = {1: F.AddCoaxialPort(1, pec, None, [x0, 0, zc], [-J["flange_t"], 0, zc], "x", ri, ro, ro + 0.35, excite=0, MeasPlaneShift=3.2, priority=40)}
    ports[2] = F.AddMSLPort(2, pec, [x1, -w, ZF0], [XE - 2.0, w, ZPL["In1.Cu"]], "x", "z", excite=1, FeedShift=2.6, MeasPlaneShift=x1 - XE + 1.0, priority=50)
    for prop in ports[2].port_props:                                    # the strip is thick: the current probes span it
        if "_it" in prop.GetName():
            for prim in prop.GetAllPrimitives():
                a, b = list(prim.GetStart()), list(prim.GetStop())
                a[2], b[2] = ZF0, ZF1
                prim.SetStart(a)
                prim.SetStop(b)
    print("%s: %s = %.2f M cells, least %.3f %.3f %.3f" % (name, [len(X), len(Y), len(Z)], cells / 1e6, *[np.diff(v).min() for v in (X, Y, Z)]), flush=True)
    if "dry" in sys.argv:
        G.Write2XML(os.path.join(TMP, name + ".xml"))
        shutil.rmtree(sim, ignore_errors=True)
        return
    T = time.time()
    F.Run(sim, cleanup=True, numThreads=int(os.environ.get("EM_THREADS", "4")), verbose=0)
    f = np.arange(0.5e9, F_MAX + 1, 0.05e9)
    r = {}
    for k, prt in ports.items():
        prt.CalcPort(sim, f)
        r[k] = (np.array(prt.uf_tot), np.array(prt.if_tot), np.array(prt.Z_ref) * np.ones(len(f)))
    shutil.rmtree(sim, ignore_errors=True)
    mid = (f > 4e9) & (f < 16e9)
    z2 = float(np.median(np.real(r[2][2])[mid]))
    # what runs out through the coax meets the absorber: v over i there is the coax's impedance in this mesh
    z1 = float(abs(np.median(np.real(r[1][0] / r[1][1])[mid])))
    a = (r[2][0] + z2 * r[2][1]) / 2 / np.sqrt(z2)
    s22 = (r[2][0] - z2 * r[2][1]) / 2 / np.sqrt(z2) / a
    sg = np.sign(np.median(np.real(r[1][0] / r[1][1])[mid]))
    s12 = (r[1][0] + sg * z1 * r[1][1]) / 2 / np.sqrt(z1) / a
    np.savez_compressed(os.path.join(OUT, name + ".npz"), f=f, s22=s22, s12=s12,
                        info=json.dumps(dict(p=p, fine=fine, pin=pin, z_line=z2, z_coax=z1, cells=cells, seconds=round(time.time() - T))))
    show([name])


def show(names):
    names = names or sorted(n[:-4] for n in os.listdir(OUT) if n.endswith(".npz"))
    print("%-14s return loss in dB at 2, 6, 8, 10, 10.25, 10.5, 12, 15, 18 GHz          worst 10-10.5   power out/in  line, coax ohm" % "")
    for n in names:
        d = np.load(os.path.join(OUT, n + ".npz"))
        i, f = json.loads(str(d["info"])), d["f"] / 1e9
        rl = -20 * np.log10(abs(d["s22"]))
        tot = abs(d["s22"]) ** 2 + abs(d["s12"]) ** 2
        b = (f > 9.99) & (f < 10.51)
        print("%-14s %s   %5.1f          %.3f        %.1f, %.1f   %s" % (n, " ".join("%6.1f" % np.interp(q, f, rl) for q in (2, 6, 8, 10, 10.25, 10.5, 12, 15, 18)), rl[b].min(), np.interp(10.25, f, tot),
              i["z_line"], i["z_coax"], " ".join("%s=%s" % (k, v) for k, v in i["p"].items() if v != json.loads(json.dumps(C.P[k]))) + (" fine=%g" % i["fine"] if i["fine"] != 0.05 else "") + (" pin=%g" % i["pin"] if i["pin"] != 0.76 else "")))


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if q != "dry"]
    if a[:1] == ["run"]:
        run(a[1], dict(q.split("=", 1) for q in a[2:]))
    elif a[:1] == ["show"]:
        show(a[1:])
    else:
        print(__doc__)
