"""A recording from switch-on to switch-off: everything in the order that the boards need, and everything written down that the picture needs afterwards.

    python3 -m dronesar_rec.fly ADDRESS FILE --seconds 120                               into the head's dummy load: nothing leaves an antenna
    python3 -m dronesar_rec.fly ADDRESS FILE --seconds 300 --into H,V --att 10 --least 8     over the air, H and V in turn. PLAN.md, section 9, first
    python3 -m dronesar_rec.fly check FILE                                               what is in it, and whether anything is missing

    wake()      the rails looked at; the head's supply; the converters set and their lines tried; the drivers; the synthesizer's wires and registers; the motion sensor; the GNSS
                receiver. Nothing is transmitted
    listen()    the log runs: motion sensor, receiver, time pulse. Let it run 20 s on the straight line before the pass and 20 s after it: processing/track.py learns there
    sweep()     the sweeps begin, at the attenuation asked for, or at this board's own least (--least, from step 7 of docs/BRINGUP.md: without it the core stops at 14 dB)
    kick()      twice a second: the host is still here. Without it the amplifier stays off after 2.3 s
    rest()      back to nothing in the opposite order, each step tried even if the one before it failed

Simulated with the whole digitizer and its head (firmware/test/test_digi.py flight); no board has run it."""
import argparse
import sys
import threading
import time

import numpy as np

from dronesar_head import ctrl

from . import gnss, motion, stream
from .digitizer import Digitizer
from .record import record, tell
from .udpbus import UdpBus

CORE = 0x0104                                           # core.v: CTRL
ON, LOG, MOTION = 1, 2, 0x20


class Flight:
    def __init__(self, bus, sleep=time.sleep):
        self.bus, self.sleep = bus, sleep
        self.d = Digitizer(bus, sleep)
        self.h = ctrl.Head(bus, sleep)

    def wake(self, verify=True, least_db=None):
        self.d.check_rails()
        self.d.head(True)
        self.d.converters()
        self.d.drivers(True)
        self.h.check_wires()
        self.h.program(verify=verify)
        self.h.clear_faults()                           # trying the wires stops the synthesizer for a moment
        if least_db is not None:
            self.h.set_limits(least_db)
        motion.start(self.bus, self.sleep)
        gnss.start(self.bus, self.sleep)

    def listen(self):
        self.bus.write(CORE, LOG | MOTION)

    def sweep(self, att_db=31.75, antennas=("load",)):
        self.bus.write(CORE, ON | LOG | MOTION)
        self.h.start(att_db=att_db, antennas=antennas)

    def kick(self):
        self.h.kick()

    def rest(self):
        wrong = []
        for what, do in (("the sweeps", self.h.stop), ("the log", lambda: self.bus.write(CORE, 0)), ("the drivers", lambda: self.d.drivers(False)), ("the head", lambda: self.d.head(False))):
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
    a.add_argument("--att", type=float, default=31.75, help="the attenuator before the amplifier, dB")
    a.add_argument("--least", type=float, help="the least attenuation that this head may be given: its own number, from step 7 of docs/BRINGUP.md")
    a = a.parse_args()
    f = Flight(UdpBus(a.address))
    done = threading.Event()

    def keep():                                         # on a socket of its own: the recorder's hears nothing but the stream
        f.listen()
        f.sweep(a.att, tuple(a.into.split(",")))
        k = 0
        while not done.wait(0.5):
            f.kick()
            k += 1
            if k % 10 == 0:
                s = f.h.status()
                print("%6d sweeps, %d of them transmitted, %d skipped; FPGA %d C%s" % (s["sweeps"], s["transmitted"], s["skipped"], f.d.temperature()[0], "; " + ", ".join(s["faults"]) if s["faults"] else ""), flush=True)
    worker = threading.Thread(target=keep, daemon=True)
    try:
        f.wake(least_db=a.least)
        print("awake. Sweeps go into %s" % ("the dummy load" if a.into == "load" else "THE ANTENNA " + a.into), flush=True)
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
