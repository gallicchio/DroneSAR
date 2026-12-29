#!/usr/bin/env python3
"""Can the digitizer's check fail? tools/prove_circuit.py's method on digitizer/gen/circuit.py: faults planted one at a time, in memory.

    python3 tools/prove_digitizer.py          exit 1 if a fault that should be found goes unseen (five seconds)
    python3 tools/prove_digitizer.py sweep    every two neighbouring pins of every chip exchanged, every resistor, coil and bead left out: what goes
                                              unseen, with nobody choosing the faults (two processes, about a minute). A list to read, not a test
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "digitizer", "gen")]
from prove_circuit import move, pin_num, swap, swap_parts, value        # noqa: E402  (this imports the head's circuit under the name "circuit")

_s = importlib.util.spec_from_file_location("digitizer_circuit", os.path.join(HERE, "..", "digitizer", "gen", "circuit.py"))
D = importlib.util.module_from_spec(_s)
_s.loader.exec_module(D)


def drop(c, *refs):
    """Leave a part off the board."""
    for r in refs:
        for n, net in c.parts[r].net.items():
            if net is not None:
                c.nets[net].remove((r, n))
        del c.parts[r]


def every(c, ref, name, net):
    """All the pins of one name to another net."""
    for p in c.parts[ref].type.pins:
        if p.name == name:
            c.nets[c.parts[ref].net[p.num]].remove((ref, p.num))
            c.parts[ref].net[p.num] = net
            c.nets.setdefault(net, []).append((ref, p.num))


def cross(c, ref, a, b):
    """Exchange two pins by number."""
    na, nb = c.parts[ref].net[a], c.parts[ref].net[b]
    for n, old, new in ((a, na, nb), (b, nb, na)):
        c.nets[old].remove((ref, n))
        c.parts[ref].net[n] = new
        c.nets[new].append((ref, n))


FAULTS = [
    ("the reverse-polarity transistor drain for source", lambda c: swap(c, "Q1", "D", "S")),
    ("the battery's suppressor the wrong way round", lambda c: swap_parts(c, "D1")),
    ("the gate's zener the wrong way round", lambda c: swap_parts(c, "D3")),
    ("the 6 V converter's diode the wrong way round", lambda c: swap_parts(c, "D2")),
    ("the 6 V divider for 7.2 V (66k5 becomes 80k6)", lambda c: value(c, "R113", "80k6")),
    ("the 3.3 V divider for 4 V (14k7 becomes 18k7)", lambda c: value(c, "R205", "18k7")),
    ("the 1.1 V divider's two resistors exchanged", lambda c: (value(c, "R305", "4k7"), value(c, "R306", "1k78"))),
    ("the 1.1 V converter's enable without its upper resistor", lambda c: drop(c, "R301")),
    ("the 3.3 V converter's clock past its capacitor: the FPGA could switch its own supply off", lambda c: swap_net(c, "R203", "U2_SY", "SYNC3")),
    ("the 1.1 V converter's clock without its capacitor", lambda c: drop(c, "C307")),
    ("the USB memory's pull-up on the wrong side of the 2.2 k", lambda c: swap_net(c, "R5102", "EE_DO", "EE_DATA")),
    ("the 6 V converter's clock through 10 pF: its pulse too low to be seen", lambda c: value(c, "C118", "10p")),
    ("one of the six capacitors on V6 left out: the supplies' model would count one that is not there", lambda c: drop(c, "C112")),
    ("the 6 V converter's start divider for 20 V (40k2 becomes 19k1)", lambda c: value(c, "R112", "19k1")),
    ("the start divider as it was until 2026-12-25: a board with the worst U1 asks 12.1 V (40k2 becomes 36k5)", lambda c: value(c, "R112", "36k5")),
    ("the head's overvoltage trip at 5.6 V (45k3 becomes 36k5)", lambda c: value(c, "R702", "36k5")),
    ("the head's current limit at 0.33 A (1k33 becomes 10k)", lambda c: value(c, "R701", "10k")),
    ("the head's switch with no resistor to hold it off", lambda c: drop(c, "R704")),
    ("the drivers' enable with no resistor to hold it off", lambda c: drop(c, "R3003")),
    ("the common mode at 0.9 V (680R becomes 1k)", lambda c: value(c, "R3001", "1k")),
    ("the head's header shifted by one pair (I1P and Q1P exchanged)", lambda c: cross(c, "J2", "1", "5")),
    ("the head's 6 V and battery pins exchanged", lambda c: cross(c, "J2", "39", "40")),
    ("one channel with its two legs crossed at the converter", lambda c: swap(c, "U21", "VIN+A", "VIN-A")),
    ("one channel with its two legs crossed at the amplifier's inputs", lambda c: swap(c, "U33", "VIN+", "VIN-")),
    ("receiver 2's I and Q exchanged at the converter", lambda c: (swap(c, "U22", "VIN+A", "VIN+B"), swap(c, "U22", "VIN-A", "VIN-B"))),
    ("the clock pair crossed at the buffer's input", lambda c: swap(c, "U20", "INP0", "INN0")),
    ("one converter's clock crossed at the converter: half a period late", lambda c: swap(c, "U22", "CLK+", "CLK-")),
    ("the clock pair crossed at the FPGA", lambda c: swap(c, "U10", "CLK50P", "CLK50N")),
    ("the bench clock straight into the buffer (3.3 V on a 2.5 V part)", lambda c: value(c, "R2005", "10k")),
    ("the buffer's input select left to float", lambda c: drop(c, "R2003")),
    ("a converter's outputs on 3.3 V", lambda c: every(c, "U21", "DRVDD", "3V3")),
    ("a converter's reference input open to its 1.8 V", lambda c: move(c, "U21", "SENSE", "1V8A_A")),
    ("a converter's bias resistor 1 k", lambda c: value(c, "R2101", "1k")),
    ("a converter's serial select on the other's line", lambda c: move(c, "U22", "CSB", "ADC_CSA")),
    ("the FPGA's bank 7 on 3.3 V", lambda c: every(c, "U10", "VCCIO7", "3V3")),
    ("the FPGA's auxiliary supply on 3.3 V", lambda c: every(c, "U10", "VCCAUX", "3V3")),
    ("the FPGA's mode pins for another kind of start", lambda c: move(c, "U10", "CFG_1", "GND")),
    ("the memory's data in and out exchanged", lambda c: swap(c, "U11", "IO0", "IO1")),
    ("JTAG data in and out exchanged at the USB chip", lambda c: swap(c, "U50", "TDI", "TDO")),
    ("the USB chip's analog supply on 1.8 V (rev A of ECP5-2ADC-2DAC)", lambda c: move(c, "U50", "VPHY", "1V8_USB")),
    ("the USB pair crossed (rev A of ECP5-2ADC-2DAC)", lambda c: swap(c, "U50", "DM", "DP")),
    ("serial data out and in exchanged at the USB chip", lambda c: swap(c, "U50", "TXD", "RXD")),
    ("one Ethernet pair crossed with another at the jack", lambda c: swap(c, "J3", "MDI1+", "MDI2+")),
    ("an Ethernet receive bit on the wrong line", lambda c: swap(c, "U40", "RXD0", "RXD2")),
    ("the Ethernet address setting without its resistor", lambda c: drop(c, "R4025")),
    ("the autopilot's receive line driven", lambda c: move_nc(c, "J6", "RX", "AP_RX")),
    ("the GNSS module's diode the wrong way round", lambda c: swap_parts(c, "D6")),
    ("the GNSS module's receive and transmit exchanged", lambda c: swap(c, "J5", "TX", "RX")),
    ("two slow ADCs at one address", lambda c: move(c, "U62", "ADDR", "GND")),
    ("the battery monitor's inputs after the fuse and at ground", lambda c: move(c, "U8", "IN-", "GND")),
    ("the 2.5 V regulator with 10.8 uF, some of it behind the bead, as it was until 2026-12-26", lambda c: value(c, "C1011", "4u7")),
    ("the 1.1 V converter with a third of its capacitors", lambda c: [value(c, r, "1u") for r in ("C304", "C305", "C306")]),
    ("a regulator whose limits nobody has written down", lambda c: c.regs["1V8D"].update(ref="U10")),
    ("the motion sensor on the converters' 1.8 V", lambda c: every(c, "U60", "VDDIO", "1V8D")),
]


def swap_net(c, ref, old, new):
    """The end of a two-pin part that is on one net, to another net."""
    n = [k for k, v in c.parts[ref].net.items() if v == old][0]
    c.nets[old].remove((ref, n))
    c.parts[ref].net[n] = new
    c.nets[new].append((ref, n))


def move_nc(c, ref, name, net):
    n = pin_num(c, ref, name)
    c.parts[ref].net[n] = net
    c.nets[net].append((ref, n))


def errors(c):
    try:
        return [f for f in list(c.check(D.STATES)) + D.settings(c) if f[0] == "error"]
    except Exception as e:                                              # a check that cannot run has not passed
        return [("error", "check stopped", repr(e))]


def _one(job):
    kind, ref, a, b = job
    c = D.build()
    try:
        cross(c, ref, a, b) if kind == "swap" else drop(c, ref)
    except Exception as e:
        return job, "could not be planted: %r" % e
    return job, bool(errors(c))


def sweep():
    import multiprocessing
    c, jobs = D.build(), []
    for ref, p in c.parts.items():
        if len(p.type.pins) > 2:
            nums = [q.num for q in p.type.pins if p.net.get(q.num) is not None]
            jobs += [("swap", ref, a, b) for a, b in zip(nums, nums[1:]) if p.net[a] != p.net[b]]
        elif p.type.prefix in ("R", "L", "FB"):
            jobs.append(("drop", ref, "", ""))
    with multiprocessing.Pool(2) as pool:
        got = pool.map(_one, jobs, chunksize=8)
    for kind in ("swap", "drop"):
        rows = [(j, r) for j, r in got if j[0] == kind]
        print("%s: %d planted, %d found" % (kind, len(rows), sum(r is True for j, r in rows)))
        for (k, ref, a, b), r in rows:
            if r is not True:
                p = c.parts[ref]
                nm = {q.num: q.name for q in p.type.pins}
                print("   unseen  %-6s %-14s %s%s" % (ref, p.value, ("%s %s (%s) with %s %s (%s)" % (a, nm[a], p.net[a], b, nm[b], p.net[b])) if k == "swap"
                                                     else " - ".join(map(str, p.net.values())), "" if r is False else "  " + str(r)))
    return 0


def main():
    if sys.argv[1:] == ["sweep"]:
        return sweep()
    clean = errors(D.build())
    if clean:
        print("the circuit itself has %d errors: mend those first" % len(clean))
        return 1
    missed = 0
    for what, how in FAULTS:
        c = D.build()
        how(c)
        got = errors(c)
        missed += not got
        print("%-6s %-78s %s" % ("found" if got else "MISSED", what, ("%s: %s" % got[0][1:])[:120] if got else ""))
    print("%d faults, %d missed" % (len(FAULTS), missed))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
