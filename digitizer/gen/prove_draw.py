#!/usr/bin/env python3
"""Does the comparison of the drawn schematic with the circuit find a fault? Plants one at a time and looks.

    python3 digitizer/gen/prove_draw.py        exit 1 if one is not found (about 20 s)

Each fault is put in a copy of the drawn files (a temporary folder, thrown away), KiCad exports that copy's netlist, and gen/draw.py's compare() is
asked. The files under hardware/ are only read. Run gen/draw.py first: the sheets must be those of the circuit as it is.
"""
import glob
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
import draw                                                             # noqa: E402  (first: it finds the head's modules)
import circuit                                                          # noqa: E402
import kienv                                                            # noqa: E402


def blocks(txt, head):
    """[(start, end)] of the sheet's own items that begin so."""
    out = []
    for m in re.finditer(r"(?m)^\t\(%s\b" % head, txt):
        depth, quoted = 0, False
        for k in range(m.start() + 1, len(txt)):
            ch = txt[k]
            if ch == '"' and txt[k - 1] != "\\":
                quoted = not quoted
            elif not quoted:
                depth += (ch == "(") - (ch == ")")
                if depth == 0:
                    break
        out.append((m.start(), k + 1))
    return out


def symbol(txt, ref):
    (hit,) = [(a, b) for a, b in blocks(txt, "symbol") if '(property "Reference" "%s"' % ref in txt[a:b]]
    return hit


def within(txt, span, old, new):
    a, b = span
    assert re.search(old, txt[a:b]), "nothing to change: " + old
    return txt[:a] + re.sub(old, new, txt[a:b], count=1) + txt[b:]


def label(txt, name):
    return next((a, b) for a, b in blocks(txt, "global_label") if txt[a:b].startswith('\t(global_label "%s"' % name))


def swap(txt, one, two):
    txt = within(txt, label(txt, one), '"%s"' % one, '"@"')
    txt = within(txt, label(txt, two), '"%s"' % two, '"%s"' % one)
    return txt.replace('(global_label "@"', '(global_label "%s"' % two, 1)


def longest_wire(txt):
    def size(s):
        p = [float(v) for v in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", txt[s[0]:s[1]]) for v in v]
        return abs(p[0] - p[2]) + abs(p[1] - p[3])
    return max(blocks(txt, "wire"), key=size)


def cut(txt, span):
    return txt[:span[0]] + txt[span[1]:]


def moved(txt, span, dy):
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+)", txt[span[0]:span[1]])
    return within(txt, span, re.escape(m.group(0)), "(at %s %g" % (m.group(1), float(m.group(2)) + dy))


def turned(txt, span):
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+) (\d+)\)", txt[span[0]:span[1]])
    return within(txt, span, re.escape(m.group(0)), "(at %s %s %d)" % (m.group(1), m.group(2), (int(m.group(3)) + 180) % 360))


FAULTS = [
    ("two labels exchanged: the clock pair to converter A", "clock", lambda t: swap(t, "CKA_P", "CKA_N")),
    ("the longest wire of the clock's sheet left out", "clock", lambda t: cut(t, longest_wire(t))),
    ("a part left out: C2004", "clock", lambda t: cut(t, symbol(t, "C2004"))),
    ("a value changed: R2001, 100R to 1k", "clock", lambda t: within(t, symbol(t, "R2001"), r'\(property "Value" "100R"', '(property "Value" "1k"')),
    ("a footprint changed: C101", "battery", lambda t: within(t, symbol(t, "C101"), r'\(property "Footprint" "[^"]*"', '(property "Footprint" "x:y"')),
    ("a polarized part turned round: C101", "battery", lambda t: turned(t, symbol(t, "C101"))),
    ("a diode turned round: D2", "battery", lambda t: turned(t, symbol(t, "D2"))),
    ("a part one grid step too low: R203", "supplies", lambda t: moved(t, symbol(t, "R203"), 1.27)),
    ("a label with another net's name: USB_DP named USB_DM", "usb", lambda t: within(t, label(t, "USB_DP"), '"USB_DP"', '"USB_DM"')),
    ("a supply's symbol changed: 1V8A named 1V8D", "supplies", lambda t: t.replace('(property "Value" "1V8A"', '(property "Value" "1V8D"')),
]


def main():
    c = circuit.build()
    draw.prepare(c)
    missed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for title, sheet, plant in [("nothing planted", "clock", lambda t: t)] + FAULTS:
            for f in glob.glob(os.path.join(BI.HW, "*.kicad_*")):
                if not f.endswith(".kicad_pcb"):
                    shutil.copy(f, tmp)
            path = os.path.join(tmp, sheet + ".kicad_sch")
            txt = open(path).read()
            new = plant(txt)
            assert (new != txt) == (title != "nothing planted"), title
            open(path, "w").write(new)
            net = os.path.join(tmp, "n.net")
            kienv.run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, os.path.join(tmp, BI.NAME + ".kicad_sch")])
            bad = draw.compare(c, draw.kicad_nets(net), draw.kicad_parts(net))
            ok = bool(bad) == (new != txt)
            missed += not ok
            print("%s  %s: %s" % ("ok    " if ok else "MISSED", title, bad[0] if bad else "no difference"))
    print("%d faults planted, %d answers wrong" % (len(FAULTS), missed))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
