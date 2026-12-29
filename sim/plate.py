#!/usr/bin/env python3
"""The heat plate of the stack (mech/pod.py's, from mech/settings.json): does it keep the head's amplifier cool when the digitizer stands behind it?

    ~/.local/micromamba/envs/em/bin/python sim/plate.py          exit 1 if a junction passes its limit in a case the design rests on (5 s). head/build.py runs it

The design's rule, which the cases follow (2026-12-26; until then the script failed on a case that no rule excluded, and nobody ran it): 250 mW is for an
amplifier that draws a typical current. Step 7 of docs/BRINGUP.md measures it. One that idles near its data sheet's most (0.45 A, where 0.35 is typical) stays at
100 mW. So "hot at 250 mW" is printed and may pass its limit, and "hot at 100 mW" must hold.

COMPUTED, NOT MEASURED, and rough in the same way as sim/thermal.py, whose heats and resistances it uses: the air's coefficients are guesses. That script
gave the plate one number, 0.30 W/K, as an estimate. Here it is a sheet of aluminium of the drawn shape: glued by its pad to the head's back, cooled on
its under side by what air passes between the boards, and on both faces of the wing that stands out past the west edge.
"""
import json
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import thermal as TH                                                    # noqa: E402

PL = TH.PL
S = 1.0                                                                 # mm
K_AL, K_PAD = 150.0, 3.0                                                # W/mK: a bending alloy (5052 is 138), an ordinary silicone pad
SET = json.load(open(os.path.join(HERE, "..", "mech", "settings.json"), encoding="utf-8"))["plate"]
AIR = 40.0


def solve(h_top, h_gap, h_out, mw, hot=False, wing=True, plate=True, pad=K_PAD, field=False):
    """field=True: the head's temperature as a map (a row for each mm from north to south) comes back as a sixth value, for a picture."""
    out = int(round((SET["wing"] + SET["rise"]) / S)) if wing else 0
    nx, ny = int(PL.W / S), int(PL.H / S)
    X, Y = np.meshgrid((np.arange(nx + out) - out + 0.5) * S, (np.arange(ny) + 0.5) * S)
    metal = (Y > SET["north"]) & (Y < SET["south"]) & (X < SET["east"]) | (Y >= SET["south"]) & (X < SET["foot_east"]) & (X > 0)
    metal &= plate
    head = np.arange(nx * ny).reshape(ny, nx)
    al = -np.ones(X.shape, int)
    al[metal] = nx * ny + np.arange(metal.sum())
    n = nx * ny + metal.sum()
    I, J, G, d, q = [], [], [], np.zeros(n), np.zeros(n)

    def join(a, b, g):
        I.extend([a, b]); J.extend([b, a]); G.extend([np.full(len(a), -g)] * 2)                      # noqa: E702
        np.add.at(d, a, g); np.add.at(d, b, g)                                                       # noqa: E702
    join(head[:, :-1].ravel(), head[:, 1:].ravel(), TH.KT)
    join(head[:-1].ravel(), head[1:].ravel(), TH.KT)
    kt = K_AL * SET["t"] * 1e-3
    for a, b in ((al[:, :-1], al[:, 1:]), (al[:-1], al[1:])):
        ok = (a >= 0) & (b >= 0)
        join(a[ok], b[ok], kt)
    under = al[:, out:]
    ok = under >= 0
    area = (S * 1e-3) ** 2
    join(head[ok], under[ok], pad / (SET["pad"] * 1e-3) * area)
    d[head.ravel()] += h_top * area
    d[head[~ok]] += h_gap * area
    d[under[ok]] += h_gap * area
    w = al[:, :out]
    d[w[w >= 0]] += 2 * h_out * area
    amps, pa = TH.PA[mw]
    if hot:
        pa += amps * (TH.HOT - 1) * 5.0
        amps *= TH.HOT
    where, heat = {}, {}
    for ref, (p, _, _, size, _, _) in TH.PARTS.items():
        p = pa if ref == "U12" else amps * 1.0 if ref == "U41" else p
        x, y = PL.P[ref][:2]
        r = max(size / 2, 0.5)
        s = head[int((y - r) / S):int(np.ceil((y + r) / S)), int((x - r) / S):int(np.ceil((x + r) / S))].ravel()
        q[s] += p / len(s)
        where[ref], heat[ref] = s, p
    k = np.arange(n)
    M = sp.csc_matrix((np.concatenate(G + [d]), (np.concatenate(I + [k]), np.concatenate(J + [k]))), shape=(n, n))
    T = AIR + sl.spsolve(M, q)
    tj = {r: T[where[r]].max() + heat[r] * (TH.PARTS[r][1] + (TH.VIA / TH.PARTS[r][2] if TH.PARTS[r][2] else 0)) for r in where}
    out_w = 2 * h_out * area * (T[w[w >= 0]] - AIR).sum() if out else 0.0
    res = T[:nx * ny].mean(), (T[under[ok]].mean() if ok.any() else float("nan")), tj, out_w, sum(heat.values())
    return res + (T[:nx * ny].reshape(ny, nx),) if field else res


CASES = (                                                               # top of the head, between the boards, the wing: W/m2K; mW; a hot part; wing; plate; must hold
    ("no plate, a fan on the top only", 25, 5, 25, 250, False, False, False, False),
    ("the plate without its wing", 25, 8, 25, 250, False, False, True, False),
    ("**the plate as drawn**, a fan or the propellers' wash", 25, 8, 25, 250, False, True, True, True),
    ("the same, an amplifier at the top of its current: against the rule", 25, 8, 25, 250, True, True, True, False),
    ("the same, 100 mW", 25, 8, 25, 100, False, True, True, True),
    ("the same, 100 mW, an amplifier at the top of its current", 25, 8, 25, 100, True, True, True, True),
    ("strong wash", 40, 15, 40, 250, False, True, True, True),
    ("still air: the bench without a fan", 10, 5, 10, 250, False, True, True, False),
)


def main():
    print("Air at %.0f C.\n\n| case | heat | board, mean | plate, mean | leaves by the wing | amplifier's junction | nearest to its limit |\n|---|---|---|---|---|---|---|" % AIR)
    bad = 0
    for name, a, b, c, mw, hot, wing, plate, must in CASES:
        mean, al, tj, ww, total = solve(a, b, c, mw, hot, wing, plate)
        near = min(tj, key=lambda r: TH.PARTS[r][4] - tj[r])
        over = tj[near] > TH.PARTS[near][4]
        print("| %s | %.1f W | %.0f C | %s | %.1f W | %.0f C | %s: %.0f of %d C%s |" % (name, total, mean, "%.0f C" % al if plate else "", ww, tj["U12"], near, tj[near], TH.PARTS[near][4], " **over**" if over else ""))
        bad |= must and over
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
