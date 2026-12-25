#!/usr/bin/env python3
"""The battery's way in, its monitor, and the converter to 6 V."""
from sch_more import *      # noqa: F401,F403

PAPER = "A3"
TITLE = "battery in, 6 V out"
SAYS = "12 to 25 V from a 4S or 6S pack: a fuse, a transistor against reversal, a suppressor, a monitor. Then 6.12 V, 5 A."


def draw(c):
    title(20.32, 20.32, "Power comes in on one lead: whatever pack is plugged in, and whichever way round, 6.12 V comes out or nothing does")
    y = 83.82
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
    yu = y + 19 * G
    u = chip("U8", r[0] - 8 * G, yu, pin="IN+", mirror="y")
    ip, im, vb = xy(u, "IN+"), xy(u, "IN-"), xy(u, "VBUS")
    tee(*r)
    t, b = V("R801", r[0], y + 10 * G, text="left")
    W(r, t)
    J(*r)
    W(b, (r[0], ip[1]), ip)
    tee(*v)
    t, b = V("R802", v[0], y + 10 * G, text="left")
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
    d = (f[0] + 4 * G, y)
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
    e = ser("C118", *n, dx=-1, lead=6 * G, text="below")
    tag(n[0] - 0.5 * G, n[1], "U1_RT", size=0.8, right=False)
    W(e, (e[0] - G, e[1]))
    port(e[0] - G, e[1], "SYNC6", face="left", shape="input")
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
    sig(20.32, y - 15 * G, "4S to 6S: 12.0 to 25.2 V. 1.1 A in use and 1.7 A at most from an empty 4S pack (computed). F1 can break 50 A and a pack can give more: the lead has a fuse of its own at the pack.", cols=30)
    sig(xf - 18 * G, sw[1] - 12 * G, "V6: 6.12 V, 500 kHz. 0.5 A here and 1.5 A to the head; 2.8 A at most.", cols=30)
    sig(d[0] - 17 * G, rt[1] + 4 * G, "From the FPGA: a pulse of 60 to 100 ns every 2 us, the head's 50 MHz over 100", cols=36)
    note(20.32, y + 38 * G, "Q1, a P-channel transistor, 60 V, the drain to the battery: its own diode conducts first, then the gate is pulled 12 V below the source and the channel takes over. "
         "A pack plugged in backwards finds both shut.\n"
         "- D3 is there because the gate stands 20 V and a full 6S pack is 25.\n"
         "- D1, the suppressor, stands after Q1: before it, a reversed pack would blow the fuse through it. It holds a surge at 42 V; U1 stands 65.\n"
         "- C101, an electrolytic, damps the ring of a long lead when a pack is plugged in.", cols=60)
    about(u, "TPS54560, a 60 V, 5 A step-down converter.\n"
             "- R111 and R112: starts at 9.8 V and stops at 8.8; the worst U1 its sheet allows asks 11.1 V, and an empty 4S pack has 12.0.\n"
             "- R116 sets it near 500 kHz alone. Once the FPGA sends SYNC6 it follows that: 550 whole cycles in a sweep of 1100 us, so its ripple is the same in every "
             "sweep and goes away with the average sweep.\n"
             "- C118: only edges pass, so a pin that rests high or low does nothing to the supply the FPGA lives on. Behind a capacitor a wave centres on "
             "ground: a square would go 1.7 V under it, where the pin stands 0.3; a pulse of 3 to 5 % stays within, and U1 switches on at its end.\n"
             "- D2 is the hotter part of the two: 0.7 W.\n"
             "- 66.5 k over 10 k on 0.8 V: 6.12 V. The head takes 5.7 to 6.5.", cols=62, dy=22 * G)
    note(v[0] + 6 * G, yu + G, "INA226, the battery's voltage and its current, on the monitor's bus at 0x40. 10 milliohm: 1.7 A is 17 mV. It counts what this board, the head and nothing else take. "
         "Its sense pins stand 36 V.", cols=46)
