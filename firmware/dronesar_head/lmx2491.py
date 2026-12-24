"""The LMX2491's registers for DroneSAR's sweep, from its data sheet (SNAS711, table 9 and tables 10 to 17) and nothing else.

    python3 -m dronesar_head.lmx2491            the registers for the sweep as planned, with what each means

The synthesizer makes the sweep by itself: a list of up to eight segments, each "add this much to the fraction on every tick, for
so many ticks, then go to that segment". Ours has four:

    RAMP0   add nothing; wait here, at the start frequency, for a rising edge on TRIG1 (the header's RAMP_TRIG)
    RAMP1   the lead-in: the sweep's own slope for 20 us, while the loop catches up with the corner
    RAMP2   the linear part, 980 us, with flag 0 up (the header's RAMP_FLAG)
    RAMP3   the way back in 31.25 us, a ramp and not a jump (docs/HEAD_INTERFACE.md), ending exactly at the start; then RAMP0

All of it counts cycles of the phase detector, 100 MHz here (the 50 MHz clock doubled, R = 1), and the fraction is in 2^-24 of
that: one unit is 5.96 Hz. Nothing here has been tried on a part.
"""
import math

F_OSC = 50e6
DEN = 1 << 24                       # fixed while ramping (table 11, FRAC_DEN)
RAMP0 = 86                          # the first of seven registers a segment; segment x begins at 86 + 7 x (table 9)
LAST = 141
RESERVED = set(range(3, 16)) | set(range(40, 58)) | {85}


class Sweep:
    """What the sweep is, in the synthesizer's own units. The defaults are the plan's (docs/SYSTEM.md, docs/HEAD_INTERFACE.md)."""

    def __init__(self, start=9227469, n=56, inc=889, lead=1000, linear=49000, two_cycles=True, back=3125,
                 low_hz=5652e6, high_hz=5922e6, pump=16, pump_negative=True, doubler=True, r=1, order=3, dither_off=True,
                 lock_edges=64, lock_window=2, lock_errors=4, pump_low=11, pump_high=32):
        self.start, self.n = start, n                       # the fraction at rest (of 2^24) and the whole part: f = (n + start / 2^24) f_pd
        self.inc, self.lead, self.linear = inc, lead, linear   # per tick; ticks of lead-in; ticks of the linear part
        self.two_cycles = two_cycles                        # RAMPx_DLY: a tick is two phase-detector cycles
        self.back = back                                    # cycles of the way back
        self.low_hz, self.high_hz = low_hz, high_hz         # the ramp's limits; None: wide open
        self.pump, self.pump_negative = pump, pump_negative   # CPG in 100 uA; CPPOL (the loop filter's op amp inverts)
        self.doubler, self.r = doubler, r
        self.order, self.dither_off = order, dither_off
        self.lock_edges, self.lock_window, self.lock_errors = lock_edges, lock_window, lock_errors
        self.pump_low, self.pump_high = pump_low, pump_high

    @property
    def f_pd(self):
        return F_OSC * (2 if self.doubler else 1) / self.r

    @property
    def top(self):
        """How far the fraction has risen at the end of the linear part."""
        return self.inc * (self.lead + self.linear)

    def hz(self, frac):
        return (self.n + frac / DEN) * self.f_pd

    def start_hz(self):
        return self.hz(self.start)

    def span_hz(self):
        """The linear part alone: what an image is made with."""
        return self.inc * self.linear / DEN * self.f_pd

    def slope_hz_per_s(self):
        return self.inc / DEN * self.f_pd / ((2 if self.two_cycles else 1) / self.f_pd)

    def cycles(self):
        """Phase-detector cycles from the trigger to the end of the way back."""
        return (self.lead + self.linear) * (2 if self.two_cycles else 1) + self.back

    def check(self):
        """What would make the registers wrong without anything saying so."""
        assert 16 <= self.n <= 262132, "N out of range (table 11)"
        assert 0 <= self.start < DEN
        assert 1 <= self.lead <= 65535 and 1 <= self.linear <= 65535, "a segment counts 16 bits"
        assert 1 <= self.back <= 65535
        assert self.top % self.back == 0, "the way back must end exactly at the start: %d is not a multiple of %d" % (self.top, self.back)
        assert -(1 << 29) <= -(self.top // self.back) and self.inc < (1 << 29), "an increment is 30 bits with its sign"
        assert 1 <= self.pump <= 31 and 0 <= self.order <= 4
        assert self.back / self.f_pd >= 30e-6, "the way back in less than 30 us overshoots out of the band (sim/pll_sweep.py)"
        return self


def segment(inc, length, nxt, two_cycles=False, flag=0, reset=False, next_trig=0, fastlock=False):
    """The seven bytes of one segment, lowest register first (table 9, RAMPx; table 17)."""
    assert -(1 << 29) <= inc < (1 << 29) and 0 < length <= 0xFFFF and 0 <= nxt <= 7 and 0 <= flag <= 3 and 0 <= next_trig <= 3
    i = inc & ((1 << 30) - 1)                                           # two's complement in 30 bits
    return [i & 0xFF, (i >> 8) & 0xFF, (i >> 16) & 0xFF, (two_cycles << 7) | (fastlock << 6) | (i >> 24),
            length & 0xFF, length >> 8, (nxt << 5) | (next_trig << 3) | (reset << 2) | flag]


def limit(sweep, hz):
    """A ramp limit: 33 bits, two's complement, in units of the fraction, counted from N (as the review of 2026-12-24 read it;
    the data sheet does not say from where: the first run is made with the limits wide open)."""
    return round((hz / sweep.f_pd - sweep.n) * DEN) & ((1 << 33) - 1)


def registers(s):
    """Every register from 16 to 141, as {number: byte}."""
    s.check()
    r = {k: 0 for k in range(16, LAST + 1)}
    r[16], r[17] = s.n & 0xFF, (s.n >> 8) & 0xFF
    r[18] = (s.order << 4) | ((3 if s.dither_off else 0) << 2) | (s.n >> 16)        # FRAC_ORDER, FRAC_DITHER, PLL_N[17:16]
    r[19], r[20], r[21] = s.start & 0xFF, (s.start >> 8) & 0xFF, s.start >> 16
    r[25], r[26] = s.r & 0xFF, s.r >> 8
    r[27] = (1 << 3) | (1 if s.doubler else 0)                                      # PFD_DLY = 1 (860 ps), single-ended R, OSC_2X
    r[28] = (s.pump_negative << 5) | s.pump                                         # CPPOL, CPG
    r[30], r[31] = s.pump_low, s.pump_high                                          # the pump monitor's two thresholds
    r[33] = s.lock_edges                                                            # DLD_PASS_CNT
    r[34] = (s.lock_window << 5) | s.lock_errors                                    # DLD_TOL (2: 3 ns), DLD_ERR_CNT
    r[35] = 0x41                                                                    # two fixed bits; every multiplexer's bit 5 is 0
    r[36] = (1 << 3) | 7                                                            # TRIG1: input, to trigger A
    r[37] = (10 << 3) | 2                                                           # TRIG2: lock detect and pump monitor both good, push-pull
    r[38] = (30 << 3) | 2                                                           # MOD: the ramp's flag 0, push-pull
    r[39] = (7 << 3) | 2                                                            # MUXout: read-back, push-pull
    r[58] = (1 << 4) | 1                                                            # trigger A = TRIG1 rising; RAMP_EN
    if s.low_hz is None:
        lo, hi = 1 << 32, (1 << 32) - 1                                             # the most negative and the most positive
    else:
        lo, hi = limit(s, s.low_hz), limit(s, s.high_hz)
    r[70] = ((hi >> 32) << 4) | ((lo >> 32) << 3)
    for k in range(4):
        r[75 + k], r[79 + k] = (lo >> (8 * k)) & 0xFF, (hi >> (8 * k)) & 0xFF
    segs = [segment(0, 100, 1, next_trig=1, reset=True),                            # RAMP0: wait for trigger A; clear the accumulator
            segment(s.inc, s.lead, 2, two_cycles=s.two_cycles),
            segment(s.inc, s.linear, 3, two_cycles=s.two_cycles, flag=1),
            segment(-(s.top // s.back), s.back, 0)]
    for x, seg in enumerate(segs):
        for k, b in enumerate(seg):
            r[RAMP0 + 7 * x + k] = b
    return r


def write_word(reg, value):
    """24 bits, highest first: 0 for a write, 15 bits of address, 8 of data (section 7.5.1)."""
    assert 0 <= reg < (1 << 15) and 0 <= value <= 0xFF
    return (reg << 8) | value


def read_word(reg):
    """The same with the first bit set: the register's value comes back on MUXout from the 17th clock (section 7.3.13)."""
    return (1 << 23) | (reg << 8)


def program(s):
    """The words in the order they are sent, as [(register, value)]: reset, power up, then from the highest register down with
    the ramp not yet enabled, R16 last (the data sheet's order); the loop locks at the start frequency as a plain fractional-N.
    Then RAMP_EN, and R16 once more, because it is the write of R16 that puts the ramp at its first segment (table 11, PLL_N).

    Enabling the ramp in the first pass would do as well for the part. It is done in two so that the jump from the frequency the
    part wakes with to ours is over, and LOCK seen, before anything is called a sweep: the models of the head count a jump
    while the ramp is enabled as a breach (rule V25), and at the bench "it locks" and "it sweeps" are two steps (docs/BRINGUP.md)."""
    r = registers(s)
    return ([(2, 0x04), (2, 0x01)] + [(k, r[k] & ~1 if k == 58 else r[k]) for k in range(LAST, 15, -1)]
            + [(58, r[58]), (16, r[16])])


def decode(r):
    """The registers read back into the sweep they describe: what a test, or a person at the bench, compares with what was meant."""
    def field(lo, n):
        return sum(r[lo + k] << (8 * k) for k in range(n))
    segs = []
    for x in range(8):
        b = [r[RAMP0 + 7 * x + k] for k in range(7)]
        inc = b[0] | (b[1] << 8) | (b[2] << 16) | ((b[3] & 0x3F) << 24)
        segs.append(dict(inc=inc - (1 << 30) if inc >> 29 else inc, two_cycles=b[3] >> 7, fastlock=(b[3] >> 6) & 1,
                         length=b[4] | (b[5] << 8), nxt=b[6] >> 5, next_trig=(b[6] >> 3) & 3, reset=(b[6] >> 2) & 1, flag=b[6] & 3))

    def signed33(lo, bit):
        v = field(lo, 4) | (((r[70] >> bit) & 1) << 32)
        return v - (1 << 33) if v >> 32 else v
    return dict(n=field(16, 2) | ((r[18] & 3) << 16), frac=field(19, 3), order=(r[18] >> 4) & 7, dither=(r[18] >> 2) & 3,
                r=field(25, 2), doubler=r[27] & 1, pump=r[28] & 31, pump_negative=(r[28] >> 5) & 1,
                trig_a=r[58] >> 4, ramp_en=r[58] & 1, low=signed33(75, 3), high=signed33(79, 4), segments=segs)


def run(r, period, late=False):
    """The ramp engine as the data sheet describes it, cycle by cycle, from the registers alone: one period of `period`
    phase-detector cycles with the trigger in its first cycle. Yields (the fraction's offset from its start, flag 0) for each
    cycle. For tests and for the sum below; it is not a model of the loop, and it knows only the kind of list this file
    writes: segment 0 waits for trigger A.

    **The data sheet does not say whether a tick's increment acts in that tick or in the next.** late=False: in that tick
    (the first tick of the sweep is already one step up); late=True: in the next (the first tick is still at the start).
    The two sums differ by the sweep's whole height, 44,450,000 here, which is 0.65 of a turn of the spurs' phase:
    which it is has to be measured (docs/BRINGUP.md, step 9b), and start_for() below turns the measurement into a start."""
    segs = decode(r)["segments"]
    assert segs[0]["next_trig"] == 1 and segs[0]["inc"] == 0 and segs[0]["reset"], "segment 0 must wait at the start for trigger A"
    acc, k, n = 0, segs[0]["nxt"], 0
    while n < period:
        s = segs[k]
        if s["reset"]:
            acc = 0
        if s["next_trig"]:                                  # waiting again: at rest to the end of the period
            assert k == 0 and acc == 0, "the list must come back to segment 0 at the start frequency (offset %d)" % acc
            for _ in range(period - n):
                yield 0, s["flag"] & 1
            return
        for _ in range(s["length"]):
            if not late:
                acc += s["inc"]
            for _ in range(2 if s["two_cycles"] else 1):
                yield acc, s["flag"] & 1
                n += 1
            if late:
                acc += s["inc"]
        k = s["nxt"]
    raise ValueError("the sweep is longer than the period: the next trigger would come while it runs")


def turn(s, period, late=False):
    """How far the phase of an integer-boundary spur moves on from one sweep to the next, as a part of a turn: the sum of the
    fraction over every phase-detector cycle of one period, less its whole turns (docs/SYSTEM.md, "Spurs where the sweep
    crosses..."; the same sum as sim/boundary_spurs.py makes in closed form, made here by running the registers)."""
    total = s.start * period + sum(a for a, _ in run(registers(s), period, late))
    return (total % DEN) / DEN


def quiet_starts(s, period, near=None, count=2, late=False):
    """The start fractions nearest `near` for which that phase comes round to the same place every second sweep, which is every
    sweep of one polarization when two take turns: twice the sum is a whole number of turns."""
    near = s.start if near is None else near
    rest = sum(a for a, _ in run(registers(s), period, late))
    half = DEN // 2
    g = math.gcd(period, half)
    if rest % g:
        return []
    step = half // g
    s0 = (-(rest // g) * pow(period // g, -1, step)) % step
    k = round((near - s0) / step)
    return sorted((s0 + step * j for j in range(k - count, k + count + 1) if 0 <= s0 + step * j < DEN), key=lambda v: abs(v - near))[:count]


def start_for(start, measured_turn, period, reach=1 << 18):
    """From what the bench shows to the start that is quiet, without knowing how the part counts: with the start at `start`
    the spurs' line stood at `measured_turn` of the sweep rate (step 9b: a thousand sweeps of a cable, transformed across
    the sweeps). Returns the start nearest to it for which twice that phase is a whole turn, and how far from whole it stays
    (of a turn). If the line's sign was taken wrongly the answer is wrong by the same amount the other way: try both."""
    m = round(measured_turn * DEN)
    best = None
    for d in sorted(range(-reach, reach + 1), key=abs):
        r = (2 * (m + d * period)) % DEN
        r = min(r, DEN - r)
        if best is None or r < best[1]:
            best = (start + d, r)
            if r == 0:
                break
    return best[0], best[1] / DEN


def main():
    s = Sweep()
    r = registers(s)
    print("phase detector %.0f MHz; start %.4f MHz; linear part %.4f MHz in %.0f us (%.4f GHz/s); way back %.2f us; %.2f us in all"
          % (s.f_pd / 1e6, s.start_hz() / 1e6, s.span_hz() / 1e6, s.linear * 2e6 / s.f_pd, s.slope_hz_per_s() / 1e9,
             s.back / s.f_pd * 1e6, s.cycles() / s.f_pd * 1e6))
    period = 110000
    for late in (False, True):
        print("with a trigger every %.0f us, an increment acting in %s: the spurs' phase moves %.4f of a turn a sweep; quiet starts: %s"
              % (period / s.f_pd * 1e6, "the next tick" if late else "its own tick", turn(s, period, late),
                 ", ".join("%d (%.4f MHz)" % (q, s.hz(q) / 1e6) for q in quiet_starts(s, period, late=late))))
    print("registers that are not zero:")
    for k in sorted(r):
        if r[k]:
            print("  R%-3d 0x%02X" % (k, r[k]))


if __name__ == "__main__":
    main()
