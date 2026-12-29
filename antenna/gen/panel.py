#!/usr/bin/env python3
"""The panel of four, as numbers and as copper: the one place both come from. The circuit check (feed.py), the field solver
(antenna/sim/solve_panel.py) and the KiCad boards (boards.py) all call geometry() and draw nothing of their own. COMPUTED, NOTHING BUILT.

    PY=~/.local/micromamba/envs/em/bin/python            (numpy, shapely)
    $PY antenna/gen/panel.py [key=value ...]             checks the copper against itself and prints it
    $PY antenna/gen/panel.py draw FILE.png [key=value]   the feed board as seen from the front, through the ground plane

Coordinates in mm, seen FROM THE FRONT (the side that radiates), the panel's centre at 0: x along the track, y up. The back of the feed
board, with its lines and jacks, is therefore seen here as if through the board.

    patch board     FR-4 0.6 mm, the four patches on its under side
    air             3 mm, set by spacers
    feed board      RO4350B 0.508 mm: front = the ground plane with eight slots, back = the lines and the two jacks

The four patches are series n's (antenna/sim/solve_panel.py patch), mirrored in both directions about the centre, each with its V slot outwards.
A patch mirrored left to right turns its H port's phase over, one mirrored top to bottom its V port's: the line to it is half a wave
longer. The splits, each of one 50 ohm line into two 50 ohm arms:

    H, the inner network. The bar of each row is split at x = -lam/4, so the right arm is lam/2 longer. The two bars' 25 ohm go through
       35.4 ohm and 70.7 ohm quarter-waves (a binomial step, 25 -> 50 -> 100) along the trunk; two 100 ohm meet at the jack: 50.
    V, the outer network. The bar above the top row and the one below the bottom row are split in their middle; a 35.4 ohm quarter-wave
       brings each back to 50 ohm; the two lines run round the left side and meet, through 70.7 ohm quarter-waves, lam/4 off the
       middle, so the lower one is lam/2 longer.

The jacks are vertical SMAs on the back. A vertical jack's flat grounded base would lie on any line that left it on its own side, with solder
mask between: a short waiting to happen, and 1 pF until then. So the pin is soldered on the front, a few mm of coplanar line in the
ground plane take the signal out from over the base, and a via takes it to the lines on the back. A shorted quarter-wave stub of thin
line at each via holds the line at ground for DC: a patch charges in dry wind, and the head's transmit jacks have no path of their own.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C0 = 299.792458                                         # mm GHz

P = dict(
    f0=5.7875, flo=5.650, fhi=5.925,                    # GHz: the band's middle and its ends
    er=3.66, h=0.508, tand=0.0037,                      # the feed board: RO4350B, 20 mil, its design permittivity
    size=90.0, corner=3.0,                              # both boards, square
    dx=35.0, dy=37.0,                                   # between patch centres
    L=17.86, Ly=18.33,                                  # the patch (series u: docs/ANTENNA.md; join.py put it with the feed)
    gap=3.0, tp=0.6, er_p=4.4, tand_p=0.02,             # air; the patch board
    # the slots, about the patch's centre, for a patch whose H line comes from the left and V line from below (series n)
    ls=7.75, ws=0.8, lb=3.4, wb=0.8, off=3.0, lst=2.9, wst=1.12,
    tee=4.5, lsb=8.7, lbb=3.95, lstb=2.15, wstb=2.0,
    # line widths: 50 ohm, and the quarter-waves' 35.4 and 70.7 ohm (feed.py says what each is by formula)
    w50=1.12, w35=1.87, w71=0.72, wdc=0.25,
    w71v=0.80,                                          # V's narrow quarter waves, wider than 70.7 ohm asks: they fit the patch as the panel has it (sim/join.py)
    lam=31.20,                                          # a wavelength on the 50 ohm line at f0 (feed.py)
    q35=8.65,                                           # V's wide quarter wave: 7.45 by formula, but it begins 1.3 mm out from the bar's middle (sim/split.py)
    q71=7.82, qdc=8.00, dcx=4.3,                        # quarter-waves on the narrow and thin lines; how far V's thin one goes left before it turns down
    ybar=29.0, yout=38.5, xside=37.2,                   # V: the bars, the lines outside them, the line down the left side
    # the jack: Samtec SMA-J-P-H-ST-TH1, a vertical SMA with a flat base (its print, revision H: base 7.00 mm square, four legs 1.02 mm
    # square on 5.08 mm, pin 1.27 mm round, all 3.95 mm long, holes 1.60 mm). The legs and the pin have to be cut to 0.8 mm in front of
    # the board: as delivered they reach 3.4 mm out, and the patch board is at 3.0
    leg=2.54, leg_drill=1.6, leg_pad=2.4, pin_drill=1.5, pin_pad=2.0, base=7.4,
    anti_b=4.2, anti_f=5.4,                             # the ground's opening round the pin, on the back and on the front
    reach=5.0,                                          # from the pin to the via that takes the signal to the back
    wc=1.70, gc=0.45,                                   # the coplanar line on the front: width, gap
    via_drill=0.5, via_pad=1.0,                         # the signal's via
    gv_drill=0.3, gv_pad=0.6,                           # ground vias
    keep=0.5,                                           # ground pad under the jack to any line on the back
    hole=3.2, hole_at=41.0,                             # M3, on an 82 mm square
    posts=((0.0, 23.0), (0.0, -23.0), (32.0, 0.0), (-29.5, -6.0)),      # more spacers, nylon, where no field is
    post_hole=2.7, post_od=5.0,                         # M2.5
)

# The same panel for 10.0 to 10.5 GHz (docs/XBAND.md): a trial of the design at the band where a line and a via are twice as long in waves. Every length
# begins as the C-band one times 5.7875 / 10.25 and is then solved again; the laminate, the jack and the drills stay as they are.
X = dict(
    f0=10.25, flo=10.0, fhi=10.5, size=62.0, dx=19.76, dy=20.9, L=9.87, Ly=10.38, gap=1.7, tp=0.4,
    ls=4.25, ws=0.45, lb=1.85, wb=0.45, off=1.70, lst=1.55, wst=1.10, tee=2.55, lsb=4.75, lbb=2.15, lstb=1.25, wstb=1.60, wc=1.20,
    w50=1.10, w35=1.87, w71=0.60, w71v=0.66, lam=17.14, q35=5.4, q71=4.40, qdc=4.5, dcx=2.2, ybar=16.5, yout=22.7, xside=24.3,
    hole_at=27.5, posts=((0.0, 12.65), (0.0, -12.65), (18.2, 0.0), (-18.4, -4.6)),
)


def case(argv):
    """key=value ...; band=x takes the X-band panel's numbers first."""
    p = dict(P)
    if "band=x" in argv:
        p.update(X)
        argv = [a for a in argv if a != "band=x"]
    for a in argv:
        k, v = a.split("=")
        assert k in p, k
        p[k] = float(v)
    return p


def rect(x0, y0, x1, y1):
    from shapely.geometry import box
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def seg(a, b, w, ea=0.0, eb=0.0):
    """A straight piece of line from a to b, w wide, ends moved out by ea and eb. Along an axis only."""
    (x0, y0), (x1, y1) = a, b
    assert abs(x0 - x1) < 1e-9 or abs(y0 - y1) < 1e-9, (a, b)
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    return rect(x0 - ux * ea - abs(uy) * w / 2, y0 - uy * ea - abs(ux) * w / 2, x1 + ux * eb + abs(uy) * w / 2, y1 + uy * eb + abs(ux) * w / 2)


def corner(c, d_in, d_out, w, h):
    """A mitred right angle at c: the line comes in along d_in and leaves along d_out. The square at the corner less a cut of the
    usual depth (Douville and James: 52 + 65 exp(-1.35 w/h) per cent of the diagonal). Returned: the piece within w/2 of c."""
    from shapely.geometry import Polygon
    m = (52 + 65 * math.exp(-1.35 * w / h)) / 100
    ox, oy = d_in[0] - d_out[0], d_in[1] - d_out[1]                                 # towards the outer corner
    cx, cy = c[0] + ox * w / 2, c[1] + oy * w / 2
    a = 2 * m * w
    sq = rect(c[0] - w / 2, c[1] - w / 2, c[0] + w / 2, c[1] + w / 2)
    # a cut longer than the side runs on into the two arms: give the piece a little of each arm and cut that too
    r = max(0.0, a - w) + 0.01
    arms = [seg(c, (c[0] - d_in[0] * (w / 2 + r), c[1] - d_in[1] * (w / 2 + r)), w), seg(c, (c[0] + d_out[0] * (w / 2 + r), c[1] + d_out[1] * (w / 2 + r)), w)]
    cut = Polygon([(cx, cy), (cx - ox * a, cy), (cx, cy - oy * a)])
    return sq.union(arms[0]).union(arms[1]).difference(cut), w / 2 + r


def path(pts, w, h):
    """A line of one width through pts, mitred at every corner."""
    from shapely.ops import unary_union
    out, trim = [], [0.0] * len(pts)
    d = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in zip(pts, pts[1:])]
    for i in range(1, len(pts) - 1):
        g, trim[i] = corner(pts[i], d[i - 1], d[i], w, h)
        out.append(g)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        out.append(seg(a, b, w, -trim[i], -trim[i + 1]))
    return unary_union(out)


def slot(cx, cy, along_y, ls, ws, lb, wb):
    from shapely.ops import unary_union
    a = [rect(cx - ws / 2, cy - ls / 2, cx + ws / 2, cy + ls / 2)]
    if lb:
        a += [rect(cx - lb / 2, cy + s * ls / 2 - wb / 2, cx + lb / 2, cy + s * ls / 2 + wb / 2) for s in (-1, 1)]
    g = unary_union(a)
    if not along_y:
        from shapely.affinity import rotate
        g = rotate(g, 90, origin=(cx, cy))
    return g


def geometry(p, slots=True):
    """Everything as shapely polygons and lists of circles. `slots`=False: the feed alone, its lines ending where the slots' middles
    would be, for a solve of the network by itself."""
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    h, w = p["h"], p["w50"]
    X, Y = p["dx"] / 2, p["dy"] / 2
    q = p["lam"] / 4
    lines, cuts, patches, ends = {"H": [], "V": []}, [], [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * X, sy * Y
            patches.append(rect(cx - p["L"] / 2, cy - p["Ly"] / 2, cx + p["L"] / 2, cy + p["Ly"] / 2))
            hy, vy = cy - sy * p["off"], cy + sy * p["tee"]                                # the slots' middles
            ends += [("H", sx, sy, cx, hy), ("V", sx, sy, cx, vy)]
            if slots:
                cuts.append(slot(cx, hy, True, p["ls"], p["ws"], p["lb"], p["wb"]))
                cuts.append(slot(cx, vy, False, p["lsb"], p["ws"], p["lbb"], p["wb"]))
                lines["H"].append(seg((cx, hy), (cx + sx * p["lst"], hy), p["wst"]))
                lines["V"].append(seg((cx, vy), (cx, vy - sy * p["lstb"]), p["wstb"]))
    hy = Y - p["off"]
    # H. The trunk stands a quarter wave left of the middle
    xt = -q
    for sy in (-1, 1):
        lines["H"].append(seg((-X, sy * hy), (X, sy * hy), w))
        a, b = sy * hy, sy * p["q71"]                                                      # the wide part takes what the narrow leaves
        lines["H"].append(seg((xt, a), (xt, b), p["w35"]))
        lines["H"].append(seg((xt, b), (xt, 0), p["w71"]))
    # V. The two bars, a quarter-wave step up from each, round the left side, and the last split a quarter wave above the middle
    ys, xs, yo = q, -p["xside"], p["yout"]
    for sy in (-1, 1):
        yb, yv = sy * p["ybar"], sy * (Y + p["tee"])
        lines["V"].append(path([(-X, yv), (-X, yb), (X, yb), (X, yv)], w, h))
        ye = yb + sy * p["q35"]
        lines["V"].append(seg((0, yb), (0, ye), p["w35"]))
        lines["V"].append(path([(0, ye), (0, sy * yo), (xs, sy * yo), (xs, ys + sy * p["q71"])], w, h))
        lines["V"].append(seg((xs, ys + sy * p["q71"]), (xs, ys), p["w71v"]))
    # the two jacks: pin, via, the coplanar line on the front, the ground pad on the back, the stub to ground
    jacks, dc_ends, front, cpw, pads_b, gvias, svias = {}, {}, [], [], [], [], []
    for net, (vx, vy), dc in (("H", (xt, 0.0), [(xt, 0.0), (xt - p["qdc"], 0.0)]),
                              ("V", (xs, ys), [(xs, ys), (xs - p["dcx"], ys), (xs - p["dcx"], ys - (p["qdc"] - p["dcx"]))])):
        px, py = vx + p["reach"], vy
        jacks[net] = (px, py)
        svias.append((vx, vy))
        lines[net].append(Point(vx, vy).buffer(p["via_pad"] / 2, 32))
        lines[net].append(path(dc, p["wdc"], h))
        gvias.append(dc[-1])
        dc_ends[net] = dc[-1]
        lines[net].append(Point(dc[-1]).buffer(p["gv_pad"] / 2, 16))
        strip = seg((px, py), (vx, vy), p["wc"], eb=-0.2)                                  # its corners stand clear of the ground round the via
        front += [Point(px, py).buffer(p["pin_pad"] / 2, 32), strip, Point(vx, vy).buffer(p["via_pad"] / 2, 32)]
        cpw += [Point(px, py).buffer(p["anti_f"] / 2, 32), seg((px, py), (vx, vy), p["wc"] + 2 * p["gc"], eb=0.2),
                Point(vx, vy).buffer(p["via_pad"] / 2 + p["gc"], 32)]
        b = p["base"] / 2
        edge = vx + p["via_pad"] / 2 + p["keep"]                                           # the ground pad runs on under the line to here
        pads_b.append((net, rect(edge, py - b, px + b, py + b).difference(Point(px, py).buffer(p["anti_b"] / 2, 32))))
        # ground vias along the coplanar line, round the via and at the pad's rim, clear of the legs
        cand = []
        s = p["wc"] / 2 + p["gc"] + p["gv_pad"] / 2 + 0.15
        x = edge + p["gv_pad"] / 2 + 0.1
        while x < px - p["anti_f"] / 2 - 0.1:
            cand += [(x, py + s), (x, py - s)]
            x += 1.1
        cand += [(px + sx * t, py + sy * (b - 0.45)) for sx in (-1, 1) for sy in (-1, 1) for t in (0.0, 1.0)]
        cand += [(px + b - 0.45, py + sy * t) for sy in (-1, 1) for t in (0.0, 1.0)]
        legs = [(px + i * p["leg"], py + j * p["leg"]) for i in (-1, 1) for j in (-1, 1)]
        for c in cand:
            if all(math.dist(c, g) > (p["leg_pad"] + p["gv_pad"]) / 2 + 0.12 for g in legs) and all(math.dist(c, g) > p["gv_pad"] + 0.25 for g in gvias):
                gvias.append((round(c[0], 3), round(c[1], 3)))
    H, V = unary_union(lines["H"]), unary_union(lines["V"])
    S = p["size"] / 2
    outline = rect(-S, -S, S, S)
    inset = rect(-S + 0.3, -S + 0.3, S - 0.3, S - 0.3)
    holes = [(sx * p["hole_at"], sy * p["hole_at"], p["hole"]) for sx in (-1, 1) for sy in (-1, 1)]
    posts = [(x, y, p["post_hole"]) for x, y in p["posts"]]
    signal = unary_union(front)
    ground = inset.difference(unary_union(cuts + cpw) if cuts else unary_union(cpw))
    ground = unary_union([ground.difference(unary_union([Point(x, y).buffer(d / 2 + 0.3, 32) for x, y, d in posts])), ])
    return dict(p=p, outline=outline, back={"H": H, "V": V}, back_gnd=[g for _, g in pads_b], front_gnd=ground, front_sig=signal, slots=cuts,
                patches=patches, jacks=jacks, sig_vias=svias, gnd_vias=gvias, dc_ends=dc_ends, holes=holes, posts=posts, ends=ends, cpw=cpw)


def faults(g):
    """What the copper has to satisfy whoever draws it: nets apart, lines clear of holes, screws and the edge, no line under a jack."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    p, bad = g["p"], []
    H, V = g["back"]["H"], g["back"]["V"]
    for n, a in (("H", H), ("V", V)):
        if a.geom_type != "Polygon":
            bad.append("the %s network is in %d pieces" % (n, len(a.geoms)))
    lines = unary_union([H, V])

    def need(what, d, least):
        if d < least - 1e-6:
            bad.append("%s: %.2f mm, wants %.2f" % (what, d, least))
    need("H lines to V lines", H.distance(V), 1.5)
    # KiCad's rules pass a gap of 0.1 mm; here every gap on the front is part of a line's impedance
    need("the jacks' lines to the ground beside them, on the front", g["front_sig"].distance(g["front_gnd"]), 0.8 * p["gc"])
    for n, a in zip("HV", g["back_gnd"]):
        need("%s jack's ground pad to the lines" % n, a.distance(lines), 0.4)
    need("lines to the edge of the ground plane", g["outline"].exterior.distance(lines), 3 * p["h"] + 0.3)
    for x, y, d in g["holes"]:
        need("line to an M3 washer's rim (7 mm) at %.0f, %.0f" % (x, y), lines.distance(Point(x, y)) - 3.5, 0.3)
    for x, y, d in g["posts"]:
        need("line to an M2.5 screw's washer (6 mm) at %.0f, %.0f" % (x, y), lines.distance(Point(x, y)) - 3.0, 0.3)
        for q in g["patches"]:
            need("post at %.0f, %.0f to a patch" % (x, y), q.distance(Point(x, y)) - p["post_od"] / 2, 1.0)
        for n, (jx, jy) in g["jacks"].items():
            need("post at %.0f, %.0f to the %s jack's base" % (x, y, n), math.dist((x, y), (jx, jy)) - 3.0 - 3.6 * 1.2, 0.3)
    for x, y in g["gnd_vias"]:
        c = Point(x, y).buffer(p["gv_pad"] / 2)
        for n, a in g["back"].items():
            if a.distance(c) < 0.2 and a.distance(Point(x, y)) > 1e-6:
                bad.append("a ground via at %.2f, %.2f is %.2f mm from %s" % (x, y, a.distance(c), n))
        if g["front_sig"].distance(c) < 0.2:
            bad.append("a ground via at %.2f, %.2f is on the coplanar line" % (x, y))
    sl = unary_union(g["slots"]) if g["slots"] else None
    if sl is not None:
        need("a slot to the coplanar openings", sl.distance(unary_union(g["cpw"])), 1.0)
        # a line may cross a slot only at the slot's own middle: seen as the pieces of slot under each network
        n = 0
        for a in (H, V):
            u = sl.intersection(a)
            n += len(getattr(u, "geoms", [u]))
        if n != 8:
            bad.append("the lines cross the slots in %d places, wants 8" % n)
    a, b = g["jacks"].values()
    need("jack to jack, for a wrench", math.dist(a, b), 16.0)
    return bad


def draw(g, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, PathPatch
    from matplotlib.path import Path

    def put(ax, s, **k):
        for q in getattr(s, "geoms", [s]):
            v, c = [], []
            for r in [q.exterior] + list(q.interiors):
                xy = list(r.coords)
                v += xy
                c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(v, c), **k))
    fig, ax = plt.subplots(figsize=(8.2, 8.2))
    put(ax, g["outline"], fc="#efe9da", ec="#777777", lw=0.8, zorder=0)
    put(ax, g["front_gnd"], fc="#d9d9d9", ec="none", zorder=1)
    for a in g["patches"]:
        put(ax, a, fc="#2980b9", alpha=0.22, ec="#2980b9", lw=0.8, zorder=2)
    for n, c in (("H", "#c0392b"), ("V", "#1e8449")):
        put(ax, g["back"][n], fc=c, ec="none", alpha=0.85, zorder=3)
    for a in g["back_gnd"]:
        put(ax, a, fc="#8d6e2f", alpha=0.5, ec="none", zorder=3)
    put(ax, g["front_sig"], fc="#f1c40f", ec="none", zorder=4)
    for x, y in g["gnd_vias"]:
        ax.add_patch(Circle((x, y), g["p"]["gv_drill"] / 2, fc="k", zorder=5))
    for x, y, d in g["holes"] + g["posts"]:
        ax.add_patch(Circle((x, y), d / 2, fc="w", ec="k", lw=0.8, zorder=5))
    for n, (x, y) in g["jacks"].items():
        ax.annotate(n + " jack", (x, y), (x + 4.6, y - 0.9 if n == "H" else y + 0.4), fontsize=9, zorder=6)
        for i in (-1, 1):
            for j in (-1, 1):
                ax.add_patch(Circle((x + i * g["p"]["leg"], y + j * g["p"]["leg"]), g["p"]["leg_drill"] / 2, fc="w", ec="k", lw=0.6, zorder=5))
    s = g["p"]["size"] / 2 + 2
    ax.set_xlim(-s, s)
    ax.set_ylim(-s, s)
    ax.set_aspect("equal")
    ax.set_xlabel("x, mm (along the track)")
    ax.set_ylabel("y, mm (up)")
    ax.set_title("The feed board from the front, through the ground plane: H lines red, V lines green,\nground grey with its slots, patches blue (3 mm in front), coplanar jack lines yellow", fontsize=9)
    fig.savefig(out, dpi=110, bbox_inches="tight")
    print("drawn:", out)


def main(argv):
    pic = None
    if argv and argv[0] == "draw":
        pic, argv = argv[1], argv[2:]
    g = geometry(case(argv))
    if pic:
        draw(g, pic)
    for n, (x, y) in g["jacks"].items():
        print("%s jack: x %+.2f, y %+.2f mm from the centre, seen from the front" % (n, x, y))
    print("lines' copper %.0f mm2; %d ground vias" % (sum(a.area for a in g["back"].values()), len(g["gnd_vias"])))
    bad = faults(g)
    print("\n".join("FAULT " + b for b in bad) if bad else "copper checked against itself: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
