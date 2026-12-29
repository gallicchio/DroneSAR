#!/usr/bin/env python3
"""The root sheet: the board's block diagram, and the way to every other sheet. Global labels join the sheets: the lines here are drawings, not wires.
As head/gen/sch_root.py, for this board."""
import sch_more                                                         # noqa: F401  (first: it says whose board this is)
import kisch
import sch
import sch_guide as GD
from sch import title, text

G = 2.54
PAPER = "A3"
DATA, CLK, CT, PW = (20, 95, 190), (170, 40, 30), (110, 110, 110), (200, 120, 0)
W, X = 71.12, (25.4, 116.84, 208.28, 299.72)
Y, HR, HL = (66.04, 111.76, 157.48), 33.02, 78.74                       # three rows of boxes; the bottom row's height is HB
YB, HB = 210.82, 33.02
#        name             x     y      w  h                          heading
BOXES = (("head", X[0], Y[0], W, Y[2] + HR - Y[0], "The head"),
         ("receiver_1", X[1], Y[0], W, HR, "Receiver 1, I and Q"),
         ("clock", X[1], Y[1], W, HR, "Clock"),
         ("receiver_2", X[1], Y[2], W, HR, "Receiver 2, I and Q"),
         ("fpga", X[2], Y[0], W, Y[2] + HR - Y[0], "FPGA"),
         ("ethernet", X[3], Y[0], W, HR, "Ethernet"),
         ("usb", X[3], Y[1], W, HR, "USB"),
         ("navigation", X[3], Y[2], W, HR, "Navigation"),
         ("battery", X[0], YB, W, HB, "Battery and 6 V"),
         ("supplies", X[1], YB, W, HB, "Supplies"),
         ("fpga_supply", X[2], YB, W, HB, "The FPGA's supplies"),
         ("monitor", X[3], YB, W, HB, "Monitor"),
         ("guide", 299.72, 20.32, W, HB, "Read this first"))


def path(root, pts, color=DATA, width=0.5, both=False):
    for a, b in zip(pts, pts[1:]):
        root.line(*a, *b, width=width, color=color)
    for (x0, y0), (x1, y1) in [pts[-2:]] + ([(pts[1], pts[0])] if both else []):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        root.shape([(x1, y1), (x1 - 2.6 * dx + 1.1 * dy, y1 - 2.6 * dy + 1.1 * dx), (x1 - 2.6 * dx - 1.1 * dy, y1 - 2.6 * dy - 1.1 * dx)],
                   width=0.1, color=color, fill=color)


def draw(root, c, sheets, pages):
    sch.begin(root, c, "root")
    title(20.32, 20.32, "DroneSAR-D: the radar's digital half, four channels at 50 million samples a second", size=3.0)
    text(20.32, 28.0, "The radio head turns every echo into a tone. This board makes numbers of the tones, thins them out, and sends them to the recorder with the time and the motion", size=1.8)
    text(20.32, 32.0, "they belong to. It also feeds and commands the head. Every box is a sheet.", size=1.8)
    for k, (color, words) in enumerate(((DATA, "echoes, and the numbers made of them"), (CLK, "the head's 50 MHz"), (CT, "control"), (PW, "power"))):
        x = 20.32 + (0, 70, 112, 137)[k]
        root.line(x, 38.6, x + 8, 38.6, width=0.6, color=color)
        root.text(x + 10, 39.2, words, size=1.8, color=color)
    out, at = [], {}
    for name, x, y, w, h, head in BOXES:
        root.sheet(x, y, w, h, name, name + ".kicad_sch", pages[name])
        at[name] = (x, y, w, h)
        root.text(x + G, y + 5.08, head, size=2.0, bold=True)
        lines = GD.fit(sheets[name].says, w - 5, 1.9)
        for k, line in enumerate(lines):
            root.text(x + G, y + 10.2 + 3.81 * k, line, size=1.9)
        if 10.2 + 3.81 * (len(lines) - 1) > h - 1.0:
            out.append("root: the words in the box %s run out of it" % name)
    out += ["root: the sheet %s has no box" % n for n in sheets if n not in at]

    def at_y(name, side, y):
        x, _, w, _ = at[name]
        return (x if side == "l" else x + w, y)

    def mid(name, side, f=0.5):
        x, y, w, h = at[name]
        return {"l": (x, y + f * h), "r": (x + w, y + f * h), "t": (x + f * w, y), "b": (x + f * w, y + h)}[side]
    for name in ("receiver_1", "receiver_2"):
        y = mid(name, "l")[1]
        path(root, [at_y("head", "r", y), mid(name, "l")])
        path(root, [mid(name, "r"), at_y("fpga", "l", y)])
    y = mid("clock", "l")[1]
    path(root, [at_y("head", "r", y), mid("clock", "l")], CLK)
    path(root, [mid("clock", "r"), at_y("fpga", "l", y)], CLK)
    path(root, [mid("clock", "t"), mid("receiver_1", "b")], CLK)
    path(root, [mid("clock", "b"), mid("receiver_2", "t")], CLK)
    a, b = mid("fpga", "t", 0.4), mid("head", "t", 0.6)
    path(root, [a, (a[0], a[1] - 10.16), (b[0], a[1] - 10.16), b], CT, both=True)
    root.text(b[0] + 4, a[1] - 11.4, "sweep, attenuators, switches, and the answers", size=1.5, color=CT)
    for name, color, both, what in (("ethernet", DATA, False, "the Pi"), ("usb", CT, True, "a PC"), ("navigation", CT, True, "GNSS,")):
        y = mid(name, "l")[1]
        if name == "navigation":
            path(root, [mid(name, "l"), at_y("fpga", "r", y)], color, both=both)
            path(root, [(383.54, y), mid(name, "r")], color)
            root.text(385.5, y + 3.4, "autopilot", size=1.5, color=color)
        else:
            path(root, [at_y("fpga", "r", y), mid(name, "l")], color, both=both)
            path(root, [mid(name, "r"), (383.54, y)], color, both=both)
        root.text(385.5, y + 0.6, what, size=1.5, color=color)
    path(root, [mid("battery", "t", 0.3), mid("head", "b", 0.3)], PW)
    root.text(mid("battery", "t", 0.3)[0] + 2.5, YB - 8.5, "6 V, and the battery itself", size=1.5, color=PW)
    path(root, [mid("battery", "r"), mid("supplies", "l")], PW)
    path(root, [mid("supplies", "r"), mid("fpga_supply", "l")], PW)
    path(root, [mid("fpga_supply", "t"), mid("fpga", "b")], PW)
    a, b = mid("supplies", "b", 0.8), mid("monitor", "b", 0.55)
    path(root, [a, (a[0], a[1] + 7.62), (b[0], a[1] + 7.62), b], PW)
    root.text(a[0] + 3, a[1] + 6.4, "seven rails, to be read", size=1.5, color=PW)
    a, b = mid("monitor", "t", 0.2), mid("fpga", "r", 0.93)
    return out + sch.done()
