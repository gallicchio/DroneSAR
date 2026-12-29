#!/usr/bin/env python3
"""RTKLIB's answer into the picture's axes, tried on made files: python3 processing/test_fixes.py (5 s)

A flight is made in metres round a place in the middle of the Atlantic: off the ground, a pass, a turn, the same line back with the nose still toward the scene, and down. It is written as
RTKLIB writes (GPS time or UTC, calendar or week and seconds, degrees or metres from the Earth's centre), beside a recording that holds only what the receiver would have said.
fixes.py must give the metres back. Then mistakes a person would make, each of which must stop it."""
import contextlib
import io
import math
import os
import struct
import sys
import tempfile

import numpy as np

import fixes as X
import reader as RD
from dronesar_rec import gnss

HOME = (45.0, -30.0, 61.0)                              # degrees and metres: no place of anybody's
LOOK = 350.0                                            # where the nose points
DAY = 2 * 86400                                         # the third day of a GPS week
T0 = 50000.0                                            # the UTC second of the day at which it begins
FS = 50e6


def flight():
    """(t, x, y, z) of the receiver's antenna at ten a second: seconds from the start; x to the right as the nose looks, y ahead of it, z over the ground."""
    dt, v, n = 0.1, [], lambda s: round(s / 0.1)
    for s, vx, vy, vz in ((15, 0, 0, 0), (30, 0, 0, 2.0), (8, 0, 1.0, 0), (55, 5.0, 0, 0), (6, 0, 1.5, 0), (55, -5.0, 0, 0), (30, 0, 0, -2.0), (10, 0, 0, 0)):
        v += [(vx, vy, vz)] * n(s)
    v = np.array(v, float)
    w = np.hanning(21) / np.hanning(21).sum()
    v = np.stack([np.convolve(v[:, k], w, "same") for k in range(3)], 1)       # no aircraft starts at once
    p = np.cumsum(v, 0) * dt + np.array([3.0, -2.0, X.STANDS])
    t = np.arange(len(p)) * dt
    return t, p + 0.03 * np.stack([np.sin(0.7 * t), np.cos(0.5 * t), np.sin(0.9 * t)], 1) * (p[:, 2:] > 5)


def on_earth(p):
    """Metres round HOME to points from the Earth's centre."""
    b = math.radians(LOOK)
    e = p[:, 0] * math.cos(b) + p[:, 1] * math.sin(b)
    n = -p[:, 0] * math.sin(b) + p[:, 1] * math.cos(b)
    la, lo = math.radians(HOME[0]), math.radians(HOME[1])
    east, north = np.array([-math.sin(lo), math.cos(lo), 0]), np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    up = np.cross(east, north)
    return X.ecef(*HOME) + e[:, None] * east + n[:, None] * north + p[:, 2:] * up


def write(path, t, c, clock="GPST", said=None, week=False, xyz=False, sep=" ", q=1):
    """As RTKLIB's solution.c does. said: the name of the clock in the header, if it is another than the file's."""
    s = T0 + t + (X.LEAP if clock == "GPST" else 0)
    la, lo, h = X.geodetic(c)
    with open(path, "w") as f:
        f.write("%% program   : made by test_fixes.py\n%% (lat/lon/height=WGS84/ellipsoidal,Q=1:fix,2:float,3:sbas,4:dgps,5:single,6:ppp,ns=# of satellites)\n%%  %-21s%s\n" % (
            said or clock, "      x-ecef(m)      y-ecef(m)      z-ecef(m)   Q  ns" if xyz else "  latitude(deg) longitude(deg)  height(m)   Q  ns   sdn(m)   sde(m)   sdu(m)  sdne(m)  sdeu(m)  sdun(m) age(s)  ratio"))
        for k in range(len(t)):
            when = "2445%s%.3f" % (sep, DAY + s[k]) if week else "2026/11/17%s%02d:%02d:%06.3f" % (" ", s[k] // 3600, s[k] // 60 % 60, s[k] % 60)
            v = "%14.4f%s%14.4f%s%14.4f" % (c[k, 0], sep, c[k, 1], sep, c[k, 2]) if xyz else "%14.9f%s%14.9f%s%10.4f" % (la[k], sep, lo[k], sep, h[k])
            f.write(sep.join([when, v, "%3d" % q, " 14", "  0.0050", "  0.0050", "  0.0100", "  0.0000", "  0.0000", "  0.0000", "  0.00", " 99.9"]) + "\n")


def ubx(c, n, body):
    m = bytes([c, n]) + struct.pack("<H", len(body)) + body
    a = b = 0
    for v in m:
        a = a + v & 255
        b = b + a & 255
    return b"\xb5\x62" + m + bytes([a, b])


def recording(t, c, leap=18, known=1, away=0.0):
    """What fixes.py asks of a recording: pulses, and the receiver's messages. Its plain positions are off by some metres, as they are."""
    r = RD.Recording.__new__(RD.Recording)
    r.trigger, r._said = np.zeros(0, np.int64), None
    r.pps, r.gnss = [], []
    slow = 3.0 * np.stack([np.sin(t / 40), np.cos(t / 55), 0 * t], 1)
    for k, sec in enumerate(range(1, int(t[-1]))):
        at = int(1000 + sec * FS)
        r.pps.append((at, k))
        i = int(round(sec / 0.1))
        la, lo, _ = X.geodetic(c[i] + slow[i] + [0, 0, away])
        u = T0 + sec
        body = "GNGGA,%02d%02d%02d.00,%02d%08.5f,%s,%03d%08.5f,%s,1,20,0.6,60.0,M,45.0,M,," % (u // 3600, u // 60 % 60, u % 60, abs(la) // 1, abs(la) % 1 * 60, "NS"[int(la < 0)], abs(lo) // 1, abs(lo) % 1 * 60, "EW"[int(lo < 0)])
        x = 0
        for ch in body.encode():
            x ^= ch
        r.gnss.append((at + int(0.1 * FS), ubx(2, 0x15, struct.pack("<dHbBBB2x", DAY + u + leap, 2445, leap, 0, known, 1)) + ("$%s*%02X\r\n" % (body, x)).encode()))
    r.pps = np.array(r.pps, np.int64)
    return r


def run(rec, *args):
    """fixes.py's main with this recording in the place of a file's. -> (what it printed, the error it stopped with or None)"""
    was, RD.Recording, out = RD.Recording, lambda *a, **k: rec, io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            X.main(list(args))
        return out.getvalue(), None
    except ValueError as e:
        return out.getvalue(), str(e)
    finally:
        RD.Recording = was


def main():
    bad = []

    def check(what, ok):
        print("%-4s %s" % ("ok" if ok else "FAIL", what))
        bad.extend([] if ok else [what])
    # the Earth: what is known of it without this code
    la = np.linspace(0, 90, 90001)
    q = np.linalg.norm(np.diff(X.ecef(la, 0 * la, 0 * la), axis=0), axis=1).sum()
    check("from the equator to the pole %.1f m, where geodesy says 10001965.7" % q, abs(q - 10001965.729) < 0.1)
    g = np.random.default_rng(1).uniform([-89, -180, -100], [89, 180, 9000], (2000, 3))
    back = np.stack(X.geodetic(X.ecef(*g.T)), 1)
    check("degrees to metres and back: %.1e degrees, %.1e m" % (np.abs(back - g)[:, :2].max(), np.abs(back - g)[:, 2].max()), np.abs(back - g)[:, :2].max() < 1e-11 and np.abs(back - g)[:, 2].max() < 1e-6)

    t, p = flight()
    c = on_earth(p)
    rec = recording(t, c)
    with tempfile.TemporaryDirectory() as d:
        pos, out = os.path.join(d, "a.pos"), os.path.join(d, "a.fixes")
        for what, how in (("GPS time, calendar, degrees", {}), ("UTC", dict(clock="UTC")), ("week and seconds", dict(week=True)), ("metres from the Earth's centre", dict(xyz=True)), ("commas between", dict(sep=",", week=True))):
            write(pos, t, c, **how)
            said, wrong = run(rec, pos, "x.rec", "look=355", "pass=1", out)
            if wrong:
                check("%s: %s" % (what, wrong), False)
                continue
            f = RD.load_track(out)
            i = np.rint((f[:, 0] - T0) / 0.1).astype(int)
            a, b = (f[:, 1:] - p[i])[[0, -1]]           # the axes are the pass's own: a turn of a hair and a shift from the made ones
            yaw = math.degrees(math.atan2((f[-1, 2] - f[0, 2]) - (p[i[-1], 1] - p[i[0], 1]), f[-1, 1] - f[0, 1]))
            m = p[i, :2] - p[i, :2].mean(0)
            w = f[:, 1:3] - f[:, 1:3].mean(0)
            r = math.atan2((m[:, 0] * w[:, 1] - m[:, 1] * w[:, 0]).sum(), (m * w).sum())                    # the best turn between the two
            w = w @ np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
            off = np.abs(w - m).max(), np.abs(f[:, 3] - p[i, 2]).max(), abs(math.degrees(r))
            check("%s: %d fixes, %.2f mm off over the ground, %.0f mm in height (the ground is guessed), axes turned by %.2f degrees" % (what, len(f), 1e3 * off[0], 1e3 * off[1], off[2]),
                  off[0] < 1e-3 and off[1] < 0.1 and off[2] < 0.5 and (np.abs(f[:, 0] - T0 - t[i]) < 1e-3).all() and "times agree" in said)
            check("   the whole pass and 20 s round it, x rising, y nearly nothing", f[-1, 0] - f[0, 0] > 88 and np.interp(T0 + 95, f[:, 0], f[:, 1]) > np.interp(T0 + 65, f[:, 0], f[:, 1]) + 140
                  and np.abs(f[(f[:, 0] > T0 + 58) & (f[:, 0] < T0 + 100), 2]).max() < 0.2)
        write(pos, t, c)
        said, _ = run(rec, pos, "x.rec", "look=350")
        got = [l for l in said.splitlines() if l.startswith("pass")]
        check("two passes found, to the east and back: %s" % "; ".join(l[8:60] for l in got), len(got) == 2)
        said, _ = run(rec, pos, "x.rec", "look=350", "pass=1", out)
        same = [w for w in [l for l in said.splitlines() if "same axes" in l][0].split() if w.split("=")[0] in ("origin", "bearing", "ground")]
        one = RD.load_track(out)
        run(rec, pos, "x.rec", "look=350", "pass=2", *same, out)
        two = RD.load_track(out)
        k = np.isin(np.round(two[:, 0], 3), np.round(one[:, 0], 3))
        j = np.isin(np.round(one[:, 0], 3), np.round(two[:, 0], 3))
        check("the pass back in the first one's axes: x falls, y %.1f m on; where the two files overlap they agree to %.2f mm" % (np.median(two[k.sum() + 100:-250, 2]), 1e3 * np.abs(two[k] - one[j]).max()),
              k.sum() > 100 and np.abs(two[k] - one[j]).max() < 1e-4 and two[-250, 1] < two[250, 1] - 100)

        # a stone on the ground, given in metres of the made flight, and found again on the map
        stone = np.array([[40.0, 300.0, 0.0]])
        here = X.geodetic(on_earth(stone))
        i = np.rint((one[:, 0] - T0) / 0.1).astype(int)
        shift = np.median(one[:, 1:3] - p[i, :2], 0)
        run(rec, pos, "x.rec", "look=350", "pass=1", out)
        b = open(out).read().split("\n")[1]
        la, lo = X.corners(b, [40.0 + shift[0]], [300.0 + shift[1]])[0]
        miss = X.level(X.ecef(la, lo, HOME[2]), *HOME)[:2] - X.level(X.ecef(here[0][0], here[1][0], HOME[2]), *HOME)[:2]
        check("a stone 300 m off lies on the map where it was put, to %.0f cm" % (100 * np.hypot(*miss)), np.hypot(*miss) < 0.3)
        np.savez(os.path.join(d, "i.npz"), img=np.ones((1, 3, 4), complex), x=np.arange(4.0), y=np.arange(3.0), names=np.array(["HH"]), across=300.0)
        run(rec, "map", os.path.join(d, "i.npz"), out, os.path.join(d, "i.kml"))
        k = open(os.path.join(d, "i.kml")).read()
        check("and Google Earth's file has four corners and its picture", k.count(",0") == 4 and os.path.exists(os.path.join(d, "i.png")))

        print("mistakes, each of which must stop it:")
        for what, how, args, r in (("GPS time under a header that says UTC", dict(said="UTC"), ("look=350",), rec), ("UTC under a header that says GPST", dict(clock="UTC", said="GPST"), ("look=350",), rec),
                                   ("the antennas said to look along the flight", {}, ("look=80", "pass=1", out), rec), ("another flight's solution", {}, ("look=350",), recording(t, c, away=400.0)),
                                   ("minutes and seconds of arc", dict(said="GPST  latitude(d'\")"), ("look=350",), rec)):
            write(pos, t, c, **how)
            _, wrong = run(r, pos, "x.rec", *args)
            check("%s: %s" % (what, wrong), wrong is not None)
        write(pos, t, c, q=5)
        said, wrong = run(recording(t, c, known=0), pos, "x.rec", "look=350")
        check("a poor solution, and a receiver that has not heard of the leap seconds: said, not hidden", wrong is None and "base=no" in said and "could not confirm" in said)
    print("test_fixes: all ok" if not bad else "test_fixes: %d FAILED" % len(bad))
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
