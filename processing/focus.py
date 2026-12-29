#!/usr/bin/env python3
"""A recording and a track into an image: stage 4b of PLAN.md.

    python3 processing/focus.py RECORDING TRACK IMAGE.npz [across=279.106] [half=45,35] [step=0.25] [channels=HH,VV,HV] [sweep=plan|registers] [fill=1] [profiles=FILE.npz] [raw] [png] [clean] [selfcal] [between=SEC,SEC]

RECORDING   what firmware/dronesar_rec/record.py wrote
TRACK       where the antennas were: lines of "seconds of the UTC day, x, y, z" in metres, x along the flight, y across it toward the scene, z up (reader.load_track)
IMAGE.npz   img[channel, y, x] complex, in root-watts at the antenna jack with the antennas' gains taken off (as tutorial/radar.py's `image`), x, y (from `across`), names, across
            On a map: fixes.py map
across      how far across the track the picture's middle lies, m (the tutorial's farm: 279.106); half: half its size along and across; step: its grid
sweep       plan: 5655 to 5920 MHz in 1 ms, the round numbers; registers: what the synthesizer's registers make, 264.943 MHz in 1 ms
fill        how many sweeps in a row, lost with a packet, are put back from their neighbours (1; 0: none)
profiles    also write every sweep's echoes by distance with its place, for another back-projection (torchbp): for each channel NAME, NAME_prof[sweep, bin] (bin i is the
            distance i * bin_m; an echo's phase is +4 pi f_c R / c, counted at f_c in the sweep's middle; root-watts at the jack, the antennas' gains left in),
            NAME_pos[sweep] (x, y, z) and NAME_t[sweep] (s of the UTC day). 160 MB for the farm. sim/torchbp_check.py says what torchbp wants otherwise (the
            conjugate, and the phase counted at the sweep's first frequency). The sign and the spacing were tried by summing at a reflector; torchbp itself was NOT
between     two seconds of the UTC day: only the sweeps between them are taken from the recording. A place 300 m off is seen for 8 s; a long flight does not fit into memory
raw         the chain's gain and phase are left in: the image is in the recording's own numbers
clean       other people's transmitters are taken out first (interference.py): steady tones and bursts, Wi-Fi's above all. Some minutes for each channel, and nothing changes where nobody was there
selfcal     autofocus (selfcal.py): the first channel's own echoes say how far each sweep is out of step, and all channels are mended by that. It takes out what a track
            from the receiver and the motion sensor (track.py) leaves over, and finds nothing where nothing is wrong
png         also IMAGE.png, HH in grey, 50 dB from its 99.9th percentile down

The steps: reader.Recording takes the packets apart (with the recorder's own code), names each sweep's polarization and time; the track gives each sweep a place;
reader.compress turns each sweep into echoes by distance; tutorial/radar.py's `focus` adds them up for every point of the ground. Without `selfcal` nothing is
fitted, and an image is as sharp as its track is good (README.md, step 6).
"""
import math
import os
import sys
import time

import numpy as np

import chain as CH
import reader as RD

import radar as R                                       # noqa: E402

GAIN = {"H": R.GH, "V": R.GV}


def image(rec, track, Q, channels=("HH", "VV", "HV"), across=R.Y0, ramp=CH.PLAN, response=CH.counts, pad=9, window=True, t0=None, t1=None, phase=True, tell=None, fill=1, keep=None,
          selfcal=None):
    """The complex image at the points Q (n, 3: along, across counted from `across`, up) for each channel, named as the tutorial names them: first who listens,
    then who sent. -> (len(channels), n), root-watts at the jack over the two antennas' gain. Also the places used, by channel. fill: how many missing sweeps in
    a row are put back from their neighbours (reader.mend); 0 leaves every gap. keep: a dict that is given each channel's (profiles, places, times): what any other
    back-projection would start from (mended, with selfcal; then keep["selfcal"] is (times, phases)). selfcal: the grid's (x, y), and the first channel's echoes mend the phases of all."""
    out, places, found = [], {}, None
    r_max = math.sqrt((np.abs(Q[:, 0]).max() + np.abs(track[:, 1]).max()) ** 2 + (across + Q[:, 1].max() - track[:, 2].min()) ** 2 + (track[:, 3].max() - Q[:, 2].min()) ** 2) + 5.0
    for ch in channels:
        k, x = rec.select(ch[1], "HV".index(ch[0]))
        if not len(k):
            raise ValueError("no sweep was sent in %s" % ch[1])
        prof, trig, mended = RD.mend(RD.compress(x, ramp, pad, r_max, response, t0, t1), rec.number[k], rec.trigger[k].astype(np.float64), fill)
        t, by = rec.seconds(trig + RD.middle(ramp) * CH.FS)                 # the place that counts is the one at the sweep's middle
        pos = RD.place(track, t)
        ys = pos[:, 1] + (R.Y0 - across)
        if selfcal is not None:
            import selfcal as SC
            if found is None:                                               # one path, one error: found once, and handed to the sweeps between by their times
                found = t, SC.find(prof.astype(complex), np.stack([pos[:, 0], ys, pos[:, 2]], 1), *selfcal, Q, pad=pad)[0]
                if keep is not None:
                    keep["selfcal"] = found
                if tell:
                    tell("selfcal: %s's echoes were out of step by %.2f mm" % (ch, np.std(found[1]) * R.LAM / (4 * math.pi) * 1e3))
            prof = prof * np.exp(-1j * np.interp(t, *found))[:, None].astype(np.complex64)
        o = R.focus(prof[None], pos[:, 0], Q, ys=ys, zs=pos[:, 2], window=window, pad=pad, phase=phase)[0]
        out.append(o / math.sqrt(GAIN[ch[0]] * GAIN[ch[1]]))
        places[ch] = pos
        if keep is not None:
            keep[ch] = (prof, pos, t)
        if tell:
            tell("%s: %d sweeps%s, %.2f m of track, time by %s" % (ch, len(k), " and %d put back from their neighbours" % mended if mended else "", pos[-1, 0] - pos[0, 0], by))
    return np.array(out), places


def main(argv):
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    flags = [a for a in argv if "=" not in a]
    words = [a for a in flags if a not in ("raw", "png", "clean", "selfcal")]
    if len(words) != 3:
        print(__doc__)
        return 2
    t = time.time()
    rec = RD.Recording(words[0], tuple(float(v) for v in opt["between"].split(",")) if "between" in opt else None)
    print("\n".join(rec.tell()))
    track = RD.load_track(words[1])
    half = tuple(float(v) for v in opt.get("half", "45,35").split(","))
    x, y, Q = R.grid(float(opt.get("step", 0.25)), float(opt.get("step", 0.25)), half=half)
    names = opt.get("channels", "HH,VV,HV").split(",")
    ramp = {"plan": CH.PLAN, "registers": CH.REGISTERS}[opt.get("sweep", "plan")]
    if "clean" in flags:
        import interference
        interference.clean(rec, tell=print, only=[(ch[1], "HV".index(ch[0])) for ch in names])
    keep = {} if "profiles" in opt else None
    img, _ = image(rec, track, Q, names, float(opt.get("across", R.Y0)), ramp, None if "raw" in flags else CH.counts, tell=print, fill=int(opt.get("fill", 1)), keep=keep,
                   selfcal=(x, y) if "selfcal" in flags else None)
    if keep is not None:
        out = dict(bin_m=CH.C / (2 * R.BW * 9), f_c=R.FC, names=np.array(names), across=float(opt.get("across", R.Y0)))
        if "selfcal" in keep:
            out["selfcal_t"], out["selfcal_phase"] = keep.pop("selfcal")
        for ch, (prof, pos, when) in keep.items():
            out[ch + "_prof"], out[ch + "_pos"], out[ch + "_t"] = prof.astype(np.complex64), pos, when
        np.savez(opt["profiles"], **out)
        print("%s: %s, %d sweeps of %d distances each" % (opt["profiles"], ", ".join(names), *keep[names[0]][0].shape))
    img = img.reshape(len(names), len(y), len(x))
    np.savez(words[2], img=img.astype(np.complex64), x=x, y=y, names=np.array(names), sweep=ramp.name, across=float(opt.get("across", R.Y0)))
    print("%s: %s, %d by %d points, %.0f s" % (words[2], ", ".join(names), len(x), len(y), time.time() - t))
    if "png" in flags:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        p = 20 * np.log10(np.abs(img[0]) + 1e-30)
        top = np.percentile(p, 99.9)
        plt.imsave(os.path.splitext(words[2])[0] + ".png", p, vmin=top - 50, vmax=top, cmap="gray", origin="lower")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
