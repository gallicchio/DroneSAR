#!/usr/bin/env python3
"""Is the ground in this recording? A picture of the echoes by distance and time, and four lines of what is in it, before anybody packs up the aircraft.

    python3 processing/quicklook.py RECORDING [OUT.png] [height=110] [reach=600] [columns=300]        RECORDING.png if no name is given; needs no track, no RTKLIB, no base station
    python3 processing/quicklook.py test                                                              the made flight and three spoiled ones (processing/build/flown.rec, from flown.py)

height     how high it flew over the ground, m: no echo of the ground can come from nearer than that, and one that does is something else
reach      how far the picture goes, m
columns    how many moments of the recording are looked at, 32 sweeps in a row at each. A flight of nine minutes is 14 GB and this reads half a gigabyte of it

The picture is NOT the radar image: nothing is added up along the track. A reflector is a faint line that bends (nearest when the drone is square to it), the ground a grey band
that begins at the height flown or beyond, where the beam reaches it. Everything is in decibels over the receiver's own noise as computed (chain.py): what a receiver without echoes shows is 0 dB.
Within 17 m the chain's high-passes leave nothing to measure: how much leaks from panel to panel is the network analyzer's to say, not this picture's.

How the noise is told from ground that fills every distance: by the Doppler shift. At 5 m/s no echo from the ground is shifted by more than 193 Hz (that is straight ahead), and the sweeps come 909 times a second, or
455 for each antenna in turn: what stands at the edge of that band is noise. Above 11 m/s, or 5.8 with H and V in turn, the edge is no longer free and the noise reads too high."""
import math
import os
import re
import sys

import numpy as np

import chain as CH
import reader as RD
from chain import stream

import radar as R                                       # noqa: E402

SWEEPS = 32                                             # in a row for one column
PAD = 2
BIN = CH.C / (2 * R.BW * PAD)                           # m
NEAR = 17.0                                             # m: 30 kHz, reader.compress's f_min
CLEAR = 60.0                                            # m: nearer than this the leakage's own noise is seen, and nothing is judged
SEEN = 3.0                                              # dB over the noise: an echo is there


def some(p, a, sweeps):
    """The packets of so many sweeps in a row from packet a on, log and all."""
    return p[a:a + int(sweeps * 21 * 1.06) + 42]


def own_noise(r):
    """W in the bins of reader.compress's echoes at the distances r: the receiver's own noise, and the digitizer's, which weighs more where the high-passes take the echoes down."""
    k0, k1, _ = RD.usable()
    w = np.hanning(k1 - k0 + 1)[:k1 - k0]
    f = np.maximum(CH.beat(r), 30e3)
    late = CH.E_DRIVER ** 2 + (CH.ADC_NOISE ** 2 + 1 / 12) * CH.LSB ** 2 / (CH.FS / 2)              # V^2/Hz at the converter, of I alone
    return (CH.KT * 10 ** (CH.NF_RX / 10) + late / np.abs(CH.A_MIX * CH.h_if(f) * CH.h_digitizer(f)) ** 2) * CH.FS_OUT * (w ** 2).sum() / w.sum() ** 2


def split(e):
    """Echoes e[sweep, distance] of one burst -> their mean power by distance, and that of the noise alone, from the edge of the Doppler band."""
    w = np.hanning(len(e) + 2)[1:-1, None]
    s = np.abs(np.fft.fft(e * w, axis=0)) ** 2 / (w ** 2).sum()
    return (np.abs(e) ** 2).mean(0), s[np.abs(np.fft.fftfreq(len(e))) >= 0.43].mean(0)


def look(path, reach=600.0, columns=300):
    """-> dict: t (s from the recording's start), r (m), db[channel][distance, moment], share of the sweeps that went out, clipped, angle (deg ahead of square), speed (m/s)."""
    raw = np.memmap(path, dtype=np.uint8, mode="r")
    d = np.dtype(stream.HEAD + [("iq", "<i2", (stream.WORDS, 4))])
    p = np.frombuffer(raw[:len(raw) // stream.SIZE * stream.SIZE], d)
    if not len(p) or p["magic"][0] != 0x31525344:
        raise ValueError("this is no recording: it does not begin with DSR1")
    per = len(some(p, 0, SWEEPS))
    starts = np.unique(np.linspace(0, max(len(p) - per, 0), min(columns, max(len(p) // per, 1))).astype(int))
    out, quiet, when, sent, clipped, n = {}, {}, [], 0, 0, 0
    for j, a in enumerate(starts):
        num, trig, x, flags = stream.sweeps(some(p, a, SWEEPS), 21)
        when.append(float(p["t"][a]))
        if not len(num):
            continue
        ok, pol = stream.sent(flags), flags[:, 0] >> 6 & 3
        n, sent, clipped = n + len(ok), sent + int(ok.sum()), clipped + int((flags[:, 1:-1] >> stream.FLAGS["over"] & 1).any(1).sum())
        for q in np.unique(pol[ok]):
            name = RD.POL.get(int(q), "?")
            rx = "HV".find(name)
            for r in ((rx,) if rx >= 0 else (0, 1)):    # what each antenna hears of itself; of the dummy load, both receivers
                if (ok & (pol == q)).sum() < 8:
                    continue
                e = RD.compress(x[ok & (pol == q)][..., r], pad=PAD, r_max=reach)
                own = own_noise(np.arange(e.shape[1]) * BIN)
                key = "HV"[r] + name if rx >= 0 else "HV"[r] + " with the %s" % name
                out.setdefault(key, np.full((e.shape[1], len(starts)), np.nan))[:, j], edge = (v / own for v in split(e))
                quiet.setdefault(key, []).append(edge)
    t = (np.array(when) - when[0]) / CH.FS
    got = dict(t=t, r=np.arange(next(iter(out.values())).shape[0]) * BIN if out else np.zeros(0), power=out, quiet={k: np.mean(v, 0) for k, v in quiet.items()}, sent=sent / max(n, 1), clipped=clipped / max(n, 1), sweeps=n, seconds=float(p["t"][-1] - p["t"][0]) / CH.FS)
    got["angle"], got["speed"] = ahead(p, reach)
    return got


def ahead(p, reach):
    """From two and a half seconds in the recording's middle: how far ahead of square to the flight the echoes come from, degrees, by their Doppler shift and the receiver's own speed. None where that cannot be said."""
    s = p[max(len(p) // 2 - 27000, 0):][:54000]
    speed = [float(m) * 0.514444 for m in re.findall(rb"\$G[NP]RMC,[^,]*,A,[^,]*,[NS],[^,]*,[EW],([0-9.]+),", b"".join(c for n, _, c in stream.records(s[s["type"] == stream.LOG]) if n == "gnss"))]
    num, trig, x, flags = stream.sweeps(s[:21 * 1100], 21)
    if not len(num) or not speed or np.median(speed) < 1:
        return None, float(np.median(speed)) if speed else None
    v, ok, pol = float(np.median(speed)), stream.sent(flags), flags[:, 0] >> 6 & 3
    q = next((c for c in (1, 2) if (ok & (pol == c)).sum() > 200), None)
    if q is None:
        return None, v
    k = np.flatnonzero(ok & (pol == q))
    k = k[:len(k) // 2 * 2]
    e = RD.compress(x[k][..., q - 1], pad=PAD, r_max=reach)[:, int(NEAR / BIN) + 1:]
    period = np.median(np.diff(trig[k].astype(np.int64))) / CH.FS
    s = np.abs(np.fft.fft(e * np.hanning(len(e))[:, None], axis=0)) ** 2
    f = np.fft.fftfreq(len(e), period)
    good = np.abs(f) < 2 * v / R.LAM
    if good.all():
        return None, v
    s = s.sum(1) - np.median(s[~good].sum(1)) if (~good).sum() > 8 else s.sum(1) - s.sum(1).min()
    s = np.where(good, np.maximum(s, 0), 0)
    if s.sum() <= 0:
        return None, v
    return -math.degrees(math.asin(np.clip((s * f).sum() / s.sum() * R.LAM / (2 * v), -1, 1))), v          # an echo from ahead comes nearer: its phase, +4 pi R / lambda, falls


def says(g, height=110.0):
    """The lines a person reads in the field. -> (lines, is the ground there?)"""
    o = ["%d sweeps looked at out of %.0f s: %.1f %% went out, %.1f %% drove a converter over its range" % (g["sweeps"], g["seconds"], 100 * g["sent"], 100 * g["clipped"])]
    if not g["power"]:
        return o + ["NOTHING WAS SENT: no sweep had the amplifier on. The log of fly says why (LOCK? too warm? the attenuator's limit?)"], False
    ground = False
    for name, p in g["power"].items():
        mean = np.nanmean(p, 1)
        far = g["r"] > CLEAR
        floor = 10 * math.log10(np.median(g["quiet"][name][far]))
        m = np.convolve(mean, np.ones(9) / 9, "same")   # 2.5 m: a single bin is no ground
        db = 10 * np.log10(np.maximum(m, 1e-9)) - max(floor, 0)
        on = np.flatnonzero(far & (db > SEEN))
        line = "%s: the noise is %.1f dB over the receiver's own" % (name, floor)
        if len(on):
            k = on[np.argmax(db[on])]
            line += "; echoes from %.0f to %.0f m, strongest at %.0f m, %.0f dB up" % (g["r"][on[0]], g["r"][on[-1]], g["r"][k], db[k])
            ground |= len(on) * BIN > 10 and g["r"][k] > 0.9 * height
            if g["r"][on[0]] < 0.9 * height:
                line += ". SOMETHING IS NEARER THAN THE GROUND (%.0f m flown)" % height
        else:
            line += "; NO ECHO stands out"
        o.append(line)
    if g["angle"] is not None:
        o.append("by their Doppler shift the echoes come from %.0f degrees %s of square to the flight, at %.1f m/s" % (abs(g["angle"]), "ahead" if g["angle"] >= 0 else "behind", g["speed"]))
    o.append("the ground is there" if ground else "THE GROUND IS NOT THERE: docs/FIRST_FLIGHT.md, \"If there is no picture\"")
    return o, ground


def draw(g, out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(g["power"])
    fig, ax = plt.subplots(n, 2, figsize=(12.8, 1.2 + 3.6 * n), width_ratios=(4, 1), sharey=True, squeeze=False, layout="constrained")
    for (name, p), (a, b) in zip(g["power"].items(), ax):
        db = 10 * np.log10(np.maximum(p, 1e-3))
        far = g["r"] > CLEAR
        a.set_facecolor("#dfe6ee")                      # nothing was sent then
        for part in np.split(np.arange(len(g["t"])), np.flatnonzero(np.diff(g["t"]) > 4 * np.median(np.diff(g["t"]))) + 1 if len(g["t"]) > 2 else []):
            if len(part) > 1:
                m = a.pcolormesh(g["t"][part], g["r"], db[:, part], cmap="gray", vmin=0, vmax=max(20.0, float(np.nanpercentile(db[far], 99.8))), shading="nearest", rasterized=True)
        a.set(ylabel="distance, m", title=name, xlabel="seconds from the recording's start")
        fig.colorbar(m, ax=a, label="dB over the receiver's own noise")
        b.plot(10 * np.log10(np.maximum(np.nanmean(p, 1), 1e-3)), g["r"], lw=1, color="#1f5fa8")
        b.axvline(0, color="0.6", lw=0.8)
        b.set(xlabel="mean, dB", xlim=(-3, None))
        a.axhspan(0, NEAR, color="0.35")
        a.set(xlim=(0, max(g["seconds"], 1e-3)), ylim=(0, g["r"][-1]))
    fig.suptitle(title)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def test():
    """The made flight, pieces of it, and what must not pass for ground. The files are written to processing/build and taken away again."""
    import tempfile
    src = os.path.join(CH.BUILD, "flown.rec")
    if not os.path.exists(src):
        raise SystemExit("processing/flown.py makes %s: run it first" % src)
    p = np.frombuffer(np.memmap(src, dtype=np.uint8, mode="r"), np.dtype(stream.HEAD + [("iq", "<i2", (stream.WORDS, 4))]))
    first = int(np.flatnonzero(p["type"] != stream.LOG)[0])
    last = int(np.flatnonzero(p["type"] != stream.LOG)[-1])
    bad = []

    def need(ok, what):
        print(("ok    " if ok else "WRONG ") + what)
        if not ok:
            bad.append(what)

    def tried(part, spoil=None):
        q = np.array(part)
        if spoil:
            spoil(q)
        with tempfile.NamedTemporaryFile(dir=CH.BUILD, suffix=".rec") as f:
            q.tofile(f)
            f.flush()
            g = look(f.name, columns=40)
        lines, good = says(g)
        return g, " | ".join(lines), good

    size = 40000                                        # 2 s of sweeps
    mid = (first + last) // 2
    g, text, good = tried(p[mid:mid + size])
    need(good and set(g["power"]) == {"HH", "VV"} and "NEARER" not in text, "the flight's middle: the ground is there")
    noise = [10 * math.log10(np.median(v[g["r"] > CLEAR])) for v in g["quiet"].values()]
    need(all(abs(v) < 1 for v in noise), "its noise is the computed one: %s dB over" % ", ".join("%.1f" % v for v in noise))
    m = np.nanmean(g["power"]["HH"], 1)
    k = np.flatnonzero((m > 2) & (g["r"] > CLEAR))
    need(255 < g["r"][k[0]] < 275 and 330 < g["r"][k[-1]] < 350, "the farm's strip begins at %.0f m and ends at %.0f" % (g["r"][k[0]], g["r"][k[-1]]))
    early, late = tried(p[first:first + size])[0]["angle"], tried(p[last - size:last + 1])[0]["angle"]
    need(early > late + 3, "the farm lies ahead when the pass begins and behind when it ends: %.1f and %.1f degrees" % (early, late))

    def off(q):
        q["flags"] &= ~np.uint16(1)
    need("NOTHING WAS SENT" in tried(p[mid:mid + size], off)[1], "an amplifier that never came on is told")

    def deaf(q):                                        # an antenna lead that is open: the receiver's own noise and nothing else, shaped by the chain as echoes are. White noise would not do: it stands out below 100 m
        n = q["iq"].shape[1]
        f = CH.F_NCO + np.fft.fftfreq(n, 1 / CH.FS_OUT)
        k0, k1, _ = RD.usable()
        w = np.hanning(k1 - k0 + 1)[:k1 - k0]
        shape = np.abs(CH.counts(f)) * np.sqrt(own_noise(f / CH.beat(1.0)) / ((w ** 2).sum() / w.sum() ** 2))
        rng = np.random.default_rng(1)
        for c in (0, 2):
            z = np.fft.ifft(np.fft.fft(rng.normal(size=(len(q), n)) + 1j * rng.normal(size=(len(q), n)), axis=1) * shape, axis=1) / math.sqrt(2)
            q["iq"][:, :, c], q["iq"][:, :, c + 1] = np.rint(z.real), np.rint(z.imag)
    _, text, good = tried(p[mid:mid + size], deaf)
    need(not good and text.count("NO ECHO") == 2, "noise alone is not taken for ground")

    def swapped(q):
        q["iq"][:] = q["iq"][..., [1, 0, 3, 2]]
    need(not tried(p[mid:mid + size], swapped)[2], "I and Q exchanged: no ground, though the echoes are in the file")

    # ground that fills every distance, as real ground does: no distance is quiet, and the noise must still be found
    rng = np.random.default_rng(2)
    for period, name in ((1100e-6, "one antenna"), (2200e-6, "H and V in turn")):
        n, bins, at = 32 if period < 2e-3 else 16, 400, 60
        got = []
        for _ in range(20):
            side = np.arcsin(rng.uniform(-1, 1, (at, bins)))
            pattern = np.maximum(np.cos(side), 0) ** 28 + 10 ** -2.8                                  # two-way, 37 degrees wide between its half powers one way, 28 dB down at the sides
            amp = np.sqrt(pattern / 2) * (rng.normal(size=(at, bins)) + 1j * rng.normal(size=(at, bins)))
            turn = np.exp(-4j * np.pi * 5.0 * period / R.LAM * np.arange(n)[:, None, None] * np.sin(side)[None])
            e = (amp[None] * turn).sum(1)
            e *= math.sqrt(300 / (np.abs(e) ** 2).mean())                                               # 25 dB over the noise, everywhere
            e = e + (rng.normal(size=e.shape) + 1j * rng.normal(size=e.shape)) / math.sqrt(2)
            got.append(split(e))
        mean, edge = (10 * math.log10(np.mean([v[i] for v in got])) for i in (0, 1))
        need(mean > 24 and abs(edge) < 3, "ground at every distance, %s: %.1f dB up, and the noise is read %.1f dB off" % (name, mean, edge))

    with tempfile.NamedTemporaryFile(dir=CH.BUILD, suffix=".rec") as f:
        f.write(bytes(stream.SIZE * 3))
        f.flush()
        try:
            look(f.name)
            need(False, "a file that is no recording is refused")
        except ValueError:
            need(True, "a file that is no recording is refused")
    print("quicklook: %s" % ("all ok" if not bad else "%d WRONG" % len(bad)))
    return len(bad)


def main(argv):
    if argv == ["test"]:
        return test()
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    words = [a for a in argv if "=" not in a]
    if not 1 <= len(words) <= 2:
        print(__doc__)
        return 2
    g = look(words[0], float(opt.get("reach", 600)), int(opt.get("columns", 300)))
    lines, good = says(g, float(opt.get("height", 110)))
    print("\n".join(lines))
    if g["power"]:
        out = words[1] if len(words) > 1 else words[0] + ".png"
        draw(g, out, "%s: echoes by distance, not yet an image" % os.path.basename(words[0]))
        print(out)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
