#!/usr/bin/env python3
"""Can each check of the finished board fail? Faults are planted in copies of the board file, one a copy, and the check that should find it is run.

    ~/.local/micromamba/envs/em/bin/python tools/prove_checks.py        exit 1 if a fault goes unseen (half a minute)

The copies and their results stay in head/build/faults/. The board itself is only read.
"""
import concurrent.futures as cf
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "head", "gen")]
import board_frame                                                      # noqa: E402
import place as PL                                                      # noqa: E402

PCB = os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
OUT = os.path.join(ROOT, "head", "build", "faults")
OX, OY = board_frame.ORIGIN


def blocks(text, head):
    """(start, end) of each top-level item that begins with `head`."""
    for m in re.finditer(r"^\t\(%s\b" % head, text, re.M):
        i, depth = m.start() + 1, 0
        while True:
            c = text[i]
            depth += (c == "(") - (c == ")")
            i += 1
            if depth == 0:
                break
        yield m.start(), i


def num(s, key):
    m = re.search(r"\(%s ([-\d.]+) ([-\d.]+)" % key, s)
    return float(m.group(1)) - OX, float(m.group(2)) - OY


def without(text, head, test):
    out, last, n = [], 0, 0
    for a, b in blocks(text, head):
        if test(text[a:b]):
            out.append(text[last:a])
            last, n = b, n + 1
    assert n, "the fault found nothing to change"
    return "".join(out) + text[last:]


def net(s, name):
    return '(net "%s")' % name in s


def diode_via(t):
    x, y = PL.pin("D20", "2")
    return without(t, "via", lambda s: net(s, "GND") and math.dist(num(s, "at"), (x, y)) < 0.9)


def bare_line(t):
    return without(t, "via", lambda s: net(s, "GND") and 35 < num(s, "at")[0] < 52 and 27.4 < num(s, "at")[1] < 30.6)


def short_line(t):
    done = []

    def first(s):
        if net(s, "LO_1") and '(layer "F.Cu")' in s and not done:
            done.append(1)
            return True
        return False
    return without(t, "segment", first)


def touch(t):
    """A slow track's end is drawn back until it only touches the next by some micrometres."""
    segs = [(a, b, t[a:b]) for a, b in blocks(t, "segment") if net(t[a:b], "CAL_CHOP_R") and '(layer "In3.Cu")' in t[a:b]]
    a, b, s = max(segs, key=lambda q: math.dist(num(q[2], "start"), num(q[2], "end")))
    (x0, y0), (x1, y1) = num(s, "start"), num(s, "end")
    w = float(re.search(r"\(width ([\d.]+)\)", s).group(1))
    L, back = math.dist((x0, y0), (x1, y1)), w - 0.02     # both ends are round: they touch by 0.02
    e = (x1 + (x0 - x1) * back / L + OX, y1 + (y0 - y1) * back / L + OY)
    return t[:a] + re.sub(r"\(end [-\d.]+ [-\d.]+\)", "(end %.4f %.4f)" % e, s) + t[b:]


def bridge(t):
    x, y = PL.pin("U22", "10")
    seg = '\t(segment\n\t\t(start %.3f %.3f)\n\t\t(end %.3f %.3f)\n\t\t(width 0.2)\n\t\t(layer "F.Cu")\n\t\t(net "LO1_P")\n\t)\n'
    a = next(blocks(t, "segment"))[0]
    q = PL.pin("U22", "9")
    return t[:a] + seg % (x + OX, y + OY, q[0] + OX, q[1] + OY) + t[a:]


def supply_cut(t):
    x, y = PL.P["U42"][:2]
    return without(t, "via", lambda s: net(s, "5V_RX") and math.dist(num(s, "at"), (x, y)) < 7)


def wide_mask(t):
    """The chopper's mask openings grown by 0.08 mm instead of 0.03: its pins then stand in one opening."""
    a, b = next((a, b) for a, b in blocks(t, "footprint") if '(property "Reference" "U14"' in t[a:b])
    return t[:a] + t[a:b].replace("(solder_mask_margin 0.03)", "(solder_mask_margin 0.08)") + t[b:]


def paste_back(t):
    """Paste again on the lands of R4102, which is not fitted: bridged, it would make 6.6 V of the amplifier's 5 V."""
    a, b = next((a, b) for a, b in blocks(t, "footprint") if '(property "Reference" "R4102"' in t[a:b])
    return t[:a] + t[a:b].replace('(layers "F.Cu" "F.Mask")', '(layers "F.Cu" "F.Mask" "F.Paste")') + t[b:]


EM = [sys.executable]
GROUND, ETCH, DROP, DRC, MASK = "tools/ground_check.py", "tools/etch_check.py", "sim/supply_drop.py", "tools/pcb_check.py", "tools/mask_check.py"
FAULTS = [("a receive jack's diode without its ground via", diode_via, GROUND, "D20: its ground via"),
          ("a line 17 mm long with no ground vias beside it", bare_line, GROUND, "TX_A: the ground beside it has no via"),
          ("a piece of an RF line missing", short_line, GROUND, "LO_1:"),
          ("a track that holds by 0.02 mm", touch, ETCH, "CAL_CHOP_R comes apart"),
          ("two pins of the LO bridged", bridge, ETCH, "touch on F.Cu"),
          ("the receivers' regulator cut off from its pour", supply_cut, DROP, "NOT REACHED"),
          ("the chopper's mask openings 0.05 mm too large", wide_mask, MASK, "FAULT no strip of mask will be kept"),
          ("paste on the lands of a resistor that is not fitted", paste_back, MASK, "FAULT paste where no part is placed: R4102")]


def one(k):
    what, make, check, want = FAULTS[k]
    path = os.path.join(OUT, "fault%d.kicad_pcb" % k)
    open(path, "w").write(make(open(PCB).read()))
    r = subprocess.run(EM + [os.path.join(ROOT, check)] + ([path] if check != DROP else ["5V_RX"]), capture_output=True, text=True,
                       env=dict(os.environ, EM_BOARD=path, OMP_NUM_THREADS="2"))
    line = next((q.strip() for q in (r.stdout + r.stderr).split("\n") if want in q), None)
    return what, check, r.returncode == 1 and line is not None, line or (r.stdout + r.stderr).strip().split("\n")[-1]


def main():
    os.makedirs(OUT, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        got = list(ex.map(one, range(len(FAULTS))))
    for what, check, ok, line in got:
        print("%-6s %-48s %s: %s" % ("found" if ok else "UNSEEN", what, os.path.basename(check), line[:110]))
    bad = sum(not g[2] for g in got)
    print("planted faults: %d, found %d" % (len(got), len(got) - bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
