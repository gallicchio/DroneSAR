#!/usr/bin/env python3
"""The GNSS receiver's set-up and its raw file (firmware/dronesar_rec/gnss.py) against a small model of the module, one second:

    python3 firmware/test/test_gnss.py

The model hears only what comes at its own rate, checks each message's sum, takes the keys it knows and refuses a message with one it does not, and drops a whole message when its
output buffer is full, as u-blox's integration manual says. What is not tried: a real module, its firmware's version, its acknowledgements (they land in the log)."""
import os
import struct
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dronesar_rec import gnss, stream                                           # noqa: E402

# the interface description's table once more, typed from its pages 220 to 300 and not taken from gnss.py: name -> (key, bytes)
SHEET = {"CFG-UART1-BAUDRATE": (0x40520001, 4), "CFG-RATE-MEAS": (0x30210001, 2), "CFG-RATE-NAV": (0x30210002, 2), "RAWX_UART1": (0x209102A5, 1), "SFRBX_UART1": (0x20910232, 1),
         "GGA_UART1": (0x209100BB, 1), "RMC_UART1": (0x209100AC, 1), "GLL_UART1": (0x209100CA, 1), "GSA_UART1": (0x209100C0, 1), "GSV_UART1": (0x209100C5, 1), "VTG_UART1": (0x209100B1, 1),
         "CFG-NMEA-HIGHPREC": (0x10930006, 1), "CFG-NAVSPG-DYNMODEL": (0x20110021, 1), "CFG-TP-TP1_ENA": (0x10050007, 1)}


class Module:
    """The digitizer's bus and the module behind it."""

    def __init__(self, baud):
        self.set = {"CFG-UART1-BAUDRATE": baud, "CFG-RATE-MEAS": 1000, "CFG-RATE-NAV": 1, "RAWX_UART1": 0, "SFRBX_UART1": 0, "GGA_UART1": 1, "RMC_UART1": 1, "GLL_UART1": 1, "GSA_UART1": 1,
                    "GSV_UART1": 1, "VTG_UART1": 1, "CFG-NMEA-HIGHPREC": 0, "CFG-NAVSPG-DYNMODEL": 0, "CFG-TP-TP1_ENA": 1}
        self.div, self.inbox, self.refused, self.deaf = 434, b"", 0, 0

    def write(self, a, v):
        if a == gnss.DIV:
            self.div = v
        elif a == gnss.SEND:
            if abs(50e6 / self.div / self.set["CFG-UART1-BAUDRATE"] - 1) > 0.02:
                self.deaf += 1
            else:
                self.inbox += bytes([v])
                self.hear()

    def read(self, a):
        return 0

    def many(self, ops):
        assert 1 <= len(ops) <= 32
        for op in ops:
            self.write(*op[1:])

    def hear(self):
        m = self.inbox
        if len(m) < 8 or len(m) < 8 + struct.unpack_from("<H", m, 4)[0]:
            return
        self.inbox = b""
        a = b = 0
        for x in m[2:-2]:
            a = (a + x) % 256
            b = (b + a) % 256
        if m[:4] != b"\xb5\x62\x06\x8a" or m[-2:] != bytes([a, b]) or m[6:8] != b"\0\1":
            self.refused += 1
            return
        k, new, known = 10, {}, {v[0]: (n, v[1]) for n, v in SHEET.items()}
        while k < len(m) - 2:
            key = struct.unpack_from("<I", m, k)[0]
            if key not in known:
                self.refused += 1
                return
            name, size = known[key]
            new[name] = int.from_bytes(m[k + 4:k + 4 + size], "little")
            k += 4 + size
        self.set.update(new)

    def flight(self, seconds, signals, room=4096):
        """What it sends in so many seconds with that many signals in view: the bytes that leave its line. room: its output buffer, bytes (an estimate; none is given)."""
        rate, step = self.set["CFG-UART1-BAUDRATE"] / 10, self.set["CFG-RATE-MEAS"] / 1e3
        out, waits, rng = [], 0.0, np.random.default_rng(1)
        for k in range(int(seconds / step)):
            waits = max(0.0, waits - rate * step)
            say = []
            if self.set["RAWX_UART1"]:
                body = struct.pack("<dHbBBB2x", 300000 + k * step, 2400, 18, signals, 1, 1) + rng.integers(0, 256, 32 * signals, dtype=np.uint8).tobytes()
                say.append(gnss.frame(2, 0x15, body))
            if k % self.set["CFG-RATE-NAV"] == 0:
                say += [b"$GNGGA,a sentence of a usual length,with seven decimals of a minute,and so on,%04d*00\r\n" % k] * (self.set["GGA_UART1"] + self.set["RMC_UART1"])
            for m in say:
                if waits + len(m) <= room:
                    out.append(m)
                    waits += len(m)
        return b"".join(out)


def recording(raw, path):
    """Those bytes as the digitizer logs them: eight to a record, the records in the log's packets (gateware/rtl/serial_rec.v, pkt_log.v)."""
    dt = np.dtype(stream.HEAD + [("body", "u1", (stream.WORDS * 8,))])
    rec = [bytes([4, len(raw[k:k + 8])]) + (k * 1085).to_bytes(6, "little") + raw[k:k + 8].ljust(8, b"\0") for k in range(0, len(raw), 8)]
    with open(path, "wb") as f:
        for q, k in enumerate(range(0, len(rec), stream.RECORDS)):
            p = np.zeros(1, dt)
            part = rec[k:k + stream.RECORDS]
            p["magic"], p["type"], p["seq"], p["n"] = 0x31525344, stream.LOG, q, len(part)
            p["body"][0, :16 * len(part)] = np.frombuffer(b"".join(part), np.uint8)
            f.write(p.tobytes())


def main():
    bad = 0

    def check(ok, what):
        nonlocal bad
        bad += not ok
        print("%-5s %s" % ("ok" if ok else "WRONG", what))
    want = {"CFG-UART1-BAUDRATE": 460800, "CFG-RATE-MEAS": 100, "CFG-RATE-NAV": 2, "RAWX_UART1": 1, "SFRBX_UART1": 1, "GGA_UART1": 1, "RMC_UART1": 1, "GSV_UART1": 0, "CFG-NAVSPG-DYNMODEL": 6}
    for baud in gnss.MAY_BE:
        m = Module(baud)
        gnss.start(m, sleep=lambda s: None)
        check(all(m.set[k] == v for k, v in want.items()) and not m.refused and abs(50e6 / m.div / 460800 - 1) < 0.006 and m.deaf < 100, "a module that speaks %d: set for the flight" % baud)
    raw = m.flight(20, 60)
    e, dam = gnss.epochs(raw)
    check(len(e) == 200 and not dam and "0 missing" in gnss.tell(raw), "20 s with 60 signals at 460800: %s" % gnss.tell(raw))
    slow = Module(115200)
    slow.set.update(m.set, **{"CFG-UART1-BAUDRATE": 115200})
    s = slow.flight(20, 60)
    check(len(gnss.epochs(s)[0]) < 160 and " 0 missing" not in gnss.tell(s), "the same at 115200, which is why it is not used: %s" % gnss.tell(s))
    with tempfile.TemporaryDirectory() as d:
        recording(raw, d + "/a.rec")
        r = subprocess.run([sys.executable, "-m", "dronesar_rec.gnss", d + "/a.rec", d + "/a.ubx"], cwd=os.path.dirname(HERE), capture_output=True, text=True)
        check(r.returncode == 0 and open(d + "/a.ubx", "rb").read() == raw, "out of a recording again, byte for byte" + r.stderr[-300:])
    broken = bytearray(raw)
    broken[5000] ^= 4
    check(gnss.epochs(bytes(broken))[1] >= 1 and len(gnss.epochs(bytes(broken))[0]) == 199, "a planted fault, one bit: the epoch it spoils is not taken")
    print("the GNSS receiver's set-up: %s" % ("all ok" if not bad else "FAIL"))
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main())
