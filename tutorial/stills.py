#!/usr/bin/env python3
"""The tutorial's still scenes, by Blender: python3 tutorial/stills.py [quick] [view ...] -> tutorial/build/<view>.png, and <view>.npz with each pixel's depth and the camera.
The farm is tutorial/radar.py's, the aircraft mech/build/flying (run mech/build.py first)."""
import json
import math
import os
import subprocess
import sys

import numpy as np

import radar as R

HERE, BUILD = R.HERE, R.BUILD
FLYING = os.path.join(os.path.dirname(HERE), "mech", "build", "flying")
K = int(os.environ.get("TUTORIAL_K", "2"))                # as tutorial/draw.py: twice the pixels, for a projector
Y, S = R.Y0, 24.0                                       # the aircraft is drawn 24 times too large, or it would be a dot
VIEWS = {
    "overview": dict(eye=(-95, -185, 150), at=(10, 140, 62), lens=54, scale=S, size=(960, 600)),
    "top": dict(eye=(0, Y, 400), at=(0, Y + 0.001, 0), ortho=90.0, size=(900, 700)),
    "drone": dict(eye=(0, 0, R.H), at=(0, Y, 0), lens=110, size=(960, 600)),
    "farm": dict(eye=(-62, Y - 92, 46), at=(0, Y - 4, 0), lens=42, size=(960, 600)),
    "craft": dict(eye=(-95, -185, 150), at=(10, 140, 62), lens=54, aircraft=[(0, 0, R.H)], scale=S, clear=1, only="aircraft", size=(960, 600)),
}


def numbers(path):
    json.dump(dict(y0=Y, mound=R.MOUND, half=(150, 60), lane=R.LANE, pond=R.POND, barn=R.BARN, trees=R.TREES, fence=R.FENCE, tractor=R.TRACTOR, corners=R.CORNERS,
                   corner_scale=4.0, pod_turn=POD_TURN, pod_middle=POD_MIDDLE, views={k: {a: b for a, b in v.items() if a != "size"} for k, v in VIEWS.items()}), open(path, "w"))


POD_TURN, POD_MIDDLE = 0.0, (0, 65, -20)                # mech/pod.py: the panels look along +y already; the middle between them, mm


def main(argv):
    quick = "quick" in argv
    which = [a for a in argv if a in VIEWS] or list(VIEWS)
    f = os.path.join(BUILD, "numbers.json")
    numbers(f)
    runs = []
    for v in which:
        w, h = VIEWS[v]["size"]
        k = 2 if quick else 1
        w, h = w * K, h * K
        out = os.path.join(BUILD, v + ".png")
        log = open(out[:-4] + ".log", "w")
        runs.append((v, subprocess.Popen(["nice", "-n", "17", "blender", "-b", "-t", "5", "--python-exit-code", "1", "--python", os.path.join(HERE, "scene_farm.py"), "--",
                                          f, FLYING, "24" if quick else "256", "%s=%s@%dx%d" % (v, out, w // k, h // k)], stdout=log, stderr=subprocess.STDOUT)))
        if len(runs) % 3 == 0:
            runs[-1][1].wait()
    for v, p in runs:
        if p.wait():
            raise SystemExit("Blender failed on %s: %s/%s.log" % (v, BUILD, v))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
