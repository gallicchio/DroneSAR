#!/usr/bin/env python3
"""How warm the digitizer gets, alone on the bench and in the stack: the board as one conducting sheet, each part a heat source, a different air on each face.

    ~/.local/micromamba/envs/em/bin/python sim/digitizer_thermal.py        a Markdown table; exit 1 if something passes its limit in a case the design rests on (3 s)

COMPUTED, NOT MEASURED, and rough, as sim/thermal.py, whose sheet this is (two layers of 35 um, four of 15.2, 80 % full). The places are read from the board's file. The heat is that of the
loads of sim/digitizer_power.py, many of them estimates. The air's coefficient is a guess: 10 W/m2K a face in still air, 25 with a small fan. In the stack the upper face looks at
the head's heat plate, 6 mm away: that face gets the plate's temperature and half of still air's coefficient.
"""
import math
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools")]
from sexp import kid, kids, parse, val                                  # noqa: E402

BOARD = os.environ.get("EM_BOARD") or os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
STEP, W, H, X0, Y0 = 0.5, 100.0, 66.0, 150.0, 92.0                      # mm; the board's north-west corner on KiCad's page
KT = 385 * 0.8 * (2 * 35e-6 + 4 * 15.2e-6) + 0.8 * 1.5e-3               # W/K a square
# ref: (W usual, W at most, junction to board K/W, side mm, limit C, what the limit is, where from)
PARTS = {
    "U1": (0.32, 0.55, 3.6, 3.0, 125, "junction", "TPS54560: 3.6 K/W to its pad"), "D2": (0.73, 1.05, 10.0, 6.0, 150, "junction", "B560C: 10 K/W to its ends"),
    "L1": (0.40, 0.75, 15.0, 6.0, 125, "part", "68 milliohm, a fifth more when warm, and 0.1 W of core (estimate)"),
    "U2": (0.21, 0.30, 22.2, 2.0, 125, "junction", "TPS62913 at 88 %, two thirds of the loss"), "L2": (0.09, 0.13, 20.0, 4.0, 125, "part", "the other third"),
    "U3": (0.05, 0.11, 22.2, 2.0, 125, "junction", "the same"), "U4": (0.24, 0.26, 54.4, 2.0, 125, "junction", "TPS7A2018, 1.5 V at 171 mA"),
    "U5": (0.04, 0.08, 54.4, 2.0, 125, "junction", "the same"), "U6": (0.06, 0.09, 45.8, 2.0, 125, "junction", "LP5907"),
    "U7": (0.07, 0.12, 25.0, 2.0, 125, "junction", "TPS259470, 28 milliohm"), "U10": (0.66, 1.40, 10.0, 12.0, 100, "junction", "ECP5; K/W a guess, most for the ceiling of 1 A on its core"),
    "U21": (0.16, 0.18, 12.0, 6.0, 85, "board", "AD9251, 85 C around it"), "U22": (0.16, 0.18, 12.0, 6.0, 85, "board", "the same"),
    "U40": (0.50, 0.66, 10.0, 4.0, 125, "junction", "RTL8211F-CG; its heat and its K/W are estimates. Its sheet also asks for no more than 70 C of air"), "U50": (0.20, 0.33, 15.0, 8.0, 85, "board", "FT2232HL"),
    "U20": (0.10, 0.15, 20.1, 2.0, 85, "board", "CDCLVD1204"), "Q1": (0.03, 0.08, 1.1, 6.0, 150, "junction", "SQD50P06-15L, 26 milliohm warm"),
    "U60": (0.003, 0.003, 60.0, 2.5, 85, "board", "ISM330DHCX: its zero drifts with warmth"), "Y1": (0.03, 0.03, 60.0, 2.5, 85, "board", "25 MHz")}
# name, usual or most, (W/m2K, C) at the lower face, the same at the upper, does the design rest on it?
CASES = (("the bench, still air of 25 C, no head", 0, (10, 25), (10, 25), True),
         ("in the stack, moving air of 40 C under it, the plate at 75 C over it", 0, (25, 40), (5, 75), True),
         ("the same, every part at its most at once", 1, (25, 40), (5, 75), False),
         ("in the stack with no fan, 40 C, the plate at 110 C", 0, (10, 40), (5, 110), False))


def places():
    d = parse(open(BOARD, encoding="utf-8").read())[0]
    out = {}
    for fp in kids(d, "footprint"):
        ref = [val(p, 2) for p in kids(fp, "property") if val(p, 1) == "Reference"][0]
        out[ref] = (float(val(kid(fp, "at"), 1)) - X0, float(val(kid(fp, "at"), 2)) - Y0)
    return out


def field(at, column, low, high):
    nx, ny = int(W / STEP), int(H / STEP)
    k = np.arange(nx * ny).reshape(ny, nx)
    I, J, G = [], [], []
    for a, b in ((k[:, :-1].ravel(), k[:, 1:].ravel()), (k[:-1].ravel(), k[1:].ravel())):
        I += [a, b, a, b]
        J += [b, a, a, b]
        G += [np.full(len(a), -KT)] * 2 + [np.full(len(a), KT)] * 2
    cell = (STEP * 1e-3) ** 2
    I.append(k.ravel())
    J.append(k.ravel())
    G.append(np.full(nx * ny, (low[0] + high[0]) * cell))
    q = np.full((ny, nx), (low[0] * low[1] + high[0] * high[1]) * cell)
    where = {}
    for ref, p in PARTS.items():
        x, y = at[ref]
        r = p[3] / 2 / STEP
        s = np.s_[int(max(0, y / STEP - r)):int(math.ceil(y / STEP + r)), int(max(0, x / STEP - r)):int(math.ceil(x / STEP + r))]
        q[s] += p[column] / q[s].size
        where[ref] = s
    T = sl.spsolve(sp.csc_matrix((np.concatenate(G), (np.concatenate(I), np.concatenate(J))), shape=(nx * ny, nx * ny)), q.ravel()).reshape(ny, nx)
    return T, where


def main():
    at, bad = places(), 0
    show = ("D2", "U1", "U10", "U4", "U40", "U21", "U60")
    print("| case | heat | board, mean and hottest | " + " | ".join("%s %s" % (r, PARTS[r][5]) for r in show) + " | nearest to its limit |")
    print("|---|---|---|" + "---|" * (len(show) + 1))
    for name, column, low, high, must in CASES:
        T, where = field(at, column, low, high)
        t = {r: T[where[r]].max() + (0 if p[5] == "board" else p[column] * p[2]) for r, p in PARTS.items()}
        near = min(PARTS, key=lambda r: PARTS[r][4] - t[r])
        over = [r for r in PARTS if t[r] > PARTS[r][4]]
        print("| %s | %.1f W | %.0f, %.0f C | %s | %s: %.0f of %d C%s |" % (name, sum(p[column] for p in PARTS.values()), T.mean(), T.max(), " | ".join("%.0f C" % t[r] for r in show), near, t[near],
                                                                       PARTS[near][4], " **over: %s**" % " ".join(over) if over else ""))
        bad |= must and bool(over)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
