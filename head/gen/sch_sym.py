#!/usr/bin/env python3
"""How each chip's symbol is arranged: which pins on which side, in what order, with what gaps.

A symbol is drawn the way its sheet flows: what comes in on the left, what goes out on the right, supplies on top, grounds
below, and empty places (None) where a pin's line carries parts that need the room. Only pin NUMBERS are given here: names
and electrical types come from the part's definition (gen/lib.py), and gen/sch.py define() stops if a pin of the part is
missing from its arrangement or is there twice. A part type with no entry is arranged by the kinds of its pins.
"""
import lib                                                              # noqa: F401
import sch
from kisch import _poly

N = None
A = sch.ARR


def gap(n):
    return [N] * n


def _amp_art(row_in, row_out, half=3.81):
    """An amplifier's triangle between the input's row and the output's."""
    def art(hw, y):
        ym = (y(row_in) + y(row_out)) / 2
        return [_poly([(-half, ym + half), (half, ym), (-half, ym - half), (-half, ym + half)], width=0.2)]
    return art


def _switch_art(common, throws):
    """A switch's fan: a line from the common to each throw, drawn half way."""
    def art(hw, y):
        x0, x1, out = -hw + 7.62, hw - 6.35, []
        for t in throws:
            out.append(_poly([(x0, y(common)), (x0 + 0.92 * (x1 - x0), y(common) + 0.92 * (y(t) - y(common)))], width=0.15))
        return out
    return art


# ---- the synthesizer: the reference and the control lines on the left, the pump and the oscillator's sample on the right
A["LMX2491"] = dict(w=40.64, left=["9", N, N, "10"] + gap(6) + ["13", N, "14", "15", "16", N, "20", "12", "21", "17"],
                    right=["24"] + gap(12) + ["4"] + gap(5) + ["5", N, "23"],
                    top=["22", N, N, N, "6", "7", "8", "18", "19"], bottom=["1", "2", "3", "11", "25"])
A["OPA1611"] = dict(shape="amp", w=15.24, hh=7.62, hr=0.0, left=["2", "3"], left_y=[2.54, -2.54], right=["6"], right_y=[0.0],
                    top=["7"], top_x=[-2.54], bottom=["4"], bottom_x=[-2.54], hide=["1", "5", "8"],
                    texts=[(-5.6, 2.54, "-", 2.0), (-5.6, -2.54, "+", 2.0)])
_vco_nc = [str(n) for n in range(1, 25) if n not in (15, 16, 20, 22)]
A["HMC431LP4E"] = dict(w=20.32, left=[N, "22"], right=[N, "16"], top=["20"], bottom=[_vco_nc[0], "15", "25"], bottom_pitch=5.08,
                       stack={_vco_nc[0]: _vco_nc[1:]})
A["50 MHz"] = dict(w=15.24, right=["3"], top=["4", "1"], top_x=[-2.54, 2.54], bottom=["2"])
A["SN65LVDS1"] = dict(w=15.24, left=["5"], right=["4", N, "3"], top=["1"], bottom=["2"])
A["SN74LVC1G17-Q1"] = dict(w=15.24, left=["2"], right=["4"], top=["5"], bottom=["3"], hide=["1"])

# ---- microwave
A["QPL9503"] = dict(w=17.78, left=[N, "2", N, "5"], right=[N, "7"], top=["1"], top_x=[-5.08], bottom=["3", "4", "6", "8", "9"], art=_amp_art(1, 1))
A["QPA9501"] = dict(w=38.1, left=gap(5) + ["3"] + gap(5) + ["5"], right=gap(5) + ["13"] + gap(5) + ["10", N, "7"],
                    top=["20"] + gap(5) + ["19", "18", "9"], bottom=["1", "2", "4", "6", "8", "11", "12", "14", "15", "16", "17", "21"],
                    art=_amp_art(5, 5, 5.08))
_g = [str(n) for n in (1, 2, 3, 4, 6, 7, 9, 10, 12, 13, 15, 21, 23, 24)]
A["PE42442"] = dict(w=38.1, left=gap(6) + ["22"] + gap(6) + ["17", N, "18"], right=["14"] + gap(5) + ["11"] + gap(5) + ["8"] + gap(5) + ["5"],
                    top=["16"], bottom=[_g[0], "19", "20", "25"], bottom_pitch=5.08, stack={_g[0]: _g[1:]}, art=_switch_art(6, (0, 6, 12, 18)))
A["PE43711"] = dict(w=33.02, left=["5", N, N, "17", "18", "16"] + gap(4) + ["1", "24", "23", "22", "21", "20", "19"], right=["14"],
                    top=["2", "3"], top_x=[-2.54, 2.54], bottom=["4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "25"])
A["SKY13351"] = dict(w=20.32, left=[N, N, "5"] + gap(4) + ["6"] + gap(5) + ["4"], right=["1"] + gap(5) + ["3"], bottom=["2"], art=_switch_art(2, (0, 6)))
A["SN74LVC2G04"] = dict(w=17.78, left=["1"] + gap(3) + ["3"], right=["6"] + gap(3) + ["4"], top=["5"], bottom=["2"])
A["BPF 5.5GHz"] = dict(w=15.24, left=["1"], right=["3"], bottom=["2"])
A["LFCN-6000+"] = dict(w=15.24, left=["1"], right=["3"], bottom=["2", "4"], bottom_pitch=5.08)
A["HHM1907B1"] = dict(w=17.78, left=["1"], right=["2", N, N, "3"], bottom=["4"])
A["ADL5380"] = dict(w=33.02, left=["22", N, N, "21"] + gap(9) + ["9", N, N, "10"], right=["3", N, "4"] + gap(3) + ["16", N, "15"] + gap(5) + ["19", N, "12"],
                    top=["6", "13", "24"], bottom=["7", "2", "5", "14", "17", "1", "18", "20", "23", "8", "11", "25"])

# ---- the baseband amplifier: each feedback pin over (or under) the input its parts go to
A["THS4541"] = dict(w=25.4, left=["1"] + gap(5) + ["2"] + gap(3) + ["3"] + gap(5) + ["4"], right=[N, N, "10"] + gap(8) + ["11"] + gap(3) + ["9"],
                    top=["12", "5", "6", "7", "8"], bottom=["13", "14", "15", "16", "17"])

# ---- supplies
A["TPS7A4700"] = dict(w=22.86, left=["15", "16", N, "13", N, "6", "10", "4", "5", "8", "9", "11", "12"], right=["1", "20", N, "3"] + gap(3) + ["14"],
                      bottom=["7", "21"], hide=["2", "17", "18", "19"])
A["TPS7A4901"] = dict(w=17.78, left=["8", N, "5"], right=["1"] + gap(4) + ["2"] + gap(5) + ["6"], bottom=["4", "9"], hide=["3", "7"])
for _v in ("3.3", "3.0"):
    A["LP5907-" + _v] = dict(w=15.24, left=["1", N, "3"], right=["5"], bottom=["2"], hide=["4"])

# ---- the digitizer's connector as it is seen from above, and what sits on its I2C
A["2x20"] = dict(w=30.48, left=[str(n) for n in range(1, 40, 2)], right=[str(n) for n in range(2, 41, 2)])
A["24AA025E48"] = dict(w=17.78, left=["1", "3"], right=["5", "4"], top=["6"], bottom=["2"])
A["TMP1075"] = dict(w=17.78, left=["2", "1", N, "3"], right=["7", "6", "5"], top=["8"], bottom=["4"])
A["ADS1115"] = dict(w=20.32, left=["10", "9", N, "1", "2"], right=["4"] + gap(5) + ["5"] + gap(5) + ["6"] + gap(5) + ["7"], top=["8"], bottom=["3"])
