#!/usr/bin/env python3
"""Can the circuit's check fail? Faults are planted in the circuit as head/gen/circuit.py builds it, one at a time, in memory,
and its own check is run on each. The partner of tools/prove_checks.py, which does the same for the finished board.

    python3 tools/prove_circuit.py        exit 1 if a fault that should be found goes unseen (a few seconds)

Each fault says what should find it. A fault marked "not a fault of the board" is one the check is not asked to find, with the
reason; it is printed with what the check said, so that the reason can be read against it. Nothing is written.
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "head", "gen")]
import circuit                                                          # noqa: E402


def pin_num(c, ref, name):
    return next(str(p.num) for p in c.parts[ref].type.pins if p.name == name)


def move(c, ref, name, net):
    """Put one pin of a part on another net."""
    n = pin_num(c, ref, name)
    old = c.parts[ref].net[n]
    if old is not None:
        c.nets[old].remove((ref, n))
    c.parts[ref].net[n] = net
    c.nets.setdefault(net, []).append((ref, n))


def swap(c, ref, a, b):
    """Exchange the nets of two pins of one part."""
    na, nb = c.parts[ref].net[pin_num(c, ref, a)], c.parts[ref].net[pin_num(c, ref, b)]
    move(c, ref, a, nb)
    move(c, ref, b, na)


def swap_parts(c, ref):
    """Turn a two-pin part round."""
    (a, x), (b, y) = list(c.parts[ref].net.items())
    for n, net in ((a, y), (b, x)):
        c.nets[c.parts[ref].net[n]].remove((ref, n))
        c.parts[ref].net[n] = net
        c.nets.setdefault(net, []).append((ref, n))


def value(c, ref, new):
    """Another value for a resistor: the model reads it from the part's own value."""
    c.parts[ref].value = new


def pins(c, ref):
    return [p.name for p in c.parts[ref].type.pins]


# (what, how, True if the check must find it, why if not)
FAULTS = [
    ("the V6 suppressor the wrong way round", lambda c: swap_parts(c, "D1"), True, ""),
    ("the V12 suppressor the wrong way round", lambda c: swap_parts(c, "D2"), True, ""),
    ("the 9 V regulator's divider for 12 V (66k5 becomes 91k)", lambda c: value(c, "R4301", "91k"), True, ""),
    ("the 9 V regulator's enable on ground", lambda c: move(c, "U43", "EN", "GND"), True, ""),
    ("the amplifier's 5 V regulator's enable on ground", lambda c: move(c, "U41", "EN", "GND"), True, ""),
    ("the synthesizer's 3.3 V regulator fed from 9 V", lambda c: move(c, "U45", "IN", "9V0"), True, ""),
    ("14.6 uF behind the synthesizer's regulator, whose sheet allows 10", lambda c: (value(c, "C4402", "4u7"), value(c, "C101", "4u7")), True, ""),
    ("the amplifier's 5 V regulator with 5 uF where its sheet wants 10 or more", lambda c: [value(c, r, "1u") for r, p in c.parts.items() if p.type.prefix == "C" and set(p.net.values()) == {"5V_PA", "GND"}], True, ""),
    ("the clock's two LVDS legs exchanged at the header", lambda c: swap(c, "J20", "CLKP", "CLKN"), True, ""),
    ("the chopper's two control lines exchanged", lambda c: swap(c, "U14", "VCTL1", "VCTL2"), True, ""),
    ("the transmit switch's two select lines exchanged", lambda c: swap(c, "U13", "V1", "V2"), False,
     "both rest low, and the interface's table would name the antennas the other way round: the bench finds it at step 7"),
    ("the amplifier's enable driven from the 5 V rail", lambda c: move(c, "U12", "PA_EN", "5V_PA"), True, ""),
    ("the synthesizer's chip enable on ground", lambda c: move(c, "U1", "CE", "GND"), True, ""),
]


def errors(c):
    found = list(c.check(circuit.STATES))
    found += circuit.settings(c)
    return [f for f in found if f[0] == "error"]


def main():
    base = circuit.build()
    if errors(base):
        sys.exit("the circuit as it is has errors: nothing was proved")
    bad = 0
    for what, how, must, why in FAULTS:
        c = circuit.build()
        try:
            how(c)
        except (StopIteration, KeyError) as e:
            print("BROKEN %-58s the fault could not be planted: %r" % (what, e))
            bad += 1
            continue
        e = errors(c)
        if e:
            print("found  %-58s %s: %s" % (what, e[0][1], e[0][2][:110]))
        elif must:
            print("UNSEEN %-58s the check says nothing" % what)
            bad += 1
        else:
            print("unseen %-58s not asked of the check: %s" % (what, why))
    print("planted in the circuit: %d, of which %d must be found; unseen or broken: %d" % (len(FAULTS), sum(f[2] for f in FAULTS), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
