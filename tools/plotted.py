#!/usr/bin/env python3
"""The order's Gerber and drill files as an electrical tester sees them, against the circuit: no KiCad and no board file in between.

    python3 tools/plotted.py head|digitizer [GERBERS.zip] [--planted]      needs numpy and shapely; default: the zip in the board's mfg/release; a minute

BenchPower's tools/plotted.py (2026-12-26), changed where our boards differ: the circuit is the netlist file that the board's circuit.py writes, parts stand on both
faces, the head's jack lands reach the edge, and the planted faults look for their own victims.

The copper of each layer is put together from the plotted flashes, strokes and regions, and the layers are joined by the plated holes. Then:

    nets        every pad of the circuit is plotted, all pads of a net hang together, and no two nets do
    necks       the same with every layer's copper 0.04 mm smaller from all sides: a net that falls apart hung on a neck under 0.08 mm
    gaps        between two nets on a layer 0.095 mm at least (JLCPCB makes 0.09)
    holes       from a hole's wall to another net's copper 0.20 mm on every layer, 0.28 from a lead's hole; on the outsides 0.17 to a pad. JLCPCB's page (read
                2026-12-26) has "Via hole to Track" 0.2, "Inner layer via hole to copper" 0.2, "PTH to Track" 0.28, "NPTH to Track" 0.2, and no word of an outer
                pad: a via in one pad of a row at 0.4 mm pitch stands 0.175 from the next pad, whose gap to the via's own ring is 0.10, as the page allows.
                Between two holes 0.20 mm, between two leads' holes 0.45 (the same page)
    rings       copper round every plated hole on both outsides: 0.07 mm at least, 0.15 round a lead's hole
    edge        copper 0.20 mm from the outline (the head's jack lands excepted)
    mask        every land of every pad is open on its side, judged by itself: a jack's four legs are one pad number, and a covered one hid behind its brothers
                until 2026-12-26 (BenchRF's lesson); no opening bares two nets. (Webs and copper beside openings: tools/mask_dams.py)
    paste       every pad that takes a placed surface part has paste, all paste lies on a pad's copper, and none on a part that is not placed
    fiducials   as many on each face as the board is meant to have: one dot of 1 mm that belongs to no net, alone in its opening of 2 mm. The head has none (JLCPCB's
                rails carry them)
    parts       the placement list, the list of parts for the hand, and the plotted pads name the same parts

Gates 34 and 35 of ai-pcb-design's guide/verification/gates.md. --planted puts faults into the plotted data and fails if one is not found.
"""
import collections, csv, io, json, math, os, re, sys, zipfile
try:
    import numpy as np, shapely
except ImportError:                                                          # the build's python need not have shapely: $SHAPELY_PYTHON or the usual place
    other = os.path.expanduser(os.environ.get("SHAPELY_PYTHON", "~/.local/micromamba/envs/em/bin/python"))
    if not os.path.exists(other) or os.path.realpath(other) == os.path.realpath(sys.executable):
        sys.exit("tools/plotted.py needs numpy and shapely: name a python that has them in SHAPELY_PYTHON")
    os.execv(other, [other] + sys.argv)
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import rotate, translate
from shapely.strtree import STRtree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARDS = {"head": ("DroneSAR-C", ("J1", "J2", "J3", "J4")), "digitizer": ("DroneSAR-D", ())}      # name; parts whose lands reach the edge
FIDUCIALS = {"head": 0, "digitizer": 3}                                      # on each face
LAYERS = ["F_Cu", "In1_Cu", "In2_Cu", "In3_Cu", "In4_Cu", "B_Cu"]
NECK, GAP, HOLE, RING, EDGE = 0.08, 0.095, 0.20, 0.07, 0.20
LEAD = math.pi * 0.201 ** 2                                                  # a hole larger than this takes a lead; a smaller one is a via
Q = 16                                                                       # chords in a quarter circle
Thing = collections.namedtuple("Thing", "shape net pad kind")                # kind: flash, stroke, region


# ---- the plotted files -----------------------------------------------------------------------------------------------
def macro(body, args):
    """An aperture macro's shape: circles, polygons, lines and rectangles by their corners, which is all that KiCad writes."""
    out = []
    val = lambda t: sum(float(args[int(u[1:]) - 1]) if u[0] == "$" else float(u) for u in t.split("+"))      # noqa: E731
    for prim in body:
        f = prim.split(",")
        if f[0].startswith("0 "):
            continue
        v = [val(x) for x in f]
        if v[0] == 1:
            s = Point(v[3], v[4]).buffer(v[2] / 2, Q); turn = v[5] if len(v) > 5 else 0
        elif v[0] == 4:
            n = int(v[2]); s = Polygon([(v[3 + 2 * i], v[4 + 2 * i]) for i in range(n + 1)]); turn = v[5 + 2 * n]
        elif v[0] == 20:
            a, b = (v[3], v[4]), (v[5], v[6])
            s = LineString([a, b]).buffer(v[2] / 2, cap_style="flat") if a != b and v[2] else Polygon(); turn = v[7]
        else:
            raise ValueError("macro primitive %s" % prim)
        assert v[1] == 1, "a macro that takes away"
        out.append(rotate(s, turn, origin=(0, 0)) if turn else s)
    return shapely.union_all([s if s.is_valid else s.buffer(0) for s in out])


def gerber(text):
    """[(dark, Thing)] of one Gerber file, mm."""
    macros, tools, out = {}, {}, []
    text = re.sub(r"%AM([^*]+)\*(.*?)%", lambda m: macros.__setitem__(m[1], [p.strip() for p in m[2].replace("\n", "").split("*") if p.strip()]) or "", text, flags=re.S)
    assert "%FSLAX46Y46*%" in text and "%MOMM*%" in text, "another number format"
    x = y = 0.0
    tool, dark, mode, region, net, pad, ring, fresh = None, True, 1, None, "", None, [], None

    def add(shape, kind):
        if not shape.is_empty:
            out.append((dark, Thing(shape, net, pad, kind)))
    for m in re.finditer(r"%([^%]*)%|([^*%\n]+)\*", text):
        if m[1] is not None:
            for c in [c for c in m[1].replace("\n", "").split("*") if c]:
                if c.startswith("ADD"):
                    k = re.fullmatch(r"ADD(\d+)([A-Za-z_]\w*),?(.*)", c)
                    a = [float(v) for v in k[3].split("X") if v]
                    if k[2] == "C":
                        s = Point(0, 0).buffer(a[0] / 2, Q); assert len(a) == 1
                    elif k[2] == "R":
                        s = box(-a[0] / 2, -a[1] / 2, a[0] / 2, a[1] / 2)
                    elif k[2] == "O":
                        w, h = a[:2]; r = min(w, h) / 2
                        s = LineString([(-(w / 2 - r), -(h / 2 - r)), (w / 2 - r, h / 2 - r)]).buffer(r, Q) if w != h else Point(0, 0).buffer(r, Q)
                    else:
                        s = macro(macros[k[2]], k[3].split("X"))
                    tools[int(k[1])] = (k[2], a[0] if a else 0, s)
                elif c.startswith("TO.N,"):
                    net = c[5:]
                elif c.startswith("TO.P,"):
                    pad = tuple(c[5:].split(",")[:2])
                elif c.startswith("TO.C,"):
                    pad = (c[5:], None)
                elif c.startswith("TD"):
                    if c == "TD":
                        net, pad = "", None
                elif c in ("LPD", "LPC"):
                    dark = c == "LPD"
                elif not c.startswith(("TF", "TA", "FS", "MO")):
                    raise ValueError(c)
            continue
        c = m[2]
        if c.startswith("G04"):
            continue
        g = re.fullmatch(r"(?:G(0?[123]))?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D(0?\d+))?", c)
        if c == "G36":
            region, ring = [], []; continue
        if c == "G37":
            if len(ring) > 2:
                region.append(ring)
            for r in region:
                p = Polygon(r); s = p if p.is_valid else p.buffer(0)
                a = np.array(r); raw = abs(np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])) / 2
                assert abs(s.area - raw) < 1e-3 + 1e-5 * raw, "a region of %.4f mm2 was read as %.4f" % (raw, s.area)
                add(s, "region")
            region, ring = None, []; continue
        if c in ("G75", "M02"):
            continue
        if c.startswith("D") and int(c[1:]) >= 10:
            tool = tools[int(c[1:])]; continue
        assert g, c
        if g[1]:
            mode = int(g[1])
        if not (g[2] or g[3] or g[6]):
            continue
        nx, ny = float(g[2]) / 1e6 if g[2] else x, float(g[3]) / 1e6 if g[3] else y
        d = int(g[6]) if g[6] else 1
        if d == 1:
            pts = [(nx, ny)]
            if mode in (2, 3):
                cx, cy = x + float(g[4] or 0) / 1e6, y + float(g[5] or 0) / 1e6
                r, a0, a1 = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                if mode == 2 and a1 >= a0 - 1e-9:
                    a1 -= 2 * math.pi
                if mode == 3 and a1 <= a0 + 1e-9:
                    a1 += 2 * math.pi
                n = max(2, int(abs(a1 - a0) * 4 * Q / (2 * math.pi)))
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(1, n)] + pts
            if region is not None:
                ring += pts
            else:
                assert tool[0] == "C", "a stroke with a %s" % tool[0]
                add(LineString([(x, y)] + pts).buffer(tool[1] / 2, Q) if (nx, ny) != (x, y) or len(pts) > 1 else Point(x, y).buffer(tool[1] / 2, Q), "stroke")
        elif d == 2:
            if region is not None:
                if len(ring) > 2:
                    region.append(ring)
                ring = [(nx, ny)]
        elif d == 3:
            add(translate(tool[2], nx, ny), "flash")
        x, y = nx, ny
    return out


def drill(text):
    """[hole's shape] of an Excellon file, mm; a slot (G85) too."""
    size, t, out = {}, None, []
    for line in text.splitlines():
        k = re.fullmatch(r"T(\d+)C([\d.]+)", line)
        if k:
            size[k[1]] = float(k[2]); continue
        k = re.fullmatch(r"T(\d+)", line)
        if k:
            t = size.get(k[1]); continue
        k = re.fullmatch(r"X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?", line)
        if k:
            a = (float(k[1]), float(k[2]))
            out.append((LineString([a, (float(k[3]), float(k[4]))]) if k[3] else Point(a)).buffer(t / 2, Q))
        else:
            assert re.match(r"M48|M30|;|FMAT|METRIC|%|G90|G05|T0", line), line
    return out


def read(path, name):
    z = zipfile.ZipFile(path)
    t = {n.split(name + "-", 1)[1]: z.read(n).decode() for n in z.namelist() if n.startswith(name + "-")}
    d = {n: gerber(t[n + ".gbr"]) for n in LAYERS + ["F_Mask", "B_Mask", "F_Paste", "B_Paste", "Edge_Cuts"]}
    assert all(dark for things in d.values() for dark, _ in things), "something is plotted in clear"
    d = {n: [s for _, s in v] for n, v in d.items()}
    d["PTH"], d["NPTH"] = drill(t["PTH.drl"]), drill(t["NPTH.drl"])
    return d


# ---- the tester ------------------------------------------------------------------------------------------------------
def tiles(shape, most=250):
    """A shape cut into squares of few corners: a pour of 300,000 corners is slow to ask 3,800 times."""
    if shapely.get_num_coordinates(shape) <= most:
        return [shape]
    x0, y0, x1, y1 = shape.bounds
    halves = [(x0, y0, (x0 + x1) / 2, y1), ((x0 + x1) / 2, y0, x1, y1)] if x1 - x0 > y1 - y0 else [(x0, y0, x1, (y0 + y1) / 2), (x0, (y0 + y1) / 2, x1, y1)]
    return [t for h in halves for q in shapely.get_parts(shape.intersection(box(*h))) if q.area > 0 for t in tiles(q, most)]


class Near:
    """Shapes, to be asked for what of them lies round a place."""
    def __init__(self, shapes):
        self.shapes = np.array(shapes, dtype=object); self.tree = STRtree(self.shapes)

    def at(self, shape):
        return shapely.union_all(self.shapes[self.tree.query(shape, predicate="intersects")])


class Joined:
    """The pieces of copper on each layer, joined by the plated holes."""
    def __init__(self, d, less=0.0):
        self.pieces, self.tile, self.owner, self.trees, self.first, at = {}, {}, {}, {}, {}, 0
        for l in LAYERS:
            g = shapely.union_all([t.shape for t in d[l]])
            if less:
                g = g.buffer(-less, Q // 2)
            self.pieces[l] = np.array([p for p in shapely.get_parts(g) if p.area > 1e-6], dtype=object)
            cut = [(t, k) for k, p in enumerate(self.pieces[l]) for t in tiles(p)]
            self.tile[l], self.owner[l] = np.array([t for t, _ in cut], dtype=object), [k for _, k in cut]
            assert abs(sum(t.area for t in self.tile[l]) - sum(p.area for p in self.pieces[l])) < 0.01
            self.trees[l], self.first[l] = STRtree(self.tile[l]), at
            at += len(self.pieces[l])
        self.up = list(range(at + len(d["PTH"])))
        self.at = at
        grown = [h.buffer(0.002, Q) for h in d["PTH"]]
        for l in LAYERS:
            hole, piece = self.trees[l].query(np.array(grown, dtype=object), predicate="intersects")
            for h, p in zip(hole, piece):
                self.join(at + int(h), self.first[l] + self.owner[l][p])

    def find(self, k):
        while self.up[k] != k:
            self.up[k] = self.up[self.up[k]]; k = self.up[k]
        return k

    def join(self, a, b):
        self.up[self.find(a)] = self.find(b)

    def of(self, layer, shape):
        """The groups that a shape touches on a layer."""
        return {self.group(layer, k) for k in self.trees[layer].query(shape, predicate="intersects")}

    def group(self, layer, k):
        """The group of a tile."""
        return self.find(self.first[layer] + self.owner[layer][k])


def circuit(board):
    """{(part, pad): net}, the nets, and the parts that are drawn and not fitted: from what the board's circuit.py wrote."""
    m = json.load(open(os.path.join(ROOT, board, "build", "model.json")))
    return ({(r, str(p)): n for r, i in m["parts"].items() for p, n in i["pins"].items()}, set(m["nets"]), {r for r, i in m["parts"].items() if i["dnp"]})


def where(s):
    p = s.representative_point()
    return "(%.2f, %.2f)" % (p.x, p.y)


def nets(d, want, less=0.0, joined=None):
    """[faults], {group: net}: what an electrical tester with a needle on every pad would say."""
    j = joined or Joined(d, less)
    at, out, seen = collections.defaultdict(lambda: collections.defaultdict(list)), [], set()
    for l in LAYERS:
        for t in d[l]:
            if t.pad and t.pad[1] is not None:
                seen.add(t.pad)
                got = j.of(l, t.shape.buffer(-less) if less else t.shape)
                if not got:
                    if not less:
                        out.append("%s.%s has no copper on %s" % (*t.pad, l))
                    continue
                if t.pad in want and want[t.pad]:
                    for g in got:
                        at[want[t.pad]][g].append("%s.%s" % t.pad)
    named = {}
    for pad in sorted(set(want) - seen):
        if want[pad]:
            out.append("%s.%s, on %s, is not plotted" % (*pad, want[pad]))
    for n in sorted(at):
        groups = sorted(at[n].items(), key=lambda kv: -len(kv[1]))
        if len(groups) > 1:
            out.append("%s is in %d pieces: %s hang apart from the rest" % (n, len(groups), ", ".join(sorted(set(groups[1][1]))[:4])))
        for g, pads in groups:
            if g in named and named[g] != n:
                out.append("%s and %s are joined (at %s)" % (named[g], n, pads[0]))
            named.setdefault(g, n)
    return sorted(set(out)), named, j


def gaps(j, limit):
    out, least = [], (9.0, "")
    for l in LAYERS:
        P = j.tile[l]
        a, b = j.trees[l].query(P, predicate="dwithin", distance=0.13)
        for i, k in zip(a, b):
            if i < k and j.group(l, i) != j.group(l, k):
                s = shapely.distance(P[i], P[k])
                p = shapely.shortest_line(P[i], P[k])
                least = min(least, (s, "%s at %s" % (l, where(p))))
                if s < limit:
                    out.append("%.3f mm on %s at %s" % (s, l, where(p)))
    return out, least


def holes(d, j, named):
    out, least = [], {}
    for l in ("F_Cu", "B_Cu"):
        pads = [(t.shape, j.of(l, t.shape)) for t in d[l] if t.kind == "flash" and t.pad and t.pad[1] is not None]
        j.pads = getattr(j, "pads", {}); j.pads[l] = STRtree([p for p, _ in pads]), [g for _, g in pads]
    for kind in ("PTH", "NPTH"):
        for l in LAYERS:
            hits, piece = j.trees[l].query(np.array(d[kind], dtype=object), predicate="dwithin", distance=0.6)
            for h, k in zip(hits, piece):
                if kind == "PTH" and j.find(j.at + int(h)) == j.group(l, k):
                    continue
                hole = d[kind][h]
                s = shapely.distance(hole, j.tile[l][k])
                key = "unplated" if kind == "NPTH" else "a lead's" if hole.area > LEAD else "a via's"
                need = 0.28 if key == "a lead's" else HOLE
                if s < need and l in j.pads:                                 # is what is near a pad? then ask again of what is not
                    tree, groups = j.pads[l]
                    near = [i for i in tree.query(hole, predicate="dwithin", distance=need) if j.group(l, k) in groups[i]]
                    rest = shapely.difference(j.tile[l][k], shapely.union_all([tree.geometries[i].buffer(0.002) for i in near])) if near else None
                    if near and s >= 0.17 and (rest.is_empty or shapely.distance(hole, rest) >= need - 0.002):       # a tile can lie wholly in the pad: the distance to nothing is NaN
                        key, need = key + " to a pad outside", 0.17
                least[key] = min(least.get(key, (9, "")), (s, "%s at %s" % (l, where(hole))))
                if s < need - 0.002:
                    out.append("%s hole %s: %.3f mm to other copper on %s" % (kind, where(hole), s, l))
    every = np.array(d["PTH"] + d["NPTH"], dtype=object)
    a, b = STRtree(every).query(every, predicate="dwithin", distance=0.45)
    for i, k in zip(a, b):
        if i < k:
            s, leads = shapely.distance(every[i], every[k]), every[i].area > LEAD and every[k].area > LEAD
            key = "between leads' holes" if leads else "between holes"
            least[key] = min(least.get(key, (9, "")), (s, where(every[i])))
            if s < (0.45 if leads else 0.20) - 0.002:
                out.append("holes %s and %s are %.3f mm apart" % (where(every[i]), where(every[k]), s))
    return out, least


def rings(d):
    out, least = [], {}
    for l in ("F_Cu", "B_Cu"):
        flat = Near([t.shape for t in d[l] if t.kind == "flash"])
        for h in d["PTH"]:
            g = flat.at(h)
            s = shapely.distance(h, g.boundary) if g.covers(h) else 0.0
            key = "a lead's hole" if h.area > LEAD else "a via's"
            least[key] = min(least.get(key, (9.0, "")), (s, "%s at %s" % (l, where(h))))
            if s < (0.15 if h.area > LEAD else RING) - 0.002:
                out.append("%s, hole %s: %.3f mm" % (l, where(h), s))
    return out, least


def edge(d, j, reach):
    line = shapely.union_all([t.shape.boundary if t.kind == "region" else t.shape for t in d["Edge_Cuts"]])
    outer = shapely.convex_hull(line)
    outer = outer.buffer(-min(min(t.shape.bounds[2] - t.shape.bounds[0], t.shape.bounds[3] - t.shape.bounds[1]) for t in d["Edge_Cuts"]) / 2)      # the middle of the line is the edge
    meant = shapely.union_all([t.shape.buffer(0.5) for l in ("F_Cu", "B_Cu") for t in d[l] if t.pad and t.pad[0] in reach and t.kind == "flash"])
    rim = shapely.difference(outer.buffer(1.0), outer.buffer(-EDGE + 0.001))
    out, least = [], 9.0
    for l in LAYERS:
        for p in j.pieces[l]:
            if l in ("F_Cu", "B_Cu") and not meant.is_empty:
                p = p.difference(meant)
            if p.is_empty:
                continue
            least = min(least, shapely.distance(outer.boundary, p) if outer.covers(p) else 0.0)
            if p.intersects(rim):
                out.append("copper under %.2f mm from the edge on %s at %s" % (EDGE, l, where(p.intersection(rim))))
    return out, least


def mask(d, j, want, face):
    out, n = [], 0
    leads = STRtree([h for h in d["PTH"] if h.area > LEAD])
    for l, m in (("F_Cu", "F_Mask"), ("B_Cu", "B_Mask")):
        parts = shapely.get_parts(shapely.union_all([t.shape for t in d[m]])); open_ = Near(parts)
        who = Near([t.shape for t in d[m]])
        ref = lambda o: next((d[m][k].pad[0] for k in who.tree.query(o, predicate="intersects") if d[m][k].pad), "?")      # noqa: E731, B023
        by = collections.defaultdict(list)
        for t in d[l]:
            if t.pad and t.pad[1] is not None and t.kind == "flash":
                by[t.pad].append(t.shape)
        for pad, g in [(p, q) for p, shapes in by.items() for q in shapely.get_parts(shapely.union_all(shapes))]:
            if face.get(pad[0], l) != l and not len(leads.query(g, predicate="intersects")):      # the far side of a heat pad stays covered
                continue
            n += 1
            c = g.intersection(open_.at(g)).area / g.area
            if c < 0.5 and want.get(pad) is not None:
                out.append("%s.%s on %s is open over only %.0f %% at %s" % (*pad, l, 100 * c, where(g)))
        for o in parts:
            groups = {j.group(l, k) for k in j.trees[l].query(o, predicate="intersects") if j.tile[l][k].intersection(o).area > 1e-4}
            if len(groups) > 1:
                out.append("one opening bares %d nets at %s on %s, %s" % (len(groups), where(o), l, ref(o)))
    return out, n


def paste(d, face):
    out, n = [], 0
    drilled = STRtree(d["PTH"])
    for l, p in (("F_Cu", "F_Paste"), ("B_Cu", "B_Paste")):
        flat = [t for t in d[l] if t.pad and t.pad[1] is not None and t.kind == "flash"]
        lands = Near([t.shape.buffer(0.006) for t in flat])
        for t in d[p]:
            n += 1
            off = t.shape.difference(lands.at(t.shape)).area / t.shape.area
            if off > 0.02:
                out.append("%s: paste of %s at %s lies %.0f %% beside its pad" % (p, t.pad[0] if t.pad else "?", where(t.shape), 100 * off))
        done = Near([t.shape for t in d[p]]) if d[p] else None
        by = collections.defaultdict(list)
        for t in flat:
            by[t.pad].append(t.shape)
        for pad, s in [(p, q) for p, shapes in sorted(by.items()) for q in shapely.get_parts(shapely.union_all(shapes))]:
            wide = [k for k in drilled.query(s, predicate="intersects") if d["PTH"][k].area > LEAD]
            got = s.intersection(done.at(s)).area / s.area if done else 0.0
            if face.get(pad[0]) == l and not wide and got < 0.25:
                out.append("%s.%s: paste on %.0f %% of it" % (*pad, 100 * got))
            if pad[0] not in face and got > 0.02:
                out.append("%s.%s: paste on %.0f %% of it, and nobody places that part" % (*pad, 100 * got))
    return out, n


def fiducials(d, j, named, want):
    """The dots a placing machine's camera looks for. A track that runs into one gives it a net and another shape, and KiCad's rules say nothing (a lesson of two other boards, 2026-12-26)."""
    out, n = [], 0
    for l, m in (("F_Cu", "F_Mask"), ("B_Cu", "B_Mask")):
        found = 0
        for o in shapely.get_parts(shapely.union_all([t.shape for t in d[m] if not t.pad])):
            if abs(o.area - math.pi) > 0.1 or 4 * math.pi * o.area / o.length ** 2 < 0.97:      # no disc of 2 mm
                continue
            in_ = [t for t in d[l] if t.shape.intersection(o).area > 1e-4]
            dot = shapely.union_all([t.shape for t in in_])
            if not in_ or not dot.within(o) or abs(dot.area - math.pi / 4) > 0.03:
                out.append("the fiducial at %s on %s: %s" % (where(o), l, "no copper in its opening" if not in_ else "not one dot of 1 mm alone in its opening"))
            elif any(t.net or t.pad for t in in_) or any(j.group(l, k) in named for k in j.trees[l].query(dot, predicate="intersects")):
                out.append("the fiducial at %s on %s carries the net name %s" % (where(o), l, next((t.net for t in in_ if t.net), "of a pad")))
            found += 1
        n += found
        if found != want:
            out.append("%d fiducials on %s, and %d are meant" % (found, l, want))
    return out, n


def check(d, want, names, face, hand, reach, dots=0):
    """{check: ([faults], what was looked at)}. face: {placed part: the layer it stands on}"""
    r, placed = {}, set(face)
    bad, named, j = nets(d, want)
    pads = {t.pad for l in LAYERS for t in d[l] if t.pad and t.pad[1] is not None}
    text = "%d pads of %d parts, %d nets, %d plated holes; %d pieces of copper" % (len(pads), len({p[0] for p in pads}), len(names), len(d["PTH"]), sum(map(len, j.pieces.values())))
    loose = [(l, k) for l in LAYERS for k in range(len(j.pieces[l])) if j.find(j.first[l] + k) not in named]
    big = [(l, j.pieces[l][k]) for l, k in loose if j.pieces[l][k].area > 1.0]
    r["nets"] = bad, text + "; %d pieces belong to no pad of the circuit%s" % (len(loose), ", over 1 mm2: " + ", ".join("%s %s %.1f" % (l, where(p), p.area) for l, p in big[:6]) if big else "")
    bad2 = [b for b in nets(d, want, NECK / 2)[0] if b not in bad]
    r["necks"] = bad2, "every layer %.2f mm smaller all round" % (NECK / 2)
    bad, least = gaps(j, GAP)
    r["gaps"] = bad, "the least %.3f mm, %s" % least
    bad, least = holes(d, j, named)
    r["holes"] = bad, "; ".join("%s: least %.3f mm, %s" % (k, *v) for k, v in sorted(least.items()))
    bad, least = rings(d)
    r["rings"] = bad, "; ".join("%s: least %.3f mm, %s" % (k, *v) for k, v in sorted(least.items()))
    bad, s = edge(d, j, reach)
    r["edge"] = bad, "the least %.3f mm%s" % (s, ", the lands of %s left out" % ", ".join(reach) if reach else "")
    bad, n = mask(d, j, want, face)
    r["mask"] = bad, "%d pads" % n
    bad, n = paste(d, face)
    r["paste"] = bad, "%d openings" % n
    bad, n = fiducials(d, j, named, dots) if dots else ([], 0)
    r["fiducials"] = bad, "%d" % n if dots else "none, as decided: JLCPCB's rails carry them"
    have = {p[0] for p in pads}
    r["parts"] = (["%s is placed and has no pad" % x for x in sorted(placed - have)] + ["%s has pads, and is neither placed nor in the list for the hand" % x for x in sorted(have - placed - hand)]
                  + ["%s is placed and is in the list for the hand" % x for x in sorted(placed & hand)], "%d placed, %d for the hand, bare or left out" % (len(placed), len(hand)))
    return r


def plant(d, want, placed, dots=0):
    """Faults put into the plotted data, all at once, each on the first part or net that suits: (data, placed, [(check, what its report must say)])."""
    d = {k: list(v) for k, v in d.items()}
    used, out = set(), []
    flash = {t.pad: t for t in d["F_Cu"] if t.pad and t.pad[1] is not None and t.kind == "flash"}
    strokes = {l: collections.defaultdict(list) for l in LAYERS}
    for l in LAYERS:
        for t in d[l]:
            if t.kind == "stroke" and t.net:
                strokes[l][t.net].append(t)
    of = collections.defaultdict(list)
    for p, n in want.items():
        if n:
            of[n].append(p)
    two = sorted({r for r, p in flash if r[0] in "RC" and r in placed and {(r, "1"), (r, "2")} <= set(flash) and want.get((r, "1")) != want.get((r, "2"))})

    def part():                                                              # two pads on the front, no net of it touched before
        for r in two:
            ns = {want[r, "1"], want[r, "2"]}
            if r not in used and not ns & used and len([n for n in ns if len(of[n]) > 40]) <= 1:
                used.update({r}, {n for n in ns if len(of[n]) <= 40})
                return r

    def simple(least, most):                                                 # a net of two pads that one layer's strokes join, of this width
        for n in sorted(of):
            w = [min(t.shape.bounds[2] - t.shape.bounds[0], t.shape.bounds[3] - t.shape.bounds[1]) for t in strokes["F_Cu"].get(n, [])]
            if len(of[n]) == 2 and w and n not in used and all(p in flash for p in of[n]) and not any(strokes[l].get(n) for l in LAYERS[1:]) and least <= min(w) and max(w) <= most \
                    and shapely.distance(flash[of[n][0]].shape, flash[of[n][1]].shape) > 0.5 and not any(t.net == n and t.kind == "region" for t in d["F_Cu"]):
                used.add(n)
                return n
    n = simple(0.05, 9)
    d["F_Cu"] = [t for t in d["F_Cu"] if not (t.net == n and t.kind == "stroke")]
    out.append(("nets", n + " is in"))                                       # a net's tracks forgotten
    r = part(); a, b = flash[r, "1"], flash[r, "2"]
    d["F_Cu"].append(Thing(LineString([a.shape.centroid, b.shape.centroid]).buffer(0.05), "", None, "stroke"))
    out.append(("nets", "%s and %s are joined" % tuple(sorted((want[a.pad], want[b.pad])))))         # a whisker of copper under a part
    r = part(); d["F_Cu"].remove(flash[r, "1"]); out.append(("nets", r + ".1, on"))                  # a pad forgotten
    n = simple(0.05, 9)
    wide = lambda g: min(math.dist(p, q) for p, q in zip(list(g.minimum_rotated_rectangle.exterior.coords)[:2], list(g.minimum_rotated_rectangle.exterior.coords)[1:3]))      # noqa: E731
    d["F_Cu"] = [t if not (t.net == n and t.kind == "stroke") else t._replace(shape=t.shape.buffer(0.03 - wide(t.shape) / 2)) for t in d["F_Cu"]]
    out.append(("necks", n + " is in"))                                      # tracks thinned to 0.06 mm
    r = part(); a, b = flash[r, "1"].shape, flash[r, "2"].shape
    p, q = shapely.shortest_line(a, b).coords
    s = 0.05 / math.dist(p, q)
    c = [p[k] + (q[k] - p[k]) * 2 * s for k in (0, 1)]
    d["F_Cu"].append(Thing(Point(c).buffer(0.05, Q), "", None, "flash")); out.append(("gaps", "0.050 mm on F_Cu"))      # a spatter of copper
    x0, y0, x1, y1 = shapely.union_all([t.shape for t in d["Edge_Cuts"]]).bounds
    d["NPTH"].append(Point((x0 + x1) / 2, (y0 + y1) / 2).buffer(0.5, Q)); out.append(("holes", "NPTH hole (%.2f" % ((x0 + x1) / 2)))      # a hole through the planes
    k = next(i for i, h in enumerate(d["PTH"]) if h.area < 0.06)
    c = d["PTH"][k].centroid
    d["PTH"][k] = translate(d["PTH"][k], 0.08, 0); out.append(("rings", "hole (%.2f, " % (c.x + 0.08)))      # a hole drilled beside its pad
    d["B_Cu"].append(Thing(Point(x0 + 0.15, (y0 + y1) / 2).buffer(0.1, Q), "", None, "flash")); out.append(("edge", "from the edge on B_Cu"))
    r = part(); m = flash[r, "1"].shape
    d["F_Mask"] = [t for t in d["F_Mask"] if not t.shape.contains(m.centroid)]; out.append(("mask", r + ".1 on F_Cu is open over only"))      # an opening forgotten
    lands = collections.defaultdict(list)
    for t in d["F_Cu"]:
        if t.pad and t.pad[1] is not None and t.kind == "flash" and want.get(t.pad) is not None and t.shape.area > 0.3:
            lands[t.pad].append(t.shape)
    pad, m = next((p, s[0]) for p, s in sorted(lands.items()) if p[0].startswith("J") and len(shapely.get_parts(shapely.union_all(s))) > 2)
    d["F_Mask"] = [t for t in d["F_Mask"] if not t.shape.contains(m.centroid)]; out.append(("mask", "%s.%s on F_Cu is open over only" % pad))      # one leg of several covered
    if dots:
        o = [q for q in shapely.get_parts(shapely.union_all([t.shape for t in d["F_Mask"] if not t.pad])) if abs(q.area - math.pi) < 0.1][:2]
        c = o[0].centroid; d["F_Cu"].append(Thing(LineString([(c.x + 0.45, c.y), (c.x + 0.8, c.y)]).buffer(0.05), "", None, "stroke"))      # a track's end in a fiducial
        d["F_Cu"] = [t._replace(net="GND") if t.shape.within(o[1]) else t for t in d["F_Cu"]]              # and one plotted under a net's name
        out += [("fiducials", "not one dot of 1 mm alone"), ("fiducials", "carries the net name GND")]
    r = part(); m = flash[r, "1"].shape
    d["F_Mask"].append(Thing(m.union(flash[r, "2"].shape).convex_hull, "", (r, None), "flash")); out.append(("mask", "one opening bares 2 nets"))
    r = part(); m = flash[r, "1"].shape
    k = next(i for i, t in enumerate(d["F_Paste"]) if t.shape.intersects(m))
    d["F_Paste"][k] = d["F_Paste"][k]._replace(shape=translate(d["F_Paste"][k].shape, 0.6, 0.6)); out += [("paste", "beside its pad"), ("paste", r + ".1: paste on")]
    r = part(); out += [("parts", r + " has pads, and is neither"), ("paste", r + ".1: paste on 100 % of it, and nobody")]
    return d, {k: v for k, v in placed.items() if k != r}, out


def rows(path):
    return list(csv.DictReader(io.StringIO(open(path, encoding="utf-8-sig").read())))


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if not a or a[0] not in BOARDS or set(sys.argv[1:]) - set(a) - {"--planted"}:
        sys.exit(__doc__)
    name, reach = BOARDS[a[0]]
    release = os.path.join(ROOT, a[0], "mfg", "release")
    path = a[1] if len(a) > 1 else os.path.join(release, name + "_gerbers.zip")
    near = os.path.dirname(os.path.abspath(path))
    d = read(path, name)
    want, names, left = circuit(a[0])
    placed = {r["Designator"]: "F_Cu" if r["Layer"].lower().startswith("t") else "B_Cu" for r in rows(os.path.join(near, name + "_cpl_jlcpcb_upload.csv"))}
    hand = {x for f in (os.path.join(near, "hand_solder.csv"),) if os.path.exists(f) for r in rows(f) for x in re.split(r"[ ,]+", next(v for k, v in r.items() if k and "esignator" in k or k == "Reference"))}
    hand |= {r for r, _ in want if r.startswith("TP")} | left
    if "--planted" in sys.argv:
        d, placed, expect = plant(d, want, placed, FIDUCIALS[a[0]])
        r = check(d, want, names, placed, hand, reach, FIDUCIALS[a[0]])
        lost = [(k, text) for k, text in expect if not any(text in b for b in r[k][0])]
        print("%s: %d faults planted in the plotted files, %d found" % (name, len(expect), len(expect) - len(lost)))
        for k, text in lost:
            print("NOT FOUND by %s: %s; it said %s" % (k, text, r[k][0][:6]))
        return 1 if lost else 0
    r = check(d, want, names, placed, hand, reach, FIDUCIALS[a[0]])
    print("%s: the plotted files against the circuit" % name)
    for k, (bad, n) in r.items():
        print("%-8s %s  [%s]" % (k, "ok" if not bad else "%d FAULTS" % len(bad), n))
        for b in bad[:12] + (["... and %d more" % (len(bad) - 12)] if len(bad) > 12 else []):
            print("         " + b)
    return 1 if any(b for b, _ in r.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
