#!/usr/bin/env python3
"""The clock, the synthesizer that sweeps, its loop filter around an op amp, and the oscillator."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import bench_jack

G = 2.54
PAPER = "A3"
TITLE = "the clock and the sweeping synthesizer"
SAYS = "A 50 MHz clock; a synthesizer that ramps a 5.5 to 6.1 GHz oscillator through 265 MHz in 1 ms; the clock's copies for the digitizer and the bench."


def draw(c):
    title(20.32, 20.32, "A 50 MHz crystal, multiplied by 116 and swept: 5655 to 5920 MHz in one millisecond, nine hundred times a second")
    y = 104.14
    section(13.97, 43.18, 106.68, 187.96, "CLOCK", "crystal  ->  2.1 V  ->  synthesizer")
    section(109.22, 43.18, 198.12, 187.96, "SYNTHESIZER", "compares, and pushes")
    section(200.66, 43.18, 336.55, 128.27, "LOOP FILTER", "pulses of current  ->  integrator  ->  tuning voltage")
    section(200.66, 130.81, 336.55, 187.96, "FEEDBACK", "what the oscillator really makes, back to be compared", low=True)
    section(339.09, 43.18, 403.86, 187.96, "OSCILLATOR", "volts  ->  GHz")
    section(15.24, 190.5, 152.4, 284.48, "THE DIGITIZER'S CLOCK", "one wire  ->  a pair")
    section(154.94, 190.5, 294.64, 284.48, "THE BENCH'S CLOCK", "for an instrument")
    # the clock
    y1 = chip("Y1", 43.18, y, pin="OUT")
    decouple(y1, ["VDD", "OE"], ["C101"], side=+1, rise=5 * G)
    p = xy(y1, "OUT")
    tag(p[0] + 0.5 * G, y, "XO", size=0.8)
    e = ser("R101", *p, lead=3 * G, text="inline")
    r = xo = (e[0] + 2 * G, y)
    W(e, r)
    W(r, (r[0], y + 8 * G))
    port(r[0], y + 8 * G, "XO_R", face="down", shape="output", size=1.0)
    finish(y1)
    e = ser("R102", *r, lead=2 * G, text="inline")
    d = (e[0] + 2 * G, y)
    W(e, d)
    down("R103", *d, text="right")
    tag(d[0] + 0.5 * G, y, "REF_D", size=0.8)
    e = ser("C102", *d, lead=5 * G, text="inline")
    u = chip("U1", e[0] + 17 * G, y, pin="OSCin")
    W(e, xy(u, "OSCin"))
    tag(e[0] + 8 * G, y, "OSCIN", size=0.8)
    q = xy(u, "OSCin*")
    e = ser("C103", *q, dx=-1, lead=3 * G, text="inline")
    tag(q[0] - 2.5 * G, q[1], "OSCIN_N", size=0.8, up=False)
    n = (e[0] - G, q[1])
    W(e, n)
    down("R104", *n, text="right")
    tag(n[0], q[1], "REF_N", size=0.8, right=False)
    q = xy(u, "CE")
    e = ser("R112", *q, dx=-1, lead=4 * G, text="inline")
    flag("3V3_PLL", e[0], e[1], rot=270)
    tag(q[0] - 3.5 * G, q[1], "PLL_CE", size=0.8)
    # its supplies
    decouple(u, ["6", "7", "8", "18", "19"], ["C111", "C112", "C113", "C114", "C115", "C116"], side=-1, first=3 * G, rise=13 * G, pitch=4 * G, text="right")
    yb = decouple(u, ["22"], ["C118", "C117"], side=-1, rise=5 * G)
    v = xy(u, "22")
    f = (v[0] - 12 * G, yb)
    W((v[0] - 8 * G, yb), f)
    e = ser("R111", *f, dx=-1, lead=0, text="inline")
    flag("5V_RX", e[0], e[1], rot=270)
    grounds(u, ["1", "2", "3", "11", "25"])
    # the pump, the filter, the op amp
    a = xy(u, "CPout")
    c1 = (a[0] + 6 * G, y)
    W(a, c1)
    tag(a[0] + 3 * G, y, "CP", size=0.8)
    down("C301", *c1, text="right")
    e = ser("R301", *c1, lead=10 * G, text="inline")
    m = (e[0] + 2 * G, y)
    W(e, m)
    o = chip("U3", m[0] + 9 * G, y, pin="IN-")
    W(m, xy(o, "IN-"))
    tag(m[0] + G, y, "LF_IN", size=0.8, up=False)
    out = xy(o, "OUT")
    z = (out[0] + 2 * G, out[1])
    W(out, z)
    y2, y3 = y - 13 * G, y - 18 * G
    W(m, (m[0], y2), (m[0], y3))
    e = ser("R302", m[0], y2, lead=2 * G)
    e2 = ser("C302", *e, lead=3 * G)
    tag(e[0] + 0.5 * G, y2, "LF_Z", size=0.8)
    W(e2, (z[0], y2), z)
    e = ser("C303", m[0], y3, lead=6 * G)
    W(e, (z[0], y3), (z[0], y2))
    decouple(o, ["V+"], ["C306"], side=+1, rise=4 * G)
    q = xy(o, "IN+")
    n = (q[0] - 2 * G, q[1])
    W(q, n)
    low = (n[0], n[1] + 2 * G)
    W(n, low)
    down("C305", *low, text="right")
    div = (low[0] - 6 * G, low[1])
    W(low, div)
    down("R305", *div, text="right")
    tag(div[0] + G, low[1], "LF_REF", size=0.8)
    e = ser("R304", *div, dx=-1, lead=G, text="inline")
    flag("5V_CP", e[0], e[1], rot=270)
    gx = xy(o, "V-")
    gnd(*gx)
    e = ser("R303", *z, lead=5 * G)
    tag(z[0] + G, z[1], "LF_OUT", size=0.8)
    t = (e[0] + 3 * G, z[1])
    W(e, t)
    down("C304", *t, text="right")
    vco = chip("U2", t[0] + 13 * G, z[1], pin="VTUNE")
    W(t, xy(vco, "VTUNE"))
    tag(t[0] + 5 * G, z[1], "VTUNE", size=0.8)
    decouple(vco, ["VCC"], ["C201", "C202"], side=+1, first=3 * G, pitch=4 * G, rise=5 * G)
    grounds(vco, ["1", "15", "25"])
    finish(vco)
    # the synthesizer's look at what it makes
    q = xy(u, "Fin")
    e = ser("C501", *q, lead=6 * G, text="inline")
    n = (e[0] + 3 * G, q[1])
    W(e, n)
    tag(q[0] + 3 * G, q[1], "FIN", size=0.8)
    tag(e[0] + 0.5 * G, q[1], "FIN_T", size=0.8, up=False)
    down("R502", *n, text="right")
    e = ser("R501", *n, lead=3 * G, text="inline")
    W(e, (e[0] + 2 * G, q[1]))
    port(e[0] + 2 * G, q[1], "SYN", shape="input")
    q = xy(u, "Fin*")
    e = ser("C502", *q, lead=6 * G, text="inline")
    r = ser("R504", *e, lead=8 * G, text="inline")
    tag(e[0] + 0.5 * G, q[1], "FIN_R", size=0.8, up=False)
    gnd(r[0], r[1], rot=90)
    tag(q[0] + 3 * G, q[1], "FIN_N", size=0.8, up=False)
    finish(u)
    vt = (t[0] + 9 * G, z[1])
    sig(54.61, 81.28, "BEHIND 33 OHM\n50 MHz, 3.1 V", cols=18, at=(xo[0], y))
    sig(81.28, 73.66, "AT THE CHIP\n2.1 V from top to bottom: 2.8 is allowed, and faster edges are quieter", cols=22, at=(d[0] + 3 * G, y))
    note(17.78, 137.16, "Y1, YXC, 50 MHz, 3.3 V. If it runs 10 parts in a million fast, every distance is 1 cm in 1 km too long. What it may not be is noisy: "
         "a quieter one fits the same pads.", cols=42)
    why(17.78, 157.48, "WHY THE CLOCK LIVES ON THIS BOARD\n"
        "The synthesizer multiplies it by 116, and its noise with it: 41 dB. The digitizer's converters multiply it by nothing. So the crystal is on "
        "the board and the ground of the part that is particular, and the other board gets a copy.", cols=44, size=1.5)
    note(111.76, 173.99, "U1, LMX2491. The clock is doubled inside: it compares every 10 ns. LOCK says that the loop holds; "
         "RAMP_FLAG marks the straight part of the sweep; MISO reads its registers back.", cols=46)
    note(111.76, 157.48, "10 ohm with 1 uF smooth the pump's 5 V. C103, R104: the unused clock input sees about what the used one sees.", cols=30)
    warn(111.76, 53.34, "IT WAKES ASLEEP AND THE WRONG WAY ROUND\nWrite every register; CPPOL = 1, because the op amp inverts.", cols=48)
    why(203.2, 53.34, "WHY AN OP AMP\n"
        "Hot, the oscillator wants 5.5 V to reach the top of the sweep. A charge pump on 5 V stops short of that; an op amp on 9 V does not. And the pump then works "
        "into a node that never moves, half its supply, so its pushes up and down stay alike.", cols=36)
    sig(341.63, 81.28, "TUNING VOLTAGE, VTUNE\nA sawtooth of 2.5 V, 909 times a second; between 2.3 and 5.5 V on a typical part, 0.8 and 8.3 at the corners", cols=30, at=(t[0] + 8 * G, vt[1]))
    note(203.2, 80.01, "250 to 335 kHz wide, 68 degrees of margin: it has settled 7 us after the sweep turns (sim/pll_sweep.py). C302 is C0G: X7R is a microphone on a drone.", cols=30)
    sig(255.27, 134.62, "FROM THE BUFFER\n%+.0f dBm" % N.LINE, cols=20)
    why(203.2, 160.02, "HOW A CRYSTAL OF 50 MHz STEERS 5.8 GHz\n"
        "The chip divides what comes back here by N, compares it with the doubled clock, and pushes until both edges fall together: the output is N times 100 MHz. To sweep, it changes N "
        "from 56.55 to 59.20 in 50,000 steps of 20 ns.", cols=54)
    note(276.86, 160.02, "91 ohm and 49.9 bring the line down to %+.1f dBm by the plan, +0.6 at the top of the sweep: the input asks -5 to +5. The other input sees the same through C502 and R504." % N.FIN, cols=38)
    why(341.63, 53.34, "WHY NOT A CHIP WITH ITS\nOSCILLATOR INSIDE\n"
        "Those (LMX2594 and its kind) hop between dozens of narrow bands. A sweep of 265 MHz would cross several, with a jump of phase at each.", cols=34)
    note(341.63, 137.16, "U2, HMC431LP4E: 5.5 to 6.1 GHz in one stretch, 94 to 121 MHz for each volt. A microvolt on its supply or its tuning pin is a wobble in the sweep, so it has a 3.0 V "
         "of its own. Its not-connected pins are grounded.", cols=44)
    sig(386.08, 118.11, "+2 dBm", cols=12, at=(xy(vco, "RFOUT")[0] + G, z[1]))
    # the clock's two copies
    yy = 226.06
    port(38.1, yy, "XO_R", face="left", shape="input", size=1.0)
    b = chip("U6", 48.26, yy, pin="D")
    W((38.1, yy), xy(b, "D"))
    decouple(b, ["VCC"], ["C601"], side=+1, rise=5 * G)
    finish(b, shapes={"Y": "output", "Z": "output"})
    sig(xy(b, "Y")[0] + 9 * G, yy - 3 * G, "TO THE CONNECTOR\n50 MHz, LVDS: 0.35 V between two wires that swing opposite ways", cols=28)
    port(180.34, yy, "XO_R", face="left", shape="input", size=1.0)
    b2 = chip("U7", 190.5, yy, pin="A")
    W((180.34, yy), xy(b2, "A"))
    decouple(b2, ["VCC"], ["C701"], side=+1, rise=5 * G)
    q = xy(b2, "Y")
    e = ser("R701", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, yy, "CLK_Y", size=0.8)
    tag(e[0] + 0.5 * G, yy, "CLK_S", size=0.8)
    e = ser("C702", *e, lead=3 * G, text="inline")
    W(e, (e[0] + 4 * G, yy))
    tag(e[0] + 0.5 * G, yy, "CLK_J", size=0.8)
    bench_jack("J6", e[0] + 4 * G, yy, "CLK", "50 MHz, behind 50 ohm")
    finish(b2)
    why(17.78, 251.46, "WHY THE DIGITIZER COUNTS BY THIS CLOCK\n"
        "Every sample then has a fixed place in the sweep, every sweep starts on the same edge, and no beat between two clocks can appear in an image. "
        "A pair, because what the ground between two boards does to both wires cancels at the far end.", cols=66, size=1.5)
    note(157.48, 251.46, "U7: a counter reads the true frequency here, or ECP5-2ADC-2DAC takes its clock from it (that board can record two of the four channels "
         "before the digitizer exists). C702 keeps direct current out of the instrument, which would ask more of U7 than it is made for.", cols=66, size=1.5)
    why(299.72, 195.58, "WHY 265 MHz IN ONE MILLISECOND\n"
        "Width is resolution: c/2B = %.2f m. It is the amateur band less 5 MHz at each end.\n"
        "Slowness is ease: %.2f kHz of tone for a metre, so ground at 1.5 km is %s, for converters of megahertz and not gigahertz. And a longer sweep puts more energy into an echo.\n"
        "Often enough: at 5 m/s the drone has moved %.1f mm by the next one." % (N.C / 2 / N.B, N.PER_M / 1e3, N.tone(1500), 5 / 909.0 * 1e3), cols=54, size=1.5)
