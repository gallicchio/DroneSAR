#!/usr/bin/env python3
"""How warm the head gets: the board as a conducting sheet, each chip a heat source, the air on one face or both.

    ~/.local/micromamba/envs/em/bin/python sim/thermal.py        prints a Markdown table; exit 1 if a junction passes its limit in the case the design rests on (3 s)

COMPUTED, NOT MEASURED, and rough: the air's coefficient is a guess (still air with radiation about 10 W/m2K a face; a fan or a propeller's wash 25 to 50).
The sheet: two copper layers of 35 um and four of 15.2, 80 % full, as one conductor; the temperature is the same through the thickness, but for the vias
under each chip. The shield frames are left out (they carry heat, but their covers keep the air off: the two are taken as even).

The amplifier's heat is its data sheet's efficiency curve at 5.8 GHz (page 5, read off the curve; an LTE signal, where ours is steady): heat = sent / PAE - sent.
It hardly follows the power sent, because the part is a linear amplifier that idles at 0.35 A: that is the finding of the review of 2026-12-24.
"""
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import place as PL                                                      # noqa: E402

STEP = 0.5                                              # mm
KT = 385 * 0.8 * (2 * 35e-6 + 4 * 15.2e-6) + 0.8 * 1.5e-3               # W/K a square
VIA = 1.55e-3 / (385 * np.pi * 0.25e-3 * 18e-6) / 3     # K/W of one via, a third of the way through: the inner planes take most of the heat on the way
# ref: (watts, junction to paddle K/W, vias under it, paddle mm, junction's limit C, where the figures are from)
PARTS = {
    "U12": (2.8, 17.0, 25, 2.7, 170, "QPA9501: see PA below; 17 K/W, 170 C for 1e6 hours"),
    "U41": (0.66, 1.7, 9, 3.2, 125, "TPS7A4700, 6 V to 5 V at the amplifier's current"), "U42": (0.82, 1.7, 9, 3.2, 125, "the same at 0.82 A"),
    "U22": (1.22, 2.5, 9, 2.1, 150, "ADL5380: 5 V at 245 mA, the table's figure with 1.5 k on ADJ; ours is open, which is less"), "U32": (1.22, 2.5, 9, 2.1, 150, "the same"),
    "U21": (0.33, 48.0, 3, 1.0, 190, "QPL9503: 5 V at 65 mA, the top of what 4.3 k sets; 48 K/W"), "U31": (0.33, 48.0, 3, 1.0, 190, "the same"),
    "U4": (0.33, 48.0, 3, 1.0, 190, "the same"),
    "U2": (0.08, 30.0, 9, 2.7, 125, "HMC431: 3 V at 27 mA; its K/W a guess"), "U1": (0.17, 20.0, 9, 2.6, 125, "LMX2491: 3.3 V at 50 mA"),
    "U23": (0.06, 30.0, 4, 1.7, 125, "THS4541: 5 V at 10 mA"), "U24": (0.06, 30.0, 4, 1.7, 125, ""), "U33": (0.06, 30.0, 4, 1.7, 125, ""), "U34": (0.06, 30.0, 4, 1.7, 125, ""),
    "U44": (0.12, 60.0, 0, 1.5, 125, "3.0 V regulator"), "U45": (0.10, 60.0, 0, 1.5, 125, "3.3 V regulator"),
}
# The amplifier: mW at the jack -> (amperes from 5 V, watts of heat in it). 3.1 dB are lost between it and the jack. Typical parts.
#   asleep (PA_EN low)   8 uA
#   awake, nothing sent  0.35 A (0.25 to 0.45)                                   the table, page 2
#   100 mW at the jack   23.1 dBm out, PAE  8.1 %: 2.52 W in, 0.50 A, 2.3 W of heat
#   250 mW               27.1 dBm out, PAE 15.6 %: 3.29 W in, 0.66 A, 2.8 W
#   600 mW               30.9 dBm out, past the curve's end; about 28 % (estimate): 0.88 A, 3.2 W
# A part at the top of its current (650 mA where 520 is typical at 22 dBm out) draws a quarter more.
PA = {0: (0.0, 0.0), 100: (0.50, 2.3), 250: (0.66, 2.8), 600: (0.88, 3.2)}
HOT = 650.0 / 520.0
SINK = 0.08                                             # W/K: a 20 by 20 mm heat sink taped to the back under the PA, about 12 K/W in moving air (estimate)
PLATE = 0.13                                            # W/K: the plate of docs/MECHANICS.md, as sim/plate.py computes it at its drawn shape (74 C mean here, 75 there; that script has the
#                                                         amplifier 7 C hotter, and is the one to believe). 0.30 stood here, a guess, and gave 128 C
# air W/m2K, faces the air reaches, mW sent, a hot part?, sink W/K, the amplifier's supply, what it is, does the design rest on it?
CASES = (
    (10, 2, 0, False, 0, 5.0, "still air, amplifier asleep", False),
    (10, 2, 250, False, 0, 5.0, "still air, 250 mW", False),
    (25, 2, 100, False, 0, 5.0, "a small fan on both faces, 100 mW", True),
    (25, 2, 250, False, 0, 5.0, "a small fan on both faces, 250 mW", True),
    (25, 2, 250, True, 0, 5.0, "the same, an amplifier at the top of its current", False),
    (25, 2, 600, False, 0, 5.0, "a small fan on both faces, 600 mW", False),
    (25, 1, 250, False, 0, 5.0, "stacked, the fan reaching the top face only, 250 mW", False),
    (25, 1, 250, False, PLATE, 5.0, "the same with a plate under the amplifier", False),
    (25, 2, 250, False, SINK, 5.0, "a small fan on both faces and a 20 mm heat sink, 250 mW", False),
    (40, 2, 250, False, 0, 5.0, "a propeller's wash on both faces, 250 mW", False),
    (25, 1, 250, False, 0, 3.4, "stacked, top face only, the amplifier on 3.4 V (its current there is a GUESS: 0.40 A)", False),
)


def field(h, pa, sink, faces=2, reg=None):
    nx, ny = int(PL.W / STEP), int(PL.H / STEP)
    n = nx * ny
    k = np.arange(n).reshape(ny, nx)
    I, J, G = [], [], []
    for a, b in ((k[:, :-1].ravel(), k[:, 1:].ravel()), (k[:-1].ravel(), k[1:].ravel())):
        I += [a, b, a, b]
        J += [b, a, a, b]
        G += [np.full(len(a), -KT)] * 2 + [np.full(len(a), KT)] * 2
    I.append(k.ravel()); J.append(k.ravel()); G.append(np.full(n, faces * h * (STEP * 1e-3) ** 2))         # noqa: E702
    q = np.zeros((ny, nx))
    where = {}
    x, y = PL.P["U12"][:2]
    s = k[int((y - 10) / STEP):int((y + 10) / STEP), int((x - 10) / STEP):int((x + 10) / STEP)].ravel()
    I.append(s); J.append(s); G.append(np.full(len(s), sink / len(s)))                                 # noqa: E702
    for ref, (w, _, _, size, _, _) in PARTS.items():
        w = pa if ref == "U12" else reg if ref == "U41" and reg is not None else w
        x, y = PL.P[ref][:2]
        r = size / 2 / STEP
        s = np.s_[int(max(0, y / STEP - r)):int(np.ceil(y / STEP + r)), int(max(0, x / STEP - r)):int(np.ceil(x / STEP + r))]
        q[s] += w / q[s].size
        where[ref] = s
    T = sl.spsolve(sp.csc_matrix((np.concatenate(G), (np.concatenate(I), np.concatenate(J))), shape=(n, n)), q.ravel()).reshape(ny, nx)
    return T, where


def main():
    air = 40.0
    rest = sum(p[0] for r, p in PARTS.items() if r not in ("U12", "U41"))
    print("Heat in the model at 250 mW sent: %.1f W on %.0f by %.0f mm, %.1f W of it in the amplifier and %.1f W in its regulator. Air at %.0f C.\n"
          % (rest + PA[250][1] + PA[250][0] * 1.0, PL.W, PL.H, PA[250][1], PA[250][0] * 1.0, air))
    print("| case | heat | board, mean | " + " | ".join("%s junction" % r for r in ("U12", "U21", "U22", "U41")) + " | nearest to its limit |")
    print("|---|---|---|---|---|---|---|---|")
    bad = 0
    for h, faces, mw, hot, sink, volts, name, must in CASES:
        amps, pa = PA[mw]
        if hot:
            pa += amps * (HOT - 1) * 5.0
            amps *= HOT
        if volts != 5.0:                                # a guess until it is measured: the data sheet gives no curve below 5 V
            amps = 0.40
            pa = volts * amps - mw * 2.04e-3            # what is sent leaves the amplifier 3.1 dB stronger than it reaches the jack
        reg = (6.0 - volts) * amps
        T, where = field(h, pa, sink, faces, reg)
        tj = {}
        for ref, (w, rj, nv, _, lim, _) in PARTS.items():
            w = pa if ref == "U12" else reg if ref == "U41" else w
            tj[ref] = air + T[where[ref]].max() + w * (rj + (VIA / nv if nv else 0))
        near = min(PARTS, key=lambda r: PARTS[r][4] - tj[r])
        over = tj[near] > PARTS[near][4]
        print("| %s, %d W/m2K | %.1f W | %.0f C | %s | %s: %.0f of %d C%s |" % (name, h, rest + pa + reg, air + T.mean(),
              " | ".join("%.0f C" % tj[r] for r in ("U12", "U21", "U22", "U41")), near, tj[near], PARTS[near][4], " **over**" if over else ""))
        bad |= must and over
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
