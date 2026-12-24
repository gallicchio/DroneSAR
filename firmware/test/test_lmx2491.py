"""The register calculator against three things it was not written from: python3 firmware/test/test_lmx2491.py

1. the table a reviewer derived from the data sheet on 2026-12-24 (docs/reviews/2026-12-24-first-principles.md), typed here byte for byte;
2. sim/boundary_spurs.py's closed form for the spurs' phase from sweep to sweep, and its quiet start frequencies;
3. its own decoder and its own cycle-by-cycle run of the registers, which must give back the sweep that was asked for.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dronesar_head import lmx2491 as L        # noqa: E402

REVIEW = {16: 0x38, 17: 0x00, 18: 0x3C, 19: 0xCD, 20: 0xCC, 21: 0x8C, 25: 0x01, 26: 0x00, 27: 0x09, 28: 0x30, 30: 0x0B, 31: 0x20,
          33: 0x40, 34: 0x44, 35: 0x41, 36: 0x0F, 37: 0x52, 38: 0xF2, 39: 0x3A, 58: 0x11, 70: 0x00,
          75: 0xB8, 76: 0x1E, 77: 0x85, 78: 0x00, 79: 0xEC, 80: 0x51, 81: 0x38, 82: 0x03}
for base, row in ((86, "00 00 00 00 64 00 2C"), (93, "79 03 00 80 E8 03 40"), (100, "79 03 00 80 68 BF 61"), (107, "70 C8 FF 3F 35 0C 00")):
    for k, b in enumerate(row.split()):
        REVIEW[base + k] = int(b, 16)

fails = []


def check(what, got, want):
    ok = got == want
    print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok else ": got %r, wanted %r" % (got, want)))
    if not ok:
        fails.append(what)


s = L.Sweep()
r = L.registers(s)
check("every register of the review's table", {k: r[k] for k in REVIEW}, REVIEW)
check("every other register from 16 to 141 is zero", sorted(k for k in r if r[k] and k not in REVIEW), [])
p = L.program(s)
check("reset, power up, 141 down to 16 with the ramp off, then RAMP_EN and R16 again",
      (p[:2], [k for k, _ in p[2:-2]], dict(p)[58], [v for k, v in p if k == 58], p[-2:]),
      ([(2, 4), (2, 1)], list(range(141, 15, -1)), 0x11, [0x10, 0x11], [(58, 0x11), (16, 0x38)]))
check("a write word and a read word", (L.write_word(39, 0x3A), L.read_word(0)), (0x00273A, 0x800000))

d = L.decode(r)
check("decoded: N, fraction, order, R, doubler, pump", (d["n"], d["frac"], d["order"], d["r"], d["doubler"], d["pump"], d["pump_negative"]),
      (56, 9227469, 3, 1, 1, 16, 1))
check("decoded: the way back", (d["segments"][3]["inc"], d["segments"][3]["length"]), (-14224, 3125))
check("decoded: limits in MHz", [round((56 + v / L.DEN) * 100, 3) for v in (d["low"], d["high"])], [5652.0, 5922.0])
wide = L.decode(L.registers(L.Sweep(low_hz=None)))
check("limits wide open", (wide["low"], wide["high"]), (-(1 << 32), (1 << 32) - 1))

cyc = list(L.run(r, 110000))
check("one period is 110,000 cycles", len(cyc), 110000)
check("the flag is up for 980 us, from 20 us after the trigger", ([c[1] for c in cyc].index(1), sum(c[1] for c in cyc)), (2000, 98000))
check("the top of the sweep", max(c[0] for c in cyc), 889 * 50000)
check("at rest after the way back", (cyc[103124][0], cyc[103125][0], cyc[-1][0]), (0, 0, 0))
check("the linear part in MHz", round(s.span_hz() / 1e6, 4), round(889 * 49000 / 2 ** 24 * 100, 4))
check("lead-in and linear part together: the 264.9426 MHz of HEAD_INTERFACE.md", round(s.top / L.DEN * 100, 4), 264.9426)

spec = importlib.util.spec_from_file_location("boundary_spurs", os.path.join(HERE, "..", "..", "sim", "boundary_spurs.py"))
try:
    B = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(B)
except ImportError as e:                     # it needs numpy: run this test with the simulation Python to have the comparison
    B = None
    print("skip the comparison with sim/boundary_spurs.py (%s)" % e)
if B:
    for start in (9227469, 9095939, 9620227, 1234567):
        check("the phase a sweep, start %d, against the closed form" % start,
              round(L.turn(L.Sweep(start=start), 110000), 9), round(B.turn(start), 9))
    q = L.quiet_starts(s, 110000)
    check("the quiet starts", sorted(q), sorted({B.quiet_start(9227469), B.quiet_start(9227469 - 2 ** 18), B.quiet_start(9227469 + 2 ** 18)} & set(q)))
    check("the nearest quiet start is the closed form's", q[0], B.quiet_start(9227469))
    check("at a quiet start twice the phase is a whole turn", [(2 * L.turn(L.Sweep(start=v), 110000)) % 1 for v in q], [0.0, 0.0])
# the other way of counting, which the data sheet leaves open: the sum is less by the sweep's height, and the bench's measurement finds the start
a, b = (sum(x for x, _ in L.run(r, 110000, late)) for late in (False, True))
check("an increment acting a tick later lowers the sum by the sweep's height", a - b, 889 * 50000)
ql = L.quiet_starts(s, 110000, late=True)
check("that way too there are quiet starts at 1100 us, and they are other ones", (len(ql), set(ql) & set(L.quiet_starts(s, 110000))), (2, set()))
check("and they are quiet", [(2 * L.turn(L.Sweep(start=v), 110000, late=True)) % 1 for v in ql], [0.0, 0.0])
for late in (False, True):
    seen_turn = L.turn(L.Sweep(start=9227469), 110000, late)             # what step 9b would show with the start at 5655 MHz
    found, off = L.start_for(9227469, seen_turn, 110000)
    check("from the measured line to a quiet start, counting %s" % ("late" if late else "early"),
          ((2 * L.turn(L.Sweep(start=found), 110000, late)) % 1, off, abs(found - 9227469) <= 2 ** 18), (0.0, 0.0, True))
for bad, why in ((dict(back=1000), "a way back under 30 us"), (dict(back=3001), "a way back that does not end at the start")):
    try:
        L.registers(L.Sweep(**bad))
        check("refused: " + why, "accepted", "refused")
    except AssertionError:
        check("refused: " + why, "refused", "refused")
try:
    list(L.run(r, 100000))
    check("refused: a period shorter than the sweep", "accepted", "refused")
except ValueError:
    check("refused: a period shorter than the sweep", "refused", "refused")

print("%d checks failed" % len(fails) if fails else "all ok")
sys.exit(1 if fails else 0)
