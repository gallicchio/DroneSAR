"""The head's controller on a real FPGA before there is a head: ECP5-2ADC-2DAC rev A with gateware/build/head_bench_selfclk.bit in it
(CLK OUT cabled to CLK IN, both Pmod sockets empty).

    python3 firmware/test/try_board.py /dev/ttyUSB1          the board; about half a minute. Needs pyserial
    python3 firmware/test/try_board.py /dev/ttyUSB1 lock     the same with head_bench_selfclk_lock.bit: LOCK pulled up
    python3 firmware/test/try_board.py sim [lock]            the same steps against the simulated design first (iverilog; 1 to 2 min)

It loads nothing: the bit file is put into the FPGA by hand (openFPGALoader -c ft2232 FILE.bit, never with -f). What it shows: the design
configures, the clock watcher lets it go and catches a lost clock, the registers and the serial port work, triggers come at their period
by the host's clock, and the amplifier's line stays low without LOCK or, with LOCK, is taken back when no flag comes.
What it cannot: anything on the wires to a head, and two clocks that drift against each other.
"""
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from dronesar_head import ctrl                              # noqa: E402
from dronesar_head.ctrl import Head, HeadError, UartBus     # noqa: E402
from simbus import SimBus                                   # noqa: E402
from dronesar_head import morse                             # noqa: E402
import test_morse                                           # noqa: E402

LOCK = "lock" in sys.argv[2:]
fails = []


class Board(UartBus):
    sim = False

    def raw(self, text):
        self.s.reset_input_buffer()
        self.s.write((text + "\n").encode())
        return self.s.readline().decode(errors="replace").strip()

    def wait(self, seconds):
        time.sleep(seconds)

    def brk(self, seconds):
        """Hold the line to the board low for just so long: a zero sent slowly is a start bit and eight more bits low. (The port's own
        break is timed by this computer: 2 ms asked were 8.6, 2026-12-25.)"""
        self.s.baudrate = round(9 / seconds)
        self.s.write(b"\0")
        self.s.flush()
        time.sleep(1.5 * seconds + 0.02)                     # the last of it may still be in the converter
        self.s.baudrate = 115200
        time.sleep(0.005)

    def close(self):
        self.s.close()


class Sim(SimBus):
    sim = True

    def __init__(self):
        gw = os.path.join(ROOT, "gateware")
        os.makedirs(os.path.join(gw, "build"), exist_ok=True)
        vvp = os.path.join(gw, "build", "selfclk%s.vvp" % ("_lock" if LOCK else ""))
        src = [os.path.join(gw, "test", "tb_selfclk.v"), os.path.join(gw, "bench", "head_bench_selfclk.v")]
        src += [os.path.join(gw, "rtl", f) for f in ("head_spi.v", "head_ctrl.v", "clk_watch.v", "uart_bridge.v", "head_bench_top.v")]
        subprocess.run(["iverilog", "-g2005", "-s", "tb_selfclk", "-o", vvp] + (["-DLOCK_UP"] if LOCK else []) + src, check=True)
        super().__init__(vvp)

    def brk(self, seconds):
        self._line("!brk %d" % round(seconds * 1e9))

    def pins(self):
        a, n = self._line("!pins").split()
        return a, int(n)


def check(what, got, want):
    ok = want(got) if callable(want) else got == want
    print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok else ": got %r" % (got,)), flush=True)
    if not ok:
        fails.append(what)


def resync(bus):
    """After a break the design may hold half a character: one line may be refused, the next may not."""
    first = bus.raw("R 00")
    return first in ("44534331", "?") and bus.raw("R 00") == "44534331"


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    bus = Sim() if sys.argv[1] == "sim" else Board(sys.argv[1])
    h = Head(bus, sleep=bus.wait)
    try:
        print("-- it answers")
        a = bus.raw("R 00")
        if a != "44534331":
            a = bus.raw("R 00")                              # whatever the port held before is gone now
        check("the controller's name comes back", a, "44534331")
        if a != "44534331":
            print("     no use going on. LED 0 blinking: no clock on CLK IN. Dark: another design is loaded")
            return
        h.stop()
        h.clear_faults()
        check("what is no command is refused", [bus.raw("X"), bus.raw("W 0C 7")], ["?", "?"])
        rng = random.Random(1)
        n, bad = (25 if bus.sim else 500), 0
        for _ in range(n):
            want = {ctrl.ATT: rng.getrandbits(7), ctrl.N_SWEEPS: rng.getrandbits(16), ctrl.LOCK_MIN: rng.getrandbits(16)}
            for k, v in want.items():
                bus.write(k, v)
            bad += sum(bus.read(k) != v for k, v in want.items())
        check("%d registers written with random numbers and read back" % (3 * n), bad, 0)
        bus.write(ctrl.LOCK_MIN, 250)
        bus.write(ctrl.N_SWEEPS, 0)

        print("-- the clock taken away and given back")
        for seconds, left, what in ((0.0075, 0x20, "leaves the clock on: the setting is still there"),
                                    (0.015, 0x7F, "stops it: it comes back by itself, as from power-on")):
            seen = []
            for _ in range(1 if bus.sim else 20):
                bus.write(ctrl.ATT, 0x20)
                bus.brk(seconds)
                bus.wait(0.003)
                seen.append((resync(bus), bus.read(ctrl.ATT), bus.read(ctrl.STATUS) & 0x3E))
            check("a line low for %.1f ms %s; %d times" % (seconds * 1e3, what, len(seen)), set(seen), {(True, left, 0)})
        bus.wait(0.002)

        print("-- no synthesizer")
        try:
            h.check_wires()
            got = "it was found"
        except HeadError as e:
            got = str(e)
        check("the driver says so", got, "register 0 reads 00 and 00, not 18: SCK, MOSI, PLL_LE or MISO")
        st = h.status()
        check("LOCK as it is pulled", st["lock"], int(LOCK))
        check("at rest: amplifier off, switch on the load, 31.75 dB", (st["pa_en"], st["tx_sel"], st["att_db"], st["faults"]), (0, 0, 31.75, []))

        print("-- triggers, nothing transmitted")
        h.start(armed=False)
        t0 = time.monotonic()
        n0 = bus.read(ctrl.SWEEPS)
        t1 = time.monotonic()
        bus.wait(0.011 if bus.sim else 10.0)
        t2 = time.monotonic()
        n1 = bus.read(ctrl.SWEEPS)
        t3 = time.monotonic()
        if bus.sim:
            check("ten in 11 ms", n1 - n0, lambda n: n in (10, 11))
        else:
            dt = ((t2 + t3) - (t0 + t1)) / 2
            rate = (n1 - n0) / dt
            print("     %d in %.3f s: %.2f a second" % (n1 - n0, dt, rate))
            check("909.09 a second, to 0.1 %", rate, lambda r: abs(r / 909.0909 - 1) < 1e-3)
        bus.write(ctrl.PERIOD, 60000)
        check("a period written meanwhile is refused, and said", (bus.read(ctrl.PERIOD), h.faults(bus.read(ctrl.FAULT))),
              (55000, [ctrl.FAULTS[4]]))
        h.stop()
        h.clear_faults()
        st = h.status()
        check("none was transmitted, and it stops", (st["transmitted"], st["running"], st["pa_en"], st["faults"]), (0, 0, 0, []))

        bus.write(ctrl.LIMITS, 0)
        check("the limits after a reset are 14 dB, and a write without their key is refused", (h.limits(), h.status()["faults"]), ((14, 14), [ctrl.FAULTS[4]]))
        h.clear_faults()
        h.set_limits(4.75)
        check("this board's own are taken", h.limits(), (4.75, 8.75))

        print("-- transmission asked for, into the load's throw" + (", with LOCK" if LOCK else ", without LOCK"))
        h.start(att_db=20, antennas=("load",), watchdog=8)
        bus.wait(0.0132 if bus.sim else 0.05)
        st = h.status()
        if LOCK:
            check("one sweep began, no flag came, the amplifier was taken back", (st["transmitted"], st["pa_en"], st["att_db"], st["faults"]),
                  (1, 0, 31.75, ["no flag came"]))
        else:
            check("every sweep skipped, the amplifier never on, and the watchdog ends it", (st["transmitted"], st["pa_en"], st["skipped"] >= 8, st["faults"]),
                  (0, 0, True, ["the host went quiet (watchdog)"]))
        if bus.sim:
            check("the amplifier's pin rose %s" % ("once" if LOCK else "never"), bus.pins()[1], int(LOCK))
        h.stop()
        h.clear_faults()
        check("at rest again", {k: h.status()[k] for k in ("pa_en", "tx_sel", "running", "att_db")}, dict(pa_en=0, tx_sel=0, running=0, att_db=31.75))

        print("-- a carrier that stands still" + (", keyed with a call sign" if LOCK else ""))
        if not LOCK:
            bus.write(ctrl.KEY, ctrl.KEY_KEY | 1 << 14 | 1000)
            check("refused without LOCK, the amplifier off", (h.status()["pa_en"], h.status()["faults"]), (0, [ctrl.FAULTS[4]]))
            h.clear_faults()
        else:
            seen, now = [], [0.0]                            # the state of the amplifier's line as the design itself reports it, over and over

            def watched(s):
                end = now[0] + s if bus.sim else time.monotonic() + s
                while True:
                    a = now[0] if bus.sim else time.monotonic()
                    if a >= end:
                        return
                    v = bus.read(ctrl.STATUS)
                    b = a if bus.sim else time.monotonic()
                    seen.append(((a + b) / 2, v >> 2 & 1, v >> 3 & 3, v >> 8 & 127))
                    if bus.sim:
                        bus.wait(20e-6)
                        now[0] += 45e-6                      # and the 25 us that the asking takes at the simulated port's speed
            h.sleep = watched
            watched(1e-3)                                    # silence first: a mark begins with a change
            morse.send(h, "AN" if bus.sim else "DE N0CALL", "H", 14 if not bus.sim else 31, 1.5e-3 if bus.sim else morse.unit(18))
            watched(1e-3)
            h.sleep = bus.wait
            marks = []
            for (t0, on0, _, _), (t1, on1, _, _) in zip(seen, seen[1:]):
                if on1 and not on0:
                    marks.append([(t0 + t1) / 2, None])
                elif on0 and not on1 and marks:
                    marks[-1][1] = (t0 + t1) / 2
            heard, u = test_morse.listen(marks)
            check("read back from the amplifier's line by another decoder: %r, a dot of %.1f ms" % (heard, 1e3 * u), heard, "AN" if bus.sim else "DE N0CALL")
            check("into H and nowhere else, never under the limit; the attenuator walked through %d settings" % len({q for _, on, _, q in seen if on}),
                  ({k for _, on, k, _ in seen if on}, min(q for _, on, _, q in seen if on)), ({1}, 4 * 31 if bus.sim else 4 * 14))
            st = h.status()
            check("and at rest again", (st["pa_en"], st["tx_sel"], st["att_db"], st["faults"]), (0, 0, 31.75, []))
    finally:
        bus.close()
    print("try_board: " + ("all ok" if not fails else "%d FAILED" % len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
