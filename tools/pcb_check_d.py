#!/usr/bin/env python3
"""KiCad's design rules on the digitizer's board, what of it is not connected, and whether it is the board of the drawn schematic.

    python3 tools/pcb_check_d.py [-v]             the board in digitizer/hardware
    python3 tools/pcb_check_d.py --planned [-v]   what digitizer/gen/dboard.py --planned wrote: what waits for the router is no fault
    python3 tools/pcb_check_d.py --file X [-v]    another board file

The board itself is checked where it stands, with the project file and the rules that whoever opens it in KiCad gets (first it is asked whether these are what
digitizer/gen/dstack.py writes), and against the sheets; the answer goes to digitizer/hardware/checks/drc.json. Another board is checked as a copy in
digitizer/build/drc beside the same rules, without the sheets. -v prints every finding with its place in dplace.py's frame. Exit 1 on an error, an
unconnected item or a difference from the sheets that PARITY does not name.
"""
import collections
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "digitizer")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import board_info as BI                                                 # noqa: E402
import dstack                                                           # noqa: E402
import kienv                                                            # noqa: E402

ORIGIN = (150.0, 100.0)
# What may differ from the sheets: the four screw holes are the board's alone, and a pin left open on purpose has a net of its own there (unconnected-...) and none here.
PARITY = (re.compile(r"^extra_footprint .*\bH[1-4]\b"), re.compile(r"^net_conflict .*unconnected-\("))


def main():
    planned = "--planned" in sys.argv
    src = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else os.path.join(ROOT, "build", "route", "planned.kicad_pcb") if planned else BI.PCB
    itself = os.path.abspath(src) == os.path.abspath(BI.PCB)
    work = os.path.join(ROOT, "build", "drc")
    if "--file" in sys.argv:                                            # a folder of its own, so that several copies can be asked at once
        own = tempfile.TemporaryDirectory(prefix="drc-")
        work = own.name
    os.makedirs(work, exist_ok=True)
    out, pcb, more = os.path.join(work, "drc.json"), src, ["--schematic-parity"] if itself else []
    faults = dstack.lacks(BI.HW) if itself else []
    if not itself:
        pcb = os.path.join(work, BI.NAME + ".kicad_pcb")
        shutil.copy(src, pcb)
        open(os.path.join(work, BI.NAME + ".kicad_dru"), "w").write(dstack.DRU)
        json.dump(dstack.apply({}, BI.NAME + ".kicad_pro"), open(os.path.join(work, BI.NAME + ".kicad_pro"), "w"), indent=2)
    kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-all"] + more + ["--units", "mm", "-o", out, pcb], ok=(0, 5))
    d = json.load(open(out))
    if planned:
        d["unconnected_items"] = []
        d["violations"] = [v for v in d["violations"] if v["type"] not in ("via_dangling", "track_dangling")]
    elif itself:
        os.makedirs(BI.CHECKS, exist_ok=True)
        d["date"], d["source"] = BI.DATE + "T00:00:00", os.path.basename(BI.PCB)             # the same board gives the same file
        json.dump(d, open(os.path.join(BI.CHECKS, "drc.json"), "w"), indent=1)
    n = collections.Counter()
    for group, items in (("", d["violations"]), ("unconnected ", d["unconnected_items"])):
        for v in items:
            n[(v["severity"], group + v["type"])] += 1
            if "-v" in sys.argv:
                at = "; ".join("%s (%.2f, %.2f)" % (i["description"][:70], i["pos"]["x"] - ORIGIN[0], i["pos"]["y"] - ORIGIN[1]) for i in v["items"][:2])
                print("%-7s %-26s %s | %s" % (v["severity"], group + v["type"], v["description"][:90], at))
    for (sev, t), k in sorted(n.items()):
        print("%5d  %-8s %s" % (k, sev, t))
    if itself:
        asked = [v["type"] + " " + v["description"] + " " + " ".join(i["description"] for i in v["items"]) for v in d.get("schematic_parity", [])]
        other = [t for t in asked if not any(p.search(t) for p in PARITY)]
        print("against the sheets: %d differences that are meant (screw holes, pins left open), %d others" % (len(asked) - len(other), len(other)))
        faults += ["the sheets: " + t for t in other]
    for f in faults:
        print("  FAULT " + f)
    bad = sum(k for (sev, t), k in n.items() if sev == "error")
    print("DRC: %d errors, %d warnings, %d unconnected" % (bad, sum(n.values()) - bad, len(d["unconnected_items"])))
    return 1 if bad or faults or d["unconnected_items"] else 0


if __name__ == "__main__":
    sys.exit(main())
