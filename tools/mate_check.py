#!/usr/bin/env python3
"""Lays the digitizer's J2 on the head's J20 as the stack holds them, pin by pin and net by net, from the two board files.

    python3 tools/mate_check.py        (a few seconds; runs itself inside KiCad's Python)

The head's file is drawn as seen from above: x from the west, y from the north. The digitizer's is drawn as seen from below, turned over about the east-west
axis: x from the west, y from the south (digitizer/gen/dplace.py). Both are measured
from their north-west corner here, for the digitizer reaches further south than the head. So a point y below the top of its file's outline lies (its depth - y) from the north, and its F.Cu is the lower
face. Checked: each of the 40 pins of the one within 0.05 mm of the same number of the other, the two nets the same signal; the head's pins point down out
of its lower face and the digitizer's socket stands on its upper one; the four mounting holes; the jacks' mouths at the west edge and pointing out of it.
Then the same with faults planted: a socket turned end for end, one with its rows exchanged, a board one pitch off; each must be found.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kienv                                                            # noqa: E402

ROOT = os.path.dirname(HERE)
HEAD = os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
DIGI = os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
SAME = {"V6": "V6H", "V12": "VBAT_H"}                                   # the head's name -> ours; the rest are alike


def frame(board):
    import pcbnew
    xs, ys = [], []
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            for p in (d.GetStart(), d.GetEnd()):
                xs.append(pcbnew.ToMM(p.x))
                ys.append(pcbnew.ToMM(p.y))
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def pins(fp, x0, y0):
    import pcbnew
    return {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x) - x0, pcbnew.ToMM(p.GetPosition().y) - y0, p.GetNetname()) for p in fp.Pads() if p.GetNumber()}


def compare(a, b):
    """a: the head's pins, b: ours brought into its frame."""
    bad = []
    for n in map(str, range(1, 41)):
        (x, y, net), (u, v, own) = a[n], b[n]
        if math.hypot(x - u, y - v) > 0.05:
            bad.append("pin %s: %.2f mm apart" % (n, math.hypot(x - u, y - v)))
        if SAME.get(net, net) != own:
            bad.append("pin %s carries %s on the head and %s here" % (n, net, own))
    # and by place alone: which of our pins does each of the head's go into?
    for n, (x, y, net) in a.items():
        near = min(b, key=lambda q: math.hypot(b[q][0] - x, b[q][1] - y))
        if SAME.get(net, net) != b[near][2]:
            bad.append("the head's pin %s (%s) goes into %s (%s)" % (n, net, near, b[near][2]))
    return bad


def main():
    if "--inside" not in sys.argv:
        r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"], capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode and not r.stdout:
            sys.stderr.write(r.stderr[-3000:])
        return r.returncode
    import pcbnew
    head, digi = pcbnew.LoadBoard(HEAD), pcbnew.LoadBoard(DIGI)
    hx, hy, hw, hh = frame(head)
    dx, dy, dw, dh = frame(digi)
    j20, j2 = head.FindFootprintByReference("J20"), digi.FindFootprintByReference("J2")
    bad = []
    a = pins(j20, hx, hy)
    b = {n: (x, dh - y, net) for n, (x, y, net) in pins(j2, dx, dy).items()}
    bad += compare(a, b)
    if not j20.IsFlipped():
        bad.append("the head's header is not on its lower face")
    if not j2.IsFlipped():
        bad.append("the socket is on F.Cu, which is the digitizer's lower face")
    if abs(hw - dw) > 0.01:
        bad.append("the boards are %.2f and %.2f mm long" % (hw, dw))

    def holes(board, x0, y0):
        return [(pcbnew.ToMM(p.GetPosition().x) - x0, pcbnew.ToMM(p.GetPosition().y) - y0) for f in board.GetFootprints() for p in f.Pads() if pcbnew.ToMM(p.GetDrillSize().x) in (3.2, 3.3, 3.4) and f.GetReference()[0] == "H"]
    A, B = holes(head, hx, hy), [(x, dh - y) for x, y in holes(digi, dx, dy)]
    if len(A) != 4 or len(B) != 4 or any(min(math.dist(p, q) for q in B) > 0.02 for p in A):
        bad.append("the mounting holes do not lie on each other: %s and %s" % (A, B))
    for ref, front, back in (("J1", -16.35, 0.0), ("J3", -10.92, 0.0)):  # the mouth is towards -y in both footprints
        f = digi.FindFootprintByReference(ref)
        t = math.radians(f.GetOrientationDegrees())
        x = pcbnew.ToMM(f.GetPosition().x) - dx + front * math.sin(t)
        if not (-8 < x <= 0.05 and front * math.sin(t) < 0):
            bad.append("%s's mouth is at x = %.2f: it must stand at the west edge and look out of it" % (ref, x))
        else:
            print("%s looks out of the west edge, its mouth %.2f mm past it" % (ref, -x))
    # planted faults
    turned = {n: (180.4 - 48.26 - x, 2 * 53.47 - y, net) for n, (x, y, net) in b.items()}
    rows = {n: (*b[str(int(n) + (1 if int(n) % 2 else -1))][:2], net) for n, (_, _, net) in b.items()}
    off = {n: (x + 2.54, y, net) for n, (x, y, net) in b.items()}
    for name, q in (("turned end for end", turned), ("its rows exchanged", rows), ("one pitch off", off)):
        if not compare(a, q):
            bad.append("the check does not see a socket %s" % name)
    print("\n".join(bad) or "J2 lies on the head's J20, 40 pins, every net on its own; the holes on the holes; three planted faults found")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
