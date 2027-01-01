#!/usr/bin/env python3
"""The digitizer's supplies: what each rail carries, what the converters leave on it, whether the 6 V loop is stable, and what gets hot.

    python3 sim/digitizer_power.py          a second; standard library only. Exit 1 where a line is OUT

One idea carries the design. The head's band, 150 kHz to 3.6 MHz, is where switching converters live, so their lines cannot all be filtered away
and need not be: every converter here takes its clock from the head's 50 MHz, divided by a whole number, and a sweep's period is a whole number of
their cycles. Their ripple is then the same in every sweep, and leaves with the mean sweep as the leakage does (docs/SYSTEM.md). The filters are for
what is left: the seconds before the clock is there, and the bench.

Sources. TPS54560 (SLVSBN0A) for the 6 V converter, TPS62913 (SLVSFP4B) for 3.3 and 1.1 V, TPS259470 for the head's switch, AD9251 Rev. C, CDCLVD1204,
THS4521 for their loads; the head's current from docs/HEAD_INTERFACE.md. Loads marked "est." are estimates: no board has been measured.
Computed, not measured.
"""
import cmath
import math
import sys

VBAT = {"4S empty": 12.0, "4S full": 16.8, "6S full": 25.2}
V6 = 6.12                                               # V at the converter; the head wants 5.7 to 6.5
CLK = 50_000_000                                        # Hz, the head's
PERIOD_US = 1100                                        # a sweep and its way back (gateware/)
DIV6, DIV3 = 100, 50                                    # the 6 V converter at 500 kHz, the two small ones at 1 MHz

# the 6 V converter
L1, L1_DCR, L1_SAT = 10e-6, 0.068, 5.5                  # FXL0630-100-M: H, ohm, A
C1, C1_ESR = 6 * 13e-6, 0.002 / 6                       # six 22 uF 25 V 1210 X7R on V6: four at the converter, one at each small converter's input
                                                        # (digitizer/gen/circuit.py; this script had four until 2026-12-28); 13 uF each left at 6.2 V, cold and old: est.
L2, L2_DCR = 0.15e-6, 0.009                             # BLM31KN121SH1L, a bead of 120 ohm at 100 MHz: its inductance well below that, est.
C2, C2_ESR = 2 * 13e-6, 0.002 / 2                       # two more after it, at the head's switch
GMEA, GMPS, VREF = 350e-6, 17.0, 0.8                    # S, A/V, V
RC, CC, CP = 22.1e3, 4.7e-9, 22e-12                     # the compensation: ohm, F, F
RTOP, RBOT = 66.5e3, 10e3                               # what sets V6: 0.8 V (1 + 66.5 / 10) = 6.12 V
RDSON_HOT, VD, TRISE = 0.150, 0.5, 4.9e-9               # ohm (0.092 at 25 C, 0.190 at most), the diode's V, s
TON_MIN = 135e-9
# the 6 V converter's RT/CLK: the FPGA's pulse through CRT, RRT to ground; the pin's own capacitance is not in the data sheet
RRT, CRT, CPIN = 200e3, 18e-12, (2e-12, 4e-12, 6e-12)   # ohm, F, F (est.)
PULSE = (60e-9, 100e-9)                                 # s high in each cycle: 3 to 5 counts of 50 MHz
# the two small converters' EN/SYNC: V6 - RE1 - pin - RE2 - ground, and the FPGA's square through CS and RS
RE1, RE2, RS, CS = 5.1e3, 1.78e3, 100.0, 3.3e-9          # ohm, ohm, ohm, F

HEAD = {"amplifier asleep": 0.8, "250 mW sent": 1.5, "allowed": 2.0}      # A at V6 (docs/HEAD_INTERFACE.md)
# rail: [(load, typical mA, most mA, where from)]
LOADS = {
    "3V3": [("Ethernet chip at 1000 Mb/s, its 1.0 V made inside", 150, 200, "est."),
            ("FPGA, two banks at 3.3 V, RGMII running", 40, 80, "est."),
            ("USB chip", 60, 100, "est."), ("configuration memory", 5, 25, "est."), ("four driver amplifiers", 4.6, 6, "THS4521"),
            ("GNSS module with its antenna", 130, 180, "est."), ("motion sensor, monitors, lamps", 20, 30, "est.")],
    "1V8A": [("two converters, analog", 161, 171, "AD9251: 80.5 and 85.5 each at 80 MS/s, less at 50")],
    "1V8D": [("two converters' outputs, 14 lines each at 100 Mb/s", 15, 30, "est."), ("FPGA, two banks", 10, 20, "est.")],
    "2V5": [("clock buffer", 40, 58, "CDCLVD1204"), ("FPGA, auxiliary", 30, 60, "est.")],
    "1V1": [("FPGA core", 440, 1000, "est.; the most is a ceiling for the FPGA's design: what the copper and the heat are checked for")],
}
LDO = {"1V8A": (1.8, 0.300), "1V8D": (1.8, 0.300), "2V5": (2.5, 0.250)}   # each from 3V3: V, A at most
THETA = {"SOT-23-5": 190.0, "HSOP-8": 42.0, "VQFN-HR-10": 80.0}           # K/W on a real board, est. from the sheets' JEDEC figures

bad = 0


def line(ok, text, value):
    global bad
    bad += not ok
    print("%-4s %-86s %s" % ("ok" if ok else "OUT", text, value))


def note(text, value=""):
    print("     %-86s %s" % (text, value))


def par(*z):
    return 1 / sum(1 / x for x in z)


def rail(name, k):
    return sum(x[k] for x in LOADS[name]) / 1000


def currents(k):
    """(A on 3V3 with the three linear regulators behind it, A on 1V1, A drawn from V6 by the digitizer itself)"""
    i33 = rail("3V3", k) + sum(rail(r, k) for r in LDO)
    i11 = rail("1V1", k)
    return i33, i11, (3.3 * i33 / 0.92 + 1.1 * i11 / 0.85) / V6


def harmonics(vin, iout, n):
    """The inductor's ripple current: the nth harmonic's amplitude, A."""
    d = (V6 + VD) / (vin - iout * RDSON_HOT + VD)
    pp = (vin - V6) * d / (L1 * CLK / DIV6)
    return d, pp, pp * abs(math.sin(math.pi * n * d)) / (math.pi ** 2 * n * n * d * (1 - d))


def ripple(vin, iout, after):
    """The largest harmonic of the ripple between 50 kHz and 5.6 MHz, V amplitude: on C1, or after the bead."""
    f0, worst = CLK / DIV6, 0
    for n in range(1, int(5.6e6 / f0) + 1):
        w = 2j * math.pi * n * f0
        z1 = 1 / (w * C1) + C1_ESR + w * 1.0e-9 / 4                     # 1 nH in each capacitor: est.
        z2 = 1 / (w * C2) + C2_ESR + w * 1.0e-9 / 2
        s = w * L2 + L2_DCR
        v = harmonics(vin, iout, n)[2] * par(z1, s + z2)
        worst = max(worst, abs(v * (z2 / (s + z2) if after else 1)))
    return worst


def loop(f, iout):
    """The 6 V converter's loop gain, by the data sheet's small-signal model (its figure 32), the load behind the bead."""
    w = 2j * math.pi * f
    load = par(V6 / iout, 1 / (w * C2) + C2_ESR)
    out = par(1 / (w * C1) + C1_ESR, w * L2 + L2_DCR + load)
    comp = par(RC + 1 / (w * CC), 1 / (w * CP), 10000 / GMEA)
    fsw = CLK / DIV6
    delay = cmath.exp(-w * 0.5 / fsw)                                   # the modulator holds each value for a cycle: half of one, on average
    return RBOT / (RTOP + RBOT) * GMEA * comp * GMPS * out * delay


def crossings(iout):
    """Every frequency from 1 kHz to 1 MHz at which the loop's gain passes 1, each with the phase left there. The bead and the capacitors behind it resonate, and the gain
    may come back over 1 there: a margin read at the first crossing alone does not see that (docs/reviews/2026-12-28-circuit.md)."""
    out, f, was = [], 1e3, abs(loop(1e3, iout)) > 1
    while f < 1e6:
        f *= 1.005
        now = abs(loop(f, iout)) > 1
        if now != was:
            out.append((f, 180 + math.degrees(cmath.phase(loop(f, iout)))))
        was = now
    return out


def margin(iout):
    """(the first crossing, Hz; the least phase left at any crossing, degrees; the gain left where the phase passes -180, dB)."""
    x = crossings(iout)
    f = x[0][0]
    g = f
    while cmath.phase(loop(g, iout)) < 0 and g < 1e6:                   # to where the phase passes -180
        g *= 1.005
    return f, min(p for _, p in x), -20 * math.log10(abs(loop(g, iout)))


def sync(re1, re2, cs, v6, vh, duty):
    """EN/SYNC of a small converter: (V at rest, least V while the clock is high, most while it is low, the least of all, the highest peak of the first
    cycles, s from a last fall under 0.93 V, where it counts as off, to 1.04 V, where it counts as on again)."""
    rest, r, t = v6 * re2 / (re1 + re2), par(re1, re2), DIV3 / CLK
    tau, k, vc, seen = (r + RS) * cs, r / (r + RS), -rest, []           # vc: over the capacitor, the FPGA's side first, before the first edge
    for _ in range(int(12 * tau / t) + 10):
        for v, dur in ((vh, duty * t), (0.0, (1 - duty) * t)):
            a = rest + (v - vc - rest) * k
            vc = v - rest + (vc - v + rest) * math.exp(-dur / tau)
            seen.append((a, rest + (v - vc - rest) * k))
    hi, lo = seen[-2], seen[-1]
    stop = tau * math.log((rest - lo[0]) / (rest - 1.04)) if lo[0] < 0.93 else 0.0
    return rest, min(hi), max(lo), min(a for a, b in seen), max(a for a, b in seen), stop


def rtclk(cs, cp, r, vh, high):
    """RT/CLK of the 6 V converter once it follows the clock and lets go of the pin: (least V while high, least V while low, most V while low, the first
    pulse's top, on the 0.5 V that the pin holds until then)."""
    t, s, tau = DIV6 / CLK, vh * cs / (cs + cp), r * (cs + cp)
    v = 0.0
    for _ in range(200):
        v = (v + s) * math.exp(-high / tau)
        top, v = v, v - s
        low, v = v, v * math.exp(-(t - high) / tau)
    return top, low, v, 0.5 + s


def main():
    print("Clock: %d Hz from the head; the 6 V converter takes it over %d, the two small ones over %d\n" % (CLK, DIV6, DIV3))
    for name, div in (("6 V", DIV6), ("3.3 and 1.1 V", DIV3)):
        cyc = CLK / div * PERIOD_US * 1e-6
        line(abs(cyc - round(cyc)) < 1e-9, "the %s converter makes a whole number of cycles in a sweep's %d us" % (name, PERIOD_US), "%g at %g kHz" % (cyc, CLK / div / 1e3))
    line(0.9e6 <= CLK / DIV3 <= 1.2e6, "the small converters' clock is in their range (0.9 to 1.2 MHz)", "%.3f MHz" % (CLK / DIV3 / 1e6))
    note("a clock off by its own tolerance moves all of it together: the ripple still stands still in the sweep")

    print("\nLoads")
    for k, word in ((1, "typical"), (2, "most")):
        i33, i11, i6 = currents(k)
        note("%s: 3V3 %.2f A, 1V1 %.2f A, so the digitizer takes from V6" % (word, i33, i11), "%.2f A" % i6)
    i33, i11, i6 = currents(2)
    line(i33 < 3 * 0.8 and i11 < 3 * 0.8, "each small converter under 80 % of its 3 A", "%.2f and %.2f A" % (i33, i11))
    for r, (v, imax) in LDO.items():
        line(rail(r, 2) < 0.8 * imax, "%s: its regulator under 80 %% of what it gives" % r, "%.0f of %.0f mA" % (rail(r, 2) * 1e3, imax * 1e3))
    t = [0.8 * 470e-9 * a / i * 1e3 for a, i in ((0.85, 82.5e-6), (1.0, 75e-6), (1.15, 67.5e-6))]       # tps62913 7.3.8: 75 uA (67.5 to 82.5) into NR/SS up to 0.8 V; the capacitor 10 %, and what 0.8 V takes
    line(t[0] > 0.5 and t[2] < 100, "3.3 V rises in 0.5 to 100 ms, as the Ethernet chip's sheet asks (rtl8211f, Rt1)", "%.1f ms, %.1f to %.1f" % (t[1], t[0], t[2]))
    total = HEAD["allowed"] + i6
    line(total < 5 * 0.8, "the 6 V converter under 80 % of its 5 A, everything at its most", "%.2f A" % total)
    usual = HEAD["250 mW sent"] + currents(1)[2]
    for name, vin in VBAT.items():
        note("from the battery at %.1f V (%s): usual, most" % (vin, name), "%.2f A, %.2f A; %.1f W, %.1f W" % (
            usual * V6 / 0.88 / vin, total * V6 / 0.86 / vin, usual * V6 / 0.88, total * V6 / 0.86))
    line(total * V6 / 0.86 / 12.0 < 5 * 0.75, "the 5 A fuse at three quarters or less, with the battery empty", "%.2f A" % (total * V6 / 0.86 / 12))

    print("\nThe 6 V converter")
    for name, vin in VBAT.items():
        d, pp, _ = harmonics(vin, total, 1)
        line(d / (CLK / DIV6) > 2 * TON_MIN and d < 0.9 and total + pp / 2 < 0.8 * L1_SAT,
             "%s: on-time over twice the least, coil's peak under 80 %% of where it saturates" % name,
             "%.0f ns, ripple %.2f A, peak %.2f A" % (d / (CLK / DIV6) * 1e9, pp, total + pp / 2))
    d, pp, _ = harmonics(42.1, total, 1)
    note("in a surge that the suppressor holds at 42.1 V", "%.0f ns on; coil's peak %.2f A" % (d / (CLK / DIV6) * 1e9, total + pp / 2))
    v1, v2 = max(ripple(v, usual, False) for v in VBAT.values()), max(ripple(v, usual, True) for v in VBAT.values())
    line(v2 < 10e-3 / 3, "largest line of V6 between 50 kHz and 5.6 MHz, at the head (10 mV asked), were it not locked", "%.2f mV; before the bead %.2f mV" % (v2 * 1e3, v1 * 1e3))
    for i in (0.5, usual, total):
        fc, pm, gm = margin(i)
        n = len(crossings(i))
        line(pm > 50 and gm > 9 and n == 1, "its loop at %.2f A: phase left (50 degrees), gain left (9 dB), one crossing" % i,
             "%.0f degrees at %.0f kHz, %.0f dB%s" % (pm, fc / 1e3, gm, "" if n == 1 else "; THE GAIN PASSES 1 %d TIMES, the least phase is given" % n))
    fc = margin(usual)[0]
    dip = max(0.7 * abs(par(1 / (2j * math.pi * f * C1), 1 / (2j * math.pi * f * C2)) / (1 + loop(f, usual))) for f in [fc * k / 20 for k in range(4, 60)])
    line(dip < 0.1, "the head's step of 0.7 A, 909 times a second, moves V6 by (0.1 V)", "%.0f mV, the same in every sweep" % (dip * 1e3))
    v = VREF * (1 + RTOP / RBOT)
    hi, lo = 0.808 * (1 + RTOP * 1.01 / (RBOT * 0.99)), 0.792 * (1 + RTOP * 0.99 / (RBOT * 1.01))
    drop = 2.0 * (L2_DCR + 0.045 + 0.010)                               # bead, switch at its hottest, copper and header (est.)
    line(hi < 6.5 and lo - drop - dip > 5.7, "V6 at the head: 5.7 to 6.5 V with 1 % resistors, 2 A, the step", "%.2f to %.2f V; set %.2f" % (lo - drop - dip, hi, v))
    r1, r2 = 301e3, 40.2e3
    on = 1.2 + r1 * (1.2 / r2 - 1.2e-6)
    last, least = 1.3 + 1.01 * r1 * (1.3 / (0.99 * r2) - 0.58e-6), 1.1 + 0.99 * r1 * (1.1 / (1.01 * r2) - 6.3e-6)
    line(last < 11.5 and least > 7.0, "it starts above and stops below (typical)", "%.1f V, %.1f V" % (on, on - 3.4e-6 * r1))
    note("the worst it may ask to start (a 4S pack at 12.0 V less a lead), the lowest it may run to (V6 needs 7.0)", "%.1f V, %.1f V" % (last, least))

    print("\nThe small converters' own ripple, on the V6 that the head shares")
    f = CLK / DIV3
    i1 = sum(i * v / V6 for i, v in ((i33 / 1, 3.3), (i11, 1.1)))       # the switched current's mean; its first harmonic is under twice that
    # They draw from V6 itself, where the six capacitors stand (one of them at each small converter's input); the bead and the two capacitors at the head's switch
    # come after. Until 2026-12-28 this line had two 10 uF at each and a bead before both, which the circuit does not have.
    zc, z2 = abs(1 / (2j * math.pi * f * C1) + C1_ESR + 2j * math.pi * f * 1.0e-9 / 6), abs(1 / (2j * math.pi * f * C2) + C2_ESR)
    on_v6 = 2 * i1 * zc
    back = on_v6 * z2 / abs(2j * math.pi * f * L2 + L2_DCR + z2)
    line(back < 3.3e-3, "their 1 MHz at the head's V6: across the six capacitors, then through the bead to the two at the switch", "%.2f mV (%.1f mV before the bead)" % (back * 1e3, on_v6 * 1e3))

    print("\nThe 6 V converter's clock from the FPGA: a pulse of 60 to 100 ns, through 18 pF; it switches on at the pulse's end")
    ends = lambda highs: [rtclk(CRT * a, cp, RRT * b, v, h) for a in (0.95, 1.05) for b in (0.99, 1.01) for cp in CPIN for v in (3.15, 3.4) for h in highs]
    w, sq = ends(PULSE), ends((1e-6,))
    line(min(x[0] for x in w) > 2.0 and max(x[2] for x in w) < 0.5, "high over 2.0 V, low under 0.5 V", "%.2f V, %.2f V" % (min(x[0] for x in w), max(x[2] for x in w)))
    line(min(x[1] for x in w) > -0.3 and max(x[3] for x in w) < 3.6, "never outside the pin's rating (-0.3 to 3.6 V), the first pulse counted", "%.2f to %.2f V" % (min(x[1] for x in w), max(x[3] for x in w)))
    line(min(PULSE) > 15e-9, "longer than the 15 ns it asks", "%.0f ns" % (min(PULSE) * 1e9))
    line(min(x[1] for x in sq) < -0.3 and min(x[0] for x in sq) < 2.0, "and the same sum refuses a square wave, half the time high", "high %.2f V, low %.2f V" % (min(x[0] for x in sq), min(x[1] for x in sq)))

    print("\nThe small converters' clock from the FPGA, through a capacitor: a pin of the FPGA that rests low must not switch off the supply it lives on")
    w = [sync(RE1 * a, RE2 * (2 - a), CS * b, v, h, d) for a in (0.99, 1.01) for b in (0.9, 1.1) for v in (5.9, 6.3) for h in (3.15, 3.4) for d in (0.49, 0.51)]
    line(min(x[0] for x in w) > 1.04 * 1.2, "at rest, whatever the FPGA's pin does (on above 1.04 V)", "%.2f to %.2f V" % (min(x[0] for x in w), max(x[0] for x in w)))
    line(max(x[2] for x in w) < 0.4 and min(x[1] for x in w) > 1.1, "clocked, 49 to 51 % high: low under 0.4 V, high over 1.1 V", "%.2f V, %.2f V" % (max(x[2] for x in w), min(x[1] for x in w)))
    line(min(x[3] for x in w) > -0.3 and max(x[4] for x in w) < 18, "never outside the pin's rating (-0.3 to 18 V)", "%.2f to %.2f V" % (min(x[3] for x in w), max(x[4] for x in w)))
    line(max(x[5] for x in w) < 8e-6, "the clock stopped low: on again within 8 us (10 us of low are a shutdown)", "%.1f us" % (max(x[5] for x in w) * 1e6))
    r = par(RE1, RE2)
    v = min(x[0] for x in w) - CS * 1.1 * V6 / 1e-3 * r                 # the capacitor's far end held at ground while V6 climbs, in 1 ms at the fastest (2.1 ms: tps54560 7.6)
    line(v > 1.04, "at the start, the FPGA without supply and its pin sinking the 1 mA its sheet allows (over 1.04 V)", "%.2f V; were there no capacitor, %.2f V" % (
        v, min(x[0] for x in w) - 1e-3 * r))

    print("\nHeat, at the usual load, 40 C around")
    vin = 25.2
    d = harmonics(vin, usual, 1)[0]
    p = usual ** 2 * RDSON_HOT * d + vin * CLK / DIV6 * usual * TRISE + vin * 3e-9 * CLK / DIV6 + vin * 146e-6
    line(40 + p * THETA["HSOP-8"] < 125, "the 6 V converter", "%.2f W, %.0f C" % (p, 40 + p * THETA["HSOP-8"]))
    note("its diode, which is the hotter one", "%.2f W" % (usual * VD * (1 - d)))
    for r, (v, _) in LDO.items():
        p = (3.3 - v) * rail(r, 2)
        line(40 + p * THETA["SOT-23-5"] < 110, "%s regulator, at its most" % r, "%.2f W, %.0f C" % (p, 40 + p * THETA["SOT-23-5"]))
    print("\n%s" % ("all ok" if not bad else "%d OUT" % bad))
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
