#!/usr/bin/env python3
"""The transmitter: pad, step attenuator, power amplifier, harmonic filter, the switch between the two antennas."""
import sch
import sch_numbers as N
from sch import *      # noqa: F401,F403
from sch_blocks import pi_pad

G = 2.54
PAPER = "A3"
TITLE = "the transmitter"
SAYS = "A step attenuator, an amplifier of 1 W, a harmonic filter, and a switch: to the H antenna, the V antenna or a dummy load."


def draw(c):
    title(20.32, 20.32, "The transmitter: off, at full attenuation and on its dummy load until it is told otherwise")
    y = 104.14
    x = 27.94
    section(15.24, 43.18, 134.62, 168.91, "SET THE POWER", "8 dB away  ->  0 to 31.75 dB more")
    section(137.16, 43.18, 312.42, 168.91, "AMPLIFY", "a milliwatt  ->  up to 1.2 W")
    section(314.96, 43.18, 403.86, 168.91, "TAKE THE HARMONICS OFF")
    section(137.16, 171.45, 297.18, 284.48, "CHOOSE WHERE IT GOES")
    port(x, y, "TX_A", face="left", shape="input")
    a = pi_pad(110, x, y, "8 dB")
    u = chip("U11", a[0] + 10 * G, y, pin="RF1")
    W(a, xy(u, "RF1"))
    tag(a[0] + 5 * G, y, "TX_B", size=0.8, up=False)
    decouple(u, ["VDD", "P/S"], ["C1101", "C1102"], side=-1, rise=5 * G)
    grounds(u, ["4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "25"])
    q = xy(u, "RF2")
    e = ser("C1201", *q, lead=7 * G, text="inline")
    finish(u, size=1.0)
    tag(q[0] + 0.5 * G, y, "TX_C", size=0.8, up=False)
    pa = chip("U12", e[0] + 3 * G, y, pin="RFIN")
    W(e, xy(pa, "RFIN"))
    tag(e[0] + 0.5 * G, y, "PA_IN", size=0.8, up=False)
    grounds(pa, ["1", "2", "4", "6", "8", "11", "12", "14", "15", "16", "17", "21"])
    # the first stage's supply, behind 27 ohm
    t = xy(pa, "20")
    b = (t[0], t[1] - 2 * G)
    W(t, b)
    k = (b[0] - 5 * G, b[1])
    W(b, k)
    down("C1202", *k, text="left")
    f = up("R1201", *b, rise=G, text="left")
    flag("PA_V1", k[0], k[1])
    # the others: 10 uF at each end, and 220 pF damped by 2 ohm
    yb = decouple(pa, ["19", "18", "9"], ["C1203", "C1204", "C1206"], side=+1, rise=8 * G, pitch=5 * G)
    xs = xy(pa, "9")[0] + 15 * G
    for cap, r, net in (("C1205", "R1202", "PA_D1"), ("C1207", "R1203", "PA_D2")):
        n = (xs + 5 * G, yb)
        W((xs, yb), n)
        d = down(cap, *n, end=False)
        down(r, *d, drop=G)
        side_tag(d[0], d[1] + 0.5 * G, net)
        xs = n[0]
    q = xy(pa, "DET")
    n1 = (q[0] + 3 * G, q[1])
    n2 = (n1[0] + 5 * G, q[1])
    W(q, n1)
    W(n1, n2)
    down("R1204", *n1)
    down("C1208", *n2)
    W(n2, (n2[0] + 4 * G, q[1]))
    port(n2[0] + 4 * G, q[1], "PA_DET", shape="output", size=1.0)
    q = xy(pa, "RFOUT")
    e = ser("C1209", *q, lead=4 * G, text="inline")
    finish(pa, size=1.0)
    tag(q[0] + 0.5 * G, y, "PA_OUT", size=0.8, up=False)
    f = chip("FL2", 341.63, y, pin="IN")
    W(e, xy(f, "IN"))
    tag(e[0] + 0.5 * G, y, "PA_F", size=0.8, up=False)
    grounds(f, ["2", "4"])
    q = xy(f, "OUT")
    # the switch is drawn below: the row is full
    s = chip("U13", 187.96, 218.44, pin="RFC")
    r = xy(s, "RFC")
    xr = q[0] + 2 * G
    port(xr, y, "TX_SW", shape="output")
    W(q, (xr, y))
    W((r[0] - 12 * G, r[1]), r)
    port(r[0] - 12 * G, r[1], "TX_SW", face="left", shape="input")
    down("R1301", r[0] - 9 * G, r[1], text="right")
    decouple(s, ["VDD"], ["C1301", "C1302"], side=-1, rise=5 * G)
    grounds(s, ["1", "19", "20", "25"])
    for pin, cap, ant, j, name in (("RF1", "C1303", "ANT_H", "J1", "H"), ("RF2", "C1304", "ANT_V", "J2", "V")):
        q = xy(s, pin)
        tag(q[0] + 0.5 * G, q[1], netof("U13", pin), size=0.8)
        e = ser(cap, *q, lead=4 * G, text="inline")
        far = 7 * G
        W(e, (e[0] + far, e[1]))
        tag(e[0] + 0.5 * G, e[1], ant, size=0.8)
        down("R130" + ("3" if name == "H" else "4"), e[0] + (4 if name == "H" else 5) * G, e[1], text="left" if name == "H" else "right")
        p = sch.jack(j, e[0] + far, e[1], face="left")
        word(p[0] + 3 * G, e[1], "TX " + name, size=3.0, bold=True)
    q = xy(s, "RF3")
    e = ser("R1302", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, q[1], "TX_NC", size=0.8)
    gnd(e[0], e[1], rot=90)
    q = xy(s, "RF4")
    W(q, (q[0] + 6 * G, q[1]))
    port(q[0] + 6 * G, q[1], "TX_LOAD", shape="output")
    finish(s, size=1.0)
    # what a probe finds
    jack = lambda a: N.at_jack(a)                                        # noqa: E731
    sig(17.78, 72.39, "FROM THE SPLITTER\n%+.1f dBm" % N.SPLIT, cols=20, at=(29.21, y))
    sig(52.07, 73.66, "INTO THE ATTENUATOR\n%+.1f dBm" % N.TX_PAD, cols=21, at=(66.04, y))
    sig(139.7, 53.34, "INTO THE AMPLIFIER\n%+.1f dBm with the attenuator at 4 dB, %+.1f at 8. Its limit is +5." % (N.TX_ATT0 - 4, N.TX_ATT0 - 8), cols=20)
    sig(231.14, y - 4 * G, "OUT OF THE AMPLIFIER\n%.0f dBm at 4 dB, %.0f at 8:\na typical board" % (jack(4)[0], jack(8)[0]), cols=26, at=(246.38, y))
    sig(274.32, 187.96, "AT THE JACK\n%.0f mW at 4 dB,\n%.0f mW at 8 dB,\n0.4 mW at 31.75" % (N.mw(jack(4)[1]), N.mw(jack(8)[1])), cols=18)
    # words
    why(17.78, 53.34, "WHY THE POWER IS SET BEFORE THE AMPLIFIER\n"
        "At a milliwatt a knob of 32 dB in quarter steps costs nothing. Behind the amplifier it would burn what it takes away.", cols=52)
    note(17.78, 124.46, "U11, PE43711. The serial port sets it, so its straps are grounded. It shares SCK and MOSI with the synthesizer and wakes at 31.75 dB.\n"
         "- The 8 dB before it keep the amplifier's input under its limit even at 0 dB: +2.8 dBm on the hottest board.", cols=44)
    why(259.08, 121.92, "WHY A 1 W AMPLIFIER FOR 0.1 TO 0.25 W\n"
        "It is in stock, runs from 5 V and has its own power detector. But it is made for Wi-Fi, which needs a straight line, and a steady sweep does not: it "
        "turns 2.8 W into heat to send 0.25. A stage that saturates would waste 0.5, and none was in stock: marked for a second version.", cols=44)
    note(259.08, 53.34, "U12, QPA9501: 32 dB. Its sheet ends at 5900 MHz, the sweep at 5920: to be measured there. DET is its own detector, read slowly over I2C; R1204 and C1208 are its load. R1201: its maker's, for 5 V.\n"
         "- 10 uF at each end carry the step when it is keyed; 220 pF behind 2 ohm keep them from ringing.", cols=44)
    warn(140.97, 144.78, "NEVER LESS ATTENUATION THAN GIVES 250 mW ON THIS VERY BOARD\n"
         "From part to part its gain is 29.5 to 36 dB: 4 dB on one board, 14 on another. Silence at its input from 1 us before PA_EN changes to 1 us after. Moving air whenever the board has power.", cols=70)
    why(317.5, 53.34, "WHY A FILTER HERE\n"
        "An amplifier bends the wave, and a bent wave also holds 11.6 and 17.4 GHz, where we have no leave to send. 33 dB or more off the second, 22 off the third, for 0.8 dB of the power. It stands "
        "before the switch, so that one serves both antennas.", cols=50)
    note(317.5, 132.08, "FL2, LFCN-6000+: its short way to ground is what makes it a filter, so its two ground pads have vias beside them. It bears 9 W.", cols=50)
    why(140.97, 187.96, "WHY ONE TRANSMITTER\nAND A SWITCH\n"
        "Sent H and V in turn and heard both ways at once: HH, HV, VH, VV, four pictures from one amplifier. Two would each want measuring. The price is half the sweeps: %.0f a second each way, where "
        "an image at 5 m/s needs 243." % (909.09 / 2), cols=32)
    note(140.97, 248.92, "U13, PE42442, 33 dBm.\nSEL1 SEL0: 00 dummy load (at rest), 01 H, 10 V, 11 spare.\nR1301: it wants 0 V on its microwave pins. R1303 and R1304: an antenna that has charged itself gets rid of it.", cols=40)
    warn(241.3, 261.62, "THE SPARE THROW NEVER WITH THE AMPLIFIER ON\nR1302 bears a sixteenth of a watt. The controller's logic refuses.", cols=48)
    why(17.78, 175.26, "WHY NOTHING IS SENT UNTIL IT IS TOLD\n"
        "Three things keep a fresh or unplugged board silent: PA_EN lies low through 10 k, which would do by itself; the switch rests on the dummy load; the attenuator wakes at 31.75 dB, which leaves 0.4 mW.\n"
        "A radar that wakes sending also sends with no antenna on it, and with a hand at the jack.", cols=66, size=1.6)
    note(17.78, 223.52, "HOW A SWEEP IS KEYED (docs/HEAD_INTERFACE.md)\n"
         "- RAMP_FLAG falls: attenuator to 31.75 dB, 1 us, PA_EN low.\n"
         "- The switch changes to the other antenna.\n"
         "- The synthesizer is back at its start and still: PA_EN high.\n"
         "- 8 us before the next trigger the attenuator returns to its setting.\n"
         "All of it inside the 100 us between two sweeps.", cols=66, size=1.6)
    why(302.26, 175.26, "WHY 0.1 W IS ENOUGH\n"
        "An image takes 45 m of the flight for a spot 1 km away: some 4,000 sweeps, each heard for a millisecond. Added in step they raise its echo by 71 dB against the noise. More power also makes "
        "the transmitter's own leakage louder, and its noise with it: from 250 to 630 mW buys %.0f dB of image, not 4 (docs/SYSTEM.md)." % N.more_power(), cols=54, size=1.5)
