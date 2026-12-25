#!/usr/bin/env python3
"""Lines whose ball follows from their way, and not their way from a ball: used by dbus.py and dslow.py.

A ball given beforehand is a guess about where a line will arrive. A converter's data line may be on any free ball of its bank, a lamp on any of its bank. So
the search (onenet.py) starts at the line's far end and may stop at any of them; the balls then stand in the order in which the lines arrive, and lines that
arrive in order do not cross.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dlib as D                                                        # noqa: E402
import dstack as stack                                                  # noqa: E402
import fpga                                                             # noqa: E402

AT = {q["ball"]: q for q in D.balls()}


class Chooser:
    def __init__(self, board, signals, banks):
        """signals: those that lose their balls now; banks(signal) -> the banks it may use, as a string."""
        self.b, self.banks = board, banks
        self.pad = {p[1][4:]: p for p in board.o["pads"] if p[1].startswith("U10.")}
        self.new = {s: u for s, (u, _) in fpga.USE.items()}
        for s in signals:
            p = self.pad[self.new.pop(s)]
            board.o["vias"] = [v for v in board.o["vias"] if not (v[0] == s and math.dist(v[1:3], p[3:5]) < 0.1)]
            p[0] = ""
            board.prune(s)

    def free(self, s):
        return [q for q, i in AT.items() if i["name"].startswith("P") and i["bank"] in self.banks(s) and q not in self.new.values() and self.pad[q][0] == ""]

    def lay(self, s, layers, clears=(0.132,), viacost=3, margins=(8, 20)):
        """The line from its far end to the ball that is nearest by the way it can go. True if there is one."""
        b, free = self.b, self.free(s)
        A = max(b.pieces(s), key=lambda p: sum(len(q[1]) for q in p))
        for q in free:
            self.pad[q][0] = s
        n0, v0 = len(b.new["tracks"]), len(b.new["vias"])
        ok = bool(free) and any(b._one(s, A, [(1, [tuple(self.pad[q][3:5])]) for q in free], 0.15, stack.VIA_FINE, c, m, viacost, layers, 20.0, False) for c in clears for m in margins)
        ends = [q for t in b.new["tracks"][n0:] if t[1] == "F.Cu" for q in ((t[2], t[3]), (t[4], t[5]))] + [(v[1], v[2]) for v in b.new["vias"][v0:]]
        got = min(free, key=lambda q: min(math.dist(e, self.pad[q][3:5]) for e in ends)) if ok else None
        if got and min(math.dist(e, self.pad[got][3:5]) for e in ends) > 0.12:
            raise SystemExit("%s ends at no ball" % s)
        for q in free:
            self.pad[q][0] = s if q == got else ""
        if got:
            self.new[s] = got
        return bool(got)

    def rest(self, signals):
        """Those without keep a ball, any free one, and wait for the next round."""
        for s in signals:
            if s not in self.new:
                self.new[s] = self.free(s)[0]
