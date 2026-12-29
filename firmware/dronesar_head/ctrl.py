"""The host's side of gateware/rtl/head_ctrl.v: its registers by name, and the few things a bring-up or a flight does with them.

    from dronesar_head.ctrl import Head, UartBus
    h = Head(UartBus("/dev/ttyUSB0"))
    h.check_wires()                 # the synthesizer answers 0x18 from register 0
    h.program()                     # the sweep's registers, written and read back
    h.set_limits(least_db=4.75)     # what step 7 of docs/BRINGUP.md found on this board; without it the core stops at 14 dB
    h.start(att_db=8, antennas=("load",), sweeps=1)

A bus is anything with write(address, value) and read(address). UartBus speaks to uart_bridge.v; the tests give Head the simulated
core in its place. UartBus and the registers have met a real FPGA (2026-12-25, firmware/test/try_board.py);
nothing here has met a head.
"""
import time

from . import lmx2491

ID, CTRL, PERIOD, ATT, T_ON, LOCK_MIN, N_SWEEPS, WDOG = 0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C
STATUS, FAULT, SWEEPS, PA_SWEEPS, SKIPPED, T_RISE, T_FALL, SPI_TX, SPI_RX, FLAG_BY = 0x20, 0x24, 0x28, 0x2C, 0x30, 0x34, 0x38, 0x3C, 0x40, 0x44
T_JITTER, WIRE_ERRS, LIMITS, KEY = 0x48, 0x4C, 0x50, 0x54
LIMITS_KEY = 0x4C4D0000                                 # without it the core takes no limits: a stray word must not raise the power
KEY_KEY = 0x4B450000                                    # nor may one switch a carrier on
KEY_UNIT = 1024 / 50e6                                  # the carrier's time is counted in these, 14 bits of them: 335 ms at most
ANTENNA = {"load": 0, "H": 1, "V": 2, "spare": 3}        # TX_SEL1, TX_SEL0 (docs/HEAD_INTERFACE.md)
FAULTS = ["LOCK fell during a sweep", "no flag came", "the flag rose before the attenuator was set, or under a standing carrier", "the host went quiet (watchdog)",
          "a setting was refused (written while sweeps ran, the limits without their key, or a carrier that may not be)", "a serial word was refused"]
CLOCK = 50e6


class HeadError(Exception):
    pass


class UartBus:
    """uart_bridge.v on a serial port: 'W aa dddddddd' answered by 'K', 'R aa' by eight hex digits."""

    def __init__(self, port, baud=115200, timeout=1.0):
        import serial                                    # pyserial; only this class needs it
        self.s = serial.Serial(port, baud, timeout=timeout)

    def _ask(self, line):
        self.s.reset_input_buffer()
        self.s.write((line + "\n").encode())
        a = self.s.readline().decode().strip()
        if not a or a == "?":
            raise HeadError("no answer to %r" % line if not a else "refused: %r" % line)
        return a

    def write(self, addr, value):
        if self._ask("W %02X %08X" % (addr, value)) != "K":
            raise HeadError("write of %02X not acknowledged" % addr)

    def read(self, addr):
        return int(self._ask("R %02X" % addr), 16)


class Head:
    def __init__(self, bus, sleep=time.sleep):
        self.bus, self.sleep = bus, sleep
        self.phase = None                                # which of the two samples of MISO is the right one: "lo", "hi"
        self.lsb_first = False                           # the order in which a register is read back

    # ------------------------------------------------------------ the synthesizer, word by word
    def spi(self, word):
        """One 24-bit word to the synthesizer; returns MISO's last eight bits as sampled in SCK's low half and in its high half."""
        self.bus.write(SPI_TX, word)
        for _ in range(50):
            v = self.bus.read(SPI_RX)
            if v & (1 << 17):
                return v & 0xFF, (v >> 8) & 0xFF
            self.sleep(0.001)
        f = self.bus.read(FAULT)
        raise HeadError("the serial word did not finish" + ("; it was refused: stop the sweeps first" if f & 32 else ""))

    def pll_write(self, reg, value):
        self.spi(lmx2491.write_word(reg, value))

    def pll_read(self, reg):
        lo, hi = self.spi(lmx2491.read_word(reg))
        if self.phase is None:
            raise HeadError("check_wires() first: it finds which sample of MISO to believe")
        v = lo if self.phase == "lo" else hi
        return int("{:08b}".format(v)[::-1], 2) if self.lsb_first else v

    def check_wires(self):
        """Wake the synthesizer, make MUXout its read-back pin, and read register 0, which is always 0x18. The data sheet does not
        say on which clock edge the answer changes, so both samples are looked at and the one that reads right is kept."""
        if self.bus.read(ID) != 0x44534331:
            raise HeadError("no head_ctrl answers: ID is %08X" % self.bus.read(ID))
        self.stop()
        self.pll_write(2, 0x04)                          # all registers to their reset values
        self.pll_write(2, 0x01)                          # awake, whatever CE says
        self.pll_write(39, 0x3A)                         # MUXout: read-back, push-pull
        lo, hi = self.spi(lmx2491.read_word(0))
        if lo == 0x18:
            self.phase = "lo"
        elif hi == 0x18:
            self.phase = "hi"
        else:
            raise HeadError("register 0 reads %02X and %02X, not 18: SCK, MOSI, PLL_LE or MISO" % (lo, hi))
        # 0x18 reads the same from either end, and the data sheet does not say which bit comes first: register 39 tells
        self.lsb_first = False
        v = self.pll_read(39)
        if v == 0x5C:
            self.lsb_first = True
        elif v != 0x3A:
            raise HeadError("register 39 reads %02X, not the 3A just written" % v)
        return self.phase

    def tune(self, hz):
        """One frequency and no sweep: the first pass of program() alone, RAMP_EN left clear (docs/BRINGUP.md, step 4).
        Returns the frequency the registers give, which is within 6 Hz of what was asked."""
        s = lmx2491.Sweep()
        x = hz / s.f_pd
        s.n = int(x)
        s.start = round((x - s.n) * lmx2491.DEN) % lmx2491.DEN
        if self.phase is None:
            self.check_wires()
        self.stop()
        for reg, value in lmx2491.program(s)[:-2]:
            self.pll_write(reg, value)
        return s.start_hz()

    # ------------------------------------------------------------ the sweep
    def program(self, sweep=None, period_us=1100.0, verify=True):
        """Write the sweep's registers and the period, and read every register back. Returns the Sweep that was written."""
        sweep = sweep or lmx2491.Sweep()
        period = round(period_us * 1e-6 * CLOCK)
        if abs(period - period_us * 1e-6 * CLOCK) > 1e-6:
            raise HeadError("the period must be a whole number of 20 ns")
        cycles = round(period * sweep.f_pd / CLOCK)
        list(lmx2491.run(lmx2491.registers(sweep), cycles))          # raises if the sweep does not fit the period
        if self.phase is None:
            self.check_wires()
        self.stop()
        words = lmx2491.program(sweep)
        for reg, value in words:
            self.pll_write(reg, value)
        if verify:
            bad = [(reg, value, got) for reg, value in sorted(dict(words[2:]).items()) for got in [self.pll_read(reg)]
                   if (got ^ value) & (0x3F if reg in (30, 31) else 0xFF)]          # bit 6 of R30 and R31 is a flag the part sets
            if bad:
                raise HeadError("read back differs: " + ", ".join("R%d wrote %02X read %02X" % b for b in bad[:8]))
        self.bus.write(PERIOD, period)
        self.sweep, self.period = sweep, period
        return sweep

    def set_limits(self, least_db, load_db=None):
        """This board's own limits, as its bring-up found them (docs/BRINGUP.md, step 7). least_db: the attenuation at which it sends
        250 mW, the least that the core will ever use; load_db: the least on the dummy load for more than single sweeps, 4 dB above it
        if not given. Until this is called, and after every reset, both are 14 dB: one setting gives 15 to 30 dBm from board to board.
        Not while sweeps run."""
        load_db = min(least_db + 4, 31.75) if load_db is None else load_db
        q = [round(v * 4) for v in (least_db, load_db)]
        if not all(0 <= k <= 127 and abs(k - v * 4) < 1e-9 for k, v in zip(q, (least_db, load_db))) or q[1] < q[0]:
            raise HeadError("limits are steps of 0.25 dB from 0 to 31.75, the load's not under the other")
        self.bus.write(LIMITS, LIMITS_KEY | q[1] << 8 | q[0])
        if self.bus.read(LIMITS) != (q[1] << 8 | q[0]):
            raise HeadError("the core did not take the limits: stop the sweeps first")

    def limits(self):
        """(least attenuation, least on the dummy load), dB, as the core has them now."""
        v = self.bus.read(LIMITS)
        return (v & 127) / 4, (v >> 8 & 127) / 4

    def start(self, att_db=31.75, antennas=("load",), sweeps=0, cal=False, armed=True, watchdog=2048):
        """Sweeps begin. One antenna, or two in turn; `sweeps` transmitted and then the amplifier stays off (0: until stop());
        armed=False: triggers only, nothing transmitted. The core uses its limit if less is asked (set_limits)."""
        q = round(att_db * 4)
        if not 0 <= q <= 127 or abs(q - att_db * 4) > 1e-9:
            raise HeadError("the attenuator has steps of 0.25 dB from 0 to 31.75")
        a = [ANTENNA[x] for x in antennas]
        if len(a) not in (1, 2):
            raise HeadError("one antenna, or two in turn")
        if cal and a != [0]:
            raise HeadError("the calibration path is behind the load's throw")
        if armed and 3 in a:
            raise HeadError("the spare throw ends in a sixteenth of a watt: nothing is transmitted into it (armed=False moves the switch there)")
        f = self.bus.read(FAULT)
        if f:
            raise HeadError("faults stand: %s. clear_faults() once they are understood" % self.faults(f))
        self.bus.write(ATT, q)
        self.bus.write(N_SWEEPS, sweeps)
        self.bus.write(WDOG, watchdog)
        self.watchdog = watchdog
        self.ctrl = 1 | (2 if armed else 0) | (4 if cal else 0) | (8 if len(a) == 2 else 0) | (a[0] << 4) | (a[-1] << 6)
        self.bus.write(CTRL, self.ctrl)

    def kick(self):
        """The host is still here: without this every `watchdog` sweeps the amplifier stays off. It arms nothing: a burst
        that has ended stays ended."""
        self.bus.write(WDOG, self.watchdog)

    # ------------------------------------------------------------ a carrier that stands still
    def wait_for_lock(self, seconds=0.1):
        for _ in range(100):
            if self.bus.read(STATUS) & (1 << 20):            # LOCK, and long enough
                return
            self.sleep(seconds / 100)
        raise HeadError("the synthesizer does not lock")

    def carrier(self, antenna="load", seconds=0.1, att_db=31.75):
        """The amplifier on, the oscillator standing where tune() left it, for so long; returns when it is off again. For a bench (docs/BRINGUP.md, steps 7 and 8) and for
        a call sign (morse.py). The core walks the attenuator there and back a quarter decibel at a time, and ends the carrier by itself: a longer one than 335 ms is asked for again
        and again, so that it goes out if this program does."""
        q = round(att_db * 4)
        if not 0 <= q <= 127 or abs(q - att_db * 4) > 1e-9:
            raise HeadError("the attenuator has steps of 0.25 dB from 0 to 31.75")
        if ANTENNA[antenna] == 3:
            raise HeadError("the spare throw ends in a sixteenth of a watt: nothing is transmitted into it")
        f = self.bus.read(FAULT)
        if f:
            raise HeadError("faults stand: %s. clear_faults() once they are understood" % self.faults(f))
        self.bus.write(ATT, q)
        left, longest, renew = seconds, 0x3FFF * KEY_UNIT, 0.15
        while True:
            now = min(left, longest)
            self.bus.write(KEY, KEY_KEY | ANTENNA[antenna] << 14 | max(1, round(now / KEY_UNIT)))
            part = left if left <= longest else renew        # asked for again while more than half of it is left
            self.sleep(part / 2)
            v, f = self.bus.read(STATUS), self.bus.read(FAULT)
            if f or not v & 4 or (v >> 3) & 3 != ANTENNA[antenna]:
                raise HeadError("the carrier is not on: %s" % (", ".join(self.faults(f)) or "no fault is named; are sweeps running, or is LOCK low?"))
            self.sleep(part / 2)
            left -= part
            if left <= 0:
                break
        for _ in range(200):                                 # the attenuator's way home: up to 5 ms
            if not self.bus.read(KEY) & (1 << 15):
                return
            self.sleep(0.0002)
        raise HeadError("the carrier did not end")

    def stop(self):
        """No more sweeps; the one that is being transmitted is finished properly. Returns when the core has come to rest."""
        self.bus.write(CTRL, 0)
        self.ctrl = 0
        for _ in range(200):
            v = self.bus.read(STATUS)
            if not v & (1 << 5) and (v >> 16) & 15 == 2:         # no triggers, and nothing of its own left to do
                return
            self.sleep(0.001)
        raise HeadError("the core did not come to rest")

    # ------------------------------------------------------------ what it says
    def status(self):
        v = self.bus.read(STATUS)
        return dict(lock=v & 1, flag=(v >> 1) & 1, pa_en=(v >> 2) & 1, tx_sel=(v >> 3) & 3, running=(v >> 5) & 1,
                    att_db=((v >> 8) & 127) / 4 if v & 128 else None, state=(v >> 16) & 15, lock_long_enough=(v >> 20) & 1,
                    sweeps=self.bus.read(SWEEPS), transmitted=self.bus.read(PA_SWEEPS), skipped=self.bus.read(SKIPPED),
                    flag_rise_us=self.bus.read(T_RISE) / 50.0, flag_fall_us=self.bus.read(T_FALL) / 50.0,
                    trigger_jitter=self.bus.read(T_JITTER), wire_errors=self.bus.read(WIRE_ERRS),
                    faults=self.faults(self.bus.read(FAULT)))

    @staticmethod
    def faults(f):
        return [FAULTS[k] for k in range(6) if f & (1 << k)]

    def clear_faults(self):
        self.bus.write(FAULT, 0x3F)
