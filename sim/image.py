#!/usr/bin/env python3
"""Raw data as the radar would record it, and the image it makes: the whole idea in one short program.

    python sim/image.py          about 15 s with numpy; prints a table and writes docs/images/image_sim.png

1. A drone flies a straight line at 5 m/s, 110 m up. Every 2.2 ms it sends one sweep (the other polarization takes the turns between).
2. Each target returns the sweep late by tau. The mixer leaves a tone: phase 2 pi (fc tau + K tau t - K tau^2 / 2).
3. Noise is added at the level of sim/level_plan.py, echoes at the level of the radar equation.
4. A Fourier transform of each sweep turns tones into range.
5. Backprojection: for every point of the ground, ask each sweep what it heard at that point's distance, turn its phase back by the
   distance's own, and add. Where there is a target all the sweeps agree.
6. Once more with a track that is wrong by a centimetre or so, which is what satellites alone can give.
No ground clutter, no antenna pattern, no phase noise, no filter phase: what is here is geometry, bandwidth and thermal noise.
"""
import math
import os
import sys

import numpy as np

C = 299792458.0
F0, F1, T, PRI = 5655e6, 5920e6, 1e-3, 2.2e-3
FC, K = (F0 + F1) / 2, (F1 - F0) / T
V, H, R0 = 5.0, 110.0, 300.0            # m/s, m, slant range of the scene's middle
N = 800                                 # complex samples a sweep: 0.8 MS/s holds everything nearer than 450 m
PT, G, NF = 0.100, 10 ** 1.0, 10 ** 0.29   # W at the jack, at about 7.75 dB of attenuation on a typical board; 10 dBi antennas (assumed); 2.9 dB
LAM = C / FC
AP = 16.0                               # metres of track used
RNG = np.random.default_rng(1)


def scene():
    """[(x along the track, y across, m2)]: three corner reflectors of 12.6 m2, and letters made of 0.1 m2 points."""
    y0 = math.sqrt(R0 ** 2 - H ** 2)
    pts = [(-9.0, y0 - 7.0, 12.6), (9.0, y0 - 7.0, 12.6), (9.0, y0 + 8.0, 12.6)]
    font = {"S": "111 100 111 001 111", "A": "111 101 111 101 101", "R": "110 101 110 101 101"}
    for k, ch in enumerate("SAR"):
        for r, row in enumerate(font[ch].split()):
            for c, bit in enumerate(row):
                if bit == "1":
                    pts.append((-7.0 + 5.4 * k + 1.5 * c, y0 + 5.0 - 1.9 * r, 0.1))
    return np.array(pts), y0


def raw(pts, xs):
    """One row a sweep, in square roots of a watt at the antenna jack."""
    t = (np.arange(N) - N / 2) * T / N
    out = np.zeros((len(xs), N), complex)
    for px, py, rcs in pts:
        x = xs[:, None] + V * t[None, :]                # the drone moves 5 mm during a sweep, and the sweep hears it
        r = np.sqrt((x - px) ** 2 + py ** 2 + H ** 2)
        tau = 2 * r / C
        a = math.sqrt(PT * G * G * LAM ** 2 * rcs / (4 * math.pi) ** 3) / r ** 2
        out += a * np.exp(2j * math.pi * (FC * tau + K * tau * t - K * tau ** 2 / 2))
    p = 1.380649e-23 * 290 * NF * N / T
    return out + math.sqrt(p / 2) * (RNG.standard_normal(out.shape) + 1j * RNG.standard_normal(out.shape))


def focus(data, xs, ys_, gx, gy, pad=8):
    """The image on the grid gx by gy from where the drone is believed to be: (xs, ys_)."""
    w = np.hanning(N + 1)[:N]
    prof = np.fft.fft(np.pad(data * w, ((0, 0), (0, (pad - 1) * N))), axis=1) / w.sum()
    df = 1 / (T * pad)
    img = np.zeros((len(gy), len(gx)), complex)
    along = np.hanning(len(xs) + 2)[1:-1]
    for row, x, y, a in zip(prof, xs, ys_, along):
        tau = 2 * np.sqrt((gx[None, :] - x) ** 2 + (gy[:, None] - y) ** 2 + H ** 2) / C
        f = K * tau / df
        i = f.astype(int)
        u = f - i
        v = (1 - u) * row[i] * np.exp(1j * math.pi * i / pad) + u * row[i + 1] * np.exp(1j * math.pi * (i + 1) / pad)   # time counted from mid-sweep
        img += a * v * np.exp(-2j * math.pi * (FC * tau - K * tau ** 2 / 2))
    return img / along.sum()


def width(cut, step):
    """The width at half power of the peak of a cut, by interpolation."""
    p = np.abs(cut) ** 2
    i = int(np.argmax(p))
    h, e = p[i] / 2, []
    for s in (-1, 1):
        j = i
        while p[j] > h:
            j += s
        e.append(abs(j - i) - (h - p[j]) / (p[j - s] - p[j]))
    return sum(e) * step


def main():
    pts, y0 = scene()
    n = int(AP / (V * PRI))
    xs = (np.arange(n) - n / 2) * V * PRI
    data = raw(pts, xs)
    gx, gy = np.arange(-12, 12.01, 0.15), np.arange(y0 - 11, y0 + 11.01, 0.15)
    # the satellites' error: a wander of the kind a filtered RTK track shows, 1 cm rms across the track, slow against a sweep
    s = np.linspace(0, 1, n)
    wander = sum(RNG.normal() / k * np.sin(2 * math.pi * k * s + RNG.uniform(0, 6.28)) for k in range(1, 5))
    wander *= 0.010 / wander.std()
    shots = [("The track known exactly", focus(data, xs, np.zeros(n), gx, gy)), ("The track wrong by 1 cm rms", focus(data, xs, wander, gx, gy))]
    # what one corner reflector looks like
    fine = 0.03
    px, py, rcs = pts[0]
    cut_x = focus(data, xs, np.zeros(n), np.arange(px - 1.5, px + 1.5, fine), np.array([py]))[0]
    cut_y = focus(data, xs, np.zeros(n), np.array([px]), np.arange(py - 2, py + 2, fine))[:, 0]
    sin_g = y0 / R0
    print("| | |\n|---|---|")
    print("| sweeps, samples in each | %d, %d |" % (n, N))
    print("| transmitted | %.0f mW, %.0f dBi antennas |" % (PT * 1e3, 10 * math.log10(G)))
    print("| resolution along the track | %.2f m; theory with this window %.2f m |" % (width(cut_x, fine), 1.44 * LAM * R0 / (2 * AP)))
    print("| resolution across, on the ground | %.2f m; theory with this window %.2f m |" % (width(cut_y, fine), 1.44 * C / (2 * (F1 - F0)) / sin_g))
    # noise: the same processing of a scene with nothing in it, over the whole picture
    quiet = focus(raw(pts[:0], xs), xs, np.zeros(n), gx, gy)
    pk = np.abs(cut_x).max()
    r = math.sqrt(py ** 2 + H ** 2)
    echo = PT * G * G * LAM ** 2 * rcs / ((4 * math.pi) ** 3 * r ** 4)
    theory = echo * T * n / (1.380649e-23 * 290 * NF) / 1.5 ** 2          # each of the two windows costs 1.5 times
    print("| a 12.6 m2 corner over the noise | %.1f dB; the radar equation %.1f dB |" % (
        10 * math.log10(pk ** 2 / (np.abs(quiet) ** 2).mean()), 10 * math.log10(theory)))
    pk = np.abs(shots[0][1]).max()
    print("| the same corner with 1 cm of track error | %.1f dB lower |" % (20 * math.log10(pk / np.abs(shots[1][1]).max())))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.4), sharey=True, layout="constrained")
    for a, (name, img) in zip(ax, shots):
        m = a.imshow(20 * np.log10(np.abs(img) / pk + 1e-9), extent=(gx[0], gx[-1], gy[0], gy[-1]), origin="lower", cmap="Blues_r", vmin=-50, vmax=0)
        a.set_title(name, loc="left", fontsize=12)
        a.set_xlabel("along the track, m")
    ax[0].set_ylabel("across the track, m")
    fig.colorbar(m, ax=ax, label="dB under the brightest corner reflector", shrink=0.9)
    fig.savefig(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "images", "image_sim.png"), dpi=110)
    return 0


if __name__ == "__main__":
    sys.exit(main())
