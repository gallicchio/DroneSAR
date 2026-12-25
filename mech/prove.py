#!/usr/bin/env python3
"""Does the pod's clash check find a clash? python3 mech/prove.py: changes one dimension at a time and wants it found (about 40 s; run mech/build.py first).

The first case changes nothing and has to pass; each other one has to fail and to name the two bodies given."""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [
    ("", None, "nothing changed"),
    ("gap_pi=14", ("J3", "pi "), "the Raspberry Pi 4 mm too near the digitizer's Ethernet jack"),
    ("antenna.spacing=190", ("side plate", "panel"), "the panels 26 mm too near each other"),
    ("plate.north=2", ("heat p", "head J"), "the heat plate under the transmit jacks' legs"),
    ("web.lug=5", ("side plate", "head SH"), "the side plates' lugs 5 mm too low, on the shield covers"),
    ("converter=[36,-21.5]", ("converter", "pi "), "the converter in the Raspberry Pi's place"),
    ("antenna.y=50", ("TOO TIGHT", ""), "the panels 12 mm too near the boards: no room for a lead's bend"),
    ("web.x=66", ("METAL BEHIND", ""), "the stack's side plates and their screws 14 mm further out, behind the panels"),
    ("antenna.fence.behind=30", ("fence", "head"), "the fence between the panels 21 mm too deep, into the head"),
    ("leads.TX_V.head_turn=-22", ("lead TX H", "lead TX V"), "two leads through each other"),
    ("coax.bend=40", ("TOO TIGHT", ""), "a cable that may only be bent to 40 mm"),
]


def main():
    freecad = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    runs = [subprocess.Popen(["nice", "-n", "15", freecad, os.path.join(HERE, "pod.py")], env=dict(os.environ, POD_QUIET="1", POD_CHANGE=c), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for c, _, _ in CASES]
    bad = 0
    for (c, want, what), p in zip(CASES, runs):
        said = p.communicate()[0]
        faults = [line.strip() for line in said.split("\n") if re.search("OVERLAP|TOO TIGHT|METAL BEHIND|Error", line)]
        ok = (p.returncode == 0 and not faults) if want is None else p.returncode != 0 and any(all(w in f for w in want) for f in faults)
        bad += not ok
        print("%-6s %s%s" % ("ok" if ok else "MISSED", what, "" if want is None and ok else ": " + (faults[0] if faults else "no fault reported")))
    return bad


if __name__ == "__main__":
    sys.exit(main())
