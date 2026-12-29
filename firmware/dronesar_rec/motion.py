"""The digitizer's motion sensor (U60, ISM330DHCX): what is written into it before a flight, and what its records in the log mean.

    from dronesar_rec import motion
    motion.start(bus)                       sets it and reads every register back; the log then carries two records at each of its 833 readings a second
    motion.turn(counts) -> rad/s            the three rates and accelerations of a record, as (n, 3) counts, into the pod's axes: x forward, y toward the ground
    motion.pull(counts) -> m/s^2            that is looked at, z up. A pod at rest reads +9.81 along z

The gateware (gateware/rtl/imu.v) reads the sensor by itself at each INT1, between two sweeps. The register numbers are the data sheet's (DS13012 rev 7, chapter 9).
Simulated against a model of the chip that knows its pins and not its physics (firmware/test/test_core.py); nothing of this has met the part.
"""
import math
import time

import numpy as np

PORT = 0x0148                               # core.v: IMU
WHO, WHO_SAYS = 0x0F, 0x6B

# Ranges. The sheet's notes 6 and 8 say that the noise does not depend on the range: 60 ug/sqrt(Hz) is 1.2 mg in one reading, twice the 0.488 mg of a step at +-16 g. So the widest
# range costs nothing, and blades that shake the frame by a few g do not run into its end. The same for the rates: 75 mdeg/s of noise in one reading, 17.5 a step at +-500 deg/s
SETUP = ((0x12, 0x44, "CTRL3_C: a value's two bytes belong together; the address counts up"),
         (0x13, 0x0C, "CTRL4_C: no reading before the filters have settled; I2C off, as the sheet asks of one who uses SPI"),
         (0x18, 0xE2, "CTRL9_XL: DEVICE_CONF, which the sheet recommends always"),
         (0x10, 0x74, "CTRL1_XL: 833 readings a second, +-16 g"),
         (0x11, 0x74, "CTRL2_G: 833 a second, +-500 degrees a second"),
         (0x0D, 0x01, "INT1_CTRL: INT1 when the accelerations are ready; the rates come with them"))
RATE = 6667 / 8                             # readings a second, by the sensor's own clock: some per cent off (its register 0x63 says how much), so every record has the head's time
PULL = 0.488e-3 * 9.80665                   # m/s^2 a count at +-16 g
TURN = math.radians(17.5e-3)                # rad/s a count at +-500 degrees a second

# How it sits: the sensor is on the digitizer's lower face, a quarter turn from its drawing. Rows: the pod's x, y, z; columns: the sensor's X, Y, Z (data sheet, figure 4).
# processing/test_motion.py derives this and the arm from the digitizer's board file and mech/settings.json
TO_POD = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1]])
TO_ANTENNAS = np.array([0.000, 0.064, -0.007])          # metres from the sensor to the middle between the sending and the receiving panel, in the pod's axes


class MotionError(Exception):
    pass


def _ask(bus, word, sleep):
    bus.write(PORT, word)
    for _ in range(100):                    # it waits for the quiet between two sweeps, 1 ms at most
        v = bus.read(PORT)
        if not v & 0x100:
            return v & 0xFF
        sleep(100e-6)
    raise MotionError("the motion sensor's port does not finish")


def read(bus, reg, sleep=time.sleep):
    return _ask(bus, 1 << 15 | reg << 8, sleep)


def write(bus, reg, value, sleep=time.sleep):
    _ask(bus, reg << 8 | value, sleep)


def start(bus, sleep=time.sleep):
    """The sensor set for a flight, each register read back."""
    if read(bus, WHO, sleep) != WHO_SAYS:
        raise MotionError("the motion sensor says %02X, not %02X" % (read(bus, WHO, sleep), WHO_SAYS))
    for reg, v, what in SETUP:
        write(bus, reg, v, sleep)
        got = read(bus, reg, sleep)
        if got != v:
            raise MotionError("the motion sensor keeps %02X in register %02X, not %02X (%s)" % (got, reg, v, what.split(":")[0]))


def pull(counts):
    return np.asarray(counts, float) @ TO_POD.T * PULL


def turn(counts):
    return np.asarray(counts, float) @ TO_POD.T * TURN


def counts(values, step):
    """The other way, for the twin: the pod's axes into the sensor's own numbers, 16 bits each, cut at the range's end."""
    return np.clip(np.rint(np.asarray(values, float) @ TO_POD / step), -32768, 32767).astype(np.int16)
