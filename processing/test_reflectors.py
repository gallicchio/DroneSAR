#!/usr/bin/env python3
"""reflectors.py on the made flight (processing/build/flown.rec, from flown.py), and on what must not pass: a wrong place, a bent path, the wrong power, an axis exchanged. Half a minute."""
import math
import os
import sys
import tempfile

import numpy as np

import chain as CH
import fixes as FX
import focus as FO
import reader as RD
import reflectors as X
import track as T

import radar as R                                       # noqa: E402


def main():
    src = os.path.join(CH.BUILD, "flown.rec")
    if not os.path.exists(src):
        raise SystemExit("processing/flown.py makes %s: run it first" % src)
    bad = []

    def need(ok, what):
        print(("ok    " if ok else "WRONG ") + what)
        if not ok:
            bad.append(what)

    r = RD.Recording(src)
    t, p, _ = T.make(r, RD.load_track(src + ".fixes"))
    keep = {}
    FO.image(r, np.concatenate([t[:, None], p], 1), np.array([[42.0, 13.0, 0.0], [-12.0, -29.0, 0.0]]), ("HH",), keep=keep)
    prof, pos, _ = keep["HH"]
    del r
    here = ["%.4f,%.4f,0.5" % (x, R.Y0 + y) for x, y in R.CORNERS]
    bearing, home = 350.0, (0.0021, 0.0034)             # a pass on an Earth where nobody lives: the nose 10 degrees west of north
    b = math.radians(bearing)
    enu = np.array([[x * math.cos(b) + (R.Y0 + y) * math.sin(b), -x * math.sin(b) + (R.Y0 + y) * math.cos(b), 0.5] for x, y in R.CORNERS])
    la, lo = (math.radians(v) for v in home)
    axes = np.array([[-math.sin(lo), math.cos(lo), 0], [-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)], [math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]])
    earth = ["%.10f,%.10f,%.4f" % v for v in zip(*FX.geodetic(FX.ecef(*home, 0.0) + enu @ axes))]

    with tempfile.TemporaryDirectory(dir=CH.BUILD) as d:
        def tried(words, fixes="-", pos=pos, **kw):
            f = os.path.join(d, "p.npz")
            np.savez(f, names=np.array(["HH"]), HH_prof=prof, HH_pos=pos)
            said = []
            got, good = X.report(f, fixes, words, tell=said.append, **kw)
            return got["HH"], good, "\n".join(said)

        got, good, text = tried(here)
        print(text)
        need(good, "the three reflectors of the made flight pass")
        need(max(math.hypot(*g["off"]) for g in got) < 0.1, "each within %.0f cm of its place" % (100 * max(math.hypot(*g["off"]) for g in got)))
        need(max(abs(g["strength"]) for g in got) < 0.5, "each within %.1f dB of the radar equation" % max(abs(g["strength"]) for g in got))
        with open(os.path.join(d, "f.fixes"), "w") as f:
            f.write("# axes: origin=%.10f,%.10f bearing=%.7f ground=0.0000\n" % (*home, bearing))
        again = tried(earth, os.path.join(d, "f.fixes"))[0]
        need(max(abs(a["off"][k] - b["off"][k]) for a, b in zip(got, again) for k in (0, 1)) < 0.011, "the same by latitude, longitude and height")
        need(not tried(["%.4f,%.4f,0.5" % (R.CORNERS[1][0] + 6, R.Y0 + R.CORNERS[1][1] + 6)])[1], "a place written down 8 m off")
        need(not tried([here[0], here[1], "%.4f,%.4f,0.5" % (R.CORNERS[2][0] + 1.0, R.Y0 + R.CORNERS[2][1])])[1], "one of three places 1 m off")
        bent = pos.copy()
        bent[:, 1] += 0.040 * (pos[:, 0] / 20) ** 2
        g, good, _ = tried(here, pos=bent)
        need(not good, "a path that bends by 40 mm: %.2f times as wide, %.1f dB" % (max(v["width"][0] / v["theory"][0] for v in g), np.mean([v["strength"] for v in g])))
        need(not tried(here, mw=250.0)[1], "told 250 mW where 100 were sent")
        turned = pos.copy()
        turned[:, 0] *= -1
        need(not tried(here, pos=turned)[1], "the flight's direction exchanged")
    for words in (["1,2"], ["1,2,3,4"], ["a,b,c"]):
        try:
            X.places(words, "-")
            need(False, "%s is refused" % words)
        except ValueError:
            pass
    print("test_reflectors: %s" % ("all ok" if not bad else "%d WRONG" % len(bad)))
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
