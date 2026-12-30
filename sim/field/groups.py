#!/usr/bin/env python3
"""Small pieces of the head's RF copper solved in 3D (openEMS, sim/em_lib/em3d.py): the parts that hang on a line, with the real copper round them and
a plain 50 ohm line on both sides. COMPUTED, NOT MEASURED. After BenchRF's sim/aslaid/jack_group.py.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY sim/field/groups.py run NAME [dry]      a few minutes each; EM_THREADS sets the threads
    $PY sim/field/groups.py show                return loss and loss of each that is solved

rx_none, rx_a, rx_b ...: receive jack J3's line with the ESD diode D20 and the calibration tap R1431 on it, and an opening in In1 under them (OPEN below).
"""
import os
import sys

import numpy as np
from shapely.geometry import Point, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for d in ("head/gen", "tools", "sim/em_lib"):
    sys.path.insert(0, os.path.join(ROOT, d))
os.environ.setdefault("EM_SCRATCH", os.path.join(ROOT, "head", "build", "em"))
PCB = os.environ.get("EM_BOARD") or os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
OUT = os.path.join(ROOT, "sim", "em_lib", "data", "em3d")
C_DIODE = {"d": 0.15e-12}                               # case d: the SP3522-01ETG on the board since 2026-12-30, typical at 3 GHz
C_FIRST = 0.13e-12                                      # the others: the ESD103-B1 it replaced, typical; the openings were compared with that one
# In1's opening on the board, mm: x0, y0, x1, y1
OPEN = {"none": [],
        "a": [(93.75, 10.85, 95.30, 12.27)],                                    # under both signal pads and the line between
        "b": [(93.75, 11.20, 94.45, 12.27), (94.60, 10.85, 95.30, 11.80)],      # each part's own
        "c": [(93.55, 10.85, 95.50, 12.27)]}
OPEN["d"] = OPEN["c"]                                   # the board as it is
LINE_Y, REAL = 11.5, (92.6, 95.70)                      # the real copper between these; the launch and the can's wall are solved apart
RECT = (90.6, 9.4, 97.7, 13.9)


def rx(o):
    import board_geom
    import em3d
    import stack
    B = board_geom.Board(PCB)
    it = B.items
    em3d.BODY.setdefault("0201", (0.6, 0.3, 0.3, 0.12))
    w, gap = stack.LINE_W, stack.LINE_W / 2 + stack.LINE_GAP
    x0, x1 = REAL
    real = box(x0, 0, x1, 30)
    pads = [p for p in it["pads"] if p[0] in ("D20", "R1431") and p[1]]
    nets = ("ANT_R1", "CAL_1", "GND")
    tracks = [("F.Cu", "ANT_R1", 80.0, LINE_Y, 108.0, LINE_Y, w)]
    tracks += [t for t in it["tracks"] if t[0] == "F.Cu" and t[1] in nets and not (t[1] == "ANT_R1" and abs(t[3] - t[5]) < 1e-6)
               and real.contains(box(min(t[2], t[4]) - 0.01, min(t[3], t[5]) - 0.01, max(t[2], t[4]) + 0.01, max(t[3], t[5]) + 0.01))]
    top, in1 = [], []
    for layer, net, g in it["fills"]:
        if net == "GND" and layer in ("F.Cu", "In1.Cu"):
            (top if layer == "F.Cu" else in1).extend(em3d.polys(g.intersection(real)))
    for a, b in ((80.0, x0 + 0.001), (x1 - 0.001, 110.0)):
        top += [box(a, -10, b, LINE_Y - gap), box(a, LINE_Y + gap, b, 40)]
        in1.append(box(a, -10, b, 40))
    hole = unary_union([box(*q) for q in OPEN[o]]) if OPEN[o] else None
    if hole:
        in1 = [q for g in in1 for q in em3d.polys(g.difference(hole))]
    vias = [v for v in it["vias"] if v[4] == "GND" and real.contains(Point(v[0], v[1]))]
    if hole:                                            # a stitching via in the opening goes: the board's generator would not set it
        gone = [v[:2] for v in vias if hole.buffer(0.22).contains(Point(v[0], v[1]))]
        vias = [v for v in vias if v[:2] not in gone]
        print("ground vias taken out of the opening: %s" % (gone or "none"))
    for x in list(np.arange(86, x0 - 0.3, 0.8)) + list(np.arange(x1 + 0.4, 104, 0.8)):
        vias += [(float(x), LINE_Y + s * 0.85, 0.45, 0.25, "GND", ("F.Cu", "B.Cu")) for s in (-1, 1)]
    B.items = dict(tracks=tracks, vias=vias, pads=pads, fills=[("F.Cu", "GND", g) for g in top] + [("In1.Cu", "GND", g) for g in in1]
                   + [("In2.Cu", "GND", box(80, -10, 110, 40))])
    M = em3d.Model(B, RECT, z_floor="In2.Cu", focus=[(93.6, 10.2, 95.5, 12.9)], res_fine=0.06, res_mid=0.15, nets_only=["ANT_R1", "CAL_1"])
    M.part("D20", "C", C_DIODE.get(o, C_FIRST), size="0201")
    M.part("R1431", "R", 1000.0)
    M.line_port(1, "ANT_R1", "x1")
    M.line_port(2, "ANT_R1", "x0")
    return M


def result(name):
    d = np.load(os.path.join(OUT, name + "_p1.npz"), allow_pickle=True)
    z = np.real(-d["v2"] / d["i2"])
    a1, b1, b2 = (d["v1"] + z * d["i1"]) / 2, (d["v1"] - z * d["i1"]) / 2, (d["v2"] - z * d["i2"]) / 2
    return d["f"], b1 / a1, b2 / a1, float(np.median(z))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        kind, o = sys.argv[2].split("_")
        print({"rx": rx}[kind](o).run(sys.argv[2], excite=1, dry="dry" in sys.argv, f_max=10e9))
    else:
        for n in ["rx_" + o for o in OPEN if os.path.exists(os.path.join(OUT, "rx_%s_p1.npz" % o))]:
            f, s11, s21, z = result(n)
            at = lambda s, g: 20 * np.log10(abs(s[np.argmin(abs(f - g * 1e9))]))            # noqa: E731
            print("%-10s line %.1f ohm; return loss, dB: %s; through at 5.8 GHz %.2f dB" % (n, z, ", ".join("%.1f GHz %.1f" % (g, -at(s11, g))
                                                                                            for g in (1, 3, 5, 5.65, 5.8, 5.925)), at(s21, 5.8)))
