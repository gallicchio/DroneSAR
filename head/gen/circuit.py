#!/usr/bin/env python3
"""DroneSAR-C, block by block, on the typed model of gen/model.py.

    python3 head/gen/circuit.py         check it, print the power tree, write head/build/model.json

The levels are sim/level_plan.py's and the loop filter is sim/pll_sweep.py's: change them there first.

References. A part that serves one chip carries its number: C1101 and R1102 are U11's.
  U1 the synthesizer, U2 the oscillator, U3 the loop's op amp, U4 the buffer; Y1 the clock, U6 its pair, U7 its jack
  U11 step attenuator, U12 power amplifier, U13 the H/V switch, U14 the calibration chopper, U15 its inverters
  receiver 1: U21 LNA, U22 demodulator, U23 I amplifier, U24 Q amplifier; receiver 2: U31 to U34
  U41 to U46 regulators; U51 EEPROM, U52 thermometer, U53 slow ADC
  SH1 the transmitter's shield, SH2 the synthesizer's, SH3 the receivers'
  J1 H, J2 V, J3 receiver 1, J4 receiver 2 (SMA); J5 synthesizer, J6 clock, J7 to J10 I1 Q1 I2 Q2 (MMCX); J20 the digitizer
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib                                                              # noqa: E402
import model                                                            # noqa: E402
from lib import C, R, L                                                 # noqa: E402


def rails(c):
    c.rail("V6", 6.0, lo=5.7, hi=6.5, source="the digitizer, or the bench: 2 A")
    # "V12" is 12 V on the bench and the battery itself in flight, 4S to 6S (Jason, 2026-12-24): 12.0 V empty to 25.2 V full. It feeds
    # one 9 V regulator that draws 5 mA, so the digitizer needs no converter for it: it passes the battery through.
    c.rail("V12", 12.0, lo=10.5, hi=26.0, source="the digitizer (the battery, 4S to 6S), or the bench at 12 V: 10 mA")
    c.rail("V12F", 11.5, lo=10.0, hi=26.0, source="V12 through R4003")


def supply_47(c, ref, rail, choose=False):
    """A TPS7A4700 set by its pins: 1.4 V, plus what each grounded pin is named for. 3.2 and 0.4 make 5.0 V.
    `choose`: the 3.2 V and 1.6 V pins reach ground through resistors, and which one is fitted decides between 5.0 V and 3.4 V."""
    n = ref[1:]
    hi, lo = ("SET32_" + n, "SET16_" + n) if choose else ("GND", None)
    c.add(ref, lib.tps7a47(), IN="V6", OUT=rail, SENSE=rail, EN="V6", NR="NR_" + n, GND="GND", EP="GND", NC=None,
          **{"3P2V": hi, "0P4V": "GND", "6P4V2": None, "6P4V1": None, "1P6V": lo, "0P8V": None, "0P2V": None, "0P1V": None})
    c.regulator(ref, "OUT", rail, 5.0, 0.025, "V6", dropout=0.45, imax=1000)
    c.two("C%s01" % n, C("10u 16V", "0805"), "V6", "GND")
    c.two("C%s02" % n, C("22u 10V", "0805"), rail, "GND")
    c.two("C%s03" % n, C("22u 10V", "0805"), rail, "GND")
    c.two("C%s04" % n, C("1u"), "NR_" + n, "GND")
    if choose:
        c.two("R%s01" % n, R("0R"), hi, "GND")              # fitted: 5.0 V
        c.two("R%s02" % n, R("0R"), lo, "GND", dnp=True)    # fit this one and not the other: 3.4 V


def supply_59(c, ref, rail, volts):
    n = ref[1:]
    c.add(ref, lib.lp5907(volts), IN="5V_RX", GND="GND", EN="5V_RX", NC=None, OUT=rail)
    c.regulator(ref, "OUT", rail, float(volts), 0.02, "5V_RX", dropout=0.25, imax=250)
    c.two("C%s01" % n, C("1u"), "5V_RX", "GND")
    c.two("C%s02" % n, C("1u"), rail, "GND")


def power(c):
    """Two supplies come in and nothing on this board switches: every regulator is linear, so no converter can put a line in the
    0.1 to 5.6 MHz where the echoes are. The amplifier has a 5 V of its own, because its current steps when it is keyed.
    12 V is for the VCO's tuning voltage only."""
    c.block = "power"
    c.add("D1", lib.tvs("SMAJ7.0A"), K="V6", A="GND")
    # R4003 first, then the suppressor. D2's data sheet (smaj26a_C309879.pdf): it stands off 26 V, breaks down between 28.9 and
    # 31.9 V at 1 mA, and reaches its "clamping voltage" of 42.1 V only at 9.5 A, which 100 ohm before it never lets flow: between
    # those two points it rises 1.07 V for each ampere at most. A lead that rings to twice a full 6S pack (50.4 V) sends 0.18 A:
    # 32.1 V at the regulator, 34.0 V with the diode at 85 C (its breakdown taken 6 % higher there: an estimate, the sheet gives no
    # coefficient). The regulator is for 35 V in use and 36 V at most. A pulse must reach 145 V at the pin before 35 V is passed
    # with the diode hot (324 V cold): docs/HEAD_INTERFACE.md asks the digitizer to keep the pin under 60 V. (Until the outside
    # review of 2026-12-24 this said only "holds the regulator's input under its 36 V", from a listing.)
    # The resistor also makes a low-pass with C4003 at 300 to 600 Hz for the motor controllers' ripple, and costs
    # 0.5 V at 5 mA. 0603: it takes the 8 W, 0.3 ms pulse of a battery plugged in (an estimate from makers' pulse curves).
    c.two("R4003", R("100R", "0603"), "V12", "V12F")
    c.add("D2", lib.tvs("SMAJ26A"), K="V12F", A="GND")
    c.two("C4001", C("22u 16V", "1206"), "V6", "GND")
    c.two("C4002", C("22u 16V", "1206"), "V6", "GND")
    c.two("C4003", C("4u7 50V", "0805"), "V12F", "GND")     # with C4301, one of the same, some 3 to 4 uF are left at a full 6S pack's 25.2 V (an
    #                                                         estimate from typical bias curves, to be read off the maker's); the regulator asks 2.2
    # The amplifier is a linear one that idles at 0.35 A whatever it sends, and its junction is the hottest thing on the board
    # (sim/thermal.py). Its maker allows 3.15 to 5.5 V and gives curves at 5 V only. So 5 V is fitted, and one resistor moved makes 3.4 V,
    # to be tried on the bench: about 3 dB less power to be had, and by an estimate half the heat (docs/BRINGUP.md, step 8b).
    supply_47(c, "U41", "5V_PA", choose=True)
    supply_47(c, "U42", "5V_RX")
    c.add("U43", lib.tps7a49(), IN="V12F", EN="V12F", OUT="9V0", FB="FB_9V", NR="NR_43", GND="GND", EP="GND", NC=None, DNC=None)
    c.regulator("U43", "OUT", "9V0", 9.06, 0.035, "V12F", dropout=0.6, imax=150)
    c.two("C4301", C("4u7 50V", "0805"), "V12F", "GND")     # 2u2 in an 0603 until 2026-12-29: at 25 V the two together might have kept 1.5 uF
    c.two("C4302", C("10u 25V", "0805"), "9V0", "GND")      # 25 V, not 16: the release's check had this net under a wrong name until 2026-12-24
    c.two("C4303", C("10n"), "NR_43", "GND")
    c.two("C4304", C("10n"), "9V0", "FB_9V")
    c.two("R4301", R("66k5"), "9V0", "FB_9V")
    c.two("R4302", R("10k"), "FB_9V", "GND")
    supply_59(c, "U44", "3V3_PLL", "3.3")
    supply_59(c, "U45", "3V0_VCO", "3.0")
    supply_59(c, "U46", "3V3_D", "3.3")
    for k, net in enumerate(("V6", "V12F", "5V_PA", "5V_RX", "9V0", "3V3_PLL", "3V0_VCO", "3V3_D", "GND")):
        c.add("TP%d" % (k + 1), lib.test_pad(), **{"1": net})


def clock(c):
    """The clock lives on the head, on the same ground and 19 mm from the synthesizer, because its noise is multiplied by 116 on the way to 5.8 GHz and by
    nothing on the way to the converters. 50 MHz: doubled in the synthesizer to a 100 MHz phase detector; sent to the digitizer
    as LVDS for its converters and FPGA; and on a jack for the bench."""
    c.block = "clock"
    c.add("Y1", lib.xo50(), VDD="3V3_PLL", OE="3V3_PLL", GND="GND", OUT="XO")
    c.two("C101", C("100n"), "3V3_PLL", "GND")
    c.two("R101", R("33R"), "XO", "XO_R")
    c.two("R102", R("150R"), "XO_R", "REF_D")               # 2.1 V peak to peak at the synthesizer: 2.8 allowed, faster is better
    c.two("R103", R("300R"), "REF_D", "GND")
    c.two("C102", C("100n"), "REF_D", "OSCIN")
    c.two("C103", C("100n"), "OSCIN_N", "REF_N")
    c.two("R104", R("100R"), "REF_N", "GND")
    c.add("U6", lib.sn65lvds1(), VCC="3V3_D", GND="GND", D="XO_R", Y="CLKP", Z="CLKN")
    c.two("C601", C("100n"), "3V3_D", "GND")
    c.pair("clock", "CLKP", "CLKN")
    c.add("U7", lib.lvc1g17(), VCC="3V3_D", GND="GND", A="XO_R", Y="CLK_Y", NC=None)
    c.two("C701", C("100n"), "3V3_D", "GND")
    c.two("R701", R("39R"), "CLK_Y", "CLK_S")               # with the buffer's own 11 or so: a 50 ohm source
    c.two("C702", C("100n"), "CLK_S", "CLK_J")              # no direct current into a 50 ohm instrument: 17 mA either way where it was 30 to 37 one way (24 recommended)
    c.add("J6", lib.mmcx(), SIG="CLK_J", GND="GND")


def pad(c, n, a, b, shunt, series):
    """A pi pad between two lines."""
    c.two("R%d1" % n, R(shunt), a, "GND")
    c.two("R%d2" % n, R(series), a, b)
    c.two("R%d3" % n, R(shunt), b, "GND")


def star(c, n, common, a, b):
    """A resistive splitter: 16.5 ohm in each arm keeps all three lines at 50 ohm and costs 6 dB."""
    mid = "STAR_%d" % n
    c.two("R%d1" % n, R("16R5"), common, mid)
    c.two("R%d2" % n, R("16R5"), mid, a)
    c.two("R%d3" % n, R("16R5"), mid, b)


def amplifier(c, ref, vin, vout, rail="5V_RX"):
    """A QPL9503 as its data sheet's 5 to 6 GHz board has it: 4.3 k sets 56 to 65 mA, 18 nH feeds the output, 0.2 and 0.4 pF
    match the two ends. `vin` and `vout` are outside the blocking capacitors."""
    n = ref[1:]
    i, o = "LNA%s_I" % n, "LNA%s_O" % n
    c.add(ref, lib.qpl9503(), Vbias="LNA%s_B" % n, RFIN=i, NC="GND", GND="GND", SD="GND", RFOUT=o, EP="GND")
    c.two("C%s02" % n, C("10p RF"), vin, i)
    c.two("C%s01" % n, C("0p2 RF"), i, "GND")
    c.two("R%s01" % n, R("4k3"), rail, "LNA%s_B" % n)
    c.two("C%s03" % n, C("100p"), rail, "GND")               # at the resistor's supply end, as theirs is, not on the pin
    c.two("L%s01" % n, L("18n"), rail, o)
    c.two("C%s04" % n, C("100p"), rail, "GND")
    c.two("C%s05" % n, C("1u"), rail, "GND")
    c.two("C%s06" % n, C("5p6 RF"), o, vout)
    c.two("C%s07" % n, C("0p4 RF"), vout, "GND")


def synthesizer(c):
    """A 5.5 to 6.1 GHz oscillator locked to the clock by a synthesizer that ramps by itself. The oscillator's tuning pin wants up to
    5.5 V when hot and the charge pump stops short of 5, so an op amp on 9 V is the loop filter's integrator: the pump then works into
    a node that never moves. The op amp inverts, so the pump's polarity bit is set to negative (CPPOL = 1).
    Loop: 250 to 335 kHz wide, 68 degrees (sim/pll_sweep.py)."""
    c.block = "synthesizer"
    c.add("U1", lib.lmx2491(), GND="GND", DAP="GND", Fin="FIN", **{"Fin*": "FIN_N", "OSCin": "OSCIN", "OSCin*": "OSCIN_N"},
          Vcc="3V3_PLL", Vcp="5V_CP", CE="PLL_CE", CLK="SCK_R", DATA="MOSI_R", LE="PLL_LE_R", TRIG1="RAMP_TRIG_R", TRIG2="LOCK_R",
          MOD="RAMP_FLAG_R", MUXout="MISO_R", Rset=None, CPout="CP")
    for k in range(5):
        c.two("C11%d" % (k + 1), C("100n"), "3V3_PLL", "GND")
    c.two("C116", C("4u7"), "3V3_PLL", "GND")               # not 10: an LP5907 is stable with 0.7 to 10 uF in all (model.OUTPUT_UF)
    c.two("R111", R("10R"), "5V_RX", "5V_CP")
    c.filtered("5V_CP", "5V_RX", 0.2)
    c.two("C117", C("1u"), "5V_CP", "GND")
    c.two("C118", C("100n"), "5V_CP", "GND")
    c.two("R112", R("10k"), "3V3_PLL", "PLL_CE")
    # the loop filter
    c.two("C301", C("100p"), "CP", "GND")                   # takes the pump's nanosecond pulses, which the op amp cannot
    c.two("R301", R("49R9"), "CP", "LF_IN")
    c.two("R302", R("620R"), "LF_IN", "LF_Z")
    c.two("C302", C("4n7 C0G", "0603"), "LF_Z", "LF_OUT")
    c.two("C303", C("82p"), "LF_IN", "LF_OUT")
    c.two("R303", R("100R"), "LF_OUT", "VTUNE")
    c.two("C304", C("330p"), "VTUNE", "GND")
    c.two("R304", R("10k"), "5V_CP", "LF_REF")
    c.two("R305", R("10k"), "LF_REF", "GND")
    c.two("C305", C("1u"), "LF_REF", "GND")
    c.add("U3", lib.opa1611(), **{"IN-": "LF_IN", "IN+": "LF_REF", "OUT": "LF_OUT", "V+": "9V0", "V-": "GND", "NC": None})
    c.two("C306", C("100n"), "9V0", "GND")
    c.add("U2", lib.hmc431(), VCC="3V0_VCO", GND="GND", NC="GND", EP="GND", VTUNE="VTUNE", RFOUT="VCO")
    c.two("C201", C("10n"), "3V0_VCO", "GND")
    c.two("C202", C("4u7"), "3V0_VCO", "GND")
    # 6 dB, then the buffer: what the lines do beyond it cannot pull the oscillator
    pad(c, 20, "VCO", "BUF_IN", "150R", "37R4")
    amplifier(c, "U4", "BUF_IN", "BUF_OUT")
    c.add("FL1", lib.bpf(), IN="BUF_OUT", GND="GND", OUT="SYN")
    # +0.6 dBm into the synthesizer, which takes -5 to +5. 115 ohm until 2026-12-28 gave -0.7: the parts' spread (11 dB wide, sim/tolerance.py) then sat 2 dB low in the window,
    # and lower still at the upper rail, where an unlocked loop ends and the buffer has 2.75 dB less gain. 91 ohm centres it and costs the mixers and the transmitter 0.27 dB.
    c.two("R501", R("91R"), "SYN", "FIN_T")
    c.two("R502", R("49R9"), "FIN_T", "GND")
    c.two("C501", C("100p"), "FIN_T", "FIN")
    c.two("C502", C("100p"), "FIN_N", "FIN_R")              # the other half of its input sees about what the first does (data sheet, pins 4 and 5)
    c.two("R504", R("49R9"), "FIN_R", "GND")
    c.two("R503", R("270R"), "SYN", "SYN_J")
    c.add("J5", lib.mmcx(), SIG="SYN_J", GND="GND")
    star(c, 41, "SYN", "TX_A", "LO")
    star(c, 42, "LO", "LO_1", "LO_2")


def transmitter(c):
    """The local oscillator is tapped before all of this, so the receivers have it with the transmitter off, and the attenuator sets the
    transmitted power without starving the mixers. The 8 dB pad keeps the amplifier's input under its +5 dBm limit whatever the attenuator
    is told. The attenuator wakes at 31.75 dB, the amplifier is off until it is told, and the switch rests on the dummy load."""
    c.block = "transmitter"
    pad(c, 110, "TX_A", "TX_B", "115R", "52R3")
    par = {k: "GND" for k in ("C0.25", "C0.5", "C1", "C2", "C4", "C8", "C16")}
    c.add("U11", lib.pe43711(), VDD="3V3_D", GND="GND", RF1="TX_B", RF2="TX_C", LE="ATT_LE_R", CLK="SCK_R", SI="MOSI_R", **{"P/S": "3V3_D"}, **par)
    c.two("C1101", C("100n"), "3V3_D", "GND")
    c.two("C1102", C("100p"), "3V3_D", "GND")
    c.two("C1201", C("10p RF"), "TX_C", "PA_IN")
    c.add("U12", lib.qpa9501(), RFIN="PA_IN", RFOUT="PA_OUT", PA_EN="PA_EN_R", DET="PA_DET", DET_ALT=None, NC="GND", GND="GND", EP="GND",
          VCC1="PA_V1", VCC2="5V_PA", VCC3="5V_PA")
    c.two("R1201", R("27R 0.1W"), "5V_PA", "PA_V1")         # the data sheet's, for a 5 V supply, and its tenth of a watt; 0 ohm at 3.4 V
    c.filtered("PA_V1", "5V_PA", 1.2)
    c.two("C1202", C("100n"), "PA_V1", "GND")
    c.two("C1203", C("100n"), "5V_PA", "GND")
    for k, (a, b) in enumerate((("C1204", "R1202"), ("C1206", "R1203"))):       # at pin 18, at pin 9: 10 uF, and 220 pF damped by 2 ohm
        c.two(a, C("10u 16V", "0805"), "5V_PA", "GND")
        c.two("C%d" % (int(a[1:]) + 1), C("220p"), "5V_PA", "PA_D%d" % (k + 1))
        c.two(b, R("2R"), "PA_D%d" % (k + 1), "GND")
    c.two("R1204", R("27k4"), "PA_DET", "GND")
    c.two("C1208", C("220p"), "PA_DET", "GND")
    c.two("C1209", C("10p RF"), "PA_OUT", "PA_F")
    c.add("FL2", lib.lpf(), IN="PA_F", GND="GND", OUT="TX_SW")
    c.two("R1301", R("10k"), "TX_SW", "GND")                # the switch wants 0 V on its RF pins
    c.add("U13", lib.pe42442(), VDD="3V3_D", V1="TX_SEL0_R", V2="TX_SEL1_R", V3="GND", VSS_EXT="GND", GND="GND", EP="GND",
          RFC="TX_SW", RF1="TX_H", RF2="TX_V", RF3="TX_NC", RF4="TX_LOAD")
    c.two("C1301", C("100n"), "3V3_D", "GND")
    c.two("C1302", C("100p"), "3V3_D", "GND")
    c.two("R1302", R("49R9 0.2W"), "TX_NC", "GND")          # an 0402: the amplifier is never on with the switch here (HEAD_INTERFACE.md)
    c.two("C1303", C("10p RF"), "TX_H", "ANT_H")
    c.two("C1304", C("10p RF"), "TX_V", "ANT_V")
    c.two("R1303", R("10k"), "ANT_H", "GND")                # an antenna or a lead may be charged, and behind a 10 pF capacitor it would stay so
    c.two("R1304", R("10k"), "ANT_V", "GND")
    c.add("J1", lib.sma(), SIG="ANT_H", GND="GND")
    c.add("J2", lib.sma(), SIG="ANT_V", GND="GND")


def calibration(c):
    """The switch's fourth way is the dummy load, and a sample of it goes to both receivers' inputs. The path is 2 ns long, so its echo
    beats at 500 Hz and the IF's high-pass would remove it: the sample is therefore chopped at some 500 kHz, and comes out of the
    receivers as a line there, with the amplitude and phase of the whole chain across the sweep. A switch that takes 0.1 us does it."""
    c.block = "calibration"
    # The dummy load: a ladder that uses the power up step by step, 43 ohm at DC with the tap. A resistor to ground is a load at 5.8 GHz only as far as its own nanohenry and its lands
    # let it be one: two of 100 ohm in 0805 returned 3 dB, four of 200 ohm in 0402 8 dB, both solved (docs/reviews/2026-12-28-field.md). No part of the
    # ladder takes more than 28 % of the power. Four of a fifth of a watt (a sixteenth until 2026-12-29) and one of a tenth, in 0402: half a watt, 27 dBm, at most into this throw, set by R1402, of
    # which nobody in stock has a stronger one
    c.two("R1401", R("200R 0.2W"), "TX_LOAD", "GND")
    c.two("R1402", R("16R5"), "TX_LOAD", "LOAD_A")
    c.two("R1405", R("100R 0.2W"), "LOAD_A", "GND")
    c.two("R1406", R("22R 0.2W"), "LOAD_A", "LOAD_B")
    c.two("R1407", R("49R9 0.2W"), "LOAD_B", "GND")
    c.two("R1403", R("1k"), "TX_LOAD", "CAL_A")             # about 25 dB down
    c.two("C1401", C("10p RF"), "CAL_A", "CAL_B")
    c.add("U14", lib.sky13351(), IN="CAL_B", OUT1="CAL_C", OUT2="CAL_P", GND="GND", VCTL1="CHOP_N", VCTL2="CHOP")     # VCTL2 high: OUT1. At rest OUT2, the load
    c.two("C1402", C("10p RF"), "CAL_P", "CAL_Q")
    c.two("R1404", R("49R9"), "CAL_Q", "GND")
    c.two("C1403", C("10p RF"), "CAL_C", "CAL_D")
    c.two("C1404", C("100p"), "CHOP", "GND")
    c.two("C1405", C("100p"), "CHOP_N", "GND")
    star(c, 141, "CAL_D", "CAL_1", "CAL_2")
    for k in (1, 2):
        c.two("R%d" % (1420 + k), R("49R9"), "CAL_%d" % k, "GND")
        c.two("R%d" % (1430 + k), R("1k"), "CAL_%d" % k, "ANT_R%d" % k)
    c.add("U15", lib.lvc2g04(), VCC="3V3_D", GND="GND", **{"1A": "CAL_CHOP_R", "1Y": "CHOP_N", "2A": "CHOP_N", "2Y": "CHOP"})
    c.two("C1501", C("100n"), "3V3_D", "GND")


def receiver(c, k):
    """One receiver: a filter that keeps Wi-Fi and the control link out of the amplifier, one low-noise amplifier (a second would only bring
    the transmitter's own leakage nearer the mixer's limit), and an I/Q mixer whose oscillator is the transmitted sweep."""
    c.block = "receiver %d" % k
    n = 10 * (k + 1)
    ant = "ANT_R%d" % k
    c.add("J%d" % (k + 2), lib.sma(), SIG=ant, GND="GND")
    c.two("D%d" % n, lib.esd_rf(), ant, "GND")
    c.add("FL%d" % n, lib.bpf(), IN=ant, GND="GND", OUT="RX%d_F" % k)
    amplifier(c, "U%d" % (n + 1), "RX%d_F" % k, "RX%d_A" % k)
    c.add("T%d" % n, lib.balun(), UNBAL="RX%d_A" % k, BAL1="RX%d_BP" % k, BAL2="RX%d_BN" % k, GND="GND")
    c.add("T%d" % (n + 1), lib.balun(), UNBAL="LO_%d" % k, BAL1="LO%d_BP" % k, BAL2="LO%d_BN" % k, GND="GND")
    # The oscillator's two legs arrive the other way round. Balun and mixer both number their pins anticlockwise, so on one face a straight
    # pair meets pin for opposite pin; crossing it would cost two vias at 5.8 GHz. Turned over, the oscillator only changes the sign of I and
    # of Q together, in both receivers alike, and an image does not know it.
    d = "U%d" % (n + 2)
    m = n + 2
    # 1.5 pF where the demodulator's data sheet draws 100 pF: CostasLink-FMC's value, and until measured it is theirs. The reason it can
    # have: with the half nanohenry of an 0402 (an estimate) 1.5 pF is in series resonance near 5.8 GHz and is the smallest impedance a
    # capacitor of that size can be there; 100 pF is 18 ohm of inductance. As an ideal capacitor it would be 18.8 ohm and cost 0.3 dB.
    c.two("C%d01" % m, C("1p5 RF"), "RX%d_BP" % k, "RX%d_P" % k)
    c.two("C%d02" % m, C("1p5 RF"), "RX%d_BN" % k, "RX%d_N" % k)
    c.two("C%d03" % m, C("10p RF"), "LO%d_BP" % k, "LO%d_P" % k)
    c.two("C%d04" % m, C("10p RF"), "LO%d_BN" % k, "LO%d_N" % k)
    c.add(d, lib.adl5380(), GND1="GND", GND2="GND", GND3="GND", GND4="GND", EP="GND", VCC1="5V_RX", VCC2="5V_RX", VCC3="5V_RX", ENBL="GND",
          ADJ=None, NC=None, RFIP="RX%d_P" % k, RFIN="RX%d_N" % k, LOIP="LO%d_N" % k, LOIN="LO%d_P" % k,
          IHI="I%d_HI" % k, ILO="I%d_LO" % k, QHI="Q%d_HI" % k, QLO="Q%d_LO" % k)
    for j in range(3):
        c.two("C%d1%d" % (m, j + 1), C("100n"), "5V_RX", "GND")
        c.two("C%d2%d" % (m, j + 1), C("100p"), "5V_RX", "GND")
    if_amplifier(c, "U%d" % (n + 3), "I%d" % k)
    if_amplifier(c, "U%d" % (n + 4), "Q%d" % k)


def if_amplifier(c, ref, name):
    """From the mixer to the connector: two high-pass poles near 90 kHz, which take the leakage (a few kHz) down by 73 dB and leave the ground
    alone (straight below from 110 m it beats at 194 kHz and loses 1.6 dB); 29 dB of gain; one low-pass pole at 5.6 MHz, which is not an
    anti-alias filter: the digitizer adds three more. C0G throughout, because X7R capacitors are microphones. Out: 0 V
    in the middle, 4 V each way between the legs at the converter's full scale, 50 ohm in each leg."""
    n = ref[1:]
    a = "A%s" % n
    for leg, k, inp, out in (("HI", 1, "P", "N"), ("LO", 2, "N", "P")):       # the feedback crosses: IN+ to OUT-
        c.two("C%s0%d" % (n, k), C("10n C0G", "0603"), "%s_%s" % (name, leg), "%s_C%d" % (a, k))
        c.two("R%s0%d" % (n, k), R("150R"), "%s_C%d" % (a, k), "%s_I%s" % (a, inp))
        c.two("R%s1%d" % (n, k), R("5k1"), "%s_F%s" % (a, out), "%s_I%s" % (a, inp))
        c.two("C%s1%d" % (n, k), C("5p6 RF"), "%s_F%s" % (a, out), "%s_I%s" % (a, inp))
    c.two("C%s24" % n, C("10p RF"), a + "_IP", a + "_IN")   # without it the 5.6 pF make this an oscillator near 765 MHz (sim/if_stability.py)
    c.add(ref, lib.ths4541(), **{"IN+": a + "_IP", "IN-": a + "_IN", "FB-": a + "_FN", "FB+": a + "_FP", "OUT+": a + "_OP", "OUT-": a + "_ON",
                                "Vocm": a + "_CM", "PD": "5V_RX", "Vs+": "5V_RX", "Vs-": "GND", "EP": "GND"})
    c.two("C%s21" % n, C("100n"), a + "_CM", "GND")
    c.two("C%s22" % n, C("100n"), "5V_RX", "GND")
    c.two("C%s23" % n, C("1u"), "5V_RX", "GND")
    for k, leg in ((1, "P"), (2, "N")):
        c.two("R%s3%d" % (n, k), R("49R9"), "%s_O%s" % (a, leg), "%s_H%s" % (a, leg))
        c.two("C%s3%d" % (n, k), C("3n3 C0G", "0603"), "%s_H%s" % (a, leg), name + leg)
        c.two("R%s4%d" % (n, k), R("536R"), name + leg, "GND")
    c.pair(name, name + "P", name + "N")
    jack = {"I1": "J7", "Q1": "J8", "I2": "J9", "Q2": "J10"}[name]
    c.add(jack, lib.mmcx(), SIG=name + "P", GND="GND")      # one leg, for the bench: half the pair's voltage


def housekeeping(c):
    """What the digitizer reads to know which head it has and how it is: a serial number and calibration, the temperature beside the amplifier,
    the amplifier's own power detector, the tuning voltage (the loop's whole health in one number) and two supplies."""
    c.block = "housekeeping"
    c.add("U51", lib.eui48(), VCC="3V3_D", VSS="GND", A0="GND", A1="GND", SCL="SCL", SDA="SDA")             # 0x50
    c.two("C5101", C("100n"), "3V3_D", "GND")
    c.add("U52", lib.tmp1075(), **{"V+": "3V3_D", "GND": "GND", "A0": "GND", "A1": "GND", "A2": "GND", "SCL": "SCL", "SDA": "SDA", "ALERT": None})   # 0x48
    c.two("C5201", C("100n"), "3V3_D", "GND")
    c.add("U53", lib.ads1115(), VDD="3V3_D", GND="GND", ADDR="3V3_D", ALERT=None, SCL="SCL", SDA="SDA", AIN0="PA_DET", AIN1="MON_TUNE",
          AIN2="MON_V6", AIN3="MON_9V")                                                                                     # 0x49
    c.two("C5301", C("100n"), "3V3_D", "GND")
    for k, (src, node) in enumerate((("LF_OUT", "MON_TUNE"), ("V6", "MON_V6"), ("9V0", "MON_9V"))):         # each divided by three
        c.two("R53%d1" % (k + 1), R("100k"), src, node)
        c.two("R53%d2" % (k + 1), R("49k9"), node, "GND")
        c.two("C53%d1" % (k + 1), C("100n"), node, "GND")
    c.two("R5101", R("4k7"), "3V3_D", "SDA")
    c.two("R5102", R("4k7"), "3V3_D", "SCL")


def shields(c):
    """Three cans. The oscillator must not hear the amplifier it drives, nor the receivers either of them; and what the digitizer
    switches stays outside all three."""
    c.block = "shields"
    for ref, kind in (("SH1", "BMI-S-205-F"), ("SH2", "BMI-S-203-F"), ("SH3", "BMI-S-205-F")):      # transmitter, synthesizer, receivers
        c.add(ref, lib.shield(kind), FRAME="GND")


REST = ("SCK", "MOSI", "PLL_LE", "ATT_LE", "RAMP_TRIG", "PA_EN", "CAL_CHOP", "TX_SEL0", "TX_SEL1")


def connector(c):
    """Forty pins at 2.54 mm: a bench cable of loose leads fits it as well as the digitizer does. 330 ohm in every line that comes in: a line
    held high while this board has no supply can push 10 mA and no more. 10 k to ground behind it: with no digitizer, or one not yet configured,
    the transmitter is off, on its dummy load, at full attenuation."""
    c.block = "connector"
    conn = {n: n for n in set(lib.HEADER.values())}
    c.add("J20", lib.header(), **conn)
    for k, net in enumerate(REST):
        c.two("R20%d1" % (k + 1), R("330R"), net, net + "_R")
        c.two("R20%d2" % (k + 1), R("10k"), net + "_R", "GND")
        c.must_rest_low(net + "_R", "nothing drives it until the digitizer is configured")
    for k, net in enumerate(("MISO", "RAMP_FLAG", "LOCK")):
        c.two("R21%d1" % (k + 1), R("100R"), net + "_R", net)


# the 50 ohm lines (and their halves behind a balun): drawn wide, routed as solved lines
RF_PATTERNS = (r"VCO|BUF_IN|BUF_OUT|SYN|SYN_J|FIN_T|FIN|LO|LO_[12]|STAR_\d+|LNA\d+_[IO]|TX_(A|B|C|SW|H|V|LOAD)|PA_(IN|OUT|F)|LOAD_[AB]|CAL_[A-DPQ12]"
               r"|ANT_(H|V|R1|R2)|RX\d_\w+|LO\d_\w+")


def rf_nets(c):
    return sorted(n for n in c.nets if re.fullmatch(RF_PATTERNS, n))


STATES = [dict(name="running"), dict(name="digitizer not configured", configured=False),
          dict(name="head unpowered", off=("V6", "V12", "V12F")),
          # the bench: a controller on its own supply, and nothing yet (or no longer) on the head's. docs/HEAD_INTERFACE.md forbids
          # a high line then; this state says what happens if one is high all the same
          dict(name="head unpowered, its controller powered and driving", off=("V6", "V12", "V12F"), outside=True)]


# loads that reach their part through a choke, not a supply pin: qpl9503, 56 mA typical and 90 at most, each
EXTRA = {"5V_RX": [("three QPL9503", 3 * 65.0)]}


# What each control pin must be at with the header open and the supplies up, by the pin and not by the net's name: a net of the
# right name on the wrong pin passes every rule that reads names. Each line is a reading of a truth table or of a data sheet's
# rule, made once here. (After tools/prove_circuit.py, 2026-12-24: the chopper's two lines exchanged, which the first review had
# found by eye, passed this file's check, and so did the amplifier's enable tied to its supply.)
AT_REST = [("U12", "PA_EN", 0, "the amplifier is off (QPA9501: enable low)"),
           ("U14", "VCTL1", 1, "the calibration signal ends in its load (SKY13351: VCTL1 high and VCTL2 low is IN to OUT2)"),
           ("U14", "VCTL2", 0, "the calibration signal ends in its load"),
           ("U13", "V1", 0, "the transmitter is on the dummy load (PE42442: V1, V2, V3 low is RF4)"),
           ("U13", "V2", 0, "the transmitter is on the dummy load"),
           ("U13", "V3", 0, "the transmitter is on the dummy load"),
           ("U11", "LE", 0, "no attenuator word is latched"),
           ("U1", "LE", 0, "no synthesizer word is latched"),
           ("U1", "TRIG1", 0, "no sweep is triggered"),
           ("U1", "CE", 1, "the synthesizer can be programmed (LMX2491: CE high)")]
STRAP_47 = {"6P4V2": 6.4, "6P4V1": 6.4, "3P2V": 3.2, "1P6V": 1.6, "0P8V": 0.8, "0P4V": 0.4, "0P2V": 0.2, "0P1V": 0.1}   # tps7a47, table 1
VFB_49 = 1.185                                                                                                         # tps7a49, 6.5


def _net(c, ref, name):
    p = c.parts[ref]
    return [p.net.get(str(q.num)) for q in p.type.pins if q.name == name]


def _grounded(c, net):
    """Ground, or joined to it by a fitted resistor of 10 ohm or less."""
    if net == "GND":
        return True
    for ref, num in c.nets.get(net, []) if net else ():
        p = c.parts[ref]
        if p.type.prefix == "R" and not p.dnp and len(p.type.pins) == 2 and (model.ohms(p.value) or 0) <= 10 \
                and [v for k, v in p.net.items() if k != num][0] == "GND":
            return True
    return False


def _between(c, a, b):
    """The fitted resistors that join two nets: ohms."""
    return [model.ohms(p.value) for p in c.parts.values()
            if p.type.prefix == "R" and not p.dnp and len(p.type.pins) == 2 and sorted(map(str, p.net.values())) == sorted((a, b))]


def _volts(c, net, st):
    """(lowest, highest) of a net that is a supply or ground, or None."""
    if net == "GND":
        return (0.0, 0.0)
    return c.rail_range(net, st) if net in c.rails or net in c.derived else None


def _rest(c, net, st, seen=()):
    """0 or 1: what a net sits at with the header open, from resistors to supplies and ground and from the inverters. None: cannot tell."""
    if net is None or net in seen:
        return None
    v = _volts(c, net, st)
    if v is not None:
        return 1 if v[0] > 1.0 else 0
    for ref, num in c.nets.get(net, []):
        p = c.parts[ref]
        name = c.pin(ref, num).name
        if p.type.value == "SN74LVC2G04" and name.endswith("Y"):
            a = _rest(c, _net(c, ref, name[0] + "A")[0], st, seen + (net,))
            return None if a is None else 1 - a
    got = set()
    for ref, num in c.nets.get(net, []):
        p = c.parts[ref]
        if p.type.prefix == "R" and not p.dnp and len(p.type.pins) == 2:
            got.add(_rest(c, [v for k, v in p.net.items() if k != num][0], st, seen + (net,)))
    got.discard(None)
    return got.pop() if len(got) == 1 else None


def settings(c):
    """What the model takes on trust, proved from the netlist: each regulator's voltage from its own pins or divider, its enable,
    which way round each diode is, that the header's pins carry the nets they are named for, the clock pair's sense, and
    each control pin's level at rest. [(level, rule, text)]"""
    bad = []
    run = STATES[0]
    say = lambda rule, text: bad.append(("error", rule, text))
    for ref, p in c.parts.items():
        v = p.type.value
        if p.dnp:
            continue
        got = None
        if v == "TPS7A4700":
            got = 1.4 + sum(w for name, w in STRAP_47.items() if _grounded(c, _net(c, ref, name)[0]))
        elif v == "TPS7A4901":
            top, bottom = _between(c, _net(c, ref, "OUT")[0], _net(c, ref, "FB")[0]), _between(c, _net(c, ref, "FB")[0], "GND")
            if len(top) != 1 or len(bottom) != 1:
                say("regulator set", "%s: %d resistors from OUT to FB and %d from FB to ground: one of each is wanted" % (ref, len(top), len(bottom)))
            else:
                got = VFB_49 * (1 + top[0] / bottom[0])
        elif v.startswith("LP5907-"):
            got = float(v.split("-")[1])
        if got is not None:
            rail = _net(c, ref, "OUT")[0]
            want = c.rails[rail].nom if rail in c.rails else None
            if want is None or abs(got - want) > 0.015 * want:
                say("regulator set", "%s: its pins and resistors make %.2f V on %s, which is declared as %s V" % (ref, got, rail, want))
            en = _net(c, ref, "EN")[0]
            lo = _volts(c, en, run)
            vih = next(q for q in p.type.pins if q.name == "EN").spec["vih"].v
            if lo is None or lo[0] < vih:
                say("regulator set", "%s: its enable is on %s, which is not a supply above %.1f V: the regulator is off" % (ref, en, vih))
        names = [q.name for q in p.type.pins]
        if sorted(names) == ["A", "K"]:
            for st in STATES:
                a, k = _volts(c, _net(c, ref, "A")[0], st), _volts(c, _net(c, ref, "K")[0], st)
                if a and k and a[0] > k[1] + 0.3:
                    say("diode", "[%s] %s conducts forward from %s to %s" % (st["name"], ref, _net(c, ref, "A")[0], _net(c, ref, "K")[0]))
                    break
        if v == "2x20":
            for q in p.type.pins:
                net = p.net.get(str(q.num))
                if net is not None and net != q.name:
                    say("header", "%s pin %s is named %s and carries %s" % (ref, q.num, q.name, net))
        if v == "SN65LVDS1":                                         # lib: Y is true, Z inverted
            for name, pn, nn in c.pairs:
                y, z = _net(c, ref, "Y")[0], _net(c, ref, "Z")[0]
                if {y, z} == {pn, nn} and (y, z) != (pn, nn):
                    say("pair polarity", "%s: %s drives %s from Y and %s from Z: the wrong way round" % (name, ref, y, z))
    idle = next(s for s in STATES if s.get("configured") is False)
    for ref, name, want, why in AT_REST:
        for net in _net(c, ref, name):
            got = _rest(c, net, idle)
            if got != want:
                say("at rest", "%s %s (on %s) rests %s, and must rest %s: %s"
                    % (ref, name, net, {0: "low", 1: "high", None: "at a level this check cannot tell"}[got], "high" if want else "low", why))
    return bad


def build():
    c = model.Circuit("DroneSAR-C")
    for blk in (rails, power, clock, synthesizer, transmitter, calibration):
        blk(c)
    receiver(c, 1)
    receiver(c, 2)
    housekeeping(c)
    connector(c)
    shields(c)
    return c


def main():
    c = build()
    found = list(c.check(STATES))
    found += settings(c)
    print("at each regulator's output, uF, and with what is behind it: " + ", ".join("%s %.1f, %.1f" % (k, v[1], v[2]) for k, v in c.output_uf().items()))
    for f in found:
        print("%-8s %-16s %s" % f)
    print("\nrail      volts          what it carries, mA (typical)")
    for k, v in c.tree(EXTRA).items():
        r = c.rails.get(k)
        print("  %-8s %s %s" % (k, "%.2f to %.2f" % (r.lo, r.hi) if r else "", {
            a: (round(b, 1) if isinstance(b, float) else b) for a, b in v.items() if not isinstance(b, (list, dict))}))
    blocks = {}
    for p in c.parts.values():
        blocks[p.block] = blocks.get(p.block, 0) + 1
    print("\n" + ", ".join("%s %d" % kv for kv in blocks.items()))
    missing = sorted({"%s|%s|%s" % (p.type.prefix, p.type.value, p.type.footprint) for p in c.parts.values()
                      if p.type.prefix in "RCL" and not p.type.lcsc})
    if missing:
        print("no JLCPCB code yet: " + ", ".join(missing))
    errors = sum(f[0] == "error" for f in found)
    print("%d parts, %d nets, %d errors, %d other findings" % (len(c.parts), len(c.nets), errors, len(found) - errors))
    os.makedirs(os.path.join(os.path.dirname(HERE), "build"), exist_ok=True)
    c.dump(os.path.join(os.path.dirname(HERE), "build", "model.json"), EXTRA)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
