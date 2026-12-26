"""Records the digitizer's stream to a file, on a computer whose disk may pause.

    python3 -m dronesar_rec.record ADDRESS FILE [--seconds 60] [--room 512]         FILE - : count the packets, keep nothing

One thread receives and does nothing else; a second one writes. Between them stands memory, --room megabytes of it, 20 s of the full stream. A memory card stops now and then to
tidy itself up, and in one thread that pause would be lost packets. The socket needs room too, 4 MB of it: many systems allow 0.2 (9 ms of this stream), which lost some even with
the second thread. More, until the next start:  sudo sysctl -w net.core.rmem_max=67108864  (firmware/README.md).
What is written is pushed out to the card every 32 MB, so a power cut costs the last second or two and what still waits in memory.

Python's standard library only. The board must be sweeping already: this asks for the stream and stops it, and touches nothing else.
"""
import argparse
import os
import queue
import struct
import sys
import threading
import time

from . import stream
from .udpbus import UdpBus

SIZE = stream.SIZE
RATE = SIZE * 21 / 1.1e-3                             # bytes a second of both receivers: 21 packets in each sweep's 1.1 ms


class Tally:
    """Counts packets and the holes between their numbers, as stream.missing() does, but as they come and without numpy."""

    def __init__(self):
        self.n = self.log = self.lost = self.dropped = self.bad = 0
        self.last = {}

    def add(self, block, step=SIZE):
        for magic, typ, flags, seq in (struct.unpack_from("<IHHI", block, k) for k in range(0, len(block), step)):
            if magic != 0x31525344:
                self.bad += 1
                continue
            log = typ == stream.LOG
            self.n += 1
            self.log += log
            if log in self.last:
                gap = (seq - self.last[log] - 1) & 0xFFFFFFFF
                if flags >> stream.FLAGS["lost_before"] & 1:
                    self.dropped += gap                                 # the board says so itself
                else:
                    self.lost += gap
            self.last[log] = seq


class Disk:
    """What Recorder.take() writes to. write() copies and comes back at once; a thread does the rest. When the memory is full the newest block is thrown away and counted:
    receiving goes on, and a hole of known size is better than one of unknown size."""

    def __init__(self, path, room=512 << 20, sync=32 << 20):
        self.f = None if path == "-" else open(path, "wb", buffering=0)
        self.room, self.sync = room, sync
        self.q, self.lock = queue.Queue(), threading.Lock()
        self.taken = self.waiting = self.most = self.written = self.safe = self.refused = 0      # bytes, but for the last: packets. safe: pushed out, a power cut leaves it
        self.slowest = self.busy = 0.0                                  # seconds: the longest single write, all of them
        self.error, self.tally = None, Tally()
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def write(self, block):
        if self.error:
            raise self.error
        n = len(block)
        if not n:
            return
        self.taken += n
        with self.lock:
            full = self.waiting + n > self.room
            if not full:
                self.waiting += n
                self.most = max(self.most, self.waiting)
        if full:                                                        # its packets' first 12 bytes only, so that they are counted in their place
            self.refused += n // SIZE
            self.q.put((b"".join(bytes(block[k:k + 12]) for k in range(0, n, SIZE)), 12))
            return
        self.q.put((bytes(block), SIZE))

    def _put(self, block):
        """To the file, all of it."""
        v = memoryview(block)
        while v:
            v = v[self.f.write(v):]

    def _run(self):
        since = 0
        while True:
            b, step = self.q.get()
            if b is None:
                return
            if not self.error:
                self.tally.add(b, step)
            if step != SIZE:
                continue
            if not self.error:
                if self.f:
                    t = time.monotonic()
                    try:
                        self._put(b)
                        since += len(b)
                        if since >= self.sync:
                            os.fdatasync(self.f.fileno())
                            since, self.safe = 0, self.written + len(b)
                        self.written += len(b)
                    except OSError as e:
                        self.error = e
                    t = time.monotonic() - t
                    self.slowest, self.busy = max(self.slowest, t), self.busy + t
            with self.lock:
                self.waiting -= len(b)

    def close(self):
        """Waits until all is on the disk."""
        self.q.put((None, 0))
        self.th.join()
        if self.f:
            if not self.error:
                try:
                    os.fsync(self.f.fileno())
                except OSError as e:
                    self.error = e
            self.f.close()
        if self.error:
            raise self.error


def record(bus, path, seconds, room=512 << 20, buffer=64 << 20, seen=None):
    """Records and gives back a dictionary of what happened. Ctrl-C ends it early, with what there is by then. seen: called with the Disk at the start, for one who wants to watch."""
    rec = stream.Recorder(bus, buffer)
    d = Disk(path, room)
    if seen:
        seen(d)
    cpu, t = time.process_time(), time.monotonic()
    rec.start()
    try:
        rec.take(seconds=seconds, out=d)
    except KeyboardInterrupt:
        rec.n = d.taken // SIZE                          # the last block, 54 ms at most, is not counted and not written
        print("ended early", flush=True)
    finally:
        cpu, t = time.process_time() - cpu, time.monotonic() - t
        late = time.monotonic()
        try:
            rec.stop()
            gone = False
        except (RuntimeError, OSError):                  # the board or the cable is gone: what came before is kept all the same
            gone = True
        finally:
            d.close()
    y = d.tally
    return dict(seconds=t, received=rec.n, packets=y.n, log=y.log, lost=y.lost, dropped=y.dropped, bad=y.bad, refused=d.refused, written=d.written,
                rate=rec.n * SIZE / t, cpu=cpu / t, most=d.most, slowest=d.slowest, busy=d.busy / t, after=time.monotonic() - late, socket=rec.room, gone=gone)


def tell(r):
    """The dictionary as lines to read."""
    out = ["%d packets in %.1f s, %.2f MB/s; %d lost on the way or in this computer, %d dropped by the board, %d not written because the disk was too slow" %
           (r["received"], r["seconds"], r["rate"] / 1e6, r["lost"], r["dropped"], r["refused"]),
           "%.0f %% of one processor; at most %.1f MB waited in memory" % (100 * r["cpu"], r["most"] / 1e6)]
    if r["written"]:
        out.append("%.0f MB written; the disk was busy %.0f %% of the time, its longest pause %.2f s, and %.1f s more at the end" % (r["written"] / 1e6, 100 * r["busy"], r["slowest"], r["after"]))
    if r["gone"]:
        out.append("the board did not answer at the end: its cable or its power is gone")
    if r["bad"]:
        out.append("%d packets do not begin with DSR1" % r["bad"])
    if 0 < r["socket"] < 8000000:
        out.append("the socket has room for %.1f MB only. More, until the next start of this computer:  sudo sysctl -w net.core.rmem_max=67108864" % (r["socket"] / 1e6))
    return out


def main():
    a = argparse.ArgumentParser(description="records the digitizer's stream")
    a.add_argument("address")
    a.add_argument("file")
    a.add_argument("--seconds", type=float, default=60)
    a.add_argument("--room", type=int, default=512, help="megabytes of memory between the network and the disk")
    a = a.parse_args()
    r = record(UdpBus(a.address), a.file, a.seconds, a.room << 20)
    print("\n".join(tell(r)))
    sys.exit(bool(r["gone"] or r["lost"] or r["dropped"] or r["refused"] or r["bad"]))


if __name__ == "__main__":
    main()
