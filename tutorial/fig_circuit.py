#!/usr/bin/env python3
"""The circuit, picture by picture: python3 tutorial/fig_circuit.py [three chain levels band arms loop timing]  -> docs/images/circuit/, and the same as SVG in docs/slides/.
COMPUTED, NOT MEASURED. Every number drawn is taken from the scripts that the design itself rests on (sim/level_plan.py, sim/system_budget.py, sim/pll_sweep.py), so a picture
cannot say something else than the board's own sums."""
import math
import os
import sys

import numpy as np

import diagram as G
import draw as D
import radar as R
from diagram import BITS, CLOCK, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

import circuit_numbers as N                             # noqa: E402
from circuit_numbers import B, ISOLATION, L, PER_NS, PT_DBM, ROOT, SLOPE, TAU, at_pair, baseband, corner_dbm, dbm, ground_dbm, levels_of     # noqa: E402

LEAK = "#d6336c"                                        # the transmitter's own signal where it is not wanted

OUT = os.path.join(ROOT, "docs", "images", "circuit")


def antenna(ax, x, y, colour, label, k=1.0):
    """The sign for an antenna; its lead leaves at (x, y - 3.2 k)."""
    ax.plot([x, x], [y - 3.2 * k, y + 0.4 * k], color=colour, lw=2.4, solid_capstyle="butt", zorder=2)
    ax.plot([x - 2.4 * k, x, x + 2.4 * k, x - 2.4 * k], [y + 3.6 * k, y + 0.2 * k, y + 3.6 * k, y + 3.6 * k], color=colour, lw=2.0, solid_joinstyle="round", zorder=2)
    ax.text(x - 3.6, y + 1.2 * k, label, fontsize=11.5, weight="semibold", ha="right", va="center")


def three():
    """One circuit, three instruments: this radar, a radio telescope of many dishes, the readout of a superconducting qubit, block under block.
    The other two in outline. Their figures: T. R. Hunter and P. J. Napier, "Antennas and Receivers in Radio Interferometry" (arXiv:1609.09376), amplifiers at 15 K on the VLA;
    P. Krantz et al., "A Quantum Engineer's Guide to Superconducting Qubits" (arXiv:1904.06560), figure 21 and section V: 10 mK, 3 K, qubits near 5 GHz."""
    fig, ax = G.canvas(w=174.2, h=98.0, inches=12.8 * 174.2 / 160)
    ax.text(4.0, 94.6, "One circuit, three instruments", fontsize=17, weight="semibold", va="center", color=INK)
    ax.text(4.0, 90.4, "A wave has met something and arrives weak. Amplify it first, multiply it by a reference, turn the phases back, add. What is wanted is in the phase.", fontsize=11.3, va="center", color=SOFT)
    ax.text(172.6, 1.3, "top row: DroneSAR as designed; the others in outline, figures from Hunter and Napier 2016 and Krantz et al. 2019", fontsize=8.5, color="#9a9a9a", ha="right", va="center")
    cx, W, H = [15.5, 43.5, 71.5, 99.5, 129.0], 20.0, 11.5
    for x, t in zip(cx + [157.6], ("the reference", "what the wave meets", "the first amplifier", "the mixers", "phases turned back, added", "what the phase says")):
        ax.text(x, 85.6, t, fontsize=10.8, weight="semibold", color=SOFT, ha="center", va="center")
    rows = [(68.6, "This radar", "#f3f8f4", "#bcd9c4",
             ("Oscillator", "5.66 to 5.92 GHz", "sweeps, 909 times a second"), ("The ground", "300 m off", "there and back, 2 \u00b5s"), ("Low-noise amplifier", "at 290 K", "as warm as the ground"),
             ("I/Q mixer", "echo \u00d7 sweep", "distance becomes pitch"), ("Sum over places", "3636 on 40 m of flight", "one after another")),
            (41.9, "A radio telescope of many dishes", "#f2f4fa", "#c3cbe6",
             ("Oscillator", "one for all the dishes", "steady"), ("The sky", "sends by itself", "from light years away"), ("Low-noise amplifier", "at 15 K", "because the sky is cold"),
             ("Mixer", "sky \u00d7 oscillator", "one at every dish"), ("Multiply pairs, add", "dishes km apart", "all at the same time")),
            (15.2, "Reading out a superconducting qubit", "#f8f4fa", "#d9c8e6",
             ("Oscillator", "a few GHz", "steady, sent as a pulse"), ("A resonator", "at 10 mK, by the qubit", "whose state shifts its pitch"), ("Parametric amplifier", "at 10 mK", "then a transistor at 3 K"),
             ("I/Q mixer", "echo \u00d7 tone", "both quadratures"), ("Sum over time", "of one pulse", "before the qubit decays"))]
    for r, (y, title, fc, ec, *boxes) in enumerate(rows):
        G.region(ax, 3.2, y - 12.6, 171.0, y + 12.6, title, colour=fc, edge=ec)
        yb = y - 0.6
        b = [G.Box(ax, x, yb, W, H, *t, colour=c) for x, t, c in zip(cx, boxes, (SWEEP, ECHO, ECHO, TONE, BITS))]
        if r == 1:
            G.note(ax, (b[0].r + b[1].l) / 2, yb, "nothing\nis sent", size=8.8)
        else:
            G.wire(ax, [b[0].at("r"), b[1].at("l")], SWEEP)
        G.wire(ax, [b[1].at("r"), b[2].at("l")], ECHO), G.wire(ax, [b[2].at("r"), b[3].at("l")], ECHO)
        G.wire(ax, [b[3].at("r"), b[4].at("l")], TONE, double=True)
        yl = yb - H / 2 - 2.9
        G.wire(ax, [b[0].at("b"), (cx[0], yl), (cx[3], yl), b[3].at("b")], SWEEP)
        G.note(ax, (cx[1] + cx[2]) / 2, yl - 1.7, "the same oscillator, as the reference" if r != 1 else "the same oscillator, sent to every dish", colour=SWEEP, size=8.8)
        G.wire(ax, [b[4].at("r"), (143.6, yb)], BITS)
    # the answers. Top: arrows laid head to tail for the right place and for a wrong one
    inset = lambda y, h=0.165: fig.add_axes((144.6 / 174.2, (y - 0.6) / 98 - h / 2, 25.4 / 174.2, h))       # noqa: E731
    a = inset(rows[0][0], 0.19)
    n = 13
    for turns, c, z0 in ((0, ECHO, 0.0 + 0.50j), (1, BITS, 0.20 - 0.80j)):             # the same thirteen arrows: turned back rightly, and with one turn left over
        z = z0 + np.concatenate([[0], np.cumsum(np.exp(2j * math.pi * turns * np.arange(n) / n))]) / n * np.array([1.0, 1.0])[turns]
        if turns:
            z = z0 + (z - z0).real + 1j * (z - z0).imag * 2.22                          # a unit along is 2.22 times as long as a unit up: a circle to the eye
        for p, q in zip(z[:-1], z[1:]):
            a.annotate("", (q.real, q.imag), (p.real, p.imag), arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.28", color=c, lw=1.5, shrinkA=0, shrinkB=0))
    a.text(0.5, 0.80, "something stands here", fontsize=9.6, color=ECHO, ha="center", va="center", weight="semibold"), a.text(0.52, -0.45, "nothing here", fontsize=9.6, color=BITS, ha="left", va="center")
    a.set(xlim=(-0.12, 1.14), ylim=(-1.05, 1.0)), a.axis("off")
    # middle: the pairs of nine dishes on a Y, turned back for each direction: the picture of one star
    a = inset(rows[1][0], 0.19)
    rng = np.random.default_rng(4)
    arm = np.array([0.35, 0.8, 1.5, 2.6])
    d = np.concatenate([np.stack([arm * math.cos(t), arm * math.sin(t)], 1) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]) + rng.normal(0, 0.03, (12, 2))
    g = np.linspace(-1, 1, 161)
    X, Y = np.meshgrid(g * 1.35, g)
    uv = (d[:, None] - d[None]).reshape(-1, 2)
    uv = uv[np.hypot(*uv.T) > 0]
    im = np.mean([np.cos(2 * math.pi * (u * (X - 0.12) + v * (Y - 0.10))) for u, v in uv], 0)
    a.imshow(im, extent=(-1.35, 1.35, -1, 1), origin="lower", cmap="magma", vmin=-0.12, vmax=1.0)
    a.set(xticks=[], yticks=[]), [q.set_visible(False) for q in a.spines.values()]
    a.text(0.0, -0.84, "one star, seen by twelve dishes", fontsize=8.8, color="white", ha="center", va="center")
    # bottom: many pulses, each one arrow's tip: two clouds
    a = inset(rows[2][0], 0.185)
    for m, c, t in ((-0.55, "#9aa2aa", "0"), (0.55, "#343a40", "1")):
        q = rng.normal(0, 0.17, (260, 2)) + (m, 0.28)
        a.plot(q[:, 0], q[:, 1], ".", ms=2.6, color=c, alpha=0.55, mec="none")
        a.annotate("", (m, 0.28), (0, -0.72), arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.4", color=INK, lw=1.5, shrinkA=0, shrinkB=0))
        a.text(m * 1.98, 0.28, t, fontsize=14, weight="semibold", color=c, ha="center", va="center")
    a.text(0, -0.93, "the angle of the arrow: 0 or 1", fontsize=9.6, color=INK, ha="center", va="center")
    a.set(xlim=(-1.35, 1.35), ylim=(-1.05, 0.95)), a.axis("off")
    G.save(fig, "three", OUT)


def chain():
    """The whole circuit on one page: what is sent in blue, what comes back in orange, their difference in green, numbers in grey."""
    v = levels_of()
    watts = lambda dbm: 10 ** (dbm / 10) / 1000         # noqa: E731
    p0 = v["tx"][-1][1]                                  # at the jack, attenuator at 0
    fig, ax = G.canvas(w=174.2, h=98.0, inches=12.8 * 174.2 / 160)      # the letters stay as they were; the room above is for the headline
    ax.set_xlim(-7.1, 167.1)
    ax.text(0.4, 95.2, "The whole radar on one page: one oscillator, two receivers, one clock", fontsize=16, weight="semibold", va="center", color=INK)
    ax.text(0.4, 91.4, "What is sent, and what the echo is compared with, are one signal split in two. So the comparison is good to a fraction of a wavelength.", fontsize=11, va="center", color=SOFT)
    ax.text(166.0, 0.9, "DroneSAR \u00b7 as designed; nothing is built yet", fontsize=8.5, color="#9a9a9a", ha="right", va="center")
    G.region(ax, 24.0, 8.6, 105.6, 88.6, "The RF head, DroneSAR-C", colour="#f3f8f4", edge="#bcd9c4")
    G.region(ax, 108.0, 8.6, 143.4, 88.6, "The digitizer, DroneSAR-D", colour="#f2f4fa", edge="#c3cbe6")
    c = [35.0, 54.0, 73.0, 92.0]
    W, H, yr1, yt, ys, yr2, node, ant = 15.4, 11.0, 75.5, 56.0, 38.2, 18.6, 102.6, 15.0
    # the source
    clk = G.Box(ax, c[0], ys, W, H, "Clock", "crystal oscillator", "50 MHz", CLOCK)
    syn = G.Box(ax, c[1], ys, W, H, "Synthesizer", "LMX2491, op amp", "steers the oscillator", SWEEP, clock=True)
    vco = G.Box(ax, c[2], ys, W, H, "Oscillator", "HMC431", "5655 \u2192 5920 MHz", SWEEP)
    buf = G.Box(ax, c[3], ys, W, H, "Buffer, filter", "QPL9503", "%+.0f dBm" % v["src"][3][1], SWEEP)
    G.wire(ax, [clk.at("r"), syn.at("l")], CLOCK)
    G.wire(ax, [syn.at("r"), vco.at("l")], SWEEP, lw=1.6)
    G.wire(ax, [vco.at("r"), buf.at("l")], SWEEP)
    yf = ys - 7.2
    G.wire(ax, [(buf.r + 1.7, ys), (buf.r + 1.7, yf), (c[1], yf), syn.at("b")], SWEEP, lw=1.6)
    G.note(ax, (c[1] + buf.r) / 2 + 0.2, yf - 1.75, "a sample back: compared with the clock 100 million times a second", size=8.4)
    # the transmitter
    att = G.Box(ax, c[3], yt, W, H, "Attenuator", "PE43711", "0 to 31.75 dB", SWEEP)
    pa = G.Box(ax, c[2], yt, W, H, "Power amp", "QPA9501", "%+.0f dB" % L.TX[2][1], SWEEP)
    lpf = G.Box(ax, c[1], yt, W, H, "Low-pass", "LFCN-6000", "takes off harmonics", SWEEP)
    sw = G.Box(ax, c[0], yt, W, H, "H/V switch", "PE42442", "a sweep each", SWEEP)
    G.wire(ax, [buf.at("r"), (node, ys), (node, yt), att.at("r")], SWEEP)
    for a, b in ((att, pa), (pa, lpf), (lpf, sw)):
        G.wire(ax, [a.at("l"), b.at("r")], SWEEP)
    for s, name in ((1, "TX H"), (-1, "TX V")):
        y = yt + 3.8 * s
        G.wire(ax, [(sw.l, y), (ant + 1.6, y)], SWEEP)
        antenna(ax, ant, y + 2.4, SWEEP, name, 0.75)
    G.note(ax, 12.0, yt - 9.6, "transmit panel\n%.1f to %.2f W in use,\n%.1f W at most" % (watts(p0 - 8), watts(p0 - 4), watts(p0)), size=8.8)
    G.dot(ax, node, yt, SWEEP), G.dot(ax, node, ys, SWEEP)
    # two receivers
    rows = []
    for y, name, up in ((yr1, "RX H", True), (yr2, "RX V", False)):
        bp = G.Box(ax, c[0], y, W, H, "Band-pass", "ceramic filter", "5.15 to 5.93 GHz", ECHO)
        lna = G.Box(ax, c[1], y, W, H, "Low-noise amp", "QPL9503", "%+.1f dB" % L.RX[2][1], ECHO)
        mix = G.Box(ax, c[2], y, W, H, "I/Q mixer", "ADL5380", "echo \u00d7 sweep", TONE)
        amp = G.Box(ax, c[3], y, W, H, "Gain, filters", "THS4541", "holds back leakage", TONE)
        adc = G.Box(ax, 116.6, y, 14.2, H, "Converter", "AD9251", "14 bits, 50 MS/s", BITS, clock=True)
        antenna(ax, ant, y + 2.4, ECHO, name, 0.75)
        G.wire(ax, [(ant + 1.6, y), bp.at("l")], ECHO)
        G.wire(ax, [bp.at("r"), lna.at("l")], ECHO), G.wire(ax, [lna.at("r"), mix.at("l")], ECHO)
        G.wire(ax, [mix.at("r"), amp.at("l")], TONE, double=True), G.wire(ax, [amp.at("r"), adc.at("l")], TONE, double=True)
        yl = yt + 10.4 if up else ys - 11.4
        G.wire(ax, [(node, yt if up else ys), (node, yl), (c[2], yl), mix.at("b" if up else "t")], SWEEP)
        rows.append((mix, amp, adc, yl))
    G.note(ax, 12.0, yr1 - 5.5, "receive panel, H jack\n30 cm reflector at 300 m:\n%.2f pW" % (10 ** (corner_dbm() / 10) * 1e9), size=8.8)
    G.note(ax, 12.0, yr2 - 3.4, "receive panel, V jack", size=8.8)
    G.note(ax, c[2] + 3.0, rows[0][3] + 1.75, "the sweep, as the mixers' reference", colour=SWEEP, size=8.8, ha="left")
    xi = (rows[0][1].r + rows[0][2].l) / 2 - 0.6
    G.note(ax, xi, yr1 + 2.5, "I", colour=TONE, size=9.5, weight="semibold"), G.note(ax, xi, yr1 - 2.6, "Q", colour=TONE, size=9.5, weight="semibold")
    # the digitizer
    fx0, fx1, fy0, fy1 = 127.2, 141.4, 13.1, 81.0
    ax.add_patch(G.FancyBboxPatch((fx0, fy0), fx1 - fx0, fy1 - fy0, boxstyle="round,pad=0,rounding_size=1.3", fc="white", ec=BITS, lw=1.8, zorder=3))
    G.tag(ax, fx1 - 2.2, fy1 - 0.2)
    fx = (fx0 + fx1) / 2
    ax.text(fx, 66.5, "FPGA", fontsize=11.5, weight="semibold", ha="center", va="center", zorder=4)
    ax.text(fx, 63.0, "ECP5", fontsize=9.2, color=SOFT, ha="center", va="center", zorder=4)
    ax.text(fx, 44.0, "starts each\nsweep\n\nkeeps the band\nthat holds\nechoes: one\nsample in 15\n\nstamps every\nsweep with time\nand place", fontsize=9.0, color=SOFT, ha="center", va="center", zorder=4, linespacing=1.3)
    for mix, amp, adc, _ in rows:
        G.wire(ax, [adc.at("r"), (fx0, adc.cy)], BITS)
    gn = G.Box(ax, 116.6, 33.2, 14.2, 9.4, "GNSS, motion", "ZED-F9P, IMU", "", BITS, clock=True)
    G.wire(ax, [gn.at("r"), (fx0, gn.cy)], BITS, lw=1.6)
    G.wire(ax, [(fx0, 56.0), (106.0, 56.0)], BITS, lw=1.6, dashed=True)
    G.note(ax, 116.6, 60.4, "trigger, power,\nH or V", size=8.8)
    G.note(ax, 116.6, 49.6, "one connector,\n40 pins, no cable", size=8.8)
    pi = G.Box(ax, 152.0, 47.5, 14.4, 13.0, "Raspberry Pi 5", "records", "25.7 MB/s", BITS)
    G.wire(ax, [(fx1, 47.5), pi.at("l")], BITS)
    G.note(ax, 152.0, 58.2, "gigabit\nEthernet", size=8.8)
    G.note(ax, 152.0, 35.6, "the image is\nmade after\nlanding", size=8.8)
    G.key(ax, 7.0, 4.2, [(SWEEP, "the sweep, 5655 to 5920 MHz", False), (ECHO, "its echoes", False), (TONE, "their difference: a tone for each distance, as I and Q", True), (BITS, "numbers", False),
                          ("clock", "runs from the one clock", False)], gap=2.6)
    G.save(fig, "chain", OUT)


def band():
    """Everything that comes out of a mixer, by its frequency: the leakage is huge and low, the echoes small and high, and two capacitors tell them apart."""
    v = levels_of()
    f = np.logspace(math.log10(200), math.log10(25e6), 1200)
    resp, full = baseband(f)
    one = lambda x: 20 * math.log10(baseband(x)[0][0])   # noqa: E731
    fs = lambda p: 20 * math.log10(at_pair(p, v["to_pair"]) / full)    # noqa: E731  dB against the converter's full scale, unfiltered
    f_leak = PER_NS * TAU * 1e9
    leak0 = fs(PT_DBM - ISOLATION)                  # at the tutorial's 100 mW
    leak1 = leak0 + one(f_leak)
    echo = fs(corner_dbm()) + one(SLOPE * R.R0)
    noise = fs(dbm(B.K * B.T0 / R.T) + L.cascade(L.RX)[0])             # in one sweep: a band of 1/T
    import digitizer_frontend as DF
    adc = 20 * math.log10(DF.noise(DF.VAL)[3] * math.sqrt(1 / R.T) * math.sqrt(2) / 1.0)
    r = np.linspace(R.H * 1.02, 1500, 300)
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    a = fig.add_axes((0.075, 0.115, 0.895, 0.69))
    a.set_xscale("log")
    a.axvspan(0.22e6, 3.12e6, color="#eef6f1", lw=0)
    a.text(math.sqrt(0.22e6 * 3.12e6), 14, "the FPGA keeps 0.22 to 3.12 MHz", ha="center", va="top", fontsize=10, color=D.GREEN)
    a.plot(f, 20 * np.log10(resp), color=INK, lw=2.2)
    a.text(6.4e3, 20 * math.log10(baseband(6.4e3)[0][0]) - 4.5, "what the filters let through", rotation=25.5, rotation_mode="anchor", fontsize=10.5, color=INK, ha="left", va="top")
    # the leakage, before and after
    a.plot([f_leak], [leak0], "o", ms=11, mfc="white", mec=LEAK, mew=2.2, zorder=5)
    a.plot([f_leak], [leak1], "o", ms=11, color=LEAK, zorder=5)
    a.annotate("", (f_leak, leak1 + 3.5), (f_leak, leak0 - 3.5), arrowprops=dict(arrowstyle="-|>", color=LEAK, lw=2.0, shrinkA=0, shrinkB=0))
    a.text(f_leak * 1.24, leak0 - 3.0, "the transmitter, straight from\none panel to the other: without\na filter it alone would take\n%.0f %% of the converter's range" % (100 * 10 ** (leak0 / 20)), color=LEAK, fontsize=10.5, va="top", linespacing=1.25)
    a.text(f_leak / 1.2, (leak0 + leak1) / 2, "two high-pass\npoles near\n90 kHz take\n%.0f dB off it" % (leak0 - leak1), color=LEAK, fontsize=10.5, va="center", ha="right", linespacing=1.3)
    # the echoes
    a.plot(SLOPE * r, ground_dbm(r) - corner_dbm() + fs(corner_dbm()) + 20 * np.log10(baseband(SLOPE * r)[0]), color=TONE, lw=2.6)
    a.text(2.45e5, -93, "open ground,\ncell by cell", color=TONE, fontsize=10.5, ha="left", va="center", linespacing=1.3)
    a.plot([SLOPE * R.R0], [echo], "o", ms=11, color=TONE, zorder=5, mec="white", mew=1.5)
    a.annotate("a 30 cm reflector at 300 m:\n%.2f pW at the jack" % (10 ** (corner_dbm() / 10) * 1e9), (SLOPE * R.R0, echo), (SLOPE * R.R0 * 1.25, echo + 30), color=TONE, fontsize=10.5, va="center",
               linespacing=1.3, arrowprops=dict(arrowstyle="-", color=TONE, lw=1.0, shrinkA=2, shrinkB=7))
    # noise
    nz = noise + 20 * np.log10(resp)
    keep = nz > adc - 25
    a.plot(f[keep], nz[keep], color=BITS, lw=2.0)
    a.plot(f[keep], nz[keep] - 10 * math.log10(len(R.track(R.AP))), color=BITS, lw=2.0, ls=(0, (4, 2.5)))
    a.axhline(adc, color="#a9b0b8", lw=1.4, xmin=0.0, xmax=1.0)
    x_lab = 8.2e6
    a.text(x_lab, noise + one(x_lab) + 3.0, "the receiver's noise\nin one sweep", color=BITS, fontsize=10, ha="left", va="bottom", linespacing=1.25)
    a.text(2.45e5, noise - 10 * math.log10(len(R.track(R.AP))) + 3.5, "against an echo, once %d sweeps are added: %.0f dB lower" % (len(R.track(R.AP)), 10 * math.log10(len(R.track(R.AP)))), color=BITS, fontsize=10, ha="left", va="bottom")
    a.text(260, adc + 2.2, "the converter's own noise", color="#8a929b", fontsize=10, ha="left", va="bottom")
    a.set(xlim=(200, 25e6), ylim=(-158, 16), xlabel="frequency of the tone out of the mixer", ylabel="at the converter, dB against its full scale")
    a.set_xticks([1e3, 1e4, 1e5, 1e6, 1e7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    a.set_yticks(range(-140, 1, 20))
    a.grid(axis="y")
    a.axhline(0, color=INK, lw=1.0)
    a.text(260, 1.5, "full scale", fontsize=10, color=INK, va="bottom")
    top = a.secondary_xaxis("top", functions=(lambda x: x / SLOPE, lambda x: x * SLOPE))
    top.set_xticks([1, 10, 100, 1000, 10000], ["1 m", "10 m", "100 m", "1 km", "10 km"])
    top.set_xlabel("which is a distance of", labelpad=7)
    top.spines["top"].set_visible(True)
    G.head(fig, "The transmitter is heard %.0f dB louder than the echo, at a pitch %.0f times lower" % (PT_DBM - ISOLATION - corner_dbm(), SLOPE * R.R0 / f_leak),
           "Every delay becomes a pitch (%.0f Hz for each nanosecond, %.2f kHz for each metre), so a filter that works on pitch sorts by distance." % (PER_NS, SLOPE / 1e3))
    G.save(fig, "band", OUT)
    return dict(leak_dbfs=leak0, leak_after=leak1, cut=leak0 - leak1, echo=echo, noise=noise, adc=adc, f_leak=f_leak, louder=PT_DBM - ISOLATION - corner_dbm())


def levels():
    """The same chain as a ladder of powers: out from the oscillator to the antenna, and back from the antenna to the converter."""
    v = levels_of()
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)

    def stages(ax, names):
        ax.set_xticks(range(len(names)), [""] * len(names))
        for i, n in enumerate(names):
            ax.text(i, -0.035 - 0.055 * (i % 2), n, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=9.2, color=SOFT)
            ax.plot([i, i], [0, -0.025 - 0.055 * (i % 2)], transform=ax.get_xaxis_transform(), color="#d0d0d0", lw=0.8, clip_on=False)

    # ---- out
    a = fig.add_axes((0.065, 0.15, 0.415, 0.66))
    names = ["oscillator", "less 6 dB", "buffer", "filter", "taps", "splitter", "less 8 dB", "attenuator", "power amp", "low-pass", "H/V switch", "jack"]
    y = [p for _, p in v["src"]]
    att, p = L.TX[2][1] + sum(g for _, g, *_ in L.TX) - L.TX[2][1] + y[-1] - PT_DBM, y[-1]   # the attenuator's setting that gives the tutorial's power
    for i, (name, g, p1, *_) in enumerate(L.TX):
        p += g - (att if i == 1 else 0)
        y.append(p)
    x = np.arange(len(y))
    a.step(np.r_[x, x[-1] + 1] - 0.5, np.r_[y, y[-1]], where="post", color=SWEEP, lw=2.6)
    for xx, yy in zip(x, y):
        a.text(xx, yy + 1.0, ("%+.0f" % yy if abs(yy) >= 9.95 else "%+.1f" % yy).replace("-", "\u2212"), ha="center", va="bottom", fontsize=9.5, color=INK)
    for i, p1 in ((2, L.SYNTH[2][2]), (8, L.TX[2][2])):
        a.plot([i - 0.5, i + 0.5], [p1, p1], color=LEAK, lw=2.2, solid_capstyle="butt", zorder=3)
    a.text(8, L.TX[2][2] + 1.0, "starts to bend\nat %+.0f" % L.TX[2][2], ha="center", va="bottom", fontsize=9.5, color=LEAK, linespacing=1.25)
    a.annotate("driven to its bend on purpose:\na sweep has one size, so nothing\nis lost, and the level stays put", (1.62, y[2] + 0.3), (2.3, 31.0), fontsize=9.5, color=LEAK, ha="center", va="center", linespacing=1.25,
               arrowprops=dict(arrowstyle="-", color=LEAK, lw=1.0, shrinkB=2, shrinkA=2))
    a.annotate("the mixers'\nreference leaves\nhere, before the\nswitching", (5.3, y[5] + 0.4), (6.15, 22.5), fontsize=9.5, color=SWEEP, ha="center", va="center", linespacing=1.25,
               arrowprops=dict(arrowstyle="-", color=SWEEP, lw=1.0, shrinkB=2, shrinkA=2))
    stages(a, names)
    a.set(ylim=(-12, 40), xlim=(-0.6, len(y) - 0.4), ylabel="power, dBm")
    a.grid(axis="y")
    a.set_title("1  Out: %.1f mW from the oscillator becomes %.0f mW at the antenna" % (10 ** (y[0] / 10), round(10 ** (y[-1] / 10), -1)), pad=12)
    # ---- back
    b = fig.add_axes((0.565, 0.15, 0.385, 0.66))
    names = ["jack", "band-pass", "low-noise amp", "balun", "I/Q mixer", "gain, filters", "converter"]
    gains = [g for _, g, *_ in L.RX]
    amp = L.MIX_OPEN + L.IF_GAIN_DB
    resp, full = baseband([PER_NS * TAU * 1e9])
    cut = 20 * math.log10(resp[0])
    full_dbm = 10 * math.log10(full ** 2 / (2 * 50) * 1000)          # the power that the same voltage would be in 50 ohm: a way to keep one scale
    rows = [("leakage", PT_DBM - ISOLATION, LEAK, cut), ("echo", corner_dbm(), ECHO, 0.0), ("noise", dbm(B.K * B.T0 / R.T) + L.cascade(L.RX)[0], BITS, 0.0)]       # this circuit's own 2.9 dB, as in the film `first`
    xb = np.arange(len(names))
    for name, p0, colour, c in rows:
        lvl = [p0 + sum(gains[:k]) for k in range(1, 6)] + [p0 + sum(gains) + amp + c] * 2
        b.step(np.r_[xb, xb[-1] + 1] - 0.5, np.r_[lvl, lvl[-1]], where="post", color=colour, lw=2.6)
        b.text(-0.45, lvl[0] + 2.5, ("%s  %.0f dBm" % (name, p0)).replace("-", "\u2212"), color=colour, fontsize=10, ha="left", va="bottom")
        b.text(xb[-1] + 0.58, lvl[-1], ("%+.0f" % lvl[-1]).replace("-", "\u2212"), color=colour, fontsize=10, ha="left", va="center", clip_on=False)
    b.plot([len(names) - 1.5, len(names) - 0.5], [full_dbm, full_dbm], color=INK, lw=2.2, solid_capstyle="butt")
    b.text(len(names) - 1.0, full_dbm + 2.5, "full", ha="center", va="bottom", fontsize=10)
    b.text(xb[-1] + 0.58, full_dbm, "%+.0f" % full_dbm, fontsize=10, ha="left", va="center", clip_on=False)
    stages(b, names)
    b.set(ylim=(-150, 40), xlim=(-0.6, len(names) - 0.4), ylabel="power, dBm")
    b.set_yticks(range(-140, 41, 20))
    b.grid(axis="y")
    b.set_title("2  Back: leakage, an echo from 300 m, one sweep's noise", pad=12)
    b.annotate("the high-pass takes %.0f dB\noff the leakage alone:\nit is the only tone\nbelow 90 kHz" % -cut, (4.5, rows[0][1] + sum(gains) - 22), (2.55, 16), fontsize=9.5, color=LEAK, ha="center", va="center",
               linespacing=1.25, arrowprops=dict(arrowstyle="-", color=LEAK, lw=1.0, shrinkB=3, shrinkA=2))
    G.head(fig, "A ladder of powers: %.1f mW becomes %.0f mW on the way out, %.2f pW becomes %.0f mV on the way back"
           % (10 ** (y[0] / 10), round(10 ** (y[-1] / 10), -1), 10 ** (corner_dbm() / 10) * 1e9, at_pair(corner_dbm(), sum(gains) + amp) * 1e3),
           "Every stage stays at or under the power where it bends; the echo stays over every stage's noise. After the mixer the scale is the power of the same voltage in 50 \u03a9.", x=0.065)
    G.save(fig, "levels", OUT)


def arms():
    """An interferometer with unequal arms: the oscillator's noise is in both and cancels for a short difference."""
    import pll_sweep as P
    v = levels_of()
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    # ---- the picture of the two arms
    a = fig.add_axes((0.015, 0.05, 0.44, 0.80))
    a.set(xlim=(0, 100), ylim=(0, 100)), a.axis("off")
    src = G.Box(a, 16, 50, 22, 15, "Oscillator", "one, for both arms", "", SWEEP, size=11)
    mix = G.Box(a, 84, 50, 20, 15, "Mixer", "multiplies, keeps", "the difference", TONE, size=11)
    G.wire(a, [src.at("r"), mix.at("l")], SWEEP)
    G.note(a, 50, 54.5, "reference: straight across the board", colour=SWEEP, size=9.6)
    G.wire(a, [src.at("t"), (16, 80), (84, 80), mix.at("t")], LEAK)
    G.note(a, 50, 84.5, "leakage, panel to panel: %.0f ns longer" % (TAU * 1e9), colour=LEAK, size=9.6)
    G.wire(a, [src.at("b"), (16, 14), (84, 14), mix.at("b")], ECHO)
    G.note(a, 50, 18.5, "echo from 300 m: %.0f ns longer" % round(2 * R.R0 / R.C * 1e9, -1), colour=ECHO, size=9.6)
    G.note(a, 50, 8.0, "600 m of path: the noise in the two arms is no longer the same,\nbut the echo is far too weak for that to matter", size=9.0)
    G.note(a, 50, 72.5, "1.5 m of path: nearly the same noise in both arms,\nand the mixer takes the difference", size=9.0)
    # ---- how much cancels
    b = fig.add_axes((0.505, 0.57, 0.47, 0.27))
    fo = np.logspace(4, math.log10(6e6), 300)
    total = P.noise(P.Loop(), fo)["total"]
    can = 10 * np.log10(4 * np.sin(math.pi * fo * TAU) ** 2)
    b.set_xscale("log")
    b.axvspan(0.22e6, 3.12e6, color="#eef6f1", lw=0)
    b.plot(fo, total, color=SWEEP, lw=2.4)
    b.plot(fo, total + can, color=LEAK, lw=2.4)
    b.text(1.25e4, total[5] - 6, "the oscillator's own noise", color=SWEEP, fontsize=10, va="top")
    b.text(1.25e4, (total + can)[5] + 24, "what is left of it on the leakage", color=LEAK, fontsize=10, va="bottom")
    i1 = np.argmin(np.abs(fo - 1e6))
    b.annotate("", (1e6, (total + can)[i1] + 2), (1e6, total[i1] - 2), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1.2))
    b.text(1.12e6, total[i1] + can[i1] / 2, "%.0f dB" % -can[i1], fontsize=10, va="center")
    b.set(xlim=(1e4, 6e6), ylim=(-185, -88), ylabel="dB under the oscillator,\nin each hertz (dBc/Hz)")
    b.set_xticks([1e4, 1e5, 1e6], ["10 kHz", "100 kHz", "1 MHz"])
    b.set_yticks([-180, -150, -120, -90])
    b.grid(axis="y")
    b.set_title("1  Noise beside the oscillator's own frequency (tinted: the echoes' band)", pad=8)
    # ---- what it costs the receiver
    c = fig.add_axes((0.505, 0.125, 0.47, 0.29))
    iso = np.linspace(35, 75, 161)
    quiet = L.cascade(L.RX)[0]
    for k, (mw, colour, name) in enumerate(((10 ** (v["tx"][-1][1] / 10), "#0d3f7c", "%.1f W, all it can" % (10 ** (v["tx"][-1][1] / 10) / 1000)), (250, SWEEP, "250 mW"), (100, "#8dbcf2", "100 mW"))):
        nf = np.array([L.leaky(10 * math.log10(mw), i, TAU) for i in iso])
        c.plot(iso, nf, color=colour, lw=2.4)
        c.plot([64.5, 66.3], [10.9 - 1.15 * k] * 2, color=colour, lw=2.4)
        c.text(66.9, 10.9 - 1.15 * k, name, fontsize=10, va="center")
    c.text(64.5, 12.0, "transmitting", fontsize=10, va="center", color=SOFT)
    c.axhline(quiet, color=BITS, lw=1.2, ls=(0, (4, 2.5)))
    c.text(74.6, quiet - 0.25, "with the transmitter off: %.1f dB" % quiet, color=BITS, fontsize=9.5, ha="right", va="top")
    c.axvline(ISOLATION, color=D.GREEN, lw=1.6)
    c.text(ISOLATION - 0.6, 11.6, "the two panels\nas solved: %.0f dB" % ISOLATION, color=D.GREEN, fontsize=9.5, va="top", ha="right", linespacing=1.25)
    c.set(xlim=(35, 75), ylim=(2, 12.8), xlabel="isolation from the transmit jack to the receive jack, dB", ylabel="noise figure, dB")
    c.grid(axis="y")
    c.set_title("2  What the leakage costs the receiver", pad=8)
    G.head(fig, "The radar is an interferometer with unequal arms, and one oscillator feeds both",
           "Noise of the oscillator that is in both arms cancels as 4 sin\u00b2(\u03c0 f \u03c4): an arm difference \u03c4 of %.0f ns is worth %.0f dB of oscillator at 1 MHz." % (TAU * 1e9, -can[i1]), x=0.03)
    G.save(fig, "arms", OUT)


def loop():
    """How an oscillator that is bent and drifts is made to sweep in a straight line: a loop that compares it with the clock a hundred million times a second."""
    import pll_sweep as P
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    a = fig.add_axes((0.012, 0.03, 0.445, 0.83))
    a.set(xlim=(0, 100), ylim=(0, 100)), a.axis("off")
    G.region(a, 23.5, 30.5, 72.5, 97, "Synthesizer chip LMX2491", colour="#f1f6fd", edge="#bcd3f2")
    clk = G.Box(a, 11, 76, 17, 15, "Clock", "50 MHz", "", CLOCK, size=11)
    pd = G.Box(a, 37, 76, 19, 15, "Compare", "100 million", "times a second", SWEEP, size=11)
    cp = G.Box(a, 60.5, 76, 17, 15, "Pump", "current, in", "or out", SWEEP, size=11)
    lf = G.Box(a, 86.5, 76, 20, 15, "Filter", "op amp on 9 V", "smooths", SWEEP, size=11)
    lp = P.Loop()
    v25, f25, _ = P.tuning("+25 C")
    vco = G.Box(a, 86.5, 43, 20, 15, "Oscillator", "HMC431", "%.0f MHz per volt" % (P.linear(lp, 5.7875)[0] / 1e6), SWEEP, size=11)
    div = G.Box(a, 48, 43, 28, 15, "Divide by N", "N climbs 56.55 \u2192 59.20", "a step every 10 ns", SWEEP, size=11)
    G.note(a, 50, 60.5, "(the clock is doubled first: 100 MHz)", size=9.2, ha="center")
    G.wire(a, [clk.at("r"), pd.at("l")], CLOCK)
    G.wire(a, [pd.at("r"), cp.at("l")], SWEEP, lw=1.8), G.wire(a, [cp.at("r"), lf.at("l")], SWEEP, lw=1.8)
    G.wire(a, [lf.at("b"), vco.at("t")], SWEEP, lw=1.8)
    G.note(a, 88.3, 59.5, "%.1f to %.1f V" % (np.interp(P.F_LO, f25, v25), np.interp(P.F_HI, f25, v25)), size=9.2, ha="left")
    G.wire(a, [vco.at("l"), div.at("r")], SWEEP)
    G.wire(a, [div.at("l"), (27, 43), (27, 71.5), (pd.l, 71.5)], SWEEP)
    G.dot(a, 69, 43, SWEEP)
    G.wire(a, [(69, 43), (69, 21), (98, 21)], SWEEP)
    G.note(a, 98, 16.5, "5655 \u2192 5920 MHz, to the radar", colour=SWEEP, size=9.6, ha="right")
    G.note(a, 30, 14.5, "The chip never makes the sweep itself.\nIt changes what \"equal to the clock\"\nmeans, and the loop pulls the\noscillator after it.", size=10, ha="center", colour=INK)
    # ---- the oscillator alone
    b = fig.add_axes((0.525, 0.555, 0.445, 0.285))
    for k, (temp, colour) in enumerate((("-40 C", "#8dbcf2"), ("+25 C", SWEEP), ("+85 C", "#0d3f7c"))):
        vv, ff, _ = P.tuning(temp)
        b.plot(vv, ff / 1e6, color=colour, lw=2.2)
        b.plot([5.2 + 1.55 * k, 5.6 + 1.55 * k], [5330, 5330], color=colour, lw=2.2)
        b.text(5.7 + 1.55 * k, 5330, temp.replace("-", "\u2212").replace(" C", " \u00b0C"), fontsize=9.5, va="center")
    v85, f85, _ = P.tuning("+85 C")
    b.text(5.2, 5480, "hot, the top of the sweep needs %.1f V" % np.interp(P.F_HI, f85, v85), fontsize=9.5, va="center", color=SOFT)
    b.axhspan(P.F_LO / 1e6, P.F_HI / 1e6, color=TINT_SW, lw=0)
    b.text(0.25, (P.F_LO + P.F_HI) / 2e6, "the sweep", color=SWEEP, fontsize=10, va="center")
    b.set(xlim=(0, 10), ylim=(5150, 6400), xlabel="tuning voltage, V", ylabel="MHz")
    b.set_yticks([5200, 5600, 6000, 6400])
    b.grid(axis="y")
    b.set_title("1  The oscillator alone: a bent line that moves with temperature", pad=8)
    # ---- inside the loop
    tt, fe, _, _ = P.run(lp, retrace=30e-6)
    n1, ns = int(round((P.T_SWEEP + P.T_GAP) * P.F_PD)), int(round(P.T_SWEEP * P.F_PD))
    e = fe[n1:n1 + ns]
    e = (e - np.median(e[ns // 2:])) / 1e3              # a constant lag is a constant delay
    us = np.arange(ns) / P.F_PD * 1e6
    use = e[int(20e-6 * P.F_PD):]
    c = fig.add_axes((0.525, 0.125, 0.15, 0.275))
    k = us <= 20
    c.plot(us[k], e[k], color=SWEEP, lw=2.2)
    c.axvspan(0, 20, color="#f3f3f3", lw=0)
    c.set(xlim=(0, 20), ylim=(-120, 15), xlabel="time in the sweep, \u00b5s", ylabel="error, kHz")
    c.set_xticks([0, 10, 20])
    c.grid(axis="y")
    c.text(10, -62, "not used:\nthe corner", fontsize=9.5, color=SOFT, ha="center", va="center", linespacing=1.25)
    d = fig.add_axes((0.74, 0.125, 0.23, 0.275))
    k = us >= 20
    d.plot(us[k][::20], e[k][::20], color=SWEEP, lw=1.6)
    d.set(xlim=(20, 1000), ylim=(-0.6, 0.6), xlabel="time in the sweep, \u00b5s")
    d.set_xticks([20, 250, 500, 750, 1000])
    d.set_yticks([-0.5, 0, 0.5])
    d.grid(axis="y")
    d.text(980, 0.42, "rms %.2f kHz of 265,000" % use.std(), fontsize=10, ha="right", va="center")
    c.set_title("2  With the loop: the error from a straight line", pad=8)
    G.head(fig, "The sweep is a straight line because a loop holds it to the clock, not because the oscillator is straight",
           "A crooked sweep smears every echo. From the corner on, the loop is within 10 kHz after 7 \u00b5s and within %.2f kHz after 20 (simulated, sim/pll_sweep.py)." % np.abs(use).max(), x=0.03)
    G.save(fig, "loop", OUT)
    return dict(rms=use.std(), worst=np.abs(use).max())


def timing():
    """One clock for everything, and what happens in the 100 microseconds between two sweeps."""
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    per, T, back = R.PRI * 1e6, R.T * 1e6, 31.25
    # ---- four sweeps
    a = fig.add_axes((0.14, 0.50, 0.83, 0.33))
    n = 4
    t = np.linspace(0, n * per, 4000)
    ph = t % per
    f = np.where(ph < T, ph / T, np.where(ph < T + back, 1 - (ph - T) / back, 0.0))
    rows = [("frequency", 4), ("amplifier", 3), ("antenna", 2), ("samples kept", 1), ("packets", 0)]
    for name, r in rows:
        a.text(-0.012, r * 1.25 + 0.42, name, transform=a.get_yaxis_transform(), ha="right", va="center", fontsize=10.5)
    a.plot(t, 4 * 1.25 + 0.85 * f, color=SWEEP, lw=2.2)
    a.text(8, 4 * 1.25 + 0.95, "5920 MHz", fontsize=8.8, color=SOFT, va="center"), a.text(per * n + 10, 4 * 1.25, "5655", fontsize=8.8, color=SOFT, va="center", clip_on=False)
    for k in range(n):
        x0 = k * per
        a.fill_between([x0 - 11 if k else x0, x0 + T + 4], 3 * 1.25, 3 * 1.25 + 0.85, color=TINT_SW, lw=0)
        pol = "H" if k % 2 == 0 else "V"
        a.fill_between([x0, x0 + T + 5], 2 * 1.25, 2 * 1.25 + 0.85, color=TINT_SW if pol == "H" else "#dbe9fb", lw=0)
        a.text(x0 + T / 2, 2 * 1.25 + 0.42, "sends %s" % pol, ha="center", va="center", fontsize=10.5, color="#0d3f7c")
        a.text(x0 + T / 2, 3 * 1.25 + 0.42, "on", ha="center", va="center", fontsize=10.5, color="#0d3f7c")
        a.fill_between([x0, x0 + 1008], 1 * 1.25, 1 * 1.25 + 0.85, color="#d9f2ec", lw=0)
        a.text(x0 + T / 2, 1 * 1.25 + 0.42, "both receivers, I and Q", ha="center", va="center", fontsize=10.5, color="#00664f")
        for j in range(21):
            a.fill_between([x0 + (j + 1) * 48 + 3, x0 + (j + 2) * 48], 0, 0.85, color="#c9ced4", lw=0)
    a.set(xlim=(0, n * per), ylim=(-0.15, 6.2), yticks=[])
    a.set_xticks([k * per for k in range(n + 1)], ["%.1f ms" % (k * per / 1000) for k in range(n + 1)])
    a.spines["left"].set_visible(False)
    a.set_title("1  Four sweeps: %d a second, H and V by turns, 21 packets of 160 samples each" % round(1 / R.PRI), pad=8)
    # ---- the gap
    b = fig.add_axes((0.14, 0.09, 0.83, 0.26))
    b.set(xlim=(T - 12, per + 8), ylim=(-0.2, 4.4), yticks=[])
    b.spines["left"].set_visible(False)
    ev = [(T, T + 4, "attenuator to 31.75 dB", 3, LEAK), (T + 4, T + 5.3, "", 3, LEAK), (T, T + back, "back to 5655 MHz", 1, SWEEP)]
    steps = [(T, "sweep ends"), (T + 4.0, "amplifier off"), (T + 5.3, "antenna switched"), (T + back, "back at the start"), (per - 11, "amplifier on"), (per - 8, "attenuator to its setting"), (per, "next sweep starts")]
    lanes = {"attenuator": 3.3, "amplifier": 2.2, "oscillator": 1.1}
    b.fill_between([T - 12, T + 1.0], 3.3, 3.3 + 0.75, color=TINT_SW, lw=0), b.fill_between([per - 8, per + 8], 3.3, 3.3 + 0.75, color=TINT_SW, lw=0)
    b.fill_between([T + 1.0, per - 8], 3.3, 3.3 + 0.75, color="#fbe3ec", lw=0)
    b.text((T + 1 + per - 8) / 2, 3.3 + 0.37, "at 31.75 dB: nothing reaches the amplifier", ha="center", va="center", fontsize=10, color="#8e1f47")
    b.fill_between([T - 12, T + 4.0], 2.2, 2.2 + 0.75, color=TINT_SW, lw=0), b.fill_between([per - 11, per + 8], 2.2, 2.2 + 0.75, color=TINT_SW, lw=0)
    b.fill_between([T + 4.0, per - 11], 2.2, 2.2 + 0.75, color="#f1f1f1", lw=0)
    b.text((T + 4 + per - 11) / 2, 2.2 + 0.37, "off, and the H/V switch moves while it is", ha="center", va="center", fontsize=10, color=SOFT)
    b.text(T - 11, 2.2 + 0.37, "on", ha="left", va="center", fontsize=10, color="#0d3f7c"), b.text(per + 7, 2.2 + 0.37, "on", ha="right", va="center", fontsize=10, color="#0d3f7c")
    x = np.linspace(T - 12, per + 8, 600)
    fr = np.where(x < T, 1 + (x - T) / T, np.where(x < T + back, 1 - (x - T) / back, np.where(x < per, 0.0, (x - per) / T)))
    b.plot(x, 1.1 + 0.75 * fr, color=SWEEP, lw=2.2)
    b.text(T + back + 4, 1.1 + 0.32, "back at the start in 31 \u00b5s, and then it waits: 69 \u00b5s to come to rest", fontsize=10, color=SWEEP, va="center")
    for name, y in lanes.items():
        b.text(-0.012, y + 0.37, name, transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=10.5)
    b.set_xticks([T, T + 20, T + 40, T + 60, T + 80, per], ["0", "20", "40", "60", "80", "100 \u00b5s after the sweep"])
    b.text(-0.012, 0.25, "the trigger", transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=10.5)
    b.plot([T - 12, per, per, per + 3, per + 3, per + 8], [0.05, 0.05, 0.55, 0.55, 0.05, 0.05], color=CLOCK, lw=2.0)
    b.text(per - 2, 0.3, "exactly 55,000 ticks of the clock after the last one", ha="right", va="center", fontsize=10, color=CLOCK)
    b.set_title("2  Between two sweeps: nothing is switched while the amplifier has a signal", pad=8)
    G.head(fig, "One 50 MHz clock steps the sweep, takes the samples and stamps the time", "So every sample has the same place in every sweep, and phase can be compared from sweep to sweep and from flight to flight.", x=0.03)
    G.save(fig, "timing", OUT)


def thin():
    """What the FPGA does to the samples: one side of zero, one sample in fifteen, a fourteenth of the bytes."""
    import ddc_design as DD
    dd = N.ddc_numbers()
    resp, mid, out, lo, hi = dd["resp"], dd["mid"], dd["out"], dd["lo"], dd["hi"]

    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    a = fig.add_axes((0.065, 0.13, 0.60, 0.585))
    f = np.linspace(-7e6, 11e6, 3600)
    y = 20 * np.log10(np.maximum(resp(f), 1e-7))
    lo, hi = dd["lo"], dd["hi"]
    flo, fhi = lo + 0.05e6, hi - 0.05e6                  # the band that gateware/dsp/ddc_design.py asks to be clean: the last 50 kHz at each end are the filter's skirt
    for k in (-2, -1, 1, 2, 3):                          # what a sample rate of 3.33 MS/s would lay on top of it
        a.axvspan((flo + k * out) / 1e6, (fhi + k * out) / 1e6, color="#fbe3ec", lw=0)
    a.axvspan(lo / 1e6, hi / 1e6, color="#e3f6f1", lw=0)
    a.plot(f / 1e6, y, color=INK, lw=2.0)
    a.axvline(0, color="#bdbdbd", lw=1.0)
    a.set(xlim=(-7, 11), ylim=(-112, 9), xlabel="frequency of the tone, MHz (I + jQ tells the two sides of zero apart)", ylabel="what the filter lets through, dB")
    a.set_yticks([0, -25, -50, -75, -100]), a.set_xticks([-6, -4, -2, 0, 2, 4, 6, 8, 10])
    a.grid(axis="y")
    a.text((lo + hi) / 2e6, -6.0, "kept: echoes\nfrom %.0f m\nto %.2f km" % (lo / SLOPE, hi / SLOPE / 1000), ha="center", va="top", fontsize=10, color="#00664f", linespacing=1.2)
    a.text(-3.6, -14, "no echo can lie on this side of zero.\nIts power is kept as one number\na sweep: a watch on interference", fontsize=9.6, color=SOFT, ha="center", va="top", linespacing=1.3)
    worst = -dd["folds"]
    a.text(7.6, -40, "tinted red: what would fold\non to the echoes at the new\nsample rate. All of it is\n%.0f dB down or more" % -worst, fontsize=9.6, color="#8e1f47", ha="center", va="center", linespacing=1.3)
    top = a.secondary_xaxis("top", functions=(lambda x: x * 1e6 / SLOPE / 1000, lambda x: x * 1000 * SLOPE / 1e6))
    top.set_xticks([0, 1, 2, 3, 4, 5, 6]), top.set_xlabel("distance, km", labelpad=7), top.spines["top"].set_visible(True)
    a.set_title("1  Turn %.3f MHz to zero, filter, keep one sample in %d" % (mid / 1e6, DD.R1 * DD.R2), pad=42)
    # ---- the bytes
    b = fig.add_axes((0.745, 0.13, 0.235, 0.585))
    raw, kept = dd["raw"], dd["kept"]
    rows = [("off the four converters", raw, BITS), ("a gigabit line carries", 118.0, "#c9ced4"), ("after the FPGA", kept, TONE)]
    for i, (name, v, colour) in enumerate(rows):
        yy = 2 - i
        b.barh(yy, v, height=0.46, color=colour, lw=0)
        b.text(0, yy + 0.33, name, fontsize=10.5, va="bottom", ha="left")
        b.text(v + 6, yy, "%.0f" % v if v > 50 else "%.1f" % v, fontsize=10.5, va="center", ha="left", weight="semibold")
    b.set(xlim=(0, 400), ylim=(-0.5, 2.75), yticks=[], xlabel="million bytes a second")
    b.set_xticks([0, 100, 200, 300])
    b.spines["left"].set_visible(False)
    b.set_title("2  The bytes", pad=42)
    G.head(fig, "The FPGA keeps the one band that can hold an echo: %.0f MB/s become %.1f" % (raw, kept),
           "Two receivers, each I and Q at 50 million samples a second, go in; %.2f million complex samples a second for each receiver come out, flat to 0.03 dB over the band." % (out / 1e6), x=0.03)
    G.save(fig, "thin", OUT)
    return dict(worst=-worst, raw=raw, kept=kept)


TINT_SW = "#cfe2f9"
ALL = dict(three=three, chain=chain, band=band, levels=levels, arms=arms, loop=loop, timing=timing, thin=thin)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        got = ALL[n]()
        if got:
            print("    " + ", ".join("%s %.1f" % kv for kv in got.items()))
