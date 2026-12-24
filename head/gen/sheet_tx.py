#!/usr/bin/env python3
"""The transmitter: pad, step attenuator, power amplifier, harmonic filter, the switch between the two antennas."""
import sch
from sch import *      # noqa: F401,F403
from sch_blocks import pi_pad

G = 2.54
PAPER = "A3"
TITLE = "the transmitter"
SAYS = "A step attenuator, an amplifier of up to 0.6 W, a harmonic filter, and a switch: H, V or a dummy load."


def draw(c):
    title(20.32, 20.32, "The transmitter: off, at full attenuation and on its dummy load until it is told otherwise")
    y = 109.22
    x = 30.48
    port(x, y, "TX_A", face="left", shape="input")
    a = pi_pad(110, x, y, "8 dB")
    u = chip("U11", a[0] + 10 * G, y, pin="RF1")
    W(a, xy(u, "RF1"))
    tag(a[0] + 5 * G, y, "TX_B", size=0.8, up=False)
    decouple(u, ["VDD", "P/S"], ["C1101", "C1102"], side=-1, rise=5 * G)
    grounds(u, ["4", "6", "7", "8", "9", "10", "11", "12", "13", "15", "25"])
    q = xy(u, "RF2")
    e = ser("C1201", *q, lead=4 * G, text="inline")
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
    f = chip("FL2", e[0] + 13 * G, y, pin="IN")
    W(e, xy(f, "IN"))
    tag(e[0] + 0.5 * G, y, "PA_F", size=0.8, up=False)
    grounds(f, ["2", "4"])
    q = xy(f, "OUT")
    # the switch is drawn below: the row is full
    s = chip("U13", 220.98, 213.36, pin="RFC")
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
        W(e, (e[0] + 7 * G, e[1]))
        tag(e[0] + 2 * G, e[1], ant, size=0.8)
        p = sch.jack(j, e[0] + 7 * G, e[1], face="left")
        word(p[0] + 3 * G, e[1], "TX " + name, size=3.0, bold=True)
    q = xy(s, "RF3")
    e = ser("R1302", *q, lead=4 * G, text="inline")
    tag(q[0] + 0.5 * G, q[1], "TX_NC", size=0.8)
    gnd(e[0], e[1], rot=90)
    q = xy(s, "RF4")
    W(q, (q[0] + 6 * G, q[1]))
    port(q[0] + 6 * G, q[1], "TX_LOAD", shape="output")
    finish(s, size=1.0)
    about(u, "PE43711, step attenuator, 0 to 31.75 dB in steps of 0.25, set over the serial lines it shares with the synthesizer. It wakes at 31.75 dB.\n"
             "- The 8 dB pad before it keeps the amplifier's input under its +5 dBm limit, even with the attenuator at 0.", cols=48, dy=2 * G)
    about(pa, "QPA9501, power amplifier, 4.9 to 5.9 GHz, 32 dB. 0.1 to 0.25 W is what this radar needs, 8 to 4 dB in the attenuator. 0 dB would give 0.6 W and ask its regulator for all it has: keep to 4 dB or more.\n"
              "- PA_EN rests low. Before it changes, the attenuator goes to 31.75 dB: the maker wants no signal at the input when the amplifier is switched (docs/HEAD_INTERFACE.md).\n"
              "- DET is its own power detector, read over I2C.", cols=56, dy=2 * G)
    about(f, "LFCN-6000+, low-pass, 9 W: 30 dB off the second and third harmonics.", cols=30, dy=2 * G)
    note(40.64, 220.98, "PE42442, 33 dBm. TX_SEL1, TX_SEL0: 01 is H, 10 is V, 00 is the dummy load and the calibration path, where it rests.\n"
             "- It wants 0 V on its microwave pins: R1301 sees to it.", cols=56)
