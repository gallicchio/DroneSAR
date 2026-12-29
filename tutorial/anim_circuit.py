#!/usr/bin/env python3
"""The second tutorial's films: python3 tutorial/anim_circuit.py [whole air first mixer delay arrow wander lock bits fold chord sum]  -> docs/images/circuit/<name>.gif and docs/slides/<name>.mp4 (a minute each).
One film for each idea that a reader needs who meets these techniques for the first time: the air as a delay line; amplify first; a mixer multiplies; one distance, one pitch; two mixers
make an arrow; a loop makes the sweep exact; from volts to numbers; why a filter comes before the converter; a chord taken apart. Where a wave is drawn slower than it is, or made up for the picture, the film says so.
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
from diagram import BITS, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

LINE_ = D.LINE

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
    noise = float(fs(N.dbm(N.B.K * N.B.T0 / R.T) + N.L.cascade(N.L.RX)[0]))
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
    b.plot(SLOPE * rr, after, color=TONE, lw=1.2, alpha=0.45)
    stem = b.vlines([1e5], -160, -100, color=TONE, lw=3.0)
    (dot,) = b.plot([], [], "o", ms=11, color=TONE, mec="white", mew=1.5, zorder=6)
    tone_text = b.text(0, 0, "", color=TONE, fontsize=10.5, ha="center", va="bottom", weight="semibold", zorder=7)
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
        late.xy = (0.8, k * 0.8)                         # from line to line, at one frequency: the delay
        late.set_position((tau + 0.8, k * 0.8))
        late_text.set_position((0.8 + tau / 2 - 0.1, k * 0.8 - 0.035))
        late_text.set_text("%.2f \u00b5s" % tau if tau > 2.2 else "")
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


def si(w):
    """A power in words: watts with the prefix that leaves one to three digits before the point, two digits that count."""
    w = float("%.2g" % w)
    for unit, k in (("W", 1.0), ("mW", 1e-3), ("\u00b5W", 1e-6), ("nW", 1e-9), ("pW", 1e-12)):
        if w >= 0.995 * k:
            return ("%.0f %s" if w >= 9.95 * k else "%.1f %s") % (w / k, unit)
    return "%.2f pW" % (w / 1e-12)


def air(frames=132):
    """One piece of the sweep is followed out to a reflector and back. It keeps the frequency it was sent with while the oscillator goes on climbing, and it spreads twice.
    The air between the antenna and the ground is the radar's delay line: it holds two microseconds of the sweep."""
    r0 = R.R0
    t_back = 2 * r0 / R.C * 1e6                           # microseconds
    k = PER_NS                                            # kHz for each microsecond, the same number as Hz for each nanosecond
    out_w = lambda x: R.PT * R.GH ** 2 * (R.LAM / (4 * math.pi * x)) ** 2                                   # noqa: E731  what a panel like ours would collect x metres out
    back_w = lambda d: R.PT * R.GH / (4 * math.pi * r0 ** 2) * R.CORNER / (4 * math.pi * d ** 2) * R.GH * R.LAM ** 2 / (4 * math.pi)   # noqa: E731  and d metres from the reflector on the way back

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "One sweep in the air: the path is a delay line that holds two microseconds of it",
           "A piece of the wave keeps the frequency it was sent with. While it is out, the oscillator climbs on: %.0f kHz in each microsecond. And it spreads twice." % k, x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")

    # ---- the path
    a = fig.add_axes((0.03, 0.585, 0.945, 0.225))
    a.set_xlim(-34, 334), a.set_ylim(-1.5, 1.5), a.axis("off")
    a.plot([0, r0], [-1.32, -1.32], color=SOFT, lw=0.8)
    for x in range(0, 301, 50):
        a.plot([x, x], [-1.32, -1.24], color=SOFT, lw=0.8)
        a.text(x, -1.44, "%d m" % x, ha="center", va="top", fontsize=9.5, color=SOFT)
    a.add_patch(plt.Rectangle((-5.5, 0.14), 4.0, 0.92, fc=SWEEP, ec="none"))
    a.add_patch(plt.Rectangle((-5.5, -1.06), 4.0, 0.92, fc=ECHO, ec="none"))
    a.text(-8, 0.60, "transmit\npanel", ha="right", va="center", fontsize=10, color=SWEEP, linespacing=1.15)
    a.text(-8, -0.60, "receive\npanel", ha="right", va="center", fontsize=10, color=ECHO, linespacing=1.15)
    a.add_patch(plt.Polygon([(r0 + 1.5, -1.1), (r0 + 1.5, 1.1), (r0 + 9, 0)], closed=True, fc="#444444", ec="none"))
    a.text(r0 + 12, 0, "a reflector\nof 30 cm,\n%d m away" % r0, ha="left", va="center", fontsize=10, color=INK, linespacing=1.15)
    xs = np.linspace(0.5, r0, 1400)
    wave = 21.0                                           # m for one drawn wave: 400 times the real 52 mm
    amp_out = 0.44 / (1 + xs / 70.0) ** 0.5 + 0.02
    amp_back = 0.36 / (1 + (r0 - xs) / 45.0) ** 0.75 + 0.035
    out_line, = a.plot([], [], color=SWEEP, lw=1.6, solid_capstyle="round")
    back_line, = a.plot([], [], color=ECHO, lw=1.6, solid_capstyle="round")
    piece, = a.plot([], [], "o", ms=11, mfc="white", mec=INK, mew=2.2, zorder=6)
    piece_text = a.text(0, 0, "", fontsize=10.5, weight="semibold", ha="center", va="bottom", color=INK)
    a.text(150, 1.34, "going out: what the transmit panel sends, all the time", ha="center", va="center", fontsize=10, color=SWEEP)
    a.text(150, -1.04, "coming back: what the reflector returns of it, far weaker", ha="center", va="center", fontsize=10, color=ECHO)
    a.text(333, 1.34, "one wave drawn for every 400", ha="right", va="center", fontsize=8.6, color="#9a9a9a")

    # ---- frequency against time
    b = fig.add_axes((0.065, 0.105, 0.385, 0.33))
    tmax = 2.5
    b.set_xlim(-0.3, tmax), b.set_ylim(-70, 690)
    b.set_xlabel("time since the piece left the antenna, \u00b5s"), b.set_ylabel("frequency above the piece's own, kHz")
    b.set_title("1  The piece keeps its frequency; the oscillator does not wait", loc="left", fontsize=11.5, weight="semibold", pad=9)
    tt = np.array([-0.3, tmax])
    b.plot(tt, k * tt, color=SWEEP, lw=2.6)
    b.text(1.52, k * 1.52 + 70, "what the oscillator\nis making", color=SWEEP, fontsize=10, ha="right", va="bottom", linespacing=1.15, zorder=4, bbox=dict(fc="white", ec="none", pad=1.5))
    piece_line, = b.plot([], [], color=ECHO, lw=2.6)
    b.axhline(0, color=LINE_, lw=0.8, zorder=0)
    now, = b.plot([], [], color=INK, lw=0.9, ls=(0, (2, 2)))
    gap = b.annotate("", xy=(0, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3, shrinkA=0, shrinkB=0))
    gap_text = b.text(0, 0, "", fontsize=11, weight="semibold", ha="left", va="center", color=INK)
    b.text(0.03, -38, "the piece, out and back", color=ECHO, fontsize=10, ha="left", va="center")
    D.tidy(b) if hasattr(D, "tidy") else None

    # ---- power against the way gone
    c = fig.add_axes((0.56, 0.105, 0.415, 0.33))
    c.set_xlim(0, 2 * r0), c.set_ylim(-120, 34)
    c.set_xlabel("how far the piece has gone, m"), c.set_ylabel("a panel like ours would catch, dBm")
    c.set_title("2  It spreads on the way out, and again on the way back", loc="left", fontsize=11.5, weight="semibold", pad=9)
    xo = np.linspace(3, r0, 300)
    db = np.linspace(3, r0, 300)
    c.plot(xo, [N.dbm(out_w(x)) for x in xo], color=SWEEP, lw=2.6)
    c.plot(r0 + db, [N.dbm(back_w(d)) for d in db], color=ECHO, lw=2.6)
    c.axvline(r0, color=SOFT, lw=0.8, ls=(0, (2, 2)))
    c.text(r0 + 6, 27, "the reflector", fontsize=9.5, color=SOFT, ha="left", va="center")
    c.plot([0], [PT_DBM], "o", ms=7, color=SWEEP, clip_on=False, zorder=5)
    c.text(12, PT_DBM + 1, "into the transmit panel: %s" % si(R.PT), fontsize=10, color=SWEEP, ha="left", va="center")
    c.text(r0 - 8, N.dbm(out_w(r0)) - 7, "falls as 1 / distance\u00b2", fontsize=10, color=SWEEP, ha="right", va="top")
    c.text(2 * r0 - 8, N.dbm(back_w(r0)) + 30, "and once more: %s\nis left at the receive jack" % si(back_w(r0)), fontsize=10, color=ECHO, ha="right", va="bottom", linespacing=1.15)
    c.text(r0 + 16, -20, "the reflector sends on\nwhat fell on it", fontsize=10, color=ECHO, ha="left", va="bottom", linespacing=1.15)
    dot, = c.plot([], [], "o", ms=11, mfc="white", mec=INK, mew=2.2, zorder=6, clip_on=False)
    dot_text = c.text(0, 0, "", fontsize=10.5, weight="semibold", color=INK, ha="left", va="bottom")

    frames_out = []
    times = np.concatenate([np.linspace(-0.22, 0.0, 8), np.linspace(0.0, t_back, frames - 8)])
    for t in times:
        ph = 2 * math.pi * t * R.C * 1e-6 / wave           # the drawn waves move at the drawn speed of light
        out_line.set_data(xs, 0.60 + amp_out * np.sin(2 * math.pi * xs / wave - ph))
        back_line.set_data(xs, -0.60 + amp_back * np.sin(2 * math.pi * (2 * r0 - xs) / wave - ph))
        gone = max(t, 0) * 1e-6 * R.C                     # metres along the way
        out_leg = gone <= r0
        x = gone if out_leg else 2 * r0 - gone
        x = min(max(x, 0.0), r0)
        piece.set_data([x], [0.60 if out_leg else -0.60])
        piece_text.set_position((min(max(x, 30), r0 - 16), (0.60 if out_leg else -0.60) + 0.33))
        piece_text.set_text("one piece of the sweep" if t >= 0 else "")
        piece.set_alpha(1.0 if t >= 0 else 0.0)
        tp = max(t, 0)
        piece_line.set_data([0, tp], [0, 0])
        now.set_data([t, t], [-70, 690])
        gap.xy = (tp, 0)
        gap.set_position((tp, k * tp))
        gap.set_visible(k * tp > 60)
        gap_text.set_position((tp + 0.04, k * tp / 2))
        gap_text.set_text("%.0f kHz" % (k * tp) if k * tp > 60 else "")
        if t <= 0:
            dot.set_data([], []), dot_text.set_text("")
            state.set_text("Follow one piece of the sweep: it leaves the transmit panel now")
        else:
            # on the way back the distance from the reflector is gone - r0; the curve is drawn against the way gone
            w = out_w(max(gone, 3)) if out_leg else back_w(max(gone - r0, 3))
            xg = max(gone, 3) if out_leg else r0 + max(gone - r0, 3)
            dot.set_data([xg], [N.dbm(w)])
            near_end = xg > 2 * r0 - 90
            dot_text.set_position((xg - 10 if near_end else xg + 8, N.dbm(w) - 4 if near_end else N.dbm(w) + 2))
            dot_text.set_ha("right" if near_end else "left"), dot_text.set_va("top" if near_end else "bottom")
            dot_text.set_text(si(w))
            state.set_text("%.2f \u00b5s after it left: %s  \u00b7  the oscillator is %.0f kHz above it  \u00b7  a panel there would catch %s" % (
                t, ("%.0f m out" % gone) if out_leg else ("%.0f m from home" % (2 * r0 - gone)), k * t, si(w)))
        frames_out.append(D.shot(fig))
    state.set_text("Back after %.1f \u00b5s: %s of the %s sent, and %.0f kHz below what is now being made. The mixer takes that difference." % (t_back, si(back_w(r0)), si(R.PT), k * t_back))
    frames_out.append(D.shot(fig))
    plt.close(fig)
    D.gif("air", frames_out, fps=12, colours=96, dither="none", hold=36, folder=OUT)
    return frames_out


def kHz(f):
    return "%.0f kHz" % (f / 1e3) if f < 0.9995e6 else "%.2f MHz" % (f / 1e6)


def mixer(frames=132):
    """What a mixer does, for someone who has not met one: it multiplies. The product of two tones is a tone at the sum and one at the difference; a filter keeps the difference.
    The waves are drawn with 24 periods where there are thousands: what is true to scale is the count of slow waves, one for each 100 m here."""
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "A mixer multiplies: out comes the difference of the two frequencies",
           "The oscillator's wave times the echo's is a fast wave riding on a slow one. A filter removes the fast part. What is left is slow enough to measure.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    rows = [("from the oscillator", "5.8 GHz, and climbing", SWEEP), ("the echo", "the same sweep, older:\na little lower", ECHO),
            ("one times the other", "what the mixer makes;\nin green, its average", "#7a7f85"), ("after a low-pass filter", "the tone that is kept", TONE)]
    x0, w, h, gap, top = 0.235, 0.735, 0.148, 0.03, 0.795
    axes, lines = [], []
    for i, (name, what, colour) in enumerate(rows):
        y = top - (i + 1) * h - i * gap
        ax = fig.add_axes((x0, y, w, h))
        ax.set_xlim(0, 1), ax.set_ylim(-1.25, 1.25), ax.axis("off")
        ax.axhline(0, color=LINE_, lw=0.8, zorder=0)
        fig.text(x0 - 0.018, y + h * 0.62, name, fontsize=12, weight="semibold", color=colour, ha="right", va="center")
        fig.text(x0 - 0.018, y + h * 0.30, what, fontsize=10, color=SOFT, ha="right", va="center", linespacing=1.15)
        lines.append(ax.plot([], [], color=colour, lw=1.5 if i < 3 else 3.0, solid_capstyle="round")[0])
        axes.append(ax)
    ghost, = axes[2].plot([], [], color=TONE, lw=2.2, alpha=0.9)
    axes[3].set_ylim(-0.68, 0.68)
    sign = fig.text(x0 - 0.06, top - 2 * h - 1.5 * gap, "\u00d7", fontsize=22, color=INK, ha="center", va="center")
    fig.text(x0 + w, 0.062, "time \u2192      drawn: 24 periods of the fast waves. In the radar there are some 11,000 for each slow one.", fontsize=9.2, color="#9a9a9a", ha="right", va="center")
    fig.text(x0, 0.062, "cos a \u00d7 cos b = \u00bd cos(a \u2212 b) + \u00bd cos(a + b)", fontsize=11, color=INK, ha="left", va="center")
    t = np.linspace(0, 1, 2400)
    n_lo = 24.0
    path = np.concatenate([np.full(10, 100.0), np.linspace(100.0, 600.0, frames - 58), np.full(8, 600.0), np.linspace(600.0, 300.0, 30), np.full(10, 300.0)])
    out = []
    for i, r in enumerate(path):
        d = r / 100.0                                     # slow waves across the picture: one for each 100 m
        s = 0.004 * i
        lo = np.cos(2 * math.pi * n_lo * (t + s))
        echo = np.cos(2 * math.pi * (n_lo - d) * (t + s))
        lines[0].set_data(t, lo)
        lines[1].set_data(t, 0.8 * echo)
        lines[2].set_data(t, lo * echo)
        ghost.set_data(t, 0.5 * np.cos(2 * math.pi * d * (t + s)))      # the product's running average: half the product of the two heights
        lines[3].set_data(t, 0.5 * np.cos(2 * math.pi * d * (t + s)))
        tone = SLOPE * r
        state.set_text("A reflector %.0f m away: its echo is %.2f \u00b5s old, so %s below the oscillator  \u2192  a tone of %s" % (r, 2 * r / R.C * 1e6, kHz(tone), kHz(tone)))
        out.append(D.shot(fig))
    plt.close(fig)
    D.gif("mixer", out, fps=12, colours=64, dither="none", hold=30, folder=OUT)
    return out


def arrow(frames=168):
    """Two mixers, the second with the oscillator a quarter of a period late, give two numbers at every instant: the coordinates of one arrow. Its length is the echo's strength,
    its angle the echo's phase, its rate of turning the reflector's distance. Three scenes: a reflector at 300 m; one twice as far; and the first one moved by half a wavelength."""
    lam = R.LAM
    I_, Q_ = "#0d6b52", "#5fae93"                         # both are parts of the tone: two greens, neither the sweep's blue nor the clock's violet
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Mixed twice, an echo becomes an arrow: its length is the strength, its angle the phase",
           "An I/Q mixer is two mixers in one chip. The second gets the oscillator a quarter of a period late. Their outputs, I and Q, are the coordinates of one turning arrow.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.045, 0.09, 0.36, 0.64))
    a.set_xlim(-1.32, 1.32), a.set_ylim(-1.32, 1.32), a.set_aspect("equal"), a.axis("off")
    th = np.linspace(0, 2 * math.pi, 300)
    a.plot(np.cos(th), np.sin(th), color=LINE_, lw=1.2)
    a.plot([-1.25, 1.25], [0, 0], color=SOFT, lw=0.8), a.plot([0, 0], [-1.25, 1.25], color=SOFT, lw=0.8)
    a.text(1.28, -0.09, "I", fontsize=14, weight="semibold", color=I_, ha="right", va="top")
    a.text(-0.07, 1.28, "Q", fontsize=14, weight="semibold", color=Q_, ha="right", va="top")
    shaft = a.annotate("", xy=(1, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=TONE, lw=3.4, shrinkA=0, shrinkB=0, mutation_scale=22))
    drop_i, = a.plot([], [], color=I_, lw=1.0, ls=(0, (2, 2)))
    drop_q, = a.plot([], [], color=Q_, lw=1.0, ls=(0, (2, 2)))
    dot_i, = a.plot([], [], "o", ms=9, color=I_)
    dot_q, = a.plot([], [], "o", ms=9, color=Q_)
    trail, = a.plot([], [], color=TONE, lw=1.2, alpha=0.45)
    tmax = 4.0                                            # microseconds shown
    panels = []
    for j, (name, colour) in enumerate((("I: the echo times the oscillator", I_), ("Q: the echo times the oscillator a quarter period late", Q_))):
        b = fig.add_axes((0.50, 0.455 - j * 0.345, 0.47, 0.245))
        b.set_xlim(0, tmax), b.set_ylim(-1.2, 1.2), b.set_yticks([-1, 0, 1])
        b.set_title(name, loc="left", fontsize=11.5, weight="semibold", color=colour, pad=7)
        b.axhline(0, color=LINE_, lw=0.8, zorder=0)
        if j:
            b.set_xlabel("time within the sweep, \u00b5s")
        else:
            b.set_xticklabels([])
        line, = b.plot([], [], color=colour, lw=2.4)
        head_, = b.plot([], [], "o", ms=9, color=colour, clip_on=False, zorder=5)
        panels.append((b, line, head_))
    tt = np.linspace(0, tmax, 600)

    def scene(r, t_now, moved=0.0, amp=1.0, draw_to=None):
        f = SLOPE * r * 1e-6                              # turns for each microsecond
        th0 = 2 * math.pi * (2 * moved / lam)
        ang = lambda x: 2 * math.pi * f * x + th0         # noqa: E731
        x, y = amp * math.cos(ang(t_now)), amp * math.sin(ang(t_now))
        shaft.xy = (x, y)
        drop_i.set_data([x, x], [y, 0]), drop_q.set_data([x, 0], [y, y])
        dot_i.set_data([x], [0]), dot_q.set_data([0], [y])
        upto = tt[tt <= (t_now if draw_to is None else draw_to) + 1e-9]
        back = np.linspace(max(t_now - 0.9 / f, 0), t_now, 60)
        trail.set_data(amp * np.cos(ang(back)), amp * np.sin(ang(back)))
        for (b, line, head_), fn in zip(panels, (np.cos, np.sin)):
            line.set_data(upto, amp * fn(ang(upto)))
            head_.set_data([t_now], [amp * fn(ang(t_now))])
        return f

    out = []
    n1, n2, n3 = 62, 50, frames - 112
    for t_now in np.linspace(0, tmax, n1):
        f = scene(300.0, t_now)
        state.set_text("A reflector 300 m away: the arrow turns %s times a second. One turn takes %.1f \u00b5s." % ("{:,}".format(int(round(f * 1e6, -3))), 1 / f))
        out.append(D.shot(fig))
    out += [out[-1]] * 8
    for t_now in np.linspace(0, tmax, n2):
        f = scene(600.0, t_now, amp=0.25)
        state.set_text("Twice as far: it turns twice as fast, and it is a quarter as long. How fast it turns is the distance.")
        out.append(D.shot(fig))
    out += [out[-1]] * 8
    for moved in np.concatenate([np.zeros(6), np.linspace(0, lam / 2, n3 - 28), np.full(6, lam / 2)]):
        scene(300.0, 0.0, moved=moved, draw_to=tmax)
        state.set_text("Back at 300 m, at the sweep's first instant. Move the reflector %4.1f mm away: the arrow turns by %3.0f\u00b0. Half a wavelength is a whole turn." % (
            moved * 1e3, 360 * 2 * moved / lam))
        out.append(D.shot(fig))
    plt.close(fig)
    D.gif("arrow", out, fps=12, colours=64, dither="none", hold=30, folder=OUT)
    return out


def bits(frames=150):
    """From a voltage to numbers, and from too many numbers to enough. Three scenes: the converter samples; the FPGA's filter takes away what no echo can have made;
    then one sample in fifteen says all that is left. The wave is made up for the picture (two echoes and something fast); the rates and the band are the digitizer's."""
    dd = N.ddc_numbers()
    fs = 50e6
    n = 200                                               # samples shown: 4 microseconds
    ts = np.arange(n) / fs * 1e6                          # microseconds
    tf = np.linspace(0, ts[-1], 2400)
    rng = np.random.default_rng(4)
    slow = lambda x: 0.46 * np.cos(2 * math.pi * 0.53 * x + 0.4) + 0.17 * np.cos(2 * math.pi * 1.24 * x + 2.0)                      # noqa: E731  echoes from 300 m and 700 m
    fast = lambda x: 0.13 * np.cos(2 * math.pi * 11.3 * x + 1.0) + 0.07 * np.cos(2 * math.pi * 19.1 * x)                              # noqa: E731  what no echo can be
    hiss = 0.035 * rng.standard_normal(n)
    one_in = int(dd["one_in"])

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "From volts to numbers, and from too many numbers to enough",
           "A converter measures the mixer's tone 50 million times a second. The FPGA filters and keeps one measurement in %d: the tones of the ground are slow." % one_in, x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.065, 0.235, 0.64, 0.545))
    a.set_xlim(0, ts[-1] + 0.02), a.set_ylim(-1.0, 1.0)
    a.set_xlabel("time, \u00b5s"), a.set_ylabel("voltage at the converter, of its full range")
    a.set_yticks([-1, -0.5, 0, 0.5, 1]), a.set_yticklabels(["\u2212full", "", "0", "", "+full"]), a.get_yticklabels()[0].set_va("bottom")
    a.axhline(0, color=LINE_, lw=0.8, zorder=0)
    wave, = a.plot([], [], color=TONE, lw=1.6, alpha=0.9)
    dots = a.scatter(ts, np.zeros(n), s=16, color=BITS, zorder=4, linewidths=0)
    kept = a.scatter([], [], s=70, facecolor="white", edgecolor=INK, linewidths=2.0, zorder=5)
    cursor, = a.plot([], [], color=INK, lw=0.9, ls=(0, (2, 2)))
    a.text(0.03, 0.90, "the tone from the mixer and its filters (green), and what the converter measures of it (dots)", fontsize=9.6, color=SOFT, ha="left", va="center")
    # the numbers
    b = fig.add_axes((0.735, 0.235, 0.24, 0.545))
    b.set_xlim(0, 1), b.set_ylim(0, 1), b.axis("off")
    b.text(0.0, 0.965, "the newest measurements", fontsize=11.5, weight="semibold", va="center")
    b.text(0.0, 0.905, "as 14 bits each, as the FPGA gets them", fontsize=9.6, color=SOFT, va="center")
    rows = [(b.text(0.0, 0.82 - 0.083 * j, "", fontsize=11, family="DejaVu Sans Mono", color=INK, va="center"), b.text(1.0, 0.82 - 0.083 * j, "", fontsize=11, family="DejaVu Sans Mono", color=BITS, va="center", ha="right"))
            for j in range(10)]
    # the rate
    c = fig.add_axes((0.065, 0.075, 0.91, 0.055))
    c.set_xlim(0, 360), c.set_ylim(0, 1), c.axis("off")
    c.add_patch(plt.Rectangle((0, 0.1), 360, 0.8, fc="#f1f2f3", ec="none"))
    bar = plt.Rectangle((0, 0.1), 0, 0.8, fc=BITS, ec="none")
    c.add_patch(bar)
    bar_text = c.text(0, 0.5, "", fontsize=11, weight="semibold", color=INK, va="center", ha="left")
    fig.text(0.065, 0.152, "megabytes a second, both receivers", fontsize=9.6, color=SOFT, va="center")
    fig.text(0.03, 0.022, "the wave is made up for the picture: two echoes and something fast. The rates and the band are the digitizer's.", fontsize=8.6, color="#9a9a9a", va="bottom")

    n1, n2, n3 = 62, 40, frames - 102
    out = []

    def show(mix, upto, thin, rate, words):
        """mix: 0 the raw wave, 1 the filtered one; upto: samples measured so far; thin: 0 all dots, 1 only every fifteenth; rate: MB/s."""
        y_f = slow(tf) + (1 - mix) * fast(tf)
        y_s = slow(ts) + (1 - mix) * (fast(ts) + hiss)
        wave.set_data(tf, y_f)
        keep = (np.arange(n) % one_in) == 7
        seen = np.arange(n) < upto
        alpha = np.where(keep, 1.0, 1.0 - thin) * seen
        colours = np.zeros((n, 4))
        colours[:, :3] = plt.matplotlib.colors.to_rgb(BITS)
        colours[:, 3] = alpha
        dots.set_offsets(np.c_[ts, y_s]), dots.set_facecolors(colours)
        kept.set_offsets(np.c_[ts[keep & seen], y_s[keep & seen]] if thin > 0 else np.empty((0, 2)))
        kept.set_alpha(thin)
        cursor.set_data([ts[min(upto, n) - 1]] * 2 if 0 < upto < n else [[], []], [-1, 1] if 0 < upto < n else [[], []])
        idx = np.arange(n)[seen & (keep if thin > 0.5 else np.ones(n, bool))][-10:][::-1]
        for j, (num, word) in enumerate(rows):
            if j < len(idx):
                v = int(round(y_s[idx[j]] * 8191))
                num.set_text("%+6d" % v), word.set_text(format(v & 0x3FFF, "014b"))
                num.set_alpha(1.0 if j else 1.0), word.set_alpha(1.0)
            else:
                num.set_text(""), word.set_text("")
        bar.set_width(rate)
        bar_text.set_position((rate - 4 if rate > 99 else rate + 4, 0.5)), bar_text.set_ha("right" if rate > 99 else "left"), bar_text.set_color("white" if rate > 99 else INK), bar_text.set_text("%.0f MB/s" % rate if rate > 99 else "%.1f MB/s" % rate)
        state.set_text(words)
        out.append(D.shot(fig))

    for k in np.linspace(1, n, n1):
        show(0.0, int(k), 0.0, dd["raw"], "1  The converter measures the voltage every 20 ns, to one part in 16,384. That is %.0f megabytes a second." % dd["raw"])
    out += [out[-1]] * 8
    for m in np.linspace(0, 1, n2):
        e = 0.5 - 0.5 * math.cos(math.pi * m)
        show(e, n, 0.0, dd["raw"], "2  The FPGA's filter keeps %.2f to %.2f MHz: what ground %.0f m to %.2f km away can make. The fast part is no echo." % (dd["lo"] / 1e6, dd["hi"] / 1e6, dd["near"], dd["far"]))
    out += [out[-1]] * 8
    for m in np.linspace(0, 1, n3 - 16):
        e = 0.5 - 0.5 * math.cos(math.pi * m)
        show(1.0, n, e, dd["raw"] + (dd["kept"] - dd["raw"]) * e, "3  What is left is slow, so one measurement in %d describes it. %.1f megabytes a second go to the recorder." % (one_in, dd["kept"]))
    plt.close(fig)
    D.gif("bits", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def packet(frames=300):
    """What goes down the wire. The bytes are a recording's: four sweeps out of the middle of the flight that processing/twin.py plays through the whole chain, as the recorder writes
    them (processing/results/four_sweeps.rec; the layout is gateware/rtl/pkt_samples.v's). Scenes: one instant is eight bytes; 160 of them; the head; the wire; one lost."""
    root = os.path.dirname(R.HERE)
    sys.path.insert(0, os.path.join(root, "firmware"))
    from dronesar_rec import stream as S
    raw = np.fromfile(os.path.join(root, "processing", "results", "four_sweeps.rec"), "u1")
    pk = S.packets(raw.tobytes())
    per = int((pk["sweep"] == pk["sweep"][0]).sum())      # packets in a sweep
    which = 6                                             # the one that is looked at: well inside the first sweep
    one = pk[which]
    grid = raw.reshape(-1, S.SIZE)[which].reshape(-1, 8).T        # 8 rows, a column for each 8 bytes: 8 of the head, 160 instants
    iq = one["iq"].astype(int)
    pri, slot = R.PRI * 1e6, S.WORDS / S.RATE * 1e6      # microseconds: from sweep to sweep, and that one packet's instants last
    wire = (S.SIZE + 8 + 20 + 18 + 8 + 12) * 8 / 1000     # microseconds at a gigabit: UDP, IP and Ethernet's own bytes, and the gap it asks for
    sent = lambda p: "HV"[int(p["flags"] >> 6 & 3) - 1]   # noqa: E731
    assert [sent(pk[per * k]) for k in range(4)] == list("HVHV") and int(pk["t_trig"][per]) - int(pk["t_trig"][0]) == round(R.PRI * S.CLOCK)

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "What goes down the wire: every packet says where it belongs",
           "The FPGA sends its numbers to the recorder over ordinary gigabit Ethernet, in packets of %s bytes. The sums that make the image come after the flight." % "{:,}".format(S.SIZE), x=0.03,
           foot="DroneSAR \u00b7 the bytes of a simulated flight, in the format of the FPGA's own code")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    names, tones = ("I, receiver 1", "Q, receiver 1", "I, receiver 2", "Q, receiver 2"), ("#0d6b52", "#5fae93", "#0d6b52", "#5fae93")
    # the four numbers over time
    show_n = 44
    a = fig.add_axes((0.125, 0.575, 0.36, 0.20))
    a.set_xlim(-0.8, show_n - 0.2), a.set_ylim(-3.6, 0.6), a.axis("off")
    big = np.abs(iq).max()
    traces, points = [], []
    for j, (name, c) in enumerate(zip(names, tones)):
        a.axhline(-j, color=LINE_, lw=0.8, zorder=0)
        traces.append(a.plot([], [], color=c, lw=1.2, alpha=0.6)[0]), points.append(a.plot([], [], "o", ms=4.5, color=BITS)[0])
        fig.text(0.115, 0.575 + 0.20 * (0.6 + 3.6 - j - 0.6) / 4.2, name, fontsize=10.5, color=INK, ha="right", va="center")
    now_, = a.plot([], [], color=INK, lw=1.0, ls=(0, (2, 2)))
    fig.text(0.125, 0.797, "one instant every 0.3 \u00b5s", fontsize=11.5, weight="semibold", va="center")
    # the newest instant as bits
    fig.text(0.56, 0.797, "the newest instant: four numbers, 16 bits each", fontsize=11.5, weight="semibold", va="center")
    rows = []
    for j in range(4):
        y = 0.575 + 0.20 * (0.6 + 3.6 - j - 0.6) / 4.2
        rows.append((fig.text(0.625, y, "", fontsize=12, family="DejaVu Sans Mono", color=INK, ha="right", va="center"), fig.text(0.655, y, "", fontsize=12, family="DejaVu Sans Mono", color=BITS, va="center")))
    fig.text(0.825, 0.675, "The first eight bits only repeat\nthe sign here: these echoes are\nsmall, and a stronger one has\nroom above them.", fontsize=10, color=SOFT, va="center", linespacing=1.3)
    # the packet
    head_c = {}                                           # colour of each byte of the head by what it says
    for lo, hi, c in ((0, 6, BITS), (6, 8, SWEEP), (8, 12, BITS), (12, 16, INK), (16, 32, G.CLOCK), (32, 60, BITS), (60, 61, SWEEP), (61, 64, BITS)):
        head_c.update({k: c for k in range(lo, hi)})
    im = np.ones((8, grid.shape[1], 4))
    im[..., 3] = 0
    tone_rgb, deep = np.array(plt.matplotlib.colors.to_rgb("#d5f1ea")), np.array(plt.matplotlib.colors.to_rgb("#00664f"))
    for col in range(grid.shape[1]):
        for row in range(8):
            v = grid[row, col] / 255.0
            if col >= 8:
                im[row, col, :3] = tone_rgb + (deep - tone_rgb) * v
            else:
                c = np.array(plt.matplotlib.colors.to_rgb(head_c[8 * col + row]))
                im[row, col, :3] = 1 - (1 - c) * (0.35 + 0.65 * v)
    p = fig.add_axes((0.03, 0.375, 0.94, 0.115))
    p.set_xlim(-0.5, grid.shape[1] - 0.5 + 1.5), p.set_ylim(7.5, -0.5), p.axis("off")
    ims = [p.imshow(im[:, :8], extent=(-0.5, 7.5, 7.5, -0.5), aspect="auto", interpolation="nearest"), p.imshow(im[:, 8:], extent=(9.0, 169.0, 7.5, -0.5), aspect="auto", interpolation="nearest")]
    p.set_xlim(-0.5, 169.0), p.set_ylim(7.5, -0.5)
    p.add_patch(plt.Rectangle((9.0, -0.5), 160, 8, fc="none", ec="#c4cad1", lw=1.0)), p.add_patch(plt.Rectangle((-0.5, -0.5), 8, 8, fc="none", ec="#c4cad1", lw=1.0))
    pack_t = fig.text(0.0835, 0.508, "", fontsize=11.5, weight="semibold", va="center")
    head_t = fig.text(0.03, 0.508, "", fontsize=11.5, weight="semibold", va="center")
    # what the head says
    says = [("which sweep", "{:,}".format(int(one["sweep"])), INK), ("which packet", "{:,}".format(int(one["seq"])), BITS), ("when: ticks of the clock, 20 ns each", "{:,}".format(int(one["t"])), G.CLOCK),
            ("which antenna was sending", sent(one), SWEEP), ("how far the sender was turned down", "%.0f dB" % (one["att_qdb"] / 4), SWEEP)]
    xs = (0.03, 0.135, 0.245, 0.50, 0.70)
    fields = [(fig.text(x, 0.335, k, fontsize=10, color=SOFT, va="center"), fig.text(x, 0.300, v, fontsize=13, weight="semibold", color=c, va="center")) for x, (k, v, c) in zip(xs, says)]
    # the wire
    w = fig.add_axes((0.03, 0.085, 0.94, 0.125))
    span = 2 * pri + 60
    w.set_xlim(0, span), w.set_ylim(0, 1), w.axis("off")
    wire_t = fig.text(0.03, 0.232, "", fontsize=11.5, weight="semibold", va="center")
    w.plot([0, span], [0.0, 0.0], color="#c4cad1", lw=1.2)
    bars, gone = [], per + 9
    for k in range(2 * per):
        s, i = divmod(k, per)
        t0 = s * pri + (i + 1) * slot
        c = SWEEP if sent(pk[k]) == "H" else "#0b3f7a"
        bars.append(w.add_patch(plt.Rectangle((t0, 0.02), wire, 0.50, fc=c, ec="none")))
    notes = [w.text(s * pri + per * slot / 2 + 30, 0.78, "sweep {:,}, {} sent".format(int(pk["sweep"][s * per]), sent(pk[s * per])), fontsize=10.5, color=SWEEP if s == 0 else "#0b3f7a", ha="center", va="center") for s in range(2)]
    hole = w.text(pri + 10 * slot + wire / 2, 0.27, "\u00d7", fontsize=17, weight="semibold", color=LEAK, ha="center", va="center")
    lost_t = fig.text(0.97, 0.232, "", fontsize=11, weight="semibold", color=LEAK, ha="right", va="center")
    out = []

    def show(words, n=160, head=0.0, lit=None, wires=0, lost=False):
        """n: instants in the packet so far; head: how far its head is there; lit: how many of the head's fields are read out; wires: packets on the wire."""
        n = max(int(n), 1)
        lo = max(0, n - show_n)
        for j, (ln, pt) in enumerate(zip(traces, points)):
            y = iq[lo:n, j] / big * 0.44 - j
            ln.set_data(np.arange(n - lo), y), pt.set_data(np.arange(n - lo), y)
            v = int(iq[n - 1, j])
            rows[j][0].set_text("%+d" % v), rows[j][1].set_text(" ".join(format(v & 0xFFFF, "016b")[q:q + 8] for q in (0, 8)))
        now_.set_data([n - lo - 1] * 2, [-3.5, 0.5])
        m = im[:, 8:].copy()
        m[:, :n, 3] = 1.0
        ims[1].set_data(m)
        h = im[:, :8].copy()
        h[..., 3] = head
        ims[0].set_data(h)
        pack_t.set_text("the packet: %d of 160 instants, %s bytes" % (n, "{:,}".format(8 * n))), head_t.set_text("head" if head > 0.5 else "")
        lit = lit if lit is not None else 0
        for k, (u, v) in enumerate(fields):
            u.set_alpha(1.0 if k < lit else 0.0), v.set_alpha(1.0 if k < lit else 0.0)
        for k, b in enumerate(bars):
            b.set_alpha(1.0 if k < wires and not (lost and k == gone) else 0.0)
        for s, q in enumerate(notes):
            q.set_alpha(1.0 if wires > s * per else 0.0)
        wire_t.set_text("the wire, two sweeps long: %.1f ms" % (2 * pri / 1000) if wires else "")
        hole.set_alpha(1.0 if lost else 0.0), lost_t.set_text("number {:,} never came".format(int(pk["seq"][gone])) if lost else "")
        state.set_text(words)
        out.append(D.shot(fig))

    c1 = "1  At every instant that the FPGA keeps there are four numbers: I and Q of two receivers. Together they are eight bytes, one column below."
    for n in np.linspace(1, 24, 70):
        show(c1, n)
    for n in np.linspace(25, 160, 60):
        show("2  160 instants fill one packet: %.0f \u00b5s of the sweep. Any column looks like noise. The echoes are in how the columns follow each other." % slot, n)
    for n in np.linspace(0, 1, 64):
        show("3  In front go 64 bytes that say what this is: which sweep, which packet, when it was measured, and which antenna was sending.", 160, min(1.0, 6 * n), int(6 * n))
    for n in np.linspace(0, 1, 62):
        show("4  %d packets carry a sweep. Each is on the wire for %.0f \u00b5s, so the wire is busy a fifth of the time: room to spare." % (per, wire), 160, 1.0, 5, 1 + int(n * (2 * per - 1)))
    for n in range(40):
        show("5  If one is lost, nobody asks for it again. Its number is missing, so the computer knows the gap and fills that sweep from the sweeps beside it.", 160, 1.0, 5, 2 * per, True)
    plt.close(fig)
    print("    a packet %.0f us of sweep, %.2f us on the wire: busy %.1f %%" % (slot, wire, 100 * wire * per / pri))
    D.gif("packet", out, fps=12, colours=96, dither="none", hold=36, folder=OUT)
    return out


def fold(frames=274):
    """Why a filter comes before the converter: a wave of 47 MHz, measured 50 million times a second, gives the very numbers that one of 3 MHz gives. The upper picture has
    the wave, the measurements, and the slowest wave that fits them; the lower one the ruler of frequencies, folded in the middle. All three are computed as drawn; nothing is made up."""
    fs, f0, f1 = 50.0, 3.0, 47.0                          # MHz
    down = N.before_converter(f1 * 1e6)                   # dB, both boards' filters
    n = 25
    ts = np.arange(n) / fs                                # microseconds
    tf = np.linspace(0, ts[-1], 2600)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Two waves, one row of measurements: why the filter comes first",
           "A converter sees the voltage only at its own instants, here every 20 ns. What the voltage did in between, nobody will ever know.", x=0.03,
           foot="computed: both waves and every dot are drawn as they are")
    state = fig.text(0.03, 0.845, "", fontsize=13, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.065, 0.405, 0.91, 0.385))
    a.set_xlim(-0.004, ts[-1] + 0.004), a.set_ylim(-1.25, 1.25), a.set_yticks([])
    a.set_xlabel("time, \u00b5s", labelpad=1), a.set_ylabel("voltage")
    a.axhline(0, color=LINE_, lw=0.8, zorder=0)
    wave, = a.plot([], [], color=TONE, lw=1.7, zorder=2)
    guess, = a.plot([], [], color=BITS, lw=3.4, alpha=0.5, zorder=3)      # what the numbers say, in the numbers' colour
    dots = a.scatter(ts, np.zeros(n), s=62, color=BITS, zorder=5, linewidths=0)
    # the ruler
    b = fig.add_axes((0.065, 0.10, 0.91, 0.205))
    b.set_xlim(0, fs), b.set_ylim(0, 1), b.set_yticks([])
    for s in ("left", "right", "top"):
        b.spines[s].set_visible(False)
    b.set_xlabel("frequency, MHz", labelpad=1)
    lo, hi = 0.22, 3.12                                   # what echoes make
    b.axvspan(lo, hi, 0, 0.92, color="#d5f1ea", lw=0), b.text(hi + 0.4, 0.80, "where the echoes' tones are", fontsize=11, color=SOFT, va="center")
    b.axvline(fs / 2, 0, 0.92, color=LINE_, lw=1.4, ls=(0, (4, 3)))
    b.text(fs / 2, 0.80, "half the converter's rate ", fontsize=11, color=SOFT, ha="right", va="center")
    true_, = b.plot([], [], "o", ms=15, color=TONE, zorder=4)
    seems, = b.plot([], [], "o", ms=15, color=BITS, zorder=5)
    t_true = b.text(0, 0.50, "", fontsize=12.5, weight="semibold", color=INK, va="center")
    t_seem = b.text(0, 0.18, "", fontsize=12.5, weight="semibold", color=INK, va="center")
    out = []

    def show(f, words, amp=1.0, echo=0.0):
        """f: the wave's true frequency; amp: how much of it reaches the converter; echo: a real echo of 3 MHz beside it, scene 5."""
        app = abs(f - fs * round(f / fs))
        real = lambda x: echo * np.cos(2 * math.pi * f0 * x + 0.9)      # noqa: E731
        wave.set_data(tf, amp * np.cos(2 * math.pi * f * tf) + real(tf))
        guess.set_data(tf, amp * np.cos(2 * math.pi * app * tf) + real(tf))
        dots.set_offsets(np.c_[ts, amp * np.cos(2 * math.pi * f * ts) + real(ts)])
        true_.set_data([f], [0.50]), seems.set_data([app], [0.18])
        true_.set_alpha(max(amp, 0.12))
        side = f > fs * 0.62
        t_true.set_position((f - 0.8 if side else f + 0.8, 0.50)), t_true.set_ha("right" if side else "left")
        t_true.set_text("the wave: %.0f MHz" % f if amp > 0.03 else "%.0f MHz: %.0f dB down, a thousandth is left" % (f, down))
        seems.set_data([f0 if echo else app], [0.18]), seems.set_alpha(1.0 if amp > 0.5 or echo else amp if amp > 0.03 else 0.0)
        t_seem.set_position((app + 0.8, 0.18)), t_seem.set_text("the dots say: a real echo of %.0f MHz" % f0 if echo else "the dots say: %.0f MHz" % app if amp > 0.5 else "the dots say: %.0f MHz, and less and less of it" % app if amp > 0.03 else "the dots say: nothing there")
        state.set_text(words)
        out.append(D.shot(fig))

    k1, k2, k3 = 26, 120, 44
    for _ in range(k1):
        show(f0, "1  A slow wave, 3 MHz: some seventeen measurements in every turn. The dots leave no doubt what it was.")
    for f in np.linspace(f0, f1, k2):
        show(f, "2  Now it speeds up. Below 25 MHz the dots keep up with it." if f <= fs / 2 else
             "2  Above 25 MHz it turns more than halfway from dot to dot, and the slowest wave that fits them slows down again.")
    for _ in range(40):
        show(f1, "3  At 47 MHz every dot is where 3 MHz put it. No arithmetic can tell them apart now: this would be an echo that is not there.")
    for m in np.linspace(0, 1, k3):
        e = 0.5 - 0.5 * math.cos(math.pi * m)
        show(f1, "4  So a filter stands in front of the converter. The 47 MHz are gone before they are measured, and the false 3 MHz with them.", amp=1 - e * (1 - 10 ** (-down / 20)))
    for _ in range(14):
        show(f1, "4  So a filter stands in front of the converter. The 47 MHz are gone before they are measured, and the false 3 MHz with them.", amp=10 ** (-down / 20))
    for m in np.linspace(0, 1, 30):
        show(f1, "5  And when a real echo of 3 MHz comes, the filter lets it pass. Now the dots can be believed.", amp=10 ** (-down / 20), echo=max(0.8 * (0.5 - 0.5 * math.cos(math.pi * m)), 1e-3))
    plt.close(fig)
    D.gif("fold", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def lock(frames=174):
    """How an exact sweep is made from an oscillator that drifts: a phase-locked loop, for someone who has not met one. Three scenes: the oscillator alone; the loop closed,
    which holds it at N times the clock; N changed a little at every tick, which is the sweep. The drift and the pull-in are drawn as examples; the numbers are the loop's own."""
    lp = N.loop_numbers()
    f_lo, f_hi, pd = R.F0 / 1e6, R.F1 / 1e6, lp["pd"]                 # MHz
    fig, ax = G.canvas()
    G.head(fig, "A loop makes the sweep exact: count the oscillator's waves against a clock, and correct",
           "A counter ticks once for every N waves. A tick later than the clock's tunes the oscillator up, an earlier one tunes it down. So it settles at N times the clock's rate.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    # ---- the ring
    y, h = 62.5, 9.6
    osc = G.Box(ax, 25, y, 31, h, "oscillator", "a voltage sets its frequency", colour=SWEEP)
    cnt = G.Box(ax, 66, y, 31, h, "counter", "one tick for every N waves", colour=BITS)
    cmp_ = G.Box(ax, 107, y, 31, h, "comparison", "is that tick early or late?", colour=LEAK)
    flt = G.Box(ax, 142, y, 23, h, "filter", "smooths the answer", colour=BITS)
    clk = G.Box(ax, 107, 49.4, 31, 6.0, "clock, doubled: a tick every %.0f ns" % (1e3 / pd), colour=G.CLOCK, size=10.5)
    G.wire(ax, [osc.at("r"), cnt.at("l")], colour=SWEEP), G.wire(ax, [cnt.at("r"), cmp_.at("l")], colour=SWEEP)
    G.wire(ax, [cmp_.at("r"), flt.at("l")], colour=LEAK), G.wire(ax, [clk.at("t"), cmp_.at("b")], colour=G.CLOCK)
    G.wire(ax, [flt.at("t"), (142, 71.6), (25, 71.6), osc.at("t")], colour=LEAK)
    G.note(ax, 84, 73.0, "the tuning voltage: up if the tick was late, down if it was early", colour=LEAK, size=9.6)
    n_text = ax.text(66, 54.6, "", fontsize=11, weight="semibold", color=INK, ha="center", va="center")
    # ---- the ticks
    a = fig.add_axes((0.05, 0.085, 0.36, 0.345))
    a.set_xlim(-0.4, 8.4), a.set_ylim(-1.2, 1.95), a.axis("off")
    a.text(-0.4, 1.80, "the comparison, tick by tick", fontsize=11.5, weight="semibold", va="center")
    a.text(-0.4, 1.30, "the clock's ticks", fontsize=10, color=G.CLOCK, va="center")
    a.text(-0.4, -0.62, "the counter's ticks", fontsize=10, color=SWEEP, va="center")
    for k in range(9):
        a.plot([k, k], [0.62, 1.12], color=G.CLOCK, lw=2.6, solid_capstyle="butt")
    ticks = [a.plot([], [], color=SWEEP, lw=2.6, solid_capstyle="butt")[0] for _ in range(11)]
    errs = [a.plot([], [], color=LEAK, lw=7, solid_capstyle="butt", alpha=0.85)[0] for _ in range(9)]
    verdict = a.text(4.0, -1.02, "", fontsize=11, color=LEAK, ha="center", va="center", weight="semibold")
    # ---- the frequency
    b = fig.add_axes((0.515, 0.105, 0.455, 0.325))
    b.set_ylim(5615, 5960), b.set_ylabel("the oscillator's frequency, MHz")
    b.axhspan(f_lo, f_hi, color="#eef4fc", zorder=0)
    band = b.text(0.985, 0.955, "the band of the sweep: %.0f to %.0f MHz" % (f_lo, f_hi), transform=b.transAxes, fontsize=9.4, color=SWEEP, ha="right", va="top")
    want, = b.plot([], [], color=INK, lw=1.0, ls=(0, (3, 2)))
    is_, = b.plot([], [], color=SWEEP, lw=2.8)
    tip, = b.plot([], [], "o", ms=8, color=SWEEP, zorder=5)
    say = b.text(0.02, 0.84, "", transform=b.transAxes, fontsize=10.5, color=INK, ha="left", va="center")
    # the steps, large
    z = fig.add_axes((0.535, 0.305, 0.075, 0.09))
    z.set_xlim(0, 5 * lp["every"]), z.set_ylim(-0.5 * lp["step"], 5.6 * lp["step"]), z.set_xticks([0, 5 * lp["every"]]), z.set_yticks([])
    z.set_xticklabels(["0", "%.0f ns" % (5 * lp["every"])], fontsize=8.6)
    zt = np.linspace(0, 5 * lp["every"], 300)
    z.step(np.arange(6) * lp["every"], lp["step"] * np.arange(6), where="post", color=INK, lw=1.0)
    z.plot(zt, lp["step"] * (zt / lp["every"] - 0.35), color=SWEEP, lw=2.2)
    z.set_title("N's steps: %.1f kHz" % lp["step"], fontsize=8.8, color=INK, pad=3, loc="left")
    z.set_visible(False)

    def tick_row(phase, drift=0.0):
        """phase: how late the counter's tick is, in ticks; drift: how much more for each further tick."""
        shown = 0
        for k in range(-1, 10):
            x = k + phase + drift * k
            line = ticks[k + 1]
            line.set_data(([x, x], [-0.38, 0.12]) if -0.4 <= x <= 8.4 else ([], []))
        for k in range(9):
            near = min((kk + phase + drift * kk for kk in range(-3, 13)), key=lambda x: abs(x - k))
            errs[k].set_data(([k, near], [0.37, 0.37]) if abs(near - k) > 0.012 else ([], []))
            shown += abs(near - k) > 0.012
        return shown

    out = []
    n1, n2, n3 = 44, 52, frames - 96
    # 1  alone
    tm = np.linspace(0, 10, 200)
    drift = 5700 + 30 * np.sin(0.62 * tm + 0.3) + 13 * np.sin(1.9 * tm + 1.0) + 5 * np.sin(4.3 * tm)
    b.set_xlim(0, 10), b.set_xlabel("time, minutes: the board warms and cools")
    for i in range(n1):
        j = int((i + 1) / n1 * 199)
        is_.set_data(tm[:j + 1], drift[:j + 1]), tip.set_data([tm[j]], [drift[j]])
        want.set_data([], [])
        tick_row((0.045 * i) % 1.0 - 0.5, 0.03)
        verdict.set_text("no loop: the ticks slide past each other")
        n_text.set_text("")
        say.set_text("now: about %.0f MHz" % drift[j])
        state.set_text("1  Alone, the oscillator is somewhere near 5.7 GHz. It moves with temperature: %.0f MHz between \u221240 and +85 \u00b0C." % lp["drift"])
        out.append(D.shot(fig))
    out += [out[-1]] * 6
    # 2  the loop closed
    tu = np.linspace(0, 10, 300)
    start = drift[-1] - f_lo
    zeta, w0 = 0.7, 2 * math.pi * 0.3                     # a second-order loop of this one's bandwidth, as an example of the shape
    wd = w0 * math.sqrt(1 - zeta ** 2)
    pull = f_lo + start * np.exp(-zeta * w0 * tu) * (np.cos(wd * tu) - zeta * w0 / wd * np.sin(wd * tu))      # too high at first: the counter's ticks come early
    early = np.exp(-zeta * w0 * tu) * np.sin(wd * tu)                                                         # the running sum of that: how early, which the loop brings back to nothing
    early = 0.42 * early / early.max()
    b.set_xlim(0, 10), b.set_xlabel("time since the loop was closed, \u00b5s")
    for i in range(n2):
        j = int((i + 1) / n2 * 299)
        is_.set_data(tu[:j + 1], pull[:j + 1]), tip.set_data([tu[j]], [pull[j]])
        want.set_data([0, 10], [f_lo, f_lo])
        shown = tick_row(-early[j])
        verdict.set_text(("early: the voltage goes down" if early[j] > 0 else "late: the voltage goes up") if shown else "together: the voltage is left alone")
        n_text.set_text("N = %.2f" % (f_lo / pd))
        say.set_text("wanted: %.2f \u00d7 %.0f MHz = %s MHz" % (f_lo / pd, pd, "{:,.2f}".format(f_lo)))
        state.set_text("2  The loop closed, with N = %.2f. In microseconds the counter's tick is held on the clock's: the frequency is N times %.0f MHz, exactly." % (f_lo / pd, pd))
        out.append(D.shot(fig))
    out += [out[-1]] * 8
    # 3  N changed at every tick
    pri = R.PRI * 1e3
    tms = np.linspace(0, 2.35, 900)
    in_sweep = np.minimum((tms % pri) / (R.T * 1e3), 1.0)
    back = np.clip(((tms % pri) - R.T * 1e3) / 0.03, 0, 1)
    saw = f_lo + (f_hi - f_lo) * (in_sweep - back)
    b.set_xlim(0, 2.35), b.set_xlabel("time, ms")
    band.set_text("")
    say.set_position((0.98, 0.07)), say.set_ha("right")
    z.set_visible(True)
    for i in range(n3):
        j = int((i + 1) / n3 * 899)
        is_.set_data(tms[:j + 1], saw[:j + 1]), tip.set_data([tms[j]], [saw[j]])
        want.set_data([], [])
        tick_row(0.0)
        verdict.set_text("together, at every one of them")
        n_text.set_text("N = %.3f" % (saw[j] / pd))
        say.set_text("%.3f \u00d7 %.0f MHz = %s MHz" % (saw[j] / pd, pd, "{:,.1f}".format(saw[j])))
        state.set_text("3  Now N is made a little larger every %.0f ns. The oscillator follows: %.0f MHz in a millisecond, in %s steps." % (lp["every"], f_hi - f_lo, "{:,}".format(lp["steps"])))
        out.append(D.shot(fig))
    plt.close(fig)
    D.gif("lock", out, fps=12, colours=96, dither="none", hold=36, folder=OUT)
    return out


def chord(frames=190):
    """Many reflectors give a chord; a Fourier transform takes it apart, and the sweep's width says how finely. Scenes: one reflector, one tone, one peak; three; then two of
    them brought together until they are one. The spectrum is a real transform of one whole sweep of the tones drawn (1 ms, a Hann window), not a sketch."""
    fs, T = 4e6, R.T
    n = int(fs * T)
    ts = np.arange(n) / fs
    win = np.hanning(n)
    cell = R.C / (2 * R.BW)
    tf = np.linspace(0, 20e-6, 1500)                      # the first 20 microseconds, for the eye
    names = ("A", "B", "C")

    def phases(places):
        """C in step with B in the middle of the sweep: of all phases the one in which two near echoes are hardest to tell apart."""
        return 0.0, 0.0, -math.pi * SLOPE * (places[2] - places[1]) * T

    def spectrum(places, amps, dist):
        x = sum(a * np.cos(2 * math.pi * SLOPE * r * ts + p) for r, a, p in zip(places, amps, phases(places)))
        f = SLOPE * np.asarray(dist)
        s = np.abs(np.exp(-2j * math.pi * np.outer(f, ts)) @ (x * win)) / (win.sum() / 2)
        return s

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "A chord taken apart: the first thing the computer does with the numbers",
           "Every reflector adds a tone of its own pitch. A Fourier transform asks of each pitch how much of it is in the sum, and a pitch is a distance: %.2f kHz for each metre." % (SLOPE / 1e3), x=0.03,
           foot="computed; each sweep is faded in and out, which takes the ripples from the peaks and widens each from 0.50 to 0.81 m at half its power")
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    rows = []
    for j, name in enumerate(names):
        ax = fig.add_axes((0.105, 0.635 - j * 0.105, 0.33, 0.085))
        ax.set_xlim(0, 20), ax.set_ylim(-1.15, 1.15), ax.axis("off")
        ax.axhline(0, color=LINE_, lw=0.8, zorder=0)
        line, = ax.plot([], [], color=TONE, lw=1.6)
        label = fig.text(0.095, 0.635 - j * 0.105 + 0.0425, "", fontsize=10.5, color=INK, ha="right", va="center", linespacing=1.15)
        rows.append((line, label))
    sm = fig.add_axes((0.105, 0.105, 0.33, 0.25))
    sm.set_xlim(0, 20), sm.set_ylim(-2.45, 2.45), sm.set_yticks([]), sm.set_xlabel("time, \u00b5s: the first 20 of the sweep's 1000")
    sm.axhline(0, color=LINE_, lw=0.8, zorder=0)
    total, = sm.plot([], [], color=BITS, lw=1.8)
    fig.text(0.095, 0.23, "their sum:\nwhat is\nrecorded", fontsize=10.5, weight="semibold", color=INK, ha="right", va="center", linespacing=1.15)
    fig.text(0.105, 0.745, "one tone from each reflector", fontsize=11.5, weight="semibold", va="center")
    b = fig.add_axes((0.53, 0.105, 0.44, 0.60))
    b.set_ylim(0, 1.38), b.set_yticks([]), b.set_ylabel("how much of each pitch is in the sum")
    b.set_xlabel("distance, m")
    b.set_title("after the Fourier transform of one whole sweep", loc="left", fontsize=11.5, weight="semibold", pad=33)
    top = b.secondary_xaxis("top", functions=(lambda x: SLOPE * x / 1e3, lambda f: f * 1e3 / SLOPE))
    top.set_xlabel("pitch, kHz", fontsize=9.6, color=SOFT)
    top.tick_params(labelsize=9, colors=SOFT)
    spec, = b.plot([], [], color=TONE, lw=2.4)
    fill = [None]
    tags = [b.text(0, 0, "", fontsize=11, weight="semibold", color=INK, ha="center", va="bottom") for _ in names]

    out = []

    def show(places, amps, lim, words):
        s = 0
        for (line, label), r, a, name, p in zip(rows, places, amps, names, phases(places)):
            y = a * np.cos(2 * math.pi * SLOPE * r * tf + p)
            line.set_data(tf * 1e6, y), line.set_alpha(1.0 if a > 0.01 else 0.0)
            label.set_text("%s, %s m\n%s" % (name, ("%.1f" % r) if lim[1] - lim[0] < 50 else "%.0f" % r, kHz(SLOPE * r)) if a > 0.01 else "")
            s = s + y
        total.set_data(tf * 1e6, s)
        dist = np.linspace(lim[0], lim[1], 700)
        sp = spectrum(places, amps, dist)
        spec.set_data(dist, sp)
        if fill[0] is not None:
            fill[0].remove()
        fill[0] = b.fill_between(dist, 0, sp, color=TONE, alpha=0.16, lw=0)
        b.set_xlim(*lim)
        close = abs(places[1] - places[2]) < max(1.6 * cell, 0.045 * (lim[1] - lim[0])) and amps[2] > 0.01      # one name for both: they are one, or too near for two names
        for tag, r, a, name in zip(tags, places, amps, names):
            inside = lim[0] < r < lim[1] and a > 0.01
            tag.set_position((r, float(spectrum(places, amps, [r])[0]) + 0.03))
            tag.set_text(name if inside and not (close and name == "C") else "")
        if close:
            tags[1].set_text("B and C")
            mid = np.linspace(places[1], places[2], 9)
            tags[1].set_position((mid[4], float(spectrum(places, amps, mid).max()) + 0.03))
        state.set_text(words)
        out.append(D.shot(fig))

    ease = lambda m: 0.5 - 0.5 * math.cos(math.pi * m)     # noqa: E731
    n1, n2, n3, n4, n5 = 20, 34, 34, 26, frames - 114 - 22
    for m in np.linspace(0, 1, n1):
        show((150.0, 300.0, 380.0), (0.0, 0.62 * ease(m), 0.0), (0, 450), "1  One reflector, 300 m away: one tone, %s. The transform shows one peak, at its distance." % kHz(SLOPE * 300))
    out += [out[-1]] * 8
    for m in np.linspace(0, 1, n2):
        show((150.0, 300.0, 380.0), (1.0 * ease(m), 0.62, 0.38 * ease(m)), (0, 450), "2  Three reflectors: the sum looks like nothing. The transform finds each one, at its distance and with its strength.")
    out += [out[-1]] * 8
    for m in np.linspace(0, 1, n3):
        show((150.0, 300.0, 380.0 - 77.0 * ease(m)), (1.0, 0.62, 0.38 + 0.24 * ease(m)), (0, 450), "3  Bring C toward B. Each peak follows its reflector.")
    for m in np.linspace(0, 1, n4):
        e = ease(m)
        show((150.0, 300.0, 303.0), (1.0, 0.62, 0.62), (0 + 294.0 * e, 450 - 144.0 * e), "3  Look closer: they are 3 m apart, and still two.")
    out += [out[-1]] * 6
    for m in np.linspace(0, 1, n5):
        gap = 3.0 - 2.7 * ease(m)
        show((150.0, 300.0, 300.0 + gap), (1.0, 0.62, 0.62), (294, 306), "4  %.1f m apart. One cell is %.2f m: the speed of light over twice the sweep's width. Nearer than about a cell, two are one." % (gap, cell))
    plt.close(fig)
    D.gif("chord", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def first(frames=150):
    """Why the first part of a receiver is an amplifier. The echo and the noise are followed through the receiver as built, and through the same parts without the amplifier.
    Every stage adds noise of its own; behind gain it hardly shows. The stages and their figures are sim/level_plan.py's (the data sheets' typical values)."""
    import level_plan as L
    kTB = N.dbm(N.B.K * N.B.T0 / R.T)                    # the noise of a warm source in the band of one sweep, 1 kHz
    echo = corner_dbm()
    built = [(s[0], s[1], s[2]) for s in L.RX]
    names = ["at the jack", "filter", "amplifier", "balun", "mixer"]
    bare = [built[0], built[1], ("no amplifier", 0.0, 0.0), built[3], built[4]]

    def walk(stages):
        """[(echo dBm, noise dBm)] after each stage, the jack's own loss counted with the filter's."""
        s, n, out = echo, kTB, [(echo, kTB)]
        for k, (_, gain, nf) in enumerate(stages):
            n = 10 * math.log10(10 ** ((n + gain) / 10) + (10 ** (nf / 10) - 1) * 10 ** ((kTB + gain) / 10))
            s += gain
            if k:                                         # the jack and its line are drawn with the filter: one step
                out.append((s, n))
        return out

    A_, B_ = walk(built), walk(bare)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Amplify first: every stage adds noise, and behind gain it hardly shows",
           "The echo and the noise in one sweep, followed through a receiver. What counts is the gap between them. A loss before the first amplifier closes it; a loss after does not.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    panels = []
    for j, (title, data) in enumerate((("this board: the amplifier comes first", A_), ("the same parts without the amplifier", B_))):
        ax = fig.add_axes((0.075 + j * 0.485, 0.135, 0.41, 0.60))
        ax.set_xlim(-0.35, 4.95), ax.set_ylim(-152, -62)
        ax.set_xticks(range(5)), ax.set_xticklabels(names if j == 0 else names[:2] + ["(none)"] + names[3:], fontsize=10.5)
        ax.set_title(title, loc="left", fontsize=11.5, weight="semibold", pad=9)
        if j == 0:
            ax.set_ylabel("power, dBm (noise: in the 1 kHz of one sweep)")
        else:
            ax.set_yticklabels([])
        e_line, = ax.plot([], [], color=ECHO, lw=2.8, marker="o", ms=7)
        n_line, = ax.plot([], [], color=BITS, lw=2.8, marker="o", ms=7)
        gap = ax.annotate("", xy=(0, 0), xytext=(0, 1), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3, shrinkA=0, shrinkB=0))
        gap_text = ax.text(0, 0, "", fontsize=12, weight="semibold", color=INK, ha="left", va="center")
        ax.text(-0.25, data[0][0] + 3.5, "the echo", color=ECHO, fontsize=10.5, ha="left", va="bottom")
        ax.text(-0.25, data[0][1] - 3.5, "the noise", color=BITS, fontsize=10.5, ha="left", va="top")
        panels.append((ax, e_line, n_line, gap, gap_text, data))
    words = [
        "At the jack the echo stands %.0f dB over the noise that every warm thing sends. No receiver can do better than keep that." % (echo - kTB),
        "The jack, its line and a filter against other people's transmitters lose %.1f dB of the echo. The noise does not fall with it." % -(built[0][1] + built[1][1]),
        "Left, the amplifier: echo and noise go up together by %.1f dB, and it adds %.2f dB of noise of its own. Right, nothing." % (built[2][1], built[2][2]),
        "The balun, a small transformer, loses %.0f dB. Behind the amplifier both fall together. Without it, only the echo falls." % -built[3][1],
        "The mixer is a noisy part: %.1f dB. Seen through %.1f dB of gain that hardly shows. With no gain before it, it is nearly all of the loss." % (built[4][2], built[2][1]),
    ]
    lost = [(A_[0][0] - A_[0][1]) - (d[-1][0] - d[-1][1]) for d in (A_, B_)]
    final = "In all: %.1f dB of the gap lost with the amplifier first, %.1f dB without. For the same image, the second would have to send %.0f times the power." % (
        lost[0], lost[1], 10 ** ((lost[1] - lost[0]) / 10))
    out = []

    def show(pos, text):
        k, f = int(pos), pos - int(pos)
        for ax, e_line, n_line, gap, gap_text, data in panels:
            xs = list(range(k + 1)) + ([k + f] if f > 0 else [])
            es = [d[0] for d in data[:k + 1]] + ([data[k][0] + f * (data[k + 1][0] - data[k][0])] if f > 0 else [])
            ns = [d[1] for d in data[:k + 1]] + ([data[k][1] + f * (data[k + 1][1] - data[k][1])] if f > 0 else [])
            e_line.set_data(xs, es), n_line.set_data(xs, ns)
            gap.xy = (xs[-1] + 0.16, ns[-1])
            gap.set_position((xs[-1] + 0.16, es[-1]))
            gap_text.set_position((xs[-1] + 0.22, (es[-1] + ns[-1]) / 2))
            gap_text.set_text("%.1f dB" % (es[-1] - ns[-1]))
        state.set_text(text)
        out.append(D.shot(fig))

    per = (frames - 30) // 5
    for _ in range(per):
        show(0.0, words[0])
    for k in range(4):
        for m in np.linspace(0, 1, 10)[1:]:
            show(k + 0.5 - 0.5 * math.cos(math.pi * m), words[k + 1])
        for _ in range(per - 9):
            show(k + 1.0, words[k + 1])
    for _ in range(30):
        show(4.0, final)
    plt.close(fig)
    D.gif("first", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def whole(frames=480):
    """The whole radar as one path, lit step by step: from the clock to the image, with what the signal is at each place and how large. A table of contents for the other
    films, and the one to show first. The small pictures under the blocks are sketches of the kind of signal there, not to scale; the numbers are circuit_numbers.py's."""
    from matplotlib.patches import FancyBboxPatch
    v, dd = N.levels_of(), N.ddc_numbers()
    echo_w = 10 ** (corner_dbm() / 10) / 1000
    mv = 1e3 * N.at_pair(corner_dbm(), v["to_pair"])     # the reflector's echo on the connector's pair, at its peak
    import json
    import level_plan as L
    apart = json.load(open(os.path.join(os.path.dirname(R.HERE), "mech", "settings.json")))["antenna"]["spacing"] / 10    # cm between the two panels' middles
    band = "%.0f to %.0f MHz" % (R.F0 / 1e6, R.F1 / 1e6)
    fs_ = dd["out"] * dd["one_in"]                       # the clock and the converters' rate
    us = 2 * R.R0 / R.C * 1e6
    lna, leak_over = L.RX[2][1], N.PT_DBM - N.ISOLATION - corner_dbm()
    assert leak_over > 60, leak_over                     # "over a million times louder", below
    fig, ax = G.canvas()
    G.head(fig, "One sweep through the whole radar: from a clock's tick to a picture of the ground",
           "Follow the signal. Blue is the sweep, orange its echo, green the tone that the two make together, grey the numbers. Most steps have a film of their own.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    GREY = "#c9ced4"
    W, H = 23.0, 8.6
    rows = (66.0, 42.5, 19.0)
    xs4 = (15.0, 43.0, 71.0, 99.0)
    # name, where, colour, the words under the title, the state line
    steps = [
        ("clock", (xs4[0], rows[0]), G.CLOCK, "%.0f MHz" % (fs_ / 1e6), "1  A quartz clock ticks %.0f million times a second. The sweep, the samples and the time are all counted in its ticks." % (fs_ / 1e6)),
        ("loop and oscillator", (xs4[1], rows[0]), SWEEP, band, "2  A loop holds an oscillator to the clock and steps it upward: the sweep, %.0f MHz in %.0f millisecond." % (R.BW / 1e6, R.T * 1e3)),
        ("power amplifier", (xs4[2], rows[0]), SWEEP, si(R.PT), "3  An amplifier makes it %s, and a switch gives one sweep to the panel's H port and the next to its V port." % si(R.PT)),
        ("transmit panel", (xs4[3], rows[0]), SWEEP, "four patches", "4  Four copper patches turn the current into a wave: a beam 35 degrees wide, toward the ground beside the track."),
        ("the air", None, SWEEP, "", "5  The air is the delay line: %.0f \u00b5s to a reflector %.0f m away and back. Of %s sent, %s comes home." % (us, R.R0, si(R.PT), si(echo_w))),
        ("receive panel", (xs4[3], rows[1]), ECHO, si(echo_w), "6  A second panel listens all the while, %.0f cm from the first. It also hears the transmitter, over a million times louder." % apart),
        ("amplifier", (xs4[2], rows[1]), ECHO, "%.0f times the power" % 10 ** (lna / 10), "7  Amplify first: %.1f dB with little noise of its own, so that nothing after it can spoil the echo." % lna),
        ("I/Q mixer", (xs4[1], rows[1]), TONE, "%s, as I and Q" % kHz(SLOPE * R.R0), "8  A mixer multiplies the echo by the sweep now being made. Out comes their difference: a tone whose pitch is the distance."),
        ("filters and gain", (xs4[0], rows[1]), TONE, "%.0f mV" % mv, "9  Filters take off the transmitter's own tone, far below the echoes', and all that lies above them. %.0f mV go on to the second board." % mv),
        ("converter", (xs4[0], rows[2]), BITS, "%.0f million a second" % (fs_ / 1e6), "10  A converter measures the tone %.0f million times a second and writes each measurement as 14 bits." % (fs_ / 1e6)),
        ("FPGA", (xs4[1], rows[2]), BITS, "keeps one in %d" % dd["one_in"], "11  Logic filters the numbers down to the band that can hold an echo and keeps one in %d: %.1f megabytes a second." % (dd["one_in"], dd["kept"])),
        ("recorder", (xs4[2], rows[2]), BITS, "a Raspberry Pi 5", "12  A small computer writes them to its card, each packet stamped with its sweep and the time."),
        ("computer, later", (xs4[3], rows[2]), TONE, "the image", "13  Afterwards: a Fourier transform sorts each sweep by distance, and a sum along the flight by direction. That is the image."),
    ]
    boxes, wires = {}, []

    def wire(pts, after):
        """A grey wire that takes its colour when step number `after` is reached."""
        ln, = ax.plot([p[0] for p in pts], [p[1] for p in pts], color=GREY, lw=2.6, solid_capstyle="round", zorder=2)
        head_ = ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=GREY, lw=0, mutation_scale=17, shrinkA=0, shrinkB=0), zorder=2)
        wires.append((after, ln, head_))

    for k, (name, at, colour, sub, _) in enumerate(steps):
        if at is None:
            continue
        box = FancyBboxPatch((at[0] - W / 2, at[1] - H / 2), W, H, boxstyle="round,pad=0,rounding_size=1.3", fc="white", ec=GREY, lw=1.8, zorder=3)
        ax.add_patch(box)
        a1 = ax.text(at[0], at[1] + 1.5, name, fontsize=11.5, weight="semibold", color=INK, ha="center", va="center", zorder=4)
        a2 = ax.text(at[0], at[1] - 2.0, sub, fontsize=9.6, color=SOFT, ha="center", va="center", zorder=4)
        boxes[k] = (box, a1, a2, colour)
    half = W / 2
    for k in (0, 1, 2):                                   # along the top row
        wire([(xs4[k] + half, rows[0]), (xs4[k + 1] - half, rows[0])], k + 1)
    wire([(xs4[3] - half, rows[1]), (xs4[2] + half, rows[1])], 6)
    wire([(xs4[2] - half, rows[1]), (xs4[1] + half, rows[1])], 7)
    wire([(xs4[1] - half, rows[1]), (xs4[0] + half, rows[1])], 8)
    wire([(xs4[1] + 7, rows[0] - H / 2), (xs4[1] + 7, rows[1] + H / 2)], 7)  # the sweep itself, down to the mixers
    wire([(xs4[0] - 7, rows[1] - H / 2), (xs4[0] - 7, rows[2] + H / 2)], 9)
    for k in (0, 1, 2):
        wire([(xs4[k] + half, rows[2]), (xs4[k + 1] - half, rows[2])], 10 + k)
    ax.text(xs4[1] + 8.2, (rows[0] + rows[1]) / 2 - 1.5, "the sweep itself,\nfor the mixers", fontsize=9.2, color=SOFT, ha="left", va="center", linespacing=1.15)
    ax.text(xs4[0] - 5.8, rows[2] + H / 2 + 2.6, "to the second board", fontsize=9.2, color=SOFT, ha="left", va="center")
    # the air and the ground
    gx = 152.0
    ax.add_patch(plt.Rectangle((gx, rows[1] - 9), 2.2, rows[0] - rows[1] + 18, fc="#8a7b62", ec="none", zorder=2))
    ax.text(gx + 3.6, (rows[0] + rows[1]) / 2, "the ground, %.0f m away" % R.R0, fontsize=9.6, color=INK, ha="center", va="center", rotation=90)
    xa = np.linspace(xs4[3] + half + 1.0, gx - 0.6, 400)
    out_wave, = ax.plot(xa, np.full_like(xa, rows[0]), color=GREY, lw=1.8, zorder=2)
    back_wave, = ax.plot(xa, np.full_like(xa, rows[1]), color=GREY, lw=1.8, zorder=2)
    air_text = ax.text((xa[0] + xa[-1]) / 2, (rows[0] + rows[1]) / 2, "", fontsize=10.5, color=INK, ha="center", va="center", linespacing=1.2)
    # what kind of signal: a small sketch under each block
    sketches = {}

    def sketch(k, fn, n=120, kind="line", dy=-8.6, dx=0.0, half=W / 2 - 2.5):
        at = steps[k][1]
        u = np.linspace(-1, 1, n)
        y = fn(u)
        if kind == "dots":
            art, = ax.plot(at[0] + dx + u * half, at[1] + dy + y, "o", ms=3.2, color=GREY, zorder=2)
        else:
            art, = ax.plot(at[0] + dx + u * half, at[1] + dy + y, color=GREY, lw=1.6, zorder=2)
        sketches.setdefault(k, []).append(art)

    sketch(0, lambda u: 1.3 * np.sign(np.sin(2 * math.pi * 3.0 * u + 0.01)), n=400)
    sketch(1, lambda u: 1.6 * u, dx=-3.5, half=6.5)                                      # frequency against time, beside the wire that goes down
    sketch(2, lambda u: 2.0 * np.sin(2 * math.pi * 3 * u))
    sketch(3, lambda u: 1.6 * np.sin(2 * math.pi * 3 * u) * (1.2 - 0.5 * (u + 1) / 2))
    sketch(5, lambda u: 0.25 * np.sin(2 * math.pi * 3 * u))
    sketch(6, lambda u: 1.6 * np.sin(2 * math.pi * 3 * u))
    sketch(7, lambda u: 1.6 * np.cos(2 * math.pi * 1.2 * u))
    sketch(7, lambda u: 1.6 * np.sin(2 * math.pi * 1.2 * u))
    sketch(8, lambda u: 1.8 * np.cos(2 * math.pi * 1.2 * u), dx=3.5, half=6.5)
    sketch(9, lambda u: 1.8 * np.cos(2 * math.pi * 1.2 * u), n=46, kind="dots")
    sketch(10, lambda u: 1.8 * np.cos(2 * math.pi * 1.2 * u), n=9, kind="dots")
    for j in range(5):                                    # packets
        at = steps[11][1]
        r = plt.Rectangle((at[0] - 9.5 + j * 4.0, at[1] - 10.0), 3.0, 2.6, fc=GREY, ec="none", zorder=2)
        ax.add_patch(r)
        sketches.setdefault(11, []).append(r)
    sketch(12, lambda u: 3.4 * (np.exp(-((u + 0.45) / 0.035) ** 2) + 0.6 * np.exp(-((u - 0.1) / 0.035) ** 2) + 0.35 * np.exp(-((u - 0.6) / 0.035) ** 2)) - 1.6, n=400)

    # the destination: the farm's own image, from the first tutorial's samples, shown when the last step is reached
    ix0, iy0, iw = 122.0, 5.5, 30.0
    pic = None
    try:
        import fig_phase as FP
        z = np.load(os.path.join(R.BUILD, "image.npz"))
        far = np.sqrt((R.Y0 + z["y"]) ** 2 + R.H ** 2) / R.R0
        hh = z["img"][0] * far[:, None] ** 2
        pic = FP.db(hh, FP.level(hh, z["x"], z["y"]), -24, 17)[0]
        ih = iw * (z["y"][-1] - z["y"][0]) / (z["x"][-1] - z["x"][0])
    except (OSError, ImportError, KeyError):
        ih = iw * 35.0 / 45.0
    frame_ = plt.Rectangle((ix0, iy0), iw, ih, fc="#f1f3f5", ec=GREY, lw=1.8, zorder=2)
    ax.add_patch(frame_)
    shown = ax.imshow(pic, extent=(ix0, ix0 + iw, iy0, iy0 + ih), origin="lower", cmap="gray", vmin=0, vmax=1, aspect="auto", zorder=3, interpolation="lanczos") if pic is not None else None
    ax.set(xlim=(0, 160), ylim=(0, 90))
    wait = ax.text(ix0 + iw / 2, iy0 + ih / 2, "the image", fontsize=10.5, color="#9aa0a6", ha="center", va="center", zorder=4)
    cap = ax.text(ix0 + iw / 2, iy0 + ih + 1.6, "", fontsize=9.6, color=INK, ha="center", va="bottom")
    wire([(xs4[3] + half, rows[2]), (ix0, rows[2])], 12)
    out = []
    per = (frames - 12) // len(steps)

    def show(k, phase):
        done = k >= len(steps) - 1
        if shown is not None:
            shown.set_visible(done)
        wait.set_visible(not (done and shown is not None))
        frame_.set_edgecolor(TONE if done else GREY)
        cap.set_text("the farm of the first tutorial (simulated)" if done else "")
        for j, (box, a1, a2, colour) in boxes.items():
            reached = j <= k
            box.set_edgecolor(colour if reached else GREY)
            box.set_linewidth(3.4 if j == k else 1.8)
            a1.set_color(INK if reached else "#9aa0a6"), a2.set_color(SOFT if reached else "#b5bac0")
            for art in sketches.get(j, []):
                art.set_color(colour if reached else GREY) if hasattr(art, "set_color") else None
                if isinstance(art, plt.Rectangle):
                    art.set_facecolor(colour if reached else GREY)
        for after, ln, head_ in wires:
            down = ln.get_xdata()[0] == ln.get_xdata()[1]
            c = (SWEEP if after <= 4 or (after == 7 and down) else ECHO if after <= 7 else TONE if after <= 9 or (after == 12 and ln.get_xdata()[1] > xs4[3] + half) else BITS) if after <= k else GREY
            ln.set_color(c), head_.arrow_patch.set_color(c)
        going, coming = k >= 4, k >= 4
        out_wave.set_color(SWEEP if going else GREY), back_wave.set_color(ECHO if coming else GREY)
        out_wave.set_ydata(rows[0] + (1.9 / (1 + (xa - xa[0]) / 25.0) * np.sin(2 * math.pi * (xa - xa[0]) / 9.0 - phase) if going else 0 * xa))
        back_wave.set_ydata(rows[1] + (0.9 / (1 + (xa[-1] - xa) / 14.0) * np.sin(2 * math.pi * (xa[-1] - xa) / 9.0 - phase) if coming else 0 * xa))
        out_wave.set_linewidth(3.0 if k == 4 else 1.8), back_wave.set_linewidth(3.0 if k == 4 else 1.8)
        air_text.set_text("the air:\n%.0f \u00b5s out and back,\n%.0f dB lost" % (us, N.PT_DBM - corner_dbm()) if k >= 4 else "")
        air_text.set_color(INK if k >= 4 else GREY)
        state.set_text(steps[k][4])
        out.append(D.shot(fig))

    i = 0
    for k in range(len(steps)):
        for _ in range(per):
            show(k, 2 * math.pi * i / 16.0)
            i += 1
    for _ in range(12):
        show(len(steps) - 1, 2 * math.pi * i / 16.0)
        i += 1
    plt.close(fig)
    D.gif("whole", out, fps=10, colours=96, dither="none", hold=40, folder=OUT)
    return out


def wander(frames=168):
    """Why the oscillator's noise does not drown the echoes: the mixer compares the oscillator with itself a little earlier, and noise that is the same in both drops out.
    Left: a wandering phase, the same wander a delay ago, and their difference, on one scale. Right: how much of the noise is left, by how fast it wanders: 4 sin^2(pi f tau).
    The wander is drawn (a sum of slow tones, larger the slower, as an oscillator's is); the difference and the curve on the right are computed from it and from the delay."""
    LEAK = "#74a9e6"                                    # the oscillator's own past: a paler blue, for magenta is the leakage and the strangers
    rng = np.random.default_rng(7)
    fk = np.exp(rng.uniform(math.log(0.12e6), math.log(3.2e6), 70))
    ak = (0.3e6 / fk) * rng.uniform(0.6, 1.4, fk.size)
    pk = rng.uniform(0, 2 * math.pi, fk.size)
    tt = np.linspace(0, 12e-6, 1500)

    def phi(x):
        return (ak[:, None] * np.sin(2 * math.pi * fk[:, None] * x[None, :] + pk[:, None])).sum(0)

    scale = np.abs(phi(tt)).max()
    t_leak, t_echo = N.TAU, 2 * R.R0 / R.C
    lo, hi = (N.ddc_numbers()[k] for k in ("lo", "hi"))
    fo = np.logspace(4, 7, 1400)
    fb = np.linspace(lo, hi, 4000)

    def left(tau, f=None):
        """dB of the oscillator's noise that is left: at one frequency, or on average over the band that is kept."""
        x = 4 * np.sin(math.pi * (fb if f is None else f) * tau) ** 2
        return 10 * math.log10(max(float(np.mean(x)), 1e-12))

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Noise that both arms share cancels: why the oscillator need not be perfect",
           "The mixer compares what comes in with the oscillator as it is now. What comes in is the same oscillator, a little earlier. Out comes only what changed in between.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.065, 0.465, 0.52, 0.28))
    b = fig.add_axes((0.065, 0.115, 0.52, 0.28))
    c = fig.add_axes((0.675, 0.115, 0.30, 0.63))
    for ax in (a, b):
        ax.set_xlim(0, 12), ax.set_ylim(-2.05, 2.05), ax.set_yticks([])
        ax.axhline(0, color="#e7e7e7", lw=0.8, zorder=0)
    a.set_xticklabels([])
    b.set_xlabel("time, \u00b5s")
    a.set_ylabel("the oscillator's phase"), b.set_ylabel("what the mixer gives")
    now, = a.plot(tt * 1e6, phi(tt) / scale, color=SWEEP, lw=2.4)
    then, = a.plot([], [], color=LEAK, lw=2.0)
    a.text(0.0, 1.035, "as it is now", color=SWEEP, fontsize=10.5, transform=a.transAxes, va="bottom")
    then_text = a.text(0.165, 1.035, "", color=LEAK, fontsize=10.5, transform=a.transAxes, va="bottom")
    diff, = b.plot([], [], color=TONE, lw=2.4)
    b.text(0.0, 1.035, "their difference, on the same scale", color=TONE, fontsize=10.5, transform=b.transAxes, va="bottom")
    big = a.text(1.0, 1.035, "", fontsize=12.5, weight="semibold", color=INK, transform=a.transAxes, ha="right", va="bottom")
    c.set_xscale("log")
    c.set_xlim(1e4, 1e7), c.set_ylim(-82, 24)
    c.set_yticks([-80, -60, -40, -20, 0])
    c.set_xticks([1e4, 1e5, 1e6, 1e7], ["10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    c.set_ylabel("how much of the noise is left, dB"), c.set_xlabel("how fast the phase wanders")
    c.axvspan(lo, hi, color="#eef6f1", lw=0)
    c.text(math.sqrt(lo * hi), -79, "the band\nthat is kept", fontsize=9.6, color=SOFT, ha="center", va="bottom", linespacing=1.15)
    c.axhline(0, color=SOFT, lw=0.9, ls=(0, (2, 2)))
    c.text(1.15e4, -1.8, "all of it", fontsize=9.6, color=SOFT, va="top")
    curve, = c.plot([], [], color=TONE, lw=2.2)
    dot, = c.plot([], [], "o", color=INK, ms=7, zorder=5)
    says = c.text(0.05, 0.975, "", fontsize=11.5, weight="semibold", color=INK, transform=c.transAxes, va="top", linespacing=1.25)
    out = []

    def show(tau, text):
        d = phi(tt) - phi(tt - tau)
        then.set_data(tt * 1e6, phi(tt - tau) / scale)
        diff.set_data(tt * 1e6, d / scale)
        ns = tau * 1e9
        then_text.set_text("as it was %s ago" % ("%.0f ns" % ns if ns < 999.5 else "%.1f \u00b5s" % (ns / 1e3)))
        big.set_text("%s later  \u00b7  %s more path" % ("%.0f ns" % ns if ns < 999.5 else "%.1f \u00b5s" % (ns / 1e3), "%.1f m" % (R.C * tau) if R.C * tau < 99.5 else "%.0f m" % (R.C * tau)))
        curve.set_data(fo, np.maximum(10 * np.log10(4 * np.sin(math.pi * fo * tau) ** 2 + 1e-12), -200))
        if tau * 1e6 < 0.2:                               # 1 MHz is still on the first rise of the curve
            dot.set_data([1e6], [left(tau, 1e6)])
            says.set_text("at 1 MHz:\n%.0f dB" % left(tau, 1e6))
        else:
            dot.set_data([], [])
            says.set_text("over the band, on average:\n%+.0f dB" % left(tau))
        state.set_text(text)
        out.append(D.shot(fig))

    n1, n2, n3 = 36, 60, 40
    n4 = frames - n1 - n2 - n3
    w1 = "1  The leakage left the oscillator %.0f ns ago. In %.0f ns its phase has hardly moved: the two curves lie on each other, and almost nothing is left." % (
        t_leak * 1e9, t_leak * 1e9)
    for _ in range(n1):
        show(t_leak, w1)
    for k in range(n2):
        e = 0.5 - 0.5 * math.cos(math.pi * k / (n2 - 1))
        show(t_leak * (t_echo / t_leak) ** e, "2  Make the detour longer. The copy slides back and the difference grows: 6 dB for every doubling of the delay, until nothing cancels.")
    for _ in range(n3):
        show(t_echo, "3  An echo from %.0f m left %.0f \u00b5s ago. Nothing cancels: two unrelated noises add, 3 dB more than one. But that echo is very weak." % (R.R0, t_echo * 1e6))
    for _ in range(n4):
        show(t_leak, "4  So the loudest thing the receiver hears, the leakage, keeps a thousandth of its noise at 1 MHz (%.0f dB): its way is only %.1f m longer." % (
            left(t_leak, 1e6), R.C * t_leak))
    plt.close(fig)
    D.gif("wander", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def add_up(frames=186):
    """Why an echo that is under the noise in every sample still makes an image: what is added in step grows as the number added, noise as its square root.
    Simulated samples of this radar's far flight (1 km, 100 mW): the tutorial's 30 cm corner and a stone of a ten-thousandth of its echo, in noise of the receiver's size.
    Left: the sum for the small one's distance, arrow by arrow: first the samples of one sweep, then sweep on sweep. Right: one sweep's samples, and the echoes by
    distance, added in step and (grey) averaged as powers, the phase thrown away. Each echo sits exactly on one cell of distance, so a plain sum gains N exactly."""
    sn = N.sum_numbers()
    fs, ns, m, per, small, far = sn["fs"], sn["ns"], sn["sweeps"], sn["per"], sn["small"], 1000.0
    cell = R.C / (2 * R.K * ns / fs)                       # m of distance for one cell of the sum over a sweep
    nb, b_big, b_small = 212, 70, 141                      # cells shown; where the two stand
    r0 = far - b_big * cell
    k0 = int(round(SLOPE * r0 / (fs / ns)))
    rng = np.random.default_rng(11)
    n_ = np.arange(ns)
    E = np.exp(-2j * math.pi * np.outer(n_, k0 + np.arange(nb)) / ns).astype(np.complex64)
    tone = sum(10 ** (lv / 20) * np.exp(2j * math.pi * (k0 + b) * n_ / ns) for lv, b in ((per, b_big), (small, b_small))).astype(np.complex64)
    prof = np.empty((m, nb), np.complex64)
    first_sweep = None
    for i in range(0, m, 404):
        k = min(404, m - i)
        s = ((rng.standard_normal((k, ns)) + 1j * rng.standard_normal((k, ns))) / math.sqrt(2)).astype(np.complex64) + tone
        if first_sweep is None:
            first_sweep = s[0].copy()
        prof[i:i + k] = s @ E / math.sqrt(ns)              # noise: 1 in every cell; an echo: its size in a sample times sqrt(ns)
    coh = np.cumsum(prof.astype(np.complex128), 0)
    pw = np.cumsum(np.abs(prof.astype(np.complex128)) ** 2, 0)
    a1 = 10 ** (small / 20)                                # the small echo's arrow in one sample, against noise of 1
    A = a1 * math.sqrt(ns)                                 # and in one sweep
    walk1 = np.concatenate([[0], np.cumsum(first_sweep * E[:, b_small])])
    walk2 = np.concatenate([[0], coh[:, b_small]])
    dist = r0 + cell * np.arange(nb)

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "Under the noise in every sample, and still seen: adding in step",
           "An echo keeps its phase from one sample to the next, and noise does not. N echoes added are N times one. N noises added are only \u221aN times one.", x=0.03)
    state = fig.text(0.03, 0.853, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    a = fig.add_axes((0.04, 0.085, 0.385, 0.685))
    a.set_aspect("equal", adjustable="box")
    a.set_xticks([]), a.set_yticks([])
    for sp in a.spines.values():
        sp.set_visible(False)
    path, = a.plot([], [], color=INK, lw=1.1, alpha=0.85, zorder=3)
    end, = a.plot([], [], "o", color=INK, ms=6, zorder=5)
    straight, = a.plot([], [], color=ECHO, lw=3.2, solid_capstyle="round", zorder=4)
    th = np.linspace(0, 2 * math.pi, 181)
    ring, = a.plot([], [], color=SOFT, lw=1.3, ls=(0, (4, 3)), zorder=2)
    a.plot([0], [0], "+", color=SOFT, ms=9, zorder=1)
    count = a.text(0.03, 0.965, "", fontsize=13, weight="semibold", color=INK, transform=a.transAxes, va="top")
    sizes = a.text(0.03, 0.905, "", fontsize=11, color=SOFT, transform=a.transAxes, va="top")
    a.text(0.03, 0.115, "the echo alone: every arrow the same way", fontsize=10.3, color=ECHO, transform=a.transAxes, weight="semibold")
    a.text(0.03, 0.072, "noise alone would end near this circle", fontsize=10.3, color=SOFT, transform=a.transAxes)
    a.text(0.03, 0.029, "what is measured: both", fontsize=10.3, color=INK, transform=a.transAxes)
    fig.text(0.04, 0.79, "The sum for the ball's distance, arrow by arrow", fontsize=11.5, color=INK, weight="semibold", va="bottom")

    b = fig.add_axes((0.485, 0.60, 0.495, 0.16))
    show_n = 150
    b.plot(np.arange(show_n), first_sweep.real[:show_n], color=BITS, lw=1.0, marker="o", ms=2.6)
    b.plot(np.arange(show_n), (a1 * np.exp(2j * math.pi * 0.031 * np.arange(show_n))).real, color=ECHO, lw=2.2)
    b.set_xlim(0, show_n - 1), b.set_ylim(-2.6, 2.6), b.set_yticks([]), b.set_xticks([])
    b.axhline(0, color=LINE_, lw=0.8, zorder=0)
    fig.text(0.485, 0.79, "One sweep's first %d samples of %d" % (show_n, ns), fontsize=11.5, color=INK, weight="semibold", va="bottom")
    fig.text(0.98, 0.79, "the ball's echo, to the same scale", fontsize=10.5, color=ECHO, weight="semibold", va="bottom", ha="right")

    c = fig.add_axes((0.485, 0.105, 0.495, 0.385))
    c.set_xlim(dist[0], dist[-1]), c.set_ylim(-47, 50)
    c.set_yticks([-40, -20, 0, 20, 40])
    c.set_xlabel("distance, m"), c.set_ylabel("dB over one sweep's noise")
    c.axhline(0, color=LINE_, lw=0.9, zorder=0)
    title_c = fig.text(0.485, 0.508, "", fontsize=11.5, color=INK, weight="semibold", va="bottom")
    grey, = c.step([], [], where="mid", color=BITS, lw=1.5, zorder=3)
    orange, = c.step([], [], where="mid", color=ECHO, lw=1.9, zorder=4)
    lab_o = c.text(0.985, 0.955, "", fontsize=10.5, color=ECHO, weight="semibold", transform=c.transAxes, ha="right", va="top")
    lab_g = c.text(0.985, 0.875, "", fontsize=10.5, color=BITS, weight="semibold", transform=c.transAxes, ha="right", va="top")
    marks = [c.text(dist[b_big], 0, "", fontsize=10, color=INK, ha="center", va="bottom"), c.text(dist[b_small], 0, "", fontsize=10, color=INK, ha="center", va="bottom", linespacing=1.15)]
    readout = c.text(0.015, 0.955, "", fontsize=12.5, weight="semibold", color=INK, transform=c.transAxes, va="top", linespacing=1.3)
    out = []

    def walk(w, n, amp, unit):
        lim = 1.22 * max(n * amp, 1.9 * math.sqrt(max(n, 1)), np.abs(w[:n + 1]).max(), 2.5)
        a.set_xlim(-0.52 * lim, 1.08 * lim), a.set_ylim(-0.8 * lim, 0.8 * lim)
        path.set_data(w[:n + 1].real, w[:n + 1].imag)
        end.set_data([w[n].real], [w[n].imag])
        straight.set_data([0, n * amp], [0, 0])
        ring.set_data(math.sqrt(n) * np.cos(th), math.sqrt(n) * np.sin(th))
        count.set_text("%d %s added" % (n, unit if n > 1 else unit[:-1]))
        f = lambda v: "%.4f" % v if v < 0.05 else "%.1f" % v if v < 9.95 else "%.0f" % v                # noqa: E731
        sizes.set_text("the echo's part: %s long  \u00b7  the noise's: about %s%s" % (f(n * amp), f(math.sqrt(n)), "" if unit == "samples" else "\n(counted now in one whole sweep's noise)"))

    def profile(n):
        if not n:
            grey.set_data([], []), orange.set_data([], [])
            for t_ in (lab_o, lab_g, readout, *marks):
                t_.set_text("")
            title_c.set_text("Echoes by distance: when the first sweep is added up")
            return
        co = 10 * np.log10(np.abs(coh[n - 1] / n) ** 2 + 1e-9)
        grey.set_data(dist, 10 * np.log10(pw[n - 1] / n))
        orange.set_data(dist, co)
        title_c.set_text("Echoes by distance: %d %s" % (n, "sweep" if n == 1 else "sweeps added, and divided by their number"))
        lab_o.set_text("added in step" if n > 1 else "")
        lab_g.set_text("powers averaged, the phase thrown away" if n > 1 else "")
        marks[0].set_text("corner, 30 cm"), marks[0].set_y(per + 10 * math.log10(ns) + 3)
        marks[1].set_text("the ball" if 10 * math.log10(n) + small + 10 * math.log10(ns) > 3 else ""), marks[1].set_y(small + 10 * math.log10(ns) + 2)
        over = small + 10 * math.log10(ns) + 10 * math.log10(n)
        readout.set_text("the ball's echo%s:\n%.0f dB %s the noise" % ("" if n == 1 else ", in step", abs(over), "over" if over > 0 else "under"))

    def shot(text):
        state.set_text(text)
        out.append(D.shot(fig))

    n1, n2, n3, n4 = 18, 44, 14, 78
    n5 = frames - n1 - n2 - n3 - n4
    profile(0)
    for _ in range(n1):
        walk(walk1, 1, a1, "samples")
        shot("1  A metal ball of 4 cm, alone, 1 km away. In each sample of a sweep its echo is %.0f dB under the noise: an arrow 600 times shorter." % -small)
    for k in range(n2):
        n = max(1, int(round(ns ** ((k + 1) / n2))))
        walk(walk1, n, a1, "samples")
        shot("2  Add them, each turned back by the tone's phase for that distance. The echo's %d arrows lie in a row, the noise's point anywhere." % ns)
    profile(1)
    for _ in range(n3):
        walk(walk1, ns, a1, "samples")
        shot("3  After a whole sweep a 30 cm reflector stands out already. The ball is still %.0f dB under the noise." % -(small + 10 * math.log10(ns)))
    for k in range(n4):
        n = max(1, int(round(m ** (k / (n4 - 1)))))
        walk(walk2, n, A, "sweeps")
        profile(n)
        shot("4  From here one arrow is a whole sweep, turned back for its place on the track. The echo grows as N, the noise as \u221aN.")
    for _ in range(n5):
        shot("5  After %d sweeps it stands %.0f dB over the noise. Averaged as powers it is %.1f %% on a floor that scatters by %.1f %%: lost." % (
            m, small + 10 * math.log10(m * ns), 100 * A * A, 100 / math.sqrt(m)))
    plt.close(fig)
    D.gif("sum", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return out


def streak(frames=300):
    """A stranger in the band: the sweep crosses a Wi-Fi channel, the short streak spreads over every distance, the next sweep gives it away, and the hole must be filled, not left. One sweep of this radar with four
    made-up echoes, the receiver's own noise and a transmitter of -68 dBm at the jack; everything after that is computed. processing/interference.py does it with a whole flight."""
    rng = np.random.default_rng(11)
    fs, n, T = 10e6 / 3, 3333, R.T
    B, lo = R.BW, 5655.0
    t = np.arange(n) / fs
    per_m = 2 * (R.BW / R.T) / 299792458.0                                  # Hz of pitch for each metre
    noise_db = lambda x: 10 * np.log10(np.maximum(x, 1e-9))             # noqa: E731
    w = np.hanning(n)
    gain = np.sum(w) ** 2 / np.sum(w ** 2)                              # what a tone wins over noise in one sweep
    tone = lambda r, db, ph: math.sqrt(10 ** (db / 10) / gain) * np.exp(1j * (2 * math.pi * (per_m * r - 5e5) * t + ph))      # noqa: E731  db: over the noise, after the sweep is sorted by distance
    BIG, WEAK = 300.0, (288.0, 311.0, 322.0)
    ground = tone(BIG, 52, 0.4) + sum(tone(r, 15, 2.1 * i) for i, r in enumerate(WEAK))
    again = tone(BIG, 52, 0.55) + sum(tone(r, 15, 2.1 * i + 0.15) for i, r in enumerate(WEAK))              # a centimetre further on
    cn = lambda: (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / math.sqrt(2)                      # noqa: E731
    f0, f1 = 5745.0, 5765.0
    t0, t1 = (f0 - lo) / (B / 1e6) * T, (f1 - lo) / (B / 1e6) * T
    hit = (t >= t0) & (t < t1)
    full = -174 + 2.9 + 10 * math.log10(B)                              # dBm: the noise of the whole swept band
    burst = np.where(hit, cn(), 0) * math.sqrt(10 ** ((-68.0 - full) / 10) * (B / 20e6))                    # in a channel's width the whole power, against the noise there
    one, two = ground + cn(), again + cn()
    dist = np.arange(276.0, 334.0, 0.1)
    steer = np.exp(-2j * math.pi * np.outer(per_m * dist - 5e5, t))
    sort = lambda x: noise_db(np.abs(steer @ (x * w)) ** 2 / np.sum(w ** 2))                                # noqa: E731
    fill = np.where(hit, two * np.exp(-0.15j), one + burst)             # what the next sweep says, turned by the centimetre
    curves = dict(clean=sort(one), hit=sort(one + burst), hole=sort(np.where(hit, 0, one + burst)), filled=sort(fill))
    top = np.abs(one + burst).max()

    fig = plt.figure(figsize=(12.8, 7.2), dpi=D.DPI)
    G.head(fig, "A stranger in the band is a short streak in the sweep", "Wi-Fi shares this band, and no filter can part them. But it stands still while the sweep runs past.", x=0.03,
           foot="one sweep of this radar, computed; the echoes and the transmitter (\u221268 dBm at the antenna's jack) are made up; the tones are drawn 500 kHz lower than they are")
    state = fig.text(0.03, 0.852, "", fontsize=12.5, weight="semibold", color=ECHO, va="center")
    ms = 1e6
    a = fig.add_axes((0.075, 0.565, 0.40, 0.215))
    a.set(xlim=(0, 1000), ylim=(lo, lo + B / 1e6))
    a.set_yticks([5700, 5800, 5900]), a.set_xticklabels([]), a.set_ylabel("in the air, MHz")
    a.axhspan(f0, f1, color=LEAK, alpha=0.25, lw=0), a.text(985, 5733, "a Wi-Fi channel, 20 MHz wide", color=LEAK, fontsize=11, weight="semibold", ha="right", va="center")
    a.plot([0, 1000], [lo, lo + B / 1e6], color=SWEEP, lw=1.2, alpha=0.3)
    line, = a.plot([], [], color=SWEEP, lw=3.2)
    ball, = a.plot([], [], "o", ms=10, color=SWEEP, mec="white", mew=1.4, zorder=5)
    a.text(20, 5897, "the sweep", color=SWEEP, fontsize=11, weight="semibold", va="center")
    rows = []
    for y, name in ((0.355, "this sweep"), (0.145, "the next one")):
        b = fig.add_axes((0.075, y, 0.40, 0.155))
        b.set(xlim=(0, 1000), ylim=(-top, top)), b.set_yticks([]), b.spines["left"].set_visible(False)
        b.axhline(0, color=LINE_, lw=0.8, zorder=0)
        c, = b.plot([], [], color=TONE, lw=0.5)
        h, = b.plot([], [], color=LEAK, lw=0.5)
        rows.append((b, c, h, b.set_title(name, fontsize=11.5, weight="semibold", color=INK, pad=3)))
    rows[0][0].set_xticklabels([]), rows[1][0].set_xlabel("time in the sweep, \u00b5s", labelpad=2)
    d = fig.add_axes((0.56, 0.145, 0.415, 0.61))
    d.set(xlim=(dist[0], dist[-1]), ylim=(-8, 62), xlabel="distance, m", ylabel="echo power, dB over the receiver's noise")
    d.grid(axis="y")
    d.set_title("The same sweep, sorted by distance", fontsize=12.5, weight="semibold", color=INK, pad=8)
    ref, = d.plot([], [], color="#adb5bd", lw=1.3)
    now, = d.plot([], [], color=ECHO, lw=2.0)
    marks = [d.annotate("a weak echo" if i == 1 else "", (r, 17), (r, 33), fontsize=11.5, color=INK, ha="center", va="bottom", arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.4)) for i, r in enumerate(WEAK)]
    marks.append(d.text(BIG + 1.5, 53, "a barn", fontsize=11.5, color=INK, ha="left", va="center"))
    key = d.text(0.985, 0.975, "", transform=d.transAxes, fontsize=11.5, color=SOFT, ha="right", va="top")
    out = []

    def draw(row, x, upto=1.0, marked=True):
        """x: the sweep's samples (their I); in the stranger's colour where it was hit."""
        k = t <= upto * T
        y = x.real
        row[1].set_data(ms * t[k], np.where(hit & marked, np.nan, y)[k]), row[2].set_data(ms * t[k], np.where(hit & marked, y, np.nan)[k])

    def show(words, m=1):
        state.set_text(words)
        for _ in range(m):
            out.append(D.shot(fig))

    for m in marks:
        m.set_visible(False)
    s1 = "1  The sweep climbs through the band. The Wi-Fi stays where it is, and is heard only while the sweep crosses it: %.0f \u00b5s." % (ms * (t1 - t0))
    for u in np.linspace(0, 1, 84):
        line.set_data([0, 1000 * u], [lo, lo + u * B / 1e6]), ball.set_data([1000 * u], [lo + u * B / 1e6])
        draw(rows[0], one + burst, u)
        show(s1)
    ref.set_data(dist, curves["clean"]), key.set_text("grey: nobody there")
    for m in marks:
        m.set_visible(True)
    show("2  Sorted by distance, nobody there: a barn, and three weak echoes over the noise.", 34)
    for q in np.linspace(0, 1, 16):
        now.set_data(dist, noise_db((1 - q) * 10 ** (curves["clean"] / 10) + q * 10 ** (curves["hit"] / 10)))
        show("3  With the streak: it is no echo, so it has no distance, and lies over all of them alike. The weak echoes have drowned.")
    show("3  With the streak: it is no echo, so it has no distance, and lies over all of them alike. The weak echoes have drowned.", 34)
    for u in np.linspace(0.05, 1, 14):
        draw(rows[1], two, u, False)
        show("4  The next sweep, a millisecond later: the ground says nearly the same, the stranger does not. So the streak gives itself away.")
    show("4  The next sweep, a millisecond later: the ground says nearly the same, the stranger does not. So the streak gives itself away.", 40)
    for q in np.linspace(0, 1, 12):
        draw(rows[0], np.where(hit, (1 - q) * (one + burst), one + burst))
        now.set_data(dist, noise_db((1 - q) * 10 ** (curves["hit"] / 10) + q * 10 ** (curves["hole"] / 10)))
        show("5  Cut it out? A sweep with a hole in it smears the barn over everything beside it. That is no better.")
    show("5  Cut it out? A sweep with a hole in it smears the barn over everything beside it. That is no better.", 36)
    for q in np.linspace(0, 1, 16):
        draw(rows[0], np.where(hit & (t < t0 + q * (t1 - t0)), fill, np.where(hit, 0, one)), 1.0, False)
        now.set_data(dist, noise_db((1 - q) * 10 ** (curves["hole"] / 10) + q * 10 ** (curves["filled"] / 10)))
        show("6  Fill the hole with what the ground says in the sweeps beside it: the weak echoes are back.")
    show("6  Fill the hole with what the ground says in the sweeps beside it: the weak echoes are back.", 30)
    plt.close(fig)
    D.gif("streak", out, fps=12, colours=64, dither="none", hold=36, folder=OUT)
    return {k: float(np.median(v)) for k, v in curves.items()}


ALL = dict(whole=whole, air=air, first=first, mixer=mixer, delay=delay, arrow=arrow, wander=wander, lock=lock, bits=bits, packet=packet, fold=fold, chord=chord, sum=add_up, streak=streak)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
