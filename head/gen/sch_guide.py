#!/usr/bin/env python3
"""The page to read first, for both boards: how the board works in a few steps, its numbers, what the boxes' colours mean, what to mind before
switching it on, and on which sheets each signal is (read off the labels that the other sheets put down, so this page is drawn last)."""
import kisch
import sch
import sch_words
from sch import *      # noqa: F401,F403

G = 2.54


def fit(words, width, size):
    """The words in lines no wider than so many mm (KiCad's letters come out a little wider than the table of widths has them)."""
    width /= 1.13
    lines, line = [], ""
    for w in words.split():
        if line and kisch.text_w(line + " " + w, size) > width:
            lines.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    return lines + [line]


def pitch(size):
    """From line to line: words stand on KiCad's grid of 1.27 mm, so the lines must too, or they come out uneven."""
    return 1.27 * -(-size * 1.45 // 1.27)


def steps(x0, y0, x1, y1, name, chain, items, size=1.7):
    """Numbered steps: (heading, the sheet it is on or None, words)."""
    section(x0, y0, x1, y1, name, chain)
    y = y0 + 5.2 * G
    for k, (head, sheet, words) in enumerate(items):
        text(x0 + G, y, "%d" % (k + 1), size=3.0, bold=True)
        text(x0 + 4 * G, y, head, size=size * 1.12, bold=True)
        if sheet:
            sch.S.text(x1 - G, y, "sheet: " + sch_words.plain(sheet), size=1.27, italic=True, justify="right bottom")
        for line in fit(words, x1 - x0 - 5.0 * G, size):
            y += pitch(size)
            text(x0 + 4 * G, y, line, size=size)
        y += 2 * G
    return ["%s: the steps run out of their frame by %.0f mm" % (sch.SHEET, y - y1)] if y - 2 > y1 else []


def numbers(x0, y0, x1, y1, items, size=1.5, col=46.0):
    """(value, what it is) in two columns, the value bold."""
    section(x0, y0, x1, y1, "ITS NUMBERS", "computed from the design's own scripts, not measured")
    y = y0 + 4.9 * G
    for value, what in items:
        text(x0 + G, y, value, size=size, bold=True)
        for line in fit(what, x1 - x0 - col - 2 * G, size):
            text(x0 + G + col, y, line, size=size)
            y += pitch(size)
        y += G / 2
    return ["%s: the numbers run out of their frame by %.0f mm" % (sch.SHEET, y - y1)] if y - 2 > y1 else []


def colours(x0, y0, x1, y1):
    """The legend: a box of each kind, in its colour."""
    section(x0, y0, x1, y1, "WHAT THE BOXES MEAN")
    w = (x1 - x0 - 3 * G) / 2
    for k, (colour, name, what) in enumerate(sch.KINDS):
        s = "\n".join([name] + fit(what, w - 6.0, 1.6))
        sch.S.note(x0 + G + (k % 2) * (w + G), y0 + 3.4 * G + (k // 2) * 6.4 * G, s, size=1.6, cols=200, color=colour)


def index(x0, y0, x1, y1, columns, size=1.5, skip=()):
    """Every signal that is on more than one sheet: its name, where it is made, where it goes."""
    section(x0, y0, x1, y1, "WHERE TO FIND A SIGNAL", "its name, the sheet it comes from  >  the sheets it goes to")
    rows = []
    for net, send, take, rest in sch_words.signals({k: v for k, v in sch.LABELS.items() if k != sch.SHEET}):
        if net in skip:
            continue
        rows.append((net, "%s > %s" % (", ".join(map(sch_words.plain, send)), ", ".join(map(sch_words.plain, take))) if send and take else ", ".join(map(sch_words.plain, send + take + rest))))
    seen = {}
    for net, way in rows:                                                # nets that go the same way stand together
        seen.setdefault(way, []).append(net)
    rows = []
    for way, nets in sorted(seen.items(), key=lambda kv: kv[1][0]):
        for n in sch_words.squeeze(nets):
            rows.append((n, way))
    rows.sort()
    step, per = pitch(size), -(-len(rows) // columns)
    w = (x1 - x0 - G) / columns
    name_w = max(kisch.text_w(n, size) for n, _ in rows) * 1.13 + 2.0
    out = []
    for k, (net, way) in enumerate(rows):
        x, y = x0 + G + (k // per) * w, y0 + 4.9 * G + (k % per) * step
        text(x, y, net, size=size, bold=True)
        text(x + name_w, y, way, size=size)
        if name_w + 1.13 * kisch.text_w(way, size) > w - 1.0:
            out.append("%s: the row of %s is wider than its column by %.0f mm" % (sch.SHEET, net, name_w + 1.13 * kisch.text_w(way, size) - w + 1.0))
    if y0 + 4.9 * G + (per - 1) * step > y1 - 1.0:
        out.append("%s: %d signals do not fit their frame: %.0f mm too long" % (sch.SHEET, len(rows), y0 + 4.9 * G + (per - 1) * step - y1 + 1.0))
    return out
