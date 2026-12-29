#!/usr/bin/env python3
"""The farm through the chain as designed, in eight cases, each focused from its recording and held against the tutorial's ideal image, in numbers.
SIMULATED from data sheets' typical values: nothing is measured.

    python3 processing/compare.py              all eight (25 min on 6 threads; what is made is kept in processing/build, so a second run only measures)
    python3 processing/compare.py 300 20 57    one case: distance of the farm's middle in m, dBm at the jack, dB between the panels (57: as computed for each pair of jacks)
    python3 processing/compare.py table        the table from what is there -> processing/results/cases.json, cases.md

For each case two recordings are made with the same random numbers: the farm, and the same radar with nothing in front of it. The second one's image is the
image's noise: everything the chain adds, and nothing else.
"""
import json
import math
import os
import sys
import time

import numpy as np

import chain as CH
import focus as FO
import reader as RD
import twin as TW

import radar as R                                       # noqa: E402

RESULTS = os.path.join(CH.HERE, "results")
CASES = [(r0, p, iso) for r0 in (300.0, 1000.0) for p in (20.0, 24.0) for iso in (57.0, 45.0)]
NAMES = ("HH", "VV", "HV")
CORNER = (7.0, 13.0)                                    # the corner reflector that is looked at (tutorial/radar.py's CORNERS)
GRASS = ((-44.5, -37.0), (-5.0, 33.0))                  # plain grass beside the barn: x and y, m
SHADOW = ((-31.0, -15.0), (15.5, 23.5))                 # behind the barn, where nothing is lit
MW = {20.0: "100 mW", 24.0: "250 mW"}                  # what the plan calls the two powers (24 dBm is 251 mW)
QUIET_STEP = 0.5                                        # m, the grid of the noise-only image


def case_of(r0, p, iso, **kw):
    return TW.Case(r0, p, None if iso == 57 else iso, **kw)


def fine():
    """A fine grid about the corner reflector, to find its peak: 2 cm, 1.2 m each way."""
    u = np.arange(-1.2, 1.2001, 0.02)
    X, Y = np.meshgrid(CORNER[0] + u, CORNER[1] + u)
    return u, np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1)


def ideal_images(r0, seed=1):
    """The tutorial's own way from samples to image, on this farm's echoes: R.profiles and R.focus, the whole sweep, no chain. Without noise, and with the tutorial's
    noise (a noise figure of 4.6 dB). At 1 km the tutorial's 0.8 MS/s folds the tones over: its transform is laid out again and again, which is what folding means."""
    path = os.path.join(CH.BUILD, "ideal_img_%d.npz" % r0)
    if os.path.exists(path):
        d = np.load(path)
        return {k: d[k] for k in d}
    e = TW.ideal(r0)
    x, y, Q = R.grid()
    u, F = fine()
    rng = np.random.default_rng(seed)
    out = dict(x=x, y=y, u=u)
    for name, noise in (("clean", 0.0), ("noisy", math.sqrt(R.NOISE / 2))):
        img = TW.tutorial_image(e, np.concatenate([Q, F]), r0, noise, rng)[:3]
        out[name] = img[:, :len(Q)].reshape(3, len(y), len(x)).astype(np.complex64)
        out[name + "_cut"] = img[:, len(Q):].reshape(3, len(u), len(u)).astype(np.complex64)
    np.savez(path, **out)
    return out


def stamp(case):
    """What a kept image depends on that its file's name does not say: a change of the panels' isolation or of the leak's delay makes it old."""
    return json.dumps(dict(isolation={"%s%s" % k: v for k, v in sorted(case.isolation.items())}, leak=CH.TAU_LEAK, lead=CH.LEAD_LOSS, offset=CH.ADC_OFFSET), sort_keys=True)


def twin_images(r0, p, iso, keep=False, tell=print, **kw):
    """Both recordings of a case, focused. -> dict with img (as NAMES), cut (about the corner), quiet (HH, VV on a coarse grid), and what the converters saw."""
    case = case_of(r0, p, iso, **kw)
    path = os.path.join(CH.BUILD, case.name + ".img.npz")
    if os.path.exists(path):
        d = np.load(path, allow_pickle=True)
        if "stamp" in d and str(d["stamp"]) == stamp(case):
            return {k: d[k] for k in d}
        tell("   %s was made with other numbers: made again" % case.name)
    t = time.time()
    x, y, Q = R.grid()
    u, F = fine()
    xq, yq, QQ = R.grid(QUIET_STEP, QUIET_STEP)
    out = dict(x=x, y=y, u=u, xq=xq, yq=yq, stamp=stamp(case))
    for part, echoes in (("farm", True), ("quiet", False)):
        c = case_of(r0, p, iso, echoes=echoes, **kw)
        rec_path, res = TW.make(c)
        rec = RD.Recording(rec_path)
        track = RD.load_track(rec_path + ".track")
        across = TW.scene_y(r0)
        if echoes:
            img, _ = FO.image(rec, track, np.concatenate([Q, F]), NAMES, across)
            out["img"] = img[:, :len(Q)].reshape(3, len(y), len(x)).astype(np.complex64)
            out["cut"] = img[:, len(Q):].reshape(3, len(u), len(u)).astype(np.complex64)
        else:
            img, _ = FO.image(rec, track, np.concatenate([QQ, F]), NAMES, across)
            out["quiet"] = img[:, :len(QQ)].reshape(3, len(yq), len(xq)).astype(np.complex64)
            out["quiet_cut"] = img[:, len(QQ):].reshape(3, len(u), len(u)).astype(np.complex64)
        k0, k1, _ = RD.usable()
        used = res["iq"][:, k0:k1].astype(np.float64)
        out[part + "_top"] = res["top"].max(0)                                        # the converters' largest numbers in the whole period, by receiver
        out[part + "_rms"] = np.sqrt((used ** 2).reshape(len(used), -1, 2, 2).mean((0, 1, 3)))     # rms of the recording's numbers in the used part, by receiver
        out[part + "_over"] = res["over"].sum((0, 2))                                 # converter samples over range, by packet of the sweep
        out[part + "_over_sweeps"] = np.array([int(rec.over.sum()), int(rec.over_in.sum())])
        out[part + "_cut16"] = res["cut"].sum()
        if not keep and not (echoes and (r0, p, iso) == CASES[0]):
            os.remove(rec_path)
            os.remove(rec_path + ".track")
    out["bits"] = levels(case_of(r0, p, iso, **kw))
    np.savez(path, **out)
    tell("%s: %.0f s" % (case.name, time.time() - t))
    return out


def levels(case, n=24):
    """What each part of the signal is at the converters, in their steps, from a few sweeps taken apart: (2 receivers, [echo peak, echo rms, leakage peak in the used
    part, leakage peak anywhere, noise rms])."""
    g = TW.prepare(case, TW.ideal(case.r0, case.length))
    lo, hi = int(25e-6 * CH.FS), int(995e-6 * CH.FS)
    o = np.zeros((2, 5))
    sweeps = np.linspace(0, 2 * len(g["e"]["xh"]) - 1, n).astype(int)
    for s in sweeps:
        rng = np.random.default_rng([case.seed, s])
        e, l, z = (TW.analog(g, s, rng, (part,)) for part in ("echo", "leak", "noise"))
        for r in (0, 1):
            both = lambda v: np.concatenate([v.real, v.imag])                        # noqa: E731
            o[r, 0] = max(o[r, 0], np.abs(both(e[r])).max())
            o[r, 1] += np.mean(both(e[r][lo:hi]) ** 2) / n
            if s % 2 == 1:                                                           # the leak is strongest when V sends
                o[r, 2] = max(o[r, 2], np.abs(both(l[r][lo:hi])).max())
                o[r, 3] = max(o[r, 3], np.abs(both(l[r])).max())
            o[r, 4] += np.mean(both(z[r][lo:hi] - z[r][lo:hi].mean()) ** 2) / n
    o[:, 1], o[:, 4] = np.sqrt(o[:, 1]), np.sqrt(o[:, 4])
    return o


def floor_parts(case, ch):
    """The noise in the image by where it comes from, each as a density at the antenna jack, W/Hz, at the farm's own beat frequency."""
    sent, rx = ch[1], "HV".index(ch[0])
    f = CH.beat(case.r0)
    g = abs(CH.A_MIX * CH.h_if(f) * CH.h_digitizer(f))                               # volts at the converter for a root-watt
    leak = 1e-3 * 10 ** (case.leak_dbm(sent, rx) / 10)
    return {"the receiver's own noise": CH.KT * 10 ** (CH.NF_RX / 10) + (CH.E_AMP / CH.A_MIX) ** 2,
            "the demodulator beside the leakage": CH.KT * (10 ** (case.nf(sent, rx) / 10) - 10 ** (CH.NF_RX / 10)),
            "the synthesizer's noise on the leakage": leak * float(CH.leak_noise(f, case.tau)),
            "the digitizer's driver": (CH.E_DRIVER / g) ** 2,
            "the converter": 2 * (CH.ADC_NOISE ** 2 + 1 / 12) / CH.FS * (CH.LSB / g) ** 2}


def measure(r0, p, iso):
    """One case's numbers, powers in dB. The reference for all of them is the grass in the ideal image of the farm at 300 m without noise, in HH."""
    ref = ideal_images(300.0)
    idl = ideal_images(r0)
    tw = twin_images(r0, p, iso)
    case = case_of(r0, p, iso)
    x, y = idl["x"], idl["y"]
    box = lambda b, xs, ys: np.ix_((ys >= b[1][0]) & (ys <= b[1][1]), (xs >= b[0][0]) & (xs <= b[0][1]))       # noqa: E731
    pw = lambda a: float(np.mean(np.abs(a) ** 2))                                    # noqa: E731
    db = lambda v: 10 * math.log10(max(v, 1e-300))                                   # noqa: E731
    zero = pw(ref["clean"][0][box(GRASS, x, y)])
    k0, k1, _ = RD.usable()
    n = len(TW.ideal(r0)["xh"])
    t_used = (k1 - k0) * CH.THIN / CH.FS
    out = dict(case=dict(distance=r0, dbm=p, isolation=iso, name=case.name), zero_dbm=db(zero) + 30, channels={})
    for i, ch in enumerate(NAMES):
        gain = FO.GAIN[ch[0]] * FO.GAIN[ch[1]]
        parts = floor_parts(case, ch)
        total = sum(parts.values())
        d = {}
        for who, img, cut in (("ideal", idl["clean"][i], idl["clean_cut"][i]), ("tutorial", idl["noisy"][i], idl["noisy_cut"][i]), ("twin", tw["img"][i], tw["cut"][i])):
            j = np.unravel_index(np.argmax(np.abs(idl["clean_cut"][i])), cut.shape)   # where the ideal image has the reflector
            d[who] = dict(corner=db(np.abs(cut).max() ** 2 / zero), grass=db(pw(img[box(GRASS, x, y)]) / zero), shadow=db(pw(img[box(SHADOW, x, y)]) / zero),
                          corner_dbm=db(np.abs(cut).max() ** 2 * gain) + 30)
            if who == "twin":
                jj = np.unravel_index(np.argmax(np.abs(cut)), cut.shape)
                d[who]["corner_phase_deg"] = float(np.degrees(np.angle(cut[j] / idl["clean_cut"][i][j])))
                d[who]["corner_moved_mm"] = [float(1e3 * (tw["u"][jj[1]] - idl["u"][j[1]])), float(1e3 * (tw["u"][jj[0]] - idl["u"][j[0]]))]
                d[who]["correlation"] = float(np.corrcoef(np.abs(img).ravel(), np.abs(idl["clean"][i]).ravel())[0, 1])
        d["twin"]["floor"] = db(pw(tw["quiet"][i]) / zero)
        d["twin"]["floor_predicted"] = db(total * 1.5 * 1.5 / (t_used * n) / gain / zero)
        d["twin"]["shadow_of_noise"] = db(pw(tw["quiet"][i][box(SHADOW, tw["xq"], tw["yq"])]) / zero)
        d["twin"]["floor_peak_over_mean"] = db(float(np.abs(tw["quiet"][i]).max() ** 2) / pw(tw["quiet"][i]))    # plain noise over 25,000 points: about 10 dB. More would be a streak
        d["tutorial"]["floor"] = db(R.NOISE * R.T / R.N * 1.5 * 1.5 / (R.T * n) / gain / zero)
        d["floor_parts_db"] = {k: db(v / total) for k, v in parts.items()}
        d["noise_figure_all"] = db(total / CH.KT)
        d["leak_dbm"] = case.leak_dbm(ch[1], "HV".index(ch[0]))
        out["channels"][ch] = d
    b = tw["bits"]
    full = 2 ** (CH.ADC_BITS - 1)
    f1 = CH.PLAN.slope * case.tau
    out["sweeps"] = 2 * n
    out["converter"] = dict(
        leak_dbm_v_sends=[case.leak_dbm("V", 0), case.leak_dbm("V", 1)],
        leak_steady_steps=[float(math.sqrt(1e-3 * 10 ** (case.leak_dbm("V", rx) / 10)) * abs(CH.A_MIX * CH.h_if(f1) * CH.h_digitizer(f1)) / CH.LSB) for rx in (0, 1)],
        largest=[float(v) for v in tw["farm_top"]], under_full_db=[float(20 * math.log10(full / v)) for v in tw["farm_top"]],
        over_range_samples=int(tw["farm_over"].sum()), over_range_by_packet=[int(v) for v in tw["farm_over"]], sweeps_over=[int(v) for v in tw["farm_over_sweeps"]],
        cut_to_16_bits=int(tw["farm_cut16"]),
        echo_peak_steps=[float(v) for v in b[:, 0]], echo_rms_steps=[float(v) for v in b[:, 1]], echo_bits=[float(math.log2(max(v, 1e-9)) + 1) for v in b[:, 0]],
        leak_peak_steps_in_sweep=[float(v) for v in b[:, 2]], leak_peak_steps_anywhere=[float(v) for v in b[:, 3]], noise_rms_steps=[float(v) for v in b[:, 4]])
    return out


def table(rows):
    """Two tables for the page: what the image shows, and what the converters saw."""
    iso = lambda c, ch: ("as computed, %.0f dB" % CH.ISOLATION[(ch[1], ch[0])]) if c["isolation"] == 57 else "45 dB"       # noqa: E731
    o = ["Powers in dB over the grass of the ideal image at 300 m (HH, no noise), which is %.1f dBm at the jack for a point that fills one cell. Ideal: the tutorial's own "
         "arithmetic on the same echoes, no noise. Twin: read back from the modelled circuit's recording. The noise is the image of the same radar with nothing in front of it." % rows[0]["zero_dbm"],
         "", "| farm at | at the jack | between the panels | channel | corner reflector: ideal, twin | grass: ideal, twin | barn's shadow: ideal, twin | image's noise: the tutorial's, the twin's "
         "(foretold from the chain's numbers) | grass over noise | noise figure, all in | what the noise is made of |", "|" + "---|" * 11]
    for r in rows:
        c = r["case"]
        for ch in ("HH", "VV"):
            d = r["channels"][ch]
            top = sorted(d["floor_parts_db"].items(), key=lambda kv: -kv[1])
            o.append("| %d m | %s | %s | %s | %.1f, %.1f | %.1f, %.1f | %.1f, %.1f | %.1f, %.1f (%.1f) | %.1f dB | %.1f dB | %s |" % (
                c["distance"], MW[c["dbm"]], iso(c, ch), ch, d["ideal"]["corner"], d["twin"]["corner"], d["ideal"]["grass"], d["twin"]["grass"], d["ideal"]["shadow"], d["twin"]["shadow"],
                d["tutorial"]["floor"], d["twin"]["floor"], d["twin"]["floor_predicted"], d["twin"]["grass"] - d["twin"]["floor"], d["noise_figure_all"],
                "; ".join("%s %.0f %%" % (k, 100 * 10 ** (v / 10)) for k, v in top[:3] if v > -20)))
    o += ["", "## What the converters saw", "", "H receiver, V receiver. A converter's range is -8192 to 8191 steps. \"During a sweep\" is from 25 us after the trigger to 5 us before the sweep's end.",
          "", "| farm at | at the jack | between the panels | leakage at the jack while V sends, dBm | the leakage during a sweep, steps | the largest number in a whole period, steps | samples over range "
          "in a sweep, and where | the echoes' peak during a sweep, steps (bits with the sign) | noise, steps rms |", "|" + "---|" * 9]
    for r in rows:
        c, cv = r["case"], r["converter"]
        where = [k for k, v in enumerate(cv["over_range_by_packet"]) if v]
        o.append("| %d m | %s | %s | %.1f, %.1f | %.1f, %.1f | %d, %d | %s | %.1f (%.1f), %.1f (%.1f) | %.1f, %.1f |" % (
            c["distance"], MW[c["dbm"]], "as computed" if c["isolation"] == 57 else "45 dB", cv["leak_dbm_v_sends"][0], cv["leak_dbm_v_sends"][1],
            cv["leak_steady_steps"][0], cv["leak_steady_steps"][1], cv["largest"][0], cv["largest"][1],
            "none" if not where else "**%.0f, all in packet %s of 0 to 20** (the attenuator shuts 1003 us after the trigger, the amplifier goes off at 1006); none between" % (cv["over_range_samples"] / r["sweeps"], ", ".join(str(k) for k in where)),
            cv["echo_peak_steps"][0], cv["echo_bits"][0], cv["echo_peak_steps"][1], cv["echo_bits"][1], cv["noise_rms_steps"][0], cv["noise_rms_steps"][1]))
    return "\n".join(o)


def short(rows):
    """One line a case, for a page."""
    o = ["| farm at | at the jack | between the panels | corner reflector against the ideal image | grass over the image's noise: HH, VV | noise figure with everything in: HH, VV | "
         "the leakage's share of the noise, VV | a converter over its range |", "|" + "---|" * 8]
    for r in rows:
        c, cv = r["case"], r["converter"]
        h, v = r["channels"]["HH"], r["channels"]["VV"]
        share = sum(10 ** (v["floor_parts_db"][k] / 10) for k in ("the demodulator beside the leakage", "the synthesizer's noise on the leakage"))
        o.append("| %d m | %s | %s | %+.1f dB | %.1f, %.1f dB | %.1f, %.1f dB | %.0f %% | %s |" % (
            c["distance"], MW[c["dbm"]], "as computed: %.0f dB (HH), %.0f dB (VV)" % (CH.ISOLATION[("H", "H")], CH.ISOLATION[("V", "V")]) if c["isolation"] == 57 else "45 dB", h["twin"]["corner"] - h["ideal"]["corner"],
            h["twin"]["grass"] - h["twin"]["floor"], v["twin"]["grass"] - v["twin"]["floor"], h["noise_figure_all"], v["noise_figure_all"], 100 * share,
            "after every sweep, not within one" if cv["over_range_samples"] else "never"))
    return "\n".join(o)


def main(argv):
    os.makedirs(RESULTS, exist_ok=True)
    if argv and argv[0] != "table":
        r0, p, iso = (float(v) for v in argv[:3])
        r = measure(r0, p, iso)
        print(json.dumps(r, indent=1))
        return 0
    rows = [measure(*c) for c in CASES]
    json.dump(rows, open(os.path.join(RESULTS, "cases.json"), "w"), indent=1)
    t = "## In short\n\n" + short(rows) + "\n\n## What the image shows\n\n" + table(rows)
    open(os.path.join(RESULTS, "cases.md"), "w").write("# The farm through the modelled chain, eight ways\n\nSIMULATED by `python3 processing/compare.py`. Nothing is measured.\n\n" + t + "\n")
    print(t)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
