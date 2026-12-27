#!/usr/bin/env python3
"""The footprints of the digitizer that KiCad's library lacks or has wrong, written from the makers' drawings into hardware/lib/DroneSAR-D.pretty,
and measured back against the drawings' numbers.

    python3 digitizer/gen/footprints_d.py           write them, then check them (no KiCad needed)
    python3 digitizer/gen/footprints_d.py --check   check only

  ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17   AD9251 data sheet rev C, page 36: leads 0.25 x 0.40 at 0.50, pad 6.20 square, 0.20 or more between them
  Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm              TPS259470 data sheet, "example board layout" 4225183/A: the land is TI's own, number for number
  RJ45_Hanrun_HR911130A                                its drawing, page 2, "mounting pattern, component side view"
  XT60PW-M_Amass2025                                   Amass's drawing 2025V0: holes 2.9 (+0.1) and slots 0.8 x 1.9 (+0.1); KiCad's own has 2.7 and 0.6 x 1.7

The jack's drawing contradicts itself on its four LED pins: it writes 13.25 mm between the outer two and draws 12.7 (measured against the 11.43 beside it); its
view of the body from below has them 13.56 apart, and the inner two 9.0 where the written numbers make 8.17 (measured on the page). JLCPCB's own land has 13.26, and
KiCad's HR911105A, the same maker's jack with the same posts, has 13.25 and 8.17. We take the written numbers and a 1.2 mm hole. A 0.5 mm square pin (drawn, not written)
needs 0.71 mm there and 1.16 with the outer two at 12.70; inner pins at 9.0 would need 1.42 and not go in. **The written numbers are the true ones**: github.com/marsohod4you/GigEth-Shield-Board shows a real jack
(date code 2342) soldered on its board, whose file has 1.02 mm holes at exactly these places (all 18 holes within 0.005 mm of ours, none of ours smaller; 2026-12-25).
DroneChirp-ECP5's footprint had 12.70 with 1.0 mm holes until 2026-12-25.
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402  (ours: the head's module below then writes into our library)
sys.path.append(BI.HEAD_GEN)
from footprints import FP                                               # noqa: E402

OUT = os.path.join(BI.HW, "lib", BI.NAME + ".pretty")
LFCSP = "ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17"
RPW = "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm"
RJ45 = "RJ45_Hanrun_HR911130A"
XT60 = "XT60PW-M_Amass2025"
BGA, BGA_MASK = "BGA-256_14.0x14.0mm_Layout16x16_P0.8mm_Ball0.45mm_Pad0.32mm_NSMD", 0.04


def hole(f, num, x, y, pad, drill, shape="circle", plated=True):
    size = pad if isinstance(pad, tuple) else (pad, pad)
    d = "oval %g %g" % drill if isinstance(drill, tuple) else "%g" % drill
    f.s.append('\t(pad "%s" %s %s (at %.4f %.4f) (size %g %g) (drill %s) (layers "*.Cu" "*.Mask") (uuid "%s"))\n'
               % (num, "thru_hole" if plated else "np_thru_hole", shape, x, y, *size, d, f.u()))


def lfcsp():
    """Land: 0.25 wide, from 0.10 inside the lead's inner end to 0.38 past the body, as KiCad's generator draws this package."""
    f = FP(LFCSP, "Analog Devices CP-64-17, 9 x 9 mm LFCSP, 0.5 mm pitch, exposed pad 6.2 mm: AD9251 data sheet rev C page 36", (0, -5.8), (0, 5.8))
    rr = " (roundrect_rratio 0.25)"
    for k in range(16):
        a = -3.75 + 0.5 * k
        for num, x, y, w, h in ((1 + k, -4.4375, a, 0.875, 0.25), (17 + k, a, 4.4375, 0.25, 0.875), (33 + k, 4.4375, -a, 0.875, 0.25), (49 + k, -a, -4.4375, 0.25, 0.875)):
            f.pad(str(num), x, y, w, h, shape="roundrect", extra=rr)
    f.pad("65", 0, 0, 6.2, 6.2, '"F.Cu" "F.Mask"', extra=" (zone_connect 2)")
    for x in (-2.25, -0.75, 0.75, 2.25):                                # 16 windows, 61 % of the pad: vias go on the lines between them
        for y in (-2.25, -0.75, 0.75, 2.25):
            f.pad("", x, y, 1.2, 1.2, '"F.Paste"')
    f.rect(-4.5, -4.5, 4.5, 4.5, "F.Fab", 0.1)
    f.rect(-5.13, -5.13, 5.13, 5.13, "F.CrtYd")
    for sx in (-1, 1):
        for sy in (-1, 1):
            if (sx, sy) != (-1, -1):
                f.line(sx * 4.61, sy * 4.61, sx * 4.61, sy * 4.16, "F.SilkS", 0.15)
                f.line(sx * 4.61, sy * 4.61, sx * 4.16, sy * 4.61, "F.SilkS", 0.15)
    f.dot(-4.75, -4.4, 0.2)
    f.save()


def rpw():
    """Two bars for the current and eight pins; each corner pin is an L."""
    f = FP(RPW, "TI RPW0010A, 2 x 2 mm VQFN-HR: TI's land pattern 4225183/A, TPS259470 data sheet", (0, -1.9), (0, 1.9))
    for num, sx, sy in (("1", -1, -1), ("4", -1, 1), ("7", 1, 1), ("10", 1, -1)):
        bar = [(-0.30, -0.15), (0.30, -0.15), (0.30, 0.15), (-0.30, 0.15)]
        leg = [(-sx * 0.05, -sy * 0.15), (-sx * 0.30, -sy * 0.15), (-sx * 0.30, sy * 0.50), (-sx * 0.05, sy * 0.50)]
        poly = " ".join("(gr_poly (pts %s) (width 0) (fill yes))" % " ".join("(xy %.4f %.4f)" % q for q in p) for p in (bar, leg))
        f.s.append('\t(pad "%s" smd custom (at %.4f %.4f) (size 0.2 0.2) (layers "F.Cu" "F.Mask" "F.Paste") (options (clearance outline) (anchor rect)) '
                   '(primitives %s) (uuid "%s"))\n' % (num, sx * 0.9, sy * 0.7, poly, f.u()))
    for num, x, y in (("2", -0.9, -0.225), ("3", -0.9, 0.225), ("8", 0.9, 0.225), ("9", 0.9, -0.225)):
        f.pad(num, x, y, 0.6, 0.25, shape="roundrect", extra=" (roundrect_rratio 0.2)")
    for num, x in (("5", -0.25), ("6", 0.25)):
        f.pad(num, x, 0, 0.3, 2.4, shape="roundrect", extra=" (roundrect_rratio 0.17)")
    f.rect(-1, -1, 1, 1, "F.Fab", 0.1)
    f.rect(-1.45, -1.45, 1.45, 1.45, "F.CrtYd")
    f.dot(-1.35, -1.2, 0.1)
    f.save()


def rj45():
    """Origin at the middle of the two posts, the mouth towards -y: 10.92 from the posts to the face, 21.3 overall."""
    f = FP(RJ45, "Hanrun HR911130A, gigabit jack with transformers and lamps, 13.5 mm high: mounting pattern of its drawing, page 2", (0, 12.4), (0, 0), "through_hole")
    for sx in (-1, 1):
        hole(f, "", sx * 5.715, 0, 3.25, 3.25, plated=False)
        hole(f, "SH", sx * 7.745, 3.05, 2.4, 1.63)
    for k in range(5):
        hole(f, str(2 * k + 1), 5.715 - 2.54 * k, 8.89, 1.4, 0.9, "rect" if k == 0 else "circle")
        hole(f, str(2 * k + 2), 4.445 - 2.54 * k, 6.35, 1.4, 0.9)
    for num, x in (("11", 6.625), ("12", 4.085), ("13", -4.085), ("14", -6.625)):
        hole(f, num, x, -4.90, 1.8, 1.2)
    y0, y1 = -10.92, 21.30 - 10.92
    f.rect(-8.02, y0, 8.02, y1, "F.Fab", 0.1)
    f.rect(-9.2, y0 - 0.25, 9.2, y1 + 0.25, "F.CrtYd")
    for sx in (-1, 1):
        f.line(sx * 8.15, y0, sx * 8.15, 1.55, "F.SilkS", 0.15)
        f.line(sx * 8.15, 4.55, sx * 8.15, y1 + 0.13, "F.SilkS", 0.15)
    f.line(-8.15, y1 + 0.13, 8.15, y1 + 0.13, "F.SilkS", 0.15)
    f.dot(7.4, 9.6, 0.2)
    f.save()


def xt60():
    """Origin at the minus pin, the mouth towards -y, 16.35 from the pins. The socket's cut-off corners are on the minus side (the drawing's front view, turned
    with the board below; KiCad's footprint and BenchPower's review say the same)."""
    f = FP(XT60, "Amass XT60PW-M, 35 A, its drawing 2025V0: holes 2.9 (+0.1), slots 0.8 x 1.9 (+0.1)", (3.6, -8.2), (3.6, -10), "through_hole")
    hole(f, "1", 0, 0, 4.1, 2.95, "rect")
    hole(f, "2", 7.2, 0, 4.1, 2.95)
    for x in (3.6 - 6.75, 3.6 + 6.75):
        hole(f, "", x, -6.0, (1.5, 2.6), (0.85, 1.95), "oval")
    f.rect(-4.15, -16.35, 11.35, 1.85, "F.Fab", 0.1)
    f.rect(-4.65, -16.6, 11.85, 2.3, "F.CrtYd")
    for x in (-4.3, 11.5):
        f.line(x, -16.35, x, -2.3, "F.SilkS", 0.15)
    f.line(2.4, 2.0, 4.8, 2.0, "F.SilkS", 0.15)
    for t, x in (("-", -3.2), ("+", 10.4)):
        f.s.append('\t(fp_text user "%s" (at %g 1.2 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1.4 1.4) (thickness 0.22))))\n' % (t, x, f.u()))
    f.save()


def bga256():
    """KiCad's own footprint of the FPGA's ball grid with the mask opened 0.04 mm round each land in place of 0.075. JLCPCB asks 0.09 mm from an opening to the next track (its capabilities
    page, read 2026-12-26) and opens the mask as small as the land itself where asked. The nearest copper here is 0.137 mm from a land, so 0.075 left 0.062 mm, at 137 places, and more than
    0.047 fails. Wider than the land all the same: the mask must not lie on it where it is printed a little to one side. KiCad's 0.075 is from Xilinx's rules for its FT256, not from Lattice."""
    sys.path.append(BI.TOOLS)
    import kienv
    t = open(os.path.join(kienv.share(), "footprints", "Package_BGA.pretty", BGA + ".kicad_mod"), encoding="utf-8").read()
    if t.count("(solder_mask_margin 0.075)") != 1 or t.count("(size 0.32 0.32)") != 256 or t.count('(descr "') != 1:
        raise SystemExit("KiCad's footprint of the ball grid has changed: read it again")
    t = t.replace("(solder_mask_margin 0.075)", "(solder_mask_margin %g)" % BGA_MASK)
    t = t.replace('(descr "', '(descr "KiCad\'s footprint (KiCad libraries, CC-BY-SA 4.0 with their exception for designs), its mask margin changed from 0.075 to %g mm. ' % BGA_MASK)
    open(os.path.join(OUT, BGA + ".kicad_mod"), "w", encoding="utf-8").write(t)


def c0402_bga():
    """A 0402 capacitor across two balls 0.8 mm apart, on the face behind them: each pad covers its ball's via (0.35 mm) and stops 0.3 mm short of the next
    capacitor's. The part is 1.0 x 0.5 mm with ends of 0.25: the solder has 0.15 mm of toe."""
    f = FP("C_0402_BGA", "0402 capacitor behind a BGA of 0.8 mm pitch", (0, -0.9), (0, 0.9))
    for num, x in (("1", -0.425), ("2", 0.425)):
        f.pad(num, x, 0, 0.45, 0.5, shape="roundrect", extra=" (roundrect_rratio 0.2)")
    f.rect(-0.5, -0.25, 0.5, 0.25, "F.Fab", 0.1)
    f.rect(-0.75, -0.35, 0.75, 0.35, "F.CrtYd")
    f.save()


# ---- the check: the drawings' numbers against the files -----------------------------------------------------------------
def read(name):
    """[(number, x, y, w, h, drill)] and, for a custom pad, the box of its polygons."""
    t = open(os.path.join(OUT, name + ".kicad_mod"), encoding="utf-8").read()
    out = []
    for block in re.findall(r"\t\(pad .*\n", t):
        num, x, y, w, h = re.match(r'\t\(pad "([^"]*)" \S+ \S+ \(at (\S+) (\S+)\) \(size (\S+) (\S+)\)', block).groups()
        x, y, w, h = map(float, (x, y, w, h))
        pts = [(x + float(a), y + float(b)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", block)]
        d = re.search(r"\(drill (?:oval )?([\d. ]+)\)", block)
        out.append(dict(n=num, x=x, y=y, w=w, h=h, pts=pts, drill=d and tuple(map(float, d.group(1).split())), paste="F.Paste" in block, copper=".Cu" in block))
    return out


def check():
    bad = []

    def near(what, got, want, tol=0.006):
        if abs(got - want) > tol:
            bad.append("%s is %.3f and the drawing says %.3f" % (what, got, want))
    one = lambda ps, n: [p for p in ps if p["n"] == n][0]                                                    # noqa: E731
    # AD9251: 64 leads at 0.50, the rows 7.50 long, lead 0.40 long ending at the body's edge (4.5), pad 6.20
    ps = [p for p in read(LFCSP) if p["copper"]]
    near("LFCSP: pads", len(ps), 65)
    for a, b in ((1, 16), (17, 32), (33, 48), (49, 64)):
        near("LFCSP: row %d to %d" % (a, b), math.dist((one(ps, str(a))["x"], one(ps, str(a))["y"]), (one(ps, str(b))["x"], one(ps, str(b))["y"])), 7.50)
    p1, p17, ep = one(ps, "1"), one(ps, "17"), one(ps, "65")
    if not (p1["x"] < 0 and p1["y"] < 0 and p17["y"] > 0 and p17["x"] < 0 and one(ps, "33")["x"] > 0 and one(ps, "33")["y"] > 0):
        bad.append("LFCSP: the pins do not run anticlockwise from the upper left, seen from above")
    near("LFCSP: exposed pad", ep["w"], 6.20)
    if not (abs(p1["x"]) + p1["w"] / 2 >= 4.5 + 0.2 and abs(p1["x"]) - p1["w"] / 2 <= 4.5 - 0.45 and abs(p1["x"]) - p1["w"] / 2 - 3.1 >= 0.20):
        bad.append("LFCSP: a land does not cover its lead (4.05 to 4.5) with a toe, or stands nearer the exposed pad than 0.20")
    # RPW0010A: figures of TI's land, page 70 of the data sheet
    ps = read(RPW)
    box = lambda p: (min(q[0] for q in p["pts"]), min(q[1] for q in p["pts"]), max(q[0] for q in p["pts"]), max(q[1] for q in p["pts"])) if p["pts"] else (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2)   # noqa: E731
    for n, want in {"1": (-1.2, -1.2, -0.6, -0.55), "2": (-1.2, -0.35, -0.6, -0.1), "3": (-1.2, 0.1, -0.6, 0.35), "4": (-1.2, 0.55, -0.6, 1.2), "5": (-0.4, -1.2, -0.1, 1.2),
                    "6": (0.1, -1.2, 0.4, 1.2), "7": (0.6, 0.55, 1.2, 1.2), "8": (0.6, 0.1, 1.2, 0.35), "9": (0.6, -0.35, 1.2, -0.1), "10": (0.6, -1.2, 1.2, -0.55)}.items():
        for k, (g, w) in enumerate(zip(box(one(ps, n)), want)):
            near("RPW: pad %s side %d" % (n, k), g, w)
    # HR911130A
    ps = read(RJ45)
    posts = [p for p in ps if p["n"] == ""]
    near("RJ45: posts", abs(posts[0]["x"] - posts[1]["x"]), 11.43)
    near("RJ45: post holes", posts[0]["drill"][0], 3.25)
    sh = [p for p in ps if p["n"] == "SH"]
    near("RJ45: shield pins", abs(sh[0]["x"] - sh[1]["x"]), 15.49)
    near("RJ45: shield row", sh[0]["y"], 3.05)
    near("RJ45: row of 1", one(ps, "1")["y"], 8.89)
    near("RJ45: row of 2", one(ps, "1")["y"] - one(ps, "2")["y"], 2.54)
    near("RJ45: pitch", one(ps, "5")["x"] - one(ps, "7")["x"], 2.54)
    near("RJ45: pin 5 from the middle", one(ps, "5")["x"], 0.64)
    near("RJ45: lamps, outer", one(ps, "11")["x"] - one(ps, "14")["x"], 13.25)
    near("RJ45: lamps, pitch", one(ps, "11")["x"] - one(ps, "12")["x"], 2.54)
    near("RJ45: lamp row", one(ps, "11")["y"], -4.90)
    if not one(ps, "1")["x"] > 0 > one(ps, "10")["x"]:
        bad.append("RJ45: with the mouth up on the page pin 1 is at the right (component side view)")
    # XT60PW-M
    ps = read(XT60)
    slots = [p for p in ps if p["n"] == ""]
    near("XT60: pins", one(ps, "2")["x"] - one(ps, "1")["x"], 7.20)
    near("XT60: slots", abs(slots[0]["x"] - slots[1]["x"]), 13.50)
    near("XT60: slots to pins", slots[0]["y"], -6.00)
    if not (2.9 <= one(ps, "1")["drill"][0] <= 3.0 and all(0.8 <= s["drill"][0] <= 0.9 and 1.9 <= s["drill"][1] <= 2.0 for s in slots)):
        bad.append("XT60: a hole is outside 2.9 +0.1, or a slot outside 0.8 x 1.9 +0.1")
    # the ball grid: KiCad's lands, our mask
    t = open(os.path.join(OUT, BGA + ".kicad_mod"), encoding="utf-8").read()
    if re.findall(r"\(solder_mask_margin ([\d.]+)\)", t) != ["%g" % BGA_MASK] or t.count("(size 0.32 0.32)") != 256:
        bad.append("BGA: not 256 lands of 0.32 mm with one mask margin of %g mm" % BGA_MASK)
    return bad


def main():
    if "--check" not in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        for g in (lfcsp, rpw, rj45, xt60, c0402_bga, bga256):
            g()
    bad = check()
    print("\n".join(bad) or "four footprints agree with their drawings (the capacitor behind the balls is ours, and the ball grid is KiCad's with our mask)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
