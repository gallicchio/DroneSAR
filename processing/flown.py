#!/usr/bin/env python3
"""A flight in wind from the air to the picture, with nothing handed over but what a real one would leave behind: the recording, and the fixes of a receiver with a base station.

    python3 processing/flown.py               the farm at 300 m, 100 mW, 4 m/s of wind -> results/flown.json, build/flown_*.npz (5 minutes; the echoes and the recording are kept)
    python3 processing/flown.py again         the recording made again too

    flight.py's flight and its shaking -> the farm's echoes from that crooked path -> twin.py's chain, converters, FPGA and recorder, with the motion sensor's 16-bit records in the log
    -> reader.py -> track.py (the track from the records and the fixes) -> focus.py, without and with autofocus

and beside it the same recording focused with the true path, which nobody would have. Everything is a model; nothing has flown."""
import json
import math
import os
import sys
import time

import numpy as np

import chain as CH
import flight as F
import focus as FO
import reader as RD
import selfcal as SC
import test_motion as TM
import track as T
import twin

import radar as R                                       # noqa: E402

WIND, SEED = 4.0, 7                                     # the tutorial's flight (selfcal.py)
FIRST = int(21.5 * CH.FS)                               # the first trigger: the log runs 20 s before it and 20 after the last
PATH = os.path.join(CH.BUILD, "flown.rec")
GOOD = dict(sensor=1.6, mended=0.6, loss=0.5)           # what the check asks: mm in step with the sensor, and after autofocus; dB of a reflector's peak that may be missing


def flown():
    """The flight, and where its antennas truly were at the UTC second t."""
    from scipy.interpolate import CubicSpline
    f = F.fly(WIND, SEED)
    n = len(R.track())
    t_mid = float(twin.when(FIRST + CH.PERIOD * (n - 1) + RD.middle(CH.PLAN) * twin.clock_rate()))
    s = CubicSpline(f["t"], F.at(f, F.ARM_RADAR))
    return f, t_mid, lambda t: s(np.asarray(t) - t_mid)


def record():
    f, t_mid, true = flown()
    n = len(R.track())
    ts = twin.when(FIRST + CH.PERIOD * np.arange(2 * n) + RD.middle(CH.PLAN) * twin.clock_rate())
    h, v = true(ts[::2]), true(ts[1::2])
    P, S, _ = R.farm()
    t = time.time()
    e = twin.echoes(P + np.array([0.0, twin.scene_y(300.0) - R.Y0, 0.0]), S, h[:, 0], v[:, 0], off=((h[:, 1], h[:, 2]), (v[:, 1], v[:, 2])))
    print("the farm's echoes from the crooked path: %.0f s" % (time.time() - t), flush=True)
    t = time.time()
    res = twin.run(twin.Case(name="flown"), e=e)
    rec, fixes = TM.raw(f, SEED, t_mid)
    told = twin.write(res, PATH, flight=(FIRST, int(20 * CH.FS), rec))
    np.savetxt(PATH + ".fixes", fixes, fmt="%.4f %.5f %.5f %.5f", header="the receiver's antenna: seconds of the UTC day, x, y, z. SIMULATED by processing/flown.py")
    print("chain and recording: %.0f s, %d packets, %d of the log" % (time.time() - t, told["packets"], told["log"]), flush=True)


def corners(prof, pos):
    """The three reflectors' own responses, H sent and heard: peak in dB, and width along the track at half power, m."""
    out = []
    d = np.arange(-2.0, 2.0001, 0.02)
    a = np.arange(-0.6, 0.6001, 0.1)
    for cx, cy in R.CORNERS:
        X, Y = np.meshgrid(cx + d, cy + a)
        Q = np.stack([X.ravel(), Y.ravel(), np.full(X.size, 0.5)], 1)
        p = np.abs(R.focus(prof[None].astype(complex), pos[:, 0], Q, ys=pos[:, 1], zs=pos[:, 2], pad=9)[0].reshape(X.shape)) ** 2
        j, i = np.unravel_index(np.argmax(p), p.shape)
        up = np.flatnonzero(p[j] >= p[j, i] / 2)
        out.append((10 * math.log10(p[j, i]), float(d[up[-1]] - d[up[0]])))
    return out


def main(argv):
    if "again" in argv or not os.path.exists(PATH):
        record()
    f, t_mid, true = flown()
    r = RD.Recording(PATH)
    print("\n".join(r.tell()))
    part = RD.Recording(PATH, (t_mid - 1, t_mid + 1))   # two seconds out of the middle, as one takes a pass out of a long flight
    k = np.isin(r.number, part.number)
    assert abs(len(part.number) - 2 / R.PRI) < 3 and np.array_equal(part.x, r.x[k]) and np.array_equal(part.trigger, r.trigger[k]) and len(part.imu) == len(r.imu)
    fixes = RD.load_track(PATH + ".fixes")
    t, p, _ = T.make(r, fixes)
    rows = np.concatenate([t[:, None], p], 1)
    told = np.stack([t, (t - t_mid) * R.V, np.full(len(t), F.ARM_RADAR[1]), np.full(len(t), R.H + F.ARM_RADAR[2])], 1)
    x, y, Q = R.grid(0.3, 0.3)
    got, best = [], None
    for name, say, track, auto in (("true", "the true path, which nobody would have", np.concatenate([t[:, None], true(t)], 1), None),
                                   ("line", "the line it was told to fly", told, None), ("sensor", "receiver and motion sensor", rows, None),
                                   ("mended", "the same, and autofocus", rows, (x, y)), ("line_mended", "the line, and autofocus", told, (x, y))):
        s, keep, said = time.time(), {}, []
        img, _ = FO.image(r, track, Q, ("HH", "VV"), keep=keep, selfcal=auto, tell=said.append)
        prof, pos, ts = keep["HH"]
        ph = keep["selfcal"][1] if auto else np.zeros(len(ts))
        c = corners(prof, pos)                          # with autofocus the profiles come back mended
        best = best or c
        step = SC.blur(ph, true(ts), pos)
        got.append(dict(track=name, say=say, step=step, loss=[a[0] - b[0] for a, b in zip(c, best)], width=[a[1] for a in c], place=float(np.sqrt(np.mean(np.sum((pos - true(ts)) ** 2, 1)))),
                        sharp=[SC.sharpness(i) for i in img]))
        np.savez(os.path.join(CH.BUILD, "flown_%s.npz" % name), img=img.reshape(2, len(y), len(x)).astype(np.complex64), x=x, y=y)
        print("%-42s in step to %5.2f mm; the path itself off by %3.0f mm; reflectors %s dB, %s m wide; sharpness HH %.2f, VV %.2f  (%.0f s)" % (
            say, step, 1e3 * got[-1]["place"], " ".join("%5.1f" % v for v in got[-1]["loss"]), " ".join("%.2f" % v for v in got[-1]["width"]), *got[-1]["sharp"], time.time() - s), flush=True)
    json.dump(got, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "flown.json"), "w"), indent=1)
    g = {q["track"]: q for q in got}
    bad = [w for w, ok in (("with the sensor", g["sensor"]["step"] < GOOD["sensor"]), ("after autofocus", g["mended"]["step"] < GOOD["mended"]),
                           ("the reflectors", min(g["mended"]["loss"]) > -GOOD["loss"]), ("the line must be worse, or nothing was tried", g["line"]["step"] > 2 * g["sensor"]["step"])) if not ok]
    print("a flight from the air to the picture: %s" % ("ok" if not bad else "WRONG: " + ", ".join(bad)))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
