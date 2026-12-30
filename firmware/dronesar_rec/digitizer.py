"""The digitizer from the host's side: what is switched on in which order, and what the board says of itself (gateware/rtl/house.v's page 3).

    python3 -m dronesar_rec.digitizer 10.0.0.2          asks the board how it is: rails, current, temperature, clocks. Switches nothing

    d = Digitizer(UdpBus("10.0.0.2"))
    d.check_rails(); d.head(True); d.converters(); d.drivers(True)          then dronesar_head.ctrl.Head(d.bus) for the sweeps
"""
import sys
import time

from .udpbus import UdpBus

ID, POWER, STATE, TEMP, I2C, I2C_DATA, ADC, MDIO = (0x0300 + 4 * k for k in range(8))
HEAD, DRIVERS, BENCH = 1, 2, 4
MON, HEAD_BUS = 0, 1

# Lattice FPGA-TN-02210 (as TN1266, November 2015), the thermometer's codes in degrees C. The note gives no accuracy
DTR = [-58, -56, -54, -52, -45, -44, -43, -42, -41, -40, -39, -38, -37, -36, -30, -20, -10, -4, 0, 4, 10, 21, 22, 23, 24, 25, 26, 27, 28, 29, 40, 50, 60, 70, 76, 80, 81, 82, 83, 84, 85, 86, 87, 88,
       89, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 116, 120, 124, 128, 132]

# where each rail is measured: chip, input, how often it is divided (100 k over 49.9 k), what it should be and by how much it may differ (digitizer/gen/circuit.py)
THIRD = 149.9 / 49.9
RAILS = {"6V": (0x48, 0, THIRD, 6.1, 0.05), "6V head": (0x48, 1, THIRD, None, None), "3.3V": (0x48, 2, THIRD, 3.3, 0.05), "1.1V": (0x48, 3, 1, 1.1, 0.05),
         "1.8V analog": (0x49, 0, 1, 1.8, 0.05), "1.8V digital": (0x49, 1, 1, 1.8, 0.05), "2.5V": (0x49, 2, 1, 2.5, 0.05), "head limit pin": (0x49, 3, 1, None, None)}
SHUNT = 0.010


# The sample that the core sees with the trigger was taken so many clocks before it: nine in the converter, the rest on the way in. START lets that many go by, and sample 0 is the trigger's
# own moment (firmware/test/test_digi.py; simulated, with the converter's delays of 1.8 to 4.5 ns)
LATENCY = 13


class DigitizerError(Exception):
    pass


class Digitizer:
    def __init__(self, bus, sleep=time.sleep):
        self.bus, self.sleep = bus, sleep
        if bus.read(ID) != 0x44534831:
            raise DigitizerError("this is not a digitizer's housekeeping")

    # ---- the small buses
    def _wait(self, reg, what):
        for _ in range(400):
            v = self.bus.read(reg)
            if not v >> 31:
                return v
            self.sleep(100e-6)
        raise DigitizerError(what + " does not finish")

    def i2c_read(self, dev, reg, bus=MON):
        self._wait(I2C, "the I2C port")
        self.bus.write(I2C, bus << 16 | 1 << 15 | dev << 8 | reg)
        v = self._wait(I2C, "the I2C port")
        if v >> 30 & 1:
            raise DigitizerError("no chip answers at %02X" % dev)
        return v & 0xFFFF

    def i2c_write(self, dev, reg, value, bus=MON):
        self._wait(I2C, "the I2C port")
        self.bus.many([("w", I2C_DATA, value), ("w", I2C, bus << 16 | dev << 8 | reg)])
        if self._wait(I2C, "the I2C port") >> 30 & 1:
            raise DigitizerError("no chip answers at %02X" % dev)

    def adc_write(self, which, reg, value):
        """which: 1, 2, or 3 for both."""
        self._wait(ADC, "the converters' port")
        self.bus.write(ADC, which << 22 | reg << 8 | value)

    def adc_read(self, which, reg):
        self._wait(ADC, "the converters' port")
        self.bus.write(ADC, which << 22 | 1 << 21 | reg << 8)
        return self._wait(ADC, "the converters' port") & 0xFF

    def mdio_read(self, phy, reg):
        self._wait(MDIO, "MDIO")
        self.bus.write(MDIO, 1 << 26 | phy << 21 | reg << 16)
        return self._wait(MDIO, "MDIO") & 0xFFFF

    def mdio_write(self, phy, reg, value):
        self._wait(MDIO, "MDIO")
        self.bus.write(MDIO, phy << 21 | reg << 16 | value)

    # ---- what the board says of itself
    def rail(self, name):
        dev, ain, times, _, _ = RAILS[name]
        self.i2c_write(dev, 1, 0x8000 | (4 + ain) << 12 | 1 << 9 | 1 << 8 | 7 << 5 | 3)          # one conversion, this input against ground, 4.096 V, 860 a second
        for _ in range(100):
            if self.i2c_read(dev, 1) >> 15:
                v = self.i2c_read(dev, 0)
                return (v - 65536 if v > 32767 else v) * 4.096 / 32768 * times
            self.sleep(300e-6)
        raise DigitizerError("the monitor at %02X does not finish" % dev)

    def rails(self):
        return {n: self.rail(n) for n in RAILS}

    def battery(self):
        """Volts and amperes at the battery's plug (INA237, its sheet 7.6.1: register 5 in steps of 3.125 mV, register 4 of 5 uV; it converts from the start by itself)."""
        i = self.i2c_read(0x40, 4)
        return self.i2c_read(0x40, 5) * 3.125e-3, (i - 65536 if i > 32767 else i) * 5e-6 / SHUNT

    def temperature(self):
        """The FPGA's thermometer now, and the highest since the faults were last cleared."""
        v = self.bus.read(TEMP)
        return DTR[v & 63], DTR[v >> 8 & 63]

    def state(self):
        v = self.bus.read(STATE)
        n = ("supply", "lines", "fault_now", "fault", "hot", "ethernet", "own_address", "switching", "adc1", "adc2")
        return {k: bool(v >> i & 1) for i, k in enumerate(n)}

    def check_rails(self):
        v = self.rails()
        bad = ["%s is %.3f V" % (n, v[n]) for n, (_, _, _, want, tol) in RAILS.items() if want and abs(v[n] / want - 1) > tol]
        if bad:
            raise DigitizerError("; ".join(bad))
        return v

    # ---- switching
    def _power(self, on, off):
        v = self.bus.read(POWER)
        self.bus.write(POWER, (v | on) & ~off)

    def _alive(self, yes=True):
        for _ in range(400):
            if (self.bus.read(0x0238) & 1) == yes:
                return
            self.sleep(1e-3)
        raise DigitizerError("the 50 MHz does not come" if yes else "the 50 MHz does not stop")

    def head(self, on):
        """The head's supply; back when its clock is good and its lines are open. After a fault: clear() first."""
        if on:
            if self.bus.read(POWER) & BENCH:
                self.bench(False)
            self._power(HEAD, 0)
            for _ in range(400):
                s = self.state()
                if s["fault"] or s["hot"]:
                    raise DigitizerError("the head's supply was taken away again: " + ("a fault at its switch" if s["fault"] else "the FPGA is too hot"))
                if s["lines"]:
                    break
                self.sleep(1e-3)
            else:
                raise DigitizerError("the head's lines do not open")
            self._alive()
        else:
            self._power(0, HEAD)
            for _ in range(400):
                if not self.state()["supply"]:
                    break
                self.sleep(1e-3)

    def bench(self, on):
        """The board's own 50 MHz in place of the head's, to try the converters without a head. It is made from the 25 MHz by the FPGA: too noisy for a measurement of noise."""
        if on:
            self.head(False)
        self._power(*((BENCH, 0) if on else (0, BENCH)))
        self.sleep(6e-3)
        if on:
            self._alive()

    def clear(self):
        self.bus.write(STATE, 0)

    def drivers(self, on):
        if on:
            self.check_rails()
        self._power(*((DRIVERS, 0) if on else (0, DRIVERS)))

    def converters(self, delay=7):
        """Both converters as adc9251.v wants them, and every line between them and the FPGA tried. After each start of the clock."""
        for n in (1, 2):
            self.adc_write(n, 0x00, 0x3C)                                       # all registers as at power-on
        self.sleep(1e-3)
        for n in (1, 2):
            if self.adc_read(n, 0x01) != 0x23:
                raise DigitizerError("converter %d says %02X, not 23" % (n, self.adc_read(n, 0x01)))
        for reg, v in ((0x14, 0xA1), (0x17, 0x80 | delay), (0xFF, 1)):           # interleaved, 1.8 V, twos complement; its clock in the middle of the data
            self.adc_write(3, reg, v)
        for n in (1, 2):
            got = self.adc_read(n, 0x14), self.adc_read(n, 0x17)
            if got != (0xA1, 0x80 | delay):
                raise DigitizerError("converter %d keeps %02X %02X" % (n, *got))
        self.sleep(1e-3)
        s = self.state()
        if not (s["adc1"] and s["adc2"]):
            raise DigitizerError("no clock from converter %s" % " and ".join(k[3] for k in ("adc1", "adc2") if not s[k]))
        self.bus.write(0x010C, LATENCY)
        self.check_lines()

    def pattern(self, a=None, b=None):
        """Channel A always at one end of its range, B at the other: 2 the highest code, 3 the lowest. Without arguments: samples again."""
        if a is None:
            self.adc_write(3, 0x0D, 0)
        else:
            for ch, m in ((1, a), (2, b)):
                self.adc_write(3, 0x05, ch)
                self.adc_write(3, 0x0D, m)
            self.adc_write(3, 0x05, 3)
        self.adc_write(3, 0xFF, 1)
        self._wait(ADC, "the converters' port")
        self.sleep(1e-4)

    def wrong_lines(self, a, looks=8):
        """With pattern(a, ...) on: which of the fourteen lines of each converter were not always as they should be."""
        bad = [0, 0]
        for n, v in enumerate(self.bus.many([("r", 0x0160 + 4 * (k & 1)) for k in range(2 * looks)])):
            i, q = v & 0x3FFF, v >> 16 & 0x3FFF
            high, low = (i, q) if a == 2 else (q, i)
            bad[n & 1] |= 0 if (high, low) == (0x3FFF, 0x0000) else (high ^ 0x1FFF | low ^ 0x2000) & 0x3FFF      # the sheet does not say whether twos complement reaches the patterns
        return bad

    def check_lines(self):
        """Channel A at its highest code, channel B at its lowest: all fourteen lines change twice a clock, all together, the hardest thing to catch. Then the other way round."""
        bad = [0, 0]
        for a, b in ((2, 3), (3, 2)):
            self.pattern(a, b)
            bad = [x | y for x, y in zip(bad, self.wrong_lines(a))]
        self.pattern()
        if any(bad):
            raise DigitizerError("lines not caught right: converter 1 %04X, converter 2 %04X" % tuple(bad))

    def eye(self):
        """Every setting of the converters' clock delay (none, then 0.56 to 4.48 ns) at both edges of ours: {(fall, delay or None): wrong lines of both}. converters() leaves the
        last one, rising, which should stand in the middle of the good ones."""
        out = {}
        cfg = self.bus.read(0x015C)
        self.pattern(2, 3)
        for delay in (None, *range(8)):
            self.adc_write(3, 0x17, 0 if delay is None else 0x80 | delay)
            self.adc_write(3, 0xFF, 1)
            self._wait(ADC, "the converters' port")
            self.sleep(1e-3)
            for fall in (0, 1):
                self.bus.write(0x015C, fall | fall << 8)
                out[fall, delay] = tuple(self.wrong_lines(2, 16))
        self.bus.write(0x015C, cfg)
        self.adc_write(3, 0x17, 0x87)
        self.pattern()
        return out


def main():
    d = Digitizer(UdpBus(sys.argv[1] if len(sys.argv) > 1 else "10.0.0.2"))
    for n, v in d.rails().items():
        print("%-15s %7.3f V" % (n, v))
    print("battery         %7.3f V  %.3f A" % d.battery())
    print("FPGA            %4d C, %d at most" % d.temperature())
    print(", ".join(k for k, v in d.state().items() if v) or "nothing is on")


if __name__ == "__main__":
    main()
