"""Can this computer record the digitizer's stream? For a Raspberry Pi with nothing but its card; needs no FPGA board, no network and nothing installed.

    python3 firmware/test/try_recorder.py FOLDER                      the stand-in runs here too; FOLDER lies on the disk to be tried
    python3 firmware/test/try_recorder.py FOLDER --from ADDRESS       stand_in.py runs on another computer, over a real cable: the network's part as well
    --seconds 60     the long recording: 1.5 GB a minute, looked at afterwards and removed

Three steps: count without a disk; record, and read every byte back from the disk; the same at 1.75 times the pace, what the X-band head would ask (not with --from: its --rate says it).
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import stand_in                                                      # noqa: E402
from dronesar_rec import record, stream                              # noqa: E402
from dronesar_rec.udpbus import UdpBus                               # noqa: E402


def text(path, other="?"):
    try:
        with open(path) as f:
            return f.read().strip("\0\n ")
    except OSError:
        return other


def warm():
    t = text("/sys/class/thermal/thermal_zone0/temp", "")
    return "%.0f C" % (int(t) / 1000) if t.isdigit() else "?"


def look(path):
    """Every byte, from the disk and not from the memory's copy of it: (packets, wrong ones, MB/s read)."""
    n = bad = 0
    t = time.monotonic()
    with open(path, "rb", buffering=0) as f:
        if hasattr(os, "posix_fadvise"):
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        while True:
            b = f.read(stream.SIZE * 4096)
            if not b:
                break
            n, bad = n + len(b) // stream.SIZE, bad + stand_in.wrong(b)
    return n, bad, n * stream.SIZE / 1e6 / (time.monotonic() - t)


def main():
    a = argparse.ArgumentParser(description="can this computer record the digitizer's stream?")
    a.add_argument("folder")
    a.add_argument("--from", dest="address")
    a.add_argument("--port", type=int, default=50100)
    a.add_argument("--seconds", type=float, default=60)
    a = a.parse_args()
    most = text("/proc/sys/net/core/rmem_max", "")
    if most.isdigit() and int(most) < 8000000:
        sys.exit("Linux gives a program %.1f MB for a socket here, too little: it lost packets even on a large computer. First, once after each start of this computer:\n"
                 "    sudo sysctl -w net.core.rmem_max=67108864" % (int(most) / 1e6))
    fast = 0 if a.address else 1.75
    need = record.RATE * a.seconds * max(1, fast) * 1.1
    room = shutil.disk_usage(a.folder).free
    if room < need:
        sys.exit("%.1f GB are free there and %.1f are needed: fewer --seconds" % (room / 1e9, need / 1e9))
    model = text("/proc/device-tree/model", platform.machine())
    print("%s; %s; Python %s; %d processors; %s now" % (model, platform.release(), platform.python_version(), os.cpu_count(), warm()))
    bad = 0

    def step(name, rate, seconds, keep):
        """One recording, told and looked at."""
        nonlocal bad
        other = None
        port = a.port
        if not a.address:
            other = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "stand_in.py"), "--port", "0", "--rate", str(rate)], stdout=subprocess.PIPE, text=True)
            port = int(other.stdout.readline().split("port ")[1].split(",")[0])
        folder = tempfile.mkdtemp(prefix="dronesar_try_", dir=a.folder)
        path = os.path.join(folder, "recording.dsr") if keep else "-"
        try:
            print(name, flush=True)
            r = record.record(UdpBus(a.address or "127.0.0.1", port), path, seconds)
            lines = record.tell(r)
            wrong = r["lost"] or r["dropped"] or r["refused"] or r["bad"] or r["received"] < 0.97 * rate * seconds * 21 / 1.1e-3 * (not a.address)
            if keep:
                n, w, v = look(path)
                lines.append("read back at %.0f MB/s: %d packets, %d of them wrong" % (v, n, w))
                wrong = wrong or w or n != r["packets"] - r["refused"]
            print("    " + "\n    ".join(lines) + "\n    %s   %s" % (warm(), "NOT GOOD ENOUGH" if wrong else "ok"), flush=True)
            bad += bool(wrong)
        finally:
            shutil.rmtree(folder)                                    # made above, by this program
            if other:
                other.terminate()
                other.wait()

    step("counted only, 10 s", 1.0, 10, False)
    step("recorded, %.0f s" % a.seconds, 1.0, a.seconds, True)
    if fast:
        step("recorded at %.2f times the pace, %.0f s" % (fast, a.seconds), fast, a.seconds, True)
    print("this computer as recorder: %s" % ("NOT GOOD ENOUGH, see above" if bad else "all ok"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
