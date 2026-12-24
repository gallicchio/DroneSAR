#!/usr/bin/env python3
"""What the synthesizer's integer-boundary spurs do to an image, and what the loop's width has to do with it.

A fractional-N loop makes a spur at the distance between its oscillator and the nearest whole multiple of its phase-detector
frequency. Ours is 100 MHz, so the sweep crosses three boundaries: 5700, 5800 and 5900 MHz. As the sweep comes up to one, the
spur's offset falls through the loop's bandwidth, where the loop passes it whole, to zero and out again: a burst of phase
modulation that is itself a chirp, a few microseconds long, at the same place in every sweep.

Forsten met this with the same synthesizer (docs/reference/FORSTEN_BLOG.md, "PLL"): lines in his Doppler spectrum and a false
target, cured by a narrower loop and more pump current. Our loop is five times wider than his cure, and until 2026-12-24 nothing
here had asked what that costs. This script does, with the one number nobody can compute, the spur's level inside the loop, left
as a parameter: the data sheet gives none, so it is MEASURED at bring-up (docs/BRINGUP.md) and put in here.

The model. The spur enters at the phase detector, so the loop's closed-loop low-pass shapes it: `level` dBc while the offset is
inside the bandwidth, falling beyond. An echo delayed by tau carries the burst twice, once from the transmitter and once from the
mixer's oscillator; for the transmitter's own leakage, a few nanoseconds late, the two nearly cancel.

    ~/.local/micromamba/envs/em/bin/python sim/boundary_spurs.py          (numpy, scipy; 10 s)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pll_sweep as P                                                      # noqa: E402

C = 299792458.0
FS = 100e6
N = int(round(FS * P.T_SWEEP))
T = np.arange(N) / FS
F = np.fft.fftfreq(N, 1 / FS)
RATE = (P.F_HI - P.F_LO) / P.T_SWEEP                # Hz per second
BOUNDS = [m * P.F_PD for m in range(int(P.F_LO // P.F_PD) + 1, int(P.F_HI // P.F_PD) + 1)]
IF_HP, IF_LP = 90e3, 5.6e6                          # the baseband amplifiers: two poles up, one down (head/gen/circuit.py)
NOISE_BIN = -174.0 + 2.9 + 10 * math.log10(1.5 / P.T_SWEEP)     # dBm at the jack in one range bin: kT, 2.9 dB, a Hann window's 1.5 bins
LEAK_DBM, LEAK_TAU = 24.0 - 50.0, 5e-9              # 24 dBm transmitted, 50 dB between the antennas, 5 ns (sim/level_plan.py)

LOOPS = (
    ("as drawn", P.Loop()),
    ("half as wide", P.Loop(r2=300.0, c2=18e-9, c1=330e-12)),
    ("a fifth as wide", P.Loop(r2=120.0, c2=100e-9, c1=2.2e-9, c3=1e-9)),
)


def bandwidth(loop, fc):
    return P.linear(loop, fc / 1e9)[2:4]


def disturbance(loop, level, phases):
    """The oscillator's phase error over one sweep, radians, for a spur of `level` dBc inside the loop."""
    beta = 2 * 10 ** (level / 20)
    _, fv, kvv = P.tuning()
    th = np.zeros(N)
    for fb, ph in zip(BOUNDS, phases):
        t0 = (fb - P.F_LO) / RATE
        off = RATE * (T - t0)
        taper = 0.5 * (1 + np.cos(np.pi * np.clip(np.abs(off) / 20e6, 0, 1)))        # nothing passes the loop 20 MHz out
        x = np.sin(np.pi * RATE * (T - t0) ** 2 + ph) * taper
        g = loop.open(np.maximum(np.abs(F), 1.0), float(np.interp(fb, fv, kvv)), fb / P.F_PD)
        h = g / (1 + g)
        th += beta * np.fft.ifft(np.fft.fft(x) * np.where(F < 0, np.conj(h), h)).real
    return th


def beat(th, tau):
    """What one echo, `tau` late, gives the mixer: its beat note with the phase error of both paths on it."""
    late = np.fft.ifft(np.fft.fft(th) * np.exp(-2j * np.pi * F * tau)).real
    return np.exp(1j * (2 * np.pi * RATE * tau * T + th - late))


def profile(x):
    """Through the baseband filter and a Hann window to a range profile; 1.0 is an echo of full strength."""
    s = 2j * np.pi * np.maximum(np.abs(F), 1.0)
    h = (s / (2 * np.pi * IF_HP)) ** 2 / (1 + s / (2 * np.pi * IF_HP)) ** 2 / (1 + s / (2 * np.pi * IF_LP))
    y = np.fft.ifft(np.fft.fft(x) * np.where(F < 0, np.conj(h), h))
    w = np.hanning(N)
    return np.fft.fft(y * w) / w.sum()


def one(loop, level, tau, rng):
    th = disturbance(loop, level, rng.uniform(0, 2 * np.pi, len(BOUNDS)))
    a, b = beat(th, tau), beat(0 * th, tau)
    d = np.abs(profile(a) - profile(b))
    pk = np.abs(profile(b)).max()
    i = int(np.argmax(d))
    return 20 * math.log10(d.max() / max(pk, 1e-30)), 10 * math.log10(np.mean(np.abs(a - b) ** 2)), d.max(), F[i], d


def turn(start, inc=889, ticks=50000, per_tick=2, back=3125, period=110000):
    """How far the spur's phase moves on from one sweep to the next, in turns. Locked, the oscillator's phase against the grid of
    phase-detector multiples advances each cycle by the fraction then programmed; over one whole period that sum, less its whole
    turns, is what is left. `start` is the fraction's numerator at rest (of 2^24), `inc` what each tick adds, `back` the cycles of
    retrace, `period` the cycles from one trigger to the next."""
    return ((start * period + ramp_sum(inc, ticks, per_tick, back)) % 2 ** 24) / 2 ** 24


def ramp_sum(inc, ticks, per_tick, back):
    """What the ramp and its retrace add to that sum, beyond `start` in every cycle."""
    top = inc * ticks
    assert top % back == 0, "the retrace must come back to the start exactly"
    return per_tick * inc * ticks * (ticks + 1) // 2 + back * top - (top // back) * back * (back + 1) // 2


def quiet_start(near, inc=889, ticks=50000, per_tick=2, back=3125, period=110000):
    """The start nearest `near` for which the phase comes round to the same place every second sweep, which is every sweep of one
    polarization: start * period + ramp = 0 modulo 2^23. None if these numbers allow no such start."""
    m = 2 ** 23
    r = ramp_sum(inc, ticks, per_tick, back)
    g = math.gcd(period, m)
    if r % g:
        return None
    step = m // g
    s0 = (-(r // g) * pow(period // g, -1, step)) % step
    return s0 + step * round((near - s0) / step)


def main():
    rng = np.random.default_rng(1)
    print("## Integer-boundary spurs in the sweep\n")
    print("Computed by `sim/boundary_spurs.py`. The sweep crosses %s MHz. Spur level inside the loop: **assumed**, to be measured."
          % ", ".join("%.0f" % (b / 1e6) for b in BOUNDS))
    print("One range bin holds %.0f dBm of thermal noise at the jack; the leakage is taken as %.0f dBm, %.0f ns late.\n"
          % (NOISE_BIN, LEAK_DBM, LEAK_TAU * 1e9))
    print("| loop | bandwidth | margin | time inside it, per crossing | settled to 10 kHz | error left in the sweep |")
    print("|---|---|---|---|---|---|")
    for name, loop in LOOPS:
        bw, pm = bandwidth(loop, 5.8e9)
        t, ferr, _, _ = P.run(loop, retrace=30e-6)[:4]
        tt = t % (P.T_SWEEP + P.T_GAP)
        second = t >= P.T_SWEEP + P.T_GAP
        late = second & (np.abs(ferr) > 10e3) & (tt < 0.5 * P.T_SWEEP)
        settle = tt[late].max() * 1e6 if late.any() else 0.0
        used = second & (tt > 20e-6) & (tt < P.T_SWEEP)
        e = ferr[used] - np.polyval(np.polyfit(tt[used], ferr[used], 0), tt[used])
        lost = np.abs(ferr[second & (tt < 5e-6)]).max() > 1e6                         # still far off when the next sweep starts
        print("| %s | %.0f kHz | %.0f deg | %.1f us | %s | %s |"
              % (name, bw / 1e3, pm, 2 * bw / RATE * 1e6, "**not within the 100 us gap**" if lost else "%.0f us" % settle,
                 "does not hold the sweep" if lost else "%.2f kHz rms" % (np.sqrt(np.mean(e ** 2)) / 1e3)))
    print("\nWhat a spur of -40 dBc inside the loop does. Each 10 dB of spur is 10 dB in every column.\n")
    print("| loop | beside an echo at 300 m | at 1000 m | energy taken from each echo | on the leakage, a bin near 300 m, near 1000 m | against one sweep's noise |")
    print("|---|---|---|---|---|---|")
    for name, loop in LOOPS:
        a = one(loop, -40.0, 2 * 300.0 / C, rng)
        b = one(loop, -40.0, 2 * 1000.0 / C, rng)
        lk = one(loop, -40.0, LEAK_TAU, rng)
        def at(r, half=60):                                                           # rms over 60 bins each way: the bursts of the three crossings beat
            i = int(round(2 * r / C * RATE * P.T_SWEEP))
            return LEAK_DBM + 10 * math.log10(np.mean(lk[4][i - half:i + half] ** 2))
        print("| %s | %.0f dBc | %.0f dBc | %.0f dB | %.0f dBm, %.0f dBm | %+.0f dB, %+.0f dB |"
              % (name, a[0], b[0], b[1], at(300.0), at(1000.0), at(300.0) - NOISE_BIN, at(1000.0) - NOISE_BIN))
    lk = one(LOOPS[0][1], -40.0, LEAK_TAU, rng)
    need = -40.0 + (NOISE_BIN - 10.0 - (LEAK_DBM + 20 * math.log10(lk[2])))
    gain = 10 * math.log10(0.0518 * 1000.0 / (2 * 0.57) / 5.0 * 455)                 # sweeps in one aperture at 1 km: 45 m at 5 m/s, 455 a second
    print("\nOne sweep hides it: with the loop as drawn a spur of %.0f dBc puts the leakage's share 10 dB under one sweep's noise. But it is"
          % need)
    print("the same burst in every sweep, so it adds up along the flight as an echo does, by %.0f dB at 1 km, while noise does not." % gain)
    print("What saves the image is where it adds up. From one sweep to the next the burst's phase moves on by a fixed part of a turn,")
    print("set by the numbers in the synthesizer's registers and by nothing else:\n")
    nominal = int(round(0.55 * 2 ** 24))
    print("| start | fraction's numerator | trigger period | phase moves on, each sweep | lines in the Doppler spectrum of one polarization (455 Hz wide) |")
    print("|---|---|---|---|---|")
    rows = [("as first planned", nominal, 110000)]
    q = quiet_start(nominal)
    if q is not None:
        other = 2 ** 23 // math.gcd(110000, 2 ** 23)
        rows += [("quiet", s, 110000) for s in sorted((q, q + other if q < nominal else q - other))]
    for label, st, per in rows:
        s = turn(st, period=per)
        d = (2 * s + 0.5) % 1.0 - 0.5
        print("| %s: %.4f MHz | %d | %.2f us | %.4f turn | %s |" % (label, (56 + st / 2 ** 24) * P.F_PD / 1e6, st, per / P.F_PD * 1e6, s,
              "at 0 Hz: with the leakage, and removed with it" if abs(d) < 1e-9 else "at +-%.0f Hz, across every range" % abs(d * 455)))
    print("\n(The sum assumes each tick's increment is in force for the whole tick: the bench settles that, by where the lines are.)")


if __name__ == "__main__":
    main()
