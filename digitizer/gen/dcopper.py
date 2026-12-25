"""The digitizer's copper laid by plan, before any router: planes, the supplies' regions, the converters' pours, a filled via in every pad that a plane
serves and in the FPGA's inner balls; then the routes kept from the router. Used by dboard.py. After ECP5-white-rabbit's gen/copper.py.

Millimetres in dplace.py's frame (seen from below: x east, y north, down the page).
"""
import collections
import itertools
import json
import math
import os
import re

import dplace as PL
import dstack as stack

HERE = os.path.dirname(os.path.abspath(__file__))
KEPT = os.path.join(HERE, "routes.json")
W, H = PL.W, PL.H
E = 0.5                                                                 # planes end this far inside the board's edge
WHOLE = [(E, PL.SOUTH + E), (W - E, PL.SOUTH + E), (W - E, H - E), (E, H - E)]
OURS, STOCK = "${KIPRJMOD}/lib/DroneSAR-D.3dshapes/%s.wrl", "${KICAD10_3DMODEL_DIR}/%s.step"
MODEL = {"C_0402_BGA": STOCK % "Capacitor_SMD.3dshapes/C_0402_1005Metric", "XT60PW-M_Amass2025": OURS % "XT60PW-M", "RJ45_Hanrun_HR911130A": OURS % "HR911130A", "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm": OURS % "RPW0010A",
         "Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm": OURS % "RPW0010A", "Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm": OURS % "OSC3225_box",
         "ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17": STOCK % "Package_DFN_QFN.3dshapes/QFN-64-1EP_9x9mm_P0.5mm_EP6x6mm",
         "VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm": STOCK % "Package_DFN_QFN.3dshapes/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm",
         "Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm": STOCK % "Package_SO.3dshapes/HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm"}

# ---- In2: one region a supply, the first to hold a point owns it; 3.3 V has the rest -------------------------------------------------------
_1V1 = [(44.35, 18.1), (53.6, 18.1), (53.6, 21.9), (59.9, 21.9), (59.9, 25.0), (61.42, 25.0), (61.42, 33.82), (64.9, 33.82), (65.3, 33.2), (67.1, 33.2), (68.75, 34.85), (70.2, 34.85), (70.2, 37.3), (63.4, 37.3), (62.95, 34.62), (61.42, 34.62), (61.42, 34.78), (59.6, 34.78), (59.6, 34.62),
        (58.78, 34.62), (58.78, 29.9), (59.58, 29.9), (59.58, 27.5), (53.6, 27.5), (53.6, 26.4), (50.9, 26.4), (50.9, 22.5), (44.35, 22.5)]           # two fields with 2 mm between them: they once met at a corner beside a via, 0.14 mm wide
_1V8D = [(71.2, 12.3), (78.1, 12.3), (78.1, 24.4), (73.95, 27.2), (73.95, 33.4), (78.1, 34.4), (78.1, 46.5), (69.0, 46.5), (69.0, 34.85), (64.5, 34.85), (64.5, 33.82), (61.25, 33.82), (61.25, 32.2), (63.5, 32.2),
         (64.5, 31.3), (69.0, 31.3), (69.0, 15.4), (71.2, 15.4)]
REGIONS = [
    ("VBAT", [(14.4, 6.3), (38.8, 6.3), (38.8, 10.3), (20.9, 10.3), (20.9, 25.5), (22.6, 25.5), (22.6, 28.0), (19.9, 28.9), (19.9, 29.4), (9.0, 29.4), (9.0, 25.5), (14.4, 25.5)]),
    ("V6", [(40.2, 13.85), (50.9, 13.85), (50.9, 16.3), (52.0, 16.3), (52.0, 17.75), (44.0, 17.75), (44.0, 22.85), (49.4, 22.85), (49.4, 24.5), (48.35, 24.5), (48.35, 33.4), (45.5, 33.4), (45.5, 32.4), (30.2, 32.4),
            (30.2, 25.5), (36.3, 21.6), (40.2, 21.6)]),
    ("1V1", _1V1), ("1V8D", _1V8D),                                      # the FPGA's core and its two banks: each reaches its balls between the other's
    ("1V8A", [(81.2, 26.6), (86.6, 26.6), (86.6, 35.4), (83.6, 35.4), (83.2, 33.2), (83.2, 28.6), (81.2, 28.6)]),
    ("1V8A_A", [(80.9, 33.7), (83.2, 33.7), (83.2, 35.7), (85.3, 35.7), (85.3, 46.8), (80.9, 46.8)]),
    ("1V8A_B", [(80.9, 13.0), (85.2, 13.0), (85.2, 26.2), (80.9, 26.2)]),
    ("3V3_DRV", [(90.9, 8.8), (93.4, 8.8), (93.4, 45.2), (90.9, 45.2), (90.9, 21.4), (87.3, 21.4), (87.3, 17.9), (90.9, 17.9)]),
    ("1V0", [(28.62, 36.3), (39.8, 36.3), (39.8, 37.9), (31.75, 37.9), (31.75, 41.7), (33.0, 41.7), (33.0, 43.4), (28.7, 43.4), (28.7, 42.4), (27.05, 42.4), (27.05, 38.62), (28.62, 38.62)]),
    ("3V3_ETH", [(24.4, 35.4), (28.4, 35.4), (28.4, 38.47), (26.85, 38.47), (26.85, 42.55), (28.5, 42.55), (28.5, 43.8), (24.4, 43.8)]),
    ("3V3", WHOLE),                                                     # and 3.3 V has the rest: the last, so every region above cuts it
]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def inside(x, y, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def deep(x, y, poly, m=0.3):
    return all(inside(x + dx, y + dy, poly) for dx in (-m, m) for dy in (-m, m))


def plane_at(net, x, y):
    """Is there copper of this net, by plan, under this point?"""
    if net == "GND":
        return True
    for n, poly in REGIONS:
        if inside(x, y, poly):
            return n == net and deep(x, y, poly) and not any(inside(x + dx, y + dy, q) for m, q in REGIONS if m != net and REGIONS.index((m, q)) < REGIONS.index((n, poly)) for dx in (-0.3, 0.3) for dy in (-0.3, 0.3))
    return False


def hull(pts):
    pts = sorted(set(pts))

    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    a, b = half(pts), half(pts[::-1])
    return a[:-1] + b[:-1]


def area(p):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]))) / 2


def to_line(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


# ---- vias in pads ------------------------------------------------------------------------------------------------------------------------
class Vias:
    """Places vias and refuses one that would come too near another net's pad or another hole."""
    def __init__(self, cu, pads):
        self.cu, self.pads, self.at = cu, pads, []
        self.grid = collections.defaultdict(list)
        for p in pads:
            for i in range(int((p[3] - p[5] / 2 - 1) // 2), int((p[3] + p[5] / 2 + 1) // 2) + 1):
                for j in range(int((p[4] - p[6] / 2 - 1) // 2), int((p[4] + p[6] / 2 + 1) // 2) + 1):
                    self.grid[i, j].append(p)

    def free(self, net, x, y, size, gap=0.13):
        r = size[0] / 2
        if not (0.35 + r < x < W - 0.35 - r and PL.SOUTH + 0.35 + r < y < H - 0.35 - r) or any(math.hypot(x - a, y - b) < PL.SCREW + r for a, b in PL.HOLES) and net != "GND":
            return False
        if any(max(abs(x - a), abs(y - b)) < 1.2 + r for a, b in PL.FIDUCIALS) or (PL.MARKERS[0] - r < x < PL.MARKERS[2] + r and PL.MARKERS[1] - r < y < PL.MARKERS[3] + r):
            return False
        for q in self.grid[int(x // 2), int(y // 2)]:
            dx, dy = max(0, abs(x - q[3]) - q[5] / 2), max(0, abs(y - q[4]) - q[6] / 2)
            if q[2] != net and math.hypot(dx, dy) < r + gap:
                return False
            if q[7] and (math.hypot(x - q[3], y - q[4]) < (size[1] + q[7]) / 2 + 0.27 or math.hypot(dx, dy) < r + 0.1):       # nor in a pin's own soldered ring
                return False
        if any(n != net and any(inside(x + dx, y + dy, h) for dx in (-r, 0, r) for dy in (-r, 0, r)) for n, h in LAID) and \
                not any(q[2] == net and abs(x - q[3]) <= q[5] / 2 and abs(y - q[4]) <= q[6] / 2 for q in self.grid[int(x // 2), int(y // 2)]):          # not through another net's pour
            return False
        if any(n != net and to_line(x, y, a, b) < r + w / 2 + gap for n, a, b, w in self.cu.laid.get((int(x // 2), int(y // 2)), ())):
            return False
        return all(math.hypot(x - a, y - b) >= max((size[1] + d) / 2 + 0.27, (r + s / 2 + gap) if n != net else 0) for n, a, b, s, d in self.at if abs(a - x) < 2 and abs(b - y) < 2)

    def put(self, net, x, y, size, gap=0.13):
        if not self.free(net, x, y, size, gap):
            return False
        self.at.append((net, x, y, *size))
        self.cu.via(net, round(x, 3), round(y, 3), size)
        return True


# pads that must see one other pad and nothing between: the battery shunt's two sense lines (planned below), never the plane beside them
MEASURED = {("R801", "1"), ("R802", "1")}


def served_vias(v, pads):
    """A via through each pin that has its capacitor behind it, where the two pads lie on each other."""
    by = {(p[0], str(p[1])): p for p in pads}
    for ref, (u, pin, *_) in PL.BEHIND.items():
        a, b = by[ref, "1"], by[u, pin]
        x0, x1 = max(a[3] - a[5] / 2, b[3] - b[5] / 2), min(a[3] + a[5] / 2, b[3] + b[5] / 2)
        y0, y1 = max(a[4] - a[6] / 2, b[4] - b[6] / 2), min(a[4] + a[6] / 2, b[4] + b[6] / 2)
        if not v.put(a[2], (x0 + x1) / 2, (y0 + y1) / 2, stack.VIA_FINE, 0.0999):
            raise SystemExit("no room for the via between %s and %s.%s" % (ref, u, pin))


NUDGED = {("R1013", "1"): (0.6, 0), ("U11", "8"): (0, 0.17)}            # pads whose via stands off their middle, and by how much: a line to the head runs under it on In3, or on the upper face


def pad_vias(cu, v, pads):
    """One filled and capped via in every surface pad of a net whose plane runs under it; a grid of them in the big ones."""
    missed, behind = [], {(u, pin) for u, pin, *_ in PL.BEHIND.values()}
    for ref, num, net, x, y, w, h, drill, tht in pads:
        if (ref in PL.UNDER) or (ref, str(num)) in behind or ref in PL.BEHIND and any(q[0] == net and abs(q[1] - x) < w / 2 and abs(q[2] - y) < h / 2 for q in v.at):      # it stands on a via already
            continue
        if ref == "U10" or (ref, str(num)) in MEASURED or tht or not net or not plane_at(net, x, y) or min(w, h) < 0.19:
            continue
        if (ref, str(num)) in NUDGED:
            q = [a + b for a, b in zip((x, y), NUDGED[(ref, str(num))])]
            if not v.put(net, *q, stack.VIA_FINE, 0.1):
                raise SystemExit("no room for the via of %s.%s" % (ref, num))
            cu.track(net, "F.Cu", (x, y), q, 0.25)
            continue
        size = stack.VIA if min(w, h) >= 0.45 else stack.VIA_FINE
        if min(w, h) < 0.24 and max(w, h) < 0.7:
            size = stack.VIA_FINE
        pitch = 1.2 if ref in ("U21", "U22") and num == "65" else 0.7 if (ref, str(num)) == ("U20", "17") else 0.55 if (ref, str(num)) == ("FB1", "1") else 0.85     # (four in the clock buffer's 1.68 mm: its data sheet, 11.1; the bead's end takes the head's 2 A from the plane)
        nx, ny = (2, 3) if (ref, str(num)) == ("FB1", "1") else (min(5, max(1, int((w - 0.25) // pitch))), min(5, max(1, int((h - 0.25) // pitch))))
        ok = 0
        for i in range(nx):
            for j in range(ny):
                ok += v.put(net, x + (i - (nx - 1) / 2) * pitch, y + (j - (ny - 1) / 2) * pitch, size)
        if not ok:                                                      # crowded: the fine via, in the middle or towards either end
            long = (1, 0) if w >= h else (0, 1)
            ok = any(v.put(net, x + long[0] * t, y + long[1] * t, stack.VIA_FINE, 0.11) for t in (0, -0.15, 0.15, -0.3, 0.3, -0.45, 0.45) if abs(t) <= max(w, h) / 2 - 0.1)
        if not ok and net == "GND" and ref != "J4":                     # beside it, then, on a short track
            la = "B.Cu" if ref in PL.BEHIND else "F.Cu"
            ways = range(16) if min(w, h) > 0.3 else (0, 8) if w > h else (4, 12)          # a chip's narrow pin is left along its own length
            for r, k in itertools.product((0.5, 0.6, 0.7, 0.85, 1.0, 1.2), ways):
                q = x + r * math.cos(k * math.pi / 8), y + r * math.sin(k * math.pi / 8)
                if v.put(net, *q, stack.VIA_FINE, 0.13):
                    cu.track(net, la, (x, y), q, min(0.2, w, h))
                    ok = 1
                    break
        if not ok:
            missed.append("%s.%s" % (ref, num))
    return missed


def ring(num):
    """How deep a ball lies: 1 for the outermost row."""
    r, k = "ABCDEFGHJKLMNPRT".index(num[0]) + 1, int(num[1:])
    return min(r, 17 - r, k, 17 - k)


def ball_vias(v, pads, routed=False):
    """A 0.35/0.2 mm via, filled and capped, in the FPGA's supply balls, and in every signal ball from the third row in: the first two leave on the front.
    routed: the routes are final, so a signal ball whose line stays on the front gets none, nor one that the router gave its own."""
    d = json.load(open(KEPT)) if routed and os.path.exists(KEPT) else {}
    gone = {y for x in d.values() for y in x.get("replaces", ())}
    ends = [(t[0], x, y) for s, q in d.items() if s not in gone for t in q["tracks"] if t[1] != "F.Cu" for x, y in ((t[2], t[3]), (t[4], t[5]))]
    has = [q[:3] for s, x in d.items() if s not in gone for q in x["vias"]]
    near = lambda many, net, x, y: any(q[0] == net and math.hypot(q[1] - x, q[2] - y) < 0.15 for q in many)      # noqa: E731
    n = 0
    for ref, num, net, x, y, w, h, drill, tht in pads:
        if ref == "U10" and net and (net in ("GND", "3V3", "1V1", "1V8D", "2V5") or ring(num) >= 3 and net not in ("ETH_TXD0", "ETH_TXD1")):          # (those two pass on the front, drgmii.py)
            if d and net not in ("GND", "3V3", "1V1", "1V8D", "2V5") and (near(has, net, x, y) or not near(ends, net, x, y)):
                continue
            if not v.put(net, x, y, stack.VIA_FINE, 0.1):
                raise SystemExit("no room for the via in ball %s" % num)
            n += 1
    print("   %d of the FPGA's balls have a via" % n)


# ---- pours on the front: (net, the parts or pins that must be on it; the pour is the hull of their pads and 0.25 mm; or the pour's corners) -------------------
POURS = [
    ("VIN", ["J1.2", "F1.1"]), ("VIN_F", ["F1.2", "Q1.2"]), ("VIN_P", ["Q1.3", "R102.1"]), ("VBAT", ["R102.2", "D1.1", "F2.1"]),
    ("VBAT", ["C101.1", "C103.1", "C102.1", "C104.1", "U1.2"]),
    ("U1_SW", [(25.8, 17.75), (28.6, 17.75), (28.6, 20.25), (34.85, 20.25), (34.85, 22.9), (28.6, 22.9), (28.05, 23.45), (28.05, 26.05), (26.15, 26.05), (26.15, 24.4), (24.55, 24.4), (24.55, 23.15), (25.8, 23.15)]), ("V6", ["L1.2", "C112.1", "C113.1", "C114.1", "C115.1"]),
    ("U2_SW", [(36.35, 14.8), (38.3, 14.8), (38.3, 15.85), (39.9, 15.85), (39.9, 16.25), (38.3, 16.25), (38.3, 17.8), (36.35, 17.8)]), ("V6", ["U2.6", "C203.1", "C202.1"]), ("3V3", ["L2.2", "C205.1", "C206.1"]), ("3V3", [(33.0, 15.1), (34.5, 15.1), (34.5, 17.9), (39.75, 17.9), (39.75, 19.35), (33.0, 19.35)]),
    ("U3_SW", [(44.25, 23.55), (47.25, 23.55), (47.25, 25.5), (46.2, 25.5), (46.2, 27.1), (45.8, 27.1), (45.8, 25.5), (44.25, 25.5)]), ("V6", ["U3.6", "C303.1", "C302.1"]), ("1V1", ["L3.2", "C305.1", "C306.1"]), ("1V1", [(42.7, 20.1), (44.6, 20.1), (44.6, 21.7), (43.95, 21.7), (43.95, 25.8), (44.3, 27.1), (42.7, 27.1)]),
    ("V6_S", ["U7.5", "C703.1", "C701.1", "FB1.2"]), ("V6_S", ["C701.1", "C702.1", "C703.1"]), ("V6H", ["U7.6", "C706.1"]), ("V6H", ["C706.1", "J2.38", "J2.37"]), ("V6H", ["J2.37", "J2.39"]),
    ("U40_SW", [(33.65, 34.15), (35.1, 34.15), (35.1, 38.15), (33.95, 38.15), (33.1, 39.0), (31.9, 39.0), (31.9, 38.6), (32.9, 38.6), (33.65, 37.85)]), ("1V0", ["L40.2", "C4001.1", "TP8.1"]), ("GNSS_VCC", ["J5.1", "C6001.1", "D6.1"]),
]


LAID = []                                                               # the pours' outlines as laid: no ground via of the grid goes through one


def joined(outlines):
    """The outlines of one net that overlap, made one: KiCad fills two overlapping zones of a net up to a common edge and no further, a joint without width."""
    import pcbnew
    u = pcbnew.SHAPE_POLY_SET()
    for h in outlines:
        one = pcbnew.SHAPE_POLY_SET()
        one.NewOutline()
        for x, y in h:
            one.Append(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
        u.BooleanAdd(one)
    if any(u.HoleCount(k) for k in range(u.OutlineCount())):
        raise SystemExit("pours of one net close round a hole")
    return [[(round(pcbnew.ToMM(o.CPoint(i).x), 4), round(pcbnew.ToMM(o.CPoint(i).y), 4)) for i in range(o.PointCount())] for o in (u.Outline(k) for k in range(u.OutlineCount()))]


def power_pours(cu, pads):
    by = {}
    for p in pads:
        by.setdefault("%s.%s" % (p[0], p[1]), []).append(p)
    out = []
    for net, what in POURS:
        h = what
        if isinstance(what[0], str):
            for w in what:
                if w not in by or by[w][0][2] != net:
                    raise SystemExit("pour %s: %s is on %s" % (net, w, by[w][0][2] if w in by else "no part"))
            h = hull([(round(p[3] + sx * (p[5] / 2 + 0.25), 3), round(p[4] + sy * (p[6] / 2 + 0.25), 3)) for w in what for p in by[w] for sx in (-1, 1) for sy in (-1, 1)])
        out.append((area(h), net, h))
        LAID.append((net, h))
        if net.endswith("_SW"):                                         # a small part between a coil and its switch passes every rule of KiCad's: say so here
            for p in pads:
                if p[2] != net and not p[8] and p[0][0] != "U" and not p[0].startswith("C") and any(inside(p[3] + dx, p[4] + dy, h) for dx in (-0.4, 0, 0.4) for dy in (-0.4, 0, 0.4)):
                    raise SystemExit("%s.%s (%s) stands in the switching copper %s" % (p[0], p[1], p[2], net))
    whole = [(area(h), net, h) for net in sorted({q[1] for q in out}) for h in joined([q[2] for q in out if q[1] == net])]
    for k, (a, net, h) in enumerate(sorted(whole, reverse=True)):
        cu.zone(net, ["F.Cu"], h, 20 + k, clearance=0.15, width=0.2, name=net + " pour")
    print("   %d pours on the front, of %d outlines" % (len(whole), len(out)))


# ---- lines drawn by hand --------------------------------------------------------------------------------------------------------------------
def sense(cu, v, by):
    """The battery shunt R102: each sense resistor sees the inner edge of one of its pads and carries no other current. The gate's zener has its own line."""
    def at(w):
        return by[w][3], by[w][4]
    (x, y1), (_, y2) = at("R102.1"), at("R102.2")
    mid = (y1 + y2) / 2
    for net, pad, y, dx, end in (("VIN_P", "R102.1", mid - 0.4, 0.45, "R801.1"), ("VBAT", "R102.2", mid + 0.4, -0.45, "R802.1")):
        a = (x + dx, y)
        cu.track(net, "F.Cu", (x + dx, by[pad][4]), a, 0.15)
        for q in (a, at(end)):
            if not v.put(net, *q, stack.VIA_FINE, 0.1):
                raise SystemExit("no room for the shunt's via at %.2f %.2f" % q)
        cu.track(net, "B.Cu", a, at(end), 0.15)
    a, b = (x + 0.95, y1), at("D3.1")
    cu.track("VIN_P", "F.Cu", (x, y1), a, 0.3)
    for q in (a, b):
        if not v.put("VIN_P", *q, stack.VIA_FINE, 0.1):
            raise SystemExit("no room for the zener's via at %.2f %.2f" % q)
    cu.track("VIN_P", "B.Cu", a, b, 0.25)


def beside(pts, d):
    """The line d to the left of this one (y runs down the page), its corners mitred."""
    out = []
    for k, (x, y) in enumerate(pts):
        n = []
        for (x0, y0), (x1, y1) in ([(pts[k - 1], pts[k])] if k else []) + ([(pts[k], pts[k + 1])] if k + 1 < len(pts) else []):
            s = math.hypot(x1 - x0, y1 - y0)
            n.append(((y1 - y0) / s, -(x1 - x0) / s))
        nx, ny = sum(q[0] for q in n) / len(n), sum(q[1] for q in n) / len(n)
        m = nx * nx + ny * ny
        out.append((round(x + d * nx / m, 4), round(y + d * ny / m, 4)))
    return out


def line(cu, net, layer, pts, w):
    for a, b in zip(pts, pts[1:]):
        cu.track(net, layer, a, b, w)


def pair(cu, left, right, layer, middle, ends=((), (), (), ()), wg=stack.PAIR):
    """A coupled pair along a middle line; `left` lies to the left of the way it is written. ends: the points each leg adds before and after (left before,
    left after, right before, right after)."""
    d = (wg[0] + wg[1]) / 2
    line(cu, left, layer, list(ends[0]) + beside(middle, d) + list(ends[1]), wg[0])
    line(cu, right, layer, list(ends[2]) + beside(middle, -d) + list(ends[3]), wg[0])


def usb(cu, via, at):
    """The four data pads of the USB jack, joined two and two (the plug goes in either way up): D+ over the pads on the front, D- by two vias in its pads."""
    w = stack.PAIR_USB[0]
    a, b, c, d = at["J4.A6"], at["J4.B6"], at["J4.A7"], at["J4.B7"]
    y = a[1] - 0.575 - 0.28
    for q in (c, d):
        via("USB_JM", q[0], q[1] + 0.2)
    line(cu, "USB_JM", "B.Cu", [(c[0], c[1] + 0.2), (d[0], d[1] + 0.2)], w)
    x3, y3 = at["D5.3"]
    line(cu, "USB_JP", "F.Cu", [a, (a[0], y + 0.1), (a[0] + 0.1, y), (b[0], y), b], w)
    line(cu, "USB_JP", "F.Cu", [(b[0], y), (x3, y - (x3 - b[0])), (x3, y3)], w)
    x1, y1 = at["D5.1"]
    line(cu, "USB_JM", "F.Cu", [d, (d[0], y), (x1, y - (d[0] - x1)), (x1, y1)], w)
    # and from the protector to the bridge, coupled but for the way round D5's own pad: D- is 2.6 mm the longer, 15 ps of the 2.1 ns a bit lasts
    m, p, (xd, yd), (xe, ye), g = at["D5.6"], at["D5.4"], at["U50.7"], at["U50.8"], stack.PAIR_USB[0] + stack.PAIR_USB[1]
    top, low, k = p[1], p[1] - g, -13.87                                # the slope is x - y = k for D-: both legs clear C5201's corner
    line(cu, "USB_DM", "F.Cu", [m, (m[0], 45.30), (m[0] + 0.45, 44.85), (30.35 - (low - 44.85), 44.85), (30.35, low), (low + k, low), (yd + k, yd), (xd, yd)], w)
    q = k - g * math.sqrt(2)
    line(cu, "USB_DP", "F.Cu", [p, (top + q, top), (yd + g + q, yd + g), (xe - 1.25, yd + g), (xe - 1.25 + ye - yd - g, ye), (xe, ye)], w)


def by_hand(cu, v, at):
    """The converters' clocks and the Ethernet pairs. at: "ref.pin" -> its middle.

    The clock buffer's outputs count counterclockwise, plus before minus, and so do the converters' inputs: seen from the board a pair between them always arrives
    with its legs exchanged. Each clock therefore goes under the board once and changes sides at its first two vias, which stand one behind the other. The two
    clocks have the same layers and the same count of vias. They run on the upper face, between ground and nothing, under the converters, and not on the
    front beside the data lines."""
    def via(net, x, y):
        if not v.put(net, x, y, stack.VIA_FINE, 0.1):
            raise SystemExit("no room for a via of %s at %.2f %.2f" % (net, x, y))
    w = stack.PAIR[0]
    # to U21: under U22 from north to south
    x, y = 73.5, 12.85
    (px, py), (nx, ny) = at["U20.9"], at["U20.10"]
    line(cu, "CKA_P", "F.Cu", [(px, py), (px, y - 0.35), (x, y)], w)
    line(cu, "CKA_N", "F.Cu", [(nx, ny), (nx, 12.25), (x + 0.42, 12.45), (x + 0.42, 13.1), (x, 13.55)], w)
    via("CKA_P", x, y)
    via("CKA_N", x, 13.55)
    p, n = at["C2011.1"], at["C2012.1"]
    pair(cu, "CKA_P", "CKA_N", "B.Cu", [(74.6, 13.9), (80.4, 13.9), (81.2, 14.7), (81.2, 32.4)], (((x, y),), ((p[0] + 0.3, 33.0), p), ((x, 13.55),), ((n[0], n[1] - 0.8), n)))
    via("CKA_P", *p)
    via("CKA_N", *n)
    line(cu, "CKA_P", "F.Cu", [p, (p[0], p[1] - 0.45), at["R2011.1"]], w)
    line(cu, "CKA_N", "F.Cu", [n, (n[0], n[1] - 0.45), at["R2011.2"]], w)
    # to U22: a short way east
    (px, py), (nx, ny) = at["U20.11"], at["U20.12"]
    y = 12.3
    line(cu, "CKB_N", "F.Cu", [(nx, ny), (nx + 0.28, y - 0.16), (75.3, y - 0.16), (75.56, y - 0.42), (76.2, y - 0.42), (76.62, y)], w)
    line(cu, "CKB_P", "F.Cu", [(px, py), (px, y + 0.02), (px + 0.14, y + 0.16), (75.66, y + 0.16), (75.95, y)], w)
    via("CKB_P", 75.95, y)
    via("CKB_N", 76.62, y)
    p, n = at["R2021.1"], at["R2021.2"]
    line(cu, "CKB_P", "B.Cu", [(75.95, y), (75.95 + 0.42, y - 0.42), p], w)
    line(cu, "CKB_N", "B.Cu", [(76.62, y), (77.4, y), (n[0] - 0.4, n[1]), n], w)
    via("CKB_P", *p)
    via("CKB_N", *n)
    line(cu, "CKB_P", "F.Cu", [p, at["C2021.1"]], w)
    line(cu, "CKB_N", "F.Cu", [n, at["C2022.1"]], w)
    for tag, u in (("A", "U21"), ("B", "U22")):
        for s, cap, pin in (("P", "1", "1"), ("N", "2", "2")):
            a, b = at["C20%d%s.2" % (1 if tag == "A" else 2, cap)], at[u + "." + pin]
            k = abs(b[0] - a[0])
            line(cu, "CK%s_%sC" % (tag, s), "F.Cu", [a, (b[0], a[1] + k), b] if a[1] + k < b[1] - 0.4 else [a, (a[0], b[1] - 0.45 - k), (b[0], b[1] - 0.45), b], w)
    for u in ("U21", "U22"):                                            # two pins held at ground, where the clock's lane leaves no room for their vias: to the chip's own pad
        for pin in ("47", "48"):
            (x, y), pad = at[u + "." + pin], at[u + ".65"]
            line(cu, "GND", "F.Cu", [(x, y), (x, pad[1] + 2.9)], 0.2)
    # Ethernet. In the jack pair 1 stands round pair 2, so pair 1 goes under the board; the other three stay on the front
    d = (stack.PAIR[0] + stack.PAIR[1]) / 2

    def west(net, pin, y0, hole, layer="F.Cu", x0=26.55, x1=20.6, start=None):
        """From the chip's pin into the lane at y0 and on to the jack's hole."""
        a, b = start or at[pin], at[hole]
        pts = [a] if start else [a, (a[0] - 0.55, a[1])]
        q = pts[-1]
        pts += [(q[0] - abs(y0 - q[1]), y0)] if abs(y0 - q[1]) > 0.01 else []
        k, turn = abs(b[1] - y0), b[0] if b[0] > 18 else 20.2           # the outer row's lines turn to their height before they pass the inner row
        pts += [(turn + k, y0), (turn, b[1]), b]
        line(cu, net, layer, pts, w)
    west("MDI0P", "U40.1", 38.0, "J3.2")
    west("MDI0N", "U40.2", 38.0 + 2 * d, "J3.3")
    for net, pin, y in (("MDI1P", "U40.4", 39.85), ("MDI1N", "U40.5", 40.5)):
        a = at[pin]
        line(cu, net, "F.Cu", [a, (a[0] - 0.55, a[1]), (26.55, y)], w)
        via(net, 26.55, y)
    west("MDI1P", None, 40.3, "J3.4", "B.Cu", start=(26.55, 39.85))
    west("MDI1N", None, 40.3 + 2 * d, "J3.7", "B.Cu", start=(26.55, 40.5))
    west("MDI2P", "U40.6", 41.4, "J3.5")
    west("MDI2N", "U40.7", 41.4 + 2 * d, "J3.6")
    usb(cu, via, at)
    (x, y), (u, w_) = at["U3.1"], at["R302.1"]                          # U3's enable: out between its switch node and the pin round the corner
    line(cu, "U3_EN", "F.Cu", [(x, y), (x, 26.05), (x + 0.3, 25.75), (u - 0.75, 25.75), (u, w_)], 0.15)
    for net, pin, cap in (("3V3", "U2.3", "C204.1"), ("1V1", "U3.3", "C304.1")):              # each converter's sense pin to its first capacitor
        line(cu, net, "F.Cu", [at[pin], (at[pin][0], at[cap][1]) if pin == "U2.3" else (at[cap][0], at[pin][1])], 0.25)
    memory(cu, via, at)
    p, r = at["U40.39"], at["R4032.1"]                                  # the Ethernet chip's reference resistor: 2 mm, before anything else may stand in its way
    line(cu, "U40_RSET", "F.Cu", [p, (p[0], p[1] - 1.0), (p[0] - (p[1] - 1.0 - r[1]), r[1]), r], 0.15)
    # its crystal, turned so that the two lines do not cross: one straight up from its pin, the other between the crystal's pads
    p, y, k = at["U40.37"], at["Y2.3"], at["C4042.1"]
    line(cu, "Y2_B", "F.Cu", [p, (p[0], y[1]), y, (y[0] - (y[1] - k[1]), k[1]), k], 0.15)
    p, y, k, mid = at["U40.36"], at["Y2.1"], at["C4041.1"], (at["Y2.1"][0] + at["Y2.3"][0]) / 2
    line(cu, "Y2_A", "F.Cu", [p, (p[0], at["Y2.3"][1] + 1.0), (mid, at["Y2.3"][1] + 1.0 - (mid - p[0])), (mid, y[1] + 0.7), (mid + 0.7, y[1]), y, (k[0] - (k[1] - y[1]), y[1]), k], 0.15)
    for q in (at["U7.10"], at["C705.1"]):                               # the head's switch: its timer's capacitor lies beyond the 6 V it switches, so its line goes under it
        via("U7_ITIMER", *q)
    line(cu, "U7_ITIMER", "B.Cu", [at["U7.10"], (at["C705.1"][0] + at["U7.10"][1] - at["C705.1"][1], at["U7.10"][1]), at["C705.1"]], 0.15)
    # the head's clock: from the socket round pin 16's side, so that its legs arrive as the buffer's pins stand, and through the pads of its 100 ohm
    (xp, yp), (xn, yn), (rp, yr), (rn, _) = at["J2.17"], at["J2.18"], at["R2001.1"], at["R2001.2"]
    line(cu, "CLKP", "F.Cu", [(xp, yp), (71.25, yp + 71.25 - xp), (71.25, 6.4), (rp - 0.15, 6.4 + rp - 0.15 - 71.25), (rp, yr)], w)
    line(cu, "CLKN", "F.Cu", [(xn, yn), (69.3, yn + xn - 69.3), (69.3, 6.7), (69.6, 7.0), (rn - 0.74, 7.0), (rn - 0.1, 7.64), (rn, yr)], w)
    p, n = at["U20.6"], at["U20.7"]
    line(cu, "CLKP", "F.Cu", [(rp, yr), (71.85, yr + rp - 71.85), (71.85, p[1] - 0.3), (72.15, p[1]), p], w)
    line(cu, "CLKN", "F.Cu", [(rn, yr), (rn, yr + 0.2), (71.53, yr + 0.2 + rn - 71.53), (71.53, n[1] - 0.3), (71.83, n[1]), n], w)
    # the FPGA's clock: from its 100 ohm to the two balls, the inner one between the balls of the outer row
    (xp, yp), (xn, yn), k1, k2 = at["R2006.1"], at["R2006.2"], at["U10.K1"], at["U10.K2"]
    line(cu, "CLK50N", "F.Cu", [(xn, yn), (xn - k1[1] + 0.4 + yn, k1[1] - 0.4), (k2[0] + 0.4, k1[1] - 0.4), k2], w)
    via("GND", xp + 0.85, (yp + yn) / 2)                                # their way back, where they come up from the other side
    line(cu, "CLK50P", "F.Cu", [(xp, yp), (xp - k1[1] + 0.08 + yp, k1[1] - 0.08), (k1[0] + 0.1, k1[1] - 0.08), k1], w)
    west("MDI3P", "U40.9", at["J3.8"][1], "J3.8")
    west("MDI3N", "U40.10", at["J3.8"][1] + 2 * d, "J3.9")


def memory(cu, via, at):
    """The FPGA's memory: the lines that share the 9 mm between it and its resistors. The clock keeps 1.1 mm of stub to its pull-up in all."""
    f, w = "F.Cu", 0.15
    at = {k: at[k] for k in at if k.split(".")[0] in ("U10", "U11", "R1008", "R1010", "R1012", "R1013", "R1014")}
    (x, y), (u, t) = at["U11.6"], at["R1010.2"]                         # clock, behind its 33 ohm: round pin 5
    line(cu, "FL_CLK_R", f, [(x, y), (x, 15.2), (x + 0.65, 14.55), (60.75, 14.55), (61.0, 14.8), (61.0, t - u + 61.0), (u, t)], w)
    (x, y), (r, t) = at["R1012.2"], at["R1010.1"]                       # its pull-up at the FPGA's end of the 33 ohm, beside the line
    line(cu, "FL_CLK", f, [(x, y), (61.525, y)], w)
    (x, y), (u, t) = at["U11.5"], at["U10.T8"]
    line(cu, "FL_D0", f, [(x, y), (x, 18.85), (57.23, 18.85 + x - 57.23), (57.23, 23.73), (57.55, 24.05), (u - t + 24.05, 24.05), (u, t)], w)
    r = at["R1013.2"]                                                   # its pull-up stands beyond the clock, which goes round this pin: under it, on the other face
    via("FL_D0", r[0], r[1])
    via("FL_D0", x, y)
    line(cu, "FL_D0", "B.Cu", [r, (r[0], y - (x - r[0])), (x, y)], w)
    (x, y), (r, t), u = at["U11.2"], at["R1014.2"], at["U10.T7"]        # through its pull-up's pad
    line(cu, "FL_D1", f, [(x, y), (x, 23.115), (x + t - 23.115, t), (r, t), (u[0], t + u[0] - r), u], w)
    x, y = at["U11.3"]                                                  # round pin 4; the rest of its way is in routes.json
    line(cu, "FL_D2", f, [(x, y), (x, 22.35), (x + 0.665, 21.685), (60.85, 21.685), (61.715, 22.55), (62.4, 22.55)], w)
    line(cu, "FL_D3", f, [at["U11.7"], at["R1008.2"]], w)


IN = (0.15, 0.15)                                                       # the baseband pairs on the board: leg and gap. Low impedance and slow: only their company matters


def receivers(cu, v, at):
    """The four channels from the head's connector to the chokes, each the same copper moved down by its cell's distance.

    The pairs leave J2 between its pins, turn east in the order that lets none cross another (the easternmost pins feed the last cell) and run down the east edge on the upper face, over ground, with no other net beside them; each leaves the row at its cell through the two resistors'
    own pads. In a cell the feedback stands straight over its two pins, the outer line of the two 0402s round the resistor and capacitor."""
    w, d = IN[0], (IN[0] + IN[1]) / 2
    for k, (u, pin) in enumerate((("U31", 1), ("U33", 5), ("U32", 9), ("U34", 13))):       # I1, Q1, I2, Q2: outermost lane first
        n = u[1:]
        net = {"31": "I1", "33": "Q1", "32": "I2", "34": "Q2"}[n]
        (px, py), (nx, ny) = PL.j2_pin(pin), PL.j2_pin(pin + 1)
        y, x = 7.05 + 0.7 * k, 99.1 - 0.8 * k                           # the lane's middle, along J2 and down the edge
        a, b = at["R%s11.1" % n], at["R%s21.1" % n]                     # P comes in below, N above
        c = 0.6
        # beside the south-east screw all four step 0.7 mm north, so that the outermost stays clear of a washer; each leg a little earlier than the one before it: the gaps stay
        step = lambda s: [(94.23 - 0.4142 * (0.7 * k + s + d), y + s), (94.93 - 0.4142 * (0.7 * k + s + d), y + s + 0.7)]          # noqa: E731
        z = y + 0.7
        line(cu, net + "P", "B.Cu", [(px, py), (px + 0.5, py), (px + 1.27, py + 0.77), (px + 1.27, y - d - 0.3), (px + 1.57, y - d), *step(-d), (x + d - c, z - d), (x + d, z - d + c), (x + d, a[1] - 0.4), (x + d - 0.4, a[1]), a], w)
        line(cu, net + "N", "B.Cu", [(nx, ny), (nx, y + d - 0.3), (nx + 0.3, y + d), *step(d), (x - d - c, z + d), (x - d, z + d + c), (x - d, b[1] - 0.4), (x - d - 0.4, b[1]), b], w)
        for s, q in (("P", a), ("N", b)):
            if not v.put(net + s, *q, stack.VIA, 0.1):
                raise SystemExit("no room for %s%s's via" % (net, s))
        f = "F.Cu"
        for s, far, res, cap, out, up in (("N", "R%s21" % n, "R%s22" % n, "C%s21" % n, "OP", -1), ("P", "R%s11" % n, "R%s12" % n, "C%s11" % n, "ON", 1)):
            sum_pin, out_pin = at["%s.%d" % (u, 1 if up < 0 else 8)], at["%s.%d" % (u, 4 if up < 0 else 5)]
            x_net, o_net = "%s_X%s" % (net, s), "%s_%s" % (net, out)
            c1, r1, r2, c2 = at[cap + ".1"], at[res + ".1"], at[res + ".2"], at[cap + ".2"]
            q = sum_pin[0] + 0.04
            line(cu, x_net, f, [at[far + ".2"], sum_pin, (q, sum_pin[1] + up * 0.3), (q, c1[1] - up * max(0.2, q - c1[0])), c1, r1], w)
            top = r2[1] + up * 0.525
            line(cu, o_net, f, [at["R%s%d3.1" % (n, 1 if up < 0 else 2)], out_pin, (r2[0] + 0.03, out_pin[1] + up * 0.3), (r2[0] + 0.03, r2[1]), (r2[0] + 0.03, top - up * 0.15), (r2[0] + 0.18, top),
                                (c2[0] - 0.35, top), (c2[0], top - up * 0.35), c2], w)
            choke = "L%s%d1" % (n, 1 if up < 0 else 2)
            line(cu, "%s_R%s" % (net, "P" if up < 0 else "N"), f, [at["R%s%d3.2" % (n, 1 if up < 0 else 2)], at[choke + ".1"]], w)
            line(cu, "%s_A%s" % (net, "P" if up < 0 else "N"), f, [at[choke + ".2"], at["C%s31.%d" % (n, 1 if up < 0 else 2)]], w)


def planes(cu, fills=True):
    for name in stack.GROUND:
        cu.zone("GND", [name], WHOLE, 0, clearance=0.13, width=0.13, connect="tht", name="ground")
    for name in stack.SIGNAL if fills else ():                          # not on the router's board: it would take them for obstacles
        cu.zone("GND", [name], WHOLE, 0, connect="tht", width=0.2, clearance=0.2, name="ground fill")
    for k, (net, poly) in enumerate(REGIONS):
        cu.zone(net, [stack.SUPPLY], poly, 40 - k, clearance=0.1 if net == "1V1" else 0.15, width=0.15, connect="tht", name=net + " plane")


SCREW = PL.SCREW                                                        # nothing but ground within this of a mounting hole's middle, on the outer faces


PAIRS_WAY = (14.6, 37.2, 26.9, 47.0)                                    # on the upper face: one of the Ethernet pairs, and no line of another kind


def guards():
    """(layer, rectangle, whether vias are barred too), for the router's board."""
    return [(la, (x - SCREW, y - SCREW, x + SCREW, y + SCREW), True) for x, y in PL.HOLES for la in ("F.Cu", "B.Cu")] + \
           [("F.Cu", (0.3, 34.3, 15.2, 50.2), False), ("F.Cu", (23.6, 51.4, 33.2, 57.7), True),             # under the jacks' metal: nothing of another net
            ("B.Cu", PAIRS_WAY, False)]


FAST = re.compile(r"^(CLK(P|N|50[PN]|25)$|CK[AB]_|AD[AB]_|U2[12]_D|U2[12]_OR|ETH_[RT]X|PHY_|MDI|USB_[DJ]|FL_CLK|[IQ][12][PN]$)")


RINGS = sorted((math.hypot(i, j) / 20, i / 20, j / 20) for i in range(-38, 39) for j in range(-38, 39) if math.hypot(i, j) >= 10)          # every 0.05 mm, the nearest first


CHANNELS = [(64.9, 32.9, 68.2, 34.6)]                                  # where a supply on In2 passes between the converters' data vias: no ground via of ours in its way


def in_channel(x, y):
    return any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in CHANNELS)


def returns(v):
    """A ground via beside every via by which a fast line changes sides: its return current goes from In1 to In4 there. After the routes, before the grid."""
    n = 0
    for net, x, y, *_ in list(v.at):
        if FAST.search(net) and min((math.hypot(x - q[1], y - q[2]) for q in v.at if q[0] == "GND"), default=9) > 0.9:
            n += any(not in_channel(x + dx, y + dy) and v.put("GND", x + dx, y + dy, size, 0.13) for size, far in ((stack.VIA, 1.2), (stack.VIA_FINE, 1.9)) for d, dx, dy in RINGS if d <= far)
    return n


def stitches(v):
    """Ground vias on a grid wherever there is room, so that the planes and the fills are one; not through a supply's or a converter's pour, whose copper
    they would perforate and whose switching node they would load."""
    n = returns(v)
    for i in range(1, int(W / 2.5)):
        for j in range(int(PL.SOUTH / 2.5), int(H / 2.5)):
            if not in_channel(2.5 * i, 2.5 * j) and not any(inside(2.5 * i + dx, 2.5 * j + dy, h) for _, h in LAID for dx in (-0.4, 0, 0.4) for dy in (-0.4, 0, 0.4)):
                n += v.put("GND", 2.5 * i, 2.5 * j, stack.VIA, 0.25)
    return n


def planned(cu, pads, fills=True, routed=False):
    planes(cu, fills)
    v = Vias(cu, pads)
    ball_vias(v, pads, routed)
    served_vias(v, pads)
    power_pours(cu, pads)
    by = {"%s.%s" % (p[0], p[1]): p for p in pads}
    sense(cu, v, by)
    receivers(cu, v, {k: (p[3], p[4]) for k, p in by.items()})
    by_hand(cu, v, {k: (p[3], p[4]) for k, p in by.items()})
    missed = pad_vias(cu, v, pads)
    print("   plane pads without a via of their own: %d%s" % (len(missed), (" (" + " ".join(missed[:80]) + ")") if missed else ""))
    return v


def routes(cu, stages=None, v=None):
    """The router's work, kept in routes.json by droute.py, stage by stage: [net, layer, x0, y0, x1, y1, width] and [net, x, y, diameter, drill]. All the
    stages, or those named; a name with + in front is laid unlocked, for the router to move. A stage that was let move earlier ones holds their copper too,
    and says so ("replaces")."""
    d = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    if not d:
        print("   no routes.json: the board is not routed")
    loose = {x[1:] for x in stages or [] if x[0] == "+"}
    todo = list(d) if stages is None else [x.lstrip("+") for x in stages if x.lstrip("+") in d]
    gone = {y for x in todo for y in d[x].get("replaces", ())}
    locked = cu.lock
    for stage in [x for x in todo if x not in gone]:
        cu.lock = locked and stage not in loose
        for net, layer, x0, y0, x1, y1, w in d[stage]["tracks"]:
            cu.track(net, layer, (x0, y0), (x1, y1), w)
        for net, x, y, a, b in d[stage]["vias"]:
            cu.via(net, x, y, (a, b))
            v.at.append((net, x, y, a, b))
    cu.lock = locked
