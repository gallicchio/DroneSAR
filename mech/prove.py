#!/usr/bin/env python3
"""Does the pod's clash check find a clash? python3 mech/prove.py: changes one dimension at a time and wants it found (about a minute; run mech/build.py first).

A case that wants nothing (None) has to pass: the first changes nothing, two more change what is only estimated of the Tarot. Each other one has to fail and to name the two bodies given."""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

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
    ("antenna.arm_air=0", ("ON A LINE", "arm"), "the arms lying on the feed boards, as they were drawn until 2026-12-28: plastic on V's side line"),
    ("antenna.arm_open=3", ("arm", "panel jack V"), "the arm's window not opened toward the panel's middle: its rail in the V jack"),
    ("leads.TX_V.head_turn=-22", ("lead TX H", "lead TX V"), "two leads through each other"),
    ("coax.bend=40", ("TOO TIGHT", ""), "a cable that may only be bent to 40 mm"),
    ("x6.legs=205 x6.leg_d=28 x6.battery_low=54 x6.hangers=172", None, "the Tarot's estimates all wrong at once, to the bad side"),
    ("x6.legs=265 x6.arms=220 x6.forward=58", None, "the legs further apart, the arms at their slots' ends, the pod 58 mm forward"),
    ("x6.drop=42", ("x6", "strap"), "the Tarot's arms 18 mm too short: the plate's screws in the battery's strap"),
    ("x6.forward=0", ("lead RX 2", "aircraft leg"), "the pod not in front of the Tarot's legs but between them"),
    ("x6.forward=25", ("METAL BEFORE", "x6 nut"), "the pod 20 mm further back: the front feet's screws before the antennas' faces"),
    ("x6.arms=176", ("x6 hook", "aircraft hanger"), "the arms through the hangers that hold the rails"),
    ("x6.legs=150", ("aircraft leg", ""), "legs only 150 mm apart"),
]


def main():
    freecad = shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
    pool = ThreadPoolExecutor(10)
    runs = list(pool.map(lambda c: subprocess.run(["nice", "-n", "15", freecad, os.path.join(HERE, "pod.py")], env=dict(os.environ, POD_QUIET="1", POD_CHANGE=c[0]), stdout=subprocess.PIPE,
                                                  stderr=subprocess.STDOUT, text=True), CASES))
    bad = 0
    for (c, want, what), p in zip(CASES, runs):
        said = p.stdout
        faults = [line.strip() for line in said.split("\n") if re.search("OVERLAP|TOO TIGHT|METAL BEHIND|METAL BEFORE|ON A LINE|Error", line)]
        if "Exception while processing" in p.stdout:                             # FreeCAD says 0 when the script it ran has crashed
            faults = []
            p.returncode = -1
        ok = (p.returncode == 0 and not faults) if want is None else p.returncode != 0 and any(all(w in f for w in want) for f in faults)
        bad += not ok
        print("%-6s %s%s" % ("ok" if ok else "MISSED", what, "" if want is None and ok else ": " + (faults[0] if faults else "no fault reported")))
    return bad


if __name__ == "__main__":
    sys.exit(main())
