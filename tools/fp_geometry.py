#!/usr/bin/env python3
"""Every footprint the head uses, measured by KiCad itself: pads, courtyard and body, in the footprint's own frame (mm, y down).

    python3 tools/fp_geometry.py        writes head/build/fp_geometry.json (a second)

The placement (head/gen/place.py) works from this file and never from remembered sizes. Runs itself again inside KiCad's Python.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
GEN = os.path.join(REPO, "head", "gen")
OUT = os.path.join(REPO, "head", "build", "fp_geometry.json")
sys.path[:0] = [HERE, GEN]
EXTRA = ["MountingHole:MountingHole_3.2mm_M3"]

if "--inside" not in sys.argv:
    import kienv
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:])
    sys.exit(r.returncode)

import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402
import circuit                                                          # noqa: E402
import kienv                                                            # noqa: E402

STOCK = {("R", "0402"): "Resistor_SMD:R_0402_1005Metric", ("C", "0402"): "Capacitor_SMD:C_0402_1005Metric",
         ("L", "0402"): "Inductor_SMD:L_0402_1005Metric", ("C", "0603"): "Capacitor_SMD:C_0603_1608Metric",
         ("R", "0603"): "Resistor_SMD:R_0603_1608Metric", ("R", "0805"): "Resistor_SMD:R_0805_2012Metric",
         ("C", "0805"): "Capacitor_SMD:C_0805_2012Metric", ("C", "1206"): "Capacitor_SMD:C_1206_3216Metric"}


def fpid(t):
    return STOCK.get((t.prefix, t.footprint), t.footprint)


def load(name):
    lib, n = name.split(":")
    base = os.path.join(BI.HW, "lib") if lib == BI.NAME else os.path.join(kienv.share(), "footprints")
    fp = pcbnew.FootprintLoad(os.path.join(base, lib + ".pretty"), n)
    if fp is None:
        raise SystemExit("footprint %s not found" % name)
    return fp


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def box(b):
    return [mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())]


def measure(fp):
    pads = []
    for p in fp.Pads():
        b = p.GetBoundingBox()
        pads.append(dict(n=p.GetNumber(), at=[mm(p.GetPosition().x), mm(p.GetPosition().y)], box=box(b), drill=mm(p.GetDrillSize().x),
                         cu=p.IsOnLayer(pcbnew.F_Cu), back=p.IsOnLayer(pcbnew.B_Cu)))
    c = fp.GetCourtyard(pcbnew.F_CrtYd)
    body = None
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE":
            e = box(g.GetBoundingBox())
            body = e if body is None else [min(body[0], e[0]), min(body[1], e[1]), max(body[2], e[2]), max(body[3], e[3])]
    return dict(pads=pads, court=box(c.BBox()) if c.OutlineCount() else None, body=body)


if __name__ == "__main__":
    c = circuit.build()
    names = sorted({fpid(p.type) for p in c.parts.values()} | set(EXTRA))
    out = {n: measure(load(n)) for n in names}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=0)
    print("%d footprints measured" % len(out))
    sys.stdout.flush()
    os._exit(0)
