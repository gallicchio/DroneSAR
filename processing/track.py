#!/usr/bin/env python3
"""From a recording's motion sensor and a receiver's fixes to where the antennas were: the track that focus.py asks for.

    python3 processing/track.py RECORDING FIXES OUT.track [heading=0] [base=yes|no] [shake=3]

FIXES       where the receiver's ANTENNA was: lines of "seconds of the UTC day, x, y, z" in metres, ten a second or so, in the picture's axes (x along the flight, y across it
            toward the scene, z up). They come from the receiver's raw data and a base station's, joined after the flight (PPK; RTKLIB does it), or from its own fixes
heading     which way the pod pointed at the start, degrees from x toward y: three degrees wrong do no harm
base        no: the receiver had no base station, its fixes wander by metres
shake       how many times the data sheet's noise the accelerometer had on the flying aircraft

The recording carries 833 readings a second of the motion sensor, each with the head's clock (firmware/dronesar_rec/motion.py says how the sensor is set and how it sits). They are
averaged to flight.py's 208 a second and go with the fixes through its filter, forward and backward. The flight must be recorded from some 20 s before the pass to 20 s after it:
the filter learns the sensor's offsets there. Tried on a made recording (test_motion.py, flown.py); nothing has flown.
"""
import math
import os
import sys

import numpy as np

import flight as F
import reader as RD
from dronesar_rec import motion


def records(rec):
    """The motion sensor's readings of a recording: (seconds of the UTC day, accelerations m/s^2, rates rad/s), both (n, 3) in the pod's axes."""
    if not len(rec.imu) or len(rec.imu) != len(rec.acc) or (rec.imu[:, 0] != rec.acc[:, 0]).any():
        raise ValueError("the recording has %d readings of the rates and %d of the accelerations: they do not pair" % (len(rec.imu), len(rec.acc)))
    k = slice(1, None)                                  # the first may have stood waiting: its time is when it was found (gateware/rtl/imu.v)
    full = (np.abs(rec.acc[k, 1:]) >= 32767).sum() + (np.abs(rec.imu[k, 2:]) >= 32767).sum()
    if full:
        print("%d readings of the motion sensor at the end of its range" % full)
    return rec.seconds(rec.imu[k, 0])[0], motion.pull(rec.acc[k, 1:]), motion.turn(rec.imu[k, 2:])


def evenly(t, v, grid):
    """The mean of the readings round each time of an even grid. The readings' own times are used: the sensor's clock is some per cent off."""
    dt = grid[1] - grid[0]
    k = np.rint((t - grid[0]) / dt).astype(int)
    ok = (k >= 0) & (k < len(grid))
    n = np.bincount(k[ok], minlength=len(grid))
    if (n[1:-1] == 0).sum() > 0.01 * len(grid):
        raise ValueError("%d of %d hundredths of the flight have no reading of the motion sensor" % ((n == 0).sum(), len(grid)))
    mean = np.stack([np.bincount(k[ok], t[ok] if q < 0 else v[ok, q], len(grid)) for q in range(-1, 3)], 1) / np.maximum(n, 1)[:, None]
    good = n > 0
    return np.stack([np.interp(grid, mean[good, 0], mean[good, 1 + q]) for q in range(3)], 1)      # the mean belongs to its readings' mean time: brought to the grid's


def make(rec, fixes, heading=0.0, gnss=None, shake=3.0):
    """-> (t, p, m): seconds of the UTC day, 208 a second; where the middle of the antennas was; the pod's attitude. fixes: (n, 4) of t x y z of the receiver's antenna."""
    t, acc, gyro = records(rec)
    dt = 1 / F.RATE
    grid = np.arange(max(t[0], fixes[0, 0]) + dt, min(t[-1], fixes[-1, 0]) - dt, dt)
    if len(grid) < 10 * F.RATE:
        raise ValueError("fixes and motion records have only %.1f s in common" % (len(grid) * dt))
    a, g = (evenly(t, v, grid + dt / 2) for v in (acc, gyro))                   # the filter wants of each step its mean, and that belongs to the step's middle
    fixes = fixes[(fixes[:, 0] >= grid[0]) & (fixes[:, 0] <= grid[-1])]
    k = np.rint((fixes[:, 0] - grid[0]) / dt).astype(int)
    speed = np.gradient(fixes[:, 1:], fixes[:, 0], axis=0)                      # each fix moved to the grid's nearest time, 2.4 ms at most: a centimetre at 5 m/s, known to a tenth of a millimetre
    z = fixes[:, 1:] + speed * (grid[k] - fixes[:, 0])[:, None]
    c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    turn = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])                         # the filter starts with the pod pointing along x: the fixes are turned to that, and the track back
    p, m = F.smooth(dict(t=grid, acc=a, gyro=g, k=k, pg=z @ turn.T, gnss=gnss or F.FIXED, sheet=F.SHEET, shake=shake))
    return grid, (p + m @ F.ARM_RADAR) @ turn, turn.T @ m


def save(path, t, p, remark=""):
    with open(path, "w") as f:
        f.write("# Where the antennas were: seconds of the UTC day, then metres along the flight, across it toward the scene, and up.\n# %s\n" % (remark or "processing/track.py"))
        for row in zip(t, *p.T):
            f.write("%.4f %.5f %.5f %.5f\n" % row)


def main(argv):
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    words = [a for a in argv if "=" not in a]
    if len(words) != 3:
        print(__doc__)
        return 2
    rec = RD.Recording(words[0], log_only=True)
    print("\n".join(rec.tell()))
    t, p, _ = make(rec, RD.load_track(words[1]), float(opt.get("heading", 0)), F.ALONE if opt.get("base") == "no" else F.FIXED, float(opt.get("shake", 3)))
    save(words[2], t, p, "from %s and %s by processing/track.py" % tuple(os.path.basename(w) for w in words[:2]))
    print("%s: %.1f s of track" % (words[2], t[-1] - t[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
