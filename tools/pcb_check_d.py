#!/usr/bin/env python3
"""KiCad's design rules on the digitizer's board, and what of it is not connected.

    python3 tools/pcb_check_d.py [-v]             the board in digitizer/hardware
    python3 tools/pcb_check_d.py --planned [-v]   what digitizer/gen/dboard.py --planned wrote: what waits for the router is no fault
    python3 tools/pcb_check_d.py --file X [-v]    another board file

It is run on a copy in digitizer/build/drc, beside a project file with this board's limits and net classes (digitizer/gen/dstack.py) and its .kicad_dru: the
project file in hardware/ is written with the schematic. The answer goes to digitizer/hardware/checks/drc.json (the board itself only). -v prints every
finding with its place in dplace.py's frame. Exit 1 on an error or an unconnected item.
"""
import collections
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "digitizer")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import board_info as BI                                                 # noqa: E402
import dstack                                                           # noqa: E402
import kienv                                                            # noqa: E402

ORIGIN = (150.0, 100.0)


def main():
    planned = "--planned" in sys.argv
    src = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else os.path.join(ROOT, "build", "route", "planned.kicad_pcb") if planned else BI.PCB
    work = os.path.join(ROOT, "build", "drc")
    os.makedirs(work, exist_ok=True)
    pcb = os.path.join(work, BI.NAME + ".kicad_pcb")
    shutil.copy(src, pcb)
    open(os.path.join(work, BI.NAME + ".kicad_dru"), "w").write(dstack.DRU)
    json.dump(dstack.apply({}, BI.NAME + ".kicad_pro"), open(os.path.join(work, BI.NAME + ".kicad_pro"), "w"), indent=2)
    out = os.path.join(work, "drc.json")
    kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-all", "--units", "mm", "-o", out, pcb], ok=(0, 5))
    d = json.load(open(out))
    if planned:
        d["unconnected_items"] = []
        d["violations"] = [v for v in d["violations"] if v["type"] not in ("via_dangling", "track_dangling")]
    elif src == BI.PCB:
        os.makedirs(BI.CHECKS, exist_ok=True)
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
    bad = sum(k for (sev, t), k in n.items() if sev == "error")
    print("DRC: %d errors, %d warnings, %d unconnected" % (bad, sum(n.values()) - bad, len(d["unconnected_items"])))
    return 1 if bad or d["unconnected_items"] else 0


if __name__ == "__main__":
    sys.exit(main())
