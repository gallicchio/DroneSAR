#!/usr/bin/env python3
"""Has every global clock of an ECP5 design its tree? nextpnr's log says "promoting clock net X" for each it gives one, and "routing clock net $glbnet$X using global N" when it is
laid. A net that has the first line and not the second is clocked by nothing, and nextpnr calls the timing met (another board's file, 2026-12-26: ai-pcb-design, guide/firmware/fpga-tools.md).

    python3 check_clocks.py LOG...        exit 1 if a clock is without a tree or two share one; each run first takes one line out of what it read and must see it
"""
import re
import sys


def faults(text):
    given = re.findall(r"promoting clock net (\S+) to global", text)
    laid = re.findall(r"routing clock net \$glbnet\$(\S+) using global (\d+)", text)
    out = ["%s was given a clock tree and is not routed on one" % n for n in given if n not in {a for a, _ in laid}]
    trees = [t for _, t in laid]
    out += ["global %s carries more than one clock" % t for t in sorted(set(trees)) if trees.count(t) > 1]
    return out if given else ["no clock was promoted: not nextpnr's log, or its words have changed"]


bad = 0
for path in sys.argv[1:]:
    text = open(path, encoding="utf-8", errors="replace").read()
    got = faults(text)
    planted = re.sub(r"[^\n]*routing clock net [^\n]*\n", "", text, count=1)
    if planted == text or len(faults(planted)) <= len(got):
        got.append("the check does not see a clock taken out of the log")
    print("clocks: %s: %s" % (path, "; ".join(got) or "%d, each on a tree of its own" % len(re.findall("promoting clock net", text))))
    bad |= bool(got)
sys.exit(1 if bad or len(sys.argv) < 2 else 0)
