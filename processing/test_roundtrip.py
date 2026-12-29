#!/usr/bin/env python3
"""Stage 4b's own test: the tutorial's farm, written out in the recorder's format, must come back as the tutorial's image.

    python3 processing/test_roundtrip.py            about a minute on 6 threads; ends with "all ok" or says what is wrong

The farm of tutorial/radar.py (every fourth of its ground's scatterers, twice as strong, and all the rest of it), flown past for 12 m, is passed through the chain
as designed (twin.py: leakage, noise, filters, converter, the FPGA's arithmetic), written as packets by the recorder's own writer, read back by reader.py and focused.
The image is held against the one that the tutorial's own functions make from the same echoes with no chain at all.

Then seven faults are planted, one at a time, in the recording or in the track, and each must make the test fail: a test that passes with I and Q exchanged
proves nothing.

What "the same image" is asked to mean: the sizes of all points agree to 0.99 (they do to 0.9995); the corner reflector has the tutorial's size to 0.2 dB once the
two antenna leads' 0.5 dB are counted, its phase to 3 degrees (0.1), its place to 2 mm along the track and 20 mm across; two plates with a level edge show HH and
VV half a turn apart. The reflector's place comes out a millimetre off along the track: that is the grass about it, seen through a cell 3 % longer than the
tutorial's (970 us of each sweep are used, not 1000). A reflector alone falls within 0.03 mm.
"""
import math
import os
import sys
import tempfile
import time

import numpy as np

import chain as CH
import focus as FO
import reader as RD
import twin as TW

import radar as R                                       # noqa: E402

LENGTH = 12.0                                           # m of track
CORNER = (7.0, 13.0)
DIHEDRAL = (5.0, -28.0)                                 # two plates with a level edge: HH and VV half a turn apart


def small_farm(keep=4):
    P, S, W = R.farm()
    g = np.flatnonzero(W == "ground")
    S = S.copy()
    S[g[::keep]] *= math.sqrt(keep)
    m = np.ones(len(P), bool)
    m[np.setdiff1d(g, g[::keep])] = False
    return P[m], S[m]


def points():
    """A coarse grid over the farm, and a fine one about the corner reflector and about the dihedral."""
    _, _, Q = R.grid(1.0, 1.0)
    u = np.arange(-1.0, 1.0001, 0.02)
    X, Y = np.meshgrid(u, u)
    fine = [np.stack([c[0] + X.ravel(), c[1] + Y.ravel(), 0 * X.ravel()], 1) for c in (CORNER, DIHEDRAL)]
    return np.concatenate([Q] + fine), len(Q), u


def peak(cut, u, half=0.25):
    """Where a fine patch is largest: the place along and across, each from a parabola laid through the sizes within `half` metres of the largest one (three
    neighbours alone would follow the noise: the peak is 0.7 m wide and the grid 2 cm). -> (along, across, the largest point's indices)."""
    a = np.abs(cut)
    j, i = np.unravel_index(np.argmax(a), a.shape)
    n = int(round(half / (u[1] - u[0])))
    if not (n <= i < len(u) - n and n <= j < len(u) - n):
        return float(u[i]), float(u[j]), (j, i)
    top = lambda v, k: -0.5 * np.polyfit(u[k - n:k + n + 1], v[k - n:k + n + 1], 2)[1] / np.polyfit(u[k - n:k + n + 1], v[k - n:k + n + 1], 2)[0]      # noqa: E731
    return float(top(a[j], i)), float(top(a[:, i], j)), (j, i)


def judge(img, want, nq, u):
    """What is wrong with an image (HH, VV at the points) against the one wanted: a list of sentences, empty if nothing."""
    bad = []
    k = len(u) ** 2
    part = lambda a, n: a[:, nq + n * k:nq + (n + 1) * k].reshape(2, len(u), len(u))    # noqa: E731
    for c, ch in enumerate(("HH", "VV")):
        r = np.corrcoef(np.abs(img[c, :nq]), np.abs(want[c, :nq]))[0, 1]
        if r < 0.99:
            bad.append("%s: the image's sizes agree with the tutorial's only to %.3f (0.99 asked)" % (ch, r))
        (gx, gy, _), (wx, wy, at) = peak(part(img, 0)[c], u), peak(part(want, 0)[c], u)
        g, w = part(img, 0)[c][at], part(want, 0)[c][at]                   # both at the point where the tutorial's image has the reflector: the phase turns once in 26 mm
        d = 20 * math.log10(abs(g) / abs(w)) + 2 * CH.LEAD_LOSS            # the two leads are in the chain and not in the tutorial
        if abs(d) > 0.2:
            bad.append("%s: the corner reflector is %+.2f dB from the tutorial's (0.2 allowed, the leads' %.1f dB counted)" % (ch, d, 2 * CH.LEAD_LOSS))
        if abs(gx - wx) > 2e-3 or abs(gy - wy) > 20e-3:
            bad.append("%s: the corner reflector lies %+.1f mm along the track and %+.1f mm across from where the tutorial has it (2 and 20 allowed)" % (ch, 1e3 * (gx - wx), 1e3 * (gy - wy)))
        ph = math.degrees(np.angle(g / w))
        if abs(ph) > 3:
            bad.append("%s: the corner reflector's phase is %+.1f degrees from the tutorial's (3 allowed)" % (ch, ph))
    j = np.unravel_index(np.argmax(np.abs(part(want, 1)[0])), (len(u), len(u)))
    ph = math.degrees(np.angle(part(img, 1)[0][j] / part(img, 1)[1][j]))
    if abs(abs(ph) - 180) > 5:
        bad.append("HH against VV on the two plates: %.1f degrees (half a turn asked, to 5)" % ph)
    return bad


def told(img, want, nq, u):
    """The round trip's numbers for the page: (HH, VV) of correlation, dB, degrees, mm along."""
    k = len(u) ** 2
    o = []
    for c in (0, 1):
        a, b = img[c, nq:nq + k].reshape(len(u), len(u)), want[c, nq:nq + k].reshape(len(u), len(u))
        (gx, _, _), (wx, _, at) = peak(a, u), peak(b, u)
        o.append((np.corrcoef(np.abs(img[c, :nq]), np.abs(want[c, :nq]))[0, 1], 20 * math.log10(abs(a[at]) / abs(b[at])), math.degrees(np.angle(a[at] / b[at])), 1e3 * (gx - wx)))
    return o


def main():
    t0 = time.time()
    ok = True
    xh, xv = R.track(LENGTH), R.track(LENGTH, 1)
    P, S = small_farm()
    e = TW.echoes(P, S, xh, xv)
    Q, nq, u = points()
    want = TW.tutorial_image(e, Q)[:2]
    print("the farm: %d scatterers, %d sweeps in each polarization; the tutorial's own image of it at %d points (%.0f s)" % (len(P), len(xh), len(Q), time.time() - t0))
    case = TW.Case(300.0, 20.0, length=LENGTH, name="roundtrip")
    res = TW.run(case, e=e)
    with tempfile.TemporaryDirectory(dir=CH.BUILD) as tmp:
        path = os.path.join(tmp, "roundtrip.rec")

        def back(fault=None, track=None, lose=()):
            """Write, read, focus. -> (image, the recording)"""
            w = TW.write(res, path, lose=lose, fault=fault)
            rec = RD.Recording(path)
            tr = RD.load_track(path + ".track")
            if track:
                tr = track(tr)
            return FO.image(rec, tr, Q, ("HH", "VV"))[0], rec, w

        img, rec, w = back()
        print("\n".join("    " + line for line in rec.tell()))
        bad = judge(img, want, nq, u)
        n = 2 * len(xh)
        if not (w["lost"] == 0 and rec.lost == 0 and len(rec.number) == n and rec.cut == 0 and (rec.pol[:4] == np.array(["H", "V", "H", "V"])).all()):
            bad.append("the recording is not whole: %d sweeps of %d, %d packets lost" % (len(rec.number), n, rec.lost))
        if "named by its sentences" not in rec.seconds(rec.trigger)[1]:
            bad.append("the sweeps' times are not counted by the GNSS receiver's pulses and sentences")
        t = told(img, want, nq, u)
        print("round trip, against the tutorial's own image: sizes agree to %.4f (HH) and %.4f (VV); the corner reflector %.2f and %.2f dB (the leads take %.1f), %+.2f and %+.2f degrees, "
              "%+.2f and %+.2f mm along the track" % (t[0][0], t[1][0], t[0][1], t[1][1], 2 * CH.LEAD_LOSS, t[0][2], t[1][2], t[0][3], t[1][3]))
        print("    " + ("ok: it comes back as the tutorial's image (%.0f s)" % (time.time() - t0) if not bad else "WRONG: " + "; ".join(bad)))
        ok &= not bad
        # one packet lost on the way: the sweep it belonged to is left out, and the image must not care
        img1, rec1, _ = back(lose=(21 * 700 + 5,))
        bad = judge(img1, want, nq, u)
        if rec1.lost != 1 or len(rec1.number) != n - 1:
            bad.append("one packet was left out, and the reader counts %d lost and %d sweeps" % (rec1.lost, len(rec1.number)))
        print("one packet lost: " + ("ok, %d sweeps of %d are used and the image still passes" % (len(rec1.number), n) if not bad else "WRONG: " + "; ".join(bad)))
        ok &= not bad
        # the planted faults
        period = CH.PERIOD / CH.FS
        late = lambda tr: np.c_[tr[:, 0] - period, tr[:, 1:]]             # noqa: E731  every sweep is given the place of the next one
        mirror = lambda tr: tr * np.array([1, -1, 1, 1])                  # noqa: E731  the flight believed to have gone the other way
        plants = [(TW.FAULTS[f], dict(fault=f)) for f in TW.FAULTS] + [("every sweep's place late by one period (1.1 ms, 5.5 mm)", dict(track=late)),
                                                                      ("the track flown the other way", dict(track=mirror))]
        found = 0
        for name, kw in plants:
            bad = judge(back(**kw)[0], want, nq, u)
            found += bool(bad)
            print("planted: %s\n    %s" % (name, "found: " + bad[0] + (" (and %d more)" % (len(bad) - 1) if len(bad) > 1 else "") if bad else "NOT FOUND"))
        ok &= found == len(plants)
    print("%d of %d planted faults found; %.0f s" % (found, len(plants), time.time() - t0))
    print("all ok" if ok else "WRONG")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
