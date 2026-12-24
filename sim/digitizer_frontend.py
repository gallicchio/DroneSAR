#!/usr/bin/env python3
"""DroneSAR-D: from the head's pair to the converter. Is the band flat, are the folds down, do four channels agree?

    $EM sim/digitizer_frontend.py            the chosen values: response, folds, loading, noise, stability, tolerance (10 s)
    $EM sim/digitizer_frontend.py search     every combination of stocked values, the best ten (20 s)

One leg of a balanced circuit, as a small nodal solve in complex numbers:

    head: 50 ohm - 3.3 nF - (536 ohm to ground) -> pin -> Rg -> amplifier (Rf || Cf) -> Rs -> L -> C (across the pair) -> converter

What it is held against is docs/HEAD_INTERFACE.md, "What the digitizer must do with the four pairs": 10 k and 20 pF a leg at the pin;
flat to 0.5 dB from 0.15 to 3.6 MHz; 60 dB down from 46 MHz up, the head's own pole counted; four channels alike to 0.1 dB and 1 degree;
4 V peak to peak at the pins fits the converter's 2 V; and +-2.3 V a leg, the head's amplifiers at their rails, breaks nothing.

The last one sets the gain. The first choice was a half, so that 4 V filled the converter; +-2.3 V then puts 2.5 V on a pin that stands its supply
+ 0.2 V, 1.93 V at the least. At a quarter the head's amplifiers reach their rails before the converter is hurt. The price is 6 dB less of the
head's noise over the converter's: 0.2 dB of noise in all instead of 0.06. A step from rail to rail through the head's 3.3 nF is twice 2.3 V for
two microseconds; there the driver's own lower rail is the limit (its common-mode loop then holds the other leg near twice 1.07 V less 0.1): 2.0 to
2.1 V behind 47 ohm. That sentence is reasoning, not a data sheet's.

From data sheets: THS4521 at 3.3 V (4.6 nV/rtHz, 0.6 pA/rtHz, gain-bandwidth 93 MHz, 0.7 pF between its inputs); AD9251-80 (6 pF a pin,
0.98 LSB rms, 2 V span, 14 bits). ASSUMED, and marked so where printed: the amplifier's second pole and open-loop output resistance, its
summing node's stray 0.5 pF, the capacitor's 0.5 nH. From listings: the coil's self-resonance (170 MHz), its 1.5 ohm and 5 %.
"""
import itertools
import sys

import numpy as np

FS = 50e6
HEAD_POLE = 5.6e6                       # the head's one low-pass pole (sim/level_plan.py)
HEAD_NOISE = 495e-9                     # V/rtHz across a pair, a load on the receive jack (HEAD_INTERFACE.md)
BAND = (0.15e6, 3.6e6)
K4T = 4 * 1.380649e-23 * 300.0
GBW, P2, RO = 93e6, 200e6, 40.0         # P2, RO assumed
CIN = 2 * 0.7e-12 + 0.5e-12             # a leg's share of the pin's 0.7 pF differential, and a stray (assumed)
L_SRF, C_ESL, DCR = 170e6, 0.5e-9, 1.5  # the coil's listing (FHW0805UF); 0.5 nH assumed
VOCM = (1.00, 1.093)                    # V, least and most (digitizer/gen/circuit.py proves it from the divider)
PIN_LIMIT = (-0.3, 1.73 + 0.2)          # V: AD9251 absolute maximum, AVDD + 0.2 V, with AVDD at its lowest behind the bead
OVERDRIVE = 2.3                         # V a leg (HEAD_INTERFACE.md)
VAL = dict(Rg=10e3, Rf=2.49e3, Cf=5.1e-12, Rs=47.0, L=2.2e-6, C=82e-12)


def par(*z):
    return 1.0 / sum(1.0 / x for x in z)


def leg(f, v, head=True, amp=True):
    """(voltage at the converter's pin / voltage behind the head's 50 ohm; voltage at the header's pin / the same; loop gain)."""
    s = 2j * np.pi * f
    zf = par(v["Rf"] + 0j, 1 / (s * v["Cf"]))
    zl = par(s * v["L"] + DCR, 1 / (s * (1 / ((2 * np.pi * L_SRF) ** 2 * v["L"]))))
    zc = par(1 / (s * 2 * v["C"]) + s * C_ESL / 2, 1 / (s * 6e-12))        # the differential capacitor is twice itself to the middle
    zs = v["Rs"] + zl
    zload = zs + zc
    a = GBW / (1j * f + GBW / 10 ** (119 / 20)) / (1 + 1j * f / P2)
    zi = 1 / (s * CIN)
    # node x: summing; node o: output behind RO. source at the pin: vp
    #   (vp-x)/Rg + (o-x)/zf - x/zi = 0 ;  (-a x - o)/RO = (o-x)/zf + o/zload
    gx = 1 / v["Rg"] + 1 / zf + 1 / zi
    # o = [-a/RO + 1/zf] x / (1/RO + 1/zf + 1/zload)
    k = (-a / RO + 1 / zf) / (1 / RO + 1 / zf + 1 / zload)
    x = (1 / v["Rg"]) / (gx - k / zf)                                     # for vp = 1
    out = k * x * zc / (zs + zc)
    zin = v["Rg"] / (1 - x)
    lg = a * (1 / RO) / (1 / RO + 1 / (zf + par(v["Rg"] + 0j, zi)) + 1 / zload) * par(v["Rg"] + 0j, zi) / (zf + par(v["Rg"] + 0j, zi))
    if not head:
        return out, np.ones_like(f), lg
    zp = par(536.0 + 0j, zin, 1 / (s * 5e-12))                            # 5 pF: the header and a short track (assumed)
    pin = zp / (zp + 50.0 + 1 / (s * 3.3e-9))
    return out * pin / (1 + 1j * f / HEAD_POLE), pin, lg


def db(x):
    return 20 * np.log10(np.abs(x))


def figures(v):
    fb = np.linspace(*BAND, 120)
    h, _, _ = leg(fb, v)
    hp = 1 / (1 + 0.082e6 / (1j * fb))                                    # the head's own second high-pass, taken out of "flat"
    flat = db(h / hp)
    ref = db(leg(np.array([1e6]), v)[0])[0]
    fs = np.concatenate([np.linspace(46.4e6, 60e6, 40), np.linspace(60e6, 6e9, 400)])
    rej = db(leg(fs, v)[0]) - ref
    return dict(ripple=flat.max() - flat.min(), rej=-rej.max(), at=fs[rej.argmax()], gain=ref, tilt=flat[-1] - flat[0])


def noise(v):
    f = np.array([0.2e6, 1e6, 3e6])
    g = v["Rf"] / v["Rg"]
    amp = np.sqrt(2 * K4T * v["Rg"] * g ** 2 + 2 * K4T * v["Rf"] + (4.6e-9 * (1 + g)) ** 2 + 2 * (0.6e-12 * v["Rf"]) ** 2 + 2 * K4T * v["Rs"])
    adc = 0.98 * 2.0 / 2 ** 14 / np.sqrt(FS / 2)
    sig = HEAD_NOISE * np.abs(leg(f, v, head=False)[0])
    return f, sig, amp, adc


def stability(v):
    f = np.logspace(5, 9, 4000)
    lg = leg(f, v)[2]
    i = np.where(np.abs(lg) < 1)[0][0]
    return f[i], 180 + np.degrees(np.unwrap(np.angle(lg)))[i]


def tolerance(v, n=3000, seed=1):
    """Two channels made of parts from the same reels: their difference. Uniform within the tolerance bought."""
    r = np.random.default_rng(seed)
    f = np.linspace(*BAND, 12)
    tol = dict(Rg=0.01, Rf=0.01, Cf=None, Rs=0.01, L=0.05, C=0.01)

    def one():
        w = {}
        for k, x in v.items():
            w[k] = x + 0.25e-12 * r.uniform(-1, 1) if tol[k] is None else x * (1 + tol[k] * r.uniform(-1, 1))
        return leg(f, w)[0]
    d = np.array([one() / one() for _ in range(n)])
    a, p = np.abs(db(d)), np.abs(np.degrees(np.angle(d)))
    flat = np.abs(db(d) - db(d)[:, :1])
    dt = np.degrees(np.angle(d))
    # what is left when the chopper has measured each channel at 0.5, 1.5, 2.5 and 3.5 MHz (its odd harmonics) and the ratio is
    # drawn between them as a + b f^2 in dB and c f + d f^3 in degrees
    m = np.array([np.argmin(np.abs(f - x)) for x in (0.5e6, 1.5e6, 2.5e6, 3.5e6)])
    ea, ep = [], []
    for g, q in zip(db(d), dt):
        ea.append(np.abs(np.polyval(np.polyfit(f[m] ** 2, g[m], 1), f ** 2) - g).max())
        k = np.linalg.lstsq(np.c_[f[m], f[m] ** 3 / 1e12], q[m], rcond=None)[0]
        ep.append(np.abs(np.c_[f, f ** 3 / 1e12] @ k - q).max())
    pc = lambda x: np.percentile(x, 95)                                                                                    # noqa: E731
    return pc(a.max(1)), pc(p.max(1)), pc(flat.max(1)), pc(np.abs(dt - dt[:, 6:7] * f / f[6]).max(1)), pc(ea), pc(ep)


def search():
    best = []
    for cf, rs, l, c in itertools.product((3.9, 4.3, 4.7, 5.1, 5.6), (47, 56, 68, 82, 100, 120, 150), (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3),
                                          (47, 56, 68, 82, 100, 120, 150)):
        v = dict(VAL, Cf=cf * 1e-12, Rs=float(rs), L=l * 1e-6, C=c * 1e-12)
        q = figures(v)
        if q["rej"] >= 60:
            best.append((q["ripple"], q["rej"], cf, rs, l, c))
    good = [b for b in best if b[0] <= 0.25 and b[1] >= 62]
    out = []
    for r, q, cf, rs, l, c in good:
        a, p, fl, dv, _, _ = tolerance(dict(VAL, Cf=cf * 1e-12, Rs=float(rs), L=l * 1e-6, C=c * 1e-12), n=250)
        out.append((fl, a, p, dv, r, q, cf, rs, l, c))
    out.sort()
    print("%d combinations put the folds 60 dB down; %d of them 62 with 0.25 dB of ripple. Those whose channels agree best:" % (len(best), len(good)))
    print("two channels, 95 of 100: gain, after one number each; phase, after one number each;  ripple  folds   Cf   Rs    L    C")
    for b in out[:10]:
        print("%30.2f %6.2f dB %14.1f %6.2f deg %14.2f %6.1f  %4.1f %4d %4.1f %4d" % (b[1], b[0], b[2], b[3], *b[4:]))


if __name__ == "__main__":
    if sys.argv[1:] == ["search"]:
        search()
        sys.exit()
    v = VAL
    bad = 0

    def line(what, got, ok):
        global bad
        bad += not ok
        print("%-4s %-62s %s" % ("ok" if ok else "OUT", what, got))
    q = figures(v)
    print("Rg %.0f, Rf %.0f, Cf %.1f pF, Rs %.0f, L %.1f uH, C %.0f pF across the pair" % (v["Rg"], v["Rf"], v["Cf"] * 1e12, v["Rs"], v["L"] * 1e6, v["C"] * 1e12))
    line("flat over 0.15 to 3.6 MHz, the head's pole counted (0.5 dB)", "%.2f dB" % q["ripple"], q["ripple"] <= 0.5)
    line("down from 46.4 MHz up, the head's pole counted (60 dB)", "%.1f dB, worst at %.0f MHz" % (q["rej"], q["at"] / 1e6), q["rej"] >= 60)
    fs = np.linspace(46.4e6, 6e9, 3000)
    own = db(leg(fs, v, head=False)[0]) - db(leg(np.array([1e6]), v, head=False)[0])[0]
    print("     the digitizer's three poles alone: %.1f dB at 46.4 MHz" % -own[0])
    g = abs(leg(np.array([1e6]), v, head=False)[0][0])
    line("4 V peak to peak at the pins fits the converter's 2 V", "%.2f V: the converter is full at %.1f V" % (4 * g, 2 / g), 4 * g <= 2.0)
    top = 1.01 * np.abs(leg(np.linspace(0.05e6, 5e6, 200), v, head=False)[0]).max()
    lo, hi = VOCM[0] - OVERDRIVE * top, VOCM[1] + OVERDRIVE * top
    line("+-2.3 V a leg keeps the converter's pins inside their rating (-0.3 to 1.93 V)", "%.2f to %.2f V" % (lo, hi), lo >= PIN_LIMIT[0] and hi <= PIN_LIMIT[1])
    f, sig, amp, adc = noise(v)
    tot = np.sqrt(amp ** 2 + adc ** 2)
    for a, b in zip(f, sig):
        line("what the digitizer adds to the head's noise at %.1f MHz (0.25 dB)" % (a / 1e6), "%.2f dB (%.0f against %.0f and %.0f nV/rtHz: amplifier, converter)" % (
            20 * np.log10(np.hypot(b, tot) / b), b * 1e9, amp * 1e9, adc * 1e9), 20 * np.log10(np.hypot(b, tot) / b) <= 0.25)
    hp0 = 1 / (2 * np.pi * 3.3e-9 * (536 + 50))
    hp1 = 1 / (2 * np.pi * 3.3e-9 * (1 / (1 / 536 + 1 / v["Rg"]) + 50))
    line("the head's 82 kHz pole moves (5 %)", "%.1f %% (%.1f to %.1f kHz)" % (100 * (hp1 / hp0 - 1), hp0 / 1e3, hp1 / 1e3), hp1 / hp0 < 1.05)
    fc, pm = stability(v)
    line("the amplifier's loop: phase left at unity gain (50 degrees; its second pole assumed)", "%.0f degrees at %.0f MHz" % (pm, fc / 1e6), pm > 50)
    a, p, fl, dv, ea, ep = tolerance(v)
    line("two channels, 95 of 100 pairs, by the chopper: gain (0.1 dB)", "%.3f dB; uncorrected %.2f, with one number each %.2f" % (ea, a, fl), ea <= 0.1)
    line("two channels, 95 of 100 pairs, by the chopper: phase (1 degree)", "%.3f degrees; uncorrected %.1f, with one delay each %.2f" % (ep, p, dv), ep <= 1.0)
    for what, w in (("0.3 pF of stray over Rf", dict(Cf=v["Cf"] + 0.3e-12)), ("the coils 10 % high", dict(L=1.1 * v["L"])), ("the coils 10 % low", dict(L=0.9 * v["L"]))):
        q = figures(dict(v, **w))
        line("with " + what + ": ripple (0.5 dB), folds (60 dB)", "%.2f dB, %.1f dB" % (q["ripple"], q["rej"]), q["ripple"] <= 0.5 and q["rej"] >= 60)
    for hp in (0.9 * HEAD_POLE, 1.1 * HEAD_POLE):                         # its capacitors are 5 %, its resistors 1 %
        globals()["HEAD_POLE"] = hp
        q = figures(v)
        line("with the head's pole at %.1f MHz: ripple (0.5 dB), folds (60 dB)" % (hp / 1e6), "%.2f dB, %.1f dB" % (q["ripple"], q["rej"]), q["ripple"] <= 0.5 and q["rej"] >= 60)
    sys.exit(bool(bad))
