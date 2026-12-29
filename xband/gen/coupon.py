#!/usr/bin/env python3
"""The 10 GHz coupon: lines on the head's own six layers with a jack at each end, to be measured on the 8720ES. Every number of it, in one place for the field
solver (xband/sim/launch.py) and for KiCad (xband/gen/board.py).

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/gen/coupon.py              the rungs, and what each is for

What it is for. The X-band head will stand on JLC06161H-7628, whose loss and permittivity at 10 GHz nobody has published (docs/reference/XBAND_PARTS.md): the plan
goes by a computed 0.043 dB/mm, good to some 30 %. Four rungs with the same jack and the same first 10 mm of line on each end answer it, and the jacks
themselves drop out of the answer (thru, reflect, line: xband/measure/trl.py):

    THRU      20 mm from edge to edge: two launches back to back, their planes in the middle
    REFLECT   one jack, 10 mm of line, and nothing: an open end. Measured from port 1, then from port 2
    LINE      4.1 mm longer than the thru: a quarter wave at 10.2 GHz. Good for 2.3 to 18 GHz (20 to 160 degrees)
    LONG      60 mm longer than the thru: its loss is some 2.6 dB more, large against what a jack repeats to (0.1 dB)

Frame of a launch: the board's edge is x = 0, the line runs along +x on y = 0. Millimetres.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import stack                                                            # noqa: E402

NAME, REV, DATE = "DroneSAR-X_coupon", "A", "2026-12-29"
HALF = 10.0                             # from the edge to the calibration's plane
RUNGS = [("THRU", 0.0), ("REFLECT", None), ("LINE", 4.1), ("LONG", 60.0)]      # what each has more than the thru
# Amphenol 901-10510-2, customer drawing rev A (datasheets/901-10510-2_C3172623.pdf), its mounting footprint
JACK = dict(pin_d=0.25, pin_len=0.76, slot=1.27, shelf_h=0.81, shelf_len=4.55, flange_d=6.27, flat=2.78, flange_t=1.65,
            leg_x=(1.75, 3.96), leg_y=1.22, leg_d=0.81, leg_len=2.36, hole=1.14, land=(8.13, 5.54))
P = dict(w=stack.LINE_W, gap=stack.LINE_GAP,                            # the head's line
         start=0.20,                                                    # the line begins here: the pin reaches 0.51 to 1.01 mm in
         edge=0.30,                                                     # and the ground, on every layer
         ring=0.23,                                                     # the plated holes' pads: 1.14 + 2 x this
         fence_y=0.85, fence_x=(0.65, 2.85, 5.05), pitch=1.2,           # ground vias beside the line, then every pitch
         relief=(0.0, 0.0),                                             # an opening in In1 under the pin: its length from the edge, its width
         neck=(0.0, 0.0))                                               # the line narrower under the pin: to this x, this width


def fence(p, length, both):
    """x of the ground vias on each side of a line of this length; both: a jack at its far end too."""
    out = list(p["fence_x"])
    end = length / 2 if both else length - 0.6
    x = out[-1] + p["pitch"]
    while x < end - p["pitch"] * 0.4:
        out.append(x)
        x += p["pitch"]
    return sorted(out + [length - v for v in out]) if both else out


def stitch(length):
    """(x, y) of the ground vias beside a rung's fence: rows at 3.5 and 6 mm from the line, 3 mm apart in each, the two rows staggered. They tie the planes together. Without them the
    strip of board between the fence and its edge is a duct for waves of its own: 4.4 mm of it with an open edge carry them from 8.1 GHz up (a quarter wave). A first rehearsal
    (xband/sim/rungs.py), whose model had lost the vias at the edge, saw such a duct take 0.2 to 0.3 dB at 9 and 10 GHz: more than what the two short rungs differ by."""
    out = []
    for y, off in ((3.5, 0.0), (6.0, 1.5)):
        n = math.ceil((length - 2.0 - off) / 3.0)
        out += [(1.0 + off + (length - 2.0 - off) * k / n, s * y) for k in range(n + 1) for s in (-1, 1)]
    return out


def line(p, length, both):
    """The signal's copper: [polygon points]."""
    n, w = p["neck"][0], p["w"] / 2
    v = p["neck"][1] / 2
    a = p["start"]
    b = length - p["start"] if both else length
    if not n:
        return [(a, -w), (b, -w), (b, w), (a, w)]
    t = 0.15                                                            # the step is a short slope
    up = [(a, v), (n, v), (n + t, w)] + ([(length - n - t, w), (length - n, v), (b, v)] if both else [(b, w)])
    return up + [(x, -y) for x, y in reversed(up)]


def holes(p, length, both):
    """(x, y, drill, pad): the jacks' legs."""
    J = JACK
    xs = list(J["leg_x"]) + ([length - v for v in J["leg_x"]] if both else [])
    return [(x, s * J["leg_y"], J["hole"], J["hole"] + 2 * p["ring"]) for x in xs for s in (-1, 1)]


def main():
    lam = 299.792458 / 10.25 / math.sqrt(3.179)
    for n, d in RUNGS:
        if d is None:
            print("%-8s %5.1f mm of line, open" % (n, HALF))
        else:
            print("%-8s %5.1f mm from edge to edge; %.0f degrees and %.2f dB more than the thru at 10.25 GHz (computed line: eeff 3.179, 0.0426 dB/mm)" % (n, 2 * HALF + d, 360 * d / lam, 0.0426 * d))


if __name__ == "__main__":
    main()
