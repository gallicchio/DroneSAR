#!/usr/bin/env python3
"""Our simulated raw data through Forstén's torchbp (MIT licence): does his library focus what our radar records, and can it mend a track that is wrong?

    python sim/torchbp_check.py        under a minute on a processor; prints a table and writes docs/images/torchbp_sim.png

Needs numpy, matplotlib, torch and torchbp (github.com/Ttl/torchbp: install torch first, then `pip install --no-build-isolation .` in its folder; with no graphics
card set USE_CUDA=0). Tried with torch 2.16.0 on a processor and torchbp of 2026-11-29 (1affd41).

What had to be the same on both sides, and is the reason for this file:
  - axes: his x is the distance across the track and his y runs along it; sim/image.py has them the other way round
  - sign: his echo's phase falls with distance (exp -j), ours rises, so the range profiles are conjugated
  - the autofocus's estimator: his default "pd" left this track as it was (5.0 mm before, 4.7 after); "wls", which weighs each target by how clean it is, mends it
  - the frequency the phase is counted from is that of the FIRST sample of a sweep, 5655 MHz, not the middle
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import image as I                                                       # noqa: E402

PAD = 4
STEP = 0.15


def profiles(data):
    w = np.hanning(I.N + 1)[:I.N]
    return np.conj(np.fft.fft(np.pad(data * w, ((0, 0), (0, (PAD - 1) * I.N))), axis=1)) / w.sum()


def main():
    try:
        import torch
        import torchbp
    except ImportError as e:
        print("not run: %s (the top of this file says how to install it)" % e)
        return 2
    torch.set_num_threads(4)
    pts, y0 = I.scene()
    n = int(I.AP / (I.V * I.PRI))
    along = (np.arange(n) - n / 2) * I.V * I.PRI
    prof = profiles(I.raw(pts, along)) * (np.hanning(n + 2)[1:-1] / np.hanning(n + 2)[1:-1].mean())[:, None]
    data = torch.tensor(prof.astype(np.complex64))
    s = np.linspace(0, 1, n)
    wander = sum(I.RNG.normal() / k * np.sin(2 * math.pi * k * s + I.RNG.uniform(0, 6.28)) for k in range(1, 5))
    wander *= 0.010 / wander.std()
    nx, ny = int(22 / STEP), int(24 / STEP)
    grid = {"x": (y0 - 11, y0 + 11), "y": (-12, 12), "nx": nx, "ny": ny}
    res = I.C / (2 * (I.F1 - I.F0) * PAD)

    def track(across):
        return torch.tensor(np.stack([across, along, np.full(n, I.H)], 1).astype(np.float32))

    def form(pos):
        return torchbp.ops.backprojection_cart_2d(data, grid, I.F0, res, pos).squeeze()

    good = form(track(np.zeros(n)))
    bad = form(track(wander))
    mended, phi = torchbp.autofocus.gpga(None, data, track(wander), I.F0, res, grid, fcenter=I.FC, max_iters=8, estimator="wls")
    shots = [("The track known exactly", good), ("The track wrong by 1 cm rms", bad), ("The same, after torchbp's autofocus", mended.squeeze())]
    shots = [(t, np.abs(i.detach().numpy())) for t, i in shots]
    top = shots[0][1].max()
    ours = np.abs(I.focus(I.raw(pts, along), along, np.zeros(n), np.arange(ny) * STEP - 12, y0 - 11 + np.arange(nx) * STEP))
    a, b = shots[0][1] / top, ours / ours.max()
    print("| | |\n|---|---|")
    print("| his picture and ours, both with the true track: correlation | %.4f |" % np.corrcoef(a.ravel(), b.ravel())[0, 1])
    print("| brightest corner, track wrong by 1 cm rms | %.1f dB |" % (20 * math.log10(shots[1][1].max() / top)))
    print("| the same after autofocus | %.1f dB |" % (20 * math.log10(shots[2][1].max() / top)))
    left = wander + torchbp.util.phase_to_distance(phi, I.FC).numpy()     # his correction, added to where the track was believed to be; the truth is 0
    left = left - np.polyval(np.polyfit(along, left, 1), along)         # a steady slip only moves the picture: no autofocus can see it
    start = wander - np.polyval(np.polyfit(along, wander, 1), along)
    print("| track error across, its straight-line part taken out: before, after | %.1f mm, %.1f mm |" % (1e3 * start.std(), 1e3 * left.std()))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 5.2), sharey=True, layout="constrained")
    for p, (name, img) in zip(ax, shots):
        m = p.imshow(20 * np.log10(img / top + 1e-9), extent=(-12, 12, y0 - 11, y0 + 11), origin="lower", cmap="Blues_r", vmin=-50, vmax=0)
        p.set_title(name, loc="left", fontsize=12)
        p.set_xlabel("along the track, m")
    ax[0].set_ylabel("across the track, m")
    fig.colorbar(m, ax=ax, label="dB under the brightest corner reflector", shrink=0.9)
    fig.savefig(os.path.join(os.path.dirname(HERE), "docs", "images", "torchbp_sim.png"), dpi=90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
