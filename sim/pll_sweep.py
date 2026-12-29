#!/usr/bin/env python3
"""The sweeping synthesizer: does the loop follow the ramp, and how noisy is it?

    python3 sim/pll_sweep.py            the tables, as Markdown (about 20 s)
    python3 sim/pll_sweep.py --plot     also docs/images/pll_*.png

Two models of one loop (an LMX2491 driving an HMC431 through an op-amp integrator):

1. IN TIME, with the VCO's real, curved tuning law: the phase detector is stepped once per
   reference cycle, the charge pump saturates, the op-amp has a slew limit, and the target
   frequency is the sweep with its retrace. It gives the frequency error along the sweep, the
   time to settle after the corner, the largest charge-pump duty and the op-amp's swing.
   Vendor design tools model a fixed frequency only.
2. IN FREQUENCY, linearized at three points of the sweep: phase margin, bandwidth and phase
   noise, then what that noise does to the radar through the leakage of its own transmitter.

COMPUTED, NOT MEASURED. Sources are beside each number. The tuning curve was read by eye off
the plot in the VCO's data sheet: +-0.05 GHz at best.
"""
import math
import sys

import numpy as np

# --- the sweep (PLAN.md section 4) ------------------------------------------------------------
F_LO, F_HI = 5655e6, 5920e6
T_SWEEP, T_GAP = 1000e-6, 100e-6
TICK = 2                                                # the synthesizer moves N once in two comparisons, every 20 ns (RAMPx_DLY, docs/HEAD_INTERFACE.md)

# --- HMC431LP4E, data sheet v04.1106 page 11-85, "Frequency vs. Tuning Voltage, Vcc = +3V" ------
VT = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10.0])
FV = {"-40 C": np.array([5.18, 5.46, 5.62, 5.74, 5.85, 5.945, 6.04, 6.115, 6.195, 6.265, 6.33]) * 1e9,
      "+25 C": np.array([5.09, 5.415, 5.58, 5.705, 5.815, 5.915, 6.005, 6.085, 6.16, 6.23, 6.295]) * 1e9,
      "+85 C": np.array([4.98, 5.36, 5.535, 5.665, 5.775, 5.875, 5.965, 6.045, 6.12, 6.19, 6.25]) * 1e9}
VCO_PN = {1e4: -78.0, 1e5: -102.0, 1e6: -124.0, 1e7: -143.0}   # dBc/Hz, same page, Vtune 5 V

# --- LMX2491, SNAS711A section 6.5 -----------------------------------------------------------
PN1HZ, PN10K = -227.0, -120.0
F_PD = 100e6                    # a 50 MHz oscillator, doubled in the part (limit 200 MHz)
FRAC_ORDER = 3                  # the fractional modulator's order (register R18)

# --- the op-amp in the loop: OPA1611/1612 (data sheet: 1.1 nV/rtHz, 1.7 pA/rtHz, 27 V/us, 40 MHz)
OP_EN, OP_IN, OP_SLEW, OP_GBW = 1.1e-9, 1.7e-12, 27e6, 40e6

# --- the reference oscillator: YXC YSO110TR, 50 MHz. Its data sheet (page 1, a picture) gives one number: phase jitter 0.7 ps
# at most, 12 kHz to 20 MHz. Spread evenly that is -149 dBc/Hz: (2 pi 50e6 0.7e-12)^2 / (2 x 20e6). A limit, not a typical figure,
# and nothing is said closer in: the -145 at 10 kHz stays an ASSUMPTION.
REF_F, REF_FLOOR, REF_10K = 50e6, -149.0, -145.0
LDO_EN, PUSHING = 30e-9, 12e6   # V/rtHz assumed for the VCO's regulator; Hz/V from the VCO's table

K_B, T0 = 1.380649e-23, 290.0


class Loop:
    """Charge pump into the op-amp's virtual ground; R2 and C2 in series, C1 across both, in the
    feedback; then R3 and C3 to the VCO's tuning pin. The op-amp inverts: CPPOL = 1."""

    def __init__(self, icp=1.6e-3, r2=620.0, c2=4.7e-9, c1=82e-12, r3=100.0, c3=330e-12):
        self.icp, self.r2, self.c2, self.c1, self.r3, self.c3 = icp, r2, c2, c1, r3, c3

    def z(self, s, rin=49.9, cin=100e-12):
        """Transimpedance from pump current to tuning voltage, sign dropped, of the network as drawn (head/gen/circuit.py):
        the pump's node with `cin` to ground, `rin` into the op amp's inverting input, the feedback, and an op amp of finite
        gain-bandwidth, so that its virtual ground is not one."""
        zs = self.r2 + 1 / (s * self.c2)
        yf = 1 / zs + s * self.c1
        a = 2 * math.pi * OP_GBW / s
        # node p: I = Vp s cin + (Vp - Vm)/rin; node m: (Vp - Vm)/rin = (Vm - Vo) yf; Vo = -a Vm
        # so Vp = Vm (1 + rin yf (1 + a)), and Vo/I follows
        k = 1 + rin * yf * (1 + a)
        return a / (s * cin * k + yf * (1 + a)) / (1 + s * self.r3 * self.c3)

    def opamp_margin(self, rin=49.9, cin=100e-12, cpar=10e-12):
        """Phase margin of the op amp's own loop, in degrees: its gain times the feedback divider."""
        f = np.logspace(4, 9, 20000)
        s = 2j * math.pi * f
        yf = 1 / (self.r2 + 1 / (s * self.c2)) + s * self.c1
        yin = 1 / (rin + 1 / (s * cin)) + s * cpar
        t = 2 * math.pi * OP_GBW / s * yf / (yf + yin)
        i = int(np.argmax(np.abs(t) < 1))
        return 180 + math.degrees(np.unwrap(np.angle(t))[i]), f[i]

    def open(self, f, kv, n):
        s = 2j * math.pi * f
        delay = np.exp(-s * 1.5 / F_PD)                 # sampled phase detector and pump
        return self.icp * kv * self.z(s) / (s * n) * delay


def tuning(temp="+25 C", points=4001):
    """Smooth tuning law and its slope: a cubic through the read points."""
    from scipy.interpolate import PchipInterpolator
    p = PchipInterpolator(VT, FV[temp])
    v = np.linspace(0, 10, points)
    return v, p(v), p.derivative()(v)


def target(t, retrace):
    """The commanded frequency: up over T_SWEEP, down over `retrace`, then flat until the next."""
    t = t % (T_SWEEP + T_GAP)
    up = F_LO + (F_HI - F_LO) * t / T_SWEEP
    dn = F_HI - (F_HI - F_LO) * (t - T_SWEEP) / retrace
    return np.where(t < T_SWEEP, up, np.where(t < T_SWEEP + retrace, dn, F_LO))


def run(loop, temp="+25 C", retrace=30e-6, sweeps=2, sub=4):
    """Step the loop. Returns time, frequency error against the straight line, pump duty, op-amp output (one per PD cycle)."""
    v, f, _ = tuning(temp)
    dv = v[1] - v[0]
    dt = 1 / F_PD / sub
    nstep = int(round(sweeps * (T_SWEEP + T_GAP) * F_PD))
    line = target(np.arange(nstep) / F_PD, retrace).tolist()
    ft = target(np.arange(nstep) // TICK * TICK / F_PD, retrace).tolist()        # what it is told: a staircase
    f = f.tolist()
    icp, r2, c2, c1 = loop.icp, loop.r2, loop.c2, loop.c1
    a3 = 1 - math.exp(-dt / (loop.r3 * loop.c3))
    a1 = 1 - math.exp(-dt / (r2 * c1))
    v0 = float(np.interp(F_LO, f, v))
    vc2, vc1, vo, vt, th = v0, v0, v0, v0, 0.0
    slew = OP_SLEW * dt
    ferr, duty, vop = np.empty(nstep), np.empty(nstep), np.empty(nstep)
    for k in range(nstep):
        d = th / (2 * math.pi)                          # cycles at the phase detector
        if d > 1.0:                                     # a cycle slip: the detector wraps
            th -= 2 * math.pi
            d -= 1.0
        elif d < -1.0:
            th += 2 * math.pi
            d += 1.0
        i = icp * d
        for _ in range(sub):
            # C1 is driven by i minus what flows in R2: exact for constant i over the step
            vinf = vc2 + i * r2
            vc1n = vc1 + (vinf - vc1) * a1
            vc2 += (vc1 + vc1n - 2 * vc2) / 2 / r2 * dt / c2
            vc1 = vc1n
            dvo = vc1 - vo
            vo += max(-slew, min(slew, dvo))
            vt += (vo - vt) * a3
        x = vt / dv
        j = int(x)
        fv = f[j] + (f[j + 1] - f[j]) * (x - j)
        n = ft[k] / F_PD
        th += 2 * math.pi * (ft[k] - fv) / n / F_PD
        ferr[k], duty[k], vop[k] = fv - line[k], d, vo
    return np.arange(nstep) / F_PD, ferr, duty, vop


def linear(loop, fc_ghz, temp="+25 C"):
    v, f, k = tuning(temp)
    kv = float(np.interp(fc_ghz * 1e9, f, k))
    n = fc_ghz * 1e9 / F_PD
    w = np.logspace(3, 7.7, 6000)
    g = loop.open(w, kv, n)
    i = int(np.argmax(np.abs(g) < 1))
    pm = 180 + math.degrees(np.unwrap(np.angle(g))[i])
    peak = 20 * math.log10(np.max(np.abs(g / (1 + g))))
    return kv, n, float(w[i]), pm, peak


def noise(loop, foff, fc=5.7875e9, temp="+25 C"):
    """Phase noise at the VCO's output, dBc/Hz, by part and in total."""
    v, f, k = tuning(temp)
    kv = float(np.interp(fc, f, k))
    n = fc / F_PD
    g = loop.open(foff, kv, n)
    lp, hp = np.abs(g / (1 + g)) ** 2, np.abs(1 / (1 + g)) ** 2
    db = lambda x: 10 ** (x / 10)
    s = 2j * math.pi * foff
    parts = {}
    parts["PLL"] = lp * (db(PN1HZ + 20 * math.log10(n) + 10 * math.log10(F_PD))
                         + db(PN10K - 10 * np.log10(foff / 1e4) + 20 * math.log10(fc / 1e9)))
    parts["reference"] = lp * (db(REF_FLOOR) + db(REF_10K) * 1e4 / foff) * (fc / REF_F) ** 2
    lf = np.log10(list(VCO_PN))
    free = np.interp(np.log10(foff), lf, list(VCO_PN.values()))
    free = np.where(foff < 1e4, VCO_PN[1e4] - 30 * np.log10(foff / 1e4), free)
    parts["VCO"] = hp * db(free)
    # voltages at the tuning pin: L(f) = (Kv en / f)^2 / 2, each through the loop's high pass
    rc3 = 1 / np.abs(1 + s * loop.r3 * loop.c3) ** 2
    en2 = (OP_EN ** 2 + 4 * K_B * T0 * loop.r2 * np.abs(1 / (1 + s * loop.r2 * loop.c1)) ** 2
           + (OP_IN * np.abs(loop.z(s))) ** 2) * rc3 + 4 * K_B * T0 * loop.r3
    parts["op-amp and resistors"] = hp * en2 * (kv / foff) ** 2 / 2
    parts["VCO supply"] = hp * (LDO_EN * PUSHING / foff) ** 2 / 2
    # the fractional divider's own noise: a delta-sigma modulator of order m pushes its rounding up in frequency, and the loop's
    # low-pass has to take it off again (Riley 1993). Second order would be 15 to 20 dB worse at 1 to 3 MHz: never use it here.
    parts["modulator"] = lp * (2 * math.pi) ** 2 / (12 * F_PD) * (2 * np.sin(math.pi * foff / F_PD)) ** (2 * (FRAC_ORDER - 1))
    parts["total"] = sum(parts.values())
    return {a: 10 * np.log10(b) for a, b in parts.items()}


def main():
    plot = "--plot" in sys.argv
    loop = Loop()
    print("## The sweeping loop\n")
    print("Computed by `sim/pll_sweep.py`. Loop: pump %.1f mA, R2 %.0f ohm, C2 %.1f nF, C1 %.0f pF, "
          "R3 %.0f ohm, C3 %.0f pF, phase detector %.0f MHz.\n"
          % (loop.icp * 1e3, loop.r2, loop.c2 * 1e9, loop.c1 * 1e12, loop.r3, loop.c3 * 1e12, F_PD / 1e6))
    print("| at | VCO slope | N | bandwidth | phase margin | peaking |\n|---|---|---|---|---|---|")
    for g in (5.655, 5.7875, 5.920):
        kv, n, bw, pm, pk = linear(loop, g)
        print("| %.3f GHz | %.0f MHz/V | %.1f | %.0f kHz | %.0f deg | %.1f dB |" % (g, kv / 1e6, n, bw / 1e3, pm, pk))

    print("\nThe op amp's own loop, with the pump's 100 pF behind 50 ohm at its input: %.0f degrees at %.0f MHz."
          % (loop.opamp_margin()[0], loop.opamp_margin()[1] / 1e6))
    print("\nTuning voltage the sweep needs:\n\n| temperature | at %.0f MHz | at %.0f MHz |\n|---|---|---|" % (F_LO / 1e6, F_HI / 1e6))
    for t in FV:
        v, f, _ = tuning(t)
        print("| %s | %.2f V | %.2f V |" % (t, np.interp(F_LO, f, v), np.interp(F_HI, f, v)))

    print("\nIn time, second sweep of two (the first starts from rest):\n")
    print("| retrace | lowest frequency reached | settled to 10 kHz after the corner | rms error over the used sweep | largest | pump duty, sweep | pump duty, retrace | op-amp output |")
    print("|---|---|---|---|---|---|---|---|")
    keep = None
    for rt in (1e-6, 15e-6, 30e-6, 60e-6):                  # 1 us: the jump back that clearing the ramp's accumulator makes
        t, fe, d, vo = run(loop, retrace=rt)
        n1 = int(round((T_SWEEP + T_GAP) * F_PD))
        ns = int(round(T_SWEEP * F_PD))
        fe2 = fe[n1:n1 + ns]
        fe2m = fe2 - np.median(fe2[ns // 2:])               # a constant lag is a constant delay
        bad = np.nonzero(np.abs(fe2m) > 10e3)[0]
        settle = (bad[-1] + 1) / F_PD if len(bad) else 0.0
        use = fe2m[int(20e-6 * F_PD):]
        low = (target(t, rt) + fe)[n1 + ns:].min()          # the band ends at 5650 MHz
        print("| %.0f us | %.1f MHz%s | %.1f us | %.2f kHz | %.2f kHz | %.2f %% | %.0f %% | %.2f to %.2f V |"
              % (rt * 1e6, low / 1e6, " **out of the band**" if low < 5650e6 else "", settle * 1e6, use.std() / 1e3, np.abs(use).max() / 1e3,
                 100 * np.median(np.abs(d[n1:n1 + ns])), 100 * np.abs(d[n1 + ns:]).max(),
                 vo[n1:].min(), vo[n1:].max()))
        if rt == 30e-6:
            keep = (t, fe, vo, use)

    # what the remaining curvature does to a target: phase error over the sweep = 2 pi ferr tau
    use = keep[3]
    print("\nWhat the error left in the sweep does to a point target (after the constant and linear parts "
          "are taken out):\n\n| slant range | rms phase error | highest false echo, about |\n|---|---|---|")
    x = np.linspace(-1, 1, len(use))
    res = use - np.polyval(np.polyfit(x, use, 1), x)
    for r in (300.0, 1000.0, 1500.0):
        ph = 2 * math.pi * res * (2 * r / 299792458.0)
        spec = np.abs(np.fft.rfft(ph - ph.mean())) / len(ph)            # J1 sidebands of small phase
        print("| %.0f m | %.4f deg | %.0f dBc |" % (r, math.degrees(ph.std()), 20 * math.log10(spec.max())))

    fo = np.array([1e3, 1e4, 3e4, 1e5, 3e5, 1e6, 3e6])
    nz = noise(loop, fo)
    print("\nPhase noise at 5.7875 GHz, dBc/Hz:\n\n| offset | " + " | ".join(nz) + " |\n|" + "---|" * (len(nz) + 1))
    for i, f in enumerate(fo):
        print("| %s | " % ("%.0f kHz" % (f / 1e3)) + " | ".join("%.0f" % nz[k][i] for k in nz) + " |")

    # leakage: the receiver's own transmitter, delayed by tau, mixes with the same oscillator
    print("\nThe same noise on the transmitter's own leakage. It reaches the mixer a few nanoseconds late, "
          "so most of the noise is common to both and cancels by 4 sin^2(pi f tau). Leakage -20 dBm at the "
          "first amplifier (30 dBm through 50 dB between antennas), against a receiver floor of -171 dBm/Hz "
          "(noise figure 3 dB). An I/Q receiver sees one side of the noise, so nothing is added for folding:\n")
    print("| beat frequency (range) | tau 3 ns | tau 5 ns | tau 10 ns |\n|---|---|---|---|")
    fb = np.array([1.77e5, 5.3e5, 1.0e6, 1.77e6, 2.65e6])
    tot = noise(loop, fb)["total"]
    for f, L in zip(fb, tot):
        r = f / ((F_HI - F_LO) / T_SWEEP) * 299792458.0 / 2
        c = ["%.0f dBm/Hz" % (-20 + L + 10 * math.log10(4 * math.sin(math.pi * f * tau) ** 2)) for tau in (3e-9, 5e-9, 10e-9)]
        print("| %.2f MHz (%.0f m) | %s |" % (f / 1e6, r, " | ".join(c)))

    if plot:
        plots(loop, keep)


def plots(loop, keep):
    import os
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "images")
    os.makedirs(here, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e3e3e0", "grid.linewidth": 0.6, "axes.axisbelow": True})
    ink, blue, muted = "#2b2b2a", "#2a66c8", "#8a8a86"
    t, fe, vo, _ = keep
    ft = target(t, 30e-6)
    n1 = int(round((T_SWEEP + T_GAP) * F_PD))
    fig, ax = plt.subplots(3, 1, figsize=(7.2, 6.6), sharex=True, constrained_layout=True)
    x = (t - t[n1]) * 1e6
    m = slice(n1 - int(120e-6 * F_PD), len(t), 40)
    ax[0].plot(x[m], ft[m] / 1e9, color=blue, lw=1.8)
    ax[0].set_ylabel("commanded GHz")
    ax[1].plot(x[m], vo[m], color=blue, lw=1.8)
    ax[1].set_ylabel("tuning V")
    ax[2].plot(x[m], fe[m] / 1e3, color=blue, lw=1.4)
    ax[2].set_ylim(-60, 60)
    ax[2].set_ylabel("error, kHz")
    ax[2].set_xlabel("time from the start of the sweep, µs")
    ax[0].set_title("The loop following one sweep and its 30 µs retrace (computed)", loc="left", color=ink)
    fig.savefig(os.path.join(here, "pll_sweep.png"), dpi=140)
    f = np.logspace(3, 7, 400)
    nz = noise(loop, f)
    fig, ax = plt.subplots(figsize=(7.2, 4.2), constrained_layout=True)
    for k, y in nz.items():
        ax.semilogx(f, y, color=blue if k == "total" else muted, lw=2.4 if k == "total" else 1.2, zorder=3 if k == "total" else 2)
    for k, at in (("PLL", 1.6e4), ("VCO", 4.5e6), ("reference", 1.1e3), ("op-amp and resistors", 2.2e3), ("VCO supply", 5e3)):
        ax.annotate(k, (at, np.interp(at, f, nz[k])), textcoords="offset points", xytext=(4, 5), color=ink, fontsize=9)
    ax.annotate("total", (2e5, np.interp(2e5, f, nz["total"])), textcoords="offset points", xytext=(4, 7), color=blue, fontsize=10)
    ax.set_ylim(-160, -85)
    ax.set_xlabel("offset from the carrier, Hz")
    ax.set_ylabel("phase noise, dBc/Hz")
    ax.set_title("Phase noise of the locked synthesizer at 5.79 GHz (computed)", loc="left", color=ink)
    fig.savefig(os.path.join(here, "pll_noise.png"), dpi=140)
    print("\nwrote docs/images/pll_sweep.png and pll_noise.png", file=sys.stderr)


if __name__ == "__main__":
    main()
