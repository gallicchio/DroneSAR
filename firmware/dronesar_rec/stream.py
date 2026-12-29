"""The digitizer's packets (gateware/rtl/pkt_samples.v and pkt_log.v): taken apart, received, written to disk, read back.

record.py writes a long recording. A recording is a file of packets as they came, 1344 bytes each, nothing before, between or after them: so it can be cut, joined and searched with anything.

    python3 -m dronesar_rec.stream FILE         what is in a recording
"""
import socket
import struct
import sys
import time

SIZE, WORDS, RECORDS = 1344, 160, 80
CLOCK, RATE = 50e6, 50e6 / 15
SAMPLES, LOG, RAW = 1, 2, 3
FLAGS = dict(sent=0, gate_all=1, gate_any=2, clipped=3, over=4, lost_before=5, up=8, pattern=9, last=11)
# the flags of the 21 packets of a sweep that was sent with nothing cut or over, without its polarization (bits 7:6), as the gateware writes them: firmware/test/test_core.py holds them
# against it. The sweep begins inside the first packet and ends inside the last. "sent" says that all was well when the packet ENDED, so the last one, which ends after the sweep, never has it
PLAIN = (0x005,) + (0x007,) * 19 + (0x804,)
RECORD = {1: "pps", 2: "imu_rates", 3: "imu_acc", 4: "gnss", 5: "autopilot", 6: "mark", 7: "event"}
DELAY = -218.5                                       # sample k of a sweep belongs to input clock 15 k + DELAY after the sweep's first (dsp/ddc_design.py)

HEAD = [("magic", "<u4"), ("type", "<u2"), ("flags", "<u2"), ("seq", "<u4"), ("sweep", "<u4"), ("t", "<u8"), ("t_trig", "<u8"), ("index", "<u2"), ("n", "<u2"), ("over", "u1", 4),
        ("power1", "<u8"), ("power2", "<u8"), ("rise", "<u4"), ("att_qdb", "u1"), ("status", "u1"), ("spare", "<u2")]


def packets(raw):
    """Bytes of whole packets as a numpy array of records; the samples are p["iq"][packet, sample, (I1, Q1, I2, Q2)]."""
    import numpy as np
    d = np.dtype(HEAD + [("iq", "<i2", (WORDS, 4))])
    assert d.itemsize == SIZE
    p = np.frombuffer(raw, d)
    if len(p) and (p["magic"] != 0x31525344).any():
        raise ValueError("packet %d does not begin with DSR1" % int(np.argmax(p["magic"] != 0x31525344)))
    return p


def records(p):
    """The log's records from packets(): a list of (type's name, clock count, data bytes that count)."""
    out = []
    for q in p[p["type"] == LOG]:
        b = q["iq"].tobytes()
        for k in range(int(q["n"])):
            typ, n = b[16 * k], b[16 * k + 1]
            out.append((RECORD.get(typ, typ), int.from_bytes(b[16 * k + 2:16 * k + 8], "little"), b[16 * k + 8:16 * k + 8 + n]))
    return out


def sweeps(p, n_pkt=None):
    """Whole sweeps from packets(): (sweep numbers, trigger times, samples[sweep, sample, receiver] complex, the packets' flags). A sweep with a packet missing is left out."""
    import numpy as np
    s = p[p["type"] != LOG]
    if n_pkt is None:
        last = s[(s["flags"] >> FLAGS["last"] & 1) == 1]
        n_pkt = int(last["index"][0]) + 1 if len(last) else 0
    if not n_pkt:
        return np.zeros(0, "u4"), np.zeros(0, "u8"), np.zeros((0, 0, 2), complex), np.zeros((0, 0), "u2")
    k = np.flatnonzero(s["index"] == 0)
    k = k[k + n_pkt <= len(s)]
    whole = [i for i in k if (s["index"][i:i + n_pkt] == np.arange(n_pkt)).all() and (s["sweep"][i:i + n_pkt] == s["sweep"][i]).all()]
    x = np.stack([s["iq"][i:i + n_pkt].reshape(-1, 4) for i in whole]).astype(np.float32) if whole else np.zeros((0, n_pkt * WORDS, 4), np.float32)
    f = np.stack([s["flags"][i:i + n_pkt] for i in whole]) if whole else np.zeros((0, n_pkt), "u2")
    return s["sweep"][whole], s["t_trig"][whole], np.stack([x[..., 0] + 1j * x[..., 1], x[..., 2] + 1j * x[..., 3]], -1), f


def sent(flags):
    """Of whole sweeps' flags, (sweep, packet): which went out with nothing wrong. The last packet is not asked, see PLAIN."""
    return (flags[:, :-1] >> FLAGS["sent"] & 1).astype(bool).all(1)


def missing(p):
    """Packets that the network or this computer lost, and packets that the board itself dropped for want of room, of samples and log together."""
    import numpy as np
    lost = dropped = 0
    for log in (False, True):
        s = p[(p["type"] == LOG) == log]
        if len(s) < 2:
            continue
        gap = (np.diff(s["seq"].astype(np.int64)) % (1 << 32)) - 1
        mine = (s["flags"][1:] >> FLAGS["lost_before"] & 1).astype(bool)          # the board says so itself
        lost += int(gap[~mine].sum())
        dropped += int(gap[mine].sum())
    return lost, dropped


class Recorder:
    """Receives the stream on the bus's own socket, which is the address that the board knows."""

    def __init__(self, bus, buffer=64 << 20):
        self.bus, self.s = bus, bus.s
        try:
            self.s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, buffer)
            self.room = self.s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        except (AttributeError, OSError):
            self.room = 0

    def start(self):
        self.bus.write(0x0210, 1)

    def stop(self):
        """Nothing more is sent after this; what is still on its way is read and forgotten."""
        self.s.settimeout(0.02)
        p = b"DSRQ" + struct.pack("<HBB", (self.bus.n + 1) & 0xFFFF, 1, 0) + struct.pack("<BBHI", 1, 0, 0x0210, 0)
        self.bus.n = (self.bus.n + 1) & 0xFFFF
        for _ in range(5):                               # each asks up to 20 times: some 5 s for a board that is gone
            self.s.sendto(p, self.bus.to)
            try:
                while True:
                    self.s.recvfrom(2048)
            except socket.timeout:
                pass
            try:
                if self.bus.read(0x0210) == 0:
                    return
            except Exception:
                pass
        raise RuntimeError("the stream does not stop")

    def take(self, seconds=None, count=None, out=None):
        """So many packets or seconds of them. out: a file to write to, else they come back as bytes. With `seconds` a silence does not end it: the log alone is a packet now and
        then. With `count` alone half a second of silence does."""
        buf = bytearray(SIZE * 1024)                     # 54 ms of the full stream
        view, k, n, parts = memoryview(buf), 0, 0, []
        self.s.settimeout(0.5 if seconds is None else min(0.5, max(seconds, 0.001)))
        end = None if seconds is None else time.monotonic() + seconds
        put = out.write if out else (lambda v: parts.append(bytes(v)))
        while (count is None or n < count) and (end is None or time.monotonic() < end):
            try:
                m = self.s.recv_into(view[k:k + SIZE], SIZE)
            except socket.timeout:
                if end is None:
                    break
                continue
            if m != SIZE:
                continue                                 # an answer to a command
            k += SIZE
            n += 1
            if k == len(buf):
                put(view)
                k = 0
        put(view[:k])
        self.n = n
        return None if out else b"".join(parts)


def main():
    p = packets(open(sys.argv[1], "rb").read())
    s = p[p["type"] != LOG]
    lost, dropped = missing(p)
    print("%d packets, %d of the log; %d lost on the way, %d dropped by the board" % (len(p), len(p) - len(s), lost, dropped))
    if len(s):
        n, t, x, f = sweeps(p)
        print("%d whole sweeps of %d samples, numbers %d to %d; %d packets with a cut sample, %d over the converters' range" %
              (len(n), x.shape[1], n[0] if len(n) else 0, n[-1] if len(n) else 0, (s["flags"] >> 3 & 1).sum(), (s["flags"] >> 4 & 1).sum()))
    for name in RECORD.values():
        k = sum(r[0] == name for r in records(p))
        if k:
            print("%8d records: %s" % (k, name))


if __name__ == "__main__":
    main()
