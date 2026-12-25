"""Bodies that are not on our own boards, as solids (FreeCAD): the Raspberry Pi 5, plugs, spacers. mech/pod.py puts them together.

Each function returns [(name, colour, shape), ...] in the part's own frame, lengths in millimetres. The colours are names; tools/stack_scene.py says what
each looks like. The same solids are drawn and tested for clashes, so a picture cannot show something else than what was checked.

Where the numbers come from is said at each part. "Estimate" means nobody has laid a caliper on it.
"""
import math

import Part
from FreeCAD import Placement, Rotation, Vector as V


def box(x0, y0, z0, x1, y1, z1, r=0.0, edges="z"):
    s = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    if r:
        along = [e for e in s.Edges if abs(e.tangentAt(e.FirstParameter).dot({"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[edges])) > 0.99]
        s = s.makeFillet(r, along)
    return s


def rod(d, a, b):
    """A cylinder of diameter d from point a to point b."""
    a, b = V(*a), V(*b)
    return Part.makeCylinder(d / 2, (b - a).Length, a, b - a)


def hexagon(flats, a, b, bore=0.0):
    a, b = V(*a), V(*b)
    n = b - a
    c = flats / math.sqrt(3)
    f = Part.Face(Part.makePolygon([V(c * math.cos(math.radians(60 * k)), c * math.sin(math.radians(60 * k)), 0) for k in range(7)]))
    s = f.extrude(V(0, 0, n.Length))
    if bore:
        s = s.cut(Part.makeCylinder(bore / 2, n.Length))
    s.Placement = Placement(a, Rotation(V(0, 0, 1), n))
    return s


def moved(parts, placement):
    out = []
    for name, colour, s in parts:
        s = s.copy()
        s.Placement = placement.multiply(s.Placement)
        out.append((name, colour, s))
    return out


# --- Raspberry Pi 5 ---------------------------------------------------------------------------------------------------------------------------------------
# Raspberry Pi Ltd's mechanical drawing (one sheet, 1:1; "all dimensions are approximate"). Figures printed on it: outline 85 x 56, holes 2.7 at 3.5 from the
# corner and 58 x 49 apart, jacks' middles 10.2, 29.1, 47 from the long edge, jacks 3 past the board, USB-C at 11.2, HDMI at 25.8 and 39.2, heights 3.2, 3.4,
# 4.1. The rest was measured in the drawing's picture at 5.11 dots to the millimetre: good to 0.3 mm. Weight of the bare board: about 46 g (an estimate; the
# maker gives none).
PI = dict(w=85.0, h=56.0, t=1.5, holes=((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)), usb_top=15.8, eth_top=13.6, under=2.1)


def raspberry_pi():
    """Origin at the corner beside the USB-C jack and the microSD card, x along the long edge to the USB jacks, the board's top at z = 0."""
    out = []
    t = PI["t"]
    b = box(0, 0, -t, PI["w"], PI["h"], 0, 3.0)
    for x, y in PI["holes"]:
        b = b.cut(rod(2.7, (x, y, -t - 1), (x, y, 1)))
    out.append(("pi board", "pi green", b))
    for x, y in PI["holes"]:
        ring = rod(6.0, (x, y, 0), (x, y, 0.05)).fuse(rod(6.0, (x, y, -t - 0.05), (x, y, -t))).cut(rod(2.7, (x, y, -t - 1), (x, y, 1)))
        out.append(("pi hole", "gold", ring))
    # the 40 pin header
    out.append(("pi header", "black", box(7.1, 50.1, 0, 57.9, 55.1, 2.5)))
    pins = []
    for k in range(20):
        for y in (51.33, 53.87):
            pins.append(box(8.37 + 2.54 * k - 0.32, y - 0.32, -t - 1.4, 8.37 + 2.54 * k + 0.32, y + 0.32, 8.5))
    out.append(("pi pins", "gold", Part.makeCompound(pins)))
    # chips
    out.append(("pi processor", "steel", box(24.6, 14.3, 0.3, 41.6, 31.1, 2.4, 1.2)))
    out.append(("pi processor", "black", box(24.6, 14.3, 0, 41.6, 31.1, 0.3)))
    out.append(("pi memory", "black", box(26.0, 34.0, 0, 40.4, 44.0, 1.0)))
    out.append(("pi RP1", "black", box(52.4, 28.9, 0, 64.4, 40.9, 1.0)))
    out.append(("pi radio", "steel", box(7.2, 35.6, 0, 17.8, 48.7, 1.6, 0.6)))
    out.append(("pi supply chip", "black", box(8.2, 12.1, 0, 14.2, 18.1, 0.9)))
    phy = box(-3, -3, 0, 3, 3, 0.9)
    phy.Placement = Placement(V(64.1, 23.5, 0), Rotation(V(0, 0, 1), 45))
    out.append(("pi ethernet chip", "black", phy))
    for x, y in ((6.6, 22.0), (9.2, 22.0), (13.2, 22.0), (15.8, 22.0)):
        out.append(("pi coil", "grey", box(x - 1.0, y - 1.4, 0, x + 1.0, y + 1.4, 1.2)))
    # USB: two double jacks; ethernet
    for y in (47.0, 29.1):
        shell = box(71.0, y - 6.75, 0, 88.0, y + 6.75, PI["usb_top"], 0.4, "x")
        for z in (1.6, 8.8):
            shell = shell.cut(box(74.0, y - 6.2, z, 89.0, y + 6.2, z + 5.2))
            out.append(("pi usb tongue", "blue", box(74.0, y - 5.6, z + 2.9, 87.0, y + 5.6, z + 4.6)))
        out.append(("pi usb", "steel", shell))
        out.append(("pi usb core", "black", box(74.0, y - 6.2, 6.8, 87.4, y + 6.2, 8.8)))
    y = 10.2
    eth = box(66.8, y - 8.0, 0, 88.0, y + 8.0, PI["eth_top"], 0.4, "x").cut(box(74.0, y - 5.9, 3.4, 89.0, y + 5.9, 11.4)).cut(box(74.0, y - 3.0, 1.6, 89.0, y + 3.0, 4.0))
    out.append(("pi ethernet", "steel", eth))
    out.append(("pi ethernet core", "black", box(73.6, y - 5.9, 1.6, 76.0, y + 5.9, 11.4)))
    # along the front edge: USB-C, two micro HDMI
    c = box(6.8, -1.3, 0, 15.6, 6.0, 3.2, 1.4, "y").cut(box(7.3, -2.0, 0.5, 15.1, 4.5, 2.7, 1.0, "y"))
    out.append(("pi usb-c", "steel", c))
    out.append(("pi usb-c tongue", "black", box(8.0, -0.6, 1.25, 14.4, 5.0, 1.95)))
    for x in (25.8, 39.2):
        out.append(("pi hdmi", "steel", box(x - 3.25, -1.6, 0, x + 3.25, 6.8, 3.4, 0.5, "y").cut(box(x - 2.8, -2.0, 0.5, x + 2.8, 4.5, 2.9))))
        out.append(("pi hdmi tongue", "black", box(x - 2.2, -1.0, 1.5, x + 2.2, 5.0, 2.1)))
    # camera and display sockets, the PCIe socket, the fan's and the PoE pins, the button, the card's socket underneath
    for x in (48.9, 55.0):
        out.append(("pi camera", "black", box(x - 1.4, 0.8, 0, x + 1.4, 16.2, 3.4)))
        out.append(("pi camera latch", "white", box(x - 1.4, 0.8, 3.4, x + 1.4, 16.2, 4.1)))
    out.append(("pi pcie", "black", box(1.4, 24.6, 0, 4.4, 35.2, 1.9)))
    out.append(("pi fan", "white", box(65.3, 49.0, 0, 68.3, 55.0, 4.4)))
    out.append(("pi poe", "black", box(59.0, 7.1, 0, 64.0, 12.1, 2.5)))
    out.append(("pi poe pins", "gold", Part.makeCompound([box(px - 0.32, py - 0.32, 0, px + 0.32, py + 0.32, 8.5) for px in (60.2, 62.8) for py in (8.3, 10.9)])))
    out.append(("pi button", "steel", box(-0.5, 16.1, 0, 3.0, 20.7, 1.8)))
    out.append(("pi card socket", "steel", box(-0.2, 22.0, -t - 1.5, 13.0, 34.0, -t)))
    out.append(("pi card", "black", box(-1.8, 22.6, -t - 1.1, 12.0, 33.6, -t - 0.3)))
    tails = [rod(1.2, (72.5, yy, -t - PI["under"]), (72.5, yy, -t)) for yy in (4.0, 16.0, 23.0, 35.0, 41.0, 53.0)]
    out.append(("pi tails", "tin", Part.makeCompound(tails)))
    return out


# --- coaxial plugs --------------------------------------------------------------------------------------------------------------------------------------
# An SMA plug's coupling nut is 8 mm (5/16 in) across the flats: the interface's standard size. Its lengths are estimates of common parts for 0.086 in cable:
# buy, measure, and change here.
SMA = dict(flats=8.0, nut=6.5, body=5.5, d=5.0, elbow=8.6, tail=8.0)


def sma_straight():
    """A plug on a jack whose end face is at the origin, facing +z: the nut reaches back over the jack's thread. The cable leaves at z = nut + body."""
    n, b = SMA["nut"], SMA["body"]
    return [("sma nut", "gold plate", hexagon(SMA["flats"], (0, 0, -5.0), (0, 0, n - 5.0), 6.5)),
            ("sma body", "gold plate", rod(SMA["d"], (0, 0, 0.0), (0, 0, n + b - 1.5))),
            ("sma sleeve", "black", rod(4.2, (0, 0, n + b - 1.5), (0, 0, n + b + 6.0)))]


SMA_STRAIGHT_END = SMA["nut"] + SMA["body"]                                # from the jack's end face to where the cable may start to bend


def sma_elbow():
    """A right-angle plug: the cable leaves along +x, its axis at z = elbow, free at x = tail."""
    e, t = SMA["elbow"], SMA["tail"]
    return [("sma nut", "gold plate", hexagon(SMA["flats"], (0, 0, -5.0), (0, 0, 1.5), 6.5)),
            ("sma body", "gold plate", box(-3.0, -3.0, 1.5, 3.0, 3.0, e + 3.0, 0.4)),
            ("sma arm", "gold plate", rod(SMA["d"], (3.0, 0, e), (t, 0, e))),
            ("sma sleeve", "black", rod(4.0, (t, 0, e), (t + 5.0, 0, e)))]


def sma_jack(length=9.5):
    """A jack standing on a board, its end face at z = length."""
    out = [("jack flange", "gold plate", box(-3.25, -3.25, 0, 3.25, 3.25, 1.7)), ("jack thread", "gold plate", rod(6.35, (0, 0, 1.7), (0, 0, length))),
           ("jack core", "white", rod(4.1, (0, 0, length - 0.2), (0, 0, length + 0.01)))]
    return out


# --- other bought things --------------------------------------------------------------------------------------------------------------------------------
def rj45_plug():
    """A plug in a jack whose mouth is at x = 0, the cable leaving toward +x: a short boot (estimate). The latch is toward -z."""
    return [("rj45 plug", "clear", box(-10, -5.85, -4.1, 2.0, 5.85, 4.1)), ("rj45 boot", "cable", box(2.0, -5.5, -4.0, 13.0, 5.5, 4.0, 2.0, "x"))]


RJ45_END = 13.0


def xt60_plug():
    """The battery's half (XT60H-F) on the board's: Amass's drawing gives 27.6 for the pair's length, 18.2 of it the board's own; the leads' solder cups are inside. Mouth at x = 0."""
    return [("xt60 plug", "yellow", box(0, -7.9, -4.05, 16.0, 7.9, 4.05, 1.5, "x"))]


def gnss_module():
    """SparkFun's ZED-F9P board with an SMA jack: 43.5 by 43.2 mm and 6.8 g (its listings); four 3.3 mm holes, 2.54 from the edges (an estimate). Its top at z = 0."""
    b = box(0, 0, -1.6, 43.2, 43.5, 0, 1.0)
    for x in (2.54, 40.66):
        for y in (2.54, 40.96):
            b = b.cut(rod(3.3, (x, y, -2), (x, y, 1)))
    return [("gnss board", "red", b), ("gnss chip", "steel", box(13.0, 14.0, 0, 30.0, 36.0, 2.4)), ("gnss usb", "steel", box(-0.8, 17.0, 0, 6.5, 26.0, 3.2, 1.2, "x")),
            ("gnss jack", "gold plate", rod(6.35, (43.2, 32.0, 1.2), (52.7, 32.0, 1.2))), ("gnss jack", "gold plate", box(41.5, 28.8, -2.4, 43.6, 35.2, 4.6))]


def converter():
    """A 5 V, 5 A converter for the Raspberry Pi, in a sleeve: 43 x 17 x 9 mm, 12 g (an estimate; none is chosen)."""
    return [("converter", "black", box(0, 0, 0, 43, 17, 9, 1.2, "x"))]
