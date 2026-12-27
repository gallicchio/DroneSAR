"""What the digitizer's board says about itself. Called by gen/dboard.py. The class that places a text only where it is free is the head's (head/gen/silk.py),
used as it is: this file gives it this board's size, and the names.

The lower face (F.Cu in the file) carries every part: there each connector has its name, its limit and the name of every pin a person might touch, each lamp
and test point its signal, each chip its designator and what it is. The upper face carries the name, who and what, every pin of the head's connector, and at
the edges the connectors' names again: once the stack is screwed together that face looks up, and a name on the underside helps nobody with a plug in the hand.
"""
import importlib.util
import os
import sys
import types

import board_info as BI
import dplace as PL

SHIFT = -PL.SOUTH                                                       # the head's class counts from a corner at (0, 0)


def _head():
    old = {k: sys.modules.get(k) for k in ("place", "rfplan")}
    sys.modules["place"], sys.modules["rfplan"] = types.SimpleNamespace(CANS=()), types.SimpleNamespace(W=PL.W, H=PL.H - PL.SOUTH)
    spec = importlib.util.spec_from_file_location("head_silk", os.path.join(BI.HEAD_GEN, "silk.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for k, v in old.items():
        if v is None:
            del sys.modules[k]
        else:
            sys.modules[k] = v
    return m


WHAT = {"U1": "6 V", "U2": "3.3 V", "U3": "1.1 V", "U4": "1.8 V analog", "U5": "1.8 V", "U6": "2.5 V", "U7": "switch", "U8": "battery meter", "U10": "FPGA", "U11": "flash", "U20": "clock",
        "U21": "ADC I1 Q1", "U22": "ADC I2 Q2", "U31": "I1", "U32": "I2", "U33": "Q1", "U34": "Q2", "U40": "Ethernet", "U50": "USB", "U51": "settings", "U60": "motion", "U61": "slow ADC", "U62": "slow ADC",
        "U63": "ID", "U64": "buffer", "Y1": "25 MHz", "Y2": "25 MHz", "Y3": "12 MHz"}


def draw(board, P, B, fps, c, at):
    H = _head()
    S = H.Silk(board, lambda x, y: P(x, y - SHIFT), lambda q: (B(q)[0], B(q)[1] + SHIFT))

    def any_(text, spots, **kw):
        return S.label_any(text, [(q[0], q[1] + SHIFT) + tuple(q[2:]) for q in spots], **kw)

    def near(text, x, y, dx=0.8, dy=0.8, step=0.2, **kw):
        s = [(x + i * step, y + j * step) for i in range(-int(dx / step), int(dx / step) + 1) for j in range(-int(dy / step), int(dy / step) + 1)]
        ang = kw.pop("angle", None)
        s.sort(key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
        return any_(text, [q + ((ang,) if ang is not None else ()) for q in s], **kw)
    S.obstacles(fps)
    S.keep_graphics(fps)
    import pcbnew
    for face in (pcbnew.F_SilkS, pcbnew.B_SilkS):                       # no text in a fiducial's opening in the mask
        S.blocked[face] += [(x - 1.15, y - 1.15 + SHIFT, x + 1.15, y + 1.15 + SHIFT, "fiducial") for x, y in PL.FIDUCIALS]

    def pin(ref, n):
        x, y = B(fps[ref].FindPadByNumber(str(n)).GetPosition())
        return x, y
    for bottom in (False, True):
        kw = dict(bottom=bottom)
        # the battery: what it is, what it may be, which pin is which
        near("BATTERY", 16.4, 18.6, 1, 2, h=1.2, w=1.1, stroke=0.2, angle=90, **kw)
        if bottom:
            near("4S-6S, 12-26 V", 17.9, 18.6, 1, 2, h=0.9, w=0.75, angle=90, **kw)
        else:
            near("4S-6S, 12-26 V", 12.5, 4.5, 4, 3, h=0.9, w=0.75, **kw)
        for n, s in (("2", "+"), ("1", "-")):
            x, y = pin("J1", n)
            near(s, x + 3.4, y + (2.2 if n == "2" else 1.0), 1.0, 3.4, h=1.8, stroke=0.35, **kw)
        near("ETHERNET", 14.0, 32.4, 7, 1.6, step=0.1, h=1.0, stroke=0.18, **kw)
        if bottom:
            near("USB-C", 28.4, 48.4, 3, 1.5, h=1.0, stroke=0.18, **kw)
        else:
            near("USB-C", 36.0, 56.8, 4, 1.5, h=1.0, stroke=0.18, **kw)
        near("GNSS", 12.0, 2.6 if not bottom else 1.0, 4, 3, h=1.0, stroke=0.18, **kw)
        near("AUTOPILOT", 26.5, 2.6 if not bottom else 1.0, 4, 3, h=1.0, stroke=0.18, **kw)
        near("listens only", 26.5, 4.0 if not bottom else 2.6, 4, 3, h=0.8, w=0.7, **kw)
    # each connector's pins: the two that take cables on the upper face, where they are read from; the bench headers on both
    for ref, names in (("J5", ("3V OUT", "TX OUT", "RX IN", "PPS IN", "MARK OUT", "GND")), ("J6", (None, "AP TX", None, None, None, "GND"))):
        for k, name in enumerate(names):
            if name:
                x, y = pin(ref, k + 1)
                near(name, x, y, 0.2, 1.4, h=0.8, w=0.7, angle=90, bottom=True)
    for ref in ("J7", "J8"):
        for num, net in c.parts[ref].net.items():
            x, y = pin(ref, num)
            text = {"USB_RST": "URST"}.get(net, net)
            for bottom in (False, True):
                near(text, x, y + 1.95, 0.9 if text == "X3" else 0.2, 0.25, step=0.05, h=0.8, w=0.6 if len(text) > 3 else 0.7, bottom=bottom)
    near("never drive while off", 65.0, -1.2, 3, 0.5, h=0.8, w=0.65)
    near("JTAG, 3.3 V: never drive while off", 70.5, -2.6, 6, 0.8, h=0.8, w=0.65, bottom=True)
    near("SPARE, 3.3 V: never drive while off", 45.2, -2.6, 6, 0.8, h=0.8, w=0.65, bottom=True)
    for ref, name in zip(PL.LAMPS, ("1", "2", "3", "ERR", "PWR")):
        x, y, hx, hy = H.size(fps, ref, S)
        H.around(S, name, x, y, hx, hy, h=0.8, w=0.6)
    for k in range(1, 10):
        x, y = pin("TP%d" % k, "1")
        H.around(S, c.parts["TP%d" % k].net["1"], x, y + SHIFT, 0.6, 0.6, h=0.8, w=0.7)
    near(BI.TITLE, 79.5, 51.6, 3, 4, h=1.3, stroke=0.22)
    near("rev " + BI.REV + "  " + BI.DATE, 79.5, 53.6, 3, 3, h=1.0, stroke=0.16)
    near("Jason Gallicchio, with Claude", 81.5, 55.6, 3, 1.5, h=0.8, w=0.75)
    near("LOWER FACE", 89.0, 53.5, 8, 5.5, h=1.0, stroke=0.18)
    lost = [p for p in S.problems if p.startswith("label")]
    n = len(S.problems)
    for ref, what in WHAT.items():
        x, y, hx, hy = H.size(fps, ref, S)
        H.around(S, what, x, y, hx, hy, h=0.8, w=0.7)
    if len(S.problems) > n:
        print("silk: no room for what %d of the chips are" % (len(S.problems) - n))
        del S.problems[n:]
    back(near, c)
    lost += [p for p in S.problems[n:] if p.startswith("label")]
    S.references(fps)
    import under_metal
    # Eight lines leave under the Ethernet jack's back wall, and one of them runs under the tab by its post too. The ink takes the place of the outline's line along the back.
    j3 = next(f for f in board.GetFootprints() if f.GetReference() == "J3")
    for g in list(j3.GraphicalItems()):
        if g.GetLayer() == under_metal.pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE" and g.GetShape() == under_metal.pcbnew.SHAPE_T_SEGMENT and abs(g.GetStart().x - g.GetEnd().x) < 1000 and g.GetLength() > 16e6:
            j3.Remove(g)
    print("silk: ink under the metal of %d jack" % under_metal.lay(board, {"J3": [(-7.9, 10.0, 7.9, 10.55), (6.6, -3.0, 8.1, 3.0), (7.4, -4.1, 8.1, -3.0)]}))
    for msg in S.problems:
        print("   SILK: " + msg)
    return ["the silkscreen: " + p for p in lost]


def back(near, c):
    kw = dict(bottom=True)
    X = 56.0
    for text, y, h, st in ((BI.TITLE, 15.3, 2.6, 0.4), ("digitizer: four channels, 14 bits, 50 MS/s", 18.2, 1.0, 0.16), ("ECP5, gigabit Ethernet", 19.8, 1.0, 0.16),
                           ("Jason Gallicchio, with Claude", 21.8, 1.1, 0.18), (BI.DATE + "   rev " + BI.REV, 23.6, 1.1, 0.18), (BI.URL, 43.0, 1.1, 0.18), (BI.LICENCE, 44.8, 0.9, 0.15),
                           ("UPPER FACE: the RF head stands on this connector.", 47.5, 1.1, 0.18), ("Its supply is off until the FPGA switches it on.", 49.2, 1.0, 0.16),
                           ("Never drive the JTAG or spare lines while this board is off.", 50.9, 1.0, 0.16)):
        near(text, X, y, 4, 1.2, h=h, stroke=st, **kw)
    # the connector: each pin's signal beside its own row, the odd pins' south of theirs and the even pins' north
    for n, net in c.parts["J2"].net.items():
        x, y = PL.j2_pin(int(n))
        name = net or "nc"
        k = 0.8 * 0.85 * len(name) / 2
        near(name, x, y + (1.15 + k if int(n) % 2 == 0 else -1.15 - k), 0.3, 0.5, step=0.1, h=0.8, w=0.6, angle=90, **kw)
    near("1", PL.j2_pin(1)[0] + 1.6, PL.j2_pin(1)[1], 0.4, 0.4, h=1.0, stroke=0.18, **kw)
