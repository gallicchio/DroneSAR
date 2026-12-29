#!/usr/bin/env python3
"""What the sheets say in words that no one types twice, for both boards: under each title what the sheet is and what comes on to it and leaves it
(computed from the labels, so it cannot be out of date), and the guide page: how the board works, its numbers, what the boxes' colours mean, and
on which sheets each signal is.

    intros(pages, sheets)            after every sheet is drawn: the lines under the titles; returns what overlaps
    signals(labels)                  [(net, [sheets that send it], [sheets that take it], [sheets where it goes both ways or just is])]
"""
import collections

import kisch
import sch

LEFT = 20.32


def plain(name):
    return name.replace("_", " ")


def signals(labels):
    on = collections.defaultdict(dict)
    for sheet, nets in labels.items():
        for net, shapes in nets.items():
            on[net][sheet] = shapes
    out = []
    for net, by in sorted(on.items()):
        if len(by) < 2:
            continue
        send = [s for s, sh in by.items() if "output" in sh]
        take = [s for s, sh in by.items() if "input" in sh and s not in send]
        rest = [s for s in by if s not in send and s not in take]
        if send and not take:                                # a plain name at the other end: it takes what is sent
            take, rest = rest, []
        elif take and not send:
            send, rest = rest, []
        out.append((net, send, take, rest))
    return out


def _gather(pairs):
    by = collections.OrderedDict()
    for sheet, net in pairs:
        by.setdefault(sheet, []).append(net)
    return ";   ".join("%s: %s" % (plain(s), ", ".join(squeeze(n))) for s, n in by.items())


def squeeze(nets):
    """AD_D0, AD_D1 ... AD_D7 as AD_D0..7; X_P, X_N as X_P/N."""
    out, k = [], 0
    nets = sorted(nets, key=lambda n: (n.rstrip("0123456789"), int(n[len(n.rstrip("0123456789")):] or -1)))
    while k < len(nets):
        stem = nets[k].rstrip("0123456789")
        j = k
        while j + 1 < len(nets) and nets[j + 1].rstrip("0123456789") == stem and stem != nets[j + 1] and int(nets[j + 1][len(stem):]) == int(nets[j][len(stem):] or -9) + 1:
            j += 1
        if j - k >= 2:
            out.append("%s..%s" % (nets[k], nets[j][len(stem):]))
        else:
            out += nets[k:j + 1]
        k = j + 1
    pairs, k = [], 0
    out.sort()
    while k < len(out):
        a = out[k]
        if a[-1] == "N" and a[:-1] + "P" in out:
            pairs.append(a[:-1] + "P/N")
            out.remove(a[:-1] + "P")
        else:
            pairs.append(a)
        k += 1
    return pairs


def comes_and_goes(name, labels):
    """(what comes on to the sheet, what leaves it, what goes both ways), each as one line of words."""
    ins, outs, both = [], [], []
    for net, send, take, rest in signals(labels):
        if name in send:
            outs += [(t, net) for t in take + rest]
        elif name in take:
            ins += [(t, net) for t in send or rest]
        elif name in rest:
            both += [(t, net) for t in send + take + rest if t != name]
    return _gather(ins), _gather(outs), _gather(both)


def intros(pages, sheets):
    out = []
    for name, page in pages.items():
        before = len(page.texts)
        page.text(LEFT, 28.0, sheets[name].says, size=1.6, italic=True)
        y = 32.8
        for head, words in zip(("IN     ", "OUT   ", "BOTH WAYS   "), comes_and_goes(name, sch.LABELS)):
            if words:
                page.text(LEFT, y, head + words, size=1.27, italic=True)
                y += 3.3
        for t in page.texts[before:]:
            if t[2] > page.W - 12:
                out.append("%s: a line under the title runs off the page: %r" % (name, t[4][:40]))
            if t[3] > sch.TOP:
                out.append("%s: more lines under the title than there is room for" % name)
            wires = [(min(a, c), min(b, d), max(a, c), max(b, d), "a wire") for a, b, c, d, *_ in page._segs]
            for u in page.texts[:before] + page.items + [(w[0] - 0.1, w[1] - 0.3, w[2] + 0.1, w[3] + 0.3, w[4]) for w in wires]:
                if t[0] < u[2] and u[0] < t[2] and t[1] < u[3] - 0.2 and u[1] < t[3] - 0.2:
                    out.append("%s: a line under the title lies over %r at (%.0f, %.0f)" % (name, u[4][:24], u[0], u[1]))
    return out
