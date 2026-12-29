#!/usr/bin/env python3
"""A flight as it would really be: a multirotor held on its line by its autopilot in gusty wind, what the payload's own receiver and motion sensor write down of it, and the
track that is made from their records afterwards. Everything here is a model; nothing has flown.

    python3 processing/flight.py              the check: how far the made track lies from the true one, for several flights and receivers (20 s on eight threads)
    python3 processing/flight.py prove        four planted faults, each of which the check must feel

What the image needs is where the antennas were at every sweep, to a small part of a wavelength (52 mm) over the 8 s in which one place on the ground is seen. A receiver with a
base station on the ground (RTK, or the same afterwards: PPK) gives a place ten times a second, a centimetre or so off, and slowly wandering. The motion sensor gives accelerations
and rates of turn hundreds of times a second: nothing absolute, but smooth. A Kalman filter run forward and then backward (Rauch, Tung, Striebel) puts the two together. The state
is place, speed, attitude, the sensor's two offsets, and the receiver's slow error.

Axes are the tutorial's: x along the flight, y across it toward the scene, z up. Units are metres, seconds, radians."""
import json
import math
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")          # small matrices: threads would only stand in each other's way
import numpy as np                                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tutorial"))
import radar as R                                                       # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "firmware"))
from dronesar_rec import motion                                         # noqa: E402

G = 9.81
RATE = 208.0                                             # the motion sensor's records a second (it can give 833; each is a mean of what lies between)
LEAD = 20.0                                              # seconds of flight kept before and after the pass: the filter needs them to learn its offsets
# where things sit, metres from the motion sensor, in the aircraft's axes. The receiver's antenna, on top of the aircraft: an ESTIMATE until it is mounted and measured
ARM_GNSS = np.array([-0.05, 0.02, 0.32])
ARM_RADAR = motion.TO_ANTENNAS                           # the middle between the sending and the receiving panel, from the pod as drawn (processing/test_motion.py)

# The motion sensor, ISM330DHCX, from its data sheet (DS13012 rev 7, table 2): typical noise, and offsets that are left after the seconds on the ground before take-off
SHEET = dict(acc_noise=60e-6 * G, gyro_noise=math.radians(5e-3), acc_bias=10e-3 * G, gyro_bias=math.radians(0.02), scale=0.005, cross=0.005)
# The receiver, ZED-F9P: its maker says 10 mm + 1 ppm (half of all fixes within). How that splits into what changes from fix to fix and what wanders is an ESTIMATE
FIXED = dict(rate=10.0, white=(0.004, 0.008), slow=(0.008, 0.015), tau=40.0, drift=(0.0, 0.0))         # with a base: (level, height)
# without one: a metre off, and that error changes smoothly, since the receiver follows the satellites' carriers: a drift of some centimetres a second that itself changes in half a minute.
# (Its maker's figure for speed is 0.05 m/s, half of all within, at 30 m/s: ZED-F9P-04B data sheet, UBX-21044850, table 1)
ALONE = dict(rate=10.0, white=(0.006, 0.012), slow=(0.8, 1.5), tau=1e5, drift=(0.03, 0.05))
DRIFT_TAU = 30.0


def rot(v):
    """The rotation by the vector v (Rodrigues)."""
    a = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    if a < 1e-9:
        return np.eye(3) + k
    return np.eye(3) + math.sin(a) / a * k + (1 - math.cos(a)) / (a * a) * (k @ k)


def unrot(m):
    """The vector whose rotation is m, for small and middling angles."""
    c = max(-1.0, min(1.0, (np.trace(m) - 1) / 2))
    a = math.acos(c)
    v = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]]) / 2
    return v if a < 1e-6 else v * a / math.sin(a)


def skew(v):
    return np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])


def fly(wind=4.0, seed=1, length=R.AP, speed=R.V):
    """The true flight. wind: m/s at 6 m over the ground, across the track; its gusts are Dryden's at 110 m (MIL-F-8785C's low-altitude lengths and sizes). The autopilot holds
    place and speed by tilting the aircraft, as a multirotor must; its attitude follows in a tenth of a second and shivers by half a degree by itself. Drag is 0.17 of the airspeed
    a second (5 degrees of tilt at 5 m/s), an estimate for a hexacopter of this size.
    -> dict(t, p, v, a, m): times (0: the middle of the pass), place, speed and acceleration of the motion sensor, attitude (body to world)."""
    rng = np.random.default_rng(seed)
    dt = 1 / RATE
    half = length / speed / 2 + LEAD
    n = int(round(2 * half * RATE)) + 1
    t = (np.arange(n) - (n - 1) / 2) * dt
    ft = R.H / 0.3048                                   # Dryden's formulas are in feet
    lw, lu = R.H, R.H / (0.177 + 0.000823 * ft) ** 1.2
    sw = 0.1 * wind
    su = sw / (0.177 + 0.000823 * ft) ** 0.4
    air = math.hypot(speed, 1.6 * wind)                 # the wind at 110 m is some 1.6 times that at 6 m (a power law of 1/6)
    gust = np.zeros(3)
    k = np.exp(-dt * air / np.array([lu, lu, lw]))
    kick = np.array([su, su, sw]) * np.sqrt(1 - k ** 2)
    mean = np.array([0.0, 1.6 * wind, 0.0])
    p, v, tilt, rate = np.array([t[0] * speed, 0.0, 0.0]), np.array([speed, 0.0, 0.0]), np.zeros(3), np.zeros(3)
    push = np.zeros(3)                                  # the autopilot's slow memory: it leans into a steady wind
    shiver = np.zeros(3)
    out_p, out_v, out_a, out_m = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3, 3))
    drag = 0.17
    for i in range(n):
        gust = k * gust + kick * rng.standard_normal(3)
        want = np.array([speed * t[i], 0.0, 0.0])
        push += 0.15 * (want - p) * dt
        ask = 0.8 * (want - p) + 1.4 * (np.array([speed, 0, 0]) - v) + push
        # tilt that gives this level acceleration: pitch for x, roll for y (roll positive tips the thrust to -y)
        target = np.array([-math.atan(ask[1] / G), math.atan(ask[0] / G), 0.0])
        shiver = shiver * math.exp(-dt * 2 * math.pi * 2.0) + math.radians(0.5) * math.sqrt(1 - math.exp(-dt * 8 * math.pi)) * rng.standard_normal(3) * np.array([1, 1, 0.6])
        rate += (100.0 * (target + shiver - tilt) - 14.0 * rate) * dt
        tilt += rate * dt
        m = rot(np.array([0, 0, tilt[2]])) @ rot(np.array([0, tilt[1], 0])) @ rot(np.array([tilt[0], 0, 0]))
        lift = (G + ask[2]) / max(m[2, 2], 0.5)
        a = m[:, 2] * lift - np.array([0, 0, G]) - drag * (v - mean - gust)
        out_p[i], out_v[i], out_a[i], out_m[i] = p, v, a, m
        p = p + v * dt + a * dt * dt / 2                # the push is one and the same over the step
        v = v + a * dt
    return dict(t=t, p=out_p + np.array([0, 0, R.H]), v=out_v, a=out_a, m=out_m)


def at(f, arm):
    """Where a point of the aircraft was: arm in its own axes."""
    return f["p"] + f["m"] @ arm


def sense(f, seed=1, sheet=None, gnss=None, shake=3.0, fault=None, soft=5.0, arm_off=0.0):
    """What the two sensors write down. shake: how many times the sheet's noise the accelerometer has on a flying aircraft: an ESTIMATE that stands for the propellers.
    soft: the pod hangs in rubber rings and swings against the receiver's antenna, as a weight on a spring of this many hertz would (an ESTIMATE; the sensor and the panels are on
    the pod and move together). arm_off: metres by which the vector from sensor to antenna was measured wrong.
    -> dict(t, acc, gyro, tg, pg). fault: one of prove()'s."""
    s, g = dict(SHEET, **(sheet or {})), gnss or FIXED
    rng = np.random.default_rng(1000 + seed)
    n, dt = len(f["t"]), 1 / RATE
    wide = math.sqrt(RATE / 2)                          # noise densities into one record
    # a record is what was felt over the step that follows its time: the mean rate of turn, and the push seen from the attitude in the step's middle
    turn = np.array([unrot(f["m"][i].T @ f["m"][i + 1]) for i in range(n - 1)] + [np.zeros(3)]) * RATE
    mid = np.array([m @ rot(w * dt / 2) for m, w in zip(f["m"], turn)])
    acc = np.einsum("nji,nj->ni", mid, f["a"] + np.array([0, 0, G]))
    crooked = np.eye(3) + s["scale"] * np.diag(rng.standard_normal(3)) + s["cross"] * rng.standard_normal((3, 3)) * (1 - np.eye(3))
    acc = acc @ crooked.T + s["acc_bias"] * rng.standard_normal(3) + shake * s["acc_noise"] * wide * rng.standard_normal((n, 3))
    gyro = turn @ (np.eye(3) + 0.01 * np.diag(rng.standard_normal(3))).T + s["gyro_bias"] * rng.standard_normal(3) + s["gyro_noise"] * wide * rng.standard_normal((n, 3))
    every = int(round(RATE / g["rate"]))
    k = np.arange(int(rng.integers(0, every)), n, every)
    white, slow = np.array([g["white"][0], g["white"][0], g["white"][1]]), np.array([g["slow"][0], g["slow"][0], g["slow"][1]])
    q = math.exp(-every * dt / g["tau"])
    w, drift = slow * rng.standard_normal(3), np.array([g["drift"][0], g["drift"][0], g["drift"][1]])
    u, qd = drift * rng.standard_normal(3), math.exp(-every * dt / DRIFT_TAU)
    err = np.zeros((len(k), 3))
    for i in range(len(k)):
        err[i] = w + white * rng.standard_normal(3)
        w = q * w + slow * math.sqrt(1 - q * q) * rng.standard_normal(3) * (g["tau"] < 1e4) + u * every * dt
        u = qd * u + drift * math.sqrt(1 - qd * qd) * rng.standard_normal(3)
    swing = np.einsum("nji,nj->ni", f["m"], f["a"]) / (2 * math.pi * soft) ** 2
    pg = (at(f, ARM_GNSS + arm_off * np.array([1, -1, 1]) / math.sqrt(3)) + np.einsum("nij,nj->ni", f["m"], swing))[k] + err
    if fault == "late":                                 # the receiver's times are taken 50 ms wrong
        pg = at(f, ARM_GNSS)[np.maximum(k - int(0.05 * RATE), 0)] + err
    if fault == "arm":                                  # the vector from sensor to antenna is forgotten
        pg = at(f, np.zeros(3))[k] + err + ARM_GNSS
    if fault == "sign":
        gyro = -gyro
    if fault == "axes":
        acc = acc[:, [1, 0, 2]]
    return dict(t=f["t"], acc=acc, gyro=gyro, k=k, pg=pg, gnss=g, sheet=s, shake=shake)


def smooth(rec, first=None):
    """The track from the records: a Kalman filter forward, then backward. The errors, not the place itself, are what the filter counts with, 21 of them: place, speed, attitude,
    accelerometer's and gyroscope's offsets, the receiver's slow error and how that drifts. A record is the mean over the step that follows its time.
    -> (p, m): place and attitude at every record of the motion sensor."""
    s, g = rec["sheet"], rec["gnss"]
    n, dt = len(rec["t"]), 1 / RATE
    na, ng = rec["shake"] * s["acc_noise"] * math.sqrt(RATE / 2) * 1.5, s["gyro_noise"] * math.sqrt(RATE / 2) * 1.5
    q = np.zeros(21)
    q[3:6], q[6:9], q[9:12], q[12:15] = (na * dt) ** 2, (ng * dt) ** 2, (2e-4 * G) ** 2 * dt, math.radians(3 / 3600) ** 2 * dt
    slow = np.array([g["slow"][0], g["slow"][0], g["slow"][1]])
    kg = math.exp(-dt / g["tau"])
    drift, kd = np.maximum(np.array([g["drift"][0], g["drift"][0], g["drift"][1]]), 1e-6), math.exp(-dt / DRIFT_TAU)
    q[15:18], q[18:21] = slow ** 2 * (1 - kg ** 2) if g["tau"] < 1e4 else 1e-12, drift ** 2 * (1 - kd ** 2)
    r = np.diag(np.array([g["white"][0], g["white"][0], g["white"][1]]) ** 2)
    # the start: the first fixes give place and speed; level to 5 degrees, heading to 3 (the autopilot's compass)
    k, z = rec["k"], rec["pg"]
    m = np.eye(3)
    fit = np.polyfit(rec["t"][k[:20]] - rec["t"][0], z[:20], 1)
    x = dict(p=fit[1] - ARM_GNSS, v=fit[0], m=m, ba=np.zeros(3), bg=np.zeros(3), w=np.zeros(3), u=np.zeros(3))
    P = np.diag(np.concatenate([np.full(3, 0.1 ** 2) + slow ** 2, np.full(3, 0.5 ** 2), np.radians([8.0, 8.0, 3.0]) ** 2, np.full(3, (3 * s["acc_bias"]) ** 2), np.full(3, (3 * s["gyro_bias"]) ** 2), slow ** 2, drift ** 2]))
    grav = np.array([0, 0, G])
    F = np.eye(21)
    store = []
    j = 0
    for i in range(n):
        before = (x, P)
        if j < len(k) and k[j] == i:
            arm = x["m"] @ ARM_GNSS
            H = np.zeros((3, 21))
            H[:, 0:3], H[:, 6:9], H[:, 15:18] = np.eye(3), -skew(arm), np.eye(3)
            S = H @ P @ H.T + r
            K = np.linalg.solve(S, H @ P).T
            d = K @ (z[j] - (x["p"] + arm + x["w"]))
            x = add(x, d)
            A = np.eye(21) - K @ H
            P = A @ P @ A.T + K @ r @ K.T
            j += 1
        # on to the next record
        w = (rec["gyro"][i] - x["bg"]) * dt
        f = x["m"] @ rot(w / 2) @ (rec["acc"][i] - x["ba"])
        F = np.eye(21)
        F[0:3, 3:6] = np.eye(3) * dt
        F[3:6, 6:9], F[3:6, 9:12] = -skew(f) * dt, -x["m"] * dt
        F[6:9, 12:15] = -x["m"] * dt
        F[15:18, 15:18], F[15:18, 18:21], F[18:21, 18:21] = np.eye(3) * kg, np.eye(3) * dt, np.eye(3) * kd
        store.append((before, (x, P), F))
        a = f - grav
        x = dict(p=x["p"] + x["v"] * dt + a * dt * dt / 2, v=x["v"] + a * dt, m=x["m"] @ rot(w), ba=x["ba"], bg=x["bg"], w=x["w"] * kg + x["u"] * dt, u=x["u"] * kd)
        P = F @ P @ F.T + np.diag(q)
    p, mm = np.zeros((n, 3)), np.zeros((n, 3, 3))
    xs = store[-1][1][0]
    p[-1], mm[-1] = xs["p"], xs["m"]
    for i in range(n - 2, -1, -1):
        (xb, Pb), (xa, Pa), F = store[i + 1][0], store[i][1], store[i][2]
        d = np.linalg.solve(Pb, F @ Pa).T @ less(xs, xb)
        xs = add(xa, d)
        p[i], mm[i] = xs["p"], xs["m"]
    return p, mm


def add(x, d):
    return dict(p=x["p"] + d[0:3], v=x["v"] + d[3:6], m=rot(d[6:9]) @ x["m"], ba=x["ba"] + d[9:12], bg=x["bg"] + d[12:15], w=x["w"] + d[15:18], u=x["u"] + d[18:21])


def less(a, b):
    """The error that carries b to a."""
    return np.concatenate([a["p"] - b["p"], a["v"] - b["v"], unrot(a["m"] @ b["m"].T), a["ba"] - b["ba"], a["bg"] - b["bg"], a["w"] - b["w"], a["u"] - b["u"]])


def spline(rec):
    """The track from the receiver alone: a smooth curve through its fixes, the attitude taken as level."""
    from scipy.interpolate import CubicSpline
    return CubicSpline(rec["t"][rec["k"]], rec["pg"] - ARM_GNSS, extrapolate=True)(rec["t"])


def eased(rec):
    """The receiver alone again, by a curve that passes near its fixes and not through each: as near as their scatter from one to the next allows."""
    from scipy.interpolate import make_smoothing_spline
    t, z = rec["t"][rec["k"]], rec["pg"] - ARM_GNSS
    w = rec["gnss"]["white"]
    out = []
    for q, s in enumerate((w[0], w[0], w[1])):
        lo, hi = -4.0, 8.0                              # the stiffness at which what is left over is as large as the scatter: halved in, on a log scale
        for _ in range(14):
            mid = (lo + hi) / 2
            rest = np.std(z[:, q] - make_smoothing_spline(t, z[:, q], lam=10 ** mid)(t))
            lo, hi = (mid, hi) if rest < s else (lo, mid)
        out.append(make_smoothing_spline(t, z[:, q], lam=10 ** lo)(rec["t"]))
    return np.stack(out, 1)


MIDDLE = np.array([0.0, R.Y0, 0.0])                      # the scene's middle


def apart(believed, true):
    """By how much the distance to the scene's middle is believed too large at each place of the flight: what turns the echoes' phase wrongly."""
    return np.linalg.norm(believed - MIDDLE, axis=1) - np.linalg.norm(true - MIDDLE, axis=1)


def matters(believed, true, t, length=R.AP, speed=R.V):
    """Of an error of place, what an image feels: in distance, over the pass, less its mean and its steady drift (which only move the picture): metres rms."""
    k = np.abs(t) <= length / speed / 2
    e = apart(believed[k], true[k])
    return float(np.std(e - np.polyval(np.polyfit(t[k], e, 1), t[k])))


def case(wind, gnss, seed, fault=None, **more):
    f = fly(wind, seed)
    rec = sense(f, seed, gnss=gnss, fault=fault, **more)
    true = at(f, ARM_RADAR)
    p, m = smooth(rec)
    both = p + m @ ARM_RADAR
    one, soft = spline(rec) + ARM_RADAR, eased(rec) + ARM_RADAR
    k = np.abs(rec["t"]) <= R.AP / R.V / 2
    tilt = [math.degrees(np.linalg.norm(unrot(a @ b.T)[:2])) for a, b in zip(m[k][::20], f["m"][k][::20])]
    return dict(both=matters(both, true, rec["t"]), one=matters(one, true, rec["t"]), eased=matters(soft, true, rec["t"]), off=float(np.sqrt(np.mean(np.sum((both - true)[k] ** 2, 1)))),
                stray=float(np.sqrt(np.mean((true[k][:, 1:] - np.array([0, R.H]) - ARM_RADAR[1:]) ** 2)) * math.sqrt(2)), tilt=float(np.sqrt(np.mean(np.square(tilt)))), flight=f, rec=rec, track=both, spline=one, true=true)


def short(a):
    """One case's numbers, for a worker."""
    wind, gnss, seed, fault, more = a
    c = case(wind, gnss, seed, fault, **more)
    return [c[k] for k in ("stray", "one", "eased", "both", "off")]


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    seeds = range(1, 9)
    with ProcessPoolExecutor(8) as pool:
        run = lambda rows: np.array(list(pool.map(short, [(w, g, s, f, m) for _, w, g, f, m in rows for s in seeds]))).reshape(len(rows), len(seeds), 5).mean(1)      # noqa: E731
        if argv[:1] == ["prove"]:
            rows = [("as it should be", 4.0, FIXED, None, {})] + [(what, 4.0, FIXED, f, {}) for f, what in (
                ("late", "the receiver's times 50 ms wrong"), ("arm", "the vector to its antenna forgotten"), ("sign", "the gyroscope's sign turned"), ("axes", "two axes of the accelerometer exchanged"))]
            q = run(rows)[:, 3:5] * 1e3
            found = (q > 1.5 * q[0]).any(1)             # an error that stays the same all along moves the picture and does not blur it: so both are asked
            for (what, *_), e, ok in zip(rows, q, found):
                print("%-44s blur %6.1f mm, place %6.0f mm   %s" % (what, *e, "" if what == rows[0][0] else "found" if ok else "NOT FOUND"))
            return int((~found[1:]).sum())
        rows = [("%.0f m/s of wind, %s" % (w, n), w, g, None, {}) for w in (1.0, 4.0, 7.0) for n, g in (("with a base", FIXED), ("no base", ALONE))]
        rows += [("4 m/s: the receiver wanders in 5 s, not 40", 4.0, dict(FIXED, tau=5.0), None, {}), ("       its errors three times as large", 4.0, dict(FIXED, white=(0.012, 0.024), slow=(0.024, 0.045)), None, {}),
                 ("       one fix a second", 4.0, dict(FIXED, rate=1.0), None, {}), ("       ten times the sheet's noise", 4.0, FIXED, None, dict(shake=10.0)),
                 ("       vector to its antenna 1 cm wrong", 4.0, FIXED, None, dict(arm_off=0.01)), ("       the pod swings at 2 Hz", 4.0, FIXED, None, dict(soft=2.0)),
                 ("       all five at once", 4.0, dict(FIXED, rate=1.0, white=(0.012, 0.024), slow=(0.024, 0.045), tau=5.0), None, dict(shake=10.0, arm_off=0.01, soft=2.0))]
        print("mm rms of the distance to the scene over the 8 s of a pass, mean and steady drift taken off (they move the picture and blur nothing); the mean of %d flights" % len(seeds))
        print("%-46s %10s %10s %10s %10s %10s" % ("", "strays", "through", "near the", "with the", "the place"))
        print("%-46s %10s %10s %10s %10s %10s" % ("", "from line", "each fix", "fixes", "sensor", "itself off"))
        got = run(rows)
        json.dump([dict(what=what.strip(), strays=q[0], through=q[1], near=q[2], sensor=q[3], place=q[4]) for (what, *_), q in zip(rows, got * 1e3)], open(os.path.join(HERE, "results", "flight.json"), "w"), indent=1)
        for (what, *_), q in zip(rows, got):
            print("%-46s %10.0f %10.1f %10.1f %10.2f %10.0f" % (what, *(1e3 * q)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
