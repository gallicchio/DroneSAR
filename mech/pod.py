"""The pod: how the three boards stand on each other, what holds the two antenna panels, where the leads run. Run by FreeCAD without a window:

    python3 mech/build.py            everything: boxes from the board files, this script, the printed parts, the clash check
    (freecadcmd mech/pod.py is what it runs)

The frame: x along the track, forward; y toward the ground that is looked at; z up. The head's top face is z = 0 and its middle x = y = 0, so the head's
north edge looks out of the pod and its receive jacks point forward. All lengths in millimetres. SET holds every choice; docs/MECHANICS.md says why.
"""
import json
import math
import os
import re
import struct
import sys

import FreeCAD
import Part
from FreeCAD import Placement, Rotation, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aircraft                                                         # noqa: E402
import x6                                                               # noqa: E402
import parts as P                                                       # noqa: E402

BUILD = os.path.join(HERE, "build")
SET = json.load(open(os.path.join(HERE, "settings.json"), encoding="utf-8"))
for change in filter(None, os.environ.get("POD_CHANGE", "").split()):     # "antenna.spacing=190 gap_pi=12": mech/prove.py plants faults this way
    *path, last = change.split("=")[0].split(".")
    d = SET
    for step in path:
        d = d[step]
    d[last] = json.loads(change.split("=")[1])
HEAD, DIGI = (json.load(open(os.path.join(BUILD, n + ".json"), encoding="utf-8")) for n in ("head", os.environ.get("POD_DIGI", "digitizer")))
W, H = HEAD["size"]                                                      # the head's; the digitizer has the same width and the same north edge, and may reach further south
if DIGI["size"][0] != W or DIGI["size"][1] < H:
    raise SystemExit("the digitizer is %s mm, the head %s" % (DIGI["size"], HEAD["size"]))
T = 1.6                                                                 # both boards; 1.55 for the head's stack-up

# how high a part stands on its board, by what its footprint or its reference is called; anything else is 1.6 (an 0402 to a small chip)
TALL = [("RJ45", 13.5), ("XT60", 8.4), ("PinSocket_2x20", 8.5), ("PinHeader", 8.5), ("CP_Elec_6.3x7.7", 7.9), ("BMI-S-205", 6.0), ("BMI-S-203", 5.1), ("USB_C", 3.3),
        ("JST_GH", 4.3), ("FXL0630", 3.0), ("FXL0420", 2.0), ("SWPA4030", 3.0), ("D_SMC", 2.6), ("TO-252", 2.4), ("1210", 2.7), ("MMCX", 5.0), ("SMA_EndLaunch", 3.2),
        ("BGA", 1.7), ("SOIC", 2.1), ("HSOP", 1.7), ("SMAJ", 2.6), ("D_SMA", 2.6), ("Shield", 6.0)]


def height(p):
    return next((h for k, h in TALL if k in p["name"]), 1.6)


def bx(x):
    return x - W / 2


def by(y):
    return H / 2 - y


Z_HEAD = 0.0                                                            # the head's top face
Z_DIGI = Z_HEAD - T - SET["gap_boards"]                                 # the digitizer's upper face
Z_PI = Z_DIGI - T - SET["gap_pi"]                                       # the Raspberry Pi's underside, which looks up: the Pi hangs upside down


def board_solids(info, top, name):
    """A board and its parts as boxes, for the clash check only: [(name, shape)]."""
    b = P.box(-W / 2, by(info["size"][1]), top - T, W / 2, H / 2, top, 2.0)
    holes = [p["pads"][0][1:3] for p in info["parts"].values() if "MountingHole" in p["name"]]
    if len(holes) != 4:
        raise SystemExit("%s: four mounting holes expected, %d found" % (name, len(holes)))
    for x, y in holes:
        b = b.cut(P.rod(3.2, (bx(x), by(y), top - T - 1), (bx(x), by(y), top + 1)))
    out = [(name + " board", b)]
    for ref, p in info["parts"].items():
        if "MountingHole" in p["name"] or "TestPoint" in p["name"] or "Fiducial" in p["name"]:
            continue
        x0, y0, x1, y1 = p["box"]
        h = height(p)
        z0, z1 = (top - T - h, top - T) if p["lower"] else (top, top + h)
        if "SMA_EndLaunch" in p["name"]:                                # it stands on both faces of the edge
            z0, z1 = top - T / 2 - 3.2, top - T / 2 + 3.2
        if x1 - x0 > 0.05 and y1 - y0 > 0.05:
            out.append(("%s %s" % (name, ref), P.box(bx(x0), by(y1), z0, bx(x1), by(y0), z1)))
        tails = [q for q in p["pads"] if q[3] > 0.35]
        if tails and "Socket" not in p["name"] and ref != "J20":        # the pins that come out on the other face
            a, z = (top, top + 1.6) if p["lower"] else (top - T - 1.6, top - T)
            for _, x, y, d in tails:
                out.append(("%s %s pin" % (name, ref), P.rod(max(0.4, d - 0.2), (bx(x), by(y), a), (bx(x), by(y), z))))
    return out


# --- the stack: columns, the plate that takes the head's heat, the Raspberry Pi's carrier ------------------------------------------------------------
COLUMNS = [(sx * (W / 2 - 3.5), sy * (H / 2 - 3.5)) for sx in (-1, 1) for sy in (-1, 1)]


def at(x, y, z, axis=(0, 0, 1), turn=0.0):
    """Where a part's own z axis points along `axis`, turned about it."""
    r = Rotation(V(0, 0, 1), V(*axis)).multiply(Rotation(V(0, 0, 1), turn))
    return Placement(V(x, y, z), r)


def pi_placement():
    """Upside down, its jacks to the west beside the digitizer's, its USB-C to the south: a half turn about its long middle line and a shift."""
    half = Rotation(V(0, 1, 0), 180)                                    # x -> -x, z -> -z: the jacks' end goes west and the parts look down
    x = -W / 2 + SET["pi_inset"] + P.PI["w"]                            # the jacks' end of its board stands this far inside the digitizer's edge
    return Placement(V(x, -P.PI["h"] / 2 + SET["pi_shift"], Z_PI - P.PI["t"]), half)


def pi_holes():
    m = pi_placement()
    return [tuple(m.multVec(V(x, y, 0)))[:2] for x, y in P.PI["holes"]]


def carrier():
    """The ring the Raspberry Pi hangs on: the boards' four holes outside, the Pi's four inside."""
    t = SET["carrier_t"]
    z1 = Z_DIGI - T - SET["gap_carrier"]
    s = P.box(-W / 2, -H / 2, z1 - t, W / 2, H / 2, z1, 3.0).cut(P.box(-W / 2 + 7.5, -H / 2 + 8.5, z1 - t - 1, W / 2 - 7.5, H / 2 - 8.5, z1 + 1, 3.0))
    # the west side is left open below the digitizer's jacks: the Ethernet jack is taller than the gap to the ring
    j3, j1 = DIGI["parts"]["J3"]["box"], DIGI["parts"]["J1"]["box"]
    lo, hi = sorted((by(j3[1]) + 1.0, by(j3[3]) - 1.0))
    s = s.cut(P.box(-W / 2 - 1, lo, z1 - t - 1, bx(j3[2]) + 1.0, hi, z1 + 1))
    if SET["gap_carrier"] < 9.0:
        lo, hi = sorted((by(j1[1]) + 0.6, by(j1[3]) - 0.6))
        s = s.cut(P.box(-W / 2 - 1, lo, z1 - t - 1, bx(j1[2]) + 1.0, hi, z1 + 1))
    for x, y in pi_holes():
        s = s.fuse(P.rod(8.0, (x, y, z1 - t), (x, y, z1)))
        side = H / 2 if y > 0 else -H / 2
        s = s.fuse(P.box(x - 4, min(y, side + (4 if side < 0 else -4)), z1 - t, x + 4, max(y, side + (4 if side < 0 else -4)), z1))
    for x, y in COLUMNS:
        s = s.cut(P.rod(3.4, (x, y, z1 - t - 1), (x, y, z1 + 1)))
    for x, y in pi_holes():
        s = s.cut(P.rod(2.8, (x, y, z1 - t - 1), (x, y, z1 + 1)))
        s = s.cut(P.rod(5.2, (x, y, z1 - 1.6), (x, y, z1 + 1)))         # an M2.5 screw's head, sunk
    return s.removeSplitter()


def plate():
    """2 mm of aluminium against the head's bare back, bent up beyond the west edge, where the amplifier is and no jack stands."""
    s = SET["plate"]
    z1 = Z_HEAD - T - s["pad"]
    z0 = z1 - s["t"]
    y0, y1 = by(s["south"]), by(s["north"])
    x0, x1 = -W / 2 - s["wing"], bx(s["east"])
    b = P.box(x0, y0, z0, x1, y1, z1)
    b = b.fuse(P.box(x0, y0, z0, x0 + s["t"], y1, z0 + s["rise"]))
    b = b.fuse(P.box(-W / 2 + 0.0, -H / 2, z0, bx(s["foot_east"]), y0, z1))  # the foot that reaches the south-west column and the regulators
    for x, y in COLUMNS:
        b = b.cut(P.rod(3.4, (x, y, z0 - 1), (x, y, z1 + 1)))
    pad = P.box(-W / 2 + 0.5, y0 + 0.5, z1, x1 - 0.5, y1 - 0.5, Z_HEAD - T).fuse(P.box(-W / 2 + 0.5, -H / 2 + 7.5, z1, bx(s["foot_east"]) - 0.5, y0 + 0.5, Z_HEAD - T))
    for r in ("J5", "J6", "J7", "J8", "J9", "J10"):                     # the head's test jacks stand on pins that come through its back
        for _, x, y, d in HEAD["parts"][r]["pads"]:
            if d > 0.35:
                b = b.cut(P.rod(d + 2.4, (bx(x), by(y), z0 - 1), (bx(x), by(y), z1 + 1)))
                pad = pad.cut(P.rod(d + 2.4, (bx(x), by(y), z1 - 1), (bx(x), by(y), Z_HEAD)))
    return b.removeSplitter(), pad.removeSplitter()


def stack():
    """[(name, colour, shape)] of everything between and under the boards."""
    out = []
    s = SET["plate"]
    under = Z_HEAD - T - s["pad"] - s["t"]
    on_plate = [c for c in COLUMNS if c[0] < 0 and c[1] < 0]            # one column stands on the plate's foot, three have a washer of its height
    for x, y in COLUMNS:
        z0, z1 = Z_DIGI, Z_HEAD - T
        if (x, y) in on_plate:
            out.append(("washer", "white", P.rod(6.0, (x, y, z1 - s["pad"]), (x, y, z1)).cut(P.rod(3.2, (x, y, z0), (x, y, z1 + 1)))))
            z1 = under
        out.append(("standoff head", "brass", P.hexagon(5.5, (x, y, z0), (x, y, z1), 2.5)))
        z1 = Z_DIGI - T
        out.append(("standoff digitizer", "brass", P.hexagon(5.5, (x, y, z1 - SET["gap_carrier"]), (x, y, z1), 2.5)))
        z = z1 - SET["gap_carrier"] - SET["carrier_t"]
        out.append(("nut", "steel", P.hexagon(5.5, (x, y, z - 2.4), (x, y, z), 3.0)))
    out.append(("carrier", "print", carrier()))
    z1 = Z_DIGI - T - SET["gap_carrier"] - SET["carrier_t"]
    for x, y in pi_holes():
        out.append(("standoff pi", "brass", P.hexagon(4.5, (x, y, Z_PI), (x, y, z1), 2.0)))
        out.append(("screw pi", "steel", P.rod(4.7, (x, y, z1 + SET["carrier_t"] - 1.6), (x, y, z1 + SET["carrier_t"] - 0.1))))
        out.append(("screw pi low", "steel", P.rod(4.7, (x, y, Z_PI - P.PI["t"] - 1.7), (x, y, Z_PI - P.PI["t"]))))
    b, pad = plate()
    out += [("heat plate", "aluminium", b), ("heat pad", "pad", pad)]
    # the header's plastic and pins (the head's) and the socket (the digitizer's)
    x0, y0, x1, y1 = HEAD["parts"]["J20"]["box"]
    out.append(("header", "black", P.box(bx(x0), by(y1), Z_HEAD - T - 2.54, bx(x1), by(y0), Z_HEAD - T)))
    out.append(("socket", "black", P.box(bx(x0), by(y1), Z_DIGI, bx(x1), by(y0), Z_DIGI + 8.5)))
    out += P.moved(P.raspberry_pi(), pi_placement())
    c = SET["converter"]                                                # on edge under the carrier, beside the Raspberry Pi
    stand = Rotation(V(0, 1, 0), V(0, 0, 1), V(1, 0, 0), "XYZ")
    out += P.moved(P.converter(), Placement(V(c[0], c[1], z1 - 17.0), stand))
    return out


def mated():
    """The head's header and the digitizer's socket, pin on pin, or nothing here means anything."""
    a, b = ({q[0]: q[1:3] for q in info["parts"][ref]["pads"]} for info, ref in ((HEAD, "J20"), (DIGI, "J2")))
    off = max(math.dist(a[n], b[n]) for n in a)
    if set(a) != set(b) or off > 0.05 or DIGI["parts"]["J2"]["lower"] or not DIGI["parts"]["J3"]["lower"]:
        raise SystemExit("the digitizer's socket J2 does not lie on the head's J20: up to %.2f mm off, or on the wrong face" % off)


def jacks():
    """The digitizer's two large connectors, from their makers' drawings, where the board file puts them; the mouths' middles for the leads."""
    out, mouth = [], {}
    mated()
    p = DIGI["parts"]["J3"]                                             # HR911130A, page 2: 21.3 long, 16.04 wide, 13.5 high; the posts 10.9 behind the mouth
    posts = [q for q in p["pads"] if q[3] > 3]
    pins = [q for q in p["pads"] if 0.8 < q[3] < 1.0]
    px, py = (sum(q[i] for q in posts) / len(posts) for i in (1, 2))
    way = 1 if px > sum(q[1] for q in pins) / len(pins) else -1
    if way > 0:
        raise SystemExit("the digitizer's Ethernet jack faces into the board")
    z1 = Z_DIGI - T
    x = bx(px) - 10.9
    y = by(py)
    s = P.box(x, y - 8.02, z1 - 13.5, x + 21.3, y + 8.02, z1, 0.3, "x")
    s = s.cut(P.box(x - 1, y - 5.9, z1 - 11.3, x + 13, y + 5.9, z1 - 3.3)).cut(P.box(x - 1, y - 3.0, z1 - 4, x + 13, y + 3.0, z1 - 1.6))
    out += [("J3", "steel", s), ("J3 core", "black", P.box(x + 11, y - 5.9, z1 - 11.3, x + 13, y + 5.9, z1 - 1.6))]
    out += [("J3 light", "green", P.box(x - 0.05, y - 7.4, z1 - 3.0, x + 0.5, y - 4.4, z1 - 1.2)), ("J3 light", "yellow", P.box(x - 0.05, y + 4.4, z1 - 3.0, x + 0.5, y + 7.4, z1 - 1.2))]
    mouth["J3"] = (x, y, z1 - 7.3)
    p = DIGI["parts"]["J1"]                                             # XT60PW-M, Amass 2025: 18.2 long, 15.5 wide, 8.4 high; the tabs 10.35 behind the mouth
    tabs = [q for q in p["pads"] if q[0] == ""]
    pins = [q for q in p["pads"] if q[0] in "12" and q[0]]
    tx, ty = (sum(q[i] for q in tabs) / len(tabs) for i in (1, 2))
    if tx > sum(q[1] for q in pins) / len(pins):
        raise SystemExit("the digitizer's XT60 faces into the board")
    x, y = bx(tx) - 10.35, by(ty)
    s = P.box(x, y - 7.75, z1 - 8.4, x + 18.2, y + 7.75, z1, 1.6, "x").cut(P.box(x - 1, y - 6.6, z1 - 7.3, x + 9, y + 6.6, z1 - 1.1, 1.2, "x"))
    out.append(("J1", "yellow", s))
    for dy in (-3.6, 3.6):
        out.append(("J1 pin", "gold", P.rod(3.5, (x + 1.5, y + dy, z1 - 4.2), (x + 9, y + dy, z1 - 4.2))))
    mouth["J1"] = (x, y, z1 - 4.2)
    return out, mouth


# --- leads -----------------------------------------------------------------------------------------------------------------------------------------------
def lead(points, start, end, d, stretch=1.0):
    """A round cable through the points, leaving along `start` and arriving along `end`: (solid, length, smallest bending radius of its middle line)."""
    pts = [V(*p) for p in points]
    c = Part.BSplineCurve()
    if stretch != 1.0:                                                  # a loop: it leaves and arrives straight for this part of the distance between its ends
        reach = (pts[1] - pts[0]).Length * stretch
        c = Part.BezierCurve()
        c.setPoles([pts[0], pts[0] + V(*start).normalize() * reach, pts[1] - V(*end).normalize() * reach, pts[1]])
    else:
        c.interpolate(Points=pts, InitialTangent=V(*start).normalize(), FinalTangent=V(*end).normalize(), Scale=True)
    e = c.toShape()
    a, b = c.FirstParameter, c.LastParameter
    bend = max(c.curvature(a + (b - a) * k / 400) for k in range(401))
    face = Part.Wire(Part.makeCircle(d / 2, pts[0], V(*start)))
    s = Part.Wire(e).makePipeShell([face], True, True)
    return s, e.Length, 1 / bend


# --- the pod ---------------------------------------------------------------------------------------------------------------------------------------------
A = SET["antenna"]
BARE = float(re.search(r"^BARE = ([\d.]+)", open(os.path.join(HERE, "..", "antenna", "gen", "boards.py"), encoding="utf-8").read(), re.M).group(1))    # no solder mask so near a patch
PANEL = json.load(open(os.path.join(BUILD, "panel.json"), encoding="utf-8"))    # antenna/gen/panel.py's own numbers, asked for by mech/build.py
GLASS, WEB = SET["tube"], SET["web"]


def on_panel(centre_x, tilt, turned=False):
    """The panel's own frame in the pod: x along the track, y up along the panel, z out of its front; zero in the middle of the ground plane's front."""
    e = math.radians(tilt)
    up = V(0, math.sin(e), math.cos(e))
    m = Placement(V(centre_x, A["y"], A["z"]), Rotation(V(-1, 0, 0), up, V(0, math.cos(e), -math.sin(e)), "ZYX"))
    return m.multiply(Placement(V(0, 0, 0), Rotation(V(0, 0, 1), 180))) if turned else m


# In that frame the x of the drawing seen from the front runs toward the pod's -x: a viewer in front of the pod looks back at it.
TUBES = {"upper": A["tube_v"], "lower": -A["tube_v"]}
TUBE_W = -PANEL["h"] - A["arm_t"] - 1.5 - GLASS["d"] / 2                 # the tubes' middle behind the ground plane. The arms' strips now stand arm_air further back and the tubes do not:
# moved back with them, a collar met the Raspberry Pi's USB jacks at the steepest lean (tried 2026-12-28). So each tube lies 0.5 mm deep in its strip's back, inside the ring.


FENCE, FENCE_TAB = A["fence"], 13.0                                    # the tab's screw is this far in front of the tube's middle


def pivot():
    """The upper tube's middle. The panel turns about it, so A["y"], A["z"] hold at A["tilt"] and move a little at another."""
    p = on_panel(0, A["tilt"]).multVec(V(0, TUBES["upper"], TUBE_W))
    return p.y, p.z


def tilted(centre_x, tilt, turned=False):
    y, z = pivot()
    turn = Placement(V(0, 0, 0), Rotation(V(1, 0, 0), -(tilt - A["tilt"])), V(0, y, z))
    return turn.multiply(on_panel(centre_x, A["tilt"], turned))


def panel_parts():
    """The antenna panel in its own frame, as antenna/gen/panel.py has it: feed board, air, patch board with its patches underneath, jacks on the back."""
    s, h, gap, tp = PANEL["size"] / 2, PANEL["h"], PANEL["gap"], PANEL["tp"]
    feed, front = P.box(-s, -s, -h, s, s, 0, PANEL["corner"]), P.box(-s, -s, gap, s, s, gap + tp, PANEL["corner"])
    q = PANEL["hole_at"]
    out = []
    for x in (-q, q):
        for y in (-q, q):
            feed, front = (b.cut(P.rod(3.2, (x, y, -5), (x, y, 9))) for b in (feed, front))
            out.append(("panel spacer", "white", P.rod(6.0, (x, y, 0), (x, y, gap)).cut(P.rod(3.2, (x, y, -1), (x, y, 9)))))
            out.append(("panel screw", "white", P.rod(5.5, (x, y, gap + tp), (x, y, gap + tp + 2.0))))
    for x, y in PANEL["posts"]:
        out.append(("panel post", "white", P.rod(PANEL["post_od"], (x, y, 0), (x, y, gap))))
    for x in (-PANEL["dx"] / 2, PANEL["dx"] / 2):                          # the windows in the patch board's solder mask: the same board, another colour
        for y in (-PANEL["dy"] / 2, PANEL["dy"] / 2):
            a, b = PANEL["L"] / 2 + BARE, PANEL["Ly"] / 2 + BARE
            w = P.box(x - a, y - b, gap, x + a, y + b, gap + tp)
            over = P.box(x - PANEL["L"] / 2, y - PANEL["Ly"] / 2, gap, x + PANEL["L"] / 2, y + PANEL["Ly"] / 2, gap + tp)
            out += [("panel patch board, bare", "bare board", front.common(w).cut(over)), ("panel patch board, on copper", "board on copper", front.common(over))]
            front = front.cut(w)
    out += [("panel feed board", "laminate", feed), ("panel ground", "patch", P.box(-s + 0.5, -s + 0.5, 0, s - 0.5, s - 0.5, 0.03)), ("panel patch board", "thin board", front)]
    for x in (-PANEL["dx"] / 2, PANEL["dx"] / 2):
        for y in (-PANEL["dy"] / 2, PANEL["dy"] / 2):
            out.append(("patch", "patch", P.box(x - PANEL["L"] / 2, y - PANEL["Ly"] / 2, gap - 0.04, x + PANEL["L"] / 2, y + PANEL["Ly"] / 2, gap)))
    for net, (x, y) in PANEL["jacks"].items():
        out += [("panel jack " + net, c, b) for _, c, b in P.moved(P.sma_jack(A["jack"]), Placement(V(x, y, -h), Rotation(V(1, 0, 0), 180)))]
    return out


def copper(rings, z0, z1):
    """Flat copper from the panel generator's own polygons."""
    faces = []
    for shape in rings:
        wires = [Part.makePolygon([V(x, y, 0) for x, y in ring]) for ring in shape]
        f = Part.Face(wires[0])
        for hole in wires[1:]:
            f = f.cut(Part.Face(hole))
        faces.append(f)
    s = Part.makeCompound([f.extrude(V(0, 0, z1 - z0)) for f in faces])
    q = PANEL["hole_at"]
    for x in (-q, q):
        for y in (-q, q):
            s = s.cut(P.rod(3.2, (x, y, -1), (x, y, 1)))
    e = PANEL["size"] / 2
    s = s.common(P.box(-e, -e, -1, e, e, 1, PANEL["corner"]))            # the laminate's round corners
    s.translate(V(0, 0, z0))
    return s


def panel_drawn():
    """The panel for a picture: as in panel_parts, with the ground plane's slots, both feed networks and the jacks' lines as they are."""
    c, h = PANEL["copper"], PANEL["h"]
    out = [q for q in panel_parts() if q[0] != "panel ground"]
    return out + [("panel ground", "patch", copper(c["ground"], 0, 0.04)), ("panel signal", "patch", copper(c["signal"], 0, 0.04)), ("panel lines H", "patch", copper(c["H"], -h - 0.04, -h)),
                  ("panel lines V", "patch", copper(c["V"], -h - 0.04, -h)), ("panel jack ground", "patch", copper(c["back"], -h - 0.04, -h))]


def arm():
    """One of four strips behind the panels' edges: two of the panel's screws at its ends, a ring round each tube. In the panel's frame, its middle at x = 0.
    It stands on two feet at the screws and is clear of the board between them: the feed lines are open microstrip, and plastic that lies on one is part of the line.
    Lying on the board (as drawn until 2026-12-28) it covered the V network's side line, made its wave 9 % slower there and overlapped the V jack's base
    (docs/reviews/2026-12-28-antenna.md, 1.1). The feet are the 6 mm washers that antenna/gen/panel.py keeps every line 0.3 mm away from."""
    q, t, h, air = PANEL["hole_at"], A["arm_t"], PANEL["h"], A["arm_air"]
    s = P.box(-6, -q - 4, -h - air - t, 6, q + 4, -h - air, 2.0)
    for v in (-q, q):
        s = s.fuse(P.rod(6.0, (0, v, -h - air - 0.1), (0, v, -h))) if air else s
    s = s.cut(P.box(-3, -14, -h - air - t - 1, A["arm_open"], 14, -h + 1, 2.0))   # lighter; open toward the panel's middle, where the V jack's base and its plug's nut stand
    for v in TUBES.values():
        r = GLASS["d"] / 2 + 3.5
        ear = -1 if v > 0 else 1                                        # the pinch screws' ears toward the panel's middle
        ring = Part.makeCylinder(r, 12, V(-6, v, TUBE_W), V(1, 0, 0)).fuse(P.box(-6, v - r, TUBE_W, 6, v + r, -h - max(air, 0.5)))
        ring = ring.fuse(P.box(-6, min(v, v + ear * (r + 7)), TUBE_W - 4, 6, max(v, v + ear * (r + 7)), TUBE_W + 4))
        s = s.fuse(ring)
        s = s.cut(Part.makeCylinder(GLASS["d"] / 2 + 0.1, 14, V(-7, v, TUBE_W), V(1, 0, 0)))
        s = s.cut(P.box(-7, min(v, v + ear * 40), TUBE_W - 0.6, 7, max(v, v + ear * 40), TUBE_W + 0.6))
        s = s.cut(P.rod(3.2, (0, v + ear * (r + 3.4), TUBE_W - 9), (0, v + ear * (r + 3.4), TUBE_W + 9)))
    for v in (-q, q):
        s = s.cut(P.rod(3.2, (0, v, -h - t - 30), (0, v, 1)))
        s = s.cut(P.rod(7.0, (0, v, -h - t - 30), (0, v, -h - t)))      # room for the nut and its driver
    return s.removeSplitter()


def side(sign):
    """The plate beside the stack: screwed to two of the boards' columns, holding the upper tube, with a slot for the lower one that sets the tilt."""
    x0, x1 = sorted((sign * WEB["x"], sign * (WEB["x"] + WEB["t"])))
    lug0, lug1 = WEB["lug"], WEB["lug"] + 4.0
    top = WEB["top"]
    yu, zu = pivot()
    low = [tilted(0, t).multVec(V(0, TUBES["lower"], TUBE_W)) for t in (A["tilt_min"], A["tilt"], A["tilt_max"])]
    rad = math.hypot(low[1].y - yu, low[1].z - zu)
    # the outline, seen from the side (y, z): a beam over the boards and a leg in front of the leads
    ymid, zlow, back = low[1].y, low[1].z, WEB["leg"]
    pts = [(-H / 2, lug0), (31.0, lug0), (back, lug0 - 9.0), (back, -14.0), (back - 17.0, -19.0), (ymid - 15.0, zlow - 9.0), (ymid + 12.0, zlow - 9.0),
           (back + 11.0, -20.0), (yu + 9.5, zu - 9.0), (yu + 9.5, zu + 8.0), (yu + 3.0, top), (-H / 2, top)]
    f = Part.Face(Part.makePolygon([V(x0, y, z) for y, z in pts + pts[:1]]))
    s = f.extrude(V(x1 - x0, 0, 0))
    inner = sign * (W / 2 - 3.5 - 4.5)
    for y in (-(H / 2 - 3.5), H / 2 - 3.5):                             # lugs over the columns; flanges on top for the mount
        s = s.fuse(P.box(min(inner, sign * WEB["x"]), y - 5, lug0, max(inner, sign * WEB["x"]), y + 5, lug1))
        s = s.fuse(P.box(min(sign * (WEB["x"] - 9.0), sign * WEB["x"]), y - 6, top - 4, max(sign * (WEB["x"] - 9.0), sign * WEB["x"]), y + 6, top))
    ring = P.rod(GLASS["d"] + 9.0, (x0 - (3.0 if sign < 0 else 0), yu, zu), (x1 + (3.0 if sign > 0 else 0), yu, zu))
    s = s.fuse(ring)
    s = s.cut(P.rod(GLASS["d"] + 0.2, (x0 - 9, yu, zu), (x1 + 9, yu, zu)))
    s = s.cut(P.box(x0 - 9, yu, zu - 0.6, x1 + 9, yu + 30, zu + 0.6))    # the slit, forward; its pinch screw stands upright behind the front edge
    s = s.cut(P.rod(3.2, ((x0 + x1) / 2, yu + 7.4, zu - 20), ((x0 + x1) / 2, yu + 7.4, zu + 20)))
    # the lower tube's slot, and a narrower one for the lock screw above it, both about the upper tube
    for r, wide in ((rad, GLASS["d"] + 0.4), (rad - LOCK, 3.4)):
        steps = [math.radians(A["tilt_min"] - A["tilt"] + (A["tilt_max"] - A["tilt_min"]) * k / 8) for k in range(9)]
        a0 = math.atan2(low[1].z - zu, low[1].y - yu)
        for e in steps:
            y, z = yu + r * math.cos(a0 - e), zu + r * math.sin(a0 - e)
            s = s.cut(P.rod(wide, (x0 - 1, y, z), (x1 + 1, y, z)))
    # windows: weight, and air to the head's top
    for y0, y1 in ((-14.0, 14.0),):
        s = s.cut(P.box(x0 - 1, y0, lug1, x1 + 1, y1, top - 4, 2.0, "x"))
    for y in (-(H / 2 - 3.5), H / 2 - 3.5):
        s = s.cut(P.rod(3.4, (sign * (W / 2 - 3.5), y, lug0 - 1), (sign * (W / 2 - 3.5), y, lug1 + 1)))
        s = s.cut(P.rod(3.4, (sign * (WEB["x"] - 4.5), y, top - 9), (sign * (WEB["x"] - 4.5), y, top + 1)))
    return s.removeSplitter()


LOCK = 20.0                                                             # the tilt's lock screw, this far above the lower tube


def collar(sign, tilt):
    """Clamped on the lower tube against each side plate's inner face; an M3 screw through its ear and the plate's narrow slot locks the tilt."""
    c = tilted(0, tilt)
    m = Placement(c.multVec(V(0, TUBES["lower"], TUBE_W)), c.Rotation)   # the panel's frame, its zero on the tube: x along the tube, y up the panel
    x = -sign * (WEB["x"] - 4.2)                                        # that frame's x runs against the pod's
    s = P.rod(GLASS["d"] + 8.0, (x - 4, 0, 0), (x + 4, 0, 0)).fuse(P.box(x - 4, 0, -4.5, x + 4, LOCK + 4.5, 4.5))
    s = s.cut(P.rod(GLASS["d"] + 0.1, (x - 9, 0, 0), (x + 9, 0, 0))).cut(P.box(x - 9, 0, -0.6, x + 9, LOCK - 4.0, 0.6))
    s = s.cut(P.rod(3.2, (x, GLASS["d"] / 2 + 4.5, -9), (x, GLASS["d"] / 2 + 4.5, 9))).cut(P.rod(3.2, (x - 9, LOCK, 0), (x + 9, LOCK, 0)))
    face = -sign * (WEB["x"] + WEB["t"])
    nut = P.rod(6.2, (face, LOCK, 0), (face - sign * 3.0, LOCK, 0))
    return P.moved([("collar", "print", s), ("tilt nut", "steel", nut)], m)


def holder(end):
    """One of two printed rings that hold the fence on the tubes, in the panel's frame: pinched on its tube by one M3 screw, the sheet on its tab by another. end: 1 upper, -1 lower."""
    v, x0, r = end * A["tube_v"], FENCE["t"] / 2, GLASS["d"] / 2 + 3.5
    s = P.rod(2 * r, (x0, v, TUBE_W), (x0 + 9, v, TUBE_W)).fuse(P.box(x0, *sorted((v, v - end * (r + 7.0)))[:1], TUBE_W - 4, x0 + 9, max(v, v - end * (r + 7.0)), TUBE_W + 4))
    s = s.fuse(P.box(x0, v - 5, TUBE_W, x0 + 4, v + 5, TUBE_W + FENCE_TAB + 5))
    s = s.cut(P.rod(GLASS["d"] + 0.1, (x0 - 1, v, TUBE_W), (x0 + 11, v, TUBE_W)))
    s = s.cut(P.box(x0 - 1, *sorted((v, v - end * 40))[:1], TUBE_W - 0.6, x0 + 11, max(v, v - end * 40), TUBE_W + 0.6))
    s = s.cut(P.rod(3.2, (x0 + 4.5, v - end * (r + 3.4), TUBE_W - 9), (x0 + 4.5, v - end * (r + 3.4), TUBE_W + 9)))
    return s.cut(P.rod(3.2, (x0 - 1, v, TUBE_W + FENCE_TAB), (x0 + 11, v, TUBE_W + FENCE_TAB))).removeSplitter()


def fence_sheet():
    """The sheet of aluminium half way between the panels, in their frame: the V antennas leak along the track, and it stands in the way (antenna/PANEL_NUMBERS.md)."""
    t, e = FENCE["t"] / 2, PANEL["size"] / 2
    s = P.box(-t, -e, TUBE_W - FENCE["behind"], t, e, PANEL["gap"] + PANEL["tp"] + FENCE["front"], 3.0, "x")
    for v in TUBES.values():
        s = s.cut(P.rod(GLASS["d"] + 0.4, (-2, v, TUBE_W), (2, v, TUBE_W))).cut(P.rod(3.2, (-2, v, TUBE_W + FENCE_TAB), (2, v, TUBE_W + FENCE_TAB)))
    return s


def fence(tilt):
    m = tilted(0, tilt)
    out = [("fence", "aluminium", fence_sheet()), ("fence ring", "print", holder(1)), ("fence ring", "print", holder(-1))]
    for v in TUBES.values():
        w, x = TUBE_W + FENCE_TAB, FENCE["t"] / 2
        out += [("fence screw", "steel", P.rod(5.5, (-x - 2.0, v, w), (-x, v, w))), ("fence screw", "steel", P.hexagon(5.5, (x + 4.0, v, w), (x + 6.4, v, w)))]
    return P.moved(out, m)


def mount():
    """The plate that meets the aircraft: 30.5 mm holes for a small one, slots for rail clamps or dampers on a large one, a round window over the amplifier with a
    40 mm fan's holes, holes for the GNSS module and the converter underneath."""
    t, top = 3.0, WEB["top"]
    x = WEB["x"] + WEB["t"]
    s = P.box(-x, -H / 2 - 2, top, x, H / 2 + 2, top + t, 4.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = s.cut(P.rod(3.4, (sx * (WEB["x"] - 4.5), sy * (H / 2 - 3.5), top - 1), (sx * (WEB["x"] - 4.5), sy * (H / 2 - 3.5), top + t + 1)))
            s = s.cut(P.rod(3.4, (sx * 15.25, sy * 15.25, top - 1), (sx * 15.25, sy * 15.25, top + t + 1)))
    for cx, cy in SET["windows"]:
        s = s.cut(P.rod(26.0, (cx, cy, top - 1), (cx, cy, top + t + 1)))
    for sx in (-1, 1):                                                  # slots along y for rail clamps or damper balls: any spacing from 24 to 48 mm across, 64 or 88 along
        for px in (32.0, 44.0):
            for sy in (-1, 1):
                a, b = sorted((sy * 12.0, sy * 24.0))
                s = s.cut(P.box(sx * px - 1.7, a - 1.7, top - 1, sx * px + 1.7, b + 1.7, top + t + 1, 1.6))
    return s.removeSplitter()


MOUNT_TOP = WEB["top"] + 3.0
X6_HOLES = [(sx * 44.0, sy * 20.0) for sx in (-1, 1) for sy in (-1, 1)]        # of the mount's slots, those the X6's plate is screwed to


def x6_hanger():
    return x6.hanger(SET["x6"], MOUNT_TOP, [(sx * (WEB["x"] - 4.5), sy * (H / 2 - 3.5)) for sx in (-1, 1) for sy in (-1, 1)], X6_HOLES)


def jack_out(kind, n):
    """A head's jack: its end face's middle and the way it points."""
    x, y = HEAD["parts"][n]["pads"][0][1:3]
    z = Z_HEAD - T / 2
    return (V(bx(x), H / 2 + 9.52, z), V(0, 1, 0)) if kind == "north" else (V(W / 2 + 9.52, by(y), z), V(1, 0, 0))


def plug(end, way, elbow, turn):
    """A plug on a jack: its solids, and where and in which direction the cable leaves it. turn: an elbow's cable about the jack's axis, degrees; 0 is as near to
    the pod's -x as it can point (to -y on a jack that points along x), then toward up."""
    ref = V(-1, 0, 0) if abs(way.x) < 0.9 else V(0, -1, 0)
    ax = (ref - way * ref.dot(way)).normalize()
    r = Rotation(ax, way.cross(ax), way, "ZXY")
    m = Placement(end, r.multiply(Rotation(V(0, 0, 1), turn)))
    if elbow:
        return P.moved(P.sma_elbow(), m), m.multVec(V(P.SMA["tail"] + 2.0, 0, P.SMA["elbow"])), m.Rotation.multVec(V(1, 0, 0))
    return P.moved(P.sma_straight(), m), m.multVec(V(0, 0, P.SMA_STRAIGHT_END)), way


def leads(tilt, talk=False):
    out, table = [], []
    for name, l in SET["leads"].items():
        name = name.replace("_", " ")
        end, way = jack_out("north" if l["head"] in ("J1", "J2") else "east", l["head"])
        a, pa, da = plug(end, way, l["head_elbow"], l.get("head_turn", 0))
        sx = -1 if l["panel"] == "tx" else 1
        m = tilted(sx * A["spacing"] / 2, tilt, turned=l["panel"] == "rx" and A["rx_turned"])
        x, y = PANEL["jacks"][l["net"]]
        e = m.multVec(V(x, y, -PANEL["h"] - A["jack"]))
        w = m.Rotation.multVec(V(0, 0, -1))
        b, pb, db = plug(e, w, l["panel_elbow"], l.get("panel_turn", 0))
        s, long, bend = lead([pa] + [V(*q) for q in l.get("via", [])] + [pb], da, -db, SET["coax"]["d"], l.get("stretch", 1.0))
        out += [("%s %s" % (name, n), c, k) for n, c, k in a + b] + [("lead " + name, "coax", s)]
        table.append((name, long, bend))
        if talk:
            whole = long + (2 * P.SMA_STRAIGHT_END if not l["head_elbow"] else 0)
            ns = long * 1e-3 / (3e8 * SET["coax"]["speed"]) * 1e9
            print("  lead %-4s %4.0f mm of cable, tightest bend %3.0f mm, %.2f ns, %.2f dB in the cable (its maker's loss at 5 GHz scaled by the root of f)"
                  % (name, long, bend, ns, long * 1e-3 * SET["coax"]["loss"]))
            if bend < SET["coax"]["bend"]:
                print("    TOO TIGHT: at least %.0f mm is asked" % SET["coax"]["bend"])
    return out, table


def pod(tilt, drawn=False):
    """The frame, the panels, the plate that meets the aircraft. drawn: with the panels' copper, for the pictures; the check does not need it."""
    out = []
    body = panel_drawn() if drawn else panel_parts()
    for sx, turned in ((-1, False), (1, A["rx_turned"])):
        m = tilted(sx * A["spacing"] / 2, tilt, turned)
        n = "tx" if sx < 0 else "rx"
        out += [(n + " " + k, c, s) for k, c, s in P.moved(body, m)]
        a = arm()
        for k in (-1, 1):
            q = m.multiply(Placement(V(k * PANEL["hole_at"], 0, 0), Rotation()))
            out.append(("%s arm %d" % (n, k), "print", P.moved([("", "", a)], q)[0][2]))
    half = GLASS["long"] / 2
    y, z = pivot()
    low = tilted(0, tilt).multVec(V(0, TUBES["lower"], TUBE_W))
    for n, (ty, tz) in (("upper", (y, z)), ("lower", (low.y, low.z))):
        out.append(("tube " + n, "tube", P.rod(GLASS["d"], (-half, ty, tz), (half, ty, tz)).cut(P.rod(GLASS["d"] - 2 * GLASS["wall"], (-half - 1, ty, tz), (half + 1, ty, tz)))))
    for sign in (-1, 1):
        out.append(("side plate %d" % sign, "print", side(sign)))
        out += collar(sign, tilt)
        for sy in (-1, 1):
            cx, cy = sign * (W / 2 - 3.5), sy * (H / 2 - 3.5)
            out.append(("column", "aluminium", P.hexagon(5.5, (cx, cy, 0), (cx, cy, WEB["lug"]), 2.5)))
            out.append(("lug screw", "steel", P.rod(5.5, (cx, cy, WEB["lug"] + 4.0), (cx, cy, WEB["lug"] + 7.0))))
            out.append(("mount screw", "steel", P.rod(5.5, (sign * (WEB["x"] - 4.5), cy, WEB["top"] + 3.0), (sign * (WEB["x"] - 4.5), cy, WEB["top"] + 4.7))))
    if FENCE["t"]:
        out += fence(tilt)
    out.append(("mount plate", "print", mount()))
    g = SET["gnss"]
    half_turn = Rotation(V(1, 0, 0), 180)
    out += P.moved(P.gnss_module(), Placement(V(g[0], g[1], WEB["top"] - 4.0 - 1.6), half_turn))
    return out


# --- writing out ---------------------------------------------------------------------------------------------------------------------------------------
def write_stl(path, shape, fine=0.04):
    pts, tri = shape.tessellate(fine)
    with open(path, "wb") as f:
        f.write(b"DroneSAR mech/pod.py".ljust(80) + struct.pack("<I", len(tri)))
        for t in tri:
            f.write(struct.pack("<12fH", 0, 0, 0, *[v for k in t for v in pts[k]], 0))


def write_scene(folder, things, boards=None):
    """One mesh a part, with its colour's name: tools/stack_scene.py draws them."""
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".stl"):
            os.remove(os.path.join(folder, f))
    listing = []
    for k, (name, colour, s) in enumerate(things):
        f = "%03d.stl" % k
        write_stl(os.path.join(folder, f), s)
        listing.append([f, name, colour])
    json.dump({"parts": listing, "boards": {"head": Z_HEAD, "digitizer": Z_DIGI} if boards is None else boards, "below": ["digitizer"] if DIGI.get("below") else [], "south": {"digitizer": DIGI["size"][1] - H}, "thickness": T}, open(os.path.join(folder, "scene.json"), "w", encoding="utf-8"), indent=1)


def ethernet(mouth):
    x, y, z = mouth["J3"]
    q = pi_placement().multVec(V(88.0, 10.2, 7.3))
    plugs = P.moved(P.rj45_plug(), Placement(V(x, y, z), Rotation(V(0, 1, 0), 180))) + P.moved(P.rj45_plug(), Placement(q, Rotation(V(0, 0, 1), 180)))
    e = P.RJ45_END
    s, long, bend = lead([(x - e, y, z), (q.x - e, q.y, q.z)], (-1, 0, 0), (1, 0, 0), SET["ethernet_d"], SET["ethernet_loop"])
    said = ("Ethernet lead: %.0f mm between the boots, tightest bend %.0f mm; it stands %.0f mm past the boards' west edge" % (long, bend, -W / 2 - s.BoundBox.XMin))
    return plugs + [("ethernet lead", "cable", s)], said


# Pairs that touch because they are made to: (a word in one's name, a word in the other's). Anything else nearer than NEAR is reported, and overlap is an error.
NEAR = 0.4
MEANT = [("pi ", "pi "), ("tx panel", "tx panel"), ("rx panel", "rx panel"), ("patch", "panel"), ("patch", "patch"), ("arm", "panel feed board"), ("arm", "tube"), ("side plate", "tube"), ("collar", "tube"),
         ("collar", "side plate"), ("side plate", "column"), ("side plate", "lug screw"), ("lug screw", "column"), ("side plate", "mount"), ("mount", "mount screw"), ("standoff", "board"),
         ("column", "board"), ("washer", "board"), ("washer", "heat"), ("washer", "standoff"), ("heat plate", "heat pad"), ("heat pad", "board"), ("standoff", "heat plate"), ("standoff", "heat pad"), ("carrier", "standoff"),
         ("carrier", "nut"), ("nut", "standoff"), ("carrier", "screw pi"), ("standoff pi", "screw pi"), ("standoff pi", "pi "), ("screw pi", "pi "), ("header", "socket"), ("socket", "J2"), ("header", "J20"),
         ("header", "board"), ("socket", "board"), ("J3", "J3"), ("J1", "J1"), ("J3", "digitizer board"), ("J1", "digitizer board"), ("J3", "rj45"), ("rj45", "rj45"), ("rj45", "ethernet"), ("rj45", "pi ethernet"),
         ("gnss", "gnss"), ("lead", "sma"), ("head J", "sma"), ("jack", "sma"), ("panel jack", "sma"), ("TX H", "TX H"), ("TX V", "TX V"), ("RX 1", "RX 1"), ("RX 2", "RX 2"), ("head", "head"),
         ("digitizer", "digitizer"), ("rx patch", "rx "), ("tx patch", "tx "), ("converter", "carrier"), ("side plate", "nut"), ("collar", "nut"), ("fence", "fence"), ("fence", "tube"), ("x6", "x6"), ("x6 plate", "mount plate"), ("x6 mount nut", "mount plate"), ("x6 ring", "aircraft rail"), ("x6 ring", "aircraft hanger"), ("aircraft", "aircraft")]


def meant(a, b):
    return any((x in a and y in b) or (x in b and y in a) for x, y in MEANT)


def clashes(things):
    """Every two bodies nearer than NEAR that are not made to touch: [(distance, a, b)], 0 for an overlap or a touch."""
    box = [s.BoundBox for _, _, s in things]
    out = []
    order = sorted(range(len(things)), key=lambda k: box[k].XMin)
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            if box[b].XMin > box[a].XMax + NEAR:
                break
            if box[b].YMin > box[a].YMax + NEAR or box[a].YMin > box[b].YMax + NEAR or box[b].ZMin > box[a].ZMax + NEAR or box[a].ZMin > box[b].ZMax + NEAR:
                continue
            if meant(things[a][0], things[b][0]):
                continue
            d = things[a][2].distToShape(things[b][2])[0]
            if d < NEAR:
                out.append((d, things[a][0], things[b][0]))
    return sorted(out)


# grams a cubic centimetre; what is not listed is weighed as a whole in WEIGHED
DENSITY = {"print": 1.27, "aluminium": 2.7, "tube": 1.9, "laminate": 1.86, "white": 1.15, "brass": 2.7, "steel": 7.8, "pad": 2.8}
WEIGHED = {"the head, its frames and covers": (50, "PLAN.md's estimate"), "the digitizer": (45, "estimate"), "Raspberry Pi 5": (46, "estimate; the maker gives none"),
           "GNSS module": (6.8, "SparkFun's listing"), "converter for the Raspberry Pi": (12, "estimate"), "eight SMA plugs": (24, "estimate, 3 g each"),
           "four SMA jacks on the panels": (12, "estimate"), "Ethernet lead": (10, "estimate"), "battery's plug and 15 cm of lead": (15, "estimate"), "GNSS antenna and its lead": (40, "estimate")}


def behind_panels(things, tilt):
    """Metal in the space behind a panel that antenna/PANEL_NUMBERS.md asks to be kept empty, for the depth settings.json gives: [(which panel, body, distance from the
    feed board's back)]. The panel's own corners and jacks, plastic and glass do not count; the leads have to be there and are told apart by their names."""
    s, h, deep = PANEL["size"] / 2, PANEL["h"], A["empty_behind"]
    out = []
    for sx, n in ((-1, "tx"), (1, "rx")):
        m = tilted(sx * A["spacing"] / 2, tilt, n == "rx" and A["rx_turned"])
        room = P.moved([("", "", P.box(-s, -s, -h - deep, s, s, -h - 0.05))], m)[0][2]
        face = P.moved([("", "", P.box(-s, -s, -h - 0.05, s, s, -h))], m)[0][2]
        b = room.BoundBox
        for name, colour, body in things:
            if colour in ("print", "tube", "white") or " panel " in name:
                continue
            c = body.BoundBox
            if any(getattr(c, k + "Min") > getattr(b, k + "Max") or getattr(b, k + "Min") > getattr(c, k + "Max") for k in "XYZ"):
                continue
            if body.distToShape(room)[0] < 1e-6:
                out.append((n, name, body.distToShape(face)[0]))
    return out


def on_lines(things, tilt):
    """Anything but air over a feed line on a panel's back, for the depth settings.json gives (line_air): [(which panel, which network, body)]. The lines are open microstrip:
    half their field is in the air behind the board, and printed plastic lying on one makes its wave 9 % slower (antenna/sim/tol_cover.py); 1.5 mm of air brings that under 1 %.
    The panel's own jacks stand on their lines' ends and do not count."""
    h, deep, out = PANEL["h"], A["line_air"], []
    for sx, n in ((-1, "tx"), (1, "rx")):
        m = tilted(sx * A["spacing"] / 2, tilt, n == "rx" and A["rx_turned"])
        for net in ("H", "V"):
            room = P.moved([("", "", copper(PANEL["copper"][net], -h - deep, -h - 0.02))], m)[0][2]
            b = room.BoundBox
            for name, colour, body in things:
                if " panel " in name:
                    continue
                c = body.BoundBox
                if any(getattr(c, k + "Min") > getattr(b, k + "Max") or getattr(b, k + "Min") > getattr(c, k + "Max") for k in "XYZ"):
                    continue
                if body.distToShape(room)[0] < 1e-6:
                    out.append((n, net, name))
    return out


def before_panels(things, tilt):
    """Metal in front of a panel's patches and near them, among what is added for an aircraft: [(which panel, body, mm in front of the patch board, mm outside the panel's edge)].
    Counted: what stands within 60 degrees of straight ahead as seen from the panel's nearest edge. What is level with the board or behind it is not in the way."""
    s, front = PANEL["size"] / 2, PANEL["gap"] + PANEL["tp"]
    out = []
    for sx, n in ((-1, "tx"), (1, "rx")):
        back = tilted(sx * A["spacing"] / 2, tilt, n == "rx" and A["rx_turned"]).inverse()
        for name, colour, body in things:
            if colour not in ("steel", "aluminium", "brass", "airframe", "carbon", "grey") or name.startswith(("aircraft leg",)):
                continue
            worst = None
            for p in body.tessellate(0.5)[0]:
                q = back.multVec(p)
                ahead, beside = q.z - front, math.hypot(max(abs(q.x) - s, 0), max(abs(q.y) - s, 0))
                if ahead > 0 and beside < ahead * math.tan(math.radians(60)) and (worst is None or ahead > worst[0]):
                    worst = (ahead, beside)
            if worst:
                out.append((n, name) + worst)
    return out


def weigh(things):
    """What the pod weighs, from the solids' volumes and a list of what is bought whole."""
    g = {}
    for n, c, s in things:
        what = ("panels" if " panel " in " " + n and c in ("laminate", "thin board", "bare board", "board on copper", "white") else "printed parts" if c == "print" else "heat plate and pad" if n.startswith("heat")
                else "tubes" if c == "tube" else "coaxial cable" if c == "coax" else "spacers, screws, nuts" if c in ("brass", "aluminium", "steel") and not n.startswith(("pi ", "J", "gnss")) else None)
        rho = {"thin board": 1.85, "bare board": 1.85, "board on copper": 1.85, "coax": 0}.get(c, DENSITY.get(c, 0))
        if what == "coaxial cable":
            g[what] = g.get(what, 0) + s.Volume / (math.pi * SET["coax"]["d"] ** 2 / 4) * 1e-3 * SET["coax"]["grams"]
        elif what:
            g[what] = g.get(what, 0) + s.Volume * 1e-3 * rho
    print("  weight, computed from the volumes:")
    each = {}
    for n, c, s in things:
        if c == "print":
            each.setdefault(re.sub(r" -?1$|^[tr]x ", "", n), []).append(s.Volume * 1e-3 * DENSITY["print"])
    for n, v in sorted(g.items(), key=lambda q: -q[1]):
        print("    %5.0f g  %s%s" % (v, n, ": " + ", ".join("%d x %s %.0f" % (len(q), k, q[0]) for k, q in each.items()) if n == "printed parts" else ""))
    print("  weight of what is bought whole:")
    for n, (v, why) in WEIGHED.items():
        print("    %5.0f g  %s (%s)" % (v, n, why))
    print("    %5.0f g  together" % (sum(g.values()) + sum(v for v, _ in WEIGHED.values())))


def write_printed(folder, tilt):
    """The parts to be made, each once, lying as it is printed: STL for the printer, STEP for a workshop; and the whole pod's hardware as one STEP."""
    os.makedirs(folder, exist_ok=True)
    down = Rotation(V(1, 0, 0), 180)
    beside = Rotation(V(0, 1, 0), 90)
    c = collar(1, tilt)[0][2]
    made = {"carrier": (carrier(), down), "arm_x4": (arm(), beside), "side_west": (side(-1), beside), "side_east": (side(1), beside.inverted()), "collar_x2": (c, beside), "fence_ring_x2": (holder(1), beside), "fence": (fence_sheet(), beside),
            "mount": (mount(), Rotation()), "heat_plate": (plate()[0], Rotation()), "x6_arm_x4": (x6.arm(SET["x6"]["drop"]), Rotation(V(0, 1, 0), -90)), "x6_plate": (x6_hanger()[0][2], Rotation())}
    for n, (s, turn) in made.items():
        s = s.copy()
        s.Placement = Placement(V(0, 0, 0), turn).multiply(s.Placement)
        b = s.BoundBox
        s.translate(V(-b.Center.x, -b.Center.y, -b.ZMin))
        if not s.isValid() or len(s.Solids) != 1:
            raise SystemExit("%s is not one sound solid (%d)" % (n, len(s.Solids)))
        if n not in ("heat_plate", "fence", "x6_plate"):
            write_stl(os.path.join(folder, n + ".stl"), s)
        out = os.path.join(folder, n + ".step")
        s.exportStep(out)
        t = open(out, encoding="utf-8").read()                          # the header names this machine's folders and the hour: neither belongs in the repository
        t = re.sub(r"FILE_NAME\([^;]*;", "FILE_NAME('%s','',('DroneSAR'),(''),'','FreeCAD','');" % n, t, count=1)
        open(out, "w", encoding="utf-8").write(t)
        print("  %-11s %5.0f x %3.0f x %3.0f mm" % (n, b.XLength, b.YLength, b.ZLength) if turn == Rotation() else "  %-11s %5.0f x %3.0f x %3.0f mm" % ((n,) + tuple(getattr(s.BoundBox, a + "Length") for a in "XYZ")))


def pictures(tilt):
    """The scenes for tools/render_stack.py, the parts to be made, and what of an aircraft stands near the beams."""
    drawn, mouth = jacks()
    hang = stack() + drawn + ethernet(mouth)[0]
    l, frame = leads(tilt)[0], pod(tilt, True)
    write_scene(os.path.join(BUILD, "stack"), hang)
    write_scene(os.path.join(BUILD, "pod"), hang + frame + l)
    stand = Placement(V(0, 0, 0), Rotation(V(1, 0, 0), 90))             # one panel by itself, upright, its front toward -y
    write_scene(os.path.join(BUILD, "panel"), P.moved(panel_drawn(), stand), {})
    q = SET["x6"]
    craft = P.moved(aircraft.frame(MOUNT_TOP + q["plate_t"] + q["drop"] + q["belly"]), Placement(V(0, -q["forward"], 0), Rotation())) + x6.around(q, MOUNT_TOP)
    frame += x6_hanger()
    places = [tilted(sx * A["spacing"] / 2, tilt, sx > 0 and A["rx_turned"]) for sx in (-1, 1)]
    cones = [("beam", "beam", aircraft.beam(m, SET["beam"][0] / 2, SET["beam"][1] / 2, 420.0)) for m in places]
    cones[1] = P.moved(cones[1:], Placement(V(0.7, 0.7, 1.5), Rotation()))[0]      # off the first one's planes: two clear faces in one plane are drawn as stripes
    write_scene(os.path.join(BUILD, "flying"), hang + frame + l + craft + cones)
    from FreeCAD import Vector
    s = x6_hanger()[0][2]
    top = max((f for f in s.Faces if abs(f.normalAt(0, 0).dot(Vector(0, 0, 1)) - 1) < 1e-6), key=lambda f: f.Area)      # the plate's outline, for sim/x6_plate.py
    json.dump({"rings": [[[p.x, p.y] for p in w.discretize(Deflection=0.2)] for w in [top.OuterWire] + [w for w in top.Wires if not w.isSame(top.OuterWire)]], "t": q["plate_t"],
               "feet": [[x, y, 1 if turned else -1] for x, y, _, turned in x6.places(q, MOUNT_TOP)], "holes": X6_HOLES, "screw_y": x6.ARM["holes"]}, open(os.path.join(BUILD, "x6_plate.json"), "w"))
    write_scene(os.path.join(BUILD, "x6"), hang + frame + l + x6.around(dict(q, ground=170.0), MOUNT_TOP))      # the legs cut short: the picture is of the pod
    print("Of a hexacopter of 960 mm (a sketch), nearest to the middle of a beam %g by %g degrees wide:" % tuple(SET["beam"]))
    for n, (off, along, up, far) in sorted(aircraft.off_beam(craft, places).items(), key=lambda q: q[1][0]):
        print("  %-16s %3.0f degrees off (%+.0f along the track, %+.0f above the beam), %3.0f mm away" % (n, off, along, up, far))
    print("To be made (mech/print/):")
    write_printed(os.path.join(HERE, "print"), tilt)
    return 0


def check(tilt, talk):
    """Everything against everything at one lean; talk: with lengths and weight. The number of faults."""
    drawn, mouth = jacks()
    wire, said = ethernet(mouth)
    hang = stack() + drawn + wire
    if talk:
        print(said)
        print("stack: %d bodies; head's top 0, digitizer's upper face %.2f, Raspberry Pi's underside %.2f, its lowest part %.1f"
              % (len(hang), Z_DIGI, Z_PI, min(s.BoundBox.ZMin for _, _, s in hang)))
    boards = board_solids(HEAD, Z_HEAD, "head") + [b for b in board_solids(DIGI, Z_DIGI, "digitizer") if b[0] not in ("digitizer J1", "digitizer J3", "digitizer J2")]
    boards = [(n, "", s) for n, s in boards if n != "head J20"]
    print("panels leaning %.0f degrees:" % tilt)
    l, table = leads(tilt, True)
    bad = sum(1 for _, _, bend in table if bend < SET["coax"]["bend"])
    whole = hang + pod(tilt) + l
    if talk:
        weigh(whole)
    far = x6_hanger() + x6.around(SET["x6"], MOUNT_TOP)
    if talk:
        g = {c: sum(s.Volume for _, k, s in far if k == c) * 1e-3 for c in ("wood", "print")}
        print("  for the Tarot X6: four arms %.0f g, the plate of %g mm plywood %.0f g, screws and rings some 20" % (g["print"] * DENSITY["print"], SET["x6"]["plate_t"], g["wood"] * 0.68))
        q = SET["x6"]
        low = min(s.BoundBox.ZMin for _, _, s in whole)
        print("  under it: the pod's lowest point %.0f mm below the rails, %.0f above the ground (if the rails stand %.0f above it)"
              % (MOUNT_TOP + q["plate_t"] + q["drop"] - low, q["ground"] - (MOUNT_TOP + q["plate_t"] + q["drop"] - low), q["ground"]))
        for what in ("aircraft leg", "aircraft battery strap", "aircraft hanger"):
            d, n = min((b.distToShape(s)[0], n) for m, _, b in far if m == what for n, _, s in whole + boards + [f for f in far if f[0].startswith("x6")] if not (what == "aircraft hanger" and "ring" in n))
            print("    nearest to %-24s %5.1f mm: %s" % (what.replace("aircraft ", "its ") + ",", d, n))
    for d, a, b in clashes(whole + boards + far):
        print("  %-9s %-34s %s" % ("%.2f mm" % d if d > 1e-6 else "OVERLAP", a, b))
        bad += d <= 1e-6
    for n, body, ahead, beside in before_panels(far, tilt):
        print("  METAL BEFORE: %s, %.1f mm in front of the %s panel, %.1f mm outside its edge" % (body, ahead, n, beside))
        bad += 1
    own = ("TX H", "TX V", "RX 1", "RX 2")
    for n, body, d in behind_panels(whole + boards, tilt):
        lead_there = any(q in body for q in own)
        if talk or not lead_there:
            print("  %s %s, %.1f mm behind the %s panel's lines" % ("a lead's metal:" if lead_there else "METAL BEHIND:", body, d, n))
        bad += not lead_there
    for n, net, body in on_lines(whole + boards, tilt):
        print("  ON A LINE: %s, less than %.1f mm behind the %s panel's %s feed line" % (body, A["line_air"], n, net))
        bad += 1
    if talk:
        bb = [s.BoundBox for _, _, s in whole]
        print("  the pod: %.0f along the track, %.0f across, %.0f high" % tuple(max(getattr(b, c + "Max") for b in bb) - min(getattr(b, c + "Min") for b in bb) for c in "XYZ"))
    print("  %s" % ("no overlap and no lead bent too tightly" if not bad else "%d faults" % bad))
    return bad


def main():
    tilt = float(os.environ.get("POD_TILT", A["tilt"]))
    if os.environ.get("POD_JOB") == "pictures":
        return pictures(tilt)
    return check(tilt, "POD_QUIET" not in os.environ)


try:
    code = 1 if main() else 0
    sys.stdout.flush()
except BaseException:                                                   # freecadcmd swallows an exception and then waits at a prompt
    import traceback
    traceback.print_exc()
    sys.stdout.flush()
    os._exit(1)
os._exit(code)
