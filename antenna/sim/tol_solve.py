#!/usr/bin/env python3
"""What the panel's model leaves out, put into it: the pod's printed arms and glass tubes behind a panel, solder mask, and between and behind
two panels the pod's plastic, boards, plates and leads and the nearest of the aircraft. COMPUTED, NOT MEASURED.

It drives solve_panel.py's own model (the same copper, mesh and ports: build() there is called as it is) and adds bodies and mesh lines to
what comes back. Nothing in solve_panel.py is changed, and a case without any of the keys below is that script's own case.

    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/tol_solve.py whole NAME [drive=2] [arms=1 tubes=1 plugs=1] [f7=1 ang=1]      one panel
    nice -n 19 $PY antenna/sim/tol_solve.py patch NAME [drive=2] [mask=0.03] [er_p=4.2 tp=0.66 ...]         one patch, for tolerances
    nice -n 19 $PY antenna/sim/tol_solve.py pair  NAME pair_x=-216 fence=20 fence_t=1 fence_z=19.5 fence_hole=10.4 [arms=1 tubes=1 pod=1 x6=1]
    $PY antenna/sim/tol_solve.py dry MODE NAME ...        the mesh and the bodies only
    $PY antenna/sim/tol_solve.py show NAME ...            solve_panel.py's own summary of a result

The keys of X below are this script's; all others are solve_panel.py's and the generator's. In `pair` the first panel is the one that
sends, at the origin, and pair_x=-216 puts the receiving one where the pod has it: seen from the front, to the left.

The pod's bodies are read from mech/build/pod/ and mech/build/flying/ (python3 mech/build.py makes them; git ignores them) and turned into
the sending panel's frame with mech/settings.json's numbers. What each is taken to be made of is in MATTER: the permittivities of the
printed plastic, the glass tubes and the plywood are ESTIMATES, nobody has measured these parts.

To find which part of the pod carries a leak from panel to panel, parts of it can be left out (leads=0, stack=0, pod=2 or 3), and two
variants that are NOT what mech/ draws can be put in (walls=1, side_metal=1): a result made with one of them says so in its "x".
"""
import json
import math
import os
import shutil
import struct
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import solve_panel as sp                                # noqa: E402

OUT = sp.OUT
MECH = os.path.join(ROOT, "mech")
F7 = [5.650e9, 5.655e9, 5.71875e9, 5.7875e9, 5.85625e9, 5.920e9, 5.925e9]          # the band's ends, the sweep's ends, the middle

X = dict(
    f7=0,                   # 1: the far field at F7, the sweep's own ends among them; 0: at solve_panel.py's five
    ang=3.0,                # the far field's step in theta, degrees; phi takes 5/3 of it, as in solve_panel.py (1: one degree in both)
    arms=0,                 # the pod's printed arms on the back of each panel (mech/pod.py, arm()). 1: as drawn until 2026-12-28, lying on the board;
                            # 2: as drawn since: mech/settings.json's arm_air off the board on two feet at the screws, the window open to arm_open
    arm_gap=0.0,            # air between an arm and the feed board's back, mm. 0: it lies on the board, as drawn
    arm_er=2.8, arm_td=0.02,      # printed PETG: ESTIMATE (2.5 to 3.0 is what is published for it at a few GHz; solid, no infill)
    tubes=0,                # the two glass-fibre tubes, 10 mm outside and 8 inside, 11 mm behind the feed board at y = +-32
    tube_er=4.6, tube_td=0.02,    # glass and epoxy: ESTIMATE
    plugs=0,                # `whole`: a straight SMA plug's metal on each jack, 12 mm more of the jack's body (mech/parts.py, sma_straight)
    mask=0.0,               # solder mask this thick (mm) on both faces of the patch board and on the feed board's front, slots too
    mask_er=3.8,            # JLCPCB's figure for its mask (sim/em_lib/xsec.py)
    mask_where=3,           # 1: on the patch board only, 2: on the ground plane and in the slots only, 3: both
    pod=0,                  # `pair`: the pod between and behind the panels. 1: plastic, boards, plate, jacks, leads; 2: the plastic only; 3: all but the plastic
    leads=1,                # with pod=1 or 3: the four coaxial leads as wires from the head's edge to the panels' jacks. 0: left out
    stack=1,                # with pod=1 or 3: the three boards, their covers and the heat plate as slabs of metal. 0: left out
    side_metal=0,           # with pod: 1: the two side plates (printed, 5 mm) taken as metal: a variant, not what is drawn
    walls=0,                # with pod=1 or 3: 1: a variant: a full metal sheet on each side of the stack, wall_x mm from the fence's plane, panel-high,
    wall_x=56.0, wall_top=2.0, wall_z=100.0,       # from wall_top to wall_z mm behind the feed boards' ground planes
    x6=0,                   # `pair`: what mech/x6.py draws of the Tarot X6 near the panels: legs, rails, battery, hangers, the plywood plate
    legs_only=0,            # with x6=1: the two legs and nothing else of the aircraft
    below=45.0, above=60.0, behind=165.0,      # with pod or x6: how far the solved space reaches from the panel's middle, mm (y down, y up, z back)
    keep=0,                 # 1: leave the solver's own files (the fields on the box) in the scratch folder
)
# what a body of mech's scene is taken to be: by its colour's name there. (relative permittivity, loss tangent) or "metal"; None: left out
MATTER = {"print": "petg", "tube": None, "aluminium": "metal", "steel": "metal", "brass": "metal", "gold plate": "metal", "gold": "metal", "tin": "metal",
          "grey": "metal", "pi green": "metal", "red": "metal", "airframe": "metal", "carbon": "metal", "wood": "wood", "coax": "lead"}
WOOD = (2.0, 0.05)          # birch plywood, dry: ESTIMATE
THICK = 4.5                 # a metal body thinner than this is made this thick: the cells behind the panels are 2.6 mm


def case(argv):
    x, rest = dict(X), []
    for a in argv:
        k, v = a.split("=")
        if k in x:
            x[k] = type(X[k])(float(v))
        else:
            rest.append(a)
    s, p = sp.case(rest)
    return s, p, x


# ---- mech's solids --------------------------------------------------------------------------------------------------------------------------------------
def frame():
    """From the pod's frame (mech/pod.py: x along the track, y toward the ground looked at, z up) into the sending panel's (x to the right seen
    from the front, y up the panel, z out of its front, zero in the middle of the ground plane's front): p = R (q - c)."""
    a = json.load(open(os.path.join(MECH, "settings.json")))["antenna"]
    e = math.radians(a["tilt"])
    R = np.array([[-1.0, 0, 0], [0, math.sin(e), math.cos(e)], [0, math.cos(e), -math.sin(e)]])
    return R, np.array([-a["spacing"] / 2, a["y"], a["z"]]), a


def scene(folder):
    """[(name, colour, triangles (n, 3, 3) in the pod's frame)]"""
    d = os.path.join(MECH, "build", folder)
    if not os.path.exists(os.path.join(d, "scene.json")):
        raise SystemExit("no %s/scene.json: run python3 mech/build.py first" % d)
    out = []
    for f, name, colour in json.load(open(os.path.join(d, "scene.json")))["parts"]:
        b = open(os.path.join(d, f), "rb").read()
        n = struct.unpack("<I", b[80:84])[0]
        t = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3).astype(float)
        out.append((name, colour, t))
    return out


def write_stl(path, tri):
    with open(path, "wb") as f:
        f.write(b"DroneSAR antenna/sim/tol_solve.py".ljust(80) + struct.pack("<I", len(tri)))
        for t in tri:
            f.write(struct.pack("<12fH", 0, 0, 0, *t.ravel(), 0))


def volume(tri):
    return abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()) / 6


def middle_line(tri, step=2.5):
    """A lead's middle line from its tube of triangles: the corners in order of their way along the surface from one end, in slices."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    pts, inv = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    t = inv.reshape(-1, 3)
    i, j = np.concatenate([t[:, 0], t[:, 1], t[:, 2]]), np.concatenate([t[:, 1], t[:, 2], t[:, 0]])
    w = np.linalg.norm(pts[i] - pts[j], axis=1)
    g = coo_matrix((w, (i, j)), shape=(len(pts), len(pts)))
    far = dijkstra(g, directed=False, indices=0)
    d = dijkstra(g, directed=False, indices=int(np.argmax(far)))                   # from one end of the tube
    k = np.floor(d / step).astype(int)
    return np.array([pts[k == q].mean(axis=0) for q in range(k.max() + 1) if (k == q).sum() >= 3])


# ---- what is added to solve_panel.py's model ----------------------------------------------------------------------------------------------------------
def extras(mode, s, p, x, fdtd, csx, grid3, scratch, talk=True):
    """Bodies and mesh lines on top of solve_panel.build()'s. Returns the new (x, y, z) and the box that holds everything."""
    gx, gy, gz = (np.array(q) for q in grid3)
    f0 = p["f0"]
    from openEMS.physical_constants import EPS0
    kap = lambda er, td: 2 * np.pi * f0 * 1e9 * EPS0 * er * td                    # noqa: E731
    coarse = sp.C0 / (f0 + s["fspan"]) / s["coarse_div"]
    hf, gap, tp, half = p["h"], p["gap"], p["tp"], p["size"] / 2
    pair = mode == "pair"
    at = [(0.0, 0.0)] + ([(s["pair_x"], s["pair_y"])] if pair else [])
    lo = np.array([min(a[0] for a in at) - half, min(a[1] for a in at) - half, min(-hf - s["jack"], -s["fence_z"] if s["fence"] else 0)])      # solve_panel.py's own bodies
    hi = np.array([max(a[0] for a in at) + half, max(a[1] for a in at) + half, (gap + tp if mode in ("whole", "pair", "patch", "one", "quad") else s["stand"]) + s["fence"]])
    body_lo, body_hi = lo.copy(), hi.copy()
    said = []
    metal = csx.AddMetal("more_metal")
    air = csx.AddMaterial("more_air", epsilon=1.0)

    if x["mask"]:
        # A film too thin for the mesh, spread over the cell it lies in: that cell gets the permittivity that the film and the cell's air have
        # together, in series for the field across the film and side by side for the field along it. Inside the laminate's own cell the same,
        # with the laminate in the air's place.
        t, em = x["mask"], x["mask_er"]

        def film(name, z0, z1, er_rest, prio, tand=0.0):
            d = abs(z1 - z0)
            assert d > t, (name, d)
            across, along = d / (t / em + (d - t) / er_rest), (t * em + (d - t) * er_rest) / d
            m = csx.AddMaterial(name)
            m.SetIsotropy(False)
            m.SetMaterialProperty(epsilon=[along, along, across], kappa=[kap(along, tand)] * 2 + [kap(across, tand)])
            for ox, oy in at:
                m.AddBox([ox - half, oy - half, min(z0, z1)], [ox + half, oy + half, max(z0, z1)], priority=prio)
            said.append("%s: %.3f mm of mask in a cell of %.3f mm: permittivity %.3f across, %.3f along" % (name, t, d, across, along))
        zs = np.unique(np.round(gz, 5))
        nxt = lambda v, way: float(zs[np.searchsorted(zs, v + way * 1e-4) - (0 if way > 0 else 1)])      # noqa: E731
        if mode in ("whole", "pair", "patch", "one", "quad") and int(x["mask_where"]) & 1:
            film("mask_under_patches", gap, nxt(gap, -1), 1.0, 2)                  # the patch board's under side, in the air
            film("mask_over_patch_board", gap + tp, nxt(gap + tp, 1), 1.0, 2)      # its outside
        if int(x["mask_where"]) & 2:
            film("mask_on_ground", 0.0, nxt(0.0, 1), 1.0, 2)                       # the feed board's front: on the ground plane and in the slots
        # the back's lines are left bare: antenna/sim/lines.py has what mask and copper thickness do to them, and they nearly cancel

    if x["arms"]:
        petg = csx.AddMaterial("arm_petg", epsilon=x["arm_er"], kappa=kap(x["arm_er"], x["arm_td"]))
        new = int(x["arms"]) == 2                                                   # as mech/pod.py draws the arm since 2026-12-28: on two feet, open toward the panel's middle
        ant = json.load(open(os.path.join(MECH, "settings.json")))["antenna"]
        lift = float(ant["arm_air"]) if new else x["arm_gap"]
        q, zt, zw = p["hole_at"], -hf - lift, -hf - 4.0 - 1.5 - 5.0                 # the board's back or the gap under the arm; the tubes' middle (mech/pod.py, TUBE_W)
        if lift:
            gz = np.union1d(gz, [zt])
        for ox, oy in at:
            for cx in (ox - q, ox + q):
                rails = [(cx - 6, oy + 14, cx + 6, oy + q + 4), (cx - 6, oy - q - 4, cx + 6, oy - 14), (cx - 6, oy - 14, cx - 3, oy + 14)]
                if not new or float(ant["arm_open"]) < 6.0:                         # the rail on the +x side of the window: cut away in the new arm
                    rails.append((cx + (float(ant["arm_open"]) if new else 3.0), oy - 14, cx + 6, oy + 14))
                for a, b, c, d in rails:
                    petg.AddBox([a, b, zt - 4.0], [c, d, zt], priority=3)
                if new:
                    for v in (-q, q):                                               # the two feet, 6 mm across, round the screws
                        petg.AddCylinder([cx, oy + v, zt], [cx, oy + v, -hf], 3.0, priority=3)
                for v in (-32.0, 32.0):                                             # the ring round each tube, its foot on the strip, its ear toward the panel's middle
                    ear = -1 if v > 0 else 1
                    petg.AddCylinder([cx - 6, oy + v, zw], [cx + 6, oy + v, zw], 8.5, priority=3)
                    petg.AddBox([cx - 6, oy + v - 8.5, zw], [cx + 6, oy + v + 8.5, zt if new else zt - 0.5], priority=3)
                    petg.AddBox([cx - 6, oy + min(v, v + ear * 15.5), zw - 4], [cx + 6, oy + max(v, v + ear * 15.5), zw + 4], priority=3)
                    air.AddCylinder([cx - 7, oy + v, zw], [cx + 7, oy + v, zw], 5.05, priority=4)
        body_lo[2] = min(body_lo[2], zw - 8.5)
        said.append("arms: printed strips of permittivity %.2f, 4 mm thick, %s the feed board's back, at x = +-%.0f mm of each panel%s"
                    % (x["arm_er"], "%.2f mm off" % lift if lift else "on", q, "; as drawn since 2026-12-28: on two feet of 6 mm at the screws, open toward the panel's middle" if new else ""))

    if x["tubes"]:
        glass = csx.AddMaterial("tube_glass", epsilon=x["tube_er"], kappa=kap(x["tube_er"], x["tube_td"]))
        zw = -hf - 4.0 - 1.5 - 5.0
        if pair:
            mid = s["pair_x"] / 2
            x0, x1 = mid - 160.0, mid + 160.0                                       # 320 mm long, about the pod's middle (mech/settings.json, tube.long)
        else:
            x0, x1 = -half - 25.0, half + 25.0                                      # cut off 25 mm past the panel's edges
        for v in (-32.0, 32.0):
            glass.AddCylinder([x0, v, zw], [x1, v, zw], 5.0, priority=5)
            air.AddCylinder([x0 - 1, v, zw], [x1 + 1, v, zw], 4.0, priority=6)
        body_lo[0], body_hi[0], body_lo[2] = min(body_lo[0], x0), max(body_hi[0], x1), min(body_lo[2], zw - 5.0)
        said.append("tubes: glass of permittivity %.1f, from x = %.0f to %.0f mm" % (x["tube_er"], x0, x1))

    if x["plugs"] and mode == "whole":
        g = sp.geometry("whole", p)
        zj = -hf - s["jack"]
        for n, (jx, jy) in g["jacks"].items():
            metal.AddCylinder([jx, jy, zj - 12.0], [jx, jy, zj + 5.0], 4.0, priority=11)      # the nut over the thread, the body behind it
        body_lo[2] = min(body_lo[2], zj - 12.0)
        said.append("plugs: 12 mm of metal, 8 mm across, on each jack")

    if (x["pod"] or x["x6"]) and pair:
        gx, gy, gz = pod_bodies(s, p, x, csx, (gx, gy, gz), coarse, scratch, said, body_lo, body_hi)

    # ---- the space: at least `air` and the absorber's 8 cells beyond every body
    def reach(g, a, b):
        far = s["air"] + 8 * coarse
        out = list(g)
        while out[0] > a - far:
            out.insert(0, out[0] - coarse)
        while out[-1] < b + far:
            out.append(out[-1] + coarse)
        return np.array(out)
    lim_lo, lim_hi = body_lo.copy(), body_hi.copy()
    if x["pod"] or x["x6"]:                                                         # the aircraft runs on out of the space, into the absorber
        lim_lo[1], lim_hi[1], lim_lo[2] = -x["below"], x["above"], -x["behind"]
        lim_lo[0], lim_hi[0] = min(lo[0], body_lo[0]), max(hi[0], body_hi[0])
    old = (len(gx), len(gy), len(gz))
    gx, gy, gz = reach(np.unique(gx), lim_lo[0], lim_hi[0]), reach(np.unique(gy), lim_lo[1], lim_hi[1]), reach(np.unique(gz), lim_lo[2], lim_hi[2])
    grid = csx.GetGrid()
    for d, v in zip("xyz", (gx, gy, gz)):
        grid.ClearLines(d)
        grid.AddLine(d, v)
    if talk:
        for q in said:
            print("  " + q)
        if (len(gx), len(gy), len(gz)) != old:
            print("  the space grown from %d x %d x %d to %d x %d x %d lines" % (old + (len(gx), len(gy), len(gz))))
    return (gx, gy, gz), (lim_lo, lim_hi)


def pod_bodies(s, p, x, csx, grid3, coarse, scratch, said, body_lo, body_hi):
    """The pod's solids (mech/build/pod) and the aircraft's (mech/build/flying) in the sending panel's frame."""
    gx, gy, gz = grid3
    R, c, A = frame()
    if abs(s["pair_x"] + A["spacing"]) > 1e-6 or s["pair_y"]:
        raise SystemExit("the pod has its receiving panel at pair_x=%g" % -A["spacing"])
    f0 = p["f0"]
    from openEMS.physical_constants import EPS0
    kap = lambda er, td: 2 * np.pi * f0 * 1e9 * EPS0 * er * td                    # noqa: E731
    petg = csx.AddMaterial("pod_petg", epsilon=x["arm_er"], kappa=kap(x["arm_er"], x["arm_td"]))
    wood = csx.AddMaterial("pod_wood", epsilon=WOOD[0], kappa=kap(*WOOD))
    metal = csx.AddMetal("pod_metal")
    jit = np.array([0.0137, 0.0071, 0.0093])                                       # CSXCAD's test for "inside" fails on planes through round numbers
    to = lambda v: (v - c) @ R.T + jit                                             # noqa: E731
    os.makedirs(scratch, exist_ok=True)
    count = {"petg": 0, "wood": 0, "metal": 0, "lead": 0, "box": 0}
    rng = np.random.default_rng(1)

    def poly(prop, name, tri, prio):
        f = os.path.join(scratch, "%03d.stl" % sum(count.values()))
        write_stl(f, tri)
        q = prop.AddPolyhedronReader(f, priority=prio)
        if not q.ReadFile():
            raise SystemExit("CSXCAD does not read %s" % name)
        a, b = tri.reshape(-1, 3).min(axis=0), tri.reshape(-1, 3).max(axis=0)
        pts = a + (b - a) * rng.random((1500, 3))
        got = np.mean([q.IsInside(list(v)) for v in pts]) * np.prod(b - a)
        if abs(got / volume(tri) - 1) > 0.2:
            print("  WARNING: %s is %.0f mm3 by its triangles and %.0f as CSXCAD has it" % (name, volume(tri), got))

    def brick(name, tri):
        """A metal body as the box round it in the pod's frame, no thinner than THICK any way."""
        v = tri.reshape(-1, 3)
        a, b = v.min(axis=0), v.max(axis=0)
        for k in range(3):
            if b[k] - a[k] < THICK:
                m = (a[k] + b[k]) / 2
                a[k], b[k] = m - THICK / 2, m + THICK / 2
        q = metal.AddBox(list(a), list(b), priority=8)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R, -R @ c
        q.AddTransform("Matrix", M)

    S = [(n, col, t) for n, col, t in scene("pod") if not n.startswith(("tx panel", "rx panel", "tx patch", "rx patch", "tx arm", "rx arm", "tube", "pi "))
         and not (n == "fence" and col == "aluminium")]
    plastic_only = x["pod"] == 2
    if x["pod"]:
        for n, col, t in S:
            kind = MATTER.get(col)
            if kind == "petg":
                if x["side_metal"] and n.startswith("side plate"):                  # a variant: the two plates beside the stack of aluminium, as docs/MECHANICS.md weighs for stiffness
                    poly(metal, n, to(t), 8)
                    count["box"] += 1
                    continue
                if x["pod"] == 3:
                    continue
                poly(petg, n, to(t), 3)
                count["petg"] += 1
            elif kind == "metal" and not plastic_only:
                if n == "heat plate":
                    continue                                                        # below, with the head
                brick(n, t)
                count["box"] += 1
        if not plastic_only:
            # the boards, which the scene does not hold as solids: metal slabs. The head with its pad and heat plate under it and its covers on it; the digitizer with
            # the parts under it; the Raspberry Pi, whose parts look down. (mech/pod.py: T, Z_DIGI, Z_PI; mech/settings.json)
            st = json.load(open(os.path.join(MECH, "settings.json")))
            head, digi = (json.load(open(os.path.join(MECH, "build", n + ".json"))) for n in ("head", "digitizer"))
            W, H = head["size"]
            zd = -1.6 - st["gap_boards"]
            zpi = zd - 1.6 - st["gap_pi"]
            pl = st["plate"]
            slabs = [("head, pad, heat plate", [-W / 2, -H / 2, -1.6 - pl["pad"] - pl["t"]], [W / 2, H / 2, 0.0]),
                     ("the head's covers", [-W / 2 + 4, -H / 2 + 4, 0.0], [W / 2 - 4, H / 2 - 4, 6.0]),
                     ("digitizer", [-W / 2, H / 2 - digi["size"][1], zd - 1.6 - 3.0], [W / 2, H / 2, zd])]
            pi = [t for n, col, t in scene("pod") if n == "pi board"][0].reshape(-1, 3)
            a, b = pi.min(axis=0), pi.max(axis=0)
            slabs.append(("Raspberry Pi", [a[0], a[1], a[2] - 3.0], [b[0], b[1], b[2]]))
            for n, col, t in scene("pod"):
                if n in ("pi usb", "pi ethernet") and x["stack"]:
                    brick(n, t)
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = R, -R @ c
            for n, a, b in slabs if x["stack"] else []:
                metal.AddBox(a, b, priority=8).AddTransform("Matrix", M)
                count["box"] += 1
            # the heat plate's wing: a sheet 2 mm thick that stands up past the head's west edge, square to the track. On the nearest of the mesh's planes
            xw = -W / 2 - pl["wing"] + pl["t"] / 2
            z0 = -1.6 - pl["pad"] - pl["t"]
            y0, y1 = H / 2 - pl["south"], H / 2 - pl["north"]
            corners = to(np.array([[xw, y0, z0], [xw, y1, z0], [xw, y1, z0 + pl["rise"]], [xw, y0, z0 + pl["rise"]]]))
            xs = float(gx[np.argmin(abs(gx - corners[0, 0]))])
            if x["stack"]:
                metal.AddPolygon([list(corners[:, 1]), list(corners[:, 2])], "x", xs, priority=8)
                brick("the plate out to its wing", np.array([[[-W / 2 - pl["wing"], y0, z0], [-W / 2, y1, z0], [-W / 2, y1, z0 + pl["t"]]]]))
            said.append(("" if x["stack"] else "LEFT OUT, with the three boards: ") + "the heat plate's wing: a sheet at x = %.2f mm, y %.0f to %.0f, z %.0f to %.0f" % (xs, corners[:, 1].min(), corners[:, 1].max(), corners[:, 2].min(), corners[:, 2].max()))
            if x["walls"]:
                # a VARIANT, not what is drawn: a metal sheet on each side of the stack, between it and the panel, square to the track, where the printed side plates stand.
                # Each on the nearest of the mesh's planes. A lead that crosses one is joined to it there, as by a bulkhead jack.
                for sgn in (-1, 1):
                    xs = float(gx[np.argmin(abs(gx - (s["pair_x"] / 2 + sgn * x["wall_x"])))])
                    y0, y1, z0, z1 = -p["size"] / 2, p["size"] / 2, -x["wall_z"], -x["wall_top"]
                    metal.AddPolygon([[y0, y1, y1, y0], [z0, z0, z1, z1]], "x", xs, priority=8)
                    said.append("a wall of metal (a variant): a sheet at x = %.2f mm, y %.0f to %.0f, z %.0f to %.0f" % (xs, y0, y1, z0, z1))
            # the four leads as wires, from the head's edge to each panel's jack
            g = sp.geometry("whole", p)
            for n, col, t in S:
                if MATTER.get(col) != "lead" or not x["leads"]:
                    continue
                line = to(middle_line(t))
                which = n.split("lead ")[1]
                nuts = [to(tt).reshape(-1, 3).mean(axis=0) for nn, cc, tt in S if nn == which + " sma nut"]
                ends = sorted(nuts, key=lambda q: np.linalg.norm(q - line[0]))      # the nut at the line's start, the nut at its end
                l = st["leads"][which.replace(" ", "_")]
                jx, jy = g["jacks"][l["net"]]
                ox = 0.0 if l["panel"] == "tx" else s["pair_x"]
                jack = np.array([ox + jx, jy, -p["h"] - s["jack"] + 1.0])           # inside the jack's metal, behind its port
                hd = head["parts"][l["head"]]["pads"][0][1:3]
                edge = np.array([hd[0] - W / 2, H / 2 - hd[1], -0.8])
                edge = np.clip(edge, [-W / 2 + 2, -H / 2 + 2, -0.8], [W / 2 - 2, H / 2 - 2, -0.8])
                edge = to(edge[None])[0]
                near_jack = np.linalg.norm(line[0] - jack) < np.linalg.norm(line[-1] - jack)
                pts = np.vstack([jack, ends[0], line, ends[-1], edge]) if near_jack else np.vstack([edge, ends[0], line, ends[-1], jack])
                metal.AddCurve([list(pts[:, 0]), list(pts[:, 1]), list(pts[:, 2])], priority=9)
                count["lead"] += 1
    if x["x6"]:
        for n, col, t in scene("flying"):
            if x["legs_only"] and n != "aircraft leg":
                continue
            if n.startswith("x6 plate"):
                poly(wood, n, to(t), 3)
                count["wood"] += 1
            elif n.startswith("x6 hook"):
                poly(petg, n, to(t), 3)
                count["petg"] += 1
            elif n in ("aircraft rail", "aircraft leg"):
                # a tube as a solid rod along its own axis: mech draws the rails hollow, and a wall of 1 mm is lost between cells of 2.6 mm
                v = np.unique(to(t).reshape(-1, 3).round(3), axis=0)
                m = v.mean(axis=0)
                ax = np.linalg.svd(v - m, full_matrices=False)[2][0]
                al = (v - m) @ ax
                rad = float(np.linalg.norm((v - m) - np.outer(al, ax), axis=1).max())
                metal.AddCylinder(list(m + al.min() * ax), list(m + al.max() * ax), rad, priority=8)
                count["metal"] += 1
            elif n in ("aircraft hanger", "aircraft battery hanger", "aircraft battery plate", "aircraft battery"):
                brick(n, t)
                count["box"] += 1
    said.append("from mech's scenes: %d printed bodies, %d of wood, %d rails and legs as solid rods, %d metal bodies as boxes, %d leads as wires" % (
        count["petg"], count["wood"], count["metal"], count["box"], count["lead"]))
    return gx, gy, gz


# ---- the solve ------------------------------------------------------------------------------------------------------------------------------------------
def run(mode, name, s, p, x, dry=False):
    if mode not in ("whole", "pair", "patch"):
        raise SystemExit("whole, pair or patch")
    if os.path.exists(os.path.join(OUT, name + ".json")) and not dry:
        raise SystemExit("%s is solved already: a result is not written over" % name)
    path = os.path.join(sp.TMP, name)
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    if x["f7"]:
        sp.FREQS = list(F7)
    fdtd, csx, ports, ends, nf, grid3, moved = sp.build(mode, s, p)
    more = any(x[k] for k in ("arms", "tubes", "plugs", "mask", "pod", "x6"))
    box = None
    if more:
        grid3, box = extras(mode, s, p, x, fdtd, csx, grid3, os.path.join(sp.TMP, name + "_stl"))
    gx, gy, gz = grid3
    cells = len(gx) * len(gy) * len(gz)
    print("%s: %d x %d x %d = %.2f M cells; smallest steps %.3f, %.3f, %.3f mm; edges without lines of their own: %d in x, %d in y"
          % (name, len(gx), len(gy), len(gz), cells / 1e6, np.diff(gx).min(), np.diff(gy).min(), np.diff(gz).min(), len(moved[0]), len(moved[1])), flush=True)
    far_ok = mode in ("whole", "pair") and not x["x6"]                              # the aircraft runs out through the walls: no far field of that
    if more and far_ok:                                                              # a box of its own round everything that was added
        m = 5.0
        lo, hi = box
        nf = fdtd.CreateNF2FFBox(name="nfall", start=[max(lo[0] - m, gx[9]), max(lo[1] - m, gy[9]), max(lo[2] - m, gz[9])],
                                 stop=[min(hi[0] + m, gx[-10]), min(hi[1] + m, gy[-10]), min(hi[2] + m, gz[-10])], frequency=sp.FREQS, opt_resolution=[2.0] * 3)
    g = sp.geometry(mode, p)
    for n, v in zip("HV", g["sig_vias"]):
        if n in ports and mode != "patch":
            got = sp.shorts(csx, gx, gy, 0.0, [v], {"pin": g["jacks"][n], "ground": (p["size"] / 2 - 2, 2 - p["size"] / 2)})
            if got != {"pin"}:
                raise SystemExit("the %s jack's line on the front reaches %s in the mesh: wants the pin and nothing else" % (n, sorted(got) or "nothing"))
            farp = {str(q[1:3]): q[3:5] for q in g["ends"] if q[0] == n}
            got = sp.shorts(csx, gx, gy, -p["h"], [v], farp)
            if got != set(farp):
                raise SystemExit("the %s network on the back reaches %s in the mesh, wants %s" % (n, sorted(got), sorted(farp)))
    if dry:
        if os.environ.get("EM_XML"):
            csx.Write2XML(os.path.join(sp.TMP, name + ".xml"))
        shutil.rmtree(path, ignore_errors=True)
        return
    t0 = time.time()
    fdtd.Run(path, cleanup=True, verbose=1, numThreads=int(os.environ.get("EM_THREADS", "2")))
    took = time.time() - t0
    f = np.linspace(4.8e9, 6.8e9, 401)
    n = "HV"[int(s["drive"]) - 1]
    d = ports[n]
    for q in ports.values():
        q.CalcPort(path, f)
    inc, ref = (d.uf_inc, d.uf_ref) if mode == "patch" else sp.waves(d, f, s["port_l"])
    cj = lambda v: [[float(a.real), float(a.imag)] for a in v]                    # noqa: E731
    res = dict(name=name, mode=mode, s=s, p=p, x=x, cells=cells, seconds=round(took), f=f.tolist(), s11=cj(ref / inc))
    o = ports["HV"[1 - "HV".index(n)]]
    if mode == "patch":
        res["s21"], res["way"] = cj(o.uf_ref / inc), d.way
    else:
        out2 = sp.waves(o, f, s["port_l"])[1]
        res["s21"] = cj(out2 / inc)
    if mode == "pair":
        res["out"] = {k: cj(sp.waves(q, f, s["port_l"])[1] / inc) for k, q in ports.items() if k != n}
    os.makedirs(OUT, exist_ok=True)
    if far_ok:
        st = float(x["ang"])
        th, ph = np.arange(0.0, 180.0 + st / 2, st), np.arange(0.0, 360.0, st if st <= 1.5 else st * 5 / 3)
        r = nf.CalcNF2FF(path, sp.FREQS, th, ph, center=[0, 0, 0.0], read_cached=False)
        res["theta"], res["phi"], res["far"] = th.tolist(), ph.tolist(), {}
        keep = {}
        for i, fq in enumerate(sp.FREQS):
            uinc = np.interp(fq, f, abs(inc))
            pinc = 0.5 * uinc ** 2 / 50.0
            pin = pinc * (1 - np.interp(fq, f, abs(ref / inc)) ** 2)
            other = 0.5 * np.interp(fq, f, abs(out2)) ** 2 / 50.0
            et, ep = np.array(r.E_theta[i]), np.array(r.E_phi[i])
            q = np.sqrt(r.Dmax[i] / np.max(np.abs(r.E_norm[i])) ** 2)               # to sqrt(directivity), as solve_panel.py keeps it
            keep["et%d" % i], keep["ep%d" % i] = (et * q).astype(np.complex64), (ep * q).astype(np.complex64)
            res["far"]["%.4f" % (fq / 1e9)] = dict(dmax=float(r.Dmax[i]), eff=float(r.Prad[i] / pin), mismatch=float(pin / pinc), other=float(other / pinc))
            keep["pinc%d" % i] = pinc
        np.savez_compressed(os.path.join(OUT, name + "_far.npz"), **keep)
        if mode == "whole" and not more:
            sp.fields(path, name, inc, f)                                           # the fields on the box, for couple.py: in the scratch folder
    json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
    if not x["keep"]:
        shutil.rmtree(path, ignore_errors=True)
        shutil.rmtree(os.path.join(sp.TMP, name + "_stl"), ignore_errors=True)
    print(sp.summary(res), flush=True)


def as_it_is(mode, name, s, p, x, dry=False):
    """Any other of solve_panel.py's modes (feed, quad, one ...) with the bodies added: its own solve() on a build() that adds them."""
    if os.path.exists(os.path.join(OUT, name + ".json")) and not dry:
        raise SystemExit("%s is solved already: a result is not written over" % name)
    own = sp.build

    def build(m, s_, p_):
        fdtd, csx, ports, ends, nf, grid3, moved = own(m, s_, p_)
        grid3, _ = extras(m, s_, p_, x, fdtd, csx, grid3, os.path.join(sp.TMP, name + "_stl"))
        return fdtd, csx, ports, ends, nf, grid3, moved
    sp.build = build
    sp.solve(mode, name, s, p, dry)
    if not dry:                                                                     # what was added, beside the result
        r = json.load(open(os.path.join(OUT, name + ".json")))
        r["x"] = x
        json.dump(r, open(os.path.join(OUT, name + ".json"), "w"))


def main(argv):
    if not argv or argv[0] == "show":
        for n in argv[1:]:
            print(sp.summary(json.load(open(os.path.join(OUT, n + ".json")))))
        return 0
    dry = argv[0] == "dry"
    if dry:
        argv = argv[1:]
    s, p, x = case(argv[2:])
    (run if argv[0] in ("whole", "pair", "patch") else as_it_is)(argv[0], argv[1], s, p, x, dry)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
