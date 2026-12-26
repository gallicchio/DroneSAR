"""Plays the digitizer's Ethernet side on any computer: answers register requests and sends the stream with the known pattern, at the board's pace.

    python3 stand_in.py [--port 50100] [--rate 1.0]          rate 1.75: what the X-band head would ask of the recorder
    ... --lose N   leaves out every Nth packet as a bad cable would; --drop N   as a full board would, which says so in the next one

Python's standard library only, Linux, macOS or Windows. It tries the RECORDER, not the board: a sweep's 21 packets leave in one burst, where the board spaces them 48 us apart,
which is harder on the receiver than the real thing.
"""
import argparse
import select
import socket
import struct
import sys
import time

WORDS, N_PKT, SWEEP, CLOCK = 160, 21, 55000, 50e6
M32 = (1 << 32) - 1
# 160 words of 8 bytes: a count, and its opposite behind it (gateware/rtl/core.v). As one long number that is BASE + count * STEP, as long as the count does not wrap inside.
BASE = sum((j | (M32 - j) << 32) << 64 * j for j in range(WORDS))
STEP = sum((1 - (1 << 32)) << 64 * j for j in range(WORDS))


def pattern(c):
    """The 1280 bytes that begin with count c."""
    c &= M32
    if c + WORDS <= M32:
        return (BASE + c * STEP).to_bytes(8 * WORDS, "little")
    return b"".join(struct.pack("<II", (c + j) & M32, ~(c + j) & M32) for j in range(WORDS))


def wrong(raw):
    """How many of a recording's sample packets are not the pattern, byte for byte."""
    bad = 0
    for k in range(0, len(raw), 1344):
        if struct.unpack_from("<H", raw, k + 4)[0] != 2:
            bad += raw[k + 64:k + 1344] != pattern(struct.unpack_from("<I", raw, k + 64)[0])
    return bad


def header(typ, flags, seq, sweep, t, trig, index, n):
    return struct.pack("<4sHHIIQQHH4sQQIBBH", b"DSR1", typ, flags, seq & M32, sweep & M32, t, trig, index, n, bytes(4), 0, 0, 0, 0, 0, 0)


class StandIn:
    def __init__(self, port=50100, host="", lose=0, drop=0):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind((host, port))
        self.port = self.s.getsockname()[1]
        self.reg, self.to = {0x0200: 0x44535331}, None
        self.lose, self.drop = lose, drop
        self.seq = self.log_seq = self.sweep = self.count = self.left_out = self.held_back = self.skipped = 0
        self.last = None                                         # the last answer, given again to the same question

    def answer(self, p, who):
        if len(p) < 16 or p[:4] != b"DSRQ" or len(p) != 8 + 8 * p[6]:
            return
        key = (who, p[4:6])
        if self.last and self.last[0] == key:
            self.s.sendto(self.last[1], who)
            return
        out = p[:7] + b"\x80"
        for k in range(8, len(p), 8):
            w, _, addr, v = struct.unpack_from("<BBHI", p, k)
            if w:
                self.reg[addr] = v
                if addr == 0x0210:
                    self.to = who if v & 1 else None
            else:
                v = int(self.to is not None) if addr == 0x0210 else self.reg.get(addr, 0)
            out += struct.pack("<BBHI", w, 0, addr, v)
        self.last = (key, out)
        self.s.sendto(out, who)

    def one_sweep(self):
        trig, held = self.sweep * SWEEP, False
        for i in range(N_PKT):
            c, self.count = self.count, self.count + WORDS
            n, self.seq = self.seq, self.seq + 1
            if self.drop and n % self.drop == self.drop - 1:
                self.held_back, held = self.held_back + 1, True
                continue
            if self.lose and n % self.lose == self.lose - 1:
                self.left_out += 1
                continue
            flags = 1 | 1 << 9 | (i == N_PKT - 1) << 11 | held << 5
            held = False
            self.s.sendto(header(1, flags, n, self.sweep, trig + 2400 * i, trig, i, WORDS) + pattern(c), self.to)
        self.sweep += 1
        if self.sweep % 900 == 0:                                # the log, about once a second: one pulse of the clock
            self.s.sendto(header(2, 0, self.log_seq, 0, trig, 0, 0, 1) + (bytes([1, 0]) + trig.to_bytes(6, "little") + bytes(8)).ljust(1280, b"\0"), self.to)
            self.log_seq += 1

    def run(self, rate=1.0, until=lambda: False):
        due = time.perf_counter()
        step = SWEEP / CLOCK / rate
        while not until():
            now = time.perf_counter()
            if self.to is None:
                due = now
            wait = max(0.0, due - now) if self.to else 0.1
            if select.select([self.s], [], [], wait)[0]:
                try:
                    self.answer(*self.s.recvfrom(2048))
                except ConnectionError:                          # Windows says so when the receiver's program has ended
                    self.to = None
                continue
            if self.to and time.perf_counter() >= due:
                if now - due > 0.2:                              # this computer stood still: no use in a burst of hundreds
                    self.skipped += int((now - due) / step)
                    due = now
                self.one_sweep()
                due += step


def main():
    a = argparse.ArgumentParser(description="plays the digitizer's Ethernet side")
    a.add_argument("--port", type=int, default=50100)
    a.add_argument("--rate", type=float, default=1.0)
    a.add_argument("--lose", type=int, default=0)
    a.add_argument("--drop", type=int, default=0)
    a = a.parse_args()
    s = StandIn(a.port, lose=a.lose, drop=a.drop)
    print("the stand-in answers on port %d, %.1f MB/s when asked; Ctrl-C ends it" % (s.port, a.rate * 1344 * N_PKT / 1.1e-3 / 1e6), flush=True)
    try:
        s.run(a.rate)
    except KeyboardInterrupt:
        print("%d packets were due; this computer was too slow for %d sweeps" % (s.seq, s.skipped))


if __name__ == "__main__":
    sys.exit(main())
