#!/usr/bin/env python3
"""Stop a build in which yosys tied a bit of an inout port to a constant.

    python3 gateware/check_inout.py build/NAME.json TOP      exit 1 and the ports' names if there are any

An inout bit that is only read, whether left alone or assigned a plain 1'bz, comes out of synth_ecp5 as constant 0: the FPGA then drives the pin low
and its readers see the constant, while the RTL simulation passes. It hid a working microSD card on ECP5-2ADC-2DAC for five weeks (2026-12-24, yosys 0.70;
the check is after that board's gateware/bringup/build.sh). Declare a pin that is only read as input; in a vector with driven bits give it a cell of its own:
    BB b (.I(1'b0), .T(1'b1), .O(in), .B(pin));
"""
import json
import sys


def tied(path, top):
    ports = json.load(open(path, encoding="utf-8"))["modules"][top]["ports"]
    return ["%s[%d] = %s" % (p, i, b) if len(v["bits"]) > 1 else "%s = %s" % (p, b)
            for p, v in ports.items() if v["direction"] == "inout" for i, b in enumerate(v["bits"]) if isinstance(b, str)]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bad = tied(*sys.argv[1:])
    if bad:
        sys.exit("FAILED: inout pins tied to a constant by the synthesis: %s (see gateware/check_inout.py)" % ", ".join(bad))
