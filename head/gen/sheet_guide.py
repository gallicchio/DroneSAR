#!/usr/bin/env python3
"""The head's page to read first. What it says of levels and tones comes from sch_numbers.py."""
import sch
import sch_guide as GD
import sch_numbers as N
from sch import *      # noqa: F401,F403

G = 2.54
PAPER = "A3"
TITLE = "read this first"
SAYS = "How this board works in nine steps, its numbers, what the colours of the boxes mean, what to mind, and where each signal is."


def draw(c):
    title(20.32, 20.32, "Read this first: a sweep goes out, comes back late, and the lateness is heard as a pitch")
    a4, a8 = N.at_jack(4)[1], N.at_jack(8)[1]
    out = GD.steps(15.24, 43.18, 203.2, 182.88, "HOW THIS BOARD WORKS", "", (
        ("A crystal counts", "synthesizer", "Fifty million ticks a second. Everything here is timed by them, and every sample that the digitizer takes."),
        ("The sweep is made", "synthesizer", "An oscillator that a voltage tunes, held in step with the crystal by a loop. The loop is told to climb from 5655 to 5920 MHz in one millisecond, and again, 909 times a second."),
        ("The sweep is shared", "oscillator", "Made %.0f dB stronger, cleaned of its harmonics, and divided: to be sent, for each receiver's mixer, and back to the loop that steers it." % (N.BUF - N.VCO)),
        ("It is sent", "transmitter", "Its strength is set, then a power amplifier lifts it to a tenth or a quarter of a watt. A filter takes the harmonics off, and a switch gives it to the H antenna, the V antenna, or a resistor."),
        ("The ground answers", None, "Every stone and wall sends a little back, 6.7 ns later for each metre of distance. A 30 cm corner reflector at 300 m returns a million millionth of what was sent."),
        ("Echo times sweep: distance becomes pitch", "receiver_1", "When an echo comes in, the sweep has gone on. Multiplied together the two leave their difference, a steady tone: %.2f kHz for each metre. All the ground at once is a chord." % (N.PER_M / 1e3)),
        ("The transmitter's own whisper is taken away", "baseband_1", "What leaks straight from antenna to antenna is the loudest thing of all, and the lowest tone. One filter before a gain of %.0f and one after it stop it." % (10 ** (N.L.IF_GAIN_DB / 20))),
        ("The chord goes to the digitizer", "connector", "Four pairs of wires, I and Q of both receivers, fading above 5.6 MHz. The other board turns them into numbers and sends them to be recorded."),
        ("And it listens to itself", "calibration", "A sample of what is sent can be let into both receivers, so that the board's own unevenness is known and taken out."),
    ), size=2.0)
    out += GD.numbers(205.74, 43.18, 403.86, 137.16, (
        ("5655 to 5920 MHz, 1 ms", "one sweep. Its width sets what can be told apart: c/2B = %.2f m" % (N.C / 2 / N.B)),
        ("909 a second", "sweeps, H and V in turn: at 5 m/s the drone moves 5.5 mm from one to the next"),
        ("%.2f kHz for a metre" % (N.PER_M / 1e3), "%s for 300 m, %s for 1.5 km; the filters end at 5.6 MHz, 3.2 km" % (N.tone(300), N.tone(1500))),
        ("%s mW, %s mW" % (N.round_mw(a8), N.round_mw(a4)), "at the antenna jack with the attenuator at 8 and at 4 dB, a typical board. Measure each: the amplifier's gain differs by 6.5 dB from part to part"),
        ("%.1f dB" % N.NF, "noise figure from the antenna jack: how far the receiver is from an ideal one"),
        ("%.0f dB" % N.TO_PAIR, "gain from the antenna jack to the pair at the connector"),
        ("%.0f dB" % N.high_pass(1.3e3), "taken off the transmitter's own leakage by the two high-pass filters"),
        ("6 V, up to 2 A", "for everything but the tuning voltage, which comes from the battery itself: 10.5 to 26 V, 10 mA"),
        ("%d parts, %d nets" % (len(c.parts), len(c.nets)), "on 100 by 58 mm, in six layers of copper"),
    ), size=1.8, col=53.0)
    GD.colours(205.74, 139.7, 403.86, 182.88)
    out += GD.index(15.24, 185.42, 292.1, 271.78, 3, size=2.0)
    section(294.64, 185.42, 403.86, 250.19, "BEFORE YOU SWITCH IT ON")
    warn(297.18, 195.58, "- Moving air whenever the board has power: in still air the amplifier passes its limit.\n"
         "- A load or an antenna on both TX jacks before PA_EN goes high.\n"
         "- Pin 40 of the connector is the battery. No line high while V6 is off.\n"
         "- Nothing is sent over the air before the plan's section 9 is settled: into cables with attenuators all you like, into the dummy load by its own red box.\n"
         "- docs/BRINGUP.md has the first ten steps, and what each should show.", cols=52, size=1.8)
    text(297.18, 246.38, "Drawn from gen/circuit.py: change that, never these files.", size=1.27, italic=True)
    sch.EXTRA += out
