#!/usr/bin/env python3
"""The panel of four solved whole in 3D (openEMS, FDTD), from the generator's own copper (antenna/gen/panel.py). COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    nice -n 19 $PY antenna/sim/solve_panel.py coax  NAME [key=value ...]        the jack's own port and coax alone (a minute): is it 50 ohm?
    nice -n 19 $PY antenna/sim/solve_panel.py launch NAME [...]           a jack, its coplanar line, its via and 9 mm of 50 ohm line (2 minutes)
    nice -n 19 $PY antenna/sim/solve_panel.py pair  NAME pair_x=150 [fence=20]   two whole panels, the first one driven
    nice -n 19 $PY antenna/sim/solve_panel.py quad  NAME [drive=2]        the panel's four patches, each slot with a port of its own and no network: what neighbours do
    nice -n 19 $PY antenna/sim/solve_panel.py patch NAME [drive=2]        one patch on a board of its own, 60 mm square: what the patch is tuned with (5 minutes)
    nice -n 19 $PY antenna/sim/solve_panel.py one   NAME [drive=2]        one patch alone on the panel's own mesh, a straight line to each slot
    nice -n 19 $PY antenna/sim/solve_panel.py bar   NAME drive=2          the upper V bar with its transformer alone; arm: and the line round to the jack
    nice -n 19 $PY antenna/sim/solve_panel.py feed  NAME [drive=2] [...]        one feed network without slots or patches, 50 ohm where each
                                                                          slot's middle would be (minutes): match, balance, phase
    nice -n 19 $PY antenna/sim/solve_panel.py whole NAME [drive=2] [...]        everything: match, port to port, beams, sideways, backwards
    $PY antenna/sim/solve_panel.py show [NAME ...]
    ... dry MODE NAME ...                                                 the mesh only

drive=1 is the H jack, 2 the V jack. EM_THREADS sets the threads (2). Keys are the solver's below and the generator's own.

What is in the model: the laminates with their dielectric loss (right at the band's middle), slots, lines, vias, both jacks as square
coax in a metal body 9.5 mm high with their legs and pins standing 0.8 mm out of the front, nylon posts, metal posts and screws in the
four corners. What is not: copper's loss and thickness (feed.py has the loss: add 0.04 dB a cm of line), solder mask, cables, the aircraft.
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "gen"))
import panel as gen                                     # noqa: E402

OUT = os.path.join(HERE, "results")
TMP = os.environ.get("EM_SCRATCH") or os.path.join(HERE, "out")
C0 = 299.792458                                         # mm GHz
BAND = (5.650, 5.7875, 5.925)                           # GHz: C-band's ends and middle, for results stored before the generator knew of another
FREQS = [5.650e9, 5.71875e9, 5.7875e9, 5.85625e9, 5.925e9]      # where the fields are kept; main() sets them for another band


def freqs(p):
    """Where the fields are kept: five frequencies across the band, Hz."""
    return [1e9 * (p["flo"] + (p["fhi"] - p["flo"]) * k / 4) for k in range(5)]


def band3(p):
    return tuple(p.get(k, v) for k, v in zip(("flo", "f0", "fhi"), BAND))



S = dict(
    fspan=2.5, edge=0.15, fine=0.60, coarse_div=16, nz=3, ngap=6, under=1,       # GHz; mesh as in element.py: at edges, on the boards, in air
    air=14.0, end=1e-4, max_steps=80000, drive=1,
    jack=9.5, coax_in=1.31, coax_out=4.0, body=6.35, er_c=2.05,        # the jack: square coax of 50 ohm (coax mode says what the mesh makes of it)
    port_l=0.206,                                       # nH: what the port itself puts in series (coax mode says: +7.5j ohm at 5.79 GHz); taken off again
    stand=0.8,                                          # legs and pins out of the front
    back=0.0,                                           # a metal plate this far behind the feed board, 0: none
    metal_posts=1,
    slot_fine=0.0,                                      # cells no wider than this around the slots, mm; 0: as everywhere. 0.35 is what a patch's match needs
    ends=0,                                             # `feed`: 1: driven from the four slots' places together, as the patches do when they receive
    px=0.0, py=0.0,                                     # the patch board misplaced by this much over the feed board
    pair_x=0.0, pair_y=0.0,                             # `pair`: the second panel's centre from the first's
    fence=0.0,                                          # `pair`: a metal sheet half way between them, this far out past the patch boards
    fence_t=0.0, fence_z=0.0,                           # its thickness (0: none); how far behind the feed board's ground it reaches (0: as far as the jacks)
    fence_hole=0.0, hole_y=32.0, hole_z=-11.0,          # two holes in it for the pod's tubes: across, at y = +- and z
)


def case(argv):
    s, rest = dict(S), []
    for a in argv:
        k, v = a.split("=")
        if k in s:
            s[k] = type(S[k])(float(v))
        else:
            rest.append(a)
    return s, gen.case(rest)


class Mesh:
    """Lines for one axis. Each metal edge gets two of its own, a third of a cell inside the metal and two thirds outside, in the order
    in which they are asked for. Two edges whose metals overlap by less than two such steps (a slot 0.8 wide over a line 1.12 wide)
    share the line in the overlap. An edge that still finds no room makes do with the nearest line: it is counted and can be listed."""

    def __init__(self, e):
        self.e, self.items, self.moved = e, [], []

    @property
    def q(self):
        return [v for it in self.items for v in it["lines"]]

    @property
    def pairs(self):
        return [c for it in self.items for c in it["cells"]]

    def room(self, v, least, but=()):
        return all(abs(v - a) >= least - 1e-9 for it in self.items if it not in but for a in it["lines"])

    def there(self, v):
        """a line that is there already and serves for v, or None"""
        return next((a for a in self.q if abs(v - a) < 0.35 * self.e), None)

    def edge(self, pos, side):
        """side +1: the metal lies below pos; -1: above it."""
        e = self.e
        for it in self.items:
            if any(abs(pos - w) < 0.35 * e and side == s for w, s in it["edges"]):
                return
        for it in self.items:                                                       # metals that overlap by a little: one line inside both
            if it["kind"] == "edge":
                w, s = it["edges"][0]
                over = (pos - w) * side                                             # by how much this metal reaches past the other's edge
                if s == -side and 0.3 * e < over < 2.4 * e:
                    a, b = min(pos, w), max(pos, w)
                    d = (b - a) / 2
                    new = [a - 2 * d, (a + b) / 2, b + 2 * d]
                    if all(self.room(v, 1.2 * e, but=(it,)) for v in new):
                        it.update(kind="two", edges=[(w, s), (pos, side)], lines=new, cells=[(new[0], new[1]), (new[1], new[2])])
                        return
                d = abs(pos - w)
                if s == side and 1.2 * e < d < 3.2 * e:                              # two ends one behind the other: they share the line between
                    a = min(pos, w) if side > 0 else max(pos, w)
                    new = [a - side * d / 3, a + side * 2 * d / 3, a + side * 5 * d / 3]
                    if all(self.room(v, 1.2 * e, but=(it,)) for v in new):
                        it.update(kind="two", edges=[(w, s), (pos, side)], lines=new, cells=[tuple(sorted(new[:2])), tuple(sorted(new[1:]))])
                        return
        two = [pos - side * e, pos + side * 2 * e]
        old = [self.there(v) for v in two]
        if all(w is not None or self.room(v, 1.3 * e) for v, w in zip(two, old)):
            now = [v if w is None else w for v, w in zip(two, old)]
            # a line of its own only: one that other edges lean on may not be moved by a "two" later
            self.items.append(dict(kind="edge" if old == [None, None] else "leaning", edges=[(pos, side)],
                                   lines=[v for v, w in zip(two, old) if w is None], cells=[(min(now), max(now))]))
            return
        self.moved.append(round(pos, 3))
        if self.room(pos, 1.2 * e):
            self.items.append(dict(kind="line", edges=[(pos, side)], lines=[pos], cells=[]))

    def gap(self, a, b):
        """A narrow gap: metal below a and above b. One line in its middle and one inside each edge, a quarter of the gap deep, so that
        both edges sit a third of the way into their cells."""
        g = (b - a) / 4
        self.items.append(dict(kind="gap", edges=[(a, 1), (b, -1)], lines=[a - g, a + 2 * g, b + g], cells=[(a - g, a + 2 * g), (a + 2 * g, b + g)]))

    def line(self, pos, least=None):
        if self.room(pos, least or 1.4 * self.e):
            self.items.append(dict(kind="line", edges=[], lines=[pos], cells=[]))

    def fill(self, lo, hi, fine, coarse, far, zones=(), zfine=0.0):
        """Lines no wider apart than `fine` from lo to hi (the boards), growing to `coarse` over `far` beyond."""
        from CSXCAD.SmoothMeshLines import SmoothMeshLines
        q = sorted(self.q)
        keep = np.array(q)

        def free(v):
            """no filled line inside an edge's own cell, none closer than e to a line that is there"""
            d = np.abs(keep - v).min()
            if d > 1e-4 and any(a + 1e-4 < v < b - 1e-4 for a, b in self.pairs):
                return False
            return d < 1e-4 or d > 0.8 * self.e                                    # 1e-4: the filled lines are rounded, the kept ones are not
        start = set(q) | {lo - 1.0, hi + 1.0}
        if zfine:                                                                   # finer where the slots are: cells there no wider than zfine
            one = []
            for a, b in sorted(zones):
                if one and a <= one[-1][1] + zfine:
                    one[-1][1] = max(b, one[-1][1])
                else:
                    one.append([a, b])
            for a, b in one:
                in_ = sorted({a, b} | {v for v in q if a < v < b})
                for u, v in zip(in_, in_[1:]):
                    n = int(np.ceil((v - u) / zfine - 1e-6))
                    start |= {w for w in np.linspace(u, v, n + 1)[1:-1] if free(w)}
        mid = SmoothMeshLines(np.array(sorted(start)), fine, 1.4)
        mid = [v for v in mid if free(v)]
        x = SmoothMeshLines(np.array(sorted(set(np.round(mid + [lo - far, hi + far], 5)))), coarse, 1.35)
        x = np.array([v for v in x if free(v) or v < lo - 1.0 or v > hi + 1.0])
        lost = [round(float(v), 3) for v in q if np.abs(x - v).min() > 1e-4]
        if lost:                                                                    # it happened: every line on a third was dropped, without a word
            raise ValueError("lines asked for that are not in the mesh: %s" % lost)
        return x


def xy(poly):
    """A shapely polygon's outline as openEMS wants it."""
    c = np.array(poly.exterior.coords)[:-1]
    return [c[:, 0], c[:, 1]]


def lone(p):
    """The panel's upper right patch with its two slots, and a straight 50 ohm line 14 mm long to each: moved to the middle of a small board."""
    from shapely.geometry import Point
    g = gen.geometry(p)
    X0, Y0 = p["dx"] / 2, p["dy"] / 2
    yh, yv = Y0 - p["off"], Y0 + p["tee"]
    H = g["back"]["H"].intersection(gen.rect(X0 - 2, yh - 2, X0 + 12, yh + 2)).union(gen.seg((X0 - 14, yh), (X0, yh), p["w50"]))
    V = g["back"]["V"].intersection(gen.rect(X0 - 2, yv - 12, X0 + 2, yv + 2)).union(gen.seg((X0, yv), (X0, yv + 14), p["w50"]))
    g.update(patches=[q for q in g["patches"] if q.contains(Point(X0, Y0))], slots=[q for q in g["slots"] if q.centroid.distance(Point(X0, Y0)) < 10],
             back={"H": H, "V": V}, jacks={}, dc_ends={}, sig_vias=[], gnd_vias=[], holes=[], posts=[], back_gnd=[], cpw=[], ends=[])
    assert len(g["patches"]) == 1 and len(g["slots"]) == 2 and H.geom_type == V.geom_type == "Polygon"
    g = shifted(g, -X0, -Y0)
    g["single"] = [("H", -14.0, -p["off"], 14.0), ("V", 0.0, p["tee"] + 14.0, 14.0)]
    p["size"] = 60.0
    return g


def geometry(mode, p):
    """The generator's copper; for `launch`, the H jack alone on a board 36 mm square with a plain 50 ohm line 9 mm long from its via."""
    if mode == "patch":
        return lone(p)
    if mode != "launch":
        return gen.geometry(p, slots=mode in ("whole", "one"))
    from shapely.geometry import Point
    g = gen.geometry(dict(p, size=90.0), slots=False)
    p["size"] = 36.0
    (vx, vy), x1 = g["sig_vias"][0], -16.5
    g["back"]["H"] = Point(vx, vy).buffer(p["via_pad"] / 2, 32).union(gen.seg((vx, vy), (x1, vy), p["w50"]))
    g["ends"] = [("H", -1, 0, x1, vy)]
    g["gnd_vias"] = [v for v in g["gnd_vias"] if v not in g["dc_ends"].values()]
    return g


def shifted(g, ox, oy):
    """The same copper somewhere else on the plane."""
    from shapely.affinity import translate
    m = lambda q: translate(q, ox, oy)                                             # noqa: E731
    pt = lambda v: (v[0] + ox, v[1] + oy) + tuple(v[2:])                           # noqa: E731
    out = dict(g)
    for k in ("back_gnd", "slots", "patches", "cpw"):
        out[k] = [m(q) for q in g[k]]
    for k in ("sig_vias", "gnd_vias", "holes", "posts"):
        out[k] = [pt(v) for v in g[k]]
    out["back"] = {n: m(q) for n, q in g["back"].items()}
    out["front_sig"], out["outline"] = m(g["front_sig"]), m(g["outline"])
    out["jacks"], out["dc_ends"] = {n: pt(v) for n, v in g["jacks"].items()}, {n: pt(v) for n, v in g["dc_ends"].items()}
    out["ends"] = [q[:3] + pt(q[3:5]) for q in g["ends"]]
    out["at"] = (ox, oy)
    return out


def build(mode, s, p):
    from CSXCAD import ContinuousStructure
    from CSXCAD.SmoothMeshLines import SmoothMeshLines
    from openEMS import openEMS
    from openEMS.physical_constants import EPS0
    from shapely.geometry import Point

    f0 = p["f0"]
    coarse = C0 / (f0 + s["fspan"]) / s["coarse_div"]
    fdtd = openEMS(EndCriteria=s["end"], NrTS=int(s["max_steps"]))
    fdtd.SetGaussExcite(f0 * 1e9, s["fspan"] * 1e9)
    fdtd.SetBoundaryCond(["PML_8"] * 6)
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    grid = csx.GetGrid()
    grid.SetDeltaUnit(1e-3)
    kap = lambda er, td: 2 * np.pi * f0 * 1e9 * EPS0 * er * td                    # noqa: E731
    pair = mode == "pair"
    quad = mode == "quad"
    one = mode == "one" or quad
    whole = mode in ("whole", "patch") or pair or one
    G = [shifted(geometry("whole" if pair or one else mode, p), 0.0, 0.0)]
    if s["px"] or s["py"]:
        from shapely.affinity import translate
        G[0]["patches"] = [translate(q, s["px"], s["py"]) for q in G[0]["patches"]]
    if pair:
        G.append(shifted(G[0], s["pair_x"], s["pair_y"]))
    hf, gap, tp, half = p["h"], p["gap"], p["tp"], p["size"] / 2
    e = s["edge"]
    X, Y = Mesh(e), Mesh(e)
    drive = "HV"[int(s["drive"]) - 1]
    nets = "HV" if whole else drive
    top = gap + tp if whole else 0.0

    feed = csx.AddMaterial("feed_board", epsilon=p["er"], kappa=kap(p["er"], p["tand"]))
    metal = csx.AddMetal("copper")
    hole = csx.AddMaterial("cut", epsilon=1.0)
    ptfe = csx.AddMaterial("ptfe", epsilon=s["er_c"])
    if whole:
        board = csx.AddMaterial("patch_board", epsilon=p["er_p"], kappa=kap(p["er_p"], p["tand_p"]))
        nylon = csx.AddMaterial("nylon", epsilon=3.3, kappa=kap(3.3, 0.02))
    for g in G:
        ox, oy = g["at"]
        feed.AddBox([ox - half, oy - half, -hf], [ox + half, oy + half, 0], priority=1)
        if whole:
            board.AddBox([ox - half, oy - half, gap], [ox + half, oy + half, gap + tp], priority=1)
            for x, y, d in g["posts"]:
                nylon.AddCylinder([x, y, -hf - 2.5], [x, y, top + 2.0], p["post_od"] / 2, priority=5)

    # ---- the mesh's edges, the most important first: the jacks' narrow gaps, patches, slots, line widths
    for g in G:
        for n in g["jacks"] and nets:
            jy = g["jacks"][n][1]
            w = p["wc"] / 2
            Y.gap(jy + w, jy + w + p["gc"]), Y.gap(jy - w - p["gc"], jy - w)
    for g in G if whole else []:
        for q in g["patches"]:
            a, b, c, d = q.bounds
            X.edge(a, -1), X.edge(c, 1), Y.edge(b, -1), Y.edge(d, 1)
        for q in g["slots"]:                                                       # a slot's rim is metal outside
            xs = sorted({round(v[0], 4) for v in q.exterior.coords})
            ys = sorted({round(v[1], 4) for v in q.exterior.coords})
            for M, v in ((X, xs), (Y, ys)):
                for w in (v[0], v[1], v[-2], v[-1]):
                    M.edge(w, 1 if w < (v[0] + v[-1]) / 2 else -1)
    for g in G:
        for n in nets:
            for q in getattr(g["back"][n], "geoms", [g["back"][n]]):               # straight sides, the longest first
                c = np.array(q.exterior.coords)
                sides = sorted(((float(np.abs(b - a).sum()), a, b) for a, b in zip(c, c[1:]) if min(abs(b - a)) < 1e-6), key=lambda t: -t[0])
                for ln, a, b in sides:
                    if ln < 1.0:
                        continue
                    m = (a + b) / 2
                    if abs(a[0] - b[0]) < 1e-6:
                        X.edge(a[0], 1 if q.contains(Point(m[0] - 0.02, m[1])) else -1)
                    else:
                        Y.edge(a[1], 1 if q.contains(Point(m[0], m[1] - 0.02)) else -1)
        for n in g["jacks"] and nets:
            jx, jy = g["jacks"][n]
            for M, c in ((X, jx), (Y, jy)):
                for r, sd in ((s["coax_in"] / 2, 1), (s["coax_out"] / 2, -1), (s["body"] / 2, 1)):
                    M.edge(c + r, sd)
                    M.edge(c - r, -sd)
            for vx, vy in g["sig_vias"]:
                X.line(vx - p["via_pad"] / 2 - p["gc"] / 2, 1.1 * e), X.line(vx), Y.line(vy)     # the first: in the gap round the via's end
        for M, o in ((X, g["at"][0]), (Y, g["at"][1])):
            M.line(o - half), M.line(o + half)
    if s["fence"]:
        fx, fy = s["pair_x"] / 2, s["pair_y"] / 2
        for v in (0,) if not s["fence_t"] else (-s["fence_t"] / 2, 0, s["fence_t"] / 2):
            (X if fx else Y).line((fx or fy) + v)

    far = s["air"] + 8 * coarse
    lo = [min(g["at"][k] for g in G) - half for k in (0, 1)]
    hi = [max(g["at"][k] for g in G) + half for k in (0, 1)]
    zones = [[], []]
    for g in G if whole else []:
        for q in g["slots"]:
            a, b, c, d = q.bounds
            zones[0].append((a - 0.6, c + 0.6)), zones[1].append((b - 0.6, d + 0.6))
    x = X.fill(lo[0], hi[0], s["fine"], coarse, far, zones[0], s["slot_fine"])
    y = Y.fill(lo[1], hi[1], s["fine"], coarse, far, zones[1], s["slot_fine"])
    snap = lambda ax, v: float(ax[np.argmin(np.abs(ax - v))])                      # noqa: E731
    single = []
    if mode in ("bar", "arm"):                                                      # a piece of the V network: the upper bar with its transformer, or that and the line round to the jack
        g = G[0]
        ye, ys, w = p["ybar"] + p["q35"], g["sig_vias"][1][1], p["w35"] / 2
        V = g["back"]["V"].intersection(gen.rect(-44, p["lam"] / 4 + p["q71"], 44, 44))
        if mode == "bar":
            V = V.intersection(gen.rect(-20, 0, 20, snap(y, ye)))
            single = [("V", 0.0, snap(y, ye), 0.0, w)]
        else:
            single = [("V", g["sig_vias"][1][0], snap(y, ys + p["q71"]), 0.0, p["w50"] / 2)]
            V = V.intersection(gen.rect(-44, single[0][2], 44, 44))
        g["back"], g["ends"] = {"H": g["back"]["H"], "V": V}, [q for q in g["ends"] if q[0] == "V" and q[4] > 0]
        assert V.geom_type == "Polygon", V
    if mode == "patch":
        for n, u, v, way in G[0].pop("single"):
            M, c = (X, u) if n == "H" else (Y, v)
            at = snap(x if n == "H" else y, c)
            single.append((n, at, v, way + (u - at), p["w50"] / 2) if n == "H" else (n, u, at, way + (at - v), p["w50"] / 2))
    if quad:                                                                        # the panel's four patches without the networks: a straight line and a port to each slot
        from shapely.affinity import scale
        g = G[0]
        X0, Y0 = p["dx"] / 2, p["dy"] / 2
        yh, yv = Y0 - p["off"], Y0 + p["tee"]
        H1 = g["back"]["H"].intersection(gen.rect(X0 - 2, yh - 2, X0 + 12, yh + 2))
        V1 = g["back"]["V"].intersection(gen.rect(X0 - 2, yv - 12, X0 + 2, yv + 2))
        H, V = [], []
        for sx in (1, -1):
            for sy in (1, -1):
                xe, ye = snap(x, sx * (X0 - 14.0)), snap(y, sy * (yv + 14.0))
                H.append(scale(H1, sx, sy, origin=(0, 0)).union(gen.seg((xe, sy * yh), (sx * X0, sy * yh), p["w50"])))
                V.append(scale(V1, sx, sy, origin=(0, 0)).union(gen.seg((sx * X0, sy * yv), (sx * X0, ye), p["w50"])))
                single += [("H", xe, sy * yh, abs(sx * X0 - xe), p["w50"] / 2, sx, sy), ("V", sx * X0, ye, abs(ye - sy * yv), p["w50"] / 2, sx, sy)]
        from shapely.geometry import MultiPolygon
        g["back"] = {"H": MultiPolygon(H), "V": MultiPolygon(V)}
    elif one:                                                                       # the panel's mesh, and on it one patch with a straight line 14 mm long to each slot
        g = G[0]
        X0, Y0 = p["dx"] / 2, p["dy"] / 2
        near = Point(X0, Y0).buffer(16)
        yh, yv = Y0 - p["off"], Y0 + p["tee"]
        g["patches"] = [q for q in g["patches"] if q.contains(Point(X0, Y0))]
        g["slots"] = [q for q in g["slots"] if q.centroid.distance(Point(X0, Y0)) < 10]
        assert len(g["patches"]) == 1 and len(g["slots"]) == 2
        xe, ye = snap(x, X0 - 14.0), snap(y, yv + 14.0)
        g["back"] = {"H": g["back"]["H"].intersection(gen.rect(X0 - 2, yh - 2, X0 + 12, yh + 2)).union(gen.seg((xe, yh), (X0, yh), p["w50"])),
                     "V": g["back"]["V"].intersection(gen.rect(X0 - 2, yv - 12, X0 + 2, yv + 2)).union(gen.seg((X0, yv), (X0, ye), p["w50"]))}
        assert all(q.geom_type == "Polygon" and near.intersects(q) for q in g["back"].values()), g["back"]
        single = [("H", xe, yh, X0 - xe, p["w50"] / 2), ("V", X0, ye, ye - yv, p["w50"] / 2)]

    # ---- the metal
    def flat(prop, shape, z, prio):
        for q in getattr(shape, "geoms", [shape]):
            if q.interiors:
                raise ValueError("a hole in a shape that openEMS would fill")
            prop.AddPolygon(xy(q), "z", z, priority=prio)
    ports, ends, jackz = {}, [], -hf - s["jack"]
    zp = -hf - 5.0                                                                  # the port's plane, inside the jack
    for k0, g in enumerate(G):
        ox, oy = g["at"]
        metal.AddBox([ox - half + 0.3, oy - half + 0.3, 0], [ox + half - 0.3, oy + half - 0.3, 0], priority=10)
        for q in (g["slots"] if one else g["cpw"] + g["slots"]):
            if whole or (mode not in ("bar", "arm") and any(q.distance(Point(g["jacks"][n])) < 8 for n in nets)):
                flat(hole, q, 0.0, 20)
        for n in nets:
            flat(metal, g["back"][n], -hf, 30)
        jb = {n: (g["jacks"][n], q) for n, q in zip("HV", g["back_gnd"]) if n in nets and mode not in ("one", "quad", "patch", "bar", "arm")}
        for part in getattr(g["front_sig"], "geoms", [g["front_sig"]]):
            if any(part.distance(Point(jb[n][0])) < 0.1 for n in jb):
                flat(metal, part, 0.0, 30)
        for q in g["patches"] if whole else []:
            flat(metal, q, gap, 30)
        for n, ((jx, jy), pad) in jb.items():
            a, b, r = s["coax_in"] / 2, s["coax_out"] / 2, s["body"] / 2
            flat(metal, pad.convex_hull, -hf, 10)
            metal.AddBox([jx - 3.5, jy - 3.5, -hf - 1.7], [jx + 3.5, jy + 3.5, -hf], priority=11)
            metal.AddBox([jx - r, jy - r, jackz], [jx + r, jy + r, -hf], priority=11)
            flat(hole, Point(jx, jy).buffer(p["anti_b"] / 2, 16), -hf, 12)
            flat(metal, Point(jx, jy).buffer(p["pin_pad"] / 2, 16), -hf, 14)        # the pin's ring on the back, under the insulator
            ptfe.AddBox([jx - b, jy - b, zp - 0.8], [jx + b, jy + b, -hf], priority=13)
            metal.AddBox([jx - a, jy - a, zp], [jx + a, jy + a, s["stand"]], priority=40)
            # 50 ohm across the coax's end: from the pin to the wall on the side away from the line
            lx = [snap(x, jx + a), snap(x, jx + b)]
            ly = [y[np.searchsorted(y, jy - a)], y[np.searchsorted(y, jy + a) - 1]]
            ports[n + "2" * k0] = fdtd.AddLumpedPort("HV".index(n) + 1 + 2 * k0, 50, [lx[1], ly[0], zp], [lx[0], ly[1], zp], "x",
                                                     1.0 if n == drive and not k0 and not s["ends"] else 0.0, priority=50)
            for i1 in (-1, 1):
                for j1 in (-1, 1):
                    u, v = jx + i1 * p["leg"], jy + j1 * p["leg"]
                    metal.AddBox([u - 0.5, v - 0.5, -hf], [u + 0.5, v + 0.5, s["stand"]], priority=15)
        for (vx, vy), n in zip(g["sig_vias"], "HV"):
            if n in jb:
                c = p["via_drill"] / 2
                metal.AddBox([snap(x, vx - c), snap(y, vy - c), -hf], [snap(x, vx + c), snap(y, vy + c), 0], priority=30)
        for vx, vy in g["gnd_vias"]:
            if any(np.hypot(vx - q[0][0], vy - q[0][1]) < 16 for q in jb.values()):
                u, v = snap(x, vx), snap(y, vy)
                metal.AddBox([u, v, -hf], [u, v, 0], priority=30)
        if whole:
            if s["metal_posts"]:
                for hx, hy, d in g["holes"]:
                    metal.AddCylinder([hx, hy, -hf - 2.5], [hx, hy, top + 2.0], 2.75, priority=30)
            if s["back"]:
                metal.AddBox([ox - half, oy - half, -hf - s["back"]], [ox + half, oy + half, -hf - s["back"]], priority=10)
        else:
            for k, (n, sx, sy, ex, ey) in enumerate(q for q in g["ends"] if q[0] == drive):
                w = p["w50"] / 2
                if n == "H":                                                        # the line runs along x and ends at ex
                    a, b = [snap(x, ex), ey - w, -hf], [snap(x, ex), ey + w, 0]
                else:
                    a, b = [ex - w, snap(y, ey), -hf], [ex + w, snap(y, ey), 0]
                ends.append(((sx, sy), fdtd.AddLumpedPort(11 + k, 50, a, b, "z", float((sx, sy)["HV".index(n)]) * s["ends"], priority=60)))

    for k, (n, u, v, way, w, *at) in enumerate(single):                                # way: the port's distance from the slot's middle, as the mesh has it
        if at:                                                                      # quad: mirrored patches are driven in opposite sense, as the half wave of line does
            a, b = ([u, v - w, -hf], [u, v + w, 0]) if n == "H" else ([u - w, v, -hf], [u + w, v, 0])
            key = n + "%+d%+d" % tuple(at)
            ports[key] = fdtd.AddLumpedPort(k + 1, 50, a, b, "z", float(at["HV".index(n)]) if n == drive else 0.0, priority=60)
            ports[key].way = way
            continue
        a, b = ([u, v - w, -hf], [u, v + w, 0]) if n == "H" else ([u - w, v, -hf], [u + w, v, 0])
        ports[n] = fdtd.AddLumpedPort("HV".index(n) + 1, 50, a, b, "z", 1.0 if n == drive else 0.0, priority=60)
        ports[n].way = way
    z = list(np.linspace(-hf, 0, int(s["nz"]) + 1)) + [-hf - 1.7, zp - 0.8, zp, zp + 0.4, jackz]
    d, c = 0.0, hf / s["nz"]                                                        # the air under the lines, from the board's own cell outward. SmoothMeshLines left one cell of 1.7 mm there
    while s["under"] and d + 1.4 * c < 1.7 - c:
        d += c
        z.append(-hf - d)
        c *= 1.4
    d, c, first = 0.0, hf / s["nz"], gap / s["ngap"] if whole else s["stand"]       # and over the front, where the jacks' lines run
    while s["under"] and d + 1.4 * c < first - c:
        d += c
        z.append(d)
        c *= 1.4
    if whole:
        z += list(np.linspace(0, gap, int(s["ngap"]) + 1)) + list(np.linspace(gap, top, 3))      # the pins' tops go to the nearest line
    else:
        z += [s["stand"]]
    if s["back"]:
        z += [-hf - s["back"]]
    if s["fence"]:                                                                  # a sheet of metal half way between the two, as deep as the jacks
        behind = -s["fence_z"] or jackz
        z += [top + s["fence"], behind]
        a, b = [fx, lo[1], behind], [fx, hi[1], top + s["fence"]]
        if fy:
            a, b = [lo[0], fy, behind], [hi[0], fy, top + s["fence"]]
        ax, i = (x, 0) if fx else (y, 1)
        a[i], b[i] = snap(ax, (fx or fy) - s["fence_t"] / 2), snap(ax, (fx or fy) + s["fence_t"] / 2)
        metal.AddBox(a, b, priority=20)
        if s["fence_hole"]:
            assert fx and not fy, "holes only in a fence between panels side by side"
            z += [s["hole_z"] + k * s["fence_hole"] / 4 for k in range(-2, 3)]
            for hy in (-s["hole_y"], s["hole_y"]):
                hole.AddCylinder([a[0] - 0.1, hy, s["hole_z"]], [b[0] + 0.1, hy, s["hole_z"]], s["fence_hole"] / 2, priority=21)
    zb, zt = min(jackz, -hf - s["back"], -s["fence_z"]), top + s["fence"]
    air = far if whole else far - s["air"] / 2
    z += [zb - air, zt + air]
    z = SmoothMeshLines(np.array(sorted(set(np.round(z, 4)))), coarse, 1.4)
    grid.AddLine("x", x)
    grid.AddLine("y", y)
    grid.AddLine("z", z)
    nf = None
    if mode == "whole" or pair:
        m = 5.0
        nf = fdtd.CreateNF2FFBox(name="nf", start=[lo[0] - m, lo[1] - m, zb - m], stop=[hi[0] + m, hi[1] + m, zt + m], frequency=FREQS,
                                 opt_resolution=[2.0] * 3)
    return fdtd, csx, ports, ends, nf, (x, y, z), (X.moved, Y.moved)


def shorts(csx, x, y, z, starts, stops):
    """The plane z as openEMS will have it: which of the mesh's edges are metal; then what can be walked to from `starts` without
    leaving the metal of this plane. Returns the names of the stops reached. (A gap under half a cell closes without a word.)"""
    def metal(u, v):
        q = csx.GetPropertyByCoordPriority([u, v, z])
        return q is not None and q.GetName() == "copper"
    near = lambda ax, v: int(np.argmin(np.abs(ax - v)))                            # noqa: E731
    want = {(near(x, u), near(y, v)): k for k, (u, v) in stops.items()}
    todo = [(near(x, u), near(y, v)) for u, v in starts]
    seen, got = set(todo), set()
    while todo:
        i, j = todo.pop()
        if (i, j) in want:
            got.add(want[(i, j)])
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < len(x) and 0 <= b < len(y) and (a, b) not in seen and metal((x[i] + x[a]) / 2, (y[j] + y[b]) / 2):
                seen.add((a, b))
                todo.append((a, b))
    return got


def coax(name, s, p, dry):
    """The jack's square coax on the panel's mesh, driven at one end by the panel's own port and absorbed at the other."""
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    fdtd = openEMS(EndCriteria=1e-5, NrTS=30000)
    fdtd.SetGaussExcite(p["f0"] * 1e9, s["fspan"] * 1e9)
    fdtd.SetBoundaryCond(["PEC", "PEC", "PEC", "PEC", "PEC", "PML_8"])
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    grid = csx.GetGrid()
    grid.SetDeltaUnit(1e-3)
    a, b, e = s["coax_in"] / 2, s["coax_out"] / 2, s["edge"]
    M = Mesh(e)
    for r, sd in ((a, 1), (b, -1)):
        M.edge(r, sd), M.edge(-r, -sd)
    ax = M.fill(-(b + 2 * e), b + 2 * e, s["fine"], s["fine"], 1.0)
    z = np.unique(np.round(np.concatenate([[-0.8, -0.4], np.arange(0, 40, 0.5)]), 4))
    ptfe, metal = csx.AddMaterial("ptfe", epsilon=s["er_c"]), csx.AddMetal("m")
    metal.AddBox([ax[0], ax[0], z[0]], [ax[-1], ax[-1], z[-1]], priority=1)
    ptfe.AddBox([-b, -b, z[0]], [b, b, z[-1]], priority=5)
    metal.AddBox([-a, -a, 0], [a, a, z[-1]], priority=10)
    snap = lambda v: float(ax[np.argmin(np.abs(ax - v))])                          # noqa: E731
    ly = [ax[np.searchsorted(ax, -a)], ax[np.searchsorted(ax, a) - 1]]
    port = fdtd.AddLumpedPort(1, 50, [snap(b), ly[0], 0], [snap(a), ly[1], 0], "x", 1.0, priority=50)
    for d, v in zip("xyz", (ax, ax, z)):
        grid.AddLine(d, v)
    print("%s: lines %s" % (name, np.round(ax, 3)))
    if dry:
        return
    path = os.path.join(TMP, name)
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    fdtd.Run(path, cleanup=True, verbose=0, numThreads=int(os.environ.get("EM_THREADS", "2")))
    f = np.array(band3(p)) * 1e9
    port.CalcPort(path, f)
    zin = port.uf_tot / port.if_tot
    s11 = port.uf_ref / port.uf_inc
    for q, zz, g in zip(f, zin, s11):
        print("  %.4f GHz: the port looks into %.1f%+.1fj ohm: %.1f dB" % (q / 1e9, zz.real, zz.imag, 20 * np.log10(abs(g))))
    shutil.rmtree(path, ignore_errors=True)


def waves(port, f, lh):
    """The waves on the 50 ohm coax just past the port, the port's own inductance taken off: into the panel, out of it (volts)."""
    v = port.uf_tot - 2j * np.pi * f * lh * 1e-9 * port.if_tot
    return (v + 50 * port.if_tot) / 2, (v - 50 * port.if_tot) / 2


def solve(mode, name, s, p, dry=False):
    path = os.path.join(TMP, name)
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    fdtd, csx, ports, ends, nf, (x, y, z), moved = build(mode, s, p)
    cells = len(x) * len(y) * len(z)
    print("%s: %d x %d x %d = %.2f M cells; smallest steps %.3f, %.3f, %.3f mm; edges without lines of their own: %d in x, %d in y"
          % (name, len(x), len(y), len(z), cells / 1e6, np.diff(x).min(), np.diff(y).min(), np.diff(z).min(), len(moved[0]), len(moved[1])), flush=True)
    if dry:
        print("  x:", *sorted(moved[0]), "\n  y:", *sorted(moved[1]))
    k = (z > -8) & (z < 8)
    r = np.diff(z[k])
    r = np.maximum(r[1:] / r[:-1], r[:-1] / r[1:])
    if r.max() > 3.5:                                                              # 10 once, under the lines: 10 ohm at the slots, the same on two meshes that agreed
        print("  A CELL IS %.1f TIMES ITS NEIGHBOUR in height, at z = %.2f mm" % (r.max(), z[k][1:-1][r.argmax()]))
    g = geometry(mode, p)
    for n, v in zip("HV", g["sig_vias"]):
        if n in ports and mode not in ("one", "quad", "patch", "bar", "arm"):
            got = shorts(csx, x, y, 0.0, [v], {"pin": g["jacks"][n], "ground": (p["size"] / 2 - 2, 2 - p["size"] / 2)})
            if got != {"pin"}:
                raise SystemExit("the %s jack's line on the front reaches %s in the mesh: wants the pin and nothing else" % (n, sorted(got) or "nothing"))
            far = {str(q[1:3]): q[3:5] for q in g["ends"] if q[0] == n}
            got = shorts(csx, x, y, -p["h"], [v], far)
            if got != set(far):
                raise SystemExit("the %s network on the back reaches %s in the mesh, wants %s" % (n, sorted(got), sorted(far)))
    if dry:
        shutil.rmtree(path, ignore_errors=True)
        return x, y, z
    t0 = time.time()
    fdtd.Run(path, cleanup=True, verbose=1, numThreads=int(os.environ.get("EM_THREADS", "2")))
    took = time.time() - t0
    f = np.linspace(4.8e9, 6.8e9, 201) if p["f0"] < 8 else np.linspace(p["f0"] - 1.5, p["f0"] + 1.5, 301) * 1e9
    n = "HV"[int(s["drive"]) - 1]
    d = ports[n if mode != "quad" else n + "+1+1"]
    for q in list(ports.values()) + [q for _, q in ends]:
        q.CalcPort(path, f)
    if s["ends"]:                                                                   # what comes back at each slot's place, and what comes out of the jack for one unit into each
        ref0 = ends[0][1].uf_inc
        res = dict(name=name, mode="feed_back", s=s, p=p, cells=cells, seconds=round(took), f=f.tolist(), jack=[[float(v.real), float(v.imag)] for v in waves(d, f, s["port_l"])[1] / ref0],
                   each=[dict(at=at, a=[[float(v.real), float(v.imag)] for v in q.uf_inc / ref0], b=[[float(v.real), float(v.imag)] for v in q.uf_ref / ref0]) for at, q in ends])
        json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
        return shutil.rmtree(path, ignore_errors=True)
    inc, ref = (d.uf_inc, d.uf_ref) if mode in ("one", "quad", "patch", "bar", "arm") else waves(d, f, s["port_l"])
    cj = lambda v: [[float(a.real), float(a.imag)] for a in v]                    # noqa: E731
    res = dict(name=name, mode=mode, s=s, p=p, cells=cells, seconds=round(took), f=f.tolist(), s11=cj(ref / inc))
    if mode in ("feed", "launch", "bar", "arm"):
        res["ends"] = [dict(at=at, s=cj(q.uf_ref / inc)) for at, q in ends]
    elif mode == "quad":                                                            # each driven port's own reflection, all four driven together
        res["way"], res["each"] = d.way, {k: cj(q.uf_ref / q.uf_inc) for k, q in ports.items() if k[0] == n}
    elif mode in ("one", "patch"):
        o = ports["HV"[1 - "HV".index(n)]]
        res["s21"], res["way"] = cj(o.uf_ref / inc), d.way
    elif mode == "pair":                                                            # what comes out of the other three jacks: X the same panel's, H2 and V2 the second's
        res["out"] = {k: cj(waves(q, f, s["port_l"])[1] / inc) for k, q in ports.items() if k != n}
    if mode in ("whole", "pair"):
        o = ports["HV"[1 - "HV".index(n)]]
        out2 = waves(o, f, s["port_l"])[1]
        res["s21"] = cj(out2 / inc)
        th, ph = np.arange(0.0, 180.1, 3.0), np.arange(0.0, 360.0, 5.0)
        r = nf.CalcNF2FF(path, FREQS, th, ph, center=[0, 0, 0.0], read_cached=False)
        res["theta"], res["phi"], res["far"] = th.tolist(), ph.tolist(), {}
        keep = {}
        for i, fq in enumerate(FREQS):
            k = int(np.argmin(abs(f - fq)))
            uinc = np.interp(fq, f, abs(inc))
            pinc = 0.5 * uinc ** 2 / 50.0
            pin = pinc * (1 - np.interp(fq, f, abs(ref / inc)) ** 2)
            other = 0.5 * np.interp(fq, f, abs(out2)) ** 2 / 50.0
            # the field in the two fixed directions of a horizontally and a vertically polarized receiver: Ludwig's third pair about z
            et, ep = np.array(r.E_theta[i]), np.array(r.E_phi[i])
            q = np.sqrt(4 * np.pi * r.Dmax[i] / (4 * np.pi) / np.max(np.abs(r.E_norm[i])) ** 2)      # to sqrt(directivity)
            keep["et%d" % i], keep["ep%d" % i] = (et * q).astype(np.complex64), (ep * q).astype(np.complex64)
            res["far"]["%.4f" % (fq / 1e9)] = dict(dmax=float(r.Dmax[i]), eff=float(r.Prad[i] / pin), mismatch=float(pin / pinc), other=float(other / pinc))
            keep["pinc%d" % i] = pinc
            del k
        os.makedirs(OUT, exist_ok=True)
        np.savez_compressed(os.path.join(OUT, name + "_far.npz"), **keep)
        if mode == "whole":
            fields(path, name, inc, f)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
    if not os.environ.get("EM_KEEP"):
        shutil.rmtree(path, ignore_errors=True)
    print(summary(res), flush=True)


def fields(path, name, inc, f):
    """The fields on the box round the panel, for couple.py: tangential E and H at the five frequencies, for a 1 W wave into the jack.
    Kept outside git (tens of MB)."""
    import h5py
    out = {}
    for n in range(6):
        for kind in "EH":
            fn = os.path.join(path, "nf_%s_%d.h5" % (kind, n))
            with h5py.File(fn, "r") as h:
                mesh = [np.array(h["Mesh"][k]) for k in ("x", "y", "z")]
                fd = h["FieldData/FD"]
                a = np.stack([np.array(fd["f%d" % i]) for i in range(len(FREQS))])          # (frequency, component, x, y, z)
            out["%s%d" % (kind, n)] = a.astype(np.complex64)
            for k, v in zip("xyz", mesh):
                out["%s%d%s" % (kind, n, k)] = v
    # the wave into the jack that belongs to these fields: complex amplitude in sqrt(W) (peak phasors: P = |a|^2 / 2)
    a = np.array([np.interp(q, f, inc.real) + 1j * np.interp(q, f, inc.imag) for q in FREQS]) / np.sqrt(50.0)
    os.makedirs(TMP, exist_ok=True)
    np.savez_compressed(os.path.join(TMP, name + "_box.npz"), a=a, f=np.array(FREQS), **out)


def ludwig(res, far, i):
    """Gain fields along x (H) and along y (V), Ludwig's third pair about the panel's axis: [theta, phi], realized (referred to the wave into the jack)."""
    d = list(sorted(res["far"].items()))[i][1]
    k = np.sqrt(d["eff"] * d["mismatch"])
    et, ep = far["et%d" % i] * k, far["ep%d" % i] * k
    ph = np.radians(np.array(res["phi"]))[None, :]
    if et.shape[0] != len(res["theta"]):
        et, ep = et.T, ep.T
    return et * np.cos(ph) - ep * np.sin(ph), et * np.sin(ph) + ep * np.cos(ph), et, ep


def summary(r):
    db = lambda v: 20 * np.log10(np.abs(v) + 1e-9)                                 # noqa: E731
    f = np.array(r["f"]) / 1e9
    c = lambda v: np.array([complex(*q) for q in v])                               # noqa: E731
    s11 = db(c(r["s11"]))
    three = band3(r["p"])
    lo, mid_f, hi = three
    near = (f > lo - 0.35 * lo / 5.65) & (f < hi + 0.375 * hi / 5.925)                          # where a best match is looked for
    said = "%.4g, %.5g, %.4g GHz" % three
    band = (f >= lo - 1e-6) & (f <= hi + 1e-6)
    k = int(np.argmin(np.where(near, s11, 0)))
    n = "HV"[int(r["s"]["drive"]) - 1]
    ok = f[(s11 < -14) & near]
    out = ["%s: %s, the %s jack driven (%.1f M cells, %d s)" % (r["name"], r["mode"], n, r["cells"] / 1e6, r["seconds"]),
           "  return loss in the band %.1f dB at worst; best %.1f dB at %.3f GHz; 14 dB or better %s; at %s: %s"
           % (-max(s11[band].max(), *np.interp((lo, hi), f, s11)), -s11[k], f[k], "from %.3f to %.3f" % (ok.min(), ok.max()) if len(ok) else "nowhere", said,
              ", ".join("%.1f" % -np.interp(q, f, s11) for q in three))]
    if r["mode"] in ("feed", "launch", "bar", "arm"):
        tot = np.zeros(len(f))
        ref = None
        for e in r["ends"]:
            s = c(e["s"])
            tot += abs(s) ** 2
            ref = s if ref is None else ref
            row = ["%.2f dB %+.1f deg" % (np.interp(q, f, db(s)), np.degrees(np.angle(np.interp(q, f, (s / ref).real) + 1j * np.interp(q, f, (s / ref).imag)))) for q in three]
            out.append("  patch at %+d %+d: %s" % (e["at"][0], e["at"][1], "; ".join(row)))
        out.append("  all four together: " + ", ".join("%.2f dB" % (10 * np.log10(np.interp(q, f, tot))) for q in three))
        return "\n".join(out)
    if r["mode"] in ("one", "patch"):
        return "\n".join(out + ["  slot to slot in the band: %.1f dB at worst; the port %.2f mm from the slot's middle" % (db(c(r["s21"]))[band].max(), r["way"])])
    if r["mode"] == "quad":
        for k, v in r["each"].items():
            out.append("  patch %s, all four driven: %.1f dB at worst in the band" % (k[1:], -db(c(v))[band].max()))
        return "\n".join(out)
    if r["mode"] == "pair":
        for k in ("H2", "V2"):
            s = db(c(r["out"][k]))
            out.append("  %s jack to the second panel's %s jack, %.0f mm along and %.0f mm up, fence %.0f mm: %.1f dB at worst in the band; at %s: %s"
                       % (n, k[0], r["s"]["pair_x"], r["s"]["pair_y"], r["s"]["fence"], s[band].max(), said, ", ".join("%.1f" % np.interp(q, f, s) for q in three)))
        if "far" not in r:
            return "\n".join(out)
    s21 = db(c(r["s21"]))
    out.append("  H jack to V jack in the band: %.1f dB at worst" % s21[band].max())
    far = np.load(os.path.join(OUT, r["name"] + "_far.npz"))
    th, ph = np.array(r["theta"]), np.array(r["phi"])
    for i, (fq, d) in enumerate(sorted(r["far"].items())):
        hx, vy, et, ep = ludwig(r, far, i)
        co, cx = (hx, vy) if n == "H" else (vy, hx)
        P = 10 * np.log10(np.abs(et) ** 2 + np.abs(ep) ** 2 + 1e-9)
        co, cx = db(co), db(cx)
        at = lambda a, t, f1: a[int(np.argmin(abs(th - t))), int(np.argmin(abs(ph - f1)))]      # noqa: E731
        wid, mid = [], []
        for a, b in ((0, 180), (90, 270)):
            cut = np.concatenate([co[::-1, int(np.argmin(abs(ph - b)))], co[1:, int(np.argmin(abs(ph - a)))]])
            t = np.concatenate([-th[::-1], th[1:]])
            c0 = np.interp(0, t, cut)
            w = [np.interp(0, *zip(*sorted(((cut[j] - c0 + 3), t[j]) for j in idx))) for idx in
                 ([j for j in range(len(t)) if -60 <= t[j] <= 0 and cut[j] - c0 > -14], [j for j in range(len(t)) if 0 <= t[j] <= 60 and cut[j] - c0 > -14])]
            wid.append(w[1] - w[0])
            mid.append((w[0] + w[1]) / 2)                                           # the beam's middle: half way between its -3 dB points
        fr = th <= 21
        out.append("  %s GHz: ahead %.1f dBi (radiated/accepted %.0f %%, match %.2f dB); beam %.0f x %.0f deg, its middle at %+.1f, %+.1f; crossed %.0f dB ahead, %.0f within 20 deg; "
                   "back %.0f dBi, most in the rear 60 deg %.0f" % (fq, at(co, 0, 0), 100 * d["eff"], 10 * np.log10(d["mismatch"]), wid[0], wid[1], mid[0], mid[1],
                                                                   at(cx, 0, 0) - at(co, 0, 0), cx[fr].max() - at(co, 0, 0), at(P, 180, 0), P[th >= 120].max()))
        if i in (0, 2, 4):
            row = []
            for nm, a in (("+x", 0), ("-x", 180), ("+y", 90), ("-y", 270)):
                j = int(np.argmin(abs(ph - a)))
                q = int(np.argmin(abs(th - 90)))
                row.append("%s %.0f / %.0f" % (nm, db(et[q, j]), db(ep[q, j])))
            out.append("      in the panel's own plane, dBi, field across the panel / field in its plane: " + "; ".join(row))
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] == "show":
        for n in argv[1:] or sorted(q[:-5] for q in os.listdir(OUT) if q.startswith("p_") and q.endswith(".json")):
            print(summary(json.load(open(os.path.join(OUT, n + ".json")))))
        return 0
    dry = argv[0] == "dry"
    if dry:
        argv = argv[1:]
    s, p = case(argv[2:])
    global FREQS
    FREQS = freqs(p)
    if argv[0] == "coax":
        coax(argv[1], s, p, dry)
    else:
        solve(argv[0], argv[1], s, p, dry)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
