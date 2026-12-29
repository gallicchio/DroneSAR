"""The 50 ohm lines, drawn by hand from pad to pad on the placement (gen/place.py). All on the top over In1, 0.32 mm wide with 0.25 mm of gap
(gen/stack.py: BenchRF's solved line), but two that run on the bottom over In4: the calibration's long way and the sweep's bench jack.

LINES: (net, layer, [points], width). A narrower width is a neck into a fine pin, under half a millimetre long. VIAS: (net, x, y), one at each end of a run on the bottom.
    python3 head/gen/rfplan.py      lengths, losses, and every line against every pad and every other line; exit 1 on a clash
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import circuit                                                          # noqa: E402
import launch_geom as LG                                                # noqa: E402
import place as PL                                                      # noqa: E402
import stack                                                            # noqa: E402

W, H = PL.W, PL.H
LINES, VIAS = [], []
F, B = "F.Cu", "B.Cu"
_C = circuit.build()
RF = set(circuit.rf_nets(_C))


def pad(ref, net):
    """Where `ref` meets `net`: the pad's middle."""
    for n, v in _C.parts[ref].net.items():
        if v == net:
            return PL.pin(ref, n)
    raise KeyError((ref, net))


def line(net, *pts, layer=F, w=stack.LINE_W):
    """A point is a part's reference (its pad on this net) or (x, y); None in a pair keeps the last value."""
    out = []
    for p in pts:
        if isinstance(p, str):
            p = pad(p, net)
        x, y = p
        out.append((round(out[-1][0] if x is None else x, 4), round(out[-1][1] if y is None else y, 4)))
    LINES.append((net, layer, [q for k, q in enumerate(out) if k == 0 or math.dist(q, out[k - 1]) > 1e-6], w))


def jack(ref):
    """The point where the jack's taper has come down to the line's width, and which way is inland."""
    x, y, a = PL.P[ref]
    d = LG.PAD_LEN + LG.TAPER
    return {0: (x - d, y), 90: (x, y + d), 180: (x + d, y), 270: (x, y - d)}[a]


def synthesizer():
    line("VCO", "U2", "R202")
    line("BUF_IN", "R202", "C402")
    line("LNA4_I", "C402", "U4")
    line("LNA4_O", "U4", "C406")
    x, y = pad("C406", "BUF_OUT")
    fx, fy = pad("FL1", "BUF_OUT")
    line("BUF_OUT", (x, y), (x, fy - 0.35), (x + 0.35, fy), (fx, fy))
    line("SYN", "FL1", "R411")
    line("STAR_41", "R411", "R413")
    line("STAR_41", (pad("R412", "STAR_41")[0], fy), "R412")
    for r in ("R501", "R503"):                          # their pads stand 0.42 mm off the line's middle
        line("SYN", (pad(r, "SYN")[0], fy), r)
    x, y = pad("R501", "FIN_T")
    cx, cy = pad("C501", "FIN_T")
    line("FIN_T", (x, y), (x, cy + 1.5), (x + 1.5, cy), (cx, cy))
    x, y = pad("C501", "FIN")
    ux, uy = pad("U1", "FIN")
    line("FIN", (x, y), (x + 0.3, y), (ux - 0.45, uy), (ux, uy), w=0.25)
    x, y = pad("R503", "SYN_J")                         # the bench jack, by the bottom
    v = (x - 0.95, y)
    line("SYN_J", (x, y), v)
    jx, jy = PL.P["J5"][:2]
    line("SYN_J", v, (jx, jy), layer=B)                 # between the jack's legs, along its axis
    VIAS.append(("SYN_J", *v))
    x, y = pad("R412", "TX_A")
    ty = pad("R1101", "TX_A")[1]
    line("TX_A", (x, y), (x, ty - 0.35), (x - 0.35, ty), "R1102")
    x, y = pad("R413", "LO")
    ex, ey = pad("R421", "LO")
    gy = 23.7                                           # through both cans' notches at this height
    line("LO", (x, y), (62.6, y), (62.6 + (y - gy), gy), (ex - 0.5, gy), (ex, gy - 0.5), (ex, ey))
    line("STAR_42", "R421", "R422")
    line("STAR_42", (ex, pad("R423", "STAR_42")[1]), "R423")
    x, y = pad("R422", "LO_1")
    tx, ty = pad("T21", "LO_1")
    line("LO_1", (x, y), (x, ty + 0.5), (x + 0.5, ty), (tx, ty))
    x, y = pad("R423", "LO_2")
    tx, ty = pad("T31", "LO_2")
    a = 69.3                                            # over to the west early: the balun's ground pad has to stay open to the north
    line("LO_2", (x, y), (x, 24.0), (a, 24.0 + x - a), (a, ty - 0.5), (a + 0.5, ty), (tx, ty))


def transmitter():
    line("TX_B", "R1102", "U11")
    x, y = pad("U11", "TX_C")
    cx, cy = pad("C1201", "TX_C")
    a = 28.75
    line("TX_C", (x, y), (a + 0.45, y), (a, y - 0.45), (a, cy + 0.45), (a - 0.45, cy), (cx, cy))
    line("PA_IN", "C1201", "U12")
    line("PA_OUT", "U12", "C1209")
    x, y = pad("C1209", "PA_F")
    fx, fy = pad("FL2", "PA_F")
    line("PA_F", (x, y), (fx + 0.5, y), (fx, y - 0.5), (fx, fy))
    line("TX_SW", "FL2", "U13")
    x, y = pad("U13", "TX_H")
    jx, jy = jack("J1")
    line("TX_H", (x, y), (jx + 0.6, y), (jx, y - 0.6), "C1303")
    line("ANT_H", "C1303", (jx, jy))
    line("ANT_H", (jx, pad("R1303", "ANT_H")[1]), "R1303")
    x, y = pad("U13", "TX_V")
    jx, jy = jack("J2")
    v = 10.65
    line("TX_V", (x, y), (x, v + 0.5), (x + 0.5, v), (jx - 0.6, v), (jx, v - 0.6), "C1304")
    line("ANT_V", "C1304", (jx, jy))
    line("ANT_V", (jx, pad("R1304", "ANT_V")[1]), "R1304")
    x, y = pad("U13", "TX_NC")
    rx, ry = pad("R1302", "TX_NC")
    line("TX_NC", (x, y), (x, ry + 0.25), (rx, ry))
    x, y = pad("U13", "TX_LOAD")
    line("TX_LOAD", (x, y), "R1402")
    line("LOAD_A", "R1402", "R1406")
    line("LOAD_B", "R1406", (pad("R1407", "LOAD_B")[0], y))
    for net, r in (("TX_LOAD", "R1401"), ("TX_LOAD", "R1403"), ("LOAD_A", "R1405"), ("LOAD_B", "R1407")):
        line(net, (pad(r, net)[0], y), r)


def calibration():
    line("CAL_A", "R1403", "C1401")
    x, y = pad("C1401", "CAL_B")
    v = (x, y + 0.75)
    line("CAL_B", (x, y), v)
    ux, uy = pad("U14", "CAL_B")
    e = (99.2, uy)
    y1, y2 = 25.0, 20.9                                 # south of the synthesizer chip, whose pins need vias; then between the receivers
    line("CAL_B", v, (38.0, v[1]), (38.0 + y1 - v[1], y1), (64.0, y1), (64.0 + y1 - y2, y2), (91.0, y2), (91.0 + y2 - e[1], e[1]), e, layer=B)
    line("CAL_B", e, (ux + 0.35, uy))
    line("CAL_B", (ux + 0.35, uy), (ux, uy), w=0.15)
    VIAS.extend([("CAL_B", *v), ("CAL_B", *e)])
    for net, c in (("CAL_C", "C1403"), ("CAL_P", "C1402")):
        (x, y), q = pad("U14", net), pad(c, net)
        line(net, (x, y), (x - 0.35, y), w=0.15)
        line(net, (x - 0.35, y), q)
    line("CAL_D", "C1403", "R1411")
    line("STAR_141", "R1412", "R1413")
    line("CAL_Q", "C1402", "R1404")
    for k, r in ((1, "R1412"), (2, "R1413")):
        line("CAL_%d" % k, r, "R%d" % (1420 + k), "R%d" % (1430 + k))


def receiver(k):
    n = 10 * (k + 1)
    u, m = n + 1, n + 2
    ant = "ANT_R%d" % k
    jx, jy = jack("J%d" % (k + 2))
    line(ant, (jx, jy), "FL%d" % n)
    for r in ("D%d" % n, "R%d" % (1430 + k)):
        line(ant, (pad(r, ant)[0], jy), r)
    line("RX%d_F" % k, "FL%d" % n, "C%d02" % u)
    line("LNA%d_I" % u, "C%d02" % u, "U%d" % u)
    line("LNA%d_O" % u, "U%d" % u, "C%d06" % u)
    line("RX%d_A" % k, "C%d06" % u, "T%d" % n)
    for leg, cr, cl in (("P", 1, 3), ("N", 2, 4)):
        line("RX%d_B%s" % (k, leg), "T%d" % n, "C%d0%d" % (m, cr))
        line("LO%d_B%s" % (k, leg), "T%d" % (n + 1), "C%d0%d" % (m, cl))
        for pre, c in (("RX", cr), ("LO", cl)):
            net = "%s%d_%s" % (pre, k, leg)
            a, b = pad("C%d0%d" % (m, c), net), pad("U%d" % m, net)
            s = 1 if b[0] > a[0] else -1                # straight out of the pin for 0.55 mm, then to the capacitor
            line(net, a, (b[0] - s * 0.55, b[1]), b)


synthesizer()
transmitter()
calibration()
receiver(1)
receiver(2)


def length(net):
    return sum(math.dist(a, b) for n, _, pts, _ in LINES if n == net for a, b in zip(pts, pts[1:]))


def _to_box(p, b):
    return math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))


def _walk(a, b, step=0.05):
    n = max(1, int(math.dist(a, b) / step))
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def _seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L < 1e-12 else min(1, max(0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _near(a, b, q, m=0.6):
    """Whether the box round a segment comes within m of box q: only those are measured point by point."""
    return min(a[0], b[0]) - m < q[2] and max(a[0], b[0]) + m > q[0] and min(a[1], b[1]) - m < q[3] and max(a[1], b[1]) + m > q[1]


def check():
    """A line keeps 0.2 mm from any pad of another net, but beside the pin it ends on, where the package sets it: 0.127. 0.25 from other lines."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
    import place_view as V
    pads, at = [], {}
    for ref in PL.P:
        for n, q, p in V.boxes(ref)[1]:
            if n or p["drill"]:
                net = _C.parts[ref].net.get(n)
                on = "FB" if p["drill"] else "B" if ref in PL.BACK else "F"
                pads.append((ref, n, net, q, on))
                at.setdefault(net, set()).add(ref)
    bad = {}
    segs = [(net, layer, a, b, w / 2) for net, layer, pts, w in LINES for a, b in zip(pts, pts[1:])]
    for net, layer, a, b, hw in segs:
        for ref, n, m, q, on in pads:
            if m != net and layer[0] in on and (ref, n) != ("U14", "2") and _near(a, b, q):     # its ground pad is a star: KiCad's own check judges it
                d = min(_to_box(p, q) for p in _walk(a, b)) - hw
                if d < (0.127 if ref in at[net] else 0.2) - 1e-3:
                    k = (net, "%s.%s" % (ref, n))
                    bad[k] = min(bad.get(k, 9), d)
    for i, (n1, l1, a, b, h1) in enumerate(segs):
        for n2, l2, c, d_, h2 in segs[i + 1:]:
            if n1 != n2 and l1 == l2 and _near(a, b, (min(c[0], d_[0]), min(c[1], d_[1]), max(c[0], d_[0]), max(c[1], d_[1])), 0.8):
                d = min(_seg(p, c, d_) for p in _walk(a, b)) - h1 - h2
                if d < (0.127 if at.get(n1, set()) & at.get(n2, set()) else 0.25) - 1e-3:
                    bad[(n1, n2)] = min(bad.get((n1, n2), 9), d)
    return bad


# In1 is opened under each 0402 that stands in one of these lines: its pads, twice the line's width, would load it. BenchRF solved the size
IN_LINE = ("R202", "C402", "C406", "R411", "R412", "R413", "R1102", "C1201", "C1209", "C1303", "C1304", "R421", "R422", "R423", "C2102", "C2106", "C3102",
           "C3106", "C2201", "C2202", "C2203", "C2204", "C3201", "C3202", "C3203", "C3204")
WINDOW = (0.70, 1.60)                                   # across the line, along it
# the parts that hang on a receive jack's line, diode and calibration tap: (name, box on the board). Sized in sim/field/groups.py
# (none: 11.9 dB of return loss at 5.8 GHz for the two parts together; 1.55 by 1.42 mm: 22.6; this, 1.95 by 1.42: 27.9). Receiver 2's is the mirror image
GROUPS = (("D20 and R1431", (93.55, 10.85, 95.50, 12.27)), ("D30 and R1432", (93.55, 28.73, 95.50, 30.15)),
          ("R1401 and R1402 and R1403 and R1405 and R1406 and R1407", (21.05, 13.10, 27.40, 14.60)),     # the dummy load's ladder (sim/field/stretches.py, ldn)
          ("R1303", (9.95, 4.72, 11.20, 5.90)), ("R1304", (28.50, 4.72, 29.75, 5.90)))       # the transmit jacks' 10 k, joined to the opening under C1303 and C1304 (stretches.py, txh)


# In1 is opened under each end land of the harmonic filter too. The filter's figures were taken on its maker's board (TB-270 with the land PL-137, drawn on the data sheet:
# 0.508 mm of RO4350B over solid ground). Solved alike (sim/field/ref_land.py), that land is 0.105 pF beside its line; ours 0.21 mm over In1 is 0.48, and with In1 open to
# LAND_ROUND beyond the land, down to In2, 0.098: the data sheet's land again. docs/reviews/2026-12-28-field.md
LAND, LAND_ROUND = (1.80, 1.04), 0.10                   # mm: across the filter and along it (lib.py's PL-137), and the opening's margin
UNDER_FL2 = ((-1.9, 0.0), (0.0, 0.0), (1.9, 0.0))       # from the filter's middle: ground vias in a row between the two openings, which close the way from one to the other below In1
# the tongue of top ground between the amplifier's output line and the filter had no via of its own and rang at 11.07 GHz in the solve, 2 % under the second harmonic
TONGUE = ((20.4, 23.8), (19.95, 22.95), (22.0, 22.6))


def lands():
    """[(name, box)]: the openings under the harmonic filter's end lands."""
    out = []
    for net in ("PA_F", "TX_SW"):
        x, y = pad("FL2", net)
        w, h = LAND[0] / 2 + LAND_ROUND, LAND[1] / 2 + LAND_ROUND
        out.append(("FL2 " + net, (x - w, y - h, x + w, y + h)))
    return out


def by_filter():
    """Places of the ground vias under the harmonic filter and in the tongue beside it."""
    (x0, y0), (x1, y1) = pad("FL2", "PA_F"), pad("FL2", "TX_SW")
    return [((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy) for dx, dy in UNDER_FL2] + list(TONGUE)


def openings():
    """[(name, (x0, y0, x1, y1))]: where In1 is open on purpose, besides the launches."""
    out = []
    for ref in IN_LINE:
        (x0, y0), (x1, y1) = PL.pin(ref, "1"), PL.pin(ref, "2")
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (WINDOW[1], WINDOW[0]) if abs(x1 - x0) > abs(y1 - y0) else WINDOW
        out.append((ref, (x - w / 2, y - h / 2, x + w / 2, y + h / 2)))
    return out + list(GROUPS) + lands()


if __name__ == "__main__":
    drawn = {ln[0] for ln in LINES}
    for net in sorted(drawn, key=length, reverse=True)[:14]:
        print("  %-8s %5.1f mm  %.2f dB at 5.8 GHz" % (net, length(net), length(net) * stack.LINE_LOSS[6e9]))
    left = sorted(n for n in RF - drawn if len(_C.nets[n]) > 1)
    print("left to the router: %s" % ", ".join(left))
    bad = check()
    for (a, b), d in sorted(bad.items()):
        print("CLASH %s and %s: %.3f mm" % (a, b, d))
    print("%d lines on %d nets, %d clashes" % (len(LINES), len(drawn), len(bad)))
    sys.exit(1 if bad else 0)
