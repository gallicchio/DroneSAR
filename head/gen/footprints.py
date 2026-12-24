#!/usr/bin/env python3
"""The footprints KiCad's library does not have, written from the makers' drawings into hardware/lib/DroneSAR-C.pretty.

    python3 head/gen/footprints.py

  Qorvo_DFN-8-1EP_2x2mm_P0.5mm_QPL9503     QPL9503 data sheet page 6, PCB mounting pattern
  Qorvo_QFN-20-1EP_4x4mm_P0.5mm_QPA9501    QPA9501 data sheet page 7: metal, mask and stencil drawings
  Skyworks_MLPD-6_1x1mm_P0.35mm            SKY13351-378LF data sheet figure 12. Pin 2 and the paddle are one piece of copper
  TDK_DEA165538BT-2263A1                   the band-pass filter's data sheet page 5
  MiniCircuits_FV1206                      LFCN-6000+ data sheet, "PCB Land Pattern", dimensions G to P
  MMCX_Vertical_THT_4Legs                  DreamLNK DL-MMCX-KE-180's drawing; BAT Wireless BWMMCX-KE is the same shape

  Laird_BMI-S-203-F, Laird_BMI-S-205-F     KiCad's own shield frames less their paste, courtyard and silkscreen: the frames are soldered by
                                           hand after assembly, and parts stand inside them. KiCad's BMI-S-209-F, of the same script,
                                           agrees with Laird's drawing BMI-S-209-SALES in every dimension

Copied unchanged from Jason's other boards, where their generators are:
  SMA_EndLaunch_Amphenol_132322, pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm, Infineon_TSLP-2-20 (BenchRF, gen/footprints.py; the jack
  as of 2026-12-24, when its lands lost their paste: it goes on by hand)
  Balun_TDK_HHM1907B1 (CostasLink-FMC)
"""
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402

OUT = os.path.join(BI.HW, "lib", BI.NAME + ".pretty")
MASK = " (solder_mask_margin 0.03)"


class FP:
    def __init__(self, name, descr, ref_at=(0, -3), val_at=(0, 3), attr="smd"):
        self.name, self.n = name, 0
        self.s = ['(footprint "%s"\n\t(version 20240108)\n\t(generator "dronesar")\n\t(layer "F.Cu")\n' % name,
                  '\t(descr "%s")\n\t(attr %s)\n' % (descr, attr)]
        for what, txt, at, lay in (("Reference", "REF**", ref_at, "F.SilkS"), ("Value", name, val_at, "F.Fab")):
            self.s.append('\t(property "%s" "%s" (at %g %g 0) (layer "%s") (uuid "%s") (effects (font (size 0.8 0.8) '
                          '(thickness 0.12))))\n' % (what, txt, at[0], at[1], lay, self.u()))

    def u(self):
        self.n += 1
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "DroneSAR/%s/%d" % (self.name, self.n)))

    def pad(self, num, x, y, w, h, layers='"F.Cu" "F.Paste" "F.Mask"', shape="rect", extra=""):
        self.s.append('\t(pad "%s" smd %s (at %.4f %.4f) (size %.4f %.4f) (layers %s)%s (uuid "%s"))\n'
                      % (num, shape, x, y, w, h, layers, extra, self.u()))

    def via(self, num, x, y, d=0.45, drill=0.25):
        self.s.append('\t(pad "%s" thru_hole circle (at %.4f %.4f) (size %g %g) (drill %g) (layers "*.Cu") '
                      '(zone_connect 2) (uuid "%s"))\n' % (num, x, y, d, d, drill, self.u()))

    def line(self, x0, y0, x1, y1, layer, w=0.1):
        self.s.append('\t(fp_line (start %.4f %.4f) (end %.4f %.4f) (stroke (width %.3f) (type solid)) (layer "%s") '
                      '(uuid "%s"))\n' % (x0, y0, x1, y1, w, layer, self.u()))

    def rect(self, x0, y0, x1, y1, layer, w=0.05):
        for a in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            self.line(*a, layer, w)

    def dot(self, x, y, r, layer="F.SilkS"):
        self.s.append('\t(fp_circle (center %g %g) (end %g %g) (stroke (width 0.1) (type solid)) (fill solid) (layer "%s") '
                      '(uuid "%s"))\n' % (x, y, x + r, y, layer, self.u()))

    def save(self):
        self.s.append(")\n")
        open(os.path.join(OUT, self.name + ".kicad_mod"), "w").write("".join(self.s))
        print("  ", self.name)


def qpl9503():
    """Pins 1 to 4 down the left side, 5 to 8 up the right. The maker draws three 0.25 mm vias, 0.64 apart, in the paddle."""
    f = FP("Qorvo_DFN-8-1EP_2x2mm_P0.5mm_QPL9503", "Qorvo QPL9503, 2 x 2 mm DFN-8, the maker's land: data sheet page 6", (0, -1.9), (0, 1.9))
    for k in range(4):
        y = -0.75 + 0.5 * k
        f.pad(str(k + 1), -0.885, y, 0.67, 0.30, extra=MASK)
        f.pad(str(8 - k), 0.885, y, 0.67, 0.30, extra=MASK)
    f.pad("9", 0, 0, 0.70, 1.60, '"F.Cu" "F.Mask"', extra=MASK + " (zone_connect 2)")
    for y in (-0.4, 0.4):
        f.pad("", 0, y, 0.58, 0.62, '"F.Paste"')
    for y in (-0.64 + 0.11, 0, 0.64 - 0.11):              # drawn in 0.11: a 0.45 mm via's land then stays on the paddle
        f.via("9", 0, y)
    f.rect(-1, -1, 1, 1, "F.Fab", 0.1)
    f.rect(-1.47, -1.25, 1.47, 1.25, "F.CrtYd")
    f.dot(-1.1, -1.22, 0.1)
    f.save()


def qpa9501():
    """Pins anticlockwise from the left side's top, five to a side. 25 vias at 0.508 mm: they carry about 3.5 W of heat."""
    f = FP("Qorvo_QFN-20-1EP_4x4mm_P0.5mm_QPA9501", "Qorvo QPA9501, 4 x 4 mm QFN-20, the maker's land: data sheet page 7", (0, -3.1), (0, 3.1))
    for k in range(5):
        a = -1.0 + 0.5 * k
        f.pad(str(1 + k), -1.85, a, 0.70, 0.25, extra=MASK)
        f.pad(str(6 + k), a, 1.85, 0.25, 0.70, extra=MASK)
        f.pad(str(11 + k), 1.85, -a, 0.70, 0.25, extra=MASK)
        f.pad(str(16 + k), -a, -1.85, 0.25, 0.70, extra=MASK)
    f.pad("21", 0, 0, 2.70, 2.70, '"F.Cu"', extra=" (zone_connect 2)")
    f.pad("", 0, 0, 2.50, 2.50, '"F.Mask"')
    for x in (-0.6, 0.6):
        for y in (-0.6, 0.6):
            f.pad("", x, y, 1.0, 1.0, '"F.Paste"')
    for i in range(-2, 3):
        for j in range(-2, 3):
            f.via("21", 0.508 * i, 0.508 * j)
    f.rect(-2, -2, 2, 2, "F.Fab", 0.1)
    f.rect(-2.45, -2.45, 2.45, 2.45, "F.CrtYd")
    f.dot(-2.6, -1.0, 0.12)
    f.save()


def sky13351():
    """Pin 2 runs into the paddle, a bar 0.15 wide and 1.3 long: one custom pad."""
    f = FP("Skyworks_MLPD-6_1x1mm_P0.35mm", "Skyworks SKY13351-378LF, 1 x 1 mm MLPD-6, the maker's land: data sheet figure 12", (0, -1.4), (0, 1.4))
    for n, x, y in (("1", -1, -1), ("3", -1, 1), ("4", 1, 1), ("5", 1, 0), ("6", 1, -1)):
        f.pad(n, 0.485 * x, 0.35 * y, 0.33, 0.15, extra=MASK)
    pts = [(-0.65, -0.075), (-0.21, -0.075), (-0.075, -0.21), (-0.075, -0.65), (0.075, -0.65), (0.075, -0.28), (0.13, -0.20)]
    pts += [(x, -y) for x, y in reversed(pts)]
    poly = " ".join("(xy %.4f %.4f)" % (x, y) for x, y in pts)
    f.s.append('\t(pad "2" smd custom (at 0 0) (size 0.14 0.14) (layers "F.Cu" "F.Paste" "F.Mask")%s (zone_connect 2) '
               '(options (clearance outline) (anchor rect)) (primitives (gr_poly (pts %s) (width 0) (fill yes))) (uuid "%s"))\n' % (MASK, poly, f.u()))
    f.rect(-0.5, -0.5, 0.5, 0.5, "F.Fab", 0.05)
    f.rect(-0.8, -0.8, 0.8, 0.8, "F.CrtYd")
    f.dot(-0.75, -0.62, 0.08)
    f.save()


def dea165538():
    f = FP("TDK_DEA165538BT-2263A1", "TDK DEA165538BT-2263A1-H band-pass filter, 1.6 x 0.8 mm, the maker's land: data sheet page 5", (0, -1.3), (0, 1.3))
    f.pad("1", -0.555, 0, 0.25, 0.55, extra=MASK)
    f.pad("2", 0, 0, 0.40, 0.60, extra=MASK + " (zone_connect 2)")
    f.pad("3", 0.555, 0, 0.25, 0.55, extra=MASK)
    f.rect(-0.8, -0.4, 0.8, 0.4, "F.Fab", 0.05)
    f.rect(-1.0, -0.6, 1.0, 0.6, "F.CrtYd")
    f.dot(-1.0, -0.65, 0.08)                             # the ends differ on the maker's drawing: pin 1 is marked
    f.save()


def fv1206():
    """In and out at the ends (1, 3), ground on the long sides (2 below, 4 above), a 0.3 mm via in each ground land."""
    f = FP("MiniCircuits_FV1206", "Mini-Circuits FV1206 (LFCN), 3.2 x 1.6 mm, the maker's land: LFCN-6000+ data sheet rev N", (0, -2.4), (0, 2.4))
    for n, x in (("1", -1.625), ("3", 1.625)):
        f.pad(n, x, 0, 1.04, 1.80)
    for n, y in (("2", 0.9275), ("4", -0.9275)):
        f.pad(n, 0, y, 0.61, 1.245, extra=" (zone_connect 2)")
        f.via(n, 0, 1.105 * (1 if y > 0 else -1), 0.5, 0.3)
    f.rect(-1.6, -0.8, 1.6, 0.8, "F.Fab", 0.1)
    f.rect(-2.4, -1.8, 2.4, 1.8, "F.CrtYd")
    f.dot(-2.5, -1.1, 0.12)
    f.save()


def mmcx():
    """Centre pin 0.70 to 0.75 in a 1.0 hole, legs 0.5 square in 0.84 holes at the corners of a 2.54 square."""
    f = FP("MMCX_Vertical_THT_4Legs", "MMCX jack, vertical, four legs: DreamLNK DL-MMCX-KE-180 drawing, BAT Wireless BWMMCX-KE", (0, -2.8), (0, 2.8),
           attr="through_hole")

    def hole(n, x, y, d, drill, shape="circle"):
        f.s.append('\t(pad "%s" thru_hole %s (at %g %g) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask") (uuid "%s"))\n' % (n, shape, x, y, d, d, drill, f.u()))
    hole("1", 0, 0, 1.5, 1.0)
    for x in (-1.27, 1.27):
        for y in (-1.27, 1.27):
            hole("2", x, y, 1.3, 0.84)
    f.rect(-1.8, -1.8, 1.8, 1.8, "F.Fab", 0.1)
    for lay in ("F.CrtYd",):
        f.rect(-2.2, -2.2, 2.2, 2.2, lay)
    f.save()


def frame(kind, size):
    import re
    sys.path.insert(0, BI.TOOLS)
    import kienv
    src = os.path.join(kienv.share(), "footprints", "RF_Shielding.pretty", "Laird_Technologies_%s_%s.kicad_mod" % (kind, size))
    t = open(src, encoding="utf-8").read()
    name = "Laird_%s_%s" % (kind, size)
    t = t.replace('(footprint "Laird_Technologies_%s_%s"' % (kind, size), '(footprint "%s"' % name).replace(' "F.Paste"', "")
    t = re.sub(r"\n\t\(fp_(?:line|rect)\n(?:(?!\n\t\)).)*?\(layer \"F\.(?:SilkS|CrtYd)\"\).*?\n\t\)", "", t, flags=re.S)
    assert "CrtYd" not in t and "Paste" not in t and t.count('(pad "1"') >= 20, kind
    open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf-8").write(t)
    print("  ", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    frame("BMI-S-203-F", "26.21x26.21mm")
    frame("BMI-S-205-F", "38.10x25.40mm")
    for make in (qpl9503, qpa9501, sky13351, dea165538, fv1206, mmcx):
        make()


if __name__ == "__main__":
    main()
