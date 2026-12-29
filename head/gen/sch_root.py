#!/usr/bin/env python3
"""The root sheet: the board's block diagram, and the way to every other sheet. Global labels join the sheets: the lines here are
drawings, not wires."""
import sch
import sch_guide as GD
import sch_numbers as N
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
RF, DC, CT = (170, 40, 30), (20, 95, 190), (110, 110, 110)
#        name            x      y      w      h     heading
BOXES = (("guide", 325.12, 119.38, 71.12, 33.02, "Read this first"),
         ("synthesizer", 25.4, 60.96, 71.12, 50.8, "Clock and synthesizer"),
         ("oscillator", 121.92, 60.96, 71.12, 50.8, "Buffer and splitters"),
         ("transmitter", 218.44, 60.96, 81.28, 50.8, "Transmitter"),
         ("calibration", 218.44, 127.0, 81.28, 30.48, "Calibration path"),
         ("receiver_1", 218.44, 172.72, 81.28, 30.48, "Receiver 1"),
         ("receiver_2", 218.44, 213.36, 81.28, 30.48, "Receiver 2"),
         ("baseband_1", 121.92, 172.72, 71.12, 30.48, "Receiver 1, baseband"),
         ("baseband_2", 121.92, 213.36, 71.12, 30.48, "Receiver 2, baseband"),
         ("connector", 25.4, 172.72, 71.12, 45.72, "Connector and housekeeping"),
         ("power", 25.4, 231.14, 71.12, 33.02, "Supplies"))


def path(root, pts, color=RF, width=0.5, head=True):
    for a, b in zip(pts, pts[1:]):
        root.line(*a, *b, width=width, color=color)
    if head:
        (x0, y0), (x1, y1) = pts[-2:]
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        root.shape([(x1, y1), (x1 - 2.6 * dx + 1.1 * dy, y1 - 2.6 * dy + 1.1 * dx), (x1 - 2.6 * dx - 1.1 * dy, y1 - 2.6 * dy - 1.1 * dx)],
                   width=0.1, color=color, fill=color)


def jack(root, x, y, name):
    root.circle(x + 1.6, y, 1.6, width=0.4, color=RF, fill=(255, 255, 255))
    root.circle(x + 1.6, y, 0.3, width=0.6, color=RF)
    root.text(x + 5.0, y, name, size=3.0, bold=True, color=RF)


def draw(root, c, sheets, pages):
    sch.begin(root, c, "root")
    title(20.32, 20.32, "DroneSAR-C: the radar's microwave half, 5655 to 5920 MHz", size=3.0)
    text(20.32, 28.0, "Nine hundred sweeps a second, a millisecond each, go out of the H or the V antenna, and two receivers multiply what comes back by the same sweep. An echo comes out as a tone: "
         "1.8 kHz for every metre.", size=1.8)
    text(20.32, 33.5, "Red carries microwaves, blue the echoes as tones, grey control (the transmitter and the calibration path have theirs too). Every box is a sheet.", size=1.8)
    out = []
    at = {}
    for name, x, y, w, h, head in BOXES:
        root.sheet(x, y, w, h, name, name + ".kicad_sch", pages[name])
        at[name] = (x, y, w, h)
        root.text(x + G, y + 5.08, head, size=2.0, bold=True)
        size = 1.9
        lines = GD.fit(sheets[name].says, w - 2 * G, size)
        for k, line in enumerate(lines):
            root.text(x + G, y + 10.16 + GD.pitch(size) * k, line, size=size)
        if 10.16 + GD.pitch(size) * (len(lines) - 1) > h - 1.0:
            out.append("root: the words in the box %s run out of it" % name)
    for name in sheets:                                    # a sheet with no box of its own (the loose parts)
        if name not in at:
            root.sheet(320.04, 246.38, 60.96, 15.24, name, name + ".kicad_sch", pages[name])

    def mid(name, side, f=0.5):
        x, y, w, h = at[name]
        return {"l": (x, y + f * h), "r": (x + w, y + f * h), "t": (x + f * w, y), "b": (x + f * w, y + h)}[side]
    f = 0.62
    path(root, [mid("synthesizer", "r", f), mid("oscillator", "l", f)])
    path(root, [mid("oscillator", "r", f), mid("transmitter", "l", f)])
    for name, level in (("synthesizer", N.VCO), ("oscillator", N.SPLIT)):         # what is on the way, in the boxes' green
        p = mid(name, "r", f)
        root.note(p[0] + 4.0, p[1] - 7.62, "%+.0f dBm" % level, size=1.5, color=sch.SIG)
    for name, words in (("receiver_1", "I and Q: %s for 300 m" % N.tone(300)),):
        p = mid(name, "l", 0.62)
        root.text(p[0] - 22.0, p[1] + 3.81, "tones", size=1.5, color=DC)
    a, b = mid("oscillator", "b", 0.38), mid("synthesizer", "b", 0.7)
    path(root, [a, (a[0], a[1] + 7.62), (b[0], a[1] + 7.62), b])
    root.text(b[0] + 3, a[1] + 6.4, "a sample back, to lock it", size=1.5, color=RF)
    xm = 205.74                                            # the mixers' oscillator, down between the columns
    a = mid("oscillator", "b", 0.8)
    for r in ("receiver_1", "receiver_2"):
        p = mid(r, "l", 0.25)
        path(root, [a, (a[0], a[1] + 40.64), (xm, a[1] + 40.64), (xm, p[1]), p])
    root.text(a[0] - 2, a[1] + 38.9, "the sweep, to both mixers", size=1.5, color=RF, justify="right")
    path(root, [mid("transmitter", "b", 0.5), mid("calibration", "t", 0.5)])
    for name, fr, y in (("TX H", "transmitter", 0.35), ("TX V", "transmitter", 0.75)):
        p = mid(fr, "r", y)
        path(root, [p, (330.2, p[1])])
        jack(root, 330.2, p[1], name)
    for r, name in (("receiver_1", "RX 1"), ("receiver_2", "RX 2")):
        p = mid(r, "r", 0.62)
        path(root, [(330.2, p[1]), p])
        jack(root, 330.2, p[1], name)
    p = mid("calibration", "r", 0.5)
    for k, r in enumerate(("receiver_1", "receiver_2")):
        q = mid(r, "r", 0.25)
        xk = 307.34 + 5.08 * k
        path(root, [(p[0], p[1] + 2.54 * k), (xk, p[1] + 2.54 * k), (xk, q[1]), q])
    for k in (1, 2):
        path(root, [mid("receiver_%d" % k, "l", 0.62), mid("baseband_%d" % k, "r", 0.62)], DC)
    p = mid("baseband_1", "l", 0.62)
    path(root, [p, (at["connector"][0] + 71.12, p[1])], DC)
    q = mid("baseband_2", "l", 0.62)
    path(root, [q, (109.22, q[1]), (109.22, 210.82), (96.52, 210.82)], DC)
    s = mid("connector", "t", 0.4)
    path(root, [s, (s[0], at["synthesizer"][1] + 50.8)], CT)
    root.text(s[0] + 2, 146.0, "ramp trigger, serial lines", size=1.5, color=CT)
    return out + sch.done()
