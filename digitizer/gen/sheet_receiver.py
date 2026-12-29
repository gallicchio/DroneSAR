#!/usr/bin/env python3
"""One receiver pair's way: two channels of the head, their drivers and filters, the converter, and the FPGA's bank that takes its numbers."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "receiver %d: from the head's pairs to numbers"
SAYS = "Receiver %d, I and Q: a gain of a quarter, three low-pass poles, 14 bits at 50 MS/s, 16 lines into the FPGA."


def driver(name, ref, x, y):
    """A channel from its port at x to the converter's two rows, y the amplifier's middle. Returns the two rows' ends (P's, N's)."""
    n = ref[1:]
    yt, yb = y - 2 * G, y + 2 * G
    u = chip(ref, x + 26 * G, y)
    ends = {}
    #   the leg, its row, its resistors' digit, the input's node, the output it is fed back from, that output's row
    for leg, yy, k, node, out, s in (("P", yt, 1, name + "_XP", name + "_ON", -1), ("N", yb, 2, name + "_XN", name + "_OP", 1)):
        port(x, yy, name + leg, face="left", shape="input")
        e = ser("R%s%d1" % (n, k), x, yy, lead=2 * G, text="inline" if s < 0 else "below")
        q = xy(u, "VIN+" if s < 0 else "VIN-")
        W(e, q)
        a = (e[0] + 3 * G, yy)
        tag(e[0] + 4 * G, yy, node, size=0.8, up=s < 0)
        o = xy(u, "VOUT-" if s < 0 else "VOUT+")
        z = (o[0] + 4 * G, yy)
        W(o, z)
        tag(o[0] + 0.5 * G, yy, out, size=0.8, up=s < 0)
        # the feedback, round the amplifier: the resistor's loop and outside it the capacitor's
        far = 12.5 if s < 0 else 13.5                                   # below, the common mode's label wants the room
        y1, y2 = y + s * far * G, y + s * (far + 3) * G
        W(a, (a[0], y1), (a[0], y2))
        W(z, (z[0], y1), (z[0], y2))
        for part, yl in (("R%s%d2" % (n, k), y1), ("C%s%d1" % (n, k), y2)):
            l, r = H(part, q[0] + 5.08 + 10.16, yl, text="inline")
            W((a[0], yl), l)
            W(r, (z[0], yl))
        # out: the resistor, the coil, and the capacitor across the pair
        kk = {"_OP": (1, "P"), "_ON": (2, "N")}[out[len(name):]]
        e = ser("R%s%d3" % (n, kk[0]), *z, lead=3 * G, text="inline" if s < 0 else "below")
        tag(e[0] + 0.5 * G, yy, "%s_R%s" % (name, kk[1]), size=0.8, up=s < 0)
        e = ser("L%s%d1" % (n, kk[0]), *e, lead=5 * G, text="inline" if s < 0 else "below")
        m = (e[0] + 5 * G, yy)
        W(e, m)
        tag(e[0] + 2 * G, yy, "%s_A%s" % (name, kk[1]), size=0.8, up=s < 0)
        ends[kk[1]] = m
    xc = ends["P"][0]
    V("C%s31" % n, xc, y)
    for yy in (yt, yb):
        W((xc, yy), (xc, y + (3.81 if yy > y else -3.81)))
    # its supply on top, the common mode and the enable below
    decouple(u, ["VS+"], ["C%s01" % n], side=+1, rise=2 * G, pitch=7 * G)
    q = xy(u, "VOCM")
    m = (q[0], q[1] + 2 * G)
    W(q, m)
    W(m, (m[0], m[1] + G))
    port(m[0], m[1] + G, "VOCM", face="down", shape="input", size=1.0)
    cc = (m[0] + 6 * G, m[1])
    W(m, cc)
    down("C%s02" % n, *cc, drop=0, text="right")
    q = xy(u, "PD")
    W(q, (q[0], q[1] + G - 1.27), (q[0] + 2.5 * G, q[1] + G - 1.27))
    port(q[0] + 2.5 * G, q[1] + G - 1.27, "DRV_EN", shape="input", size=1.0)
    finish(u)
    return ends


def draw(c, k):
    title(20.32, 20.32, "Receiver %d: an echo comes in as a tone between two wires and leaves as 14 bits, fifty million times a second" % k)
    names = [ch for ch in circuit.CHANNELS if ch[2] == ("U21", "U22")[k - 1]]
    (n1, a1, adc, h1), (n2, a2, adc_, h2) = names
    assert adc == adc_ and (h1, h2) == ("A", "B")
    t = "AB"[k - 1]
    x, y1 = 40.64, 93.98
    section(15.24, 43.18, 134.62, 234.95, "SCALE TO A QUARTER", "10 k  ->  driver  ->  first pole")
    section(137.16, 43.18, 332.74, 250.19, "FILTER, CONVERT, HAND OVER", "coil and capacitor  ->  14 bits  ->  33 ohm  ->  FPGA")
    y2 = y1 + 36 * G                                                     # as far apart as the converter's two inputs
    e1 = driver(n1, a1, x, y1)
    e2 = driver(n2, a2, x, y2)
    xa = e1["N"][0] + 5 * G
    u = chip(adc, xa, y1 - 2 * G, pin="VIN-A")
    for e, half in ((e1, "A"), (e2, "B")):
        for leg, pin in (("N", "VIN-"), ("P", "VIN+")):
            W(e[leg], xy(u, pin + half))
    n = adc[1:]
    # the clock: its termination, and a capacitor in each leg (the converter biases its own pins)
    qp, qn = xy(u, "CLK+"), xy(u, "CLK-")
    xt = xa - 13 * G
    for pin, cap, s_ in (("CLK-", "C20%d2" % k, "N"), ("CLK+", "C20%d1" % k, "P")):
        q = xy(u, pin)
        e = ser(cap, *q, dx=-1, lead=3 * G, text="inline" if s_ == "N" else "below")
        tag(q[0] - 2.4 * G, q[1], "CK%s_%sC" % (t, s_), size=0.8, up=s_ == "N")
        W(e, (xt, q[1]), (xt - 3 * G, q[1]))
        port(xt - 3 * G, q[1], "CK%s_%s" % (t, s_), face="left", shape="input", size=1.0)
    V("R20%d1" % k, xt, (qp[1] + qn[1]) / 2, text="left")
    for q in (qp, qn):
        W((xt, q[1]), (xt, (qp[1] + qn[1]) / 2 + (3.81 if q[1] > (qp[1] + qn[1]) / 2 else -3.81)))
    # the serial port, with the select held high
    for pin, net in (("SCLK/DFS", "ADC_SCLK"), ("SDIO/DCS", "ADC_SDIO"), ("CSB", "ADC_CS" + t)):
        q = xy(u, pin)
        W(q, (q[0] - 12 * G, q[1]))
        port(q[0] - 12 * G, q[1], net, face="left", shape="bidirectional" if "SDIO" in pin else "input", size=1.0)
    q = xy(u, "CSB")
    up("R%s02" % n, q[0] - 4 * G, q[1], rise=0)
    # its supplies: the analog one behind a bead of its own
    av = "1V8A_" + t
    pins = ["49", "50", "53", "54", "59", "60", "63", "64"]
    yb = decouple(u, pins, ["C%s%02d" % (n, j) for j in (2, 3, 4, 5, 1)], side=-1, rise=5 * G)
    x0 = xy(u, "49")[0] - 5 * 4 * G
    e = ser("FB" + n, x0, yb, dx=-1, lead=4 * G, text="below")
    flag("1V8A", *e)
    decouple(u, ["10", "19", "28", "37"], ["C%s%02d" % (n, j) for j in (7, 8, 9, 10, 6)], side=+1, rise=5 * G)
    # its own reference, 1.0 V, its middle and the resistor that sets its currents
    q = xy(u, "RBIAS")
    down("R%s01" % n, *q, text="left")
    side_tag(q[0], q[1] + 1.27, adc + "_RBIAS", right=False)
    q = xy(u, "VCM")
    down("C%s13" % n, *q)
    side_tag(q[0], q[1] + 1.27, adc + "_VCM")
    q = xy(u, "VREF")
    m = (q[0], q[1] + 4 * G)
    W(q, m)
    down("C%s11" % n, *m, drop=0)
    m2 = (m[0] + 4 * G, m[1])
    W(m, m2)
    down("C%s12" % n, *m2, drop=0)
    side_tag(q[0], q[1] + 1.27, adc + "_VREF")
    grounds(u, ["56", "3", "47", "48", "65"], drop=G)
    # sixteen lines to the FPGA, 33 ohm in each at the converter
    f = fpga_unit("converter " + t, xy(u, "DCOA")[0] + 14 * G, xy(u, "D0A")[1], pin="AD%s_D0" % t)
    for j, bit in enumerate(fpga.BITS + ["DCO"]):
        q = xy(u, {"OR": "ORA", "DCO": "DCOA"}.get(bit, bit + "A"))
        tag(q[0] + 0.5 * G, q[1], "%s_%s" % (adc, bit), size=0.8)
        e = ser("R%s%d" % (n, 11 + j), *q, lead=5 * G, text="inline", fsize=0.9)
        z = xy(f, "AD%s_%s" % (t, bit))
        tag(e[0] + 0.5 * G, q[1], "AD%s_%s" % (t, bit), size=0.8)
        W(e, z)
    finish(f)
    finish(u)
    xb = xy(u, "D0B")
    word(xb[0] + 2 * G, xb[1] + 7 * G, "Channel B's own outputs stay open:")
    word(xb[0] + 2 * G, xb[1] + 8.2 * G, "both channels leave on channel A's pins.")
    # what is on the wires, and why it is as it is
    sig(17.78, 53.34, "FROM THE HEAD\nEchoes, 0.2 to 3.1 MHz, about 0 V, never more than 2.3 V each way on a leg", cols=30)
    sig(e1["N"][0] - 15 * G, y1 + 5 * G, "A QUARTER OF IT\nabout 1.07 V; 2 V peak to peak between the legs is full scale", cols=30)
    sig(xa - 22 * G, qp[1] + 2 * G, "50 MHz, LVDS, from the fan-out", cols=16)
    sig(xy(f, "AD%s_DCO" % t)[0] - 9 * G, xy(f, "AD%s_DCO" % t)[1] + 5 * G, "TO THE FPGA\n1.8 V. I on one edge of DCO, Q on the other: 100 Mb/s a line", cols=44)
    note(260.35, xb[1] + 20 * G, "%s, AD9251: two converters of 14 bits. SENSE low: its own 1.0 V reference, a span of 2 V. SYNC, OEB, PDWN low: free-running, outputs on, awake." % adc, cols=60)
    note(17.78, 116.84, "%s, %s, THS4521, 1 mA each: the band ends at 3.6 MHz, and a faster one would only be hotter.\n- 10 k at the input leaves the head's high-pass where it is.\n- 1.07 V in the middle: their least is 1.0." % (a1, a2), cols=28)
    sch.SIZE = 1.5
    X = 335.28
    why(X, 45.72, "WHY A GAIN OF A QUARTER\n"
        "A half would fill the converter with 4 V peak to peak from the head. But when something overloads the receiver the head can swing 2.3 V a leg, and a half would put 2.5 V on a pin that stands 1.93. "
        "At a quarter it never sees more than 1.90. It costs 0.15 dB of noise and not one part.", cols=48)
    why(X, 83.82, "WHY THREE LOW-PASS POLES\n"
        "Sampled at 50 MHz, a signal at 47 looks exactly like one at 3. Wi-Fi comes out of the mixer up there, so it has to go before it is sampled: with the head's own pole, 61 dB from 46 MHz up "
        "(sim/digitizer_frontend.py). 5.1 pF over 2.49 k is one; 47 ohm, 2.2 uH and 82 pF make two.", cols=48)
    why(X, 129.54, "WHY 5 % COILS AND 1 % CAPACITORS\n"
        "What differs between I and Q is a ghost of every echo on the wrong side. These leave 0.25 dB of difference at the band's end, and the head's own test signal takes all but 0.004 of it out.", cols=48)
    why(X, 157.48, "WHY BOTH CHANNELS ON ONE SET OF PINS\n"
        "I on one edge of the clock, Q on the other: 16 lines and not 32, one FPGA bank a chip. It is switched on over the serial port (register 0x14). Should that fail, channel A still comes, and I1 with I2 "
        "still makes an image.", cols=48)
    why(X, 200.66, "WHY 1.8 V AND 33 OHM\n"
        "Every edge on these lines is a small transmitter beside the signal. Low swings and slow edges make it smaller.", cols=48)
    why(17.78, 240.03, "WHY 14 BITS\n"
        "The faintest ground and the loudest wall come in at the same moment. Driver and converter add 0.2 dB to the receiver's own noise, and with 100 mW sent a large building 150 m away still stays 26 dB under full scale. Twelve bits would do; this one was in stock, and cheaper.", cols=80, size=1.7)
