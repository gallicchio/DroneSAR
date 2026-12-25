"""A hexacopter the size of a Tarot X6 around the pod, for the picture and for one question: what stands in the antennas' beams? Run by mech/pod.py.

**A sketch.** From shops' listings: 960 mm from motor to motor, a middle of 338 mm, arms of 370 mm, legs 395 mm high, propellers of 18 in. Everything else
(tube sizes, heights, where the legs are fixed) is a guess until Jason holds a ruler to his. The aircraft's nose is the pod's +y: it looks at the ground that
is mapped and flies sideways, along x.
"""
import math

import parts as P
from FreeCAD import Vector as V

SPAN, MIDDLE, LEGS, PROP = 960.0, 338.0, 395.0, 18 * 25.4


def frame(belly):
    """[(name, colour, shape)], the lower plate's under side at z = belly."""
    out = [("aircraft plate", "airframe", P.rod(MIDDLE, (0, 0, belly), (0, 0, belly + 2))), ("aircraft plate", "airframe", P.rod(MIDDLE, (0, 0, belly + 38), (0, 0, belly + 40)))]
    top = P.rod(130, (0, 0, belly + 40), (0, 0, belly + 78))
    out.append(("aircraft top", "grey", top.makeFillet(14, [e for e in top.Edges if e.BoundBox.ZMin > belly + 77])))
    z = belly + 20
    for k in range(6):                                                  # the nose lies between two arms
        a = math.radians(30 + 60 * k)
        c, s = math.cos(a), math.sin(a)
        r = SPAN / 2
        out.append(("aircraft arm", "airframe", P.rod(25, (100 * c, 100 * s, z), ((r + 15) * c, (r + 15) * s, z))))
        out.append(("aircraft motor", "grey", P.rod(48, (r * c, r * s, z + 12), (r * c, r * s, z + 46))))
        out.append(("propeller", "propeller", P.rod(PROP, (r * c, r * s, z + 52), (r * c, r * s, z + 53))))
        t = math.radians(20 + 47 * k)
        blade = P.box(-PROP / 2, -15, 0, PROP / 2, 15, 2.2, 14)
        blade.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(t))
        blade.translate(V(r * c, r * s, z + 51))
        out.append(("aircraft blade", "airframe", blade))
    for side in (-1, 1):                                                # legs to the left and the right: along the track
        foot = belly - LEGS
        out.append(("aircraft leg", "airframe", P.rod(16, (side * 120, 0, belly), (side * 190, 0, foot))))
        out.append(("aircraft leg", "airframe", P.rod(12, (side * 190, -160, foot), (side * 190, 160, foot))))
    for x in (-40, 40):                                                 # four dampers between the pod and the belly
        for y in (-20, 20):
            out.append(("aircraft damper", "white", P.rod(12, (x, y, belly - 20), (x, y, belly))))
    return out


def beam(place, half_x, half_y, long):
    """The half-power beam as a flat-sided cone from the panel's middle."""
    import Part
    a, b = long * math.tan(math.radians(half_x)), long * math.tan(math.radians(half_y))
    s = 30.0

    def ring(z, x, y):
        return Part.makePolygon([V(-x, -y, z), V(x, -y, z), V(x, y, z), V(-x, y, z), V(-x, -y, z)])
    c = Part.makeLoft([ring(6, s, s), ring(long, s + a, s + b)], True)
    c.Placement = place
    return c


def off_beam(things, places):
    """For each kind of thing on the aircraft: how near to the middle of a beam its nearest point is, and where that is: {name: (degrees off, degrees along the
    track, degrees above the beam's middle, mm away)}."""
    out = {}
    for name, _, s in things:
        if not name.startswith(("aircraft", "propeller")) or "damper" in name:
            continue
        pts = s.tessellate(2.0)[0] if name != "propeller" else [V(s.CenterOfMass) + V(r * math.cos(t), r * math.sin(t), 0) for r in (80.0, PROP / 2) for t in [math.radians(3 * k) for k in range(120)]]
        for m in places:
            back = m.inverse()
            for p in pts:
                q = back.multVec(p)
                if q.z <= 0:
                    continue
                off = math.degrees(math.atan2(math.hypot(q.x, q.y), q.z))
                if name not in out or off < out[name][0]:
                    out[name] = (off, math.degrees(math.atan2(q.x, q.z)), math.degrees(math.atan2(q.y, q.z)), q.Length)
    return out
