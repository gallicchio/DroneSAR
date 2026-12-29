#!/usr/bin/env python3
"""The second tutorial's picture of somebody else's radio: what Wi-Fi and the pod's own clocks do in the sweeps, and the farm as recorded, with the hits thrown away, and with them weighed.

    python3 tutorial/fig_strangers.py         docs/images/circuit/strangers.png, from what processing/interference.py keeps in processing/build (made there if it is missing: a quarter of an hour)"""
import json
import os
import sys

import numpy as np

import draw as D
import radar as R
from draw import plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = os.path.dirname(R.HERE)
sys.path.insert(0, os.path.join(ROOT, "processing"))
import chain as CH                                                      # noqa: E402
import interference as I                                                # noqa: E402
import reader as RD                                                     # noqa: E402

NAME = "both"                                                           # a suburb's Wi-Fi and fifteen steady tones
HEAT = LinearSegmentedColormap.from_list("heat", ["#ffffff", "#fbd3e0", "#ee7fac", "#d6336c", "#5b1233"])


def waterfall(sweeps=170, first=1200):
    """What the neighbouring sweeps do not foretell, by sweep and by place in it, dB over the noise. -> (seconds, MHz, dB)."""
    path = os.path.join(CH.BUILD, "strangers_waterfall.npz")
    if not os.path.exists(path):
        rec, _ = I.recording(NAME)
        k0, k1, t = RD.usable()
        a, b = k0 // I.PIECE, -(-k1 // I.PIECE)
        k = np.flatnonzero(rec.pol == "H")[first - 400:first + sweeps + 400]
        raw = [rec.x[k, a * I.PIECE:b * I.PIECE, rx].astype(np.complex64) for rx in (0, 1)]
        xs = [x.copy() for x in raw]
        I.steady(xs)
        cube = [x.reshape(len(k), -1, I.PIECE) for x in xs]
        good = ~I.find(cube)
        left = 0
        for x, c in zip(raw, cube):
            f, _ = I.foretell(c, good, I.weights(I.likeness(c, good)))
            e = (np.abs(x.reshape(c.shape) - f) ** 2).mean(2)
            left = left + e / np.median(e) / 2
        mhz = (CH.PLAN.at(t[a * I.PIECE:b * I.PIECE]) - CH.FS_OUT / 2).reshape(-1, I.PIECE).mean(1) / 1e6
        np.savez(path, left=left[400:400 + sweeps], mhz=mhz)
    d = np.load(path)
    return np.arange(len(d["left"])) * 2 * CH.PERIOD / CH.FS, d["mhz"], 10 * np.log10(d["left"])


def strangers():
    res = json.load(open(os.path.join(ROOT, "processing", "results", "interference.json")))["cases"][NAME]
    noise = res["noise"]
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    fig.text(0.03, 0.955, "Somebody else's radio does not move with the sweep: so it can be seen, and taken out", fontsize=15.5, weight="semibold", va="center")
    fig.text(0.03, 0.912, "Wi-Fi over a suburb, and steady tones from the pod's own computers, on top of the farm's echoes.", fontsize=11.5, color=D.SOFT, va="center")
    t, mhz, left = waterfall()
    a = fig.add_axes((0.065, 0.14, 0.375, 0.69))
    a.imshow(left, origin="lower", extent=(mhz[0], mhz[-1], 0, 1e3 * t[-1]), aspect="auto", cmap=HEAT, vmin=1.0, vmax=26, interpolation="nearest")
    a.set_xlabel("where the sweep is, MHz"), a.set_ylabel("time, ms (each line is one sweep)")
    a.set_title("Each sweep, less what its neighbours foretell", fontsize=12.5, weight="semibold", color=D.INK, pad=8)
    fig.text(0.065, 0.035, "Dashes: bursts of Wi-Fi, each in its channel.  Upright: clocks.", fontsize=11, color=D.INK)
    x0, y0, w, h, gx, gy = 0.475, 0.49, 0.247, 0.34, 0.014, 0.085
    ref = np.load(os.path.join(CH.BUILD, "strangers_nothing_raw.npz"))
    im0 = 20 * np.log10(np.abs(ref["img"]) + 1e-30)
    m = np.median(im0[im0 > np.percentile(im0, 20)])
    ext = (ref["x"][0], ref["x"][-1], ref["y"][0], ref["y"][-1])
    for j, (f, words, more) in enumerate((("%s_raw" % NAME, "1  As recorded", "noise %.0f dB up" % noise["raw"]), ("%s_zero" % NAME, "2  The hits cut out, holes left", "far worse: %.0f dB" % noise["zero"]),
                                          ("%s_weigh" % NAME, "3  Weighed, and the holes worked out", "noise %.1f dB up" % noise["weigh"]), ("nothing_raw", "To compare: nobody there", "the receiver's own noise"))):
        a = fig.add_axes((x0 + (j % 2) * (w + gx), y0 - (j // 2) * (h + gy), w, h))
        a.imshow(20 * np.log10(np.abs(np.load(os.path.join(CH.BUILD, "strangers_%s.npz" % f))["img"]) + 1e-30), origin="lower", extent=ext, cmap="gray", vmin=m - 34, vmax=m + 22, interpolation="lanczos", aspect="auto")
        a.set_xticks([]), a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
        a.set_title(words, fontsize=12, weight="semibold", color=D.ORANGE if j == 2 else D.SOFT if j == 3 else D.INK, pad=5)
        a.text(0.985, 0.965, more, transform=a.transAxes, fontsize=11, weight="semibold", color="white", ha="right", va="top", bbox=dict(fc=(0, 0, 0, 0.66), ec="none", pad=2.5))
        if j == 3:
            D.scale(a)
    fig.text(0.985, 0.018, "simulated: the farm at 300 m, 100 mW; how much Wi-Fi there is over a real field is not known", fontsize=9.5, color=D.SOFT, ha="right", va="center")
    D.png("strangers", fig)


if __name__ == "__main__":
    D.OUT = os.path.join(ROOT, "docs", "images", "circuit")
    strangers()
