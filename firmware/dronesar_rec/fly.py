"""A recording from switch-on to switch-off: everything in the order that the boards need, and everything written down that the picture needs afterwards.

    python3 -m dronesar_rec.fly ADDRESS FILE --seconds 120                               into the head's dummy load: nothing leaves an antenna
    python3 -m dronesar_rec.fly ADDRESS FILE --seconds 300 --into H,V --mw 100 --call YOURS    over the air, H and V in turn, 100 mW by the head's own label. PLAN.md, section 9, first
    python3 -m dronesar_rec.fly check FILE                                               what is in it, and whether anything is missing

    wake()      the rails looked at; the head's supply; the converters set and their lines tried; the drivers; the synthesizer's wires and registers; the motion sensor; the GNSS
                receiver. Nothing is transmitted
    sign()      the call sign in Morse, before the first sweep and after the last (dronesar_head/morse.py). Only over the air, and there not without it
    listen()    the log runs: motion sensor, receiver, time pulse. Let it run 20 s on the straight line before the pass and 20 s after it: processing/track.py learns there
    sweep()     the sweeps begin, at the attenuation asked for, or at this board's own least: its label's (headboard.py, written by step 7 of docs/BRINGUP.md); without one the core stops at 14 dB
    warm()      every ten seconds the head's thermometer: at 85 C beside the amplifier the sweeps stop, and the log goes on
    kick()      twice a second: the host is still here. Without it the amplifier stays off after 2.3 s
    rest()      back to nothing in the opposite order, each step tried even if the one before it failed

Simulated with the whole digitizer and its head (firmware/test/test_digi.py flight); no board has run it."""
import argparse
import sys
import threading
import time

import numpy as np

from dronesar_head import ctrl, morse

from . import gnss, headboard, motion, stream
from .digitizer import Digitizer
from .record import record, tell
from .udpbus import UdpBus

CORE = 0x0104                                           # core.v: CTRL
ON, LOG, MOTION = 1, 2, 0x20
LONGEST = 540                                           # seconds over the air without a call sign: 97.119 has ten minutes, from the first to the last


class Flight:
    def __init__(self, bus, sleep=time.sleep):
        self.bus, self.sleep = bus, sleep
        self.d = Digitizer(bus, sleep)
        self.h = ctrl.Head(bus, sleep)
        self.board = headboard.HeadBoard(self.d)
        self.call = self.label = None
        self.hot = False

    def wake(self, verify=True, least_db=None):
        self.d.check_rails()
        self.d.head(True)
        self.d.converters()
        self.d.drivers(True)
        self.h.check_wires()
        self.h.program(verify=verify)
        self.h.clear_faults()                           # trying the wires stops the synthesizer for a moment
        self.label = self.board.label()
        own = headboard.least(self.label, least_db)
        if own is not None:
            self.h.set_limits(own)
        motion.start(self.bus, self.sleep)
        gnss.start(self.bus, self.sleep)

    def sign(self, call, antenna, att_db, again=True, unit_s=None):
        self.h.clear_faults()                           # what ended the sweeps has been told by then; the call sign is owed all the same
        t = morse.identify(self.h, call, antenna, att_db, again=again, unit_s=unit_s)
        self.call = lambda: morse.identify(self.h, call, antenna, att_db, again=False, unit_s=unit_s)          # owed once more, at the end
        return t

    def listen(self):
        self.bus.write(CORE, LOG | MOTION)

    def sweep(self, att_db=31.75, antennas=("load",)):
        self.bus.write(CORE, ON | LOG | MOTION)
        self.h.start(att_db=att_db, antennas=antennas)

    def kick(self):
        self.h.kick()

    def warm(self):
        """C beside the amplifier. Too warm: no more sweeps in this flight."""
        t = self.board.temperature()
        if t >= headboard.HOT and not self.hot:
            self.hot = True
            self.h.stop()
        return t

    def how(self):
        """One line on how the flight goes, the battery's first: it is what a pilot asks."""
        (volts, amperes), s, t = self.d.battery(), self.h.status(), self.warm()
        return "battery %.1f V, %.2f A; %6d sweeps, %d of them transmitted, %d skipped; head %.0f C%s, FPGA %d C%s" % (
            volts, amperes, s["sweeps"], s["transmitted"], s["skipped"], t, ": TOO WARM, the sweeps are stopped" if self.hot else "", self.d.temperature()[0], "; " + ", ".join(s["faults"]) if s["faults"] else "")

    def rest(self):
        wrong = []
        def last_word():
            if self.call:
                self.h.clear_faults()
                self.call()
                self.call = None
        for what, do in (("the sweeps", self.h.stop), ("the call sign", last_word), ("the log", lambda: self.bus.write(CORE, 0)), ("the drivers", lambda: self.d.drivers(False)), ("the head", lambda: self.d.head(False))):
            try:
                do()
            except Exception as e:
                wrong.append("%s: %s" % (what, e))
        return wrong


def check(path):
    """What a recording holds of what the picture needs. -> (lines to read, whether all of it is there)"""
    p = stream.packets(np.memmap(path, dtype=np.uint8, mode="r"))
    s = p[p["type"] != stream.LOG]
    lost, dropped = stream.missing(p)
    rec = stream.records(p)
    n = {k: sum(r[0] == k for r in rec) for k in ("pps", "imu_rates", "imu_acc")}
    t = [r[1] for r in rec]
    seconds = (max(t) - min(t)) / 50e6 if t else 0
    raw = b"".join(r[2] for r in rec if r[0] == "gnss")
    e, _ = gnss.epochs(raw)
    asked = seconds / (gnss.FLIGHT["ms"] / 1e3)
    out = ["%d sweeps; %d packets lost, %d dropped by the board" % (len(np.unique(s["sweep"])), lost, dropped), "%.1f s of log: %d time pulses, %d readings of the motion sensor (%.0f a second)" % (
        seconds, n["pps"], n["imu_acc"], n["imu_acc"] / max(seconds, 1e-9)), gnss.tell(raw)]
    bad = [w for w, ok in (("packets are missing", lost + dropped == 0), ("the time pulse did not come each second", n["pps"] >= seconds - 2),
                           ("the motion sensor was silent for a part", n["imu_acc"] == n["imu_rates"] > 0.9 * 833 * seconds), ("raw measurements are missing", len(e) > 0.97 * asked - 3)) if not ok]
    return out + (["**" + "; ".join(bad) + "**"] if bad else ["all that a picture needs is there"]), not bad


def main():
    if sys.argv[1:2] == ["check"]:
        lines, ok = check(sys.argv[2])
        print("\n".join(lines))
        return int(not ok)
    a = argparse.ArgumentParser(description="a recording from switch-on to switch-off")
    a.add_argument("address")
    a.add_argument("file")
    a.add_argument("--seconds", type=float, default=60)
    a.add_argument("--into", default="load", help="load (nothing leaves an antenna), H, V, or H,V in turn")
    a.add_argument("--mw", type=float, help="100 or 250: milliwatts at the jack, by the head's own label")
    a.add_argument("--att", type=float, default=31.75, help="or the attenuator before the amplifier, dB")
    a.add_argument("--least", type=float, help="for a head without a label: the least attenuation that it may be given, from step 7 of docs/BRINGUP.md")
    a.add_argument("--call", help="your call sign, sent in Morse before the first sweep and after the last. Needed for anything but the load")
    a = a.parse_args()
    into = tuple(a.into.split(","))
    if set(into) != {"load"}:
        if not a.call or not morse.looks_like_a_call(a.call):
            sys.exit("over the air only with --call YOUR_CALL_SIGN (47 CFR 97.119)")
        if a.seconds > LONGEST:
            sys.exit("over the air no more than %d s in one recording: the call sign is sent at its two ends, and may not be ten minutes apart" % LONGEST)
    f = Flight(UdpBus(a.address))
    done = threading.Event()

    def keep():                                         # on a socket of its own: the recorder's hears nothing but the stream
        f.listen()
        f.sweep(a.att, into)
        k = 0
        while not done.wait(0.5):
            f.kick()
            k += 1
            if k % 20 == 0:
                try:
                    print(f.how(), flush=True)
                except Exception as e:                  # its switch may have opened (an overvoltage raises no flag): what still answers is kept awake, and the log goes on
                    print("**THE HEAD DOES NOT ANSWER** (%s). To bring it back end this recording and start another" % e, flush=True)
    worker = threading.Thread(target=keep, daemon=True)
    try:
        f.wake(least_db=a.least)
        print(headboard.tell(f.label))
        if a.mw is not None:
            a.att = headboard.setting(f.label, a.mw)
        print("awake. Sweeps go into %s" % ("the dummy load" if a.into == "load" else "THE ANTENNA " + a.into), flush=True)
        if a.call and into[0] != "load":
            print("the call sign was sent, %.1f s" % f.sign(a.call, into[0], a.att), flush=True)
        r = record(UdpBus(a.address), a.file, a.seconds, seen=lambda d: worker.start())
    finally:
        done.set()
        if worker.ident:
            worker.join(5)
        for w in f.rest():
            print("at the end, " + w)
    print("\n".join(tell(r)))
    lines, ok = check(a.file)
    print("\n".join(lines))
    return int(not ok)


if __name__ == "__main__":
    sys.exit(main())
