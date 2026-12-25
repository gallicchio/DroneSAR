#!/usr/bin/env python3
"""How far off is the solver? A published antenna of the panel's own kind, built and measured by others, solved with the panel's mesher. COMPUTED against MEASURED.
    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/anchor.py run NAME ant=ss|x|xh drive=1|2 mesh=1|2|3 [size=value ...]     5 to 60 min; EM_THREADS
    nice -n 19 $PY antenna/sim/anchor.py dry NAME ant=ss mesh=3             the mesh only
    $PY antenna/sim/anchor.py show [NAME ...]                               the dips beside the measured ones
    $PY antenna/sim/anchor.py mesh CASE ... LAST                            how far each case's curve lies from the last one's in frequency; of three meshes, what they point to

  ss   P. L. Sullivan and D. H. Schaubert, "Analysis of an aperture coupled microstrip antenna", report RADC-TR-85-274, 1985 (ADA165283, approved for public release; read in the
       Internet Archive's copy). THE ANCHOR: every size, the laminate (Oak 601, 2.54 nominal, 1.6 mm measured) and the measured impedance at the slot's own middle are on one page, 39,
       figure 3.1. One slot, one patch 40 x 30 mm on its laminate, 2.21 GHz. A 1 % error in its 2.54 would move it about 0.5 % (an estimate).
A SECOND THAT DOES NOT COME OUT: a master's thesis of the Middle East Technical University, a square patch under a thin laminate, on foam, over two H-shaped slots with a line each
behind: the panel's own construction, at 9 to 10 GHz.
  x    "Analysis of dual-polarized aperture-coupled microstrip antennas with H-shaped slots and equivalent circuit modeling of H-shaped slots", July 2012
       (etd.lib.metu.edu.tr, upload 12614527; read in the Internet Archive's copy). Layers: section 3.2 and table 3.3; sizes: table 3.4, "the antenna with the optimized
       parameter values is fabricated" (chapter 4); measured: figure 4.4. Table 3.4 does not repeat the patch, 9.9 mm in table 3.3; the photograph, figure 4.1, agrees to 5 %.
       Its measured curves carry a bad connector (they say so and tune it away with stubs), so the depth between the two dips means little, their places more."""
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
import feed                                             # noqa: E402
import panel as gen                                     # noqa: E402
import solve_panel as P                                 # noqa: E402

# slots: bar's length between the legs, bar's width, legs' length, legs' width, the slot's middle from the patch's (x, y), the line's stub past that middle
# measured: per port, the dips in GHz (the plots read to about 0.3 %); theirs: their own simulation's (CST)
ANT = {
    # port 1 only; along x is the resonant side. The patch lies on top of its laminate, bare
    "ss": dict(T=dict(f0=2.21, er=2.54, h=1.6, tand=0.002, er_p=1.0, tp=0.8, tand_p=0.0, gap=1.6, size=110.0, L=40.0, Ly=30.0, w50=4.42), er_gap=2.54, tand_gap=0.002, fspan=0.7, air=32.0,
               s1=(11.2, 1.55, 0, 1.55, 0.0, 0.0, 20.0), s2=None, k=2.2, slot=1.9, band=(2.0, 2.4), measured={1: ()}, theirs={1: ()}),
    "x": dict(T=dict(f0=9.4, er=3.55, h=0.508, tand=0.0027, er_p=3.55, tp=0.508, tand_p=0.0027, gap=2.5, size=50.0, L=9.9, Ly=9.9, w50=1.1), er_gap=1.025, fspan=2.6, air=12.0,
              s1=(4.15, 0.6, 3.5, 0.65, -2.5, 0.0, 1.4), s2=(3.15, 1.1, 6.0, 0.4, 2.5, 0.0, 1.3), k=0.55, slot=0.8, band=(7.5, 11.5),
              measured={1: (8.55, 9.87), 2: (8.57, 9.91)}, theirs={1: (8.68, 9.93), 2: (8.91, 10.13)}),
    # two steps on that thesis's way to it, one slot in the middle, only simulated there (CST): is a size here read as they meant it? Figures 3.32, 3.33 (the slot with the long bar); table 3.3
    "xh": dict(T=dict(f0=9.4, er=3.55, h=0.508, tand=0.0027, er_p=3.55, tp=0.508, tand_p=0.0027, gap=2.5, size=50.0, L=9.9, Ly=9.9, w50=1.1), er_gap=1.025, fspan=2.6, air=12.0,
               s1=(4.3, 0.6, 3.2, 0.6, 0.0, 0.0, 1.5), s2=None, k=0.55, slot=0.8, band=(7.5, 11.5), measured={1: ()}, theirs={1: (9.0, 10.3)}),
}
# the panel's three meshes. At edges and in the slots by the slots' widths (k, slot: against the panel's), elsewhere by the wavelength
MESH = {1: dict(edge=0.10, slot_fine=0.35, fine=0.90, coarse_div=14, nz=3, ngap=6), 2: dict(edge=0.071, slot_fine=0.25, fine=0.65, coarse_div=18, nz=4, ngap=8),
        3: dict(edge=0.045, slot_fine=0.175, fine=0.45, coarse_div=24, nz=6, ngap=12)}


def scaled(m, a):
    w = min(v for q in (a["s1"], a["s2"]) if q for v in (q[1], q[3])) / 0.8                        # the panel's slots are 0.8 mm wide
    return dict(MESH[m], edge=MESH[m]["edge"] * w, slot_fine=MESH[m]["slot_fine"] * a["slot"], fine=MESH[m]["fine"] * a["k"])


def bone(cx, cy, along_y, bar, bw, leg, lw):
    """bar: between the legs' inner sides, as the thesis's figure 3.32 measures it"""
    from shapely.affinity import rotate, translate
    from shapely.ops import unary_union
    b = bar / 2
    if not leg:                                                                    # a plain slot, bar long
        q = gen.rect(-b, -bw / 2, b, bw / 2)
        return translate(rotate(q, 90, origin=(0, 0)) if along_y else q, cx, cy)
    q = unary_union([gen.rect(-b - lw / 2, -bw / 2, b + lw / 2, bw / 2), gen.rect(-b - lw, -leg / 2, -b, leg / 2), gen.rect(b, -leg / 2, b + lw, leg / 2)])
    return translate(rotate(q, 90, origin=(0, 0)) if along_y else q, cx, cy)


def thesis(a):
    """Port 1's line comes from the left, port 2's from above, as in the panel. The thesis draws port 2 from below: turned over top to bottom, which changes nothing."""
    def lone(p):
        (b1, w1, l1, t1, x1, y1, s1), (b2, w2, l2, t2, x2, y2, s2) = a["s1"], a["s2"] or (1, 1, 1, 1, 0.36 * p["size"], 0.32 * p["size"], 1.0)     # no second slot: its line stands far off
        e, q = p["size"] / 2 - 1.0, p["L"] / 2
        g = gen.geometry(gen.P)
        g.update(patches=[gen.rect(-q, -p["Ly"] / 2, q, p["Ly"] / 2)], slots=[bone(x1, y1, True, b1, w1, l1, t1)] + [bone(x2, y2, False, b2, w2, l2, t2)] * bool(a["s2"]),
                 back={"H": gen.seg((-e, y1), (x1 + s1, y1), p["w50"]), "V": gen.seg((x2, y2 - s2), (x2, e), p["w50"])},
                 jacks={}, dc_ends={}, sig_vias=[], gnd_vias=[], holes=[], posts=[], back_gnd=[], cpw=[], ends=[])
        g = P.shifted(g, 0.0, 0.0)
        g["single"] = [("H", -e, y1, e + x1), ("V", x2, e, e - y2)]
        return g
    return lone


def solve(name, ant, drive, mesh, dry, extra):
    a = ANT[ant]
    P.lone = thesis(a)
    s = dict(P.S, drive=drive, fspan=a["fspan"], air=a["air"], end=2e-3)
    s.update(scaled(mesh, a))
    p = dict(gen.P, **a["T"])
    p.update(extra)
    fdtd, csx, ports, _, _, (x, y, z), moved = P.build("patch", s, p)
    half = p["size"] / 2                                                          # what fills the gap
    csx.AddMaterial("foam", epsilon=a["er_gap"], kappa=2 * np.pi * p["f0"] * 1e9 * 8.854e-12 * a["er_gap"] * a.get("tand_gap", 0.0)).AddBox([-half, -half, 0], [half, half, p["gap"]], priority=0)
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
    f = np.linspace(a["band"][0] * 1e9, a["band"][1] * 1e9, 401)
    d, o = ports["HV"[drive - 1]], ports["HV"[2 - drive]]
    d.CalcPort(path, f), o.CalcPort(path, f)
    cj = lambda v: [[float(a.real), float(a.imag)] for a in v]                    # noqa: E731
    json.dump(dict(name=name, mode="anchor", ant=ant, mesh=mesh, s=s, p=p, cells=cells, seconds=round(time.time() - t0), f=f.tolist(), s11=cj(d.uf_ref / d.uf_inc),
                   s21=cj(o.uf_ref / d.uf_inc), way=d.way), open(os.path.join(P.OUT, name + ".json"), "w"))
    shutil.rmtree(path, ignore_errors=True)
    show([name])


def load(n):
    r = json.load(open(os.path.join(P.OUT, n + ".json")))
    return r, np.array(r["f"]) / 1e9, np.array([complex(*q) for q in r["s11"]])


# Its impedance at the slot's middle, measured (the solid curve of figure 3.1), read off a 400 dpi scan of the Smith chart: pixels, the chart's middle at (1083, 674), its radius 913
READ = {2.150: (430, 230), 2.175: (680, 140), 2.200: (1100, 400), 2.225: (950, 1008), 2.250: (520, 1055), 2.275: (335, 935)}


def loop(f, g):
    """A patch behind a slot is a parallel resonance in series with a reactance. Fitted: its resonance (GHz), resistance there (ohm), Q, the reactance"""
    from scipy.optimize import least_squares
    z = lambda q: q[0] / (1 + 2j * q[1] * (f / q[2] - 1)) + 1j * (q[3] + q[4] * (f / q[2] - 1))      # noqa: E731
    err = lambda q: (z(q) - 50) / (z(q) + 50) - g                                                     # noqa: E731
    q = least_squares(lambda q: np.r_[err(q).real, err(q).imag], [58, 60, 2.21, 0, 0], x_scale=[50, 50, 0.05, 20, 500]).x
    return q[2], q[0], q[1], q[3], float(np.sqrt(np.mean(np.abs(err(q)) ** 2)))


def dips(f, db):
    return [i for i in range(2, len(f) - 2) if db[i] == min(db[i - 2:i + 3]) and db[i] < -6]


def show(names):
    for n in names or sorted(q[:-5] for q in os.listdir(P.OUT) if q.startswith("anchor_") and q.endswith(".json")):
        r, f, s = load(n)
        if r["ant"] == "ss":
            fm = np.array(sorted(READ))
            m = loop(fm, np.array([complex(x - 1083, 674 - y) / 913 for x, y in (READ[k] for k in fm)]))
            r, f, s = slot(n)
            c = loop(fm, np.interp(fm, f, s.real) + 1j * np.interp(fm, f, s.imag))
            print("%s (%.1f M cells, %d s): resonance %.4f GHz, %.0f ohm there, Q %.0f, %+.0fj in series (fit good to %.3f); measured %.4f GHz, %.0f ohm, Q %.0f, %+.0fj (%.3f). Off by %+.1f MHz, %+.2f %%"
                  % (n, r["cells"] / 1e6, r["seconds"], *c, *m, 1000 * (c[0] - m[0]), 100 * (c[0] / m[0] - 1)))
            continue
        db, d, a = 20 * np.log10(np.abs(s)), int(r["s"]["drive"]), ANT[r["ant"]]
        ks = dips(f, db)
        i10 = [i for i in range(len(f)) if db[i] < -10]
        print("%s, %s port %d (%.1f M cells, %d s): dips at %s GHz; -10 dB from %s; measured dips %s, their own simulation %s" % (
            n, r["ant"], d, r["cells"] / 1e6, r["seconds"], ", ".join("%.3f (%.0f dB)" % (f[k], db[k]) for k in ks), "%.3f to %.3f" % (f[i10[0]], f[i10[-1]]) if i10 else "nowhere",
            a["measured"][d], a["theirs"][d]))
        if len(ks) == len(a["measured"][d]):
            print("    computed over measured: %s" % ", ".join("%+.1f %%" % (100 * (f[k] / m - 1)) for k, m in zip(ks, a["measured"][d])))


def slot(n):
    """The reflection as the slot's middle sees it, so that a port a tenth of a millimetre further away on another mesh does not count as a shift."""
    r, f, s = load(n)
    w, g = feed.gamma(r["p"]["w50"], r["p"], f)
    return r, f, s * np.exp(2 * g.imag * 1j * r["way"])


def shift(ref, names):
    """Each case's reflection laid over the reference's by stretching its frequencies: what moves a resonance moves the whole curve. In parts per thousand, and what is left over."""
    r0, f0, s0 = slot(ref)
    wide = {"x": 0.12, "xh": 0.12}.get(r0.get("ant"), 0.06)
    mid = {"x": 9.3, "xh": 9.3}.get(r0.get("ant"), r0["p"]["f0"])
    f = np.linspace((1 - wide) * mid, (1 + wide) * mid, 161)
    at = lambda f1, s, q: np.interp(q, f1, s.real) + 1j * np.interp(q, f1, s.imag)      # noqa: E731
    ks, out = np.arange(0.90, 1.10001, 0.0005), []
    for n in names:
        _, f1, s = slot(n)
        err = [np.sqrt(np.mean(np.abs(at(f1, s, f * k) - at(f0, s0, f)) ** 2)) for k in ks]
        i = int(np.argmin(err))
        out.append((1000 * (ks[i] - 1), err[i]))
    return mid, out


def mesh(names):
    """The first case against the others: for three meshes, coarse to fine, also what they point to"""
    mid, out = shift(names[-1], names)
    h = []
    for n, (d, left) in zip(names, out):
        r = load(n)[0]
        h.append(r["s"]["edge"])
        print("%-14s edge cells %.3f mm, %.1f M cells: its curve lies %+.1f %% = %+.0f MHz from the last one's (left over: %.3f)" % (n, h[-1], r["cells"] / 1e6, d / 10, d * mid, left))
    if len(set(h)) >= 3:
        for order in (1, 2):
            a = np.polyfit([v ** order for v in h], [d for d, _ in out], 1)
            print("  cells to nothing, the error taken as their size to the power %d: %+.1f %% = %+.0f MHz from the finest" % (order, a[1] / 10, a[1] * mid))


def main(argv):
    if not argv or argv[0] == "show":
        return show(argv[1:])
    if argv[0] == "mesh":
        return mesh(argv[1:])
    k = dict(a.split("=") for a in argv[2:])
    solve(argv[1], k.pop("ant", "ss"), int(k.pop("drive", 1)), int(k.pop("mesh", 1)), argv[0] == "dry", {n: float(v) for n, v in k.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
