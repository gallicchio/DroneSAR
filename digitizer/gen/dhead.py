#!/usr/bin/env python3
"""The fourteen slow lines to the RF head, laid by plan on the inner signal layer: droute.py's second stage ("head").

They leave the FPGA in its banks 0 and 1 (the only ones that may be driven while the FPGA has no supply), on the side away from the head's socket, so they
must pass under it. The router closed all but five and wound the rest about; pushing them one by one ran in circles, because every line that was moved closed
another's way. Between two columns of the FPGA's vias there is room for one track, and there are fifteen such lanes: so each line gets a lane of its own, in
the order of the socket's pins, and a ball at that lane's mouth (fpga.py). Then none crosses another, none needs a via but the one in its ball, and the two
outer layers stay free for the converters' data.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dstack as stack                                                  # noqa: E402

# from the west to the east: line, ball, lane (lane n lies between the FPGA's columns n and n + 1). Of two pins one behind the other the near one
# lies to the west: the far one's line passes on its east side
RIVER = [("SCL", "A13", 14), ("SDA", "B12", 13), ("TX_SEL1", "C12", 12), ("TX_SEL0", "B11", 11), ("CAL_CHOP", "B10", 10), ("PA_EN", "B9", 9), ("LOCK", "A9", 8),
         ("RAMP_FLAG", "D7", 7), ("RAMP_TRIG", "D6", 6), ("ATT_LE", "D5", 5), ("PLL_LE", "D4", 4), ("MISO", "C4", 3), ("MOSI", "B3", 2), ("SCK", "A2", 1)]
IN = ["In3.Cu"]


def lay(board):
    """board: an onenet.Board of the planned copper. Returns the names that found no way."""
    import dplace as PL
    lost = []
    x0, y0 = PL.ball("A1")                                              # column 1, row A; columns run west, rows south
    lane = lambda n: x0 - 0.8 * (n - 0.5)                               # noqa: E731
    top, bottom = PL.ball("T1")[1], y0
    for net, ball, n in RIVER:
        pads = [p for p in board.o["pads"] if p[0] == net]
        b = next(p for p in pads if p[1] == "U10." + ball)
        s = next(p for p in pads if p[1].startswith("J2."))
        if not any(v[0] == net and math.dist(v[1:3], b[3:5]) < 0.1 for v in board.o["vias"]):
            board.via(net, b[3], b[4], *stack.VIA_FINE)
        x = lane(n)
        board.walls = [("In3.Cu", [(u, y - 0.03), (v, y - 0.03), (v, y + 0.03), (u, y + 0.03)])           # the lane is given at two heights (a wall keeps 0.275 mm clear of itself)
                       for y in (top - 0.6, (top + bottom) / 2) for u, v in ((5, x - 0.38), (x + 0.38, 95))]
        P = board.pieces(net)
        at = lambda q: min(P, key=lambda p: min((math.dist(q[3:5], w) for m, pts in p for w in pts), default=9))      # noqa: E731
        A, B = at(b), at(s)
        if A is not B and not board._one(net, A, B, 0.15, stack.VIA_FINE, 0.132, 6.0, 50, IN, 20.0, True):
            lost.append(net)
    board.walls = []
    return lost


def plan(new_board):
    b = new_board()
    return b, lay(b)


if __name__ == "__main__":
    import onenet
    onenet.dump(os.path.join(onenet.ROOT, "build", "route", "in.kicad_pcb"))
    print("no way: %s" % (" ".join(lay(onenet.Board())) or "none"))
