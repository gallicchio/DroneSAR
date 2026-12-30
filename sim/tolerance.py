#!/usr/bin/env python3
"""Every assumed number of both circuits, tried at the limits its parts' data sheets allow.

    EM=~/.local/micromamba/envs/em/bin/python
    $EM sim/tolerance.py             every block: typical, worst found, limit, PASS or the shortfall by name (20 s, four processes)
    $EM sim/tolerance.py loop        one block: loop, levels, baseband, supplies, digitizer
    $EM sim/tolerance.py --plot      also docs/images/tol_*.png
    $EM sim/tolerance.py --n 500     fewer Monte Carlo boards (2000 by default)

The other scripts of sim/ answer "does it work with typical parts?". This one asks what the first boards may be: each part anywhere its
data sheet allows, the board at -40 and at +85 C, the sweep at both of its ends. COMPUTED, NOT MEASURED.

How it is made. The models are the existing scripts', imported and driven with other numbers: pll_sweep (the loop), level_plan (levels and
noise), if_stability (the baseband amplifiers), digitizer_frontend and digitizer_power. Nothing of theirs is copied but four lines of
pll_sweep.main() that turn a sweep's error into a false echo, which are inside its main() and cannot be called (marked where they stand).
Two kinds of trial: CORNERS, every part at one end of its range at once, which nobody will ever hold in the hand and which bounds what
can happen; and a MONTE CARLO of boards with every part drawn between its limits (evenly, or from a triangle where the data sheet has a
typical value too), which says what is likely and is wider than a real lot. "Worst" in the
tables is the worst corner unless it says "of 100 boards, 95", which is the Monte Carlo.

Every limit names the data sheet and the table or page. Where a data sheet gives a typical value and no limit, the spread used is an
ASSUMPTION and the table says so: those lines are the list of what the first board has to answer (docs/reviews/2026-12-28-circuit.md).
"""
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "head", "gen"))
import pll_sweep as P                                                   # noqa: E402
import level_plan as LP                                                 # noqa: E402

C0 = 299792458.0
ROWS = []                                               # (block, what, typical, worst, limit, ok at typical, ok at worst, source)
NOTES = []


def row(block, what, typ, worst, limit, ok_typ, ok_worst, src):
    ROWS.append((block, what, typ, worst, limit, bool(ok_typ), bool(ok_worst), src))


def note(block, text):
    NOTES.append((block, text))


# =====================================================================================================================================
# 1. The sweeping loop: LMX2491, HMC431LP4E, OPA1611 and seven passive parts
# =====================================================================================================================================
# What each part may be. (low, high) as factors of the drawn value unless a unit is named.
#   LMX2491 SNAS711A table 6.6: the pump's current is typical only (0.1 mA a step, 16 steps here), its mismatch "5 %" typical only.
#   HMC431LP4E v04.1106: the tuning curve is a picture of one part at three temperatures (page 11-85); the table gives "5.5 - 6.1 GHz"
#     and no limit of slope or of frequency at a voltage. What its range implies is on the next lines.
#   OPA1611 SBOS450C table 6.4: gain-bandwidth 40 MHz at a gain of 1 (80 at 100), slew 27 V/us: typical only.
#   The passives are what head/gen/passive_codes.json names: resistors 1 % (F), C0G capacitors 5 % (J).
ICP = (0.80, 1.20)                                      # ASSUMED +-20 %
KV_SCALE = (0.80, 1.20)                                 # ASSUMED +-20 % of the pictured slope, about the middle of the band
# How far a part's whole curve may lie from the pictured one. The table promises 5.5 to 6.1 GHz inside 0 to 10 V; the picture reaches
# 5.18 GHz at 0 V cold and 6.25 GHz at 10 V hot. So the maker allows himself 150 MHz at the top (6.25 - 6.10) before a part fails its
# own table: that is the corner. The Monte Carlo takes +-100 MHz. Both are readings of the sheet, not figures in it.
F_OFFSET_CORNER, F_OFFSET_MC = 150e6, 100e6
GBW = (28e6, 56e6)                                      # ASSUMED -30 %, +40 % of 40 MHz
TOL_R, TOL_C = 0.01, 0.05
C3_STRAY = (0.0, 30e-12)                                # the oscillator's tuning pin: its capacitance is not in the sheet. ASSUMED 0 to 30 pF
CIN_STRAY = (5e-12, 15e-12)                             # the pump's pin, the op amp's input (8 pF across, 2 pF to ground: its table), pads
TEMPS = (-40.0, 25.0, 85.0)
V_PIVOT = 4.0                                           # V: the slope is scaled about this point of the curve (5.815 GHz at 25 C)
RETRACE = 31.25e-6                                      # firmware/dronesar_head/lmx2491.py: back=3125 cycles of 10 ns (the documents' tables say 30 us)
PM_LEAST, SETTLE_MOST, DUTY_MOST = 45.0, 20e-6, 0.80    # ours: 45 degrees; the 20 us that HEAD_INTERFACE.md's rule 6 drops; no cycle slip
BAND_LOW = 5650e6


class Loop(P.Loop):
    """pll_sweep's loop with the two parts at the pump's pin made variable too (R301, C301: its z() has them as defaults)."""

    def __init__(self, rin=49.9, cin=100e-12, **kw):
        super().__init__(**kw)
        self.rin, self.cin = rin, cin

    def z(self, s, rin=None, cin=None):
        return super().z(s, self.rin, self.cin)

    def opamp_margin(self, rin=None, cin=None, cpar=10e-12):
        return super().opamp_margin(self.rin, self.cin, cpar)


NOMINAL = dict(icp=1.6e-3, r2=620.0, c2=4.7e-9, c1=82e-12, r3=100.0, c3=330e-12, rin=49.9, cin=100e-12)


def vco_curve(temp, offset=0.0, scale=1.0):
    """The oscillator's pictured curve at a temperature between its three, moved by `offset` Hz and its slope stretched by `scale`."""
    a, b, w = ("-40 C", "+25 C", (temp + 40.0) / 65.0) if temp <= 25.0 else ("+25 C", "+85 C", (temp - 25.0) / 60.0)
    f = P.FV[a] * (1 - w) + P.FV[b] * w
    f0 = float(np.interp(V_PIVOT, P.VT, f))
    return f0 + scale * (f - f0) + offset


def board(u, corner=False):
    """One board from a vector of numbers in 0..1: (loop's values, oscillator's temperature, offset, slope, op amp's gain-bandwidth)."""
    it = iter(u)

    def pick(lo, hi):
        return lo + (hi - lo) * next(it)

    v = dict(NOMINAL)
    v["icp"] *= pick(*ICP)
    for k, tol in (("r2", TOL_R), ("r3", TOL_R), ("rin", TOL_R), ("c2", TOL_C), ("c1", TOL_C), ("c3", TOL_C), ("cin", TOL_C)):
        v[k] *= pick(1 - tol, 1 + tol)
    v["c3"] += pick(*C3_STRAY)
    v["cin"] += pick(*CIN_STRAY)
    off = F_OFFSET_CORNER if corner else F_OFFSET_MC
    return v, pick(TEMPS[0], TEMPS[-1]), pick(-off, off), pick(*KV_SCALE), pick(*GBW)


NVAR = 14


def settle_linear(loop, kv, n, t_end=120e-6):
    """Seconds after the sweep's start until the frequency stays within 10 kHz of where it ends up, and the error at the start left
    over from the retrace, by the linear loop: the three corners of pll_sweep.target() (up to down, down to flat, flat to up), each a
    change of slope whose error is the inverse transform of 1 / (s^2 (1 + G))."""
    fs, m = 50e6, 1 << 15
    f = np.fft.rfftfreq(m, 1 / fs)
    f[0] = f[1] * 1e-3
    g = loop.open(f, kv, n)
    s = 2j * np.pi * f
    h = np.fft.irfft(1.0 / (s * s * (1 + g)), m) * fs                   # Hz of error per Hz/s of slope change, at t = k / fs
    t = np.arange(m) / fs
    up = (P.F_HI - P.F_LO) / P.T_SWEEP
    down = (P.F_HI - P.F_LO) / RETRACE
    k = int(round(t_end * fs))
    tt = t[:k]
    e = up * np.interp(tt, t, h) + down * np.interp(tt + P.T_GAP - RETRACE, t, h) - (up + down) * np.interp(tt + P.T_GAP, t, h)
    e = e - e[-1]
    bad = np.nonzero(np.abs(e) > 10e3)[0]
    # the way back: the frequency is its target less this error; lowest after the corner from down to flat
    t2 = t[:int(round((P.T_GAP - RETRACE) * fs))]
    back = down * np.interp(t2, t, h) - (up + down) * np.interp(t2 + RETRACE, t, h)
    return (bad[-1] + 1) / fs if len(bad) else 0.0, float(P.F_LO - back.max())


def loop_figures(u, corner=False):
    """What the linear model says of one board: least phase margin and where, bandwidths, peaking, settling, the pump's duty in the
    retrace, the tuning voltages the sweep needs, the op amp's own margin, the noise at 1 MHz."""
    v, temp, off, scale, gbw = board(u, corner)
    P.OP_GBW = gbw
    P.OP_EN = 1.5e-9 if corner else 1.1e-9              # OPA1611 6.4: 1.1 nV/rtHz typical, 1.5 at most (1 kHz)
    P.FV["tol"] = vco_curve(temp, off, scale)
    lp = Loop(**v)
    out = dict(temp=temp, off=off, scale=scale, gbw=gbw, **v)
    pm, bw, pk = [], [], []
    for fc in (5.655, 5.7875, 5.920):
        kv, n, b, m, p = P.linear(lp, fc, "tol")
        pm.append(m), bw.append(b), pk.append(p)
        if fc == 5.655:
            kv0, n0 = kv, n
    out.update(pm=min(pm), bw_lo=min(bw), bw_hi=max(bw), peak=max(pk), kv_lo=kv0)
    out["settle"], out["low"] = settle_linear(lp, kv0, n0)
    # the pump's duty in the retrace is the phase error of a loop following a ramp: slope / (lim s^2 G), in cycles
    g0 = lp.open(np.array([100.0]), kv0, n0)[0]
    out["duty"] = abs((P.F_HI - P.F_LO) / RETRACE / n0 / (g0 * (2j * math.pi * 100.0) ** 2))
    vv, ff, _ = P.tuning("tol")
    out["v_lo"], out["v_hi"] = float(np.interp(P.F_LO - 4e6, ff, vv)), float(np.interp(P.F_HI, ff, vv))
    out["op_pm"] = lp.opamp_margin()[0]
    nz = P.noise(lp, np.array([1e5, 1e6]), temp="tol")["total"]
    out["pn100k"], out["pn1m"] = float(nz[0]), float(nz[1])
    return out


def loop_run(args):
    """One sweep and its retrace in time, by pll_sweep.run(): (name, lowest frequency, settled, rms error, false echo at 300 and
    1500 m, pump duty in the sweep and in the retrace, the op amp's output range)."""
    name, u, corner = args
    v, temp, off, scale, gbw = board(u, corner)
    P.OP_GBW = gbw
    P.FV["tol"] = vco_curve(temp, off, scale)
    lp = Loop(**v)
    t, fe, d, vo = P.run(lp, temp="tol", retrace=RETRACE)
    n1 = int(round((P.T_SWEEP + P.T_GAP) * P.F_PD))
    ns = int(round(P.T_SWEEP * P.F_PD))
    # the next lines are pll_sweep.main()'s own reduction, which is inside its main() and cannot be called
    fe2 = fe[n1:n1 + ns]
    fe2m = fe2 - np.median(fe2[ns // 2:])
    bad = np.nonzero(np.abs(fe2m) > 10e3)[0]
    settle = (bad[-1] + 1) / P.F_PD if len(bad) else 0.0
    use = fe2m[int(20e-6 * P.F_PD):]
    low = (P.target(t, RETRACE) + fe)[n1 + ns:].min()
    x = np.linspace(-1, 1, len(use))
    res = use - np.polyval(np.polyfit(x, use, 1), x)
    # here its main() takes the largest line of the phase error's spectrum. The same, with a Hann window so that a slow bend does not
    # leak over the whole spectrum, and split: lines 1 to 5 lie inside the image's own point response and its first side lobes
    # (a slow bend of the sweep widens the point a little); a line farther out is an echo where there is none.
    ph = 2 * math.pi * res * (2 * 1500.0 / C0)
    sp = np.abs(np.fft.rfft((ph - ph.mean()) * np.hanning(len(ph)))) / len(ph) * 2
    near, far = sp[:6].max(), sp[6:].max()
    ghost = [20 * math.log10(max(x / 2, 1e-12)) for x in (near, far)]
    return dict(name=name, low=low, settle=settle, rms=use.std(), near=ghost[0], far=ghost[1],
                duty_sweep=float(np.median(np.abs(d[n1:n1 + ns]))), duty_back=float(np.abs(d[n1 + ns:]).max()),
                vo_lo=float(vo[n1:].min()), vo_hi=float(vo[n1:].max()), temp=temp, off=off)


def _mid(n=NVAR):
    return [0.5] * n


def named_corner(**kw):
    """A vector for board(): 0.5 everywhere, and the named variables at 0 or 1."""
    order = ("icp", "r2", "r3", "rin", "c2", "c1", "c3", "cin", "c3_stray", "cin_stray", "temp", "off", "scale", "gbw")
    u = _mid()
    for k, x in kw.items():
        u[order.index(k)] = x
    return u


# the corners that make the loop as fast as it can be, and as slow: every variable that raises the loop's gain or takes phase away
FAST = dict(icp=1, r2=1, c2=0, c1=1, c3=1, c3_stray=1, r3=1, cin=1, cin_stray=1, rin=1, temp=0, off=1, scale=1, gbw=0)
SLOW = dict(icp=0, r2=0, c2=1, c1=0, c3=0, c3_stray=0, r3=0, cin=0, cin_stray=0, rin=0, temp=1, off=0, scale=0, gbw=1)


def loop_block(pool, n_mc, rng):
    blk = "1 the sweeping loop"
    typ = loop_figures(_mid())
    # every corner of the nine variables that matter, the rest at the end that takes phase away
    keys = ("icp", "c2", "c1", "r2", "temp", "off", "scale", "gbw", "c3")
    us = []
    for bits in range(1 << len(keys)):
        kw = dict(FAST)
        kw.update({k: (bits >> i) & 1 for i, k in enumerate(keys)})
        us.append(named_corner(**kw))
    corners = pool.starmap(loop_figures, [(u, True) for u in us], chunksize=16)
    mc = pool.map(loop_figures, [list(rng.random(NVAR)) for _ in range(n_mc)], chunksize=32)
    worst_pm = min(corners, key=lambda c: c["pm"])
    slow = max(corners, key=lambda c: c["settle"])
    runs = pool.map(loop_run, [("typical parts, 25 C", _mid(), False), ("typical parts, -40 C", named_corner(temp=0), False),
                               ("typical parts, +85 C", named_corner(temp=1), False),
                               ("the fastest corner", named_corner(**FAST), True), ("the slowest corner", named_corner(**SLOW), True),
                               ("least phase margin found", us[corners.index(worst_pm)], True)])
    q = lambda key, p: float(np.percentile([m[key] for m in mc], p))    # noqa: E731

    def where(c):
        return "%+.0f C, oscillator %+.0f MHz and slope x%.2f, pump x%.2f" % (c["temp"], c["off"] / 1e6, c["scale"], c["icp"] / NOMINAL["icp"])

    row(blk, "phase margin, least over the sweep", "%.0f deg" % typ["pm"], "%.0f deg (%s); of 100 boards 95 have %.0f or more" % (
        worst_pm["pm"], where(worst_pm), q("pm", 5)), ">= %.0f deg (ours)" % PM_LEAST, typ["pm"] >= PM_LEAST, worst_pm["pm"] >= PM_LEAST,
        "sim/pll_sweep.py linear(); spreads: LMX2491 6.6 (typical only), HMC431 11-85 (a picture)")
    row(blk, "loop bandwidth over the sweep", "%.0f to %.0f kHz" % (typ["bw_lo"] / 1e3, typ["bw_hi"] / 1e3),
        "%.0f to %.0f kHz at the corners; 90 of 100 boards within %.0f to %.0f" % (min(c["bw_lo"] for c in corners) / 1e3, max(c["bw_hi"] for c in corners) / 1e3,
                                                                              q("bw_lo", 5) / 1e3, q("bw_hi", 95) / 1e3), "none: it sets the next lines", True, True, "the same")
    worst_pk = max(c["peak"] for c in corners)
    row(blk, "peaking of the closed loop", "%.1f dB" % typ["peak"], "%.1f dB; 95 of 100 under %.1f" % (worst_pk, q("peak", 95)), "<= 3 dB (ours)", typ["peak"] <= 3, worst_pk <= 3, "the same")
    t_typ, t_worst = runs[0], max(runs, key=lambda r: r["settle"])
    row(blk, "settled to 10 kHz after the sweep's start", "%.1f us" % (t_typ["settle"] * 1e6),
        "%.1f us in time (%s); linear model, corners %.1f us, 95 of 100 boards %.1f us" % (t_worst["settle"] * 1e6, t_worst["name"], slow["settle"] * 1e6, q("settle", 95) * 1e6),
        "<= %.0f us (HEAD_INTERFACE.md rule 6 drops them)" % (SETTLE_MOST * 1e6), t_typ["settle"] <= SETTLE_MOST, max(t_worst["settle"], slow["settle"]) <= SETTLE_MOST, "sim/pll_sweep.py run()")
    lo = min(runs, key=lambda r: r["low"])
    out_mc = 100.0 * sum(m["low"] < BAND_LOW for m in mc) / len(mc)
    row(blk, "lowest frequency in the %.2f us way back" % (RETRACE * 1e6), "%.1f MHz" % (t_typ["low"] / 1e6),
        "%.1f MHz (%s); linear model: corners %.1f MHz, %.1f of 100 boards under 5650" % (lo["low"] / 1e6, lo["name"], min(c["low"] for c in corners) / 1e6, out_mc),
        ">= 5650 MHz, the band's edge", t_typ["low"] >= BAND_LOW, lo["low"] >= BAND_LOW and min(c["low"] for c in corners) >= BAND_LOW,
        "sim/pll_sweep.py run(); the amplifier sleeps and the attenuator is at 31.75 dB then (HEAD_INTERFACE.md)")
    gh = max(runs, key=lambda r: r["far"])
    row(blk, "false echo at 1500 m from the error left in the sweep, more than 5 cells from the true one", "%.0f dBc" % t_typ["far"], "%.0f dBc (%s)" % (gh["far"], gh["name"]),
        "<= -60 dBc (ours)", t_typ["far"] <= -60, gh["far"] <= -60, "sim/pll_sweep.py run(); its main()'s reduction with a Hann window")
    gh = max(runs, key=lambda r: r["near"])
    row(blk, "the same within 5 cells: a point at 1500 m made wider", "%.0f dBc" % t_typ["near"], "%.0f dBc (%s)" % (gh["near"], gh["name"]),
        "<= -40 dBc: under a Hann window's own side lobes (-31)", t_typ["near"] <= -40, gh["near"] <= -40, "the same")
    du = max(runs, key=lambda r: r["duty_back"])
    row(blk, "the pump's duty in the retrace", "%.0f %%" % (100 * t_typ["duty_back"]), "%.0f %% in time (%s); linear model, corners %.0f %%" % (
        100 * du["duty_back"], du["name"], 100 * max(c["duty"] for c in corners)), "< %.0f %%: a cycle slipped is a retrace lost" % (100 * DUTY_MOST),
        t_typ["duty_back"] < DUTY_MOST, max(du["duty_back"], max(c["duty"] for c in corners)) < DUTY_MOST, "the same")
    # the tuning voltage against the op amp. OPA1611 table 6.4: its gain is given for an output within 0.2 V of each rail into 10 kohm
    # (0.6 V into 2 kohm); here it drives R5311 and R5312, 150 kohm, and the filter. Its supply is 9V0: 8.74 to 9.38 V by
    # head/gen/circuit.py's own range for U43. pll_sweep.run() has no rails: its op amp's output is compared with them here.
    v_lo = min(min(c["v_lo"] for c in corners), min(r["vo_lo"] for r in runs))
    v_hi = max(max(c["v_hi"] for c in corners), max(r["vo_hi"] for r in runs))
    top = 8.74 - 0.2
    row(blk, "tuning voltage the sweep and its way back need", "%.2f to %.2f V" % (runs[0]["vo_lo"], runs[0]["vo_hi"]),
        "%.2f to %.2f V (oscillator +-%.0f MHz, -40 and +85 C)" % (v_lo, v_hi, F_OFFSET_CORNER / 1e6), "0.2 to %.2f V" % top, runs[0]["vo_lo"] > 0.2 and runs[0]["vo_hi"] < top,
        v_lo > 0.2 and v_hi < top, "OPA1611 SBOS450C 6.4: within 0.2 V of each rail into 10 kohm (its load here is 150 kohm); 9V0 at its least, 8.74 V (head/gen/circuit.py)")
    op = min(c["op_pm"] for c in corners)
    row(blk, "the op amp's own loop, phase left", "%.0f deg" % typ["op_pm"], "%.0f deg (gain-bandwidth %.0f to %.0f MHz, one pole)" % (op, GBW[0] / 1e6, GBW[1] / 1e6), ">= 45 deg",
        typ["op_pm"] >= 45, op >= 45, "sim/pll_sweep.py opamp_margin(); OPA1611 6.4: 40 MHz typical, no limit")
    # the pump's supply and the op amp's inputs, which rest at half of it: 5V_RX (5.0 V +-2.5 %, TPS7A4700 6.5) through R111 (10 ohm), which carries
    # the pump's supply current (10 mA typical at 1.6 mA of pump current, LMX2491 6.6; no limit there: 5 to 20 mA is ASSUMED) and the divider's
    # 0.25 mA; then R304 and R305, 10 kohm at 1 % each (head/gen/circuit.py lines 167 to 182).
    vcp = lambda v5, i: v5 - 10.0 * (i + v5 / 20e3)     # noqa: E731
    cp = (vcp(4.875, 0.020), vcp(5.0, 0.010), vcp(5.125, 0.005))
    ref = (cp[0] * 0.99 / 2.0, cp[1] / 2.0, cp[2] * 1.01 / 2.0)
    row(blk, "the op amp's inputs, at half the pump's supply", "%.2f V (the pump's supply %.2f V)" % (ref[1], cp[1]),
        "%.2f to %.2f V (the pump's supply %.2f to %.2f V)" % (ref[0], ref[2], cp[0], cp[2]), "2.0 to %.2f V; the pump's supply 5.25 V at most" % (8.74 - 2.0),
        2.0 < ref[1] < 8.74 - 2.0 and cp[1] < 5.25, ref[0] > 2.0 and ref[2] < 8.74 - 2.0 and cp[2] < 5.25,
        "OPA1611 SBOS450C 6.4: common mode (V-) + 2 V to (V+) - 2 V; LMX2491 SNAS711A 6.3: VCP from VCC to 5.25 V; its current at the pump's supply is typical only")
    pn = max(corners, key=lambda c: c["pn1m"])
    row(blk, "phase noise 1 MHz from the carrier", "%.0f dBc/Hz" % typ["pn1m"], "%.0f dBc/Hz (%s); 95 of 100 boards under %.0f" % (pn["pn1m"], where(pn), q("pn1m", 95)),
        "none: what it costs is in block 2", True, True, "sim/pll_sweep.py noise()")
    # the clock at the synthesizer: Y1 through R101 (33 ohm), R102 (150) and R103 (300) to OSCin. The oscillator's sheet is a picture with no
    # output levels in its text: a CMOS output between a tenth and nine tenths of its supply at the least is ASSUMED. Supply 3.3 V +-2 % (LP5907).
    k = 300.0 / (33.0 + 150.0 + 300.0)
    osc = (k * 0.8 * 3.3 * 0.98, k * 3.3, k * 3.3 * 1.02)
    row(blk, "the clock at the synthesizer's input", "%.2f V peak to peak" % osc[1], "%.2f to %.2f V" % (osc[0], osc[2]), "0.5 to %.2f V (Vcc - 0.5 V, Vcc at its least)" % (3.3 * 0.98 - 0.5),
        0.5 <= osc[1] <= 3.3 - 0.5, 0.5 <= osc[0] and osc[2] <= 3.3 * 0.98 - 0.5, "LMX2491 SNAS711A 6.6 (VOSCin); R101 to R103; the oscillator's levels ASSUMED")
    note(blk, "the clock's edges: %.1f V/ns at the synthesizer if the oscillator takes its 4 ns (its limit), where the synthesizer's best noise is quoted for 3 V/ns (6.6, note 1). "
              "No curve says what that costs: sim/pll_sweep.py takes the clock's own noise at its limit instead. Step 3 of the bring-up measures it." % (0.8 * osc[1] / 4.0))
    P.FV.pop("tol", None)
    P.OP_EN = 1.1e-9
    return dict(typ=typ, corners=corners, mc=mc, runs=runs, worst_pm=worst_pm)


# =====================================================================================================================================
# 2. The levels: from the oscillator to the antenna jack, to the mixers and to the synthesizer's own input; the receivers' noise
# =====================================================================================================================================
# Each part's gain in dB at 25 C: (least, typical, most, where from). The typical values are level_plan's own stage lists (imported),
# so a change there is a change here. A loss is a negative gain, so "least" is always the end that gives less signal.
# ASSUMED marks an end that no data sheet gives. Lines' losses are level_plan's estimates, +-0.2 dB.
def _lp(lst, word):
    return next(s for s in lst if word in s[0])


LV = {
    "vco": (-1.0, _lp(LP.SYNTH, "VCO")[1], 4.0, "HMC431LP4E v04.1106 table: -1 min, +2 typ dBm; no maximum: +4 ASSUMED (its curve: 2 to 3 dBm over tuning and temperature)"),
    "pad6": (-6.1, _lp(LP.SYNTH, "6 dB pad")[1], -5.9, "three 1 % resistors"),
    "buf": (18.5, _lp(LP.SYNTH, "buffer")[1], 22.5, "QPL9503 (2018-04-23) page 2, 5.5 GHz: 18.5 / 21.6 / 22.5 dB"),
    "buf_p1": (-1.0, 0.0, 1.0, "QPL9503: +19 dBm typical at 5.5 GHz and a curve, no limit: +-1 dB ASSUMED"),
    "bpf": (-0.85, _lp(LP.SYNTH, "band-pass")[1], -0.45, "DEA165538BT-2263A1-H (Ver. 1.6): 0.63 typ, 0.85 max at 25 C, 1.00 max from -40 to +90 C; least ASSUMED"),
    "line_s": (-0.2, 0.0, 0.2, "the lines between: estimate"),
    "split": (-6.15, _lp(LP.SYNTH, "resistive splitter")[1], -5.85, "three 16.5 ohm, 1 %, and the match of what they feed: estimate"),
    "split2": (-6.15, _lp(LP.LO, "resistive splitter")[1], -5.85, "the same"),
    "lo_bal": (-1.6, _lp(LP.LO, "balun")[1], -0.9, "HHM1907B1 (April 2015): 0.8 dB max; with level_plan's 0.5 dB of line, +-0.2"),
    "pad8": (-8.1, _lp(LP.TX, "8 dB pad")[1], -7.9, "three 1 % resistors"),
    "att": (-2.8, _lp(LP.TX, "step attenuator")[1], -1.9, "PE43711 DOC-84940-2 table 3, 4 to 6 GHz: 2.4 typ, 2.8 max; least ASSUMED"),
    "pa": (29.5, _lp(LP.TX, "PA,")[1], 36.0, "QPA9501 Rev. J page 2, 5800 MHz: 29.5 / 32 / 36 dB"),
    "pa_p1": (29.5, _lp(LP.TX, "PA,")[2], 34.0, "the same: 29.5 min, 33 typ dBm; most ASSUMED"),
    "lpf": (-1.2, _lp(LP.TX, "low-pass")[1], -0.4, "LFCN-6000: 1.2 dB max to 6 GHz; 0.5 at 5 and 0.7 at 6 GHz typical"),
    "sw": (-2.35, _lp(LP.TX, "four-way switch")[1], -1.5, "PE42442 DOC-33414-7 table 1, 6 GHz: 1.90 typ, 2.35 max; least ASSUMED"),
    "tx_line": (-0.6, _lp(LP.TX, "line and jack")[1], -0.2, "estimate"),
    "rx_line": (-0.6, _lp(LP.RX, "jack, line")[1], -0.2, "estimate"),
    "rx_bpf": (-0.85, _lp(LP.RX, "band-pass")[1], -0.45, "as the synthesizer's"),
    "lna": (18.5, _lp(LP.RX, "low-noise")[1], 22.5, "QPL9503 page 2"),
    "lna_nf": (1.3, _lp(LP.RX, "low-noise")[2], 0.7, "QPL9503 page 2: 0.9 typ, 1.3 max dB; best ASSUMED"),
    "rx_bal": (-1.3, _lp(LP.RX, "balun")[1], -0.7, "HHM1907B1: 0.8 dB max, and 0.2 dB of line"),
    "mix": (5.3, _lp(LP.RX, "demodulator")[1], 6.2, "ADL5380 Rev. C: 5.8 dB (table 1, 5800 MHz); its distribution, figure 70"),
    "mix_nf": (16.0, _lp(LP.RX, "demodulator")[2], 14.5, "ADL5380: 15.5 dB (table 1); its distribution at 25 C, figure 74"),
}
NOISY = ("lna_nf", "mix_nf")                            # for these the first number is the worst


def _lin(x, xs, ys):
    return float(np.interp(x, xs, ys))


# What temperature and the place in the sweep do, read off the data sheets' curves (pictures: each a typical part).
def qpl_gain(f, t):                                     # QPL9503 page 4, "Gain vs. Frequency" (to 7 GHz): 21.65 dB at its peak near 5.6 GHz, 20.85 at 5.92, 20.4 at 6.0,
    #                                                     about 18.9 at 6.24, 17.6 at 6.4; the -40 C curve 1.1 dB over it, the +105 C curve 0.8 under
    return _lin(f, (5.655, 5.92, 6.0, 6.24, 6.4), (0.0, -0.8, -1.25, -2.75, -4.0)) + _lin(t, (-40, 25, 105), (1.1, 0.0, -0.8))


def qpl_p1(f):                                          # page 4, "P1dB vs Frequency" (to 6 GHz; the three temperatures lie on each other here): 19.3 dBm at 5.5 GHz,
    #                                                     18.8 at 5.655, 18.1 at 5.8, 17.45 at 5.92, 17.1 at 6.0; drawn on past 6 GHz at the same slope (ASSUMED)
    return _lin(f, (5.5, 5.655, 5.8, 5.92, 6.0, 6.4), (19.3, 18.8, 18.1, 17.45, 17.1, 15.3))


def qpl_nf(t):                                          # page 4: 1.35 to 1.5 dB at +105 C where 0.95 at 25 C
    return _lin(t, (-40, 25, 85), (-0.2, 0.0, 0.35))


def bpf_t(f, t):                                        # its table: 0.15 dB more at the ends of -40 to +90 C; its curve: 0.8 dB at 6.3 GHz, 1.0 at 6.4
    return -0.15 * abs(t - 25) / 65 - _lin(f, (5.925, 6.2, 6.3, 6.4), (0.0, 0.0, 0.2, 0.4))


def pa_t(t):                                            # QPA9501 page 5, gain against frequency at three temperatures: flat over the sweep; 35, 32.5, 30 dB
    return _lin(t, (-40, 25, 85), (2.5, 0.0, -2.0))


def mix_gain(f, t):                                     # ADL5380 figure 33: 6.2 to 6.5 dB at -40 C, 4.8 dB at 5.9 GHz and +85 C
    return _lin(t, (-40, 25, 85), (0.6, 0.0, -0.8)) + _lin(f, (5.8, 5.9), (0.0, -0.2))


def mix_nf(f, t, lo):                                   # figure 37: 15.5 dB at 5.8 GHz, 16.3 at 5.9; 16.6 and 17.3 at +85 C. Figure 36, against the LO's level
    return _lin(f, (5.655, 5.8, 5.9, 5.92), (-0.5, 0.0, 0.8, 0.95)) + _lin(t, (-40, 25, 85), (-0.8, 0.0, 1.1)) + _lin(lo, (-12, -6, -3, 0, 6), (6.1, 2.7, 1.0, 0.0, -1.8))


def rapp(lin, p1):
    """An amplifier's output, for the output `lin` that a linear one would give and its output 1 dB point `p1`: equal to p1 when lin is
    1 dB over it, and never more than p1 + 2.2 dB (Rapp's curve with p = 2; the 2.2 dB to saturation is the curve's, an ESTIMATE for
    these parts). level_plan.chain() cuts off at p1 instead, which is kinder by up to 1 dB near p1."""
    return lin - 5 * math.log10(1 + 10 ** (0.2 * (lin - p1 - 2.165)))


def lv_parts(mode, rng=None):
    """One board's parts: 'typ', 'lo' (every part at the end that gives less signal and more noise), 'hi', or drawn ('mc': a triangle
    from least to most with its peak at the typical value)."""
    b = {}
    for k, (lo, typ, hi, _) in LV.items():
        if mode == "mc":
            a, c = min(lo, hi), max(lo, hi)
            b[k] = float(rng.triangular(a, min(max(typ, a + 1e-6), c - 1e-6), c))
        else:
            b[k] = {"typ": typ, "lo": lo, "hi": hi}[mode]
    if mode == "mc":                                    # the second receiver's parts and the third QPL9503 are other parts
        for k in ("lna", "lna_nf", "rx_bal", "mix", "mix_nf", "lo_bal", "rx_bpf", "rx_line"):
            lo, typ, hi, _ = LV[k]
            a, c = min(lo, hi), max(lo, hi)
            b[k + "2"] = float(rng.triangular(a, min(max(typ, a + 1e-6), c - 1e-6), c))
    return b


def lv_eval(b, f, t, att=4.0, r501=None, jack=False, rx=""):
    """Every level of one board at a frequency (GHz) and a temperature. rx="2": the second receiver's own parts."""
    o = {}
    o["vco"] = b["vco"]
    o["pad"] = o["vco"] + b["pad6"]
    lin = o["pad"] + b["buf"] + qpl_gain(f, t)
    o["buf"] = rapp(lin, qpl_p1(f) + b["buf_p1"])
    o["squeezed"] = lin - o["buf"]
    o["line"] = o["buf"] + b["bpf"] + bpf_t(f, t) + b["line_s"]
    keep = LP.FIN_TAP
    if r501:
        LP.FIN_TAP = r501
    taps, fin = LP.tap(jack)
    LP.FIN_TAP = keep
    o["fin"] = o["line"] + taps + fin
    o["split"] = o["line"] + taps + b["split"]
    o["lo"] = o["split"] + b["split2"] + b.get("lo_bal" + rx, b["lo_bal"])
    o["pa_in0"] = o["split"] + b["pad8"] + b["att"]
    o["pa_in"] = o["pa_in0"] - att
    o["pa"] = rapp(o["pa_in"] + b["pa"] + pa_t(t), b["pa_p1"])
    o["after"] = b["lpf"] + b["sw"] + b["tx_line"]
    o["jack"] = o["pa"] + o["after"]
    o["tx_pad"], o["lpf"], o["sw"], o["lo_split"] = o["split"] + b["pad8"], o["pa"] + b["lpf"], o["pa"] + b["lpf"] + b["sw"], o["split"] + b["split2"]
    g = lambda k: b.get(k + rx, b[k])                   # noqa: E731
    o["rx"] = [("line", g("rx_line"), -g("rx_line"), None, ""), ("band-pass", g("rx_bpf") + bpf_t(f, t), -g("rx_bpf") - bpf_t(f, t), None, ""),
               ("low-noise amplifier", g("lna") + qpl_gain(f, t), g("lna_nf") + qpl_nf(t), None, ""), ("balun", g("rx_bal"), -g("rx_bal"), None, ""),
               ("demodulator, ADL5380", g("mix") + mix_gain(f, t), g("mix_nf") + mix_nf(f, t, o["lo"]), None, "")]
    o["nf"], o["gain"] = LP.cascade(o["rx"])
    o["to_header"] = o["gain"] + LP.MIX_OPEN + LP.IF_GAIN_DB
    return o


def lv_leaky(o, ptx, isolation, tau, pll_1mhz):
    """level_plan.leaky() for this board: its receiver's stages and its loop's noise put in the module's place for the call."""
    keep = LP.RX, LP.MIX_NF, LP.PLL_1MHZ
    own = o["rx"][4][2] - LP.MIX_NF[0][1]
    LP.RX, LP.MIX_NF, LP.PLL_1MHZ = o["rx"], tuple((x, y + own) for x, y in keep[1]), pll_1mhz
    try:
        return LP.leaky(ptx, isolation, tau), ptx - isolation + sum(s[1] for s in o["rx"][:4])
    finally:
        LP.RX, LP.MIX_NF, LP.PLL_1MHZ = keep


def power_set(b, f, t, want):
    """The attenuator's setting (a multiple of 0.25 dB, 0 to 31.75) that gives `want` dBm at the jack or the nearest under it."""
    lo, hi = 0.0, 31.75
    if lv_eval(b, f, t, att=0.0)["jack"] < want:
        return 0.0, lv_eval(b, f, t, att=0.0)["jack"]
    while hi - lo > 0.25:
        mid = round((lo + hi) / 2 * 4) / 4
        if lv_eval(b, f, t, att=mid)["jack"] >= want:
            lo = mid
        else:
            hi = mid
    return lo, lv_eval(b, f, t, att=lo)["jack"]


F_LO_G, F_HI_G = P.F_LO / 1e9, P.F_HI / 1e9
FIN_WINDOW = (-5.0, 5.0)                                # LMX2491 SNAS711A table 6.6: PFin -5 to +5 dBm, single-ended, 500 to 6400 MHz
LO_WINDOW = (-6.0, 6.0)                                 # ADL5380 Rev. C table 1: LO input level -6 / 0 / +6 dBm
PA_IN_MOST = 5.0                                        # QPA9501 Rev. J page 2, absolute maximum: RF input +5 dBm
ISOLATION, LATE = 50.0, 4e-9                            # between the antennas: the plan's ASSUMED 50 dB (57 computed, antenna/PANEL_NUMBERS.md); the leads: estimate


def at_rail(temp, offset):
    """GHz the oscillator makes with the op amp's output at its upper rail (9V0 at its most, less 0.2 V)."""
    return float(np.interp(9.38 - 0.2, P.VT, vco_curve(temp, offset))) / 1e9


def levels_block(n_mc, rng, loop):
    blk = "2 the levels"
    typ = lv_parts("typ")
    lo_b, hi_b = lv_parts("lo"), lv_parts("hi")
    t_lo, t_hi = lv_eval(typ, F_LO_G, 25), lv_eval(typ, F_HI_G, 25)
    c_lo = lv_eval(lo_b, F_HI_G, 85)                    # least signal: every part at its least, hot, the top of the sweep
    c_hi = lv_eval(hi_b, F_LO_G, -40)                   # most
    mc = []
    for _ in range(n_mc):
        b = lv_parts("mc", rng)
        temp = float(rng.uniform(-40, 85))
        e = [lv_eval(b, F_LO_G, temp), lv_eval(b, F_HI_G, temp)]
        e2 = [lv_eval(b, F_LO_G, temp, rx="2"), lv_eval(b, F_HI_G, temp, rx="2")]
        hot = lv_eval(b, F_HI_G, 85)
        mc.append(dict(b=b, temp=temp, e=e, e2=e2, hot=hot))
    pct = lambda xs, p: float(np.percentile(xs, p))     # noqa: E731
    share = lambda xs: 100.0 * sum(xs) / len(xs)        # noqa: E731

    # --- the synthesizer's own input
    fin_mc = [min(m["e"][0]["fin"], m["e"][1]["fin"]) for m in mc]
    row(blk, "into the synthesizer's RF input, over the sweep", "%+.1f to %+.1f dBm" % (t_hi["fin"], t_lo["fin"]),
        "%+.1f dBm (every part at its least, +85 C, 5920 MHz) to %+.1f (at its most, -40 C); %.1f of 100 boards under -5 somewhere in the sweep, %.1f at +85 C" % (
            c_lo["fin"], c_hi["fin"], share([x < FIN_WINDOW[0] for x in fin_mc]), share([m["hot"]["fin"] < FIN_WINDOW[0] for m in mc])),
        "%+.0f to %+.0f dBm" % FIN_WINDOW, FIN_WINDOW[0] <= t_hi["fin"] and t_lo["fin"] <= FIN_WINDOW[1], FIN_WINDOW[0] <= c_lo["fin"] and c_hi["fin"] <= FIN_WINDOW[1],
        "LMX2491 SNAS711A 6.6 (PFin); sim/level_plan.py tap(); level_plan itself prints +0.5 dBm, with the buffer's 5.5 GHz gain all over the sweep")
    # --- the same when the tuning voltage is at the upper rail, which is where a loop that has lost count ends up
    f_typ, f_far = at_rail(25, 0.0), at_rail(-40, F_OFFSET_CORNER)      # cold and high is the farthest: the oscillator's curve lies higher cold
    r_far = lv_eval(typ, f_far, -40)["fin"]
    r_typ = lv_eval(typ, f_typ, 25)["fin"]
    r_lo = lv_eval(lo_b, at_rail(85, 0.0), 85)["fin"]
    r_mc = [lv_eval(m["b"], at_rail(m["temp"], 0.0), m["temp"])["fin"] for m in mc]
    row(blk, "the same with the tuning voltage at its upper rail (%.2f GHz)" % f_typ, "%+.1f dBm" % r_typ,
        "%+.1f dBm (every part at its least, +85 C); %.0f of 100 boards under -5; cold with the oscillator %.0f MHz high the rail is at %.2f GHz (%+.1f dBm there, typical parts)"
        % (r_lo, share([x < FIN_WINDOW[0] for x in r_mc]), F_OFFSET_CORNER / 1e6, f_far, r_far),
        "-5 dBm, and 6400 MHz", r_typ >= FIN_WINDOW[0] and f_typ <= 6.4, r_lo >= FIN_WINDOW[0] and f_far <= 6.4,
        "the same; QPL9503 page 4 (its gain curve goes to 7 GHz); the filter's curve; HMC431's curve at 9.18 V")
    # --- the mixers' drive
    lo_mc = [min(m["e"][1]["lo"], m["e2"][1]["lo"]) for m in mc]
    row(blk, "local oscillator at each mixer, over the sweep", "%+.1f to %+.1f dBm" % (t_hi["lo"], t_lo["lo"]),
        "%+.1f to %+.1f dBm; 90 of 100 boards %+.1f to %+.1f; %.1f of 100 under -6 at one mixer or the other" % (
            c_lo["lo"], c_hi["lo"], pct(lo_mc, 5), pct([m["e"][0]["lo"] for m in mc], 95), share([x < LO_WINDOW[0] for x in lo_mc])),
        "%+.0f to %+.0f dBm (13 at most)" % LO_WINDOW, LO_WINDOW[0] <= t_hi["lo"] and t_lo["lo"] <= LO_WINDOW[1], LO_WINDOW[0] <= c_lo["lo"] and c_hi["lo"] <= LO_WINDOW[1],
        "ADL5380 Rev. C table 1 (LO input level), table 2 (13 dBm)")
    # --- the power amplifier's input in the state the rules forbid
    row(blk, "the power amplifier's input with the attenuator at 0 dB (forbidden by rule)", "%+.1f dBm" % lv_eval(typ, F_LO_G, 25, att=0)["pa_in"],
        "%+.1f dBm (every part at its most, -40 C, 5655 MHz); %+.1f at the 4 dB the firmware keeps" % (lv_eval(hi_b, F_LO_G, -40, att=0)["pa_in"], c_hi["pa_in"]),
        "<= %+.0f dBm, absolute maximum" % PA_IN_MOST, True, lv_eval(hi_b, F_LO_G, -40, att=0)["pa_in"] <= PA_IN_MOST,
        "QPA9501 Rev. J page 2; the buffer cannot give more than its saturated power (taken as its 1 dB point + 2.2 dB: Rapp's curve, an ESTIMATE)")
    # --- the power at the jack
    j_mc4 = [m["e"][1]["jack"] for m in mc]
    reach = lambda want, floor: share([lv_eval(m["b"], F_HI_G, m["temp"], att=floor)["jack"] >= want for m in mc])   # noqa: E731
    row(blk, "power at the antenna jack with the attenuator at the 4 dB the firmware keeps", "%.1f dBm (%.0f mW)" % (t_hi["jack"], LP.undb(t_hi["jack"])),
        "%.1f to %.1f dBm (%.0f to %.0f mW); 90 of 100 boards %.1f to %.1f dBm" % (c_lo["jack"], c_hi["jack"], LP.undb(c_lo["jack"]), LP.undb(c_hi["jack"]), pct(j_mc4, 5), pct(j_mc4, 95)),
        "24 dBm, 250 mW, is the plan's most: set from each board's own measurement", True, True, "QPA9501 page 2 (gain 29.5 to 36 dB) and page 5 (temperature); HEAD_INTERFACE.md")
    row(blk, "the budget's 100 mW over the whole sweep, with 4 dB or more in the attenuator", "yes: %.1f dBm at 4 dB, 5920 MHz" % t_hi["jack"],
        "%.1f dBm with every part at its least (%.1f at 0 dB); %.0f of 100 boards reach 100 mW with 4 dB or more, %.0f with 0 dB or more; 250 mW: %.0f and %.0f of 100" % (
            c_lo["jack"], lv_eval(lo_b, F_HI_G, 85, att=0)["jack"], reach(20.0, 4.0), reach(20.0, 0.0), reach(24.0, 4.0), reach(24.0, 0.0)),
        ">= 20 dBm (sim/system_budget.py's first case; HEAD_INTERFACE.md: never less than 4 dB)", t_hi["jack"] >= 20.0, c_lo["jack"] >= 20.0, "the same")
    a24 = power_set(lo_b, F_HI_G, 85, 24.0)
    pa24 = [24.0 - m["e"][1]["after"] for m in mc]
    row(blk, "the amplifier's output for 250 mW at the jack, under its 1 dB point by", "%.1f dB" % (typ["pa_p1"] - (24.0 - t_hi["after"])),
        "%.1f dB (most loss behind it, %.1f dB, and the least 1 dB point, 29.5 dBm)" % (lo_b["pa_p1"] - (24.0 - c_lo["after"]), -c_lo["after"]),
        ">= 1 dB", True, lo_b["pa_p1"] - (24.0 - c_lo["after"]) >= 1.0, "QPA9501 page 2; LFCN-6000; PE42442 table 1")
    # --- noise
    nf_mc = [max(m["e"][1]["nf"], m["e2"][1]["nf"]) for m in mc]
    row(blk, "the receivers' noise figure, no transmitter", "%.1f to %.1f dB (level_plan: %.1f)" % (t_lo["nf"], t_hi["nf"], LP.cascade(LP.RX)[0]),
        "%.1f dB (every part at its worst, the mixers' drive at its least, +85 C, 5920 MHz); 95 of 100 boards under %.1f dB at 5920 MHz, half under %.1f" % (
            c_lo["nf"], pct(nf_mc, 95), pct(nf_mc, 50)), "<= 4 dB (ours; SYSTEM.md gives 2.9)", t_hi["nf"] <= 4.0, c_lo["nf"] <= 4.0,
        "QPL9503 page 2 and 4; ADL5380 table 1, figures 36 and 37; sim/level_plan.py cascade()")
    pn_typ, pn_bad = loop["typ"]["pn1m"] if loop else LP.PLL_1MHZ, max(c["pn1m"] for c in loop["corners"]) if loop else LP.PLL_1MHZ + 5
    lk_typ = lv_leaky(t_hi, 24.0, ISOLATION, LATE, pn_typ)
    lk_bad = lv_leaky(c_lo, 24.0, ISOLATION, LATE, pn_bad)
    lk_hi = lv_leaky(c_hi, 24.0, ISOLATION, LATE, pn_bad)
    lk_mc = [lv_leaky(m["e"][1], 24.0, ISOLATION, LATE, pn_typ)[0] for m in mc]
    row(blk, "the same beside 250 mW of its own transmitter, antennas %.0f dB apart" % ISOLATION, "%.1f dB" % lk_typ[0],
        "%.1f dB (the corner above, and the loop's noise at its worst, %.0f dBc/Hz); %.1f with every part at its most; 95 of 100 boards under %.1f" % (
            lk_bad[0], pn_bad, lk_hi[0], pct(lk_mc, 95)), "<= 6.3 dB: what sim/system_budget.py takes at 24 dBm", lk_typ[0] <= 6.3, max(lk_bad[0], lk_hi[0]) <= 6.3,
        "sim/level_plan.py leaky(); ADL5380 figure 40; sim/pll_sweep.py noise()")
    row(blk, "the transmitter's leakage at a mixer's input, under its 1 dB point by", "%.1f dB" % (8.2 - lk_typ[1]),
        "%.1f dB (every part at its most, -40 C; the least 1 dB point of its distribution, 7.9 dBm)" % (7.9 - lk_hi[1]), ">= 3 dB", 8.2 - lk_typ[1] >= 3, 7.9 - lk_hi[1] >= 3,
        "ADL5380 table 1 (8.2 dBm at 5800 MHz), figure 72")
    # --- is the oscillator pulled when something behind it changes? HMC431: 9 MHz peak to peak into a 2:1 mismatch (a reflection of 1/3).
    # What comes back to it from a change of reflection `d` at a place: the way there, the change, the way back through the buffer the
    # wrong way. QPL9503's sheet gives NO reverse gain: -30 dB is ASSUMED (-20 is tried as the bad end).
    def pull(there_db, d, s12):
        back = there_db - (typ["buf"] + qpl_gain(F_LO_G, 25)) + s12          # the same losses back, the buffer's gain replaced by its reverse gain
        return 9e6 * d * 10 ** ((there_db + back) / 20) / (1 / 3)
    to_att = typ["pad6"] + typ["buf"] + typ["bpf"] + LP.tap(False)[0] + typ["split"] + typ["pad8"]
    to_pa = to_att + typ["att"] - 31.75
    att_typ, att_bad = pull(to_att, 2 * 10 ** (-16 / 20), -30.0), pull(to_att, 2 * 10 ** (-16 / 20), -20.0)   # PE43711 table 3: return loss 16 dB typical, turned right round
    pa_typ = pull(to_pa, 1.0, -30.0)
    row(blk, "the oscillator pulled when the attenuator changes state", "%.0f kHz at most, peak to peak" % (att_typ / 1e3), "%.0f kHz with the buffer's reverse gain at -20 dB" % (att_bad / 1e3),
        "none: it happens 1 us after PA_EN, before the trigger; the loop takes a step out in %.1f us and 20 us are dropped" % (5 / (2 * math.pi * (loop["typ"]["bw_lo"] if loop else 250e3)) * 1e6),
        True, True, "HMC431LP4E table (pulling, typical); PE43711 table 3; HEAD_INTERFACE.md's order between sweeps; the buffer's reverse gain ASSUMED")
    row(blk, "the oscillator pulled when PA_EN or the H/V switch changes", "%.0f Hz" % pa_typ, "%.0f Hz with the buffer's reverse gain at -20 dB" % pull(to_pa, 1.0, -20.0),
        "<= 1 kHz: both change only with 31.75 dB in the attenuator (by rule, in the controller's logic)", pa_typ <= 1e3, pull(to_pa, 1.0, -20.0) <= 1e3, "the same; a full reflection's change taken")
    # --- absolute maxima in the states nobody means
    lna_sat = qpl_p1(F_LO_G) + LV["buf_p1"][2] + 2.2 + hi_b["rx_bal"]
    need = 15.0 - hi_b["rx_bal"] - (hi_b["lna"] + qpl_gain(F_LO_G, -40)) - hi_b["rx_bpf"] - hi_b["rx_line"]
    row(blk, "a receive jack's level at which the mixer's input reaches its absolute maximum", "%.1f dBm" % (15.0 - sum(s[1] for s in LP.RX[:4])),
        "%.1f dBm (the amplifier before it at its most gain, cold; saturated it can give the mixer %.1f dBm)" % (need, lna_sat), ">= -10 dBm, the bring-up's rule for a receive jack",
        True, need >= -10.0, "ADL5380 Rev. C table 2: RF input 15 dBm; QPL9503 page 2 and 4; docs/BRINGUP.md")
    open24 = 24.0 - typ["tx_line"] + 6.0
    row(blk, "a transmit jack left open at 250 mW: the switch's voltage, as the power that would make it in 50 ohm", "%.1f dBm" % open24,
        "%.1f dBm on a board not yet measured, at the firmware's 4 dB (every part at its most, cold)" % (c_hi["jack"] - hi_b["tx_line"] + 6.0), "<= 33 dBm in use, 34 at most",
        open24 <= 33.0, c_hi["jack"] - hi_b["tx_line"] + 6.0 <= 33.0, "PE42442 DOC-33414-7 table 3 (33 dBm CW) and 4 (34 dBm); the bring-up's 14 dB until step 7 has measured gives %.1f dBm" % (
            lv_eval(hi_b, F_LO_G, -40, att=14.0)["jack"] - hi_b["tx_line"] + 6.0))
    swr = lambda loss: (1 + 10 ** (-2 * loss / 20)) / (1 - 10 ** (-2 * loss / 20))      # noqa: E731  the open jack seen through `loss` dB, there and back
    back_typ = -(typ["lpf"] + typ["sw"] + typ["tx_line"])
    back_hi = -(hi_b["lpf"] + hi_b["sw"] + hi_b["tx_line"])
    row(blk, "a transmit jack left open: the standing-wave ratio the amplifier sees", "%.1f to 1" % swr(back_typ), "%.1f to 1 (the least loss behind it, %.1f dB)" % (swr(back_hi), back_hi),
        "<= 6 to 1, into which it is stable at 28 dBm", swr(back_typ) <= 6.0, swr(back_hi) <= 6.0,
        "QPA9501 Rev. J page 2 (stability, VSWR 6:1 at all phases); it gives no figure for damage. The low-pass filter's and the switch's own mismatch are not in this")
    row(blk, "the power amplifier's input as the board powers up", "%.0f dBm" % (lv_eval(typ, F_LO_G, 25, att=31.75)["pa_in"]), "%.0f dBm" % lv_eval(hi_b, F_LO_G, -40, att=31.75)["pa_in"],
        "<= +5 dBm", True, True, "PE43711 DOC-84940-2: it wakes at 31.75 dB in serial mode; PA_EN rests low")
    # --- strong echoes at the converter: level_plan.main()'s own line for a large building, which is inside its main(); re-derived here
    lam = C0 / 5.7875e9

    def echo(o, r=150.0, sigma=1e4, ptx=24.0, gain=100.0):
        pr = LP.db(LP.undb(ptx) * gain * lam ** 2 * sigma / ((4 * math.pi) ** 3 * r ** 4))
        fb = 1.77e3 * r
        hp = 2 * LP.db((fb / 90e3) ** 2 / (1 + (fb / 90e3) ** 2))
        return 20 * math.log10(math.sqrt(LP.undb(pr + o["to_header"] + hp) * 1e-3 * 50 * 2) * LP.DIGI_GAIN / LP.ADC_FS_PK)   # the header's voltage, a quarter of it at the converter

    row(blk, "a building of 10,000 m2 at 150 m, 250 mW: of the converter's full scale", "%.0f dB" % echo(t_lo), "%.0f dB (jack to header %.1f dB where %.1f is typical)" % (
        echo(c_hi), c_hi["to_header"], t_lo["to_header"]), "<= -6 dB", echo(t_lo) <= -6, echo(c_hi) <= -6, "sim/level_plan.py main(), its last table, with the receiver at its most gain")
    note(blk, "the sweep's amplitude: the buffer's gain and its 1 dB point both fall from 5655 to 5920 MHz, so a typical board's drive falls by %.1f dB across the sweep "
              "(the mixers' from %+.1f to %+.1f dBm, the jack's power by %.1f dB at one setting). The buffer is squeezed by %.1f dB at the bottom and %.1f at the top." % (
                  t_lo["split"] - t_hi["split"], t_lo["lo"], t_hi["lo"], t_lo["jack"] - t_hi["jack"], t_lo["squeezed"], t_hi["squeezed"]))
    # what other values of R501 would give (for the review; nothing here changes the board)
    alt = []
    for r in (115.0, 91.0, 82.0, 68.0):
        a = lv_eval(lo_b, F_HI_G, 85, r501=r)
        bb = lv_eval(hi_b, F_LO_G, -40, r501=r)
        tt = lv_eval(typ, F_HI_G, 25, r501=r)
        rail = [lv_eval(m["b"], at_rail(m["temp"], 0.0), m["temp"], r501=r)["fin"] for m in mc]
        alt.append((r, tt["fin"], a["fin"], bb["fin"], lv_eval(lo_b, at_rail(85, 0.0), 85, r501=r)["fin"], share([x < -5 for x in rail]), tt["lo"] - t_hi["lo"]))
    note(blk, "R501 (now %.0f ohm; 115 until 2026-12-28), and what the synthesizer's input would get: " % LP.FIN_TAP + "; ".join(
        "%.0f ohm: %+.1f typical at 5920 MHz, %+.1f to %+.1f at the corners, %+.1f at the rail with every part at its least (%.0f of 100 boards under -5 there), the mixers %.2f dB" % a for a in alt))
    # What "dBm at the pin" means. level_plan.tap() counts the power in a pin of 50 ohm beside R502. The synthesizer's sheet gives the pin no
    # impedance; its window is for a 50 ohm source, and its own application drawing (page 1) feeds the pin from a 6 dB pad with no resistor to
    # ground at the pin. Counted so, as the power a 50 ohm source would need to make the same voltage at a pin of impedance z, our tap gives:
    out = LP.par(LP.FIN_SHUNT, LP.FIN_TAP + 25.0)       # what the pin sees looking out: R502 beside R501 and the line's two ends
    eq = lambda z: 20 * math.log10(abs((z + 50.0) / (z + out)) / ((50.0 + 50.0) / (50.0 + out)))     # noqa: E731
    note(blk, "the pin's own impedance is in no data sheet, and the levels above take it as 50 ohm. As the power a 50 ohm source would need for the same voltage at the pin, "
              "the tap gives %+.1f dB against those lines if the pin is open, %+.1f if it is 1 pF (-j27 ohm at 5.9 GHz), %+.1f if it is 10 ohm: the lines may be off by that much"
         % (eq(1e6), eq(-27j), eq(10.0)))
    return dict(typ=typ, lo=lo_b, hi=hi_b, t_lo=t_lo, t_hi=t_hi, c_lo=c_lo, c_hi=c_hi, mc=mc, leaky=lk_mc)


# =====================================================================================================================================
# 3. The baseband: from the mixers' outputs to the header
# =====================================================================================================================================
def ohm_farad(text):
    """'5k1' -> 5100.0, '49R9' -> 49.9, '10n C0G' -> 1e-8, '5p6 RF' -> 5.6e-12: the values as head/gen/circuit.py writes them."""
    w = text.split()[0]
    for u, m in (("R", 1.0), ("k", 1e3), ("M", 1e6), ("p", 1e-12), ("n", 1e-9), ("u", 1e-6)):
        if u in w:
            a, b = w.split(u)
            return float(a + "." + (b or "0")) * m
    raise ValueError(text)


MIX_R = (25.0, 0.20)                                    # ADL5380 Rev. C: "50 ohm differential output impedance", 25 ohm a leg; its spread is not given: +-20 % ASSUMED
MIX_GAIN_DB = (0.02, 0.07, 0.18)                        # I against Q, dB: table 1 (0.07 at 5800 MHz) and the distribution, figure 73
MIX_PHASE = (-1.5, -1.25, -0.7)                         # degrees off a quarter turn: table 1 and figure 75
BEATS = (194e3, 530e3, 1.77e6, 2.65e6)                  # straight down from 110 m; 300 m; 1000 m; 1500 m


def bb_values():
    """One baseband amplifier's parts from the circuit itself (U23; if_stability has made sure the four are alike)."""
    import if_stability as S
    import circuit
    parts = circuit.build().parts
    g = lambda ref: ohm_farad(parts[ref].type.value)    # noqa: E731
    return S, dict(c_in=g("C2301"), r_in=g("R2301"), rf=g("R2311"), cf=g("C2311"), cd=g("C2324"), r_out=g("R2331"), c_out=g("C2331"), r_load=g("R2341"))


def bb_channel(v, f, rng=None, corner=0):
    """The complex gain of one channel from the mixer's open-circuit voltage to the header, at f (array). Each of its two legs has its
    own parts; to first order the pair's response is that of their means. rng: every part drawn evenly in its tolerance (resistors 1 %,
    C0G capacitors 5 %, the 5.6 pF +-0.1 pF: head/gen/passive_codes.json). corner +1 or -1: every corner frequency pushed up or down."""
    def tol(x, t, n=2, sense=1):
        if rng is not None:
            return x * (1 + t * float(np.mean(rng.uniform(-1, 1, n))))
        return x * (1 + corner * sense * t)
    rs = tol(v["r_in"], TOL_R, sense=-1) + tol(MIX_R[0], MIX_R[1], 1, sense=-1)
    cin = tol(v["c_in"], TOL_C, sense=-1)
    rf, cf = tol(v["rf"], TOL_R, sense=-1), v["cf"] + (0.1e-12 * (float(np.mean(rng.uniform(-1, 1, 2))) if rng is not None else -corner))
    ro, co, rl = tol(v["r_out"], TOL_R, sense=-1), tol(v["c_out"], TOL_C, sense=-1), tol(v["r_load"], TOL_R, sense=-1)
    s = 2j * np.pi * np.asarray(f, float)
    zin = rs + 1 / (s * cin)
    zf = rf / (1 + s * rf * cf)
    return (zf / zin) * rl / (rl + ro + 1 / (s * co)), (1 / (2 * math.pi * rs * cin), 1 / (2 * math.pi * (ro + rl) * co), 1 / (2 * math.pi * rf * cf))


def image_db(ratio):
    """How far under the wanted line its image lies, for Q's complex gain over I's (1 for a perfect pair)."""
    return 20 * np.log10(np.abs(1 + ratio) / np.maximum(np.abs(1 - ratio), 1e-9))


def baseband_block(n_mc, rng, levels):
    blk = "3 the baseband"
    S, v = bb_values()
    f = np.array(BEATS)
    h0, (hp1, hp2, lp) = bb_channel(v, f)
    lo_c, hi_c = bb_channel(v, f, corner=-1), bb_channel(v, f, corner=+1)
    ref = np.array([1.3e3, 194e3, 1e6])
    rel = [20 * np.log10(np.abs(bb_channel(v, ref, corner=k)[0])) for k in (0, -1, 1)]
    rel = [r - r[2] for r in rel]
    row(blk, "high-pass corners (two) and the low-pass", "%.0f and %.0f kHz; %.2f MHz" % (hp1 / 1e3, hp2 / 1e3, lp / 1e6),
        "%.0f to %.0f and %.0f to %.0f kHz; %.2f to %.2f MHz" % (lo_c[1][0] / 1e3, hi_c[1][0] / 1e3, lo_c[1][1] / 1e3, hi_c[1][1] / 1e3, lo_c[1][2] / 1e6, hi_c[1][2] / 1e6),
        "none: against 1 MHz the leakage (1.3 kHz) is %.0f to %.0f dB down, and 194 kHz (straight down from 110 m) %.1f to %.1f dB; %.0f and %.1f typical" % (
            -rel[1][0], -rel[2][0], -rel[1][1], -rel[2][1], -rel[0][0], -rel[0][1]),
        True, True, "head/gen/circuit.py if_amplifier(); passive_codes.json: C0G 5 %, resistors 1 %; the mixer's 25 ohm a leg +-20 % ASSUMED")
    # I against Q of one receiver: the mixer's own error and the two channels' parts
    irr = np.empty((n_mc, len(f)))
    gain_iq, ph_iq = np.empty(n_mc), np.empty(n_mc)
    for k in range(n_mc):
        hi_, hq_ = bb_channel(v, f, rng)[0], bb_channel(v, f, rng)[0]
        m = 10 ** (rng.triangular(*MIX_GAIN_DB) * rng.choice((-1, 1)) / 20) * np.exp(1j * math.radians(rng.triangular(*MIX_PHASE)))
        r = hq_ / hi_ * m
        irr[k] = image_db(r)
        gain_iq[k], ph_iq[k] = 20 * math.log10(abs(r[0])), math.degrees(np.angle(r[0]))
    # the corner: one channel's corner frequencies all up, the other's all down, the mixer at its worst
    worst = image_db(hi_c[0] / lo_c[0] * 10 ** (MIX_GAIN_DB[2] / 20) * np.exp(1j * math.radians(MIX_PHASE[0])))
    mixer_only = float(image_db(10 ** (MIX_GAIN_DB[1] / 20) * np.exp(1j * math.radians(MIX_PHASE[1]))))
    row(blk, "image rejection of I and Q as they come, at 194 kHz / 530 kHz / 1.77 / 2.65 MHz", "%.0f dB at all four (the mixer's 0.07 dB and 1.25 degrees alone)" % mixer_only,
        "%s dB at the corner (every capacitor of I 5 %% up, of Q 5 %% down); 95 of 100 boards better than %s dB" % (
            " / ".join("%.0f" % x for x in worst), " / ".join("%.0f" % np.percentile(irr[:, j], 5) for j in range(len(f)))),
        ">= 20 dB as it comes: no true echo beats below zero, so an image falls on no echo; what it lets in is the noise and the interference of the other side band",
        mixer_only >= 20, worst.min() >= 20, "ADL5380 table 1, figures 73 and 75; the parts' tolerances")
    # receiver 1 against receiver 2
    if levels:
        d = np.array([m["e"][1]["to_header"] - m["e2"][1]["to_header"] for m in levels["mc"]])
        span = levels["c_hi"]["to_header"] - levels["c_lo"]["to_header"]
        row(blk, "receiver 1 against receiver 2, jack to header", "0 dB", "%.1f dB at the corners (one at its most cold, one at its least hot: on one board both have one temperature, so less); 90 of 100 boards within +-%.1f dB" % (
            span, np.percentile(np.abs(d), 90)), "none: it is measured, by the chopped path and by a corner reflector", True, True,
            "block 2's parts, each receiver its own; the chopped path's own two branches differ by 0.2 dB at most (1 % resistors: R1421, R1422, R1431, R1432, the star)")
    # stability: if_stability's model with its tables moved
    keep = S.GAIN, S.PHASE
    typ = S.judge(S.RF, S.CF, S.RG, S.CIN + 2 * S.CDIFF)
    worst_s = None
    for up, lag in ((3.0, 0.0), (3.0, 15.0), (0.0, 15.0), (-3.0, 0.0)):
        S.GAIN, S.PHASE = [(a, b + up) for a, b in keep[0]], [(a, b - lag * min(1.0, a / 700.0)) for a, b in keep[1]]
        for rf, cf, rg, cd in ((S.RF * 1.01, S.CF + 0.1, (S.RG - 25) * 0.99 + 20, S.CDIFF * 0.99), (S.RF * 0.99, S.CF - 0.1, (S.RG - 25) * 1.01 + 30, S.CDIFF * 1.01 + 1.0)):
            j = S.judge(rf, cf, rg, S.CIN + 2 * cd)
            if worst_s is None or (j[2] or -99) > (worst_s[0][2] or -99):
                worst_s = (j, up, lag)
    S.GAIN, S.PHASE = keep
    j, up, lag = worst_s
    row(blk, "the baseband amplifiers' own loop: gain left where the phase has turned half round", "%.1f dB (phase margin %.0f degrees at %.0f MHz)" % (-typ[2], typ[1], typ[0]),
        "%.1f dB (phase margin %.0f degrees) with the part's open-loop gain %+.0f dB and %.0f degrees later at 700 MHz than its curve, the capacitors at their limits" % (-j[2], j[1], up, lag),
        ">= 3 dB", -typ[2] >= 3, -j[2] >= 3, "sim/if_stability.py judge(); THS4541 figure of open-loop gain and phase, read by eye there; +-3 dB and 15 degrees ASSUMED: the sheet gives no limit")
    # common-mode levels, by the tables
    vs_lo, vs_hi = 5.0 * 0.975, 5.0 * 1.025              # 5V_RX: TPS7A4700 SBVS204F 6.5, +-2.5 % over line, load and temperature
    icm_hi = vs_hi / 2 + 0.040 + 14e-6 * v["rf"]        # THS4541 7.5: Vocm open within 40 mV of mid-supply; input bias current 14 uA at most, out of the pins, through 5.1 kohm
    icm_typ = 2.5 + 10e-6 * v["rf"]
    row(blk, "the baseband amplifier's inputs: common mode", "%.2f V" % icm_typ, "%.2f V, of %.2f allowed with 5V_RX at its least" % (icm_hi, vs_lo - 1.3), "<= (Vs+) - 1.3 V",
        icm_typ <= 5.0 - 1.3, icm_hi <= vs_lo - 1.3, "THS4541 7.5 (input, bias current, Vocm); the mixer's 3.8 V stops at C2301")
    swing = (vs_lo - 0.25 - 0.25) * 2 - 2 * 0.040        # each output from 0.25 V above ground to 0.25 V under the supply
    at_header = swing / 2 * v["r_load"] / (v["r_load"] + v["r_out"])
    row(blk, "where the baseband amplifier clips, at the header (full scale there is +-1 V)", "+-%.1f V" % ((5.0 - 0.4) * v["r_load"] / (v["r_load"] + v["r_out"])), "+-%.1f V" % at_header,
        ">= +-1 V with room; and +-4 V there is the converter's own full scale (the digitizer's gain is 1/4)", True, at_header >= 2.0,
        "THS4541 7.5 (output within 0.25 V of each rail); docs/DIGITIZER.md")
    return dict(irr=irr, f=f, worst=worst, mixer_only=mixer_only)


# =====================================================================================================================================
# 4. The supplies of both boards
# =====================================================================================================================================
# What a ceramic capacitor keeps under DC voltage: (uF measured at 0 V, {volts: share left}, where from). The first two are Samsung's
# own characterisation of these very parts, as another board of this bench took it from the maker's site (DroneChirp-ECP5's
# sim/pi/parts.py). For the rest NO CURVE IS IN datasheets/: (share at the voltage it works at here: least, most) is an ESTIMATE from
# the maker's curves of sister parts of the same case, and the lines that rest on one say so.
MLCC = {
    "C52923": ("1 uF 25 V X5R 0402, CL05A105KA5NQNC", 0.838, {0: 1.0, 1.2: 0.958, 2.5: 0.824, 3.3: 0.729, 5.0: 0.552}, "Samsung's characterisation"),
    "C1525": ("100 nF 16 V X7R 0402, CL05B104KO5NNNC", 0.0872, {0: 1.0, 1.2: 1.0, 2.5: 0.982, 3.3: 0.961, 5.0: 0.905, 9.1: 0.75}, "Samsung's characterisation; 9 V drawn on"),
}
MLCC_EST = {                                            # code: (what, nominal uF, {volts: (least, most)})
    "C29277": ("22 uF 10 V X5R 0805, CL21A226MPQNNNE", 22.0, {5.0: (0.28, 0.37)}),      # its 25 V sister CL21A226MAQNNNE keeps 16.5 uF x 0.487 = 8.0 uF at 5 V: the most; a 10 V part less
    "C95841": ("10 uF 16 V X7R 0805, CL21B106KOQNNNE", 10.0, {5.0: (0.55, 0.75), 6.3: (0.45, 0.65)}),
    "C90146": ("22 uF 16 V X5R 1206, CL31A226KOHNNNE", 22.0, {6.3: (0.40, 0.60)}),
    "C15850": ("10 uF 25 V X5R 0805, CL21A106KAYNNNE", 10.0, {9.1: (0.35, 0.55)}),
    "C23733": ("4.7 uF 10 V X5R 0402, CL05A475MP5NRNC", 4.7, {3.0: (0.35, 0.60), 3.3: (0.30, 0.55)}),   # its 0603 16 V sister keeps 3.46 uF x 0.696 at 3.3 V
    "C437557": ("4.7 uF 50 V X7R 0805, GRM21BZ71H475KE15L", 4.7, {12.0: (0.60, 0.80), 25.2: (0.28, 0.42)}),
    "C913904": ("2.2 uF 50 V X5R 0603, CL10A225KB8NNNC", 2.2, {12.0: (0.45, 0.65), 25.2: (0.18, 0.30)}),
}
AGE_COLD = 0.85                                         # what tolerance (10 %), temperature (X5R and X7R: 15 % over their range) and age take on top, for the "least": an ESTIMATE


def left(code, volts):
    """(least, most) uF of one capacitor at a DC voltage."""
    if code in MLCC:
        _, c0, tab, _ = MLCC[code]
        vs = sorted(tab)
        x = c0 * float(np.interp(volts, vs, [tab[k] for k in vs]))
        return x * AGE_COLD, x
    if code in MLCC_EST:
        _, c0, tab = MLCC_EST[code]
        k = min(tab, key=lambda q: abs(q - volts))
        return c0 * tab[k][0] * AGE_COLD, c0 * tab[k][1]
    return None


def rail_uf(c, rail, volts):
    """(least, most) uF on a net of the head at its voltage; capacitors under 10 nF left out; and those with no figure."""
    lo = hi = 0.0
    missing = set()
    for ref, _ in c.nets[rail]:
        p = c.parts[ref]
        if p.type.prefix != "C":
            continue
        got = left(p.type.lcsc, volts)
        if got is None:
            if ohm_farad(p.type.value) >= 10e-9:
                missing.add(p.type.value)
            continue
        lo, hi = lo + got[0], hi + got[1]
    return lo, hi, missing


def supplies_block():
    blk = "4 the supplies"
    import subprocess
    import circuit
    import digitizer_power as DP
    import plug_in as PI
    import thermal as TH
    import plate as PT
    c = circuit.build()
    tree = c.tree(circuit.EXTRA)
    # --- V6 at the head, as the digitizer makes it: digitizer_power.main()'s own lines (they are inside its main()), with its constants and its loop
    hi = 0.808 * (1 + DP.RTOP * 1.01 / (DP.RBOT * 0.99))                # TPS54560: 0.8 V +-1 % and two 1 % resistors
    lo = 0.792 * (1 + DP.RTOP * 0.99 / (DP.RBOT * 1.01))
    ohm = DP.L2_DCR + 0.045 + 0.010                                     # its estimate: the bead, the switch at its hottest, copper and header
    usual = DP.HEAD["250 mW sent"] + DP.currents(1)[2]
    fc = DP.margin(usual)[0]
    dip = max(0.7 * abs(DP.par(1 / (2j * math.pi * f * DP.C1), 1 / (2j * math.pi * f * DP.C2)) / (1 + DP.loop(f, usual))) for f in [fc * k / 20 for k in range(4, 60)])
    v6_typ = DP.V6 - DP.HEAD["250 mW sent"] * ohm
    v6_lo, v6_hi = lo - DP.HEAD["allowed"] * ohm - dip, hi - DP.HEAD["amplifier asleep"] * ohm
    r5 = c.rails["5V_RX"]
    # --- the two 5 V regulators. TPS7A4700 SBVS204F 6.5: dropout 216 mV typical at 0.5 A, 307 typical and 450 mV at most at 1 A
    drop_most = lambda i: 0.450 / 0.307 * (0.216 + (0.307 - 0.216) * max(i - 0.5, 0.0) / 0.5)        # noqa: E731
    i_pa, i_pa_hot = TH.PA[250][0], TH.PA[250][0] * TH.HOT
    i_rx = tree["5V_RX"]["total"] / 1e3
    # the most: three QPL9503 at 90 mA where the tree takes 65 (its table: 35 / 56 / 90), four THS4541 at 11 where it takes 10.1 (7.5), two
    # ADL5380 a tenth over the tree's 245 mA (its table gives no limit: ASSUMED), the synthesizer and the oscillator a quarter over (ASSUMED)
    i_rx_most = i_rx + (3 * (90 - 65) + 4 * (11 - 10.1) + 2 * 24.5 + 0.25 * (62 + 27)) / 1e3
    room = lambda v6, i: v6 - r5.hi - drop_most(i)                      # noqa: E731
    row(blk, "the head's 5 V regulators: input over output, less the dropout", "%.2f V (V6 %.2f V at the head)" % (v6_typ - 5.0 - 0.307 * i_rx, v6_typ),
        "%.2f V for the receivers' (V6 %.2f V, %.2f A, output at its most), %.2f V for the amplifier's; %.2f V at the 5.7 V the interface allows" % (
            room(v6_lo, i_rx_most), v6_lo, i_rx_most, room(v6_lo, i_pa_hot), room(5.7, i_rx_most)),
        ">= 0 V; the accuracy and the rejection are given for 1.0 V over the output, which is not there (%.2f to %.2f V)" % (v6_lo - r5.hi, v6_hi - r5.lo), v6_typ - 5.0 - 0.307 * i_rx >= 0,
        room(5.7, i_rx_most) >= 0, "TPS7A4700 SBVS204F 6.5 (dropout; accuracy 'VI >= VO + 1.0 V'); sim/digitizer_power.py for V6")
    row(blk, "the receivers' 5 V regulator: its load", "%.2f A" % i_rx, "%.2f A (three QPL9503 at their 90 mA, the mixers a tenth up: ASSUMED)" % i_rx_most, "<= 1 A",
        i_rx <= 1.0, i_rx_most <= 1.0, "TPS7A4700 6.3 and 6.5 (1 A; its limit 1 A at least); head/gen/circuit.py tree(); QPL9503 page 2; THS4541 7.5")
    # --- heat: sim/plate.py's design case with the regulators at the V6 the digitizer can make and the receive rail at its most
    base = PT.solve(25, 8, 25, 250, False, True, True)[2]
    keep = dict(TH.PARTS)
    place = dict(PT.PL.P)
    w42 = (v6_hi - r5.lo) * i_rx_most
    TH.PARTS["U42"] = (w42,) + keep["U42"][1:]
    extra41 = (v6_hi - r5.lo - 1.0) * i_pa                              # plate.solve() gives U41 one volt times the amplifier's current: the rest as a second source in its place
    TH.PARTS["U41x"] = (extra41,) + keep["U41"][1:]
    PT.PL.P["U41x"] = PT.PL.P["U41"]
    for r in ("U21", "U31", "U4"):
        TH.PARTS[r] = (5.0 * 0.090,) + keep[r][1:]
    try:
        hot = PT.solve(25, 8, 25, 250, False, True, True)[2]
    finally:
        TH.PARTS.clear()
        TH.PARTS.update(keep)
        PT.PL.P.pop("U41x", None)
    near = lambda tj: min((r for r in tj if r in keep), key=lambda r: keep[r][4] - tj[r])     # noqa: E731
    a, b = near(base), near(hot)
    row(blk, "junctions, the stack with its plate, 250 mW, air at 40 C: nearest to its limit", "%s %.0f of %d C; U42 %.0f C" % (a, base[a], keep[a][4], base["U42"]),
        "%s %.0f of %d C; U42 %.0f of 125 C with V6 at %.2f V and %.2f A (%.1f W in it where the model has %.2f)" % (b, hot[b], keep[b][4], hot["U42"], v6_hi, i_rx_most, w42, keep["U42"][0]),
        "each under its limit", base[a] <= keep[a][4], all(hot[r] <= keep[r][4] for r in keep), "sim/plate.py solve() and sim/thermal.py PARTS, with other heats; the air's coefficients are its guesses")
    # --- the 9 V regulator, from the battery
    i9 = (3.6 + 0.12 + 0.05, 5.5 + 0.12 + 0.1)                          # mA: OPA1611 6.4 (3.6 typical, 5.5 at most over temperature), the divider, TPS7A49's own
    v12f = lambda v, i: v - 100.0 * i / 1e3                             # noqa: E731
    r9 = c.rails["9V0"]
    row(blk, "the 9 V regulator: input over output", "%.2f V at 12.0 V, %.1f V at 25.2 V" % (v12f(12.0, i9[0]) - 9.06, v12f(25.2, i9[0]) - 9.06),
        "%.2f V at the 10.5 V the interface allows, output at its most (%.2f V)" % (v12f(10.5, i9[1]) - r9.hi, r9.hi), ">= 0.1 V (its dropout at 6 mA: an ESTIMATE from 0.6 V at 150 mA)",
        True, v12f(10.5, i9[1]) - r9.hi >= 0.1, "TPS7A4901 SBVS121 6.5; R4003; head/gen/circuit.py")
    # a pack plugged in live: plug_in.run() over its own corners, then the head's R4003 and D2 as circuit.py's comment has them
    import itertools
    runs = [PI.run(*x) + x for x in itertools.product((0.15e-6, 0.4e-6, 1e-6), (0.010, 0.030), (0.02, 0.1, 0.3))]
    likely = [r for r in runs if r[5] >= 0.4e-6 and r[7] >= 0.1]
    vbr_hot = 31.9 * 1.06                                               # SMAJ26A: 28.9 to 31.9 V at 1 mA; 6 % more at 85 C is circuit.py's estimate

    def clamp(v):
        return v if v <= vbr_hot else vbr_hot + 1.07 * (v - vbr_hot) / (100 + 1.07)
    row(blk, "a full 6S pack plugged in live: through Q1, and behind it", "%.0f A, %.1f V (the likeliest lead: 0.4 uH, 30 mohm; C101 0.1 ohm)" % next((r[0], r[2]) for r in runs if r[5:] == (0.4e-6, 0.030, 0.1)),
        "%.0f A and %.1f V in the likely cases; %.0f A and %.1f V in its hardest corner" % (max(r[0] for r in likely), max(r[2] for r in likely), max(r[0] for r in runs), max(r[2] for r in runs)),
        "200 A for 300 us (Q1); 60 V (Q1); 65 V (TPS54560); 85 V (INA237)", True, max(r[0] for r in likely) <= PI.PULSE and max(r[2] for r in runs) <= PI.VOLTS,
        "sim/plug_in.py run(), every corner of its own table")
    row(blk, "the head's 9 V regulator's input then", "%.1f V" % clamp(max(r[2] for r in likely)), "%.1f V if the lead rings to twice the pack (50.4 V), the suppressor hot" % clamp(50.4),
        "<= 35 V in use, 36 V at most", True, clamp(50.4) <= 35.0, "TPS7A4901 6.1 and 6.3; SMAJ26A; head/gen/circuit.py's comment at R4003")
    # --- capacitance left under bias
    for name, rail, volts, least, src in (("the amplifier's 5 V", "5V_PA", 5.0, 10.0, "TPS7A4700 pin table and 8.2.2.1: 10 uF or more 'must', and to count ceramics at half"),
                                          ("the receivers' 5 V", "5V_RX", 5.0, 10.0, "the same"),
                                          ("the 9 V", "9V0", 9.1, 2.2, "TPS7A4901 6.3 and pin table: 2.2 uF or more for stability"),
                                          ("3V3_PLL", "3V3_PLL", 3.3, 0.7, "LP5907 SNVS798 6.3: 0.7 uF at least over all conditions (and 10 at most)"),
                                          ("3V0_VCO", "3V0_VCO", 3.0, 0.7, "the same"), ("3V3_D", "3V3_D", 3.3, 0.7, "the same")):
        lo_, hi_, miss = rail_uf(c, rail, volts)
        written = c.output_uf()[rail][1]
        row(blk, "capacitance left at %s regulator's output at %.1f V" % (name, volts), "%.1f uF (%.1f as written on the parts)" % (hi_, written),
            "%.1f uF cold, old and at the low end of its tolerance%s" % (lo_, "; no figure for " + ", ".join(sorted(miss)) if miss else ""), ">= %.1f uF" % least,
            hi_ >= least, lo_ >= least, src + ("; an ESTIMATE: no bias curve of these parts is in datasheets/" if any(
                c.parts[r].type.lcsc in MLCC_EST for r, _ in c.nets[rail] if c.parts[r].type.prefix == "C") else "; Samsung's characterisation of both parts"))
    for volts, what in ((12.0, "a 4S pack empty"), (25.2, "a 6S pack full")):
        lo_, hi_, _ = rail_uf(c, "V12F", volts)
        if volts > 20:
            row(blk, "capacitance at the 9 V regulator's input (C4003, C4301), %s" % what, "%.1f uF (%.1f as written)" % (hi_, 9.4), "%.1f uF" % lo_,
                ">= 2.2 uF recommended; it is fed through 100 ohm and gives 6 mA", hi_ >= 2.2, lo_ >= 2.2,
                "TPS7A4901 6.3 (recommended, input); an ESTIMATE: no bias curve of these parts is in datasheets/")
    cp = left("C52923", 5.0)[1] + left("C1525", 5.0)[1]
    note(blk, "the charge pump's own filter (R111, C117, C118): %.2f uF are left at 5 V of the 1.1 written, so its corner is %.0f kHz and not %.0f; the reference for the op amp (C305 at 2.5 V): %.2f uF" % (
        cp, 1 / (2 * math.pi * 10 * cp * 1e-6) / 1e3, 1 / (2 * math.pi * 10 * 1.1e-6) / 1e3, left("C52923", 2.5)[1]))
    # --- one supply without the other. The battery's lead reaches the head whenever a pack is in (V12 is VBAT behind a fuse), and V6 only after HEAD_EN:
    # so the head stands with 9 V and no 5 V for as long as one likes. And on a bench it may have V6 alone. By the tables' absolute maxima:
    # 9 V alone: the op amp is awake with both inputs at 0 V, under its range, and its output may rest anywhere up to 9V0. That reaches the oscillator's
    #   tuning pin while the oscillator has no supply, and through C302 the unpowered synthesizer's pump pin, as a current only while the output moves.
    # 5 V alone: the op amp has no supply; its + input is held at half the pump's supply through R304 and R305, its - input takes the pump's current.
    vt_most = 9.06 * 1.035
    i_cap = 4.78e-9 * vt_most / 1e-3                    # C302 and C303 while 9V0 rises in a millisecond (TPS7A4901's soft start with C4304: an ESTIMATE of the least)
    i_in = (5.125 - 0.5) / 10e3                         # through R304 into the op amp's + input, clamped half a volt over its absent supply
    i_cp = 1.6e-3 * ICP[1]                              # the pump at the setting used, a fifth over
    row(blk, "the head on one supply: the oscillator's tuning pin with 9 V and no 5 V; currents into pins that have no supply", "%.1f V; %.2f mA into the pump's pin while 9V0 rises" % (9.06, i_cap * 1e3),
        "%.2f V; with 5 V and no 9 V, %.2f mA into the op amp's + input and %.1f mA into its - input" % (vt_most, i_in * 1e3, i_cp * 1e3),
        "11 V at the tuning pin; 10 mA into an input of the op amp", vt_most <= 11.0, vt_most <= 11.0 and max(i_in, i_cp) <= 10e-3,
        "HMC431LP4E absolute maxima (Vtune 0 to +11 V, with no condition on its supply); OPA1611 SBOS450C 6.1 (input current +-10 mA); LMX2491 gives its pump pin no current limit")
    # --- the digitizer's supplies: its own script tries 12.0 to 25.2 V and the loads typical and most; run as it is
    out = subprocess.run([sys.executable, os.path.join(HERE, "digitizer_power.py")], capture_output=True, text=True)
    ok = sum(ln.startswith("ok ") for ln in out.stdout.splitlines())
    bad = [ln for ln in out.stdout.splitlines() if ln[:2].strip() and not ln.startswith("ok ") and not ln.endswith(":") and "  " in ln[:6]]
    row(blk, "the digitizer's supplies, by sim/digitizer_power.py as it stands (12.0 to 25.2 V, loads typical and most)", "%d lines hold" % ok,
        "the same: its lines are its corners; it ended with %d" % out.returncode, "every line", out.returncode == 0, out.returncode == 0,
        "sim/digitizer_power.py, run whole; V6 at the head %.2f to %.2f V by its figures" % (v6_lo, v6_hi))
    # --- the 6 V converter's loop, every crossing of unity counted. digitizer_power.margin() reports the first crossing and the gain where the phase
    # has turned half round. Between the two stands the resonance of the bead (FB1) with the capacitors on its two sides, where the gain comes up
    # again: with that script's own numbers it passes unity twice more, and the last crossing is the one to judge. Its loop() is called here with
    # the circuit's capacitors: six 22 uF on V6 (four at the converter, one at each small converter's input: digitizer/gen/circuit.py lines 70 and
    # 96) where the script had four (it has the six since 2026-12-28, and its margin() takes the least phase of all crossings). The bead's inductance at 100 kHz is in no data sheet (the script takes 0.15 uH, an estimate): 0.1 to 1 uH
    # tried. The converter's two gains are typical only (TPS54560 SLVSBN0A 7.5: 350 uS, 17 A/V): +-25 % ASSUMED. No head, which is the least damped.
    keep = DP.C1, DP.C1_ESR, DP.C2, DP.L2, DP.L2_DCR, DP.GMEA
    fs = np.geomspace(3e3, 6e5, 900)

    def crossings(iout):
        g = np.array([DP.loop(x, iout) for x in fs])
        mag, ph = np.abs(g), np.degrees(np.unwrap(np.angle(g)))
        at = [k for k in range(len(fs) - 1) if (mag[k] > 1) != (mag[k + 1] > 1)]
        return [(fs[k], 180 + ph[k]) for k in at]

    def v6_loop(c_each, six=True):
        worst = None
        for gm, l2, dcr, iout in itertools.product((0.75, 1.0, 1.25), (0.1e-6, 0.15e-6, 0.25e-6, 0.4e-6, 0.6e-6, 1.0e-6), (0.005, 0.009), (0.3, 2.77)):
            n1 = 6 if six else 4
            DP.C1, DP.C1_ESR, DP.C2, DP.L2, DP.L2_DCR, DP.GMEA = n1 * c_each, 0.002 / n1, 2 * c_each, l2, dcr, keep[5] * gm
            x = crossings(iout)
            pm = min(x, key=lambda q: q[1])
            if worst is None or pm[1] < worst[0][1]:
                worst = (pm, len(x), gm, l2, dcr, iout)
        DP.C1, DP.C1_ESR, DP.C2, DP.L2, DP.L2_DCR, DP.GMEA = keep
        return worst
    DP.C1, DP.C1_ESR = 4 * 13e-6, 0.002 / 4             # that script as it stood until 2026-12-28, when it was given the six and a margin at every crossing
    own = crossings(0.5)
    DP.C1, DP.C1_ESR = 6 * 13e-6, 0.002 / 6
    six = crossings(0.5)
    DP.C1, DP.C1_ESR = keep[0], keep[1]
    w13, w8 = v6_loop(13e-6), v6_loop(0.65 * 13e-6)
    row(blk, "the digitizer's 6 V converter: phase left at every crossing of its loop, no head", "%.0f degrees at %.0f kHz, %d crossing%s (six capacitors on V6, as the circuit has)" % (
        six[0][1], six[0][0] / 1e3, len(six), "" if len(six) == 1 else "s"),
        "%.0f degrees at %.0f kHz (its gain x%.2f, the bead %.2f uH and %.0f mohm, %.1f A); %.0f degrees if the capacitors keep 8.5 uF each and not the 13 estimated" % (
            w13[0][1], w13[0][0] / 1e3, w13[2], w13[3] * 1e6, w13[4] * 1e3, w13[5], w8[0][1]),
        ">= 45 degrees at every crossing (ours)", min(q[1] for q in six) >= 45, w13[0][1] >= 45,
        "sim/digitizer_power.py loop() with other numbers; with the four capacitors it had until 2026-12-28: %d crossings, the last at %.0f kHz with %.0f degrees, where its margin() printed %.0f" % (
            len(own), own[-1][0] / 1e3, own[-1][1], own[0][1]))
    return dict(v6=(v6_lo, v6_typ, v6_hi), i_rx=(i_rx, i_rx_most))


# =====================================================================================================================================
# 5. The digitizer's analogue path and its clock
# =====================================================================================================================================
def digitizer_block(baseband):
    blk = "5 the digitizer's analogue path and clock"
    import itertools
    import digitizer_frontend as DF
    typ = DF.figures(DF.VAL)
    keep = DF.HEAD_POLE, DF.P2, DF.RO
    # every corner of: the coils 5 % and the 82 pF 1 %, as they are bought (digitizer/gen/circuit.py lines 192 and 193: FHW0805UF2R2JST, "82p 1%"), the
    # feedback capacitor +-0.25 pF and 0.3 pF of board over it, the resistors 1 %, the head's own pole between the ends that block 3 gives it.
    # Then the same with the coils 10 % off, which is what that script tries (one at a time) for a coil whose value moves with frequency.
    poles = (5.42e6, 5.73e6)

    def corners(coil, cap):
        rej, rip = None, None
        for sl, sc, scf, sr, pole in itertools.product((1 - coil, 1 + coil), (1 - cap, 1 + cap), (-0.25e-12, 0.55e-12), (0.99, 1.01), poles):
            v = dict(DF.VAL, L=DF.VAL["L"] * sl, C=DF.VAL["C"] * sc, Cf=DF.VAL["Cf"] + scf, Rf=DF.VAL["Rf"] * sr, Rg=DF.VAL["Rg"] / sr, Rs=DF.VAL["Rs"] * sr)
            DF.HEAD_POLE = pole
            q = DF.figures(v)
            if rej is None or q["rej"] < rej[0]["rej"]:
                rej = (q, sl, sc, pole)
            if rip is None or q["ripple"] > rip[0]["ripple"]:
                rip = (q, sl, sc, pole)
        DF.HEAD_POLE = keep[0]
        return rej, rip
    (q, sl, sc, pole), (q2, _, _, _) = corners(0.05, 0.01)
    (w, wl, _, _), (w2, _, _, _) = corners(0.10, 0.01)
    row(blk, "what folds on to the echoes (46.4 MHz and up, at 50 MS/s) is down by", "%.1f dB, worst at %.0f MHz" % (typ["rej"], typ["at"] / 1e6),
        "%.1f dB (coils %+.0f %%, 82 pF %+.0f %%, the head's pole at %.2f MHz: the parts as bought); %.1f dB if the coils are %+.0f %%" % (
            q["rej"], (sl - 1) * 100, (sc - 1) * 100, pole / 1e6, w["rej"], (wl - 1) * 100), ">= 60 dB (that script's own)",
        typ["rej"] >= 60, q["rej"] >= 60, "sim/digitizer_frontend.py figures(), all 32 corners at once where it tries them one at a time")
    row(blk, "flat from 0.15 to 3.6 MHz within", "%.2f dB" % typ["ripple"], "%.2f dB with the parts as bought; %.2f dB if the coils are 10 %% off" % (q2["ripple"], w2["ripple"]),
        "<= 0.5 dB (that script's own); and it is the same in every sweep, so the chopped path takes it out", typ["ripple"] <= 0.5, q2["ripple"] <= 0.5, "the same")
    # the driver's own loop, with the two numbers that script assumes moved against it
    pm_typ = DF.stability(DF.VAL)[1]
    DF.P2, DF.RO = keep[1] / 2, keep[2] * 2
    pm_bad = min(DF.stability(dict(DF.VAL, C=DF.VAL["C"] * sc_, Cf=DF.VAL["Cf"] + d))[1] for sc_ in (0.99, 1.01) for d in (-0.25e-12, 0.55e-12))
    DF.P2, DF.RO = keep[1], keep[2]
    row(blk, "the driver's own loop: phase left", "%.0f degrees" % pm_typ, "%.0f degrees with its second pole at %.0f MHz and its output resistance %.0f ohm (both ASSUMED there: half and double)" % (
        pm_bad, keep[1] / 2e6, keep[2] * 2), ">= 45 degrees", pm_typ >= 45, pm_bad >= 45, "sim/digitizer_frontend.py stability(); THS4521 gives neither number")
    # the drivers' output common mode: R3001 (680 ohm) and R3002 (1 kohm) from 1V8A to the VOCM pins of all four (digitizer/gen/circuit.py lines 175 and 176).
    # 1V8A +-2 % (as that circuit takes TPS7A2018), the resistors 1 %, four pins' bias current of 8 uA at most either way, the amplifier's own 4 mV.
    ratio, r_th = 1000.0 / 1680.0, 680.0 * 1000.0 / 1680.0
    cm = lambda k: 1.8 * (1 + 0.02 * k) * ratio * (1 + 0.01 * 2 * (1 - ratio) * k) + k * (4 * 8e-6 * r_th + 0.004)      # noqa: E731
    row(blk, "the drivers' output common mode, which is the converter's input common mode", "%.2f V" % cm(0), "%.3f to %.3f V; at full scale each pin swings %.2f to %.2f V" % (
        cm(-1), cm(1), cm(-1) - 0.5, cm(1) + 0.5), "1.0 V (the driver's least) to 1.3 V (the converter's most); pins 0.2 to 2.0 V",
        1.0 <= cm(0) <= 1.3, 1.0 <= cm(-1) and cm(1) <= 1.3 and cm(-1) - 0.5 >= 0.2 and cm(1) + 0.5 <= 1.8 * 0.98 + 0.2,
        "THS4521 SBOS458H, 3.3 V table: VOCM range 1.0 V least (0.8 typical), bias 8 uA, offset 4 mV, output low 0.2 V; AD9251 Rev. B table 1 (common mode 0.5 to 1.3 V) and absolute maxima (AVDD + 0.2 V)")
    # the clock's jitter against the converter's own noise, at the top of the band and a full-scale signal
    tj = math.sqrt(0.7 ** 2 + 0.3 ** 2 + 0.1 ** 2)                      # ps rms: the oscillator's limit (12 kHz to 20 MHz, SYSTEM.md); SN65LVDS1 and CDCLVD1204 together (ESTIMATE); AD9251 table 4
    snr_j = -20 * math.log10(2 * math.pi * 3.6e6 * tj * 1e-12)
    need = 10 ** (-LP.ADC_SNR / 20) / (2 * math.pi * 3.6e6) * 1e12
    row(blk, "the sampling clock's jitter: the noise it makes under a full-scale 3.6 MHz signal", "%.0f dB under it (%.2f ps rms)" % (snr_j, tj),
        "%.0f dB with three times the jitter" % (snr_j - 9.54), ">= %.0f dB, the converter's own noise as sim/level_plan.py takes it; that needs %.0f ps" % (LP.ADC_SNR, need),
        snr_j >= LP.ADC_SNR, snr_j - 9.54 >= LP.ADC_SNR, "AD9251 Rev. B table 4 (aperture uncertainty 0.1 ps rms); the oscillator's 0.7 ps limit; the rest an ESTIMATE")
    return dict(typ=typ, worst=q, wide=w)


# =====================================================================================================================================
def report():
    width = max(len(r[1]) for r in ROWS) + 2
    last = None
    fails = []
    for blk, what, typ, worst, limit, ok_t, ok_w, src in ROWS:
        if blk != last:
            print("\n== %s ==" % blk)
            last = blk
        verdict = "PASS" if ok_t and ok_w else ("SHORT AT A CORNER" if ok_t else "SHORT WITH TYPICAL PARTS")
        if not (ok_t and ok_w):
            fails.append((blk, what, verdict))
        print("%-*s typical: %s" % (width, what, typ))
        print("%-*s worst:   %s" % (width, "", worst))
        print("%-*s limit:   %s   [%s]" % (width, "", limit, src))
        print("%-*s %s" % (width, "", verdict))
    for blk, text in NOTES:
        print("\nnote, %s: %s" % (blk, text))
    print("\n%d lines, %d PASS, %d short" % (len(ROWS), len(ROWS) - len(fails), len(fails)))
    for f in fails:
        print("  %s: %s: %s" % f)
    return fails


def main(argv):
    n_mc = int(argv[argv.index("--n") + 1]) if "--n" in argv else 2000
    which = [a for a in argv if a in ("loop", "levels", "baseband", "supplies", "digitizer")]
    rng = np.random.default_rng(20261228)
    got = {}
    with get_context("fork").Pool(4) as pool:
        if not which or "loop" in which or "levels" in which or "baseband" in which:
            got["loop"] = loop_block(pool, n_mc, rng)
        if not which or "levels" in which or "baseband" in which:
            got["levels"] = levels_block(n_mc, rng, got.get("loop"))
        if not which or "baseband" in which:
            got["baseband"] = baseband_block(n_mc, rng, got.get("levels"))
        if not which or "supplies" in which:
            got["supplies"] = supplies_block()
        if not which or "digitizer" in which:
            got["digitizer"] = digitizer_block(got.get("baseband"))
    fails = report()
    if "--plot" in argv and "loop" in got and "levels" in got:
        import tol_plots as TP
        for f in (TP.loop(got["loop"], n_mc), TP.levels(got["levels"], lv_eval, (F_LO_G + F_HI_G) / 2), TP.first_board(got["levels"], got["levels"]["leaky"], 6.3)):
            print("wrote " + os.path.relpath(f, ROOT))
    return 1 if any(f[2] == "SHORT WITH TYPICAL PARTS" for f in fails) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
