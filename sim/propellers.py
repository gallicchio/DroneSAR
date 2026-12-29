#!/usr/bin/env python3
"""The drone's own propellers in front of the drone's own radar: how strong, at what frequency, and does it matter?  python3 sim/propellers.py (numpy, scipy; 5 s)

COMPUTED, NOT MEASURED, and the blade's cross-section is a textbook's estimate. The nearest blade turns 0.63 m from the panels, 34 degrees above the middle of the beam (mech/build.py,
for a sketch of the aircraft). A blade seen nearly edge on answers when its edge lies square to the line of sight: a flash, twice in each turn for each blade. The questions:

1. Is the flash strong enough to press on the first amplifier or the mixer? Held against the leak from panel to panel.
2. At what frequencies does it beat? Its distance is under a metre, so its tone is a kilohertz or two; its movement adds at most the tip's Doppler shift. Does anything of it reach the
   frequencies of the ground's echoes, from 194 kHz up? A turning blade is simulated for this, sweep after sweep, as a row of 400 points.
3. Like the leak it carries the synthesizer's noise, and it comes later than the leak, so that less of the noise cancels. What does that cost?"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "processing"))
import level_plan as L                                                  # noqa: E402

C = 299792458.0
F0, SLOPE, SWEEP, USED = 5655e6, 265e9, 1.1e-3, 0.97e-3
LAM = C / 5787.5e6
FAR, UP = 0.63, 22.0                                     # m to the nearest blade's middle; degrees above the horizon it is seen at (34 above a beam that leans 12 down)
BLADE, TURNS = 0.457 / 2, 62.0                           # an 18 inch propeller's half; turns a second at most (sim/x6_plate.py)
GAIN = {"H": 2.6, "V": 1.6}                              # dBi there, from the solved panels (antenna/sim/results/p_q_H, p_q_V)
LEAK = {"H": 75.0, "V": 56.8}                            # dB from panel to panel, H to H bare, V to V with the pod (antenna/PANEL_NUMBERS.md)
LATER = 2 * FAR / C - 0.72e-9                            # s after the leak: the way there and back, less the 216 mm between the panels


def edge():
    """The cross-section of an edge square to the line of sight, polarized along it: length squared over pi (Knott's rule for a thin plate seen edge on). So near to the panel only the
    part within half a turn of phase counts: the root of half the wavelength times the distance. The other polarization gives less: taken as the same, which is the safe side."""
    return LAM * FAR / 2 / math.pi


def turning(sweeps=64, n=4096):
    """The tones of one propeller over many sweeps: the worst power in each frequency bin, against a point of the same flash standing still. -> (Hz, dB)."""
    import chain as CH
    rng = np.random.default_rng(1)
    r = np.linspace(-BLADE, BLADE, 400)
    pieces = np.full(len(r), 2 * BLADE / len(r)) / math.sqrt(LAM * FAR / 2)              # so that the flash adds up to one
    fs = n / USED
    t = np.arange(n) / fs
    w = np.hanning(n + 2)[1:-1]
    f = np.fft.fftfreq(n, 1 / fs)
    worst = np.zeros(n)
    for s in range(sweeps):
        a = 2 * math.pi * TURNS * (s * SWEEP + t) + rng.uniform(0, 0.01)
        x, y = np.cos(a)[:, None] * r, np.sin(a)[:, None] * r
        up = math.radians(UP)
        d = np.sqrt((FAR * math.cos(up) + x) ** 2 + y ** 2 + (FAR * math.sin(up)) ** 2)
        z = (pieces * np.exp(2j * math.pi * (F0 + SLOPE * t)[:, None] * 2 * d / C)).sum(1)
        p = np.abs(np.fft.fft(z * w) / w.sum()) ** 2
        worst = np.maximum(worst, p)
    gate = np.abs(CH.h_if(f) / CH.h_if(np.array([1e6]))) ** 2                            # the head's own first high-pass; the second one follows
    return f, 10 * np.log10(worst + 1e-40), 10 * np.log10(worst * gate + 1e-40)


def main():
    tip = 2 * 2 * math.pi * BLADE * TURNS / LAM
    print("a blade %.2f m away; its tone %.1f kHz, its tip's Doppler shift %.1f kHz at most (%.0f m/s); a flash of %.4f m2, %.0f a second" % (
        FAR, SLOPE * 2 * FAR / C / 1e3, tip / 1e3, 2 * math.pi * BLADE * TURNS, edge(), 2 * TURNS))
    f, raw, gated = turning()
    lo = lambda a, b: (np.abs(f) >= a) & (np.abs(f) < b)                                  # noqa: E731
    print("\n| of a flash, dB | within 10 kHz | 10 to 30 kHz | 30 to 100 kHz | 194 kHz and up, where the ground is |\n|---|---|---|---|---|")
    for name, v in (("in the worst of 64 sweeps", raw), ("after the first high-pass", gated)):
        print("| %s | %.0f | %.0f | %.0f | %.0f |" % (name, v[lo(0, 1e4)].max(), v[lo(1e4, 3e4)].max(), v[lo(3e4, 1e5)].max(), v[lo(1.94e5, 2e6)].max()))
    print("\n| at the jack | sent | the panels' leak | a blade's flash | receiver's noise figure: leak alone | with the flash on top | were the blade ten times larger |\n|---|---|---|---|---|---|---|")
    top = 0.0
    for p in (24.0, 20.0):
        for pol in "VH":
            flash = p + 2 * GAIN[pol] + 10 * math.log10(LAM ** 2 * edge() / (4 * math.pi) ** 3 / FAR ** 4)
            leak = p - LEAK[pol]
            nf = L.leaky(p, LEAK[pol], L.TAU_LEAK)
            bare = L.leaky(p, 200.0, L.TAU_LEAK)

            def both(level):
                one = L.undb(L.leaky(p, p - level, L.TAU_LEAK + LATER)) - L.undb(bare)
                return L.db(L.undb(nf) + one)
            print("| %s, %.0f mW | %.0f dBm | %.0f dBm | %.0f dBm | %.1f dB | %.1f dB | %.1f dB |" % (pol, L.undb(p), p, leak, flash, nf, both(flash), both(flash + 10)))
            top = max(top, both(flash) - nf)
    ground = raw[lo(1.94e5, 2e6)].max()
    ok = ground < -100 and top < 1.0
    print("\n%s: the flash stays under %.0f kHz and costs %.1f dB of noise at most, while it lasts" % ("harmless" if ok else "LOOK AT THIS", (SLOPE * 2 * FAR / C + tip) / 1e3 + 1, top))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
