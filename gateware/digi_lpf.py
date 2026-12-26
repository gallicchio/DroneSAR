#!/usr/bin/env python3
"""The digitizer's pin file, build/digi_top.lpf, from its board's own list of balls (digitizer/gen/fpga.py) and the ports of rtl/digi_top.v. A port that the board does not have, a ball
that the design neither uses nor leaves out below, or a direction that does not fit, stops it."""
import os
import re
import sys

import digitizer_pins as D

# not in the design, each with its reason. A ball without a port is left as an input by the tools
LEFT = {"CLK50N": "the other half of CLK50P", "ETH_INT": "the host asks over MDIO", "UART_RTS": "no flow control", "IMU_INT2": "one line is enough"}
LEFT.update({k: "the configuration memory: written over JTAG only" for k in ("FL_CS", "FL_D0", "FL_D1", "FL_D2", "FL_D3")})
LEFT.update({"IO%d" % k: "the headers are free (rule 10)" for k in range(1, 9)})


def ports(path):
    t = re.sub(r"//.*", "", open(path).read())
    t = t[t.index(") (") + 3:]
    t = t[:t.index(");")]
    out, d = {}, None
    for w in re.findall(r"\w+", t):
        if w in ("input", "output", "inout"):
            d = w
        elif w not in ("wire", "reg"):
            out[w] = d
    return out


def main():
    use, got, bad = D.fpga.USE, ports(os.path.join(D.HERE, "rtl", "digi_top.v")), []
    bad += ["%s: the board has no such line" % p for p in got if p not in use]
    bad += ["%s: neither in the design nor among those left out" % s for s in use if s not in got and s not in LEFT]
    bad += ["%s: in the design and among those left out" % s for s in LEFT if s in got]
    want = {"in": "input", "lvds": "input", "out": "output", "od": "inout", "io": "inout"}
    bad += ["%s: %s in the design, '%s' on the board" % (p, d, use[p][1]) for p, d in got.items() if p in use and want[use[p][1]] != d]
    if bad:
        raise SystemExit("\n".join(bad))
    t = D.lpf({s: use[s] for s in use if s in got})
    for s in ("UART_TXD", "GNSS_RX", "AP_RX", "ETH_MDIO"):                      # quiet with nothing plugged in
        t = t.replace('IOBUF PORT "%s" IO_TYPE=LVCMOS33 PULLMODE=NONE' % s, 'IOBUF PORT "%s" IO_TYPE=LVCMOS33 PULLMODE=UP' % s)
    for s in ("MISO", "RAMP_FLAG", "LOCK", "GNSS_PPS", "IMU_SDO"):               # a head that is off says 0
        t = t.replace('IOBUF PORT "%s" IO_TYPE=LVCMOS33 PULLMODE=NONE' % s, 'IOBUF PORT "%s" IO_TYPE=LVCMOS33 PULLMODE=DOWN' % s)
    os.makedirs(D.BUILD, exist_ok=True)
    open(os.path.join(D.BUILD, "digi_top.lpf"), "w").write(t)
    print("%d ports, %d balls left out" % (len(got), len(LEFT)))


if __name__ == "__main__":
    sys.exit(main())
