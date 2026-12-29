#!/usr/bin/env python3
"""The sums that the circuit's pictures and the page's words share: python3 tutorial/circuit_numbers.py prints them.
Each is taken from the script the design itself rests on (sim/level_plan.py, pll_sweep.py, digitizer_frontend.py, gateware/dsp/ddc_design.py), at the tutorial's
own power and reflector (radar.py). COMPUTED, NOT MEASURED. tutorial/check_numbers.py holds README.md against say()."""
import contextlib
import io
import math
import os
import sys

import numpy as np

import radar as R

ROOT = os.path.dirname(R.HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
sys.path.insert(0, os.path.join(ROOT, "gateware", "dsp"))
sys.path.insert(0, os.path.join(ROOT, "firmware"))
sys.path.append(os.path.join(ROOT, "head", "gen"))
import level_plan as L                                  # noqa: E402
import sch_numbers as SN                                # noqa: E402
import system_budget as B                               # noqa: E402


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def levels_of():
    """The level plan's own sums: dBm after each stage of the source, the transmitter and a receiver."""
    def run(start, stages):
        out, p = [], start
        for name, g, p1, *_ in stages:
            p = g if p is None else p + g
            if p1 is not None and p > p1 - 0.5:
                p = min(p, p1)
            out.append((name, p))
        return out
    src = run(None, L.SYNTH)
    tx = run(src[-1][1], L.TX)
    lo = run(src[-1][1], L.LO)
    nf, gain = L.cascade(L.RX)
    return dict(src=src, tx=tx, lo=lo, nf=nf, gain=gain, to_pair=gain + L.MIX_OPEN + L.IF_GAIN_DB)


# ---------------------------------------------------------------- what the figures below share
SLOPE = R.K * 2 / R.C                                   # Hz of tone for a metre of distance
PER_NS = R.K * 1e-9                                     # Hz of tone for a nanosecond of delay
ISOLATION, TAU = 57.0, L.TAU_LEAK                             # dB from the transmit panel's jack to the receive panel's, as solved (antenna/PANEL_NUMBERS.md); s by which that way is longer than the mixers' own (estimate, 3 to 5 ns)
PT_DBM = 10 * math.log10(R.PT * 1000)


def dbm(w):
    return 10 * math.log10(w * 1000)


def corner_dbm(r=R.R0):
    """The 30 cm reflector's echo at the receive jack, as tutorial/check_numbers.py has it."""
    s = R.PT * R.GH / (4 * math.pi * r ** 2)
    return dbm(s * R.CORNER / (4 * math.pi * r ** 2) * R.GH * R.LAM ** 2 / (4 * math.pi))


def ground_dbm(r):
    """One cell of open ground (sim/system_budget.py's gamma, an estimate) in one sweep: a strip one cell of distance deep and as wide as the panel's beam."""
    psi = np.arcsin(R.H / r)
    area = R.C / (2 * R.BW) / np.cos(psi) * 2 * r * math.tan(math.radians(17.5))
    sig = 10 ** (B.P["gamma_db"] / 10) * np.sin(psi) * area
    return 10 * np.log10(R.PT * R.GH ** 2 * R.LAM ** 2 * sig / ((4 * math.pi) ** 3 * r ** 4) * 1000)


def baseband(f):
    """(what the two high-pass poles, the head's low-pass and the digitizer's filter leave of a tone, as a ratio to the middle of the band; the pair's peak voltage that fills the converter)."""
    import digitizer_frontend as DF
    f = np.atleast_1d(np.asarray(f, float))
    mid = np.array([0.7e6])
    o, pin, _ = DF.leg(f, DF.VAL)
    om, pm, _ = DF.leg(mid, DF.VAL)
    hp = lambda x: 1 / (1 + 91e3 / (1j * x))            # noqa: E731  the first high-pass, between mixer and amplifier
    return np.abs(o * hp(f)) / np.abs(om * hp(mid)), 1.0 * abs(pm[0]) / abs(om[0])


def highpass_loss(x):
    """dB that the two high-passes alone take off a tone, against one far above them: the first between mixer and amplifier, the second the head's 3.3 nF behind 50 ohm into 536 beside the digitizer's own resistor."""
    import digitizer_frontend as DF
    z = 1 / (1 / 536.0 + 1 / DF.VAL["Rg"])
    return 10 * math.log10((1 + (91e3 / x) ** 2) * (1 + (1 / (2 * math.pi * 3.3e-9 * (z + 50)) / x) ** 2))


def at_pair(dbm_jack, to_pair):
    """Peak volts across a pair at the header for a tone of that power at the receive jack, in the middle of the band."""
    return math.sqrt(2 * 50 * 1e-3 * 10 ** (dbm_jack / 10)) * 10 ** (to_pair / 20)


def twin_numbers():
    """What the model of the whole chain gave (processing/compare.py's results, a file that is kept): V sent and V received, the farm at 300 m and at 1 km."""
    import json
    cases = {(c["case"]["distance"], c["case"]["dbm"], c["case"]["isolation"]): c for c in json.load(open(os.path.join(os.path.dirname(R.HERE), "processing", "results", "cases.json")))}
    near, far, close = cases[(300.0, 20.0, 57.0)], cases[(1000.0, 20.0, 57.0)], cases[(300.0, 20.0, 45.0)]
    vv = near["channels"]["VV"]
    return dict(corner=vv["twin"]["corner"] - vv["ideal"]["corner"], grass=vv["twin"]["grass"] - vv["twin"]["floor"], far_rms=far["converter"]["echo_rms_steps"][0],
                worse=close["channels"]["VV"]["noise_figure_all"] - vv["noise_figure_all"], sweeps=near["sweeps"] // 2)


def sum_numbers(far=1000.0, less=40.0):
    """What a plain sum in step gains, for the far flight: over one sweep's kept samples, then over the track's sweeps of one polarization. `small`: a reflector with
    `less` dB of the 30 cm corner's echo, against the receiver's noise in one kept sample (the tutorial's noise figure, radar.NF)."""
    fs = ddc_numbers()["out"]
    ns, m = int(round(R.T * fs)), int(round(R.AP / R.STEP))
    per = corner_dbm(far) - dbm(B.K * B.T0 * R.NF * fs)
    small = per - less
    one = small + 10 * math.log10(ns)
    return dict(fs=fs, ns=ns, sweeps=m, per=per, small=small, sweep_db=10 * math.log10(ns), track_db=10 * math.log10(m), all_db=10 * math.log10(ns * m), one=one,
                end=one + 10 * math.log10(m), bump=100 * 10 ** (one / 10), scatter=100 / math.sqrt(m),
                stone=200 * math.sqrt(4 * math.pi * 0.30 ** 4 / (3 * (R.C / 5.7875e9) ** 2) * 10 ** (-less / 10) / math.pi))        # cm: a ball whose shadow has the area that sends back so much


def loop_numbers():
    """The sweeping loop, as sim/pll_sweep.py's own report works it out."""
    import pll_sweep as P
    from dronesar_head import lmx2491 as LMX
    sw = LMX.Sweep()                                    # what the driver writes into the chip: a step for every two comparisons
    lp = P.Loop()
    t, fe, _, _ = P.run(lp, retrace=30e-6)
    n1, ns = int(round((P.T_SWEEP + P.T_GAP) * P.F_PD)), int(round(P.T_SWEEP * P.F_PD))
    e = fe[n1:n1 + ns]
    e = e - np.median(e[ns // 2:])
    bad = np.nonzero(np.abs(e) > 10e3)[0]
    use = e[int(20e-6 * P.F_PD):]
    x = np.linspace(-1, 1, len(use))
    res = use - np.polyval(np.polyfit(x, use, 1), x)
    ph = 2 * math.pi * res * (2 * R.R0 / R.C)
    false = 20 * math.log10((np.abs(np.fft.rfft(ph - ph.mean())) / len(ph)).max())
    lin = [P.linear(lp, g) for g in (5.655, 5.920)]
    at = lambda temp, volts: float(np.interp(volts, P.tuning(temp)[0], P.tuning(temp)[1]))   # noqa: E731
    hot = float(np.interp(P.F_HI, P.tuning("+85 C")[1], P.tuning("+85 C")[0]))
    return dict(settle=(bad[-1] + 1) / P.F_PD * 1e6, rms=use.std() / 1e3, false=-false, bw=(lin[1][2] / 1e3, lin[0][2] / 1e3), kv=(lin[0][0] / 1e6, lin[1][0] / 1e6), pm=lin[0][3],
                drift=(at("-40 C", 4.0) - at("+85 C", 4.0)) / 1e6, hot=hot, step=sw.inc / LMX.DEN * sw.f_pd / 1e3, steps=sw.lead + sw.linear, every=(2 if sw.two_cycles else 1) / sw.f_pd * 1e9, pd=P.F_PD / 1e6,
                noise_1mhz=-float(P.noise(lp, np.array([1e6]))["total"][0]), times=2 * (P.F_LO + P.F_HI) / 2 / P.F_PD)


def ddc_numbers():
    """The digitizer's filter and the bytes, from gateware/dsp/ddc_design.py."""
    import ddc_design as DD
    h, mid, out = DD.design(), DD.FS / DD.NCO, DD.FS / DD.R1 / DD.R2
    k = np.arange(DD.TAPS) - (DD.TAPS - 1) / 2
    resp = lambda f: np.abs(np.exp(-2j * np.pi * np.outer((np.asarray(f) - mid) / (DD.FS / DD.R1), k)) @ h) * DD.cic(np.asarray(f) - mid)   # noqa: E731
    lo, hi = mid - 1.45e6, mid + 1.45e6                 # the band the design asks to be flat: 0.22 to 3.12 MHz
    hint, shift, _ = DD.integers()                      # flatness with the taps as the FPGA has them, whole numbers
    flat = 20 * np.log10(DD.response(hint, shift, np.linspace(lo, hi, 400) - mid))
    inner = np.linspace(-1.40e6, 1.40e6, 141)            # as the design's own report asks: the band without the filter's skirts, every multiple of the new rate away
    worst = 20 * math.log10(max(DD.response(hint, shift, inner + j * out).max() for j in range(-7, 8) if j))
    return dict(raw=4 * 14 * DD.FS / 8 / 1e6, kept=21 * (160 * 2 * 4 + 64) / R.PRI / 1e6, near=lo / SLOPE, far=hi / SLOPE / 1e3, folds=-worst, flat=max(abs(flat.max()), abs(flat.min())),
                one_in=DD.R1 * DD.R2, rate=out / 1e6, resp=resp, mid=mid, out=out, lo=lo, hi=hi)


def before_converter(f):
    """How far a voltage at f is down when it reaches the converter, against one at 1 MHz, in dB: the head's own pole and the second board's three, from sim/digitizer_frontend.py."""
    import digitizer_frontend as DF
    at = DF.db(DF.leg(np.array([1e6, f]), DF.VAL)[0])
    return float(at[0] - at[1])


def say():
    """(what, its value, the words README.md must hold, how far the value may be from the words)."""
    import digitizer_frontend as DF
    v, lp, dd = levels_of(), loop_numbers(), ddc_numbers()
    f_leak = PER_NS * TAU * 1e9
    full = baseband([f_leak])[1]
    cut, echo_cut, near_cut = (highpass_loss(x) for x in (f_leak, SLOPE * R.R0, SLOPE * R.H))
    leak = PT_DBM - ISOLATION
    fs = lambda p: 20 * math.log10(at_pair(p, v["to_pair"]) / full)     # noqa: E731
    noise1 = dbm(B.K * B.T0 / R.T) + L.cascade(L.RX)[0]                  # the circuit's own noise figure
    _, sig, amp, adc = DF.noise(DF.VAL)
    top = v["tx"][-1][1]
    quiet_nf = L.cascade(L.RX)[0]
    return [
        ("the oscillator's power, mW", 10 ** (v["src"][0][1] / 10), "1.6 mW", None),
        # the six ideas at the head of the second tutorial
        ("the round trip to 300 m, microseconds", 2 * R.R0 / R.C * 1e6, "2 \u00b5s for ground 300 m away", None),
        ("ground whose tone is 3 MHz, km", 3e6 / SLOPE / 1e3, "1.7 km away", None),
        ("what the filters before the converter leave of 47 MHz, dB down", before_converter(47e6), "62 dB down", None),
        ("tone of 300 m, kHz", SLOPE * R.R0 / 1e3, "530 kHz for 300 m", None),
        ("the echo at the receive jack, pW", 10 ** (corner_dbm() / 10) * 1e9, "0.13 pW arrives", None),
        ("fast waves for each slow one at 300 m", R.FC / (SLOPE * R.R0), "11,000 of", 100),
        ("the whole chain's model: the reflector against the ideal image, dB", -twin_numbers()["corner"], "0.5 dB weaker", None),
        ("the whole chain's model: the grass over the image's noise, dB", twin_numbers()["grass"], "36 dB under the grass", None),
        ("the whole chain's model: the farm's echoes at 1 km, in the converter's steps", twin_numbers()["far_rms"], "0.7 of one step", None),
        ("the whole chain's model: the receiver with the panels 45 dB apart, dB worse", twin_numbers()["worse"], "3 dB worse", None),
        ("adding in step: a ten-thousandth of the corner's echo at 1 km, dB under the noise in one sample", -sum_numbers()["small"], "56 dB under the receiver's noise", None),
        ("adding in step: the noise's arrow against that echo's", 10 ** (-sum_numbers()["small"] / 20), "610 times shorter", 6),
        ("adding in step: samples kept of one sweep", sum_numbers()["ns"], "3333 samples", None),
        ("adding in step: how far that many steps at random end", math.sqrt(sum_numbers()["ns"]), "58 away", None),
        ("adding in step: one sweep's gain, dB", sum_numbers()["sweep_db"], "35 dB: after one sweep the small echo is still 20 dB under", None),
        ("adding in step: the track's gain, dB", sum_numbers()["track_db"], "36 dB more", None),
        ("adding in step: both, dB", sum_numbers()["all_db"], "71 dB", None),
        ("adding in step: samples added, millions", sum_numbers()["ns"] * sum_numbers()["sweeps"] / 1e6, "12 million samples", 0.2),
        ("adding in step: where the small echo ends, dB over the noise", sum_numbers()["end"], "15 dB over it", 0.6),
        ("adding in step: the same with the powers averaged, % of bump", sum_numbers()["bump"], "0.9 %", None),
        ("adding in step: how level the averaged floor is, %", sum_numbers()["scatter"], "1.7 %.", None),
        ("adding in step: a ball that sends back so much, cm", sum_numbers()["stone"], "4 cm", None),
        ("the echo under what is sent, dB", PT_DBM - corner_dbm(), "119 dB", None),
        ("what is sent, dBm", PT_DBM, "20 dBm", None),
        ("the echo, dBm", corner_dbm(), "\u221299 dBm", None),
        ("the receiver without its amplifier, dB", L.cascade([L.RX[0], L.RX[1], L.RX[3], L.RX[4]])[0], "17.5 dB of the gap", None),
        ("what balun and mixer cost behind the amplifier, dB", quiet_nf - L.cascade(L.RX[:3])[0], "0.9 dB; without", None),
        ("times the power for the same image", 10 ** ((L.cascade([L.RX[0], L.RX[1], L.RX[3], L.RX[4]])[0] - quiet_nf) / 10), "29 times", None),
        ("the mixer's noise figure, dB", L.RX[4][2], "15.5 dB. Behind", None),
        ("the sum of the two frequencies, GHz", 2 * R.FC / 1e9, "11.6 GHz", None),
        ("tone for each metre, kHz", SLOPE / 1e3, "1.77 kHz for each metre", None),
        ("half a wavelength, cm", R.LAM / 2 * 100, "2.6 cm, and the first", None),
        ("N where the sweep starts", R.F0 / (lp["pd"] * 1e6), "56.55: the counter", None),
        ("steps of N in one sweep", lp["steps"], "50,000 steps of 5.3 kHz in a millisecond", None),
        ("levels of a 14-bit converter", 2 ** 14, "16,384.", None),
        ("the cell of distance, m", R.C / (2 * R.BW), "0.57 m. A wider sweep", None),
        ("after buffer and filter, mW", 10 ** (v["src"][3][1] / 10), "49 mW", None),
        ("the oscillator between a cold and a hot day, MHz at 4 V", lp["drift"], "75 to 100 MHz between", None),
        ("phase comparisons, millions a second", lp["pd"], "hundred million", 0),
        ("one step of N, kHz", lp["step"], "5.3 kHz every 20 ns", None),
        ("settled after the jump back, us", lp["settle"], "7 µs", None),
        ("error over the used sweep, kHz rms", lp["rms"], "0.03 kHz", None),
        ("false echo beside a reflector at 300 m, dB under", lp["false"], "77 dB", None),
        ("the loop's width at the top of the sweep, kHz", lp["bw"][0], "250 to 335 kHz", None),
        ("at the bottom, kHz", lp["bw"][1], "335 kHz", None),
        ("the oscillator's slope at the bottom, MHz/V", lp["kv"][0], "121 to 94 MHz per volt", None),
        ("at the top", lp["kv"][1], "94 MHz per volt", None),
        ("phase margin, degrees", lp["pm"], "68 degrees", None),
        ("tuning voltage at 5920 MHz, +85 C", lp["hot"], "5.5 V", None),
        ("the amplifier's gain, dB", L.TX[2][1], "32 dB", None),
        ("most power at the jack, W", 10 ** (top / 10) / 1000, "0.6 W", None),
        ("with 4 dB set, mW", SN.mw(SN.at_jack(4)[1]), "236 mW with 4 dB set", None),
        ("with 8 dB set, mW", SN.mw(SN.at_jack(8)[1]), "94 mW with 8", None),
        ("the first amplifier's gain, dB", L.RX[2][1], "21.6 dB", None),
        ("its noise figure, dB", L.RX[2][2], "0.95 dB", None),
        ("the filter before it, dB", -L.RX[1][1], "0.6 dB", None),
        ("a receiver's noise figure, dB", v["nf"], "2.9 dB", None),
        ("gain from jack to connector, dB", v["to_pair"], "55 dB", None),
        ("the reflector's echo at the connector, mV", at_pair(corner_dbm(), v["to_pair"]) * 1e3, "2 mV at its peaks", None),
        ("the receiver's noise over the converter's, dB", float(20 * np.log10(sig[1] / np.hypot(amp, adc))), "13 dB", None),
        ("one sweep's noise under the echo, dB", corner_dbm() - noise1, "42 dB under", None),
        ("the leakage over the echo, dB", leak - corner_dbm(), "62 dB", None),
        ("unfiltered, % of the converter's range at 100 mW", 100 * 10 ** (fs(leak) / 20), "61 %", None),
        ("tone for a nanosecond, Hz", PER_NS, "265 Hz", None),
        ("the leakage's tone, kHz", f_leak / 1e3, "1.3 kHz", None),
        ("what the high-pass takes off it, dB", cut, "73 dB", None),
        ("off the reflector's echo, dB", echo_cut, "0.24 dB", None),
        ("the ground below, kHz", SLOPE * R.H / 1e3, "194 kHz", None),
        ("what it loses, dB", near_cut, "1.6 dB", None),
        ("from 46 MHz up, dB down", DF.figures(DF.VAL)["rej"], "61 dB", None),
        ("the oscillator's noise at 1 MHz, dBc/Hz", lp["noise_1mhz"], "115 dB", None),
        ("on the leakage, over the receiver's noise, dB", leak - lp["noise_1mhz"] - (L.K_T + quiet_nf), "19 dB", None),
        ("what cancels at 1 MHz for 5 ns, dB", -10 * math.log10(4 * math.sin(math.pi * 1e6 * TAU) ** 2), "30 dB", None),
        ("noise figure at 100 mW, dB", L.leaky(20, ISOLATION, TAU), "3.3 at 100 mW", None),
        ("at 250 mW", L.leaky(24, ISOLATION, TAU), "3.8 at 250 mW", None),
        ("at all it can", L.leaky(top, ISOLATION, TAU), "4.8 at 0.6 W", None),
        ("what the leakage costs with isolation 32 dB over the power, dB", max(L.leaky(p, p + 32, TAU) - quiet_nf for p in (20, 24, 28)), "1.1 dB", None),
        ("the rule in docs/SYSTEM.md: the power in dBm plus", 32, "32 dB more", 0),
        ("clock ticks from sweep to sweep", R.PRI * 50e6, "55,000", 0),
        ("the synthesizer multiplies its clock by", lp["times"], "116 and", None),
        ("bytes off the converters, million a second", dd["raw"], "350 million", None),
        ("nearest echo kept, m", dd["near"], "123 m", None),
        ("farthest, km", dd["far"], "1.76 km", None),
        ("what folds on to the echoes, dB down", dd["folds"], "76 dB", None),
        ("flat to, dB", dd["flat"], "0.03 dB", None),
        ("bytes to the recorder, million a second", dd["kept"], "25.7 million", None),
        ("packets that carry a sweep (its samples, 160 to a packet)", math.ceil(R.T * 50e6 / 15 / 160), "21 packets", None),
        ("a packet on the wire, us: with what UDP, IP and Ethernet add, and the gap (21 of them in 1100 us: a fifth)", (1344 + 66) * 8 / 1000, "11 µs", None),
        ("one sample kept in", dd["one_in"], "one sample in fifteen", 0),
    ] + other_rooms(v)


def other_rooms(v=None):
    """The radar in a radio astronomer's units and in a quantum physicist's."""
    v = v or levels_of()
    h, k = 6.62607015e-34, 1.380649e-23
    f0, lam = (R.F0 + R.F1) / 2, R.C / ((R.F0 + R.F1) / 2)
    t_rx = 290.0 * (10 ** (v["nf"] / 10) - 1)
    quantum = h * f0
    echo = 10 ** (corner_dbm() / 10) * 1e-3 * R.T / quantum
    track = R.AP                                         # m of track in the farm's image
    sweeps = track / (R.V * 2 * R.PRI)                   # of one polarization: H and V take turns
    return [
        ("the receiver's noise temperature, K", t_rx, "280 K", 6),
        ("with ground at 290 K in the beam, K", t_rx + 290, "570 K", 6),
        ("what a noiseless receiver would win, dB", v["nf"], "2.9 dB", None),
        ("thermal photons in a mode at 290 K", k * 290 / quantum, "1000 thermal photons", 60),
        ("photons of the reflector's echo in one sweep, millions", echo / 1e6, "33 million photons", 1.5),
        ("where the far field of a 40 m aperture begins, there and back, km", 4 * track ** 2 / lam / 1e3, "124 km", 1),
        ("sweeps of one polarization in the pass", sweeps, "3636 sweeps", None),
        ("what adding them wins, dB", 10 * math.log10(sweeps), "36 dB", None),
    ]


if __name__ == "__main__":
    for name, val, words, _ in say():
        print("%-58s %10.4g   %s" % (name, val, words))
