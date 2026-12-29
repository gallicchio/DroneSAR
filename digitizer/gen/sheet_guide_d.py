#!/usr/bin/env python3
"""The digitizer's page to read first, as head/gen/sheet_guide.py is for the head (another name, because both folders are on the path)."""
from sch_more import *      # noqa: F401,F403
import sch
import sch_guide as GD

G = 2.54
PAPER = "A3"
TITLE = "read this first"
SAYS = "How this board works in nine steps, its numbers, what the colours of the boxes mean, what to mind, and where each signal is."


def draw(c):
    title(20.32, 20.32, "Read this first: the head makes a chord of the echoes, and this board makes a recording of the chord")
    out = GD.steps(15.24, 43.18, 203.2, 182.88, "HOW THIS BOARD WORKS", "", (
        ("The battery comes in", "battery", "Through a fuse, and a transistor that lets nothing pass if the plug is the wrong way round. A converter makes 6 V of it, a meter counts what is taken."),
        ("Six volts become five supplies", "supplies", "First by two converters that waste little, then by three small regulators that are quiet. The two keep step with the radar's own clock."),
        ("The head is switched on", "head", "By the FPGA and not by itself. Then the FPGA tells it each sweep: when to start, how strong, on which antenna."),
        ("One clock for everything", "clock", "The head's crystal, 50 million ticks a second. It steers the sweep there and takes the samples here, so an echo changes from sweep to sweep only because we move."),
        ("The chord becomes numbers", "receiver_1", "Four signals, I and Q of two receivers. Each is filtered, then weighed at every tick on a scale of 16 384 steps."),
        ("Numbers are thinned out", "fpga", "The FPGA keeps the band in which echoes can be and drops the rest: of 350 megabytes a second 26 are left, and every echo from nearer than 1.8 km is still in them."),
        ("When, and from where", "navigation", "A satellite receiver, a motion sensor and the autopilot's own words are written down by the same count of ticks. Without them there is no image."),
        ("It is sent away", "ethernet", "In packets that each say to which sweep they belong, to a Raspberry Pi in the air or a laptop on the bench."),
        ("And it can say how it is", "monitor", "Seven supplies, the head's current, the battery, the temperature: over the network. And eight supplies on pads, for a meter."),
    ), size=2.0)
    out += GD.numbers(205.74, 43.18, 403.86, 137.16, (
        ("4 x 50 MS/s, 14 bits", "from the converters: 350 megabytes a second"),
        ("1 sample in 15", "is kept of each receiver, after a filter: a pair of I and Q 3.3 million times a second"),
        ("0.22 to 3.12 MHz", "is the band kept: echoes to 1.8 km, flat to 0.03 dB"),
        ("25.7 MB/s", "over Ethernet, 21 packets for each sweep of 1.1 ms: 15 gigabytes in ten minutes"),
        ("flat to 3.6 MHz", "the filter before each converter, three poles, against what would fold back into the band"),
        ("12.0 to 25.2 V", "a flight pack of 4 to 6 cells: 14 W with the head at work, 20 W at most (computed)"),
        ("6.12 V, 2.5 A at most", "to the head, behind a switch"),
        ("%d parts, %d nets" % (len(c.parts), len(c.nets)), "on this board; the FPGA is one of them, and is drawn in twelve pieces, each on the sheet that it serves"),
    ), size=2.2, col=63.0)
    GD.colours(205.74, 139.7, 403.86, 182.88)
    out += GD.index(15.24, 185.42, 292.1, 271.78, 3, size=2.0)
    why(17.78, 228.6, "WHY THE RADAR IS TWO BOARDS AND NOT ONE\n"
        "Everything that depends on the radio band is on the head, and most of what does not is here. A head for another band, 10 GHz say, then fits on this same board, and each half can be tried without the other. "
        "Between them stands one connector and no cable: what comes loose in the air is what was plugged by hand.", cols=80, size=1.9)
    why(157.48, 228.6, "WHY A RADAR IS MOSTLY A CLOCK\n"
        "An image is a sum over thousands of sweeps, taken in step. So the same crystal starts the sweep, takes the samples, and dates every fix of the path. If it runs a little fast, everything here runs fast together.", cols=76, size=1.9)
    section(294.64, 185.42, 403.86, 250.19, "BEFORE YOU SWITCH IT ON")
    warn(297.18, 195.58, "- Not on a flight pack: 12 V from a bench supply, its limit at 0.3 A for the first two steps.\n"
         "- The head stays off until every supply here has been measured.\n"
         "- Pin 40 of J2 is the battery, whenever the battery is in.\n"
         "- Drive nothing into J7, J8 or J2 while the board is off.\n"
         "- USB does not feed it: the battery's plug first, then the cable.\n"
         "- docs/BRINGUP_DIGITIZER.md has the first eleven steps, and what each should show.", cols=52, size=1.8)
    text(297.18, 246.38, "Drawn from gen/circuit.py: change that, never these files.", size=1.27, italic=True)
    sch.EXTRA += out
