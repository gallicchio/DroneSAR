#!/usr/bin/env python3
"""Part types of the digitizer, DroneSAR-D: every part, its pins as its data sheet gives them, its JLCPCB code.

The rules that judge them are the head's (head/gen/model.py) and so are the parts both boards use (head/gen/lib.py). Three parts come from
transcriptions checked for another of Jason's boards (gen/parts/*.json); the Ethernet, USB and memory chips' pins are those of ECP5-2ADC-2DAC,
where they work, with its list of faults (bringup/REVB.md) applied. The rest are typed here from the data sheets in docs/DATASHEETS.md.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import lib as H                                                         # noqa: E402
from model import (PartType, Pin, Level, two_pin, PWR, GND, IN, OUT, IO, OD, PAS, ANA, NC, LVDS_OUT, LVDS_IN)       # noqa: E402

LIB = "DroneSAR-D"
R, C, L = H.R, H.C, H.L
_codes = os.path.join(HERE, "passive_codes.json")
if os.path.exists(_codes):
    H.CODES.update(json.load(open(_codes)))

L33I = dict(vih=Level(v=2.0), vil=Level(v=0.8))                         # ECP5 LVCMOS33 (data sheet table 3.12)
L33O = dict(voh=Level(below=0.4), vol=Level(v=0.4))
L18I = dict(vih=Level(frac=0.65), vil=Level(frac=0.35))                 # LVCMOS18
L18O = dict(voh=Level(below=0.45), vol=Level(v=0.45))


def from_json(key, ep, footprint=None):
    keep, H.HERE = H.HERE, HERE
    try:
        return H.from_json(key, ep, footprint)
    finally:
        H.HERE = keep


# ---- the FPGA --------------------------------------------------------------------------------------------------------
# mpn -> how far it is: parts that JLCPCB's shelf does not have and that are taken from Jason's own library there ("My parts lib"). The release does not stop on them and says so in its notes;
# tools/consign.py prints it. When JLCPCB confirms, write "bought"; if it refuses, the git tag digitizer-25F is the board with the smaller FPGA, all of it on the shelf
AHEAD = {"LFE5U-45F-7BG256I": "5 pre-ordered on 2026-12-31, not confirmed yet; two boards take 2. ECP5-2ADC-2DAC takes 2 more; the fifth is the spare of both",
         "CDCLVD1204RGTR": "2 bought from the shelf on 2026-12-31; two boards take 2, no spare. The other 3 there are CostasLink-FMC's"}


def balls():
    """Lattice's pinout table of the LFE5U-45F (FPGA-SC-02034 3.0), its 256-ball column. lfe5u25_bg256.csv is the 25F's (FPGA-SC-02033), which the board had until 2026-12-31."""
    return list(csv.DictReader(open(os.path.join(HERE, "tables", "lfe5u45_bg256.csv"))))


def ecp5(use, volts):
    """The FPGA as this board uses it. `use`: signal -> (ball, direction in, out, io, od or lvds); `volts`: bank -> "3.3" or "1.8".
    A pin's supply is its bank's. Until the FPGA is configured every output floats. Banks 0 and 1 may be driven while the chip has no
    supply (Lattice's FPGA-TN-02032, 4.6: the top side is fully hot socketable); the sides and bank 8 may not, beyond their clamps."""
    at = {ball: (sig, d) for sig, (ball, d) in use.items()}
    kinds = {"in": IN, "out": OUT, "io": IO, "od": OD, "lvds": LVDS_IN}
    pins = []
    for b in balls():
        n, name, bank = b["ball"], b["name"], b["bank"]
        if name in ("GND", "VSS") or name.startswith("VSS"):
            pins.append(Pin(n, "GND", GND))
        elif name.startswith("VCC"):
            pins.append(Pin(n, name, PWR))
        elif name in ("TCK", "TMS", "TDI"):
            pins.append(Pin(n, name, IN, "VCCIO8", above_rail=0.5, **L33I))
        elif name == "TDO":
            pins.append(Pin(n, name, OUT, "VCCIO8", **L33O))
        elif name in ("PROGRAMN",):
            pins.append(Pin(n, name, IN, "VCCIO8", above_rail=0.5, **L33I))
        elif name in ("INITN", "DONE"):
            pins.append(Pin(n, name, OD, "VCCIO8"))
        elif name.startswith("CFG"):
            pins.append(Pin(n, name, ANA))
        elif name.startswith("CCLK"):
            pins.append(Pin(n, "CCLK", OUT, "VCCIO8", **L33O))
        elif n in at:
            sig, d = at[n]
            v18 = volts[bank] == "1.8"
            spec = {}
            if d in ("in", "io"):
                spec.update(L18I if v18 else L33I)
            if d in ("out", "io"):
                spec.update(L18O if v18 else L33O)
            if d in ("in", "io", "lvds"):
                spec.update(dict(abs_v=3.63, above_rail=1e9) if bank in "01" else dict(above_rail=0.5))
            pins.append(Pin(n, sig, kinds[d], "VCCIO" + bank, hiz=True, **spec))
        else:
            pins.append(Pin(n, name, NC))
    io = {"VCCIO" + k: dict(vmin=3.135 if v == "3.3" else 1.71, vmax=3.465 if v == "3.3" else 1.89, absmax=3.63, cite="ECP5 data sheet, table 3.11")
          for k, v in volts.items()}
    return PartType("LFE5U-45F", pins, mpn="LFE5U-45F-7BG256I", lcsc="C1550826",
                    footprint="DroneSAR-D:BGA-256_14.0x14.0mm_Layout16x16_P0.8mm_Ball0.45mm_Pad0.32mm_NSMD",   # KiCad's with less mask opened: footprints_d.py
                    supplies=dict(io, VCC=dict(vmin=1.045, vmax=1.155, absmax=1.32, cite="ECP5 data sheet, table 3.2"),
                                  VCCAUX=dict(vmin=2.375, vmax=2.625, absmax=2.75, cite="ECP5 data sheet, table 3.2")),
                    current={"VCC": 440.0, "VCCAUX": 30.0, "VCCIO2": 30.0, "VCCIO7": 10.0}, provisional=False,
                    cite="Lattice FPGA-SC-02034 (pins), FPGA-DS-02012 (levels), FPGA-TN-02032 (banks); currents estimated", desc="FPGA, 44k LUT")


def flash():
    pins = [Pin(1, "CS", IN, "VCC", above_rail=0.4, **H.CMOS_IN), Pin(2, "IO1", IO, "VCC", above_rail=0.4, **H.CMOS_IN, **H_OUT),
            Pin(3, "IO2", ANA), Pin(4, "GND", GND), Pin(5, "IO0", IN, "VCC", above_rail=0.4, **H.CMOS_IN),
            Pin(6, "CLK", IN, "VCC", above_rail=0.4, **H.CMOS_IN), Pin(7, "IO3", ANA), Pin(8, "VCC", PWR)]
    return PartType("W25Q128JVS", pins, mpn="W25Q128JVSIQ", lcsc="C97521", footprint="Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
                    supplies={"VCC": dict(vmin=3.0, vmax=3.6, absmax=4.6, cite="w25q128jvsiq 9.1, 9.2")}, current={"VCC": 5.0}, provisional=False,
                    cite="w25q128jvsiq_C97521.pdf, SOIC 208 mil", desc="configuration memory, 128 Mbit")


H_OUT = dict(voh=Level(below=0.2), vol=Level(v=0.2))


def xo25():
    pins = [Pin(1, "EN", ANA), Pin(2, "GND", GND), Pin(3, "OUT", OUT, "VDD", voh=Level(frac=0.9), vol=Level(frac=0.1)), Pin(4, "VDD", PWR)]
    return PartType("25 MHz", pins, mpn="CO32H4-25.000-33JDTSN", lcsc="C2925590", footprint="Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
                    supplies={"VDD": dict(vmin=2.97, vmax=3.63, absmax=4.0, cite="CO32H4 sheet: the 3.3 V version, no tolerance printed: ASSUMED 10 %")},
                    current={"VDD": 8.0}, prefix="Y", provisional=False, cite="co32h4_C2925590.pdf (one page; DroneChirp-ECP5's transcription)", desc="oscillator")


def crystal(mhz):
    """Four pads: 1 and 3 the crystal, 2 and 4 its case."""
    code, mpn = {"25": ("C9006", "X322525MOB4SI"), "12": ("C9002", "X322512MSB4SI")}[mhz]
    return PartType(mhz + " MHz crystal", [Pin(1, "X1", PAS), Pin(2, "GND", GND), Pin(3, "X2", PAS), Pin(4, "GND", GND)], mpn=mpn, lcsc=code,
                    footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", prefix="Y", provisional=False, cite="YXC drawing (ECP5-2ADC-2DAC)", desc="crystal")


# ---- the signal path -------------------------------------------------------------------------------------------------
def ths4521():
    pins = [Pin(1, "VIN-", ANA), Pin(2, "VOCM", ANA), Pin(3, "VS+", PWR), Pin(4, "VOUT+", ANA), Pin(5, "VOUT-", ANA), Pin(6, "VS-", GND),
            Pin(7, "PD", IN, "VS+", vih=Level(v=2.1), vil=Level(v=0.7), above_rail=0.3), Pin(8, "VIN+", ANA)]
    return PartType("THS4521", pins, mpn="THS4521IDGKR", lcsc="C170157", footprint="Package_SO:VSSOP-8_3x3mm_P0.65mm",
                    supplies={"VS+": dict(vmin=2.5, vmax=5.5, absmax=5.5, cite="ths4521 7.3, 7.5: 2.5 to 5.5 V")}, current={"VS+": 1.0},
                    provisional=False, cite="ths4521_C170157.pdf section 6 (DGK), 7.5 (3.3 V)", desc="differential amplifier, 1 mA, 4.6 nV/rtHz")


def ad9251():
    return from_json("ad9251", "65", LIB + ":ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17")


def cdclvd1204():
    return from_json("cdclvd1204", "17")


# ---- supplies --------------------------------------------------------------------------------------------------------
def xt60():
    return PartType("XT60", [Pin(1, "MINUS", GND), Pin(2, "PLUS", PAS)], mpn="XT60PW-M", lcsc="C98732",
                    footprint=LIB + ":XT60PW-M_Amass2025", prefix="J", provisional=False,
                    cite="xt60pw-m_C98732.pdf (a drawing); pad 1 is minus, the side with the cut-off corners: gen/footprints_d.py", desc="battery")


def fuse():
    p = two_pin("F", "5A 63V", lcsc="C1972666")
    p.mpn, p.footprint = "0440005.WRA", "Fuse:Fuse_1206_3216Metric"
    return p


def small_fuse():
    """50 mA held, 150 mA trips, 60 V, 40 A at most, 1.5 to 20 ohm: it heats, opens, and comes back when it is cold."""
    p = two_pin("F", "50mA 60V PTC", lcsc="C960019")
    p.mpn, p.footprint = "BSMD0805-005-60V", "Fuse:Fuse_0805_2012Metric"
    return p


def diode(kind):
    lcsc, mpn, fp = {"SMDJ26A": ("C406217", "SMDJ26A", "Diode_SMD:D_SMC"), "B560C": ("C85100", "B560C-13-F", "Diode_SMD:D_SMC"),
                     "BZT52C12": ("C173429", "BZT52C12", "Diode_SMD:D_SOD-123"), "B5819W": ("C8598", "B5819W SL", "Diode_SMD:D_SOD-123")}[kind]
    return PartType(kind, [Pin(1, "K", PAS), Pin(2, "A", PAS)], mpn=mpn, lcsc=lcsc, footprint=fp, prefix="D", provisional=False, cite="the listing; pad 1 the cathode",
                    desc="diode")


def sqd50p06():
    """P-channel, 60 V. Drain to the battery and source to the board: its own diode conducts first and the channel then takes over; reversed, both block.
    Its diode takes the whole surge when a battery is plugged in, since the channel is still off then: 70 to 270 A for 5 to 25 us (computed, sim/plug_in.py).
    This one stands 200 A in pulses; the AOD409 that stood here until 2026-12-26 (C36220, the same package and pins, $0.65 less) 60."""
    return PartType("SQD50P06-15L", [Pin(1, "G", ANA), Pin(2, "D", PAS), Pin(3, "S", PAS)], mpn="SQD50P06-15L_GE3", lcsc="C3281500",
                    footprint="Package_TO_SOT_SMD:TO-252-2", prefix="Q", provisional=False, cite="sqd50p06-15l_C3281500.pdf: TO-252, 1 gate, 2 the tab, 3 source", desc="P-FET")


def tps54560():
    pins = [Pin(1, "BOOT", ANA), Pin(2, "VIN", PWR), Pin(3, "EN", ANA), Pin(4, "RT/CLK", ANA), Pin(5, "FB", ANA), Pin(6, "COMP", ANA), Pin(7, "GND", GND),
            Pin(8, "SW", ANA), Pin(9, "EP", GND)]
    return PartType("TPS54560", pins, mpn="TPS54560BDDAR", lcsc="C1850354", footprint="Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm",
                    supplies={"VIN": dict(vmin=4.5, vmax=60.0, absmax=65.0, cite="tps54560 7.1, 7.3")}, current={"VIN": 0.2}, provisional=False,
                    cite="tps54560_C31966.pdf section 6", desc="60 V 5 A buck, takes a clock")


def tps62913():
    pins = [Pin(1, "EN/SYNC", ANA), Pin(2, "SW", ANA), Pin(3, "VO", ANA), Pin(4, "PGND", GND), Pin(5, "PG", OD, "VIN"), Pin(6, "VIN", PWR),
            Pin(7, "PSNS", GND), Pin(8, "NR/SS", ANA), Pin(9, "FB", ANA), Pin(10, "S-CONF", ANA)]
    return PartType("TPS62913", pins, mpn="TPS62913RPUR", lcsc="C5189914", footprint="Package_DFN_QFN:Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm",
                    supplies={"VIN": dict(vmin=3.0, vmax=17.0, absmax=18.0, cite="tps62913 6.1, 6.3")}, current={"VIN": 5.0}, provisional=False,
                    cite="tps62913_C5189914.pdf section 5", desc="3 A low-noise buck, takes a clock")


def tps259470():
    return from_json("tps259470", "", LIB + ":Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm")


def tps7a2018():
    pins = [Pin(1, "IN", PWR), Pin(2, "GND", GND), Pin(3, "EN", IN, "IN", vih=Level(v=0.9), vil=Level(v=0.3), above_rail=0.3), Pin(4, "NC", NC), Pin(5, "OUT", PWR)]
    return PartType("TPS7A2018", pins, mpn="TPS7A2018PDBVR", lcsc="C963430", footprint="Package_TO_SOT_SMD:SOT-23-5",
                    supplies={"IN": dict(vmin=1.6, vmax=6.0, absmax=6.5, cite="tps7a20 6.1, 6.3"), "OUT": dict(vmin=0.8, vmax=5.5, absmax=6.5, cite="tps7a20 6.1")},
                    current={"IN": 0.01}, provisional=False, cite="tps7a2018_C963430.pdf section 5, DBV", desc="300 mA regulator, 7 uV, 1.8 V")


def lp5907_25():
    pins = [Pin(1, "IN", PWR), Pin(2, "GND", GND), Pin(3, "EN", IN, "IN", vih=Level(v=1.2), vil=Level(v=0.4), above_rail=0.3), Pin(4, "NC", NC), Pin(5, "OUT", PWR)]
    return PartType("LP5907-2.5", pins, mpn="LP5907MFX-2.5/NOPB", lcsc="C165132", footprint="Package_TO_SOT_SMD:SOT-23-5",
                    supplies={"IN": dict(vmin=2.2, vmax=5.5, absmax=6.0, cite="lp5907 6.3"), "OUT": dict(vmin=1.2, vmax=4.5, absmax=6.0, cite="lp5907 6.1")},
                    current={"IN": 0.02}, provisional=False, cite="lp5907_C182423.pdf section 5, DBV", desc="250 mA regulator, 6.5 uV, 2.5 V")


def coil(value, mpn, lcsc, footprint):
    p = two_pin("L", value, lcsc=lcsc)
    p.mpn, p.footprint = mpn, footprint
    return p


def bead(kind):
    """The 6 A bead is in its automotive grade: the plain BLM31KN121SN1L (C337884) went from 11,605 free on 2026-12-26 to 1,456 fewer than none on 2026-12-28. Murata's sheets give both
    the same ratings (120 ohm, 6 A at 85 C, 4 A at 125, 9 mohm at most) and the same body; JLCPCB's listing says 20 mohm, which is wrong."""
    lcsc, mpn, fp = {"120R 6A": ("C710515", "BLM31KN121SH1L", "Inductor_SMD:L_1206_3216Metric"),
                     "220R 2A": ("C85840", "BLM21PG221SN1D", "Inductor_SMD:L_0805_2012Metric"),
                     "600R": ("C85833", "BLM18KG601SN1D", "Inductor_SMD:L_0603_1608Metric")}[kind]
    p = two_pin("FB", kind, lcsc=lcsc)
    p.mpn, p.footprint = mpn, fp
    return p


def shunt(value, mpn, lcsc):
    p = two_pin("R", value, lcsc=lcsc)
    p.mpn, p.footprint = mpn, "Resistor_SMD:R_1206_3216Metric"
    return p


def polar(value, mpn, lcsc, footprint):
    """An electrolytic capacitor. Pad 1 is plus."""
    return PartType(value, [Pin(1, "PLUS", PAS), Pin(2, "MINUS", PAS)], mpn=mpn, lcsc=lcsc, footprint=footprint, prefix="C", provisional=False, cite="the listing",
                    desc="electrolytic")


# ---- Ethernet and USB --------------------------------------------------------------------------------------------------
def rtl8211f():
    i = dict(vih=Level(v=2.0), vil=Level(v=0.8), above_rail=0.3)
    o = dict(voh=Level(v=2.4), vol=Level(v=0.4))
    pins = [Pin(n, "MDI%d%s" % (k, s), ANA) for k, (p, m) in enumerate(((1, 2), (4, 5), (6, 7), (9, 10))) for n, s in ((p, "+"), (m, "-"))]
    pins += [Pin(n, "AVDD10", PWR) for n in (3, 8, 38)] + [Pin(21, "DVDD10", PWR)] + [Pin(n, "AVDD33", PWR) for n in (11, 40)]
    pins += [Pin(28, "DVDD_RG", PWR), Pin(29, "DVDD33", PWR), Pin(41, "EP", GND), Pin(12, "PHYRSTB", IN, "DVDD33", **i), Pin(13, "MDC", IN, "DVDD33", **i),
             Pin(14, "MDIO", OD, "DVDD33")]
    pins += [Pin(n, s, IN, "DVDD_RG", **i) for n, s in ((15, "TXD3"), (16, "TXD2"), (17, "TXD1"), (18, "TXD0"), (19, "TXCTL"), (20, "TXC"))]
    pins += [Pin(n, s, OUT, "DVDD_RG", **o) for n, s in ((22, "RXD3"), (23, "RXD2"), (24, "RXD1"), (25, "RXD0"), (26, "RXCTL"), (27, "RXC"))]
    pins += [Pin(30, "REG_OUT", ANA), Pin(31, "INTB", OD, "DVDD33"), Pin(32, "LED0", ANA), Pin(33, "LED1", ANA), Pin(34, "LED2", ANA), Pin(35, "CLKOUT", NC),
             Pin(36, "XTAL_IN", ANA), Pin(37, "XTAL_OUT", ANA), Pin(39, "RSET", ANA)]
    v33, v10 = dict(vmin=2.97, vmax=3.63, absmax=3.7, cite="rtl8211f 10.2"), dict(vmin=0.95, vmax=1.05, absmax=1.2, cite="rtl8211f 10.2")
    return PartType("RTL8211F", sorted(pins, key=lambda p: int(p.num)), mpn="RTL8211F-CG", lcsc="C187932",
                    footprint="Package_DFN_QFN:QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm",
                    supplies={"AVDD33": v33, "DVDD33": v33, "DVDD_RG": v33, "AVDD10": v10, "DVDD10": v10}, current={"DVDD33": 150.0}, provisional=False,
                    cite="rtl8211f-cg_C187932.pdf (ECP5-2ADC-2DAC, where it works); current estimated", desc="gigabit Ethernet transceiver")


def magjack():
    names = {1: "TCT", 2: "MDI0+", 3: "MDI0-", 4: "MDI1+", 5: "MDI2+", 6: "MDI2-", 7: "MDI1-", 8: "MDI3+", 9: "MDI3-", 10: "BS", 11: "LEDG_A", 12: "LEDG_K",
             13: "LEDY_K", 14: "LEDY_A"}
    return PartType("HR911130A", [Pin(n, s, PAS) for n, s in names.items()] + [Pin("SH", "SHIELD", GND)], mpn="HR911130A", lcsc="C54408",
                    footprint=LIB + ":RJ45_Hanrun_HR911130A", prefix="J", provisional=False,
                    cite="hr911130a_C54408.pdf (a drawing): read for DroneChirp-ECP5", desc="Ethernet jack with its transformers")


def ft2232h():
    """VPHY and VPLL are 3.3 V pins (REVB row 12: 1.8 V there kept rev A of ECP5-2ADC-2DAC from ever attaching), pin 7 is DM and pin 8 DP (row 13)."""
    i = dict(vih=Level(v=2.0), vil=Level(v=0.8), abs_v=5.8, above_rail=1e9)
    o = dict(voh=Level(v=2.4), vol=Level(v=0.4))
    io = {16: ("TCK", OUT), 17: ("TDI", OUT), 18: ("TDO", IN), 19: ("TMS", OUT), 38: ("TXD", OUT), 39: ("RXD", IN), 40: ("RTS", OUT)}
    pins = [Pin(n, "GND", GND) for n in (1, 5, 10, 11, 15, 25, 35, 47, 51)] + [Pin(n, "VCORE", PWR) for n in (12, 37, 64)]
    pins += [Pin(n, "VCCIO", PWR) for n in (20, 31, 42, 56)] + [Pin(4, "VPHY", PWR), Pin(9, "VPLL", PWR), Pin(50, "VREGIN", PWR), Pin(49, "VREGOUT", ANA)]
    pins += [Pin(2, "OSCI", ANA), Pin(3, "OSCO", ANA), Pin(6, "REF", ANA), Pin(7, "DM", ANA), Pin(8, "DP", ANA), Pin(13, "TEST", ANA), Pin(14, "RESET", ANA)]             # 14: 5 V tolerant, as every input of the chip
    pins += [Pin(61, "EEDATA", ANA), Pin(62, "EECLK", ANA), Pin(63, "EECS", ANA)]
    pins += [Pin(n, s, k, "VCCIO", **(i if k == IN else o)) for n, (s, k) in io.items()]
    had = {int(p.num) for p in pins}
    pins += [Pin(n, "NC", NC) for n in range(1, 65) if n not in had]
    v33 = dict(vmin=3.0, vmax=3.6, absmax=4.6, cite="ds_ft2232h table 5.4: VPHY, VPLL, VREGIN 3.0 to 3.6 V")
    return PartType("FT2232HL", sorted(pins, key=lambda p: int(p.num)), mpn="FT2232HL-REEL", lcsc="C27882", footprint="Package_QFP:LQFP-64_10x10mm_P0.5mm",
                    supplies={"VCORE": dict(vmin=1.62, vmax=1.98, absmax=2.0, cite="ds_ft2232h table 5.2"), "VCCIO": dict(vmin=2.97, vmax=3.63, absmax=4.6, cite="same"),
                              "VPHY": v33, "VPLL": v33, "VREGIN": v33},
                    current={"VREGIN": 60.0}, provisional=False, cite="ds_ft2232h.pdf 3.3, 5.2, 5.4", desc="USB to JTAG and serial")


def usb_c():
    pins = [Pin(n, "GND", GND) for n in ("A1", "A12", "B1", "B12")] + [Pin(n, "VBUS", PAS) for n in ("A4", "A9", "B4", "B9")]
    pins += [Pin("A5", "CC1", PAS), Pin("B5", "CC2", PAS), Pin("A6", "D+", PAS), Pin("B6", "D+", PAS), Pin("A7", "D-", PAS), Pin("B7", "D-", PAS),
             Pin("A8", "SBU1", NC), Pin("B8", "SBU2", NC), Pin("SH", "SHIELD", GND)]
    return PartType("USB-C", pins, mpn="USB4105-GF-A-060", lcsc="C3025063", footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
                    prefix="J", provisional=False, cite="usb4105_C5184243.pdf (ECP5-2ADC-2DAC): one drawing, the -060 with stakes of 0.60 mm where the -120 has 1.20; that one could not be ordered on 2026-12-25", desc="USB for programming; it does not power the board")


def usblc6():
    return PartType("USBLC6-2SC6", [Pin(1, "A1", PAS), Pin(2, "GND", GND), Pin(3, "B1", PAS), Pin(4, "B2", PAS), Pin(5, "VBUS", PAS), Pin(6, "A2", PAS)],
                    mpn="USBLC6-2SC6", lcsc="C2827654", footprint="Package_TO_SOT_SMD:SOT-23-6", prefix="D", provisional=False,
                    cite="usblc6 figure 1: 1 and 6 one line, 3 and 4 the other", desc="USB protection")


def eeprom93():
    return PartType("93LC56B", [Pin(1, "DO", ANA), Pin(2, "VSS", GND), Pin(3, "DI", ANA), Pin(4, "CLK", ANA), Pin(5, "CS", ANA), Pin(6, "VCC", PWR)],
                    mpn="93LC56BT-I/OT", lcsc="C190271", footprint="Package_TO_SOT_SMD:SOT-23-6",
                    supplies={"VCC": dict(vmin=2.5, vmax=5.5, absmax=7.0, cite="93lc56b table 1-1")}, current={"VCC": 0.1}, provisional=False,
                    cite="93lc56bt_C190271.pdf", desc="the USB chip's settings")


# ---- sensors and the rest ------------------------------------------------------------------------------------------------
def ism330():
    i = dict(vih=Level(frac=0.7), vil=Level(frac=0.3), above_rail=0.3)
    o = dict(voh=Level(below=0.2), vol=Level(v=0.2))
    pins = [Pin(1, "SDO", OUT, "VDDIO", **o), Pin(2, "SDX", ANA), Pin(3, "SCX", ANA), Pin(4, "INT1", OUT, "VDDIO", **o), Pin(5, "VDDIO", PWR), Pin(6, "GND", GND),
            Pin(7, "GND", GND), Pin(8, "VDD", PWR), Pin(9, "INT2", OUT, "VDDIO", **o), Pin(10, "OCS", NC), Pin(11, "SDOX", NC), Pin(12, "CS", IN, "VDDIO", **i),
            Pin(13, "SCK", IN, "VDDIO", **i), Pin(14, "SDI", IN, "VDDIO", **i)]
    return PartType("ISM330DHCX", pins, mpn="ISM330DHCXTR", lcsc="C2655101", footprint="Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
                    supplies={"VDD": dict(vmin=1.71, vmax=3.6, absmax=4.8, cite="ism330dhcx table 4"), "VDDIO": dict(vmin=1.62, vmax=3.6, absmax=4.8, cite="same")},
                    current={"VDD": 1.5}, provisional=False, cite="ism330dhcx_C2655101.pdf table 1, mode 1", desc="accelerometer and gyroscope")


def ina237():
    """The battery's voltage and current. Its sense pins and VBUS stand 85 V, whatever its supply. Until 2026-12-29 this was an INA226, which breaks at 40, 2 V under what D1 may let through: the same ten pins on
    the same land, other registers (firmware/dronesar_rec/digitizer.py)."""
    pins = [Pin(1, "A1", ANA), Pin(2, "A0", ANA), Pin(3, "ALERT", NC), Pin(4, "SDA", OD, "VS"),
            Pin(5, "SCL", IN, "VS", vih=Level(v=1.2), vil=Level(v=0.4), abs_v=6.0), Pin(6, "VS", PWR), Pin(7, "GND", GND),
            Pin(8, "VBUS", ANA), Pin(9, "IN-", ANA), Pin(10, "IN+", ANA)]
    return PartType("INA237", pins, mpn="INA237AIDGSR", lcsc="C2864837", footprint="Package_SO:MSOP-10_3x3mm_P0.5mm",
                    supplies={"VS": dict(vmin=2.7, vmax=5.5, absmax=6.0, cite="ina237 6.1, 6.3")}, current={"VS": 0.75}, provisional=False,
                    cite="ina237_C2864837.pdf tables 5-1, 6.1, 6.5", desc="current and voltage monitor, 85 V")


def lvc1g17():
    return H.lvc1g17()


def gh6(name, pins):
    """JST GH, six ways: the connector of autopilots."""
    return PartType(name, [Pin(n, s, k, **kw) for n, s, k, kw in pins] + [Pin("MP", "MP", GND)], mpn="SM06B-GHS-TB(LF)(SN)", lcsc="C133065",
                    footprint="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", prefix="J", provisional=False, cite="JST GH drawing", desc=name)


def head_socket():
    """The head's 40 pins from the other side: the same numbers and names (head/gen/lib.py's own table), each direction turned round."""
    head = H.header()
    pins = []
    for p in head.pins:
        if p.name in H.FROM_DIGITIZER:                                   # behind 330 ohm on the head: its inputs as docs/HEAD_INTERFACE.md gives them
            pins.append(Pin(p.num, p.name, IN, "V6", vih=Level(v=2.0), vil=Level(v=0.4), abs_v=3.6, above_rail=1e9))
        elif p.name in H.TO_DIGITIZER:
            pins.append(Pin(p.num, p.name, OUT, "V6", voh=Level(v=2.64), vol=Level(v=0.66), out_max=3.47))
        elif p.name in ("CLKP", "CLKN"):
            pins.append(Pin(p.num, p.name, LVDS_OUT))
        elif p.name == "V6":
            pins.append(Pin(p.num, "V6", PWR))
        elif p.name == "V12":                                            # alive whenever a battery is, the head's 6 V on or off: docs/HEAD_INTERFACE.md, Supplies
            pins.append(Pin(p.num, "V12", ANA, abs_v=26.0, above_rail=1e9))
        else:
            pins.append(Pin(p.num, p.name, p.kind))
    return PartType("2x20 socket", pins, mpn="2.54-2*20P", lcsc="C5124634", footprint="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical", prefix="J",
                    supplies={"V6": dict(vmin=5.7, vmax=6.5, absmax=7.0, cite="docs/HEAD_INTERFACE.md")}, current={"V6": 1500.0}, provisional=False,
                    cite="head/gen/lib.py HEADER, docs/HEAD_INTERFACE.md", desc="to the head")


def pin_row(n, names):
    code, mpn = {7: ("C492406", "PZ254V-11-07P"), 10: ("C492409", "PZ254V-11-10P")}[n]
    return PartType("1x%d" % n, [Pin(k + 1, s, ANA) for k, s in enumerate(names)], mpn=mpn, lcsc=code, footprint="Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical" % n,
                    prefix="J", provisional=False, cite="a bare row", desc="pins")


def led(colour):
    code, mpn = {"green": ("C12624", "KT-0603G"), "red": ("C2286", "KT-0603R")}[colour]
    return PartType(colour + " LED", [Pin(1, "K", PAS), Pin(2, "A", PAS)], mpn=mpn, lcsc=code, footprint="LED_SMD:LED_0603_1608Metric", prefix="D", provisional=False,
                    cite="KiCad's LED_0603: pad 1 the cathode", desc="lamp")
