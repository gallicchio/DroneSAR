"""The signal chain as designed, from the antenna jack to the numbers in a recording: every figure taken from the repository's own scripts and named with its source.
COMPUTED, NOT MEASURED: no head, no digitizer and no antenna exists yet.

    python3 processing/chain.py            the chain's numbers, and what each frequency and distance meets on its way

twin.py makes recordings with it; reader.py takes its response out of them again. Nothing here is a second copy of a number: change the script that owns it.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.environ.get("PROCESSING_BUILD", os.path.join(HERE, "build"))    # scratch: recordings, images, the compiler's cache. git ignores it
os.makedirs(BUILD, exist_ok=True)
for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "6")
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(BUILD, "numba"))     # our own, so that nothing is written beside the tutorial's scripts
for _p in ("tutorial", "sim", os.path.join("gateware", "dsp"), "firmware"):
    _p = os.path.join(ROOT, _p)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np                                      # noqa: E402

import ddc_design as D                                  # noqa: E402  gateware/dsp: the down-converter, bit for bit (gateware/test/test_ddc.py holds it against the Verilog)
import digitizer_frontend as DF                         # noqa: E402  sim: the digitizer from the head's pair to the converter
import level_plan as L                                  # noqa: E402  sim: gains, noise figures, the baseband's parts
import pll_sweep as PLL                                 # noqa: E402  sim: the synthesizer's phase noise
import system_budget as B                               # noqa: E402  sim: the sweep, the flight
from dronesar_head import ctrl, lmx2491                 # noqa: E402  firmware: the sweep as the registers make it; which throw is H and which V
from dronesar_rec import stream                         # noqa: E402  firmware: the recording's format

C = B.C
KT = B.K * B.T0                                         # W/Hz at 290 K

# ---------------------------------------------------------------- time: the head's clock, the trigger, the sweep
FS = D.FS                                               # 50 MS/s, the head's clock (docs/HEAD_INTERFACE.md, "Clock")
PERIOD = 55000                                          # clocks from trigger to trigger: 1100 us (gateware/README.md: "exactly 55,000 clocks apart")
THIN = D.R1 * D.R2                                      # one sample in 15 is kept
FS_OUT = FS / THIN                                      # 3.333 MS/s in the recording
F_NCO = FS / D.NCO                                      # 1.667 MHz: the middle of what is kept
N_OUT = stream.WORDS * 21                               # 3360 samples of a sweep: 21 packets of 160 (firmware/dronesar_rec/record.py)
N_IN = N_OUT * THIN                                     # 50400 clocks of each period go through the down-converter
SWEEP = lmx2491.Sweep()                                 # the registers: 20 us of lead-in, 980 us with the flag up, 31.25 us back
T_LEAD = SWEEP.lead * (2 if SWEEP.two_cycles else 1) / SWEEP.f_pd            # s
T_LINEAR = SWEEP.linear * (2 if SWEEP.two_cycles else 1) / SWEEP.f_pd        # s
T_BACK = SWEEP.back / SWEEP.f_pd                        # s
# the amplifier and the attenuator about a sweep, seconds from the trigger (gateware/README.md, "What the controller does, and when")
T_PA_ON, T_ATT_SET, T_ATT_BACK, T_PA_OFF, T_ATT_SETTLE = -12e-6, -8e-6, 1003e-6, 1006e-6, 1.6e-6
ATT_REST = 31.75                                        # dB, where the attenuator waits between sweeps
ATT_FOR = {20.0: 8.0, 24.0: 4.0}                        # dB of attenuator for 100 and 250 mW at the jack (docs/SYSTEM.md, "The levels")


class Ramp:
    """A sweep as the processing needs it: the frequency at the trigger, the slope, and the part of it that an image may use."""

    def __init__(self, f0, slope, lead=T_LEAD, linear=T_LINEAR, name=""):
        self.f0, self.slope, self.lead, self.linear, self.name = f0, slope, lead, linear, name

    def at(self, t):
        return self.f0 + self.slope * t


REGISTERS = Ramp(SWEEP.start_hz(), SWEEP.slope_hz_per_s(), name="the synthesizer's registers (firmware/dronesar_head/lmx2491.py)")
PLAN = Ramp(B.P["f_lo"], (B.P["f_hi"] - B.P["f_lo"]) / B.P["t_sweep"], name="the plan's round numbers (sim/system_budget.py), which the tutorial uses")

# ---------------------------------------------------------------- the receiver, jack to header (sim/level_plan.py)
NF_RX, G_RF = L.cascade(L.RX)                           # 2.9 dB and 25.4 dB to the demodulator's output into its rated load
R_IN = 150.0 + 25.0                                     # ohm: R_x0y and half the demodulator's 50 ohm of output (head/gen/circuit.py, if_amplifier)
C_IN, R_FB, C_FB = 10e-9, 5.1e3, 5.6e-12                # its first high-pass capacitor, the feedback resistor and the capacitor across it (the same)
F_HP1 = 1 / (2 * math.pi * C_IN * R_IN)                 # 91 kHz
F_LP1 = 1 / (2 * math.pi * R_FB * C_FB)                 # 5.6 MHz
assert abs(F_LP1 / DF.HEAD_POLE - 1) < 0.01             # the digitizer's script counts the same pole
A_MIX = math.sqrt(2 * 50.0) * 10 ** ((G_RF + L.MIX_OPEN) / 20)             # volts of I + jQ at the demodulator's open output for one root-watt at the jack
G_IF = R_FB / R_IN                                      # 29.3 dB
V_SAT = 2 * 2.3                                         # V between the legs: the baseband amplifier at its rails (docs/HEAD_INTERFACE.md: +-2.3 V a leg)
E_AMP = L.AMP_EN                                        # V/rtHz at the baseband amplifier's input, its own noise
# ---------------------------------------------------------------- the converter (datasheets/ad9251.txt; docs/DIGITIZER.md)
ADC_BITS, ADC_SPAN = 14, 2.0                            # 2 V peak to peak between the legs
LSB = ADC_SPAN / 2 ** ADC_BITS                          # 122 uV
ADC_SNR = 74.3                                          # dBFS, the data sheet's typical at 9.7 MHz; its input-referred noise is 0.98 LSB rms, which alone would be 75.4
ADC_NOISE = math.sqrt((2 ** (ADC_BITS - 1) / math.sqrt(2) / 10 ** (ADC_SNR / 20)) ** 2 - 1 / 12)    # LSB rms before rounding, so that rounding makes the data sheet's figure
E_DRIVER = float(DF.noise(DF.VAL)[2])                   # V/rtHz at the converter: the digitizer's own amplifier and resistors
ADC_OFFSET = 0.001 * 2 ** ADC_BITS                      # steps: the converter's offset error, 0.1 % of its span typical, 0.7 % at most (data sheet)
# ---------------------------------------------------------------- the leakage (antenna/PANEL_NUMBERS.md, docs/MECHANICS.md)
ISOLATION = {("H", "H"): 63.4, ("V", "H"): 67.0, ("H", "V"): 70.2, ("V", "V"): 56.8}       # dB (who sends, who hears), the pod solved whole with its fence, 2026-12-28
TAU_LEAK = L.TAU_LEAK                                   # s: the leak's delay against the mixers' own oscillator. AN ESTIMATE, 3 to 5 ns, kept in sim/level_plan.py with its sum (4 ns here until 2026-12-28)
LEAD_LOSS = 0.25                                        # dB in each antenna lead with its two plugs (docs/MECHANICS.md: 0.05 to 0.09 in the cable, a tenth a plug: an estimate)
LOOP = PLL.Loop()                                       # the loop as drawn


def phase_noise(f):
    """The synthesizer's phase noise as a power ratio per Hz at the offset f, Hz (sim/pll_sweep.py, in the middle of the band)."""
    f = np.maximum(np.abs(np.asarray(f, float)), 100.0)
    return 10 ** (PLL.noise(LOOP, f)["total"] / 10)


def leak_noise(f, tau=TAU_LEAK):
    """What is left of that noise on the leakage after the mixer: both of its inputs carry it, `tau` apart, and it cancels but for 4 sin^2(pi f tau)."""
    return phase_noise(f) * 4 * np.sin(np.pi * np.asarray(f, float) * tau) ** 2


def noise_figure(leak_dbm):
    """The receiver's noise figure, dB, with so much leakage at its jack: the demodulator is noisier beside a strong signal (sim/level_plan.py, its figure 40)."""
    pm = leak_dbm + sum(s[1] for s in L.RX[:4])
    return L.cascade([s if "ADL5380" not in s[0] else (s[0], s[1], L.mix_nf(pm), s[3], s[4]) for s in L.RX])[0]


# ---------------------------------------------------------------- responses, all as complex numbers at a baseband frequency f in Hz (of either sign)
def _safe(f):
    f = np.asarray(f, float)
    return np.where(f == 0, 1.0, f)


def h_if(f, f_hp=F_HP1, f_lp=F_LP1):
    """The head's baseband amplifier: demodulator's open output to the amplifier's output. The first high-pass, the gain, the one low-pass pole."""
    f = np.asarray(f, float)
    return np.where(f == 0, 0.0, G_IF * (1j * f / f_hp) / (1 + 1j * f / f_hp) / (1 + 1j * f / f_lp))


def h_digitizer(f, parts=None):
    """From the amplifier's output on the head to the converter's pins: the head's 50 ohm, 3.3 nF and 536 ohm (the second high-pass), the digitizer's
    driver at a quarter, its coil and capacitor (sim/digitizer_frontend.py's leg(), with the head's own pole taken out again: h_if has it)."""
    f = np.asarray(f, float)
    g = _safe(f)
    return np.where(f == 0, 0.0, DF.leg(g, parts or DF.VAL)[0] * (1 + 1j * g / DF.HEAD_POLE))


_INTS = D.integers()


def h_ddc(f):
    """The down-converter's response at the echo's own frequency f (not counted from its oscillator), as a ratio: 1 in the band. Its delay is stream.DELAY."""
    f = np.asarray(f, float)
    return D.response(_INTS[0], _INTS[1], f - F_NCO).reshape(f.shape)


def counts(f, parts=None):
    """Numbers in the recording for one root-watt of I + jQ at the jack, at the echo's frequency f: the whole chain as designed."""
    return A_MIX * h_if(f) * h_digitizer(f, parts) / LSB * D.OUT_GAIN * h_ddc(f)


def beat(r, ramp=PLAN):
    return ramp.slope * 2 * r / C


def main():
    db = lambda v: 20 * np.log10(np.abs(v))             # noqa: E731
    print("The chain as designed (computed; every number is a data sheet's typical value or an estimate, as its source says)\n")
    print("the sweep by the registers: %.3f MHz at the trigger, %.3f MHz/ms; %.0f us of lead-in, %.0f us with the flag up, %.2f us back" % (
        REGISTERS.f0 / 1e6, REGISTERS.slope / 1e9, T_LEAD * 1e6, T_LINEAR * 1e6, T_BACK * 1e6))
    print("             by the plan: %.3f MHz, %.3f MHz/ms: the registers' slope is %.3f %% less, which is %.0f mm of distance at 300 m and %.0f at 1 km" % (
        PLAN.f0 / 1e6, PLAN.slope / 1e9, 100 * (1 - REGISTERS.slope / PLAN.slope), 300e3 * (1 - REGISTERS.slope / PLAN.slope), 1e6 * (1 - REGISTERS.slope / PLAN.slope)))
    print("receiver: noise figure %.2f dB, %.1f dB to the demodulator's open output, %.1f dB more in the amplifier, high-pass at %.1f kHz, low-pass at %.2f MHz" % (
        NF_RX, G_RF + L.MIX_OPEN, db(G_IF), F_HP1 / 1e3, F_LP1 / 1e6))
    full = full_scale()
    print("converter: %d bits, one step %.0f uV, full at %.1f dBm at the jack (1 MHz); its own noise %.2f steps rms, the digitizer's driver %.2f, the receiver's %.2f" % (
        ADC_BITS, LSB * 1e6, 10 * math.log10(full ** 2 * 1e3), math.hypot(ADC_NOISE, math.sqrt(1 / 12)), E_DRIVER * math.sqrt(FS / 2) / LSB, receiver_noise_steps()))
    print("\n| what | beats at | high-passes | low-passes, head and digitizer | down-converter | all, against 1 MHz | phase of the analog part |\n|---|---|---|---|---|---|---|")
    ref = float(abs(counts(1e6)))
    db = lambda v: float(20 * np.log10(np.abs(v)))      # noqa: E731
    for name, f in (("the leakage, %.0f ns late" % (TAU_LEAK * 1e9), PLAN.slope * TAU_LEAK), ("50 m", beat(50)), ("110 m, straight down", beat(110)), ("230 m", beat(230)), ("300 m", beat(300)),
                    ("370 m", beat(370)), ("1000 m", beat(1000)), ("1500 m", beat(1500)), ("1770 m", beat(1770))):
        hp = (1j * f / F_HP1) / (1 + 1j * f / F_HP1) * hp2(f)
        a = h_if(f) * h_digitizer(f)
        print("| %s | %.1f kHz | %.2f dB | %.2f dB | %.2f dB | %.2f dB | %.1f deg |" % (name, f / 1e3, db(hp), db(a / hp) - db(h_if(1e6) * h_digitizer(1e6) / ((1j * 1e6 / F_HP1) / (1 + 1j * 1e6 / F_HP1) * hp2(1e6))),
                                                                              db(h_ddc(f)), db(counts(f)) - 20 * math.log10(ref), float(np.degrees(np.angle(-a)))))
    return 0


def full_scale(f=1e6):
    """Root-watts at the jack for a tone at f that just fills the converter."""
    return float((ADC_SPAN / 2) / abs(A_MIX * h_if(f) * h_digitizer(f)))


def hp2(f):
    """The second high-pass alone (the head's 3.3 nF into 536 ohm beside the digitizer's 10 k, behind 50 ohm), 1 far above it: for a table only."""
    z = 1 / (1 / 536.0 + 1 / DF.VAL["Rg"])
    return (1j * f * 2 * math.pi * 3.3e-9 * (z + 50)) / (1 + 1j * f * 2 * math.pi * 3.3e-9 * (z + 50))


def receiver_noise_steps(nf=NF_RX):
    """The receiver's own noise at the converter, in its steps rms (I or Q alone)."""
    f = np.linspace(1e3, FS / 2, 20000)
    psd = KT * 10 ** (nf / 10) * np.abs(A_MIX * h_if(f) * h_digitizer(f)) ** 2          # V^2/Hz of I alone, one-sided
    return math.sqrt(np.trapezoid(psd, f)) / LSB


if __name__ == "__main__":
    sys.exit(main())
