#!/usr/bin/env python3
"""Plain 3D bodies for the parts KiCad has no model of, sizes from their data sheets: boxes and cylinders in VRML.

    python3 gen/models3d.py          writes hardware/lib/DroneSAR-C.3dshapes/*.wrl

MODEL says which model each footprint gets; gen/board.py puts them on the board. A footprint's frame: x right, y UP, z off the
board, millimetres (KiCad's VRML unit is 2.54 mm).
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "hardware", "lib", "DroneSAR-C.3dshapes")
OURS = "${KIPRJMOD}/lib/DroneSAR-C.3dshapes/%s.wrl"
STOCK = "${KICAD10_3DMODEL_DIR}/%s"
BLACK, GOLD, WHITE, STEEL, CREAM = (0.12, 0.12, 0.12), (0.85, 0.68, 0.25), (0.93, 0.93, 0.93), (0.75, 0.75, 0.77), (0.85, 0.82, 0.7)


def box(x0, y0, z0, x1, y1, z1, col):
    p = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return p, q, col


def rod(axis_z, y0, y1, r, col, x=0.0, n=28):
    """A cylinder along y, its axis at (x, axis_z)."""
    p = [(x + r * math.cos(2 * math.pi * k / n), y, axis_z + r * math.sin(2 * math.pi * k / n)) for y in (y0, y1) for k in range(n)]
    p += [(x, y0, axis_z), (x, y1, axis_z)]              # the caps as triangles: KiCad draws a many-sided face with spikes
    q = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    q += [(2 * n, (k + 1) % n, k) for k in range(n)] + [(2 * n + 1, n + k, n + (k + 1) % n) for k in range(n)]
    q = [tuple(reversed(f)) for f in q]                  # outside out
    return p, q, col


def chip(w, l, h, col=BLACK, r=0.25, up=1):
    """A body with its dot at pin 1: at the left, upper (up = 1) or lower (-1) corner, as the footprint has it."""
    s = [box(-w / 2, -l / 2, 0.02, w / 2, l / 2, h, col)]
    y = up * (l / 2 - 0.25 - r / 2)
    return s + [box(-w / 2 + 0.25, y - r / 2, h, -w / 2 + 0.25 + r, y + r / 2, h + 0.02, WHITE)]


def sma():
    """Amphenol 132322: the footprint's frame has the board's edge at x = 0 and the jack at x > 0 (gen/launch_geom.py)."""
    a = 0.38
    s = [box(0.0, -3.175, a - 3.175, 1.65, 3.175, a + 3.175, GOLD)]
    for y in (-2.77, 2.77):
        s += [box(-3.81, y - 0.405, 0.0, 0.0, y + 0.405, 1.02, GOLD), box(-3.81, y - 0.405, -2.7, 0.0, y + 0.405, -1.63, GOLD)]
    s.append(box(-3.81, -0.38, 0.0, 0.0, 0.38, 0.76, GOLD))
    for x0, x1, r in ((1.65, 4.6, 2.6), (4.6, 9.52, 3.1)):
        p, q, c = rod(a, x0, x1, r, GOLD)
        s.append(([(y, x, z) for x, y, z in p], [tuple(reversed(f)) for f in q], c))
    return s


def frame(w, l, h):
    """A shield's frame without its cover: four walls 0.2 mm thick and the rim that turns inward at the top."""
    t, r = 0.2, 1.5
    s = []
    for x0, y0, x1, y1 in ((-w / 2, -l / 2, -w / 2 + t, l / 2), (w / 2 - t, -l / 2, w / 2, l / 2), (-w / 2, -l / 2, w / 2, -l / 2 + t), (-w / 2, l / 2 - t, w / 2, l / 2)):
        s.append(box(x0, y0, 0.5, x1, y1, h, STEEL))
    for x0, y0, x1, y1 in ((-w / 2, -l / 2, -w / 2 + r, l / 2), (w / 2 - r, -l / 2, w / 2, l / 2), (-w / 2, -l / 2, w / 2, -l / 2 + r), (-w / 2, l / 2 - r, w / 2, l / 2)):
        s.append(box(x0, y0, h - t, x1, y1, h, STEEL))
    return s


def mmcx():
    """A vertical jack on four legs, after DreamLNK's drawing: a square foot and the barrel."""
    p, q, c = rod(0.0, 0.8, 5.0, 1.75, GOLD)
    up = ([(x, z, y) for x, y, z in p], [tuple(reversed(f)) for f in q], c)
    legs = [box(x - 0.35, y - 0.35, -2.5, x + 0.35, y + 0.35, 0.0, GOLD) for x in (-1.27, 1.27) for y in (-1.27, 1.27)]
    return [box(-1.8, -1.8, 0.0, 1.8, 1.8, 0.8, GOLD), up] + legs


SHAPES = {
    "SMA_132322": sma(),
    "TSLP-2-20": [box(-0.5, -0.3, 0.0, 0.5, 0.3, 0.31, BLACK)],
    "MMCX": mmcx(),
    "BMI-S-203-F": frame(26.21, 26.21, 5.08),
    "BMI-S-205-F": frame(38.10, 25.40, 6.0),
    "FV1206": [box(-1.6, -0.8, 0.0, 1.6, 0.8, 0.94, CREAM)],
    "DEA165538": [box(-0.8, -0.4, 0.0, 0.8, 0.4, 0.6, CREAM)],
    "HHM1907B1": [box(-0.5, -0.25, 0.0, 0.5, 0.25, 0.4, CREAM)],
    "MLPD-6": chip(1.0, 1.0, 0.45, r=0.15),
    "DFN-8_2x2": chip(2.0, 2.0, 0.75, r=0.2),
    "QFN-20_4x4": chip(4.0, 4.0, 0.85),
}
MODEL = {
    "SMA_EndLaunch_Amphenol_132322": OURS % "SMA_132322",
    "pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm": STOCK % "Package_DFN_QFN.3dshapes/QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm.step",
    "Infineon_TSLP-2-20": OURS % "TSLP-2-20",
    "MMCX_Vertical_THT_4Legs": OURS % "MMCX",
    "Laird_BMI-S-203-F_26.21x26.21mm": OURS % "BMI-S-203-F",
    "Laird_BMI-S-205-F_38.10x25.40mm": OURS % "BMI-S-205-F",
    "MiniCircuits_FV1206": OURS % "FV1206",
    "TDK_DEA165538BT-2263A1": OURS % "DEA165538",
    "Balun_TDK_HHM1907B1": OURS % "HHM1907B1",
    "Skyworks_MLPD-6_1x1mm_P0.35mm": OURS % "MLPD-6",
    "Qorvo_DFN-8-1EP_2x2mm_P0.5mm_QPL9503": OURS % "DFN-8_2x2",
    "Qorvo_QFN-20-1EP_4x4mm_P0.5mm_QPA9501": OURS % "QFN-20_4x4",
}


def write():
    os.makedirs(OUT, exist_ok=True)
    for name, solids in SHAPES.items():
        s = ["#VRML V2.0 utf8"]
        for p, q, c in solids:
            s.append("Shape { appearance Appearance { material Material { diffuseColor %g %g %g specularColor 0.2 0.2 0.2 shininess 0.3 } }\n"
                     "geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ %s ] }\ncoordIndex [ %s ] } }" % (
                         c + (", ".join("%.5f %.5f %.5f" % tuple(v / 2.54 for v in a) for a in p),
                              ", ".join(", ".join(map(str, f)) + ", -1" for f in q))))
        open(os.path.join(OUT, name + ".wrl"), "w").write("\n".join(s) + "\n")


if __name__ == "__main__":
    write()
    print("%d models in hardware/lib/DroneSAR-C.3dshapes" % len(SHAPES))
