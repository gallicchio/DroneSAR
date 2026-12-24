#!/usr/bin/env python3
"""Is the baseband amplifier stable? THS4541, by its data sheet's own method (section 8.3: figures 65 to 67, table 2).

    python3 sim/if_stability.py          standard library only; exit 1 if the circuit as drawn has under 45 degrees

An amplifier with feedback oscillates if, at the frequency where the signal comes round the loop upside down (-180 degrees), it comes round
larger than it left. Round the loop is: the amplifier's own gain, divided by the "noise gain", the share of the output that is fed back,
upside down. This part is "slightly decompensated": its own gain levels off near 7 dB from 600 to 800 MHz, just where its phase passes -180.
So the noise gain has to be well over 7 dB up there, and there it is set by capacitors alone: 1 + C(input) / C(feedback).
A feedback capacitor by itself, the ordinary way to make a low-pass, brings it to 1 and makes an oscillator.

Not to be checked with TI's SPICE model (SBOM932A, version 2.0 of 2018, read 2026-12-24). The model has one pole at 2.1 GHz over the main one: at 765 MHz
it says +0.6 dB and -110 degrees where the data sheet's figures say +7 dB and -180. With it the circuit that oscillates by the figures has 84 degrees in hand.
On the first board: look for a line at 600 to 900 MHz on I1, Q1, I2, Q2 with a spectrum analyzer.
"""
import cmath
import math
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "head", "gen"))
import circuit                                                          # noqa: E402

# the amplifier's own gain and phase, read by eye off figures 66 and 67 (about +-1 dB, +-3 degrees)
GAIN = [(10, 38.5), (20, 32.6), (50, 24.6), (100, 18.7), (200, 13.0), (300, 10.0), (400, 8.2), (500, 7.2), (600, 6.9), (700, 7.0), (800, 7.05),
        (900, 6.0), (1000, 3.7)]                                        # MHz, dB
PHASE = [(10, -90.5), (100, -93), (200, -97), (300, -101.5), (400, -107), (500, -114.5), (600, -127), (650, -138), (700, -153), (750, -173),
         (765, -180), (800, -200), (900, -250), (1000, -300)]           # MHz, degrees
CIN = 1.7                                                               # pF a side: 0.85 between the inputs


def value(text):
    """'5k1' -> 5100, '150R' -> 150, '5p6 RF' -> 5.6 (pF)."""
    a, u, b = re.match(r"(\d+)([Rkp])(\d*)", text).groups()
    return float(a + "." + (b or "0")) * {"R": 1.0, "k": 1e3, "p": 1.0}[u]


def drawn():
    """(feedback ohm, feedback pF, ohm from the mixer, pF across the inputs) of the four amplifiers in the circuit, which have to be alike."""
    parts = circuit.build().parts
    sets = {tuple(value(parts[k % n].type.value) for k in ("R%d11", "C%d11", "R%d01", "C%d24")) for n in (23, 24, 33, 34)}
    if len(sets) != 1:
        raise SystemExit("the four baseband amplifiers are not alike: %s" % sorted(sets))
    rf, cf, rin, cd = sets.pop()
    return rf, cf, rin + 25.0, cd                                       # 25: half the ADL5380's 50 ohm


RF, CF, RG, CDIFF = drawn()


def at(table, f):
    """Between two points, straight on a logarithmic frequency axis."""
    for (a, x), (b, y) in zip(table, table[1:]):
        if a <= f <= b:
            return x + (y - x) * math.log(f / a) / math.log(b / a)
    raise ValueError(f)


def loop(f, rf, cf, rg, cin):
    """(dB, degrees) once round the loop at f MHz. Capacitors in pF, each side to the middle."""
    s = 2j * math.pi * f * 1e6
    ng = 1 + (1 / rg + s * cin * 1e-12) / (1 / rf + s * cf * 1e-12)
    return at(GAIN, f) - 20 * math.log10(abs(ng)), at(PHASE, f) - math.degrees(cmath.phase(ng))


def judge(rf, cf, rg, cin):
    """(crossover MHz, phase margin there or None, loop gain in dB at -180 degrees)."""
    fs = [10 * 100 ** (k / 4000) for k in range(4001)]
    pts = [(f,) + loop(f, rf, cf, rg, cin) for f in fs]
    cross = [(a[0], 180 + a[2]) for a, b in zip(pts, pts[1:]) if a[1] > 0 >= b[1]]
    turn = [a[1] for a, b in zip(pts, pts[1:]) if a[2] > -180 >= b[2]]
    worst = min(cross, key=lambda c: c[1]) if cross else (None, None)
    return worst[0], worst[1], (turn[0] if turn else None)


def closed(f, cdiff):
    """The amplifier's gain at f MHz with its finite loop gain, dB, mixer to output."""
    s = 2j * math.pi * f * 1e6
    yf, yi = 1 / RF + s * CF * 1e-12, 1 / RG
    ng = 1 + (yi + s * (CIN + 2 * cdiff) * 1e-12) / yf
    a = 850.0 / f * cmath.exp(-1j * math.pi / 2)                        # 850 MHz of gain-bandwidth
    return 20 * math.log10(abs(yi / yf / (1 + ng / a)))


def main():
    rows = [("the data sheet's gain of 0.1: it says 18 degrees", 402, 0.2, 4020, CIN), ("its gain of 1: 41", 402, 0.2, 402 / 0.94, CIN),
            ("its gain of 2: 59", 402, 0.2, 402 / 1.85, CIN),
            ("ours with nothing across the inputs", RF, CF, RG, CIN), ("ours with 5.6 pF", RF, CF, RG, CIN + 11.2),
            ("**ours as drawn, %g pF**" % CDIFF, RF, CF, RG, CIN + 2 * CDIFF), ("as drawn, and 2 pF of board on each input", RF, CF, RG, CIN + 2 * CDIFF + 2),
            ("as drawn, 10 % less across, 10 % more in feedback", RF, CF * 1.1, RG, CIN + 2 * CDIFF * 0.9)]
    print("| THS4541 | crosses 0 dB at | phase margin | loop gain at -180 degrees |\n|---|---|---|---|")
    got = {}
    for name, *v in rows:
        f, pm, g = got[name] = judge(*v)
        bad = g is not None and g > 0
        print("| %s | %s | %s | %s%s |" % (name, "%.0f MHz" % f if f else "-", "none" if bad else "%.0f degrees" % pm,
                                         "%+.1f dB" % g if g is not None else "-", ": oscillates" if bad else ""))
    print("\nWhat the %g pF does to the echoes: %s." % (CDIFF, ", ".join(
        "%+.2f dB at %g MHz" % (closed(f, CDIFF) - closed(f, 0), f) for f in (1, 2.65, 5.6))))
    ok = all(got[r[0]][2] < 0 and got[r[0]][1] >= 45 for r in rows[5:])
    print("the baseband amplifiers are stable, %.0f degrees at least" % min(got[r[0]][1] for r in rows[5:]) if ok else "NOT STABLE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
