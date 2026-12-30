#!/usr/bin/env python3
"""The head's RF copper as laid, stretch by stretch, solved in 3D (openEMS, through sim/field/fieldmodel.py). COMPUTED, NOT MEASURED.
docs/reviews/2026-12-28-field.md has what each stretch showed.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY sim/field/stretches.py list                     the windows, their ports, cells, which runs there are
    $PY sim/field/stretches.py run NAME PORT [dry]      one run: this port driven (5 to 30 minutes; EM_THREADS sets the threads)
    $PY sim/field/stretches.py show NAME                the S-parameters of what is solved, in the band

A chip is not a field problem: at each of its RF pins stands a 50 ohm port from the pad's inner end to the paddle (fieldmodel.py), and
the data sheet's figures join the pieces afterwards (cascade.py). A filter's end land has its port straight down to the plane under it.
The jacks are solved apart: north of YC the transmit window has a plain 50 ohm line where the launch is.

EM_BOARD names the board file (a frozen copy while the board is being worked on); its hash goes into every result.
"""
import copy
import hashlib
import json
import os
import re
import sys

import numpy as np
from shapely.geometry import Point, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fieldmodel as FM                                                    # noqa: E402  (sets the paths)
import board_geom                                                       # noqa: E402
import em3d                                                             # noqa: E402
import stack                                                            # noqa: E402

ROOT = FM.ROOT
PCB = os.environ.get("EM_BOARD") or os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
board_geom.CACHE = os.path.join(FM.TMP, "em_lib")                       # the library's cache of the board, beside the other scratch files
THREADS = int(os.environ.get("EM_THREADS", "6"))
# a wire-wound 18 nH choke (LQW15AN18NJ00D) above its resonance, 4.5 GHz by the distributors' listings (head/docs/GATES.md, gate 28): the
# coil with the capacitance across it that puts the resonance there. 990 ohm of capacitor at 5.8 GHz.
CHOKE = (18e-9, 1 / ((2 * np.pi * 4.5e9) ** 2 * 18e-9))
C_DIODE = 0.15e-12                                                      # SP3522-01ETG, typical at 3 GHz; its sheet gives no maximum


def values(pcb):
    """{ref: (kind, value)} of the two-ended parts, from the board file's Value fields (after BenchRF's sim/field/windows.py)."""
    out = {}
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"(.*?)\n\t\)', open(pcb).read(), re.S):
        r, v = re.search(r'"Reference" "([^"]+)"', m.group(2)), re.search(r'"Value" "([^"]+)"', m.group(2))
        if not r or not v:
            continue
        r, v = r.group(1), v.group(1).split()[0]
        if re.match(r"R\d", r):
            q = re.match(r"([\d.]+)([RkM]?)(\d*)$", v)
            if q:
                out[r] = ("S" if "0805" in m.group(1) else "R", float(q.group(1) + ("." + q.group(3) if q.group(3) else "")) * {"R": 1, "k": 1e3, "M": 1e6, "": 1}[q.group(2)])
        elif re.match(r"C\d", r):
            q = re.match(r"([\d.]+)([pnu])(\d*)$", v)
            if q and "0402" in m.group(1):
                out[r] = ("C", float(q.group(1) + ("." + q.group(3) if q.group(3) else "")) * {"p": 1e-12, "n": 1e-9, "u": 1e-6}[q.group(2)])
        elif re.match(r"D\d", r) and v.startswith("SP3522"):
            out[r] = ("D", C_DIODE)
        elif re.match(r"L\d", r) and v == "18n":
            out[r] = ("L", CHOKE)
    return out


_B = {}


def board():
    if PCB not in _B:
        B = board_geom.Board(PCB)
        _B[PCB] = (B, values(PCB), hashlib.sha1(open(PCB, "rb").read()).hexdigest()[:8])
    return _B[PCB]


def edit(B):
    N = copy.copy(B)
    N.items = {k: list(v) for k, v in B.items.items()}
    return N


def plain_line(B, nets_x, yc, north=True):
    """What is north of yc (the jacks, their launches) becomes plain 50 ohm line on these nets at these x, with ground beside and under it
    and a fence of vias: the launch is solved apart (BenchRF), and a line port wants a plain line to stand on."""
    N = edit(B)
    it = N.items
    w, gap = stack.LINE_W, stack.LINE_W / 2 + stack.LINE_GAP
    keep = box(-50, yc, 200, 200)
    far = -60.0
    it["fills"] = [(l, n, q) for l, n, g in it["fills"] for q in em3d.polys(g.intersection(keep))]
    slots = unary_union([box(x - gap, far, x + gap, yc + 0.001) for x in nets_x.values()])
    it["fills"] += [("F.Cu", "GND", q) for q in em3d.polys(box(-50, far, 200, yc + 0.001).difference(slots))]
    it["fills"] += [(l, "GND", box(-50, far, 200, yc + 0.001)) for l in ("In1.Cu", "In2.Cu")]
    ends = {n: max(max(t[3], t[5]) for t in it["tracks"] if t[1] == n) for n in nets_x}
    it["tracks"] = [t for t in it["tracks"] if t[1] not in nets_x and max(t[3], t[5]) >= yc]
    it["tracks"] += [("F.Cu", n, x, ends[n], x, far, w) for n, x in nets_x.items()]
    it["pads"] = [p for p in it["pads"] if p[4].bounds[3] > yc]
    it["vias"] = [v for v in it["vias"] if v[1] >= yc]
    for x in nets_x.values():
        it["vias"] += [(x + s * 0.85, float(y), 0.45, 0.25, "GND", ("F.Cu", "B.Cu")) for y in np.arange(yc - 0.4, yc - 9, -0.8) for s in (-1, 1)]
    return N


def plain_line_east(B, nets_y, xc):
    """The same on the east edge: east of xc these nets are plain 50 ohm line at these y. Their own tracks stay; the new line begins 0.5 mm before xc."""
    N = edit(B)
    it = N.items
    w, gap = stack.LINE_W, stack.LINE_W / 2 + stack.LINE_GAP
    keep = box(-50, -50, xc, 200)
    far = 160.0
    it["fills"] = [(l, n, q) for l, n, g in it["fills"] for q in em3d.polys(g.intersection(keep))]
    slots = unary_union([box(xc - 0.001, y - gap, far, y + gap) for y in nets_y.values()])
    it["fills"] += [("F.Cu", "GND", q) for q in em3d.polys(box(xc - 0.001, -50, far, 200).difference(slots))]
    it["fills"] += [(l, "GND", box(xc - 0.001, -50, far, 200)) for l in ("In1.Cu", "In2.Cu")]
    it["tracks"] = [t for t in it["tracks"] if min(t[2], t[4]) <= xc] + [("F.Cu", n, xc - 0.5, y, far, y, w) for n, y in nets_y.items()]
    it["pads"] = [p for p in it["pads"] if p[4].bounds[0] < xc]
    it["vias"] = [v for v in it["vias"] if v[0] <= xc]
    for y in nets_y.values():
        it["vias"] += [(float(x), y + s * 0.85, 0.45, 0.25, "GND", ("F.Cu", "B.Cu")) for x in np.arange(xc + 0.4, xc + 9, 0.8) for s in (-1, 1)]
    return N


def stitched(B, points):
    """Ground vias more, from the top to the bottom, at these places (each must stand on ground or on bare board)."""
    N = edit(B)
    N.items["vias"] = list(N.items["vias"]) + [(float(x), float(y), 0.45, 0.25, "GND", ("F.Cu", "B.Cu")) for x, y in points]
    return N


def opened(B, boxes, layer="In1.Cu"):
    """What if: this layer's ground is open in these boxes (x0, y0, x1, y1), and no ground via stands in them."""
    N = edit(B)
    hole = unary_union([box(*q) for q in boxes])
    N.items["fills"] = [(l, n, q) for l, n, g in N.items["fills"] for q in (em3d.polys(g.difference(hole)) if l == layer and n == "GND" else [g])]
    gone = [v[:2] for v in N.items["vias"] if v[4] == "GND" and hole.buffer(0.22).contains(Point(v[0], v[1]))]
    N.items["vias"] = [v for v in N.items["vias"] if v[:2] not in gone]
    if gone:
        print("ground vias taken out of the opening:", gone)
    return N


def pad_edges(B, ref, nums):
    """The four edges of these pads, as fieldmodel.Window.edges wants them."""
    ex, ey = [], []
    for p in B.footprint(ref):
        if p["num"] in nums and p["layers"]:
            a, b, c, d = p["shape"].bounds
            ex += [(a, 1), (c, -1)]
            ey += [(b, 1), (d, -1)]
    return ex, ey


# ---- the windows -------------------------------------------------------------------------------------------------------------------
DUMP = [5.65e9, 5.8e9, 5.925e9]     # where the field between the top copper and In1 is kept, for pictures
YC = 4.6            # north of this the transmit windows have plain line: the launch's taper ends at 4.50 and In1's opening under R1303 and R1304 begins at 4.72
TX_PORTS = {1: ("pad", "U12", "13"), 2: ("plane", "FL2", "1", (18.65, 21.40)), 3: ("plane", "FL2", "3", (18.65, 18.80)), 4: ("pad", "U13", "22"),
            5: ("pad", "U13", "14"), 6: ("pad", "U13", "11"), 7: ("line", "ANT_H", "y0"), 8: ("line", "ANT_V", "y0"), 9: ("pad", "U13", "8"),
            10: ("pad", "U13", "5")}
TX_NAMES = {1: "amplifier's output pin", 2: "filter's input land", 3: "filter's output land", 4: "switch, common pin", 5: "switch, H pin",
            6: "switch, V pin", 7: "line to the H jack", 8: "line to the V jack", 9: "switch, spare pin", 10: "switch, load pin"}
TX_FOCUS = [(16.1, 12.3, 20.7, 16.9), (17.5, 17.7, 19.8, 22.5), (19.6, 24.1, 22.8, 25.1), (9.2, 4.7, 11.3, 7.65), (28.4, 4.7, 30.5, 7.65)]
# FL2's end lands are 1.80 by 1.04 mm, the maker's (PL-137). What if In1 is open under each, 0.15 mm larger all round, and the pad sees In2?
FL2_OPEN = {"a": [(17.60, 17.805, 19.70, 19.145), (17.60, 21.055, 19.70, 22.395)], "h": [(17.65, 17.855, 19.65, 19.095), (17.65, 21.105, 19.65, 22.345)]}


def tx(variant="", res=(0.09, 0.15, 0.4), rect=(8.6, 2.8, 31.1, 27.0), name="tx"):
    """The transmit output: amplifier, capacitor, filter lands, switch, both lines to the jacks."""
    B, V, h = board()
    N = plain_line(B, {"ANT_H": 10.85, "ANT_V": 28.85}, YC)
    for k in variant:
        N = stitched(N, FL_VIAS[k]) if k in FL_VIAS else opened(N, FL2_OPEN[k])
    w = FM.Window(N, name + variant, rect, TX_PORTS, focus=TX_FOCUS, floor="In2.Cu", res=res, parts=V,
                  lens={("ANT_H", "y0"): 1.8, ("ANT_V", "y0"): 1.8})
    w.edges = pad_edges(B, "FL2", ("1", "3"))
    _open_lines(w, variant)
    w.drive, w.names, w.board = [1, 2, 3, 4, 5, 6], TX_NAMES, h
    w.dump = [5.65e9, 5.8e9, 5.925e9, 11.6e9]
    return w


def txh(res=(0.09, 0.15, 0.4)):
    """A small one, to try the tools: the H line with its capacitor, from the plain line before the launch to 9 mm from the edge."""
    B, V, h = board()
    N = plain_line(B, {"ANT_H": 10.85}, YC)
    w = FM.Window(N, "txh", (8.6, 2.8, 13.1, 9.0), {1: ("line", "ANT_H", "y0"), 2: ("line", "TX_H", "y1")}, focus=[(9.2, 4.7, 11.3, 7.65)],
                  floor="In2.Cu", res=res, parts=V, lens={("ANT_H", "y0"): 1.4})
    w.drive, w.names, w.board = [1, 2], {1: "line to the H jack", 2: "line from the switch"}, h
    w.dump = [5.8e9]
    return w


def also(w, *refs):
    """Parts that the model's own search does not take: behind a resistor of 1 k or more."""
    for ref in refs:
        kind, val = board()[1][ref]
        w.bodies.append((ref, kind, val, w.pads[(ref, "1")]["xy"], w.pads[(ref, "2")]["xy"]))
    return w


def _open_lines(w, variant):
    """Mesh lines on the edges of In1's openings, for the variant "h" alone (the older variants were solved without: their openings' edges fell
    between mesh lines, up to 0.04 mm off, and their keys must stay)."""
    if "h" in variant:
        x0, y0, x1, y1 = w.rect
        for a, b, c, d in FL2_OPEN["h"]:
            w.more[0].extend(v for v in (a, c) if x0 < v < x1)
            w.more[1].extend(v for v in (b, d) if y0 < v < y1)


FL_PORTS = {k: TX_PORTS[k] for k in (1, 2, 3, 4)}
FL_NETS = {"PA_OUT", "PA_F", "TX_SW"}


# The same lands with the port laid in the top copper instead: across the 0.25 mm of bare board between the land's inner edge and the ground pour that
# joins the filter's two ground lands, 1 mm wide in the land's middle. That is where the part itself takes its return current. (A first try ran the
# port's box on to the ground land, 0.8 mm, through the pour: the pour shorted its sides, and it read 15 ohm. Those runs are thrown away.)
FLG_PORTS = {1: TX_PORTS[1], 2: ("box", "FL2", "1", (18.15, 21.205, 19.15, 20.955), "y"), 3: ("box", "FL2", "3", (18.15, 18.995, 19.15, 19.245), "y"), 4: TX_PORTS[4]}


def fl(variant="", res=(0.09, 0.15, 0.4), name="fl", only=None, ports=None):
    """The amplifier's output to the switch's common pin alone, for what-ifs and for the finer mesh: the transmit window's first four ports.
    The window's north edge cuts the switch through its paddle."""
    B, V, h = board()
    N = B
    for k in variant:
        N = stitched(N, FL_VIAS[k]) if k in FL_VIAS else opened(N, FL_OPEN[k][0], FL_OPEN[k][1])
    w = FM.Window(N, name + variant, (15.8, 15.0, 23.2, 26.4), ports or FL_PORTS, focus=[(17.5, 15.9, 19.8, 22.5), (19.6, 24.1, 22.8, 25.1)], floor="In2.Cu", res=res, parts=V,
                  only=only)
    w.edges = pad_edges(B, "FL2", ("1", "3"))
    _open_lines(w, variant)
    w.drive, w.names, w.board = [1, 2, 3, 4], TX_NAMES, h
    w.dump = DUMP + [11.05e9, 11.6e9]                                   # 11.05: something in this window rings there for a long time
    return w


SW_PORTS = {4: TX_PORTS[4], 5: TX_PORTS[5], 6: TX_PORTS[6], 9: TX_PORTS[9], 10: TX_PORTS[10], 11: ("line", "TX_H", "y0"), 12: ("line", "TX_V", "x1"),
            3: ("plane", "FL2", "3", (18.65, 18.80))}


def sw(res=(0.09, 0.15, 0.4), name="sw", variant=""):
    """Round the H/V switch: its five pins, the filter's output land, and the two lines out as far as the window's edge (H north, V east).
    variant "a": In1 open under the filter's lands as FL_OPEN["a"] (only the output land's opening lies in this window)."""
    B, V, h = board()
    for k in variant:
        B = opened(B, FL_OPEN[k][0], FL_OPEN[k][1])
    w = FM.Window(B, name + variant, (9.4, 9.6, 24.9, 19.4), SW_PORTS, focus=[(16.1, 12.3, 20.7, 16.9)], floor="In2.Cu", res=res, parts=V)
    _open_lines(w, variant)
    w.drive, w.board = [3, 4, 5, 6], h
    w.names = dict(TX_NAMES)
    w.names.update({11: "H line, 4 mm on", 12: "V line, 6 mm on"})
    w.dump = [5.65e9, 5.8e9, 5.925e9]
    return w


# The dummy load on the switch's fourth way: R1401 and R1402, 100 ohm 0805 each, side by side from TX_LOAD to ground. Their TX_LOAD lands are
# x 21.787 to 22.812, y 12.40 to 13.80 and y 14.05 to 15.45, over whole In1. What if In1 is open under them: "a" one opening under both and 0.15 mm
# round them, "b" the same 0.4 mm round, "c" under the two lands and under the bodies as far as the ground lands' edge (x 23.613) less 0.15 mm
LD_OPEN = {"a": [(21.637, 12.25, 22.962, 15.60)], "b": [(21.387, 12.00, 23.212, 15.85)], "c": [(21.637, 12.25, 23.463, 15.60)]}
LD_NETS = {"TX_LOAD", "CAL_A", "CAL_B"}


def ld(variant="", res=(0.09, 0.15, 0.4)):
    """The dummy load from the switch's load pin: 1.3 mm of line, the fork to the two 100 ohm 0805 and to the 1 kohm of the calibration tap, which goes
    on through 10 pF to a port where the calibration line dives to the bottom layer. Only these nets and ground."""
    B, V, h = board()
    for k in variant:
        B = opened(B, LD_OPEN[k])
    w = FM.Window(B, "ld" + variant, (18.6, 10.3, 26.3, 20.6), {1: ("pad", "U13", "5"), 2: ("plane", "C1401", "2")},
                  focus=[(19.7, 12.2, 24.8, 15.7), (21.1, 15.6, 22.1, 19.4)], floor="In2.Cu", res=res, parts=V, only=LD_NETS)
    w.drive, w.board = [1, 2], h
    w.names = {1: "switch's load pin", 2: "calibration line, after the 1 kohm and the 10 pF"}
    w.dump = [5.8e9]
    return w


# FL2's end lands, 1.80 by 1.04 mm (the maker's, PL-137): pad 3 is x 17.75 to 19.55, y 17.955 to 18.995; pad 1 the same at y 21.205 to 22.245.
_L3, _L1 = (17.75, 17.955, 19.55, 18.995), (17.75, 21.205, 19.55, 22.245)
_grow = lambda q, d: (q[0] - d, q[1] - d, q[2] + d, q[3] + d)           # noqa: E731
FL_OPEN = {"a": ([_grow(_L3, 0.15), _grow(_L1, 0.15)], "In1.Cu"),      # In1 open under each land and 0.15 mm round it: the land sees In2, 0.63 mm down
           "b": ([_grow(_L3, 0.0), _grow(_L1, 0.0)], "In1.Cu"),        # the land's own size
           "h": ([_grow(_L3, 0.10), _grow(_L1, 0.10)], "In1.Cu"),      # 0.10 mm round it: the margin at which the land reads as the maker's own (ref_land.py)
           "c": ([_grow(_L3, 0.4), _grow(_L1, 0.4)], "In1.Cu")}        # 0.4 mm round it


# ground vias between the two openings, in a row under the filter's middle with the two that stand in its ground lands (17.545 and 19.755, 20.1): "d"
# three more, "e" those and a row on the far side of each opening
# "f": two ground vias where the line from the amplifier meets land 1, one either side of it just outside the opening "a" (the line to the switch has
# such a pair already, at (17.63, 17.45) and (19.315, 17.49)): there the return current must change from In2, under the land, to In1, under the line
# "t": ground vias on the tongue of top pour between the amplifier's output line and the filter (x 19.9 to 22.8, y 21.5 to 24.2), which has none
# and rings at 11.07 GHz; the places keep clear of TX_SEL0_R, which runs under the tongue on In2 (x = y - 1.8)
FL_VIAS = {"f": [(17.9, 22.75), (19.4, 22.75)],
           "t": [(20.4, 23.8), (19.95, 22.95), (22.0, 22.6), (22.4, 23.4)],
           "d": [(18.65, 20.1), (16.75, 20.1), (20.55, 20.1)],
           "e": [(18.65, 20.1), (16.75, 20.1), (20.55, 20.1), (17.0, 19.0), (17.0, 21.3), (20.3, 19.0), (20.3, 21.3), (17.0, 22.4), (20.3, 22.4), (20.3, 17.9)]}


def rxa(res=(0.09, 0.15, 0.4)):
    """Receive input 1: the jack's line with the ESD diode and the calibration tap, under the can's wall (no wall here), the band-pass filter's
    lands, the blocking capacitor, the 0.2 pF at the amplifier's input pin. East of 95.7 the launch is plain line (as groups.py)."""
    B, V, h = board()
    N = plain_line_east(B, {"ANT_R1": 11.5}, 95.7)
    ports = {1: ("line", "ANT_R1", "x1"), 2: ("pad", "FL20", "1"), 3: ("pad", "FL20", "3"), 4: ("pad", "U21", "2"), 5: ("pad", "U21", "7")}
    w = FM.Window(N, "rxa", (84.3, 8.9, 97.6, 14.7), ports, focus=[(86.3, 10.2, 95.5, 13.3)], floor="In2.Cu", res=res, parts=V, lens={("ANT_R1", "x1"): 1.3})
    also(w, "R1421")
    w.drive, w.board = [1, 2, 3, 4], h
    w.names = {1: "line to the jack", 2: "filter, jack side", 3: "filter, amplifier side", 4: "amplifier's input pin", 5: "amplifier's output pin"}
    w.dump = [5.65e9, 5.8e9, 5.925e9]
    return w


def rxb(res=(0.09, 0.15, 0.4)):
    """Receiver 1 from the amplifier's output to the mixer: choke, 5.6 pF, 0.4 pF, the balun's lands, the pair with its two 1.5 pF, the mixer's pins."""
    B, V, h = board()
    ports = {1: ("pad", "U21", "7"), 2: ("plane", "T20", "1"), 3: ("plane", "T20", "2"), 4: ("plane", "T20", "3"), 5: ("pad", "U22", "22"), 6: ("pad", "U22", "21"),
             7: ("pad", "U21", "2")}
    w = FM.Window(B, "rxb", (72.9, 8.7, 87.5, 14.4), ports, focus=[(76.8, 10.1, 85.5, 13.0)], floor="In2.Cu", res=res, parts=V)
    w.drive, w.board = [1, 2, 3, 4, 5, 6], h
    w.names = {1: "amplifier's output pin", 2: "balun, single side", 3: "balun, leg P", 4: "balun, leg N", 5: "mixer RFIP", 6: "mixer RFIN", 7: "amplifier's input pin"}
    w.dump = DUMP
    return w


def lo(res=(0.09, 0.15, 0.4)):
    """The oscillator's second splitter and its two lines to the receivers' baluns."""
    B, V, h = board()
    ports = {1: ("line", "LO", "x0"), 2: ("plane", "T21", "1"), 3: ("plane", "T31", "1")}
    w = FM.Window(B, "lo", (67.95, 10.6, 72.6, 31.4), ports, focus=[(68.4, 18.9, 71.7, 23.2), (69.9, 11.0, 71.4, 12.6), (69.9, 29.0, 71.4, 30.6)], floor="In2.Cu", res=res, parts=V)
    w.drive, w.board = [1, 2, 3], h
    w.names = {1: "line from the first splitter", 2: "receiver 1's balun", 3: "receiver 2's balun"}
    w.dump = DUMP
    return w


# The three frames' walls (Laird BMI-S-205-F, -203-F, -205-F turned): outer faces from head/gen/place.py's centres and the catalogue's sizes
# (sim/can_modes.py: 38.10 x 25.40 x 6.0 and 26.21 x 26.21 x 5.08 mm), steel 0.2 mm, notches 3.0 mm wide and 0.5 mm high (sim/notch.py, from Laird's
# drawing) taken as centred between the lands, which leave 2.7 mm.
T_WALL, NOTCH_W, NOTCH_H = 0.2, 3.0, 0.5
FRAMES = {"SH1": (0.80, 8.50, 38.90, 33.90, 6.0), "SH2": (39.995, 7.895, 66.205, 34.105, 5.08), "SH3": (67.30, 1.45, 92.70, 39.55, 6.0)}


def notches(B, ref):
    """Where a frame's wall has no land under it: [(side, centre)], side one of N, S, W, E."""
    x0, y0, x1, y1, _ = FRAMES[ref]
    out = []
    for side, k, sel in (("N", 0, lambda b: b[1] < y0 < b[3]), ("S", 0, lambda b: b[1] < y1 < b[3]), ("W", 1, lambda b: b[0] < x0 < b[2]), ("E", 1, lambda b: b[0] < x1 < b[2])):
        iv = sorted((p["shape"].bounds[k], p["shape"].bounds[k + 2]) for p in B.footprint(ref) if sel(p["shape"].bounds))
        out += [(side, (a[1] + b[0]) / 2) for a, b in zip(iv, iv[1:]) if b[0] - a[1] > 1.0]
    return out


def walls(B, refs, rect, lid=False, notch=True):
    """The frames as plain metal: each wall from the board up to the frame's height, with its notches (or without: notch=False), and a cover on top (lid).
    Only what lies in rect. For Window.sheets."""
    out = []
    rx0, ry0, rx1, ry1 = rect
    for ref in refs:
        x0, y0, x1, y1, h = FRAMES[ref]
        nt = notches(B, ref) if notch else []
        for side, a, b, fixed in (("N", x0, x1, (y0, y0 + T_WALL)), ("S", x0, x1, (y1 - T_WALL, y1)), ("W", y0, y1, (x0, x0 + T_WALL)), ("E", y0, y1, (x1 - T_WALL, x1))):
            cuts = sorted(c for sd, c in nt if sd == side)
            edges = [a] + [v for c in cuts for v in (c - NOTCH_W / 2, c + NOTCH_W / 2)] + [b]
            for i in range(len(edges) - 1):
                lo, hi, h0 = edges[i], edges[i + 1], (NOTCH_H if i % 2 else 0.0)
                if side in "NS":
                    q = (max(lo, rx0), max(fixed[0], ry0), min(hi, rx1), min(fixed[1], ry1))
                else:
                    q = (max(fixed[0], rx0), max(lo, ry0), min(fixed[1], rx1), min(hi, ry1))
                if q[2] - q[0] > 1e-6 and q[3] - q[1] > 1e-6:
                    out.append(([round(q[0], 4), round(q[1], 4), h0], [round(q[2], 4), round(q[3], 4), h]))
        if lid:
            q = (max(x0, rx0), max(y0, ry0), min(x1, rx1), min(y1, ry1))
            if q[2] > q[0] and q[3] > q[1]:
                out.append(([q[0], q[1], h], [q[2], q[3], h + T_WALL]))
    return out


def wall(kind="", res=(0.09, 0.15, 0.4)):
    """The H line where it leaves the transmit can under the wall's notch: kind "" no wall, "w" the wall, "s" a wall with no notch cut 0.5 mm above... (not used)."""
    B, V, h = board()
    N = plain_line(B, {"ANT_H": 10.85}, YC)
    rect = (8.6, 2.8, 13.1, 12.6)
    ports = {1: ("line", "ANT_H", "y0"), 2: ("line", "TX_H", "y1")}
    w = FM.Window(N, "wall" + kind, rect, ports, focus=[(10.4, 5.25, 11.3, 6.95), (10.3, 8.2, 11.4, 9.0)], floor="In2.Cu", res=res, parts=V, lens={("ANT_H", "y0"): 1.8},
                  air=8.0)
    if kind == "w":
        w.sheets = walls(B, ["SH1"], rect)
    w.drive, w.board = [1, 2], h
    w.names = {1: "line to the H jack", 2: "line from the switch"}
    w.dump = DUMP
    return w


ISO_NETS = {"TX_H", "ANT_H", "ANT_R1", "RX1_F", "LNA21_I"}


def iso(kind="", res=(0.12, 0.5, 0.8), name="iso"):
    """From the transmit copper to receiver 1's input through the board and over it: kind "" bare board, "w" the three frames' walls, "l" walls and covers.
    Only the nets named and ground; north of 5.2 and east of 95.7 mm plain line in place of the launches."""
    B, V, h = board()
    N = plain_line_east(plain_line(B, {"ANT_H": 10.85}, YC), {"ANT_R1": 11.5}, 95.7)
    rect = (7.6, 2.8, 98.4, 16.6)
    ports = {1: ("pad", "U13", "14"), 2: ("line", "ANT_H", "y0"), 3: ("line", "ANT_R1", "x1"), 4: ("pad", "FL20", "1"), 5: ("pad", "FL20", "3"), 6: ("pad", "U21", "2")}
    w = FM.Window(N, name + kind, rect, ports, floor="In2.Cu", res=res, parts=V, lens={("ANT_H", "y0"): 1.8, ("ANT_R1", "x1"): 1.3}, air=9.0, only=ISO_NETS)
    w.zair = 0.6
    w.tied = True                                           # coarse on purpose: 162 of its 281 ground vias meet no mesh line (the run of 2026-12-28 went without them)
    if kind:
        w.sheets = walls(B, ["SH1", "SH2", "SH3"], rect, lid=(kind == "l"))
    w.drive, w.board = [1], h
    w.names = {1: "switch's H pin", 2: "line to the H jack", 3: "line to receive jack 1", 4: "band filter, jack side",
               5: "band filter, amplifier side", 6: "low-noise amplifier's input pin"}
    w.dump = DUMP
    return w


def coarse(w):
    w.tied = True
    return w


def ldn(res=(0.09, 0.15, 0.4)):
    """The dummy load that came of it: a ladder of five 0402 along one line, In1 open under all of it (head/gen/circuit.py, calibration)."""
    B, V, h = board()
    w = FM.Window(B, "ldn", (18.6, 10.3, 29.2, 20.6), {1: ("pad", "U13", "5"), 2: ("plane", "C1401", "2")},
                  focus=[(19.7, 11.9, 27.6, 14.9), (21.1, 14.9, 22.1, 19.4)], floor="In2.Cu", res=res, parts=V, only=LD_NETS | {"LOAD_A", "LOAD_B"})
    w.more = ([21.6], [18.86])                              # a line through the second port: between two lines it is not there at all
    w.drive, w.board = [1, 2], h
    w.names = {1: "switch's load pin", 2: "calibration line, after the 1 kohm and the 10 pF"}
    w.dump = [5.8e9]
    return w


WINDOWS = {"wall": wall, "ldn": ldn, "wallw": lambda: wall("w"), "iso": iso, "isow": lambda: iso("w"), "isol": lambda: iso("l"),
           "tx": tx, "txa": lambda: tx("a"), "txh": txh,
           "txf": lambda: tx(res=(0.06, 0.10, 0.4), name="txf"),
           "flo": lambda: fl(name="flo", only=FL_NETS),
           "flg": lambda: fl(name="flg", ports=FLG_PORTS), "flgc": lambda: fl("c", name="flg", ports=FLG_PORTS), "flga": lambda: fl("a", name="flg", ports=FLG_PORTS),
           "flgcd": lambda: fl("cd", name="flg", ports=FLG_PORTS), "flgce": lambda: fl("ce", name="flg", ports=FLG_PORTS),
           "flgb": lambda: fl("b", name="flg", ports=FLG_PORTS), "flgaf": lambda: fl("af", name="flg", ports=FLG_PORTS),
           "flgafd": lambda: fl("afd", name="flg", ports=FLG_PORTS), "flgbf": lambda: fl("bf", name="flg", ports=FLG_PORTS),
           "ld": ld, "lda": lambda: ld("a"), "ldb": lambda: ld("b"), "ldc": lambda: ld("c"),
           "sw": sw, "swa": lambda: sw(variant="a"), "txc": lambda: coarse(tx(res=(0.15, 0.3, 0.5), name="txc")),
           "txcad": lambda: coarse(tx("ad", res=(0.15, 0.3, 0.5), name="txc")),
           "flt": lambda: fl("t"), "flad": lambda: fl("ad"), "flgad": lambda: fl("ad", name="flg", ports=FLG_PORTS),
           "flae": lambda: fl("ae"), "flafd": lambda: fl("afd"), "flaf": lambda: fl("af"),
           "fl": fl, "fla": lambda: fl("a"), "flb": lambda: fl("b"), "flc": lambda: fl("c"),
           "flf": lambda: fl(res=(0.06, 0.10, 0.4), name="flf"), "flfa": lambda: fl("a", res=(0.06, 0.10, 0.4), name="flf"),
           "flfad": lambda: fl("ad", res=(0.06, 0.10, 0.4), name="flf"),
           "flhd": lambda: fl("hd"), "flfhd": lambda: fl("hd", res=(0.06, 0.10, 0.4), name="flf"), "flghd": lambda: fl("hd", name="flg", ports=FLG_PORTS),
           "swh": lambda: sw(variant="h"), "txchd": lambda: coarse(tx("hd", res=(0.15, 0.3, 0.5), name="txc")),
           "rxa": rxa, "rxb": rxb, "lo": lo}


def window(name):
    return WINDOWS[name]()


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


def show(name, ports=None):
    w = window(name)
    ports = ports or [n for n in w.ports]
    f, S, z, driven = FM.solved(w, ports)
    at = [np.argmin(abs(f - g)) for g in (5.0e9, 5.65e9, 5.8e9, 5.925e9, 6.5e9)]
    print("%s %s, board %s; dB at 5.0, 5.65, 5.8, 5.925, 6.5 GHz" % (name, w.key(), w.board))
    for j, m in enumerate(ports):
        if not driven[j]:
            continue
        for i, n in enumerate(ports):
            v = db(S[at, i, j])
            if i == j or v.max() > -70:
                print("  S(%2s,%2s) %-24s <- %-24s %s" % (n, m, w.names.get(n, ""), w.names.get(m, ""), "  ".join("%6.1f" % q for q in v)))
    return f, S, z, driven


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["list"]:
        for name in WINDOWS:
            w = window(name)
            info = w.run(w.drive[0], dry=True)
            print("%-6s %s cells %s grid %s least %s; ports %s; solved %s" % (name, w.key(), info["cells"], info["grid"], info["least"], sorted(w.ports),
                                                                             [n for n in w.ports if os.path.exists(w.file(n))]))
    elif a[:1] == ["run"]:
        w = window(a[1])
        kw = {}
        for q in a[3:]:
            if "=" in q:
                kw[q.split("=")[0]] = float(q.split("=")[1])
        if "nrts" in kw:
            kw["nrts"] = int(kw["nrts"])
        info = w.run(int(a[2]), threads=THREADS, dry="dry" in a, **kw)
        info["board"] = w.board
        print("\n" + json.dumps(info), flush=True)
    elif a[:1] == ["show"]:
        show(a[1])
