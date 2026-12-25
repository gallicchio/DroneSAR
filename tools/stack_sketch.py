#!/usr/bin/env python3
"""A stand-in for the digitizer's board, for the picture of the whole stack (tools/render_stack.py runs this with KiCad's Python).

    stack_sketch.py MODEL.json RJ45.kicad_mod OUT.kicad_pcb

**It is not a layout.** Every part of digitizer/gen/circuit.py is there in its real package. The large ones stand where BIG says, each small one as near
as it fits to the parts it is connected to; no track is drawn, and nobody has asked whether it could be routed. What it does show is whether 431 parts
have room on one face of 100 by 58 mm.

The outline, the holes and the connector are the head's (docs/HEAD_INTERFACE.md). The parts are on the face away from the head: the Ethernet jack is
13.5 mm tall, and the header and socket hold the boards 11 mm apart. Places are millimetres from the west and north edges, seen from above.
"""
import json
import os
import sys

import pcbnew

W, H = 100.0, 58.0
HOLES = [(3.5, 3.5), (96.5, 3.5), (3.5, 54.5), (96.5, 54.5)]
# ref -> x, y of the middle of its body, turn in degrees as seen from above
BIG = {
    "J3": (10.2, 15.6, 270), "J1": (9.1, 42.6, 270), "J4": (29.0, 54.2, 180), "J5": (33.5, 4.2, 0), "J6": (48.5, 4.2, 0), "J8": (71.0, 3.0, 90), "J7": (97.0, 27.0, 0),
    "U10": (55.0, 24.5, 0), "U21": (84.5, 27.0, 0), "U22": (71.5, 27.0, 0), "U40": (30.0, 14.5, 0), "U50": (30.0, 42.0, 0),
    "U31": (88.0, 42.5, 0), "U32": (81.5, 42.5, 0), "U33": (75.0, 42.5, 0), "U34": (68.5, 42.5, 0), "U20": (62.0, 38.0, 0),
    "U1": (27.5, 29.2, 0), "L1": (36.5, 29.2, 0), "D1": (5.4, 29.3, 0), "D2": (26.4, 21.9, 0), "Q1": (16.4, 29.3, 0), "C101": (42.0, 42.0, 0),
    "U2": (42.0, 13.0, 0), "U3": (42.0, 21.0, 0), "U60": (84.0, 11.0, 0), "U11": (55.0, 38.0, 0),
}
PACK = {"R": "Resistor_SMD:R_", "C": "Capacitor_SMD:C_", "L": "Inductor_SMD:L_", "F": "Inductor_SMD:L_"}
SIZE = {"0402": "0402_1005Metric", "0603": "0603_1608Metric", "0805": "0805_2012Metric", "1206": "1206_3216Metric", "1210": "1210_3225Metric"}
STAND_IN = {"DroneSAR-D:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm": "Package_DFN_QFN:Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm"}
GAP = 0.20                                                          # between the parts' own outlines
MM = pcbnew.FromMM


def load(part, rj45):
    name = part["footprint"]
    if name.endswith("RJ45_Hanrun_HR911130A"):
        folder, fp = os.path.split(rj45)
        return pcbnew.FootprintLoad(folder, fp[:-len(".kicad_mod")])
    if name in SIZE:
        name = PACK[part["ref"][0]] + SIZE[name]
    lib, fp = STAND_IN.get(name, name).split(":")
    got = pcbnew.FootprintLoad(os.path.join(os.environ["KICAD10_FOOTPRINT_DIR"], lib + ".pretty"), fp)
    if got is None:
        raise SystemExit("KiCad has no footprint %s:%s for %s" % (lib, fp, part["ref"]))
    return got


def extent(fp):
    """The part's box on the board, mm: its courtyard, or its pads and drawing where it has none."""
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    yard = fp.GetCourtyard(layer)
    b = yard.BBox() if yard.OutlineCount() else fp.GetBoundingBox(False)
    return [pcbnew.ToMM(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())]


def main():
    model, rj45, out = sys.argv[1:4]
    m = json.load(open(model, encoding="utf-8"))
    parts = {r: dict(p, ref=r) for r, p in m["parts"].items()}
    board = pcbnew.CreateEmptyBoard()
    taken = []                                                      # boxes on the lower face

    def put(ref, x, y, turn, lower=True, middle=True):
        fp = load(parts[ref], rj45)
        fp.SetReference(ref)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)
        if lower:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(turn)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        if middle:
            a = extent(fp)
            fp.Move(pcbnew.VECTOR2I(MM(x - (a[0] + a[2]) / 2), MM(y - (a[1] + a[3]) / 2)))
        return fp

    def free(b, g=GAP):
        if b[0] < 0.5 or b[1] < 0.5 or b[2] > W - 0.5 or b[3] > H - 0.5:
            return False
        return all(b[2] + g <= t[0] or t[2] + g <= b[0] or b[3] + g <= t[1] or t[3] + g <= b[1] for t in taken)

    for x, y in HOLES:
        h = pcbnew.FootprintLoad(os.path.join(os.environ["KICAD10_FOOTPRINT_DIR"], "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        h.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        h.Reference().SetVisible(False)
        h.Value().SetVisible(False)
        board.Add(h)
        taken.append([x - 3.2, y - 3.2, x + 3.2, y + 3.2])
    # the socket: on the upper face, its pin 1 under the header's at (90.2, 54.74), its row of odd pins to the south; its pins come through
    j2 = put("J2", 0, 0, 90, lower=False, middle=False)
    pos = {p.GetNumber(): p.GetPosition() for p in j2.Pads()}
    for turn in (90, 270):
        j2.SetOrientationDegrees(turn)
        pos = {p.GetNumber(): p.GetPosition() for p in j2.Pads()}
        if pos["39"].x < pos["1"].x:
            break
    j2.Move(pcbnew.VECTOR2I(MM(90.2), MM(54.74)) - pos["1"])
    pos = {p.GetNumber(): p.GetPosition() for p in j2.Pads()}
    ys = sorted(pcbnew.ToMM(p.y) for p in pos.values())
    taken.append([90.2 - 48.26 - 1.2, ys[0] - 1.2, 91.4, ys[-1] + 1.2])

    where, clash = {}, []
    for ref, (x, y, turn) in BIG.items():
        b = extent(put(ref, x, y, turn))
        hit = [r for r, t in where.items() if not (b[2] <= t[0] or t[2] <= b[0] or b[3] <= t[1] or t[3] <= b[1])]
        if hit:
            clash.append((ref, hit))
        where[ref] = b
        taken.append(b)
    if clash:
        print("NOTE large parts that touch:", clash)

    nets = {n: sorted({r for r, _ in pins}) for n, pins in m["nets"].items() if len({r for r, _ in pins}) < 14}
    touch = {}
    for n, refs in nets.items():
        for r in refs:
            touch.setdefault(r, []).append(refs)
    rest = [r for r, p in parts.items() if r not in where and r != "J2" and not p["dnp"]]
    size = {}
    for r in rest:
        b = extent(load(parts[r], rj45))
        size[r] = (b[2] - b[0], b[3] - b[1])
    centre = lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    left, failed = set(rest), []
    while left:
        def pull(r):
            """How strongly a part is tied to what already has a place, and where that is."""
            pts = [(1 / len(refs), centre(where[o])) for refs in touch.get(r, []) for o in refs if o in where]
            if not pts:
                pts = [(1e-3, centre(where[o])) for o in where if parts[o]["block"] == parts[r]["block"]] or [(1e-6, (W / 2, H / 2))]
            s = sum(w for w, _ in pts)
            return s, sum(w * p[0] for w, p in pts) / s, sum(w * p[1] for w, p in pts) / s
        big = max(size[r][0] * size[r][1] for r in left)
        pool = [r for r in left if size[r][0] * size[r][1] > 0.6 * big]      # the larger first, among them the one most tied
        r = max(sorted(pool), key=lambda q: pull(q)[0])
        _, cx, cy = pull(r)
        left.discard(r)
        best = None
        for ix in range(int((W - 1) / 0.25)):
            x = 0.5 + ix * 0.25
            if best and abs(x - cx) >= best[0]:
                continue
            for iy in range(int((H - 1) / 0.25)):
                y = 0.5 + iy * 0.25
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if best and d >= best[0]:
                    continue
                for turn in (0, 90):
                    w, h = size[r] if turn == 0 else size[r][::-1]
                    if free([x - w / 2, y - h / 2, x + w / 2, y + h / 2]):
                        best = (d, x, y, turn)
                        break
        if best is None:
            failed.append(r)
            continue
        b = extent(put(r, *best[1:]))
        where[r] = b
        taken.append(b)

    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetStart(pcbnew.VECTOR2I(0, 0))
    edge.SetEnd(pcbnew.VECTOR2I(MM(W), MM(H)))
    edge.SetCornerRadius(MM(2))
    edge.SetWidth(MM(0.1))
    board.Add(edge)
    for layer, x, y, size_, words in ((pcbnew.F_SilkS, 30, 20, 4.0, "DroneSAR-D"), (pcbnew.F_SilkS, 30, 26, 1.6, "a sketch: this board has no layout yet")):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(words)
        t.SetLayer(layer)
        t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        t.SetTextSize(pcbnew.VECTOR2I(MM(size_), MM(size_)))
        t.SetTextThickness(MM(size_ * 0.14))
        board.Add(t)
    board.GetDesignSettings().SetBoardThickness(MM(1.6))
    pcbnew.SaveBoard(out, board)
    used = sum((b[2] - b[0]) * (b[3] - b[1]) for b in where.values())
    print("%d parts placed, %d found no room %s; their outlines fill %.0f %% of the lower face" % (len(where) + 1, len(failed), failed[:12], 100 * used / (W * H)))


main()
