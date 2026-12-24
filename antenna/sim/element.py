#!/usr/bin/env python3
"""One dual-polarized patch of the antenna, solved in 3D (openEMS, FDTD). COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/element.py run NAME [key=value ...]     ten to fifteen minutes on two threads (EM_THREADS); drive=2
                                                                       for the other port, which the "T" needs solved by itself
    $PY antenna/sim/element.py show [NAME ...]                         what each solved case gave
    $PY antenna/sim/element.py dry NAME [key=value ...]                the mesh and the cell count, no solve
    $PY antenna/sim/element.py draw FILE.png [key=value ...]           the copper as the solver has it, as a picture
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
That arrangement joins the two ports at about -20 dB whatever is tuned, because each slot sits off the other polarization's centre
line and couples to it through the patch's electric field.

`tee` > 0 is the other arrangement, a "T": port A's slot on the line x = 0 (slid `off` along itself), port B's slot across the same
line, `tee` below the centre. Copper and slots are then mirror images of themselves in x = 0, all but port A's line; port B's fields
are even in that mirror and the field in port A's slot is odd, so the two cannot couple. The price: slot B is off its own centre
line, has to be larger for it (`lsb`, `lbb`, `lstb`, `wstb`), and the two ports differ, so each is solved by itself (`drive`).

A case is the DEFAULT below with any `key=value` changed; its name is its file under antenna/sim/results/. The DEFAULT is the "T"
as last solved (series j); series a to d were the other arrangement, and each result file holds the values it was solved with.
Series a to i were meshed before `keep_edges` and do not come out the same if run again: their matches lie 50 to 90 MHz apart from
what this mesh gives, which is the measure of how far the match's frequency is to be believed.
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
    L=18.17,                                    # the patch along x, which is the side port A's resonance follows (270 MHz a millimetre)
    Ly=18.39,                                   # its side along y, port B's; 0: square. Series m, on the mesh edge=0.10 fine=0.30:
                                                # 5.787 and 5.798 GHz. On the default mesh the same patch reads 10 to 20 MHz higher
    ls=7.5, ws=0.8,                             # slot A's bar: length, width
    lb=3.25, wb=0.8,                            # the cross-bar at each end of it: length, width (lb=0: a plain slot)
    off=3.0, side=0.0,                          # slot A's centre from the patch's centre: along its own length, and across it (in
                                                #   the "T", across is 0; mirrored in the diagonal, both apply to both slots)
    lst=3.5, wst=1.12,                          # the stub past the slot: length from the slot's middle, width. A longer stub moves
                                                #   the match up, 180 MHz per mm. Two stubs' ends must stay millimetres apart: at
                                                #   0.45 mm they joined the ports at -15 dB
    tee=4.5,                                    # the "T": slot B this far below the centre, across slot A's axis. 0: the two slots
                                                #   mirrored in the diagonal instead (series a to d)
    lsb=8.3, lbb=3.75, lstb=2.15, wstb=2.0,     # in the "T", slot B's own bar, cross-bars and stub (0: the same as slot A's). The
                                                #   stub is wide and short to end clear of slot A
    drive=1.0,                                  # which port is driven: 1 is A (currents along x), 2 is B (along y)
    px=0.0, py=0.0,                             # the patch board misplaced by this much over the feed board (px breaks the "T"'s mirror)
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


def keep_edges(q, points, fine):
    """Take out any line that the smoothing put between an edge's own two lines. With one there the edge no longer sits a third
    of the way into its cell, and the metal is in effect a little larger: a patch's match moved 90 MHz at 5.8 GHz between cases
    that had such a line and cases that had not."""
    q = np.asarray(q)
    drop = np.zeros(len(q), bool)
    for pos, side in points:
        if side:
            lo, hi = sorted((pos - side * fine / 3, pos + side * 2 * fine / 3))
            if np.abs(q - lo).min() < 2e-4 and np.abs(q - hi).min() < 2e-4:
                drop |= (q > lo + 2e-4) & (q < hi - 2e-4)
    return q[~drop]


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
    ws, wb = p["ws"] / 2, p["wb"] / 2
    kap = lambda er, td: 2 * np.pi * p["f0"] * EPS0 * er * td                     # noqa: E731  the loss right at f0, and only there

    feed = csx.AddMaterial("feed_board", epsilon=p["er_f"], kappa=kap(p["er_f"], p["tand_f"]))
    feed.AddBox([-g, -g, -hf], [g, g, 0], priority=1)
    board = csx.AddMaterial("patch_board", epsilon=p["er_p"], kappa=kap(p["er_p"], p["tand_p"]))
    board.AddBox([-g, -g, gap], [g, g, gap + tp], priority=1)

    metal = csx.AddMetal("copper")
    metal.AddBox([-g, -g, 0], [g, g, 0], priority=10)                             # the ground plane
    hole = csx.AddMaterial("slot", epsilon=1.0)                                   # what is cut out of it: a higher priority wins
    px, py = p["px"], p["py"]
    Ly = (p["Ly"] or p["L"]) / 2
    hints = {"x": [(-g, 0), (g, 0), (-L + px, -1), (L + px, 1)], "y": [(-g, 0), (g, 0), (-Ly + py, -1), (Ly + py, 1)]}
    ports = []

    def fed(n, cu, cv, swap, ls, lb, lst, wst):
        """One port's slot, line and stub. In its own frame (u, v): the slot's bar along v, centred at (cu, cv); the line along u
        from u = cu - feed to the slot's middle; the stub on past it. `swap` lays u along y and v along x (port B)."""
        def box(prop, u0, v0, u1, v1, z):
            a, b = ([v0, u0, z], [v1, u1, z]) if swap else ([u0, v0, z], [u1, v1, z])
            prop.AddBox(a, b, priority=20 if prop is hole else 10)
        box(hole, cu - ws, cv - ls, cu + ws, cv + ls, 0)
        hu = [(cu - ws, -1), (cu + ws, 1), (cu - p["feed"], 0), (cu, 0), (cu + lst, 1)]
        hv = [(cv - ls, -1), (cv + ls, 1), (cv - w, -1), (cv + w, 1), (cv - wst / 2, -1), (cv + wst / 2, 1)]
        if lb:
            for ve in (cv - ls, cv + ls):
                box(hole, cu - lb, ve - wb, cu + lb, ve + wb, 0)
            hu += [(cu - lb, -1), (cu + lb, 1)]
            hv += [(cv - ls - wb, -1), (cv + ls + wb, 1)]
        box(metal, cu - p["feed"], cv - w, cu, cv + w, -hf)
        box(metal, cu, cv - wst / 2, cu + lst, cv + wst / 2, -hf)
        hints["y" if swap else "x"] += hu
        hints["x" if swap else "y"] += hv
        up = cu - p["feed"]
        a, b = ([cv - w, up, -hf], [cv + w, up, 0]) if swap else ([up, cv - w, -hf], [up, cv + w, 0])
        ports.append(fdtd.AddLumpedPort(n, 50, a, b, "z", 1.0 if int(p["drive"]) == n else 0.0, priority=30))

    A = (p["ls"] / 2, p["lb"] / 2, p["lst"], p["wst"])
    if p["tee"]:
        B = ((p["lsb"] or p["ls"]) / 2, (p["lbb"] or p["lb"]) / 2, p["lstb"] or p["lst"], p["wstb"] or p["wst"])
        fed(1, 0.0, p["off"], False, *A)
        fed(2, -p["tee"], 0.0, True, *B)
    else:
        assert int(p["drive"]) == 1, "mirrored in the diagonal, port B is port A: drive=1"
        fed(1, -p["side"], p["off"], False, *A)
        fed(2, -p["side"], p["off"], True, *A)
    metal.AddBox([-L + px, -Ly + py, gap], [L + px, Ly + py, gap], priority=10)     # the patch
    if p["back"]:
        metal.AddBox([-g, -g, -hf - p["back"]], [g, g, -hf - p["back"]], priority=10)

    e, f = p["edge"], p["fine"]
    far = p["air"] + 8 * coarse
    axes = {}
    for ax in "xy":
        base = thin(lines(hints[ax], e * 3, -g - far, g + far), 1.2 * e)
        inner = max(abs(q) for q, s in hints[ax] if abs(q) < g) + 2.0
        x = SmoothMeshLines(np.array(thin(sorted(set(base) | {-inner, inner}), 1.2 * e)), coarse, 1.35)
        mid = SmoothMeshLines(x[abs(x) <= inner + 1e-6], f, 1.3)
        x = SmoothMeshLines(np.array(thin(sorted(set(np.round(np.concatenate([x, mid]), 4))), 1.2 * e)), coarse, 1.35)
        axes[ax] = keep_edges(x, hints[ax], e * 3)
    x, y = axes["x"], axes["y"]
    nz = max(3, int(round(hf / 0.14)))
    z = list(np.linspace(-hf, 0, nz + 1)) + list(np.linspace(0, gap, max(5, int(round(gap / 0.5))) + 1)) + list(np.linspace(gap, gap + tp, 3))
    z += [-hf - far, gap + tp + far] + ([-hf - p["back"]] if p["back"] else [])
    z = SmoothMeshLines(np.array(sorted(set(np.round(z, 4)))), coarse, 1.35)
    mesh.AddLine("x", x)
    mesh.AddLine("y", y)
    mesh.AddLine("z", z)
    nf = fdtd.CreateNF2FFBox(opt_resolution=[coarse] * 3)
    return fdtd, csx, ports, nf, (x, y, z)


def solve(name, p, dry=False, again=False):
    """`again`: the fields of an earlier solve are still in the scratch folder; only work them up."""
    path = os.path.join(TMP, name)
    if not again:
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path)
    fdtd, csx, ports, nf, (x, y, z) = build(p, path)
    cells = len(x) * len(y) * len(z)
    print("%s: %d x %d x %d = %.2f M cells; smallest steps %.3f mm in the plane, %.3f mm through it"
          % (name, len(x), len(y), len(z), cells / 1e6, min(np.diff(x).min(), np.diff(y).min()), np.diff(z).min()), flush=True)
    if dry:
        return
    t0 = time.time()
    if not again:
        fdtd.Run(path, cleanup=True, verbose=0, numThreads=int(os.environ.get("EM_THREADS", "2")))
    took = time.time() - t0
    f = np.linspace(p["f0"] - 0.9e9, p["f0"] + 0.9e9, 181)
    for q in ports:
        q.CalcPort(path, f)
    d = int(p["drive"]) - 1                                                         # the driven port, and the other
    a = ports[d]
    s11, s21 = a.uf_ref / a.uf_inc, ports[1 - d].uf_ref / a.uf_inc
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
        if d:
            co, cx = cx, co                                                        # port B's own field lies along y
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
    out = ["%s  (%.1f M cells, %d s)%s" % (r["name"], r["cells"] / 1e6, r["seconds"], "  port %s driven" % "AB"[int(p["drive"]) - 1] if p.get("tee") else ""),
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


def draw(p, out):
    """The copper as the solver has it, seen from the front, as a picture: look at it before a long run."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fdtd, csx, ports, nf, mesh = build(p, None)
    fig, ax = plt.subplots(figsize=(6.4, 6.4))
    look = {0.0: ("#cfcfcf", 1.0, 1), round(-p["hf"], 3): ("#c0392b", 0.55, 4), round(p["gap"], 3): ("#2980b9", 0.45, 3)}
    for pr in csx.GetAllPrimitives():
        name, a, b = pr.GetProperty().GetName(), pr.GetStart(), pr.GetStop()
        if name == "copper":
            c, al, zo = look[round(float(a[2]), 3)]
        elif name == "slot":
            c, al, zo = "white", 1.0, 2
        else:
            continue
        ax.add_patch(Rectangle((a[0], a[1]), b[0] - a[0], b[1] - a[1], fc=c, ec="none" if zo == 1 else "k", lw=0.5, alpha=al, zorder=zo))
    r = p["feed"] + max(p["side"], p["tee"]) + 3
    ax.set_xlim(-r, r - 6)
    ax.set_ylim(-r, r - 6)
    ax.set_aspect("equal")
    ax.grid(lw=0.3)
    ax.set_xlabel("x, mm (the H port's currents run this way)")
    ax.set_ylabel("y, mm")
    ax.set_title("One patch from the front: ground grey, slots white,\npatch blue (3 mm in front), feed lines red (behind the ground)", fontsize=10)
    fig.savefig(out, dpi=90, bbox_inches="tight")
    print("drawn:", out)


def main(argv):
    if not argv or argv[0] == "show":
        names = argv[1:] or sorted(n[:-5] for n in os.listdir(OUT) if n.endswith(".json")) if os.path.isdir(OUT) else []
        for n in names:
            print(summary(json.load(open(os.path.join(OUT, n + ".json")))))
        return 0
    if argv[0] == "draw":
        draw(case(argv[2:]), argv[1])
        return 0
    solve(argv[1], case(argv[2:]), dry=argv[0] == "dry", again=argv[0] == "again")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
