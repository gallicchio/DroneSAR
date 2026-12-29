#!/usr/bin/env python3
"""The second tutorial's film: python3 tutorial/anim_circuit.py [delay]  -> docs/images/circuit/<name>.gif and docs/slides/<name>.mp4 (a minute).
The numbers are tutorial/circuit_numbers.py's, as in the stills of fig_circuit.py. COMPUTED, NOT MEASURED."""
import math
import os
import sys

import numpy as np

import circuit_numbers as N
import diagram as G
import draw as D
import radar as R
from circuit_numbers import ISOLATION, PER_NS, PT_DBM, SLOPE, TAU, at_pair, baseband, corner_dbm
from diagram import BITS, ECHO, SWEEP
from draw import INK, SOFT, plt

OUT = os.path.join(N.ROOT, "docs", "images", "circuit")
LEAK = "#d6336c"


def delay(frames=96):
    """A reflector moves away: its echo comes later, so its tone climbs; the transmitter's own leakage stays where it is, under the filter."""
    v = N.levels_of()
    f = np.logspace(math.log10(200), math.log10(25e6), 900)
    resp, full = baseband(f)
    one = lambda x: 20 * np.log10(baseband(x)[0])        # noqa: E731
    fs = lambda p: 20 * np.log10(at_pair(p, v["to_pair"]) / full)      # noqa: E731
    f_leak = PER_NS * TAU * 1e9
    leak0 = float(fs(PT_DBM - ISOLATION))
    leak1 = leak0 + float(one(f_leak)[0])
    noise = float(fs(N.dbm(N.B.K * N.B.T0 * R.NF / R.T)))
    rr = np.logspace(math.log10(25.0), math.log10(1500.0), 400)
    curve = np.array([float(fs(corner_dbm(r))) for r in rr])
    after = curve + one(SLOPE * rr)

    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    # ---- left: what reaches the mixer
    a = fig.add_axes((0.065, 0.13, 0.36, 0.565))
    tmax = 11.0
    k = PER_NS / 1e3                                     # MHz for each microsecond
    a.plot([0, tmax], [0, k * tmax], color=SWEEP, lw=3.0, zorder=3)
    a.plot([0, tmax], [0, k * tmax], color=LEAK, lw=1.6, ls=(0, (3, 3)), zorder=4)
    (echo_line,) = a.plot([], [], color=ECHO, lw=3.0, zorder=3)
    gap = a.annotate("", (0, 0), (0, 1), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1.6, shrinkA=0, shrinkB=0), zorder=6)
    gap_text = a.text(0, 0, "", fontsize=10.5, ha="right", va="center", weight="semibold", zorder=7, bbox=dict(fc="white", ec="none", pad=2.0, alpha=0.9))
    late = a.annotate("", (0, 0), (1, 0), arrowprops=dict(arrowstyle="<|-|>", color=ECHO, lw=1.4, shrinkA=0, shrinkB=0), zorder=6)
    late_text = a.text(0, 0, "", fontsize=10, color=ECHO, ha="center", va="top", zorder=7)
    a.text(5.6, k * 5.6 + 0.16, "what is being sent", color=SWEEP, fontsize=10.5, ha="right", va="bottom", weight="semibold")
    a.text(0.3, k * tmax - 0.08, "broken, on the same line: the transmitter\nheard directly, %.0f ns late" % (TAU * 1e9), color=LEAK, fontsize=9.6, ha="left", va="top", linespacing=1.3)
    echo_text = a.text(0, 0, "", color=ECHO, fontsize=10.5, ha="left", va="top", weight="semibold")
    a.set(xlim=(0, tmax), ylim=(0, k * tmax), xlabel="time since the sweep began, \u00b5s", ylabel="frequency above the sweep's start, MHz")
    a.grid(axis="y")
    a.set_title("1  At the mixer: the same sweep, three times", loc="left", pad=10)
    # ---- right: what comes out of it
    b = fig.add_axes((0.515, 0.13, 0.455, 0.565))
    b.set_xscale("log")
    b.axvspan(0.22e6, 3.12e6, color="#eef6f1", lw=0)
    b.text(math.sqrt(0.22e6 * 3.12e6), -7, "the FPGA\nkeeps this", ha="center", va="top", fontsize=9.4, color=D.GREEN, linespacing=1.2)
    b.plot(f, 20 * np.log10(resp), color=INK, lw=2.0)
    b.text(4.4e3, -60, "what the filters\nlet through", fontsize=9.6, color=INK, ha="left", va="top", linespacing=1.25)
    b.vlines([f_leak], -160, leak0, color=LEAK, lw=1.4, ls=(0, (3, 3)))
    b.plot([f_leak], [leak0], "o", ms=10, mfc="white", mec=LEAK, mew=2.0, zorder=5)
    b.vlines([f_leak], -160, leak1, color=LEAK, lw=3.0)
    b.plot([f_leak], [leak1], "o", ms=10, color=LEAK, zorder=5)
    b.text(f_leak * 1.3, leak0 - 3, "the transmitter's\nown tone:\nit never moves", color=LEAK, fontsize=10, va="top", weight="semibold", linespacing=1.25)
    b.text(f_leak * 1.3, leak1 - 5, "after the filters,\n%.0f dB less" % (leak0 - leak1), color=LEAK, fontsize=10, va="top", linespacing=1.25)
    b.plot(SLOPE * rr, after, color=ECHO, lw=1.2, alpha=0.45)
    stem = b.vlines([1e5], -160, -100, color=ECHO, lw=3.0)
    (dot,) = b.plot([], [], "o", ms=11, color=ECHO, mec="white", mew=1.5, zorder=6)
    tone_text = b.text(0, 0, "", color=ECHO, fontsize=10.5, ha="center", va="bottom", weight="semibold", zorder=7)
    b.axhline(noise, color=BITS, lw=1.4, ls=(0, (4, 2.5)), xmin=0.52)
    b.text(2.3e7, noise + 2, "noise of one sweep", color=BITS, fontsize=9.4, ha="right", va="bottom")
    b.axhline(0, color=INK, lw=1.0)
    b.text(260, 1.5, "the converter is full", fontsize=9.4, color=INK, va="bottom")
    b.set(xlim=(200, 25e6), ylim=(-125, 12), xlabel="tone out of the mixer", ylabel="at the converter, dB of full scale")
    b.set_xticks([1e3, 1e4, 1e5, 1e6, 1e7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    b.set_yticks(range(-120, 1, 20))
    b.grid(axis="y")
    top = b.secondary_xaxis("top", functions=(lambda x: x / SLOPE, lambda x: x * SLOPE))
    top.set_xticks([1, 10, 100, 1000, 10000], ["1 m", "10 m", "100 m", "1 km", "10 km"])
    top.spines["top"].set_visible(True)
    b.set_title("2  Out of the mixer: a tone for each delay", loc="left", pad=30)
    G.head(fig, "Delay becomes pitch: the echo's tone climbs with distance; the transmitter's own stays put",
           "A mixer gives the difference of two frequencies. For two copies of one sweep that is the sweep's slope times the delay between them: %.0f Hz for each nanosecond." % PER_NS, x=0.03)
    state = fig.text(0.03, 0.838, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")

    out = []
    path = np.concatenate([np.logspace(math.log10(30.0), math.log10(1200.0), frames - 24), np.full(6, 1200.0), np.logspace(math.log10(1200.0), math.log10(300.0), 18)])
    t_probe = 9.6
    for r in path:
        tau = 2 * r / R.C * 1e6                           # microseconds
        tone = SLOPE * r
        echo_line.set_data([tau, tmax], [0, k * (tmax - tau)])
        y0, y1 = k * (t_probe - tau), k * t_probe
        gap.set_position((t_probe, y1))
        gap.xy = (t_probe, max(y0, 0))
        gap_text.set_position((t_probe - 0.2, (max(y0, 0) + y1) / 2))
        gap_text.set_text("%.0f kHz" % (tone / 1e3) if tone < 1e6 else "%.2f MHz" % (tone / 1e6))
        late.xy = (0, k * 0.35)
        late.set_position((tau, k * 0.35))
        late_text.set_position((tau / 2, k * 0.35 - 0.06))
        late_text.set_text("%.2f \u00b5s" % tau if tau > 1.1 else "")
        te = min(tau + 2.6, tmax - 0.9)
        echo_text.set_position((te + 0.25, k * (te - tau) - 0.05))
        echo_text.set_text("the echo" if te - tau > 1.0 else "")
        level = float(fs(corner_dbm(r))) + float(one(tone)[0])
        stem.set_segments([[(tone, -160), (tone, level)]])
        dot.set_data([tone], [level])
        tone_text.set_position((tone, level + 4))
        tone_text.set_text("%.0f kHz" % (tone / 1e3) if tone < 1e6 else "%.2f MHz" % (tone / 1e6))
        state.set_text("A 30 cm reflector at %s:  its echo is %s late  \u2192  a tone of %s" % (
            "%.0f m" % r if r < 1000 else "%.2f km" % (r / 1000), "%.2f \u00b5s" % tau, "%.0f kHz" % (tone / 1e3) if tone < 1e6 else "%.2f MHz" % (tone / 1e6)))
        out.append(D.shot(fig))
    plt.close(fig)
    D.gif("delay", out, fps=12, colours=96, dither="none", hold=18, folder=OUT)


ALL = dict(delay=delay)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
