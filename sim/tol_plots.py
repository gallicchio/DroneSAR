"""The pictures of sim/tolerance.py (--plot): docs/images/tol_loop.png, tol_levels.png, tol_first_board.png. COMPUTED, NOT MEASURED.

The colours, the letters and the rcParams are tutorial/draw.py's, copied: importing that file would also load numba and the tutorial's
radar. What goes out is blue and what comes back is orange there; here blue is the lot of boards drawn and orange the worst corner.
"""
import logging
import os

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)    # the second family has no medium weight, and says so for every sign it lends
import matplotlib.font_manager as fm                    # noqa: E402
import matplotlib.pyplot as plt                         # noqa: E402
import numpy as np                                      # noqa: E402

INK, SOFT, LINE, PAGE = "#191919", "#666666", "#e7e7e7", "#ffffff"
BLUE, ORANGE, AQUA, RED, VIOLET = "#257de0", "#f47230", "#00b894", "#ec4647", "#6a4ce2"
for _f in ("Regular", "Medium", "SemiBold", "Italic"):
    _p = "/usr/share/fonts/opentype/inter/Inter-%s.otf" % _f
    if os.path.exists(_p):
        fm.fontManager.addfont(_p)
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "axes.edgecolor": "#bdbdbd", "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.linewidth": 0.8, "axes.titlesize": 13, "axes.titleweight": "medium", "axes.titlelocation": "left", "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": LINE, "grid.linewidth": 0.8, "lines.linewidth": 2, "lines.solid_capstyle": "round", "figure.facecolor": PAGE, "axes.facecolor": PAGE, "savefig.facecolor": PAGE,
    "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False, "mathtext.fontset": "cm"})
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "images")
DPI = 200


def _hist(ax, x, lo, hi, bins=44, colour=BLUE, alpha=0.85):
    n, edges = np.histogram(np.clip(x, lo, hi), bins=bins, range=(lo, hi))
    ax.bar(edges[:-1], 100.0 * n / len(x), width=np.diff(edges), align="edge", color=colour, alpha=alpha, linewidth=0)
    ax.set_xlim(lo, hi)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    return 100.0 * n.max() / len(x)


def _forbid(ax, a, b, text, top, side="left"):
    ax.axvspan(a, b, color=RED, alpha=0.10, linewidth=0)
    edge = b if side == "left" else a
    ax.axvline(edge, color=RED, linewidth=1.4)
    ax.text(edge, top * 1.24, text, color=RED, ha="left" if side == "left" else "right", va="bottom", fontsize=11.5)


def _mark(ax, x, top, text, colour, level, ha="center"):
    ax.plot([x, x], [0, top * level], color=colour, linewidth=1.6)
    ax.plot([x], [top * level], marker="o", color=colour, markersize=5)
    ax.text(x, top * (level + 0.04), text, color=colour, ha=ha, va="bottom", fontsize=11)


def loop(got, n):
    mc, typ, runs, corners = got["mc"], got["typ"], got["runs"], got["corners"]
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.6))
    fig.subplots_adjust(left=0.03, right=0.985, top=0.73, bottom=0.14, wspace=0.10)
    fig.text(0.03, 0.94, "The sweeping loop on %d boards, each part anywhere in its range" % n, fontsize=17, fontweight="medium", ha="left")
    fig.text(0.03, 0.875, "pump current and oscillator slope \u00b120 %, oscillator \u00b1100 MHz off its curve, \u221240 to +85 \u00b0C, resistors 1 %, capacitors 5 %."
             "  Computed, not measured.", fontsize=11.5, color=SOFT, ha="left")
    # phase margin
    ax = axes[0]
    pm = np.array([m["pm"] for m in mc])
    top = _hist(ax, pm, 40, 80)
    _forbid(ax, 40, 45, " 45\u00b0: our limit", top)
    worst = min(c["pm"] for c in corners)
    _mark(ax, typ["pm"], top, "typical %.0f\u00b0" % typ["pm"], INK, 1.0)
    _mark(ax, worst, top, "worst of 512\ncorners %.0f\u00b0" % worst, ORANGE, 0.55)
    ax.set_title("Phase margin", pad=10)
    ax.set_xlabel("degrees")
    # settling
    ax = axes[1]
    st = np.array([m["settle"] for m in mc]) * 1e6
    top = _hist(ax, st, 0, 24)
    _forbid(ax, 20, 24, "the first 20 \u00b5s are dropped ", top, side="right")
    w = max(max(r["settle"] for r in runs), max(c["settle"] for c in corners)) * 1e6
    _mark(ax, runs[0]["settle"] * 1e6, top, "typical %.1f \u00b5s" % (runs[0]["settle"] * 1e6), INK, 1.0, ha="right")
    _mark(ax, w, top, "worst corner\n%.1f \u00b5s" % w, ORANGE, 0.55, ha="left")
    ax.set_title("Settled to 10 kHz after the sweep starts", pad=10)
    ax.set_xlabel("microseconds")
    # the way back
    ax = axes[2]
    low = np.array([m["low"] for m in mc]) / 1e6
    top = _hist(ax, low, 5647, 5655)
    _forbid(ax, 5647, 5650, " band edge, 5650 MHz", top)
    w = min(min(r["low"] for r in runs), min(c["low"] for c in corners)) / 1e6
    _mark(ax, runs[0]["low"] / 1e6, top, "typical %.1f" % (runs[0]["low"] / 1e6), INK, 1.0)
    _mark(ax, w, top, "slowest loop \n%.1f " % w, ORANGE, 0.55, ha="right")
    ax.set_title("Lowest frequency on the way back", pad=10)
    ax.set_xlabel("MHz (the sweep starts at 5655)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.0f"))
    for ax in axes:
        ax.set_ylim(0, ax.dataLim.y1 * 1.40)
    out = os.path.join(OUT, "tol_loop.png")
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out


def levels(got, ev, f_mid):
    """The level at every stage: typical, 90 of 100 boards, and both corners. ev(board, f, temp) is tolerance.lv_eval."""
    typ = ev(got["typ"], f_mid, 25.0)
    lo, hi = got["c_lo"], got["c_hi"]
    mc = [m["e"][1] for m in got["mc"]] + [m["e"][0] for m in got["mc"]]
    main = [("vco", "oscillator"), ("pad", "6 dB\npad"), ("buf", "buffer"), ("line", "band-pass\nfilter"), ("split", "splitter"), ("tx_pad", "8 dB\npad"),
            ("pa_in", "attenuator\nat 4 dB"), ("pa", "power\namplifier"), ("lpf", "low-pass\nfilter"), ("sw", "H/V\nswitch"), ("jack", "antenna\njack")]
    fig = plt.figure(figsize=(13.2, 6.4))
    ax = fig.add_axes([0.055, 0.13, 0.665, 0.66])
    bx = fig.add_axes([0.775, 0.13, 0.215, 0.66])
    fig.text(0.055, 0.945, "Signal level from the oscillator to the antenna, and what the data sheets allow it to be", fontsize=17, fontweight="medium", ha="left")
    fig.text(0.055, 0.893, "line: typical parts.   dark band: 90 of 100 boards.   light band: every part at its least and hot, to every part at its most and cold.   Computed, not measured.",
             fontsize=11.5, color=SOFT, ha="left")
    x = np.arange(len(main))
    keys = [k for k, _ in main]
    t = [typ[k] for k in keys]
    a, b = [lo[k] for k in keys], [hi[k] for k in keys]
    p5, p95 = [np.percentile([m[k] for m in mc], 5) for k in keys], [np.percentile([m[k] for m in mc], 95) for k in keys]
    ax.fill_between(x, a, b, color=BLUE, alpha=0.13, linewidth=0)
    ax.fill_between(x, p5, p95, color=BLUE, alpha=0.32, linewidth=0)
    ax.plot(x, t, color=BLUE, marker="o", markersize=5)
    ax.plot([5.72, 6.28], [5, 5], color=RED, linewidth=2.2, solid_capstyle="butt")
    ax.text(6.2, 6.3, "the amplifier's input:\n+5 dBm at most", color=RED, ha="right", va="bottom", fontsize=11)
    for v, text in ((24, "250 mW, the most the plan uses"), (20, "100 mW, the budget")):
        ax.plot([10.12, 10.42], [v, v], color=INK, linewidth=1.3)
        ax.text(10.5, v, text.split(",")[0], color=INK, ha="left", va="center", fontsize=11)
    ax.text(2.0, b[2] + 1.4, "the buffer saturates,\nwhich steadies the top", color=BLUE, ha="center", va="bottom", fontsize=11)
    ax.text(7.0, b[7] + 1.4, "gain 29.5 to 36 dB,\n\u00b12 dB with temperature", color=BLUE, ha="center", va="bottom", fontsize=11)
    ax.text(8.7, min(a[7:]) - 1.6, "%.0f to %.0f dBm at one setting: each board's\nsetting comes from its own measurement" % (a[10], b[10]), color=BLUE, ha="center", va="top", fontsize=11)
    ax.text(3.3, a[4] - 4.2, "taps to the synthesizer and\nto the mixers: at the right", color=SOFT, ha="center", va="top", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels([n for _, n in main], color=INK, fontsize=11)
    ax.set_xlim(-0.4, 11.35)
    ax.set_ylim(-18, 46)
    ax.set_yticks(range(-10, 41, 10))
    ax.set_ylabel("dBm")
    ax.grid(axis="y")
    ax.set_axisbelow(True)
    ax.set_title("The transmit path", pad=10)
    # the two taps: what each gets against what it asks
    bx.set_title("The two taps", pad=10)
    for xc, key, win, colour, name in ((0.0, "fin", (-5, 5), VIOLET, "the synthesizer's\nown input"), (1.0, "lo", (-6, 6), ORANGE, "each mixer's\noscillator input")):
        v = [m[key] for m in mc]
        bx.bar([xc], [hi[key] - lo[key]], bottom=[lo[key]], width=0.34, color=colour, alpha=0.16, linewidth=0)
        bx.bar([xc], [np.percentile(v, 95) - np.percentile(v, 5)], bottom=[np.percentile(v, 5)], width=0.34, color=colour, alpha=0.40, linewidth=0)
        bx.plot([xc - 0.17, xc + 0.17], [typ[key], typ[key]], color=colour, linewidth=2.6, solid_capstyle="butt")
        xb = xc - 0.33
        bx.plot([xb, xb], list(win), color=INK, linewidth=1.6)
        for w in win:
            bx.plot([xb, xb + 0.07], [w, w], color=INK, linewidth=1.6)
        bx.text(xb, win[1] + 0.35, ("asks %+d to %+d" % win).replace("-", "\u2212"), color=INK, ha="center", va="bottom", fontsize=10.5)
        bx.text(xc + 0.2, lo[key], ("%+.1f" % lo[key]).replace("-", "\u2212"), color=colour, ha="left", va="center", fontsize=11)
        bx.text(xc + 0.2, hi[key], ("%+.1f" % hi[key]).replace("-", "\u2212"), color=colour, ha="left", va="center", fontsize=11)
        bx.text(xc + 0.2, typ[key], ("%+.1f" % typ[key]).replace("-", "\u2212"), color=colour, ha="left", va="center", fontsize=11, fontweight="medium")
    bx.set_xticks([0.0, 1.0])
    bx.set_xticklabels(["the synthesizer's\nown input", "each mixer's\noscillator input"], color=INK, fontsize=11)
    bx.set_xlim(-0.75, 1.55)
    bx.set_ylim(-11, 9)
    bx.set_yticks(range(-10, 9, 5))
    bx.set_ylabel("dBm")
    bx.grid(axis="y")
    bx.set_axisbelow(True)
    out = os.path.join(OUT, "tol_levels.png")
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out


def first_board(got, leaky, budget):
    """What 2000 first boards send and how well they hear. leaky: each board's noise figure beside its transmitter (dB)."""
    mc = got["mc"]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    fig.subplots_adjust(left=0.03, right=0.985, top=0.74, bottom=0.14, wspace=0.08)
    fig.text(0.03, 0.94, "What the first board may be: %d boards drawn from the data sheets' limits" % len(mc), fontsize=17, fontweight="medium", ha="left")
    fig.text(0.03, 0.88, "every gain, loss and noise figure between its least and its most, \u221240 to +85 \u00b0C, at 5920 MHz, where the chain is weakest."
             "   Computed, not measured.", fontsize=11.5, color=SOFT, ha="left")
    ax = axes[0]
    p = np.array([m["e"][1]["jack"] for m in mc])
    top = _hist(ax, p, 8, 35, bins=54)
    ax.axvline(20.0, color=INK, linewidth=1.3, linestyle=(0, (4, 3)))
    ax.text(19.7, top * 1.30, "100 mW:\nthe budget", color=INK, ha="right", va="top", fontsize=11)
    ax.axvline(24.0, color=INK, linewidth=1.3, linestyle=(0, (4, 3)))
    ax.text(24.3, top * 1.30, "250 mW: the most\nthe plan uses", color=INK, ha="left", va="top", fontsize=11)
    ax.axvline(33.0, color=RED, linewidth=1.4)
    ax.axvspan(33.0, 35.0, color=RED, alpha=0.10, linewidth=0)
    ax.text(32.7, top * 0.78, "2 W: the\nswitch's limit", color=RED, ha="right", va="top", fontsize=11)
    t = got["t_hi"]["jack"]
    ax.plot([t, t], [0, top * 1.0], color=INK, linewidth=1.6)
    ax.text(t - 0.25, top * 1.03, "typical", color=INK, ha="right", va="bottom", fontsize=11)
    ax.text(13.6, top * 0.56, "90 of 100 boards:\n%.0f to %.0f dBm" % (np.percentile(p, 5), np.percentile(p, 95)), color=BLUE, ha="center", va="center", fontsize=11.5)
    ax.annotate("", xy=(got["c_lo"]["jack"], top * 0.16), xytext=(got["c_hi"]["jack"], top * 0.16), arrowprops=dict(arrowstyle="<->", color=ORANGE, linewidth=1.6))
    ax.text(got["c_lo"]["jack"] + 0.2, top * 0.20, "every part at\nits least, hot", color=ORANGE, ha="left", va="bottom", fontsize=11)
    ax.text(got["c_hi"]["jack"] - 0.3, top * 0.20, "at its most,\ncold", color=ORANGE, ha="right", va="bottom", fontsize=11)
    ax.set_title("Power at the antenna jack with the attenuator at one setting (4 dB)", pad=10)
    ax.set_xlabel("dBm")
    ax.set_ylim(0, top * 1.34)
    ax = axes[1]
    quiet = np.array([max(m["e"][1]["nf"], m["e2"][1]["nf"]) for m in mc])
    leaky = np.array(leaky)
    top = _hist(ax, quiet, 2, 11, bins=54, colour=BLUE, alpha=0.85)
    top2 = _hist(ax, leaky, 2, 11, bins=54, colour=ORANGE, alpha=0.70)
    ax.text(np.percentile(quiet, 40), top * 1.04, "transmitter off", color=BLUE, ha="center", va="bottom", fontsize=11.5)
    ax.text(np.percentile(leaky, 97) + 0.25, top2 * 0.55, "beside 250 mW of its own\ntransmitter, with the antennas\n50 dB apart", color=ORANGE, ha="left", va="center", fontsize=11.5)
    ax.axvline(budget, color=INK, linewidth=1.3, linestyle=(0, (4, 3)))
    ax.text(budget + 0.15, max(top, top2) * 1.16, "%.1f dB: what the budget\ntakes at 250 mW" % budget, color=INK, ha="left", va="top", fontsize=11)
    ax.plot([got["c_lo"]["nf"]], [max(top, top2) * 0.035], marker="v", color=BLUE, markersize=8)
    ax.text(got["c_lo"]["nf"], max(top, top2) * 0.09, "every part at its worst, hot:\n%.1f dB, transmitter off" % got["c_lo"]["nf"], color=BLUE, ha="center", va="bottom", fontsize=11)
    ax.set_title("Receiver noise figure (the worse of a board's two receivers)", pad=10)
    ax.set_xlabel("dB")
    ax.set_ylim(0, max(top, top2) * 1.20)
    out = os.path.join(OUT, "tol_first_board.png")
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out
