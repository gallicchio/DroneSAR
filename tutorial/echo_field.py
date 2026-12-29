#!/usr/bin/env python3
"""The electric field under receiver 1's own copper, from the antenna's jack to the mixer, for one of the tutorial's films (anim_board.py walk_in).

    ~/.local/micromamba/envs/em/bin/python tutorial/echo_field.py       makes tutorial/echo_field.npz from the field review's file (seconds)

Solved in 3D by openEMS from the board's own file (docs/reviews/2026-12-28-field.md, windows rxa and rxb): the field that points up or down, half way between
the top copper and the ground 0.21 mm under it, at 5.8 GHz, on a grid of 0.04 mm. The chips are not solved but joined on with their data sheets' figures (the filter's loss, the
amplifier's gain, an ideal balun), and the phase across each chip is a choice. The half after the amplifier is stored divided by its gain in voltage.

The film shows a voltage: the field times the distance to the ground under it, which is 0.21 mm, and up to 0.64 where the first ground plane is opened under a part's pads. How far it
is there for the field is fitted (heights()): the field jumps at each opening, the voltage cannot."""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "echo_field.npz")
FROM = os.path.join(os.path.dirname(HERE), "sim", "em_lib", "data", "em3d", "anim_rx1.npz")
PATH = dict(ANT_R1=0, RX1_F=0, LNA21_I=0, LNA21_O=0, RX1_A=0, RX1_BP=1, RX1_P=1, RX1_BN=2, RX1_N=2)     # which way: 0 the one line, 1 and 2 the pair after the balun


H1 = 0.2104                                             # mm from the top copper to In1 (head/gen/stack.py)


def step(x, x0, x1, inset, width):
    """1 inside x0..x1 and 0 outside, the edges moved inward and rounded: near an opening's edge the field still reaches the first plane."""
    return 0.5 * (np.tanh((x - x0 - inset) / width) - np.tanh((x - x1 + inset) / width))


def heights(x, along, boxes):
    """For each opening, how much farther the ground is for the field above it, so that the voltage along the line has no step at its edges: a voltage has none.
    [(factor, inset, width)]; 3.0 would be a wide plate over In2."""
    from scipy.optimize import minimize
    got = []
    for x0, y0, x1, y1 in boxes:
        way = 0 if abs((y0 + y1) / 2 - 11.5) < 0.15 else 1 if (y0 + y1) / 2 < 11.5 else 2
        m = (x > x0 - 0.7) & (x < x1 + 0.7) & ~np.isnan(along[way])
        xs, v = x[m], along[way][m]
        keep = np.diff(xs) < 0.05                       # a part's gap between its two pads is no step of the line's

        def rough(q):
            u = v * (1 + (q[0] - 1) * step(xs, x0, x1, q[1], q[2]))
            return np.sum(np.abs(np.diff(u))[keep] ** 2) / np.mean(np.abs(u)) ** 2
        best = min((minimize(rough, (g, s, 0.1), bounds=((1, 3.05), (-0.1, 0.45), (0.04, 0.35)), method="L-BFGS-B") for g in (1.4, 2.0, 2.6) for s in (0.0, 0.2)), key=lambda r: r.fun)
        got.append(tuple(best.x))
    return got


def sampled(E, x, y, u):
    """The mean over the copper u in every column."""
    from shapely import contains_xy
    X, Y = np.meshgrid(x, y)
    out = np.full((3, x.size), np.nan, complex)
    for w in (0, 1, 2):
        m = contains_xy(u[w], X, Y) & ((np.abs(Y - 11.5) < 0.17) if w == 0 else (np.abs(Y - 11.77) < 0.75))
        c = m.sum(0)
        out[w, c > 0] = (np.where(m, E, 0).sum(0) / np.maximum(c, 1))[c > 0]
    return out


def make():
    import sys
    from shapely import wkt
    from shapely.ops import unary_union
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "head", "gen"))
    import rfplan
    d = np.load(FROM)
    x, y, E = d["x"], d["y"], d["E"] * H1
    g = {}
    for t, n in zip(d["copper_wkt"], d["copper_net"]):
        g.setdefault(str(n), []).append(wkt.loads(str(t)))
    # what hangs on the line to the side (the tap, the diode) is left out by keeping to 0.17 mm of its middle where it runs straight
    u = [unary_union([p for n, v in PATH.items() if v == w for p in g[n]]) for w in (0, 1, 2)]
    boxes = [b for _, b in rfplan.openings() if b[2] < x[-1] and b[0] > x[0] + 2 and b[1] > y[0] and b[3] < y[-1]]
    X, Y = np.meshgrid(x, y)
    for (x0, y0, x1, y1), (f, s, w) in zip(boxes, heights(x, sampled(E, x, y, u), boxes)):
        print("opening at %.1f to %.1f mm: %.2f times the height, %.2f mm inside its edges, over %.2f mm" % (x0, x1, f, s, w))
        E = E * (1 + (f - 1) * step(X, x0, x1, s, w) * step(Y, y0, y1, -0.1, 0.1))
    along = sampled(E, x, y, u)
    peak = float(np.nanmax(np.abs(along)))
    q = np.round(np.stack([E.real, E.imag]) / peak * 12000).clip(-32000, 32000).astype(np.int16)
    np.savez_compressed(FILE, E=q, x=x, y=y, along=along / peak, gain=float(d["lna_voltage_gain"]), seam=float(d["seam"]), peak=peak / 1e3, f=float(d["f"]))
    print("%s: %d kB; the highest voltage for 1 W in: %.1f" % (os.path.basename(FILE), os.path.getsize(FILE) // 1024, peak / 1e3))


def load():
    d = np.load(FILE)
    return dict(E=(d["E"][0] + 1j * d["E"][1]) / 12000, **{k: d[k] for k in ("x", "y", "along", "gain", "seam", "peak", "f")})


def numbers():
    """What the film and the README say of it."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "head", "gen"))
    import stack
    k = load()
    eff = float(np.interp(5.7875e9, sorted(stack.LINE_EEFF_AT), [stack.LINE_EEFF_AT[v] for v in sorted(stack.LINE_EEFF_AT)]))
    a = k["along"]
    pair = (k["x"] > 77.2) & (k["x"] < 78.6)
    r = a[1][pair] / a[2][pair]
    return dict(wave=299.792458 / 5.7875 / np.sqrt(eff), gain=float(k["gain"]), period=1e12 / float(k["f"]),
                unlike=float(np.abs(20 * np.log10(np.abs(r))).max()), off=float(np.abs(np.degrees(np.angle(-r))).max()),
                volt=1e6 * np.sqrt(0.13e-12 * 50))


if __name__ == "__main__":
    make()
    print(numbers())
