#!/usr/bin/env python3
"""One dual-polarized patch of the antenna, solved in 3D (openEMS, FDTD). COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/element.py run NAME [key=value ...]     ten minutes or so on two threads; EM_THREADS sets the threads
    $PY antenna/sim/element.py show [NAME ...]                         what each solved case gave
    $PY antenna/sim/element.py dry NAME [key=value ...]                the mesh and the cell count, no solve
    EM_KEEP=1 ... run ...; $PY antenna/sim/element.py again NAME [the same key=value ...]    work up kept fields again, no solve

What is modelled, from the back to the front (z up, mm; the ground plane is z = 0):

    z = -hf        two microstrip lines, on the back of the feed board
    -hf .. 0       the feed board (a microwave laminate)
    z = 0          the ground plane, with two slots in it
    0 .. gap       air
    z = gap        the patch, on the under side of
    gap .. gap+tp  the patch board (thin FR-4: the field is in the air under the patch, so its loss hardly counts)

Nothing joins the two boards but spacers: a line passes under a slot, the slot lets its field through the ground, and the patch above
picks it up ("aperture coupling", Pozar 1985). No pins to solder, and the feed lines are behind the ground, where they do not radiate
into the beam.

Two polarizations from one patch: port A's slot lies along y and drives the currents that run along x; port B's lies along x and
drives those along y. A slot couples best on the patch's centre line, and both centre lines cross at the centre, so each slot is
moved two ways to keep the pair apart: `off` along its own length (which costs nothing: the patch's field does not vary that way)
and `side` across it (which costs the cosine of the angle pi side / L in field). **Both slots must stay under the patch**: the
first arrangement here slid 11.5 mm slots 6.5 mm along themselves, 3 mm out from under an 18 mm patch, and the patch's size then
changed nothing at all. To be short enough, each slot is a dog-bone: a bar with a cross-bar at each end, which couples like a
plain slot half as long again. The whole is symmetric about the diagonal x = y, so port B is port A mirrored: one solve gives both.

A case is the DEFAULT below with any `key=value` changed; its name is its file under antenna/sim/results/.
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
TMP = os.environ.get("EM_SCRATCH") or os.path.join(HERE, "out")
C0 = 299792458.0

DEFAULT = dict(
    f0=5.7875e9, flo=5.650e9, fhi=5.925e9,      # the band: the amateur 5 cm band, whole
    fspan=2.0e9,                                # the pulse covers f0 +- this
    hf=0.508, er_f=3.66, tand_f=0.0037,         # the feed board: Rogers RO4350B, 20 mil (its design Dk)
    w50=1.12,                                   # a 50 ohm line on it (sim/antenna_plan.py)
    gap=3.0,                                    # air under the patch
    tp=0.6, er_p=4.4, tand_p=0.02,              # the patch board: thin FR-4, the patch on its under side
    L=18.2,                                     # the patch, square
    ls=7.0, ws=0.8,                             # each slot's bar: length, width
    lb=3.0, wb=0.8,                             # the cross-bar at each end of it: length, width (lb=0: a plain slot)
    off=4.0, side=3.0,                          # each slot's centre from the patch's centre: along its own length, and across it
    lst=3.0, wst=1.12,                          # the stub past the slot: length from the slot's middle, width. The two stubs' ends
                                                #   must stay millimetres apart: at 0.45 mm they joined the ports at -15 dB
    feed=14.0,                                  # from the port to the slot along the line
    ground=64.0,                                # the ground plane and both boards, square
    back=0.0,                                   # a metal plate this far behind the feed board (0: none)
    fine=0.45, edge=0.15, coarse_div=18,        # mesh: near the patch and slots; at metal edges; cells per wavelength in air
    air=14.0,                                   # air between the boards and the absorbing layer: a quarter wavelength. The layer
                                                #   is the outer 8 cells of the box, so the box is this and 8 coarse cells larger
    end=1e-4, max_steps=60000,
)


def case(argv):
    p = dict(DEFAULT)
    for a in argv:
        k, v = a.split("=")
        assert k in p, k
        p[k] = type(DEFAULT[k])(v) if not isinstance(DEFAULT[k], float) else float(v)
    return p


def lines(points, fine, lo, hi):
    """Mesh lines: every edge of metal gets a line a third of a cell inside and two thirds outside (openEMS's rule for an edge),
    and the rest is filled no coarser than `fine`."""
    out = set()
    for q, side in points:
        if side == 0:
            out.add(round(q, 4))
        else:
            out.add(round(q - side * fine / 3, 4))
            out.add(round(q + side * 2 * fine / 3, 4))
    out.update((lo, hi))
    return sorted(out)


def thin(q, least):
    """Drop a line that stands closer than `least` to the one before it: the smallest cell sets the time step of the whole solve."""
    out = [q[0]]
    for v in q[1:]:
        if v - out[-1] >= least - 1e-9:
            out.append(v)
    return out


def build(p, path):
    from CSXCAD import ContinuousStructure
    from CSXCAD.SmoothMeshLines import SmoothMeshLines
    from openEMS import openEMS
    from openEMS.physical_constants import EPS0

    lam = C0 / (p["f0"] + p["fspan"]) * 1e3
    coarse = lam / p["coarse_div"]
    fdtd = openEMS(EndCriteria=p["end"], NrTS=int(p["max_steps"]))
    fdtd.SetGaussExcite(p["f0"], p["fspan"])
    fdtd.SetBoundaryCond(["PML_8"] * 6)
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    mesh = csx.GetGrid()
    mesh.SetDeltaUnit(1e-3)

    g, hf, gap, tp, L, w = p["ground"] / 2, p["hf"], p["gap"], p["tp"], p["L"] / 2, p["w50"] / 2
    ls, ws, off = p["ls"] / 2, p["ws"] / 2, p["off"]
    kap = lambda er, td: 2 * np.pi * p["f0"] * EPS0 * er * td                     # noqa: E731  the loss right at f0, and only there

    feed = csx.AddMaterial("feed_board", epsilon=p["er_f"], kappa=kap(p["er_f"], p["tand_f"]))
    feed.AddBox([-g, -g, -hf], [g, g, 0], priority=1)
    board = csx.AddMaterial("patch_board", epsilon=p["er_p"], kappa=kap(p["er_p"], p["tand_p"]))
    board.AddBox([-g, -g, gap], [g, g, gap + tp], priority=1)

    metal = csx.AddMetal("copper")
    metal.AddBox([-g, -g, 0], [g, g, 0], priority=10)                             # the ground plane
    hole = csx.AddMaterial("slot", epsilon=1.0)                                   # what is cut out of it: a higher priority wins
    sd, lb, wb = p["side"], p["lb"] / 2, p["wb"] / 2

    def both(box, x0, y0, x1, y1, z, **kw):
        """A rectangle for port A, and its mirror in the diagonal for port B."""
        box.AddBox([x0, y0, z], [x1, y1, z], **kw)
        box.AddBox([y0, x0, z], [y1, x1, z], **kw)

    # port A: its slot along y at x = -side, centred at y = off; its line along x at y = off, from the west, ending in a stub
    both(hole, -sd - ws, off - ls, -sd + ws, off + ls, 0, priority=20)
    if lb:
        for ye in (off - ls, off + ls):
            both(hole, -sd - lb, ye - wb, -sd + lb, ye + wb, 0, priority=20)
    both(metal, -sd - p["feed"], off - w, -sd, off + w, -hf, priority=10)
    both(metal, -sd, off - p["wst"] / 2, -sd + p["lst"], off + p["wst"] / 2, -hf, priority=10)
    metal.AddBox([-L, -L, gap], [L, L, gap], priority=10)                         # the patch
    if p["back"]:
        metal.AddBox([-g, -g, -hf - p["back"]], [g, g, -hf - p["back"]], priority=10)

    xp = -sd - p["feed"]
    ports = [fdtd.AddLumpedPort(1, 50, [xp, off - w, -hf], [xp, off + w, 0], "z", 1.0, priority=30),
             fdtd.AddLumpedPort(2, 50, [off - w, xp, -hf], [off + w, xp, 0], "z", 0.0, priority=30)]

    e, f = p["edge"], p["fine"]
    xy = [(-g, 0), (g, 0), (-L, -1), (L, 1), (-sd - ws, -1), (-sd + ws, 1), (off - ls, -1), (off + ls, 1), (xp, 0), (-sd, 0),
          (-sd + p["lst"], 1), (off - w, -1), (off + w, 1), (off - p["wst"] / 2, -1), (off + p["wst"] / 2, 1)]
    if lb:
        xy += [(-sd - lb, -1), (-sd + lb, 1), (off - ls - wb, -1), (off + ls + wb, 1)]
    far = p["air"] + 8 * coarse
    base = thin(lines(xy, e * 3, -g - far, g + far), 1.2 * e)
    inner = max(L, off + ls, -xp) + 2.0
    x = SmoothMeshLines(np.array(thin(sorted(set(base) | {-inner, inner}), 1.2 * e)), coarse, 1.35)
    mid = SmoothMeshLines(x[abs(x) <= inner + 1e-6], f, 1.3)
    x = SmoothMeshLines(np.array(thin(sorted(set(np.round(np.concatenate([x, mid]), 4))), 1.2 * e)), coarse, 1.35)
    nz = max(3, int(round(hf / 0.14)))
    z = list(np.linspace(-hf, 0, nz + 1)) + list(np.linspace(0, gap, max(5, int(round(gap / 0.5))) + 1)) + list(np.linspace(gap, gap + tp, 3))
    z += [-hf - far, gap + tp + far] + ([-hf - p["back"]] if p["back"] else [])
    z = SmoothMeshLines(np.array(sorted(set(np.round(z, 4)))), coarse, 1.35)
    mesh.AddLine("x", x)
    mesh.AddLine("y", x)
    mesh.AddLine("z", z)
    nf = fdtd.CreateNF2FFBox(opt_resolution=[coarse] * 3)
    return fdtd, csx, ports, nf, (x, z)


def solve(name, p, dry=False, again=False):
    """`again`: the fields of an earlier solve are still in the scratch folder; only work them up."""
    path = os.path.join(TMP, name)
    if not again:
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path)
    fdtd, csx, ports, nf, (x, z) = build(p, path)
    cells = len(x) ** 2 * len(z)
    print("%s: %d x %d x %d = %.2f M cells; smallest steps %.3f mm in the plane, %.3f mm through it" % (name, len(x), len(x), len(z), cells / 1e6, np.diff(x).min(), np.diff(z).min()),
          flush=True)
    if dry:
        return
    t0 = time.time()
    if not again:
        fdtd.Run(path, cleanup=True, verbose=0, numThreads=int(os.environ.get("EM_THREADS", "2")))
    took = time.time() - t0
    f = np.linspace(p["f0"] - 0.9e9, p["f0"] + 0.9e9, 181)
    for q in ports:
        q.CalcPort(path, f)
    a = ports[0]
    s11, s21 = a.uf_ref / a.uf_inc, ports[1].uf_ref / a.uf_inc
    zin = a.uf_tot / a.if_tot
    res = dict(name=name, p=p, cells=cells, seconds=round(took), f=f.tolist(), s11=[[v.real, v.imag] for v in s11], s21=[[v.real, v.imag] for v in s21],
               zin=[[v.real, v.imag] for v in zin], far={})
    th = np.arange(-180.0, 180.0, 2.0)
    ph = np.array([0.0, 45.0, 90.0, 135.0])
    fqs = [p["flo"], p["f0"], p["fhi"]]
    # all three at once: a second call would read the first's file. The centre is in METRES whatever the mesh's unit, and it is more
    # than a phase reference: each face's outward side is told from it, so a centre outside the box turns a face's power negative.
    r = nf.CalcNF2FF(path, fqs, th, ph, center=[0, 0, p["gap"] * 1e-3], read_cached=False)
    for i, fq in enumerate(fqs):
        k = int(np.argmin(abs(f - fq)))
        pin = 0.5 * np.real(a.uf_tot[k] * np.conj(a.if_tot[k]))
        pinc = 0.5 * abs(a.uf_inc[k]) ** 2 / 50.0
        et, ep = r.E_theta[i], r.E_phi[i]                                          # [theta, phi]
        cph, sph = np.cos(np.radians(ph))[None, :], np.sin(np.radians(ph))[None, :]
        co, cx = et * cph - ep * sph, et * sph + ep * cph                          # Ludwig's third definition, for a field along x
        norm = float(np.max(np.abs(r.E_norm[i])))
        res["far"]["%.4f" % (fq / 1e9)] = dict(
            dmax=float(r.Dmax[i]), eff=float(r.Prad[i] / pin), mismatch=float(pin / pinc),
            co=(20 * np.log10(np.abs(co) / norm + 1e-9)).round(2).tolist(), cx=(20 * np.log10(np.abs(cx) / norm + 1e-9)).round(2).tolist())
    res["theta"], res["phi"] = th.tolist(), ph.tolist()
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
    if not os.environ.get("EM_KEEP"):
        shutil.rmtree(path, ignore_errors=True)
    print(summary(res), flush=True)


def summary(r):
    p, f = r["p"], np.array(r["f"])
    s11 = np.array([complex(*v) for v in r["s11"]])
    s21 = np.array([complex(*v) for v in r["s21"]])
    zin = np.array([complex(*v) for v in r["zin"]])
    db = lambda v: 20 * np.log10(np.abs(v) + 1e-12)                                # noqa: E731
    band = (f >= p["flo"]) & (f <= p["fhi"])
    k = int(np.argmin(db(s11)))
    ok = f[db(s11) < -14]
    out = ["%s  (%.1f M cells, %d s)" % (r["name"], r["cells"] / 1e6, r["seconds"]),
           "  best match %.3f GHz, %.1f dB; return loss in the band: %.1f dB at worst; 14 dB or better from %s"
           % (f[k] / 1e9, db(s11)[k], -db(s11)[band].max(), "%.3f to %.3f GHz (%.1f %%)" % (ok.min() / 1e9, ok.max() / 1e9, 100 * (ok.max() - ok.min()) / p["f0"]) if len(ok) else "nowhere"),
           "  port to port in the band: %.1f dB at worst" % db(s21)[band].max(),
           "  impedance at the band's edges and middle: " + ", ".join("%.0f%+.0fj" % (zin[i].real, zin[i].imag) for i in (int(np.argmin(abs(f - q))) for q in (p["flo"], p["f0"], p["fhi"])))]
    th = np.array(r["theta"])
    for fq, d in sorted(r["far"].items()):
        co, cx = np.array(d["co"]), np.array(d["cx"])
        front = abs(th) <= 30
        i0, ib = int(np.argmin(abs(th))), int(np.argmin(abs(abs(th) - 180)))
        wid = []
        for j in (0, 2):
            c = co[:, j] - co[i0, j]
            sel = th[(c > -3) & (abs(th) < 90)]
            wid.append(sel.max() - sel.min())
        gain = 10 * np.log10(d["dmax"] * d["eff"])
        out.append("  %s GHz: directivity %.1f dBi, radiated/accepted %.0f %%, gain %.1f dBi, realized %.1f dBi; width %.0f deg along x, %.0f along y; "
                   "cross-polarized within 30 deg: %.0f dB at worst; back %.0f dB"
                   % (fq, 10 * np.log10(d["dmax"]), 100 * d["eff"], gain, gain + 10 * np.log10(max(d["mismatch"], 1e-6)), wid[0], wid[1],
                      (cx[front, :] - co[i0, 0]).max(), co[ib, 0] - co[i0, 0]))
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] == "show":
        names = argv[1:] or sorted(n[:-5] for n in os.listdir(OUT) if n.endswith(".json")) if os.path.isdir(OUT) else []
        for n in names:
            print(summary(json.load(open(os.path.join(OUT, n + ".json")))))
        return 0
    solve(argv[1], case(argv[2:]), dry=argv[0] == "dry", again=argv[0] == "again")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
