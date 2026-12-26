"""What is left of a recording when the power goes? Somebody pulls the Raspberry Pi's plug.

    python3 firmware/test/try_power_cut.py record FOLDER       records to FOLDER/cut.dsr and prints ten times a second how much is safe; pull the plug after half a minute or more
    python3 firmware/test/try_power_cut.py look FOLDER         after the next start: what is in the file. The last line that `record` printed says what should be; --remove: and the file goes

Watch `record` over ssh, so that its last line stays on the other computer's screen. A power cut can hurt whatever else was being written to the card, too: only on a card that may be
written anew.
"""
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import stand_in                                                      # noqa: E402
from dronesar_rec import record, stream                              # noqa: E402
from dronesar_rec.udpbus import UdpBus                               # noqa: E402


def recording(path, seconds=300.0):
    other = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "stand_in.py"), "--port", "0"], stdout=subprocess.PIPE, text=True, start_new_session=True)
    port = int(other.stdout.readline().split("port ")[1].split(",")[0])
    rec, d = stream.Recorder(UdpBus("127.0.0.1", port)), record.Disk(path)
    os.sync()                                                        # the file's name too
    done = threading.Event()

    def tell():
        t = time.monotonic()
        while not done.wait(0.1):
            print("%6.1f s: %8d packets came, %8d are safe on the card" % (time.monotonic() - t, d.tally.n, d.safe // stream.SIZE), flush=True)
    th = threading.Thread(target=tell, daemon=True)
    try:
        rec.start()
        th.start()
        rec.take(seconds=seconds, out=d)
        rec.stop()
    finally:
        done.set()
        other.terminate()
        other.wait()
    d.close()


def look(path):
    """(whole packets that are right and without a hole from the first on, all that the file has room for, bytes behind the last whole packet)."""
    size, good, last = os.path.getsize(path), 0, None
    with open(path, "rb") as f:
        while True:
            b = f.read(stream.SIZE)
            if len(b) < stream.SIZE or b[:4] != b"DSR1" or stand_in.wrong(b):
                break
            if b[4] != stream.LOG:
                n = int.from_bytes(b[8:12], "little")
                if last is not None and n != last + 1:
                    break
                last = n
            good += 1
    return good, size // stream.SIZE, size % stream.SIZE


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("record", "look"):
        sys.exit(__doc__)
    path = os.path.join(sys.argv[2], "cut.dsr")
    if sys.argv[1] == "record":
        if os.path.exists(path):
            sys.exit("%s is there already: look at it first" % path)
        recording(path)
        print("nobody pulled the plug")
        return
    good, room, rest = look(path)
    print("%d packets are right, one after the other from the first on: %.1f s of the stream, %.1f MB" % (good, good * stream.SIZE / record.RATE, good * stream.SIZE / 1e6))
    print("the file has room for %d: %d behind them are spoilt, and %d odd bytes at its end" % (room, room - good, rest))
    if "--remove" in sys.argv:
        os.remove(path)


if __name__ == "__main__":
    main()
