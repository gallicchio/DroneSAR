#!/usr/bin/env python3
"""Look at the placement before there is a board: parts, pads, names, the lines still to be joined; and what stands too close.

    python3 tools/place_view.py [x0 y0 x1 y1] [-o out.png] [-s pixels a mm]      whole board without a window

Exits 1 if two parts are nearer than GAP, or a part is over a hole, a frame's foot or the board's edge.
"""
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(os.path.dirname(HERE), "head", "gen")
sys.path.insert(0, GEN)
import circuit                                                          # noqa: E402
import place as PL                                                      # noqa: E402

GAP = 0.15
SUPPLY = {"V6": "#c2410c", "V12": "#7c2d12", "5V_PA": "#dc2626", "5V_RX": "#ea580c", "9V0": "#b45309", "3V3_PLL": "#ca8a04", "3V0_VCO": "#a16207",
          "3V3_D": "#d97706", "5V_CP": "#e11d48", "GND": "#6b7280"}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def boxes(ref):
    """The box round a part's pads and body on the board, and its pads' boxes."""
    g = PL.GEOM[PL.fpid(ref)]
    x, y, a = PL.P[ref]

    def T(b):
        q = [PL.turn(p, a, ref in PL.BACK) for p in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))]
        return (x + min(p[0] for p in q), y + min(p[1] for p in q), x + max(p[0] for p in q), y + max(p[1] for p in q))
    pads = [(p["n"], T(p["box"]), p) for p in g["pads"]]
    al = [b for _, b, p in pads] + ([T(g["body"])] if g["body"] else [])
    return (min(b[0] for b in al), min(b[1] for b in al), max(b[2] for b in al), max(b[3] for b in al)), pads


def frame_pads(name):
    kind, x, y, a = PL.CANS[name]
    f = os.path.expanduser("~/.local/kicad10/AppDir/share/kicad/footprints/%s.pretty/%s.kicad_mod" % tuple(PL.CAN_FP[kind].split(":")))
    out = []
    for ax, ay, w, h in re.findall(r'\(pad "[^"]*" smd rect\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([-\d.]+) ([-\d.]+)\)', open(f).read()):
        p = PL.turn((float(ax), float(ay)), a)
        w, h = (float(h), float(w)) if a % 180 else (float(w), float(h))
        out.append((x + p[0] - w / 2, y + p[1] - h / 2, x + p[0] + w / 2, y + p[1] + h / 2))
    return out


def apart(a, b):
    return max(max(a[0], b[0]) - min(a[2], b[2]), max(a[1], b[1]) - min(a[3], b[3]))


def close():
    out = []
    B = {r: boxes(r)[0] for r in PL.P}
    rs = sorted(B)
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if (a in PL.BACK) != (b in PL.BACK):
                pads = [q for _, q, p in boxes(a if a in PL.BACK else b)[1] if p["drill"]]
                o = B[b if a in PL.BACK else a]
                g = min(apart(o, q) for q in pads) if pads else 9
            else:
                g = apart(B[a], B[b])
            if g < GAP - 1e-3:
                out.append("%s and %s: %.2f mm" % (a, b, g))
        for k, (x, y) in enumerate(PL.HOLES):
            d = math.hypot(max(B[a][0] - x, 0, x - B[a][2]), max(B[a][1] - y, 0, y - B[a][3]))
            if d < PL.HOLE_KEEP:
                out.append("%s over hole %d: %.2f mm from its middle" % (a, k + 1, d))
        if a not in PL.BACK and a[0] != "J":
            for n in PL.CANS:
                for q in frame_pads(n):
                    if apart(B[a], q) < GAP - 1e-3:
                        out.append("%s and a foot of %s: %.2f mm" % (a, n, apart(B[a], q)))
            if min(B[a][0], B[a][1], PL.W - B[a][2], PL.H - B[a][3]) < 0.3:
                out.append("%s at the board's edge" % a)
    return out


def draw(win, S, path):
    c = circuit.build()
    rf = set(circuit.rf_nets(c))
    x0, y0, x1, y1 = win
    im = Image.new("RGB", (int((x1 - x0) * S), int((y1 - y0) * S)), "#fbfaf7")
    d = ImageDraw.Draw(im)
    Q = lambda x, y: ((x - x0) * S, (y - y0) * S)                                                          # noqa: E731
    R = lambda b: (*Q(b[0], b[1]), *Q(b[2], b[3]))                                                         # noqa: E731
    d.rectangle(R((0, 0, PL.W, PL.H)), outline="#111", width=2)
    for x, y in PL.HOLES:
        d.ellipse(R((x - 3.5, y - 3.5, x + 3.5, y + 3.5)), outline="#999")
        d.ellipse(R((x - 1.6, y - 1.6, x + 1.6, y + 1.6)), fill="#ddd")
    for n in PL.CANS:
        for b in frame_pads(n):
            d.rectangle(R(b), fill="#cbd5e1")
    small = ImageFont.truetype(FONT, max(7, int(S * 0.27)))
    big = ImageFont.truetype(FONT, max(8, int(S * 0.42)))
    ends = {}
    for ref in PL.P:
        b, pads = boxes(ref)
        back = ref in PL.BACK
        d.rectangle(R(b), outline="#94a3b8" if not back else "#c4b5fd", fill=None if back else "#f1f0ea")
        for n, q, p in pads:
            net = c.parts[ref].net.get(n)
            col = "#7c3aed" if net in rf else SUPPLY.get(net, "#2563eb" if net else "#d1d5db")
            if p["drill"] and not p["cu"]:
                continue
            d.rectangle(R(q), fill=None if back else col, outline=col)
            if net and net != "GND":
                ends.setdefault(net, []).append(((q[0] + q[2]) / 2, (q[1] + q[3]) / 2))
            if S >= 28 and len(pads) > 2 and n and not (p["drill"] and p["drill"] < 0.4):
                d.text(Q((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), n, fill="white", font=small, anchor="mm")
    for net, ps in ends.items():                        # a tree of the shortest joins
        if net in ("V6", "5V_RX", "5V_PA", "3V3_D"):
            continue
        done, left = [ps[0]], ps[1:]
        while left:
            a, b = min(((a, b) for a in done for b in left), key=lambda t: math.dist(*t))
            left.remove(b)
            done.append(b)
            d.line([Q(*a), Q(*b)], fill="#7c3aed" if net in rf else SUPPLY.get(net, "#2563eb"), width=2 if net in rf else 1)
    for ref in PL.P:
        b, _ = boxes(ref)
        d.text(Q((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), ref, fill="black", font=big, anchor="mm", stroke_width=2, stroke_fill="#fbfaf7")
    for v in range(int(x0), int(x1) + 1, 5):
        d.text(Q(v, y0), str(v), fill="#b91c1c", font=big, anchor="ma")
    for v in range(int(y0), int(y1) + 1, 5):
        d.text(Q(x0, v), " %d" % v, fill="#b91c1c", font=big, anchor="lm")
    im.save(path)


def main():
    a = sys.argv[1:]
    out, S = os.path.join(os.path.dirname(HERE), "head", "build", "place.png"), None
    if "-o" in a:
        k = a.index("-o")
        out = a[k + 1]
        del a[k:k + 2]
    if "-s" in a:
        k = a.index("-s")
        S = float(a[k + 1])
        del a[k:k + 2]
    win = [float(v) for v in a] or [-1, -1, PL.W + 1, PL.H + 1]
    draw(win, S or min(1700 / (win[2] - win[0]), 1500 / (win[3] - win[1])), out)
    bad = close()
    print("\n".join(bad[:60]))
    left = sorted(set(circuit.build().parts) - set(PL.P))
    print("%d placed, %d not placed%s; %d too close" % (len(PL.P), len(left), ": " + " ".join(left) if left else "", len(bad)))
    return 1 if bad or left else 0


if __name__ == "__main__":
    sys.exit(main())
