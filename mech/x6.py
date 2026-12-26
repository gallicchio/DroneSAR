"""How the pod hangs under a Tarot X6: four printed arms on the ends of its two rails, down to a plate under the battery, and the pod's mount screwed under that
plate. Run by mech/pod.py. The frame is the pod's: x along the track (the aircraft's left and right: it flies sideways), y toward its nose, z up.

**Known**: the rails are 12 mm tubes 165 mm apart (Jason's ruler and photographs, 2026-12-25). An eye with a 19.2 mm hole in a web 4.2 mm thick holds Tarot's 12 mm rubber
ring: measured in the model of an arm that is in use on another X6 of Jason's (that arm is somebody else's drawing under another licence; this one is new, and only
the ring's seat is the same, because the ring is).
**Estimated from three photographs, to be measured** (settings.json, "x6"): how far the battery hangs below the rails (battery_low), the distance between the legs at the
rails' height and their thickness (legs, leg_d), the rails' free ends (rail_long), from the rails up to the belly (belly). The battery plate's size is a shop's listing.
The pod stands `forward` of the rails' middle: ahead of the legs, and so far that the front feet's screws are behind the antennas' faces (the check asks: METAL BEFORE).
The plate's slots let the arms stand 180 to 220 mm apart along the rails, and the eyes slide on the rails: these take up what the estimates are wrong by, the drop does not.
"""
import math

import Part
import parts as P
from FreeCAD import Placement, Rotation, Vector as V

EYE = dict(hole=19.2, web=4.0, od=32.0, flange=26.0, relief=34.0)               # the web a little thinner than the 4.2 that fits: a print grows
ARM = dict(inside=-16.0, wide=18.0, thick=10.0, foot=5.0, foot_long=48.0, foot_out=9.0, holes=17.0, slot=10.0)


def arm(drop):
    """One arm, all four alike: the rail's middle at the origin and along y, the foot's underside `drop` below. Its flat side (x = inside) looks to the pod's middle, clear of the legs, and lies
    on the printer's bed: the layers then run from the eye to the foot."""
    a, w, f = ARM["inside"], EYE["web"] / 2, ARM["foot"]
    b = a + ARM["wide"]
    s = P.box(a, -ARM["thick"] / 2, -drop, b, ARM["thick"] / 2, 0)
    for y0, y1 in ((w, 20), (-20, -w)):                                         # room for the ring's flanges: only the web is left there
        s = s.cut(P.rod(EYE["relief"], (0, y0, 0), (0, y1, 0)))
        s = s.cut(P.box(a - 1, min(y0, y1), -1, b + 1, max(y0, y1), 20))
    s = s.fuse(P.rod(EYE["od"], (0, -w, 0), (0, w, 0))).fuse(P.box(a, -w, -24.0, b, w, 0)).fuse(P.box(a, -w, 0, 0, w, 9.0))
    s = s.fuse(P.box(a, -ARM["foot_long"] / 2, -drop, ARM["foot_out"], ARM["foot_long"] / 2, -drop + f))
    for k in (-1, 1):                                                           # a rib each way from the foot, ending before the screws' heads
        t = ARM["thick"] / 2
        rib = Part.Face(Part.makePolygon([V(a, k * (t - 0.5), -drop + f - 0.5), V(a, k * 12.0, -drop + f - 0.5), V(a, k * 12.0, -drop + f + 1.0), V(a, k * (t - 0.5), -drop + f + 18.0), V(a, k * (t - 0.5), -drop + f - 0.5)]))
        s = s.fuse(rib.extrude(V(ARM["wide"], 0, 0)))
        s = s.cut(P.rod(3.4, (-3.5, k * ARM["holes"], -drop - 1), (-3.5, k * ARM["holes"], -drop + f + 1)))
    s = s.cut(P.rod(EYE["hole"], (0, -20, 0), (0, 20, 0)))
    return s.removeSplitter()


def places(q, top):
    """The four eyes' middles, and whether the arm is turned half round: its flat side always looks inward."""
    z = top + q["plate_t"] + q["drop"]
    return [(sx * q["rails"] / 2, -q["forward"] + sy * q["arms"] / 2, z, sx < 0) for sx in (-1, 1) for sy in (-1, 1)]


def plate(q, top, mount_screws, holes):
    """The plate: 6 mm plywood (sim/x6_plate.py: at 3 mm it shakes at the propellers' own rate); not carbon, this near to the antennas. mount_screws: where heads stand on the mount; holes: the mount's slots used."""
    t, mid = q["plate_t"], -q["forward"]
    x, half = q["rails"] / 2 + ARM["foot_out"] + 4.0, q["arms"] / 2 + ARM["slot"] + ARM["foot_long"] / 2 + 3.0
    s = P.box(-x, mid - half, top, x, mid + half, top + t, 8.0)
    for k in (-1, 1):                                                           # a waist where the legs pass
        a, b = sorted((k * q["waist"], k * (x + 5)))
        s = s.cut(P.box(a, mid - q["legs_room"], top - 1, b, mid + q["legs_room"], top + t + 1, 6.0))
    x0, y0, x1, y1 = q["window"]
    s = s.cut(P.box(x0, y0, top - 1, x1, y1, top + t + 1, 6.0))
    a, b = mid - half + 14.0, -34.0                                             # nothing stands on the plate behind the pod: a second opening, for weight and for the leads
    if b - a > 40:
        s = s.cut(P.box(-52, a, top - 1, 52, b, top + t + 1, 8.0))
    for hx, hy in mount_screws:
        s = s.cut(P.rod(8.0, (hx, hy, top - 1), (hx, hy, top + t + 1)))
    for hx, hy in holes:
        s = s.cut(P.rod(3.4, (hx, hy, top - 1), (hx, hy, top + t + 1)))
    for ex, ey, _, turned in places(q, top):
        for k in (-1, 1):
            hx, hy, l = ex + (3.5 if turned else -3.5), ey + k * ARM["holes"], ARM["slot"]
            s = s.cut(P.box(hx - 1.7, hy - l - 1.7, top - 1, hx + 1.7, hy + l + 1.7, top + t + 1, 1.6))
    return s.removeSplitter()


def hanger(q, top, mount_screws, holes):
    """What is added to the pod for this aircraft: [(name, colour, shape)]."""
    t = q["plate_t"]
    out = [("x6 plate", "wood", plate(q, top, mount_screws, holes))]
    for n, (x, y, z, turned) in enumerate(places(q, top)):
        m = Placement(V(x, y, z), Rotation(V(0, 0, 1), 180 if turned else 0))
        out += P.moved([("x6 hook %d" % n, "print", arm(q["drop"]))], m)
        f = EYE["flange"]
        ring = P.rod(EYE["hole"], (x, y - 6, z), (x, y + 6, z)).fuse(P.rod(f, (x, y - 5.5, z), (x, y - 2.1, z))).fuse(P.rod(f, (x, y + 2.1, z), (x, y + 5.5, z)))
        out.append(("x6 ring %d" % n, "black", ring.cut(P.rod(12.0, (x, y - 9, z), (x, y + 9, z)))))
        for k in (-1, 1):
            hx, hy, zf = x + (3.5 if turned else -3.5), y + k * ARM["holes"], top + t + ARM["foot"]
            out.append(("x6 screw", "steel", P.rod(5.5, (hx, hy, zf), (hx, hy, zf + 3.0))))
            out.append(("x6 nut", "steel", P.hexagon(5.5, (hx, hy, top - 2.4), (hx, hy, top))))
    for hx, hy in holes:
        out.append(("x6 screw", "steel", P.rod(5.5, (hx, hy, top + t), (hx, hy, top + t + 3.0))))
        out.append(("x6 mount nut", "steel", P.hexagon(5.5, (hx, hy, top - 3.0 - 2.4), (hx, hy, top - 3.0))))
    return out


def around(q, top):
    """What of the aircraft is near: the rails and what hangs on them, the battery, the legs. [(name, colour, shape)]. The arms' estimates are said at the top."""
    z, mid, r = top + q["plate_t"] + q["drop"], -q["forward"], q["rails"] / 2
    long, bx, by = q["rail_long"] / 2, q["battery_plate"][0] / 2, q["battery_plate"][1] / 2
    out = []
    for sx in (-1, 1):
        out.append(("aircraft rail", "airframe", P.rod(12.0, (sx * r, mid - long, z), (sx * r, mid + long, z)).cut(P.rod(10.0, (sx * r, mid - long - 1, z), (sx * r, mid + long + 1, z)))))
        for sy in (-1, 1):
            y = mid + sy * q["hangers"] / 2                                     # the belly's own hangers, and the battery plate's small ones inside them
            out.append(("aircraft hanger", "grey", P.box(sx * r - 14, y - 2, z + 14, sx * r + 14, y + 2, z + q["belly"]).fuse(P.rod(34.0, (sx * r, y - 2, z), (sx * r, y + 2, z))).cut(P.rod(12.0, (sx * r, y - 3, z), (sx * r, y + 3, z)))))
            y = mid + sy * (by - 8)
            out.append(("aircraft battery hanger", "black", P.box(sx * r - 13, y - 2, z - 20, sx * r + 13, y + 2, z - 10).fuse(P.rod(28.0, (sx * r, y - 2, z), (sx * r, y + 2, z))).cut(P.rod(12.0, (sx * r, y - 3, z), (sx * r, y + 3, z)))))
    out.append(("aircraft battery plate", "carbon", P.box(-bx, mid - by, z - 21.7, bx, mid + by, z - 20, 10.0)))
    out.append(("aircraft battery", "grey", P.box(-40, mid - 100, z - 20, 40, mid + 100, z + q["belly"] - 8, 6.0)))
    out.append(("aircraft battery strap", "black", P.box(-45, mid - 45, z - q["battery_low"], 45, mid + 45, z - 21.7)))
    slope = q["leg_slope"]                                                      # millimetres outward for each one down
    for sx in (-1, 1):
        def at(h):                                                              # h above the rails
            return (sx * (q["legs"] / 2 - slope * h), mid, z + h)
        foot = q["ground"]
        out.append(("aircraft leg", "airframe", P.rod(q["leg_d"], at(q["belly"]), at(-foot))))
        x = at(-foot)[0]
        out.append(("aircraft leg", "airframe", P.rod(14, (x, mid - 160, z - foot), (x, mid + 160, z - foot))))
    return out
