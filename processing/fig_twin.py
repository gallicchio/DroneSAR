#!/usr/bin/env python3
"""The talk's picture of the chain: the farm focused from ideal samples, the farm focused from what the modelled circuit records, and one frequency axis with
everything on it. SIMULATED; the picture says so.

    python3 processing/fig_twin.py            -> docs/images/twin.png (16:9, 3200 x 1800). It takes compare.py's images from processing/build, or makes them (5 min)
    python3 processing/fig_twin.py cases      -> docs/images/twin_cases.png: the eight cases side by side (needs all of compare.py's, 25 min)

Colours and letters are the tutorials' (tutorial/draw.py): green are the echoes once a mixer has made tones of them, magenta is the leakage.
"""
import math
import os
import sys

import numpy as np

import chain as CH
import compare as CP
import reader as RD
import twin as TW

import draw as DR                                       # noqa: E402  the tutorial's colours and letters
import radar as R                                       # noqa: E402
from draw import AQUA as TONE, GREEN, INK, SOFT, plt    # noqa: E402  after the mixer an echo is a tone: green, as in the second tutorial

LEAK_ = "#d6336c"                                       # the transmitter heard directly: as in the tutorials' pictures
from fig_phase import db as grey                        # noqa: E402  the tutorial's own grey scale ...
from fig_phase import level                             # noqa: E402  ... and its patch of open grass

OUT = os.path.join(CH.ROOT, "docs", "images")
FULL = 2.0 ** (CH.ADC_BITS - 1)                         # steps: a tone that just fills the converter
MINUS = "\u2212"
LO, HI = -24, 17                                        # dB about the grass: the tutorial's grey scale for the farm (fig_pol.py)


def spectra(case, sent="V", rx=1, n=24):
    """One sweep at a converter, taken apart: the echoes, the leakage, the noise. Each as power in one range cell (one bin of the sweep's transform, Hann window over
    the 980 us with the flag up), in dB under a tone that just fills the converter; averaged over n sweeps along the track. -> f in Hz, dict."""
    e = TW.ideal(case.r0, case.length, quiet=not case.echoes)
    g = TW.prepare(case, e)
    k0, k1 = int(round(CH.T_LEAD * CH.FS)), int(round((CH.T_LEAD + CH.T_LINEAR) * CH.FS))
    w = np.hanning(k1 - k0)
    out = dict(echo=0.0, leak=0.0, noise=0.0)
    sweeps = np.linspace(0, 2 * len(e["xh"]) - 2, n).astype(int) // 2 * 2 + (sent == "V")
    for s in sweeps:
        rng = np.random.default_rng([case.seed, s])
        for part in out:
            y = TW.analog(g, s, rng, (part,))[rx][k0:k1]
            if part == "noise":
                y = y - g["offset"][rx]                  # the converter's own offset stands at zero frequency, off this axis's left end
            out[part] = out[part] + np.abs(np.fft.fft(y * w) / w.sum()) ** 2 / n / FULL ** 2
    f = np.fft.fftfreq(k1 - k0, 1 / CH.FS)
    half = slice(1, (k1 - k0) // 2)
    return f[half], {k: v[half] for k, v in out.items()}, (k1 - k0) / CH.FS


def thin(f, p, per_decade=90, first=40):
    """A noisy line made drawable on a logarithmic axis: every bin up to `first`, then averages over bands of equal width in the logarithm."""
    edges = np.unique(np.round(np.geomspace(first, len(f), int(per_decade * math.log10(len(f) / first)))).astype(int))
    ff = np.concatenate([f[:first], [np.exp(np.mean(np.log(f[a:b]))) for a, b in zip(edges[:-1], edges[1:])]])
    pp = np.concatenate([p[:first], [np.mean(p[a:b]) for a, b in zip(edges[:-1], edges[1:])]])
    return ff, pp


def lines(case, sent="V", rx=1, t_win=980e-6):
    """The same from the chain's numbers alone, without random numbers: what each kind of noise is in one range cell, by frequency. dB under full scale."""
    f = np.geomspace(300.0, CH.FS / 2, 600)
    g2 = np.abs(CH.A_MIX * CH.h_if(f) * CH.h_digitizer(f) / CH.LSB) ** 2              # steps^2 for a watt at the jack
    bw = 1.5 / t_win                                                                # Hz of noise in one cell under a Hann window
    rx_noise = (CH.KT * 10 ** (case.nf(sent, rx) / 10) + (CH.E_AMP / CH.A_MIX) ** 2) * g2 * bw
    conv = (2 * (CH.ADC_NOISE ** 2 + 1 / 12) / CH.FS + CH.E_DRIVER ** 2 / CH.LSB ** 2) * bw + 0 * f
    leak = 1e-3 * 10 ** (case.leak_dbm(sent, rx) / 10)
    skirt = leak * CH.leak_noise(f, case.tau) * g2 * bw
    d = lambda v: 10 * np.log10(v / FULL ** 2)                                      # noqa: E731
    f1 = CH.PLAN.slope * case.tau
    return dict(f=f, gain=10 * np.log10(g2 / g2[np.argmin(abs(f - 1e6))]), receiver=d(rx_noise), converter=d(conv), skirt=d(skirt), f_leak=f1,
                leak_in=float(d(leak * g2[np.argmin(abs(f - 1e6))])), leak_out=float(d(leak * np.abs(CH.A_MIX * CH.h_if(f1) * CH.h_digitizer(f1) / CH.LSB) ** 2)))


def farm_panel(ax, img, x, y, across, r0, ref, title, size, note=None, note_size=14, lo=LO):
    far = np.sqrt((across + y) ** 2 + R.H ** 2) / r0                                  # an echo's field falls as the square of the distance: taken out, as the tutorial does
    ax.imshow(grey(img * far[:, None] ** 2, ref, lo, HI)[0], origin="lower", extent=(x[0], x[-1], y[0], y[-1]), cmap="gray", vmin=0, vmax=1, interpolation="lanczos")
    t = ax.set_title(title, fontsize=size, pad=9)
    fig = ax.figure
    fig.canvas.draw()
    while t.get_window_extent().width > ax.get_window_extent().width and size > 10:  # a title no wider than its picture
        size -= 0.5
        t.set_fontsize(size)
    ax.set_xticks([]), ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    if note:
        n = ax.text(0.022, 0.03, note, transform=ax.transAxes, color="white", fontsize=note_size, ha="left", va="bottom", linespacing=1.25,
                    bbox=dict(facecolor="black", alpha=0.62, lw=0, boxstyle="square,pad=0.35"))
        while n.get_window_extent().width > 0.93 * ax.get_window_extent().width and note_size > 9:
            note_size -= 0.5
            n.set_fontsize(note_size)


def main_figure(name="twin", ch="VV"):
    i = CP.NAMES.index(ch)
    idl, tw = CP.ideal_images(300.0), CP.twin_images(300.0, 20.0, 57.0)
    row = CP.measure(300.0, 20.0, 57.0)["channels"][ch]
    x, y = idl["x"], idl["y"]
    across = TW.scene_y(300.0)
    far = np.sqrt((across + y) ** 2 + R.H ** 2) / 300.0
    ref = level(idl["clean"][i] * far[:, None] ** 2, x, y)
    case = TW.Case(300.0, 20.0)
    f, sp, t_win = spectra(case)
    f2, sp2, _ = spectra(TW.Case(1000.0, 20.0))
    ln = lines(case, t_win=t_win)
    hard = lines(TW.Case(300.0, 24.0, 45.0), t_win=t_win)

    W, H = 16.0, 9.0
    big, mid, small = 21, 17, 15
    fig = plt.figure(figsize=(W, H), dpi=200)
    box = lambda x0, y0, w, h: fig.add_axes([x0 / W, y0 / H, w / W, h / H])           # noqa: E731  inches
    wi = 4.20
    hi = wi * (y[-1] - y[0]) / (x[-1] - x[0])
    a, b = box(0.22, 0.30 + hi + 0.72, wi, hi), box(0.22, 0.30, wi, hi)
    c = box(5.92, 1.22, 9.66, 5.72)
    farm_panel(a, idl["clean"][i], x, y, across, 300.0, ref, "From ideal samples", big, "no leakage, no noise, no filters, no rounding")
    farm_panel(b, tw["img"][i], x, y, across, 300.0, ref, "From what the modelled circuit records", big,
               ("leakage, noise, filters, 14 bits, the FPGA, packets:\nbrightest echo %+.1f dB, noise %.0f dB under the grass" % (
                   row["twin"]["corner"] - row["ideal"]["corner"], row["twin"]["grass"] - row["twin"]["floor"])).replace("-", MINUS))

    fig.text(0.22 / W, 8.62 / H, "The circuit as designed takes almost nothing from the picture", fontsize=25, fontweight="semibold", va="center")
    fig.text(0.22 / W, 8.17 / H, "The first tutorial's farm through a model of every stage. V sent and V received: the wire fence and the barn's wall are weak in V, above as well as below.", fontsize=small, color=SOFT, va="center")

    # ---- the frequency axis
    y0, y1 = -152, 24
    c.set_xscale("log")
    c.set(xlim=(300, CH.FS / 2), ylim=(y0, y1))
    c.axhspan(0, y1, color="#f6dcd8", lw=0)
    band = (CH.F_NCO - 1.45e6, CH.F_NCO + 1.45e6)
    c.axvspan(*band, ymax=(0 - y0) / (y1 - y0), color="#eef6f1", lw=0)
    c.axhline(0, color=INK, lw=1.6)
    c.text(2.25e7, 16.5, "over the converter's range", ha="right", va="center", fontsize=mid, color="#a23b33")
    c.text(2.25e7, 6.0, "full scale, 14 bits", ha="right", va="center", fontsize=mid, color=INK)
    c.text(math.sqrt(band[0] * band[1]), -27, "the FPGA keeps\n%.2f to %.1f MHz" % (band[0] / 1e6, band[1] / 1e6), ha="center", va="center", fontsize=mid, color=GREEN, linespacing=1.2)
    # the baseband's gain, drawn from the full-scale line down
    c.plot(ln["f"], ln["gain"], color=INK, lw=2.8)
    c.text(1.25e4, -50, "gain after the mixer:\nhigh-pass twice, at 90 kHz", fontsize=mid, color=INK, ha="left", va="center", linespacing=1.2)
    # noise
    fn, pn = thin(f, 10 * np.log10(sp["noise"] + sp["leak"]))
    keep = fn > 3.5e3
    c.plot(fn[keep], pn[keep], color="#8f8f8f", lw=1.8)
    c.plot(ln["f"], ln["converter"], color=SOFT, lw=2.0, ls=(0, (1, 2.2)))
    c.text(3.4e2, ln["converter"][0] - 2.5, "the converter's own noise", fontsize=mid, color=SOFT, va="top")
    c.text(4.1e5, -99.5, "the receiver's noise", fontsize=mid, color=SOFT, ha="right", va="center")
    # echoes
    for ff, s, label, r, kw in ((f, sp, "the farm\nat 300 m", 300.0, dict(x=4.35e5, y=-70, ha="right")), (f2, sp2, "the same farm\nat 1 km", 1000.0, dict(x=2.0e6, y=-87, ha="left"))):
        pe = 10 * np.log10(s["echo"])
        k = np.flatnonzero((ff > CH.beat(r - 60.0)) & (ff < CH.beat(r + 60.0)) & (pe > pe.max() - 40))   # the farm's own distances; beside them lies only the synthesizer's noise on these echoes
        fe, pe = ff[k[0]:k[-1] + 1], pe[k[0]:k[-1] + 1]
        c.fill_between(fe, y0, pe, color=TONE, alpha=0.22, lw=0)
        c.plot(np.r_[fe[0], fe, fe[-1]], np.r_[y0, pe, y0], color=TONE, lw=1.6)
        c.text(s=label, color=TONE, fontsize=mid, va="center", fontweight="medium", linespacing=1.2, **kw)
    # the leakage, as it comes and as the converter gets it
    fl = ln["f_leak"]
    c.annotate("", (fl, ln["leak_out"] + 4.5), (fl, ln["leak_in"] - 4.5), arrowprops=dict(arrowstyle="-|>", color=LEAK_, lw=2.6, mutation_scale=24))
    c.plot([fl], [ln["leak_in"]], "o", ms=16, mfc="white", mec=LEAK_, mew=3.2, zorder=5)
    c.plot([fl], [ln["leak_out"]], "o", ms=16, color=LEAK_, zorder=5)
    c.plot([fl], [hard["leak_in"]], "o", ms=12, mfc="white", mec=LEAK_, mew=2.2, alpha=0.8, zorder=5)
    c.text(fl * 1.42, ln["leak_in"] - 4.0, "the leakage\nas it arrives", color=LEAK_, fontsize=mid, va="top", fontweight="medium", linespacing=1.2)
    c.text(fl * 1.42, hard["leak_in"], "at 250 mW, with only 45 dB between the panels", color=LEAK_, fontsize=small, va="center")
    c.text(fl / 1.32, 0.5 * (ln["leak_in"] + ln["leak_out"]) + 3, "high-passes: %s%.0f dB" % (MINUS, ln["leak_in"] - ln["leak_out"]), color=LEAK_, fontsize=mid, va="center", ha="center", rotation=90)
    c.text(fl * 1.42, ln["leak_out"] - 0.5, "what the\nconverter gets", color=LEAK_, fontsize=mid, va="center", fontweight="medium", linespacing=1.2)
    c.plot(ln["f"][ln["f"] > 2e4], ln["skirt"][ln["f"] > 2e4], color=LEAK_, lw=2.0, alpha=0.9)
    c.text(5.2e4, -136, "the synthesizer's noise,\ncarried in on the leakage", color=LEAK_, fontsize=small, ha="right", va="center", linespacing=1.2)

    c.set_xticks([1e3, 1e4, 1e5, 1e6, 1e7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"], fontsize=mid)
    c.set_yticks(np.arange(-140, 21, 20), [("%d" % v).replace("-", MINUS) if v else "0 dB" for v in np.arange(-140, 21, 20)], fontsize=mid)
    c.minorticks_off()
    c.grid(True, axis="y")
    c.set_axisbelow(True)
    c.set_xlabel("frequency after the mixer; above, the distance whose echo gives that tone", fontsize=mid, labelpad=8)
    c.set_ylabel("power in one cell of distance, dB against full scale", fontsize=mid, labelpad=6)
    top = c.secondary_xaxis("top", functions=(lambda v: v / CH.beat(1.0), lambda v: v * CH.beat(1.0)))
    top.set_xticks([1, 10, 100, 1000, 10000], ["1 m", "10 m", "100 m", "1 km", "10 km"], fontsize=mid)
    top.minorticks_off()
    top.spines["top"].set_visible(False)
    fig.text(5.92 / W, (1.22 + 5.72 + 0.62) / H, "One sweep at the converter, on one frequency axis", fontsize=big, fontweight="medium", va="bottom", ha="left")
    fig.text(15.58 / W, 0.14 / H, "Simulated from the design: V sent, V received, 100 mW. Nothing here is built or measured.", ha="right", va="bottom", fontsize=small - 1.5, color=SOFT)
    path = os.path.join(OUT, name + ".png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(path)


def cases_figure(name="twin_cases", ch="VV"):
    i = CP.NAMES.index(ch)
    ref_img = CP.ideal_images(300.0)
    x, y = ref_img["x"], ref_img["y"]
    fig, ax = plt.subplots(2, 4, figsize=(16, 9), dpi=200)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.885, bottom=0.075, wspace=0.03, hspace=0.16)
    for k, (r0, p, iso) in enumerate(CP.CASES):
        a = ax[k // 4, k % 4]
        tw, m = CP.twin_images(r0, p, iso), CP.measure(r0, p, iso)
        d = m["channels"][ch]
        across = TW.scene_y(r0)
        far = np.sqrt((across + y) ** 2 + R.H ** 2) / r0
        ref = level(CP.ideal_images(r0)["clean"][i] * far[:, None] ** 2, x, y)
        farm_panel(a, tw["img"][i], x, y, across, r0, ref, "%s, %s, %s between panels" % ("300 m" if r0 < 500 else "1 km", CP.MW[p], "57 dB" if iso == 57 else "45 dB"), 17,
                   "grass %.0f dB over the noise" % (d["twin"]["grass"] - d["twin"]["floor"]), 15, lo=-30)
    fig.text(0.012, 0.955, "If the panels leak, more power buys little: the farm, eight ways", fontsize=21, fontweight="medium", va="center")
    fig.text(0.012, 0.022, "V sent, V received, 40 m of flight. Each picture's grey is set by its own grass; 30 dB under the grass is black. At 1 km a cell is 3.3 times as long along the track.",
             fontsize=13.5, color=SOFT, va="bottom", ha="left")
    fig.text(0.988, 0.955, "Simulated from the design. Nothing here is built or measured.", ha="right", va="center", fontsize=13.5, color=SOFT)
    path = os.path.join(OUT, name + ".png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(path)


if __name__ == "__main__":
    if "cases" in sys.argv[1:]:
        cases_figure()
    else:
        main_figure()
