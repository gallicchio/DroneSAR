#!/usr/bin/env python3
"""The FPGA's supplies, with a capacitor near every pin or two."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "the FPGA's supplies"
SAYS = "Four supplies and 28 capacitors: 1.1 V for the core, 2.5 V, 3.3 V for five banks, 1.8 V for the two that read the converters."


def draw(c):
    title(20.32, 20.32, "The FPGA's supplies: the bank's voltage decides what a pin can speak to")
    f = fpga_unit("supplies", 210.82, 165.1)
    pins = {rail: [p.num for nm in names for p in sch.M.parts["U10"].type.by_name[nm]] for rail, names in SUPPLY_PINS}
    # the outer two rails' capacitors beside the chip, the inner two's a storey higher
    yb = {}
    for rail, side, rise in (("1V1", -1, 5), ("1V8D", 1, 5), ("2V5", -1, 14), ("3V3", 1, 14)):
        caps = caps_on(rail, "fpga", skip=("C1050", "C1101", "C1201"))
        big = [k for k in caps if not sch.M.parts[k].value.startswith("100n")]
        yb[rail] = decouple(f, pins[rail], [k for k in caps if k not in big] + big, side=side, rise=rise * G, pitch=5 * G)          # the small ones nearest the pins
    grounds(f, [p.num for p in sch.M.parts["U10"].type.by_name["GND"]])
    finish(f)
    sig(86.36, yb["1V1"] - 7 * G, "1V1, the core: 0.4 A (estimated)", cols=36)
    sig(251.46, yb["1V8D"] - 6 * G, "1V8D: banks 6 and 7, which read the converters", cols=30)
    sig(129.54, yb["2V5"] - 7 * G, "2V5: its auxiliary supply", cols=30)
    sig(251.46, yb["3V3"] - 7 * G, "3V3: banks 0 to 3 and 8, all the rest", cols=40)
    note(97.79, 205.74, "One supply a bank, and that made the plan of the pins (digitizer/gen/fpga.py).\n"
         "- Banks 6 and 7, on the left, are at 1.8 V: a converter each. The converters' pins stand their supply and 0.3 V more, so nothing at 3.3 V may touch them.\n"
         "- Banks 0 and 1, the top, take every line that leaves the board: only they may be driven while the FPGA has no supply.\n"
         "- Bank 8 is configuration and nothing else: its pins cannot send or take data on both edges of a clock.", cols=72)
    note(215.9, 205.74, "It starts reading its memory once 1.1 V, 2.5 V and bank 8's 3.3 V are up, and bank 8 must not be the last of the three, since the memory hangs on it "
         "(data sheet, 3.5). It cannot be: the 2.5 V is made from the 3.3 V.", cols=50)
