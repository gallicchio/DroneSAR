#!/usr/bin/env python3
"""How each chip's symbol is arranged on this board's sheets: as head/gen/sch_sym.py, pin numbers a side, None for an empty row. What comes in on the
left, what goes out on the right, supplies on top, grounds below. A pin that is missing or there twice stops gen/sch.py's define()."""
from sch_more import *      # noqa: F401,F403
import sch_sym                                                          # noqa: E402,F401  (the head's: the parts both boards have)
from kisch import _poly                                                 # noqa: E402

N = None
A = sch.ARR


def gap(n):
    return [N] * n


def spread(pins, step):
    out = []
    for p in pins:
        out += [p] + gap(step - 1)
    return out[:-(step - 1)] if step > 1 else out


def _through(rows):
    """Lines straight through a protector."""
    def art(hw, y):
        return [_poly([(-hw + 5.0, y(r)), (hw - 5.0, y(r))], width=0.15) for r in rows]
    return art


# ---- battery and supplies
A["XT60"] = dict(w=15.24, right=["2", N, "1"])
A["TPS54560"] = dict(w=25.4, left=["2"] + gap(5) + ["3"] + gap(5) + ["4"], right=["1"] + gap(3) + ["8"] + gap(4) + ["5"] + gap(4) + ["6"], bottom=["7", "9"])
A["TPS62913"] = dict(w=25.4, left=["6"] + gap(4) + ["1"] + gap(5) + ["10"] + gap(3) + ["8"], right=["2", N, N, "3"] + gap(4) + ["9"] + gap(6) + ["5"], bottom=["4", "7"])
for _v in ("TPS7A2018", "LP5907-2.5"):
    A[_v] = dict(w=17.78, left=["1", N, N, "3"], right=["5"], bottom=["2"], hide=["4"])
A["INA237"] = dict(w=22.86, left=["10", N, N, N, "9", N, "8", N, N, "2", "1"], right=["4", N, "5", N, "3"], top=["6"], bottom=["7"])

# ---- the head
A["TPS259470A"] = dict(w=45.72, left=["5"] + gap(4) + ["2"] + gap(5) + ["1"], right=["6"] + gap(6) + ["4", N, N, "3"], bottom=["9"] + gap(4) + ["7"] + gap(4) + ["10"] + gap(4) + ["8"])
_g = [n for n, s in sorted(circuit.H.HEADER.items()) if s == "GND"]
_at = {s: str(n) for n, s in circuit.H.HEADER.items() if s != "GND"}
A["2x20 socket"] = dict(w=50.8, left=[_at[s] if s else N for s in UNITS["the head"]["right"]],
                        right=["1", N, "2"] + gap(3) + ["5", N, "6"] + gap(3) + ["9", N, "10"] + gap(3) + ["13", N, "14"] + gap(7) + ["17", N, "18"],
                        top=["37", "38", "39"] + gap(4) + ["40"], bottom=[str(n) for n in _g])

# ---- clock and converters
A["CDCLVD1204"] = dict(w=30.48, left=["6"] + gap(3) + ["7"] + gap(4) + ["2"] + gap(4) + ["3"] + gap(4) + ["4", N, "8"],
                       right=["13"] + gap(3) + ["14"] + gap(3) + ["9", N, "10"] + gap(3) + ["11", N, "12"] + gap(3) + ["15", "16"], top=["5"], bottom=["1", "17"])
A["THS4521"] = dict(shape="amp", w=20.32, hh=12.7, hr=8.89, left=["8", "1"], left_y=[5.08, -5.08], right=["5", "4"], right_y=[5.08, -5.08],
                    top=["3"], top_x=[-5.08], bottom=["6", "2", "7"], bottom_x=[-5.08, 0.0, 5.08],
                    texts=[(-8.2, 5.08, "+", 1.8), (-8.2, -5.08, "-", 1.8), (8.2, 5.08, "-", 1.8), (8.2, -5.08, "+", 1.8), (0.0, -8.2, "VOCM", 1.0), (5.08, -6.6, "~{PD}", 1.0)])
_d = {"D%dA" % k: n for k, n in zip(range(14), "27 29 30 31 32 33 34 35 36 38 39 40 41 42".split())}
_b = [str(n) for n in (6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23)]
_v = ["49", "50", "53", "54", "59", "60", "63", "64"]
A["AD9251-80"] = dict(w=55.88, left=["52"] + gap(3) + ["51"] + gap(8) + ["2"] + gap(3) + ["1"] + gap(7) + ["46", N, "45", N, "44"] + gap(6) + ["61"] + gap(3) + ["62"],
                      right=spread([_d["D%dA" % k] for k in range(14)] + ["43", "24"], 2) + gap(2) + _b,
                      top=_v + gap(1) + ["10", "19", "28", "37"], bottom=["58"] + gap(3) + ["57"] + gap(3) + ["55"] + gap(6) + ["56", "3", "47", "48", "65"],
                      hide="nc")

# ---- memory, Ethernet, USB
A["W25Q128JVS"] = dict(w=20.32, left=spread(["6", "1", "5", "2", "3", "7"], 6), top=["8"], bottom=["4"])
A["25 MHz"] = dict(w=15.24, right=["3"], top=["4", "1"], top_x=[-2.54, 2.54], bottom=["2"])
A["RTL8211F"] = dict(w=45.72, left=spread(["20", "19", "18", "17", "16", "15"], 2) + gap(2) + spread(["27", "26", "25", "24", "23", "22"], 2) + gap(2) + spread(["13", "14", "31", "12"], 6),
                     right=spread(["1", "2", "4", "5", "6", "7", "9", "10"], 2) + gap(3) + ["33"] + gap(5) + ["34"] + gap(5) + ["32"] + gap(5) + ["36"] + gap(5) + ["37"],
                     top=["11", "40", "29", N, "28"] + gap(3) + ["30", N, N, "3", "8", "38", "21"], bottom=["39"] + gap(3) + ["41"], hide=["35"])
A["HR911130A"] = dict(w=30.48, left=spread(["2", "3", "4", "7", "5", "6", "8", "9"], 2) + gap(3) + ["11", N, "12"] + gap(3) + ["14", N, "13"] + gap(3) + ["1"], bottom=["10", "SH"])
A["FT2232HL"] = dict(w=45.72, left=["8"] + gap(3) + ["7"] + gap(5) + ["14"] + gap(5) + ["6"] + gap(5) + ["2"] + gap(5) + ["3"] + gap(5) + ["13"],
                     right=spread(["16", "17", "18", "19"], 2) + gap(3) + spread(["38", "39", "40"], 2) + gap(11) + spread(["61", "62", "63"], 6),
                     top=["4", "9"] + gap(2) + ["50"] + gap(1) + ["20", "31", "42", "56"] + gap(2) + ["49", "12", "37", "64"],
                     bottom=["1", "5", "10", "11", "15", "25", "35", "47", "51"], hide="nc")
A["93LC56B"] = dict(w=17.78, left=spread(["3", "4", "5", "1"], 6), top=["6"], bottom=["2"])
A["USB-C"] = dict(w=25.4, right=["A4", "A9", "B4", "B9", N, N, "A6", "B6", N, "A7", "B7", N, N, "A5", N, N, N, N, "B5", N, N, "A8", "B8"], bottom=["A1", "A12", "B1", "B12", "SH"])
A["USBLC6-2SC6"] = dict(w=22.86, left=gap(2) + ["3"] + gap(3) + ["1"] + gap(2), right=gap(2) + ["4"] + gap(3) + ["6"] + gap(2), top=["5"], bottom=["2"], art=_through((2, 6)))

# ---- navigation and the monitor
A["GNSS"] = dict(w=17.78, left=spread(["1", "2", "3", "4", "5", "6"], 6) + ["MP"])
A["autopilot"] = dict(w=17.78, left=["2", N, N, "1", "3", "4", "5", N, "6", "MP"])
A["ISM330DHCX"] = dict(w=25.4, left=spread(["12", "13", "14", "1", "4", "9"], 2), top=["8", "5"], top_x=[-2.54, 2.54], bottom=["2", "3", "6", "7"], hide=["10", "11"])
A["1x7"] = dict(w=15.24, right=["1"] + gap(2) + spread(["2", "3", "4", "5", "6"], 6) + gap(2) + ["7"])
A["1x10"] = dict(w=15.24, left=spread([str(k) for k in range(1, 11)], 2))
