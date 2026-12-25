"""The digitizer's copper laid by plan, before any router: planes, the supplies' regions, the converters' pours, a filled via in every pad that a plane
serves and in the FPGA's inner balls; then the routes kept from the router. Used by dboard.py. After ECP5-white-rabbit's gen/copper.py.

Millimetres in dplace.py's frame (seen from below: x east, y north, down the page).
"""
import collections
import fnmatch
import json
import math
import os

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
REGIONS = []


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
        if not (0.35 + r < x < W - 0.35 - r and PL.SOUTH + 0.35 + r < y < H - 0.35 - r) or any(math.hypot(x - a, y - b) < 3.4 + r for a, b in PL.HOLES) and net != "GND":
            return False
        for q in self.grid[int(x // 2), int(y // 2)]:
            dx, dy = max(0, abs(x - q[3]) - q[5] / 2), max(0, abs(y - q[4]) - q[6] / 2)
            if q[2] != net and math.hypot(dx, dy) < r + gap:
                return False
            if q[7] and math.hypot(x - q[3], y - q[4]) < (size[1] + q[7]) / 2 + 0.27:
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


def pad_vias(v, pads):
    """One filled and capped via in every surface pad of a net whose plane runs under it; a grid of them in the big ones."""
    missed = []
    for ref, num, net, x, y, w, h, drill, tht in pads:
        if ref in PL.UNDER or ref in PL.BEHIND and any(q[0] == net and abs(q[1] - x) < w / 2 and abs(q[2] - y) < h / 2 for q in v.at):      # it stands on a via already
            continue
        if ref == "U10" or (ref, str(num)) in MEASURED or tht or not net or not plane_at(net, x, y) or min(w, h) < 0.19:
            continue
        size = stack.VIA if min(w, h) >= 0.45 else stack.VIA_FINE
        if min(w, h) < 0.24 and max(w, h) < 0.7:
            size = stack.VIA_FINE
        pitch = 1.2 if ref in ("U21", "U22") and num == "65" else 0.85
        nx, ny = min(5, max(1, int((w - 0.25) // pitch))), min(5, max(1, int((h - 0.25) // pitch)))
        ok = 0
        for i in range(nx):
            for j in range(ny):
                ok += v.put(net, x + (i - (nx - 1) / 2) * pitch, y + (j - (ny - 1) / 2) * pitch, size)
        if not ok:                                                      # crowded: the fine via, in the middle or towards either end
            long = (1, 0) if w >= h else (0, 1)
            ok = any(v.put(net, x + long[0] * t, y + long[1] * t, stack.VIA_FINE, 0.11) for t in (0, -0.15, 0.15, -0.3, 0.3, -0.45, 0.45) if abs(t) <= max(w, h) / 2 - 0.1)
        if not ok:
            missed.append("%s.%s" % (ref, num))
    return missed


def ring(num):
    """How deep a ball lies: 1 for the outermost row."""
    r, k = "ABCDEFGHJKLMNPRT".index(num[0]) + 1, int(num[1:])
    return min(r, 17 - r, k, 17 - k)


def ball_vias(v, pads):
    """A 0.35/0.2 mm via, filled and capped, in the FPGA's supply balls, and in every signal ball from the third row in: the first two leave on the front."""
    n = 0
    for ref, num, net, x, y, w, h, drill, tht in pads:
        if ref == "U10" and net and (net in ("GND", "3V3", "1V1", "1V8D", "2V5") or ring(num) >= 3):
            if not v.put(net, x, y, stack.VIA_FINE, 0.1):
                raise SystemExit("no room for the via in ball %s" % num)
            n += 1
    print("   %d of the FPGA's balls have a via" % n)


# ---- pours on the front: (net, the parts or pins it must join; None: every wide pad of the net, margin) ----------------------------------------------
POURS = []


def power_pours(cu, pads):
    byn = collections.defaultdict(list)
    for p in pads:
        byn[p[2]].append(p)
    out = []
    for pat, only, *near in POURS:
        for net in sorted(n for n in byn if n and fnmatch.fnmatchcase(n, pat)):
            def pin(p):
                return "%s.%s" % (p[0], p[1])
            ps = [p for p in byn[net] if (p[0] in only or pin(p) in only if only else min(p[5], p[6]) >= 0.24 and p[0][0] != "R")]
            if only and {pin(p) if pin(p) in only else p[0] for p in ps} != set(only):
                raise SystemExit("pour %s: %s not on it" % (net, set(only) - {p[0] for p in ps} - {pin(p) for p in ps}))
            m = near[0] if near else 0.25
            h = hull([(round(p[3] + sx * (p[5] / 2 + m), 3), round(p[4] + sy * (p[6] / 2 + m), 3)) for p in ps for sx in (-1, 1) for sy in (-1, 1)])
            out.append((area(h), net, h))
    for k, (a, net, h) in enumerate(sorted(out, reverse=True)):
        cu.zone(net, ["F.Cu"], h, 20 + k, clearance=0.15, width=0.2, name=net + " pour")


def planes(cu, fills=True):
    for name in stack.GROUND:
        cu.zone("GND", [name], WHOLE, 0, clearance=0.13, width=0.13, connect="tht", name="ground")
    for name in stack.SIGNAL if fills else ():                          # not on the router's board: it would take them for obstacles
        cu.zone("GND", [name], WHOLE, 0, connect="tht", width=0.2, clearance=0.2, name="ground fill")
    for k, (net, poly) in enumerate(REGIONS):
        cu.zone(net, [stack.SUPPLY], poly, 40 - k, clearance=0.15, width=0.15, connect="tht", name=net + " plane")


SCREW = 3.4                                                             # nothing but ground within this of a mounting hole's middle, on the outer faces


def guards():
    """(layer, rectangle, whether vias are barred too), for the router's board."""
    return [(la, (x - SCREW, y - SCREW, x + SCREW, y + SCREW), True) for x, y in PL.HOLES for la in ("F.Cu", "B.Cu")] + \
           [("F.Cu", (0.3, 34.3, 15.2, 50.2), False), ("F.Cu", (23.6, 51.4, 33.2, 57.7), True)]             # under the jacks' metal: nothing of another net


def stitches(v):
    """Ground vias on a grid wherever there is room, so that the planes and the fills are one."""
    n = 0
    for i in range(1, int(W / 2.5)):
        for j in range(int(PL.SOUTH / 2.5), int(H / 2.5)):
            n += v.put("GND", 2.5 * i, 2.5 * j, stack.VIA, 0.25)
    return n


def planned(cu, pads, fills=True):
    planes(cu, fills)
    v = Vias(cu, pads)
    ball_vias(v, pads)
    power_pours(cu, pads)
    missed = pad_vias(v, pads)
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
