#!/usr/bin/env python3
"""DroneSAR-D, block by block, on the head's typed model (head/gen/model.py).

    python3 digitizer/gen/circuit.py         check it, print the power tree, write digitizer/build/model.json

The front end's values are sim/digitizer_frontend.py's and the supplies' are sim/digitizer_power.py's: change them there first. What each block is
for, and what it was chosen over, is docs/DIGITIZER.md.

References. A part that serves one chip carries its number: C2101 and R2102 are U21's.
  J1 battery, F1 fuse, Q1 reverse polarity, D1 suppressor, U8 battery monitor; U1 6 V, U2 3.3 V, U3 1.1 V, U4 1.8 V analog, U5 1.8 V digital, U6 2.5 V
  U7 the switch for the head's 6 V, J2 the head
  U20 clock buffer; U21 converter for I1 and Q1, U22 for I2 and Q2; U31 to U34 their drivers, I1 I2 Q1 Q2
  U10 FPGA, U11 its memory, Y1 its own 25 MHz; U40 Ethernet with Y2, J3 its jack; U50 USB with Y3, U51 its settings, J4 the cable
  U60 motion sensor, U61 and U62 slow ADCs, U63 serial number; J5 GNSS, J6 autopilot (listening only), U64 its buffer; J7 JTAG, J8 spare
"""
import copy
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dlib as D                                                        # noqa: E402
import fpga                                                             # noqa: E402
import lib as H                                                         # noqa: E402  (the head's)
import model                                                            # noqa: E402
import wires                                                            # noqa: E402
from dlib import C, R                                                   # noqa: E402
from model import Pin, PartType, IN, OUT, NC, GND, PAS, Level           # noqa: E402

model.Circuit.ENABLE_PINS = dict(model.Circuit.ENABLE_PINS, THS4521=("PD", True))


def rails(c):
    c.rail("VIN", 14.8, lo=12.0, hi=25.2, source="the battery, 4S empty to 6S full")
    c.filtered("VIN_F", "VIN", drop=0.1)                                # after the fuse
    c.filtered("VIN_P", "VIN", drop=0.3)                                # after the transistor
    c.filtered("VBAT", "VIN", drop=0.35)                                # after the shunt
    c.filtered("VBAT_H", "VIN", drop=0.4)                               # to the head's pin 40, behind 20 ohm at most and 10 mA
    c.rail("VBUS", 5.0, lo=4.4, hi=5.5, source="the USB cable: it supplies nothing here")


def bypass(c, first, rail, values):
    """Capacitors from `rail` to ground, numbered from `first`."""
    for k, v in enumerate(values):
        c.two("C%d" % (first + k), v, rail, "GND")


def power(c):
    """Battery to 6.12 V, and from that 3.3 V and 1.1 V. All three converters run on the head's clock over a whole number once the FPGA is up, so their
    ripple is the same in every sweep (sim/digitizer_power.py); before that each runs on its own resistor."""
    c.block = "power"
    c.add("J1", D.xt60(), PLUS="VIN", MINUS="GND")
    c.two("F1", D.fuse(), "VIN", "VIN_F")
    c.add("Q1", D.sqd50p06(), D="VIN_F", S="VIN_P", G="Q1_G")
    c.add("D3", D.diode("BZT52C12"), K="VIN_P", A="Q1_G")               # the gate stands 20 V and a 6S pack is 25
    c.two("R101", R("100k"), "Q1_G", "GND")
    c.two("R102", D.shunt("10m", "RLM12FTCMR010", "C188070"), "VIN_P", "VBAT")
    c.add("D1", D.diode("SMDJ26A"), K="VBAT", A="GND")                  # behind the transistor, so that a pack put in backwards does not blow the fuse
    c.add("C101", D.polar("100u 50V", "JVJ50V100M6x8", "C46550415", "Capacitor_SMD:CP_Elec_6.3x7.7"), PLUS="VBAT", MINUS="GND")
    bypass(c, 102, "VBAT", [C("4u7 50V", "1206"), C("4u7 50V", "1206"), C("100n 50V", "0603")])
    # 6.12 V
    c.add("U1", D.tps54560(), VIN="VBAT", BOOT="U1_BOOT", SW="U1_SW", EN="U1_EN", **{"RT/CLK": "U1_RT"}, FB="U1_FB", COMP="U1_COMP", GND="GND", EP="GND")
    c.regulator("U1", "SW", "V6", 6.12, 0.025, "VIN", kind="buck", dropout=0.8, imax=5000, eff=0.87)
    c.two("R111", R("301k"), "VBAT", "U1_EN")
    c.two("R112", R("40k2"), "U1_EN", "GND")                            # starts at 9.8 V, at 11.1 with the worst U1: an empty 4S pack is 12.0 (two reviewers, 2026-12-25: 36k5 could ask 12.1)
    c.two("C111", C("100n 50V", "0603"), "U1_BOOT", "U1_SW")
    c.add("D2", D.diode("B560C"), K="U1_SW", A="GND")
    c.two("L1", D.coil("10u", "FXL0630-100-M", "C167223", "Inductor_SMD:L_Changjiang_FXL0630"), "U1_SW", "V6")
    bypass(c, 112, "V6", [C("22u 25V", "1210")] * 4)
    c.two("R113", R("66k5"), "V6", "U1_FB")
    c.two("R114", R("10k"), "U1_FB", "GND")
    c.two("R115", R("22k1"), "U1_COMP", "U1_CC")
    c.two("C116", C("4n7"), "U1_CC", "GND")
    c.two("C117", C("22p"), "U1_COMP", "GND")
    c.two("R116", R("200k"), "U1_RT", "GND")
    # a pulse of 60 to 100 ns and not a square: through a capacitor a square centres on ground, and falls 1.4 V under the pin's rating. No part leads from
    # the FPGA's pin to R116 but this one, so that a pin resting high or low does nothing (figure 27 of tps54560 would let it hold the 6 V converter's timing)
    c.two("C118", C("18p"), "SYNC6", "U1_RT")
    # the two small ones
    for ref, rail, volts, top, ma, l, code in (("U2", "3V3", 3.3, "14k7", 3000, "FXL0420-4R7-M", "C167208"), ("U3", "1V1", 1.1, "1k78", 3000, "FXL0420-2R2-M", "C167206")):
        n = int(ref[1:]) * 100
        c.add(ref, D.tps62913(), **{"EN/SYNC": ref + "_EN", "S-CONF": ref + "_CONF", "NR/SS": ref + "_SS"}, SW=ref + "_SW", VO=rail, PGND="GND", PSNS="GND",
              PG=None, VIN="V6", FB=ref + "_FB")
        c.regulator(ref, "SW", rail, volts, 0.03, "V6", kind="buck", dropout=0.8, imax=ma, eff=0.88)
        c.two("R%d" % (n + 1), R("5k1"), "V6", ref + "_EN")             # 1.58 V: on, before the FPGA and without it
        c.two("R%d" % (n + 2), R("1k78"), ref + "_EN", "GND")
        # the clock comes through a capacitor: 10 us of low at this pin is a shutdown, and U2 feeds the FPGA that would be holding it low
        c.two("C%d" % (n + 7), C("3n3"), {"U2": "SYNC3", "U3": "SYNC1"}[ref], ref + "_SY")
        c.two("R%d" % (n + 3), R("100R"), ref + "_SY", ref + "_EN")
        c.two("R%d" % (n + 4), R("9k31"), ref + "_CONF", "GND")         # 1 MHz, no spreading, takes a clock of 0.9 to 1.2 MHz
        c.two("R%d" % (n + 5), R(top), rail, ref + "_FB")
        c.two("R%d" % (n + 6), R("4k7"), ref + "_FB", "GND")
        c.two("C%d" % (n + 1), C("470n"), ref + "_SS", "GND")
        c.two("L%d" % (n // 100), D.coil("4u7" if ref == "U2" else "2u2", l, code, "Inductor_SMD:L_Changjiang_FXL0420"), ref + "_SW", rail)
        bypass(c, n + 2, "V6", [C("22u 25V", "1210"), C("100n")])
        bypass(c, n + 4, rail, [C("22u 10V", "0805")] * 3)
    # the quiet ones
    for ref, part, rail, volts, ma, drop in (("U4", D.tps7a2018, "1V8A", 1.8, 300, 0.2), ("U5", D.tps7a2018, "1V8D", 1.8, 300, 0.2), ("U6", D.lp5907_25, "2V5", 2.5, 250, 0.25)):
        n = int(ref[1:]) * 100
        c.add(ref, part(), IN="3V3", EN="3V3", GND="GND", OUT=rail)
        c.regulator(ref, "OUT", rail, volts, 0.02, "3V3", dropout=drop, imax=ma)
        c.two("C%d" % (n + 1), C("1u"), "3V3", "GND")
        c.two("C%d" % (n + 2), C("1u"), rail, "GND")


def head_supply(c):
    """The head's 6 V behind a switch with a current limit: nothing on the head is alive until the FPGA says so, and a short there does not take the
    digitizer down with it. The bead keeps the converter's edges from the head; the two capacitors after it feed the amplifier's steps."""
    c.block = "head supply"
    c.two("FB1", D.bead("120R 6A"), "V6", "V6_S")
    c.filtered("V6_S", "V6", drop=0.03)
    bypass(c, 701, "V6_S", [C("22u 25V", "1210"), C("22u 25V", "1210"), C("100n")])
    c.add("U7", D.tps259470(), IN="V6_S", OUT="V6H", GND="GND", ILM="U7_ILM", DVDT="U7_DVDT", ITIMER="U7_ITIMER", OVLO="U7_OVLO", FLT="HEAD_FLT", AUXOFF=None,
          **{"EN/UVLO": "HEAD_EN"})
    c.regulator("U7", "OUT", "V6H", 6.1, 0.03, "V6", kind="switch", dropout=0.12, imax=2300)
    c.two("R701", R("1k33"), "U7_ILM", "GND")                           # about 2.5 A
    c.two("R702", R("45k3"), "V6_S", "U7_OVLO")                         # off above 6.4 to 6.9 V: the head stands 7.0
    c.two("R703", R("10k"), "U7_OVLO", "GND")
    c.two("R704", R("10k"), "HEAD_EN", "GND")
    c.must_rest_low("HEAD_EN", "the head stays dark until the FPGA runs")
    c.two("R705", R("10k"), "3V3", "HEAD_FLT")
    c.two("C704", C("3n3"), "U7_DVDT", "GND")
    c.two("C705", C("2n2"), "U7_ITIMER", "GND")
    # the head's tuning supply, 5 to 10 mA, live whenever the battery is. A fuse that comes back: 100 ohm stood here, which a short would have given 6.8 W, and the head has 100 ohm of its own
    c.two("F2", D.small_fuse(), "VBAT", "VBAT_H")
    c.two("C706", C("22u 25V", "1210"), "V6H", "GND")


def head_connector(c):
    """The head's forty pins, name to name. Nothing is in series here: the head has 330 ohm in every line it receives."""
    c.block = "head"
    nets = {n: n for n in dict.fromkeys(H.HEADER.values())}
    nets.update(V6="V6H", V12="VBAT_H")
    c.add("J2", D.head_socket(), **nets)
    for k, net in enumerate(("MISO", "RAMP_FLAG", "LOCK")):             # with the head off these float
        c.two("R7%d1" % (k + 1), R("100k"), net, "GND")
    c.pair("the head's clock", "CLKP", "CLKN")


def clock(c):
    """One 50 MHz for everything that samples: the head's. A copy of its own, made by the FPGA, is there for the bench without a head."""
    c.block = "clock"
    c.add("U20", D.cdclvd1204(), VCC="2V5_CLK", GND="GND", EP="GND", IN_SEL="U20_SEL", INP0="CLKP", INN0="CLKN", INP1="TEST_CLK_D", INN1="U20_VREF",
          VAC_REF="U20_VREF", OUTP0="CKA_P", OUTN0="CKA_N", OUTP1="CKB_P", OUTN1="CKB_N", OUTP2="CLK50P", OUTN2="CLK50N", OUTP3=None, OUTN3=None)
    c.two("FB20", D.bead("220R 2A"), "2V5", "2V5_CLK")
    c.filtered("2V5_CLK", "2V5", drop=0.03)
    bypass(c, 2001, "2V5_CLK", [C("4u7"), C("100n"), C("100n")])
    c.two("C2004", C("100n"), "U20_VREF", "GND")
    c.two("R2001", R("100R"), "CLKP", "CLKN")
    c.two("R2002", R("1k2"), "CLK_SEL", "U20_SEL")                      # low, and so the head's clock, unless the FPGA lifts it
    c.two("R2003", R("2k7"), "U20_SEL", "GND")
    c.two("R2004", R("120R"), "TEST_CLK", "TEST_CLK_D")                 # 3.3 V down to 2.2 V: the input may not pass its 2.5 V supply
    c.two("R2005", R("240R"), "TEST_CLK_D", "GND")
    c.two("R2006", R("100R"), "CLK50P", "CLK50N")                       # at the FPGA: its own termination wants a 2.5 V bank
    c.pair("the FPGA's 50 MHz", "CLK50P", "CLK50N")
    for k, (ref, tag) in enumerate((("21", "A"), ("22", "B"))):
        c.two("R20%d1" % (k + 1), R("100R"), "CK%s_P" % tag, "CK%s_N" % tag)
        c.two("C20%d1" % (k + 1), C("100n"), "CK%s_P" % tag, "CK%s_PC" % tag)
        c.two("C20%d2" % (k + 1), C("100n"), "CK%s_N" % tag, "CK%s_NC" % tag)
        c.pair("converter %s's clock" % tag, "CK%s_P" % tag, "CK%s_N" % tag)


# which pair of the head goes to which half of which converter. I1 and I2 are on the channel A of each: if the double-rate output could not be switched on
# over the serial port, the two channels that make an image (one receiver's I with the other's) would still arrive
CHANNELS = [("I1", "U31", "U21", "A"), ("Q1", "U33", "U21", "B"), ("I2", "U32", "U22", "A"), ("Q2", "U34", "U22", "B")]


def receivers(c):
    """Four alike: gain of a quarter (more would let the head's amplifiers, at their rails, drive the converters past their rating), one pole in the amplifier, two in the coil and capacitor before the converter (sim/digitizer_frontend.py)."""
    c.block = "receivers"
    c.two("FB30", D.bead("220R 2A"), "3V3", "3V3_DRV")
    c.filtered("3V3_DRV", "3V3", drop=0.03)
    bypass(c, 3001, "3V3_DRV", [C("10u 10V", "0603")])
    c.two("R3001", R("680R"), "1V8A", "VOCM")                           # 1.07 V: over the amplifier's 1.0 V least, inside the converter's 0.5 to 1.3 V
    c.two("R3002", R("1k"), "VOCM", "GND")
    c.two("C3002", C("4u7"), "VOCM", "GND")
    c.two("R3003", R("10k"), "DRV_EN", "GND")
    c.must_rest_low("DRV_EN", "the drivers push into the converters only when those have their supply")
    for name, ref, adc, half in CHANNELS:
        n = ref[1:]
        c.add(ref, D.ths4521(), **{"VIN+": name + "_XP", "VIN-": name + "_XN", "VOUT+": name + "_OP", "VOUT-": name + "_ON", "VS+": "3V3_DRV", "VS-": "GND"},
              VOCM="VOCM", PD="DRV_EN")
        c.two("C%s01" % n, C("100n"), "3V3_DRV", "GND")
        c.two("C%s02" % n, C("100n"), "VOCM", "GND")
        for k, (leg, pin, out) in enumerate((("P", "_XP", "_ON"), ("N", "_XN", "_OP"))):
            c.two("R%s%d1" % (n, k + 1), R("10k"), name + leg, name + pin)
            c.two("R%s%d2" % (n, k + 1), R("2k49"), name + pin, name + out)
            c.two("C%s%d1" % (n, k + 1), C("5p1"), name + pin, name + out)
        for k, (out, node) in enumerate((("_OP", "P"), ("_ON", "N"))):
            c.two("R%s%d3" % (n, k + 1), R("47R"), name + out, name + "_R" + node)
            c.two("L%s%d1" % (n, k + 1), D.coil("2u2 5%", "FHW0805UF2R2JST", "C41651", "Inductor_SMD:L_0805_2012Metric"), name + "_R" + node, name + "_A" + node)
        c.two("C%s31" % n, C("82p 1%"), name + "_AP", name + "_AN")


def converters(c):
    """Two AD9251, their analog supply behind a bead each. Channel B's own outputs are open: both channels leave on channel A's pins, one at each edge."""
    c.block = "converters"
    half = {(adc, h): name for name, ref, adc, h in CHANNELS}
    for ref, tag in (("U21", "A"), ("U22", "B")):
        n = ref[1:]
        av = "1V8A_" + tag
        c.two("FB" + n, D.bead("220R 2A"), "1V8A", av)
        c.filtered(av, "1V8A", drop=0.03)
        a, b = half[ref, "A"], half[ref, "B"]
        data = {"D%dA" % k: "%s_D%d" % (ref, k) for k in range(14)}
        data.update({"D%dB" % k: None for k in range(14)})
        c.add(ref, D.ad9251(), AVDD=av, DRVDD="1V8D", GND="GND", ORA=ref + "_OR", ORB=None, DCOA=ref + "_DCO", DCOB=None, VREF=ref + "_VREF", SENSE="GND",
              VCM=ref + "_VCM", RBIAS=ref + "_RBIAS", SYNC="GND", OEB="GND", PDWN="GND", CSB="ADC_CS" + tag,
              **{"CLK+": "CK%s_PC" % tag, "CLK-": "CK%s_NC" % tag, "VIN+A": a + "_AP", "VIN-A": a + "_AN", "VIN+B": b + "_AP", "VIN-B": b + "_AN",
                 "SCLK/DFS": "ADC_SCLK", "SDIO/DCS": "ADC_SDIO"}, **data)
        bypass(c, int(n) * 100 + 1, av, [C("10u 10V", "0603")] + [C("100n")] * 4)
        bypass(c, int(n) * 100 + 6, "1V8D", [C("4u7")] + [C("100n")] * 4)
        c.two("C%s11" % n, C("1u"), ref + "_VREF", "GND")
        c.two("C%s12" % n, C("100n"), ref + "_VREF", "GND")
        c.two("C%s13" % n, C("100n"), ref + "_VCM", "GND")
        c.two("R%s01" % n, R("10k"), ref + "_RBIAS", "GND")
        c.two("R%s02" % n, R("10k"), "1V8D", "ADC_CS" + tag)
        for k, bit in enumerate(fpga.BITS + ["DCO"]):
            c.two("R%s%d" % (n, 11 + k), R("33R"), "%s_%s" % (ref, bit), "AD%s_%s" % (tag, bit))


def brain(c):
    """The FPGA with its memory and its own 25 MHz: that one runs Ethernet, and watches the head's clock."""
    c.block = "fpga"
    t = D.ecp5(fpga.USE, fpga.VOLTS)
    nets = {s: s for s in fpga.USE}
    nets.update({"VCC": "1V1", "VCCAUX": "2V5", "GND": "GND", "TCK": "TCK", "TMS": "TMS", "TDI": "TDI", "TDO": "TDO", "PROGRAMN": "PROGRAMN", "INITN": "INITN",
                 "DONE": "DONE", "CCLK": "FL_CLK", "CFG_0": "GND", "CFG_1": "3V3", "CFG_2": "GND"})          # 010: it reads its memory itself
    nets.update({"VCCIO" + b: "3V3" if v == "3.3" else "1V8D" for b, v in fpga.VOLTS.items()})
    c.add("U10", t, **nets)
    bypass(c, 1001, "1V1", [C("22u 10V", "0805"), C("4u7"), C("4u7")] + [C("100n")] * 6)
    bypass(c, 1011, "2V5", [C("1u"), C("100n"), C("100n")])                 # not 4u7 (until 2026-12-26): with C602 and what FB20 leads to, U6 had 10.8 uF, and its sheet allows 10
    bypass(c, 1021, "3V3", [C("10u 10V", "0603"), C("4u7")] + [C("100n")] * 9)
    bypass(c, 1041, "1V8D", [C("4u7")] + [C("100n")] * 4)
    for k, (net, v) in enumerate((("PROGRAMN", "4k7"), ("INITN", "4k7"), ("DONE", "4k7"), ("TMS", "4k7"), ("TDI", "4k7"), ("FL_CS", "10k"), ("FL_D2", "10k"), ("FL_D3", "10k"))):
        c.two("R10%02d" % (k + 1), R(v), "3V3", net)
    for k, (net, v) in enumerate((("FL_CLK", "1k"), ("FL_D0", "10k"), ("FL_D1", "10k"))):               # fpga-tn-02039 table 6.1, notes 4 and 6
        c.two("R10%02d" % (k + 12), R(v), "3V3", net)
    c.two("R1009", R("4k7"), "TCK", "GND")
    c.two("C1050", C("100n"), "PROGRAMN", "GND")
    c.add("U11", D.flash(), CS="FL_CS", IO1="FL_D1", IO2="FL_D2", IO3="FL_D3", IO0="FL_D0", CLK="FL_CLK_R", GND="GND", VCC="3V3")
    c.two("R1010", R("33R"), "FL_CLK", "FL_CLK_R")
    c.two("C1101", C("100n"), "3V3", "GND")
    c.add("Y1", D.xo25(), VDD="3V3", GND="GND", EN="3V3", OUT="Y1_OUT")
    c.two("R1011", R("33R"), "Y1_OUT", "CLK25")
    c.two("C1201", C("100n"), "3V3", "GND")
    c.add("J7", D.pin_row(7, ("3V3", "TCK", "TMS", "TDI", "TDO", "USB_RST", "GND")), **{"3V3": "3V3", "TCK": "TCK", "TMS": "TMS", "TDI": "TDI", "TDO": "TDO", "USB_RST": "USB_RST", "GND": "GND"})
    for k in range(4):
        c.two("R13%d1" % (k + 1), R("1k"), "LED%d" % (k + 1), "LED%d_A" % (k + 1))
        c.add("D1%d" % (k + 1), D.led("red" if k == 3 else "green"), A="LED%d_A" % (k + 1), K="GND")
    c.two("R1351", R("1k"), "3V3", "LEDP_A")
    c.add("D15", D.led("green"), A="LEDP_A", K="GND")
    row = {}
    for k in range(8):
        c.two("R14%d1" % (k + 1), R("100R"), "IO%d" % (k + 1), "X%d" % (k + 1))
        row["X%d" % (k + 1)] = "X%d" % (k + 1)
    c.add("J8", D.pin_row(10, ["3V3"] + sorted(row) + ["GND"]), **dict(row, **{"3V3": "3V3", "GND": "GND"}))


def ethernet(c):
    """As on ECP5-2ADC-2DAC, where it runs at a gigabit, with the transformers inside the jack."""
    c.block = "ethernet"
    c.two("FB40", D.bead("600R"), "3V3", "3V3_ETH")
    c.filtered("3V3_ETH", "3V3", drop=0.06)
    lines = {}
    for k, s in enumerate(("TXD0", "TXD1", "TXD2", "TXD3", "TXCTL", "TXC")):
        c.two("R40%02d" % (k + 1), R("22R"), "ETH_" + s, "PHY_" + s)
        lines[s] = "PHY_" + s
    for k, s in enumerate(("RXD0", "RXD1", "RXD2", "RXD3", "RXCTL", "RXC")):
        c.two("R40%02d" % (k + 7), R("22R"), "PHY_" + s, "ETH_" + s)
        lines[s] = "PHY_" + s
    mdi = {"MDI%d%s" % (k, s): "MDI%d%s" % (k, t) for k in range(4) for s, t in (("+", "P"), ("-", "N"))}
    c.add("U40", D.rtl8211f(), AVDD33="3V3_ETH", DVDD33="3V3_ETH", DVDD_RG="3V3", AVDD10="1V0", DVDD10="1V0", REG_OUT="U40_SW", EP="GND", PHYRSTB="PHYRSTB", MDC="ETH_MDC",
          MDIO="ETH_MDIO", INTB="ETH_INT", LED0="ETH_LED0", LED1="ETH_LED1", LED2="ETH_LED2", XTAL_IN="Y2_A", XTAL_OUT="Y2_B", RSET="U40_RSET", **lines, **mdi)
    c.regulator("U40", "REG_OUT", "1V0", 1.0, 0.03, "3V3", kind="buck", dropout=1.0, eff=0.8)
    c.two("L40", D.coil("2u2 power", "SWPA4030S2R2NT", "C279948", "Inductor_SMD:L_Sunlord_SWPA4030S"), "U40_SW", "1V0")
    bypass(c, 4001, "1V0", [C("10u 10V", "0603")] + [C("100n")] * 4)
    bypass(c, 4011, "3V3_ETH", [C("10u 10V", "0603")] + [C("100n")] * 3)
    bypass(c, 4021, "3V3", [C("100n")])
    for k, net in enumerate(("ETH_MDIO", "ETH_INT", "PHY_RXD0", "PHY_RXD1", "PHY_RXD3", "ETH_LED0")):       # the last four are read as settings at its reset
        c.two("R402%d" % (k + 1), R("4k7"), "3V3", net)
    # its reset: low for 10 ms at least (its sheet, 7.17). 4.7 k with 4.7 uF make 20 by themselves, 12 with the capacitor at its least; the FPGA then holds it low again, through 330 ohm, so that its
    # pin does not empty the capacitor with nothing between (until 2026-12-29: 1 uF, 4.4 ms, no resistor. Seen by the session of ECP5-2ADC-2DAC)
    c.two("R4031", R("4k7"), "3V3", "PHYRSTB")
    c.two("C4031", C("4u7"), "PHYRSTB", "GND")
    c.two("R4037", R("330R"), "ETH_RST", "PHYRSTB")
    c.two("R4032", R("2k49"), "U40_RSET", "GND")
    c.two("R4033", R("4k7"), "ETH_LED1", "GND")
    c.two("R4034", R("4k7"), "ETH_LED2", "GND")
    c.two("R4035", R("330R"), "ETH_LED1", "J3_G")
    c.two("R4036", R("330R"), "ETH_LED2", "J3_Y")
    c.add("Y2", D.crystal("25"), X1="Y2_A", X2="Y2_B", GND="GND")
    c.two("C4041", C("18p"), "Y2_A", "GND")
    c.two("C4042", C("18p"), "Y2_B", "GND")
    c.add("J3", D.magjack(), TCT="J3_CT", BS="GND", SHIELD="GND", LEDG_A="J3_G", LEDG_K="GND", LEDY_A="J3_Y", LEDY_K="GND", **mdi)
    c.two("C4051", C("100n"), "J3_CT", "GND")


def usb(c):
    """Programming and a serial line, with ECP5-2ADC-2DAC's three mistakes left out (its REVB rows 12, 13). The chip's reset comes from the cable's own 5 V:
    with no cable, which is every flight, it stays in reset, off the JTAG lines."""
    c.block = "usb"
    c.rail("1V8_USB", 1.8, tol=0.05, source="U50 itself", parent="3V3")
    c.regs["1V8_USB"] = dict(ref="U50", pin="VREGOUT", parent="3V3", kind="ldo", dropout=0.9, imax=150, eff=1.0)
    c.two("FB50", D.bead("600R"), "3V3", "3V3_USB")
    c.filtered("3V3_USB", "3V3", drop=0.05)
    c.add("U50", D.ft2232h(), GND="GND", VCORE="1V8_USB", VREGOUT="1V8_USB", VREGIN="3V3", VCCIO="3V3", VPHY="3V3_USB", VPLL="3V3_USB", OSCI="Y3_A", OSCO="Y3_B",
          REF="U50_REF", DM="USB_DM", DP="USB_DP", TEST="GND", RESET="USB_RST", EEDATA="EE_DATA", EECLK="EE_CLK", EECS="EE_CS", TCK="FT_TCK", TDI="FT_TDI",
          TDO="FT_TDO", TMS="FT_TMS", TXD="UART_TXD", RXD="UART_RXD", RTS="UART_RTS")
    for k, s in enumerate(("TCK", "TDI", "TMS")):
        c.two("R500%d" % (k + 1), R("33R"), "FT_" + s, s)
    c.two("R5004", R("33R"), "TDO", "FT_TDO")
    c.two("R5005", R("12k"), "U50_REF", "GND")
    # not weaker, though 1.1 mA then flows into the chip with the cable in and the board off: an input of this chip may have a pull-up of 40 k inside (its sheet, table 5.3), and with no cable this
    # divider has to hold the pin low against it. 10 k leave 0.7 V at the worst; 47 k would leave 1.8, and the chip would wake on the JTAG lines in flight
    c.two("R5006", R("4k7"), "VBUS", "USB_RST")
    c.two("R5007", R("10k"), "USB_RST", "GND")
    bypass(c, 5001, "1V8_USB", [C("4u7"), C("100n"), C("100n"), C("100n")])
    bypass(c, 5011, "3V3_USB", [C("4u7"), C("100n"), C("100n")])
    bypass(c, 5021, "3V3", [C("4u7")] + [C("100n")] * 4)
    c.add("Y3", D.crystal("12"), X1="Y3_A", X2="Y3_B", GND="GND")
    c.two("C5031", C("27p"), "Y3_A", "GND")
    c.two("C5032", C("27p"), "Y3_B", "GND")
    c.add("U51", D.eeprom93(), DO="EE_DO", DI="EE_DATA", CLK="EE_CLK", CS="EE_CS", VSS="GND", VCC="3V3")
    c.two("R5101", R("2k2"), "EE_DO", "EE_DATA")
    # the first on the memory's side of the 2.2 k (table 3.4 and figure 6.3 of the FT2232H's sheet): on the other side a zero would stand at 0.6 to 0.9 V, where the
    # chip asks for less than 0.8
    for k, net in enumerate(("EE_DO", "EE_CLK", "EE_CS")):
        c.two("R510%d" % (k + 2), R("10k"), "3V3", net)
    c.two("C5101", C("100n"), "3V3", "GND")
    c.add("J4", D.usb_c(), GND="GND", SHIELD="GND", VBUS="VBUS", CC1="CC1", CC2="CC2", **{"D+": "USB_JP", "D-": "USB_JM"})
    c.two("R5201", R("5k1"), "CC1", "GND")
    c.two("R5202", R("5k1"), "CC2", "GND")
    c.add("D5", D.usblc6(), A1="USB_JM", A2="USB_DM", B1="USB_JP", B2="USB_DP", GND="GND", VBUS="VBUS")
    c.two("C5201", C("1u"), "VBUS", "GND")


def navigation(c):
    """What says where the aircraft was: a GNSS module of Jason's on a cable, a motion sensor here, and the autopilot's own stream, listened to."""
    c.block = "navigation"
    ext = dict(voh=Level(v=2.4), vol=Level(v=0.4), out_max=3.6, outside=True)
    c.rail("GNSS_OUT", 3.3, lo=2.7, hi=3.6, source="the module's own logic supply, when it runs from its own USB")
    j5 = D.gh6("GNSS", [(1, "VCC", PAS, {}), (2, "TX", PAS, {}), (3, "RX", OUT, dict(ext)), (4, "PPS", OUT, dict(ext)), (5, "MARK", PAS, {}), (6, "GND", GND, {})])
    c.add("J5", j5, VCC="GNSS_VCC", TX="J5_TX", RX="J5_RX", PPS="J5_PPS", MARK="J5_MARK", GND="GND", MP="GND")
    c.add("D6", D.diode("B5819W"), A="3V3", K="GNSS_VCC")               # a module on its own USB does not feed this board
    c.filtered("GNSS_VCC", "3V3", drop=0.45)
    bypass(c, 6001, "GNSS_VCC", [C("10u 10V", "0603")])
    for k, (a, b) in enumerate((("GNSS_TX", "J5_TX"), ("J5_RX", "GNSS_RX"), ("J5_PPS", "GNSS_PPS"), ("GNSS_MARK", "J5_MARK"))):
        c.two("R600%d" % (k + 1), R("330R"), a, b)
    c.two("R6005", R("100k"), "GNSS_RX", "3V3")
    c.two("R6006", R("100k"), "GNSS_PPS", "GND")
    # the autopilot's telemetry plug: only its transmit line is connected, and it ends in a buffer's input
    j6 = D.gh6("autopilot", [(1, "VCC", NC, {}), (2, "TX", OUT, dict(ext)), (3, "RX", NC, {}), (4, "CTS", NC, {}), (5, "RTS", NC, {}), (6, "GND", GND, {})])
    c.add("J6", j6, TX="J6_TX", GND="GND", MP="GND")
    c.two("R6401", R("4k7"), "J6_TX", "U64_A")
    c.two("R6402", R("100k"), "U64_A", "3V3")
    c.add("U64", D.lvc1g17(), **{"A": "U64_A", "Y": "AP_RX", "VCC": "3V3", "GND": "GND"})
    c.two("C6401", C("100n"), "3V3", "GND")
    c.add("U60", D.ism330(), SDO="IMU_SDO", SDX="GND", SCX="GND", INT1="IMU_INT1", VDDIO="3V3", GND="GND", VDD="3V3", INT2="IMU_INT2", CS="IMU_CS", SCK="IMU_SCK", SDI="IMU_SDI")
    c.two("R6007", R("10k"), "3V3", "IMU_CS")
    bypass(c, 6011, "3V3", [C("100n"), C("100n")])


def housekeeping(c):
    """Every rail can be read over one bus (REVB row 3 of ECP5-2ADC-2DAC: with no such thing, a wrong rail took an evening to find)."""
    c.block = "housekeeping"
    c.two("R6101", R("4k7"), "3V3", "MON_SDA")
    c.two("R6102", R("4k7"), "3V3", "MON_SCL")
    c.add("U8", D.ina237(), VS="3V3", GND="GND", A0="GND", A1="GND", SDA="MON_SDA", SCL="MON_SCL", **{"IN+": "U8_P", "IN-": "U8_N"}, VBUS="VBAT")               # 0x40; VBUS draws 30 uA: behind R802 that read as 30 mA
    c.two("R801", R("10R"), "VIN_P", "U8_P")
    c.two("R802", R("10R"), "VBAT", "U8_N")
    c.two("C801", C("100n 50V", "0603"), "U8_P", "U8_N")
    c.two("C802", C("100n"), "3V3", "GND")
    c.add("U61", H.ads1115(), VDD="3V3", GND="GND", ADDR="GND", ALERT=None, SCL="MON_SCL", SDA="MON_SDA", AIN0="M_V6", AIN1="M_V6H", AIN2="M_3V3", AIN3="M_1V1")     # 0x48
    c.add("U62", H.ads1115(), VDD="3V3", GND="GND", ADDR="3V3", ALERT=None, SCL="MON_SCL", SDA="MON_SDA", AIN0="M_1V8A", AIN1="M_1V8D", AIN2="M_2V5", AIN3="M_ILM")  # 0x49
    bypass(c, 6101, "3V3", [C("100n"), C("100n")])
    for k, (rail, node) in enumerate((("V6", "M_V6"), ("V6H", "M_V6H"), ("3V3", "M_3V3"))):                  # a third of each
        c.two("R611%d" % (k + 1), R("100k"), rail, node)
        c.two("R612%d" % (k + 1), R("49k9"), node, "GND")
        c.two("C611%d" % (k + 1), C("100n"), node, "GND")
    for k, (rail, node) in enumerate((("1V1", "M_1V1"), ("1V8A", "M_1V8A"), ("1V8D", "M_1V8D"), ("2V5", "M_2V5"), ("U7_ILM", "M_ILM"))):
        c.two("R613%d" % (k + 1), R("100k"), rail, node)                # 100 k also keeps the current-limit pin's 50 pF
        c.two("C613%d" % (k + 1), C("100n"), node, "GND")
    c.add("U63", H.eui48(), VCC="3V3", VSS="GND", A0="GND", A1="GND", SCL="MON_SCL", SDA="MON_SDA")           # 0x50: a serial number that is an Ethernet address
    c.two("C6301", C("100n"), "3V3", "GND")
    for k, net in enumerate(("V6", "V6H", "3V3", "1V1", "1V8A", "1V8D", "2V5", "1V0", "GND")):
        c.add("TP%d" % (k + 1), H.test_pad(), **{"1": net})


STATES = [dict(name="running"), dict(name="FPGA not configured", configured=False),
          dict(name="head switched off", off=("V6H",)),
          # the module on its own USB and the autopilot on its battery, with nothing on this board's plug
          dict(name="this board unpowered, module and autopilot alive", off=("VIN",), outside=True)]
EXTRA = {"3V3": [("GNSS module and antenna", 130.0), ("lamps", 6.0)], "VIN": [("head's tuning supply", 8.0)]}


def _nets(c, ref, name):
    return [c.parts[ref].net.get(str(q.num)) for q in c.parts[ref].type.pins if q.name == name]


def _r(c, a, b):
    """The fitted resistor between two nets, ohm. Exactly one is wanted."""
    got = [model.ohms(p.value) for p in c.parts.values()
           if p.type.prefix == "R" and not p.dnp and len(p.type.pins) == 2 and sorted(map(str, p.net.values())) == sorted((a, b))]
    return got[0] if len(got) == 1 else None


def si(value):
    """'22k1' -> 22100.0, '4p3 B' -> 4.3e-12, '10u' -> 1e-05"""
    m = re.match(r"(\d+)([RkMpnum])(\d*)", str(value))
    return float(m.group(1) + "." + (m.group(3) or "0")) * {"R": 1, "k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}[m.group(2)] if m else None


def _from_sim(text, name):
    """A constant assigned at the start of a line, alone or in a list: `RC, CC = 1, 2`."""
    for names, values in re.findall(r"^([A-Z][\w, ]*) = ([^#\n]+)", text, re.M):
        names = [n.strip() for n in names.split(",")]
        if name in names:
            return float(values.split(",")[names.index(name)])
    return float("nan")


def settings(c):
    """What the model takes on trust, proved from the netlist: voltages from their dividers, thresholds against their limits, the header against the head's
    own table, pairs and channels end to end, bus addresses. [(level, rule, text)]"""
    bad = []

    def say(rule, text):
        bad.append(("error", rule, text))

    def span(net):
        return c.rail_range(net, STATES[0])

    def near(rule, what, got, want, tol):
        if got is None or abs(got - want) > tol * abs(want):
            say(rule, "%s is %s and should be %.4g" % (what, "undefined" if got is None else "%.4g" % got, want))

    for ref, rail, vfb in (("U1", "V6", 0.8), ("U2", "3V3", 0.8), ("U3", "1V1", 0.8)):
        fb = _nets(c, ref, "FB")[0]
        top, low = _r(c, rail, fb), _r(c, fb, "GND")
        near("regulator set", "%s by %s's divider" % (rail, ref), None if None in (top, low) else vfb * (1 + top / low), c.rails[rail].nom, 0.012)
    for ref in ("U4", "U5", "U6"):
        if _nets(c, ref, "EN") != ["3V3"]:
            say("regulator set", "%s is not enabled by its input" % ref)
    # the small converters run without the FPGA and in spite of it: EN/SYNC is on over 1.04 V at most (tps62913 6.5), and no resistor leads from it to a pin
    # of the FPGA. The clock's levels there, which ask for a rest near 1.5 V, are in sim/digitizer_power.py
    for ref in ("U2", "U3"):
        en = _nets(c, ref, "EN/SYNC")[0]
        a, b = _r(c, "V6", en), _r(c, en, "GND")
        v = None if None in (a, b) else 5.9 * b / (a + b)
        if v is None or not 1.4 < v < 1.6:
            say("regulator set", "%s's enable rests at %s" % (ref, v))
        reach, more = {en}, True
        while more:
            more = {n for p in c.parts.values() if p.type.prefix in ("R", "L", "FB") and not p.dnp and reach & set(p.net.values()) for n in p.net.values()
                    if n and n not in c.rails and n != "GND"} - reach
            reach |= more
        held = sorted(reach & {n for n in c.parts["U10"].net.values() if n})
        if held:
            say("regulator set", "%s: the FPGA's %s can hold its enable low, and with it the FPGA's own supply" % (ref, ", ".join(held)))
    # the 6 V converter's start over its sheet's limits (tps54560 7.5): 1.1 to 1.3 V at its pin, 0.58 to 1.8 uA out of it, 2.2 to 4.5 uA more once on, 1 % resistors.
    # Every board has to start on an empty 4S pack, 12.0 V less a lead and the parts before it; and it has to stop before V6 falls out of regulation (6.12 and 0.8 V)
    a, b = _r(c, "VBAT", "U1_EN"), _r(c, "U1_EN", "GND")
    if None in (a, b):
        say("regulator set", "U1's start divider is not two resistors")
    else:
        last = 1.3 + 1.01 * a * (1.3 / (0.99 * b) - 0.58e-6)
        least = 1.1 + 0.99 * a * (1.1 / (1.01 * b) - 6.3e-6)
        if not (last < 11.5 and least > 7.0):
            say("regulator set", "U1 may ask %.1f V to start, and may run down to %.1f V" % (last, least))
    # the head's switch: OVLO trips between the most V6 can be and the 7.0 V the head stands
    a, b = _r(c, "V6_S", "U7_OVLO"), _r(c, "U7_OVLO", "GND")
    lo, hi = (None, None) if None in (a, b) else (1.183 * (1 + 0.98 * a / b), 1.223 * (1 + 1.02 * a / b))
    if lo is None or lo < span("V6")[1] or hi > 7.0:
        say("head's supply", "the overvoltage trip is %s to %s V: V6 can be %.2f and the head's most is 7.0" % (lo, hi, span("V6")[1]))
    r = _r(c, "U7_ILM", "GND")
    near("head's supply", "the current limit, A (3334/R)", None if r is None else 3334 / r, 2.5, 0.05)
    # the common mode, with the four amplifiers' 8 uA each: inside the amplifier's 1.0 to 2.3 V and the converter's 0.5 to 1.3 V
    a, b = _r(c, "1V8A", "VOCM"), _r(c, "VOCM", "GND")
    if None in (a, b):
        say("common mode", "VOCM is not a divider of two resistors")
    else:
        rp, k = a * b / (a + b), b / (a + b)
        lo, hi = span("1V8A")[0] * k * 0.992 - 32e-6 * rp, span("1V8A")[1] * k * 1.008 + 32e-6 * rp
        if lo < 1.0 or hi > 1.3:
            say("common mode", "VOCM is %.3f to %.3f V and must stay within 1.0 to 1.3" % (lo, hi))
    # the clock buffer's two divided lines: over its input threshold, never over its supply + 0.2 V
    lo25, hi25 = span("2V5_CLK")
    lo33, hi33 = span("3V3")
    for what, src, node, need in (("IN_SEL", "CLK_SEL", "U20_SEL", 0.7 * hi25), ("the bench clock", "TEST_CLK", "TEST_CLK_D", 1.6)):
        a, b = _r(c, src, node), _r(c, node, "GND")
        k = None if None in (a, b) else b / (a + b)
        if k is None or (lo33 - 0.4) * k * 0.99 < need or hi33 * k * 1.01 > lo25 + 0.2:
            say("clock buffer", "%s: %s of 3.3 V is not between %.2f and %.2f V" % (what, k, need, lo25 + 0.2))
    # diodes: none may conduct from one supply into another, except the one that is meant to
    for ref, p in c.parts.items():
        if sorted(q.name for q in p.type.pins) == ["A", "K"] and "LED" not in p.type.value:
            for st in STATES:
                a, k = c.rail_range(_nets(c, ref, "A")[0], st), c.rail_range(_nets(c, ref, "K")[0], st)
                if a and k and ref != "D6" and a[0] > k[1] + 0.3:
                    say("diode", "[%s] %s conducts from %s to %s" % (st["name"], ref, _nets(c, ref, "A")[0], _nets(c, ref, "K")[0]))
    if (_nets(c, "Q1", "D"), _nets(c, "Q1", "S")) != (["VIN_F"], ["VIN_P"]):
        say("reverse polarity", "Q1's drain must be to the battery and its source to the board")
    # the header, pin by pin, against the head's own table
    want = {n: {"V6": "V6H", "V12": "VBAT_H"}.get(name, name) for n, name in H.HEADER.items()}
    for n, net in want.items():
        if c.parts["J2"].net[str(n)] != net:
            say("header", "J2 pin %d carries %s and the head has %s there" % (n, c.parts["J2"].net[str(n)], net))
    # each channel, end to end: a crossed pair turns the sign, and all four must have the same
    for name, amp, adc, half in CHANNELS:
        walk = [(_r(c, name + "P", x) is not None and _r(c, name + "N", y) is not None and _r(c, x, on) is not None and _r(c, y, op) is not None)
                for x, y, op, on in [(_nets(c, amp, "VIN+")[0], _nets(c, amp, "VIN-")[0], _nets(c, amp, "VOUT+")[0], _nets(c, amp, "VOUT-")[0])]][0]
        ends = (_nets(c, adc, "VIN+" + half), _nets(c, adc, "VIN-" + half))
        coil = {tuple(sorted(p.net.values())) for p in c.parts.values() if p.type.prefix == "L"}
        ok = walk and ends == ([name + "_AP"], [name + "_AN"]) and all(
            _r(c, _nets(c, amp, o)[0], name + r) and tuple(sorted((name + r, name + e))) in coil for o, r, e in (("VOUT+", "_RP", "_AP"), ("VOUT-", "_RN", "_AN")))
        if not ok:
            say("channel", "%s does not run from the head through %s to %s's channel %s with its sense kept" % (name, amp, adc, half))
    for p in fpga.problems(D.balls()):
        say("fpga balls", p)
    for p in wires.problems(c):
        say("wires", p)
    # the values the two simulations were run with are the ones on the board
    for path, names in (("digitizer_frontend.py", {"Rg": "R3111", "Rf": "R3112", "Cf": "C3111", "Rs": "R3113", "L": "L3111", "C": "C3131"}),
                        ("digitizer_power.py", {"RC": "R115", "CC": "C116", "CP": "C117", "RTOP": "R113", "RBOT": "R114", "L1": "L1", "RRT": "R116", "CRT": "C118", "RE1": "R201 R301", "RE2": "R202 R302",
                                                "RS": "R203 R303", "CS": "C207 C307"})):
        text = open(os.path.join(D.ROOT, "sim", path)).read()
        for name, ref in ((name, ref) for name, refs in names.items() for ref in refs.split()):
            want = _from_sim(text, name) if path.endswith("power.py") else float(re.search(r"^VAL = .*?\b%s=([\d.e-]+)" % name, text, re.M).group(1))
            value = c.parts[ref].value if ref in c.parts else "missing"
            got = si(value)
            if got is None or abs(got - want) > 0.002 * want:
                say("simulated value", "%s is %s and sim/%s has %s = %.4g" % (ref, value, path, name, want))
    # ... and the supplies' model counts the capacitors that are there. Until 2026-12-28 it had four on V6 where the board has six, and its loop came out
    # stable for another board than this one (docs/reviews/2026-12-28-circuit.md): a value can be compared part by part, a count must be asked of the net.
    text = open(os.path.join(D.ROOT, "sim", "digitizer_power.py")).read()
    for name, net in (("C1", "V6"), ("C2", "V6_S")):
        m = re.search(r"^%s, %s_ESR = (\d+) \* " % (name, name), text, re.M)
        have = sum(1 for ref, _ in c.nets.get(net, []) if ref in c.parts and ref.startswith("C") and str(c.parts[ref].value).startswith("22u"))
        if not m or int(m.group(1)) != have:
            say("simulated value", "%s carries %d capacitors of 22 uF and sim/digitizer_power.py counts %s as %s" % (net, have, m.group(1) if m else "none that can be read", name))
    seen = {}
    for ref, addr in (("U8", 0x40), ("U61", 0x48 + (_nets(c, "U61", "ADDR") == ["3V3"])), ("U62", 0x48 + (_nets(c, "U62", "ADDR") == ["3V3"])), ("U63", 0x50)):
        if addr in seen:
            say("bus address", "%s and %s are both at 0x%02x" % (ref, seen[addr], addr))
        seen[addr] = ref
    if [_nets(c, "U10", "CFG_%d" % k)[0] for k in range(3)] != ["GND", "3V3", "GND"]:
        say("configuration", "CFG[2:0] must be 010 for the FPGA to read its memory (FPGA-TN-02039)")
    # nothing goes out towards the autopilot
    for q in c.parts["J6"].type.pins:
        if q.name in ("VCC", "RX", "CTS", "RTS") and c.parts["J6"].net[str(q.num)] is not None:
            say("autopilot", "J6 pin %s is connected: this board may only listen" % q.name)
    return bad


# The capacitors straight behind the FPGA, each across a supply ball and the ground ball beside it (dplace.UNDER says which balls): the same 0402 part as
# everywhere, on pads that keep 0.3 mm from their neighbours' at the balls' 0.8 mm pitch. Said here, so that the sheets and the board name one footprint.
BEHIND_FPGA = "C1002 C1004 C1005 C1006 C1007 C1012 C1013 C1023 C1024 C1025 C1026 C1027 C1028 C1042 C1043".split()


def build():
    c = model.Circuit("DroneSAR-D")
    for blk in (rails, power, head_supply, head_connector, clock, receivers, converters, brain, ethernet, usb, navigation, housekeeping):
        blk(c)
    for ref in BEHIND_FPGA:
        p = c.parts[ref]
        if p.type.footprint != "0402":
            raise ValueError("%s stands behind the FPGA and is no 0402" % ref)
        p.type = copy.copy(p.type)
        p.type.footprint = "DroneSAR-D:C_0402_BGA"
    return c


def main():
    c = build()
    found = list(c.check(STATES)) + settings(c)
    for f in found:
        print("%-8s %-22s %s" % f)
    print("at each regulator's output, uF, and with what is behind it: " + ", ".join("%s %.1f, %.1f" % (k, v[1], v[2]) for k, v in c.output_uf().items()))
    print("\nrail      volts          what it carries, mA (typical)")
    for k, v in c.tree(EXTRA).items():
        r = c.rails[k]
        print("  %-9s %-14s own %6.0f  all %6.0f  %s" % (k, "%.2f to %.2f" % (r.lo, r.hi), v["own"], v["total"], " ".join("%s %.0f" % f for f in v["feeds"])))
    blocks = {}
    for p in c.parts.values():
        blocks[p.block] = blocks.get(p.block, 0) + 1
    print("\n" + ", ".join("%s %d" % kv for kv in blocks.items()))
    missing = sorted({"%s|%s|%s" % (p.type.prefix, p.type.value, p.type.footprint.split(":")[-1]) for p in c.parts.values() if p.type.prefix in "RCL" and not p.type.lcsc})
    if missing:
        print("no JLCPCB code yet: " + ", ".join(missing))
    errors = sum(f[0] == "error" for f in found)
    print("%d parts, %d nets, %d errors, %d other findings" % (len(c.parts), len(c.nets), errors, len(found) - errors))
    os.makedirs(os.path.join(os.path.dirname(HERE), "build"), exist_ok=True)
    c.dump(os.path.join(os.path.dirname(HERE), "build", "model.json"), EXTRA)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
