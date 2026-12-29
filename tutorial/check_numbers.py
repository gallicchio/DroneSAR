#!/usr/bin/env python3
"""Every number the tutorial in README.md gives, computed from the design's own, and whether the README still says so.

    python3 tutorial/check_numbers.py         print them; ends with an error if the README's words and these differ (1 s)"""
import json
import math
import os
import sys

import radar as R

r, lam = R.R0, R.LAM
S = R.PT * R.GH / (4 * math.pi * r ** 2)                # W/m2 at the scene
E = math.sqrt(2 * 376.73 * S)                           # V/m, peak
back = S * R.CORNER / (4 * math.pi * r ** 2)            # W/m2 at the drone
area = R.GH * lam ** 2 / (4 * math.pi)
echo = back * area
noise = R.B.K * R.B.T0 * R.NF / R.T
n40, L = len(R.track(40.0)), 40.0
dbm = lambda w: 10 * math.log10(w * 1000)               # noqa: E731
rh, rv = R.fresnel()
turn = lam / 2
A, B = -2.5, 2.5
SAY = [
    ("wavelength in the middle of the sweep, mm", lam * 1e3, "51.8 mm"),
    ("one turn of phase, mm of distance", turn * 1e3, "25.9 mm"),
    ("power through a square metre at 300 m, uW", S * 1e6, "2.2 µW"),
    ("field there, peak, mV/m", E * 1e3, "40 mV/m"),
    ("cross-section of the 30 cm reflector, m2", R.CORNER, "12.6 m²"),
    ("what it seems to send back evenly, uW", S * R.CORNER * 1e6, "27 µW"),
    ("what it really catches, uW", S * 0.30 ** 2 / math.sqrt(3) * 1e6, "0.1 µW"),
    ("a mirror ball of that cross-section, m across", 2 * math.sqrt(R.CORNER / math.pi), "4 m across"),
    ("the panel's area for catching, cm2", area * 1e4, "52 cm²"),
    ("its echo, pW", echo * 1e12, "0.13 pW"),
    ("the same, dBm", dbm(echo), "−99 dBm"),
    ("noise in one sweep, dBm", dbm(noise), "−139 dBm"),
    ("delay from 300 m, us", 2 * r / R.C * 1e6, "2.00 µs"),
    ("tone from 300 m, kHz", R.K * 2 * r / R.C / 1e3, "530 kHz"),
    ("cell of distance, m", R.C / (2 * R.BW), "0.57 m"),
    ("the 1 ms sweep in km of wave", R.C * R.T / 1e3, "300 km"),
    ("sweeps a second", 1 / R.PRI, "909"),
    ("metres flown between sweeps of one polarization, mm", R.STEP * 1e3, "11 mm"),
    ("turns over 8 m to each side", 2 * (math.hypot(r, 8) - r) / lam, "4.1 turns"),
    ("change of distance over it, m", math.hypot(r, 8) - r, "0.11 m"),
    ("sweeps in 40 m", n40, "3636"),
    ("seconds for it", L / R.V, "8 seconds"),
    ("sharpness from 40 m, m", lam * r / (2 * L), "0.19\\ \\mathrm{m}"),
    ("a real antenna as sharp, m", lam * r / (lam * r / (2 * L)), "80 m"),
    ("one panel's own beam at 300 m, m", 2 * r * math.tan(math.radians(17.5)), "190 m"),
    ("what adding them wins over noise, dB", 10 * math.log10(n40), "36 dB"),
    ("quarter wave, mm", lam / 4 * 1e3, "13 mm"),
    ("stripes of two places 1 m apart, on the ground at 300 m, m", lam * r / 2, "7.8 m"),
    ("enough for an echo from the beam's edge, mm", lam / 4 / math.sin(math.radians(17.5)) * 1e3, "43 mm"),
    ("cell of distance with the ends faded, m", 1.44 * R.C / (2 * R.BW), "0.81 m"),
    ("sharpness along the track with the ends faded, m", 1.44 * lam * r / (2 * L), "0.28 m"),
    ("a turn of phase between passes 1.2 m apart, m of height", lam * r / (2 * 1.2), "6.5 m"),
    ("an eighth of a turn, mm", turn / 8 * 1e3, "3.2 mm"),
    ("stripes on the ground, cm", turn / math.cos(R.GRAZE) * 100, "2.8 cm"),
    ("angle above the horizon, degrees", math.degrees(R.GRAZE), "21.5°"),
    ("Brewster's angle above the horizon, degrees", math.degrees(math.atan(1 / math.sqrt(R.SOIL.real))), "19.5°"),
    ("flat soil reflects, H, % of the power", 100 * abs(rh) ** 2, "58 %"),
    ("V", 100 * abs(rv) ** 2, "0.2 %"),
    ("a turn of phase between passes 2.4 m apart, m of height", lam * r / (2 * 2.4), "3.2 m"),
    ("one millimetre of track in that pair 1.2 m apart, m of height", lam * r / (2 * 1.2) / (turn * 1e3), "0.25 m"),
    ("sharpness in height from sixteen passes, m", lam * r / (2 * 9.0), "0.86 m"),
    ("between passes 0.6 m apart: height repeats every, m", lam * r / (2 * 0.6), "13 m"),
    ("from under the drone to the lower edge of the images, m", R.Y0 - 35, "244 m"),
    ("V sweeps behind H sweeps, mm", R.STEP / 2 * 1e3, "5.5 mm"),
    # the film `pair` (anim_method.pair_numbers has the same sums; that file draws, so it is not imported here): A abreast of the middle of the flight's 40 m, B 5 m on
    ("two reflectors 5 m apart: most that their distances differ, m", max(abs(math.hypot(r, x - A) - math.hypot(r, x - B)) for x in (-L / 2, L / 2)), "0.33 m"),
    ("and how often the wrong one's arrow turns", abs(sum(s * (math.hypot(r, s * L / 2 - A) - math.hypot(r, s * L / 2 - B)) for s in (1, -1))) * 2 / lam, "26 times"),
]


def main():
    text = open(os.path.join(os.path.dirname(R.HERE), "README.md"), encoding="utf-8").read()
    bad = 0
    import board_numbers                                # the third's, from the layout's scripts and the stored field solves
    import circuit_numbers                              # the second tutorial's, from the circuit's own scripts
    kept = {r["what"]: r for r in json.load(open(os.path.join(os.path.dirname(R.HERE), "processing", "results", "flight.json")))}["4 m/s of wind, with a base"]     # what processing/flight.py last gave
    path = [("the drone strays from its line by, cm", kept["strays"] / 10, "6 cm"), ("its path from receiver and base, mm", kept["near"], "2.3"), ("and with the motion sensor, mm", kept["sensor"], "0.9 mm")]
    for name, v, say, *tol in SAY + path + circuit_numbers.say() + board_numbers.say():
        tol = tol[0] if tol else None
        word = "".join(c for c in say.replace("−", "-").replace(",", "").split()[0] if c in "0123456789.-")
        if tol == 0:                                    # a number that the page gives in words
            fits = abs(v - round(v)) < 1e-6
        else:
            num, digits = float(word), len(word.partition(".")[2])
            fits = abs(v - num) <= (tol or 0.5001 * 10 ** -digits) or (num >= 100 and abs(v / num - 1) < 0.01)
        there = say in text
        bad += not (fits and there)
        print("%-62s %10.4g   %-10s %s" % (name, v, say, "" if fits and there else "WRONG" if not fits else "NOT IN THE README"))
    import question_numbers                             # and docs/QUESTIONS.md, a page of its own
    bad += question_numbers.main()
    print("ok" if not bad else "%d to mend" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
