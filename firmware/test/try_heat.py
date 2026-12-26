"""How warm does this computer get while it records, and with work besides? Once bare and once with a heat sink says what the heat sink is worth.

    python3 firmware/test/try_heat.py FOLDER [--minutes 6] [--busy 3]        busy: processors kept at work besides the recorder; 0: the recorder alone

Prints the temperature, the processor's clock, the fan's speed and the Raspberry Pi's own word on heat and voltage twice a minute. A Raspberry Pi slows itself down before heat harms it. The recording,
1.5 GB a minute, is removed at the end; Ctrl-C ends it early and still tells what was lost. Begin when it has been idle for ten minutes, the same way each time.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
from dronesar_rec import record                                      # noqa: E402
from dronesar_rec.udpbus import UdpBus                               # noqa: E402
from try_recorder import text, warm, weak                            # noqa: E402


def fan():
    """The fan's turns a minute, where there is one that says so."""
    at = sorted(glob.glob("/sys/class/hwmon/hwmon*/fan1_input"))
    return "fan %s" % text(at[0]) if at else "no fan"


def main():
    a = argparse.ArgumentParser(description="how warm does this computer get while it records?")
    a.add_argument("folder")
    a.add_argument("--minutes", type=float, default=6)
    a.add_argument("--busy", type=int, default=3)
    a = a.parse_args()
    if shutil.disk_usage(a.folder).free < record.RATE * 60 * a.minutes * 1.1:
        sys.exit("not enough room there")
    done, disk = threading.Event(), []

    def tell():
        k = 0
        while True:
            mhz = text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "")
            y = disk[0].tally if disk else None
            print("%4.1f min  %s  %s MHz  %s  %s%s" % (k / 2, warm(), int(mhz) // 1000 if mhz.isdigit() else "?", weak(), fan(),
                                                "  %d packets, %d lost, %d not written" % (y.n, y.lost + y.dropped, disk[0].refused) if y else ""), flush=True)
            k += 1
            if done.wait(30):
                return
    folder = tempfile.mkdtemp(prefix="dronesar_heat_", dir=a.folder)
    started = [subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "stand_in.py"), "--port", "0"], stdout=subprocess.PIPE, text=True, start_new_session=True)]
    try:
        port = int(started[0].stdout.readline().split("port ")[1].split(",")[0])
        started += [subprocess.Popen([sys.executable, "-c", "while True: pass"], start_new_session=True) for _ in range(a.busy)]
        threading.Thread(target=tell, daemon=True).start()
        r = record.record(UdpBus("127.0.0.1", port), os.path.join(folder, "heat.dsr"), 60 * a.minutes, seen=disk.append)
        print("at the end: %s, %s" % (warm(), weak()))
        print("\n".join(record.tell(r)))
    finally:
        done.set()
        for p in started:                                            # begun above, by this program
            p.terminate()
            p.wait()
        shutil.rmtree(folder)


if __name__ == "__main__":
    main()
