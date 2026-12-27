#!/usr/bin/env python3
"""What runs under a connector's grounded metal, on the face the connector stands on?

    python3 tools/under_metal.py            both boards, then the planted faults; exit 1 on a fault (5 s)

Solder mask is paint, some 20 um of it. A metal body that lies on it is one scratch or one burr away from every track beneath, and the body is at ground. So
under each piece of metal below no copper of another net than ground may lie on that face, unless silkscreen ink covers it too: a second coat (CostasLink-FMC's
cure, 2026-12-24, for boards whose copper stands). **The jack's own signal is such a net**: its body is ground and its pin is not. Within `free` of the pin the
jack has its insulator, and the ink stays 0.15 mm off every opening in the mask.
Not listed, with the reason: the four edge jacks stand past the edge, on ground lands; the shield frames' feet have their own check in docs/LAYOUT.md; the
Ethernet jack's shield ends at its sides, plastic lies on the board; XT60, GH and the pin rows are plastic.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=ROOT, stderr=subprocess.DEVNULL))

import pcbnew                                                           # noqa: E402

BOARDS = {"head": "head/hardware/DroneSAR-C.kicad_pcb", "digitizer": "digitizer/hardware/DroneSAR-D.kicad_pcb"}
# footprint: (the metal on the board, mm from the footprint's middle: x0, y0, x1, y1; mm round the pin that are insulator; from where)
METAL = {
    "MMCX_Vertical_THT_4Legs": ((-1.8, -1.8, 1.8, 1.8), 0.96, "the base is 3.6 mm square and flat: dl-mmcx-ke-180_C2894792.pdf, bwmmcx-ke_C5137198.pdf page 6; its insulator is drawn 2.3 mm wide"),
    "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal": ((-4.47, -3.1, 4.47, 3.675), 0.0, "the shell, 8.94 mm wide, from the contacts' pads to its mouth, some 0.15 mm over the board: usb4105_C5184243.pdf"),
}
CLEAR = 0.21                                                            # ink to a pad's copper: 0.15 to the mask's opening, which is up to 0.05 wider, and rounding
EPS = 0.002                                                             # mm2 that count as nothing


def poly(points):
    s = pcbnew.SHAPE_POLY_SET()
    s.NewOutline()
    for p in points:
        s.Append(int(p.x), int(p.y))
    return s


def metal(f):
    (x0, y0, x1, y1), free, _ = METAL[str(f.GetFPID().GetLibItemName())]
    at = lambda x, y: f.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))      # noqa: E731
    s = poly([at(x0, y0), at(x1, y0), at(x1, y1), at(x0, y1)])
    s.Rotate(f.GetOrientation(), f.GetPosition())
    return s


def bodies(board):
    return [f for f in board.GetFootprints() if str(f.GetFPID().GetLibItemName()) in METAL]


def face(f):
    return (pcbnew.B_Cu, pcbnew.B_SilkS) if f.IsFlipped() else (pcbnew.F_Cu, pcbnew.F_SilkS)


def shape(item, layer, more=0.0):
    s = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, pcbnew.FromMM(more), pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
    return s


def coat(board, f):
    """The ink for one body: its metal without what must stay clear of the pads."""
    s, cu = metal(f), face(f)[0]
    for p in f.Pads():
        s.BooleanSubtract(shape(p, cu, CLEAR))
    s.Simplify()
    return s


def lay(board, refs):
    """Ink under these bodies (head/gen/silk.py calls it). One polygon each, or as many as the pads leave."""
    n = 0
    for f in bodies(board):
        if f.GetReference() in refs:
            s = coat(board, f)
            s.Fracture()
            for k in range(s.OutlineCount()):
                d = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
                d.SetPolyShape(pcbnew.SHAPE_POLY_SET(s.Outline(k)))
                d.SetLayer(face(f)[1])
                d.SetFilled(True)
                d.SetWidth(0)
                board.Add(d)
            n += 1
    return n


def check(board, ink=True):
    bad, seen, under = [], 0, 0
    for f in bodies(board):
        seen += 1
        cu, silk = face(f)
        area, free = metal(f), METAL[str(f.GetFPID().GetLibItemName())][1]
        if free:
            pin = next(p for p in f.Pads() if p.GetNetname() != "GND")
            hole = pcbnew.SHAPE_POLY_SET()
            pcbnew_circle = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
            pcbnew_circle.SetCenter(pin.GetPosition())
            pcbnew_circle.SetEnd(pin.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(free), 0))
            pcbnew_circle.SetFilled(True)
            pcbnew_circle.SetWidth(0)
            pcbnew_circle.TransformShapeToPolygon(hole, cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
            area.BooleanSubtract(hole)
        if ink:
            for d in board.GetDrawings():
                if d.GetClass() == "PCB_SHAPE" and d.GetLayer() == silk and d.GetShape() == pcbnew.SHAPE_T_POLY and d.IsSolidFill():
                    area.BooleanSubtract(d.GetPolyShape())
        others = [(t, t.GetNetname(), t.GetClass()[4:].lower()) for t in board.GetTracks()]
        others += [(p, p.GetNetname(), "pad %s of %s" % (p.GetNumber(), g.GetReference())) for g in board.GetFootprints() for p in g.Pads()
                   if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]              # a peg's hole has no copper
        others += [(z, z.GetNetname(), "pour") for z in board.Zones() if not z.GetIsRuleArea()]
        for it, net, what in others:
            if net == "GND" or not it.IsOnLayer(cu) or not it.GetBoundingBox().Intersects(area.BBox()):
                continue
            s = it.GetFilledPolysList(cu).CloneDropTriangulation() if what == "pour" else shape(it, cu)
            s.BooleanIntersection(area)
            if s.Area() / 1e12 > EPS:
                under += 1
                bad.append("%s %s lies bare under %s, %.2f mm2" % (net or "a pad without a net", what, f.GetReference(), s.Area() / 1e12))
    return bad, seen


def track(board, f, net, layer):
    t = pcbnew.PCB_TRACK(board)
    c = metal(f).BBox().Centre()
    t.SetStart(c + pcbnew.VECTOR2I(pcbnew.FromMM(-1.0), pcbnew.FromMM(1.45)))
    t.SetEnd(c + pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.45)))
    t.SetWidth(pcbnew.FromMM(0.15))
    t.SetLayer(layer)
    t.SetNet(board.FindNet(net))
    board.Add(t)


def main():
    rc = 0
    for name, path in BOARDS.items():
        board = pcbnew.LoadBoard(os.path.join(ROOT, path))
        bad, seen = check(board)
        print("%s: %d connectors with metal on the board, %s" % (name, seen, "nothing but ground or inked copper under them" if not bad else "FAILED:\n   " + "\n   ".join(bad)))
        rc |= bool(bad) or not seen
        # planted: without its ink the head must fail at every jack; a track of a supply under the metal must be found on either board
        cases = []
        if name == "head":
            bare = {b.split(" under ")[1].split(",")[0] for b in check(board, ink=False)[0]}
            cases.append(("the ink left out", len(bare) >= seen - 1))
        f = bodies(board)[0]
        track(board, f, {"head": "3V3_D", "digitizer": "3V3"}[name], face(f)[0])
        cases.append(("a supply's track under %s" % f.GetReference(), any("3V3" in b for b in check(board, ink=False)[0])))
        for what, ok in cases:
            print("   planted, %s: %s" % (what, "found" if ok else "NOT FOUND"))
            rc |= not ok
    return int(rc)


if __name__ == "__main__":
    rc = main()
    sys.stdout.flush()
    os._exit(rc)                                                        # KiCad's Python crashes now and then while it takes itself down
