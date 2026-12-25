#!/usr/bin/env python3
"""The slow lines of the FPGA, each to whatever ball its line can reach: run after droute.py's last stage and dboard.py.

    python3 digitizer/gen/dslow.py          chooses balls, lays the lines, joins what else is open; writes fpga.py, wires.py and routes.json;
                                            then run circuit.py, tools/prove_digitizer.py, draw.py and dboard.py

The converters' data (dbus.py), the clocks and the lines to the Ethernet chip and to the head (drgmii.py, dhead.py) lie already.
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dballs                                                           # noqa: E402
import dchoose                                                          # noqa: E402
import fpga                                                             # noqa: E402
import onenet                                                           # noqa: E402

BANKS = [(r"GNSS_|AP_RX|SYNC\d|HEAD_|MON_S|DRV_EN|TEST_CLK|CLK_SEL|LED\d", "01"), (r"UART_|IMU_|IO\d|ETH_(MDC|MDIO|INT|RST)$", "23"), (r"ADC_", "67")]


def banks(sig):
    return next((b for r, b in BANKS if re.match(r, sig)), "")


def main():
    onenet.dump()
    b = onenet.Board()
    open_ = lambda n: len(b.pieces(n)) > 1                              # noqa: E731
    choose = [s for s in fpga.USE if banks(s) and open_(s)]
    ch = dchoose.Chooser(b, choose, banks)
    names = sorted({p[0] for p in b.o["pads"] if p[0]} - {"GND"})
    fixed = [n for n in names if n not in choose and sum(p[0] == n for p in b.o["pads"]) > 1 and open_(n)]

    def size(n):
        q = [p for p in b.o["pads"] if p[0] == n]
        return max(max(p[k] for p in q) - min(p[k] for p in q) for k in (3, 4))
    print("open: %d with a given end, %d with a ball to choose" % (len(fixed), len(choose)), flush=True)
    left = b.push(sorted(fixed, key=size), tries=300)
    print("left of the first: %s" % (" ".join(left) or "none"), flush=True)
    lost = []
    for s in sorted(choose, key=lambda s: min(math.dist(p[3:5], (59.7, 33.0)) for p in b.o["pads"] if p[0] == s)):
        b.join(s, log=False) or b.push([s], tries=30)                   # its other ends among themselves, then to a ball
        ok = ch.lay(s, onenet.LAYERS) or ch.force(s, onenet.LAYERS)
        print("   %-10s %s" % (s, "%s (was %s)" % (ch.new.get(s), fpga.USE[s][0]) if ok else "no ball reached"), flush=True)
        lost += [] if ok else [s]
    lost = [n for n in sorted({p[0] for p in b.o["pads"] if p[0]} - {"GND"}) if sum(p[0] == n for p in b.o["pads"]) > 1 and open_(n) or n in choose and n not in ch.new]
    for n in sorted({t[0] for k in ("tracks", "vias") for t in b.o[k] if not t[-1] and t[0] != "GND"}):
        b.prune(n)                                                      # loose ends that the pushing left
    ch.rest(choose)
    dballs.write(ch.new)
    b.save()
    print("left: %s" % (" ".join(lost) or "none"))
    return bool(lost)


if __name__ == "__main__":
    sys.exit(main())
