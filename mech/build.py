#!/usr/bin/env python3
"""The mechanics, everything in order: python3 mech/build.py

1. asks both boards' files for every part's box and the connectors' pads (mech/board_boxes.py, KiCad's Python);
2. builds the solids, checks them against each other and writes the printed parts (mech/pod.py, FreeCAD without a window).
The digitizer is its board file when there is one, else the stand-in of tools/stack_sketch.py (made here when missing: a minute and a half)."""
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                                            # noqa: E402

BUILD = os.path.join(HERE, "build")
HEAD = os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
DIGI = os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
SKETCH = os.path.join(ROOT, "head", "build", "render", "sketch.kicad_pcb")


def sketch():
    os.makedirs(os.path.dirname(SKETCH), exist_ok=True)
    env = dict(os.environ, KICAD10_FOOTPRINT_DIR=os.path.join(kienv.share(), "footprints"))
    rj45 = os.path.join(ROOT, "digitizer", "hardware", "lib", "DroneSAR-D.pretty", "RJ45_Hanrun_HR911130A.kicad_mod")
    subprocess.run(kienv.python() + [os.path.join(ROOT, "tools", "stack_sketch.py"), os.path.join(ROOT, "digitizer", "build", "model.json"), rj45, SKETCH], env=env, check=True)


def boxes(job):
    pcb, name, *below = job                                             # "below": the file is drawn as seen from below
    r = subprocess.run(kienv.python() + [os.path.join(HERE, "board_boxes.py"), pcb, os.path.join(BUILD, name + ".json")] + below, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    return r.stdout


PANEL = """
import json, sys
sys.path.insert(0, %r)
import panel
g = panel.geometry(dict(panel.P))
p = {k: v for k, v in panel.P.items() if isinstance(v, (int, float))}
p.update(jacks=g["jacks"], posts=[list(q) for q in panel.P["posts"]])


def rings(shape):
    # [[outer ring, holes ...], ...] of a shapely polygon, or of several
    out = []
    for a in getattr(shape, "geoms", [shape]):
        if a.geom_type == "Polygon" and a.area > 0.05:
            a = a.simplify(0.01)
            out.append([[list(q) for q in ring.coords] for ring in [a.exterior] + list(a.interiors)])
    return out


p["copper"] = {"H": rings(g["back"]["H"]), "V": rings(g["back"]["V"]), "back": [r for q in g["back_gnd"] for r in rings(q)], "ground": rings(g["front_gnd"]), "signal": rings(g["front_sig"])}
json.dump(p, open(%r, "w"), indent=0)
"""


def panel():
    """The antenna panel's numbers, from its own generator (it needs shapely)."""
    em = os.environ.get("EM", os.path.expanduser("~/.local/micromamba/envs/em/bin/python"))
    subprocess.run([em, "-c", PANEL % (os.path.join(ROOT, "antenna", "gen"), os.path.join(BUILD, "panel.json"))], check=True)
    return ""


def main():
    os.makedirs(BUILD, exist_ok=True)
    digi = DIGI
    if not os.path.exists(DIGI):
        digi = SKETCH
        if not os.path.exists(SKETCH):
            sketch()
    print("the digitizer: %s" % ("its board file" if digi == DIGI else "a stand-in, not a layout"))
    with ThreadPoolExecutor(3) as pool:
        asked = pool.submit(panel)
        print("".join(pool.map(boxes, [(HEAD, "head"), (digi, "digitizer") + (("below",) if digi == DIGI else ())])), end="", flush=True)
        asked.result()
    freecad = shutil.which("freecadcmd") or shutil.which("FreeCADCmd") or sys.exit("FreeCAD is not installed (1.1 was used)")
    a = json.load(open(os.path.join(HERE, "settings.json"), encoding="utf-8"))["antenna"]
    jobs = [{"POD_TILT": "%g" % a["tilt"]}, {"POD_TILT": "%g" % a["tilt_min"], "POD_QUIET": "1"}, {"POD_TILT": "%g" % a["tilt_max"], "POD_QUIET": "1"}, {"POD_JOB": "pictures"}]
    runs = [subprocess.Popen(["nice", "-n", "10", freecad, os.path.join(HERE, "pod.py")], env=dict(os.environ, **j), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for j in jobs]
    said, bad = [], 0
    for p in runs:
        t = p.communicate()[0]
        bad |= p.returncode or int("Exception while processing" in t)         # FreeCAD says 0 when the script it ran has crashed
        said.append("\n".join(line for line in t.split("\n") if not re.match(r"FreeCAD|\(C\)|\x1b|\*{6}|$", line)))
    print("\n".join(said))
    return bad


if __name__ == "__main__":
    sys.exit(main())
