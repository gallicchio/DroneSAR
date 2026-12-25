#!/usr/bin/env python3
"""Lays single nets through finished copper, moving nothing or as little as it can: for the last few that the router (droute.py) leaves boxed in.

    python3 digitizer/gen/onenet.py [NET ...]      dump the board as built, join these nets (or every net that is in pieces), save into routes.json

From ECP5-white-rabbit's tools/onenet.py; what is new here: the planes on In2, which join every via that stands in them, and this board's frame.
Works on build/copper.json, a dump of the built board (onenet_/dump.py). By hand:

    import onenet; b = onenet.Board(); b.drop("ETH_MDIO", near=(98, 32, 3)); b.track("ETH_MDC", "F.Cu", [(99.1, 32), (98.8, 32.1)]); b.via("ETH_MDC", 98.8, 32.1)
    b.join("ETH_MDC")          # every piece of the net's copper into one, or False
    b.save()                   # the changes into gen/routes.json, in the stage that held the copper, the new in "rest"
"""
import collections, json, math, os, re, subprocess, sys                 # noqa: E401
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAYERS = ["F.Cu", "In3.Cu", "B.Cu"]
EXE = os.path.join(ROOT, "build", "maze")
APART = re.compile(r"^(CLK|CLK50|CKA_|CKB_|MDI\d|[IQ][12])[PN]?C?$|^[IQ][12]_")          # these keep 0.15 mm
STILL = re.compile(r"^(\dV\d|V6|VBUS|VBAT|CLK|CKA|CKB|MDI|[IQ][12]|USB_[DJ]|U\d+_|VOCM|VREF|GND$|AD[AB]_DCO|ETH_[RT]XC|PHY_|Y\d_)")      # push() never moves these
FAST = re.compile(r"^(AD[AB]_|U2[12]_|ETH_[RT]X|PHY_|Y\d_|FL_|CLK)")                 # only on the outer layers, over a solid ground: In3 lies beside the supplies


def spots(x0, y0, x1, y1, step=0.05):
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / step + 0.5))
    return [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]


def segdist(a, b, c, d):
    """Between the segments a-b and c-d."""
    def pt(p, u, v):
        dx, dy = v[0] - u[0], v[1] - u[1]; q = dx * dx + dy * dy
        t = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / q)) if q else 0
        return math.hypot(p[0] - u[0] - t * dx, p[1] - u[1] - t * dy)
    side = lambda u, v, w: (w[1] - u[1]) * (v[0] - u[0]) - (v[1] - u[1]) * (w[0] - u[0])          # noqa: E731
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))


def inside(x, y, P):
    hit = False
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


class Board:
    def __init__(self, dump=os.path.join(ROOT, "build", "copper.json"), state=None):
        self.o = json.load(open(dump)); self.new, self.gone = {"tracks": [], "vias": []}, []
        import dcopper
        x0, y0, x1, y1 = dcopper.PAIRS_WAY
        self.walls = [("B.Cu", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])]                      # (layer, polygon): no track of ours there
        path = os.path.join(HERE, "routes.json")
        kept = json.load(open(path)) if os.path.exists(path) else {}
        kept = kept or {"none": {"tracks": [], "vias": []}}                                    # only the last stage's copper is ours to move: the rest is planned or kept
        loose = {self._key(k, t) for k in ("tracks", "vias") for t in kept[list(kept)[-1]][k]}
        for k in ("tracks", "vias"):
            for t in self.o[k]:
                t[-1] = self._key(k, t) not in loose
        if state:
            self.new, gone = json.load(open(state)); self.gone = [tuple(g) for g in gone]
            mine = {self._key(k, t) for k in ("tracks", "vias") for t in self.new[k]}
            for k in ("tracks", "vias"):
                for t in self.o[k]:
                    if self._key(k, t) in mine:
                        t[-1] = False

    @staticmethod
    def _key(kind, t):
        r = lambda v: round(v, 3) + 0.0                                                        # noqa: E731
        if kind == "vias":
            return (t[0], r(t[1]), r(t[2]))
        a, b = (r(t[2]), r(t[3])), (r(t[4]), r(t[5]))
        return (t[0], t[1], min(a, b), max(a, b))

    def keep(self, dump, state):
        json.dump(self.o, open(dump, "w")); json.dump([self.new, self.gone], open(state, "w"))

    def track(self, net, layer, pts, w=0.15):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            t = [net, layer, round(a, 3), round(b, 3), round(c, 3), round(d, 3), w]
            self.o["tracks"].append(t + [False]); self.new["tracks"].append(t)

    def via(self, net, x, y, d=0.45, hole=0.25):
        self.o["vias"].append([net, x, y, d, hole, False]); self.new["vias"].append([net, x, y, d, hole])

    def drop(self, net, near=None, box=None, outside=None):
        """Takes away the net's loose copper: all of it, or what has an end within near = (x, y, radius), what lies wholly in box = (x0, x1, y0, y1), or what
        does not lie wholly in `outside`. Planned copper and the earlier stages' stay."""
        n = 0
        for kind in ("tracks", "vias"):
            keep = []
            for t in self.o[kind]:
                p = [(t[2], t[3]), (t[4], t[5])] if kind == "tracks" else [(t[1], t[2])]
                near_ = not near or any((x - near[0]) ** 2 + (y - near[1]) ** 2 <= near[2] ** 2 for x, y in p)
                box_ = not box or all(box[0] <= x <= box[1] and box[2] <= y <= box[3] for x, y in p)
                out_ = not outside or not all(outside[0] <= x <= outside[1] and outside[2] <= y <= outside[3] for x, y in p)
                hit = t[0] == net and not t[-1] and near_ and box_ and out_
                if hit:
                    n += 1; self.gone.append((kind, t[:-1]))
                    self.new[kind] = [q for q in self.new[kind] if q != t[:-1]]
                else:
                    keep.append(t)
            self.o[kind] = keep
        return n

    def pieces(self, net):
        """The net's copper in groups that touch: [[(layer mask, [points])], ...]."""
        it = []
        for t in self.o["tracks"]:
            if t[0] == net and t[1] in LAYERS:
                it.append((1 << LAYERS.index(t[1]), spots(*t[2:6]), t[6] / 2))
        for v in self.o["vias"]:
            if v[0] == net:
                it.append((7, [(v[1], v[2])], v[3] / 2))
        for p in self.o["pads"]:
            if p[0] == net:
                xs, ys = [q[0] for q in p[5]], [q[1] for q in p[5]]
                n = lambda a, b: max(1, int((b - a) / 0.05))                                   # noqa: E731
                pts = [(x, y) for i in range(n(min(xs), max(xs)) + 1) for j in range(n(min(ys), max(ys)) + 1)
                       for x, y in [(min(xs) + 0.05 * i, min(ys) + 0.05 * j)] if all(inside(x + u, y + v, p[5]) for u in (-0.07, 0.07) for v in (-0.07, 0.07))] or [(p[3], p[4])]      # well inside: an end on the rounded corner's outside is no connection
                it.append((7 if p[6] else sum(1 << LAYERS.index(l) for l in p[2]), pts, 0.03))
        g = list(range(len(it)))
        def find(i):
            while g[i] != i:
                g[i] = g[g[i]]; i = g[i]
            return i
        for i in range(len(it)):
            for j in range(i):
                if it[i][0] & it[j][0] and find(i) != find(j):
                    r = it[i][2] + it[j][2]
                    a, b = it[i][1], it[j][1]
                    ends = lambda q: q if len(q) < 3 or q is not a and q is not b else q       # noqa: E731
                    if min((x - u) ** 2 + (y - v) ** 2 for x, y in ends(a)[::2] + a[-1:] for u, v in ends(b)[::2] + b[-1:]) <= r * r:
                        g[find(i)] = find(j)
        for z in self.o["zones"]:                                                             # a pour joins what stands in it
            if z[0] == net and z[1] in LAYERS:
                m = [i for i in range(len(it)) if it[i][0] >> LAYERS.index(z[1]) & 1 and any(inside(x, y, z[2]) and not any(inside(x, y, h) for h in z[3]) for x, y in it[i][1][::4] + it[i][1][-1:])]
                for i in m[1:]:
                    g[find(i)] = find(m[0])
        for z in self.o["zones"]:                                                             # and a plane every via that stands in it
            if z[0] == net and z[1] not in LAYERS:
                m = [i for i in range(len(it)) if it[i][0] == 7 and any(inside(x, y, z[2]) and not any(inside(x, y, h) for h in z[3] if (max(q[0] for q in h) - min(q[0] for q in h)) > 0.9) for x, y in it[i][1][:1])]
                for i in m[1:]:
                    g[find(i)] = find(m[0])
        out = {}
        for i in range(len(it)):
            out.setdefault(find(i), []).append(it[i][:2])
        return list(out.values())

    def join(self, net, w=0.15, via=(0.45, 0.25), clear=0.132, margin=8.0, viacost=1.2, layers=LAYERS, dear=20.0, log=True, soft=None):
        if FAST.search(net):
            layers = [q for q in layers if q != "In3.Cu"]
        while True:
            P = self.pieces(net)
            if len(P) < 2:
                return True
            P.sort(key=lambda p: sum(len(q[1]) for q in p))
            if not self._one(net, P[0], [q for p in P[1:] for q in p], w, via, clear, margin, viacost, layers, dear, log, soft):
                return False

    def _one(self, net, A, B, w, via, clear, margin, viacost, layers, dear, log, soft=None):
        pts = [q for a in A for q in a[1]]
        near = min((max(abs(x - u), abs(y - v)), u, v) for x, y in pts[::max(1, len(pts) // 50)] for b in B for u, v in b[1][::5] + b[1][-1:])
        ax, ay = zip(*(pts + [near[1:]]))
        x0, x1, y0, y1 = max(0.4, min(ax) - margin), min(99.6, max(ax) + margin), max(-7.6, min(ay) - margin), min(57.6, max(ay) + margin)
        x0, y0 = round(x0 / 0.05) * 0.05, round(y0 / 0.05) * 0.05
        L = ["%.3f %.3f 0.05 %d %d %g 0.02" % (x0, y0, (x1 - x0) / 0.05, (y1 - y0) / 0.05, viacost)]
        put = lambda k, m, a, b, c: L.append("%s %d %.4f %.4f %d %s" % (k, m, a, b, len(c), " ".join("%.3f" % q for q in c)))      # noqa: E731
        hit = lambda xs, ys: max(xs) > x0 - 2 and min(xs) < x1 + 2 and max(ys) > y0 - 2 and min(ys) < y1 + 2                    # noqa: E731
        c = lambda n: max(clear, 0.155) if APART.search(n) or APART.search(net) else clear                                    # noqa: E731
        for l in range(3):
            if LAYERS[l] not in layers:
                put("poly", 1 << l, 0.01, 0, [x0 - 1, y0 - 1, x1 + 1, y0 - 1, x1 + 1, y1 + 1, x0 - 1, y1 + 1])
        for t in self.o["tracks"]:
            if t[0] != net and t[1] in LAYERS and hit((t[2], t[4]), (t[3], t[5])):
                q = soft is not None and not t[-1] and not STILL.search(t[0])
                put("sline" if q else "line", 1 << LAYERS.index(t[1]), t[6] / 2 + w / 2 + c(t[0]), t[6] / 2 + via[0] / 2 + c(t[0]), t[2:6] + ([soft[t[0]]] if q else []))
        for v in self.o["vias"]:
            if hit((v[1],), (v[2],)):
                q = soft is not None and not v[-1] and v[0] != net and not STILL.search(v[0])
                if v[0] != net:
                    put("sline" if q else "line", 7, v[3] / 2 + w / 2 + c(v[0]), v[3] / 2 + via[0] / 2 + c(v[0]), [v[1], v[2], v[1], v[2]] + ([1.5 * soft[v[0]]] if q else []))
                if not q:
                    put("line", 0, 0, v[4] / 2 + via[1] / 2 + 0.255, [v[1], v[2], v[1], v[2]])
        for p in self.o["pads"]:
            xs, ys = [q[0] for q in p[5]], [q[1] for q in p[5]]
            if hit(xs, ys):
                if p[0] != net:
                    e = 0.06 if p[6] and not p[0] else 0.0                                # a bare hole: the board's rule is 0.17 mm from its edge
                    put("poly", 7 if p[6] else sum(1 << LAYERS.index(l) for l in p[2]), w / 2 + c(p[0]) + e, via[0] / 2 + c(p[0]) + e, [v for q in p[5] for v in q])
                if p[6]:
                    put("line", 0, 0, p[6] / 2 + via[1] / 2 + 0.255, [p[3], p[4], p[3], p[4]])
        for l, P in self.walls:
            if hit([q[0] for q in P], [q[1] for q in P]):
                put("poly", 1 << LAYERS.index(l), w / 2 + 0.2, 0, [v for q in P for v in q])
        for tr, vi, ls, P in self.o.get("areas", []):
            if hit([q[0] for q in P], [q[1] for q in P]):
                put("poly", sum(1 << LAYERS.index(l) for l in ls if l in LAYERS) if tr else 0, w / 2 if tr else 0, via[0] / 2 if vi else 0, [v for q in P for v in q])
        for n, l, P in self.o["pours"]:                                                      # a supply's planned copper is dear to cross
            if n != net and l in LAYERS and hit([q[0] for q in P], [q[1] for q in P]):
                P = [v for q in P for v in q]
                if n.endswith("_SW"):                                                       # and a switching node's is not crossed at all, nor pierced
                    put("poly", 1 << LAYERS.index(l), w / 2 + 0.15, via[0] / 2 + 0.15, P)
                else:
                    put("dear", 1 << LAYERS.index(l), dear, 0, P)
                    put("spoly", 0, 0, 0.1, P + [8.0])
        for k, S in (("from", A), ("to", B)):
            for m, q in S:
                q = [p for p in q if x0 < p[0] < x1 and y0 < p[1] < y1]
                if q:
                    put(k, m, 0, 0, [v for p in q for v in p])
        src = os.path.join(HERE, "onenet_", "maze.cpp")
        if not os.path.exists(EXE) or os.path.getmtime(EXE) < os.path.getmtime(src):
            subprocess.run(["g++", "-O3", "-march=native", "-o", EXE, src], check=True)
        r = subprocess.run([EXE], input="\n".join(L), capture_output=True, text=True).stdout.split("\n")
        if r[0] == "none" or not r[0]:
            if log:
                print("%s: no way from (%.2f, %.2f) to (%.2f, %.2f)" % (net, *pts[0], *near[1:]))
            return False
        p = [(int(a), float(x), float(y)) for a, x, y in (q.split() for q in r if q)]
        run, n0, v0 = [p[0]], len(self.new["tracks"]), len(self.new["vias"])
        for q in p[1:] + [None]:
            if q is None or q[0] != run[-1][0]:                                               # the layer ends: its corners only
                k = [run[0]] + [b for a, b, d in zip(run, run[1:], run[2:]) if abs((b[1] - a[1]) * (d[2] - b[2]) - (b[2] - a[2]) * (d[1] - b[1])) > 1e-9] + ([run[-1]] if len(run) > 1 else [])
                self.track(net, LAYERS[run[0][0]], [t[1:] for t in k], w)
                if q:
                    self.via(net, run[-1][1], run[-1][2], *via); run = [q]
            else:
                run.append(q)
        if log:
            t = self.new["tracks"][n0:]
            print("%s: %.1f mm, %d vias, (%.2f, %.2f) to (%.2f, %.2f)" % (net, sum(((a[4] - a[2]) ** 2 + (a[5] - a[3]) ** 2) ** .5 for a in t), len(self.new["vias"]) - v0, *p[0][1:], *p[-1][1:]))
        return True

    @staticmethod
    def _shape(kind, t):
        if kind == "tracks":
            return (1 << LAYERS.index(t[1]) if t[1] in LAYERS else 0, (t[2], t[3]), (t[4], t[5]), t[6] / 2)
        return (7, (t[1], t[2]), (t[1], t[2]), t[3] / 2)

    def clash(self, net, n0, v0, clear=0.128, anyone=False):
        """The last stage's copper of other nets that the net's new copper (from the n0th new track and the v0th new via on) comes too near to: {net: [(kind, item)]}."""
        mine = [self._shape("tracks", t) for t in self.new["tracks"][n0:] if t[0] == net] + [self._shape("vias", v) for v in self.new["vias"][v0:] if v[0] == net]
        out = {}
        for kind in ("tracks", "vias"):
            for t in self.o[kind]:
                if t[0] == net or t[-1] or not (anyone or not STILL.search(t[0])):
                    continue
                m, a, b, r = self._shape(kind, t)
                for m2, c, d, r2 in mine:
                    R = r + r2 + (0.153 if APART.search(net) or APART.search(t[0]) else clear) - 0.004
                    if m & m2 and min(a[0], b[0]) - R < max(c[0], d[0]) and max(a[0], b[0]) + R > min(c[0], d[0]) and min(a[1], b[1]) - R < max(c[1], d[1]) and max(a[1], b[1]) + R > min(c[1], d[1]) \
                            and segdist(a, b, c, d) < R:
                        out.setdefault(t[0], []).append((kind, t)); break
        return out

    def lift(self, items):
        """Takes these (kind, item) off the board and prunes their nets; returns the nets."""
        nets = []
        for kind, t in items:
            if t in self.o[kind]:
                self.o[kind].remove(t); self.gone.append((kind, t[:-1])); self.new[kind] = [q for q in self.new[kind] if q != t[:-1]]
                if t[0] not in nets:
                    nets.append(t[0])
        for n in nets:
            self.prune(n)
        return nets

    def push(self, nets, tries=60, price=10.0, **kw):
        """Joins every net, moving slow neighbours out of the way and laying them again after; the more often a net was moved, the dearer it is to move."""
        soft, todo = collections.defaultdict(lambda: price), list(nets)
        failed = {}
        while todo and tries:
            net, tries = todo.pop(0), tries - 1
            n0, v0 = len(self.new["tracks"]), len(self.new["vias"])
            if self.join(net, log=False, **kw) or self.join(net, log=False, **dict(kw, via=(0.35, 0.2), margin=12.0)):
                continue
            n0, v0 = len(self.new["tracks"]), len(self.new["vias"])
            if not self.join(net, soft=soft, log=False, **dict(kw, via=(0.35, 0.2), margin=12.0)):
                failed[net] = failed.get(net, 0) + 1                                           # others may open the way: once more at the end
                if failed[net] < 3:
                    todo.append(net)
                continue
            hit = self.clash(net, n0, v0)
            print("   %s pushes %s" % (net, " ".join(sorted(hit))))
            for n, items in hit.items():
                soft[n] *= 1.7
                self.lift(items)
                if n not in todo:
                    todo.append(n)
        return todo + [n for n in failed if len(self.pieces(n)) > 1 and n not in todo]

    def prune(self, net, near=None):
        """Takes away the net's tracks and vias of the last stage that end in nothing, until none does; with near = (x, y, radius), only there.
        If the net would be in more pieces after it than before, nothing is taken and False comes back."""
        was = len(self.pieces(net))
        keep = ({k: list(self.o[k]) for k in ("tracks", "vias")}, list(self.gone), {k: list(v) for k, v in self.new.items()})
        self._prune(net, near)
        if len(self.pieces(net)) > was:
            for k in ("tracks", "vias"):
                self.o[k] = keep[0][k]
            self.gone, self.new = keep[1], keep[2]
            return False
        return True

    def _prune(self, net, near=None):
        pads = [p for p in self.o["pads"] if p[0] == net]
        while True:
            T, V, bad = [t for t in self.o["tracks"] if t[0] == net], [v for v in self.o["vias"] if v[0] == net], []
            def held(x, y, layer, me, r):
                if any((layer is None or p[6] or layer in p[2]) and inside(x, y, p[5]) for p in pads):
                    return True
                if any(v is not me and (v[1] - x) ** 2 + (v[2] - y) ** 2 <= (v[3] / 2 + 0.01) ** 2 for v in V):
                    return True
                if any(z[0] == net and z[1] == layer and inside(x, y, z[2]) for z in self.o["pours"]):
                    return True
                if r and any(t is not me and t[1] == layer and min((t[2] - x) ** 2 + (t[3] - y) ** 2, (t[4] - x) ** 2 + (t[5] - y) ** 2) <= (r + 0.01) ** 2 for t in T):
                    return True                                                               # a via holds a track that ends anywhere in its pad
                for t in T:
                    if t is not me and (layer is None or t[1] == layer):
                        dx, dy = t[4] - t[2], t[5] - t[3]; q = dx * dx + dy * dy
                        k = max(0, min(1, ((x - t[2]) * dx + (y - t[3]) * dy) / q)) if q else 0
                        if (x - t[2] - k * dx) ** 2 + (y - t[3] - k * dy) ** 2 <= (t[6] / 2 + 0.01) ** 2:
                            return True
                return False
            for t in T:
                if t[1] in LAYERS and not t[-1] and not (held(t[2], t[3], t[1], t, 0) and held(t[4], t[5], t[1], t, 0)):
                    bad.append(("tracks", t))
            for v in V:                                                                       # a via with copper on fewer than two layers (planes count as copper)
                on = sum(held(v[1], v[2], l, v, v[3] / 2) for l in LAYERS) + any(z[0] == net and z[1] not in LAYERS for z in self.o["pours"]) + (net == "GND") * 2
                if on < 2 and not v[-1]:
                    bad.append(("vias", v))
            if not bad:
                return
            if near:
                bad = [(k, t) for k, t in bad if any((x - near[0]) ** 2 + (y - near[1]) ** 2 <= near[2] ** 2 for x, y in ([(t[2], t[3]), (t[4], t[5])] if k == "tracks" else [(t[1], t[2])]))]
                if not bad:
                    return
            for kind, t in bad:
                self.o[kind].remove(t); self.gone.append((kind, t[:-1])); self.new[kind] = [q for q in self.new[kind] if q != t[:-1]]

    def save(self, stage=None):
        import droute
        near = lambda a, b: a[0] == b[0] and all(abs(x - y) < 0.002 if not isinstance(x, str) else x == y for x, y in zip(a[1:], b[1:]))      # noqa: E731
        kept, lost = json.load(open(droute.KEPT)), []
        stage = stage or list(kept)[-1]
        for kind, t in self.gone:
            n = 0
            back = t[:2] + t[4:6] + t[2:4] + t[6:] if kind == "tracks" else t
            for s in kept:
                k = [q for q in kept[s][kind] if not near(q, t) and not near(q, back)]
                n += len(kept[s][kind]) - len(k)
                kept[s][kind] = k
            if not n and not any(near(t, q) for q in self.new[kind]):
                lost.append(t)
        for kind in ("tracks", "vias"):
            kept[stage][kind] += self.new[kind]
        droute.write(kept)
        print("saved: %d tracks and %d vias new, %d pieces gone%s" % (len(self.new["tracks"]), len(self.new["vias"]), len(self.gone), "; not in routes.json (planned copper?): %s" % lost[:6] if lost else ""))


def dump(board=None):
    """The built board's copper into build/copper.json."""
    sys.path[:0] = [HERE]
    import board_info as BI
    sys.path.append(BI.TOOLS)
    import kienv
    subprocess.run(kienv.python() + [os.path.join(HERE, "onenet_", "dump.py"), board or BI.PCB, os.path.join(ROOT, "build", "copper.json")], check=True, stderr=subprocess.DEVNULL)


def main():
    dump()
    b = Board()
    nets = sys.argv[1:] or [n for n in sorted({p[0] for p in b.o["pads"] if p[0]}) if n != "GND" and sum(p[0] == n for p in b.o["pads"]) > 1 and len(b.pieces(n)) > 1]
    print("%d nets in pieces: %s" % (len(nets), " ".join(nets)))
    left = b.push(nets)
    print("left: %s" % (" ".join(left) or "none"))
    b.save()
    return bool(left)


if __name__ == "__main__":
    sys.exit(main())
