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
PTFE = (0.90, 0.90, 0.86)


def box(x0, y0, z0, x1, y1, z1, col):
    p = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return p, q, col


def lathe(profile, col, axis="x", c=(0.0, 0.0), n=48):
    """A profile [(place along the axis, radius)] turned round the axis: quads, and triangles where the radius is 0. axis "x": c is the axis's (y, z);
    "z": its (x, y)."""
    def at(u, r, k):
        a = 2 * math.pi * k / n
        v, w = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
        return (u, v, w) if axis == "x" else (v, w, u)
    p, q = [], []
    for u, r in profile:
        p += [at(u, r, k) for k in range(n)]
    for i in range(len(profile) - 1):
        a, b = i * n, (i + 1) * n
        for k in range(n):
            m = (k + 1) % n
            if profile[i][1] == 0:
                q.append((a, b + k, b + m))
            elif profile[i + 1][1] == 0:
                q.append((a + k, b, a + m))
            else:
                q.append((a + k, b + k, b + m, a + m))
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
    pitch, tip, root = 25.4 / 36, 3.17, 2.78                            # the 1/4-36 thread, drawn as rings
    turns = [(5.0 + k * pitch / 2, tip if k % 2 else root) for k in range(int((9.2 - 5.0) / (pitch / 2)) + 1)]
    s.append(lathe([(1.65, 2.6), (4.6, 2.6), (5.0, root)] + turns[1:] + [(9.3, 2.9), (9.52, 2.8), (9.52, 2.3), (7.57, 2.3)], GOLD, c=(0.0, a)))
    s.append(lathe([(7.57, 2.3), (7.57, 0.64)], PTFE, c=(0.0, a)))      # the interface is set back 1.95 mm in a jack
    s.append(lathe([(7.57, 0.64), (7.60, 0.64), (7.60, 0.47), (5.5, 0.47), (5.5, 0.0)], GOLD, c=(0.0, a)))
    return s


def feet(length, corner):
    """Where a Laird frame's wall reaches the board: a corner foot, then 3.00 mm of notch and 3.00 mm of foot in turn (their catalogue, pages 9 and 11)."""
    out, x = [(0.0, corner)], corner
    while x + 6 + corner <= length + 0.05:
        out.append((x + 3, x + 6))
        x += 6
    return [(a - length / 2, b - length / 2) for a, b in out + [(length - corner, length)]]


def frame(w, l, h, corner, rim):
    """A shield's frame without its cover: walls 0.2 mm thick on their feet, the notches 0.5 mm high between them, and at the top the rim, the cross
    and the disc of 6 mm that a placing machine holds it by. No two faces lie in one plane."""
    t, up = 0.2, 0.5
    x, y = w / 2, l / 2
    s = [box(-x, -y, up, -x + t, y, h - t, STEEL), box(x - t, -y, up, x, y, h - t, STEEL),
         box(-x + t, -y, up, x - t, -y + t, h - t, STEEL), box(-x + t, y - t, up, x - t, y, h - t, STEEL)]
    for a, b in feet(l, corner[1]):
        s += [box(-x, a, 0.0, -x + t, b, up, STEEL), box(x - t, a, 0.0, x, b, up, STEEL)]
    for a, b in feet(w, corner[0]):
        a, b = max(a, -x + t), min(b, x - t)
        s += [box(a, -y, 0.0, b, -y + t, up, STEEL), box(a, y - t, 0.0, b, y, up, STEEL)]
    s += [box(-x, -y, h - t, -x + rim, y, h, STEEL), box(x - rim, -y, h - t, x, y, h, STEEL),
          box(-x + rim, -y, h - t, x - rim, -y + rim, h, STEEL), box(-x + rim, y - rim, h - t, x - rim, y, h, STEEL)]
    k, d = rim / 2, 2.95                                                # the cross ends under the disc
    s += [box(-x + rim, -k, h - t, -d, k, h, STEEL), box(d, -k, h - t, x - rim, k, h, STEEL),
          box(-k, -y + rim, h - t, k, -d, h, STEEL), box(-k, d, h - t, k, y - rim, h, STEEL)]
    s.append(lathe([(h - t - 0.005, 0.0), (h - t - 0.005, 3.0), (h + 0.005, 3.0), (h + 0.005, 0.0)], STEEL, axis="z"))
    return s


def mmcx():
    """A vertical jack on four legs, after DreamLNK's drawing: a square foot and the barrel, its bore and its centre pin."""
    legs = [box(x - 0.35, y - 0.35, -2.5, x + 0.35, y + 0.35, 0.0, GOLD) for x in (-1.27, 1.27) for y in (-1.27, 1.27)]
    barrel = [(0.8, 1.75), (3.6, 1.75), (3.7, 1.62), (4.1, 1.62), (4.2, 1.75), (4.85, 1.75), (5.0, 1.6), (5.0, 1.25), (2.2, 1.25)]
    return [box(-1.8, -1.8, 0.0, 1.8, 1.8, 0.8, GOLD), lathe(barrel, GOLD, axis="z"), lathe([(2.2, 1.25), (2.2, 0.25)], PTFE, axis="z"),
            lathe([(2.2, 0.25), (4.3, 0.25), (4.5, 0.12), (4.5, 0.0)], GOLD, axis="z")] + legs


SHAPES = {
    "SMA_132322": sma(),
    "TSLP-2-20": [box(-0.5, -0.3, 0.0, 0.5, 0.3, 0.31, BLACK)],
    "MMCX": mmcx(),
    "BMI-S-203-F": frame(26.21, 26.21, 5.08, (2.61, 2.61), 1.0),
    "BMI-S-205-F": frame(38.10, 25.40, 6.0, (2.55, 2.20), 1.5),
    "FV1206": [box(-1.6, -0.8, 0.0, 1.6, 0.8, 0.94, CREAM)],
    "DEA165538": [box(-0.8, -0.4, 0.0, 0.8, 0.4, 0.6, CREAM)],
    "HHM1907B1": [box(-0.5, -0.25, 0.0, 0.5, 0.25, 0.4, CREAM)],
    "MLPD-6": chip(1.0, 1.0, 0.45, r=0.15),
    "DFN-8_2x2": chip(2.0, 2.0, 0.75, r=0.2),
    "QFN-20_4x4": chip(4.0, 4.0, 0.85),
    "OSC_3.2x2.5": [box(-1.6, -1.25, 0.0, 1.6, 1.25, 0.65, CREAM), box(-1.42, -1.07, 0.65, 1.42, 1.07, 0.95, STEEL)],      # for the pictures: tools/render.py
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
