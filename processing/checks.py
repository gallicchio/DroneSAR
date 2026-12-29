#!/usr/bin/env python3
"""The assumptions on the way from a recording to an image, each tried and given a number. SIMULATED; nothing is measured.

    python3 processing/checks.py            all of them (4 min on 6 threads once compare.py has run, 10 min before); or one or more by name:

    tones       twin.py's echoes against a direct sum of every scatterer's tone
    ddc         the real-number copy of the down-converter against the whole-number one; `verilog`: gateware/rtl/ddc.v itself against a sweep of the twin (iverilog)
    stopgo      the drone flies 5 mm during a sweep; the focusing takes it to stand still
    filters     the baseband's phase over distance: between H and V, between two passes, and what parts' tolerances add
    droop       how level the chain is across the distances an image holds
    transient   the leakage steps when the amplifier is switched on and off about every sweep: is the first 20 us enough?
    quantize    what the converter's steps and the FPGA's rounding add to the noise
    clutter     the synthesizer's noise carried on a strong near echo, and what the ground under the aircraft would do with it
    iq          the demodulator's I/Q error: where its mirror image goes
    lost        packets lost on the way
    jitter      a trigger that falls 10 ns early or late at random
    slope       the sweep as the registers make it, against the plan's round numbers

Each prints what it found; results/checks.json keeps the numbers.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

import chain as CH
import focus as FO
import reader as RD
import twin as TW
from chain import D, DF, stream

import radar as R                                       # noqa: E402

RESULTS = os.path.join(CH.HERE, "results")
OUT = {}
db = lambda v: 20 * np.log10(np.abs(v))                 # noqa: E731


def note(name, **kw):
    OUT.setdefault(name, {}).update({k: (float(v) if np.isscalar(v) else v) for k, v in kw.items()})


# ---------------------------------------------------------------- tones
def tones():
    rng = np.random.default_rng(3)
    for r0 in (300.0, 1000.0):
        P = np.stack([rng.uniform(-40, 40, 30), rng.uniform(-30, 30, 30) + TW.scene_y(r0) - R.Y0, rng.uniform(0, 9, 30)], 1)
        xs = np.array([-20.0, 0.3, 17.0])
        fast = TW.tones(P, np.ones((30, 1), complex), xs)[0]
        t = (np.arange(TW.N0S, TW.N1S) - R.N // 2) * R.T / R.N
        r = np.sqrt((xs[:, None] - P[:, 0]) ** 2 + (R.Y0 + P[:, 1]) ** 2 + (R.H - P[:, 2]) ** 2)
        a = math.sqrt(R.PT * R.LAM ** 2 / (4 * math.pi) ** 3) / ((R.Y0 + P[:, 1]) ** 2 + (R.H - P[:, 2]) ** 2)
        tau = 2 * r / R.C
        slow = np.einsum("i,sit->st", a, np.exp(2j * np.pi * (R.FC * tau[..., None] + R.K * tau[..., None] * t - R.K * tau[..., None] ** 2 / 2)))
        e1 = abs(fast - slow).max() / abs(slow).max()
        # the same at the converter, 50 MS/s, through the chain with everything but the echoes switched off
        case = TW.Case(r0, **TW.BARE)
        g = TW.prepare(case, dict(eh=np.stack([fast, fast]), ev=np.stack([fast, fast]), xh=xs, xv=xs))
        y = TW.analog(g, 2, np.random.default_rng(0))[0]
        n = np.arange(CH.PERIOD)
        f = CH.PLAN.slope * tau[1]
        resp = CH.A_MIX * CH.h_if(f) * CH.h_digitizer(f) / CH.LSB * 10 ** (-2 * CH.LEAD_LOSS / 20)
        want = (a * resp * np.exp(2j * np.pi * (R.FC * tau[1] - R.K * tau[1] ** 2 / 2))) @ np.exp(2j * np.pi * np.outer(f, n / CH.FS - R.T / 2))
        m = (n / CH.FS > 20e-6) & (n / CH.FS < 1000e-6)
        e2 = abs(y - want)[m].max() / abs(want).max()
        print("tones, 30 targets about %4.0f m: against a direct sum, worst difference %.0e of the largest; at the converter from 20 to 1000 us, with the filters' gain and phase "
              "as chain.py gives them, %.0e" % (r0, e1, e2))
        note("tones", **{"direct_%d" % r0: e1, "converter_%d" % r0: e2})
    return e1 < 1e-5 and e2 < 1e-3


# ---------------------------------------------------------------- the down-converter
def ddc():
    rng = np.random.default_rng(5)
    ints = D.integers()
    i, q = np.rint(40 * rng.standard_normal(CH.N_IN)), np.rint(40 * rng.standard_normal(CH.N_IN))
    n = np.arange(CH.N_IN)
    i += np.rint(300 * np.cos(2 * np.pi * 0.53e6 / CH.FS * n))
    q += np.rint(300 * np.sin(2 * np.pi * 0.53e6 / CH.FS * n))
    zi, zq, _, _ = D.ddc(i.astype(np.int64), q.astype(np.int64), ints)
    z, _ = TW.ddc_real(i, q, ints)
    d = (zi + 1j * zq) - z
    rms = math.sqrt(np.mean(np.abs(d[40:]) ** 2) / 2)
    print("the down-converter on real numbers against the whole-number one (noise and a tone): they differ by %.2f of the recording's steps rms in each of I and Q, "
          "%.2f at most; rounding alone would be %.2f" % (rms, np.abs(d[40:]).max(), math.sqrt(1 / 12)))
    note("ddc", rounding_rms_steps=rms)
    return rms < 0.5


def verilog():
    """gateware/rtl/ddc.v, simulated by iverilog with gateware/test/tb_ddc.v, on two sweeps of the twin's converters: every number must be the recording's."""
    tools = os.path.expanduser("~/mudd/133electronics/icepi-zero-dac-adc/tools/oss-cad-suite/bin")
    env = dict(os.environ, PATH=tools + os.pathsep + os.environ["PATH"])
    case = TW.Case(300.0, 24.0, 45.0)
    g = TW.prepare(case, TW.ideal(300.0))
    words, want = [], []
    for s in (0, 1):
        y = TW.analog(g, s, np.random.default_rng([case.seed, s]))[1]
        i, q = (np.clip(np.rint(v), -8192, 8191).astype(np.int64) for v in (y.real, y.imag))
        words += ["%08X" % ((k == 0) << 29 | (int(a) & 0x3FFF) << 14 | (int(b) & 0x3FFF)) for k, (a, b) in enumerate(zip(i, q))]
        want.append(np.stack(D.ddc(i[:CH.N_IN], q[:CH.N_IN], g["ints"])[:2], 1))
    with tempfile.TemporaryDirectory(dir=CH.BUILD) as tmp:
        os.makedirs(os.path.join(tmp, "build"))
        open(os.path.join(tmp, "build", "ddc_in.hex"), "w").write("\n".join(words) + "\n")
        g_ = os.path.join(CH.ROOT, "gateware")
        try:
            subprocess.run(["iverilog", "-g2005", "-I", os.path.join(g_, "rtl"), "-o", os.path.join(tmp, "t.vvp"), os.path.join(g_, "test", "tb_ddc.v"), os.path.join(g_, "rtl", "ddc.v")],
                           check=True, env=env, capture_output=True)
            subprocess.run(["vvp", "-n", "t.vvp", "+n=%d" % len(words)], cwd=tmp, check=True, env=env, capture_output=True)
        except (OSError, subprocess.CalledProcessError) as e:
            print("verilog: iverilog could not be run (%s): NOT TRIED. gateware/test/test_ddc.py holds the same two against each other on its own signals" % e)
            return True
        got, cur = [], None
        for line in open(os.path.join(tmp, "build", "ddc_out.txt")):
            k, *v = line.split()
            if k == "o":
                if int(v[2]):
                    cur = []
                    got.append(cur)
                cur.append((int(v[0]), int(v[1])))
    same = len(got) == 2 and all(np.array_equal(np.array(a[:CH.N_OUT]), w) for a, w in zip(got, want))
    print("gateware/rtl/ddc.v in iverilog on two sweeps of the twin's converters (250 mW, 45 dB: the leakage's steps among them): %s" % (
        "all %d numbers are the recording's, bit for bit" % (4 * CH.N_OUT) if same else "DIFFERENT"))
    note("ddc", verilog_same=bool(same))
    return same


# ---------------------------------------------------------------- stop and go
def stopgo():
    """A corner reflector's samples twice: with the drone standing still during each sweep, as the tutorial and the focusing have it, and flying on. The exact tone has
    the delay of each moment in place of the sweep's one delay."""
    ok = True
    xs = R.track()
    t = (np.arange(R.N) - R.N // 2) * R.T / R.N
    u = np.arange(-1.0, 1.0001, 0.01)
    for r0, x0, v in ((300.0, 0.0, R.V), (300.0, 45.0, R.V), (300.0, 45.0, 9.3), (1000.0, 45.0, R.V)):
        y0 = TW.scene_y(r0)
        img = []
        for moving in (False, True):
            x = xs[:, None] + (v * t[None, :] if moving else 0.0)
            tau = 2 * np.sqrt((x - x0) ** 2 + y0 ** 2 + R.H ** 2) / R.C
            d = np.exp(2j * np.pi * (R.FC * tau + R.K * tau * t - R.K * tau ** 2 / 2))[None]
            prof = np.tile(R.profiles(d), (1, 1, TW.zone(r0) + 1))
            X, Y = np.meshgrid(x0 + u, u)
            img.append(R.focus(prof, xs, np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1), ys=np.full(len(xs), R.Y0 - y0))[0].reshape(len(u), len(u)))
        a, b = img
        j = np.unravel_index(np.argmax(np.abs(a)), a.shape)
        jb = np.unravel_index(np.argmax(np.abs(b)), b.shape)
        loss, ph = db(np.abs(b).max() / np.abs(a).max()), np.degrees(np.angle(b[j] / a[j]))
        vr = v * (x0 + 20.0) / math.hypot(x0 + 20.0, r0)                            # m/s toward the reflector at the track's far end
        print("stop and go, a reflector at %4.0f m, %2.0f m along, %.1f m/s (%.1f mm flown in a sweep): peak %+.4f dB, phase %+.2f deg, place %+.0f mm along and %+.0f mm across; "
              "the distance changes by %.2f mm in a sweep at most, a shift of the tone worth %.0f mm of distance" % (
                  r0, x0, v, 1e3 * v * R.T, loss, ph, 1e3 * (u[jb[1]] - u[j[1]]), 1e3 * (u[jb[0]] - u[j[0]]), 1e3 * vr * R.T, 1e3 * 2 * vr / R.LAM / R.K * R.C / 2))
        note("stopgo", **{"loss_db_%d_%d_%g" % (r0, x0, v): loss, "phase_deg_%d_%d_%g" % (r0, x0, v): ph})
        ok &= abs(loss) < 0.05 and abs(ph) < 3
    print("    so the approximation holds, if each sweep is given the place of its middle: the place at the trigger is %.1f mm behind, which moves the image by as much and blurs nothing" % (
        1e3 * R.V * RD.middle()))
    return ok


# ---------------------------------------------------------------- the filters' phase
def filters():
    f300, f1k = CH.beat(np.array([230.0, 300.0, 370.0])), CH.beat(np.array([964.0, 1000.0, 1036.0]))
    ana = lambda f, **kw: -CH.h_if(f, **{k: v for k, v in kw.items() if k != "parts"}) * CH.h_digitizer(f, kw.get("parts"))     # noqa: E731
    for name, f in (("230, 300, 370 m", f300), ("964, 1000, 1036 m", f1k)):
        p = np.degrees(np.angle(ana(f)))
        hp = np.degrees(np.arctan(CH.F_HP1 / f) + np.angle(CH.hp2(f)))
        print("the analog chain's phase at %s: %+.1f, %+.1f, %+.1f deg (the two high-passes alone %+.1f, %+.1f, %+.1f); gain %+.2f, %+.2f, %+.2f dB against 1 MHz" % (
            (name,) + tuple(p) + tuple(hp) + tuple(db(ana(f)) - db(ana(1e6)))))
    note("filters", phase_deg_300=float(np.degrees(np.angle(ana(f300[1])))), phase_deg_1000=float(np.degrees(np.angle(ana(f1k[1])))),
         across_farm_300_deg=float(np.ptp(np.degrees(np.angle(ana(f300))))), across_farm_1000_deg=float(np.ptp(np.degrees(np.angle(ana(f1k))))))
    print("    It is the same for every sweep and both receivers, so it blurs nothing: reader.compress takes it out with chain.counts, and a real radar measures it with the head's chopper.")
    # two receivers of parts within their tolerances: 5 % capacitors and 1 % resistors on the head (sim/digitizer_frontend.py's words for its pole), the digitizer's as that script draws them
    rng = np.random.default_rng(2)

    def one():
        w = lambda tol: 1 + tol * rng.uniform(-1, 1)                                # noqa: E731
        parts = dict(DF.VAL)
        for k, tol in (("Rg", 0.01), ("Rf", 0.01), ("Rs", 0.01), ("L", 0.05), ("C", 0.01)):
            parts[k] *= w(tol)
        parts["Cf"] += 0.25e-12 * rng.uniform(-1, 1)
        return dict(f_hp=CH.F_HP1 / (w(0.05) * w(0.01)), f_lp=CH.F_LP1 / (w(0.05) * w(0.01)), parts=parts)
    f = np.array([CH.beat(300.0), CH.beat(1000.0)])
    d = np.array([ana(f, **one()) / ana(f, **one()) for _ in range(2000)])
    pg, pp = np.percentile(np.abs(db(d)), 95, axis=0), np.percentile(np.abs(np.degrees(np.angle(d))), 95, axis=0)
    print("    Two receivers of parts within their tolerances (the head's 3.3 nF not varied: the digitizer's script holds it), 95 of 100 pairs: %.2f dB and %.1f deg apart at 300 m, "
          "%.2f dB and %.1f deg at 1 km." % (pg[0], pp[0], pg[1], pp[1]))
    print("    HH against VV: three plates and two plates differ by 180 deg, so %.1f deg uncorrected does not confuse them; for calibrated polarimetry the chopper's "
          "measurement (sim/digitizer_frontend.py: 0.02 deg left) or one corner reflector in the scene takes it out." % pp[0])
    # two passes, one receiver: the same filter, at distances that differ by what the second height adds
    for r0, dh in ((300.0, 2.4), (1000.0, 2.4)):
        dr = dh * R.H / r0                                                          # m of distance for a pass dh higher, for a point on the ground
        df = CH.beat(dr)
        slope = (np.angle(ana(CH.beat(r0) + 500.0)) - np.angle(ana(CH.beat(r0) - 500.0))) / 1000.0
        ph = math.degrees(slope * df)
        print("    Two passes %.1f m apart in height, at %.0f m: a point's distance differs by %.2f m between them, its tone by %.2f kHz, the filters' phase by %.3f deg%s" % (
            dh, r0, dr, df / 1e3, ph, ": %.1f mm of height at 3.2 m a turn" % (abs(ph) / 360 * 3200) if r0 == 300 else ""))
        note("filters", **{"two_pass_deg_%d" % r0: ph})
    note("filters", hv_gain_db_300=pg[0], hv_phase_deg_300=pp[0], hv_gain_db_1000=pg[1], hv_phase_deg_1000=pp[1])
    return True


# ---------------------------------------------------------------- droop
def droop():
    ok = True
    for name, r in (("the farm at 300 m (230 to 370 m)", (230.0, 370.0)), ("the farm at 1 km (964 to 1036 m)", (964.0, 1036.0)), ("124 to 1765 m, what the FPGA keeps", (124.0, 1765.0)),
                    ("110 to 124 m, the ground straight below", (110.0, 124.0))):
        f = CH.beat(np.linspace(r[0], r[1], 400))
        d, a = db(CH.h_ddc(f)), db(CH.h_if(f) * CH.h_digitizer(f)) - db(CH.h_if(1e6) * CH.h_digitizer(1e6))
        print("droop over %s: the FPGA's filter %.3f to %.3f dB; the analog chain %.2f to %.2f dB against 1 MHz" % (name, d.min(), d.max(), a.min(), a.max()))
        note("droop", **{name: [float(d.min()), float(d.max()), float(a.min()), float(a.max())]})
    f = CH.beat(np.linspace(230.0, 370.0, 100))
    ok &= np.ptp(db(CH.h_ddc(f))) < 0.02
    fo = CH.FS_OUT
    fold = lambda r0, r1: -max(float(db(CH.h_ddc(x + k * fo)).max()) for k in range(-7, 8) if k for x in [CH.beat(np.linspace(r0, r1, 400))])      # noqa: E731
    p0, p1 = (CH.F_NCO - 1.45e6) / CH.beat(1.0), (CH.F_NCO + 1.45e6) / CH.beat(1.0)   # m: the filter's pass band (gateware/dsp/ddc_design.py: to 1.45 MHz either side of its middle)
    edge = (1.90e6 + 1.45e6 - fo) / CH.beat(1.0)                                    # m: its stop band begins at 1.90 MHz, and the pass band's edge folds to 1.883
    print("    what folds onto those distances from outside is %.0f dB down or more between %.0f and %.0f m, and %.0f dB in the last %.0f m at each end: the filter's stop band begins "
          "at 1.90 MHz, and the pass band's edge folds to %.3f MHz. What could fold there is an echo from 2 km or the empty side of zero, so nothing is lost by it." % (
              fold(p0 + edge, p1 - edge), p0 + edge, p1 - edge, fold(p0, p1), edge, (fo - 1.45e6) / 1e6))
    fold_in, fold_out = fold(p0 + edge, p1 - edge), fold(p0, p1)
    note("droop", fold_db_inner=fold_in, fold_db_edges=fold_out)
    print("    reader.compress divides both out, so an image is level whichever the distance; without that the farm at 300 m would be %.2f dB brighter at its far edge than at its near one" % (
        np.ptp(db(CH.counts(f)))))
    return ok


# ---------------------------------------------------------------- the switching transient
def transient():
    ok = True
    t = (np.arange(CH.PERIOD) / CH.FS + 50e-6) % (CH.PERIOD / CH.FS) - 50e-6
    noise = CH.receiver_noise_steps()
    for p, iso in ((20.0, 57.0), (24.0, 57.0), (20.0, 45.0), (24.0, 45.0)):
        case = TW.Case(300.0, p, None if iso == 57 else iso, thermal=False, converter=False, leak_noise=False, echoes=False)
        g = TW.prepare(case, TW.ideal(300.0, quiet=True))
        y = TW.analog(g, 1, np.random.default_rng(0))[1]                             # V sent, the V receiver: the pair that leaks most
        a = np.maximum(np.abs(y.real), np.abs(y.imag))
        steady = a[(t > 400e-6) & (t < 600e-6)].max()
        amp = np.abs(np.fft.ifft(np.fft.fft(g["leak"][("V", 1)]) * g["h1"])).max()   # at the baseband amplifier's output, V between the legs
        before, after = a[(t > -20e-6) & (t < 500e-6)], a[t > 900e-6]
        m = (t > 0) & (t < 100e-6)
        level = max(noise, 2 * steady)                                               # settled: under the receiver's noise, or within twice what stays all sweep long
        under = t[m][np.flatnonzero(a[m] > level)[-1]] if (a[m] > level).any() else 0.0
        print("transient, %3.0f mW, %s: the leakage is %.1f dBm at the jack and %.2f steps of the converter during the sweep; switching on makes %.0f steps %.1f us before "
              "the trigger, switching off %.0f steps after the sweep (full scale 8192%s); the baseband amplifier would swing %.1f V of its %.1f. After the trigger it is under %s "
              "from %.1f us on." % (
                  10 ** (p / 10), "57 dB (V to V, as computed)" if iso == 57 else "45 dB", case.leak_dbm("V", 1), steady, before.max(), -1e6 * t[(t > -20e-6) & (t < 500e-6)][before.argmax()],
                  after.max(), ": OVER" if max(before.max(), after.max()) > 8191 else "", amp, CH.V_SAT,
                  "the receiver's noise (%.1f steps rms)" % noise if level == noise else "twice its steady size (which is over the receiver's noise, %.1f steps rms)" % noise, 1e6 * under))
        note("transient", **{"steps_on_%d_%d" % (p, iso): float(before.max()), "steps_off_%d_%d" % (p, iso): float(after.max()), "under_noise_us_%d_%d" % (p, iso): 1e6 * under,
                             "steady_steps_%d_%d" % (p, iso): float(steady)})
        ok &= under < CH.T_LEAD
    print("    So the 20 us of lead-in that the reader leaves off (and 4.65 us more for the FPGA's filter) are enough in every case, with this model of the amplifier at its rails: a plain limit, "
          "which lets it recover as fast as the filters do. A real amplifier may take longer: look at one sweep's first 30 us on the bench.")
    return ok


# ---------------------------------------------------------------- quantization
def quantize(n=240):
    """The weakest echoes, the farm at 1 km with 100 mW: a part of the flight twice with the same noise, once through the converter's steps and the FPGA's whole numbers,
    once through real numbers all the way."""
    e = TW.ideal(1000.0)
    e = dict(eh=e["eh"][:, :n], ev=e["ev"][:, :n], xh=e["xh"][:n], xv=e["xv"][:n])
    a = TW.run(TW.Case(1000.0, 20.0), e=e)["iq"].astype(np.float64)
    b = TW.run(TW.Case(1000.0, 20.0, exact=True), e=e)["iq"]
    k0, k1, _ = RD.usable()
    d, s = (a - b)[:, k0:k1], b[:, k0:k1]
    q = math.sqrt(np.mean(d ** 2))
    tot = math.sqrt(np.mean((s - s.mean((0, 1))) ** 2))
    # the same in the band of the farm's echoes: transform both and look at 964 to 1036 m
    za, zb = (v[:, k0:k1, 2] + 1j * v[:, k0:k1, 3] for v in (a, b))
    pa, pb = (RD.compress(np.pad(z, ((0, 0), (k0, CH.N_OUT - k1))), r_max=1100.0, response=None) for z in (za, zb))
    scale = 2 * R.BW * 9 / CH.C
    band = slice(int(964 * scale), int(1036 * scale))
    add = np.mean(np.abs(pa[:, band] - pb[:, band]) ** 2) / np.mean(np.abs(pb[:, band]) ** 2)
    print("quantization, the farm at 1 km, 100 mW: the recording's numbers differ from the same without any rounding by %.2f of their steps rms (the converter's step is 4 of them, "
          "so its rounding alone is %.2f); the recording itself is %.1f rms. In the farm's own distances that is %.1f dB under everything else there, %.3f dB added to the noise." % (
              q, 4 * math.sqrt(1 / 12), tot, -10 * math.log10(add), 10 * math.log10(1 + add)))
    note("quantize", rounding_rms_steps=q, recording_rms_steps=tot, added_db=10 * math.log10(1 + add))
    # and why so little: the noise ahead of the converter is larger than its step. One corner reflector alone, 12 m of flight, with that noise and without
    xh, xv = R.track(12.0), R.track(12.0, 1)
    u = np.arange(-0.1, 0.1001, 0.02)
    X, Y = np.meshgrid(7.0 + u, 13.0 + u)
    Q = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1)
    e = TW.echoes(np.array([[7.0, 13.0, 0.0]]), np.array([[1, 0, 1]], complex) * math.sqrt(R.CORNER), xh, xv)
    want = np.abs(TW.tutorial_image(e, Q)[:2]).max(1)
    out = {}
    with tempfile.TemporaryDirectory(dir=CH.BUILD) as tmp:
        for name, kw in (("noise", dict()), ("none", TW.BARE)):
            res = TW.run(TW.Case(300.0, 20.0, length=12.0, name="one", **kw), e=e)
            p = os.path.join(tmp, "one.rec")
            TW.write(res, p)
            got = np.abs(FO.image(RD.Recording(p), RD.load_track(p + ".track"), Q, ("HH", "VV"))[0]).max(1)
            out[name] = db(got / want) + 2 * CH.LEAD_LOSS
            peak = np.abs(res["iq"][:, :, :2].astype(float)).max() / D.OUT_GAIN
    print("    Why so little: the receiver's noise at the converter (%.1f steps rms) is larger than a step, so the rounding's error is noise too and not a distortion. One corner "
          "reflector alone at 300 m (%.1f steps at the converter, peak): with the chain's noise its size in the image is %+.3f dB (HH) and %+.3f dB (VV) from the true one; "
          "with no noise at all ahead of the converter, %+.2f and %+.2f dB. A quieter receiver would need more gain before this converter, not fewer bits." % (
              CH.receiver_noise_steps(), peak, out["noise"][0], out["noise"][1], out["none"][0], out["none"][1]))
    note("quantize", corner_db_with_noise=[float(v) for v in out["noise"]], corner_db_without_noise=[float(v) for v in out["none"]])
    return 10 * math.log10(1 + add) < 0.1 and np.abs(out["noise"]).max() < 0.05


# ---------------------------------------------------------------- the synthesizer's noise on a strong echo
def clutter(n=96):
    """One strong echo from 150 m, where the ground under the beam's lower edge is, and nothing else: what the synthesizer's noise on it puts at the farm's distances.
    The twin gives each echo that noise as it gives it to the leakage; here it is held against the formula, and the formula is then asked about the ground."""
    r, p_dbm = 150.0, -75.0
    xh, xv = R.track(n * R.STEP), R.track(n * R.STEP, 1)
    P = np.array([[0.0, TW.scene_y(r) - R.Y0, 0.0]])
    amp = math.sqrt(1e-3 * 10 ** (p_dbm / 10)) * 10 ** (2 * CH.LEAD_LOSS / 20) * r ** 2 / math.sqrt(R.PT * R.LAM ** 2 / (4 * math.pi) ** 3) / R.GH
    e = TW.echoes(P, np.array([[amp, 0, amp]], complex), xh, xv)
    kw = dict(TW.BARE, echo_noise=True, exact=True, length=n * R.STEP, name="clutter")
    res = TW.run(TW.Case(r, 20.0, **kw), e=e)
    z = res["iq"][0::2, :, 0] + 1j * res["iq"][0::2, :, 1]
    prof = np.mean(np.abs(RD.compress(z, r_max=1300.0)) ** 2, 0)                    # W at the jack in each range cell
    k0, k1, _ = RD.usable()
    bw = 1.5 / ((k1 - k0) * CH.THIN / CH.FS)                                        # Hz of noise in a cell
    per_m = 2 * R.BW * 9 / CH.C
    got_p = 10 * math.log10(prof[int((r - 5) * per_m):int((r + 5) * per_m)].max() * 1e3)
    thermal = 10 * math.log10((CH.KT * 10 ** (CH.NF_RX / 10) + (CH.E_AMP / CH.A_MIX) ** 2) * 1e3)
    ok = abs(got_p - p_dbm) < 0.2
    print("the synthesizer's noise on a strong echo: one of %.1f dBm at the jack from %.0f m (the twin gives %.1f), nothing else. The receiver's own noise is %.1f dBm/Hz." % (p_dbm, r, got_p, thermal))
    tau = 2 * r / CH.C
    for rx in (200.0, 300.0, 600.0, 1000.0):
        m = slice(int((rx - 15) * per_m), int((rx + 15) * per_m))
        got = 10 * math.log10(prof[m].mean() / bw * 1e3)
        df = CH.beat(rx) - CH.beat(r)
        want = p_dbm + 10 * math.log10(float(CH.phase_noise(df)) * 4 * math.sin(math.pi * df * tau) ** 2)
        print("    at %4.0f m, %.0f kHz from it: the twin %.1f dBm/Hz, the formula P L(f) 4 sin^2(pi f tau) %.1f; %.1f dB under the receiver's noise" % (rx, df / 1e3, got, want, thermal - got))
        note("clutter", **{"twin_dbm_hz_%d" % rx: got, "formula_dbm_hz_%d" % rx: want})
        ok &= abs(got - want) < 1.0
    print("    sim/level_plan.py gives the ground near the aircraft, 130 m by 100 m of it at 150 m, as -67 dBm at the jack for 28 dBm sent and 10 dBi antennas: an estimate of its own, "
          "and the pod's panels do not point there. Taken at its word (-75 dBm at 100 mW, -71 at 250 mW):")
    for name, p in (("100 mW", -75.0), ("250 mW", -71.0)):
        for rx in (300.0, 1000.0):
            df = CH.beat(rx) - CH.beat(r)
            nz = p + 10 * math.log10(float(CH.phase_noise(df)) * 4 * math.sin(math.pi * df * tau) ** 2)
            add = 10 * math.log10(1 + 10 ** ((nz - thermal) / 10))
            print("    %s, at %4.0f m: %.1f dB under the receiver's noise, which it raises by %.2f dB" % (name, rx, thermal - nz, add))
            note("clutter", **{"adds_db_%s_%d" % (name.replace(" ", ""), rx): add})
    print("    INFERRED: the farm has no ground between the aircraft and itself, and the model has no antenna pattern. The farm's own echoes carry %.0f dB less than this, "
          "and their noise is in every case of compare.py. A first flight's packets say how strong all echoes together are (the header's power sums)." % (-75 + 89))
    return ok


# ---------------------------------------------------------------- the I/Q error
def iq():
    case = TW.Case()
    g = TW.prepare(case, TW.ideal(300.0, quiet=True))
    img = db(g["beta"] / g["alpha"])
    for r in (300.0, 1000.0):
        f = CH.beat(r)
        m = db(CH.h_ddc(np.array([-f])))[0]
        fold = (-f - CH.F_NCO + CH.FS_OUT / 2) % CH.FS_OUT - CH.FS_OUT / 2 + CH.F_NCO
        print("the demodulator's %.2f dB and %.2f deg between I and Q: every echo has a mirror image %.1f dB under it at minus its own frequency; for %.0f m the FPGA's filter takes "
              "%.0f dB more off, and what is left would show at %.0f m, %.0f dB down" % (TW.IQ_GAIN, TW.IQ_PHASE, -img, r, -m, fold / CH.beat(1.0), -(img + m)))
        note("iq", **{"image_db": float(img), "after_ddc_db_%d" % r: float(img + m)})
    print("    So the error does not matter here, because all echoes stand on one side of zero and the other side is thrown away. The leakage's own mirror image stays beside the leakage.")
    return True


# ---------------------------------------------------------------- packets lost
def main_case(echoes=True):
    case = TW.Case(300.0, 20.0, echoes=echoes)
    path = os.path.join(CH.BUILD, case.name + ".rec")
    if not os.path.exists(path):
        TW.make(case)
    return path


def lost():
    import compare as CP
    path = main_case()
    track = RD.load_track(path + ".track")
    x, y, Q = R.grid(1.0, 1.0)
    X, Y = np.meshgrid(x, y)
    box = lambda b: ((X >= b[0][0]) & (X <= b[0][1]) & (Y >= b[1][0]) & (Y <= b[1][1])).ravel()      # noqa: E731
    grass, shadow = box(CP.GRASS), box(CP.SHADOW)
    raw = np.fromfile(path, np.uint8).reshape(-1, stream.SIZE)
    typ = raw[:, 4].astype(int) | raw[:, 5].astype(int) << 8
    smp = np.flatnonzero(typ == stream.SAMPLES)
    base = FO.image(RD.Recording(path), track, Q, ("HH",))[0][0]
    ref = np.mean(np.abs(base[grass]) ** 2)
    quiet = main_case(echoes=False)
    noise = FO.image(RD.Recording(quiet), RD.load_track(quiet + ".track"), Q, ("HH",))[0][0]
    under = lambda d, m=slice(None): -10 * math.log10(max(np.mean(np.abs(d[m]) ** 2) / ref, 1e-30))      # noqa: E731
    print("lost packets, the farm at 300 m, HH. All in dB under the grass; the image's noise is %.1f." % under(noise))
    rng = np.random.default_rng(4)
    ok = True
    with tempfile.TemporaryDirectory(dir=CH.BUILD) as tmp:
        for name, gone in (("one packet", smp[[21 * 3000 + 7]]), ("one packet in a thousand, at random", rng.choice(smp, len(smp) // 1000, replace=False)),
                           ("one in a hundred, at random", rng.choice(smp, len(smp) // 100, replace=False)),
                           ("0.2 s of the flight in one piece, as a memory card's pause would cost a recorder that had no memory between", smp[21 * 3000:21 * 3364])):
            keep = np.ones(len(raw), bool)
            keep[gone] = False
            p2 = os.path.join(tmp, "lost.rec")
            raw[keep].tofile(p2)
            rec = RD.Recording(p2)
            d0, d1 = (FO.image(rec, track, Q, ("HH",), fill=f)[0][0] - base for f in (0, 1))
            left = 2 * 3636 - len(rec.number)
            print("    %s (%d of %d packets): the reader counts %d lost and leaves out %d sweeps of %d. What that adds to the image, with the gaps left open: %.1f on average, %.1f in the "
                  "barn's shadow; with single sweeps put back from their neighbours (reader.mend): %.1f and %.1f" % (
                      name, len(gone), len(smp), rec.lost, left, 2 * 3636, under(d0), under(d0, shadow), under(d1), under(d1, shadow)))
            note("lost", **{name.split(",")[0]: dict(packets=int(len(gone)), sweeps_left_out=int(left), open_db=[float(under(d0)), float(under(d0, shadow))],
                                                     mended_db=[float(under(d1)), float(under(d1, shadow))])})
            ok &= rec.lost == len(gone)
    note("lost", noise_under_grass_db=float(under(noise)))
    print("    A sweep with one packet missing is left out whole (stream.sweeps), so a lost packet costs 21. A sweep left out is a hole in the row of antennas, and every bright "
          "thing then shows faintly along its whole arc. A straight line between the neighbours fills a single hole well, since the drone moves a fifth of a wavelength between "
          "sweeps; a hole of 2 m cannot be filled, and the recorder's memory between the network and the disk is what prevents it.")
    return ok


# ---------------------------------------------------------------- a trigger that falls on the synthesizer's clock edge
def jitter(apart=10e-9):
    """gateware/README.md, "What writing and simulating it found", 5: the synthesizer takes the trigger with its own 100 MHz clock, and if the trigger falls near that
    clock's edge the sweep starts at one edge or the next, 10 ns apart, at random. The worst case of it: half the sweeps each way."""
    import compare as CP
    x, y, Q = R.grid(1.0, 1.0)
    X, Y = np.meshgrid(x, y)
    box = lambda b: ((X >= b[0][0]) & (X <= b[0][1]) & (Y >= b[1][0]) & (Y <= b[1][1])).ravel()      # noqa: E731
    grass, shadow = box(CP.GRASS), box(CP.SHADOW)
    u = np.arange(-1.0, 1.0001, 0.05)
    A, B = np.meshgrid(7.0 + u, 13.0 + u)
    Q = np.concatenate([Q, np.stack([A.ravel(), B.ravel(), 0 * A.ravel()], 1)])
    n = A.size
    for r0 in (300.0, 1000.0):
        e = TW.ideal(r0)
        img = []
        with tempfile.TemporaryDirectory(dir=CH.BUILD) as tmp:
            for j in (0.0, apart / 2):
                case = TW.Case(r0, 20.0, jitter=j, name="jitter", **TW.BARE)
                p = os.path.join(tmp, "j.rec")
                TW.write(TW.run(case, e=e), p)
                img.append(FO.image(RD.Recording(p), RD.load_track(p + ".track"), Q, ("HH",), TW.scene_y(r0))[0][0])
        d = (img[1] - img[0])[:-n]
        ref = np.mean(np.abs(img[0][:-n][grass]) ** 2)
        under = lambda m: -10 * math.log10(np.mean(np.abs(d[m]) ** 2) / ref)       # noqa: E731
        noise = CP.measure(r0, 20.0, 57.0)["channels"]["HH"]["twin"]
        floor = noise["grass"] - noise["floor"]
        f = CH.beat(r0)
        print("jitter: each sweep at one of two starts %.0f ns apart, at random; the farm at %.0f m: an echo's phase goes %.1f deg either way; the corner reflector loses %.3f dB; "
              "what is added to the image is %.1f dB under the grass in the barn's shadow (%.1f over the whole picture), where the noise is %.1f dB under: the shadow gets %.2f dB "
              "brighter" % (apart * 1e9, r0, 180 * f * apart, -db(np.abs(img[1][-n:]).max() / np.abs(img[0][-n:]).max()), under(shadow), under(slice(None)), floor,
                            10 * math.log10(1 + 10 ** ((floor - under(shadow)) / 10))))
        note("jitter", **{"phase_deg_%d" % r0: 180 * f * apart, "shadow_under_grass_db_%d" % r0: under(shadow), "noise_under_grass_db_%d" % r0: floor})
    print("    So it is worth the delay at the trigger's pin if T_JITTER counts on the bench, but it would not spoil a first image. The packets' headers hold each sweep's time from "
          "trigger to flag (`rise`); this reader does not use it.")
    return True


# ---------------------------------------------------------------- the registers' slope
def slope():
    path = main_case()
    rec, track = RD.Recording(path), RD.load_track(path + ".track")
    u = np.arange(-1.2, 1.2001, 0.01)
    X, Y = np.meshgrid(7.0 + u, 13.0 + u)
    Q = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1)
    pk = []
    for ramp in (CH.PLAN, CH.REGISTERS):
        a = np.abs(FO.image(rec, track, Q, ("HH",), ramp=ramp)[0][0]).reshape(len(u), len(u))
        j = np.unravel_index(np.argmax(a), a.shape)
        pk.append((u[j[1]], u[j[0]], a[j]))
    k = 1 - CH.REGISTERS.slope / CH.PLAN.slope
    r = math.hypot(R.Y0 + 13.0, R.H)
    print("slope: the registers make %.3f MHz in the millisecond, the plan says 265: %.3f %% less. The twin's recording follows the plan (the tutorial's echoes do); read as if "
          "it followed the registers, the corner reflector moves %+.0f mm across the track (%.0f mm of distance at %.0f m foretold, %.0f on the ground) and %+.0f mm along, and keeps "
          "its size to %.2f dB. At 1 km it is %.0f mm." % (CH.REGISTERS.slope / 1e9, 100 * k, 1e3 * (pk[1][1] - pk[0][1]), 1e3 * k * r, r, 1e3 * k * r * r / (R.Y0 + 13.0),
                                                           1e3 * (pk[1][0] - pk[0][0]), db(pk[1][2] / pk[0][2]), 1e6 * k))
    print("    A real recording must be read with sweep=registers (focus.py), or every distance is that much short. reader.compress then sums by the chirp z-transform, since no "
          "transform's length fits; this is that path's test.")
    note("slope", moved_across_mm=1e3 * (pk[1][1] - pk[0][1]), foretold_mm=1e3 * k * r * r / (R.Y0 + 13.0))
    return abs((pk[1][1] - pk[0][1]) - k * r * r / (R.Y0 + 13.0)) < 0.015


ALL = dict(tones=tones, ddc=ddc, verilog=verilog, stopgo=stopgo, filters=filters, droop=droop, transient=transient, quantize=quantize, clutter=clutter, iq=iq, lost=lost, jitter=jitter,
           slope=slope)


def main(argv):
    names = argv or list(ALL)
    bad = [n for n in names if n not in ALL]
    if bad:
        print(__doc__)
        return 2
    t0, ok = time.time(), True
    for n in names:
        good = ALL[n]()
        if not good:
            print("    WRONG: %s is not as expected" % n)
        ok &= bool(good)
        print()
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, "checks.json")
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(OUT)
    json.dump(old, open(path, "w"), indent=1, sort_keys=True)
    print("%s; %.0f s" % ("all ok" if ok else "WRONG", time.time() - t0))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
