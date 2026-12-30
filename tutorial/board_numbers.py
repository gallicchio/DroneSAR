#!/usr/bin/env python3
"""The sums behind the third tutorial's words: python3 tutorial/board_numbers.py prints them. Each comes from the script or the stored solve the design rests on.
COMPUTED, NOT MEASURED. tutorial/check_numbers.py holds README.md against say()."""
import json
import math
import os
import sys

import numpy as np

import radar as R

ROOT = os.path.dirname(R.HERE)
for p in ("sim", "tools"):
    sys.path.insert(0, os.path.join(ROOT, p))
COVER = (92.7, 38.1, 6.0)                                # mm: one cover over all three frames' ground, head/gen/place.py's SH1 to SH3


def load_solves():
    """{name: (frequencies in GHz, reflection)} of the two dummy loads as the field solver saw them on this board (sim/field/stretches.py, windows ld and ldn): the pair of
    100 ohm resistors in 0805 that was drawn first, and the ladder of five that is on the board."""
    out = {}
    for name, f in (("pair", "ld_49785fa558_p1.npz"), ("ladder", "ldn_cd41cb9572_p1.npz")):
        q = np.load(os.path.join(ROOT, "sim", "em_lib", "data", "em3d", f), allow_pickle=True)
        z = q["v1"] / q["i1"]
        out[name] = (q["f"] / 1e9, (z - 50) / (z + 50), z)
    return out


def s_params(name):
    """(GHz, S11, S21) of a stored 3D solve of sim/field/groups.py."""
    d = np.load(os.path.join(ROOT, "sim", "em_lib", "data", "em3d", name + "_p1.npz"), allow_pickle=True)
    z = np.real(-d["v2"] / d["i2"])
    a1, b1, b2 = (d["v1"] + z * d["i1"]) / 2, (d["v1"] - z * d["i1"]) / 2, (d["v2"] - z * d["i2"]) / 2
    return d["f"] / 1e9, b1 / a1, b2 / a1


def at_58(name):
    """(return loss, loss) in dB at 5.8 GHz."""
    f, s11, s21 = s_params(name)
    i = int(np.argmin(abs(f - 5.8)))
    return -20 * math.log10(abs(s11[i])), -20 * math.log10(abs(s21[i]))


def cover_modes():
    """One, two and three half waves along a cover over the whole RF part, GHz, with the board and its parts inside (sim/can_modes.py's filling)."""
    import can_modes as CM
    empty, full = CM.first_mode(*COVER)
    return [full / empty * CM.C / 2 * math.sqrt((m / COVER[0]) ** 2 + (1 / COVER[1]) ** 2) for m in (1, 2, 3)]


def counts():
    import gates as GT
    gen = [f for f in os.listdir(os.path.join(ROOT, "head", "gen")) if f.endswith(".py")]
    return dict(gates=len(GT.GATES), head=sum(1 for g in GT.GATES if g[0] in ("head", "both")), files=len(gen),
                lines=sum(len(open(os.path.join(ROOT, "head", "gen", f), encoding="utf-8").readlines()) for f in gen),
                sheets=len([f for f in os.listdir(os.path.join(ROOT, "head", "hardware")) if f.endswith(".kicad_sch")]))


CAN = json.load(open(os.path.join(ROOT, "sim", "field", "can_loop.json")))          # sim/field/can.py table
LOOP = CAN["transmitter, 2200"]                         # the least lossy box


def say():
    """(what, its value, the words README.md must hold, how far the value may be from the words)."""
    import can_modes as CM
    import plate as PT
    whole, cut, today = at_58("rx_none"), at_58("rx_c"), at_58("rx_d")
    modes = cover_modes()
    bare = PT.solve(25, 5, 25, 250, False, False, False)
    with_plate = PT.solve(25, 8, 25, 250, False, True, True)
    n = counts()
    import return_current as RC
    rc = RC.said()
    import echo_field as EF
    ef = EF.numbers()
    loads = {n: (100 * float(np.interp(5.7875, f, abs(g) ** 2)), float(np.interp(5.7875, f, abs(z))) if n == "pair" else 100 * float((abs(g) ** 2)[(f > 5.6) & (f < 5.97)].max()))
             for n, (f, g, z) in load_solves().items()}
    assert loads["ladder"][1] < 1, "the page says that under 1 % turns back from the ladder"
    assert ef["unlike"] < 0.5 and ef["off"] < 2, "the page calls the pair after the balun equally large and always opposite"        # dB, degrees
    pair = (lambda f, g, z: complex(np.interp(5.7875, f, z.real), np.interp(5.7875, f, z.imag)))(*load_solves()["pair"])
    return [
        ("a wavelength on the board's line at mid-sweep, mm", ef["wave"], "29 mm, the length", None),
        ("the first amplifier's gain, in voltage", ef["gain"], "12 times larger", None),
        ("two of 100 ohm side by side: of the power turns back, %", loads["pair"][0], "51 %\nof the power turns back", None),
        ("what the two are at 5.8 GHz, ohm", pair.real, "8.6 ohms, with", None),
        ("and the coil in series, ohm", pair.imag, "6.6 ohms of a coil", None),
        ("83 mm of line as a tone, Hz", 83.0 / ef["wave"] / 5.7875 * 265.0, "130 Hz, far under", 5.0),
        ("1 nH at 5.8 GHz, ohm", 2 * math.pi * 5.7875e9 * 1.05e-9, "38 ohms by itself", None),
        ("an echo of 0.13 pW on 50 ohm, millionths of a volt", ef["volt"] * math.sqrt(2), "3.6 millionths", None),
        ("return loss with layer 2 whole, dB", whole[0], "11.9 dB", None),
        ("with the cut, dB", cut[0], "27.9 dB", None),
        ("loss with layer 2 whole, dB", whole[1], "0.49 dB", None),
        ("with the cut, dB", cut[1], "0.20 dB", None),
        ("with the diode on the board since 2026-12-30, dB", today[0], "24.4 dB", None),
        ("and its loss, dB", today[1], "0.21 dB", None),
        ("what the cut wins, dB", whole[1] - cut[1], "0.3 dB", None),
        ("the larger frame's first resonance, GHz", CM.first_mode(*CM.FRAMES[CM.CHOSEN["transmitter"]])[1], "7.0 GHz", None),
        ("the smaller frame's, GHz", CM.first_mode(*CM.FRAMES[CM.CHOSEN["synthesizer"]])[1], "7.9 GHz", None),
        ("one cover over all: first, GHz", modes[0], "4.2, 5.0 and 6.1 GHz", None),
        ("second", modes[1], "5.0 and 6.1 GHz", None),
        ("third", modes[2], "6.1 GHz", None),
        ("a frame of 37 by 34 mm, GHz", CM.first_mode(*CM.FRAMES["BMI-S-206-F"])[1], "5.9 GHz", None),
        ("what the transmitter's box brings back at most, parts in 100", 100 * 10 ** (LOOP["back"] / 10), "1.9 parts in 100", None),
        ("the amplifier there, typical, times", 10 ** (LOOP["gain"][0] / 10), "35 times as strong", None),
        ("in the cold, times", 10 ** (LOOP["gain"][1] / 10), "79 times at", None),
        ("of a wave left after a trip, typical part, %", 100 * 10 ** (LOOP["loop"][0] / 10), "66 %", None),
        ("in the cold, %", 100 * 10 ** (LOOP["loop"][1] / 10), "148 %", None),
        ("with the filter's echo, typical part, %", 100 * 10 ** (CAN["transmitter, filter in place, none, 2200, L"]["loop"][0] / 10), "170 %", 1.5),
        ("with the absorber, at worst, %", 100 * 10 ** (max(CAN["transmitter, filter in place, 0.1 mm of EFG3, 2200, %s" % m]["loop"][1] for m in "LC") / 10), "0.9 %", None),
        ("heat at 250 mW, W", with_plate[4], "8.4 W", None),
        ("of it in the amplifier, W", PT.TH.PA[250][1], "2.8 W", None),
        ("the amplifier's junction, stacked without a plate, C", bare[2]["U12"], "174 \u00b0C", None),
        ("with the plate, C", with_plate[2]["U12"], "148 \u00b0C", None),
        ("its limit, C", PT.TH.PARTS["U12"][4], "170 \u00b0C", None),
        ("heat that leaves by the wing, W", with_plate[3], "1.7 W", None),
        ("return current: half way from spread to under the line, kHz", rc["cross"] / 1e3, "400 kHz", None),
        ("return current: the line's height over the plane, mm", rc["h"], "0.21 mm of the line", None),
        ("return current: within 0.6 mm to either side at 1 MHz, %", 100 * rc["wide_1mhz"], "71 % within", None),
        ("return current: a slot of 2.8 mm adds, nH", rc["slot_nh"], "0.23 nH", None),
        ("return current: it turns back at 5.8 GHz, % of the power", rc["slot_back"], "0.7 % of the power", None),
        ("return current: as a return loss, dB", rc["slot_rl"], "22 dB; a notch", None),
        ("return current: a notch from the edge reaches past the line, mm", rc["notch_past"], "3.1 mm past", None),
        ("return current: it adds, nH", rc["notch_nh"], "1.1 nH", None),
        ("return current: and turns back, %", rc["notch_back"], "13 %", None),
        ("gates of both boards", n["gates"], "38 gates", None),
        ("of them the head's", n["head"], "22 of them", None),
        ("files of Python that make the head", n["files"], "34 files", None),
        ("their lines", n["lines"], "9,200 lines", 150),
        ("sheets of the head's schematic", n["sheets"], "12 sheets", None),
    ]


if __name__ == "__main__":
    for name, val, words, _ in say():
        print("%-58s %10.4g   %s" % (name, val, words))
