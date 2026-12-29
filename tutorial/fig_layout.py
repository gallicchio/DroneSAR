#!/usr/bin/env python3
"""Why the head's copper is as it is, picture by picture: python3 tutorial/fig_layout.py [line opening cans heat gates]  -> docs/images/board/, and SVG in docs/slides/.
Each picture is drawn from the script the design itself rests on; where a small solve is made here only to draw a field (the line's cross-section), it says so and is held
against the design's own figure. COMPUTED, NOT MEASURED."""
import math
import os
import sys

import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

import diagram as G
import draw as D
import fig_board as FB
import radar as R
from diagram import CLOCK, ECHO, SWEEP, TONE
from draw import INK, SOFT, plt

ROOT = os.path.dirname(R.HERE)
OUT = FB.OUT
for p in ("sim", os.path.join("sim", "em_lib"), os.path.join("sim", "field"), os.path.join("head", "gen")):
    sys.path.insert(0, os.path.join(ROOT, p))
CU, GLASS, MASK, GROUND = "#b87333", "#e9ecdf", "#2f7d4f", "#6f7780"
LEAK = "#d6336c"
BAND = (5.655, 5.920)

# ---------------------------------------------------------------- the line's cross-section
W, GAP, T_CU, H_PP, ER, ER_MASK = 0.32, 0.25, 0.035, 0.2104, 4.40, 3.80      # mm; head/gen/rfplan.py and sim/em_lib/xsec.py's stack
Z_DESIGN, LOSS_DESIGN = 50.6, 0.027                    # sim/em_lib/xsec.py, as docs/LAYOUT.md gives them


def cross_section(step=0.005, half=2.0, up=1.5, fill=True):
    """Laplace's equation over the line's cross-section by finite differences: (x, y, potential, permittivity, metal mask). The strip at 1 V, all ground at 0.
    A drawing aid: the design's impedance is the finite-element solver's (xsec.py); this one's is printed beside it."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as sl
    nx, ny = int(round(2 * half / step)) + 1, int(round((H_PP + up) / step)) + 1
    x, y = (np.arange(nx) - nx // 2) * step, np.arange(ny) * step - H_PP           # y = 0 is the laminate's top face, the plane In1 is at -H_PP
    X, Y = np.meshgrid(x, y)
    eps = np.ones((ny, nx))
    if fill:
        eps[Y < 0] = ER
        strip_or_pour = (np.abs(X) <= W / 2) | (np.abs(X) >= W / 2 + GAP)
        eps[(Y >= 0) & (Y < 0.0305) & ~strip_or_pour] = ER_MASK                    # mask on the laminate between the copper
        eps[(Y >= T_CU) & (Y < T_CU + 0.0152) & strip_or_pour] = ER_MASK           # and thinner on the copper
    strip = (np.abs(X) <= W / 2 + 1e-9) & (Y >= -1e-9) & (Y <= T_CU + 1e-9)
    ground = (np.abs(X) >= W / 2 + GAP - 1e-9) & (Y >= -1e-9) & (Y <= T_CU + 1e-9) | (Y <= -H_PP + 1e-9)
    fixed = strip | ground
    k = np.arange(nx * ny).reshape(ny, nx)
    I, J, V, diag = [], [], [], np.zeros(nx * ny)
    for a, b in ((k[:, :-1], k[:, 1:]), (k[:-1], k[1:])):
        ea, eb = eps.ravel()[a.ravel()], eps.ravel()[b.ravel()]
        g = 2 * ea * eb / (ea + eb)                                                # two cells in series
        I += [a.ravel(), b.ravel()]
        J += [b.ravel(), a.ravel()]
        V += [-g, -g]
        np.add.at(diag, a.ravel(), g), np.add.at(diag, b.ravel(), g)
    A = sp.csr_matrix((np.concatenate(V + [diag]), (np.concatenate(I + [np.arange(nx * ny)]), np.concatenate(J + [np.arange(nx * ny)]))), shape=(nx * ny, nx * ny))
    phi = np.zeros(nx * ny)
    phi[strip.ravel()] = 1.0
    free = ~fixed.ravel()
    phi[free] = sl.spsolve(A[free][:, free].tocsc(), -(A[free][:, ~free] @ phi[~free]))
    cap = 8.8541878128e-12 * float(phi @ (A @ phi))                                # F/m: the energy, twice, at one volt
    return x, y, phi.reshape(ny, nx), eps, strip, ground, cap


def line_numbers():
    """(impedance, effective permittivity, wavelength at 5.8 GHz in mm) from the two solves."""
    c0 = 299792458.0
    full, air = cross_section()[-1], cross_section(fill=False)[-1]
    return 1 / (c0 * math.sqrt(full * air)), full / air, c0 / 5.7875e9 / math.sqrt(full / air) * 1e3


def line():
    x, y, phi, eps, strip, ground, cap = cross_section()
    z0, eeff, lam = line_numbers()
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    # ---- the stack
    a = fig.add_axes((0.03, 0.07, 0.29, 0.70))
    a.axis("off"), a.set(xlim=(0, 10), ylim=(-1.72, 0.22))
    import xsec
    rows = {"F.Cu": ("top", "parts and every 50 \u03a9 line", SWEEP), "In1.Cu": ("layer 2", "ground; open under parts", GROUND), "In2.Cu": ("layer 3", "control; receiver 1's tones", TONE),
            "In3.Cu": ("layer 4", "supplies; receiver 2's tones", TONE), "In4.Cu": ("layer 5", "ground", GROUND), "B.Cu": ("back", "ground; the calibration line", GROUND)}
    yy = 0.0
    for name, kind, t, _, _ in xsec.STACK:
        if kind == "cu":
            a.add_patch(Rectangle((0.3, yy - 0.030), 3.4, 0.030, fc=CU, ec="none", zorder=3))      # drawn 30 um thick, all of them, to be seen
            who, what, colour = rows[name]
            a.text(3.95, yy - 0.015, who, fontsize=9.6, weight="semibold", va="center")
            a.text(5.75, yy - 0.015, what, fontsize=9.2, va="center", color=SOFT)
            yy -= 0.030
        else:
            a.add_patch(Rectangle((0.3, yy - t), 3.4, t, fc=GLASS, ec="none", zorder=2))
            a.text(2.0, yy - t / 2, "%.2f mm" % t, fontsize=8.6, color="#7a8073", ha="center", va="center")
            yy -= t
    a.add_patch(Rectangle((0.3, -0.27), 3.4, 0.30, fc="none", ec=INK, lw=1.2, ls=(0, (4, 2)), zorder=5))
    a.annotate("", xy=(9.9, 0.12), xytext=(3.75, 0.12), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
    a.text(6.8, 0.17, "panel 2 is cut from here", fontsize=9.2, ha="center", va="bottom")
    a.text(0.3, yy - 0.10, "Six layers, 1.6 mm. Two of glass cloth and resin 0.2 mm thick,\nwith a ground just under each outer face.", fontsize=9.6, va="top", color=INK, linespacing=1.35)
    a.set_title("1  The stack", loc="left", pad=6, x=0.03)
    # ---- the field
    XM, YM = 1.08, 0.50
    b = fig.add_axes((0.355, 0.335, 0.62, 0.435))
    sel_x, sel_y = (np.abs(x) <= XM), (y <= YM)
    xs, ys, ph = x[sel_x], y[sel_y], phi[np.ix_(sel_y, sel_x)]
    ey, ex = np.gradient(-ph, ys, xs)
    mag = np.hypot(ex, ey)
    b.add_patch(Rectangle((-XM, -H_PP), 2 * XM, H_PP, fc=GLASS, ec="none", zorder=0))
    b.imshow(np.clip(mag / 6.0, 0, 1) ** 0.55, extent=(xs[0], xs[-1], ys[0], ys[-1]), origin="lower", cmap=D.cmap_to(SWEEP) if hasattr(D, "cmap_to") else "Blues", alpha=0.80, zorder=1, aspect="auto", vmin=0, vmax=1.15)
    seeds = [(u, T_CU + 0.012) for u in np.linspace(-W / 2 + 0.012, W / 2 - 0.012, 9)] + [(u, -0.012) for u in np.linspace(-W / 2 + 0.008, W / 2 - 0.008, 17)] + \
            [(s * (W / 2 + 0.012), v) for s in (-1, 1) for v in (0.006, 0.018, 0.030)]
    b.streamplot(xs, ys, ex, ey, start_points=seeds, color="white", linewidth=1.15, arrowsize=0.9, density=30, integration_direction="forward", zorder=2, broken_streamlines=False)
    for u0, u1, colour in ((-W / 2, W / 2, SWEEP), (-XM, -W / 2 - GAP, GROUND), (W / 2 + GAP, XM, GROUND)):
        b.add_patch(Rectangle((u0, 0), u1 - u0, T_CU, fc=colour, ec="none", zorder=4))
    b.add_patch(Rectangle((-XM, -H_PP - 0.0152), 2 * XM, 0.0152, fc=GROUND, ec="none", zorder=4))
    import stack as ST
    off = ST.LINE_W / 2 + ST.LINE_GAP + ST.VIA_D / 2 + 0.03                  # head/gen/copper.py's FENCE_OFF
    for s in (-1, 1):                                    # a via of the fence, where the cut passes through one
        b.add_patch(Rectangle((s * off - ST.VIA_DRILL / 2, -H_PP), ST.VIA_DRILL, H_PP + T_CU, fc=GROUND, ec="none", zorder=3.5))
        b.text(s * off, -H_PP / 2, "via", color="white", fontsize=9, ha="center", va="center", zorder=5)
    b.set(xlim=(-XM, XM), ylim=(-0.245, YM))
    b.set_aspect("equal"), b.axis("off")
    b.text(0, T_CU + 0.045, "the strip, %.2f mm" % W, fontsize=10, ha="center", va="bottom", color=INK, weight="semibold", zorder=6,
           bbox=dict(fc="white", ec="none", pad=2.0, alpha=0.85))
    for s, word in ((-1, "ground beside it"), (1, "ground beside it")):
        b.text(s * 0.80, T_CU + 0.045, word, fontsize=9.4, ha="center", va="bottom", color=INK, zorder=6, bbox=dict(fc="white", ec="none", pad=2.0, alpha=0.85))
    b.text(-XM + 0.02, -H_PP - 0.03, "the ground under it, %.2f mm below" % H_PP, fontsize=9.4, ha="left", va="top", color=INK)
    b.text(XM - 0.02, -H_PP - 0.03, "between them: glass cloth and resin, \u03b5 = %.1f" % ER, fontsize=9.4, ha="right", va="top", color=INK)
    b.text(XM - 0.03, YM - 0.03, "air", fontsize=9.4, ha="right", va="top", color=SOFT)
    b.set_title("2  The line's electric field, in a cut across it", loc="left", pad=6)
    notes = (("Why 0.32 mm", "With the ground 0.21 mm away, that\nwidth makes 50 \u03a9, which every chip\nhere expects. Wider would be less."),
             ("Why the ground stays whole", "The current comes back in the ground\nright under the strip. A slot there sends\nit round, and the line begins to radiate."),
             ("Why the vias", "Ground beside and ground below must\nstay one ground at 5.8 GHz: a via every\n2.4 mm, a twelfth of a wave, on both sides."))
    for i, (h, s) in enumerate(notes):
        fig.text(0.355 + 0.212 * i, 0.235, h, fontsize=10.4, weight="semibold", va="top")
        fig.text(0.355 + 0.212 * i, 0.198, s, fontsize=9.3, color=SOFT, va="top", linespacing=1.4)
    fig.text(0.355, 0.058, "White lines: the field, from strip to ground. This drawing's coarse solve gives %.0f \u03a9; the design's finer one, %.1f \u03a9 and %.3f dB lost per mm."
             % (z0, Z_DESIGN, LOSS_DESIGN), fontsize=8.6, color=SOFT, ha="left", va="center")
    G.head(fig, "A 50 \u03a9 line is a strip %.2f mm wide over a ground %.1f mm below it" % (W, H_PP),
           "The wave travels in the glass between the two. One wavelength there is %.0f mm: the board is three long, and its smallest parts a thirtieth." % 29, x=0.03)
    G.save(fig, "line", OUT)
    return dict(z0=z0, eeff=eeff, lam=lam)


from board_numbers import s_params                     # noqa: E402

OPEN_C = (93.55, 10.85, 95.50, 12.27)                    # the opening in layer 2 as built: sim/field/groups.py's case c


def opening():
    S = FB.shapes()
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    # ---- the copper
    a = fig.add_axes((0.03, 0.10, 0.40, 0.66))
    a.axis("off")
    x0, x1, y0, y1 = 90.4, 99.4, 8.4, 14.6
    sc = 100.0 / (x1 - x0)
    a.set(xlim=(0, 100), ylim=(0, sc * (y1 - y0))), a.set_aspect("equal")
    F = FB.Frame(a, -x0 * sc, sc * y1, sc)
    a.add_patch(Rectangle((0, 0), 100, sc * (y1 - y0), fc=FB.BASE, ec="none", zorder=0))
    cu = S["copper"]
    for k in ("F.Cu other", "F.Cu supply"):
        F.poly(cu.get(k, []), FB.COPPER, z=2)
    for k, c in (("F.Cu cal", SWEEP), ("F.Cu sweep", SWEEP), ("F.Cu echo", ECHO), ("F.Cu tone", TONE)):
        F.poly(cu.get(k, []), c, z=3)
    F.box(OPEN_C, fc="white", ec=INK, lw=1.4, ls=(0, (4, 2)), zorder=1.5)
    for ref, word, dx, dy, ha in (("D20", "a diode against static", 0, -1.2, "center"), ("R1431", "a tap for the\ncalibration signal", 0.75, 0.75, "left")):
        bx = S["parts"][ref]["box"]
        F.box(bx, fc="none", ec="#3b4248", lw=1.0, zorder=5)
        FB.label(F, (bx[0] + bx[2]) / 2 + dx, (bx[1] + bx[3]) / 2 + dy, word, fontsize=9.4, ha=ha, linespacing=1.2)
    FB.label(F, 97.6, 9.9, "the jack: from the\nreceive panel", fontsize=9.4, linespacing=1.2)
    FB.label(F, 91.7, 10.9, "to the filter", fontsize=9.4)
    FB.label(F, 93.35, 13.0, "layer 2 cut away\nunder both parts,\n%.2f by %.2f mm" % (OPEN_C[2] - OPEN_C[0], OPEN_C[3] - OPEN_C[1]), fontsize=9.4, linespacing=1.2, ha="right")
    a.set_title("1  The weakest signal on the board passes two parts", loc="left", pad=8)
    fig.text(0.03, 0.085, "A part's pad is wider than the line. Over a ground 0.2 mm below that is too much capacitance:\na dip in the line's impedance, and part of the echo turns back. With layer 2 cut away there,\nthe copper below is three times as far, and the dip all but goes.",
             fontsize=9.4, color=SOFT, va="top", linespacing=1.4)
    # ---- the curves
    b = fig.add_axes((0.515, 0.13, 0.455, 0.63))
    b.axvspan(*BAND, color="#e8f1fc", lw=0)
    out = {}
    for name, colour, lw, word in (("rx_none", LEAK, 2.2, "ground whole"), ("rx_c", SWEEP, 2.6, "ground cut away under the parts")):
        f, s11, s21 = s_params(name)
        k = (f >= 0.5) & (f <= 8.0)
        b.plot(f[k], 20 * np.log10(np.abs(s11[k])), color=colour, lw=lw)
        i = int(np.argmin(abs(f - 5.8)))
        out[name] = (-20 * math.log10(abs(s11[i])), -20 * math.log10(abs(s21[i])))
        b.text(7.95, 20 * math.log10(abs(s11[k][-1])) + 1.4, word, color=colour, fontsize=10, ha="right", va="bottom", weight="semibold")
    b.set(xlim=(0.5, 8.0), ylim=(-45, 0), xlabel="frequency, GHz", ylabel="what turns back, dB")
    b.set_yticks([0, -10, -20, -30, -40])
    b.grid(axis="y")
    b.text(sum(BAND) / 2, -43.5, "the sweep", fontsize=9.4, color=SWEEP, ha="center", va="bottom")
    for name, colour, dy, va in (("rx_none", LEAK, 2.2, "bottom"), ("rx_c", SWEEP, -2.4, "top")):
        rl, il = out[name]
        b.plot([5.8], [-rl], "o", ms=7, color=colour, mec="white", mew=1.5, zorder=5)
        b.text(5.62 if va == "bottom" else 5.98, -rl + dy, "%.1f %% turns back,\n%.2f dB lost in all" % (100 * 10 ** (-rl / 10), il), fontsize=9.6, ha="right" if va == "bottom" else "left", va=va, color=INK, linespacing=1.25)
    b.set_title("2  Solved in 3D, with and without the cut", loc="left", pad=8)
    won = out["rx_none"][1] - out["rx_c"][1]
    G.head(fig, "Cutting the ground away under two small parts wins back %.1f dB of every echo" % won,
           "Before the first amplifier a loss is a loss of sensitivity, decibel for decibel. Three shapes of the cut were solved in 3D; this is the one the board has.", x=0.03)
    G.save(fig, "opening", OUT)
    return dict(rl_whole=out["rx_none"][0], rl_cut=out["rx_c"][0], won=won)


def cans():
    import can_modes as CM
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    a = fig.add_axes((0.215, 0.14, 0.47, 0.60))
    names = sorted(CM.FRAMES, key=lambda n: CM.first_mode(*CM.FRAMES[n])[1])
    one = CM.first_mode(92.7, 33.0, 6.0)[1]             # one cover over all three frames' ground: the head's RF area, head/gen/place.py's SH1 to SH3
    more = [one / CM.first_mode(92.7, 33.0, 6.0)[0] * CM.C / 2 * math.sqrt((m / 92.7) ** 2 + (1 / 33.0) ** 2) for m in (2, 3)]   # two and three half waves along it
    rows = [("one cover over all of it", (92.7, 33.0), one, None)] + [(n[:-2], CM.FRAMES[n][:2], CM.first_mode(*CM.FRAMES[n])[1], [k for k, v in CM.CHOSEN.items() if v == n]) for n in names]
    a.axvspan(*BAND, color="#e8f1fc", lw=0)
    a.axvline(CM.TOP * 1.1, color=SOFT, lw=1.0, ls=(0, (4, 3)))
    for i, (n, size, f, used) in enumerate(rows):
        y = len(rows) - 1 - i
        bad = f < CM.TOP * 1.1
        colour = SWEEP if used else LEAK if bad else "#aab2ba"
        a.plot([f], [y], "o", ms=11 if used else 8, color=colour, mec="white", mew=1.5, zorder=4)
        a.text(2.42, y, "%s" % n, fontsize=10, ha="right", va="center", weight="semibold" if used or used is None else "regular", color=INK if used or used is None else SOFT)
        a.text(2.56, y, "%.0f \u00d7 %.0f mm" % size, fontsize=9.2, ha="left", va="center", color=SOFT, clip_on=False)
        if used:
            a.text(f + 0.22, y, "used: " + " and ".join(used), fontsize=9.8, va="center", color=SWEEP, weight="semibold")
        if used is None:
            a.text(more[1] + 0.22, y, "rings at %.1f, %.1f and %.1f GHz: on both sides of the sweep" % (f, more[0], more[1]), fontsize=9.8, va="center", color=LEAK, bbox=dict(fc="white", ec="none", pad=1.5, alpha=0.9), zorder=5)
            a.plot(more, [y, y], "o", ms=8, color=LEAK, mec="white", mew=1.5, zorder=6)
    a.set(xlim=(3.4, 12.5), ylim=(-0.7, len(rows) - 0.3), yticks=[], xlabel="the cover's lowest resonance, GHz (with the board and its parts inside)")
    a.spines["left"].set_visible(False)
    a.text(sum(BAND) / 2, -0.62, "the sweep", fontsize=9.4, color=SWEEP, ha="right", va="bottom")
    a.text(CM.TOP * 1.1 + 0.06, -0.62, "must lie right of this line: 10 % over the band", fontsize=9, color=SOFT, ha="left", va="bottom")
    a.text(2.42, len(rows) - 0.36, "frame (Laird)", fontsize=9, color=SOFT, ha="right", va="bottom"), a.text(2.56, len(rows) - 0.36, "its size", fontsize=9, color=SOFT, ha="left", va="bottom")
    fig.text(0.735, 0.70, "A metal cover over a circuit\nis a cavity.", fontsize=11, weight="semibold", va="top", linespacing=1.3)
    fig.text(0.735, 0.615, "Its lowest resonance has half a wave\nacross each side. For an empty box:", fontsize=9.6, color=SOFT, va="top", linespacing=1.4)
    fig.text(0.735, 0.515, r"$f = \dfrac{c}{2}\sqrt{\dfrac{1}{a^2}+\dfrac{1}{b^2}}$", fontsize=13, va="top")
    fig.text(0.735, 0.40, "At that frequency the cover joins\nwhat it was meant to part: the\namplifier's output finds its input.\n\n(The board inside lowers it by 5 to 7 %.)\n\nSo each frame rings only above the\nband, and the walls between them are\nsoldered to ground all the way round.", fontsize=9.6, color=SOFT, va="top", linespacing=1.4)
    G.head(fig, "Three small shields and not one large one: a cover is a cavity, and it must not ring in the band",
           "The frames part the transmitter (half a watt) from the receivers (a tenth of a picowatt). One of 37 by 34 mm would ring in the middle of the sweep.", x=0.03)
    G.save(fig, "cans", OUT)
    return dict(one=one, tx=CM.first_mode(*CM.FRAMES[CM.CHOSEN["transmitter"]])[1], syn=CM.first_mode(*CM.FRAMES[CM.CHOSEN["synthesizer"]])[1])


def heat():
    import plate as PT
    from matplotlib.colors import LinearSegmentedColormap
    S = FB.shapes()
    warm = LinearSegmentedColormap.from_list("warm", ["#fff7ec", "#fdd49e", "#fc8d59", "#d7301f", "#7f0000"])
    cases = (("1  Stacked, with no plate: the heat has one face to leave by", (25, 5, 25, 250, False, False, False)),
             ("2  With the plate as drawn, glued to the back under the amplifier", (25, 8, 25, 250, False, True, True)))
    fig = plt.figure(figsize=(12.8, 6.6), dpi=D.DPI)
    res = [PT.solve(*c, field=True) for _, c in cases]
    lo, hi = 60.0, max(r[5].max() for r in res)
    out = {}
    for i, ((title, _), (mean, al, tj, ww, total, T)) in enumerate(zip(cases, res)):
        a = fig.add_axes((0.03 + 0.475 * i, 0.255, 0.44, 0.52))
        im = a.imshow(T, extent=(0, FB.BW, FB.BH, 0), cmap=warm, vmin=lo, vmax=hi, interpolation="bilinear", zorder=1)
        a.set(xlim=(-0.5, FB.BW + 0.5), ylim=(FB.BH + 0.5, -0.5)), a.set_aspect("equal"), a.axis("off")
        a.add_patch(FancyBboxPatch((0, 0), FB.BW, FB.BH, boxstyle="round,pad=0,rounding_size=1.5", fc="none", ec="#8d9a93", lw=1.2, zorder=3))
        for ref in ("U12", "U41", "U42", "U1", "U22", "U32", "U21", "U31", "U4"):
            bx = S["parts"][ref]["box"]
            a.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="none", ec=INK, lw=0.9, zorder=4))
        if i:
            st = PT.SET
            a.plot([0, st["east"], st["east"], st["foot_east"], st["foot_east"], 0], [st["north"], st["north"], st["south"], st["south"], FB.BH, FB.BH], color=INK, lw=1.3, ls=(0, (5, 3)), zorder=5)
            a.text(31, 12.5, "broken line: the plate behind,\n%.0f mm of aluminium" % st["t"], fontsize=9.2, ha="center", va="center", color=INK, linespacing=1.25, zorder=6)
            a.annotate("%.1f W leaves\nby a wing past\nthis edge" % ww, xy=(0.3, 31.5), xytext=(4.5, 31.5), fontsize=9.2, ha="left", va="center", color=INK, linespacing=1.25, zorder=6,
                       arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1))
        bx = S["parts"]["U12"]["box"]
        over = tj["U12"] > PT.TH.PARTS["U12"][4]
        a.annotate("the amplifier: %.0f \u00b0C inside" % tj["U12"] + ("\nover its limit of %d" % PT.TH.PARTS["U12"][4] if over else "\nits limit is %d" % PT.TH.PARTS["U12"][4]),
                   xy=((bx[0] + bx[2]) / 2, bx[3]), xytext=(24, 50.8), fontsize=10, ha="center", va="center", color=INK, weight="semibold", linespacing=1.3, zorder=7,
                   arrowprops=dict(arrowstyle="-", color=INK, lw=1.0, shrinkB=2), bbox=dict(fc="white", ec="none", pad=3.0, alpha=0.88))
        a.text(78, 50.8, "the board, on average\n%.0f \u00b0C" % mean, fontsize=9.6, ha="center", va="center", color=INK, linespacing=1.3, zorder=7, bbox=dict(fc="white", ec="none", pad=3.0, alpha=0.88))
        a.set_title(title, loc="left", pad=8)
        out["tj%d" % i], out["mean%d" % i] = tj["U12"], mean
    out["wing"], out["watts"] = res[1][3], res[1][4]
    c = fig.add_axes((0.36, 0.165, 0.28, 0.022))
    fig.colorbar(im, cax=c, orientation="horizontal")
    c.set_xlabel("temperature of the board, \u00b0C, in air at %d \u00b0C" % PT.AIR, fontsize=9.6)
    c.tick_params(labelsize=9)
    G.head(fig, "%.1f W of heat on a board the size of a playing card: a plate on the back keeps the amplifier %.0f \u00b0C cooler" % (res[1][4], res[0][2]["U12"] - res[1][2]["U12"]),
           "%.1f W of it is the amplifier's at 250 mW, and %.1f W at 100: it is a linear one, and idles. The digitizer stands 11 mm behind the head, so the back has little air of its own." % (PT.TH.PA[250][1], PT.TH.PA[100][1]), x=0.03)
    G.save(fig, "heat", OUT, vector=False)
    return out


def gates():
    """How the board is made and what stands between each step and the order. The counts are read from the scripts themselves."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import gates as GT
    n_head = sum(1 for g in GT.GATES if g[0] in ("head", "both"))
    gen = [f for f in os.listdir(os.path.join(ROOT, "head", "gen")) if f.endswith(".py")]
    lines = sum(len(open(os.path.join(ROOT, "head", "gen", f), encoding="utf-8").readlines()) for f in gen)
    sheets = len([f for f in os.listdir(os.path.join(ROOT, "head", "hardware")) if f.endswith(".kicad_sch")])
    MAKE, CHECK, PROOF = SWEEP, "#2f7d4f", LEAK
    fig, ax = G.canvas()
    ax.text(5.0, 85.6, "No part of the board is drawn by hand: Python writes it, and each check has first caught a planted fault", fontsize=14.2, weight="semibold", va="center")
    ax.text(5.0, 80.9, "The head: %s lines of Python in %d files make %d schematic sheets, a six-layer board and the files a factory is sent. A change is made in the script, and everything after it is made again."
            % (format(lines, ","), len(gen), sheets), fontsize=9.9, color=SOFT, va="center")
    xs, w = [18.5, 49.0, 80.0, 111.0, 141.5], 26.0
    made = [("The circuit", "circuit.py", "every part, pin and net"), ("The sheets", "draw.py", "%d pages, for people" % sheets), ("Three plans", "place, rfplan, copper", "places, 50 \u03a9 lines, the rest"),
            ("The board", "a KiCad file", "six layers, routed"), ("The order", "make_release.py", "what the factory gets")]
    top = [G.Box(ax, x, 66.5, w, 13.0, *m, colour=MAKE) for x, m in zip(xs, made)]
    for l, r in zip(top, top[1:]):
        G.wire(ax, [l.at("r"), r.at("l")], MAKE)
    asks = [("Its own check", "pins against the data sheets;\nsupplies, levels, what is\nleft open"), ("The same circuit?", "KiCad's list of nets against\nthe model's; its rule check;\ntexts that overlap"),
            ("Each line as planned", "every 50 \u03a9 line against its\nplan: width, ground beside\nand below, the launches"),
            ("%d gates" % n_head, "KiCad's rules; etching and\nmask as a factory makes them;\nsupply drop; heat; RF copper"), ("Read back", "the order's own Gerbers and\ndrill file against the circuit,\nas a tester would see them")]
    low = []
    for x, (h, s) in zip(xs, asks):
        ax.add_patch(FancyBboxPatch((x - w / 2, 34.5), w, 19.0, boxstyle="round,pad=0,rounding_size=1.3", fc="#eef6f0", ec=CHECK, lw=1.6, zorder=3))
        ax.text(x, 50.0, h, fontsize=10.8, weight="semibold", ha="center", va="center", zorder=4)
        ax.text(x, 42.6, s, fontsize=8.7, color=SOFT, ha="center", va="center", linespacing=1.32, zorder=4)
        low.append(x)
    for x in xs:
        G.wire(ax, [(x, 60.0), (x, 53.5)], CHECK, lw=2.0)
    ax.text(5.5, 57.0, "is it right?", fontsize=9.6, color=CHECK, ha="left", va="center", weight="semibold")
    # ---- the proofs
    ax.add_patch(FancyBboxPatch((5.5, 7.0), 118.5, 18.0, boxstyle="round,pad=0,rounding_size=1.3", fc="#fdf0f4", ec=PROOF, lw=1.6, zorder=3))
    ax.text(8.0, 21.4, "Does the check itself work? Plant a fault and see.", fontsize=11, weight="semibold", va="center", zorder=4)
    ax.text(8.0, 13.2, "For each check a fault is put into a copy of the board, the circuit or the order: a track cut, two pins exchanged,\na part a quarter turn round. The check must find it, or the check is mended.\nThe first time this was run on the circuit's own check, eight of ten faults passed unseen.",
            fontsize=8.9, color=SOFT, va="center", linespacing=1.45, zorder=4)
    for x in xs[:4]:
        G.wire(ax, [(x, 25.0), (x, 34.5)], PROOF, lw=2.0, dashed=True)
    G.wire(ax, [(121.0, 25.0), (121.0, 29.5), (134.5, 29.5), (134.5, 34.5)], PROOF, lw=2.0, dashed=True)       # the order's check has its planted faults too: tools/plotted.py --planted
    ax.add_patch(FancyBboxPatch((128.5, 7.0), 26.0, 18.0, boxstyle="round,pad=0,rounding_size=1.3", fc="#f4f6f8", ec="#8a939c", lw=1.6, zorder=3))
    ax.text(141.5, 21.4, "And a fresh reader", fontsize=11, weight="semibold", va="center", ha="center", zorder=4)
    ax.text(141.5, 13.2, "Other AI models get the order's\nfiles and nothing else. Two found\na regulator a quarter turn off its\npads: every gate had passed it.", fontsize=8.5, color=SOFT, va="center", ha="center", linespacing=1.4, zorder=4)
    G.wire(ax, [(148.0, 25.0), (148.0, 34.5)], "#8a939c", lw=2.0, dashed=True)
    ax.text(154.5, 3.6, "DroneSAR \u00b7 %d gates for both boards run side by side in half a minute (tools/gates.py)" % len(GT.GATES), fontsize=8.5, color="#9a9a9a", ha="right", va="center")
    G.save(fig, "gates", OUT)
    return dict(gates_head=n_head, gates=len(GT.GATES), lines=lines, files=len(gen), sheets=sheets)


ALL = dict(line=line, opening=opening, cans=cans, heat=heat, gates=gates)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        r = ALL[n]()
        if r:
            print("    " + ", ".join("%s %.3g" % kv for kv in r.items()))
