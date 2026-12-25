#!/usr/bin/env python3
"""Every footprint the digitizer uses, measured by KiCad itself: pads, courtyard and body, in the footprint's own frame (mm, y down), and hardware/fp-lib-table.

    python3 digitizer/gen/fp_geometry_d.py        writes digitizer/build/fp_geometry.json (a few seconds)

The placement (dplace.py) works from this file and never from remembered sizes. Runs itself again inside KiCad's Python.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
sys.path.append(BI.TOOLS)
import kienv                                                            # noqa: E402
OUT = os.path.join(BI.ROOT, "build", "fp_geometry.json")
HOLE = "MountingHole:MountingHole_3.2mm_M3"
SIZES = {"0402": "0402_1005Metric", "0603": "0603_1608Metric", "0805": "0805_2012Metric", "1206": "1206_3216Metric", "1210": "1210_3225Metric"}
FOLDER = {"R": "Resistor_SMD:R_", "C": "Capacitor_SMD:C_", "L": "Inductor_SMD:L_"}


def foot(part):
    """The footprint of a circuit's part: a bare size (0402) takes the library of its kind."""
    f = part.type.footprint
    return FOLDER[part.type.prefix[0]] + SIZES[f] if f in SIZES else f


def names():
    import circuit
    c = circuit.build()
    return sorted({foot(p) for p in c.parts.values()} | {HOLE, BI.NAME + ":C_0402_BGA"})


def main():
    if "--inside" not in sys.argv:
        r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"], capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode:
            sys.stderr.write(r.stderr[-3000:])
        return r.returncode
    import pcbnew
    mm = pcbnew.ToMM
    out = {}
    for name in names():
        lib, n = name.split(":")
        base = os.path.join(BI.HW, "lib") if lib == BI.NAME else os.path.join(kienv.share(), "footprints")
        fp = pcbnew.FootprintLoad(os.path.join(base, lib + ".pretty"), n)
        if fp is None:
            raise SystemExit("KiCad has no footprint " + name)
        box = lambda b: [round(mm(v), 4) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())]                 # noqa: E731
        pads = []
        for p in fp.Pads():
            q, b = p.GetPosition(), p.GetBoundingBox()
            pads.append([p.GetNumber(), round(mm(q.x), 4), round(mm(q.y), 4), *box(b), round(mm(p.GetDrillSize().x), 3), int(p.IsOnLayer(pcbnew.F_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH),
                         round(mm(p.GetDrillSize().y), 3)])
        yard = fp.GetCourtyard(pcbnew.F_CrtYd)
        body = None
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE":
                b = box(g.GetBoundingBox())
                body = b if body is None else [min(body[0], b[0]), min(body[1], b[1]), max(body[2], b[2]), max(body[3], b[3])]
        out[name] = dict(pads=pads, court=box(yard.BBox()) if yard.OutlineCount() else body, body=body)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"))
    libs = sorted({n.split(":")[0] for n in out} - {BI.NAME})
    with open(os.path.join(BI.HW, "fp-lib-table"), "w") as f:
        f.write("(fp_lib_table\n\t(version 7)\n" + "".join('\t(lib (name "%s") (type "KiCad") (uri "%s/%s.pretty") (options "") (descr "%s"))\n'
                % (n, "${KIPRJMOD}/lib" if n == BI.NAME else "${KICAD10_FOOTPRINT_DIR}", n, "this board's" if n == BI.NAME else "KiCad's own") for n in sorted(libs + [BI.NAME])) + ")\n")
    print("%d footprints -> %s" % (len(out), os.path.relpath(OUT, BI.REPO)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
