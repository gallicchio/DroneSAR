#!/usr/bin/env python3
"""One net's copper on the finished board as plain polygons, for the solvers: python3 tools/copper_dump.py NET out.json   (KiCad's Python)"""
import json
import math
import os
import sys

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import board_info as BI                                                 # noqa: E402
import place as PL                                                      # noqa: E402

ORIGIN = (150.0, 100.0)                                 # gen/board.py


def main():
    net, out = sys.argv[1:3]
    board = pcbnew.LoadBoard(os.environ.get("EM_BOARD") or BI.PCB)
    mm = lambda v: pcbnew.ToMM(v)                       # noqa: E731
    xy = lambda p: [round(mm(p.x) - ORIGIN[0], 4), round(mm(p.y) - ORIGIN[1], 4)]          # noqa: E731
    shapes, vias, pads = [], [], []

    def add(poly, layer):
        for k in range(poly.OutlineCount()):
            rings = [poly.Outline(k)] + [poly.Hole(k, h) for h in range(poly.HoleCount(k))]
            shapes.append(dict(layer=layer, rings=[[xy(r.CPoint(i)) for i in range(r.PointCount())] for r in rings]))
    for z in board.Zones():
        if z.GetNetname() == net and not z.GetIsRuleArea():
            for L in z.GetLayerSet().Seq():
                add(z.GetFilledPolysList(L), board.GetLayerName(L))
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            vias.append(xy(t.GetPosition()))
            x, y = vias[-1]
            for L in ("F.Cu", "B.Cu"):
                shapes.append(dict(layer=L, rings=[[[x + 0.225 * math.cos(a * math.pi / 8), y + 0.225 * math.sin(a * math.pi / 8)] for a in range(16)]]))
        else:
            q = pcbnew.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(q, t.GetLayer(), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
            add(q, board.GetLayerName(t.GetLayer()))
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            ls = [board.GetLayerName(L) for L in p.GetLayerSet().CuStack()]
            for L in ls:
                q = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(q, board.GetLayerID(L), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                add(q, L)
            pads.append(dict(ref=f.GetReference(), num=p.GetNumber(), at=xy(p.GetPosition()), layers=ls))
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                vias.append(xy(p.GetPosition()))
    json.dump(dict(net=net, w=PL.W, h=PL.H, shapes=shapes, vias=vias, pads=pads), open(out, "w"))
    sys.stdout.flush()
    os._exit(0)


main()
