#!/usr/bin/env python3
"""From the oscillator to everything that needs its sweep: a pad, the buffer, the filter, two taps and two splitters."""
import sch
from sch import *      # noqa: F401,F403
from sch_blocks import pi_pad, star, lna, bench_jack

G = 2.54
PAPER = "A3"
TITLE = "the sweep's buffer, filter and splitters"
SAYS = "+2 dBm from the oscillator, buffered and filtered, to the transmitter, both mixers, the synthesizer and a bench jack."


def draw(c):
    title(20.32, 20.32, "One oscillator feeds the transmitter and both receivers: that is what makes this a radar and not three radios")
    y = 116.84
    x = 40.64
    port(x, y, "VCO", face="left", shape="input")
    a = pi_pad(20, x, y, "6 dB")
    W(a, (a[0] + 4 * G, y))
    tag(a[0] + 2 * G, y, "BUF_IN", size=0.8)
    u, b = lna("U4", a[0] + 4 * G, y, out=8 * G)
    tag(b[0] - 3 * G, y, "BUF_OUT", size=0.8)
    f = chip("FL1", b[0], y, pin="IN")
    s = xy(f, "OUT")
    j = (s[0] + 2 * G, y)
    W(s, j)
    finish(f)
    port(j[0], j[1] + 22 * G, "SYN", face="down", shape="output", size=1.0)
    W(j, (j[0], j[1] + 22 * G))
    word(j[0] + 2 * G, j[1] + 25 * G, "to the synthesizer's own input")
    k = (j[0], j[1] - 14 * G)
    W(j, k)
    e = ser("R503", *k, lead=2 * G)
    W(e, (e[0] + 6 * G, e[1]))
    tag(e[0] + G, e[1], "SYN_J", size=0.8)
    bench_jack("J5", e[0] + 6 * G, e[1], "SYN", "the sweep, 16 dB down")
    p, q = star(41, j[0], y, drop=14 * G, reach=4 * G, low=6 * G)
    port(p[0], p[1], "TX_A", shape="output")
    p2, q2 = star(42, q[0], q[1], drop=10 * G, reach=4 * G)
    tag(q[0] - 3 * G, q[1], "LO", size=0.8)
    port(p2[0], p2[1], "LO_1", shape="output")
    port(q2[0], q2[1], "LO_2", shape="output")
    sig(p[0] - 14 * G, y - 5 * G, "+9.5 dBm to the transmitter", cols=30)
    sig(p2[0] - 6 * G, p2[1] - 5 * G, "+3.5 dBm to each mixer's balun", cols=30)
    about(u, "QPL9503, low-noise amplifier used as a buffer: 21.6 dB (data sheet, 5.5 GHz). +2 dBm from the oscillator, -4 after the pad, +17.5 here, where it begins to compress at the top of the sweep, which only steadies the level (sim/level_plan.py).\n"
             "- What the lines beyond it do, a switch thrown or a cable pulled off, cannot pull the oscillator: the pad and the buffer's "
             "isolation stand between.\n"
             "- 4.3 k sets its current, 56 mA typical. 18 nH feeds it. 0.2 pF and 0.4 pF match its ends at 5 to 6 GHz (data sheet's board).", cols=62, dy=4 * G)
    note(s[0] - 6 * G, y + 32 * G, "Each splitter is three resistors of 16.5 ohm. It keeps every line at 50 ohm whatever the frequency, and costs 6 dB, of which "
         "half is burnt in the resistors. A Wilkinson would save 3 dB and need a quarter wave of board.", cols=56)
    about(f, "Band-pass, 5150 to 5925 MHz: takes the oscillator's harmonics off before the mixers can use them.", cols=34, dy=G)
