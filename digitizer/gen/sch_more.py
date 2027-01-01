#!/usr/bin/env python3
"""The head's drawing toolbox (head/gen/sch.py) with what this board needs besides: the FPGA in units, KiCad's symbols for a fuse, a bead, a
Schottky diode, a lamp, an electrolytic and a P-channel transistor, and names of supplies behind a bead.

The toolbox itself is not changed, so the head's sheets stay byte for byte what they are. A sheet of this board imports this module
(`from sch_more import *`) where a sheet of the head imports sch.
"""
import collections
import os
import math
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402  this board's: imported first, so that sch.py finds it
import circuit                                                          # noqa: E402,F401
import fpga                                                             # noqa: E402
assert os.path.dirname(os.path.abspath(BI.__file__)) == HERE, "the head's board_info was imported first"
sys.path.append(BI.HEAD_GEN)
sys.path.append(BI.TOOLS)
import kisch                                                            # noqa: E402
import sch                                                              # noqa: E402
from sch import *                                                       # noqa: E402,F401,F403
from kisch import _hdr, _pin, _rect                                     # noqa: E402

G = 2.54
NAME = BI.NAME

# ---- supplies that stand behind a bead, a shunt or a diode: drawn with a flag of their own, as a rail is ---------------------------
sch.FLAG_AS_RAIL.clear()
sch.FLAG_AS_RAIL.update(("VBAT", "V6_S", "2V5_CLK", "3V3_DRV", "1V8A_A", "1V8A_B", "3V3_ETH", "3V3_USB"))

sch.FOOT[("C", "1210")] = "Capacitor_SMD:C_1210_3225Metric"

# ---- KiCad's own symbols ----------------------------------------------------------------------------------------------------------
sch.STOCK_FROM.clear()
sch.STOCK_FROM.update({"R": "Device:R", "C": "Device:C", "L": "Device:L", "F": "Device:Fuse", "FB": "Device:FerriteBead", "TP": "Connector:TestPoint",
                       "zener": "Device:D_Zener", "schottky": "Device:D_Schottky", "lamp": "Device:LED", "polar": "Device:C_Polarized",
                       "pmos": "Transistor_FET:Q_PMOS_GDS"})
sch.STOCK.clear()
sch.STOCK.update({k: "%s:%s" % (NAME, v.split(":")[1]) for k, v in sch.STOCK_FROM.items()})
BY_VALUE = {"SMDJ26A": "zener", "BZT52C12": "zener", "B560C": "schottky", "B5819W": "schottky", "green LED": "lamp", "red LED": "lamp", "100u 50V": "polar"}
CHIPS = {"SQD50P06-15L": "pmos"}                                              # three pins or more, drawn with a symbol of KiCad's
WIDE = ("C", "D", "F", "FB")                                            # their bodies are wider than a resistor's


def two(ref, x, y, rot, text, fsize, **kw):
    """sch._two(), choosing the symbol by the part's value first and with room for the wider bodies."""
    inst = sch._take(ref)
    pre = inst.type.prefix
    if ref in sch.FLIP and pre not in sch.POLAR:
        rot = (rot + 180) % 360
    assert len(inst.type.pins) == 2, "%s has %d pins" % (ref, len(inst.type.pins))
    sym = sch.STOCK[BY_VALUE.get(inst.type.value, pre)]
    dx = 2.8 if pre in WIDE else 1.9
    if text in ("right", "left"):
        s = 1 if text == "right" else -1
        kw.setdefault("ref_at", (x + s * dx, y - 0.35))
        kw.setdefault("val_at", (x + s * dx, y + 0.35))
        if s < 0:
            kw.setdefault("justify", "right")
    elif text == "inline":
        lift = 3.2 if pre == "FB" else 2.4 if pre in WIDE else 1.27
        wr, wv = kisch.text_w(ref, fsize), kisch.text_w(inst.value, fsize)
        xr = x + kw.pop("shift", 0.0) - (wr + wv + 1.0) / 2 + wr / 2
        kw.setdefault("ref_at", (xr, y - lift))
        kw.setdefault("val_at", (xr + (wr + wv) / 2 + 1.0, y - lift - 1.12 * fsize))
        kw.setdefault("justify", "center")
    elif text in ("above", "below"):
        lift = 3.4 if pre == "FB" else 2.6 if pre in WIDE else 1.6
        if text == "above":
            kw.setdefault("ref_at", (x, y - lift - 1.45 * fsize))
            kw.setdefault("val_at", (x, y - lift - 1.12 * fsize))
        else:
            kw.setdefault("ref_at", (x, y + lift + 1.0 * fsize))
            kw.setdefault("val_at", (x, y + lift + 1.35 * fsize))
        kw.setdefault("justify", "center")
    pl = sch.S.sym(sym, x, y, rot=rot, ref=ref, value=inst.value + (" DNP" if inst.dnp else ""), footprint=sch.foot(inst.type), dnp=inst.dnp,
                   lcsc=inst.type.lcsc or None, fsize=fsize, **kw)
    sch.PLACED.setdefault(ref, []).append(pl)
    return pl


sch._two = two

_define = sch.define


def define(ptype):
    if ptype.value in CHIPS:
        lid = sch.STOCK[CHIPS[ptype.value]]
        node, pins = kisch.SYMS.get(lid)
        sch.UNIT_OF[lid] = {p["num"]: 1 for p in pins}
        assert set(sch.UNIT_OF[lid]) == {p.num for p in ptype.pins}, ptype.value
        return lid
    if ptype.value == "LFE5U-45F":
        return define_fpga(ptype)
    return _define(ptype)


sch.define = define

# ---- the FPGA ---------------------------------------------------------------------------------------------------------------------
N = None
_ = N


def _spread(names, step=2):
    out = []
    for n in names:
        out += [n] + [N] * (step - 1)
    return out[:-(step - 1)] if step > 1 else out


# One unit for each piece of work, drawn on the sheet of the block it works for: its lines are then wires, not names to look for on another page.
# Signals by name: which ball each is on comes from fpga.py, so a ball exchanged at layout changes numbers here and moves nothing.
UNITS = collections.OrderedDict()
UNITS["configuration"] = dict(w=40.64, left=_spread(["TCK", "TMS", "TDI", "TDO", "PROGRAMN", "INITN", "DONE"], 6) + [N, N, N, "CFG_0", "CFG_1", "CFG_2"],
                              right=_spread(["CCLK", "FL_CS", "FL_D0", "FL_D1", "FL_D2", "FL_D3"], 6))
UNITS["clock, lamps, spare pins"] = dict(w=40.64, left=["CLK25"], right=_spread(["LED%d" % k for k in range(1, 5)], 3) + [N, N] + _spread(["IO%d" % k for k in range(1, 9)]))
UNITS["supplies"] = dict(top=True)
for _t in "AB":
    UNITS["converter " + _t] = dict(w=30.48, left=_spread(["AD%s_%s" % (_t, b) for b in fpga.BITS + ["DCO"]]))
UNITS["clock and the converters' port"] = dict(w=40.64, left=["CLK50P", N, N, N, "CLK50N", N, N, N, N, "TEST_CLK", N, N, N, N, "CLK_SEL"],
                                               right=["ADC_SCLK", N, "ADC_SDIO", N, "ADC_CSA", N, "ADC_CSB", N, N, N, N, N, N, N, "DRV_EN"])
HEAD_LINES = ["SCK", "MOSI", "PLL_LE", "ATT_LE", "RAMP_TRIG", "PA_EN", "CAL_CHOP", "TX_SEL0", "TX_SEL1", "SDA", "SCL"]
HEAD_BACK = ["MISO", "RAMP_FLAG", "LOCK"]
UNITS["the head"] = dict(w=40.64, left=["HEAD_EN", N, N, N, "HEAD_FLT"], right=_spread(HEAD_LINES) + [N] + _spread(HEAD_BACK, 5))
UNITS["Ethernet"] = dict(w=30.48, right=_spread(["ETH_TXC", "ETH_TXCTL", "ETH_TXD0", "ETH_TXD1", "ETH_TXD2", "ETH_TXD3"]) + [N, N] +
                         _spread(["ETH_RXC", "ETH_RXCTL", "ETH_RXD0", "ETH_RXD1", "ETH_RXD2", "ETH_RXD3"]) + [N, N] +
                         _spread(["ETH_MDC", "ETH_MDIO", "ETH_INT", "ETH_RST"], 6))
UNITS["the serial line"] = dict(w=30.48, left=_spread(["UART_TXD", "UART_RXD", "UART_RTS"]))
UNITS["navigation"] = dict(w=30.48, left=_spread(["GNSS_TX", "GNSS_RX", "GNSS_PPS", "GNSS_MARK"], 6) + [N] * 12 + ["AP_RX"] + [N] * 13 +
                           _spread(["IMU_CS", "IMU_SCK", "IMU_SDI", "IMU_SDO", "IMU_INT1", "IMU_INT2"]))
UNITS["the converters' clocks"] = dict(w=30.48, right=_spread(["SYNC6", "SYNC3", "SYNC1"], 3))
UNITS["the monitor's bus"] = dict(w=30.48, right=_spread(["MON_SCL", "MON_SDA"], 3))
UNIT_NO = {n: k + 1 for k, n in enumerate(UNITS)}
SUPPLY_PINS = [("1V1", ["VCC"]), ("2V5", ["VCCAUX"]), ("3V3", ["VCCIO0", "VCCIO1", "VCCIO2", "VCCIO3", "VCCIO8"]), ("1V8D", ["VCCIO6", "VCCIO7"])]


def banks(names):
    """'banks 0, 1: 3.3 V' of a unit's signals, from the ball table; two supplies are said apart."""
    at = {b["ball"]: b["bank"] for b in circuit.D.balls()}
    bs = {at[fpga.USE[n][0]] for n in names if n in fpga.USE} | ({"8"} if "CCLK" in names else set())
    out = []
    for v in sorted({fpga.VOLTS[b] for b in bs}):
        got = sorted(b for b in bs if fpga.VOLTS[b] == v)
        out.append("bank%s %s: %s V" % ("s" if len(got) > 1 else "", ", ".join(got), v))
    return "; ".join(out)


def define_fpga(ptype):
    lid = sch.lib_id(ptype)
    if kisch.SYMS.has(lid):
        return lid
    name = lid.split(":", 1)[1]
    by = {k: [p.num for p in v] for k, v in ptype.by_name.items()}
    kind = {p.num: p for p in ptype.pins}
    unused = [p.num for p in ptype.pins if p.kind == sch.NC]
    named = {n for u in UNITS.values() for side in ("left", "right") for n in u.get(side, []) if n}
    extra = [n for n in fpga.USE if n not in named]                       # a signal new in fpga.py: on the second unit until it has a place
    assert not named - set(by), "gen/sch_more.py names what the FPGA has not: %s" % sorted(named - set(by))
    if extra:
        UNITS["clock, lamps, spare pins"]["left"] = ["CLK25", N] + _spread(extra)
        print("gen/sch_more.py: FPGA signals without a place on a sheet: " + " ".join(extra))
    body, side_of, unit_of, src = [], {}, {}, set()

    def put(n, x, y, ang, side, u, label=None):
        body.append(_pin(n, label or kind[n].name, x, y, ang, 5.08, sch._etype(ptype, kind[n], src)))
        side_of[n], unit_of[n] = side, u

    def words(s, y, size=1.1):
        body.append('(text "%s" (at 0 %.2f 0) (effects (font (size %.2f %.2f))))' % (s, y, size, size))
    top_most = 0
    for title_, u in UNITS.items():
        k = UNIT_NO[title_]
        body.append('(symbol "%s_%d_1"' % (name, k))
        if u.get("top"):
            groups = [[n for nm in names for n in by[nm]] for rail, names in SUPPLY_PINS]
            tops = [g + [N] for g in groups]
            tops = [n for g in tops for n in g][:-1]
            grounds_ = by["GND"]
            w = max(len(tops), len(grounds_)) * G + G
            w = math.ceil(w / (2 * G)) * 2 * G
            hh = 15.24
            body.append(_rect(-w / 2, hh, w / 2, -hh))
            for lst, yy, ang, side in ((tops, hh + 5.08, 270, "top"), (grounds_, -hh - 5.08, 90, "bottom")):
                for i, n in enumerate(lst):
                    if n:
                        put(n, kisch.snap(-(len(lst) - 1) * G / 2.0 + i * G), yy, ang, side, k)
            words("%d balls are not used: open, and pulled down in the FPGA's settings" % len(unused), 0.0)
            for i, n in enumerate(unused):                                # hidden, each at a place of its own where no wire goes
                body.append('(pin no_connect line (at %.2f %.2f 0) (length 0) (hide yes) (name "%s" %s) (number "%s" %s))'
                            % (kisch.snap(-w / 2 + 2.54 + 1.27 * (i % 45)), 1.27 * (2 + i // 45), kind[n].name, kisch._eff(1.02), n, kisch._eff(1.02)))
                side_of[n], unit_of[n] = "hidden", k
        else:
            left, right = u.get("left", []), u.get("right", [])
            rows = max(len(left), len(right))
            w, hh = u["w"], math.ceil((rows * G + 3 * G) / 2.0 / 1.27) * 1.27
            body.append(_rect(-w / 2, hh, w / 2, -hh))
            y0 = math.floor((hh - 3 * G) / 1.27 + 1e-9) * 1.27
            for lst, xx, ang, side in ((left, -w / 2 - 5.08, 0, "left"), (right, w / 2 + 5.08, 180, "right")):
                for i, nm in enumerate(lst):
                    if nm:
                        assert len(by[nm]) == 1, nm
                        put(by[nm][0], xx, y0 - i * G, ang, side, k)
            words(title_, hh - 1.6, 1.1)
            words(banks([n for n in left + right if n]), hh - 3.5, 1.0)
        top_most = max(top_most, hh)
        body.append(')')
    missing = [p.num for p in ptype.pins if p.num not in unit_of]
    assert not missing, "the FPGA's symbol lacks %s" % missing
    kisch.SYMS.define(lid, "\n".join(_hdr(name, ptype.prefix, ptype.value, top_most + 3.81, keywords=ptype.desc) + body + ['(embedded_fonts no)', ')']))
    sch.SIDE_OF[lid], sch.UNIT_OF[lid] = side_of, unit_of
    return lid


UNIT_SHEET = {}                                                         # unit number -> the sheet it is on; draw.py asks that all are there


def fpga_unit(title_, x, y, pin=None):
    """The FPGA's unit of that name; with `pin` (a signal), that pin lands on (x, y)."""
    k = UNIT_NO[title_]
    sch.DRAWN.pop("U10", None)                                          # it stands on several sheets
    pl = sch.chip("U10", x, y, pin=pin, unit=k)
    UNIT_SHEET[k] = sch.SHEET
    return pl


# ---- small helpers the sheets share ---------------------------------------------------------------------------------------------------
def span(x0, x1, y):
    """A wire along y."""
    W((x0, y), (x1, y))
    return (x1, y)


def row_caps(rail, caps, x, y, pitch=4 * G, side=1, text="right", up=True):
    """A supply's capacitors on one bar: the flag at (x, y), the parts hanging to one side. Returns the bar's far end."""
    if up:
        flag(rail, x, y)
    last = x
    for k, c in enumerate(caps):
        xc = x + side * pitch * (k + 1)
        W((last, y), (xc, y))
        assert rail in sch.far_net(c), "%s is not on %s" % (c, rail)
        down(c, xc, y, text=text)
        last = xc
    return (last, y)


def caps_on(rail, block, skip=()):
    """The capacitors from a rail to ground that a block of the circuit has."""
    return [r for r, p in sch.M.parts.items() if p.block == block and p.type.prefix == "C" and sorted(map(str, p.net.values())) == sorted(("GND", rail)) and r not in skip]


sch.CRYSTALS |= {"Y2", "Y3"}


# ---- checks the head's toolbox does not make ------------------------------------------------------------------------------------------
def crossings():
    """Wires through a name, a value or a label, and wires through a symbol's body: the drawing says something false or cannot be read, and the
    nets are all right (ai-pcb-design, "A sheet joined by wires fails in ways one joined by names cannot"). To be called before the sheet is saved."""
    out = []
    S_ = sch.S
    named = set(sch.M.nets)
    for (a, b, c, d) in S_._segs:
        x0, x1, y0, y1 = min(a, c), max(a, c), min(b, d), max(b, d)
        for (p, q, r, s, what) in S_.texts:
            if what.startswith("note:"):
                continue                                                # the head's overlaps() has those
            # a label touches the wire it stands on, and no other: a name on two wires says that they are one. A part's name or value touches none
            own = any(nm == what and x0 - 0.01 <= x <= x1 + 0.01 and y0 - 0.01 <= y <= y1 + 0.01 for (x, y, nm) in sch.GLABELS)
            e = -0.25 if own else 0.2 if what in named else 0.3
            ex = e + (0.7 if what in named and not own else 0)           # the point of a label's arrow is not in its text's box
            if x0 < r + ex and x1 > p - ex and y0 < s + min(e, 0) - 0.1 and y1 > q - min(e, 0) + 0.1:
                out.append("%s: a wire (%.1f, %.1f)-(%.1f, %.1f) runs through %r [%s]" % (sch.SHEET, a, b, c, d, what[:24], sch.WIRE_ORIGIN.get((a, b, c, d), "?")))
        for (p, q, r, s, what) in S_.items:
            if what.startswith("sheet:"):
                continue
            if x0 < r - 0.3 and x1 > p + 0.3 and y0 < s - 0.3 and y1 > q + 0.3:
                out.append("%s: a wire (%.1f, %.1f)-(%.1f, %.1f) runs through the body of %s [%s]" % (sch.SHEET, a, b, c, d, what, sch.WIRE_ORIGIN.get((a, b, c, d), "?")))
    return out


def loose_pins():
    """Pins on the top or the bottom of a box that stand beside it and not on it (a box made too narrow for its row of pins)."""
    out = []
    for lid, sides in sch.SIDE_OF.items():
        node, pins = kisch.SYMS.get(lid)
        for p in pins:
            if sides.get(p["num"]) in ("top", "bottom"):
                bb = kisch._body_bbox(node, p["unit"] or 1, with_pins=False)
                if not bb[0] + 0.6 < p["x"] < bb[2] - 0.6:
                    out.append("symbol %s: pin %s stands beside its box" % (lid, p["num"]))
    return out


def dots():
    """A dot wherever three or more ends meet, a pin counted as one: whether head/gen/sch.py's down() and up() leave one depends on whether the wire was
    drawn in one piece or two, and a reader takes a missing dot for a crossing."""
    S_ = sch.S
    n = collections.Counter()
    for (a, b, c, d) in S_._segs:
        n[a, b] += 1
        n[c, d] += 1
    for (x, y, ref, num, pw) in S_.pinpts:
        n[x, y] += 1
    for (x, y), k in n.items():
        if k >= 3 and (x, y) not in S_._manual_j:
            sch.J(x, y)
