#!/usr/bin/env python3
"""The digitizer's fast lines as laid: length, vias and layers of each, the spread of each group, the difference inside each pair.

    python3 tools/net_lengths_d.py [BOARD]          exit 1 where a group's spread or a pair's difference is over its limit

A line in outer copper on 0.1 mm of prepreg runs at 5.9 ps a millimetre (er 4.1 under, mask and air over: effective about 3.1). Limits and why:
the RGMII groups 25 mm (0.15 ns of a 2 ns half bit: the transceiver and the FPGA shift the clock themselves); the converters' data 40 mm (0.24 ns of the
10 ns a word stands at 50 MHz double rate); a clock pair 2.0 mm (12 ps, against edges of 100 ps and more); an Ethernet pair 3.0 mm (18 ps of the
8 ns symbol: the jack's own two rows of pins set 1.3 to 2.9 mm of it); USB 3.8 mm (150 mil, the usual limit for 480 Mbit/s); a baseband pair 8 mm (47 ps at 5 MHz).
The length is the copper's whole length: a net with a branch reads long. Vias count by number, not by height.
"""
import collections
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexp import parse, kids, kid, val                                  # noqa: E402

BOARD = os.path.join(os.path.dirname(HERE), "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
PS = 5.9
GROUPS = [("RGMII to the transceiver", ["ETH_TXD%d+PHY_TXD%d" % (k, k) for k in range(4)] + ["ETH_TXCTL+PHY_TXCTL", "ETH_TXC+PHY_TXC"], 25),
          ("RGMII from it", ["PHY_RXD%d+ETH_RXD%d" % (k, k) for k in range(4)] + ["PHY_RXCTL+ETH_RXCTL", "PHY_RXC+ETH_RXC"], 25),
          ("converter A's data", ["U21_D%d+ADA_D%d" % (k, k) for k in range(14)] + ["U21_OR+ADA_OR", "U21_DCO+ADA_DCO"], 40),
          ("converter B's data", ["U22_D%d+ADB_D%d" % (k, k) for k in range(14)] + ["U22_OR+ADB_OR", "U22_DCO+ADB_DCO"], 40)]
PAIRS = [("CLKP", "CLKN", 2), ("CLK50P", "CLK50N", 2), ("CKA_P", "CKA_N", 2), ("CKB_P", "CKB_N", 2)] + [("MDI%dP" % k, "MDI%dN" % k, 3) for k in range(4)] + [("USB_DP", "USB_DM", 3.8)] + \
        [("%s%sP" % (a, b), "%s%sN" % (a, b), 8) for b in "12" for a in "IQ"]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else BOARD
    doc = parse(open(path, encoding="utf-8").read())[0]
    names = {val(n): val(n, 2) for n in kids(doc, "net")}
    ln, nv, la = collections.Counter(), collections.Counter(), collections.defaultdict(set)

    def net(e):
        v = val(kid(e, "net"))
        return names.get(v, v)
    for s in kids(doc, "segment"):
        a, b = kid(s, "start"), kid(s, "end")
        ln[net(s)] += math.hypot(float(val(a)) - float(val(b)), float(val(a, 2)) - float(val(b, 2)))
        la[net(s)].add(val(kid(s, "layer")).split(".")[0])
    for v in kids(doc, "via"):
        nv[net(v)] += 1
    bad = 0
    for name, nets, most in GROUPS:
        rows = []
        for n in nets:
            two = [x for x in n.split("+") if ln[x]]
            rows.append((sum(ln[x] for x in two), sum(nv[x] for x in two), re.sub(r".*[+]", "", n), "".join(sorted(set().union(*[la[x] for x in two]) if two else []))))
        spread = max(r[0] for r in rows) - min(r[0] for r in rows)
        bad += spread > most
        print("%-26s %.1f to %.1f mm, spread %.1f of %d allowed (%.0f ps)%s" % (name, min(r[0] for r in rows), max(r[0] for r in rows), spread, most, spread * PS, "   OVER" if spread > most else ""))
        print("     " + ", ".join("%s %.0f/%dv" % (r[2], r[0], r[1]) for r in rows))
    for p, n, most in PAIRS:
        d = ln[p] - ln[n]
        bad += abs(d) > most
        print("%-8s %.2f mm, %-8s %.2f mm: %.2f apart of %g allowed; vias %d and %d%s" % (p, ln[p], n, ln[n], d, most, nv[p], nv[n], "   OVER" if abs(d) > most else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
