"""The silkscreen: what the board says about itself. Called by gen/board.py. The class is BenchRF's (gen/silk.py).

Top: each antenna jack's name, direction and limit; the bench jacks' names; the test points' rails; each can's name; each chip's designator and,
where there is room, what it is; the name and the date. Back: who and what, and every pin of the connector with its number.

Placement is checked as it is made: no text over a pad, a hole, another text or a part's body, nothing within 0.2 mm of the edge; and on the top not over a via while
another of its places is free of them (the vias are filled, capped and under mask, so ink lies flat on one: how many do is printed). A label that matters and cannot be placed is reported and fails the build. JLCPCB prints nothing finer than 0.15 mm and nothing legible under 0.8.
"""
import math

import pcbnew

import board_info as BI
import place as PL
import rfplan as RP

STROKE = 0.15
TEXT_H = 0.8
REF_W = 0.7
EDGE = 0.2
PAD_GAP = 0.15
GAP = 0.12
PASSIVE_FOOTPRINTS = ("R_0402", "C_0402", "R_0603", "C_0603", "R_0805", "C_0805", "C_1206", "L_0402", "Infineon_TSLP")


def ref_sides(ref):
    """Which side of its part a designator may stand on; the passives' are on the fab layer only."""
    return "UDRL" if ref[0] in "UYDTF" else "fab"


def mm(v):
    return pcbnew.FromMM(float(v))


class Silk:
    def __init__(self, board, P, B):
        self.board, self.P, self.B = board, P, B
        self.W, self.H = RP.W, RP.H
        self.blocked = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}    # (x0, y0, x1, y1, what)
        self.placed = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
        self.problems, self.crossing = [], []

    # ---- geometry --------------------------------------------------------------
    def box(self, bb, grow=0.0):
        x0, y0 = self.B(pcbnew.VECTOR2I(bb.GetX(), bb.GetY()))
        x1, y1 = self.B(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
        return (x0 - grow, y0 - grow, x1 + grow, y1 + grow)

    @staticmethod
    def hit(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    def free(self, layer, r, vias=True):
        """Why the rectangle r cannot take silkscreen on `layer`, or None."""
        if r[0] < EDGE or r[1] < EDGE or r[2] > self.W - EDGE or r[3] > self.H - EDGE:
            return "the board edge"
        for b in self.blocked[layer] + self.placed[layer]:
            if (vias or b[4] != "via") and self.hit(r, b):
                return b[4]
        return None

    def obstacles(self, fps):
        """Pads, vias, holes and part bodies, on the side each is seen from."""
        top, bot = pcbnew.F_SilkS, pcbnew.B_SilkS
        for fp in fps.values():
            ref = fp.GetReference()
            back = fp.GetLayer() == pcbnew.B_Cu
            for pad in fp.Pads():
                r = self.box(pad.GetBoundingBox(), PAD_GAP)
                tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                if tht or pad.IsOnLayer(pcbnew.F_Cu):
                    self.blocked[top].append(r + ("%s pad %s" % (ref, pad.GetNumber()),))
                if tht or pad.IsOnLayer(pcbnew.B_Cu):   # (an end-launch jack has ground pads there too)
                    self.blocked[bot].append(r + ("%s pad %s" % (ref, pad.GetNumber()),))
            if ref in PL.CANS:
                continue
            # the body: its fab outline (what sits on the board), else the courtyard
            fab = [it for it in fp.GraphicalItems() if it.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab)
                   and it.GetClass() == "PCB_SHAPE"]
            if not fab:                                    # a test point: its pad and ring
                fab = [it for it in fp.GraphicalItems() if it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
                fab += list(fp.Pads())
            if not fab:
                continue
            bb = fab[0].GetBoundingBox()
            for it in fab[1:]:
                bb.Merge(it.GetBoundingBox())
            body = self.box(bb)
            if ref.startswith("H"):
                continue                                   # its hole is a pad above
            self.blocked[bot if back else top].append(body + ("%s body" % ref,))
        for t in self.board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                r = self.box(t.GetBoundingBox(), 0.05)
                self.blocked[top].append(r + ("via",))
                # the back's texts may cross vias: they lie under the mask there, and the ground's vias stand everywhere

    def keep_graphics(self, fps):
        """Footprints' own silkscreen: passives' dashes dropped, the rest
        widened to 0.15 mm and counted as placed."""
        lost = set()
        for fp in fps.values():
            name = fp.GetFPIDAsString().split(":")[-1]
            for it in list(fp.GraphicalItems()):
                if it.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                    continue
                bb = self.box(it.GetBoundingBox())
                if bb[0] < EDGE or bb[2] > self.W - EDGE or bb[1] < EDGE or bb[3] > self.H - EDGE:
                    fp.Remove(it)                       # a connector's outline where it hangs over the edge
                    continue
                if it.GetClass() == "PCB_TEXT":
                    t = it
                    t.SetTextThickness(mm(STROKE))
                    self.placed[it.GetLayer()].append(self.box(t.GetBoundingBox(), GAP) + ("%s text" % fp.GetReference(),))
                    continue
                if any(self.hit(bb, b) and " pad " in b[4] and not b[4].startswith(fp.GetReference() + " ") for b in self.blocked[it.GetLayer()]):
                    if it.GetClass() == "PCB_SHAPE" and (it.IsSolidFill() or it.GetShape() in (pcbnew.SHAPE_T_POLY, pcbnew.SHAPE_T_CIRCLE)
                                                         or fp.GetReference().startswith("D")):
                        lost.add(fp.GetReference())     # its pin 1 mark or its cathode's bar, over a neighbour's pad
                    fp.Remove(it)
                    continue
                if name.startswith(PASSIVE_FOOTPRINTS):
                    fp.Remove(it)
                    continue
                if not it.IsSolidFill() and pcbnew.ToMM(it.GetWidth()) < STROKE:
                    it.SetWidth(mm(STROKE))
                self.placed[it.GetLayer()].append(self.box(it.GetBoundingBox(), GAP) + ("%s outline" % fp.GetReference(),))
        for ref, fp in fps.items():                     # and a part that has pins to tell apart and no silkscreen left at all (an
            if ref[0] in "UDTQY" and not ref.startswith("TP") and not any(                # order's reviewer counted six, 2026-12-24)
                    it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and it.GetClass() == "PCB_SHAPE" for it in fp.GraphicalItems()):
                lost.add(ref)
        self.pin_ones(fps, lost)

    def pin_ones(self, fps, lost):
        """A dot beside pin 1 of every part whose own mark had no room."""
        for ref in sorted(lost):
            pads = [(p.GetNumber(), self.B(p.GetPosition())) for p in fps[ref].Pads()]
            x, y = next(q for n, q in pads if n == "1")
            cx, cy = self.B(fps[ref].GetPosition())
            spots = sorted((math.hypot(x + dx * r - cx, y + dy * r - cy) * -0.2 + r, x + dx * r, y + dy * r)
                           for r in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5)
                           for dx, dy in ((math.cos(k * math.pi / 12), math.sin(k * math.pi / 12)) for k in range(24)))
            for _, u, v in spots:
                near = min(pads, key=lambda q: math.dist(q[1], (u, v)))
                if near[0] == "1" and self.dot(u, v, r=0.15) is None:
                    break
            else:
                self.problems.append("no room for %s's pin 1 mark" % ref)

    # ---- texts -------------------------------------------------------------------
    def _style(self, t, h, w=None, stroke=STROKE, bottom=False, angle=0):
        t.SetBold(False)                 # first: un-bolding resets the stroke to size/8
        t.SetItalic(False)
        t.SetTextSize(pcbnew.VECTOR2I(mm(w or h), mm(h)))
        t.SetTextThickness(mm(stroke))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetMirrored(bottom)
        t.SetTextAngleDegrees(angle)

    def _extent(self, t):
        return self.box(t.GetEffectiveTextShape().BBox())

    def label(self, text, x, y, h=TEXT_H, w=None, stroke=STROKE, bottom=False, angle=0, justify="center",
              what=None, vias=None):
        """A board text centred (or left/right justified) at (x, y); placed
        only where it is free."""
        layer = pcbnew.B_SilkS if bottom else pcbnew.F_SilkS
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(text)
        t.SetLayer(layer)
        self._style(t, h, w, stroke, bottom, angle)
        if justify != "center":
            t.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[justify])
        t.SetPosition(self.P(x, y))
        r = self._extent(t)
        why = self.free(layer, r, vias=bool(vias))
        if vias is None and not why and self.free(layer, r):
            self.crossing.append(text)
        if why:
            self.problems.append("label %r at (%.2f, %.2f), extent (%.2f, %.2f)-(%.2f, %.2f): over %s"
                                 % ((text, x, y) + tuple(r) + (why,)))
            return None
        self.board.Add(t)
        self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, "label %r" % text))
        return r

    def label_any(self, text, spots, **kw):
        """The first of `spots` ((x, y) or (x, y, angle)) where `text` fits; if none
        does, the problem is reported for the first."""
        n = len(self.problems)
        for vias in (True, None):                       # first the places with no via under them
            for k, s in enumerate(spots):
                x, y = s[0], s[1]
                a = dict(kw, angle=s[2]) if len(s) > 2 else kw
                r = self.label(text, x, y, vias=vias, **a)
                if r is not None:
                    del self.problems[n:]
                    return r
        del self.problems[n + 1:]
        return None

    def dot(self, x, y, r=0.2, bottom=False):
        """A filled dot: pin 1.  Returns why it cannot go at (x, y), or None once placed."""
        layer = pcbnew.B_SilkS if bottom else pcbnew.F_SilkS
        box = (x - r, y - r, x + r, y + r)
        why = self.free(layer, box, vias=False)         # a dot may cross a via: the mask covers it
        if why:
            return "(%.2f, %.2f): %s" % (x, y, why)
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(self.P(x, y))
        s.SetEnd(self.P(x + r, y))
        s.SetFilled(True)
        s.SetLayer(layer)
        s.SetWidth(mm(0.05))
        self.board.Add(s)
        self.placed[layer].append((x - r - GAP, y - r - GAP, x + r + GAP, y + r + GAP, "dot"))
        return None

    def line(self, pts, bottom=False, width=STROKE):
        layer = pcbnew.B_SilkS if bottom else pcbnew.F_SilkS
        for a, b in zip(pts, pts[1:]):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(self.P(*a)); s.SetEnd(self.P(*b))
            s.SetLayer(layer); s.SetWidth(mm(width))
            r = self.box(s.GetBoundingBox())
            why = self.free(layer, r)
            if why:
                self.problems.append("line (%.2f, %.2f)-(%.2f, %.2f): over %s" % (a[0], a[1], b[0], b[1], why))
                continue
            self.board.Add(s)
            self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, "line"))

    # ---- designators ---------------------------------------------------------------
    def references(self, fps):
        top = pcbnew.F_SilkS
        bodies = {}
        for ref, fp in fps.items():
            if fp.GetLayer() == pcbnew.B_Cu:
                continue
            bb = None
            for pad in fp.Pads():
                pb = pad.GetBoundingBox()
                if bb is None:
                    bb = pb
                else:
                    bb.Merge(pb)
            for it in fp.GraphicalItems():
                if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == "PCB_SHAPE":
                    bb.Merge(it.GetBoundingBox()) if bb is not None else None
            bodies[ref] = self.box(bb) if bb is not None else None
        for ref in sorted(fps, key=_refkey):
            fp = fps[ref]
            t = fp.Reference()
            sides = ref_sides(ref)
            if fp.GetLayer() == pcbnew.B_Cu or sides == "fab" or bodies.get(ref) is None:
                self._to_fab(fp)
                continue
            self._style(t, TEXT_H, REF_W)
            x0, y0, x1, y1 = bodies[ref]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            done = False
            for gap in (0.2, 0.45):
                for side in sides:
                    for angle in ((0,) if side in "UD" else (0, 90)):
                        t.SetTextAngleDegrees(angle)
                        t.SetPosition(self.P(cx, cy))
                        ex = self._extent(t)
                        hw, hh = (ex[2] - ex[0]) / 2, (ex[3] - ex[1]) / 2
                        x, y = {"U": (cx, y0 - gap - hh), "D": (cx, y1 + gap + hh),
                                "L": (x0 - gap - hw, cy), "R": (x1 + gap + hw, cy)}[side]
                        t.SetPosition(self.P(x, y))
                        r = self._extent(t)
                        if self.free(top, r) or not self._nearest_is(ref, r, bodies):
                            continue
                        self.placed[top].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, "%s ref" % ref))
                        t.SetLayer(top)
                        t.SetVisible(True)
                        done = True
                        break
                    if done:
                        break
                if done:
                    break
            if not done:
                self._to_fab(fp)

    @staticmethod
    def _nearest_is(ref, r, bodies):
        """The label's nearest part body is its own: never ambiguous."""
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2

        def dist(b):
            dx = max(b[0] - cx, 0, cx - b[2])
            dy = max(b[1] - cy, 0, cy - b[3])
            return math.hypot(dx, dy)
        mine = dist(bodies[ref])
        return all(dist(b) > mine + 0.05 for k, b in bodies.items() if k != ref and b is not None)

    def _to_fab(self, fp):
        """The designator on the fab layer only, for the assembly drawing.  Most
        footprints already draw it there (a ${REFERENCE} text sized to the
        part); then the field itself is hidden, or the drawing shows it twice."""
        t = fp.Reference()
        back = fp.GetLayer() == pcbnew.B_Cu
        t.SetLayer(pcbnew.B_Fab if back else pcbnew.F_Fab)
        own = any(it.GetClass() == "PCB_TEXT" and "${REFERENCE}" in it.GetText()
                  and it.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) for it in fp.GraphicalItems())
        if own:
            t.SetVisible(False)
            self._fab_text(fp)
            return
        self._style(t, 0.5, 0.5, 0.08, bottom=back)
        t.SetPosition(fp.GetPosition())
        t.SetVisible(True)


    def _fab_text(self, fp):
        """The footprint's own fab designator, legible in the assembly drawing
        and inside the part: Raspberry Pi's are drawn with a 0.01 mm hairline,
        and the test points' and the button's sit outside them, on top of the
        silkscreen labels."""
        body = None
        for it in list(fp.GraphicalItems()) + list(fp.Pads()):
            if it.GetClass() == "PCB_TEXT" or (it.GetClass() == "PCB_SHAPE" and it.GetLayer() not in (pcbnew.F_Fab, pcbnew.B_Fab)):
                continue
            bb = it.GetBoundingBox()
            if body is None:
                body = bb
            else:
                body.Merge(bb)
        x0, y0, x1, y1 = self.box(body)
        side = min(x1 - x0, y1 - y0)
        for it in fp.GraphicalItems():
            if it.GetClass() == "PCB_TEXT" and "${REFERENCE}" in it.GetText() and it.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab):
                h = max(0.25, min(1.0, 0.45 * side))
                it.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
                it.SetTextThickness(mm(max(0.04, 0.15 * h)))
                it.SetPosition(fp.GetPosition())
                it.SetKeepUpright(True)          # Raspberry Pi's parts are turned 180 with U1


def _refkey(ref):
    """Big parts first (they have the fewest places), then by letter and number."""
    order = {"U": 0, "Q": 1, "Y": 2, "L": 3, "J": 4, "D": 5, "R": 6, "C": 7}
    letters = "".join(c for c in ref if c.isalpha())
    num = int("".join(c for c in ref if c.isdigit()) or 0)
    return (order.get(letters, 9), letters, num)


# ---------------------------------------------------------------------------

AROUND = [(0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)]


def around(S, text, x, y, hx, hy, h=TEXT_H, w=None, **kw):
    """Beside a part whose half size is hx by hy, wherever there is room, nearest first."""
    n = 0.9 * (w or h) * len(text) / 2
    spots = []
    for d in (0.25, 0.4, 0.6, 0.8, 1.0, 1.25, 1.5, 1.8, 2.1, 2.5):
        for sx, sy in AROUND:
            spots.append((x + sx * (hx + d + n), y + sy * (hy + d + h / 2)) if sx and not sy else (x + sx * hx * 0.7, y + sy * (hy + d + h / 2)))
    grid = [(math.hypot(dx, dy), dx, dy) for dx in [0.25 * k for k in range(-24, 25)] for dy in [0.25 * k for k in range(-20, 21)]
            if math.hypot(max(0, abs(dx) - hx - n), max(0, abs(dy) - hy - h / 2)) < 2.6]
    spots += [(x + dx, y + dy) for _, dx, dy in sorted(grid)]
    return S.label_any(text, spots, h=h, w=w, **kw)


def reserved():
    """Where the top's block of text and the test points' names go: gen/copper.py puts no via there."""
    return [(1.8, 44.2, 14.3, 49.6), (6.8, 50.4, 26.2, 57.7), (14.8, 0.4, 22.8, 4.1), (32.8, 0.4, 40.8, 4.1), (93.0, 33.2, 99.8, 39.4), (39.8, 39.3, 45.4, 41.0)]


WHAT = {"U1": "LMX2491 PLL", "U2": "HMC431 VCO", "U3": "loop amp", "U4": "buffer", "U11": "attenuator", "U12": "POWER AMP", "U13": "H/V switch",
        "U14": "chopper", "U21": "LNA 1", "U31": "LNA 2", "U22": "I/Q mixer 1", "U32": "I/Q mixer 2", "U23": "I1", "U24": "Q1", "U33": "I2", "U34": "Q2",
        "U41": "5 V PA", "U42": "5 V", "U43": "9 V", "U44": "3.3 V", "U45": "3.0 V", "U46": "3.3 V", "U51": "ID", "U52": "temp", "U53": "ADC", "Y1": "50 MHz"}


def apply(board, fps, P, B):
    S = Silk(board, P, B)
    S.obstacles(fps)
    S.keep_graphics(fps)
    labels(S, fps, B)
    S.references(fps)
    import under_metal
    print("silk: ink under the metal of %d bench jacks" % under_metal.lay(board, ("J6", "J7", "J8", "J9", "J10")))      # J5's line leaves on the board's back
    for msg in S.problems:
        print("   SILK: " + msg)
    print("silk: %d names on the top lie over a capped via: %s" % (len(S.crossing), ", ".join(S.crossing) or "none"))
    n_top = sum(1 for fp in fps.values() if fp.Reference().GetLayer() == pcbnew.F_SilkS)
    print("silk: %d labels, %d of %d designators on the silkscreen (the rest on the fab layer), %d problems"
          % (len(S.placed[pcbnew.F_SilkS]) + len(S.placed[pcbnew.B_SilkS]), n_top, len(fps), len(S.problems)))
    return S


def size(fps, ref, S):
    bb = None
    for it in list(fps[ref].Pads()) + [g for g in fps[ref].GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE"]:
        r = S.box(it.GetBoundingBox())
        bb = r if bb is None else (min(bb[0], r[0]), min(bb[1], r[1]), max(bb[2], r[2]), max(bb[3], r[3]))
    return (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, (bb[2] - bb[0]) / 2, (bb[3] - bb[1]) / 2


def labels(S, fps, B):
    # the antenna jacks, each name on the same side of its own jack along each edge
    for ref, name in (("J1", "TX H"), ("J2", "TX V")):
        x = PL.P[ref][0]
        S.label_any(name, [(x + 7.0 + e, 1.5 + d) for d in (0, 0.3) for e in (0, 0.3, -0.3)], h=1.5, stroke=0.26)
        S.label_any("OUT 28 dBm MAX", [(x + 7.9 + e, 3.4 + d) for d in (0, 0.2, 0.4) for e in (0, 0.3, 0.6, -0.3)], h=0.8, w=0.6)
    for ref, name in (("J3", "RX 1"), ("J4", "RX 2")):
        y = PL.P[ref][1]
        S.label_any(name, [(97.3 + e, y - 4.3 - d) for d in (0, 0.1, 0.2, 0.3) for e in (0, 0.3, -0.3, 0.6)], h=1.0, stroke=0.18)
    S.label_any("RX: IN", [(97.3, 34.3), (97.3, 34.6)], h=1.0, stroke=0.18)
    S.label_any("-10 dBm MAX", [(96.7 + e, 35.9 + d) for d in (0, 0.3) for e in (0, -0.3, -0.6, 0.3)], h=0.8, w=0.6)
    # the bench jacks
    for ref, name in (("J5", "SYN"), ("J6", "CLOCK"), ("J7", "I1"), ("J8", "Q1"), ("J9", "I2"), ("J10", "Q2")):
        x, y, _ = PL.P[ref]
        S.label_any(name, ([(x - 3.1 + e, y - 0.3 + d, 90) for d in (0, 0.3, -0.3, 0.6) for e in (0, 0.15, -0.15, 0.3)] if ref == "J5" else []) + [(x + e, y + s * (2.75 + d)) for d in (0, 0.2, 0.4) for s in ((1, -1) if ref in ("J5", "J6") else (1,)) for e in (0, 0.4, -0.4, 0.8, -0.8)],
                    h=1.0, stroke=0.18)
    for k, name in enumerate(("V6", "V12F", "5V PA", "5V RX", "9V", "3V3 PLL", "3V VCO", "3V3 D", "GND")):
        x, y, _ = PL.P["TP%d" % (k + 1)]
        n = 0.8 * 0.95 * len(name) / 2
        S.label_any(name, [(x + e, y - 0.85 - n - d, 90) for d in (0, 0.2, 0.5, 1.0) for e in (0, 0.2, -0.2)], h=0.8, w=0.75)
    # who and what
    for text, x, y, h, st in ((BI.TITLE, 8.0, 45.9, 1.35, 0.25), ("Jason Gallicchio", 8.0, 47.9, 0.9, 0.15), (BI.DATE, 8.0, 49.5, 0.9, 0.15)):
        S.label_any(text, [(x + e, y + d) for d in (0, 0.3, -0.3, 0.6) for e in (0, 0.3, -0.3)], h=h, stroke=st)
    S.label_any("RECEIVERS", [(96.4 + e, 38.6 + d) for d in (0, 0.4, -0.4) for e in (0, 0.2, -0.2)], h=0.8, w=0.7)
    for ref, name in (("SH1", "TRANSMITTER"), ("SH2", "SYNTHESIZER")):
        x, y, a = PL.CANS[ref]
        half = {"SH1": 13.1, "SH2": 13.5, "SH3": 19.45}[ref]
        S.label_any(name, [(x + e, y + s * (half + 0.95 + d)) for s in (1, -1) for d in (0, 0.2, 0.4, 0.8) for e in [k * 0.5 * t for k in range(0, 21) for t in (1, -1)]],
                    h=1.0)
    apply.lost = [p for p in S.problems if p.startswith("label")]        # a jack, a rail or a limit without its name: gen/board.py ends with an error
    n = len(S.problems)
    # what a hand at the bench must see without turning the board over, as room allows: the corner pins of the header, and two rules
    for num in ("1", "2", "39", "40"):
        x, y = PL.pin("J20", num)
        S.label_any(num, [(x + dx, y + dy) for dx, dy in ((0, 1.75), (0, -1.75), (1.7, 0), (-1.7, 0), (2.0, 0), (-2.0, 0))], h=0.8, w=0.7)
    field = [(x / 2, y / 2) for y in range(4, 113) for x in range(16, 190) if y < 15 or y > 74]      # under a can's lid nobody reads it
    for text in ("V12: 26 V MAX", "50 OHM ON TX H AND V BEFORE PA ON", "MOVING AIR: 8.4 W"):
        near = PL.pin("J20", "40") if text[0] == "V" else (50, 6) if text[0] == "5" else (62, 47)
        S.label_any(text, sorted(field, key=lambda p: (p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2), h=0.8, w=0.7)
    if len(S.problems) > n:
        print("silk: no room on top for %s" % "; ".join(p.split(" at ")[0] for p in S.problems[n:]))
        del S.problems[n:]
    for ref, what in WHAT.items():                      # as room allows
        x, y, hx, hy = size(fps, ref, S)
        around(S, what, x, y, hx, hy, h=0.8, w=0.7)
    if len(S.problems) > n:
        print("silk: no room for what %d of the chips are" % (len(S.problems) - n))
        del S.problems[n:]
    back(S)


def back(S):
    kw = dict(bottom=True)
    X = 65.5                                            # between the chips' and the jacks' holes
    for text, y, h, st in ((BI.TITLE, 5.0, 3.2, 0.5), ("RF head: a radar that sweeps 5655 to 5920 MHz", 8.4, 1.0, 0.16),
                           ("one transmitter (H or V), two I/Q receivers", 10.2, 1.0, 0.16), ("Jason Gallicchio, with Claude", 13.2, 1.2, 0.2),
                           (BI.DATE + "   rev " + BI.REV, 15.4, 1.2, 0.2), (BI.URL, 17.6, 1.2, 0.2), (BI.LICENCE, 19.6, 0.9, 0.15),
                           ("A 50 ohm load or an antenna on both TX jacks", 23.2, 1.1, 0.18), ("before the amplifier is on.", 25.0, 1.1, 0.18),
                           ("V6: 5.7 to 6.5 V, 2 A.   V12: 10.5 to 26 V, 10 mA.", 28.0, 1.0, 0.16), ("Logic: 3.3 V.   Needs moving air: 8.4 W.", 29.8, 1.0, 0.16),
                           ("Absorber inside the lids over TRANSMITTER and RECEIVERS.", 31.6, 1.0, 0.16)):
        S.label_any(text, [(X + e, y + d) for d in (0, 0.4) for e in (0, 0.5, -0.5, 1.0, -1.0)], h=h, stroke=st, **kw)
    for ref, name, dx, dy in (("J1", "TX H", 7.0, 2.4), ("J2", "TX V", 7.0, 2.4), ("J3", "RX 1", -8.0, 0.0), ("J4", "RX 2", -8.0, 0.0)):
        x, y, _ = PL.P[ref]
        S.label_any(name, [(x + dx, y + dy + d) for d in (0, 0.5, 3.0, -3.0)], h=1.5, stroke=0.25, **kw)
    # the connector: each pin's name over its column, the odd pin's west of the even's as seen from the top; the corner pins' numbers at the edge
    for num, name in RP._C.parts["J20"].net.items():
        x, y = PL.pin("J20", num)
        off = -0.6 if int(num) % 2 else 0.6
        n = 0.62 * 0.95 * len(name) / 2
        S.label_any(name, [(x + off, 50.85 - n - d, 90) for d in (0, 0.1, 0.2, 0.3)], h=0.8, w=0.6, **kw)
    for num in ("1", "39"):
        x, y = PL.pin("J20", num)
        S.label_any(num, [(x, 57.05), (x + 0.5, 57.05)], h=0.8, **kw)
    S.label_any("left of each two names: the row inboard; right: the row at the edge", [(66.0, 57.05)], h=0.8, w=0.7, **kw)
