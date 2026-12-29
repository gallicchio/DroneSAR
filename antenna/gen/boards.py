#!/usr/bin/env python3
"""The panel's two boards as KiCad files, from the same numbers the field solver was given (panel.py). Never edit the files by hand.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/gen/boards.py            writes antenna/hardware/, runs KiCad's rules, plots gerbers into antenna/build/ and holds the
                                         plotted copper against panel.py's (15 s)
    $PY antenna/gen/boards.py prove      plants faults in the plotted copper and sees that the comparison finds them
    $PY antenna/gen/boards.py band=x     the same for the trial panel at 10.0 to 10.5 GHz: DroneSAR-X_trial_feed and _patch (docs/XBAND.md). band=x prove: its proof

    DroneSAR-A_feed     RO4350B 0.508 mm, two layers. F.Cu: the ground plane with the slots, towards the patches. B.Cu: lines and jacks
    DroneSAR-A_patch    FR-4 0.6 mm. B.Cu: four patches, towards the feed board. F.Cu: nothing; its silkscreen is what the world sees.
                        No solder mask within BARE mm of a patch, on either face: 0.03 mm of it on both would move the patches 45 to 50 MHz down
                        (antenna/sim/tol_join.py), its thickness is nobody's promise, and the solves that the sizes come from have none

It runs the drawing part inside KiCad's own Python (tools/kienv.py).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
ROOT = os.path.dirname(ANT)
HW, BUILD = os.path.join(ANT, "hardware"), os.path.join(ANT, "build")
LIB = os.path.join(HW, "DroneSAR-A.pretty")
XB = "band=x" in sys.argv                               # the trial panel for 10 GHz
NAME = "DroneSAR-X_trial" if XB else "DroneSAR-A"
FEED, PATCH = os.path.join(HW, NAME + "_feed.kicad_pcb"), os.path.join(HW, NAME + "_patch.kicad_pcb")
SHAPES = os.path.join(BUILD, "panel_x.json" if XB else "panel.json")
REV, DATE = "A", "2026-12-29"
BARE = 3.0 if XB else 5.0                                # mm round each patch without solder mask
ORIGIN = (150.0, 100.0)                                 # the panel's centre on KiCad's page; KiCad's y is ours upside down
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)


# ---------------------------------------------------------------------------------------------- inside KiCad's Python
def inside():
    import pcbnew
    mm = lambda v: pcbnew.FromMM(float(v))                                         # noqa: E731
    at = lambda x, y: pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] - y))        # noqa: E731
    g = json.load(open(SHAPES))
    p = g["p"]
    F, B = pcbnew.F_Cu, pcbnew.B_Cu

    class Board:
        def __init__(self, thick, title):
            self.b = b = pcbnew.BOARD()
            b.SetCopperLayerCount(2)
            ds = b.GetDesignSettings()
            ds.SetBoardThickness(mm(thick))
            ds.m_TrackMinWidth, ds.m_ViasMinSize, ds.m_MinThroughDrill = mm(0.2), mm(0.5), mm(0.3)
            ds.m_CopperEdgeClearance, ds.m_HoleClearance, ds.m_MinClearance = mm(0.3), mm(0.25), mm(0.2)
            tb = b.GetTitleBlock()
            tb.SetTitle(title), tb.SetRevision(REV), tb.SetDate(DATE)
            self.nets = {}

        def net(self, name):
            if name not in self.nets:
                self.nets[name] = pcbnew.NETINFO_ITEM(self.b, name)
                self.b.Add(self.nets[name])
            return self.nets[name]

        def poly(self, pts, layer, net=None, width=0.0, fill=True):
            s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_POLY)
            c = pcbnew.SHAPE_LINE_CHAIN()
            for x, y in pts:
                c.Append(at(x, y))
            c.SetClosed(True)
            q = pcbnew.SHAPE_POLY_SET()
            q.AddOutline(c)
            s.SetPolyShape(q)
            s.SetFilled(fill)
            s.SetWidth(mm(width))
            s.SetLayer(layer)
            if net:
                s.SetNet(self.net(net))
            self.b.Add(s)
            return s

        def zone(self, pts, layer, net):
            z = pcbnew.ZONE(self.b)
            z.SetLayer(layer)
            z.Outline().NewOutline()
            for x, y in pts:
                v = at(x, y)
                z.Outline().Append(v.x, v.y)
            z.SetNet(self.net(net))
            z.SetMinThickness(mm(0.1))
            z.SetLocalClearance(mm(0.2))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
            z.SetZoneName("%s %s" % (net, "ground plane" if layer == F else "under a jack"))
            self.b.Add(z)
            return z

        def cut(self, pts, layer, name):
            """A rule area: no pour here, whatever else the rules say."""
            z = pcbnew.ZONE(self.b)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowZoneFills(True)
            for f in ("SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads", "SetDoNotAllowFootprints"):
                getattr(z, f)(False)
            z.SetLayer(layer)
            z.SetZoneName(name)
            z.Outline().NewOutline()
            for x, y in pts:
                v = at(x, y)
                z.Outline().Append(v.x, v.y)
            self.b.Add(z)

        def via(self, x, y, drill, pad, net):
            v = pcbnew.PCB_VIA(self.b)
            v.SetPosition(at(x, y))
            v.SetDrill(mm(drill))
            v.SetWidth(mm(pad))
            v.SetNet(self.net(net))
            self.b.Add(v)

        def footprint(self, name, ref, x, y, nets, back=False, turn=0.0):
            f = pcbnew.FootprintLoad(LIB, name)
            assert f, name
            f.SetReference(ref)
            f.SetPosition(at(x, y))
            self.b.Add(f)
            if back:
                f.Flip(at(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(turn)
            f.Reference().SetVisible(False)
            f.Value().SetVisible(False)
            for q in f.Pads():
                if q.GetNumber() in nets:
                    q.SetNet(self.net(nets[q.GetNumber()]))
            f.SetFPID(pcbnew.LIB_ID("DroneSAR-A", name))
            return f

        def text(self, s, x, y, layer, size=1.0, turn=0.0, bold=False):
            t = pcbnew.PCB_TEXT(self.b)
            t.SetText(s)
            t.SetPosition(at(x, y))
            t.SetLayer(layer)
            t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
            t.SetTextThickness(mm(max(0.15, size * (0.18 if bold else 0.15))))
            t.SetTextAngleDegrees(turn)
            t.SetMirrored(layer in (pcbnew.B_SilkS,))
            self.b.Add(t)

        def outline(self):
            h, r = p["size"] / 2, p["corner"]
            pts = [((-h + r, h), (h - r, h)), ((h, h - r), (h, -h + r)), ((h - r, -h), (-h + r, -h)), ((-h, -h + r), (-h, h - r))]
            for a, c in pts:
                s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
                s.SetStart(at(*a)), s.SetEnd(at(*c)), s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
                self.b.Add(s)
            k = r * (1 - math.sqrt(0.5))
            for sx, sy, s0, e0 in ((1, 1, (h - r, h), (h, h - r)), (1, -1, (h, -h + r), (h - r, -h)), (-1, -1, (-h + r, -h), (-h, -h + r)), (-1, 1, (-h, h - r), (-h + r, h))):
                s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC)
                s.SetArcGeometry(at(*s0), at(sx * (h - k), sy * (h - k)), at(*e0))
                s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
                self.b.Add(s)

        def arrow(self, layer, x, y, size=3.0):
            self.poly([(x, y + size), (x - size * 0.6, y), (x + size * 0.6, y)], layer)

        def save(self, path):
            pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())
            pcbnew.SaveBoard(path, self.b)

    # ---- the feed board
    b = Board(p["h"], NAME + " feed board")
    b.outline()
    b.zone(g["ground"], F, "GND")
    for i, q in enumerate(g["slots"]):
        b.cut(q, F, "slot %d" % (i + 1))
    for q in g["cpw"]:
        b.cut(q, F, "round a jack's line")
    for n in "HV":
        for q in g["back"][n]:
            b.poly(q, B, n)
        for q in g["front_sig"][n]:
            b.poly(q, F, n)
        b.zone(g["back_gnd"][n], B, "GND")
        b.cut(g["anti_b"][n], B, "round the pin")
        b.via(*g["sig_vias"][n], p["via_drill"], p["via_pad"], n)
        x, y = g["jacks"][n]
        b.footprint("SMA_Samtec_SMA-J-P-H-ST-TH1_front-soldered", "J" + n, x, y, {"1": n, "2": "GND"}, back=True)
        x, y = g["dc_ends"][n]
        b.footprint("DC_short", "NT" + n, x, y, {"1": n, "2": "GND"})
    for x, y in g["gnd_vias"]:
        b.via(x, y, p["gv_drill"], p["gv_pad"], "GND")
    for i, (x, y, d) in enumerate(g["holes"]):
        b.footprint("M3_grounded", "H%d" % (i + 1), x, y, {"1": "GND"})
    for i, (x, y, d) in enumerate(g["posts"]):
        b.footprint("M2.5_post", "H%d" % (i + 5), x, y, {})
    S, f = pcbnew.B_SilkS, pcbnew.F_SilkS
    if XB:
        ink_x(b, g, S, f)
    else:
        ink_a(b, g, S, f)
    b.save(FEED)

    # ---- the patch board
    b = Board(p["tp"], NAME + " patch board")
    b.outline()
    for i, q in enumerate(g["patches"]):
        b.poly(q, B, "PATCH%d" % (i + 1))
        for layer in (pcbnew.F_Mask, pcbnew.B_Mask):                                # a window in the mask on both faces, which also shows where the patch is
            b.poly(g["windows"][i], layer)
    for i, (x, y, d) in enumerate(g["holes"]):
        b.footprint("M3_plain", "H%d" % (i + 1), x, y, {})
    for i, (x, y, d) in enumerate(g["posts"]):
        b.footprint("M2.5_post", "H%d" % (i + 5), x, y, {})
    h = p["size"] / 2
    if XB:                                                                          # its windows meet: ink only on the rim
        b.arrow(f, 0.0, h - 5.0, 2.6)
        b.text("TOP", 5.0, h - 3.6, f, 1.6, bold=True)
        b.text("DroneSAR-X trial  10.0-10.5 GHz  H + V", 0.0, -h + 3.6, f, 1.0)
        b.text("this side out;  rev %s, FR-4 %.1f mm" % (REV, p["tp"]), 0.0, -h + 1.8, f, 0.8)
        b.arrow(S, 0.0, h - 5.0, 2.6)
        b.text("TOP", 5.0, h - 3.6, S, 1.6, bold=True)
        b.text("THIS SIDE TO THE FEED BOARD, %.1f mm" % p["gap"], 0.0, -h + 2.8, S, 1.0)
    else:
        b.arrow(f, 0.0, 38.6, 4.0)
        b.text("TOP", 6.6, 40.4, f, 2.2, bold=True)
        b.text("DroneSAR", 0.0, 1.5, f, 2.4, bold=True)                             # between the rows: ink on bare laminate does not hold
        b.text("A  %.2f-%.3f GHz  H + V" % (5.65, 5.925), 0.0, -2.6, f, 1.0)
        b.text("this side out;  patch board rev %s, FR-4 0.6 mm" % REV, 0.0, -40.6, f, 1.0)
        b.arrow(S, 0.0, 40.2, 2.6)
        b.text("TOP", 5.4, 41.3, S, 1.6, bold=True)
        b.text("THIS SIDE TO THE FEED BOARD, 3.0 mm", 0.0, -40.6, S, 1.0)
    b.save(PATCH)


def ink_x(b, g, S, f):
    """The trial panel's feed board: what its two faces say."""
    h = g["p"]["size"] / 2
    b.arrow(S, 0.0, h - 5.0, 2.6)
    b.text("TOP", 5.0, h - 3.6, S, 1.6, bold=True)
    b.text("DroneSAR-X trial feed  rev %s" % REV, 0.0, -h + 3.4, S, 1.0)
    b.text("RO4350B 0.508 mm; cut pins and legs to 0.5 mm in front", 0.0, -h + 1.6, S, 0.8)
    for n in "HV":
        x, y = g["jacks"][n]
        b.text(n, x + 5.4, y, S, 2.0, bold=True)
    b.arrow(f, 0.0, h - 5.0, 2.6)
    b.text("TOP", 5.0, h - 3.6, f, 1.6, bold=True)
    b.text("FRONT: patches %.1f mm above this side" % g["p"]["gap"], 0.0, -h + 3.4, f, 1.0)
    b.text("pins and legs 0.5 mm high at most", 0.0, -h + 1.6, f, 0.8)


def ink_a(b, g, S, f):
    b.arrow(S, 0.0, 40.2, 2.6)
    b.text("TOP", 5.4, 41.3, S, 1.6, bold=True)
    b.text("DroneSAR-A  feed board  rev %s" % REV, 21.5, 41.6, S, 1.0)
    b.text("RO4350B 0.508 mm", 21.5, 39.9, S, 0.8)
    jx, jy = g["jacks"]["H"]
    b.text("H", jx + 5.6, jy + 0.2, S, 2.4, bold=True)
    b.text("field along the track", jx + 14.2, jy + 0.9, S, 0.8)
    b.text("shell to pin: a short at DC, by design", jx + 18.6, jy - 0.8, S, 0.8)
    jx, jy = g["jacks"]["V"]
    b.text("V", jx + 5.6, jy - 2.6, S, 2.4, bold=True)
    b.text("field up", jx + 9.4, jy - 2.8, S, 0.8)
    b.text("cut the jacks' pins and legs to 0.8 mm in front", 14.0, -41.2, S, 0.8)
    b.arrow(f, 0.0, 40.2, 2.6)
    b.text("TOP", 5.4, 41.3, f, 1.6, bold=True)
    b.text("FRONT: patches 3.0 mm above this side", 0.0, -34.0, f, 1.0)
    b.text("pins and legs 0.8 mm high at most", 0.0, -36.0, f, 1.0)


# ---------------------------------------------------------------------------------------------- footprints, by hand from the drawings
def footprints(p):
    os.makedirs(LIB, exist_ok=True)
    head = '(footprint "%s"\n\t(version 20241229)\n\t(generator "antenna/gen/boards.py")\n\t(layer "F.Cu")\n\t(descr "%s")\n\t(attr %s)\n'
    txt = ('\t(property "Reference" "REF**" (at 0 %.2f 0) (layer "F.SilkS") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n'
           '\t(property "Value" "%s" (at 0 %.2f 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))\n')

    def write(name, descr, attr, body):
        with open(os.path.join(LIB, name + ".kicad_mod"), "w") as f:
            f.write(head % (name, descr, attr) + txt % (-6, name, 6) + body + ")\n")
    b = p["base"] / 2
    s = '\t(pad "1" thru_hole circle (at 0 0) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask"))\n' % (p["pin_pad"], p["pin_pad"], p["pin_drill"])
    for i in (-1, 1):
        for j in (-1, 1):
            s += '\t(pad "2" thru_hole circle (at %g %g) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask") (zone_connect 2))\n' % (
                i * p["leg"], j * p["leg"], p["leg_pad"], p["leg_pad"], p["leg_drill"])
    # the base stands on bare copper: the mask open over the whole of it but for the insulator and the pin
    n = 48
    ring = [(p["anti_b"] / 2 * math.cos(2 * math.pi * k / n), p["anti_b"] / 2 * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    for sg in (1, -1):                                                              # two halves, so that no polygon needs a hole
        half = [(sg * abs(x) if abs(x) > 1e-9 else 0.0, y) for x, y in ring if y * 0 == 0 and x * sg >= -1e-9]
        half = sorted(half, key=lambda q: math.atan2(q[1], q[0] * sg))
        pts = [(0, -b), (sg * b, -b), (sg * b, b), (0, b)] + [(x, y) for x, y in reversed(half)]
        s += '\t(fp_poly (pts %s) (stroke (width 0) (type solid)) (fill yes) (layer "F.Mask"))\n' % " ".join("(xy %.4f %.4f)" % q for q in pts)
    s += '\t(fp_rect (start -3.5 -3.5) (end 3.5 3.5) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))\n'
    s += '\t(fp_rect (start -4.0 -4.0) (end 4.0 4.0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    s += '\t(fp_rect (start -3.85 -3.85) (end 3.85 3.85) (stroke (width 0.15) (type solid)) (fill no) (layer "F.SilkS"))\n'
    s += ('\t(model "${KIPRJMOD}/DroneSAR-A.3dshapes/SMA-J-P-H-ST-TH1.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("SMA_Samtec_SMA-J-P-H-ST-TH1_front-soldered", "Samtec SMA-J-P-H-ST-TH1, vertical SMA jack with a flat base; print revision H: holes 1.60 mm on 5.08 mm. "
          "The signal leaves on the side away from the jack; cut the pins there", "through_hole", s)
    s = '\t(net_tie_pad_groups "1,2")\n'
    s += '\t(pad "1" smd circle (at 0 0) (size %g %g) (layers "B.Cu"))\n' % (p["gv_pad"], p["gv_pad"])
    s += '\t(pad "2" thru_hole circle (at 0 0) (size %g %g) (drill %g) (layers "*.Cu") (zone_connect 2))\n' % (p["gv_pad"], p["gv_pad"], p["gv_drill"])
    write("DC_short", "The end of a shorted quarter-wave stub: a via that joins a line to ground at DC, on purpose", "exclude_from_pos_files exclude_from_bom", s)
    write("M3_grounded", "M3 hole, its rim on the ground plane; room for a 7 mm washer", "exclude_from_pos_files exclude_from_bom",
          '\t(pad "1" thru_hole circle (at 0 0) (size 6.4 6.4) (drill 3.2) (layers "*.Cu" "*.Mask") (zone_connect 2))\n'
          '\t(fp_circle (center 0 0) (end 3.6 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n')
    write("M3_plain", "M3 hole, no copper", "exclude_from_pos_files exclude_from_bom",
          '\t(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask"))\n'
          '\t(fp_circle (center 0 0) (end 3.6 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n')
    write("M2.5_post", "M2.5 hole for a nylon screw through a 3.0 mm nylon spacer", "exclude_from_pos_files exclude_from_bom",
          '\t(pad "" np_thru_hole circle (at 0 0) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask"))\n'
          '\t(fp_circle (center 0 0) (end 3.1 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n')
    sh = os.path.join(HW, "DroneSAR-A.3dshapes")
    os.makedirs(sh, exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
    import models3d as M
    a = 0.508 + 0.8                                                                 # the legs as they are to be cut
    body = [M.box(-3.5, -3.5, 0.0, 3.5, 3.5, 1.75, M.GOLD)]
    body += [M.box(i * 2.54 - 0.51, j * 2.54 - 0.51, -a, i * 2.54 + 0.51, j * 2.54 + 0.51, 0.0, M.GOLD) for i in (-1, 1) for j in (-1, 1)]
    pitch, tip, root = 25.4 / 36, 3.17, 2.78
    turns = [(3.9 + k * pitch / 2, tip if k % 2 else root) for k in range(int((9.2 - 3.9) / (pitch / 2)) + 1)]
    body += [M.lathe([(1.75, 3.1), (3.5, 3.1), (3.9, root)] + turns[1:] + [(9.3, 2.9), (9.55, 2.8), (9.55, 2.3), (7.6, 2.3)], M.GOLD, axis="z"),
             M.lathe([(7.6, 2.3), (7.6, 0.64)], M.PTFE, axis="z"),
             M.lathe([(-a, 0.0), (-a, 0.635), (7.63, 0.635), (7.63, 0.47), (5.6, 0.47), (5.6, 0.0)], M.GOLD, axis="z")]
    models(body, os.path.join(sh, "SMA-J-P-H-ST-TH1.wrl"))


def numbers():
    """panel.py's geometry as lists of points for KiCad's Python, which has no shapely."""
    import panel
    from shapely.geometry import Point
    p = panel.case(["band=x"] if XB else [])
    g = panel.geometry(p)
    ring = lambda q: [(round(x, 5), round(y, 5)) for x, y in list(q.exterior.coords)[:-1]]      # noqa: E731
    many = lambda s: [ring(q) for q in getattr(s, "geoms", [s])]                                # noqa: E731
    h = p["size"] / 2 - 0.3
    r = p["corner"]
    k = 0.3 * (r - 0.3)
    front = {n: [ring(q) for q in getattr(g["front_sig"], "geoms", [g["front_sig"]]) if q.distance(Point(g["jacks"][n])) < 0.1] for n in "HV"}
    x = [q.bounds for q in g["patches"]]
    windows = [[(a - BARE, b - BARE), (c + BARE, b - BARE), (c + BARE, d + BARE), (a - BARE, d + BARE)] for a, b, c, d in x]
    return p, g, dict(
        windows=windows, p=p, ground=[(-h + k, h), (h - k, h), (h, h - k), (h, -h + k), (h - k, -h), (-h + k, -h), (-h, -h + k), (-h, h - k)],
        slots=[ring(q) for q in g["slots"]], cpw=[q for s in g["cpw"] for q in many(s)], back={n: many(g["back"][n]) for n in "HV"}, front_sig=front,
        back_gnd={n: ring(q.convex_hull) for n, q in zip("HV", g["back_gnd"])},
        anti_b={n: ring(Point(g["jacks"][n]).buffer(p["anti_b"] / 2, 32)) for n in "HV"},
        sig_vias=dict(zip("HV", g["sig_vias"])), jacks=g["jacks"], dc_ends=g["dc_ends"],
        gnd_vias=[v for v in g["gnd_vias"] if v not in g["dc_ends"].values()], holes=g["holes"], posts=g["posts"], patches=[ring(q) for q in g["patches"]])


# ---------------------------------------------------------------------------------------------- the plotted copper against the solved
def gerber(path):
    """The copper of one plotted layer as a shapely shape: regions and flashes of round pads, which is all these boards have."""
    import re
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    dark, ap, cur, region, pts, x, y, clear = [], {}, None, False, [], 0.0, 0.0, []
    pol = True
    for ln in open(path):
        ln = ln.strip()
        m = re.match(r"%ADD(\d+)C,([\d.]+)\*%", ln)
        if m:
            ap[m[1]] = float(m[2])
            continue
        if ln.startswith("%ADD"):
            raise ValueError("an aperture this reader does not know: " + ln)
        if ln.startswith("%LP"):
            pol = ln[3] == "D"
        elif ln == "G36*":
            region, pts = True, []
        elif ln == "G37*":
            if len(pts) > 2:
                (dark if pol else clear).append(Polygon(pts).buffer(0))
            region, pts = False, []
        elif re.match(r"D\d\d+\*", ln):
            cur = ap[ln[1:-1]]
        else:
            m = re.match(r"(?:G01)?(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*", ln)
            if not m:
                if re.match(r"G0[23]", ln) or "I" in ln[:20] and ln.startswith("X"):
                    raise ValueError("an arc: " + ln)
                continue
            nx, ny = (int(m[1]) / 1e6 if m[1] else x), (int(m[2]) / 1e6 if m[2] else y)
            if region:
                if m[3] == "2" and len(pts) > 2:
                    (dark if pol else clear).append(Polygon(pts).buffer(0))
                if m[3] == "2":
                    pts = [(nx, ny)]
                else:
                    pts.append((nx, ny))
            elif m[3] == "3":
                dark.append(Point(nx, ny).buffer(cur / 2, 32))
            elif m[3] == "1" and cur > 0.01:
                from shapely.geometry import LineString
                dark.append(LineString([(x, y), (nx, ny)]).buffer(cur / 2, 16))
            x, y = nx, ny
    s = unary_union(dark)
    if clear:
        s = s.difference(unary_union(clear))
    from shapely.affinity import translate
    return translate(s, -ORIGIN[0], ORIGIN[1])                                      # gerbers have y up, the page's corner at 0


def compare(g, plots, tol=0.025):
    """Where the plotted copper and panel.py's differ by a strip wider than twice `tol`. Returns a list of findings."""
    from shapely.geometry import Point, box
    from shapely.ops import unary_union
    p = g["p"]
    disc = lambda pts, d: [Point(q).buffer(d / 2, 32) for q in pts]                # noqa: E731
    legs = [(x + i * p["leg"], y + j * p["leg"]) for x, y in g["jacks"].values() for i in (-1, 1) for j in (-1, 1)]
    vias = disc(g["gnd_vias"], p["gv_pad"])
    m3 = disc([h[:2] for h in g["holes"]], 6.4)
    pins = disc(g["jacks"].values(), p["pin_pad"])
    sig = disc(g["sig_vias"], p["via_pad"])
    h = p["size"] / 2 - 1.2                                                         # the rim, with its rounded corners, is not compared
    frame = box(-h, -h, h, h)
    posts = unary_union(disc([q[:2] for q in g["posts"]], p["post_hole"] + 1.2))
    want = {
        "F": unary_union([g["front_gnd"], g["front_sig"]] + disc(legs, p["leg_pad"]) + vias + m3 + pins + sig).intersection(frame).difference(posts),
        "B": unary_union(list(g["back"].values()) + g["back_gnd"] + disc(legs, p["leg_pad"]) + vias + m3 + pins + sig).intersection(frame).difference(posts),
        "P": unary_union(g["patches"]).intersection(frame)}
    import shapely
    windows = unary_union([box(*q.bounds).buffer(BARE, join_style=2) for q in g["patches"]])
    inner = shapely.difference(windows.buffer(6.0), unary_union(disc([q[:2] for q in g["holes"] + g["posts"]], 8.0)))       # the windows and 6 mm round them, not the holes
    want["MF"] = want["MB"] = windows
    bad = []
    for k, s in plots.items():
        got = s.intersection(frame).difference(posts)
        pairs = (("copper missing", want[k].difference(got)), ("copper too much", got.difference(want[k])))
        if k[0] == "M":
            pairs = (("mask where none may be", inner.intersection(windows).difference(got)), ("no mask where it should be", inner.intersection(got).difference(windows)))
        for what, d in pairs:
            d = d.buffer(-tol)
            for q in getattr(d, "geoms", [d]):
                if not q.is_empty:
                    c = q.representative_point()
                    bad.append("%s: %s at x %+.2f, y %+.2f, %.3f mm2" % ({"F": "feed board, front", "B": "feed board, back", "P": "patch board, back", "MF": "patch board, front mask", "MB": "patch board, back mask"}[k], what, c.x, c.y, q.area))
    return bad


def plots():
    import kienv
    out = os.path.join(BUILD, "gerbers")
    os.makedirs(out, exist_ok=True)
    for b in (FEED, PATCH):
        kienv.run_cli(["pcb", "export", "gerbers", "-o", out, "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", "--no-protel-ext", "--no-netlist", "--no-x2", b])
    n = lambda b, s: gerber(os.path.join(out, os.path.basename(b)[:-10] + "-%s.gbr" % s))        # noqa: E731
    return {"F": n(FEED, "F_Cu"), "B": n(FEED, "B_Cu"), "P": n(PATCH, "B_Cu"), "MF": n(PATCH, "F_Mask"), "MB": n(PATCH, "B_Mask")}


def rules():
    import collections
    import kienv
    bad = 0
    for b in (FEED, PATCH):
        out = os.path.join(BUILD, os.path.basename(b)[:-10] + "_drc.json")
        kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--units", "mm", "-o", out, b], ok=(0, 5))
        d = json.load(open(out))
        n = collections.Counter()
        for v in d["violations"] + d["unconnected_items"]:
            n[(v["severity"], v["type"])] += 1
            i = v["items"][0] if v["items"] else dict(description="", pos=dict(x=0, y=0))
            if "-v" in sys.argv or v["severity"] == "error":
                print("   %-8s %-24s %s | %s (%.2f, %.2f)" % (v["severity"], v["type"], v["description"][:110], i["description"][:60], i["pos"]["x"] - ORIGIN[0], ORIGIN[1] - i["pos"]["y"]))
        e = sum(k for (s, t), k in n.items() if s == "error")
        bad += e
        print("%s: KiCad's rules: %d errors, %d warnings%s" % (os.path.basename(b), e, sum(n.values()) - e, " (" + ", ".join("%d %s" % (k, t) for (s, t), k in n.items() if s != "error") + ")" if n else ""))
    return bad


def main(argv):
    import subprocess
    import kienv
    import panel
    p, g, js = numbers()
    if argv and argv[0] == "prove":
        from shapely.geometry import Point, box
        from shapely.ops import unary_union
        q = plots()
        assert not compare(g, q), "not clean to begin with"
        s = g["slots"][0].centroid
        u = max(g["patches"][0].bounds[2], g["patches"][0].bounds[0])               # a patch's right edge
        lo, hi = g["patches"][0].bounds[1], g["patches"][0].bounds[3]
        across = box(s.x - 0.15, s.y - 3, s.x + 0.15, s.y + 3), box(s.x - 3, s.y - 0.15, s.x + 3, s.y + 0.15)       # the feed line runs under the slot's middle: one of the two cuts it
        n = lambda v: len(getattr(v, "geoms", [v]))                                 # noqa: E731
        cut = max((q["B"].difference(b) for b in across), key=n)
        assert n(cut) > n(q["B"]), "the cut parts no line"
        faults = {"a slot filled": ("F", q["F"].union(Point(s.x, s.y).buffer(0.6))), "a line cut": ("B", cut),
                  "a line 0.1 mm wider": ("B", q["B"].union(unary_union(list(g["back"].values())).buffer(0.1).intersection(Point(s.x, s.y).buffer(2.0)))), "a patch 0.1 mm longer": ("P", q["P"].union(box(u - 1, lo + 1, u + 0.1, hi - 1))),
                  "a window in the mask forgotten": ("MF", q["MF"].difference(box(0, 0, 45, 45))), "the back's windows 1 mm smaller": ("MB", q["MB"].buffer(-1.0, join_style=2)),
                  "the pin's opening closed": ("F", q["F"].union(Point(g["jacks"]["H"]).buffer(1.6)))}
        ok = True
        for k, (l, v) in faults.items():
            assert v.symmetric_difference(q[l]).area > 1e-3, "planted on nothing: " + k
            hit = compare(g, dict(q, **{l: v}))
            ok &= bool(hit)
            print("%-28s %s" % (k, "found: " + hit[0] if hit else "NOT FOUND"))
        return 0 if ok else 1
    bad = panel.faults(g)
    if bad:
        raise SystemExit("\n".join(bad))
    os.makedirs(HW, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    json.dump(js, open(SHAPES, "w"))
    footprints(p)
    for b in (FEED, PATCH):
        project(b)
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"] + (["band=x"] if XB else []), text=True, capture_output=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    stackup(FEED, p["h"], "Rogers RO4350B", p["er"], p["tand"])
    stackup(PATCH, p["tp"], "FR4", p["er_p"], p["tand_p"])
    n = rules()
    n += subprocess.run([sys.executable, os.path.join(os.path.dirname(kienv.__file__), "check_lands.py"), FEED, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lands.json")]).returncode
    d = compare(g, plots())
    print("\n".join(d) if d else "the plotted copper is panel.py's to 0.05 mm, on all three layers, and the patch board has no mask within %g mm of a patch" % BARE)
    return 1 if n or d else 0


def models(body, wrl):
    s = ["#VRML V2.0 utf8"]
    for p, q, c in body:
        s.append("Shape { appearance Appearance { material Material { diffuseColor %g %g %g specularColor 0.2 0.2 0.2 shininess 0.3 } }\n"
                 "geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ %s ] }\ncoordIndex [ %s ] } }" % (
                     c + (", ".join("%.5f %.5f %.5f" % tuple(v / 2.54 for v in a) for a in p), ", ".join(", ".join(map(str, f)) + ", -1" for f in q))))
    open(wrl, "w").write("\n".join(s) + "\n")


def project(pcb):
    """A project file beside the board, with the same limits as the head's in kind: JLCPCB's two-layer ones, or stricter."""
    path = pcb[:-10] + ".kicad_pro"
    rules = dict(min_clearance=0.2, min_track_width=0.2, min_via_diameter=0.5, min_through_hole_diameter=0.3, min_via_annular_width=0.13, min_hole_clearance=0.25,
                 min_hole_to_hole=0.3, min_text_height=0.8, min_text_thickness=0.12, min_copper_edge_clearance=0.3, min_connection=0.1, solder_mask_to_copper_clearance=0.09)
    sev = {k: "error" for k in ("silk_over_copper", "silk_edge_clearance", "text_height", "text_thickness", "copper_edge_clearance", "invalid_outline", "malformed_outline")}
    sev.update(lib_footprint_mismatch="ignore", lib_footprint_issues="ignore", isolated_copper="ignore", via_dangling="ignore", missing_courtyard="ignore",
               npth_inside_courtyard="ignore", pth_inside_courtyard="ignore")
    json.dump(dict(meta=dict(filename=os.path.basename(path), version=3), board=dict(design_settings=dict(rules=rules, rule_severities=sev)),
                   net_settings=dict(classes=[dict(name="Default", clearance=0.2, track_width=0.25, via_diameter=0.6, via_drill=0.3)], meta=dict(version=4))), open(path, "w"), indent=2)


    open(pcb[:-10] + ".kicad_dru", "w").write("""(version 1)
# Written by antenna/gen/boards.py. Edit that, not this.
(rule "a stub's end is joined to the ground through its own via, on purpose"
    (severity ignore)
    (constraint hole_clearance (min 0mm))
    (condition "A.memberOfFootprint('NT*') || B.memberOfFootprint('NT*')"))
""")


def stackup(pcb, thick, what, er, tand):
    s = open(pcb).read()
    st = ('\t\t(stackup\n\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))\n\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.025))\n'
          '\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "dielectric 1" (type "core") (thickness %g) (material "%s") (epsilon_r %g) (loss_tangent %g))\n'
          '\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))\n\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.025))\n\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))\n'
          '\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints no)\n\t\t)\n') % (thick, what, er, tand)
    a = s.index("\t(setup\n") + len("\t(setup\n")
    if "(stackup" not in s:
        s = s[:a] + st + s[a:]
        open(pcb, "w").write(s)


if __name__ == "__main__":
    if "--inside" in sys.argv:
        inside()
    else:
        sys.exit(main([a for a in sys.argv[1:] if a != "band=x"]))
