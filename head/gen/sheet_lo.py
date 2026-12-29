#!/usr/bin/env python3
"""From the oscillator to everything that needs its sweep: a pad, the buffer, the filter, two taps and two splitters."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import pi_pad, star, lna, bench_jack

G = 2.54
PAPER = "A3"
TITLE = "the sweep's buffer, filter and splitters"
SAYS = "The oscillator's +2 dBm, made strong and clean, then shared between the transmitter, both mixers, the loop that steers it, and a bench jack."


def draw(c):
    title(20.32, 20.32, "One oscillator feeds the transmitter and both receivers: that is what makes this a radar and not three radios")
    y = 116.84
    x = 38.1
    section(15.24, 43.18, 203.2, 203.2, "BUFFER", "6 dB thrown away  ->  amplifier  ->  band-pass")
    section(208.28, 43.18, 403.86, 97.79, "TWO SAMPLES", "one for the loop, one for the bench")
    section(208.28, 100.33, 403.86, 203.2, "SPLITTERS", "a share to the transmitter, a share to each mixer")
    port(x, y, "VCO", face="left", shape="input")
    a = pi_pad(20, x, y, "6 dB")
    W(a, (a[0] + 4 * G, y))
    tag(a[0] + 2 * G, y, "BUF_IN", size=0.8)
    u, b = lna("U4", a[0] + 4 * G, y, out=8 * G)
    tag(b[0] - 3 * G, y, "BUF_OUT", size=0.8)
    f = chip("FL1", b[0], y, pin="IN")
    s = xy(f, "OUT")
    j = (213.36, y)
    W(s, j)
    finish(f)
    # up: the loop's share and the bench's
    k = (j[0], j[1] - 13 * G)
    W(j, k)
    W(k, (k[0] + 8 * G, k[1]))
    port(k[0] + 8 * G, k[1], "SYN", shape="output")
    k2 = (k[0], k[1] - 9 * G)
    W(k, k2)
    e = ser("R503", *k2, lead=2 * G)
    W(e, (e[0] + 6 * G, e[1]))
    tag(e[0] + G, e[1], "SYN_J", size=0.8)
    bench_jack("J5", e[0] + 6 * G, e[1], "SYN", "the sweep, 16 dB down")
    # on: the two splitters
    p, q = star(41, j[0] + 4 * G, y, drop=14 * G, reach=6 * G, low=6 * G)
    W(j, (j[0] + 4 * G, y))
    port(p[0], p[1], "TX_A", shape="output")
    p2, q2 = star(42, q[0], q[1], drop=9 * G, reach=6 * G)
    tag(q[0] - 3 * G, q[1], "LO", size=0.8)
    port(p2[0], p2[1], "LO_1", shape="output")
    port(q2[0], q2[1], "LO_2", shape="output")
    # what a probe finds
    sig(17.78, y - 18 * G, "FROM THE OSCILLATOR\n%+.0f dBm, 5655 to 5920 MHz in 1 ms" % N.VCO, cols=24, at=(40.64, y))
    sig(66.04, y - 10 * G, "BEHIND THE PAD\n%+.0f dBm" % N.PAD, cols=16, at=(73.66, y))
    sig(160.02, y - 13 * G, "BEHIND THE BUFFER\n%+.1f dBm" % N.BUF, cols=20, at=(165.1, y))
    sig(p[0] - 10 * G, y - 4 * G, "TO THE TRANSMITTER\n%+.1f dBm" % N.SPLIT, cols=22, at=(p[0] - 3 * G, y))
    sig(p2[0] - 8 * G, p2[1] - 7 * G, "TO EACH MIXER'S BALUN\n%+.1f dBm, and %+.0f behind it, where 0 is asked" % (N.LO_SPLIT, N.LO_MIX), cols=26, at=(p2[0] - 3 * G, p2[1]))
    sig(j[0] + 14 * G, k[1] - 2 * G, "ON THIS LINE\n%+.0f dBm. The synthesizer's sheet takes %+.1f dBm of it with 91 ohm, where its input wants -5 to +5." % (N.LINE, N.FIN), cols=38)
    # words
    why(17.78, 154.94, "WHY 6 dB ARE THROWN AWAY BEFORE AN AMPLIFIER\n"
        "An oscillator changes its frequency when its load changes: this one by some 9 MHz. The pad and the amplifier's isolation stand between it and "
        "everything that switches or can be unplugged. The loop would correct such a push too, but only as fast as it is wide, some 300 kHz.", cols=52)
    note(17.78, 180.34, "U4, QPL9503: the receivers' low-noise amplifier, used for its 21.6 dB (one part, three places). Here it just begins to compress, which steadies the level over the "
         "sweep. 4.3 k sets its 56 mA, 18 nH feeds it, 0.2 and 0.4 pF match it at 5 to 6 GHz (its maker's board).", cols=52)
    why(124.46, 154.94, "WHY A FILTER BEHIND IT\n"
        "A mixer answers to every frequency on its oscillator port. An oscillator and an amplifier near its limit also make twice and three times the sweep. FL1 passes 5150 to 5925 MHz and "
        "costs 0.6 dB.", cols=44)
    why(312.42, 50.8, "WHY THE LOOP LISTENS HERE\n"
        "Behind the buffer the signal is strong enough for the synthesizer, and nothing on the synthesizer's side reaches the oscillator. The buffer's and the filter's few "
        "nanoseconds cost the loop under one degree of its margin of 68.", cols=50)
    note(312.42, 76.2, "J5, for a spectrum analyzer: is it locked, how wide does it sweep, which false tones does it make? "
         "What is plugged in there moves the loop's own input by %.1f dB and no more." % (N.FIN - N.FIN_JACK), cols=50)
    why(309.88, 121.92, "WHY RESISTORS SHARE IT OUT\n"
        "Three of 16.5 ohm keep every line at 50 ohm at any frequency, with nothing to tune and no room taken. Each splitter costs 6 dB, half of it burnt. A Wilkinson burns none in "
        "theory and asks for a quarter wave of line in each arm. The buffer had the 3 dB to spare.", cols=50)
    why(309.88, 154.94, "WHY THE MIXERS ARE FED FROM BEFORE THE POWER AMPLIFIER\n"
        "They then have the same oscillator level whatever power is sent, and with the transmitter off. The price: the power amplifier's own unevenness no longer cancels in the "
        "mixers. The calibration path measures it instead.", cols=50)
    why(20.32, 210.82, "WHY ONE OSCILLATOR, AND NOT ONE FOR EACH JOB\n"
        "A receiver here does not measure a frequency. It compares the echo with the sweep that is being sent at that moment, and an image is made of the phase between the two: "
        "a thing 3 mm nearer is 45 degrees of it. What this oscillator does wrong it does on both sides of that comparison, so for a short delay it cancels: of its phase noise 1 MHz away, all but 1/1000 of the "
        "power for the transmitter's own leakage, 5 ns late. Two oscillators, however good, would share nothing to cancel.", cols=80, size=1.5)
