#!/usr/bin/env python3
"""How far off is the solver? A published antenna of the panel's own kind, built and measured by others, solved with the panel's mesher. COMPUTED against MEASURED.
    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/anchor.py run NAME drive=1|2 mesh=1|2|3      an hour and more on the finest; EM_THREADS
    nice -n 19 $PY antenna/sim/anchor.py dry NAME mesh=3                    the mesh only
    $PY antenna/sim/anchor.py show [NAME ...]                               dip and -10 dB edges beside the measured ones
    $PY antenna/sim/anchor.py mesh CASE1 CASE2 CASE3                        one antenna on three meshes: how far each is shifted, and what they point to

The antenna: "Design of dual polarized wideband microstrip antennas", master's thesis, Middle East Technical University, June 2010, 77 pages
(open.metu.edu.tr, handle 11511/19698): one square patch under a thin laminate, 14 mm of foam, two H-shaped slots in a "T", two lines behind. So the same thing as here at
1.79 GHz. Layers from its figure 3-34, sizes from its table 3-3, results from its figures 4-5 and 4-6, all read in the document.
WHAT IS NOT CERTAIN: its text says that the sizes were tuned again for the 100 mm board before it was made, and lists no second table. If they changed, this compares with a sister."""
import json
import os
import shutil
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import panel as gen                                     # noqa: E402
import solve_panel as P                                 # noqa: E402

T = dict(f0=1.79, er=3.38, h=0.51, tand=0.0027, er_p=3.38, tp=0.51, tand_p=0.0027, gap=14.0, er_gap=1.025, size=100.0, L=50.0, Ly=50.0, w50=1.181,
         slot1=(12.0, 0.5, 22.0, 1.0, 12.0, 7.0), slot2=(17.0, 0.5, 17.0, 1.0, 6.0, 7.0))      # bar's length and width, legs' length and width, from the patch's middle, stub
# measured (figures 4-5 and 4-6, read off the plots to about 3 MHz): dip, -10 dB from, to
MEASURED = {1: (1.790, 1.757, 1.820), 2: (1.790, 1.757, 1.820)}
THEIRS = {1: 1.795, 2: 1.799}                           # their own simulation's dips
# the panel's three meshes, scaled by the slots' widths (0.5 for 0.8 mm) at the edges and by the wavelength elsewhere
MESH = {1: dict(edge=0.0625, slot_fine=0.9, fine=2.7, coarse_div=14, nz=3, ngap=6), 2: dict(edge=0.045, slot_fine=0.65, fine=1.9, coarse_div=18, nz=4, ngap=8),
        3: dict(edge=0.031, slot_fine=0.45, fine=1.35, coarse_div=24, nz=6, ngap=12)}


def bone(cx, cy, along_y, bar, bw, leg, lw):
    """bar: between the legs' inner sides, as the thesis's figure 3-35 measures it"""
    from shapely.affinity import rotate
    from shapely.ops import unary_union
    b = bar / 2
    q = unary_union([gen.rect(-b - lw / 2, -bw / 2, b + lw / 2, bw / 2), gen.rect(-b - lw, -leg / 2, -b, leg / 2), gen.rect(b, -leg / 2, b + lw, leg / 2)])
    from shapely.affinity import translate
    return translate(rotate(q, 90, origin=(0, 0)) if along_y else q, cx, cy)


def thesis(p):
    """Turned over top to bottom against its figure, so that both lines come as the panel's do: port 1 from the left, port 2 from above."""
    b1, w1, l1, t1, y1, s1 = T["slot1"]
    b2, w2, l2, t2, y2, s2 = T["slot2"]
    e = p["size"] / 2 - 1.0
    H, V = gen.seg((-e, -y1), (s1, -y1), p["w50"]), gen.seg((0.0, y2 - s2), (0.0, e), p["w50"])
    g = gen.geometry(gen.P)
    g.update(patches=[gen.rect(-25, -25, 25, 25)], slots=[bone(0, -y1, True, b1, w1, l1, t1), bone(0, y2, False, b2, w2, l2, t2)], back={"H": H, "V": V},
             jacks={}, dc_ends={}, sig_vias=[], gnd_vias=[], holes=[], posts=[], back_gnd=[], cpw=[], ends=[])
    g = P.shifted(g, 0.0, 0.0)
    g["single"] = [("H", -e, -y1, e), ("V", 0.0, e, e - y2)]
    return g


def solve(name, drive, mesh, dry):
    P.lone = thesis
    s = dict(P.S, drive=drive, fspan=0.8, air=45.0, end=2e-3, **MESH[mesh])
    p = dict(gen.P, **{k: v for k, v in T.items() if k in gen.P})
    fdtd, csx, ports, _, _, (x, y, z), moved = P.build("patch", s, p)
    csx.AddMaterial("foam", epsilon=T["er_gap"]).AddBox([-50, -50, 0], [50, 50, T["gap"]], priority=0)
    cells = len(x) * len(y) * len(z)
    print("%s: %d x %d x %d = %.2f M cells; smallest steps %.3f, %.3f, %.3f mm; edges without lines of their own: x %s y %s" % (
        name, len(x), len(y), len(z), cells / 1e6, np.diff(x).min(), np.diff(y).min(), np.diff(z).min(), sorted(moved[0]), sorted(moved[1])), flush=True)
    if dry:
        return
    path = os.path.join(P.TMP, name)
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    t0 = time.time()
    fdtd.Run(path, cleanup=True, verbose=1, numThreads=int(os.environ.get("EM_THREADS", "1")))
    f = np.linspace(1.4e9, 2.2e9, 401)
    d, o = ports["HV"[drive - 1]], ports["HV"[2 - drive]]
    d.CalcPort(path, f), o.CalcPort(path, f)
    cj = lambda v: [[float(a.real), float(a.imag)] for a in v]                    # noqa: E731
    json.dump(dict(name=name, mode="anchor", s=s, p=p, cells=cells, seconds=round(time.time() - t0), f=f.tolist(), s11=cj(d.uf_ref / d.uf_inc),
                   s21=cj(o.uf_ref / d.uf_inc), way=d.way), open(os.path.join(P.OUT, name + ".json"), "w"))
    shutil.rmtree(path, ignore_errors=True)
    show([name])


def load(n):
    r = json.load(open(os.path.join(P.OUT, n + ".json")))
    return r, np.array(r["f"]) / 1e9, np.array([complex(*q) for q in r["s11"]])


def show(names):
    for n in names or sorted(q[:-5] for q in os.listdir(P.OUT) if q.startswith("anchor_") and q.endswith(".json")):
        r, f, s = load(n)
        db, d = 20 * np.log10(np.abs(s)), int(r["s"]["drive"])
        k = int(np.argmin(db))
        lo, hi = [next((f[i] for i in rng if db[i] > -10), float("nan")) for rng in (range(k, -1, -1), range(k, len(f)))]
        m = MEASURED[d]
        print("%s, port %d (%.1f M cells, %d s): dip at %.3f GHz, %.0f dB; -10 dB from %.3f to %.3f. Measured %.3f; %.3f to %.3f. The solver's dip is %+.1f %%, its -10 dB middle %+.1f %%"
              % (n, d, r["cells"] / 1e6, r["seconds"], f[k], db[k], lo, hi, *m, 100 * (f[k] / m[0] - 1), 100 * ((lo + hi) / (m[1] + m[2]) - 1)))


def mesh(names):
    """Each case's reflection laid over the finest one's by moving it in frequency: a resonance moved by the mesh moves the whole curve."""
    R = [load(n) for n in names]
    r3, f3, s3 = R[-1]
    f0 = r3["p"]["f0"]
    f = np.linspace(0.95 * f0, 1.05 * f0, 121)
    at = lambda f1, s, q: np.interp(q, f1, s.real) + 1j * np.interp(q, f1, s.imag)      # noqa: E731
    ks = np.arange(0.95, 1.05001, 0.0005)
    out = []
    for n, (r, f1, s) in zip(names, R):
        err = [np.sqrt(np.mean(np.abs(at(f1, s, f * k) - at(f3, s3, f)) ** 2)) for k in ks]
        i = int(np.argmin(err))
        out.append(1000 * f0 * (ks[i] - 1))
        print("%-12s edge cells %.3f mm, %.1f M cells: its curve lies %+.0f MHz from the finest one's (what is left over: %.3f)" % (n, r["s"]["edge"], r["cells"] / 1e6, out[-1], err[i]))
    h = [r["s"]["edge"] for r, _, _ in R]
    for order in (1, 2):
        a = np.polyfit([v ** order for v in h], out, 1)
        print("  as the cells go to nothing, the error taken as their size to the power %d: %+.0f MHz from the finest (%+.1f %%)" % (order, a[1], a[1] / 10 / f0))


def main(argv):
    if not argv or argv[0] == "show":
        return show(argv[1:])
    if argv[0] == "mesh":
        return mesh(argv[1:])
    k = dict(a.split("=") for a in argv[2:])
    solve(argv[1], int(k.get("drive", 1)), int(k.get("mesh", 1)), argv[0] == "dry")


if __name__ == "__main__":
    main(sys.argv[1:])
