#!/usr/bin/env python3
"""Every number in docs/QUESTIONS.md (what people ask after the talk), computed from the design's own, and whether the page still says so.

    python3 tutorial/question_numbers.py      ends with an error if the page's words and these differ (1 s; tutorial/check_numbers.py asks it too)"""
import math
import os
import sys

import circuit_numbers as CN
import radar as R

k, h, c = R.B.K, 6.62607015e-34, 299792458.0
F, LAM, B, T = c / R.LAM, R.LAM, R.BW, R.T
P100, P250 = 0.1, 0.25                                  # W at the panel's jack: the plan's two powers
G_CATCH = 10 ** 1.4                                     # 14 dBi, what the plan asks of a panel
AREA = G_CATCH * LAM ** 2 / (4 * math.pi)
T_RX = 290 * (10 ** 0.29 - 1)                           # K, from the noise figure of 2.9 dB (circuit_numbers.py has it from the stages)
KEPT = 3.1e6 - 0.22e6                                   # Hz, the tones that are recorded
SUN = 64e-22                                            # W/m2/Hz: the quiet Sun at 10.7 cm, the least there is; at 5 cm it is brighter, so this is a floor
BEAM = math.radians(17.5)                               # half of a panel's beam along the track


def refractivity(t, p=1013.0, e=10.0):
    """N units of air at t kelvin, p hPa in all, e hPa of them water (ITU-R P.453)."""
    return 77.6 * (p - e) / t + 72.0 * e / t + 3.75e5 * e / t ** 2


def strangers(who, how):
    """dB of noise in the image that other people's transmitters add, as recorded (raw) or cleaned (weigh): processing/interference.py's table."""
    import json
    return json.load(open(os.path.join(os.path.dirname(R.HERE), "processing", "results", "interference.json")))["cases"][who]["noise"][how]


def say():
    quantum = h * F
    sent = P100 * T / quantum
    t_sun = SUN * AREA / (2 * k)
    sigma = (T_RX + 10 + 0.13 * 290) / math.sqrt(KEPT * 1.0)                 # 10 K of sky, and 13 % of the wave lost in the panel at 290 K
    return [
        ("energy of one sweep, mJ", P100 * T * 1e3, "0.1 mJ"),
        ("a pulse as sharp, ns", 1e9 / B, "3.8 ns"),
        ("its peak power for the same energy, kW", P100 * T * B / 1e3, "26 kW"),
        ("the whole band sampled: two receivers, I and Q, 14 bits, GB/s", 4 * B * 14 / 8 / 1e9, "1.9 GB/s"),
        ("what is recorded instead, MB/s", 25.7, "26 MB/s"),
        ("how long the phase of heat lasts in this band, ns", 1e9 / B, "about 4 ns"),
        ("sweeps from one side of the beam to the other at 300 m, m flown", 2 * R.R0 * math.tan(BEAM), "190 m", 1.0),
        ("sharpness from all of that, mm", LAM / (4 * math.sin(BEAM)) * 1e3, "43 mm"),
        ("one degree in the air's temperature, mm in 300 m", abs(refractivity(289) - refractivity(288)) * 1e-6 * 300e3, "0.4 mm"),
        ("and in 1 km, mm", abs(refractivity(289) - refractivity(288)) * 1e-6 * 1e6, "1.3 mm"),
        ("the air's delay over 300 m, cm of path", refractivity(288) * 1e-6 * 300e2, "10 cm", 0.5),
        ("noise that a suburb's Wi-Fi adds, dB", strangers("suburb", "raw"), "5.2 dB of noise to"),
        ("what the cleaner leaves of it, dB", strangers("suburb", "weigh"), "0.2 are left after"),
        ("the same with channels of 80 MHz, dB", strangers("wide", "weigh"), "0.6 if its channels"),
        ("a campus's, dB", strangers("campus", "raw"), "12.5, and"),
        ("what is left of that, dB", strangers("campus", "weigh"), "2.9 are left. How"),
        ("fifteen steady tones of -95 dBm, dB", strangers("clocks", "raw"), "4.7 dB of noise. They"),
        ("what is left of them, dB", strangers("clocks", "weigh"), "0.4 dB are left."),
        ("what the Sun adds in the beam, K, at least", t_sun, "1.2 K"),
        ("the receiver's scatter in one second, K", sigma, "0.2 K"),
        ("thermal photons in a mode at 290 K", k * 290 / quantum, "about 1000", 60),
        ("250 mW and not 100, less what the louder leakage costs, dB", 10 * math.log10(2.5) - (CN.L.leaky(24, CN.ISOLATION, CN.TAU) - CN.L.leaky(20, CN.ISOLATION, CN.TAU)), "3.4"),
        ("photons sent in one sweep, 1e19", sent / 1e19, "2.6 × 10¹⁹"),
        ("modes in one sweep, thousands", B * T / 1e3, "265,000"),
        ("photons sent in each, 1e14", sent / (B * T) / 1e14, "10¹⁴", 0.1),
        ("this receiver behind 40 dB of cold gain, mK", T_RX / 1e4 * 1e3, "28 mK", 1),
        ("where 250 mW from a panel is 1 mW/cm2, cm", math.sqrt(P250 * G_CATCH / (4 * math.pi * 10.0)) * 100, "22 cm"),
        ("the power on a square metre at 300 m, uW", P100 * 10 ** 1.4 / (4 * math.pi * 300 ** 2) * 1e6, "2.2 µW"),
    ]


def main():
    path = os.path.join(os.path.dirname(R.HERE), "docs", "QUESTIONS.md")
    text = open(path, encoding="utf-8").read()
    bad = 0
    for name, v, s, *tol in say():
        word = "".join(ch for ch in s.replace(",", "").replace("about ", "").split()[0] if ch in "0123456789.")
        num, digits = float(word) if s != "10¹⁴" else 1.0, len(word.partition(".")[2])
        num = num / 1e3 if s == "265,000" else num
        fits = abs(v - num) <= (tol[0] if tol else 0.5001 * 10 ** -digits)
        there = s in text
        bad += not (fits and there)
        print("%-66s %10.4g   %-12s %s" % (name, v, s, "" if fits and there else "WRONG" if not fits else "NOT IN docs/QUESTIONS.md"))
    print("docs/QUESTIONS.md: %s" % ("ok" if not bad else "%d to mend" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
