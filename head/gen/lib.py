#!/usr/bin/env python3
"""Part types for the model (gen/model.py): every part of DroneSAR-C, its pins as its data sheet gives them, its JLCPCB code.

Parts shared with Jason's other boards come from their checked transcriptions (gen/parts/*.json, copied from CostasLink-FMC
and BenchRF). The rest are typed here from the data sheets listed in docs/DATASHEETS.md; the file named in `cite` is the one
read. CONSIGN names the parts that do not come from JLCPCB's shelf on the day of the order but from Jason's own library there: bought ahead, or sent in.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
from model import (PartType, Pin, Level, two_pin, PWR, GND, IN, OUT, IO, OD, PAS, ANA, NC, LVDS_OUT, CMOS_IN)   # noqa: E402

LIB = BI.NAME
QFN24_PSEMI = LIB + ":pSemi_QFN-24-1EP_4x4mm_P0.5mm_EP2.75mm"
CONSIGN = {}                                            # mpn -> how far it is; the head's order notes print it, tools/consign.py has the numbers
HAND = {}                                               # mpn -> what Jason buys and solders himself: not on JLCPCB's list

# value|package -> [JLCPCB code, maker's number], chosen by tools/pick_passives.py from JLCPCB's shelf
_codes = os.path.join(HERE, "passive_codes.json")
CODES = json.load(open(_codes)) if os.path.exists(_codes) else {}


def _passive(kind, value, package):
    code, mpn = CODES.get("%s|%s|%s" % (kind, value, package), (None, ""))
    p = two_pin(kind, value, package, lcsc=code or "")
    p.mpn = mpn
    return p


def R(value, package="0402"):
    """A 1 % thick-film resistor."""
    return _passive("R", value, package)


def C(value, package="0402"):
    """A capacitor. The value names the dielectric where it matters: 'C0G' in the loop filter and the IF, because X7R is
    piezoelectric and this board flies on something that shakes; 'RF' for the high-Q parts that carry 5.8 GHz."""
    return _passive("C", value, package)


def L(value, package="0402"):
    return _passive("L", value, package)


def FB():
    p = two_pin("FB", "600R", "0603", lcsc="C1002")
    p.mpn = "GZ1608D601TF"
    return p


# ---- jacks and connectors -------------------------------------------------------------------------------------------
def sma():
    """Amphenol RF 132322: an end-launch SMA jack, DC-18 GHz, for a 1.57 mm board. Pin 1 the centre, a pad at the board's
    edge with no hole; pin 2 the four ground pads, two on each face. BenchRF's jack, footprint and solved launch.
    Soldered by hand (2026-12-24, after a review of the order's files): the jacks stand 9.5 mm past two adjacent edges, where
    JLCPCB puts its rails on two opposite ones; they had 1 in stock, so it would have been bought and sent to them; and the
    joints are five large lands a jack. Its lands therefore carry no paste: a dome of reflowed paste would not enter the slot."""
    HAND["132322"] = "end-launch SMA jack: pushed on to the board's edge, soldered on both faces"
    return PartType("SMA", [Pin(1, "SIG", ANA), Pin(2, "GND", GND)], mpn="132322", lcsc="C42394535",
                    footprint=LIB + ":SMA_EndLaunch_Amphenol_132322", prefix="J", provisional=False,
                    cite="amphenol_132322_C42394535.pdf (BenchRF)", desc="SMA jack, end launch")


def mmcx():
    """A vertical through-hole MMCX jack, for the bench only. (BWMMCX-KEF, which JLCPCB lists as SMD, lies on the board's edge.)"""
    return PartType("MMCX", [Pin(1, "SIG", ANA), Pin(2, "GND", GND)], mpn="BWMMCX-KE", lcsc="C5137198",
                    footprint=LIB + ":MMCX_Vertical_THT_4Legs", prefix="J", provisional=False,
                    cite="bwmmcx-ke_C5137198.pdf page 6; land: dl-mmcx-ke-180_C2894792.pdf", desc="MMCX jack, DC-6 GHz")


# the head's connector: pin number -> (name, kind). docs/HEAD_INTERFACE.md is written from this table
HEADER = {
    1: "I1P", 2: "I1N", 3: "GND", 4: "GND", 5: "Q1P", 6: "Q1N", 7: "GND", 8: "GND",
    9: "I2P", 10: "I2N", 11: "GND", 12: "GND", 13: "Q2P", 14: "Q2N", 15: "GND", 16: "GND",
    17: "CLKP", 18: "CLKN", 19: "GND", 20: "GND",
    21: "SCK", 22: "MOSI", 23: "MISO", 24: "PLL_LE", 25: "ATT_LE", 26: "RAMP_TRIG", 27: "RAMP_FLAG", 28: "LOCK",
    29: "PA_EN", 30: "CAL_CHOP", 31: "TX_SEL0", 32: "TX_SEL1", 33: "SDA", 34: "SCL",
    35: "GND", 36: "GND", 37: "V6", 38: "V6", 39: "V6", 40: "V12"}
FROM_DIGITIZER = ("SCK", "MOSI", "PLL_LE", "ATT_LE", "RAMP_TRIG", "PA_EN", "CAL_CHOP", "TX_SEL0", "TX_SEL1")
TO_DIGITIZER = ("MISO", "RAMP_FLAG", "LOCK")


def header():
    """2 x 20 pins at 2.54 mm. The digitizer's 3.3 V outputs are modelled as drivers that float until it is configured.
    outside=True: they are another board's, on its own supply. In the states that say so (circuit.STATES) they can be high
    while the head has no power, which naming V6 as their supply had hidden (an outside review, 2026-12-24, F-01)."""
    out = dict(voh=Level(v=2.9), vol=Level(v=0.4), hiz=True, out_max=3.47, outside=True)   # ECP5 LVCMOS33: VCCIO - 0.4, VCCIO 3.3
    inp = dict(vih=Level(v=2.0), vil=Level(v=0.8), abs_v=3.6, above_rail=1e9)
    pins = []
    for n, name in HEADER.items():
        if name == "GND":
            pins.append(Pin(n, "GND", GND))
        elif name in FROM_DIGITIZER:
            pins.append(Pin(n, name, OUT, "V6", **out))
        elif name in TO_DIGITIZER:
            pins.append(Pin(n, name, IN, "V6", **inp))
        elif name == "SDA" or name == "SCL":
            pins.append(Pin(n, name, OD))
        else:
            pins.append(Pin(n, name, ANA))
    return PartType("2x20", pins, mpn="PZ254V-12-40P", lcsc="C22465944",
                    footprint="Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical", prefix="J", provisional=False,
                    cite="JLCPCB listing: 2 x 20, 2.54 mm, 6.1 mm pins, 3 A", desc="to the digitizer")


# ---- microwave ------------------------------------------------------------------------------------------------------
def hmc431():
    """5.5 to 6.1 GHz oscillator with its buffer. Every pin the table calls N/C may be grounded, and is: that is the pad's
    way out through the ring."""
    CONSIGN["HMC431LP4ETR"] = "2 bought from the shelf on 2026-12-30: just what two boards take, no spare"
    named = {15: ("GND", GND), 16: ("RFOUT", ANA), 20: ("VCC", PWR), 22: ("VTUNE", ANA)}
    pins = [Pin(n, *named.get(n, ("NC", GND))) for n in range(1, 25)] + [Pin(25, "EP", GND)]
    return PartType("HMC431LP4E", pins, mpn="HMC431LP4ETR", lcsc="C661863",
                    footprint="Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
                    supplies={"VCC": dict(vmin=2.75, vmax=3.25, absmax=3.5, cite="hmc431.pdf 11-86: typical supply 2.75 to 3.25 V; maximum +3.5 V")},
                    current={"VCC": 27.0}, provisional=False, cite="hmc431.pdf page 11-87, pin descriptions",
                    desc="VCO, 5.5 to 6.1 GHz, 0 to 10 V tuning")


def lmx2491():
    ci = dict(vih=Level(v=1.4), vil=Level(v=0.6), above_rail=0.3)
    co = dict(voh=Level(frac=0.8), vol=Level(frac=0.2))
    pins = [Pin(1, "GND", GND), Pin(2, "GND", GND), Pin(3, "GND", GND), Pin(4, "Fin", ANA), Pin(5, "Fin*", ANA)]
    pins += [Pin(n, "Vcc", PWR) for n in (6, 7, 8, 18, 19)]
    pins += [Pin(9, "OSCin", ANA), Pin(10, "OSCin*", ANA), Pin(11, "GND", GND), Pin(12, "MOD", OUT, "Vcc", **co),
             Pin(13, "CE", IN, "Vcc", **ci), Pin(14, "CLK", IN, "Vcc", **ci), Pin(15, "DATA", IN, "Vcc", **ci),
             Pin(16, "LE", IN, "Vcc", **ci), Pin(17, "MUXout", OUT, "Vcc", **co), Pin(20, "TRIG1", IN, "Vcc", **ci),
             Pin(21, "TRIG2", OUT, "Vcc", **co), Pin(22, "Vcp", PWR), Pin(23, "Rset", NC), Pin(24, "CPout", ANA), Pin(25, "DAP", GND)]
    CONSIGN["LMX2491RTWR"] = "3 bought from the shelf on 2026-12-30, two boards take 2"
    return PartType("LMX2491", sorted(pins, key=lambda p: int(p.num)), mpn="LMX2491RTWR", lcsc="C2651213",
                    footprint="Package_DFN_QFN:Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
                    supplies={"Vcc": dict(vmin=3.15, vmax=3.45, absmax=3.6, cite="lmx2491.pdf 6.5: 3.15 to 3.45 V"),
                              "Vcp": dict(vmin=3.15, vmax=5.25, absmax=5.5, cite="lmx2491.pdf 6.5: VCC to 5.25 V")},
                    current={"Vcc": 50.0, "Vcp": 10.0}, provisional=False, cite="lmx2491.pdf section 5",
                    desc="fractional-N synthesizer, 0.5 to 6.4 GHz, eight-segment ramp generator")


def qpl9503():
    pins = [Pin(1, "Vbias", ANA), Pin(2, "RFIN", ANA), Pin(3, "NC", GND), Pin(4, "GND", GND), Pin(5, "SD", ANA), Pin(6, "GND", GND),
            Pin(7, "RFOUT", ANA), Pin(8, "NC", GND), Pin(9, "EP", GND)]
    return PartType("QPL9503", pins, mpn="QPL9503TR7", lcsc="C470924", footprint=LIB + ":Qorvo_DFN-8-1EP_2x2mm_P0.5mm_QPL9503",
                    provisional=False, cite="qpl9503_C470924.pdf page 5", desc="low-noise amplifier, 0.6 to 6 GHz")


def qpa9501():
    ci = dict(vih=Level(v=1.8), vil=Level(v=0.45), above_rail=0.0)
    gnd = (2, 4, 11, 12, 14, 15, 16, 17)
    pins = [Pin(1, "NC", GND), Pin(3, "RFIN", ANA), Pin(5, "PA_EN", IN, "VCC1", **ci), Pin(6, "NC", GND), Pin(7, "DET_ALT", NC),
            Pin(8, "NC", GND), Pin(9, "VCC3", PWR), Pin(10, "DET", ANA), Pin(13, "RFOUT", ANA), Pin(18, "VCC3", PWR), Pin(19, "VCC2", PWR),
            Pin(20, "VCC1", PWR), Pin(21, "EP", GND)] + [Pin(n, "GND", GND) for n in gnd]
    v = dict(vmin=3.15, vmax=5.5, absmax=6.0, cite="qpa9501 page 2: 3.15 to 5.5 V, 6.0 V maximum")
    return PartType("QPA9501", sorted(pins, key=lambda p: int(p.num)), mpn="QPA9501TR13", lcsc="C2911573",
                    footprint=LIB + ":Qorvo_QFN-20-1EP_4x4mm_P0.5mm_QPA9501", supplies={"VCC1": v, "VCC2": v, "VCC3": v},
                    current={"VCC1": 30.0, "VCC2": 90.0, "VCC3": 730.0}, provisional=False,
                    cite="qpa9501_C2911573.pdf pages 2, 4 and 6. The split between stages is a guess; 850 mA in all at 30 dBm is an estimate",
                    desc="power amplifier, 4.9 to 5.9 GHz, 32 dB")


def pe42442():
    ctl = dict(vih=Level(v=1.17), vil=Level(v=0.6), abs_v=3.6, above_rail=1e9)
    pins = [Pin(5, "RF4", ANA), Pin(8, "RF3", ANA), Pin(11, "RF2", ANA), Pin(14, "RF1", ANA), Pin(16, "VDD", PWR),
            Pin(17, "V1", IN, "VDD", **ctl), Pin(18, "V2", IN, "VDD", **ctl), Pin(19, "V3", GND), Pin(20, "VSS_EXT", GND),
            Pin(22, "RFC", ANA), Pin(25, "EP", GND)]
    pins += [Pin(n, "GND", GND) for n in (1, 2, 3, 4, 6, 7, 9, 10, 12, 13, 15, 21, 23, 24)]
    return PartType("PE42442", sorted(pins, key=lambda p: int(p.num)), mpn="PE42442A-Z", lcsc="C470913", footprint=QFN24_PSEMI,
                    supplies={"VDD": dict(vmin=2.3, vmax=5.5, absmax=5.5, cite="pe42442 Table 3: 2.3 to 5.5 V")},
                    current={"VDD": 0.11}, provisional=False, cite="pe42442_C470913.pdf Tables 2 to 5A",
                    desc="four-way switch, 30 MHz to 6 GHz, 33 dBm")


def sky13351():
    ctl = dict(vih=Level(v=1.8), vil=Level(v=0.2), abs_v=5.0, above_rail=1e9)
    pins = [Pin(1, "OUT1", ANA), Pin(2, "GND", GND), Pin(3, "OUT2", ANA), Pin(4, "VCTL2", IN, None, **ctl), Pin(5, "IN", ANA),
            Pin(6, "VCTL1", IN, None, **ctl)]
    return PartType("SKY13351", pins, mpn="SKY13351-378LF", lcsc="C129189", footprint=LIB + ":Skyworks_MLPD-6_1x1mm_P0.35mm",
                    provisional=False, cite="sky13351_C129189.pdf Tables 1, 4 and 6", desc="two-way switch, 20 MHz to 6 GHz, 100 ns")


def bpf():
    """TDK DEA165538BT-2263A1-H: 5150 to 5925 MHz, 0.63 dB, 33 dB or more below 3.8 GHz, 31 dBm."""
    return PartType("BPF 5.5GHz", [Pin(1, "IN", ANA), Pin(2, "GND", GND), Pin(3, "OUT", ANA)], mpn="DEA165538BT-2263A1-H", lcsc="C2835388",
                    footprint=LIB + ":TDK_DEA165538BT-2263A1", prefix="FL", provisional=False, cite="dea165538-2263_C2835388.pdf",
                    desc="band-pass filter")


def lpf():
    """Mini-Circuits LFCN-6000+: 0.75 dB at 6 GHz, 20 dB at 8.5 GHz and about 30 dB at the second and third harmonics, 9 W."""
    return PartType("LFCN-6000+", [Pin(1, "IN", ANA), Pin(2, "GND", GND), Pin(3, "OUT", ANA), Pin(4, "GND", GND)], mpn="LFCN-6000+",
                    lcsc="C879870", footprint=LIB + ":MiniCircuits_FV1206", prefix="FL", provisional=False,
                    cite="lfcn-6000_C879870.pdf", desc="low-pass filter")


def balun():
    CONSIGN["HHM1907B1"] = "80 pre-ordered on 2026-12-30, the least it sells so; not confirmed yet; two boards take 8"
    return PartType("HHM1907B1", [Pin(1, "UNBAL", ANA), Pin(2, "BAL1", ANA), Pin(3, "BAL2", ANA), Pin(4, "GND", GND)], mpn="HHM1907B1",
                    lcsc="C531388", footprint=LIB + ":Balun_TDK_HHM1907B1", prefix="T", provisional=False,
                    cite="hhm1907b1_C531388.pdf", desc="1:1 balun, 4.9 to 5.95 GHz")


def shield(kind):
    """A Laird two-piece shield: the frame is soldered down by hand after assembly, its cover (same number, -C) snaps on. The frame's foot is
    cut away between its lands, 3 mm wide and 0.5 mm high: the lines go in and out there. Sizes chosen in sim/can_modes.py."""
    size = {"BMI-S-203-F": "26.21x26.21mm", "BMI-S-205-F": "38.10x25.40mm"}[kind]
    HAND[kind] = "shield frame, with its cover %s" % kind.replace("-F", "-C")
    return PartType(kind, [Pin(1, "FRAME", GND)], mpn=kind, footprint=LIB + ":Laird_%s_%s" % (kind, size), prefix="SH", provisional=False,
                    cite="KiCad's RF_Shielding library; every foot on its land by Laird's catalogue, pages 9 and 11 (docs/DATASHEETS.md)", desc="shield frame, " + size)


def esd_rf():
    """Littelfuse SP3522-01ETG: two-way, +-7 V working, 0.15 pF typical at 3 GHz (the sheet gives no maximum). Until 2026-12-30 Infineon's
    ESD103-B1-02EL, as on BenchRF: 3 were left. The body and the terminals are the same by both makers' drawings, so the lands stay."""
    p = two_pin("D", "SP3522-01E", lcsc="C1976555")
    p.mpn, p.footprint = "SP3522-01ETG", LIB + ":Infineon_TSLP-2-20"
    return p


# ---- analog, power, logic -------------------------------------------------------------------------------------------
def ths4541():
    """The 16-pin package: its feedback pins come out beside the inputs, so the feedback parts sit at the pins."""
    pins = [Pin(1, "FB-", ANA), Pin(2, "IN+", ANA), Pin(3, "IN-", ANA), Pin(4, "FB+", ANA), Pin(9, "Vocm", ANA), Pin(10, "OUT+", ANA),
            Pin(11, "OUT-", ANA), Pin(12, "PD", IN, "Vs+", vih=Level(v=1.7), vil=Level(v=0.7), above_rail=0.5), Pin(17, "EP", GND)]
    pins += [Pin(n, "Vs+", PWR) for n in (5, 6, 7, 8)] + [Pin(n, "Vs-", GND) for n in (13, 14, 15, 16)]
    return PartType("THS4541", sorted(pins, key=lambda p: int(p.num)), mpn="THS4541QRGTRQ1", lcsc="C2868716",
                    footprint="Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm",
                    supplies={"Vs+": dict(vmin=2.7, vmax=5.4, absmax=5.5, cite="ths4541 7.3: 2.7 to 5.4 V")}, current={"Vs+": 10.1},
                    provisional=False, cite="ths4541_C2868716.pdf section 6", desc="differential amplifier, 850 MHz, 2.2 nV/rtHz")


def opa1611():
    pins = [Pin(1, "NC", NC), Pin(2, "IN-", ANA), Pin(3, "IN+", ANA), Pin(4, "V-", GND), Pin(5, "NC", NC), Pin(6, "OUT", ANA), Pin(7, "V+", PWR),
            Pin(8, "NC", NC)]
    return PartType("OPA1611", pins, mpn="OPA1611AIDR", lcsc="C86723", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                    supplies={"V+": dict(vmin=4.5, vmax=36.0, absmax=40.0, cite="opa1611 6.3: 4.5 to 36 V")}, current={"V+": 3.6},
                    provisional=False, cite="opa1611_C86723.pdf section 5", desc="op amp, 1.1 nV/rtHz, 40 MHz, 27 V/us")


def tps7a49():
    pins = [Pin(1, "OUT", PWR), Pin(2, "FB", ANA), Pin(3, "NC", NC), Pin(4, "GND", GND),
            Pin(5, "EN", IN, "IN", vih=Level(v=2.0), vil=Level(v=0.4), above_rail=0.3), Pin(6, "NR", ANA), Pin(7, "DNC", NC), Pin(8, "IN", PWR),
            Pin(9, "EP", GND)]
    return PartType("TPS7A4901", pins, mpn="TPS7A4901DGNR", lcsc="C16430", footprint="Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm",
                    supplies={"IN": dict(vmin=3.0, vmax=35.0, absmax=36.0, cite="tps7a49 6.3"),
                              "OUT": dict(vmin=1.18, vmax=33.0, absmax=33.0, cite="tps7a49 6.1")},
                    current={"IN": 0.1}, provisional=False, cite="tps7a49_C16430.pdf section 5", desc="150 mA adjustable regulator, 15 uV")


def lp5907(volts):
    code = {"3.3": ("C80670", "LP5907MFX-3.3/NOPB"), "3.0": ("C475492", "LP5907MFX-3.0/NOPB")}[volts]
    pins = [Pin(1, "IN", PWR), Pin(2, "GND", GND), Pin(3, "EN", IN, "IN", vih=Level(v=1.2), vil=Level(v=0.4), above_rail=0.3), Pin(4, "NC", NC),
            Pin(5, "OUT", PWR)]
    return PartType("LP5907-" + volts, pins, mpn=code[1], lcsc=code[0], footprint="Package_TO_SOT_SMD:SOT-23-5",
                    supplies={"IN": dict(vmin=2.2, vmax=5.5, absmax=6.0, cite="lp5907 6.3: 2.2 to 5.5 V"),
                              "OUT": dict(vmin=1.2, vmax=4.5, absmax=6.0, cite="lp5907 6.1")},
                    current={"IN": 0.02}, provisional=False, cite="lp5907_C182423.pdf section 5, DBV", desc="250 mA regulator, 6.5 uV")


def xo50():
    """YXC YSO110TR, 3225 body. OE has the maker's pull-up; it is tied high all the same."""
    pins = [Pin(1, "OE", ANA), Pin(2, "GND", GND), Pin(3, "OUT", OUT, "VDD", voh=Level(frac=0.9), vol=Level(frac=0.1)), Pin(4, "VDD", PWR)]
    return PartType("50 MHz", pins, mpn="OT2EL4C4JI-111OLP-50M", lcsc="C5203552", footprint="Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
                    supplies={"VDD": dict(vmin=1.62, vmax=3.63, absmax=4.0, cite="YSO110TR data sheet, page 1: 'VDD 1.8 V ~ 3.3 V' and no more. The 10 % each way and the 4.0 V are ASSUMED, "
                                                     "as such oscillators are usually specified: the maker is to be asked (docs/TO_FETCH.md)")},
                    current={"VDD": 12.0}, prefix="Y", provisional=False, cite="ot2el_50m_C5203552.pdf page 1 (an image): 12 mA at most at 3.3 V, 41 to 54 MHz; "
                    "duty cycle 45 to 55 %; edges 4 ns at most; jitter 0.7 ps at most, 12 kHz to 20 MHz", desc="crystal oscillator")


def sn65lvds1():
    pins = [Pin(1, "VCC", PWR), Pin(2, "GND", GND), Pin(3, "Z", ANA), Pin(4, "Y", ANA),
            Pin(5, "D", IN, "VCC", vih=Level(v=2.0), vil=Level(v=0.8), abs_v=6.0, above_rail=1e9)]
    return PartType("SN65LVDS1", pins, mpn="SN65LVDS1DBVR", lcsc="C465731", footprint="Package_TO_SOT_SMD:SOT-23-5",
                    supplies={"VCC": dict(vmin=2.4, vmax=3.6, absmax=4.0, cite="sn65lvds1 7.3: 2.4 to 3.6 V")}, current={"VCC": 5.5},
                    provisional=False, cite="sn65lvds1_C465731.pdf section 6, DBV: Y is true, Z inverted", desc="LVDS driver")


def ads1115():
    ci = dict(vih=Level(frac=0.7), vil=Level(frac=0.3), abs_v=5.5, above_rail=1e9)
    pins = [Pin(1, "ADDR", ANA), Pin(2, "ALERT", NC), Pin(3, "GND", GND), Pin(4, "AIN0", ANA), Pin(5, "AIN1", ANA), Pin(6, "AIN2", ANA),
            Pin(7, "AIN3", ANA), Pin(8, "VDD", PWR), Pin(9, "SDA", OD, "VDD"), Pin(10, "SCL", IN, "VDD", **ci)]
    return PartType("ADS1115", pins, mpn="ADS1115IDGSR", lcsc="C37593", footprint="Package_SO:MSOP-10_3x3mm_P0.5mm",
                    supplies={"VDD": dict(vmin=2.0, vmax=5.5, absmax=7.0, cite="ads1115 7.3")}, current={"VDD": 0.2}, provisional=False,
                    cite="ads1115_C2651328.pdf section 6, DGS", desc="four-channel 16-bit slow ADC")


def eui48():
    ci = dict(vih=Level(frac=0.7), vil=Level(frac=0.3), above_rail=0.6)
    pins = [Pin(1, "SCL", IN, "VCC", **ci), Pin(2, "VSS", GND), Pin(3, "SDA", OD, "VCC"), Pin(4, "A1", ANA), Pin(5, "A0", ANA), Pin(6, "VCC", PWR)]
    return PartType("24AA025E48", pins, mpn="24AA025E48T-I/OT", lcsc="C129895", footprint="Package_TO_SOT_SMD:SOT-23-6",
                    supplies={"VCC": dict(vmin=1.7, vmax=5.5, absmax=6.5, cite="24aa025e48 table 1-1")}, current={"VCC": 0.1},
                    provisional=False, cite="24aa025e48_C129895.pdf page 1", desc="EEPROM with a serial number")


def tvs(volts):
    """Unidirectional: it clamps a surge, and with the supply reversed it conducts and lets the bench supply's limit act.
    KiCad's D_SMA: pad 1 is the cathode."""
    code = {"SMAJ7.0A": "C266335", "SMAJ13A": "C153724", "SMAJ26A": "C309879"}[volts]
    return PartType(volts, [Pin(1, "K", PAS), Pin(2, "A", PAS)], mpn=volts, lcsc=code, footprint="Diode_SMD:D_SMA", prefix="D",
                    provisional=False, desc="transient suppressor",
                    cite={"SMAJ7.0A": "smaj7a_C266335.pdf, the table", "SMAJ26A": "smaj26a_C309879.pdf, the table"}.get(volts, "JLCPCB's listing"))


def test_pad():
    return PartType("TP", [Pin(1, "1", ANA)], footprint="TestPoint:TestPoint_Pad_D1.0mm", prefix="TP", provisional=False,
                    cite="a bare pad", desc="test pad")


# ---- the parts transcribed for other boards -------------------------------------------------------------------------
def _level(d):
    return None if d is None else Level(frac=d.get("frac"), below=d.get("below"), v=d.get("v"))


def from_json(key, ep, footprint=None):
    d = json.load(open(os.path.join(HERE, "parts", key + ".json")))
    spec = {n: g for g in d.get("logic", []) for n in g.get("pins", [])}
    pins = []
    for p in d["pins"]:
        g, kw = spec.get(p["name"]), {}
        if g:
            kw = {k: _level(g[k]) for k in ("vih", "vil", "voh", "vol") if g.get(k) is not None}
            kw.update({k: g[k] for k in ("abs_v", "above_rail", "clamp_ma") if g.get(k) is not None})
            if g.get("abs_v") is not None and g.get("above_rail") is None:
                kw["above_rail"] = 1e9
        pins.append(Pin(ep if p["num"] == "EP" else p["num"], p["name"], p["kind"], p.get("domain") or (g or {}).get("domain"), **kw))
    return PartType(d["value"], pins, mpn=d["mpn"], lcsc=d["lcsc"], footprint=footprint or d["package"]["kicad_footprint"],
                    supplies={k: dict(vmin=v["vmin"], vmax=v["vmax"], absmax=v.get("absmax") or 1e9, cite=v.get("cite"),
                                      ref=v.get("relative_to")) for k, v in d["supplies"].items()},
                    current={k: v.get("typ_ma") or 0 for k, v in d.get("current", {}).items()},
                    cite="gen/parts/%s.json" % key, provisional=False, desc=re.sub(r"\s+", " ", d.get("notes", ""))[:80])


def adl5380():
    CONSIGN["ADL5380ACPZ-R7"] = "5 pre-ordered on 2026-12-30, not confirmed yet; two boards take 4. Others there are another board's"
    return from_json("adl5380", "25")


def pe43711():
    return from_json("pe43711", "25", QFN24_PSEMI)


def tps7a47():
    return from_json("tps7a47", "21")


def lvc2g04():
    return from_json("sn74lvc2g04", "")


def lvc1g17():
    return from_json("sn74lvc1g17", "")


def tmp1075():
    return from_json("tmp1075", "")
