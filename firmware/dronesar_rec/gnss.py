"""The GNSS receiver on the digitizer's plug J5, one of Jason's ZED-F9P modules: what it is told before a flight, and its raw file out of a recording after one.

    from dronesar_rec import gnss
    gnss.start(bus)                         its line made fast enough, raw measurements ten times a second, and the sentences that name the seconds
    python3 -m dronesar_rec.gnss RECORDING OUT.ubx       the receiver's own bytes, as u-center and RTKLIB's convbin take them; and whether an epoch is missing

Why the line is made faster: one epoch of raw measurements is 24 + 32 bytes for each signal (a frame of 8 round 16 + 32 n), 1.9 kB for 60 signals of 30 satellites, so 19 kB/s at
ten a second. 115200 baud carry 11.5, and "messages to be sent will be dropped" when the module's buffer is full (integration manual, 3.8.1): the flight would have holes, more of
them the better the sky. 460800 carry 46. A module fresh from the maker speaks 38400 and sends no raw measurements at all.

Numbers from u-blox: interface description UBX-22008968 (HPG 1.32), integration manual UBX-18010802, data sheet UBX-21044850 (ZED-F9P-04B): with all four systems raw output at 15 Hz
at most and a position at 9: so raw measurements at ten, and a position at every second of them. At a rate that is not its own the module closes its ear for a second after 100
bad characters (the same place): what start() sends at each rate is far less. Tried against models only (firmware/test/test_gnss.py, test_core.py); it has not met a module.
"""
import struct
import sys
import time

import numpy as np

CLOCK = 50e6
DIV, SEND, WAITING = 0x0134, 0x013C, 0x0140             # core.v: clocks a bit, a byte to the receiver, how many wait
BAUD = 460800
MAY_BE = (38400, 115200, 460800)                        # what a module may be set to when it comes: the maker's default, a common choice, ours
KEYS = {"baud": 0x40520001, "ms": 0x30210001, "every": 0x30210002, "rawx": 0x209102A5, "sfrbx": 0x20910232, "gga": 0x209100BB, "rmc": 0x209100AC, "gll": 0x209100CA, "gsa": 0x209100C0,
        "gsv": 0x209100C5, "vtg": 0x209100B1, "fine": 0x10930006, "moves": 0x20110021, "pulse": 0x10050007}
FLIGHT = dict(ms=100, every=2, rawx=1, sfrbx=1, gga=1, rmc=1, gll=0, gsa=0, gsv=0, vtg=0, fine=1, moves=6, pulse=1)       # moves 6: in the air, under 1 g


def frame(cls, num, body):
    """A UBX message: two sync bytes, class, number, length, body, Fletcher's sum over all but the first two."""
    m = struct.pack("<BBH", cls, num, len(body)) + body
    a = b = 0
    for x in m:
        a = a + x & 0xFF
        b = b + a & 0xFF
    return b"\xb5\x62" + m + bytes([a, b])


def settings(**kv):
    """UBX-CFG-VALSET for the module's working memory only: at the next power-on it is again as its owner left it."""
    out = b"\0\1\0\0"
    for k, v in kv.items():
        key = KEYS[k]
        out += struct.pack("<I", key) + v.to_bytes({1: 1, 2: 1, 3: 2, 4: 4}[key >> 28 & 7], "little")       # the key's own top bits say how long its value is
    return frame(6, 0x8A, out)


def send(bus, data, sleep=time.sleep):
    """Bytes to the receiver, and until the last is out: the core keeps 2048 at most."""
    for k in range(0, len(data), 32):                   # 32 operations are a packet's most
        bus.many([("w", SEND, c) for c in data[k:k + 32]])
    for _ in range(2000):
        if bus.read(WAITING) & 0xFFF == 0:
            return
        sleep(1e-3)
    raise RuntimeError("the bytes for the GNSS receiver do not leave")


def start(bus, sleep=time.sleep):
    for baud in MAY_BE:                                 # whichever it speaks, it hears this once
        bus.write(DIV, round(CLOCK / baud))
        sleep(2e-3)
        send(bus, settings(baud=BAUD), sleep)
        sleep(0.15)                                     # the last character, and the 100 ms that the integration manual asks for after a change of rate
    bus.write(DIV, round(CLOCK / BAUD))
    sleep(2e-3)
    send(bus, settings(**FLIGHT), sleep)


# ---------------------------------------------------------------- after the flight
def frames(raw):
    """The UBX messages in the receiver's bytes, between its sentences and whatever else: [(class, number, body)], and how many began and did not add up."""
    out, k, bad = [], 0, 0
    while True:
        k = raw.find(b"\xb5\x62", k)
        if k < 0 or k + 8 > len(raw):
            return out, bad
        cls, num, n = struct.unpack_from("<BBH", raw, k + 2)
        m = raw[k:k + 8 + n]
        if len(m) == 8 + n and frame(cls, num, m[6:-2]) == m:
            out.append((cls, num, m[6:-2]))
            k += 8 + n
        else:
            bad += 1
            k += 2


def epochs(raw):
    """The raw measurements' times: (seconds of the week, how many signals) for each UBX-RXM-RAWX, and the damaged messages' number."""
    f, bad = frames(raw)
    return np.array([(struct.unpack_from("<d", b)[0], b[11]) for c, n, b in f if (c, n) == (2, 0x15)]).reshape(-1, 2), bad


def tell(raw, step=FLIGHT["ms"] / 1e3):
    """step: the seconds from one epoch to the next that were asked for. (Not taken from the epochs themselves: a line half as fast as it should be loses every second one,
    and what is left looks as even as could be.)"""
    e, bad = epochs(raw)
    if not len(e):
        return "no raw measurements of the GNSS receiver: no track can be made with a base station afterwards"
    gone = int(np.rint(np.diff(e[:, 0]) / step - 1).clip(0).sum())
    return "%d epochs of raw measurements, one asked for each %.0f ms, %.0f signals in the mean; %d missing between them, %d messages damaged" % (len(e), 1e3 * step, e[:, 1].mean(), gone, bad)


def main():
    from . import stream
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    p = stream.packets(np.memmap(sys.argv[1], dtype=np.uint8, mode="r"))
    raw = b"".join(d for name, _, d in stream.records(p) if name == "gnss")
    open(sys.argv[2], "wb").write(raw)
    print("%s: %d bytes; %s" % (sys.argv[2], len(raw), tell(raw)))


if __name__ == "__main__":
    main()
