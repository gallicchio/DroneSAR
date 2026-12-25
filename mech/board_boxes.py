#!/usr/bin/env python3
"""What the mechanics need to know of a board, asked of its file: every part's box, the connectors' pads, the pins that come through. Run by KiCad's
Python (mech/build.py does): board_boxes.py BOARD.kicad_pcb OUT.json [below]. Millimetres from the west and north edges, seen from above.
below: the file is drawn as seen from below, turned over about the east-west axis, as the digitizer's is (its F.Cu is the lower face, its y runs from the
south); it is turned back here, so that everything after this reads both boards in one frame."""
import json
import sys

import pcbnew

mm = pcbnew.ToMM


def main():
    below = "below" in sys.argv[3:]
    b = pcbnew.LoadBoard(sys.argv[1])
    edge = None
    for d in b.GetDrawings():                                           # the outline's own middle line, not its stroke
        if d.GetLayer() == pcbnew.Edge_Cuts:
            e = d.GetBoundingBox()
            e.Inflate(-d.GetWidth() // 2)
            edge = e if edge is None else edge
            edge.Merge(e)
    ox, oy = mm(edge.GetLeft()), mm(edge.GetTop())
    out = {"size": [round(mm(edge.GetWidth()), 3), round(mm(edge.GetHeight()), 3)], "below": below, "parts": {}}
    for f in b.GetFootprints():
        lower = f.IsFlipped()
        body = None
        for g in f.GraphicalItems():
            if g.GetLayer() == (pcbnew.B_Fab if lower else pcbnew.F_Fab) and g.GetClass() == "PCB_SHAPE":
                bb = g.GetBoundingBox()
                bb.Inflate(-g.GetWidth() // 2)
                body = bb if body is None else body
                body.Merge(bb)
        if body is None:
            body = f.GetBoundingBox(False)
        pads = [[p.GetNumber(), round(mm(p.GetPosition().x) - ox, 3), round(mm(p.GetPosition().y) - oy, 3), round(mm(p.GetDrillSizeX()), 3)] for p in f.Pads()]
        ref = f.GetReference() or "?"
        while ref in out["parts"]:
            ref += "'"
        out["parts"][ref] = {"name": f.GetFPIDAsString().split(":")[-1], "value": f.GetValue(), "lower": lower, "turn": f.GetOrientationDegrees(),
                             "box": [round(v, 3) for v in (mm(body.GetLeft()) - ox, mm(body.GetTop()) - oy, mm(body.GetRight()) - ox, mm(body.GetBottom()) - oy)],
                             "pads": pads if ref[0] in "JH" or any(p[3] > 0.35 for p in pads) else []}
    if below:
        h = out["size"][1]
        for p in out["parts"].values():
            x0, y0, x1, y1 = p["box"]
            p["box"] = [x0, round(h - y1, 3), x1, round(h - y0, 3)]
            p["pads"] = [[n, x, round(h - y, 3), d] for n, x, y, d in p["pads"]]
            p["lower"] = not p["lower"]
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), indent=0)
    print("%s: %d parts, %s mm" % (sys.argv[1].split("/")[-1], len(out["parts"]), out["size"]))


main()
