#!/usr/bin/env python3
"""The coupon as a KiCad file, from coupon.py's numbers, which the field solver had too. Never edit the files by hand.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/gen/board.py            writes xband/hardware/, runs KiCad's rules, plots it and holds the plotted copper against coupon.py's (10 s)
    $PY xband/gen/board.py prove      planted faults in the plotted copper: each must be found

Six layers, JLC06161H-7628, as the head's. Every layer but the top is ground from edge to edge. Frame: x from the left edge, y up from the bottom; millimetres.
"""
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XB = os.path.dirname(HERE)
ROOT = os.path.dirname(XB)
sys.path.insert(0, HERE)
import coupon as C                                                      # noqa: E402
import stack                                                            # noqa: E402    (coupon.py has put head/gen on the path)

HW, BUILD = os.path.join(XB, "hardware"), os.path.join(XB, "build")
PCB = os.path.join(HW, C.NAME + ".kicad_pcb")
LIB = os.path.join(HW, C.NAME + ".pretty")
JNAME = "SMA_EndLaunch_Amphenol_901-10510-2"
ORIGIN = (150.0, 100.0)                                                 # as the antenna's boards have it: their reader of drill files serves here too
PITCH = 14.0                                                            # from rung to rung: room for a cable's nut and a wrench
W = {n: 2 * C.HALF + (d or 0.0) for n, d in C.RUNGS}                    # the board's width at each rung
Y = {"LONG": 7.0, "LINE": 21.0, "THRU": 35.0, "REFLECT": 49.0}
TOP = 56.0
OUTLINE = [(0, 0), (W["LONG"], 0), (W["LONG"], 14), (W["LINE"], 14), (W["LINE"], 28), (W["THRU"], 28), (W["THRU"], TOP), (0, TOP)]
VIA, PAD = stack.VIA_DRILL, stack.VIA_D


def signal(n):
    """A rung's copper in the board's frame."""
    L = C.HALF if n == "REFLECT" else W[n]
    return [(x, y + Y[n]) for x, y in C.line(C.P, L, n != "REFLECT")]


def vias():
    out = []
    for n in Y:
        both = n != "REFLECT"
        xs = C.fence(C.P, W[n], both) if both else [x for x in C.fence(C.P, W[n], True)]          # the open rung has its fence to the far edge: the line's end sees what a line sees
        out += [(x, Y[n] + s * C.P["fence_y"]) for x in xs for s in (-1, 1)]
        if not both:
            out += [(C.HALF + 0.95, Y[n])]
    return out + [(x, Y[n] + y) for n in Y for x, y in C.stitch(W[n])]


def jacks():
    """[(ref, rung, x, y, turned by 180?)]"""
    out, k = [], 1
    for n in ("THRU", "REFLECT", "LINE", "LONG"):
        out.append(("J%d" % k, n, 0.0, Y[n], False))
        k += 1
        if n != "REFLECT":
            out.append(("J%d" % k, n, W[n], Y[n], True))
            k += 1
    return out


def legs():
    return [(x + (-h if t else h), y + v, d, p) for _, _, x, y, t in jacks() for h, v, d, p in C.holes(C.P, 0, False)]


# ---------------------------------------------------------------------------------------------- inside KiCad's Python
def inside():
    import pcbnew
    mm = lambda v: pcbnew.FromMM(float(v))                              # noqa: E731
    at = lambda x, y: pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] - y))     # noqa: E731
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(6)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_CopperEdgeClearance = mm(0.3)
    tb = b.GetTitleBlock()
    tb.SetTitle(C.NAME), tb.SetRevision(C.REV), tb.SetDate(C.DATE)
    nets = {}
    for n in ["GND"] + list(Y):
        nets[n] = pcbnew.NETINFO_ITEM(b, n)
        b.Add(nets[n])

    def poly(pts, layer, net=None):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
        c = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts:
            c.Append(at(x, y))
        c.SetClosed(True)
        q = pcbnew.SHAPE_POLY_SET()
        q.AddOutline(c)
        s.SetPolyShape(q), s.SetFilled(True), s.SetWidth(0), s.SetLayer(layer)
        if net:
            s.SetNet(nets[net])
        b.Add(s)

    def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s), t.SetPosition(at(x, y)), t.SetLayer(layer), t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.15, size * (0.18 if bold else 0.15)))), t.SetMirrored(layer == pcbnew.B_SilkS)
        b.Add(t)
    for a, c in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(at(*a)), s.SetEnd(at(*c)), s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
        b.Add(s)
    for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(l)
        z.Outline().NewOutline()
        for x, y in OUTLINE:
            v = at(x, y)
            z.Outline().Append(v.x, v.y)
        z.SetNet(nets["GND"]), z.SetMinThickness(mm(0.2)), z.SetLocalClearance(mm(C.P["gap"]))
        # the legs are soldered by hand: solid where the wave's return runs, spokes on the three layers that would only draw the iron's heat
        solid = l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25)), z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetZoneName("ground " + b.GetLayerName(l))
        b.Add(z)
    for n in Y:
        poly(signal(n), pcbnew.F_Cu, n)
    for x, y in vias():
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(at(x, y)), v.SetDrill(mm(VIA)), v.SetWidth(mm(PAD)), v.SetNet(nets["GND"])
        b.Add(v)
    for ref, n, x, y, t in jacks():
        f = pcbnew.FootprintLoad(LIB, JNAME)
        f.SetReference(ref), f.SetPosition(at(x, y))
        b.Add(f)
        f.SetOrientationDegrees(180 if t else 0)
        f.Reference().SetVisible(False), f.Value().SetVisible(False)
        for q in f.Pads():
            q.SetNet(nets[n if q.GetNumber() == "1" else "GND"])
        f.SetFPID(pcbnew.LIB_ID(C.NAME, JNAME))
    for n in Y:                                                         # where the calibration's planes are
        for x in ([C.HALF] if n in ("THRU", "REFLECT") else [C.HALF, W[n] - C.HALF]):
            for s in (-1, 1):
                poly([(x, Y[n] + s * 1.35), (x - 0.4, Y[n] + s * 2.15), (x + 0.4, Y[n] + s * 2.15)], pcbnew.F_SilkS)
    text("THRU 20.0", 10.0, Y["THRU"] - 4.6, bold=True)
    text("OPEN 10.0", 10.0, Y["REFLECT"] - 4.6, bold=True)
    text("THRU + 4.1", 12.05, Y["LINE"] - 4.6, bold=True)
    text("THRU + 60.0", 40.0, Y["LONG"] - 4.6, bold=True)
    text("DroneSAR-X", 10.0, 54.0, bold=True)
    text("coupon rev %s" % C.REV, 10.0, 40.2, 0.9)
    text("%s   0.32 mm line, 0.25 mm gaps" % stack.NAME, 40.0, 11.8, 0.9)
    text(C.NAME + " rev " + C.REV + "  " + C.DATE, 40.0, 9.0, 1.0, pcbnew.B_SilkS)
    text("JACKS ON THE OTHER SIDE", 40.0, 6.0, 1.0, pcbnew.B_SilkS)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)


def footprint():
    J, p = C.JACK, C.P
    os.makedirs(LIB, exist_ok=True)
    x0, x1 = p["edge"], J["land"][1]
    y0, y1 = 0.63, J["land"][0] / 2
    s = ('(footprint "%s"\n\t(version 20241229)\n\t(generator "xband/gen/board.py")\n\t(layer "F.Cu")\n\t(descr "Amphenol RF 901-10510-2, SMA end launch to 26.5 GHz, customer drawing rev A: its mounting footprint; '
         'the board\'s edge is x = 0")\n\t(attr through_hole)\n' % JNAME)
    s += ('\t(property "Reference" "REF**" (at 2.5 -5 0) (layer "F.SilkS") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n'
          '\t(property "Value" "901-10510-2" (at 2.5 5 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))\n')
    s += '\t(pad "1" smd rect (at %g 0) (size %g %g) (layers "F.Cu" "F.Mask"))\n' % ((p["start"] + 1.3) / 2, 1.3 - p["start"], p["w"])
    for sg in (-1, 1):
        s += '\t(pad "2" smd rect (at %g %g) (size %g %g) (layers "F.Cu" "F.Mask") (zone_connect 2))\n' % ((x0 + x1) / 2, sg * (y0 + y1) / 2, x1 - x0, y1 - y0)
    for x, y, d, q in C.holes(p, 0, False):
        s += '\t(pad "2" thru_hole circle (at %g %g) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask"))\n' % (x, y, q, q, d)
    f = J["flange_d"] / 2
    s += '\t(fp_rect (start -9.53 %g) (end 0 %g) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))\n' % (-f, f)
    s += '\t(fp_rect (start 0 -3) (end %g 3) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))\n' % J["shelf_len"]
    s += '\t(fp_rect (start -9.8 -4.4) (end 5.8 4.4) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n)\n'
    open(os.path.join(LIB, JNAME + ".kicad_mod"), "w").write(s)


def project():
    rules = dict(min_clearance=0.2, min_track_width=0.2, min_via_diameter=0.45, min_through_hole_diameter=0.25, min_via_annular_width=0.1, min_hole_clearance=0.2,
                 min_hole_to_hole=0.25, min_text_height=0.8, min_text_thickness=0.12, min_copper_edge_clearance=0.3, min_connection=0.1)
    sev = {k: "error" for k in ("silk_over_copper", "silk_edge_clearance", "text_height", "text_thickness", "copper_edge_clearance", "invalid_outline", "malformed_outline")}
    sev.update(lib_footprint_mismatch="ignore", lib_footprint_issues="ignore", via_dangling="ignore", missing_courtyard="ignore")
    json.dump(dict(meta=dict(filename=C.NAME + ".kicad_pro", version=3), board=dict(design_settings=dict(rules=rules, rule_severities=sev)),
                   net_settings=dict(classes=[dict(name="Default", clearance=0.2, track_width=0.25, via_diameter=PAD, via_drill=VIA)], meta=dict(version=4))), open(PCB[:-10] + ".kicad_pro", "w"), indent=2)
    open(PCB[:-10] + ".kicad_dru", "w").write("""(version 1)
# Written by xband/gen/board.py. Edit that, not this.
(rule "the line begins 0.2 mm from the edge, under the jack's pin: 0.2 is the least JLCPCB takes at a routed edge"
    (constraint edge_clearance (min 0.19mm))
    (condition "A.NetName != 'GND'"))
""")


def stackup():
    """The six layers, as the head's board writes them (head/gen/board.py stackup_text)."""
    rows = ['(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Mask" (type "Top Solder Mask") (thickness %g))' % stack.MASK]
    for n, k, t in stack.STACKUP:
        rows.append('(layer "%s" (type "copper") (thickness %g))' % (n, t) if k == "copper" else
                    '(layer "%s" (type "%s") (thickness %g) (material "FR4") (epsilon_r %g) (loss_tangent 0.02))' % (n, k, t, stack.ER[k]))
    rows += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness %g))' % stack.MASK, '(layer "B.SilkS" (type "Bottom Silk Screen"))', '(copper_finish "ENIG")', "(dielectric_constraints yes)"]
    t = open(PCB, encoding="utf-8").read()
    t = re.sub(r"\n\t\t\(stackup\n.*?\n\t\t\)\n", "\n", t, flags=re.S)
    at = "\t(setup\n"
    assert t.count(at) == 1
    open(PCB, "w", encoding="utf-8").write(t.replace(at, at + "\t\t(stackup\n" + "".join("\t\t\t%s\n" % r for r in rows) + "\t\t)\n"))


# ---------------------------------------------------------------------------------------------- the check
LAYERS = ("F_Cu", "In1_Cu", "In2_Cu", "In3_Cu", "In4_Cu", "B_Cu")


def wanted():
    """Each layer's copper as the solver had it: {layer: shape}, and the mask's windows over the lines."""
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union
    p = C.P
    board = Polygon(OUTLINE)
    pour = board.buffer(-p["edge"], 48)
    sig = {n: Polygon(signal(n)) for n in Y}
    disc = lambda q, d: Point(q[0], q[1]).buffer(d / 2, 48)             # noqa: E731
    gaps = unary_union([s.buffer(p["gap"], 48) for s in sig.values()])
    vv = unary_union([disc(v, PAD) for v in vias()] + [disc(h, h[3]) for h in legs()])
    out = {l: pour.union(vv) for l in LAYERS}
    out["F_Cu"] = unary_union([pour.difference(gaps), vv] + list(sig.values()))
    lands = []
    for _, _, x, y, t in jacks():
        s = -1 if t else 1
        for v in (-1, 1):
            a = sorted((x + s * p["edge"], x + s * C.JACK["land"][1]))
            c = sorted((y + v * 0.63, y + v * C.JACK["land"][0] / 2))
            lands.append(box(a[0], c[0], a[1], c[1]))
    return out, unary_union(list(sig.values())), unary_union(lands)


def gerber(path):
    """One plotted layer as a shape. KiCad's rectangular and round apertures, regions, straight lines."""
    from shapely.affinity import translate
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import unary_union
    ap, cur, region, pts, out, x, y = {}, None, False, [], [], 0.0, 0.0
    for ln in open(path):
        ln = ln.strip()
        m = re.match(r"%ADD(\d+)([CR]),([\d.]+)(?:X([\d.]+))?\*%", ln)
        if m:
            ap[m[1]] = (m[2], float(m[3]), float(m[4] or m[3]))
        elif ln.startswith("%ADD"):
            raise ValueError("an aperture this reader does not know: " + ln)
        elif ln == "%LPC*%":
            raise ValueError("a clear layer in " + path)
        elif ln == "G36*":
            region, pts = True, []
        elif ln == "G37*":
            if len(pts) > 2:
                out.append(Polygon(pts).buffer(0))
            region, pts = False, []
        elif re.match(r"D\d\d+\*", ln):
            cur = ap[ln[1:-1]]
        else:
            m = re.match(r"(?:G01)?(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*", ln)
            if not m:
                if re.match(r"G0[23]", ln):
                    raise ValueError("an arc: " + ln)
                continue
            nx, ny = (int(m[1]) / 1e6 if m[1] else x), (int(m[2]) / 1e6 if m[2] else y)
            if region:
                if m[3] == "2":
                    if len(pts) > 2:
                        out.append(Polygon(pts).buffer(0))
                    pts = [(nx, ny)]
                else:
                    pts.append((nx, ny))
            elif m[3] == "3":
                out.append(Point(nx, ny).buffer(cur[1] / 2, 32) if cur[0] == "C" else box(nx - cur[1] / 2, ny - cur[2] / 2, nx + cur[1] / 2, ny + cur[2] / 2))
            elif m[3] == "1" and cur[1] > 0.001:
                out.append(LineString([(x, y), (nx, ny)]).buffer(cur[1] / 2, 16))
            x, y = nx, ny
    return translate(unary_union(out), -ORIGIN[0], ORIGIN[1])


def compare(plots, tol=0.025):
    """Faults: where the plotted copper is not the solver's by a strip wider than twice tol, and mask where a jack is soldered or none where a line runs."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    want, sig, lands = wanted()
    # the spokes at the legs on three inner layers were solid in the solve: they are looked at apart
    round_legs = unary_union([Point(h[0], h[1]).buffer(h[3] / 2 + 0.4) for h in legs()])
    bad = []

    def say(l, what, d):
        d = d.buffer(-tol)
        for q in getattr(d, "geoms", [d]):
            if not q.is_empty:
                c = q.representative_point()
                bad.append("%s: %s at x %.2f, y %.2f, %.3f mm2" % (l, what, c.x, c.y, q.area))
    for l in LAYERS:
        got, w = plots[l], want[l]
        if l in ("In2_Cu", "In3_Cu", "In4_Cu"):
            got, w = got.difference(round_legs), w.difference(round_legs)
        say(l, "copper missing", w.difference(got))
        say(l, "copper too much", got.difference(w))
    say("F_Mask", "mask on a jack's land", lands.difference(plots["F_Mask"]))
    pins = unary_union([Point(x, y).buffer(1.45) for _, _, x, y, _ in jacks()])
    say("F_Mask", "a line without its mask", plots["F_Mask"].intersection(sig.buffer(C.P["gap"])).difference(pins).difference(lands))
    return bad


def plots(folder=None):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import kienv
    out = folder or os.path.join(BUILD, "gerbers")
    os.makedirs(out, exist_ok=True)
    if not folder:
        kienv.run_cli(["pcb", "export", "gerbers", "-o", out, "--layers", ",".join(q.replace("_", ".") for q in LAYERS + ("F_Mask",)), "--no-protel-ext", "--no-netlist", "--no-x2", PCB])
    return {l: gerber(os.path.join(out, "%s-%s.gbr" % (C.NAME, l))) for l in LAYERS + ("F_Mask",)}


def rules():
    import kienv
    out = os.path.join(BUILD, "drc.json")
    os.makedirs(BUILD, exist_ok=True)
    kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--units", "mm", "-o", out, PCB], ok=(0, 5))
    d = json.load(open(out))
    v = d["violations"] + d["unconnected_items"]
    for q in v[:12]:
        i = q["items"][0] if q["items"] else dict(description="", pos=dict(x=0, y=0))
        print("   %-8s %-24s %s | %s (%.2f, %.2f)" % (q["severity"], q["type"], q["description"][:110], i["description"][:60], i["pos"]["x"] - ORIGIN[0], ORIGIN[1] - i["pos"]["y"]))
    print("%s: KiCad's rules: %d findings" % (os.path.basename(PCB), len(v)))
    return len(v)


def main(argv):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import kienv
    if argv[:1] == ["prove"]:
        from shapely.affinity import translate
        from shapely.geometry import Point, box
        q = plots()
        assert not compare(q), "not clean to begin with"
        y = Y["LONG"]
        gapped = q["F_Cu"].difference(box(39.9, y - 0.3, 40.1, y + 0.3))
        wide = q["F_Cu"].union(box(20, y - 0.23, 60, y + 0.23))
        faults = {"the long line cut": ("F_Cu", gapped), "a line 0.14 mm wider": ("F_Cu", wide), "a gap filled": ("F_Cu", q["F_Cu"].union(box(10, Y["LINE"], 14, Y["LINE"] + 0.6))),
                  "a slot in the plane under a line": ("In1_Cu", q["In1_Cu"].difference(box(39, y - 1, 39.3, y + 1))), "mask on a jack's land": ("F_Mask", q["F_Mask"].difference(Point(2.8, y + 3.4).buffer(0.4))),
                  "a line bare of mask": ("F_Mask", q["F_Mask"].union(box(30, y - 0.4, 50, y + 0.4))), "the top layer 0.1 mm off": ("F_Cu", translate(q["F_Cu"], 0.1, 0))}
        ok = True
        for k, (l, v) in faults.items():
            assert v.symmetric_difference(q[l]).area > 1e-3, "planted on nothing: " + k
            hit = compare(dict(q, **{l: v}))
            ok &= bool(hit)
            print("%-34s %s" % (k, "found: " + hit[0] if hit else "NOT FOUND"))
        return 0 if ok else 1
    os.makedirs(HW, exist_ok=True)
    footprint()
    project()
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"], text=True, capture_output=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    stackup()
    n = rules()
    n += subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_lands.py"), PCB, os.path.join(HERE, "lands.json")]).returncode
    d = compare(plots())
    print("\n".join(d[:20]) if d else "the plotted copper is what the solver had, to 0.05 mm, on all six layers")
    return 1 if n or d else 0


if __name__ == "__main__":
    if "--inside" in sys.argv:
        inside()
    else:
        sys.exit(main(sys.argv[1:]))
