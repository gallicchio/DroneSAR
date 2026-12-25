#!/usr/bin/env python3
"""The two converters' data lines, from their series resistors to the FPGA, each to the ball it reaches (dchoose.py): droute.py's stage "bus".

Converter A keeps to bank 7 and B to bank 6, each with its own clock on that bank's clock ball. A line that finds no way pushes others aside, which
look for a way and a ball again. The order in which the lines are laid decides how well they lie; so several are tried and the best is kept: fewest open,
then fewest vias, then shortest.
"""
import copy
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dballs                                                           # noqa: E402
import dchoose                                                          # noqa: E402
import fpga                                                             # noqa: E402

OUTER = ["F.Cu", "B.Cu"]
ROUNDS = 6


def banks(s):
    return "7" if s.startswith("ADA") else "6"


def one(fresh, order, tag, balls):
    b = copy.deepcopy(fresh)
    ch = dchoose.Chooser(b, order, banks, balls)
    lost = [] if b.join("AD%s_DCO" % tag, layers=OUTER, log=False, via=(0.35, 0.2)) else ["AD%s_DCO" % tag]
    lost += ch.contest(order, OUTER, (0.2, 0.132), margins=(6,))
    mm = sum(math.dist(t[2:4], t[4:6]) for t in b.new["tracks"])
    return (len(lost), 4 * len(b.new["vias"]) + mm), b, ch, lost


def plan(new_board):
    b, open_ = new_board(), []
    for kind in ("tracks", "vias"):                                     # what lies stays: only these lines push each other
        for t in b.o[kind]:
            t[-1] = True
    new = {s: u for s, (u, _) in fpga.USE.items()}
    random.seed(3)
    for tag in "AB":
        sig = ["AD%s_%s" % (tag, k) for k in fpga.BITS]
        end = {s: next(p[3:5] for p in b.o["pads"] if p[0] == s and not p[1].startswith("U10.")) for s in sig}
        U = dballs.PL.ball("E1" if tag == "A" else "P1")
        order = sorted(sig, key=lambda s: math.dist(end[s], U))
        best = None
        for k in range(ROUNDS):
            r = one(b, order, tag, new)
            print("        %s, order %d: %d open, %.0f" % (tag, k + 1, len(r[3]), r[0][1]), flush=True)
            if best is None or r[0] < best[0]:
                best, kept = r, list(order)
            order = list(kept)
            for _ in range(2):
                i = random.randrange(len(order) - 1)
                order.insert(min(len(order) - 1, i + random.randint(1, 4)), order.pop(i))
        _, b, ch, lost = best
        ch.rest(sig)
        new = ch.new                                                    # B's lines may have pushed some of A's to other balls
        open_ += lost
    dballs.write(new)
    return b, open_


if __name__ == "__main__":
    import onenet
    onenet.dump(os.path.join(onenet.ROOT, "build", "route", "in.kicad_pcb"))
    print("no way: %s" % (" ".join(plan(onenet.Board)[1]) or "none"))
