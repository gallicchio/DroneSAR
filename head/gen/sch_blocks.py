#!/usr/bin/env python3
"""Blocks that several sheets draw, one function each, so that every copy is drawn alike. References follow the circuit's rule
(gen/circuit.py): a part that serves one chip carries its number."""
import sch
from sch import *      # noqa: F401,F403

G = 2.54


def pi_pad(n, x, y, says=""):
    """The pi pad R<n>1 to R<n>3 from the point (x, y) to the right; returns its far node."""
    a, b = (x + 3 * G, y), None
    W((x, y), a)
    down("R%d1" % n, *a, text="left")
    e = ser("R%d2" % n, *a, lead=2 * G)
    b = (e[0] + 2 * G, y)
    W(e, b)
    down("R%d3" % n, *b, text="right")
    if says:
        word(a[0] + 0.5 * G, y - 3 * G, says)
    return b


def star(n, x, y, drop=9 * G, reach=5 * G, low=None):
    """The resistive splitter R<n>1 to R<n>3 from the point (x, y): one arm goes on, the other turns down and then on
    (`low`: how far, measured from the middle). Returns both ends."""
    e = ser("R%d1" % n, x, y, lead=2 * G)
    m = (e[0] + 2 * G, y)
    W(e, m)
    tag(m[0], y, "STAR_%d" % n, size=0.8)
    a = ser("R%d2" % n, *m, lead=4 * G)
    A_ = (a[0] + reach, y)
    W(a, A_)
    b = down("R%d3" % n, *m, drop=G, end=False)
    B_ = (A_[0] if low is None else m[0] + low, y + drop)
    W(b, (b[0], y + drop), B_)
    return A_, B_


def lna(ref, x, y, out=4 * G):
    """A QPL9503 with its bias and matching parts, from the point (x, y) on its input's line; returns the point on its output's line."""
    n = ref[1:]
    e = ser("C%s02" % n, x, y, lead=2 * G)
    n1 = (e[0] + 2 * G, y)
    u = chip(ref, n1[0] + 4 * G, y, pin="RFIN")
    W(e, n1)
    W(n1, xy(u, "RFIN"))
    down("C%s01" % n, *n1, text="left")
    tag(e[0] + 0.5 * G, y, netof(ref, "RFIN"), size=0.8, up=False)
    # the bias pin: its resistor to the supply, and a capacitor at the supply's end of that
    q = xy(u, "Vbias")
    b = (q[0], q[1] - 4 * G)
    W(q, b)
    side_tag(q[0], q[1] - 2 * G, netof(ref, "Vbias"), right=False)
    t = up("R%s01" % n, *b, text="right", end=False)
    f = (t[0], t[1] - G)
    W(t, f)
    flag(netof("R%s01" % n, 1), *f)
    c = (f[0] - 5 * G, f[1])
    W(f, c)
    down("C%s03" % n, *c, text="left")
    # the output: a choke from the supply, whose capacitors stand at the choke's far end
    q = xy(u, "RFOUT")
    o = (q[0] + 3 * G, y)
    W(q, o)
    tag(q[0] + 0.5 * G, y, netof(ref, "RFOUT"), size=0.8, up=False)
    t = up("L%s01" % n, *o, rise=5 * G, text="left", end=False)
    f = (t[0], t[1] - G)
    W(t, f)
    flag(netof("L%s01" % n, 1), *f)
    last = f
    for k, cap in enumerate(("C%s04" % n, "C%s05" % n)):
        p = (f[0] + (4 + 5 * k) * G, f[1])
        W(last, p)
        down(cap, *p)
        last = p
    e = ser("C%s06" % n, *o, lead=2 * G)
    z = (e[0] + 2 * G, y)
    W(e, z)
    down("C%s07" % n, *z, text="right")
    end = (z[0] + out, y)
    W(z, end)
    grounds(u, ["3", "4", "6", "8", "9"])
    sd = xy(u, "SD")
    W(sd, (sd[0] - G, sd[1]))
    gnd(sd[0] - G, sd[1], rot=270)
    finish(u)
    return u, end


def bench_jack(ref, x, y, name, says=""):
    """A bench jack at the right end of its line, with its name."""
    p = sch.jack(ref, x, y, face="left")
    word(p[0] + 3 * G, y, name, size=2.0, bold=True)
    if says:
        word(p[0] + 3 * G, y + 1.3 * G, says)
    return p
