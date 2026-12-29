#!/usr/bin/env python3
"""The battery's way in, its monitor, and the converter to 6 V."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "battery in, 6 V out"
SAYS = "12 to 25 V from a 4S or 6S pack: a fuse, a transistor against reversal, a suppressor, a monitor. Then 6.12 V, 5 A."


def draw(c):
    title(20.32, 20.32, "Power comes in on one lead: a pack of 4 to 6 cells, whichever way round, gives 6.12 V or nothing")
    y = 83.82
    section(15.24, 43.18, 110.49, 114.3, "KEEP THE WRONG THINGS OUT")
    section(113.03, 43.18, 196.85, 114.3, "TAKE THE BLOW, AND STORE")
    section(15.24, 115.57, 196.85, 186.69, "THE BATTERY'S METER")
    section(199.39, 43.18, 403.86, 186.69, "12 TO 25 V  ->  6.12 V", "chop  ->  coil  ->  capacitors")
    # in: fuse, reverse protection, shunt
    j = chip("J1", 45.72, y, pin="PLUS")
    a = xy(j, "PLUS")
    e = ser("F1", *a, lead=4 * G)
    tee(a[0] + 2 * G, y)
    flag("VIN", a[0] + 2 * G, y)
    finish(j)
    q = chip("Q1", e[0] + 5 * G, y, pin="D", rot=90, ref_at=(e[0] + 7 * G, y - 8.0), val_at=(e[0] + 7 * G, y - 5.8), justify="center")
    W(e, xy(q, "D"))
    tag(e[0] + G, y, "VIN_F", size=0.8)
    s, g = xy(q, "S"), xy(q, "G")
    p = (s[0] + 4 * G, y)                                                # after the transistor
    W(s, p)
    tag(s[0] + 0.5 * G, y, "VIN_P", size=0.8)
    m = (g[0], y + 5 * G)
    W(g, m)
    k = (p[0], m[1])
    t, b = V("D3", p[0], (y + m[1]) / 2)
    W(p, t)
    W(b, k)
    W(m, k)
    tag(m[0] + 0.5 * G, m[1], "Q1_G", size=0.8)
    down("R101", *m, text="left")
    r = (p[0] + 7 * G, y)
    W(p, r)
    e = ser("R102", *r, lead=0)
    v = (e[0] + 2 * G, y)
    W(e, v)
    # the monitor, across the shunt: drawn turned, so that its two sense lines do not cross
    yu = y + 22 * G
    u = chip("U8", r[0] - 8 * G, yu, pin="IN+", mirror="y")
    ip, im, vb = xy(u, "IN+"), xy(u, "IN-"), xy(u, "VBUS")
    tee(*r)
    t, b = V("R801", r[0], y + 15 * G, text="left")
    W(r, t)
    J(*r)
    W(b, (r[0], ip[1]), ip)
    tee(*v)
    t, b = V("R802", v[0], y + 15 * G, text="left")
    W(v, t)
    W(b, (v[0], im[1]), im)
    xc = ip[0] + 4 * G
    V("C801", xc, (ip[1] + im[1]) / 2, text="left")
    tee(xc, ip[1])
    tee(xc, im[1])
    for q_, s_ in ((ip, -1), (im, 1)):
        W((xc, q_[1]), (xc, (ip[1] + im[1]) / 2 + s_ * 3.81))
    tag(ip[0] + 5 * G, ip[1], "U8_P", size=0.8)
    tag(im[0] + 5 * G, im[1], "U8_N", size=0.8, up=False)
    tee(v[0] + G, y)
    W(vb, (v[0] + G, vb[1]), (v[0] + G, y))                              # not behind R802: 30 uA flow in here
    decouple(u, ["VS"], ["C802"], side=-1, first=7 * G)
    for pin, net, shape in (("SDA", "MON_SDA", "bidirectional"), ("SCL", "MON_SCL", "input")):
        q_ = xy(u, pin)
        port(q_[0] - G, q_[1], net, face="left", shape=shape)
        W(q_, (q_[0] - G, q_[1]))
    finish(u)
    # the suppressor and what the converter draws its pulses from
    last = v
    for k_, part in enumerate(("D1", "C101", "C102", "C103", "C104")):
        n = (v[0] + (3 + 5 * k_) * G, y)
        W(last, n)
        down(part, *n)
        last = n
    f = (last[0] + 3 * G, y)
    W(last, f)
    flag("VBAT", *f)
    # the converter
    d = (f[0] + 6 * G, y)
    W(f, d)
    cx = d[0] + 6 * G + 5.08 + 12.7
    u = chip("U1", d[0] + 6 * G, y, pin="VIN", val_at=(cx + 3.0, y + 15.24 * G + 1.0))
    W(d, xy(u, "VIN"))
    en, rt = xy(u, "EN"), xy(u, "RT/CLK")
    t, b = V("R111", d[0], (y + en[1]) / 2, text="left")
    W(d, t)
    W(b, (d[0], en[1]))
    W((d[0], en[1]), en)
    tag(d[0] + G, en[1], "U1_EN", size=0.8)
    down("R112", d[0], en[1], text="left")
    n = (rt[0] - 2 * G, rt[1])
    W(rt, n)
    down("R116", *n, text="right")
    e = ser("C118", *n, dx=-1, lead=2 * G, text="below")
    tag(n[0] - 0.5 * G, n[1], "U1_RT", size=0.8, right=False)
    W(e, (e[0] - G, e[1]), (e[0] - G, e[1] + 5 * G))
    port(e[0] - G, e[1] + 5 * G, "SYNC6", face="down", shape="input")
    bo, sw, fb, co = (xy(u, p_) for p_ in ("BOOT", "SW", "FB", "COMP"))
    xb = bo[0] + 3 * G
    W(bo, (xb, bo[1]))
    t, b = V("C111", xb, (bo[1] + sw[1]) / 2)
    W((xb, bo[1]), t)
    W(b, (xb, sw[1]))
    tag(bo[0] + 0.5 * G, bo[1], "U1_BOOT", size=0.8)
    xd = xb + 4 * G
    W(sw, (xd, sw[1]))
    tee(xb, sw[1])
    tag(sw[0] + 0.3 * G, sw[1], "U1_SW", size=0.8, up=False)
    down("D2", xd, sw[1])
    e = ser("L1", xd, sw[1], lead=2 * G, text="inline")
    last = e
    for k_ in range(4):
        n = (e[0] + (2 + 5 * k_) * G, sw[1])
        W(last, n)
        down("C%d" % (112 + k_), *n)
        last = n
    xf = last[0] + 5 * G
    yf = fb[1] + 4 * G
    W(last, (xf, sw[1]))
    W((xf, sw[1]), (xf + 3 * G, sw[1]))
    flag("V6", xf + 3 * G, sw[1])
    W(fb, (fb[0] + 1 * G, fb[1]), (fb[0] + 1 * G, yf), (xf, yf))
    tag(fb[0] + 3 * G, yf, "U1_FB", size=0.8)
    t, b = V("R113", xf, (sw[1] + yf) / 2)
    tee(xf, sw[1])
    W((xf, sw[1]), t)
    W(b, (xf, yf))
    down("R114", xf, yf)
    # its compensation
    W(co, (co[0], co[1] + 3 * G))
    n = (co[0], co[1] + 3 * G)
    side_tag(co[0], co[1] + G, "U1_COMP")
    W(n, (n[0] + 5 * G, n[1]))
    down("C117", n[0] + 5 * G, n[1])
    e = vser("R115", *n, text="left")
    side_tag(e[0], e[1] + 0.5 * G, "U1_CC", right=False)
    down("C116", *e, text="left")
    finish(u)
    # words
    sig(17.78, 53.34, "FROM THE PACK\n4S to 6S: 12.0 to 25.2 V. 1.1 A in use, 1.7 A at most (an empty 4S pack; computed)", cols=40)
    warn(64.77, 53.34, "A FUSE AT THE PACK, TOO\nF1 can break 50 A, and a flight pack gives more. F1 saves this board; the fuse at the pack saves the lead and the aircraft.", cols=38)
    note(17.78, 91.44, "Q1, a P-channel transistor, 60 V, its drain to the battery. Its own diode conducts first, then the gate is pulled 12 V under the source and the channel takes over. Turned round, "
         "both stay shut.\n- D3: the gate stands 20 V, a full pack is 25.", cols=46)
    note(115.57, 55.88, "D1 holds a surge at 42 V; U1 stands 65, U8 breaks at 40 (computed: 34 at most when a pack is plugged in). It is behind Q1: before it, a pack put in backwards would blow the fuse through D1.\n"
         "- C101 is an electrolytic on purpose: its losses quiet the ring of a long lead.", cols=58)
    note(134.62, 127.0, "U8, INA226, address 0x40. 10 milliohm: 1.7 A is 17 mV. It counts what this board and the head take, and nothing else. Its sense pins are made for 36 V, and break at 40.", cols=44)
    why(134.62, 149.86, "WHY VBUS HAS A WIRE OF ITS OWN\n30 uA flow into that pin. Through R802 they would be 0.3 mV across it, and the meter would show 30 mA that nobody takes.", cols=44)
    why(17.78, 124.46, "WHY A METER\nWhat this takes from the flight battery is the first thing a pilot asks. The recorder's software asks every ten seconds.", cols=28)
    sig(332.74, 71.12, "6 V OUT\n6.12 V: 0.5 A here and 1.5 A to the head; 2.8 A at most", cols=40)
    sig(201.93, 137.16, "FROM THE FPGA\nA pulse of 60 to 100 ns every 2 us: 50 MHz over 100", cols=30)
    note(201.93, 55.88, "U1, TPS54560, 60 V, 5 A. R111 and R112: it starts at 9.8 V and stops at 8.8. The worst one its sheet allows asks 11.1, and an empty 4S pack has 12.0.", cols=58)
    why(279.4, 124.46, "WHY 6.12 V\nThe head wants 5.7 at least, and its surge clamp allows 7.0. Each volt more would be 1.5 W of heat there. 66.5 k over 10 k on 0.8 V.", cols=46)
    why(279.4, 147.32, "WHY A PULSE, AND BEHIND 18 pF\nThe FPGA lives on this supply, so a pin of it that rests high or low must do nothing: only edges pass a capacitor. A square "
        "would swing round 0 V there, 1.7 V under it, where the pin stands 0.3. A pulse of 3 to 5 % does not: it tops out between 2.2 V, where 2.0 are asked, and 3.6, the most allowed. Computed, for a pin of a few picofarads: measure it first (docs/BRINGUP_DIGITIZER.md, step 5).", cols=60)
    note(201.93, 160.02, "D2 is the hotter part of the two: 0.7 W.\nR116 alone gives 500 kHz or so, until the FPGA is awake.", cols=42)
    why(17.78, 191.77, "WHY A CONVERTER MAY SWITCH IN THE MIDDLE OF THE ECHOES\n"
        "Echoes are tones from 0.2 to 3.1 MHz, and so is the ripple of any converter with parts of a reasonable size. It is filtered, and what is left is made to keep time. "
        "500 kHz is the head's 50 MHz over 100, and from one sweep to the next, 1100 us, exactly 550 of its cycles go by: the ripple is the same in every sweep. What is the same in every sweep does not come from the ground, "
        "and it goes when the average sweep is taken off. The other two converters do the same at 1 MHz.", cols=80, size=1.8)
    why(157.48, 191.77, "WHY Q1 TAKES PULSES OF 200 A\n"
        "Pushing the plug on is the worst second of its life. The empty 100 uF behind it draws 70 to 145 A for some 20 us, through Q1's own diode (sim/plug_in.py: computed, for a lead of 30 cm or more). "
        "The first choice stood 60.\n"
        "A diode in its place would do against a pack turned round, and lose half a volt all day: half a watt at 1.1 A. This channel loses a fiftieth of one.", cols=70, size=1.6)
