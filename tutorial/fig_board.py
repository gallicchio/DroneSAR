#!/usr/bin/env python3
"""The head's board, picture by picture: python3 tutorial/fig_board.py [tour ...]  -> docs/images/board/, and the same as SVG in docs/slides/.
The copper drawn is the board's own (tutorial/board_shapes.py reads it from the KiCad file), in the colours of the circuit's diagram."""
import json
import os
import sys

import numpy as np
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path

import diagram as G
import draw as D
import radar as R
from diagram import BITS, CLOCK, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

ROOT = os.path.dirname(R.HERE)
OUT = os.path.join(ROOT, "docs", "images", "board")
SHAPES = os.path.join(R.BUILD, "head_shapes.json")
BW, BH = 100.0, 58.0                                    # mm, head/gen/place.py
COPPER, BASE, EDGE = "#c9cfd5", "#eef3ef", "#8d9a93"


def shapes():
    if not os.path.exists(SHAPES):
        raise SystemExit("run first: $EM tutorial/board_shapes.py")
    return json.load(open(SHAPES))


class Frame:
    """Board millimetres (y down) to the picture's units."""

    def __init__(self, ax, x0, ytop, s):
        self.ax, self.x0, self.ytop, self.s = ax, x0, ytop, s

    def xy(self, x, y):
        return self.x0 + self.s * x, self.ytop - self.s * y

    def poly(self, polys, colour, z=2, alpha=1.0, edge="none", lw=0):
        verts, codes = [], []
        for rings in polys:
            for r in rings:
                p = [self.xy(x, y) for x, y in r]
                verts += p
                codes += [Path.MOVETO] + [Path.LINETO] * (len(p) - 2) + [Path.CLOSEPOLY]
        if verts:
            return self.ax.add_patch(PathPatch(Path(verts, codes), fc=colour, ec=edge, lw=lw, alpha=alpha, zorder=z))

    def box(self, b, pad=0.0, **kw):
        (xa, ya), (xb, yb) = self.xy(b[0] - pad, b[3] + pad), self.xy(b[2] + pad, b[1] - pad)
        kw.setdefault("zorder", 4)
        self.ax.add_patch(Rectangle((xa, ya), xb - xa, yb - ya, **kw))

    def text(self, x, y, s, **kw):
        kw.setdefault("zorder", 8), kw.setdefault("ha", "center"), kw.setdefault("va", "center"), kw.setdefault("fontsize", 8.6)
        return self.ax.text(*self.xy(x, y), s, **kw)


def board(F, S, refs=False, back=True):
    """The top copper by what it carries; the echoes' pairs on the inner layers and the calibration line on the back shown through."""
    ax = F.ax
    (xa, ya), (xb, yb) = F.xy(0, BH), F.xy(BW, 0)
    ax.add_patch(FancyBboxPatch((xa, ya), xb - xa, yb - ya, boxstyle="round,pad=0,rounding_size=%.2f" % (1.5 * F.s), fc=BASE, ec=EDGE, lw=1.4, zorder=1))
    cu = S["copper"]
    for k in ("F.Cu other", "F.Cu supply"):
        F.poly(cu.get(k, []), COPPER, z=2)
    if back:
        for k, c in (("In2.Cu tone", TONE), ("In3.Cu tone", TONE), ("B.Cu cal", SWEEP), ("B.Cu sweep", SWEEP), ("In2.Cu clock", CLOCK)):
            F.poly(cu.get(k, []), c, z=2.5, alpha=0.38)
    for k, c in (("F.Cu loop", "#7fb2ee"), ("F.Cu cal", SWEEP), ("F.Cu sweep", SWEEP), ("F.Cu echo", ECHO), ("F.Cu tone", TONE), ("F.Cu clock", CLOCK)):
        F.poly(cu.get(k, []), c, z=3)
    if refs:
        for r, p in S["parts"].items():
            b = p["box"]
            if r[0] in "UJYT" or r[:2] in ("FL", "SH"):
                F.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r, fontsize=6, color="k")


def chip(F, S, ref, pad=0.15, **kw):
    b = S["parts"][ref]["box"]
    kw.setdefault("fc", "white"), kw.setdefault("ec", "#3b4248"), kw.setdefault("lw", 1.0)
    F.box(b, pad=-pad, **kw)
    return b


FRAMES = dict(SH1="FRAME 1 \u00b7 TRANSMITTER", SH2="FRAME 2 \u00b7 SYNTHESIZER", SH3="FRAME 3 \u00b7 TWO RECEIVERS")


def frames(F, S, where, size=7.6):
    """The three shield frames as broken lines, each with its name set into its border: where[ref] = (mm along the border, 1 for the north border or 3 for the south)."""
    for r, (xc, side) in where.items():
        b = S["parts"][r]["box"]
        (xa, ya), (xb, yb) = F.xy(b[0], b[3]), F.xy(b[2], b[1])
        F.ax.add_patch(FancyBboxPatch((xa, ya), xb - xa, yb - ya, boxstyle="round,pad=0,rounding_size=0.8", fc="none", ec="#50585f", lw=1.5, ls=(0, (5, 3)), zorder=5))
        F.text(xc, b[side], FRAMES[r], fontsize=size, color="#50585f", weight="semibold", bbox=dict(fc=BASE, ec="none", pad=1.6), zorder=6)


def label(F, x, y, s, **kw):
    """A word on the board, with a rim of the board's colour so that copper under it does not eat it."""
    import matplotlib.patheffects as pe
    kw.setdefault("color", INK)
    tx = F.text(x, y, s, **kw)
    tx.set_path_effects([pe.withStroke(linewidth=2.6, foreground=BASE)])
    return tx


def badge(ax, x, y, n, r=1.75, colour=INK):
    ax.add_patch(plt.Circle((x, y), r, fc=colour, ec="white", lw=1.4, zorder=9))
    ax.text(x, y - 0.05, str(n), fontsize=10.5, weight="semibold", color="white", ha="center", va="center", zorder=10)


CHIPS = ("U1", "U2", "U3", "U4", "U11", "U12", "U13", "U14", "U21", "U22", "U23", "U24", "U31", "U32", "U33", "U34", "U41", "U42", "U43", "U44", "U45", "U46", "U6", "U7", "U53", "U51", "U52", "U15",
         "FL1", "FL2", "FL20", "FL30", "T20", "T21", "T30", "T31", "Y1")
NAMES = [("U13", "H/V switch", 4.2, 0, "left"), ("FL2", "low-pass", 2.6, 0, "left"), ("U12", "power amp", 0, 3.6, "center"), ("U11", "attenuator", 0, 3.7, "center"),
         ("U2", "oscillator", 0, -3.8, "center"), ("U3", "op amp", 3.6, -3.2, "center"), ("U1", "synthesizer", 0, 4.0, "center"), ("U4", "buffer", -4.6, 0, "center"), ("Y1", "50 MHz clock", 0, -2.8, "center"),
         ("U22", "I/Q mixer", 0, -3.5, "center"), ("U21", "low-noise amp", 0.4, -2.6, "center"), ("U32", "I/Q mixer", 0, 3.6, "center"), ("U31", "low-noise amp", 0.4, 2.7, "center"),
         ("U23", "gain, filters", -1.0, -3.6, "center"), ("U42", "regulators, one for each block", -9.0, -5.0, "center")]


def tour(refs=False):
    """The whole board with the signal's way coloured as in the circuit's diagram, and the reasons for where things stand."""
    S = shapes()
    P = S["parts"]
    fig, ax = G.canvas()
    F = Frame(ax, 3.2, 79.5, 1.045)
    board(F, S, refs=refs)
    if refs:
        return G.save(fig, "tour_refs", R.BUILD, vector=False)
    for r in CHIPS:
        chip(F, S, r)
    frames(F, S, dict(SH1=(20.0, 1), SH2=(53.1, 1), SH3=(80.0, 1)))
    label(F, 6.7, 2.4, "H", ha="right", fontsize=10, weight="semibold"), label(F, 33.0, 2.4, "V", ha="left", fontsize=10, weight="semibold")
    label(F, 19.9, 6.2, "to the transmit panel")
    label(F, 96.7, 4.2, "from the\nreceive\npanel", linespacing=1.15)
    label(F, 23.0, 36.2, "regulators, one for each block", color=SOFT)
    F.text(66.0, 59.6, "header to the digitizer, on the back: echoes and clock out, supplies and control in", va="center", color=SOFT)
    label(F, 60.6, 36.4, "clock", color=CLOCK, ha="left")
    marks = [(19.9, 2.9), (41.5, 11.9), (75.6, 20.8), (39.45, 26.5), (95.2, 45.6), (8.0, 47.5), (33.0, 19.1)]
    for n, (x, y) in enumerate(marks, 1):
        badge(ax, *F.xy(x, y), n)
    words = [("Strong and weak on different edges", "100 mW leaves at the north-west corner; a tenth of\na picowatt comes in on the east edge, 70 mm away."),
             ("The sweep is made in the middle", "and split before the attenuator and the amplifier:\nthe mixers' reference hardly sees them switch."),
             ("Two receivers: one drawing, laid twice", "18 mm apart. What differs is the scene, once a\nfixed 25 degrees is calibrated out."),
             ("Three frames, each too small to ring", "Their first resonances are at 7.0 and 7.9 GHz,\nover the sweep's 5.92. Lines pass under notches."),
             ("The tones leave as balanced pairs", "on two inner layers, ground beside them, under the\nreceivers' frame to the one connector."),
             ("Supplies and logic stay south", "A quiet regulator for each block; each supply is an\narea, not a track. Heat leaves through the back."),
             ("A sample of the transmitter for both receivers", "83 mm on the back, switched at 500 kHz: it measures\nevery gain and phase between there and the samples.")]
    x0, y = 113.5, 79.6
    for n, (head, body) in enumerate(words, 1):
        badge(ax, x0, y - 1.3, n)
        ax.text(x0 + 3.2, y - 1.25, head, fontsize=11, weight="semibold", va="center")
        ax.text(x0 + 3.2, y - 3.6, body, fontsize=9.3, color=SOFT, va="top", linespacing=1.3)
        y -= 9.35
    G.key(ax, 3.4, 11.4, [(SWEEP, "the sweep", False), (ECHO, "its echoes", False), (TONE, "their difference, I and Q", False), (CLOCK, "the clock", False)], gap=2.6)
    ax.text(3.4, 7.4, "Pale: on an inner layer or on the back. Grey: supplies and control. White: the chips. Ground, which fills the rest of all six layers, is not drawn.", fontsize=9.3, color=SOFT, va="center")
    ax.text(3.4, 87.0, "The board is the block diagram bent once round: out at the north-west, back in at the east", fontsize=15, weight="semibold", va="center")
    ax.text(3.4, 83.2, "DroneSAR-C, 100 \u00d7 58 mm, six layers, seen from the top. The copper is drawn from the board's own file.", fontsize=11, color=SOFT, va="center")
    ax.text(158.4, 1.6, "DroneSAR \u00b7 as laid out; nothing is built yet", fontsize=8.5, color="#9a9a9a", ha="right", va="bottom")
    G.save(fig, "tour", OUT)


PATH = [  # words, mm east, mm south, how it is set, colour
    ("H/V switch", 15.5, 15.7, "right", INK), ("low-pass", 16.5, 20.1, "right", INK), ("power amp", 21.2, 26.5, "right", INK), ("attenuator", 29.0, 31.4, "right", INK),
    ("oscillator", 45.6, 8.6, "center", INK), ("op amp", 53.1, 8.6, "center", INK), ("synthesizer", 57.2, 23.2, "center", INK), ("buffer", 44.2, 22.4, "right", INK),
    ("50 MHz clock", 58.0, 36.2, "left", CLOCK), ("I/Q mixer", 72.0, 8.3, "center", INK), ("low-noise amp", 85.6, 13.9, "center", INK), ("filter", 91.0, 9.8, "center", INK),
    ("gain, filters", 86.6, 2.5, "center", INK), ("5 V for the amplifier", 14.5, 36.8, "center", SOFT), ("5 V for the receivers", 32.0, 36.8, "center", SOFT), ("9 V for the loop", 25.0, 47.8, "left", SOFT),
    ("test jacks:\nI and Q", 95.9, 46.2, "center", SOFT), ("test jacks:\nsweep, clock", 44.3, 41.0, "center", SOFT), ("header to the digitizer, on the back", 66.0, 57.0, "center", SOFT),
    ("receiver\n1", 99.3, 6.3, "right", INK), ("receiver\n2", 99.3, 36.2, "right", INK), ("H", 6.7, 2.4, "right", INK), ("V", 33.0, 2.4, "left", INK), ("to the transmit panel", 19.9, 5.0, "center", INK),
    ("calibration\nswitch", 97.0, 24.6, "center", SOFT)]


FRAME_AT = dict(SH1=(8.5, 3), SH2=(58.6, 3), SH3=(80.0, 3))      # where each frame's name stands on the large board: here and in the film `journey`
letters = lambda s: 7.6 if s.startswith("cal") else 9.6 if len(s) > 1 else 11      # noqa: E731


def path():
    """The board alone, as large as the page allows, with every block of the circuit's diagram named where it stands."""
    S = shapes()
    fig, ax = G.canvas()
    F = Frame(ax, 14.0, 81.6, 1.30)
    board(F, S)
    for r in CHIPS:
        chip(F, S, r)
    frames(F, S, FRAME_AT, size=8.2)
    for s, x, y, ha, colour in PATH:
        label(F, x, y, s, ha=ha, color=colour, fontsize=letters(s), weight="regular" if len(s) > 1 else "semibold", linespacing=1.15)
    for s, y in (("H", 11.5), ("V", 29.5)):               # the receive jacks, named outside the board as the transmit jacks are named beside theirs
        F.text(101.6, y, s, fontsize=11, weight="semibold", ha="left", va="center")
    F.text(104.6, 20.5, "from the receive panel", fontsize=9.6, rotation=90, ha="center", va="center")
    G.key(ax, 14.2, 3.0, [(SWEEP, "the sweep", False), (ECHO, "its echoes", False), (TONE, "their difference, I and Q", False), (CLOCK, "the clock", False)], gap=2.6)
    ax.text(144.0, 3.0, "pale: inner layer or back; grey: supplies, control; ground not drawn", fontsize=8.8, color=SOFT, va="center", ha="right")
    ax.text(14.2, 86.2, "Every block of the diagram, where it stands on the board", fontsize=15, weight="semibold", va="center")
    ax.text(144.0, 86.2, "DroneSAR-C, 100 \u00d7 58 mm, from its own file", fontsize=11, color=SOFT, va="center", ha="right")
    G.save(fig, "path", OUT)


def five():
    """The hinge between the tutorials: what the method asks, which block answers, where it stands. Five small boards, each with one thing in colour."""
    import circuit_numbers as N
    S = shapes()
    lp = N.loop_numbers()
    v = N.levels_of()
    cut = -20 * np.log10(N.baseband([N.PER_NS * N.TAU * 1e9])[0][0])
    fig, ax = G.canvas()
    ax.text(5.0, 85.6, "Five things the method asks, the block that answers each, and where it stands on the board", fontsize=14.6, weight="semibold", va="center")
    ax.text(5.0, 80.9, "Read each column downward: the first tutorial's need, the second's circuit, the third's copper. Grey is the rest of the board.", fontsize=10.2, color=SOFT, va="center")
    cu = S["copper"]
    box = {r: S["parts"][r]["box"] for r in ("SH1", "SH2", "SH3")}
    whole = (0, 0, BW, BH)
    north, east = (0, 0, 40, 8.2), (93.0, 0, BW, 40)
    cols = [
        ("A sweep that is a\nstraight line in time", "an oscillator in a loop,\nheld to the clock", "%.2f kHz rms of 265,000" % lp["rms"], "In the middle, under a shield\nof its own, the clock close by",
         [("F.Cu loop", SWEEP, box["SH2"]), ("F.Cu sweep", SWEEP, box["SH2"]), ("F.Cu clock", CLOCK, whole)], ["SH2"]),
        ("Echoes that stand\nover the noise", "an amplifier out,\na quieter one in", "0.6 W at most; %.1f dB of noise" % v["nf"], "The amplifier west, a plate behind it;\neach receiver's 12 mm from its jack",
         [("F.Cu sweep", SWEEP, box["SH1"]), ("F.Cu echo", ECHO, whole)], ["SH1"]),
        ("A tone for\neach distance", "two I/Q mixers, fed by\nthe sweep being sent", "%.0f Hz for each nanosecond" % N.PER_NS, "One drawing, laid twice;\nthe tones leave on inner layers",
         [("F.Cu sweep", SWEEP, box["SH3"]), ("F.Cu tone", TONE, whole), ("In2.Cu tone", TONE, whole), ("In3.Cu tone", TONE, whole)], ["SH3"]),
        ("To listen\nwhile it sends", "two antennas, and filters\nthat sort by pitch", "%.0f dB off the leakage" % cut, "Strong and weak on different\nedges, 70 mm apart, three shields",
         [("F.Cu sweep", SWEEP, north), ("F.Cu echo", ECHO, east)], ["SH1", "SH2", "SH3"]),
        ("A phase to compare\nfrom sweep to sweep", "one clock for the sweep,\nthe samples and the time", "%s ticks from sweep to sweep" % format(int(round(R.PRI * 50e6)), ","), "The clock on the synthesizer's board;\na copy goes down the connector",
         [("F.Cu clock", CLOCK, whole), ("In2.Cu clock", CLOCK, whole)], []),
    ]
    w, s = 28.4, 0.278
    for i, (need, block, number, where, show, frames_) in enumerate(cols):
        x0 = 5.0 + i * 30.6
        cx = x0 + w / 2
        G.badge = badge
        badge(ax, x0 + 2.0, 71.6, i + 1)
        ax.text(x0 + 5.0, 71.6, need, fontsize=11.2, weight="semibold", va="center", linespacing=1.2)
        ax.add_patch(FancyBboxPatch((x0, 47.5), w, 14.5, boxstyle="round,pad=0,rounding_size=1.2", fc="white", ec=BITS, lw=1.4, zorder=3))
        ax.text(cx, 57.0, block, fontsize=9.8, ha="center", va="center", linespacing=1.25, zorder=4)
        ax.text(cx, 50.4, number, fontsize=9.0, ha="center", va="center", color=SOFT, zorder=4)
        G.wire(ax, [(cx, 66.2), (cx, 62.0)], BITS, lw=1.8)
        G.wire(ax, [(cx, 47.5), (cx, 43.6)], BITS, lw=1.8)
        F = Frame(ax, x0 + (w - BW * s) / 2, 42.4, s)
        (xa, ya), (xb, yb) = F.xy(0, BH), F.xy(BW, 0)
        ax.add_patch(FancyBboxPatch((xa, ya), xb - xa, yb - ya, boxstyle="round,pad=0,rounding_size=0.45", fc=BASE, ec=EDGE, lw=1.0, zorder=1))
        for k in cu:
            if k.startswith("F.Cu"):
                F.poly(cu[k], "#d3d8dd", z=2)
        for k, colour, (bx0, by0, bx1, by1) in show:
            pt = F.poly(cu.get(k, []), colour, z=3)
            if pt is not None:
                (ca, cb), (cc, cd) = F.xy(bx0, by1), F.xy(bx1, by0)
                pt.set_clip_path(Rectangle((ca, cb), cc - ca, cd - cb, transform=ax.transData))
        for r in frames_:
            b = box[r]
            (fa, fb), (fc_, fd) = F.xy(b[0], b[3]), F.xy(b[2], b[1])
            ax.add_patch(Rectangle((fa, fb), fc_ - fa, fd - fb, fc="none", ec="#50585f", lw=1.2, ls=(0, (4, 2.4)), zorder=5))
        ax.text(cx, 20.2, where, fontsize=9.4, ha="center", va="center", linespacing=1.3)
    for y, word in ((71.6, "the method"), (54.8, "the circuit"), (34.0, "the board")):
        ax.text(158.2, y, word, fontsize=9.6, color=SOFT, rotation=90, ha="center", va="center")
    G.key(ax, 5.2, 9.5, [(SWEEP, "the sweep", False), (ECHO, "its echoes", False), (TONE, "their difference, I and Q", False), (CLOCK, "the clock", False)], gap=2.6)
    ax.text(155.0, 9.5, "broken lines: the shield frames", fontsize=8.8, color=SOFT, va="center", ha="right")
    ax.text(155.0, 3.6, "DroneSAR \u00b7 computed, not measured", fontsize=8.5, color="#9a9a9a", ha="right", va="center")
    G.save(fig, "five", OUT)


ALL = dict(tour=tour, path=path, five=five)

if __name__ == "__main__":
    if "refs" in sys.argv:
        tour(refs=True)
    else:
        for n in sys.argv[1:] or ALL:
            ALL[n]()
