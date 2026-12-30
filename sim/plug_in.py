#!/usr/bin/env python3
"""A battery plugged into the digitizer with nothing to slow it: what goes through the reverse-polarity transistor, the fuse and the parts behind them?

    python3 sim/plug_in.py          exit 1 if a likely case passes a limit (under a second)

The contacts of an XT60 meet, and the pack charges C101 (100 uF, electrolytic) and the ceramic capacitors through the lead's inductance, the fuse and the
diode inside Q1: its channel is still off, since R101 (100k) opens the gate in half a millisecond. This circuit is stepped in time. COMPUTED, NOT MEASURED:
the lead (0.15 to 1 uH, 10 to 30 milliohm with the pack) and C101's series resistance (20 milliohm to 0.3 ohm; its listing gives none) are guesses, so all
their corners are run. Limits: SQD50P06-15L 200 A for 300 us, in channel and diode; F1, Littelfuse 0440005, melts at 4.76 A2s; TPS54560 65 V; INA237 85 V (an INA226, 40 V, until 2026-12-29).
What the numbers changed: Q1 was an AOD409 until 2026-12-26, whose limit in pulses is 60 A.
"""
import itertools
import sys

PACK, CERAMIC, BULK = 25.2, 5e-6, 100e-6                                # a full 6S pack; what the ceramic ones keep at 25 V (estimate); C101
FUSE, SHUNT, DIODE = 0.012, 0.010, (0.7, 0.006)                         # ohm; ohm; the diode's volts and ohm (its sheet: 0.8 V typical at 50 A)
PULSE, MELT, VOLTS = 200.0, 4.76, 60.0


def run(lead, ohms, esr, dt=2e-9, end=60e-6):
    """(most amperes, A2s, most volts behind Q1, mJ in Q1, us over 60 A)."""
    i = bulk = node = most = heat = high = mj = over = 0.0
    for _ in range(int(end / dt)):
        into = (node - bulk) / esr
        slope = (PACK - node - DIODE[0] - i * (ohms + FUSE + SHUNT + DIODE[1])) / lead
        i = max(0.0, i + slope * dt)
        node += (i - into) / CERAMIC * dt
        bulk += into / BULK * dt
        most, high = max(most, i), max(high, node)
        heat += i * i * dt
        mj += i * (DIODE[0] + DIODE[1] * i) * dt * 1e3
        over += dt * 1e6 * (i > 60)
    return most, heat, high, mj, over


def main():
    print("A full 6S pack, %.1f V, plugged in:\n\n| lead | lead and pack | C101's resistance | most through Q1 | fuse, of %.2f A2s | behind Q1 | heat in Q1 | over 60 A for |\n|---|---|---|---|---|---|---|---|" % (PACK, MELT))
    bad = 0
    for lead, ohms, esr in itertools.product((0.15e-6, 0.4e-6, 1e-6), (0.010, 0.030), (0.02, 0.1, 0.3)):
        a, heat, v, mj, over = run(lead, ohms, esr)
        print("| %.2f uH | %.0f mohm | %.0f mohm | %.0f A | %.2f | %.1f V | %.1f mJ | %.0f us |" % (lead * 1e6, ohms * 1e3, esr * 1e3, a, heat, v, mj, over))
        likely = lead >= 0.4e-6 and esr >= 0.1                          # 30 cm of wire there and back or more; no electrolytic of this size is under 0.1 ohm
        bad |= heat > MELT / 2 or v > VOLTS or likely and a > PULSE
    print("\nFor the likely ones (0.4 uH and more, 0.1 ohm and more) the limit is %.0f A. The first rows are corners that a real pack's lead does not reach." % PULSE)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
