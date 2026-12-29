"""The copper: the 50 ohm lines of gen/rfplan.py, the launches, the ground's and the supplies' vias, the echoes' four balanced pairs, then the
router for everything slow. Called by gen/board.py inside KiCad's Python. After BenchRF's gen/copper.py.

    F.Cu    parts, every RF line, ground pour
    In1     ground, whole but for small windows under the capacitors that stand in a line
    In2     control lines, receiver 1's echoes; ground pour where there are none
    In3     the supplies as pours, receiver 2's echoes; ground pour between them
    In4     ground, whole
    B.Cu    ground pour, the calibration's long line, the sweep's bench jack; the connector
"""
import json
import math
import os

import pcbnew

import board as BD
import launch_geom as LG
import place as PL
import rfplan as RP
import silk
import router as GR
import routing as RT
import stack

HERE = os.path.dirname(os.path.abspath(__file__))
F, IN2, BK, IN3 = 0, 1, 2, 3
W, H = RP.W, RP.H
mm = pcbnew.FromMM
RF_CLEAR = stack.LINE_GAP
STRIP = stack.LINE_GAP + 0.2 + stack.LINE_GAP + 0.075        # from a line's edge to a track's middle, with 0.2 mm of ground between them
VIA = (stack.VIA_D, stack.VIA_DRILL)
FENCE = 2.4                                             # mm between a line's ground vias: a tenth of a wave at 5.8 GHz
FENCE_OFF = stack.LINE_W / 2 + stack.LINE_GAP + stack.VIA_D / 2 + 0.03
COUNT = {}
TEXTS = silk.reserved()                                 # the largest labels' places on the top
OPENINGS = []                                           # what In1 has open: no via's copper in it
ROUND = 2.0                                             # mm: gen/board.py's CORNER
LAUNCHES = []                                           # each jack's launch as it was solved, between its ground pads: no via is added there

# In3: each supply's pour. The rest of the layer is ground
POURS = {
    "V6": [(14.9, 37.0), (20.5, 37.0), (20.5, 43.6), (32.6, 43.6), (32.6, 37.0), (38.5, 37.0), (38.5, 50.6), (46.0, 50.6), (46.0, 57.2), (6.8, 57.2),
           (6.8, 54.6), (14.9, 54.6)],
    "5V_PA": [(8.8, 26.0), (21.6, 26.0), (21.6, 19.3), (28.4, 19.3), (28.4, 31.0), (14.3, 31.0), (14.3, 42.2), (8.8, 42.2)],
    "5V_RX": [(26.2, 32.0), (42.0, 32.0), (42.0, 8.0), (67.6, 8.0), (67.6, 1.6), (89.0, 1.6), (89.0, 38.4), (64.6, 38.4), (64.6, 45.7), (61.4, 45.7),
              (61.4, 36.4), (31.9, 36.4), (31.9, 42.4), (26.2, 42.4)],
    "3V3_D": [(39.4, 41.0), (60.9, 41.0), (60.9, 50.3), (39.4, 50.3)],
}
# where a pour carries its whole current: no slow track on In3 may cut across (the first routing cut the receivers' 0.8 A in two)
TRUNKS = [(26.0, 31.8, 45.0, 42.6), (14.7, 43.0, 46.2, 57.2), (14.7, 36.8, 20.7, 44.0), (32.4, 36.8, 38.7, 44.0), (8.6, 19.1, 28.6, 42.4),
          (42.0, 27.5, 72.0, 36.6), (61.2, 36.2, 64.8, 45.9)]
LOOP = (43.6, 9.0, 57.0, 17.2)
SUPPLIES = ("V6", "V12", "V12F", "5V_PA", "5V_RX", "9V0", "3V3_PLL", "3V0_VCO", "3V3_D")


def bump(k, n=1):
    COUNT[k] = COUNT.get(k, 0) + n


# ---- RF
def runs(least=0.0):
    """Every straight piece of every line: net, grid layer, its ends."""
    for net, layer, pts, w in RP.LINES:
        for a, b in zip(pts, pts[1:]):
            if math.dist(a, b) >= least:
                yield net, (F if layer == "F.Cu" else BK), a, b, w


def rf_lines(R):
    for net, L, a, b, w in runs():
        R.track(net, L, a, b, w, stamp=False)
        q = ("seg", a[0], a[1], b[0], b[1], w / 2)
        R._item(net, q, [L], clear=RF_CLEAR if w == stack.LINE_W else 0.15, what="track")
        for k in R.g.shape_cells(q, STRIP):
            R.g.near[L][k] = 1
    for net, x, y in RP.VIAS:
        R.via(net, x, y, size=VIA)
        R._item(net, ("disc", x, y, VIA[0] / 2), [IN2, IN3], clear=0.2, what="via")


def poly(board, layer, net, pts):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_POLY)
    o = pcbnew.SHAPE_POLY_SET()
    o.NewOutline()
    for x, y in pts:
        o.Append(BD.P(x, y))
    s.SetPolyShape(o)
    s.SetFilled(True)
    s.SetWidth(0)
    s.SetLayer(layer)
    s.SetNet(board.FindNet(net))
    board.Add(s)


def rule_area(board, layers, pts, tracks=True, vias=True, fills=True, name=""):
    """No copper of the ticked kinds inside pts."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(board.GetLayerID(l))
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(fills)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    if name:
        z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(BD.P(x, y))
    board.Add(z)


def rect(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def launches(R, board):
    """Each jack's taper, its voids, and the ground vias down its pads."""
    hw = LG.VOID_W / 2
    for ref in ("J1", "J2", "J3", "J4"):
        x, y, a = PL.P[ref]
        T = {0: lambda d, s: (x - d, y + s), 90: lambda d, s: (x + s, y + d)}[a]        # d inland from the edge, s across   # noqa: B023,E731
        net = RP._C.parts[ref].net["1"]
        a, b = LG.PAD_LEN - 0.01, LG.PAD_LEN + LG.TAPER
        poly(board, pcbnew.F_Cu, net, [T(a, -LG.PAD_W / 2), T(a, LG.PAD_W / 2), T(b, stack.LINE_W / 2), T(b, -stack.LINE_W / 2)])
        R._item(net, ("seg", *T(a - 0.2, 0), *T(b + 0.1, 0), stack.LINE_W / 2), [F], clear=RF_CLEAR, what="track")

        def box(d0, s0, d1, s1):
            p, q = T(d0, s0), T(d1, s1)
            return min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])
        for l in LG.VOID_LAYERS:
            rule_area(board, [l], rect(box(LG.STRIP_TO.get(l, 0), -hw, LG.VOID_LEN, hw)), name="launch " + ref)
        g0, g1 = LG.PAD_W / 2 + LG.GAP_PAD, stack.LINE_W / 2 + stack.LINE_GAP          # the top pour stands back as in the solve
        rule_area(board, ["F.Cu"], [T(0, -g0), T(0, g0), T(LG.PAD_LEN, g0), T(b, g1), T(b, -g1), T(LG.PAD_LEN, -g0)], tracks=False, vias=True,
                  name="pour back " + ref)
        m = 0.2                                         # a track's half width and the grid's step past the void's edge
        R.keepout(*box(0, -hw - m, LG.VOID_LEN + m, hw + m), [IN2, IN3], via=True)
        R.keepout(*box(LG.PAD_LEN, -g0 - 0.25, b + 0.1, g0 + 0.25), [], via=True)       # no via where the top pour stands back round the taper
        R.keepout(*box(0, -hw - m, LG.VOID_LEN + m, hw + m), [BK], via=False)
        LAUNCHES.append(box(0, -LG.PITCH, b + 0.6, LG.PITCH))
        for s in (-1, 1):
            for d in LG.GND_VIAS_X:
                R.via("GND", *T(d, s * LG.PITCH))
                bump("launch vias")


def windows(R, board):
    for name, b in RP.openings():
        rule_area(board, ["In1.Cu"], rect(b), name="under " + name)
        R.keepout(b[0] - 0.2, b[1] - 0.2, b[2] + 0.2, b[3] + 0.2, [IN2], via=True)
        OPENINGS.append(b)


# ---- vias in pads: filled and capped, which six layers from JLCPCB bring anyway
def in_pad(R, net, x, y, what):
    """A via of `net` at (x, y), inside one of its own pads, if the other layers have room and no drill is near."""
    if any(math.hypot(x - v[0], y - v[1]) < 0.25 + VIA[1] for v in in_pad.drills) or not R.clear_of(x, y, VIA[0] / 2, net):
        return False
    if any(math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) < VIA[0] / 2 + 0.02 for a, b, c, d in OPENINGS):
        return False
    R.via(net, x, y, size=VIA)
    in_pad.drills.append((x, y))
    bump(what)
    return True


in_pad.drills = []


def poured(net, x, y):
    return net in ("GND", "3V3_D") or net in POURS and RT.point_in_poly(x, y, POURS[net])


def pad_vias(R, fps, c):
    """3V3_D has users far outside its pour: their capacitors' vias are where the router meets them.
    Each paddle on a grid of vias; each small part's ground or supply pad, and each piece of a shield's foot, on a via of its own."""
    in_pad.drills = [(it.shape[1], it.shape[2]) for it in R.items if it.what == "via"]
    for ref, away in (("D20", -1), ("D30", 1)):          # the jacks' diodes: 0.36 mm pads, the ground via in the pad, its ring away from the line
        x, y = PL.pin(ref, "2")
        if not in_pad(R, "GND", x, y + 0.05 * away, "in pads"):
            raise SystemExit("no room for %s's ground via" % ref)
    for ref, fp in sorted(fps.items()):
        own = {p.GetNumber() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH}       # a paddle that brings its vias
        for p in fp.Pads():
            if ref not in PL.CANS and p.GetNumber() in own:
                continue
            net, (x, y) = p.GetNetname(), BD.B(p.GetPosition())
            if not net or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not poured(net, x, y) or ref[0] == "J" and ref not in PL.BACK:
                continue
            b = p.GetBoundingBox()
            w, h = pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight())
            if min(w, h) < 0.5:
                continue                                # a fine pin: its via stands beside it (fanout)
            pitch = 1.3 if ref in PL.CANS else 0.9 if ref == "U12" else 0.72 if ref in ("U22", "U32") else 0.7 if ref[0] == "C" else 1.0     # nine under a demodulator, as its maker has
            nx, ny = max(1, int((w - 0.55) / pitch) + 1), max(1, int((h - 0.55) / pitch) + 1)
            if ref[0] in "RCL" and max(w, h) < 1.0:
                nx = ny = 1
            for i in range(nx):
                for j in range(ny):
                    in_pad(R, net, x + pitch * (i - (nx - 1) / 2), y + pitch * (j - (ny - 1) / 2), "in pads")


def to_paddle(R, fps):
    """The ground pins beside a paddle straight into it, on the top."""
    for ref, fp in sorted(fps.items()):
        if ref[0] != "U":
            continue
        pads = [p for p in fp.Pads() if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        if not pads:
            continue
        big = max(pads, key=lambda p: p.GetSizeX() * p.GetSizeY())
        bb = big.GetBoundingBox()
        w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
        if min(w, h) < 1.2:
            continue
        cx, cy = BD.B(big.GetPosition())
        for p in pads:
            x, y = BD.B(p.GetPosition())
            if p.GetNumber() == big.GetNumber() or min(pcbnew.ToMM(p.GetSizeX()), pcbnew.ToMM(p.GetSizeY())) > 0.45:
                continue
            q = (min(max(x, cx - w / 2 + 0.2), cx + w / 2 - 0.2), min(max(y, cy - h / 2 + 0.2), cy + h / 2 - 0.2))
            if abs(q[0] - x) < 0.01 or abs(q[1] - y) < 0.01:                            # a corner pin has the pour's way
                R.track("GND", F, (x, y), q, 0.15)


def stubs(R):
    """Each supply pin to its capacitor on the top, so that what the chip draws in a hurry never sees a via (review of 2026-12-24). The capacitors' own vias
    then feed both. And the regulators' ins and outs, which carry most of an ampere, on wide copper."""
    pin, pad = PL.pin, RP.pad
    for u, y in (("22", 1), ("32", 1)):                 # the demodulators: three supply pins
        a = pad("C%s21" % u, "5V_RX"), pad("C%s11" % u, "5V_RX")
        b = pad("C%s22" % u, "5V_RX"), pad("C%s12" % u, "5V_RX")
        for n, (near, far), s in (("6", a, -1), ("13", b, 1)):
            p = pin("U" + u, n)
            R.polyline("5V_RX", F, [p, (p[0], near[1] - 0.5 * s), near, far], 0.25)
        p, q, r = pin("U" + u, "24"), pad("C%s23" % u, "5V_RX"), pad("C%s13" % u, "5V_RX")
        R.polyline("5V_RX", F, [p, (q[0] - 0.45, p[1]), q, r], 0.25)
    for u in ("23", "24", "33", "34"):                  # the baseband amplifiers: four pins in a row
        q = pad("C%s22" % u, "5V_RX")
        row = [pin("U" + u, n) for n in "5678"]
        bar = row[0][1] + 0.45
        for p in row:
            R.polyline("5V_RX", F, [p, (p[0], bar)], 0.2)
        R.polyline("5V_RX", F, [(row[0][0], bar), (row[3][0], bar)], 0.25)
        R.polyline("5V_RX", F, [(q[0], bar), q], 0.4)
    for u, rail in (("41", "5V_PA"), ("42", "5V_RX")):
        U, ci = "U" + u, pad("C%s01" % u, "V6")
        c2, c3 = pad("C%s02" % u, rail), pad("C%s03" % u, rail)
        a, b = pin(U, "15"), pin(U, "16")
        R.polyline("V6", F, [a, (a[0] + 0.45, a[1]), (ci[0] - 0.2, ci[1] + 0.35)], 0.5)
        R.polyline("V6", F, [(b[0], ci[1]), ci], 0.3)
        a, b = pin(U, "1"), pin(U, "20")
        R.polyline(rail, F, [a, (a[0] - 0.6, a[1]), (c3[0] + 0.2, c3[1] - 0.4)], 0.5)
        R.polyline(rail, F, [(b[0], c2[1]), c2], 0.3)
        R.polyline(rail, F, [c2, c3], 0.8)
    q = [pad(r, "5V_PA") for r in ("C1204", "C1205", "C1203")]
    R.polyline("5V_PA", F, q, 0.4)                      # the amplifier's two supply groups, each capacitor with its own vias
    R.polyline("5V_PA", F, [pad("C1207", "5V_PA"), pad("C1206", "5V_PA")], 0.4)
    p, q = pin("U3", "7"), pad("C306", "9V0")           # past the op amp's empty pin 8
    R.polyline("9V0", F, [p, (p[0] - 0.75, p[1] + 0.05), (p[0] - 1.37, p[1] + 0.67), (p[0] - 1.37, q[1] - 0.45), (q[0] - 0.2, q[1])], 0.2)
    R.polyline("3V3_PLL", F, [pin("Y1", "4"), pad("C101", "3V3_PLL")], 0.3)


def echoes(R):
    """The four balanced pairs from the amplifiers' last resistors (x = 89.6) down the east side and west to their capacitors (y = 41.2), nested so
    that none crosses another. Receiver 1 on In2, receiver 2 on In3: each layer has ground, or a quiet supply, on both sides."""
    for amp, L, xp, xn, yp, yn in (("24", IN2, 90.05, 90.35, 40.15, 40.45), ("23", IN2, 90.75, 91.05, 40.75, None),
                                   ("34", IN3, 89.85, 90.15, 38.65, 38.95), ("33", IN3, 91.10, 91.40, 40.15, 40.45)):
        for leg, r, cap, x, y in (("P", "R%s31", "C%s31", xp, yp), ("N", "R%s32", "C%s32", xn, yn)):
            net = "A%s_H%s" % (amp, leg)
            a, b = RP.pad(r % amp, net), RP.pad(cap % amp, net)
            for q in (a, b):
                if not in_pad(R, net, *q, "echo vias"):
                    raise SystemExit("no room for %s's via at %s" % (net, q))
            y = b[1] if y is None else y
            R.polyline(net, L, chamfer([a, (x, a[1]), (x, y), (b[0], y), b]), 0.15)


# Pins that the first routing found walled in: each one's way out to a via, drawn. (net, points from the pad; the via stands on the last)
def escapes(R):
    U1 = lambda n: PL.pin("U1", n)                      # noqa: E731
    out = []
    for n, x in (("14", 60.15), ("15", 60.75), ("16", 60.15), ("17", 60.75)):           # SCK, MOSI, LE, MUXOUT: east, in two columns
        out.append((RP._C.parts["U1"].net[n], [U1(n), (x, U1(n)[1])]))
    for n, x in (("20", 58.28), ("21", 57.67)):         # the ramp's trigger and the lock flag: north, between the pins and their capacitors
        px, py = U1(n)
        out.append((RP._C.parts["U1"].net[n], [(px, py), (px, 16.85), (x, 16.85 - abs(x - px)), (x, 16.35)]))
    a = RP.pad("C117", "5V_CP")                         # the pump's supply between two capacitors: 0.48 mm, off the router's grid
    b = RP.pad("R304", "5V_CP")
    R.polyline("5V_CP", F, [a, (58.55, a[1]), (58.55, b[1] + 1.8), (b[0], b[1] + 1.8 - (b[0] - 58.55)), b], 0.15)
    for n, x in (("16", 28.90), ("17", 28.30), ("18", 28.90)):                          # the attenuator's three, west
        p = PL.pin("U11", n)
        out.append((RP._C.parts["U11"].net[n], [p, (x, p[1])]))
    x, y = PL.P["U14"][:2]                              # the chopper's ground is a star: a via beyond its north and south points
    out += [("GND", [(x, y + s * 0.55), (x, y + s * 0.95)]) for s in (-1, 1)]
    out.append(("CAL_CHOP_R", [PL.pin("U15", "1"), (95.60, PL.pin("U15", "1")[1])]))
    for net, k in (("MON_TUNE", 1), ("MON_V6", 2), ("MON_9V", 3)):
        out += [(net, [RP.pad("R53%d2" % k, net)]), (net, [RP.pad("C53%d1" % k, net)])]                 # in the pads
    for net, pts in out:
        R.polyline(net, F, pts, 0.15)
        x, y = pts[-1]
        if not R.clear_of(x, y, VIA[0] / 2, net) or any(math.hypot(x - v[0], y - v[1]) < 0.5 for v in in_pad.drills):
            near = [(it.net, it.what, [round(v, 2) if isinstance(v, float) else v for v in it.shape]) for it in R.items
                    if it.net != net and it.shape and math.hypot(it.shape[1] - x, it.shape[2] - y) < 1.0]
            raise SystemExit("no room for %s's via at (%.2f, %.2f), near %s" % (net, x, y, near))
        R.via(net, x, y, size=VIA)
        in_pad.drills.append((x, y))
        bump("escapes")


def round_the_outside(R):
    """The chopper stands beyond the receivers' can. Its clock and its supply go round that can on In3, not under the receivers, where the router put
    them first: between the bench jacks and the connector, then up the board's east side."""
    a, b = RP.pad("C4602", "3V3_D"), RP.pad("C1501", "3V3_D")
    c, d = RP.pad("R2072", "CAL_CHOP_R"), (95.60, PL.pin("U15", "1")[1])
    for net, q in (("3V3_D", a), ("3V3_D", b), ("CAL_CHOP_R", c)):
        if not in_pad(R, net, *q, "in pads"):
            raise SystemExit("no room for %s's via at %s" % (net, q))
    R.polyline("3V3_D", IN3, chamfer([a, (a[0], 49.6), (93.45, 49.6), (93.45, 15.3), (b[0], 15.3), b], 0.8), 0.3)
    R.polyline("CAL_CHOP_R", IN3, chamfer([c, (c[0], 50.15), (93.95, 50.15), (93.95, d[1]), d], 0.8), 0.15)


def walls(R):
    """No slow track on the top through a can's wall: the notches are the RF lines', and a foot is soldered over the rest."""
    for ref in PL.CANS:
        for b in PL.feet(ref):
            R.keepout(*b, [F], via=False)


def chamfer(pts, r=0.3):
    """Square corners cut at 45 degrees, where the pieces are long enough."""
    out = [pts[0]]
    for p, q, s in zip(pts, pts[1:], pts[2:]):
        u, v = math.dist(p, q), math.dist(q, s)
        c = min(r, u / 2, v / 2)
        if c > 0.05:
            out += [(q[0] + (p[0] - q[0]) * c / u, q[1] + (p[1] - q[1]) * c / u), (q[0] + (s[0] - q[0]) * c / v, q[1] + (s[1] - q[1]) * c / v)]
        elif u > 1e-6:
            out.append(q)
    return out + [pts[-1]]


class lifted:
    """The ground net's own copper out of the router's grid while a batch of its vias is tried."""
    def __init__(self, R):
        self.R = R

    def __enter__(self):
        self.R.lift("GND")

    def __exit__(self, *a):
        self.R.drop("GND")


class signals_only:
    """While signals and rails are routed: no via and no track on In2 that would take ground from under an opening (half its width and the pour's clearance: a track 0.25 mm off took 4 % of R1102's), and no via within FRAME_ROOM of a shield frame's land. The frames are soldered by hand, with more solder than a stencil gives, and solder mask alone
    between a land and a via is what a hot iron and a scratch go through. (Until 2026-12-29 five signal vias stood 0.17 to 0.28 mm from them, and the bring-up asked to measure each.)"""
    FRAME_ROOM, VIA_BY, TRACK_BY = 0.5, 0.45, 0.33

    def __init__(self, R):
        self.R = R

    def __enter__(self):
        g, self.mine = self.R.g, []
        lands = [it.shape for it in self.R.items if it.net == "GND" and it.what.split(".")[0] in PL.CANS]
        if not lands:
            raise SystemExit("signals_only: found no frame's land")
        for s in lands:
            for k in g.shape_cells(s, VIA[0] / 2 + self.FRAME_ROOM + 0.03):         # 0.03: the grid's rounding
                self.shut(g.novia, k)
        for a, b, c, d in OPENINGS:
            for what, room in ((g.novia, self.VIA_BY), (g.keep[IN2], self.TRACK_BY)):
                for k in g.shape_cells(("rect", (a + c) / 2, (b + d) / 2, (c - a) / 2, (d - b) / 2, 0), room):
                    self.shut(what, k)

    def shut(self, what, k):
        if not what[k]:
            what[k] = 1
            self.mine.append((what, k))

    def __exit__(self, *a):
        for what, k in self.mine:
            what[k] = 0
        for it in self.R.items:                         # what the vias laid meanwhile keep free for themselves
            if it.what == "via":
                self.R._novia(it.shape[1], it.shape[2], VIA[1] + 0.27)


def try_via(R, x, y, what="stitch", printed=False):
    """A ground via at (x, y) if every layer has room for it. Only inside lifted(R). printed: under the legends too (the vias are filled, capped and under mask: ink lies flat on them)."""
    if not (0.7 < x < W - 0.7 and 0.7 < y < H - 0.7):
        return False
    if math.hypot(max(ROUND - x, 0, x - W + ROUND), max(ROUND - y, 0, y - H + ROUND)) > ROUND - 0.7:
        return False                                    # the board's corners are round
    if what == "loose" and any(a < x < c and b < y < d for a, b, c, d in LAUNCHES):
        return False
    k = R.g.k(x, y)
    if not printed and any(a - 0.25 < x < c + 0.25 and b - 0.25 < y < d + 0.25 for a, b, c, d in TEXTS):
        return False
    if any(R.g.keep[L][k] for L in range(GR.NL)):
        return False
    if any(math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) < VIA[0] / 2 + 0.02 for a, b, c, d in OPENINGS):
        return False
    if not R.clear_of(x, y, VIA[0] / 2, "GND") or not hole_room(R, x, y):
        return False
    R.via("GND", x, y, size=VIA)
    R.g.sub(R.items[-1].stamp)                          # lifted like the rest
    bump(what)
    return True


def hole_room(R, x, y):
    """0.25 mm between drills, and no via in or against a ground pad of a part (solder would run off into it)."""
    for i in (int((x - 0.6) // 2), int((x + 0.6) // 2)):
        for j in (int((y - 0.6) // 2), int((y + 0.6) // 2)):
            for it in R.tiles.get((i, j), ()):
                s = it.shape
                if it.net != "GND" and it.what != "npth":
                    continue
                if it.what == "via" and math.hypot(x - s[1], y - s[2]) < 0.27 + VIA[1]:
                    return False
                if it.what not in ("via", "track") and s[0] == "rect":
                    ca, sa = math.cos(math.radians(s[5])), math.sin(math.radians(s[5]))
                    ux, uy = (x - s[1]) * ca + (y - s[2]) * sa, -(x - s[1]) * sa + (y - s[2]) * ca
                    if math.hypot(max(0.0, abs(ux) - s[3]), max(0.0, abs(uy) - s[4])) < VIA[0] / 2 + 0.05:
                        return False
                if it.what not in ("via", "track") and s[0] != "rect" and math.hypot(x - s[1], y - s[2]) < s[3 if s[0] == "disc" else 5] + VIA[0] / 2 + 0.2:
                    return False
    return True


def via_rings(R):
    """Ground vias round every RF via: up to four, spread round it, as near as the line lets them."""
    for _, vx, vy in RP.VIAS:
        got = []
        for r in (0.8, 0.9, 1.0, 1.1):
            for k in range(16):
                if len(got) >= 4:
                    break
                a = math.radians(45 + 22.5 * k)
                x, y = vx + r * math.cos(a), vy + r * math.sin(a)
                if all(math.hypot(x - p, y - q) > 0.75 for p, q in got) and try_via(R, x, y, what="ring"):
                    got.append((x, y))


def fences(R):
    """Ground vias down both sides of every line, FENCE apart, wherever one fits."""
    placed = []

    def near(x, y, d=FENCE * 0.6):
        return any(math.hypot(a - x, b - y) < d for a, b in placed)
    for _, _, (x0, y0), (x1, y1), _ in runs(0.8):
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        m = max(1, round(L / FENCE))
        for s in (-1, 1):
            for k in range(m):
                t = L * (k + 0.5) / m
                for dt, off in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.2), (0.6, 0), (-0.6, 0), (0, 0.4)):
                    u, o = t + dt, FENCE_OFF + off
                    x, y = x0 + ux * u - uy * s * o, y0 + uy * u + ux * s * o
                    if near(x, y):
                        break
                    if try_via(R, x, y, what="fence"):
                        placed.append((x, y))
                        break


def in_the_way(R, L, x, y):
    """Whether another net's copper keeps the ground off (x, y) on layer L."""
    for it in R.tiles.get((int(x // 2), int(y // 2)), ()):
        if it.net == "GND" or L not in it.cells:
            continue
        s = it.shape
        if s[0] == "disc":
            d = math.hypot(x - s[1], y - s[2]) - s[3]
        elif s[0] == "seg":
            dx, dy = s[3] - s[1], s[4] - s[2]
            t = min(1.0, max(0.0, ((x - s[1]) * dx + (y - s[2]) * dy) / max(dx * dx + dy * dy, 1e-12)))
            d = math.hypot(x - s[1] - t * dx, y - s[2] - t * dy) - s[5]
        else:
            ca, sa = math.cos(math.radians(s[5])), math.sin(math.radians(s[5]))
            ux, uy = (x - s[1]) * ca + (y - s[2]) * sa, -(x - s[1]) * sa + (y - s[2]) * ca
            d = math.hypot(max(0.0, abs(ux) - s[3]), max(0.0, abs(uy) - s[4]))
        if d < it.clear - 0.02:
            return True
    return False


def sides(R, limit):
    """The ground beside an RF line hangs on vias of its own: from every place along a line, on each side, one within `limit` that the copper there leads to.
    A via across the line does nothing for it. A strip between two lines with 19 mm between its vias rang at 4.1 GHz (half a wave), took 12 % of the
    power and coupled the lines at -22 dB; with vias each 4 mm nothing was left of it (sim/field/NOTES.md). 8 mm between two vias is half a wave at 9.7 GHz."""
    G = {}
    for it in R.items:
        if it.net == "GND" and it.plane and it.shape:
            G.setdefault((int(it.shape[1] // 4), int(it.shape[2] // 4)), []).append((it.shape[1], it.shape[2]))
    seen = lambda L, ax, ay, bx, by: not any(                                                                # noqa: E731
        in_the_way(R, L, ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for n in (max(1, int(math.hypot(bx - ax, by - ay) / 0.15)),) for k in range(n))
    bare, off = 0, stack.LINE_W / 2 + stack.LINE_GAP + 0.08
    for _, L, (x0, y0), (x1, y1), _ in runs(0.3):
        D = math.hypot(x1 - x0, y1 - y0)
        ux, uy, m = (x1 - x0) / D, (y1 - y0) / D, max(1, round(D))
        for s in (-1, 1):
            at = lambda t, o: (x0 + ux * t - uy * s * o, y0 + uy * t + ux * s * o)                   # noqa: E731,B023
            for k in range(m):
                t = D * (k + 0.5) / m
                px, py = at(t, off)
                if in_the_way(R, L, px, py):
                    continue                    # no ground here: a neighbour's line or a pad
                i, j = int(px // 4), int(py // 4)
                near = sorted((math.hypot(a - px, b - py), a, b) for u in (i - 1, i, i + 1) for v in (j - 1, j, j + 1) for a, b in G.get((u, v), ()))
                if any(d <= limit and seen(L, px, py, a, b) for d, a, b in near):
                    continue
                for dt, o in sorted(((dt, o) for dt in (0, 0.3, -0.3, 0.6, -0.6, 1, -1, 1.5, -1.5, 2, -2, 2.5, -2.5) for o in (0, 0.06, 0.12, 0.2, 0.3, 0.45, 0.6, 0.8, 1.1)),
                                    key=lambda q: abs(q[0]) + 2 * q[1]):
                    x, y = at(t + dt, FENCE_OFF + o)
                    if math.hypot(x - px, y - py) <= limit and seen(L, px, py, x, y) and try_via(R, x, y, what="sides"):
                        G.setdefault((int(x // 4), int(y // 4)), []).append((x, y))
                        break
                else:
                    bare += 1
    print("beside the lines: %d mm with no ground via of their own within %.1f mm" % (bare, limit), flush=True)


def sparse(R, limit=3.2):
    """No place on an RF line further than `limit` from its second nearest ground via (an eighth of a wave at 6 GHz is 3.5)."""
    G = [(it.shape[1], it.shape[2]) for it in R.items if it.net == "GND" and it.plane and it.shape]
    for _, _, (x0, y0), (x1, y1), _ in runs():
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.5))
        for k in range(n + 1):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            if sum(math.hypot(a - px, b - py) < limit for a, b in G) >= 2:
                continue
            for r, a in ((r, a) for r in (0.8, 1.0, 1.25, 1.5, 1.75, 2.0, 2.3, 2.6, 2.9, 3.1) for a in range(0, 360, 15)):
                x, y = px + r * math.cos(math.radians(a)), py + r * math.sin(math.radians(a))
                if all(math.hypot(x - a, y - b) > 1.0 for a, b in G) and try_via(R, x, y, what="sparse"):
                    G.append((x, y))
                    if sum(math.hypot(a - px, b - py) < limit for a, b in G) >= 2:
                        break


def stitch(R, step=4.0, apart=3.2):
    """The rest of the ground: a via wherever none is within `apart`, so that no plane pair or pour is left loose."""
    cell = {}
    for it in R.items:
        if it.net == "GND" and it.plane:
            x, y = R.g.pos(next(iter(next(iter(it.cells.values())))))
            cell.setdefault((int(x // 4), int(y // 4)), []).append((x, y))
    y = 2.5
    while y < H:
        x = 2.5
        while x < W:
            for dx, dy in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8), (1.6, 0), (0, 1.6), (-1.6, 0), (0, -1.6)):
                a, b = x + dx, y + dy
                i, j = int(a // 4), int(b // 4)
                if any(math.hypot(a - p, b - q) < apart for u in (i - 1, i, i + 1) for v in (j - 1, j, j + 1)
                       for p, q in cell.get((u, v), ())):
                    continue
                if try_via(R, a, b, what="stitch"):
                    cell.setdefault((i, j), []).append((a, b))
                    break
            x += step
        y += step


NEAR_RF, LOOSE, LOOSE_FAR = 10.0, 1.8, 3.0                              # mm: gate 30 of ai-pcb-design's list; elsewhere it allows 4


def loose(R, step=0.4):
    """After the last track: the place on the board farthest from a ground via gets one, or as near to it as there is room, until none is over the limit: LOOSE within NEAR_RF of an RF line,
    LOOSE_FAR elsewhere. stitch() walks a grid and keeps out of the legends, and until 2026-12-26 that left the pour's edge 7 mm from its last via in a corner near a jack and 9 mm at the
    south edge: a quarter of a wave at 5 and 4 GHz. Nothing is moved for it."""
    G = [(it.shape[1], it.shape[2]) for it in R.items if it.net == "GND" and it.plane and it.shape]
    segs = [(a, b) for _, _, a, b, _ in runs()]

    def to_line(x, y):
        best = 1e9
        for (x0, y0), (x1, y1) in segs:
            dx, dy = x1 - x0, y1 - y0
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1.0)))
            best = min(best, math.hypot(x - x0 - t * dx, y - y0 - t * dy))
        return best
    cell = {}
    for g in G:
        cell.setdefault((int(g[0] // 3), int(g[1] // 3)), []).append(g)
    limit = {(i, j): LOOSE if to_line(i + 0.5, j + 0.5) < NEAR_RF else LOOSE_FAR for i in range(int(W) + 1) for j in range(int(H) + 1)}
    far = {}
    for i in range(int((W - 1) / step) + 1):
        for j in range(int((H - 1) / step) + 1):
            x, y = 0.5 + i * step, 0.5 + j * step
            u, v = int(x // 3), int(y // 3)
            d = min((math.hypot(x - a, y - b) for r in (u - 1, u, u + 1) for s in (v - 1, v, v + 1) for a, b in cell.get((r, s), ())), default=None)
            if d is None or d > 3.0:
                d = min(math.hypot(x - a, y - b) for a, b in G)
            if d > limit[int(x), int(y)]:
                far[x, y] = d
    before, most, made = len(far), max(far.values(), default=0.0), 0
    ring = sorted(((k * 0.2, m * 0.2) for k in range(-14, 15) for m in range(-14, 15)), key=lambda q: math.hypot(*q))
    stuck = {}
    while far:
        p = max(far, key=far.get)
        most_off = limit[int(p[0]), int(p[1])] * 0.95
        spots = [(p[0] + a, p[1] + b) for a, b in ring if math.hypot(a, b) < min(most_off, far[p] - 0.3)]
        q = next((q for printed in (False, True) for q in spots if try_via(R, *q, what="loose", printed=printed)), None)
        if q is None:
            stuck[p] = far.pop(p)
            continue
        made += 1
        for t in [t for t in far if math.dist(t, q) <= limit[int(t[0]), int(t[1])]]:
            del far[t]
        for t in far:
            far[t] = min(far[t], math.dist(t, q))
        for t in [t for t in stuck if math.dist(t, q) <= limit[int(t[0]), int(t[1])]]:
            del stuck[t]
    n = (int((W - 1) / step) + 1) * (int((H - 1) / step) + 1)
    worst = sorted(stuck.items(), key=lambda t: -t[1])[:3]
    print("far from a ground via: %.1f %% of the board, the most %.1f mm; %d vias more, and %.1f %% is left where there is no room, the most %s" % (
        100 * before / n, most, made, 100 * len(stuck) / n, ", ".join("%.1f mm at (%.1f, %.1f)" % (d, *t) for t, d in worst)), flush=True)


def ground_areas(board, layers=stack.FILLS):
    """Every filled piece of ground on `layers`: (zone, layer, outline's number, polygon, its vias' places, whether a part's pad or
    a track joins it)."""
    ids = [board.GetLayerID(l) for l in layers]
    box_ = lambda b: (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())      # noqa: E731
    holes, flat = [], {L: [] for L in ids}              # read out of KiCad once: its getters are slow
    for t in board.GetTracks():
        if t.GetNetname() == "GND":
            if t.GetClass() == "PCB_VIA":
                holes.append((t.GetPosition(), mm(0.24)))
            elif t.GetLayer() in flat:
                flat[t.GetLayer()].append((box_(t.GetBoundingBox()), t.GetEffectiveShape(t.GetLayer())))
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == "GND":
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    holes.append((p.GetPosition(), max(p.GetSizeX(), p.GetSizeY()) // 2))
                else:
                    for L in ids:
                        if p.IsOnLayer(L):
                            flat[L].append((box_(p.GetBoundingBox()), p.GetEffectiveShape(L)))
    holes = [(p.x, p.y, p, r) for p, r in holes]
    out = []
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "GND":
            continue
        for L in ids:
            if not z.IsOnLayer(L):
                continue
            fill_ = z.GetFilledPolysList(L)
            for k in range(fill_.OutlineCount()):
                one = pcbnew.SHAPE_POLY_SET(fill_.Outline(k))
                for h in range(fill_.HoleCount(k)):
                    one.AddHole(fill_.Hole(k, h))
                a, b, c, d = box_(one.BBox())
                vs = [p for x, y, p, r in holes if a - r < x < c + r and b - r < y < d + r and one.Collide(p, r)]
                smd = any(q[0] < c and q[2] > a and q[1] < d and q[3] > b and one.Collide(s, 1000) for q, s in flat[L])
                out.append((z, L, k, one, vs, smd))
    return out


def second_vias(board, fill, least=1.0):
    """A second ground via, as far from the first as there is room, for every piece of ground over `least` mm2 that hangs on one."""
    R, made, alone = lay.R, 0, []
    with lifted(R):
        for z, L, k, one, vs, smd in ground_areas(board):
            area = one.Area() / 1e12
            if len(vs) != 1 or area < least:
                continue
            b, first = one.BBox(), BD.B(vs[0])
            x0, y0, x1, y1 = *BD.B(b.GetOrigin()), *BD.B(b.GetEnd())
            step = 0.2 if area < 12 else 0.3
            inner = pcbnew.SHAPE_POLY_SET(one)
            inner.Deflate(mm(VIA[0] / 2 - 0.05), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, mm(0.01))
            spots = [(x0 + i * step, y0 + j * step) for i in range(int((x1 - x0) / step) + 1) for j in range(int((y1 - y0) / step) + 1)]
            spots = sorted((q for q in spots if inner.Contains(BD.P(*q))), key=lambda q: -math.dist(q, first))
            if any(math.dist(q, first) > 0.6 and try_via(R, *q, what="second") for q in spots):
                made += 1
            else:
                alone.append((board.GetLayerName(L), round(area, 1), [round(v, 1) for v in first]))
    if made:
        fill(board)
    print("ground pieces on one via: %d given a second; %d have no room: %s" % (made, len(alone), alone))


def drop_orphans(board):
    """Ground copper that no via, plated hole, pad or track joins: KiCad's own island removal leaves slivers. Taken out of the fill."""
    gone = []
    left = {}
    for z, L, k, one, vs, smd in ground_areas(board):
        if vs or smd:
            left.setdefault((z.GetZoneName(), L), (z, []))[1].append(k)
        else:
            left.setdefault((z.GetZoneName(), L), (z, []))
            gone.append((board.GetLayerName(L), round(one.Area() / 1e12, 3)))
    if gone:
        for (name, L), (z, keep) in left.items():
            old = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L))
            for k in reversed(range(old.OutlineCount())):
                if k not in keep:
                    old.DeletePolygon(k)
            z.SetFilledPolysList(L, old)
    print("ground slivers joined to nothing, taken out: %s" % (gone or "none"))


def pours(board):
    R = lay.R
    whole = rect((0, 0, W, H))
    for net, pts in POURS.items():
        R.zone(net, pcbnew.In3_Cu, pts, priority=2, clearance=0.2, min_width=0.2, item=False, connect="solid", name=net)
    for layer, clear, mw in ((pcbnew.In1_Cu, 0.2, 0.2), (pcbnew.In4_Cu, 0.2, 0.2), (pcbnew.In2_Cu, 0.2, 0.2), (pcbnew.In3_Cu, 0.2, 0.2),
                             (pcbnew.F_Cu, stack.LINE_GAP, 0.15), (pcbnew.B_Cu, stack.LINE_GAP, 0.15)):
        z = R.zone("GND", layer, whole, priority=0, clearance=clear, min_width=mw, item=False, name="GND " + board.GetLayerName(layer))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    for fp in board.GetFootprints():                    # the RF side's grounds join the pour solidly; hand-soldered and slow parts keep spokes
        ref = fp.GetReference()
        if ref in lay.solid:
            for p in fp.Pads():
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def heal(board, fill):
    """Pieces of a supply or of the ground that the pours leave loose (a control line on the pour's layer can ring a few vias):
    joined to the rest by a track, and the pours filled again."""
    R = lay.R
    for turn in range(4):
        fill(board)
        todo = [(n, RT.pieces(board, n)) for n in ("GND", *POURS)]
        todo = [(n, p) for n, p in todo if len(p) > 1]
        if not todo:
            return 0
        for net, ps in todo:
            def ids(group):
                at = {tuple(round(v, 2) for v in BD.B(i.GetPosition())) for i in group if i.GetClass() in ("PCB_VIA", "PAD")}
                return [i for i in R.by_net[net] if R.items[i].shape and R.items[i].what != "track"
                        and tuple(round(v, 2) for v in R.items[i].shape[1:3]) in at]
            for small in ps[1:]:
                a, b = ids(small), ids(ps[0])
                ok = bool(a and b)
                if ok:
                    R.lift(net)
                    try:
                        path = R.g.route(R.cells_of(a, inner=True), R.cells_of(b, inner=True), GR.width_class(0.2), layers=(0, 1, 2, 3),
                                         layer_cost={0: 1.0, 1: 1.2, 2: 1.2, 3: 3.0})
                    finally:
                        R.drop(net)
                    ok = path is not None
                if ok:
                    old = len(R.items)
                    R.lay(net, path, 0.2)
                    for L, k in (path[0], path[-1]):
                        R.snap(net, L, k, 0.2, old)
                x, y = BD.B(small[0].GetPosition())
                print("   %s: a loose piece of %d items at (%.1f, %.1f) %s" % (net, len(small), x, y, "joined" if ok else "NOT JOINED"))
    fill(board)
    return sum(len(RT.pieces(board, n)) - 1 for n in ("GND", *POURS))


def widths(net):
    return {"V6": 0.5, "5V_PA": 0.5, "5V_RX": 0.4}.get(net, 0.3 if net in SUPPLIES else 0.15)


TOP = {0: 1.0, 1: 1.6, 2: 2.6, 3: 2.4}                   # local nets: on the top where they can be
FIRST = ["VTUNE", "CP", "LF_IN", "LF_Z", "LF_OUT", "LF_REF", "OSCIN", "OSCIN_N", "FIN_N", "FIN_R", "REF_N"]
FIRST_FILE = os.path.join(HERE, "route_first.json")     # nets that found no way in an earlier build and go before the rest:
EARLY = json.load(open(FIRST_FILE)) if os.path.exists(FIRST_FILE) else []       # gen/board.py adds to it and builds again


def route_one(R, n, w, cost, local=False):
    ok = R.route_net(n, w, layer_cost=cost, bbox_margin=12.0)
    if not ok and w > 0.15:
        R.failed.pop()
        ok = R.route_net(n, 0.2 if w > 0.2 else 0.15, layer_cost=cost, bbox_margin=12.0)
    if not ok and not local:
        R.failed.pop()
        ok = R.route_net(n, 0.15, layer_cost=cost)
    if not ok:
        print("   UNROUTED %s: %s" % R.failed[-1], flush=True)
    return ok


def plan(R, c):
    """The nets the router lays: local ones (short, and those of FIRST) before the ground's and supplies' fan-out takes the
    room round their pins; then the rest, supplies first, then by length."""
    rf = {ln[0] for ln in RP.LINES}
    local, rest = [], []
    for n in c.nets:
        if n == "GND" or len(c.nets[n]) < 2 or (n in rf and R.unrouted(n) == 0):
            continue
        pts = [PL.pin(r, p) for r, p in c.nets[n]]
        span = max(p[0] for p in pts) - min(p[0] for p in pts) + max(p[1] for p in pts) - min(p[1] for p in pts)
        if n in SUPPLIES:
            rest.append((0, span, n))
        elif n in FIRST or span < 9.0 or n in rf:
            local.append((EARLY.index(n) - 1000 if n in EARLY else FIRST.index(n) if n in FIRST else 100 + span, n))
        else:
            rest.append((1, EARLY.index(n) - 1000 if n in EARLY else span, n))
    return [n for _, n in sorted(local)], [n for _, _, n in sorted(rest)]


def lay(board, fps, c, args):
    import time
    t0 = time.time()
    R = lay.R = RT.Router(board, BD.P, BD.B, W, H)
    RT.PLANES.clear()
    RT.PLANES["GND"] = None
    RT.PLANES.update(POURS)
    for x, y in PL.HOLES:                               # nothing under a screw's head or a standoff but the planes' ground
        for L in (F, IN2, BK, IN3):
            for k in R.g._disc(x, y, PL.HOLE_KEEP):
                R.g.keep[L][k] = 1
                R.g.novia[k] = 1
    R.load_pads()
    rf_lines(R)
    launches(R, board)
    windows(R, board)
    rf_blocks = ("synthesizer", "transmitter", "calibration", "receiver 1", "receiver 2")
    lay.solid = {i.ref for i in c.parts.values() if i.block in rf_blocks and i.ref[0] != "J"} | {i for i in c.parts if i[:3] in ("C41", "C42")} | {"J1", "J2", "J3", "J4"} | set(PL.CANS)
    in_pad.drills = [(it.shape[1], it.shape[2]) for it in R.items if it.what == "via"]
    echoes(R)
    escapes(R)
    round_the_outside(R)
    pad_vias(R, fps, c)
    to_paddle(R, fps)
    stubs(R)
    print("planned: %d tracks, %d vias, %.0f s" % (R.n_tracks, R.n_vias, time.time() - t0))
    with lifted(R):
        via_rings(R)
        for x, y in RP.by_filter():
            if not try_via(R, x, y, what="by FL2", printed=True):
                print("no room for the ground via by FL2 at (%.2f, %.2f)" % (x, y))
        sides(R, 4.0)                                   # before the tracks take the room
    walls(R)
    for b in TRUNKS:
        R.keepout(*b, [IN3], via=False)
    for a, b, c1, d in TEXTS:
        for i in range(math.floor(a * 10), math.ceil(c1 * 10) + 1):
            for j in range(math.floor(b * 10), math.ceil(d * 10) + 1):
                R.g.novia[R.g.k(i / 10, j / 10)] = 1
    local, rest = plan(R, c)
    if "--planned" not in args:
        with signals_only(R):
            for n in local:
                route_one(R, n, widths(n), TOP, local=True)
        print("local nets: %d, %.0f s" % (len(local), time.time() - t0), flush=True)
        R.keepout(*LOOP, [IN2], via=False)              # no line that comes from elsewhere under the oscillator, the op amp and the loop's filter
    for net in ("GND", *POURS):
        n = R.fanout(net, width=0.2, reach=1.8, skip=("U14.",))
        print("fan-out %s: %d vias" % (net, n))
    if "--planned" not in args:
        R.g.weight = 1.7
        with signals_only(R):
            for n in rest:
                t1 = time.time()
                route_one(R, n, widths(n), stack.RAILS if widths(n) > 0.2 else stack.ANY)
                if time.time() - t1 > 8:
                    print("      %s took %.0f s" % (n, time.time() - t1), flush=True)
        print("routed: %d tracks, %d vias, %.0f s" % (R.n_tracks, R.n_vias, time.time() - t0))
    with lifted(R):
        fences(R)
        sides(R, 3.0)
        sparse(R)
        stitch(R, step=3.0, apart=2.4)
        loose(R)
    print("ground vias: %s; all vias %d; %.0f s" % (COUNT, R.n_vias, time.time() - t0))
    left = {n: R.unrouted(n) for n in R.by_net if not n.startswith("<") and R.unrouted(n) and n != "GND"}
    print("nets with unjoined pieces: %d %s" % (len(left), left))
    if "--planned" not in args:
        json.dump(sorted(left), open(os.path.join(os.path.dirname(HERE), "build", "unrouted.json"), "w"))
    return len(left) if "--planned" not in args else 0
