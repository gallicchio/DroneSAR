#!/usr/bin/env python3
"""Other ways to stand the two panels on the pod, each asked of couple.py's arithmetic: what one bare panel's field puts into the other's jacks.
COMPUTED, NOT MEASURED, and WITHOUT the fence, the pod and the aircraft: it ranks placements, it does not give the pod's coupling.

    ~/.local/micromamba/envs/em/bin/python antenna/sim/tol_place.py [CASE_H CASE_V]         five minutes on one thread

The frame is the sending panel's, seen from its front: x to the right, y up the panel, z out of it. On the pod (mech/settings.json) the receiving
panel is 216 mm to the LEFT of the sending one seen so, at x = -216: the side on which the sending panel has its V jack and the V network's side line.
As drawn the sending panel's V side line looks toward the receiving panel and the receiving panel's looks away; with the receiving panel turned both
look inward."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["EM_SCRATCH"] = ""                           # the boxes are in antenna/sim/out, where solve_panel.py left them
import numpy as np                                      # noqa: E402
import couple                                           # noqa: E402

couple.TMP = os.path.join(HERE, "out")
# (what, where the receiving panel's middle is (mm), turned in its own plane by (degrees))
PLACES = [("as the pod has them: 216 mm apart", (-216, 0, 0), 0),
          ("the receiving panel turned half round (mech's rx_turned)", (-216, 0, 0), 180),
          ("the two panels exchanged, left for right: the same as the first row with H to V and V to H exchanged, as it must be", (216, 0, 0), 0),
          ("the sending panel turned half round instead: both V side lines look outward", (216, 0, 0), 180),
          ("250 mm apart", (-250, 0, 0), 0), ("300 mm apart", (-300, 0, 0), 0),
          ("216 mm apart, the receiving panel 30 mm higher", (-216, 30, 0), 0), ("216 mm apart, 60 mm higher", (-216, 60, 0), 0),
          ("216 mm apart, 90 mm higher (corner to corner)", (-216, 90, 0), 0),
          ("216 mm apart, the receiving panel 20 mm farther forward", (-216, 0, 20), 0)]


def main(argv):
    nh, nv = argv if len(argv) == 2 else ("p_q_H", "p_q_V")
    B = {"H": couple.Box(nh, 3), "V": couple.Box(nv, 3)}
    print("| the receiving panel | H to H | V to V | H to V | V to H |   (dB, the worst of five frequencies in the band; bare panels, no fence)\n|---|---|---|---|---|", flush=True)
    for what, sh, tu in PLACES:
        row = []
        for a, b in ("HH", "VV", "HV", "VH"):
            m = B[b].moved(sh, tu)
            row.append(max(20 * np.log10(abs(couple.s21(B[a], m, i))) for i in range(len(m.f))))
        print("| %s | " % what + " | ".join("%.1f" % v for v in row) + " |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
