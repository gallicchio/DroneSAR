#!/usr/bin/env python3
"""How warm the head gets: the board as a conducting sheet, each chip a heat source, the air on both faces.

    ~/.local/micromamba/envs/em/bin/python sim/thermal.py        prints a Markdown table; exit 1 if a junction passes its limit in moving air at 200 mW (3 s)

COMPUTED, NOT MEASURED, and rough: the air's coefficient is a guess (still air with radiation about 10 W/m2K a face; a fan or a propeller's wash 25 to 50).
The sheet: two copper layers of 35 um and four of 15.2, 80 % full, as one conductor; the temperature is the same through the thickness, but for the vias
under each chip. The shield frames are left out (they carry heat, but their covers keep the air off: the two are taken as even). Currents are estimates.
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
    "U12": (3.2, 17.0, 25, 2.7, 170, "PA at its strongest, 28 dBm at the jack: 5 V at 0.8 A (estimate) less 0.8 W sent; 17 K/W, 170 C for 1e6 hours"),
    "U41": (0.85, 1.7, 9, 3.2, 125, "TPS7A4700, 6 V to 5 V at 0.85 A"), "U42": (0.88, 1.7, 9, 3.2, 125, "the same at 0.88 A"),
    "U22": (1.22, 2.5, 4, 2.1, 150, "ADL5380: 5 V at 245 mA"), "U32": (1.22, 2.5, 4, 2.1, 150, "the same"),
    "U21": (0.45, 48.0, 3, 1.0, 190, "QPL9503: 5 V at 90 mA; 48 K/W"), "U31": (0.45, 48.0, 3, 1.0, 190, "the same"), "U4": (0.45, 48.0, 3, 1.0, 190, "the same"),
    "U2": (0.08, 30.0, 9, 2.7, 125, "HMC431: 3 V at 27 mA; its K/W a guess"), "U1": (0.17, 20.0, 9, 2.6, 125, "LMX2491: 3.3 V at 50 mA"),
    "U23": (0.06, 30.0, 4, 1.7, 125, "THS4541: 5 V at 10 mA"), "U24": (0.06, 30.0, 4, 1.7, 125, ""), "U33": (0.06, 30.0, 4, 1.7, 125, ""), "U34": (0.06, 30.0, 4, 1.7, 125, ""),
    "U44": (0.12, 60.0, 0, 1.5, 125, "3.0 V regulator"), "U45": (0.10, 60.0, 0, 1.5, 125, "3.3 V regulator"),
}
FLIGHT = 2.7                                            # W in the PA at 23 dBm at the jack: between its 0.52 A at 22 dBm out (typical) and the estimate above
SINK = 0.08                                             # W/K: a 20 by 20 mm heat sink taped to the back under the PA, about 12 K/W in moving air (estimate)
CASES = ((10, FLIGHT, 0, "still air, 200 mW sent"), (25, FLIGHT, 0, "a small fan, 200 mW"), (25, 3.2, 0, "a small fan, 600 mW"),
         (25, 3.2, SINK, "the same with a 20 mm heat sink behind the PA"), (40, FLIGHT, 0, "a propeller's wash, 200 mW"), (40, 3.2, 0, "a propeller's wash, 600 mW"))


def field(h, pa, sink):
    nx, ny = int(PL.W / STEP), int(PL.H / STEP)
    n = nx * ny
    k = np.arange(n).reshape(ny, nx)
    I, J, G = [], [], []
    for a, b in ((k[:, :-1].ravel(), k[:, 1:].ravel()), (k[:-1].ravel(), k[1:].ravel())):
        I += [a, b, a, b]
        J += [b, a, a, b]
        G += [np.full(len(a), -KT)] * 2 + [np.full(len(a), KT)] * 2
    I.append(k.ravel()); J.append(k.ravel()); G.append(np.full(n, 2 * h * (STEP * 1e-3) ** 2))         # noqa: E702
    q = np.zeros((ny, nx))
    where = {}
    x, y = PL.P["U12"][:2]
    s = k[int((y - 10) / STEP):int((y + 10) / STEP), int((x - 10) / STEP):int((x + 10) / STEP)].ravel()
    I.append(s); J.append(s); G.append(np.full(len(s), sink / len(s)))                                 # noqa: E702
    for ref, (w, _, _, size, _, _) in PARTS.items():
        w = pa if ref == "U12" else w
        x, y = PL.P[ref][:2]
        r = size / 2 / STEP
        s = np.s_[int(max(0, y / STEP - r)):int(np.ceil(y / STEP + r)), int(max(0, x / STEP - r)):int(np.ceil(x / STEP + r))]
        q[s] += w / q[s].size
        where[ref] = s
    T = sl.spsolve(sp.csc_matrix((np.concatenate(G), (np.concatenate(I), np.concatenate(J))), shape=(n, n)), q.ravel()).reshape(ny, nx)
    return T, where


def main():
    air = 40.0
    total = sum(p[0] for p in PARTS.values())
    print("Heat in the model: %.1f W on %.0f by %.0f mm. Air at %.0f C.\n" % (total, PL.W, PL.H, air))
    print("| case | board, mean | " + " | ".join("%s junction" % r for r in ("U12", "U21", "U22", "U41")) + " | nearest to its limit |")
    print("|---|---|---|---|---|---|---|")
    bad = 0
    for h, pa, sink, name in CASES:
        T, where = field(h, pa, sink)
        tj = {}
        for ref, (w, rj, nv, _, lim, _) in PARTS.items():
            w = pa if ref == "U12" else w
            tj[ref] = air + T[where[ref]].max() + w * (rj + (VIA / nv if nv else 0))
        near = min(PARTS, key=lambda r: PARTS[r][4] - tj[r])
        print("| %s, %d W/m2K | %.0f C | %s | %s: %.0f of %d C |" % (name, h, air + T.mean(), " | ".join("%.0f C" % tj[r] for r in ("U12", "U21", "U22", "U41")),
                                                                  near, tj[near], PARTS[near][4]))
        bad |= h >= 25 and (sink or pa < 3) and tj[near] > PARTS[near][4]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
