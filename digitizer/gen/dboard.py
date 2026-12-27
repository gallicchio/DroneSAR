#!/usr/bin/env python3
"""Make the digitizer's board from its circuit (circuit.py), its places (dplace.py), its planned copper (dcopper.py) and the routes kept in routes.json.

    python3 digitizer/gen/dboard.py                  digitizer/hardware/DroneSAR-D.kicad_pcb, whole
    python3 digitizer/gen/dboard.py --place          the same with parts only: for the stack's picture and for floorplanning
    python3 digitizer/gen/dboard.py --planned        build/route/planned.kicad_pcb: planes, pours and planned copper, no routes
    python3 digitizer/gen/dboard.py --router [STAGE ...]     build/route/in.kicad_pcb: that with these stages' routes, all locked (+STAGE: loose), for droute.py

Runs inside KiCad's own Python (it starts itself there). Board coordinates are dplace.py's: millimetres, the head's south-west corner at (0, 0), x east,
y north (down the page), seen from below: every part but J2 is on F.Cu, which is the lower face. After ECP5-white-rabbit's gen/board.py.
"""
import json
import math
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
sys.path.append(BI.TOOLS)
WORK = os.path.join(BI.ROOT, "build", "route")

if "--inside" not in sys.argv:
    import subprocess
    import kienv
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=BI.ROOT, text=True, capture_output=True, env=dict(os.environ, PYTHONHASHSEED="0"))
    for a, b in ((r.stdout, sys.stdout), (r.stderr, sys.stderr)):
        b.write("".join(x + "\n" for x in a.splitlines() if "Font '" not in x))
    sys.exit(r.returncode)

import pcbnew                                                           # noqa: E402
import dcopper                                                          # noqa: E402
import dplace as PL                                                     # noqa: E402
import dstack as stack                                                  # noqa: E402
import kienv                                                            # noqa: E402
from fp_geometry_d import HOLE                                    # noqa: E402

ORIGIN = (150.0, 100.0)                                                 # (0, 0) on KiCad's page (A3)


def mm(v):
    return pcbnew.FromMM(float(v))


def P(x, y):
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def B(v):
    return pcbnew.ToMM(v.x) - ORIGIN[0], pcbnew.ToMM(v.y) - ORIGIN[1]


def seed(what):
    """KiCad's identifiers from a seed named for what comes next, so that a rebuild of an unchanged part writes the same lines."""
    pcbnew.KIID.SeedGenerator(zlib.crc32(("dronesar-d:" + what).encode()) or 1)


def setup(board):
    board.SetCopperLayerCount(len(stack.COPPER))
    ds, L = board.GetDesignSettings(), stack.LIMITS
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(L["min_clearance"])
    ds.m_HoleClearance = mm(0.21)                                       # for the pours; the rule for tracks among the balls is less (dstack.LIMITS)
    ds.m_HoleToHoleMin = mm(L["min_hole_to_hole"])
    ds.m_CopperEdgeClearance = mm(L["min_copper_edge_clearance"])
    ds.m_TrackMinWidth = mm(L["min_track_width"])
    ds.m_ViasMinSize = mm(L["min_via_diameter"])
    ds.m_MinThroughDrill = mm(L["min_through_hole_diameter"])
    ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(stack.CLASSES[0][2]))
    ds.SetAuxOrigin(P(0, PL.H))
    ds.SetGridOrigin(P(0, PL.H))


def outline(board):
    w, h, r = PL.W, PL.H, 2.0

    def add(kind):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(kind)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        return s
    s0 = PL.SOUTH
    for a, b in [((r, s0), (w - r, s0)), ((w, s0 + r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, s0 + r))]:
        s = add(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        board.Add(s)
    for cx, cy, a0 in ((r, s0 + r, 180), (w - r, s0 + r, 270), (w - r, h - r, 0), (r, h - r, 90)):
        s = add(pcbnew.SHAPE_T_ARC)
        s.SetCenter(P(cx, cy))
        a = math.radians(a0)
        s.SetStart(P(cx + r * math.cos(a), cy + r * math.sin(a)))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
        board.Add(s)


KEPT = {}


def load(fpid):
    if fpid not in KEPT:
        lib, name = fpid.split(":", 1)
        folder = os.path.join(BI.HW, "lib", lib + ".pretty") if lib == BI.NAME else os.path.join(kienv.share(), "footprints", lib + ".pretty")
        fp = pcbnew.FootprintLoad(folder, name)
        if fp is None:
            raise SystemExit("footprint %s not found" % fpid)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        if name in dcopper.MODEL:
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = dcopper.MODEL[name]
            fp.Models().clear()
            fp.Models().push_back(m)
        KEPT[fpid] = fp
    d = KEPT[fpid].Duplicate(False)
    return d.Cast() if hasattr(d, "Cast") else d


def place(board, c, at):
    nets = sorted({n for p in c.parts.values() for n in p.net.values() if n})
    info = {}
    for n in nets:
        info[n] = pcbnew.NETINFO_ITEM(board, n)
        board.Add(info[n])
    fps = {}
    for ref, p in sorted(c.parts.items()):
        seed(ref)
        fp = load(PL.footprint(ref, p))
        fp.SetReference(ref)
        fp.SetValue(str(p.value))
        for k, v in (("LCSC", p.type.lcsc), ("MPN", p.type.mpn)):
            if v:
                fp.SetField(k, str(v))
                f = fp.GetField(k)
                f.SetVisible(False)
                f.SetLayer(pcbnew.F_Fab)
        if p.dnp:
            fp.SetDNP(True)
        board.Add(fp)
        if ref == "J2":                                                 # the head's connector, on the upper face: pin 1 and pin 40 decide its turn, checked just below
            fp.SetPosition(P(*PL.J2_PIN1))
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(90)
            for n in range(1, 41):
                got, want = B(fp.FindPadByNumber(str(n)).GetPosition()), PL.j2_pin(n)
                if math.dist(got, want) > 0.01:
                    raise SystemExit("J2 pin %d stands at (%.2f, %.2f), the interface wants (%.2f, %.2f)" % (n, *got, *want))
        else:
            x, y, rot, *up = at[ref]
            fp.SetPosition(P(x, y))
            if up:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            num = pad.GetNumber()
            n = p.net.get(num) or (p.net.get(int(num)) if num.isdigit() else None)
            if n:
                pad.SetNet(info[n])
        fps[ref] = fp
    for ref, two in PL.UNDER.items():                                   # each pad on a ball of its own net
        for pad, num in zip(fps[ref].Pads(), two.split()):
            q = fps["U10"].FindPadByNumber(num)
            if pad.GetNetname() != q.GetNetname() or not pad.HitTest(q.GetPosition()):
                raise SystemExit("%s pad %s (%s) does not lie on ball %s (%s)" % (ref, pad.GetNumber(), pad.GetNetname(), num, q.GetNetname()))
    for ref, (u, pin, *_) in PL.BEHIND.items():
        a, b = fps[ref].FindPadByNumber("1"), fps[u].FindPadByNumber(pin)
        both = a.GetBoundingBox().Intersect(b.GetBoundingBox())
        if a.GetNetname() != b.GetNetname() or min(pcbnew.ToMM(both.GetWidth()), pcbnew.ToMM(both.GetHeight())) < 0.19:
            raise SystemExit("%s does not stand behind %s.%s" % (ref, u, pin))
    for k, (x, y) in enumerate(PL.HOLES):
        seed("hole%d" % k)
        fp = load(HOLE)
        fp.SetReference("H%d" % (k + 1))
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.SetValue("M3")
        for pad in fp.Pads():                                           # the 3.3 V plane stood 0.2 mm from the wall until 2026-12-26, and the screw is at ground
            pad.SetLocalClearance(mm(0.5))
        fp.SetPosition(P(x, y))
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        fps["H%d" % (k + 1)] = fp
    return fps, info


class Copper:
    """What dcopper.py draws with: tracks, vias and zones in board millimetres."""
    def __init__(self, board, info):
        self.b, self.info, self.n, self.lock = board, info, {"track": 0, "via": 0, "zone": 0}, False
        self.layer = {n: board.GetLayerID(n) for n in stack.COPPER}
        self.given, self.laid = [], {}

    def track(self, net, layer, a, b, w):
        if math.dist(a, b) < 1e-4:
            return
        for i in range(int(min(a[0], b[0]) // 2) - 1, int(max(a[0], b[0]) // 2) + 2):
            for j in range(int(min(a[1], b[1]) // 2) - 1, int(max(a[1], b[1]) // 2) + 2):
                self.laid.setdefault((i, j), []).append((net, a, b, w))
        t = pcbnew.PCB_TRACK(self.b)
        t.SetLayer(self.layer[layer])
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(mm(w))
        t.SetNet(self.info[net])
        t.SetLocked(self.lock)
        self.b.Add(t)
        self.n["track"] += 1
        self.given.append((t, net))

    def via(self, net, x, y, size=stack.VIA):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetWidth(mm(size[0]))
        v.SetDrill(mm(size[1]))
        v.SetNet(self.info[net])
        v.SetLocked(self.lock)
        self.b.Add(v)
        self.n["via"] += 1
        self.given.append((v, net))

    def zone(self, net, layers, pts, prio, clearance=0.2, width=0.2, connect="solid", name="", islands=False):
        z = pcbnew.ZONE(self.b)
        ls = pcbnew.LSET()
        for n in layers:
            ls.AddLayer(self.layer[n])
        z.SetLayerSet(ls)
        z.SetNet(self.info[net])
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(width))
        z.SetZoneName(name)
        z.SetPadConnection({"solid": pcbnew.ZONE_CONNECTION_FULL, "tht": pcbnew.ZONE_CONNECTION_THT_THERMAL}[connect])
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.8))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER if islands else pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts:
            ch.Append(P(x, y))
        ch.SetClosed(True)
        z.Outline().AddOutline(ch)
        self.b.Add(z)
        self.n["zone"] += 1
        return z


def keepout(board, name, x0, y0, x1, y1, layer=None, vias=True, fills=False):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowZoneFills(fills)
    ls = pcbnew.LSET()
    if layer:
        ls.AddLayer(board.GetLayerID(layer))
    z.SetLayerSet(ls if layer else pcbnew.LSET.AllCuMask(len(stack.COPPER)))
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ch.Append(P(*p))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    board.Add(z)


def furniture(board):
    """Three fiducials on each face, for the machine that places the parts of that face, and each copper layer's number in its own copper. Graphics without a
    net and no footprints, so nothing of them reaches the parts' lists; a rule area round each keeps every track, via and pour away."""
    for f, m in ((pcbnew.F_Cu, pcbnew.F_Mask), (pcbnew.B_Cu, pcbnew.B_Mask)):
        for x, y in PL.FIDUCIALS:
            for layer, d in ((f, 1.0), (m, 2.0)):
                s = pcbnew.PCB_SHAPE(board)
                s.SetShape(pcbnew.SHAPE_T_CIRCLE)
                s.SetCenter(P(x, y))
                s.SetEnd(P(x + d / 2, y))
                s.SetFilled(True)
                s.SetWidth(0)
                s.SetLayer(layer)
                board.Add(s)
    for k, (x, y) in enumerate(PL.FIDUCIALS):
        for layer in ("F.Cu", "B.Cu"):
            keepout(board, "fiducial %d %s" % (k + 1, layer[0]), x - 1.15, y - 1.15, x + 1.15, y + 1.15, layer=layer, fills=True)
    x0, y0, x1, y1 = PL.MARKERS
    keepout(board, "layer markers", x0, y0, x1, y1, fills=True)
    for k, name in enumerate(stack.COPPER):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(str(k + 1))
        t.SetLayer(board.GetLayerID(name))
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.4)))
        t.SetTextThickness(mm(0.25))
        t.SetPosition(P(x0 + (k + 0.5) * (x1 - x0) / 6, (y0 + y1) / 2))
        t.SetMirrored(name == "B.Cu")
        board.Add(t)


def pads_of(fps):
    """Every pad: (reference, number, net, x, y, width, height on the board, drill, through-hole)."""
    out = []
    for ref, fp in fps.items():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                x, y = B(p.GetPosition())
                d = pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y))
                out.append((ref, "", None, x, y, d + 0.15, d + 0.15, d, True))
                continue
            if not p.IsOnCopperLayer():
                continue
            b = p.GetBoundingBox()
            x, y = B(b.GetCenter())
            out.append((ref, p.GetNumber(), p.GetNetname(), x, y, pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight()), pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)), p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))
    return out


def renamed(cu):
    """KiCad gives copper that touches another net's that net's name, and its DRC then finds nothing: whatever has another net than it was laid for is a short."""
    return sorted({"%s's copper at (%.2f, %.2f) touches %s's" % (net, *B(t.GetPosition()), t.GetNetname()) for t, net in cu.given if t.GetNetname() != net})


def stackup_text():
    rows = ['(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Paste" (type "Top Solder Paste"))', '(layer "F.Mask" (type "Top Solder Mask") (thickness %g))' % stack.MASK]
    for name, kind, t in stack.LAYERS:
        rows.append('(layer "%s" (type "copper") (thickness %g))' % (name, t) if kind == "copper" else
                    '(layer "%s" (type "%s") (thickness %g) (material "FR4") (epsilon_r %g) (loss_tangent 0.02))' % (name, kind, t, stack.ER[kind]))
    rows += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness %g))' % stack.MASK, '(layer "B.Paste" (type "Bottom Solder Paste"))',
             '(layer "B.SilkS" (type "Bottom Silk Screen"))', '(copper_finish "%s")' % stack.FINISH, '(dielectric_constraints yes)']
    return "\t\t(stackup\n" + "".join("\t\t\t%s\n" % r for r in rows) + "\t\t)\n"


def write_stackup(path):
    """Into the saved file: pcbnew's Python has no way to set it, and without it the job file gives the factory KiCad's default dielectrics."""
    t, at = open(path, encoding="utf-8").read(), "\n\t(setup\n"
    assert t.count(at) == 1 and "(stackup" not in t
    t = t.replace(at, at + stackup_text())
    for word in ("capping", "filling"):                                 # hundreds of vias stand in pads: filled with epoxy and plated over, all of them (the order says the same)
        assert t.count("(%s no)" % word) == 1
        t = t.replace("(%s no)" % word, "(%s yes)" % word)
    open(path, "w", encoding="utf-8").write(t)


def main():
    only, planned = "--place" in sys.argv, "--planned" in sys.argv
    router = [x for x in sys.argv[sys.argv.index("--router") + 1:] if not x.startswith("--")] if "--router" in sys.argv else None
    c, F, at = PL.places()
    board = pcbnew.CreateEmptyBoard()
    setup(board)
    seed("outline")
    outline(board)
    fps, info = place(board, c, at)
    seed("furniture")
    furniture(board)
    cu = Copper(board, info)
    cu.lock = router is not None
    problems = []
    if not only:
        seed("copper")
        v = dcopper.planned(cu, pads_of(fps), fills=router is None, routed=router is None and not planned)
        if not planned:
            dcopper.routes(cu, router, v)
        if router is None:
            print("   %d ground vias on a grid" % dcopper.stitches(v))
        else:
            for k, (layer, r, vias) in enumerate(dcopper.guards()):
                keepout(board, "guard %d" % k, *r, layer=layer, vias=vias)
        board.BuildConnectivity()
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        problems = renamed(cu)
    if router is None and not planned:
        try:
            import dsilk
        except ImportError:
            dsilk = None
        if dsilk:
            seed("silkscreen")
            problems += dsilk.draw(board, P, B, fps, c, at)
    path = os.path.join(WORK, "in.kicad_pcb" if router is not None else "planned.kicad_pcb") if planned or router is not None else BI.PCB
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tb = board.GetTitleBlock()
    tb.SetTitle(BI.NAME)
    tb.SetRevision(BI.REV)
    tb.SetDate(BI.DATE)
    board.SetFileName(path)
    keep = os.path.splitext(path)[0] + ".kicad_pro"
    ours = open(keep).read() if os.path.exists(keep) else None          # saving a board may write its project file again: the one there was is put back
    import same_board
    was = same_board.before(path)
    board.Save(path)
    write_stackup(path)
    same_board.after(path, was)
    if path == BI.PCB:
        if ours is not None:
            open(keep, "w").write(ours)
        elif os.path.exists(keep):
            os.remove(keep)
        stack.write(BI.HW)
    else:
        json.dump(stack.apply({}, os.path.basename(keep)), open(keep, "w"), indent=2)
    print("board: %d parts, %d tracks, %d vias, %d zones -> %s" % (len(fps), cu.n["track"], cu.n["via"], cu.n["zone"], os.path.relpath(path, BI.REPO)))
    if problems:
        print("PROBLEMS:\n   " + "\n   ".join(problems))
    return 1 if problems and router is None else 0


if __name__ == "__main__":
    sys.exit(main())
