"""The recorder (dronesar_rec/record.py) against the stand-in, on this computer: nothing lost, holes counted, and disks that pause, are too slow, or are full. 20 s.

    python3 firmware/test/test_record.py            the standard library only
"""
import concurrent.futures
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import stand_in                                                      # noqa: E402
from dronesar_rec import record, stream                              # noqa: E402
from dronesar_rec.udpbus import UdpBus                               # noqa: E402

ROOM = 4 << 20                                                       # for the socket: 0.1 s of the stream, so that a pause of a second cannot hide in it


class Bad(Exception):
    pass


def need(ok, what):
    if not ok:
        raise Bad(what)


class Playing:
    """A stand-in in a thread of its own."""

    def __init__(self, rate=1.0, **k):
        self.s, self.end = stand_in.StandIn(0, "127.0.0.1", **k), False
        self.th = threading.Thread(target=self.s.run, args=(rate, lambda: self.end), daemon=True)

    def __enter__(self):
        self.th.start()
        return self.s

    def __exit__(self, *_):
        self.end = True
        self.th.join()


class Paused(record.Disk):
    """A disk that stands still once, for so long."""
    pause = 1.5

    def _put(self, block):
        if self.pause and self.written > 10e6:
            time.sleep(self.pause)
            self.pause = 0
        super()._put(block)


class Slow(record.Disk):
    """A card of 10 MB/s."""

    def _put(self, block):
        time.sleep(len(block) / 10e6)
        super()._put(block)


def run(folder, name, seconds=3.0, room=512 << 20, disk=record.Disk, **k):
    keep, path = record.Disk, os.path.join(folder, name)
    with Playing(**k) as s:
        bus = UdpBus("127.0.0.1", s.port)
        rec, d = stream.Recorder(bus, ROOM), disk(path, room)
        rec.start()
        rec.take(seconds=seconds, out=d)
        rec.stop()
        d.close()
    assert keep is record.Disk
    return s, rec, d, open(path, "rb").read()


def plain(folder):
    s, rec, d, raw = run(folder, "plain")
    y = d.tally
    need(y.n == rec.n > 50000 and len(raw) == rec.n * stream.SIZE == d.written, "%d received, %d counted, %d bytes in the file" % (rec.n, y.n, len(raw)))
    need(y.lost == y.dropped == y.bad == d.refused == 0, "lost %d, dropped %d, bad %d, refused %d" % (y.lost, y.dropped, y.bad, d.refused))
    need(y.log >= 2, "%d packets of the log" % y.log)
    need(stand_in.wrong(raw) == 0, "%d packets are not the pattern" % stand_in.wrong(raw))
    b = bytearray(raw[:13440])
    b[5000] ^= 4
    need(stand_in.wrong(bytes(b)) == 1, "one turned bit is not seen")
    return "%d packets, each byte right" % y.n


def holes(folder):
    s, rec, d, raw = run(folder, "holes", lose=997, drop=1409)
    y = d.tally
    n = (rec.n - y.log + y.lost + y.dropped)                         # numbers from the first to the last that came
    a, b = sum(k % 997 == 996 and k % 1409 != 1408 for k in range(n)), sum(k % 1409 == 1408 for k in range(n))
    need(abs(y.lost - a) <= 2 and abs(y.dropped - b) <= 2 and a > 40 and b > 30, "lost %d of %d, dropped %d of %d" % (y.lost, a, y.dropped, b))
    return "%d lost and %d dropped, as many as were left out" % (y.lost, y.dropped)


def pause(folder):
    s, rec, d, raw = run(folder, "pause", disk=Paused)
    need(d.tally.lost == 0 and d.refused == 0 and stand_in.wrong(raw) == 0 and len(raw) == rec.n * stream.SIZE, "lost %d, refused %d" % (d.tally.lost, d.refused))
    need(d.most > 30e6 and d.slowest > 1.4, "it did not pause: %d MB waited" % (d.most / 1e6))
    return "the disk stood still for %.1f s, %.0f MB waited, nothing lost" % (d.slowest, d.most / 1e6)


def one_thread(folder):
    """The planted fault: the same pause in the thread that receives must lose packets, or the test above shows nothing."""
    class Direct:
        n, y = 0, record.Tally()

        def write(self, block):
            if self.n >= 0 and self.n > 10e6:
                time.sleep(1.5)
                self.n = -1 << 40
            self.n += len(block)
            self.y.add(block)
    with Playing() as s:
        rec, d = stream.Recorder(UdpBus("127.0.0.1", s.port), ROOM), Direct()
        rec.start()
        rec.take(seconds=3.0, out=d)
        rec.stop()
    need(d.y.lost > 5000, "only %d lost" % d.y.lost)
    return "without the second thread the same pause loses %d packets" % d.y.lost


def slow(folder):
    s, rec, d, raw = run(folder, "slow", disk=Slow, room=20 << 20)
    y = d.tally
    need(y.lost == 0 and d.refused > 5000, "lost %d, refused %d" % (y.lost, d.refused))
    need(y.n == rec.n and len(raw) == (rec.n - d.refused) * stream.SIZE and stand_in.wrong(raw) == 0, "%d received, %d refused, %d in the file" % (rec.n, d.refused, len(raw) // stream.SIZE))
    need(d.most <= 20 << 20, "%d bytes waited" % d.most)
    return "a disk of 10 MB/s: %d packets not written, all counted; the rest right" % d.refused


def full(folder):
    if not os.path.exists("/dev/full"):
        return "not tried: no /dev/full here"
    with Playing() as s:
        try:
            record.record(UdpBus("127.0.0.1", s.port), "/dev/full", 1.0, buffer=ROOM)
        except OSError as e:
            need(e.errno == 28, e)
            need(s.to is None, "the stream was not stopped")
            return "a full disk ends it with the reason, and the stream is stopped"
    raise Bad("a full disk was not noticed")


def whole(folder):
    """record.record() and what it tells."""
    with Playing() as s:
        r = record.record(UdpBus("127.0.0.1", s.port), os.path.join(folder, "whole"), 2.0, buffer=ROOM)
        c = record.record(UdpBus("127.0.0.1", s.port), "-", 1.0, buffer=ROOM)
    need(r["packets"] == r["received"] == r["written"] // stream.SIZE and r["lost"] == 0 and 24e6 < r["rate"] < 27e6, r)
    need(c["lost"] == 0 and c["written"] == 0 and c["packets"] > 15000, c)
    need(len(record.tell(r)) >= 3, record.tell(r))
    return "%.1f MB/s, %.0f %% of a processor" % (r["rate"] / 1e6, 100 * r["cpu"])


def cut(folder):
    """try_power_cut.py's look() on a recording that ended as a power cut may end it: a torn packet, or empty blocks behind the good ones."""
    import try_power_cut
    s, rec, d, raw = run(folder, "cut.dsr", seconds=2.0)
    path, n = os.path.join(folder, "cut.dsr"), rec.n
    need(try_power_cut.look(path) == (n, n, 0), "whole: %s of %d" % (try_power_cut.look(path), n))
    need(0 < d.safe <= d.written and d.safe % stream.SIZE == 0, "%d safe of %d" % (d.safe, d.written))
    k = 20000 * stream.SIZE
    for tail, want in ((raw[k:k + 700], (20000, 20000, 700)), (bytes(3 * stream.SIZE), (20000, 20003, 0)), (raw[k + stream.SIZE:k + 9 * stream.SIZE], (20000, 20008, 0)),
                       (raw[k:k + 100] + bytes(stream.SIZE - 100), (20000, 20001, 0))):
        with open(path, "wb") as f:
            f.write(raw[:k] + tail)
        got = try_power_cut.look(path)
        need(got == want or raw[k + 4] == stream.LOG, "%s, not %s" % (got, want))
    return "torn, empty and missing packets are found"


def gone(folder):
    """The board vanishes in mid-recording while the disk stands still: all that came is on the disk, and it does not take a minute to say so."""
    path, keep = os.path.join(folder, "gone"), record.Disk
    record.Disk = Paused
    try:
        with Playing() as s:
            threading.Timer(1.0, lambda: setattr(s, "answer", lambda p, who: None)).start()
            threading.Timer(1.0, lambda: setattr(s, "one_sweep", lambda: None)).start()
            t = time.monotonic()
            r = record.record(UdpBus("127.0.0.1", s.port), path, 1.5, buffer=ROOM)
            t = time.monotonic() - t
    finally:
        record.Disk = keep
    raw = open(path, "rb").read()
    need(r["gone"] and any("did not answer" in x for x in record.tell(r)), "it was not noticed")
    need(len(raw) == r["received"] * stream.SIZE > 15e6 and stand_in.wrong(raw) == 0, "%d received, %d in the file" % (r["received"], len(raw) // stream.SIZE))
    need(t < 12, "it took %.0f s" % t)
    return "the board vanishes: all %d packets kept, said after %.0f s" % (r["received"], t)


PARTS = [plain, holes, pause, one_thread, slow, full, whole, cut, gone]


def one(k):
    with tempfile.TemporaryDirectory(prefix="dronesar_rec_") as folder:
        try:
            return PARTS[k].__name__, PARTS[k](folder), True
        except Exception as e:
            return PARTS[k].__name__, "%s: %s" % (type(e).__name__, e), False


def main():
    bad = 0
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        for name, what, ok in pool.map(one, range(len(PARTS))):
            print("%-5s %-11s %s" % ("ok" if ok else "FAIL", name, what), flush=True)
            bad += not ok
    print("the recorder: %s" % ("FAIL" if bad else "all ok"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
