#!/usr/bin/env python3
"""DroneSAR-C's level plan: every stage of the transmit, LO and receive chains, from data sheets.

    python3 sim/level_plan.py           prints the tables as Markdown (standard library only)

COMPUTED, NOT MEASURED. Gains and noise figures are the data sheets' typical values near 5.8 GHz;
line losses and the 0402 pads are estimates and say so. Three questions it answers:

1. Does each stage get the level it needs, and stay under its limit, from the VCO to the antenna?
2. How strong may the transmitter's leakage be before a receiver compresses?
3. What sets the noise floor, against leakage noise and against the converter?
"""
import math

K_T = -173.98                       # dBm/Hz at 290 K


def db(x):
    return 10 * math.log10(x)


def undb(x):
    return 10 ** (x / 10)


def par(*r):
    return 1 / sum(1 / x for x in r)


LNA_P1 = 17.5                       # QPL9503, dBm at 5.9 GHz, off its curve: 20 at 5 GHz, 18 at 5.8, 17.1 at 6
FIN_TAP, FIN_SHUNT, JACK_TAP = 91.0, 49.9, 270.0


def tap(jack):
    """(what the two taps take from the line, dB; from the line's level to the power in a 50 ohm Fin pin, dB)."""
    fin = FIN_TAP + par(FIN_SHUNT, 50)
    load = par(50, fin, JACK_TAP + 50) if jack else par(50, fin)
    return 20 * math.log10(2 * load / (50 + load)), 20 * math.log10(par(FIN_SHUNT, 50) / fin)


TAPS_DB = tap(False)[0]
# name, gain dB, output P1dB dBm (None: not a limit), maximum input dBm, source
SYNTH = [
    ("VCO, HMC431LP4E", 2.0, None, None, "data sheet table: +2 typ, -1 min"),
    ("6 dB pad", -6.0, None, None, "three 0402 resistors; isolates the VCO from its load (pulling 9 MHz pp)"),
    ("buffer, QPL9503", 21.6, LNA_P1, 30.0, "data sheet: gain at 5.5 GHz, P1dB at 5.9 read off its curve (18 at 5.8)"),
    ("band-pass, DEA165538BT-2263A1", -0.6, None, 31.0, "data sheet: 0.63 typ, 5150-5925 MHz"),
    ("taps to the synthesizer and the bench jack", TAPS_DB, None, None, "computed: 91 ohm into 49.9 beside a 50 ohm pin; jack open"),
    ("resistive splitter", -6.0, None, None, "three 16.5 ohm; loses 6 dB, needs no quarter waves"),
]
LO = [
    ("resistive splitter, receiver 1 / 2", -6.0, None, None, ""),
    ("lines and balun, HHM1907B1", -1.3, None, None, "0.8 dB balun, 0.5 dB line (estimate)"),
]
TX = [
    ("8 dB pad", -8.0, None, None, "keeps the PA's input under its +5 dBm limit in every state"),
    ("step attenuator, PE43711, at 0 dB", -2.4, None, 28.0, "0 to 31.75 dB in 0.25 dB; loss 2.4 typ, 2.8 max at 4 to 6 GHz"),
    ("PA, QPA9501", 32.0, 33.0, 5.0, "data sheet, 5.8 GHz: gain 29.5 to 36, P1dB 29.5 min, 33 typ"),
    ("low-pass, LFCN-6000", -0.75, None, 39.0, "data sheet, 6 GHz"),
    ("four-way switch, PE42442", -1.9, None, 33.0, "data sheet, 6 GHz: 1.90 typ, 2.35 max"),
    ("line and jack", -0.4, None, None, "estimate"),
]
# name, gain dB, noise figure dB, output P1dB dBm, source
RX = [
    ("jack, line, calibration tap", -0.4, 0.4, None, "estimate"),
    ("band-pass, DEA165538BT-2263A1", -0.63, 0.63, None, "data sheet"),
    ("low-noise amplifier, QPL9503", 21.6, 0.95, LNA_P1, "data sheet, 5.5 GHz; P1dB at 5.9"),
    ("line and balun, HHM1907B1", -1.0, 1.0, None, "0.8 dB balun, 0.2 dB line"),
    ("demodulator, ADL5380", 5.8, 15.5, 8.2 + 5.8, "data sheet, 5.8 GHz table; 18.9 dB beside a -5 dBm blocker"),
]
IF_GAIN_DB = 28.5                   # from the demodulator's open-circuit voltage: 5.1 k over 150 + 25 ohm is 29.3 dB; 49.9 into 536 ohm at the output takes 0.8
MIX_OPEN = 20 * math.log10(500.0 / 450.0)   # its 5.8 dB is measured into 450 ohm behind its own 50 (data sheet page 4, conditions): open circuit is 0.9 dB more
# its noise figure beside a strong signal: data sheet figure 40 (5800 MHz), read off the curve; the -5 dBm point is also in the table
MIX_NF = ((-30.0, 15.5), (-17.0, 15.5), (-13.0, 16.0), (-10.0, 16.7), (-7.0, 17.8), (-5.0, 18.9), (-3.0, 19.7))
# s by which the leakage arrives later than the mixers' own oscillator. AN ESTIMATE, 3 to 5 ns: about 0.4 ns of board to the transmit jack, 0.4 in the transmitter's filters,
# 0.2 in each lead, 0.3 in each panel's feed, 0.7 across the 216 mm of air, 0.8 in the receiver's band-pass, 0.3 on to the mixers, less the oscillator's own 0.3. The
# longer end is taken: it is the worse for the synthesizer's noise. One number for the tutorials (tutorial/circuit_numbers.py) and the chain's model (processing/chain.py).
TAU_LEAK = 5e-9
PLL_1MHZ = -115.0                   # dBc/Hz, sim/pll_sweep.py with the clock at its data sheet's limit (-117 with the clock first assumed)


def mix_nf(p):
    """The demodulator's noise figure with `p` dBm of leakage at its input."""
    pts = MIX_NF
    if p <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if p <= x1:
            return y0 + (y1 - y0) * (p - x0) / (x1 - x0)
    return pts[-1][1] + (p - pts[-1][0]) * 0.4
AMP_EN = 3.6e-9                     # V/rtHz at the IF amplifier's input: THS4541 2.2, its 150 ohm resistors 2.2, current
# The converter stands on the second board, behind a driver with a gain of a quarter (docs/DIGITIZER.md says why a quarter). sim/digitizer_frontend.py is the model of
# that input and the script to ask; three of its results for the middle of the band are kept here as numbers, so that this script still needs only the standard library.
# Until 2026-12-28 the header's voltage was held against the converter's range as if nothing stood between them: strong echoes came out 12 dB nearer to full scale than
# they are, and the second board's noise as 0.04 dB where it is 0.2 (found by the review of the whole chain, docs/reviews/2026-12-28-chain.md).
DIGI_GAIN = 0.248                   # header pair to converter pins at 0.7 MHz (digitizer_frontend.leg: 0.2242 of the voltage behind the head's 50 ohm, and 0.9026 of that is at the header)
DRIVER_EN = 12e-9                   # V/rtHz at the converter's pins from its driver and the resistors round it (digitizer_frontend.noise)
ADC_FS_PK, ADC_SNR, ADC_FS = 1.0, 75.4, 50e6      # +-1 V at its pins; 0.98 LSB rms of 14 bits, the AD9251's input-referred noise; 50 MS/s


def chain(title, start, stages, first=None):
    print("\n**%s**\n\n| stage | gain, dB | level after it, dBm | under its 1 dB point by | source |\n|---|---|---|---|---|" % title)
    p = start
    for name, g, p1, mx, src in stages:
        pin = p
        if p is None:
            p = g
            gs = ""
        else:
            p = p + g
            gs = "%+.1f" % g
        if p1 is not None and p > p1 - 0.5:
            p = min(p, p1)
        room = "" if p1 is None else "%.1f dB" % (p1 - p)
        note = src
        if mx is not None and pin is not None:
            note += "; input %.1f, limit %.0f dBm" % (pin, mx)
        print("| %s | %s | %.1f | %s | %s |" % (name, gs, p, room, note))
    return p


def cascade(stages):
    f, g = 1.0, 1.0
    for _, gain, nf, _, _ in stages:
        f += (undb(nf) - 1) / g
        g *= undb(gain)
    return db(f), db(g)


def main():
    print("## Level plan\n\nComputed by `sim/level_plan.py` from data sheets' typical values. Nothing is measured.")
    split = chain("Synthesizer", None, SYNTH)
    lo = chain("LO, to each demodulator", split, LO)
    print("\nThe ADL5380 is specified at 0 dBm of LO.")
    print("\n| into the synthesizer's Fin, which takes -5 to +5 dBm | bench jack open | with 50 ohm on it |\n|---|---|---|")
    line = min(SYNTH[0][1] + SYNTH[1][1] + SYNTH[2][1], LNA_P1) + SYNTH[3][1]
    for name, lost in (("typical", 0.0), ("oscillator at its minimum, 3 dB down", 3.0)):
        print("| %s | %+.1f dBm | %+.1f dBm |" % ((name,) + tuple(line - lost + sum(tap(j)) for j in (False, True))))
    chain("Transmit, attenuator at 0 dB", split, TX)
    print("\n| attenuator | PA output | at the antenna jack | at the jack |\n|---|---|---|---|")
    after = sum(s[1] for s in TX[3:])
    drive = split + TX[0][1] + TX[1][1]
    for a in (0, 2, 4, 6, 8, 10, 14, 20, 31.75):
        lin = drive - a + TX[2][1]
        # a soft limiter with 1 dB of compression at P1dB (Rapp, p = 2)
        psat = TX[2][2] + 1.5
        out = lin - 10 / 4 * math.log10(1 + 10 ** ((lin - psat) * 4 / 10 / 1.0 * 0.5 * 2 / 2))
        print("| %.2f dB | %.1f dBm | %.1f dBm | %.0f mW |" % (a, out, out + after, undb(out + after)))
    worst = 3.5 - 6 + 22.5 - 0.4 - 1.2 - 6 - 8 - 1.6
    print("\nHottest PA input the tolerances allow: about %.1f dBm (limit +5)." % worst)

    print("\n**Receive**\n\n| stage | gain, dB | noise figure, dB | source |\n|---|---|---|---|")
    for n, g, nf, _, src in RX:
        print("| %s | %+.1f | %.1f | %s |" % (n, g, nf, src))
    nf, g = cascade(RX)
    blk = [s if "ADL5380" not in s[0] else (s[0], s[1], 18.9, s[3], s[4]) for s in RX]
    nfb, _ = cascade(blk)
    # Each of I and Q carries the noise of BOTH sidebands, so twice the power that one sideband's kT F G would give. (I + jQ puts the two
    # sidebands back on opposite sides of zero, which is why an I/Q receiver has no image noise; one output alone has it.)
    vn = math.sqrt(2 * undb(K_T + nf + g + MIX_OPEN) * 1e-3 * 50) * 1e9
    print("| **to the demodulator's outputs** | **%+.1f** (%+.1f unloaded) | **%.1f** (%.1f with -5 dBm of leakage at the demodulator) | noise on I or on Q, "
          "unloaded: %.1f nV/rtHz |" % (g, g + MIX_OPEN, nf, nfb, vn))
    nf_amp = db(1 + (AMP_EN * 1e9 / vn) ** 2)
    at_header = math.hypot(vn, AMP_EN * 1e9) * 10 ** (IF_GAIN_DB / 20)
    second = math.hypot(adc_noise(), DRIVER_EN * 1e9)
    print("\nThe IF amplifier adds %.2f dB. After %.1f dB of IF gain the noise is **%.0f nV/rtHz across a pair at the header** (half on a bench "
          "jack, which has one leg). The second board takes a quarter of that voltage to its converter: %.0f nV/rtHz there, beside %.0f of its own "
          "(the converter's %.0f and its driver's %.0f), so it adds %.2f dB.\nJack to header: **%.1f dB**." % (
              nf_amp, IF_GAIN_DB, at_header, at_header * DIGI_GAIN, second, adc_noise(), DRIVER_EN * 1e9,
              db(1 + (second / (at_header * DIGI_GAIN)) ** 2), g + MIX_OPEN + IF_GAIN_DB))

    print("\n**Leakage**: the transmitter heard directly by a receive antenna, 50 dB down.\n\n"
          "| at the transmit jack | at the receive jack | LNA output (P1dB %.1f) | demodulator input (P1dB 8.2) | its output, peak (limit about 1 V) |\n|---|---|---|---|---|" % LNA_P1)
    for ptx in (30, 28, 24, 20):
        leak = ptx - 50.0
        lna = leak + sum(s[1] for s in RX[:3])
        dem = lna + RX[3][1]
        vpk = math.sqrt(undb(dem + RX[4][1]) * 1e-3 * 50 * 2)
        print("| %d dBm | %.0f dBm | %.1f dBm, %.0f dB under | %.1f dBm, %.0f dB under | %.2f V |" % (ptx, leak, lna, LNA_P1 - lna, dem, 8.2 - dem, vpk))
    print("\nIsolation at which the demodulator is 3 dB under compression with 28 dBm transmitted: %.0f dB."
          % (28 + sum(s[1] for s in RX[:4]) - (8.2 - 3)))

    print("\n**Which noise wins.** Two things rise with the transmitter's power: the demodulator's own noise beside the leakage (its figure 40), "
          "and the synthesizer's noise carried in on the leakage (%.0f dBc/Hz at 1 MHz, `sim/pll_sweep.py`), less what cancels because both "
          "mixer inputs carry it: 4 sin^2(pi f tau). Leakage 50 dB down:\n" % PLL_1MHZ)
    print("| at the transmit jack | at the demodulator | its noise figure | receiver | with the leakage's noise, 3 ns late | 5 ns | 10 ns |\n|---|---|---|---|---|---|---|")
    for ptx in (28, 24, 20):
        pm = ptx - 50.0 + sum(s[1] for s in RX[:4])
        f = cascade([s if "ADL5380" not in s[0] else (s[0], s[1], mix_nf(pm), s[3], s[4]) for s in RX])[0]
        c = []
        for tau in (3e-9, 5e-9, 10e-9):
            n = ptx - 50 + PLL_1MHZ + db(4 * math.sin(math.pi * 1e6 * tau) ** 2)
            c.append("%.1f dB" % (f + db(1 + undb(n - (K_T + f)))))
        print("| %d dBm | %.1f dBm | %.1f dB | %.1f dB | %s |" % (ptx, pm, mix_nf(pm), f, " | ".join(c)))
    print("\nSo the isolation to ask of the antennas is not one number: **the power in dBm plus 32 dB** keeps the leakage's noise 6 dB under the "
          "receiver's own at 5 ns and the demodulator on the flat part of its curve.")

    print("\n**What it costs to have less** (noise figure with everything the leakage brings, dB; the pod's leads make it 3 to 4 ns, an estimate):\n")
    isos = (42, 46, 49.6, 52, 56, 60, 67)
    print("| at the transmit jack | late by | " + " | ".join("%g dB apart" % i for i in isos) + " |\n|---|---|" + "---|" * len(isos))
    for ptx in (28, 24, 20):
        for tau in (3e-9, 4e-9, 5e-9):
            print("| %d dBm | %.0f ns | " % (ptx, tau * 1e9) + " | ".join("%.1f" % leaky(ptx, i, tau) for i in isos) + " |")

    print("\n**The IF band.** Beat frequency is 265 Hz for each ns of delay, 1.77 kHz for each metre.\n\n"
          "| echo | beat | high-pass (poles at 91 and 82 kHz) | low-pass (one pole at 5.6 MHz) |\n|---|---|---|---|")
    for nme, fb in (("leakage, 5 ns", 1.3e3), ("calibration path, 2 ns", 530.0), ("50 m", 88e3), ("110 m, straight down", 194e3),
                    ("300 m", 530e3), ("1000 m", 1.77e6), ("1500 m", 2.65e6)):
        hp = -high_pass(fb)
        lp = -db(1 + (fb / 5.57e6) ** 2)
        print("| %s | %.1f kHz | %.1f dB | %.1f dB |" % (nme, fb / 1e3, hp, lp))

    print("\n**Strong echoes at the converter** (28 dBm, 10 dBi antennas, %.1f dB from jack to header, and %.2f of the header's voltage at the converter):\n" % (
        g + MIX_OPEN + IF_GAIN_DB, DIGI_GAIN))
    print("| target | at the receive jack | at the header, peak | at the converter, peak | of its full scale |\n|---|---|---|---|---|")
    lam = 299792458.0 / 5.7875e9
    for nme, r, sig in (("ground, -10 dB, 130 m by 100 m of it", 150, 1300.0), ("30 cm corner, 12.6 m2", 300, 12.6),
                        ("large building, 10,000 m2", 150, 1e4), ("large building, 10,000 m2", 500, 1e4)):
        pr = db(undb(28) * 100 * lam ** 2 * sig / ((4 * math.pi) ** 3 * r ** 4))
        f = 1.77e3 * r
        h = -high_pass(f)
        v = math.sqrt(undb(pr + g + MIX_OPEN + IF_GAIN_DB + h) * 1e-3 * 50 * 2)
        print("| %s at %d m | %.0f dBm | %.0f mV | %.1f mV | %.0f dB |" % (nme, r, pr, v * 1e3, v * DIGI_GAIN * 1e3, 20 * math.log10(v * DIGI_GAIN / ADC_FS_PK)))


HIGH_PASS = 1 / (2 * math.pi * (150.0 + 25.0) * 10e-9), 1 / (2 * math.pi * (49.9 + 536.0) * 3.3e-9)       # Hz: 10 nF, 150 ohm and the mixer's 25; 3.3 nF, 49.9 and 536 ohm (head/gen/circuit.py)


def high_pass(f):
    """dB that the two high-pass poles of the baseband take off a tone. (Until 2026-12-29 two poles at 90 kHz stood for them, which says 0.7 dB too much.)"""
    return sum(db(1 + (h / f) ** 2) for h in HIGH_PASS)


def leaky(ptx, isolation, tau):
    """The receiver's noise figure beside its own transmitter: the demodulator's, noisier beside a strong signal, and the synthesizer's noise that does not cancel."""
    pm = ptx - isolation + sum(s[1] for s in RX[:4])
    f = cascade([s if "ADL5380" not in s[0] else (s[0], s[1], mix_nf(pm), s[3], s[4]) for s in RX])[0]
    n = ptx - isolation + PLL_1MHZ + db(4 * math.sin(math.pi * 1e6 * tau) ** 2)
    return f + db(1 + undb(n - (K_T + f)))


def adc_noise():
    return ADC_FS_PK / math.sqrt(2) / 10 ** (ADC_SNR / 20) / math.sqrt(ADC_FS / 2) * 1e9


if __name__ == "__main__":
    main()
