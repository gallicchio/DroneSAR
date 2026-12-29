#!/usr/bin/env python3
"""The first tutorial's picture of what the drone's path is worth: the farm focused with three tracks, as it comes and after the echoes have mended it.

    python3 tutorial/fig_track.py             docs/images/sar/tracks.png (from what processing/selfcal.py keeps in processing/build; made there if it is missing, two minutes)"""
import json
import os
import sys

import numpy as np

import draw as D
import radar as R
from draw import plt

sys.path.insert(0, os.path.join(os.path.dirname(R.HERE), "processing"))
import selfcal as S                                                     # noqa: E402

COLUMNS = (("line", "Nothing measured:\nthe line it was told to fly, %.0f cm off"), ("alone~", "A satellite receiver\nby itself"), ("fix+sensor", "The receiver with a base station,\nand the motion sensor"))


def tracks():
    missing = [n for n, _ in COLUMNS if not os.path.exists(os.path.join(S.BUILD, "selfcal_%s.npz" % n))]
    if missing:
        S.farm(missing)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    fig.text(0.03, 0.955, "How well must the drone know its path? And what if it does not?", fontsize=15, weight="semibold", va="center")
    fig.text(0.03, 0.912, "The same echoes, focused with three beliefs about where the drone was; below, after the echoes themselves have corrected the belief (self-calibration).", fontsize=11, color=D.SOFT, va="center")
    fig.text(0.985, 0.957, "simulated: one flight in wind, 300 m from the farm", fontsize=9.5, color=D.SOFT, ha="right", va="center")
    fig.text(0.125, 0.018, "in step to: how far the echoes of one thing are from adding up in step, rms. 3.2 mm is needed, 7.5 mm is pure chance. A steady drift is left out.", fontsize=9.5, color=D.SOFT, va="bottom")
    x0, w, h, gap = 0.125, 0.278, 0.355, 0.012
    for j, (name, words) in enumerate(COLUMNS):
        d = np.load(os.path.join(S.BUILD, "selfcal_%s.npz" % name))
        res = json.loads(str(d["res"]))
        if name == "line":                              # by how much the drone strayed from it, across and in height
            words = words % (100 * np.sqrt(((d["believed"] - d["true"])[:, 1:] ** 2).sum(1).mean()))
        for i, k in enumerate(("before", "after")):
            a = fig.add_axes((x0 + j * (w + gap), 0.445 - i * (h + 0.03), w, h))
            im = 20 * np.log10(np.abs(d[k]) + 1e-30)
            m = np.median(im[im > np.percentile(im, 20)])
            a.imshow(im, origin="lower", extent=(d["x"][0], d["x"][-1], d["y"][0], d["y"][-1]), cmap="gray", vmin=m - 17, vmax=m + 25, interpolation="lanczos", aspect="auto")
            a.set_xticks([]), a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
            a.text(0.985, 0.965, "in step to %.1f mm" % res["blur"][i], transform=a.transAxes, fontsize=11, weight="semibold", color="white", ha="right", va="top",
                   bbox=dict(fc=(0, 0, 0, 0.62), ec="none", pad=2.5))
            if i == 1 and j == 0:
                D.scale(a)
            if i == 0:
                a.set_title(words, fontsize=11.5, weight="semibold", color=D.INK, pad=5, linespacing=1.25)
            if j == 0:
                fig.text(x0 - 0.012, 0.445 - i * (h + 0.03) + h / 2, ("as it\ncomes", "after\nasking\nthe echoes")[i], fontsize=12, weight="semibold", color=(D.SOFT, D.ORANGE)[i], ha="right", va="center", linespacing=1.3)
    D.png("tracks", fig)


if __name__ == "__main__":
    tracks()
