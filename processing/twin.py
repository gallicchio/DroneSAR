#!/usr/bin/env python3
"""The tutorial's farm as the circuit would record it: its echoes passed through a model of the chain AS DESIGNED and written out as a recording, packet for packet.
SIMULATED: no radar has flown, no board exists. Each number of the chain is another script's and is named in chain.py.

    python3 processing/twin.py                    the farm at 300 m, 100 mW, the panels' computed isolation -> processing/build/farm300_20dBm_57dB.rec and .track (2 min)
    python3 processing/twin.py 1000 24 45         the farm carried out to 1000 m, 250 mW (24 dBm) at the jack, 45 dB between the panels every way
    python3 processing/twin.py 300 20 57 quiet    the same radar with nothing in front of it: what the chain alone writes

What goes through, in this order:

    echoes          tutorial/radar.py's farm and its own arithmetic (`_tones`), carried on 50 us before the trigger and after the sweep so that nothing ends at an edge
    leakage         the transmitter heard straight by the receiving panel, a tone near 1 kHz, 60 dB and more over the echoes; with the amplifier's switching on and
                    off about every sweep
    phase noise     the synthesizer's, on the leakage and on the echoes, less what cancels in the mixer because both of its inputs carry it
    I/Q error       the demodulator's 0.07 dB and 1.25 degrees: a mirror image of everything on the other side of zero
    thermal noise   the receiver's noise figure, raised by the leakage as the demodulator's data sheet says
    baseband        a high-pass, 29 dB, a low-pass pole; the amplifier's rails; the second high-pass, the digitizer's quarter and its two poles
    converter       its own noise, 14 bits, 50 MS/s, its range
    FPGA            gateware/dsp/ddc_design.py's `ddc`, which is gateware/rtl/ddc.v bit for bit
    packets         1344 bytes each with their headers, the log's pulses and the GNSS receiver's sentences between them, written by the recorder's own `Disk`

What is left out is said in processing/README.md.
"""
import math
import multiprocessing
import os
import sys
import time

import numpy as np
import scipy.fft as sf

import chain as CH
from chain import D, stream
from dronesar_rec import record

import radar as R                                       # noqa: E402
import reader as RD                                     # noqa: E402

N0S, N1S = -40, 840                                     # the tutorial's samples (1.25 us apart) that one period holds: 50 us before the trigger to 1050 us after it
NS = N1S - N0S                                          # 880, which is one period of 1100 us
LEAD = int(round(-N0S * CH.PERIOD / NS))                # the trigger is the converter's sample 2500 of such a block
IQ_GAIN, IQ_PHASE = 0.07, -1.25                         # dB and degrees between I and Q: ADL5380's data sheet, 5800 MHz, typical
CLOCK_ERROR = 2.0e-6                                    # the head's oscillator against the satellites' second: an example, not a data sheet's number
T_DAY = 43200.0                                         # the made-up UTC second of the day at which the log's first pulse comes
_G = {}                                                 # what the worker processes share


# ---------------------------------------------------------------- the ideal echoes
def tones(P, S, xs, h=R.H, m=4 * R.N, chunk=404, ys=None):
    """tutorial/radar.py's `samples` over a longer time: the same `_tones`, asked for twice as fine a grid, which keeps its kernel exact twice as far from the sweep's
    middle. -> (channel, sweep, NS) in root-watts at the jack; sample k is 1.25 us x (k + N0S) after the sweep's first, and the tones run on beyond the sweep's ends.
    `python3 processing/checks.py tones` holds it against a direct sum. ys, h: how far aside and how high the drone was at each sweep, or one height for all."""
    h, ys = np.broadcast_to(np.asarray(h, float), (len(xs),)), np.zeros(len(xs)) if ys is None else np.asarray(ys, float)
    r = np.sqrt((R.Y0 + P[:, 1]) ** 2 + (h.mean() - P[:, 2]) ** 2)
    a = (S.T * (math.sqrt(R.PT * R.LAM ** 2 / (4 * math.pi) ** 3) / r ** 2)).astype(np.complex128).copy()
    n = np.arange(N0S, N1S) - R.N // 2
    z = np.sqrt(R.KB ** 2 - (math.pi * R.KW * n / m) ** 2 + 0j)
    window = (R.KW * np.sinh(z) / z / np.i0(R.KB)).real
    out = np.empty((a.shape[0], len(xs), NS), np.complex64)
    for k in range(0, len(xs), chunk):
        t = np.fft.ifft(R._tones(np.asarray(xs[k:k + chunk], float), ys[k:k + chunk], np.ascontiguousarray(h[k:k + chunk]), P, a, m), axis=2) * m
        out[:, k:k + chunk] = t[:, :, n % m] / window
    return out


def echoes(P, S, xh, xv, off=None):
    """Both polarizations' echoes of scatterers P with the scattering amplitudes S (HH, HV, VV), without noise: H sent and heard at the H and the V jack (HH, VH),
    V sent likewise (HV, VV), the panels' gains in. off: a crooked flight's ((y, z) at the H sweeps, (y, z) at the V sweeps)."""
    gh, gx, gv = R.GH, math.sqrt(R.GH * R.GV), R.GV
    (yh, zh), (yv, zv) = off if off is not None else ((None, R.H), (None, R.H))
    return dict(eh=tones(P, S[:, :2] * np.array([gh, gx]), xh, zh, ys=yh), ev=tones(P, S[:, 1:] * np.array([gx, gv]), xv, zv, ys=yv), xh=xh, xv=xv)


def ideal(r0=300.0, length=R.AP, quiet=False):
    """The farm's echoes, its middle at the slant distance r0. Kept in build/. quiet: no farm, only the places."""
    path = os.path.join(CH.BUILD, "ideal_%d_%d.npz" % (r0, length))
    xh, xv = R.track(length), R.track(length, 1)
    if quiet:
        return dict(eh=None, ev=None, xh=xh, xv=xv)
    if not os.path.exists(path):
        P, S, _ = R.farm()
        np.savez(path + ".tmp.npz", **echoes(P + np.array([0.0, scene_y(r0) - R.Y0, 0.0]), S, xh, xv))
        os.replace(path + ".tmp.npz", path)
    d = np.load(path)
    return {k: d[k] for k in ("eh", "ev", "xh", "xv")}


def tutorial_image(e, Q, r0=300.0, noise=0.0, rng=None):
    """The tutorial's own way from samples to image, on these echoes: the sweep's 800 samples, R.profiles and R.focus, no chain. -> (HH, VV, HV, VH) at the points Q, the
    antennas' gains taken off. noise: rms of each of I and Q in a sample (the tutorial's is sqrt(R.NOISE / 2)). Beyond 450 m the tutorial's 0.8 MS/s folds the tones
    over; its transform is then laid out again and again, which is what folding means."""
    reps, ys = zone(r0) + 1, R.Y0 - scene_y(r0)
    img = []
    for arr, xs in ((e["eh"], e["xh"]), (e["ev"][::-1], e["xv"])):
        d = arr[:, :, -N0S:-N0S + R.N].astype(np.complex128)
        if noise:
            d = d + noise * (rng.standard_normal(d.shape) + 1j * rng.standard_normal(d.shape))
        img.append(R.focus(np.tile(R.profiles(d), (1, 1, reps)), xs, Q, ys=np.full(len(xs), ys)))
    gx = math.sqrt(R.GH * R.GV)
    return (np.concatenate(img) / np.array([R.GH, gx, R.GV, gx])[:, None])[[0, 2, 3, 1]]


def scene_y(r0):
    """How far across the ground the scene's middle lies for a slant distance r0 from the tutorial's height."""
    return math.sqrt(r0 ** 2 - R.H ** 2)


def zone(r0):
    """The tutorial's samples come 0.8 million a second, so an echo's tone is known only up to a multiple of 0.8 MHz. Which multiple the scene's lies in."""
    return int(CH.beat(r0) // (R.N / R.T))


# ---------------------------------------------------------------- a case
class Case:
    def __init__(self, r0=300.0, p_dbm=20.0, isolation=None, tau=CH.TAU_LEAK, seed=1, echoes=True, thermal=True, leak=True, leak_noise=True, echo_noise=True,
                 converter=True, iq=True, jitter=0.0, exact=False, length=R.AP, parts2=None, name=None, guests=None):
        self.r0, self.p_dbm, self.tau, self.seed, self.length = float(r0), float(p_dbm), tau, seed, length
        self.isolation = dict(CH.ISOLATION) if isolation is None else isolation if isinstance(isolation, dict) else {k: float(isolation) for k in CH.ISOLATION}
        self.echoes, self.thermal, self.leak, self.leak_noise, self.converter, self.iq = echoes, thermal, leak, leak_noise, converter, iq
        self.echo_noise = echo_noise                    # the synthesizer's noise on the echoes too, all of them taken to be as late as the scene's middle
        self.jitter = jitter                            # s: every sweep begins so much early or late at random (gateware/README.md, "What writing and simulating it found", 5)
        self.exact = exact                              # no rounding anywhere: the converter and the FPGA's arithmetic as real numbers (for checks.py)
        self.parts2 = parts2                            # other values for the second receiver's digitizer parts: what tolerances do between H and V
        self.guests = guests                            # other people's transmitters: guests(sweep, receiver) -> what they put on the jack through one period (interference.py)
        self.att = CH.ATT_FOR.get(self.p_dbm, 8.0 - (self.p_dbm - 20.0))
        self.name = name or "farm%d_%gdBm_%s%s" % (r0, p_dbm, "57dB" if isolation is None else "%gdB" % min(self.isolation.values()), "" if echoes else "_quiet")

    def leak_dbm(self, sent, rx):
        """The leakage at the head's receive jack, dBm."""
        return self.p_dbm - 2 * CH.LEAD_LOSS - self.isolation[(sent, "HV"[rx])]

    def nf(self, sent, rx):
        return CH.noise_figure(self.leak_dbm(sent, rx)) if self.leak else CH.NF_RX


BARE = dict(thermal=False, leak=False, echo_noise=False, converter=False, iq=False)     # a chain that only filters: for checks


def envelope(t, att):
    """The transmitter's amplitude through one period, 1 during the sweep: the amplifier comes on with the attenuator at 31.75 dB, the attenuator goes to its setting,
    and both go back after the sweep (gateware/README.md's times; the edges' shapes are an estimate: raised cosines of 1 us and 1.6 us)."""
    per = CH.PERIOD / CH.FS
    t = (t + 50e-6) % per - 50e-6                       # the period as it is seen from one trigger: from 50 us before it to 1050 us after
    step = lambda t0, w: 0.5 - 0.5 * np.cos(np.pi * np.clip((t - t0) / w, 0, 1))        # noqa: E731
    rest = 10 ** (-(CH.ATT_REST - att) / 20)
    return (rest + (1 - rest) * (step(CH.T_ATT_SET, CH.T_ATT_SETTLE) - step(CH.T_ATT_BACK, CH.T_ATT_SETTLE))) * (step(CH.T_PA_ON, 1e-6) - step(CH.T_PA_OFF, 1e-6))


def leak_wave(dbm, tau, theta, att, ramp=CH.PLAN):
    """The leakage at the mixer as I + jQ through one period, in root-watts at the jack: the sweep's own frequency times its delay is its phase, so it turns about
    once in a sweep, turns back in the 31 us of the way back, and steps when the amplifier does."""
    t = np.arange(CH.PERIOD) / CH.FS
    end = ramp.lead + ramp.linear
    df = np.where(t < end, ramp.slope * t, np.where(t < end + CH.T_BACK, ramp.slope * end * (1 - (t - end) / CH.T_BACK), 0.0))
    return math.sqrt(1e-3 * 10 ** (dbm / 10)) * envelope(t, att) * np.exp(1j * (2 * np.pi * df * tau + theta))


def prepare(case, e):
    """Everything a sweep's arithmetic needs that does not change from sweep to sweep."""
    n = CH.PERIOD
    f = sf.fftfreq(n, 1 / CH.FS)
    g = dict(case=case, e=e, n=n)
    g["h1"] = CH.A_MIX * CH.h_if(f)                                     # root-watts at the jack -> volts at the baseband amplifier's output
    g["h2"] = [CH.h_digitizer(f) / CH.LSB, CH.h_digitizer(f, case.parts2) / CH.LSB]      # -> converter steps, for each receiver
    k = zone(case.r0) * NS + np.arange(NS)
    g["bins"] = k
    g["roll"] = np.exp(2j * np.pi * k * LEAD / n) * (n / NS)            # the block begins 50 us before the trigger
    tb = (np.arange(N0S, N1S)) * R.T / R.N
    fade = lambda t0, t1: 0.5 - 0.5 * np.cos(np.pi * np.clip((tb - t0) / (t1 - t0), 0, 1))         # noqa: E731
    g["taper"] = fade(-20e-6, -4e-6) * (1 - fade(1004e-6, 1020e-6))     # the echoes begin and end outside the sweep, smoothly
    g["power"] = 10 ** ((case.p_dbm - 20.0 - 2 * CH.LEAD_LOSS) / 20)    # the tutorial's echoes are for 100 mW and no loss in the leads
    rng = np.random.default_rng([case.seed, 99])
    th = rng.uniform(0, 2 * np.pi, (2, 2))                              # the leak's phase at the start frequency: unknown, so drawn
    g["leak"] = {(s, rx): leak_wave(case.leak_dbm(s, rx), case.tau, th[i, rx], case.att) * case.leak for i, s in enumerate("HV") for rx in (0, 1)}
    g["leak_f"] = {k: sf.fft(v) for k, v in g["leak"].items()}
    fr = sf.rfftfreq(n, 1 / CH.FS)
    osc = np.sqrt(CH.phase_noise(fr) * CH.FS * n / 2)                   # shapes white noise into the synthesizer's own phase
    osc[0] = 0
    left = lambda tau: 1 - np.exp(-2j * np.pi * fr * tau)               # noqa: E731  what the mixer leaves of it between two copies tau apart: 4 sin^2(pi f tau) in power
    g["osc_leak"] = osc * left(case.tau) * bool(case.leak and case.leak_noise)
    g["osc_echo"] = osc * left(2 * case.r0 / CH.C) * bool(case.echoes and case.echo_noise)
    a = 10 ** (IQ_GAIN / 40) if case.iq else 1.0
    d = math.radians(IQ_PHASE) / 2 if case.iq else 0.0
    # I' = a (I cos d - Q sin d), Q' = (Q cos d - I sin d) / a  ->  z' = alpha z + beta conj(z)
    g["alpha"] = ((a + 1 / a) * math.cos(d) + 1j * (a - 1 / a) * math.sin(d)) / 2
    g["beta"] = ((a - 1 / a) * math.cos(d) - 1j * (a + 1 / a) * math.sin(d)) / 2
    g["n0"] = {(s, rx): (CH.KT * 10 ** (case.nf(s, rx) / 10) + (CH.E_AMP / CH.A_MIX) ** 2) * CH.FS * n * case.thermal for s in "HV" for rx in (0, 1)}
    g["n2"] = (CH.E_DRIVER ** 2 * CH.FS / CH.LSB ** 2 + 2 * CH.ADC_NOISE ** 2) * n * case.converter
    # can the baseband amplifier reach its rails? Only the leakage's steps could take it there
    g["offset"] = rng.choice((-1.0, 1.0), (2, 2)) @ np.array([1.0, 1j]) * CH.ADC_OFFSET * case.converter     # each converter's own offset, of either sign
    g["rails"] = {k: bool(np.abs(sf.ifft(v * g["h1"])).max() > 0.5 * CH.V_SAT / math.sqrt(2)) for k, v in g["leak_f"].items()}
    g["ints"] = D.integers()
    return g


def analog(g, s, rng, parts=("echo", "leak", "noise", "guests")):
    """One sweep (number s of the flight: even ones send H) as both converters' inputs, in their steps: (2 receivers, PERIOD) complex, I + jQ, sample 0 at the trigger."""
    case, n = g["case"], g["n"]
    sent, i = "HV"[s % 2], s // 2
    e = g["e"]["eh" if sent == "H" else "ev"]
    cn = lambda: (rng.standard_normal(n) + 1j * rng.standard_normal(n)) * math.sqrt(0.5)       # noqa: E731
    phi = phi_e = None
    on_leak, on_echo = "leak" in parts and g["osc_leak"].any(), "echo" in parts and g["osc_echo"].any()
    if on_leak or on_echo:
        w = rng.standard_normal(n // 2 + 1) + 1j * rng.standard_normal(n // 2 + 1)        # one oscillator: the leak and the echoes carry the same noise, each by its own delay
        w[0] = w[0].real * math.sqrt(2)
        w[-1] = w[-1].real * math.sqrt(2)
        if on_leak:
            phi = sf.irfft(w * g["osc_leak"], n)                        # radians: what is left of the oscillator's phase noise between the leak and the mixer's own input
        if on_echo:
            phi_e = sf.irfft(w * g["osc_echo"], n)                      # and between an echo and that input
    late = case.jitter * rng.choice((-1.0, 1.0)) if case.jitter else 0.0
    out = np.empty((2, n), np.complex128)
    for rx in (0, 1):
        x = np.zeros(n, np.complex128)
        if "echo" in parts and e is not None and case.echoes:
            k = g["bins"]
            x[k] = sf.fft(e[rx, i] * g["taper"]) * g["roll"] * g["power"]
            if late:
                x[k] *= np.exp(-2j * np.pi * sf.fftfreq(n, 1 / CH.FS)[k] * late)
            if phi_e is not None:
                x += sf.fft(sf.ifft(x) * 1j * phi_e)
        if "leak" in parts and case.leak:
            x += g["leak_f"][(sent, rx)]
            if phi is not None:
                x += sf.fft(g["leak"][(sent, rx)] * 1j * phi)
        if "guests" in parts and case.guests is not None:
            x += sf.fft(case.guests(s, rx))
        if case.iq:
            x = g["alpha"] * x + g["beta"] * np.conj(np.roll(x[::-1], 1))
        if "noise" in parts and case.thermal:
            x += cn() * math.sqrt(g["n0"][(sent, rx)])
        x *= g["h1"]
        if g["rails"][(sent, rx)]:                                      # the amplifier's rails, as a plain limit on each of I and Q
            v = sf.ifft(x)
            lim = CH.V_SAT
            x = sf.fft(np.clip(v.real, -lim, lim) + 1j * np.clip(v.imag, -lim, lim))
        x *= g["h2"][rx]
        if "noise" in parts and case.converter:
            x += cn() * math.sqrt(g["n2"])
        out[rx] = sf.ifft(x) + (g["offset"][rx] if "noise" in parts else 0)
    return out


def ddc_real(i, q, ints):
    """gateware/dsp/ddc_design.py's `ddc` without its rounding: the same oscillator, sums and taps on real numbers. checks.py holds it against the whole-number one."""
    taps, shift, cos = ints
    n = np.arange(len(i)) % D.NCO
    amp = 2 ** (D.NCO_BITS - 1) - 1
    x = (i + 1j * q) * (cos[n] - 1j * np.round(amp * np.sin(2 * np.pi * n / D.NCO))) / 2 ** D.MIX_SHIFT
    box = np.ones(D.R1)
    k = box
    for _ in range(D.ORDER - 1):
        k = np.convolve(k, box)
    v = np.convolve(x, k)[D.R1 - 1:len(x):D.R1] / 2 ** D.CIC_SHIFT
    z = np.convolve(v, taps)[:len(v)][D.R2 - 1::D.R2] / 2 ** shift
    return z, v


def _sweeps(job):
    """A worker's share: sweeps a to b through the converters and the FPGA. -> the recording's numbers and what was seen on the way."""
    a, b = job
    g = _G
    case = g["case"]
    iq = np.empty((b - a, CH.N_OUT, 4), np.float64 if case.exact else np.int16)
    over = np.zeros((b - a, 21, 4), np.int64)
    cut = np.zeros((b - a, 21), bool)
    power = np.zeros((b - a, 21, 2), np.uint64)
    top = np.zeros((b - a, 2))
    rms = np.zeros((b - a, 2))
    for s in range(a, b):
        y = analog(g, s, np.random.default_rng([case.seed, s]))     # one stream of random numbers for each sweep, whoever works it out
        for rx in (0, 1):
            if case.exact:
                z, _ = ddc_real(y[rx, :CH.N_IN].real, y[rx, :CH.N_IN].imag, g["ints"])
                iq[s - a, :, 2 * rx], iq[s - a, :, 2 * rx + 1] = z.real, z.imag
                continue
            i, q = np.rint(y[rx].real), np.rint(y[rx].imag)
            top[s - a, rx] = max(np.abs(i).max(), np.abs(q).max())
            rms[s - a, rx] = math.sqrt((i[:CH.N_IN] ** 2 + q[:CH.N_IN] ** 2).mean() / 2)
            lo, hi = -2 ** (CH.ADC_BITS - 1), 2 ** (CH.ADC_BITS - 1) - 1
            for c, v in ((2 * rx, i), (2 * rx + 1, q)):
                o = (v[:CH.N_IN] > hi) | (v[:CH.N_IN] < lo)
                if o.any():
                    over[s - a, :, c] = o.reshape(21, -1).sum(1)
            i, q = np.clip(i[:CH.N_IN], lo, hi).astype(np.int64), np.clip(q[:CH.N_IN], lo, hi).astype(np.int64)
            zi, zq, mi, mq = D.ddc(i, q, g["ints"])
            iq[s - a, :, 2 * rx], iq[s - a, :, 2 * rx + 1] = zi, zq
            cut[s - a] |= ((np.abs(zi) >= 32767) | (np.abs(zq) >= 32767)).reshape(21, -1).any(1)
            power[s - a, :, rx] = (mi * mi + mq * mq).reshape(21, -1).sum(1)   # the 480 samples at 10 MS/s that end with the packet's last: near enough to the Verilog's own window, not proven against it
    return a, iq, over, cut, power, top, rms


def run(case, workers=6, chunk=64, e=None):
    """The whole flight through the chain. -> dict: iq[sweep, sample, (I1, Q1, I2, Q2)], and what the converters saw."""
    global _G
    e = e if e is not None else ideal(case.r0, case.length, quiet=not case.echoes)
    _G = prepare(case, e)
    n = 2 * len(e["xh"])
    jobs = [(a, min(a + chunk, n)) for a in range(0, n, chunk)]
    if workers > 1:
        with multiprocessing.get_context("fork").Pool(workers) as pool:
            parts = pool.map(_sweeps, jobs, chunksize=1)
    else:
        parts = [_sweeps(j) for j in jobs]
    parts.sort(key=lambda p: p[0])
    cat = lambda k: np.concatenate([p[k] for p in parts])              # noqa: E731
    return dict(case=case, iq=cat(1), over=cat(2), cut=cat(3), power=cat(4), top=cat(5), rms=cat(6), xh=e["xh"], xv=e["xv"])


# ---------------------------------------------------------------- the recording
DTYPE = np.dtype(stream.HEAD + [("iq", "<i2", (stream.WORDS, 4))])     # the layout that stream.packets() reads with
T_FIRST = int(1.5 * CH.FS) + 12345                                      # the clock's count at the first trigger


def clock_rate():
    return CH.FS * (1 + CLOCK_ERROR)


def when(clock):
    """The true UTC second of the day at a count of the head's clock, in this made-up flight."""
    return T_DAY - 0.3713 + np.asarray(clock, float) / clock_rate()


def nmea(body):
    x = 0
    for ch in body.encode():
        x ^= ch
    return ("$%s*%02X\r\n" % (body, x)).encode()


def log_packets(c_end, where, off=0, more=()):
    """The log as the digitizer would send it: a pulse at every second of the satellites' clock, counted by the head's, and 80 ms later the receiver's two sentences for that
    second as its serial line brings them, eight bytes a record (gateware/rtl/pkt_log.v, serial_rec.v). more: other records, (clock, type, bytes), such as the motion sensor's (test_motion.py makes them).
    -> [(clock count at which the packet leaves, its bytes)]"""
    rec = list(more)
    first = int(math.ceil(float(when(0))))
    for k, sec in enumerate(range(first, int(math.floor(float(when(c_end)))) + 1)):
        c = int(round((sec - float(when(0))) * clock_rate()))
        rec.append((c, 1, (k + 1).to_bytes(4, "little")))
        x, y, _ = (float(v) for v in where(sec))
        hms = "%02d%02d%02d.00" % ((sec + off) // 3600, (sec + off) // 60 % 60, (sec + off) % 60)
        lat, lon = y / 1852.0, x / 1852.0                               # minutes of arc on a flat piece of the equator at longitude 0: nowhere
        pos = "%02d%07.4f,%s,%03d%07.4f,%s" % (abs(lat) // 60, abs(lat) % 60, "NS"[lat < 0], abs(lon) // 60, abs(lon) % 60, "EW"[lon < 0])
        text = nmea("GNRMC,%s,A,%s,%.3f,90.0,010127,,,R" % (hms, pos, R.V / 0.514444)) + nmea("GNGGA,%s,%s,4,20,0.6,%.3f,M,0.0,M,1.0,0000" % (hms, pos, R.H))
        c0 = c + int(0.08 * clock_rate())
        for j in range(0, len(text), 8):
            rec.append((c0 + j * 10 * 434, 4, text[j:j + 8]))
    rec.sort(key=lambda r: r[0])
    out, k, seq = [], 0, 0
    while k < len(rec):                                                 # a packet goes when it has 80 records, or 10 ms after its first
        j = k
        while j < len(rec) and j - k < stream.RECORDS and rec[j][0] - rec[k][0] < 500000:
            j += 1
        body = b"".join(bytes([typ, len(d)]) + (c & (1 << 48) - 1).to_bytes(6, "little") + d.ljust(8, b"\0") for c, typ, d in rec[k:j])
        p = np.zeros(1, DTYPE)
        p["magic"], p["type"], p["seq"], p["t"], p["n"] = 0x31525344, stream.LOG, seq, rec[k][0], j - k
        out.append((rec[k][0] + 500000, p.tobytes()[:64] + body.ljust(8 * stream.WORDS, b"\0")))
        k, seq = j, seq + 1
    return out


FAULTS = {"iq": "I and Q exchanged", "down": "the sweep's sign reversed (Q turned over, as a sweep that falls would give)", "late": "every sample one place late",
          "pol": "H and V exchanged in the packets' flags", "second": "the GNSS receiver's sentences name the second after"}


def write(res, path, lose=(), fault=None, flight=None):
    """The flight's packets to `path` through the recorder's own writer, and the track beside it as `path`.track. lose: numbers of packets left out, as a cable would.
    fault: one of FAULTS, planted for test_roundtrip.py. flight: a crooked one's (clock count of the first trigger, clocks of log after the last, the motion sensor's records):
    then no track is written, since nobody would know it. -> the recorder's own count of what it wrote."""
    assert fault is None or fault in FAULTS
    case, iq = res["case"], res["iq"]
    n = len(iq)
    p = np.zeros((n, 21), DTYPE)
    first, after, more = flight or (T_FIRST, int(1.2 * CH.FS), ())
    trig = first + CH.PERIOD * np.arange(n, dtype=np.int64)
    idx = np.arange(21)
    p["magic"], p["type"], p["n"] = 0x31525344, stream.SAMPLES, stream.WORDS
    p["seq"] = np.arange(n * 21).reshape(n, 21)
    p["sweep"] = (np.arange(n) + 1)[:, None]
    p["t_trig"] = trig[:, None]
    p["t"] = trig[:, None] + 2400 * idx                                 # as firmware/test/stand_in.py has it; the header's own delay is not modelled, and nothing reads it
    p["index"] = idx
    pol = np.where((np.arange(n) % 2 == 0) != (fault == "pol"), CH.ctrl.ANTENNA["H"], CH.ctrl.ANTENNA["V"])
    F = stream.FLAGS
    p["flags"] = np.array(stream.PLAIN)[None] | (pol << 6)[:, None] \
        | res["cut"] << F["clipped"] | (res["over"].sum(2) > 0) << F["over"]
    p["over"] = np.minimum(res["over"], 255)
    p["power1"], p["power2"] = res["power"][..., 0], res["power"][..., 1]
    p["rise"] = int(round(CH.T_LEAD * CH.FS))
    p["att_qdb"] = int(round(4 * case.att))
    p["status"] = np.where(idx == 20, 0x10, 0x50)                       # the amplifier on, LOCK; the last packet ends after the sweep, with the amplifier off
    q = (np.roll(iq, 1, axis=1) if fault == "late" else iq).reshape(n, 21, stream.WORDS, 4)
    p["iq"] = q[..., [1, 0, 3, 2]] if fault == "iq" else q * np.array([1, -1, 1, -1], q.dtype) if fault == "down" else q
    p = p.reshape(-1)
    c_end = int(trig[-1]) + after
    mid = RD.middle(CH.PLAN) * clock_rate()
    x0, v = res["xh"][0], (res["xv"][0] - res["xh"][0]) / (CH.PERIOD / clock_rate())
    t0 = float(when(first + mid))
    where = lambda t: (x0 + v * (t - t0), 0.0, R.H)                    # noqa: E731  a straight and steady flight, the tutorial's
    logs = log_packets(c_end, where, off=int(fault == "second"), more=more)
    disk = record.Disk(path)
    lose, k = set(lose), 0
    t_pkt = p["t"]
    edges = np.searchsorted(t_pkt, [c for c, _ in logs])
    last = 0
    for e, (_, body) in zip(list(edges) + [len(p)], logs + [(0, b"")]):
        block = p[last:e]
        if lose:
            keep = np.array([i not in lose for i in range(last, e)], bool)
            block = block[keep]
        disk.write(block.tobytes())
        disk.write(body)
        last = e
    disk.close()
    assert not disk.refused, "the recorder's memory was full"
    y = disk.tally
    told = dict(packets=y.n, log=y.log, lost=y.lost, dropped=y.dropped, written=disk.written)
    if flight:
        return told
    ts = np.arange(math.floor(float(when(0)) * 10) / 10, float(when(c_end)) + 0.2, 0.1)
    with open(path + ".track", "w") as f:
        f.write("# Where the antennas were: seconds of the UTC day, then metres along the flight, across it toward the scene, and up.\n"
                "# SIMULATED by processing/twin.py: the tutorial's straight flight at %.4f m/s, %g m up; the scene's middle lies %.3f m across.\n" % (v, R.H, scene_y(case.r0)))
        for t in ts:
            f.write("%.3f %.6f %.6f %.6f\n" % ((t,) + where(t)))
    return told


def make(case, path=None, workers=6, **kw):
    t = time.time()
    res = run(case, workers)
    path = path or os.path.join(CH.BUILD, case.name + ".rec")
    w = write(res, path, **kw)
    top = res["top"].max(0)
    full = 2 ** (CH.ADC_BITS - 1)
    print("%s: %d sweeps, %.0f s. Converters: largest number %d and %d of %d (%.1f and %.1f dB under full), rms %.1f and %.1f steps; %d samples over range, %d cut to 16 bits" % (
        os.path.basename(path), len(res["iq"]), time.time() - t, top[0], top[1], full, -20 * math.log10(top[0] / full), -20 * math.log10(top[1] / full),
        res["rms"][:, 0].mean(), res["rms"][:, 1].mean(), res["over"].sum(), res["cut"].sum()))
    print("    %d packets written by the recorder's Disk, %d of the log, %.0f MB; it counts %d lost" % (w["packets"], w["log"], w["written"] / 1e6, w["lost"]))
    return path, res


def main(argv):
    quiet = "quiet" in argv
    a = [float(v) for v in argv if v != "quiet"]
    r0, p, iso = (a + [300.0, 20.0, 57.0][len(a):])[:3]
    make(Case(r0, p, None if iso == 57 else iso, echoes=not quiet))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
