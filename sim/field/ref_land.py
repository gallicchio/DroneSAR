#!/usr/bin/env python3
"""The harmonic filter's end land as its maker measured the filter on it, and as this board has it: two small models built alike.

    EM=~/.local/micromamba/envs/em/bin/python
    $EM sim/field/ref_land.py run pl137 [dry]          the maker's: PL-137 on TB-270, from the LFCN-6000+ data sheet's drawing
    $EM sim/field/ref_land.py run ours [m=0.15] [row=1] [dry]     this board's land, In1 open under it and m round it (m=none: as laid)
    $EM sim/field/ref_land.py show                     every case solved, side by side
    key=value more: drive=2 (the post on land 1; 1: the line, with no post on the lands: the land as an open end), er=3.48, nrts, fine=1

Why: the data sheet's figures of the filter hold the land it was measured on and no more. What that land was is on the data sheet (lower left,
"Demo Board MCL P/N: TB-270, Suggested PCB Layout (PL-137)"): coplanar line .038 wide with .013 gaps on Rogers RO4350B .020 thick, half-ounce copper,
the bottom a continuous ground plane, 8 plated holes of .015. The places of its copper are scaled from that drawing with the table of outline
dimensions beside it (G, H, K, L, P) and its own dimensions .098, .072, .021, .028, .024 and .019.

Both models: x along the filter (land 1 at -x, land 3 at +x), y across it, z up from the top copper's lower face. Lands 1.80 by 1.04 mm, 2.21 mm apart;
the two ground lands 0.61 by 1.245 mm at the sides of the middle, part of the top ground. A line leaves each land outward and ends in the absorber
(ports 1 and 4); a 50 ohm post stands from the middle of each land down to the first ground under it (ports 2 and 3), as the "plane" ports of
sim/field/stretches.py do. No loss. "ours" is this board made simple (straight lines, the ground vias that stand round FL2, nothing else of the
board), so that the one thing compared is the land; the board itself is the window `fl` of stretches.py.

Computed, not measured.
"""
import json
import os
import shutil
import sys
import time

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for d in ("head/gen", "sim/em_lib"):
    sys.path.insert(0, os.path.join(ROOT, d))
import em3d                                                             # noqa: E402
import launch_sma as LS                                                 # noqa: E402
sys.path.insert(0, HERE)
from fieldmodel import simple                                           # noqa: E402  (a shape as polygons without holes)

RAW = os.path.join(ROOT, "sim", "em_lib", "data", "em3d")
TMP = os.environ.get("EM_SCRATCH") or os.path.join(ROOT, "head", "build", "em")
UNIT, NPML, T_CU = 1e-3, 8, 0.035
IN = 25.4
LAND = (1.105, 2.145, 0.90)                                             # inner edge, outer edge, half width: H / 2, G / 2, P / 2 of the data sheet's table
GLAND = (0.305, 0.305, 1.55)                                            # the ground lands: half length along x (J / 2), from L / 2 to K / 2 in y
XW, YW, LINE_LEN, AIR = 4.6, 3.2, 0.6, 1.5


def case(name, m=None, row=False, er=None):
    """What differs between the two boards. slabs: (thickness, permittivity) from the top copper down to the floor; plane: depth of a ground plane
    between (In1) and the margin of its opening round each land, or None for no opening."""
    if name == "pl137":
        g = .013 * IN
        return dict(slabs=[(.020 * IN, er or 3.66)], plane=None, open=None, w=.038 * IN, gap=g,
                    clear=[(-.098 * IN, -(LAND[2] + g), -(LAND[0] - .019 * IN), LAND[2] + g)],      # round land 1: .098 from the middle outward, .019 inward
                    vias=[(0, s * (.019 + .024) * IN) for s in (1, -1)] + [(sx * .072 * IN, sy * (.019 + .024 + .028) * IN) for sx in (1, -1) for sy in (1, -1)]
                    + [(0, s * (.019 + .024 + .028 + .021) * IN) for s in (1, -1)], rv=.015 * IN / 2, mask=LS.ER["mask"])
    c = 0.25                                                            # this board's clearance from the pour to a line or a land
    laid = [(0, 1.105), (0, -1.105), (0.796, 2.211), (2.612, 0.665), (-0.076, 2.384), (2.65, -1.02)]      # the board's ground vias round FL2, in these coordinates
    return dict(slabs=[(LS.ZF0 - LS.ZPL["In1.Cu"], LS.ER["prepreg"]), (LS.ZPL["In1.Cu"] - LS.ZPL["In2.Cu"], LS.ER["core"])], plane=LS.ZF0 - LS.ZPL["In1.Cu"],
                open=m, w=0.32, gap=c, clear=[(-(LAND[1] + c), -(LAND[2] + c), -(LAND[0] - c), LAND[2] + c)],
                vias=laid + ([(0, 0), (0, 1.9), (0, -1.9)] if row else []), rv=0.125, mask=LS.ER["mask"])


def keep(v, lo, hi, rf):
    out = []
    for a in v:
        if lo + 0.02 < a < hi - 0.02 and all(abs(a - b) > 0.55 * rf for b in out):
            out.append(a)
    return out


def build(CSX, FDTD, C, drive, res):
    rf, rm, rr = res
    out = (NPML + 1) * rr + (rr - rf) / LS.GRADE_K + rr
    X0, X1, Y0, Y1 = -XW - out, XW + out, -YW - out, YW + out
    H = sum(t for t, _ in C["slabs"])
    zb, zt = -H, T_CU + AIR
    pec = CSX.AddMetal("PEC")
    z = 0.0
    for k, (t, e) in enumerate(C["slabs"]):
        CSX.AddMaterial("d%d" % k, epsilon=e).AddBox([X0, Y0, z - t], [X1, Y1, z], priority=1)
        z -= t
    CSX.AddMaterial("mask", epsilon=C["mask"]).AddBox([X0, Y0, 0], [X1, Y1, T_CU], priority=2)
    w, g = C["w"], C["gap"]
    lands = [box(-LAND[1], -LAND[2], -LAND[0], LAND[2]), box(LAND[0], -LAND[2], LAND[1], LAND[2])]
    lines = [box(X0, -w / 2, -LAND[1] + 0.01, w / 2), box(LAND[1] - 0.01, -w / 2, X1, w / 2)]
    round_lands = [box(*q) for q in C["clear"]] + [box(-q[2], q[1], -q[0], q[3]) for q in C["clear"]]
    clear = unary_union(round_lands + [box(X0 - 1, -w / 2 - g, -LAND[1], w / 2 + g), box(LAND[1], -w / 2 - g, X1 + 1, w / 2 + g)])
    ground = box(X0, Y0, X1, Y1).difference(clear)
    for geom, pr in ((unary_union(lands + lines), 12), (ground, 10)):
        for q in simple(geom):
            pts = np.array(q.exterior.coords)[:-1].T
            pec.AddLinPoly([list(pts[0]), list(pts[1])], norm_dir="z", elevation=0.0, length=T_CU, priority=pr)
    fx, fy = [], []
    t, u = rf / 6, rf * 5 / 6                                           # a mesh line a sixth of a step inside every copper edge, the next five sixths outside
    for a, b, c, d in [q.bounds for q in lands]:
        fx += [a + t, a - u, b - t, b + u]
        fy += [c + t, c - u, d - t, d + u]
    for a, b, c, d in [q.bounds for q in round_lands]:                  # the bare board round a land: copper begins outside it
        fx += [a - t, a + u, c + t, c - u]
        fy += [b - t, b + u, d + t, d - u]
    fy += [s * v for s in (1, -1) for v in (w / 2 - t, w / 2 + u, w / 2 + g - u, w / 2 + g + t)]
    if C["plane"]:
        plane = box(X0, Y0, X1, Y1)
        if C["open"] is not None:
            m = C["open"]
            hole = unary_union([box(s * LAND[0] - m, -LAND[2] - m, s * LAND[1] + m, LAND[2] + m) if s > 0 else box(-LAND[1] - m, -LAND[2] - m, -LAND[0] + m, LAND[2] + m)
                                for s in (1, -1)])
            plane = plane.difference(hole)
            a, b, c, d = hole.bounds
            # the opening's own edges come first in the list, so that they are kept and a neighbour nearer than half a step is dropped: left to fall
            # between two mesh lines an opening is solved up to 0.04 mm larger or smaller than it is drawn (found 2026-12-28: 0.05 and 0.10 gave one answer)
            fx = [-LAND[1] - m, -LAND[0] + m, LAND[0] - m, LAND[1] + m] + fx
            fy = [b, d] + fy
        for q in simple(plane):
            pts = np.array(q.exterior.coords)[:-1].T
            pec.AddPolygon([list(pts[0]), list(pts[1])], norm_dir="z", elevation=-C["plane"], priority=10)
    for x, y in C["vias"]:
        pec.AddCylinder([x, y, zb], [x, y, T_CU], radius=C["rv"], priority=40)
    posts = {2: (-(LAND[0] + LAND[1]) / 2, 0.0), 3: ((LAND[0] + LAND[1]) / 2, 0.0)}
    if drive != 1:
        for x, y in posts.values():
            fx += [x - 0.1, x + 0.1]
            fy += [y - 0.1, y + 0.1]

    def res_of(lo, hi, flo, fhi):
        return lambda v: rr if not lo <= v <= hi else (rf if flo - 0.15 <= v <= fhi + 0.15 else rm)
    xs = LS.grade(keep(fx, -XW, XW, rf) + [-XW, XW, X0, X1], res_of(-XW, XW, -2.7, 2.7), merge=0.4)
    ys = LS.grade(keep(fy, -YW, YW, rf) + [-YW, YW, Y0, Y1], res_of(-YW, YW, -1.45, 1.45), merge=0.4)
    zs, z = [zb, zt, 0.0, T_CU], 0.0
    steps = []
    for th, _ in C["slabs"]:
        steps.append((z - th, z, th / 4))
        z -= th
        zs.append(z)

    def zres(v):
        base = 0.07 if v <= T_CU + 0.35 else 0.25
        return min([base] + [s for a, b, s in steps if a - 1e-9 <= v <= b + 1e-9])
    zp = (NPML + 1) * 0.25 + (0.25 - 0.07) / LS.GRADE_K + 0.25
    zs = LS.grade(zs + [zt + zp], zres, merge=0.25)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(UNIT)
    for a, v in (("x", xs), ("y", ys), ("z", zs)):
        mesh.SetLines(a, v)
    zref = -(C["plane"] or H)                                           # the line's own ground: In1 on this board, the bottom on the maker's
    ports = {}
    for n, far, near in ((1, X0, -XW), (4, X1, XW)):
        c = near + (LINE_LEN if n == 1 else -LINE_LEN)
        prt = FDTD.AddMSLPort(n, pec, [far, -w / 2, 0.0], [c, w / 2, zref], "x", "z", excite=1 if n == drive else 0, FeedShift=abs(far - near) + 0.15,
                              MeasPlaneShift=abs(far - c), priority=50)
        for prop in prt.port_props:                                     # the strip is thick: the current probes span it
            if "_it" in prop.GetName():
                for prim in prop.GetAllPrimitives():
                    a, b = list(prim.GetStart()), list(prim.GetStop())
                    a[2], b[2] = 0.0, T_CU
                    prim.SetStart(a)
                    prim.SetStop(b)
        ports[n] = prt
    if drive != 1:
        for n, (x, y) in posts.items():
            under = -H if (C["plane"] is None or C["open"] is not None) else -C["plane"]      # the first ground under the land's middle
            ports[n] = FDTD.AddLumpedPort(n, 50.0, [x - 0.1, y - 0.1, 0.0], [x + 0.1, y + 0.1, under], "z", excite=1 if n == drive else 0, priority=50)
    info = dict(cells=len(xs) * len(ys) * len(zs), grid=[len(xs), len(ys), len(zs)], least=[round(float(min(np.diff(v))), 4) for v in (xs, ys, zs)],
                ratio=[round(LS.grade_check(v)[0], 2) for v in (xs, ys, zs)], height=round(H, 4), line=[round(w, 4), round(g, 4)],
                vias=[[round(float(v), 3) for v in q] for q in C["vias"]])
    return ports, info


def tag(name, kw):
    return "ref_" + name + "".join("_%s%s" % (k, kw[k]) for k in sorted(kw) if k not in ("nrts", "drive") and kw[k] not in (None, "", False))


def run(name, drive=2, dry=False, nrts=9500, f_max=12e9, fine=False, threads=6, **kw):
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    m = kw.get("m")
    C = case(name, None if m in (None, "none") else float(m), bool(kw.get("row")), float(kw["er"]) if kw.get("er") else None)
    key = tag(name, dict(kw, fine=fine or None))
    sim = os.path.join(TMP, "%s_p%d_%d" % (key, drive, os.getpid()))
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(sim)
    os.makedirs(RAW, exist_ok=True)
    FDTD = openEMS(NrTS=nrts, EndCriteria=3e-5)
    FDTD.SetGaussExcite(f_max / 2, f_max / 2, dc_free=True)
    FDTD.SetBoundaryCond(["PML_%d" % NPML] * 4 + ["PEC", "PML_%d" % NPML])
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    ports, info = build(CSX, FDTD, C, drive, (0.06, 0.10, 0.4) if fine else (0.09, 0.15, 0.4))
    if dry:
        CSX.Write2XML(os.path.join(sim, "geom.xml"))
        shutil.rmtree(sim, ignore_errors=True)
        return info
    t0 = time.time()
    FDTD.Run(sim, cleanup=True, numThreads=threads, verbose=0)
    f = np.arange(0.1e9, f_max + 1e6, 0.05e9)
    out = dict(f=f)
    for n, prt in ports.items():
        prt.CalcPort(sim, f)
        sg = -1 if n in (2, 3) else 1                                   # openEMS reads a lumped port from its stop to its start
        out["v%d" % n], out["i%d" % n] = sg * prt.uf_tot, sg * prt.if_tot
        out["z%d" % n] = np.array(50.0 if n in (2, 3) else prt.Z_ref, complex) * np.ones(len(f))
        if n in (1, 4):
            out["beta%d" % n] = np.real(np.array(prt.beta, complex)) * np.ones(len(f))
        if n == drive:
            tt = np.asarray(prt.u_data.ui_time[0])
    info.update(seconds=round(time.time() - t0), drive=drive, key=key, steps_ns=round(float(tt[-1]) * 1e9, 2))
    out["info"] = json.dumps(info)
    np.savez_compressed(os.path.join(RAW, "%s_p%d.npz" % (key, drive)), **out)
    shutil.rmtree(sim, ignore_errors=True)
    return info


def read(path):
    """One run's figures at 5.8 GHz (and round the filter at 11.6 GHz)."""
    d = dict(np.load(path))
    f, info = d["f"], json.loads(str(d["info"]))
    n = info["drive"]
    q, q2 = int(np.argmin(np.abs(f - 5.8e9))), int(np.argmin(np.abs(f - 11.6e9)))
    wave = lambda k, sgn: (d["v%d" % k] + sgn * d["z%d" % k] * d["i%d" % k]) / 2 / np.sqrt(d["z%d" % k])      # noqa: E731
    a0 = wave(n, 1)
    S = {k: wave(k, -1) / a0 for k in (1, 2, 3, 4) if "v%d" % k in d}
    r = dict(info=info, f=f, S=S)
    if n == 2:
        y = (1 - S[2]) / (1 + S[2]) / 50
        r.update(c=1e12 * y[q].imag / (2 * np.pi * f[q]), g=1e3 * y[q].real, rl=-20 * np.log10(abs(S[2][q])), s32=20 * np.log10(abs(S[3][q])),
                 s32h=20 * np.log10(abs(S[3][q2])), z_line=float(np.real(d["z1"][q])))
    else:                                                               # the land as an open end: the reflection carried from the port's plane to the land's outer edge
        dist = (XW - LINE_LEN - LAND[1]) * 1e-3
        g = S[1] * np.exp(2j * d["beta1"] * dist)
        z0 = np.real(d["z1"][q])
        y = (1 - g) / (1 + g) / z0
        r.update(c=1e12 * y[q].imag / (2 * np.pi * f[q]), g=1e3 * y[q].real, z_line=float(z0), mag=float(abs(g[q])))
    return r


def show():
    names = sorted(p for p in os.listdir(RAW) if p.startswith("ref_") and p.endswith(".npz"))
    print("5.8 GHz. Post: a 50 ohm post from the land's middle to the ground under it, both lines ended; the land with its line beside 50 ohm.")
    print("Open: no post; the line driven, its reflection carried to the land's outer edge: the land as a capacitance on the end of its own line.")
    for p in names:
        r = read(os.path.join(RAW, p))
        i = r["info"]
        if i["drive"] == 2:
            print("  %-34s post: %5.1f dB, %.3f pF beside %.1f mS; land to land %.1f dB (%.1f at 11.6 GHz); line %.1f ohm; %d cells, %d s, %.2f ns" % (
                p[4:-7], r["rl"], r["c"], r["g"], r["s32"], r["s32h"], r["z_line"], i["cells"], i["seconds"], i["steps_ns"]))
        else:
            print("  %-34s open: %.3f pF (%.2f mS, |refl| %.3f); line %.1f ohm; %d cells, %d s" % (p[4:-7], r["c"], r["g"], r["mag"], r["z_line"], i["cells"], i["seconds"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"]:
        kw = dict(q.split("=") for q in a[2:] if "=" in q)
        for k in ("drive", "nrts"):
            if k in kw:
                kw[k] = int(kw[k])
        if "fine" in kw:
            kw["fine"] = bool(int(kw["fine"]))
        if "row" in kw:
            kw["row"] = bool(int(kw["row"])) or None
        print(json.dumps(run(a[1], dry="dry" in a, threads=int(os.environ.get("EM_THREADS", "6")), **kw)))
    elif a[:1] == ["show"]:
        show()
    else:
        print(__doc__)
