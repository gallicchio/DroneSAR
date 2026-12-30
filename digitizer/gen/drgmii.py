#!/usr/bin/env python3
"""The twelve lines between the Ethernet chip and the FPGA, laid by plan: droute.py's first stage ("rgmii").

The router left two of them open and wound others round each other in three tries. The reason was an order, not a lack of room: the chip's transmit pins lie
along its south side and its receive pins along its east side, so the two groups arrive at the FPGA's edge one behind the other. So the order is given
here, and the balls and the series resistors stand in it (fpga.py, place/at.json); every line then runs beside its neighbour and crosses none on its layer:

    transmit    chip's pin - via - the back, west to east - via in the 22 ohm resistor's pad - the front - ball
    receive     chip's pin - 22 ohm - the front, west to east - via between two of the transmit rows - the back, under their resistors - via in the ball
    RXC, RXCTL  the back all the way, north of the rest

Each path between the points given here is found by onenet.py's search on one layer, in the order that leaves the next one its room.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dstack as stack                                                  # noqa: E402

TX = ["TXC", "TXCTL", "TXD0", "TXD1", "TXD2", "TXD3"]                   # as they lie at the FPGA, from the south (the page's top) on
RX = ["RXD0", "RXD1", "RXD2", "RXD3"]
F, B = ["F.Cu"], ["B.Cu"]


def plan(new_board):
    """The lines as far from each other as all twelve find a way: (board, names that found none)."""
    for clear in (0.25, 0.22, 0.19, 0.16, 0.132):
        b = new_board()
        lost = lay(b, clear)
        if not lost:
            break
    print("        %.3f mm between two lines" % clear)
    return b, lost


def lay(board, clear):
    """board: an onenet.Board of the planned copper. Returns the names that found no way with this much room between two lines."""
    of = {}
    for p in board.o["pads"]:
        of.setdefault(p[0], []).append(p)
    lost, fine = [], stack.VIA_FINE

    def at(net, ref):
        q = [p for p in of[net] if p[1].startswith(ref)]
        assert len(q) == 1, (net, ref)
        return q[0][3], q[0][4]

    def holds(piece, p, layers):
        m = sum(1 << ("F.Cu", "In3.Cu", "B.Cu").index(x) for x in layers)
        return min((math.dist(p, q) for mask, pts in piece if mask & m for q in pts), default=9)

    def link(net, p, q, layers):
        P = board.pieces(net)
        a, b = min(P, key=lambda s: holds(s, p, layers)), min(P, key=lambda s: holds(s, q, layers))
        if a is not b and not board._one(net, a, b, 0.15, fine, clear if layers == B or p[0] > 34.5 and q[0] < 51 else 0.132, 6.0, 50, layers, 20.0, False):
            lost.append(net)
    res = {n: next(p[1].split(".")[0] for p in of["PHY_" + n] if p[1].endswith(".2" if n[0] == "T" else ".1") and any(q[1].split(".")[0] == p[1].split(".")[0] for q in of["ETH_" + n])) for n in TX + RX + ["RXC", "RXCTL"]}
    # the chip's side of the receive lines and their straps, all on the front
    for n in ["RXC", "RXCTL"] + RX:
        net, r = "PHY_" + n, res[n]
        link(net, at(net, "U40."), at(net, r + "."), F)
        for p in of[net]:
            if p[1].split(".")[0] not in ("U40", r):
                link(net, at(net, r + "."), (p[3], p[4]), F)
    rows = [at("PHY_" + n, res[n] + ".")[1] for n in TX]
    GATE = 48.95                                                        # where every line of the back crosses this x is given: a fence with one opening for each
    mids = [round((rows[k + 1] + rows[k + 2]) / 2, 3) for k in range(len(RX))]

    def fence(top, bottom):
        board.walls = [("B.Cu", [(GATE - 0.05, a), (GATE + 0.05, a), (GATE + 0.05, z), (GATE - 0.05, z)]) for a, z in ((-9, top), (bottom, 59)) if z > a]
    for k, n in enumerate(RX):
        board.via("ETH_" + n, GATE, mids[k], *fine)
    # receive clock and control, on the back, north of the resistors
    fence(-9, rows[0] - 0.5)
    for n in ("RXCTL", "RXC"):
        net = "ETH_" + n
        a, b = at(net, res[n] + "."), at(net, "U10.")
        board.via(net, *a, *stack.VIA)
        board.via(net, *b, *fine)
        link(net, a, b, B)
    # transmit: vias under the chip's edge in two rows, then the back
    for k, n in enumerate(TX):
        net = "PHY_" + n
        (x, y), r = at(net, "U40."), at(net, res[n] + ".")
        v = (x, 43.85 if k % 2 == 0 else 44.35)
        board.track(net, "F.Cu", [(x, y), v])
        board.via(net, *v, *fine)
        board.via(net, *r, *stack.VIA)
    for net, y in (("PHYRSTB", 43.9), ("ETH_MDC", 44.35), ("ETH_MDIO", 43.9)):          # three slow pins beside them, shut in by the USB pair: down at once
        x, y0 = at(net, "U40.")
        board.track(net, "F.Cu", [(x, y0), (x, y)])
        board.via(net, x, y, *fine)
    for k, n in enumerate(TX):
        net = "PHY_" + n
        x, y = at(net, "U40.")
        low = at("GND", "C6011.")[1]                                    # that capacitor's own hole parts the clock from the control line
        fence(-9 if k == 0 else low if k == 1 else mids[k - 2] + 0.05, low if k == 0 else mids[k - 1] - 0.05 if k < 5 else 59)
        link(net, (x, 43.85 if TX.index(n) % 2 == 0 else 44.35), at(net, res[n] + "."), B)
    for n in TX:
        net = "ETH_" + n
        link(net, at(net, res[n] + "."), at(net, "U10."), F)
    # receive data: the front to a via between two transmit rows, then under their resistors
    board.walls = [("F.Cu", [(39.4, 43.1), (43.3, 43.1), (43.3, 46.3), (39.4, 46.3)])]          # not under the USB chip's crystal
    for k, n in reversed(list(enumerate(RX))):
        net = "ETH_" + n
        b = at(net, "U10.")
        board.via(net, *b, *fine)
        link(net, at(net, res[n] + "."), (GATE, mids[k]), F)
        link(net, (GATE, mids[k]), b, B)
    board.walls = []
    return lost


if __name__ == "__main__":
    import onenet
    onenet.dump(os.path.join(onenet.ROOT, "build", "route", "in.kicad_pcb"))
    print("no way: %s" % (" ".join(plan(onenet.Board)[1]) or "none"))
