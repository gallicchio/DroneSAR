#!/usr/bin/env python3
"""A look at one of the field files that sim/field/results.py writes (sim/em_lib/data/em3d/anim_*.npz): a still, or the frames as a GIF.

    python sim/field/show_anim.py sim/em_lib/data/em3d/anim_tx_h.npz out.png          one frame (phase 0), copper outlined
    python sim/field/show_anim.py sim/em_lib/data/em3d/anim_tx_h.npz out.gif          all frames
    ... out.png log                                                                   the field's size in dB under its peak, 60 dB deep

numpy, matplotlib and shapely; the GIF needs pillow. The file's own `note` says what the field is and what was assumed; this script only draws it.
In the file: x, y (board millimetres, y grows southward), E[y, x] complex (a frame at phase p is Re(E exp(jp))), frames[32, y, x] (the same, divided by
`peak`), copper_wkt and copper_net (the top layer's copper).
"""
import sys

import numpy as np


def load(path):
    d = np.load(path, allow_pickle=False)
    from shapely import wkt
    return d, [wkt.loads(str(s)) for s in d["copper_wkt"]], [str(n) for n in d["copper_net"]]


def draw(ax, d, polys, nets, frame, clip=0.5, log=False):
    x, y = d["x"], d["y"]
    ext = [x[0], x[-1], y[-1], y[0]]
    if log:
        v = 20 * np.log10(np.abs(d["E"]) / float(d["peak"]) + 1e-6)
        im = ax.imshow(v, extent=ext, cmap="magma", vmin=-60, vmax=0, interpolation="bilinear")
    else:
        im = ax.imshow(d["frames"][frame].astype(float), extent=ext, cmap="RdBu_r", vmin=-clip, vmax=clip, interpolation="bilinear")
    for g, net in zip(polys, nets):
        xs, ys = g.exterior.xy
        ax.plot(xs, ys, color="0.25" if net == "GND" else "k", lw=0.3 if net == "GND" else 0.7)
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(y[-1], y[0])
    ax.set_aspect("equal")
    ax.set_xlabel("mm from the board's west edge")
    ax.set_ylabel("mm from its north edge")
    return im


def main(a):
    if len(a) < 2:
        print(__doc__)
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d, polys, nets = load(a[0])
    x, y = d["x"], d["y"]
    wide = 11.0
    fig, ax = plt.subplots(figsize=(wide, wide * (y[-1] - y[0]) / (x[-1] - x[0]) + 0.9))
    log = "log" in a[2:]
    if a[1].endswith(".gif"):
        from matplotlib.animation import FuncAnimation, PillowWriter
        im = draw(ax, d, polys, nets, 0)
        fig.colorbar(im, ax=ax, shrink=0.8, label="vertical E field under the top copper, of its peak")

        def step(i):
            im.set_data(d["frames"][i].astype(float))
            return [im]
        FuncAnimation(fig, step, frames=len(d["frames"]), blit=True).save(a[1], writer=PillowWriter(fps=16), dpi=80)
    else:
        im = draw(ax, d, polys, nets, 0, log=log)
        fig.colorbar(im, ax=ax, shrink=0.8, label="dB under the peak" if log else "vertical E field under the top copper, of its peak")
        fig.savefig(a[1], dpi=130, bbox_inches="tight")
    print("wrote", a[1])


if __name__ == "__main__":
    main(sys.argv[1:])
