#!/usr/bin/env python3
"""The numbers that the sheets print, each taken from the script the design rests on (sim/level_plan.py, sim/system_budget.py), so that a box on a sheet
cannot say something else than the design does. COMPUTED, NOT MEASURED.    python3 head/gen/sch_numbers.py prints them."""
import math
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sim"))
import level_plan as L                                                  # noqa: E402


def after(start, stages):
    """dBm after each stage, held at a stage's compression as the plan's own table holds it."""
    out, p = [], start
    for name, g, p1, *_ in stages:
        p = g if p is None else p + g
        if p1 is not None and p > p1 - 0.5:
            p = min(p, p1)
        out.append(p)
    return out


def at_jack(att):
    """(dBm out of the power amplifier, dBm at the antenna jack) with the attenuator at `att` dB: a typical board, sim/level_plan.py's soft limiter."""
    lin = SPLIT + L.TX[0][1] + L.TX[1][1] - att + L.TX[2][1]
    psat = L.TX[2][2] + 1.5
    out = lin - 10 / 4 * math.log10(1 + 10 ** ((lin - psat) * 4 / 10 / 1.0 * 0.5 * 2 / 2))
    return out, out + sum(s[1] for s in L.TX[3:])


def mw(dbm):
    return 10 ** (dbm / 10)


def round_mw(dbm):
    """Milliwatts, to two figures: a computed typical value has no more."""
    v = mw(dbm)
    k = max(0, int(math.floor(math.log10(v))) - 1)
    return "%.*f" % (max(0, 1 - int(math.floor(math.log10(v)))), round(v / 10 ** k) * 10 ** k)


VCO, PAD, BUF, BPF, LINE, SPLIT = after(None, L.SYNTH)
LO_SPLIT, LO_MIX = after(SPLIT, L.LO)
FIN = BPF + sum(L.tap(False))
FIN_JACK = BPF + sum(L.tap(True))
SYN_JACK = LINE + 20 * math.log10(50.0 / (L.JACK_TAP + 50.0))
TX_PAD = SPLIT + L.TX[0][1]
TX_ATT0 = TX_PAD + L.TX[1][1]
NF, GAIN = L.cascade(L.RX)
NF_LEAK = L.cascade([s if "ADL5380" not in s[0] else (s[0], s[1], 18.9, s[3], s[4]) for s in L.RX])[0]
TO_PAIR = GAIN + L.MIX_OPEN + L.IF_GAIN_DB
B, T = 264.9426e6, 1e-3                                                 # the sweep as the synthesizer's registers make it (docs/HEAD_INTERFACE.md)
C = 299792458.0
PER_M = 2 * B / T / C                                                   # Hz of tone for a metre of distance
PER_NS = B / T * 1e-9


def tone(metres):
    f = PER_M * metres
    return "%.0f kHz" % (f / 1e3) if f < 1e6 else "%.2f MHz" % (f / 1e6)


ISOLATION = 57.0                                        # dB from the transmit panel's jack to the receive panel's, V to V, as solved (antenna/PANEL_NUMBERS.md)


def more_power(a=24.0, b=28.0):
    """dB of image that going from a to b dBm buys, the leakage's noise taken off."""
    return (b - a) - (L.leaky(b, ISOLATION, L.TAU_LEAK) - L.leaky(a, ISOLATION, L.TAU_LEAK))


def first_high_pass(f):
    """What the high-pass before the gain takes off a tone, dB."""
    return 10 * math.log10(1 + (L.HIGH_PASS[0] / f) ** 2)


def high_pass(f):
    """dB that the two high-pass poles near 90 kHz take off a tone (sim/level_plan.py's "The IF band")."""
    return L.high_pass(f)


if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.isupper() and isinstance(v, float):
            print("%-9s %.4g" % (k, v))
    for a in (0, 4, 8, 14, 31.75):
        print("attenuator %5.2f dB: %.1f dBm from the amplifier, %.1f dBm = %s mW at the jack" % ((a,) + at_jack(a) + (round_mw(at_jack(a)[1]),)))
    print("tones: 50 m %s, 300 m %s, 1.5 km %s; the high-passes take %.0f dB off 1.3 kHz" % (tone(50), tone(300), tone(1500), high_pass(1.3e3)))
