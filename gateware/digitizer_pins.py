#!/usr/bin/env python3
"""Can the FPGA do on each ball what the digitizer's board asks of it? (yosys, nextpnr-ecp5 and ecppack of the oss-cad-suite on the PATH; about a minute)

    python3 gateware/digitizer_pins.py          writes gateware/build/digitizer_pins.{v,lpf}, places and routes, exit 1 on a fault
    python3 gateware/digitizer_pins.py prove    also plants faults in the plan of the balls and sees that the tools refuse each

Not the digitizer's gateware: a design that does nothing useful and uses every line of digitizer/gen/fpga.py with the cell and the level the real one needs. The
converters' data come into double-rate cells on the converter's own clock, the Ethernet lines on both sides through double-rate cells, the 50 MHz pair as LVDS into a PLL,
the 25 MHz into another, the flash's clock through the FPGA's own cell, every open-drain line as one. What the tools refuse here the board would have refused.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "digitizer", "gen"))
import fpga                                                             # noqa: E402

ADC = ["AD%s_%s" % (t, b) for t in "AB" for b in fpga.BITS]
RX = ["ETH_RXD0", "ETH_RXD1", "ETH_RXD2", "ETH_RXD3", "ETH_RXCTL"]
TX = ["ETH_TXD0", "ETH_TXD1", "ETH_TXD2", "ETH_TXD3", "ETH_TXCTL"]
CLOCKS = {"CLK50P": 50, "CLK25": 25, "ADA_DCO": 50, "ADB_DCO": 50, "ETH_RXC": 125}


def verilog(use):
    ports = [("input" if d in ("in", "lvds") else "output" if d == "out" else "inout", s) for s, (b, d) in use.items() if s != "CLK50N"]
    o = ["module digitizer_pins(", ",\n".join("    %s %s" % p for p in ports), ");"]
    pll = ('(* ICP_CURRENT="12", LPF_RESISTOR="8", MFG_ENABLE_FILTEROPAMP="1", MFG_GMCREF_SEL="2" *)\nEHXPLLL #(.CLKI_DIV(1), .CLKFB_DIV(%d), .CLKOP_DIV(%d), .CLKOS_DIV(%d), .CLKOS_ENABLE("ENABLED"), .CLKOS_CPHASE(%d),'
           ' .FEEDBK_PATH("CLKOP"), .CLKOP_CPHASE(%d)) %s (.CLKI(%s), .CLKFB(%s), .CLKOP(%s), .CLKOS(%s), .RST(1\'b0), .STDBY(1\'b0), .PHASESEL0(1\'b0), .PHASESEL1(1\'b0), .PHASEDIR(1\'b0),'
           ' .PHASESTEP(1\'b0), .PHASELOADREG(1\'b0), .PLLWAKESYNC(1\'b0), .ENCLKOP(1\'b0), .ENCLKOS(1\'b0), .LOCK(%s));')
    o += ["wire c100, c100b, c125, c125s, k1, k2;", pll % (2, 6, 6, 5, 5, "p50", "CLK50P", "c100", "c100", "c100b", "k1"), pll % (5, 5, 5, 6, 4, "p25", "CLK25", "c125", "c125", "c125s", "k2")]
    into = {"c100": ["k1", "k2"], "ADA_DCO": [], "ADB_DCO": [], "ETH_RXC": []}
    n = 0
    for s in ADC + RX:                                                  # double rate, each on the clock that comes with it
        clk = "ETH_RXC" if s in RX else s[:3] + "_DCO"
        src = s
        if s in RX:
            o.append("wire d%d; DELAYG #(.DEL_MODE(\"USER_DEFINED\"), .DEL_VALUE(80)) g%d (.A(%s), .Z(d%d));" % (n, n, s, n))
            src = "d%d" % n
        o.append("wire a%d, b%d; IDDRX1F i%d (.D(%s), .SCLK(%s), .RST(1'b0), .Q0(a%d), .Q1(b%d));" % (n, n, n, src, clk, n, n))
        into[clk] += ["a%d" % n, "b%d" % n]
        n += 1
    special = set(ADC + RX + TX + ["ETH_TXC"]) | set(CLOCKS) | {"CLK50N"}
    outs = []
    for s, (b, d) in use.items():
        if s in special:
            continue
        if d == "in":
            into["c100"].append(s)
        elif d == "out":
            outs.append(s)
        else:                                                           # both ways, or open drain: the output is a constant 0 and only its enable moves
            o.append("wire r_%s; BB x_%s (.I(%s), .T(t_%s), .O(r_%s), .B(%s));" % (s, s, "1'b0" if d == "od" else "v_%s" % s, s, s, s))
            into["c100"].append("r_" + s)
    for k, (clk, src) in enumerate(into.items()):                       # what came in on each clock goes round a register and ends in one bit
        w = len(src) or 1
        o.append("reg [%d:0] s%d; always @(posedge %s) s%d <= {s%d[%d:0], s%d[%d]} ^ {%s};" % (w - 1, k, clk, k, k, w - 2, k, w - 1, ", ".join(src)))
    o.append("reg [3:0] m, m1; always @(posedge c100) begin m <= {%s}; m1 <= m; end" % ", ".join("^s%d" % k for k in range(4)))
    names = outs + [q for s, (b, d) in use.items() if s not in special and d in ("io", "od") for q in (("t_" + s, "v_" + s) if d == "io" else ("t_" + s,))]
    o.append("reg [%d:0] z; always @(posedge c100) z <= {z[%d:0], ^m1};" % (len(names) - 1, len(names) - 2))
    for k, s in enumerate(names):
        o.append("%sassign %s = z[%d];" % ("" if s in outs else "wire %s; " % s, s, k))
    o.append("reg [9:0] e, e1; always @(posedge c125) begin e1 <= {e1[8:0], z[0]}; e <= e1; end")
    for k, s in enumerate(TX):
        o.append("ODDRX1F o%d (.D0(e[%d]), .D1(e[%d]), .SCLK(c125), .RST(1'b0), .Q(%s));" % (k, 2 * k, 2 * k + 1, s))
    o.append("ODDRX1F otx (.D0(1'b1), .D1(1'b0), .SCLK(c125s), .RST(1'b0), .Q(ETH_TXC));")
    o.append("USRMCLK u (.USRMCLKI(z[1]), .USRMCLKTS(1'b0));")
    return "\n".join(o) + "\nendmodule\n"


def lpf(use):
    o = ["BLOCK RESETPATHS;", "BLOCK ASYNCPATHS;"]
    for s, (ball, d) in use.items():
        if s == "CLK50N":
            continue
        v18 = s.startswith(("AD", "CLK50"))
        o.append('LOCATE COMP "%s" SITE "%s";' % (s, ball))
        kind = "LVDS" if d == "lvds" else "LVCMOS18" if v18 else "LVCMOS33"
        o.append('IOBUF PORT "%s" IO_TYPE=%s%s%s;' % (s, kind, " DIFFRESISTOR=OFF" if d == "lvds" else " PULLMODE=NONE", " SLEWRATE=FAST" if s in TX + ["ETH_TXC"] else ""))
    return "\n".join(o + ['FREQUENCY PORT "%s" %d MHZ;' % q for q in CLOCKS.items()]) + "\n"


def run(use, tag="digitizer_pins"):
    """(did it place and route?, what the tools said)"""
    os.makedirs(BUILD, exist_ok=True)
    at = os.path.join(BUILD, tag)
    open(at + ".v", "w").write(verilog(use))
    open(at + ".lpf", "w").write(lpf(use))
    said = ""
    for cmd in (["yosys", "-q", "-p", "read_verilog %s.v; synth_ecp5 -top digitizer_pins -json %s.json" % (at, at)],
                ["nextpnr-ecp5", "--25k", "--package", "CABGA256", "--speed", "6", "--json", at + ".json", "--lpf", at + ".lpf", "--textcfg", at + ".config", "--threads", "2"],
                ["ecppack", "--compress", at + ".config", at + ".bit"]):
        p = subprocess.run(["nice", "-n", "15"] + cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        said += p.stdout
        if p.returncode:
            return False, said
    # nextpnr places a double-rate cell anywhere. Bank 8 has none (ECP5-2ADC-2DAC rev A, on hardware), and the full ones are at the left and right edges only
    at_edge = re.findall(r"IOLOGIC component (\w+) connected to PIO Bel X(\d+)/Y(\d+)", said)
    wrong = [n for n, x, y in at_edge if x not in ("0", "72")]
    if wrong or len(at_edge) != len(ADC + RX + TX) + 1:
        return False, said + "\nERROR: double-rate cells not at the left or right edge: %s (%d of %d found)" % (", ".join(wrong), len(at_edge), len(ADC + RX + TX) + 1)
    return True, said


def main():
    ok, said = run(fpga.USE)
    open(os.path.join(BUILD, "digitizer_pins.log"), "w").write(said)
    for line in said.split("\n"):
        if re.search(r"^(ERROR|Warning|Warn)|Max frequency|promot|TRELLIS_IO:| IOLOGIC:|EHXPLLL:", line):
            print(line[:200])
    used = len([s for s in fpga.USE if s != "CLK50N"])
    print("%d lines on their balls: %s" % (used, "placed, routed and packed" if ok else "REFUSED: " + said.strip().split("\n")[-1]))
    bad = not ok
    if "prove" in sys.argv:
        for what, change in (("an Ethernet line in bank 8, whose balls have no double-rate cell", {"ETH_TXD0": ("P7", "out")}),
                             ("an Ethernet line on the top side", {"ETH_TXD0": ("A4", "out")}),
                             ("two lines on one ball", {"LED1": ("A8", "out")}),
                             ("a ball that is a supply", {"LED1": ("G8", "out")}),
                             ("the 50 MHz pair on the wrong ball of its pair", {"CLK50P": ("K2", "lvds")}),
                             ("a 1.8 V line in a 3.3 V bank", {"ADA_D0": ("H15", "in"), "IO3": ("B1", "io")})):
            fine, said = run(dict(fpga.USE, **change), "digitizer_pins_fault")
            why = [q for q in said.split("\n") if q.startswith("ERROR")]
            print("%-7s %s%s" % ("MISSED" if fine else "found", what, ": " + why[0][:150] if why else ""))
            bad |= fine
    return bad


if __name__ == "__main__":
    sys.exit(main())
