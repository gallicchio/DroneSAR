#!/usr/bin/env python3
"""A shield can is a cavity. If its lowest resonance falls in the radar's band, the can couples what it was meant to separate.

    python3 sim/can_modes.py        exits 1 if a chosen can resonates below 1.1 x 5925 MHz

A box a x b x h with h the smallest rings first at f = c/2 sqrt(1/a^2 + 1/b^2) (its TE101 mode; the height does not matter). Its floor is the
ground copper on top of the board, so the board itself is not inside; the parts are, and lower it: modelled as a layer spread over the floor,
eps_eff = h / (sum of t / eps), a slab across the mode's field (which points up). Computed, not measured. The layer was a guess until 2026-12-29
(the prepreg and 0.5 mm of parts, which gave 6.7 and 7.6 GHz). Since then it is what makes this formula agree with whole shields solved in 3D
(sim/field/can.py): 7.11 GHz without parts (the formula: 7.09), 6.97 with them for the transmitter's (6.97), 7.94 for the synthesizer's (7.93).
Sizes: Laird's board level shield catalogue; heights are the frames'.
"""
import sys
from math import sqrt

C = 299.792458                                          # mm GHz
TOP = 5.925
FRAMES = {"BMI-S-202-F": (16.50, 16.50, 3.6), "BMI-S-209-F": (29.36, 18.50, 7.0), "BMI-S-203-F": (26.21, 26.21, 5.08),
          "BMI-S-205-F": (38.10, 25.40, 6.0), "BMI-S-204-F": (32.00, 32.00, 6.0), "BMI-S-206-F": (36.83, 33.68, 5.08),
          "BMI-S-210-F": (44.00, 30.50, 3.0), "BMI-S-208-F": (39.60, 39.60, 6.0), "BMI-S-207-F": (44.37, 44.37, 9.75)}
CHOSEN = {"transmitter": "BMI-S-205-F", "synthesizer": "BMI-S-203-F", "receivers": "BMI-S-205-F"}
PARTS = (0.245, 6.0)                                    # mm, epsilon: the parts, spread flat over the floor (fitted to the two solves)


def first_mode(a, b, h):
    eps = h / (PARTS[0] / PARTS[1] + h - PARTS[0])
    empty = C / 2 * sqrt(1 / a ** 2 + 1 / b ** 2)
    return empty, empty / sqrt(eps)


def main():
    print("| frame | mm | first mode, empty | with the parts | over 5925 MHz by | used for |")
    print("|---|---|---|---|---|---|")
    bad = 0
    for n, (a, b, h) in FRAMES.items():
        f0, f = first_mode(a, b, h)
        use = ", ".join(k for k, v in CHOSEN.items() if v == n)
        print("| %s | %.1f x %.1f x %.1f | %.2f GHz | %.2f GHz | %+.0f %% | %s |" % (n, a, b, h, f0, f, 100 * (f / TOP - 1), use))
        bad += bool(use) and f < 1.1 * TOP
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
