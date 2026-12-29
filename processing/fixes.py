#!/usr/bin/env python3
"""From RTKLIB's answer to the fixes that track.py asks for: the picture's axes, UTC seconds, one pass out of a flight.

    python3 processing/fixes.py SOLUTION.pos RECORDING look=350                          the straight passes in the flight, numbered (look: the compass bearing the antennas looked to)
    python3 processing/fixes.py SOLUTION.pos RECORDING look=350 pass=1 OUT.fixes         that pass, with the 20 s before and after it that the filter learns in
        [ground=METRES] [origin=LAT,LON] [bearing=DEGREES]      height of the scene over the ellipsoid; and the axes of an earlier pass, to lay two pictures on each other
    python3 processing/fixes.py map IMAGE.npz OUT.fixes OUT.kml                          the picture on a map: OUT.kml and OUT.png, for Google Earth

SOLUTION.pos is what RTKLIB's rnx2rtkp or RTKPOST writes (latitude, longitude, height in degrees and metres, or x, y, z from the Earth's centre). Three things are done to it:

1. The time. RTKLIB writes GPS time unless told otherwise, and a recording counts UTC: 18 s apart since 2017. At 5 m/s that is 90 m of track, and every later step would run
   without a complaint. The file's own header says which it is, the recording's raw data say how many leap seconds, and then the whole is held against the plain positions that
   the receiver itself wrote into the recording once a second or oftener, with their UTC times: more than a few metres apart, and this stops.
2. The axes. y points level to where the antennas looked, square to the pass; z is up from the ground; x is what is left: to the right as one faces the scene. The aircraft flies
   sideways (docs/MECHANICS.md), so x is the pod's own forward whichever way the pass was flown.
3. The pass. The stretches flown straight at a steady speed are found and listed; one is written out.

test_fixes.py tries it on made files. No real solution has gone through it."""
import math
import os
import re
import sys

import numpy as np

A, E2 = 6378137.0, 6.69437999014e-3                     # WGS 84
LEAP = 18                                               # s, GPS time ahead of UTC since 2017-01-01; IERS Bulletin C 72 (2026-07-06): none at the end of December 2026
MARGIN = 20.0                                           # s before and after a pass: track.py's filter learns the sensor's offsets there
STANDS = 0.5                                            # m, the receiver's antenna over the ground when the aircraft stands on it: an estimate
APART = 15.0                                            # m, how far the receiver's plain positions may lie from the solution, in the middle: they are good to some 2 to 5
QUALITY = {1: "fixed", 2: "float", 3: "SBAS", 4: "differential", 5: "single", 6: "PPP"}


def ecef(lat, lon, h):
    la, lo = np.radians(lat), np.radians(lon)
    n = A / np.sqrt(1 - E2 * np.sin(la) ** 2)
    return np.stack([(n + h) * np.cos(la) * np.cos(lo), (n + h) * np.cos(la) * np.sin(lo), (n * (1 - E2) + h) * np.sin(la)], -1)


def geodetic(p):
    """Latitude, longitude, height of points from the Earth's centre, by iteration."""
    r = np.hypot(p[..., 0], p[..., 1])
    la = np.arctan2(p[..., 2], r * (1 - E2))
    for _ in range(8):
        n = A / np.sqrt(1 - E2 * np.sin(la) ** 2)
        la = np.arctan2(p[..., 2] + E2 * n * np.sin(la), r)
    n = A / np.sqrt(1 - E2 * np.sin(la) ** 2)
    return np.degrees(la), np.degrees(np.arctan2(p[..., 1], p[..., 0])), r / np.cos(la) - n


def level(p, lat, lon, h):
    """East, north, up of points from the Earth's centre, seen from one place."""
    la, lo = math.radians(lat), math.radians(lon)
    e = np.array([-math.sin(lo), math.cos(lo), 0])
    n = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    u = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    return (p - ecef(lat, lon, h)) @ np.stack([e, n, u], 1)


def read(path):
    """-> (seconds of the day in the file's own time, the time's name, points from the Earth's centre, quality)"""
    clock, kind, t, p, q = None, None, [], [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        if line[:1] in "%#+":
            m = re.search(r"\b(GPST|UTC|JST)\b.*?(latitude\(deg\)|latitude\(d'\"\)|x-ecef\(m\)|e-baseline\(m\))", line)
            if m:
                clock, kind = m.groups()
            continue
        w = line.replace(",", " ").split()
        if len(w) < 7:
            continue
        if kind is None:
            raise ValueError("%s has no header line that names its time and columns: let RTKLIB write one (output header: on)" % path)
        if kind.startswith("e-") or "d'" in kind:
            raise ValueError("%s holds %s: ask RTKLIB for latitude and longitude in decimal degrees" % (path, kind))
        if "/" in w[0]:
            a, b, c = w[1].split(":")
            t.append(int(a) * 3600 + int(b) * 60 + float(c))
        else:
            t.append(float(w[1]) % 86400)
        v = [float(x) for x in w[2:5]]
        p.append(ecef(*(np.array(x) for x in v)) if kind.startswith("lat") else np.array(v))
        q.append(int(w[5]))
    if len(t) < 2:
        raise ValueError("%s holds no positions" % path)
    if clock == "JST":
        raise ValueError("%s is in Japanese time: ask RTKLIB for GPST or UTC" % path)
    t = np.unwrap(np.array(t), period=86400.0)          # over midnight
    if (np.diff(t) <= 0).any():
        raise ValueError("the times of %s do not rise" % path)
    return t, clock, np.array(p), np.array(q)


def leap(rec):
    """How far GPS time is ahead of UTC, as the receiver knew it; None if it had not yet heard."""
    from dronesar_rec import gnss
    f, _ = gnss.frames(b"".join(d for _, d in rec.gnss))
    said = [b[10] for c, n, b in f if (c, n) == (2, 0x15) and len(b) >= 16 and b[12] & 1]              # UBX-RXM-RAWX: leapS, and recStat's bit 0: it is known
    return max(set(said), key=said.count) if said else None


def plain(rec):
    """The receiver's own positions, with their UTC seconds: (n, 3) of seconds, latitude, longitude, out of its GGA sentences."""
    out = []
    for _, sec, s in rec.sentences():
        f = s.split("*")[0].split(",")
        if f[0][3:] == "GGA" and len(f) > 6 and f[2] and f[4] and f[6] not in ("", "0"):
            deg = [int(x[:x.index(".") - 2]) + float(x[x.index(".") - 2:]) / 60 for x in (f[2], f[4])]            # degrees, and minutes in two digits and a fraction
            out.append((sec, deg[0] * (-1 if f[3] == "S" else 1), deg[1] * (-1 if f[5] == "W" else 1)))
    return np.array(out).reshape(-1, 3)


def held_against(t, p, said):
    """The median distance over the ground, m, of the receiver's plain positions from the solution at the same time; and the shift in time that would bring them closest."""
    la, lo, h = geodetic(p[len(p) // 2])
    s = level(ecef(said[:, 1], said[:, 2], np.full(len(said), h)), la, lo, h)[:, :2]
    z = level(p, la, lo, h)[:, :2]

    def gap(shift):
        ts = said[:, 0] + shift
        ok = (ts >= t[0]) & (ts <= t[-1])
        if ok.sum() < 5:
            return np.inf
        return float(np.median(np.hypot(*(s[ok, k] - np.interp(ts[ok], t, z[:, k]) for k in (0, 1)))))
    shifts = np.arange(-40, 41)
    return gap(0), int(shifts[np.argmin([gap(v) for v in shifts])])


def times(t, clock, rec):
    """The solution's times as the recording's UTC seconds."""
    n = leap(rec)
    if clock == "GPST":
        t = t - (LEAP if n is None else n)
    middle = rec.seconds(np.array([rec.pps[0, 0], rec.pps[-1, 0]]))[0].mean()
    return t + 86400 * round((middle - t.mean()) / 86400), n


def passes(t, xy, slowest=2.0, shortest=6.0, bend=12.0):
    """Stretches flown straight at a steady speed: [(first, last), ...] of indices."""
    dt = np.median(np.diff(t))
    w = max(1, round(1.0 / dt))
    v = np.full((len(t), 2), 0.0)
    v[w:-w] = (xy[2 * w:] - xy[:-2 * w]) / (t[2 * w:] - t[:-2 * w])[:, None]                           # over 2 s
    speed, way = np.hypot(*v.T), np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    out, a = [], None
    for k in range(len(t) + 1):
        good = k < len(t) and speed[k] > slowest and (k == 0 or t[k] - t[k - 1] < 1.0)
        if good and a is not None:
            m = np.median(way[a:k + 1][:max(1, 5 * w)])
            good = abs(math.degrees(way[k] - m)) < bend and abs(speed[k] / np.median(speed[a:k + 1]) - 1) < 0.3
        if good and a is None:
            a = k
        elif not good and a is not None:
            if t[k - 1] - t[a] >= shortest:
                out.append((a, k - 1))
            a = k if k < len(t) and speed[k] > slowest else None
    return out


def axes(xy, a, b, look, bearing=None):
    """The unit vectors x and y (east, north) of a pass: y square to the line flown, on the side the antennas looked to. bearing: of y, taken from an earlier pass."""
    if bearing is None:
        d = np.linalg.svd(xy[a:b + 1] - xy[a:b + 1].mean(0), full_matrices=False)[2][0]
        y = np.array([-d[1], d[0]])
        to = np.array([math.sin(math.radians(look)), math.cos(math.radians(look))])
        if abs(y @ to) < math.cos(math.radians(40)):
            raise ValueError("the antennas looked to %g degrees and the pass ran along %.0f: they should be nearly square" % (look, math.degrees(math.atan2(d[0], d[1])) % 180))
        y = y * np.sign(y @ to)
    else:
        y = np.array([math.sin(math.radians(bearing)), math.cos(math.radians(bearing))])
    return np.array([y[1], -y[0]]), y


def corners(axes_line, x, y):
    """Where points of the picture's ground (x along, y across, metres) lie: [(latitude, longitude), ...]. axes_line: the remark that a fixes file carries."""
    m = re.search(r"origin=([-\d.]+),([-\d.]+) bearing=([-\d.]+) ground=([-\d.]+)", axes_line)
    if not m:
        raise ValueError("no axes in it: the fixes must be fixes.py's own")
    la, lo, b, h = (float(v) for v in m.groups())
    s, c = math.sin(math.radians(b)), math.cos(math.radians(b))
    e, n = np.asarray(x) * c + np.asarray(y) * s, -np.asarray(x) * s + np.asarray(y) * c
    a, o = math.radians(la), math.radians(lo)
    p = ecef(la, lo, h) + e[:, None] * [-math.sin(o), math.cos(o), 0] + n[:, None] * [-math.sin(a) * math.cos(o), -math.sin(a) * math.sin(o), math.cos(a)]
    return list(zip(*(v.tolist() for v in geodetic(p)[:2])))


def on_map(image, fixes, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z = np.load(image)
    x, y = z["x"], z["y"] + float(z["across"])
    line = "".join(l for l in open(fixes) if l.startswith("#"))
    c = corners(line, [x[0], x[-1], x[-1], x[0]], [y[0], y[0], y[-1], y[-1]])                           # against the clock from the lower left, as the format wants them
    db = 20 * np.log10(np.maximum(np.abs(z["img"][0]), 1e-30))
    top = np.percentile(db, 99.9)
    png = os.path.splitext(out)[0] + ".png"
    plt.imsave(png, db, vmin=top - 50, vmax=top, cmap="gray", origin="lower")
    with open(out, "w") as f:
        f.write("""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">
<GroundOverlay><name>%s</name><Icon><href>%s</href></Icon>
<gx:LatLonQuad><coordinates>%s</coordinates></gx:LatLonQuad></GroundOverlay></kml>
""" % (z["names"][0], os.path.basename(png), " ".join("%.9f,%.9f,0" % (lo, la) for la, lo in c)))
    print("%s with %s: from the near left corner round, %s" % (out, os.path.basename(png), "; ".join("%.7f %.7f" % v for v in c)))
    return 0


def main(argv):
    if argv[:1] == ["map"] and len(argv) == 4:
        return on_map(*argv[1:])
    opt = dict(a.split("=", 1) for a in argv if "=" in a and not os.path.exists(a))
    words = [a for a in argv if "=" not in a or os.path.exists(a)]
    if len(words) not in (2, 3) or "look" not in opt or (len(words) == 3) != ("pass" in opt):
        print(__doc__)
        return 2
    import reader as RD
    rec = RD.Recording(words[1], log_only=True)
    if len(rec.pps) < 2:
        raise ValueError("the recording has no pulses of the receiver: its seconds have no name")
    t, clock, p, q = read(words[0])
    t, n = times(t, clock, rec)
    print("%d positions, %.0f s, in %s%s" % (len(t), t[-1] - t[0], clock, "" if clock == "UTC" else ": %d s taken off%s" % (
        LEAP if n is None else n, "" if n is not None else ", which the recording could not confirm")))
    print("   " + ", ".join("%.0f %% %s" % (100 * np.mean(q == k), QUALITY.get(k, "of quality %d" % k)) for k in np.unique(q)) + (
        "" if np.mean(q == 1) > 0.95 else ". Only fixed ones are good to a centimetre: with many others give track.py base=no"))
    said = plain(rec)
    if len(said) >= 5:
        gap, shift = held_against(t, p, said)
        if not gap < APART:
            raise ValueError("the solution lies %.0f m from the receiver's own positions at the same times%s" % (
                gap, "; %+d s would bring them together: is the file's time what its header says?" % shift if shift else ": is it this flight's?"))
        print("   %.1f m from the receiver's own plain positions, in the middle: the times agree" % gap)
    else:
        print("   NOT HELD against the receiver's own positions: the recording has none. Look at the times yourself")
    la, lo, h = geodetic(p)
    ground = float(opt["ground"]) if "ground" in opt else float(np.percentile(h, 1)) - STANDS
    print("   the ground is taken to lie at %.2f m over the ellipsoid%s" % (ground, "" if "ground" in opt else ": half a metre under the lowest position. If the recording began in the air, give ground="))
    z = level(p, la[0], lo[0], ground)
    found = passes(t, z[:, :2])
    for k, (a, b) in enumerate(found, 1):
        d = z[b, :2] - z[a, :2]
        print("pass %d: UTC seconds %.1f to %.1f, %.0f m toward %.0f degrees at %.1f m/s, %.0f m over the ground" % (
            k, t[a], t[b], np.hypot(*d), math.degrees(math.atan2(*d)) % 360, np.hypot(*d) / (t[b] - t[a]), z[a:b + 1, 2].mean()))
    if not found:
        raise ValueError("no stretch of six seconds flown straight at a steady speed")
    if len(words) == 2:
        return 0
    a, b = found[int(opt["pass"]) - 1]
    if "origin" in opt:
        o = tuple(float(v) for v in opt["origin"].split(","))
    else:
        o = geodetic(p[a:b + 1].mean(0))[:2]
    z = level(p, *o, ground)
    x, y = axes(z[:, :2], a, b, float(opt["look"]), float(opt["bearing"]) if "bearing" in opt else None)
    if "ground" not in opt and z[a:b + 1, 2].mean() < 10:
        raise ValueError("the pass would run %.0f m over the ground: the recording seems to begin in the air, so give ground=" % z[a:b + 1, 2].mean())
    keep = (t >= t[a] - MARGIN) & (t <= t[b] + MARGIN)
    if t[a] - t[0] < MARGIN - 1 or t[-1] - t[b] < MARGIN - 1:
        print("   less than 20 s before or after the pass: the filter knows its sensor less well")
    where = "origin=%.10f,%.10f bearing=%.7f ground=%.4f" % (*o, math.degrees(math.atan2(*y)) % 360, ground)
    with open(words[2], "w") as f:
        f.write("# The receiver's antenna: seconds of the UTC day, x, y, z (m). From %s, pass %s\n# axes: %s\n" % (os.path.basename(words[0]), opt["pass"], where))
        for row in np.column_stack([t, z[:, :2] @ x, z[:, :2] @ y, z[:, 2]])[keep]:
            f.write("%.4f %.5f %.5f %.5f\n" % tuple(row))
    print("%s: %d fixes. The same axes for another pass: %s\nnext:\n    python3 processing/track.py %s %s OUT.track\n    python3 processing/focus.py %s OUT.track IMAGE.npz selfcal clean between=%.1f,%.1f png" % (
        words[2], keep.sum(), where, words[1], words[2], words[1], t[a], t[b]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as e:
        sys.exit("fixes.py stops: %s" % e)
