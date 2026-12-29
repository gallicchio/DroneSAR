#!/usr/bin/env python3
"""The motion sensor from its pads to the track: no part of this chain may turn an axis or lose a scale without somebody noticing.

    python3 processing/test_motion.py         (half a minute) 1. how the sensor sits in the pod and how far the antennas are, from the digitizer's board file and
                                              mech/settings.json, against firmware/dronesar_rec/motion.py  2. a flight in wind written as the sensor's own 16-bit numbers into
                                              the log's records, read back, and made into a track  3. planted faults, each of which must spoil it

Everything is made up but the board file and the pod's settings; nothing has flown."""
import json
import math
import os
import re
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np                                                      # noqa: E402

import flight as F                                                      # noqa: E402
import reader as RD                                                     # noqa: E402
import track as T                                                       # noqa: E402
import twin                                                             # noqa: E402
import chain as CH                                                      # noqa: E402
from dronesar_rec import motion, stream                                 # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SENSOR_LATE = 1.5e-3                                    # s: what the sensor's own low-pass filters hold back, an ESTIMATE (half its 833 readings a second and 222 Hz)


# ---------------------------------------------------------------- how it sits
def seated():
    """From the files: (TO_POD, TO_ANTENNAS) as they should be."""
    t = open(os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb"), encoding="utf-8").read()
    i = t.index('"Reference" "U60"')
    f = t[t.rfind("\n\t(footprint", 0, i):]
    f = f[:f.index("\n\t)\n")]
    assert "LGA-14_3x2.5mm" in f.split("\n")[1]
    side = re.search(r'\(layer "(\w)\.Cu"\)', f).group(1)
    x, y, a = (float(v) for v in re.search(r"\n\t\t\(at ([-\d. ]+)\)", f).group(1).split())
    pad = {n: np.array([float(u), float(v)]) for n, u, v in re.findall(r'\(pad "(\d+)" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)', f)}
    # the data sheet's figure 4, seen from above: pin 1 in the upper left corner, 4 below it, 14 beside it; X points right (from 1's side to 8's), Y up (from 4 to 1)
    ax = {"X": pad["8"] - pad["4"], "Y": pad["1"] - pad["4"]}
    r = math.radians(-a)                                # KiCad's angles go against the clock on a page whose y runs down
    page = {k: np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]) @ (v / np.linalg.norm(v)) for k, v in ax.items()}
    # the page into the pod (digitizer/gen/dplace.py): F.Cu is the lower face and is drawn as seen from below. The page's right is the pod's +x, its down the north, the pod's +y
    assert side == "F"
    cols = [np.array([page[k][0], page[k][1], 0.0]) for k in "XY"]
    m = np.stack(cols + [np.cross(*cols)], 1)
    s = json.load(open(os.path.join(ROOT, "mech", "settings.json")))
    edge = [float(v) for q in re.findall(r"\(gr_(?:line|arc)\n(.*?)\n\t\)", t, re.S) if '"Edge.Cuts"' in q for p in re.findall(r"\((?:start|mid|end) ([-\d.]+) ([-\d.]+)\)", q) for v in p]
    west, east, north = min(edge[::2]), max(edge[::2]), max(edge[1::2])
    here = np.array([x - (west + east) / 2, 29.0 - (north - y), -1.6 - s["gap_boards"] - 1.6 - 0.4])                 # 29: half the head's 58 mm, whose middle is the pod's zero
    e = math.radians(s["antenna"]["tilt"])
    there = np.array([0.0, s["antenna"]["y"], s["antenna"]["z"]]) + 6.0 * np.array([0, math.cos(e), -math.sin(e)])       # 6: from the ground plane to the patches, about
    return m, (there - here) / 1e3


# ---------------------------------------------------------------- a flight written down
def raw(f, seed, t_mid, fault=None, shake=3.0):
    """The log's records of a flight of flight.fly's: [(clock, type, bytes)], and the fixes a base station would give, (n, 4). t_mid: the UTC second of the pass's middle."""
    from scipy.interpolate import CubicSpline
    rng = np.random.default_rng(500 + seed)
    s = F.sense(f, seed, sheet=dict(acc_noise=0.0, gyro_noise=0.0), shake=shake)                        # offsets and crooked scales are in it; the noise comes below, at 833 a second
    dt = 1 / F.RATE
    rate = motion.RATE * 1.021                          # its clock is off by some per cent
    t = np.arange(f["t"][0] + 0.02, f["t"][-1] - 0.02, 1 / rate)
    wide = math.sqrt(rate / 2)
    acc = CubicSpline(f["t"] + dt / 2, s["acc"])(t - SENSOR_LATE) + shake * F.SHEET["acc_noise"] * wide * rng.standard_normal((len(t), 3))
    gyro = CubicSpline(f["t"] + dt / 2, s["gyro"])(t - SENSOR_LATE) + F.SHEET["gyro_noise"] * wide * rng.standard_normal((len(t), 3))
    if fault == "face":                                 # as if the parts looked up
        acc, gyro = acc * [-1, 1, -1], gyro * [-1, 1, -1]
    if fault == "quarter":
        acc, gyro = (np.stack([v[:, 1], -v[:, 0], v[:, 2]], 1) for v in (acc, gyro))
    if fault == "scale":                                # the sensor left at +-250 degrees a second
        gyro = gyro * 2
    a, g = motion.counts(acc, motion.PULL), motion.counts(gyro, motion.TURN)
    clock = np.rint((t + t_mid - float(twin.when(0))) * twin.clock_rate()).astype(np.int64)
    if fault == "late":                                 # 60 ms do no harm (1.0 mm, tried): the fixes hold the slow part and the pod's fast part is small
        clock = clock + int(0.33 * CH.FS)
    rec = []
    for c, u, v in zip(clock.tolist(), a, g):
        rec.append((c, 2, np.int16(256 * 5).tobytes() + v.tobytes()))
        rec.append((c, 3, u.tobytes() + b"\x07\0"))
    fixes = np.concatenate([(f["t"][s["k"]] + t_mid)[:, None], s["pg"]], 1)
    return rec, fixes


def log_only(rec, c_end):
    """The log's packets alone, as a file the reader takes."""
    path = os.path.join(CH.BUILD, "motion_%d.rec" % os.getpid())
    with open(path, "wb") as out:
        for _, body in twin.log_packets(c_end, lambda t: (0.0, 0.0, 110.0), more=rec):
            out.write(body)
    r = RD.Recording(path)
    os.remove(path)
    return r


def one(a):
    seed, fault = a
    f = F.fly(4.0, seed)
    t_mid = twin.T_DAY + 40.0
    rec, fixes = raw(f, seed, t_mid, fault)
    r = log_only(rec, int((f["t"][-1] + t_mid + 0.5 - float(twin.when(0))) * CH.FS))
    n = len(rec) // 2
    if len(r.imu) != n or len(r.acc) != n:
        return "%d and %d of %d readings read back" % (len(r.imu), len(r.acc), n)
    try:
        t, p, _ = T.make(r, fixes)
    except (ValueError, np.linalg.LinAlgError) as e:
        return str(e)
    true = np.stack([np.interp(t - t_mid, f["t"], q) for q in F.at(f, F.ARM_RADAR).T], 1)
    k = np.abs(t - t_mid) < 4
    return F.matters(p, true, t - t_mid) * 1e3, float(np.sqrt(np.mean(np.sum((p - true)[k] ** 2, 1)))) * 1e3


def main():
    from concurrent.futures import ProcessPoolExecutor
    bad = 0
    m, arm = seated()
    ok = np.allclose(m, motion.TO_POD, atol=1e-6) and np.abs(arm - motion.TO_ANTENNAS).max() < 1.5e-3 and round(np.linalg.det(motion.TO_POD)) == 1
    print("the sensor's axes in the pod %s, the antennas %s mm from it   %s" % (np.rint(m).astype(int).tolist(), np.round(arm * 1e3, 1).tolist(), "ok" if ok else "NOT WHAT motion.py SAYS"))
    bad += not ok
    v = np.array([[1.0, -2.0, 9.81]])
    ok = np.allclose(motion.pull(motion.counts(v, motion.PULL)), v, atol=motion.PULL)
    print("values into the sensor's numbers and back   %s" % ("ok" if ok else "WRONG"))
    bad += not ok
    faults = [("face", "the board taken for face up"), ("quarter", "a quarter turn"), ("scale", "the rates' range another than the reader's"), ("late", "the records a third of a second late")]
    seeds = (1, 2, 3, 7)
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(one, [(s, None) for s in seeds] + [(s, f) for f, _ in faults for s in seeds[:2]]))
    good = [g for g in got[:len(seeds)] if not isinstance(g, str)]
    mean = np.mean(good, 0) if len(good) == len(seeds) else (99, 99)
    ok = mean[0] < 1.5
    print("a flight in wind, written, read and made into a track: in step to %.2f mm, the place itself off by %.0f mm (mean of %d flights)   %s %s" % (
        *mean, len(seeds), "ok" if ok else "WRONG", [g for g in got[:len(seeds)] if isinstance(g, str)] or ""))
    bad += not ok
    for i, (_, what) in enumerate(faults):
        g = got[len(seeds) + 2 * i:len(seeds) + 2 * i + 2]
        found = all(isinstance(v, str) or v[0] > 1.5 * mean[0] or v[1] > 1.5 * mean[1] for v in g)
        print("  planted: %-48s %s   %s" % (what, "; ".join(v if isinstance(v, str) else "%.1f mm, %.0f mm" % v for v in g), "found" if found else "NOT FOUND"))
        bad += not found
    print("the motion sensor's way to the track: %s" % ("all ok" if not bad else "FAIL: %d" % bad))
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main())
