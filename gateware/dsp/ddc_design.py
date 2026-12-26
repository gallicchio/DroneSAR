#!/usr/bin/env python3
"""The digitizer's down-converter: its filter designed, its response said, its coefficients written for Verilog, and the same arithmetic in Python bit for bit.

    $EM gateware/dsp/ddc_design.py            designs, prints the response, writes gateware/rtl/ddc_coef.vh (numpy, scipy; 2 s)
    $EM gateware/dsp/ddc_design.py check      says whether that file is what this script writes

What it does to the echoes, step by step (gateware/rtl/ddc.v does the same):

    I + jQ at 50 MS/s     The echoes of a receiver stand on one side of zero, from 0.15 to 3.3 MHz. The other side holds only noise.
    times e^(-j 2 pi n/30)    Their middle, 1.667 MHz, goes to zero. 50 MHz / 30: the oscillator is a table of 30 numbers and has no error at all.
    CIC, order 5, by 5    Five running sums and five differences: a crude low-pass without a multiplier. 10 MS/s.
    FIR, 90 taps, by 3    A sharp low-pass, which also takes out the droop of the CIC. 3.333 MS/s, 16 + 16 bits.

Each sweep starts the chain anew at its trigger, so that a sample's place in the sweep never changes, though 55,000 clocks are no multiple of 15."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "rtl", "ddc_coef.vh")
FS, R1, R2, ORDER, TAPS, NCO = 50e6, 5, 3, 5, 90, 30
NCO_BITS, COEF_BITS = 16, 18                                                    # signed
MIX_SHIFT = NCO_BITS - 1 - 3                                                    # the mixer keeps 3 bits under the converter's last
CIC_SHIFT = 13                                                                  # 5^5 = 3125 of 8192: 17 bits are left, so that two samples added fit an 18-bit multiplier
OUT_GAIN = 4.0                                                                  # a converter's step is 4 of the output's: full scale 8191 -> 32764


def cic(f):
    """The CIC's response at f, 1 at zero."""
    x = np.pi * np.asarray(f, float) / FS
    with np.errstate(divide="ignore", invalid="ignore"):
        h = np.where(np.abs(np.sin(x)) < 1e-12, 1.0, np.sin(R1 * x) / (R1 * np.sin(x)))
    return np.abs(h) ** ORDER


def design(pass_to=1.45e6, stop_from=1.90e6, weight=8.0):
    """Least squares over the pass band (the CIC's droop inverted) and the stop band, symmetric taps."""
    fs = FS / R1
    fp, fz = np.linspace(0, pass_to, 400), np.linspace(stop_from, fs / 2, 800)
    f = np.concatenate([fp, fz])
    want = np.concatenate([1 / cic(fp), np.zeros(len(fz))])
    w = np.concatenate([np.ones(len(fp)), weight * np.ones(len(fz))])
    k = np.arange(TAPS // 2) + 0.5
    a = 2 * np.cos(2 * np.pi * np.outer(f / fs, k))
    half, *_ = np.linalg.lstsq(a * w[:, None], want * w, rcond=None)
    return np.concatenate([half[::-1], half])


def integers():
    """(taps as integers, the shift after the sum, the oscillator's 30 cosines)."""
    h = design()
    gain = (5 ** ORDER / 2 ** CIC_SHIFT) * 8 / OUT_GAIN                         # what the chain before has done to a step, over what is asked at the end
    h = h / gain
    shift = int(np.floor(np.log2((2 ** (COEF_BITS - 1) - 1) / np.max(np.abs(h)))))
    amp = 2 ** (NCO_BITS - 1) - 1
    return np.round(h * 2 ** shift).astype(int), shift, np.round(amp * np.cos(2 * np.pi * np.arange(NCO) / NCO)).astype(int)


def response(h, shift, f):
    """The whole chain's response at the baseband frequency f (after the mixer), 1 = OUT_GAIN."""
    k = np.arange(TAPS) - (TAPS - 1) / 2
    fir = np.abs(np.exp(-2j * np.pi * np.outer(np.asarray(f) / (FS / R1), k)) @ h) / 2 ** shift
    return fir * cic(f) * (5 ** ORDER / 2 ** CIC_SHIFT) * 8 / OUT_GAIN


def ddc(i, q, h=None, down=True):
    """The arithmetic of gateware/rtl/ddc.v on whole numbers: i, q at 50 MS/s from the sweep's first sample on; returns (I, Q) at 3.333 MS/s, clipped to 16 bits,
    and the CIC's output (for the power sums)."""
    taps, shift, cos = integers() if h is None else h
    i, q = np.asarray(i, dtype=np.int64), np.asarray(q, dtype=np.int64)
    n = np.arange(len(i)) % NCO
    c, s = cos[n].astype(np.int64), np.round((2 ** (NCO_BITS - 1) - 1) * np.sin(2 * np.pi * n / NCO)).astype(np.int64)
    if not down:
        s = -s
    half = 1 << (MIX_SHIFT - 1)
    x = [(i * c + q * s + half) >> MIX_SHIFT, (q * c - i * s + half) >> MIX_SHIFT]     # (i + jq)(c - js)
    out, mid = [], []
    for v in x:
        for _ in range(ORDER):
            v = np.cumsum(v)
        v = v[R1 - 1::R1]
        for _ in range(ORDER):
            v = np.diff(v, prepend=0)
        v = (v + (1 << (CIC_SHIFT - 1))) >> CIC_SHIFT
        mid.append(v)
        z = np.convolve(v, taps)[:len(v)]
        z = z[R2 - 1::R2]
        out.append(np.clip((z + (1 << (shift - 1))) >> shift, -32768, 32767))
    return out[0], out[1], mid[0], mid[1]


DELAY = 14 - ORDER * (R1 - 1) / 2 - 5 * (TAPS - 1) / 2                         # output k belongs to the input sample 15 k + DELAY (-218.5) after the sweep's first


def text():
    taps, shift, cos = integers()
    sin = np.round((2 ** (NCO_BITS - 1) - 1) * np.sin(2 * np.pi * np.arange(NCO) / NCO)).astype(int)
    lit = lambda v, b: "%s%d'sd%d" % ("-" if v < 0 else "", b, abs(v))
    o = ["// Written by gateware/dsp/ddc_design.py; change that and not this.", "localparam integer DDC_SHIFT = %d;" % shift,
         "function signed [%d:0] ddc_cos(input [4:0] n);" % (NCO_BITS - 1), "    case (n)"]
    o += ["        5'd%d: ddc_cos = %s;" % (k, lit(v, NCO_BITS)) for k, v in enumerate(cos)] + ["        default: ddc_cos = 0;", "    endcase", "endfunction"]
    o += ["function signed [%d:0] ddc_sin(input [4:0] n);" % (NCO_BITS - 1), "    case (n)"]
    o += ["        5'd%d: ddc_sin = %s;" % (k, lit(v, NCO_BITS)) for k, v in enumerate(sin)] + ["        default: ddc_sin = 0;", "    endcase", "endfunction"]
    o += ["// tap k of 90 (k = 0 to 44; the other 45 are the same backwards): k = 3 j + m, for multiplier m at step j", "function signed [%d:0] ddc_tap(input [5:0] k);" % (COEF_BITS - 1), "    case (k)"]
    o += ["        6'd%d: ddc_tap = %s;" % (k, lit(v, COEF_BITS)) for k, v in enumerate(taps[:TAPS // 2])] + ["        default: ddc_tap = 0;", "    endcase", "endfunction"]
    return "\n".join(o) + "\n"


def main():
    taps, shift, cos = integers()
    if "check" in sys.argv:
        same = os.path.exists(OUT) and open(OUT).read() == text()
        print("ddc_coef.vh %s" % ("is what the design gives: all ok" if same else "is NOT what the design gives: run gateware/dsp/ddc_design.py"))
        return not same
    db = lambda v: 20 * np.log10(np.maximum(v, 1e-9))
    mid = FS / NCO / 1e6
    f = np.linspace(-1.45e6, 1.45e6, 2901)
    p = db(response(taps, shift, f))
    print("pass band %.2f to %.2f MHz of echo (%.0f to %.0f m): %.3f to %.3f dB" % (mid - 1.45, mid + 1.45, (mid - 1.45) / 1.767e-3, (mid + 1.45) / 1.767e-3, p.min(), p.max()))
    for e in (0.10, 0.15, 0.20, 3.13, 3.2, 3.3):
        print("  at %.2f MHz: %6.2f dB" % (e, db(response(taps, shift, [(e - mid) * 1e6]))[0]))
    # everything that folds onto the pass band: offsets of whole multiples of 3.333 MHz
    fo = FS / R1 / R2
    worst = max((db(response(taps, shift, [x + k * fo]))[0], x + k * fo) for k in range(-7, 8) if k for x in np.linspace(-1.40e6, 1.40e6, 141))
    print("what folds onto 0.27 to 3.07 MHz is %.1f dB down or more (worst at %.2f MHz of echo)" % (-worst[0], worst[1] / 1e6 + mid))
    # the integers' own error: a tone, and noise
    n = np.arange(55000)
    for a, e in ((8000, 1.0e6), (100, 1.0e6), (8000, -1.0e6)):
        i, q = np.round(a * np.cos(2 * np.pi * e / FS * n)), np.round(a * np.sin(2 * np.pi * e / FS * n))
        x, y, *_ = ddc(i, q)
        z = (x + 1j * y)[40:]
        w = np.blackman(len(z))
        s = np.abs(np.fft.fft(z * w)) / w.sum()
        k = np.argmax(s)
        rest = np.delete(s, [(k + d) % len(s) for d in range(-4, 5)])
        print("  a tone of %5d steps at %+.1f MHz comes out as %8.1f (x4: %.0f), the largest other line %.0f dB under it" % (a, e / 1e6, s[k], 4 * a, db(s[k] / rest.max())))
    print("%d taps of %d bits, the largest %d, sum's shift %d" % (TAPS, COEF_BITS, np.abs(taps).max(), shift))
    open(OUT, "w").write(text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
