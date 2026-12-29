"""What the head says of itself over its small bus: which board it is, how much power it may send, how warm it is.

    python3 -m dronesar_rec.headboard ADDRESS                                                     reads all of it (the head's supply on for a moment, the amplifier off)
    python3 -m dronesar_rec.headboard ADDRESS label number=1 mw100=9.5 mw250=5.25 [only100]        writes the label that step 7 of docs/BRINGUP.md ends with

The label lives in the head's own memory (24AA025E48: 128 bytes that may be written, and a serial number that may not), so it goes where the board goes: a head put on another
digitizer keeps its limits. One attenuator setting gives 15 to 30 dBm from board to board, and a number on a sticker is read by nobody's program.

The thermometer (TMP1075) stands 10 mm from the amplifier. By sim/plate.py it reads 75 C with 250 mW on the drawn plate in 40 C air, and 93 to 98 when an amplifier that is
allowed that power comes to its maker's limit of 170 C. So at HOT the sweeps stop: COMPUTED, to be put right by the first head.

One reading is half a millisecond of a 100 kHz bus beside the receivers, five times as long as the pause between two sweeps: it lies in a sweep. In flight there is one in ten seconds,
one sweep of nine thousand; without any air the board warms by an estimated 0.1 C a second, so that is soon enough."""
import binascii
import struct
import sys

from .digitizer import HEAD_BUS, Digitizer, DigitizerError

THERMOMETER, MONITOR, MEMORY = 0x48, 0x49, 0x50
HOT = 85.0                                              # C at the thermometer
THIRD = 149.9 / 49.9                                    # 100 k over 49.9 k (head/gen/circuit.py, housekeeping)
INPUTS = {"detector": (0, 1), "tuning": (1, THIRD), "6V": (2, THIRD), "9V": (3, THIRD)}
LABEL = struct.Struct(">2sBcHBBBB4x")                   # DS, version, band, board's number, quarter decibels for 100 mW, for 250 mW, the load's least, bits: 0 stays at 100 mW


class HeadBoard:
    def __init__(self, d):
        self.d = d

    def _read(self, dev, reg):
        return self.d.i2c_read(dev, reg, HEAD_BUS)

    def temperature(self):
        """C, beside the amplifier."""
        v = self._read(THERMOMETER, 0)
        return ((v - 65536 if v > 32767 else v) >> 4) * 0.0625

    def volts(self, name):
        """detector: the amplifier's own, 0.68 V at 22 dBm and 0.97 at 28, over the whole sweep's time; tuning: the oscillator's; two supplies."""
        ain, times = INPUTS[name]
        self.d.i2c_write(MONITOR, 1, 0x8000 | (4 + ain) << 12 | 1 << 9 | 1 << 8 | 7 << 5 | 3, HEAD_BUS)       # one conversion against ground, 4.096 V, 860 a second
        for _ in range(100):
            if self._read(MONITOR, 1) >> 15:
                v = self._read(MONITOR, 0)
                return (v - 65536 if v > 32767 else v) * 4.096 / 32768 * times
            self.d.sleep(300e-6)
        raise DigitizerError("the head's monitor does not finish")

    def serial(self):
        return "".join("%04X" % self._read(MEMORY, 0xFA + 2 * k) for k in range(3))

    def label(self):
        """The board's own numbers, or None if nobody has written them or they are damaged."""
        b = b"".join(self._read(MEMORY, 2 * k).to_bytes(2, "big") for k in range(8))
        if int.from_bytes(b[14:], "big") != binascii.crc_hqx(b[:14], 0xFFFF) or b[:3] != b"DS\x01":
            return None
        _, _, band, number, q100, q250, load, bits = LABEL.unpack(b[:14])
        return dict(band=band.decode(), number=number, mw100=q100 / 4, mw250=q250 / 4, load=load / 4, only100=bool(bits & 1))

    def write_label(self, number, mw100, mw250, only100=False, band="C"):
        """mw100, mw250: the attenuator's settings, dB, that gave 20 and 24 dBm at the jack."""
        q = [round(v * 4) for v in (mw100, mw250, min(mw250 + 4, 31.75))]
        if not all(0 <= k <= 127 for k in q) or any(abs(4 * v - k) > 1e-9 for v, k in zip((mw100, mw250), q)) or not 2 <= mw100 - mw250 <= 8:
            raise DigitizerError("settings are steps of 0.25 dB from 0 to 31.75, and 100 mW wants some 4 dB more than 250 mW")
        b = LABEL.pack(b"DS", 1, band.encode(), number, *q, int(only100))
        b += binascii.crc_hqx(b, 0xFFFF).to_bytes(2, "big")
        for k in range(0, 16, 2):
            self.d.i2c_write(MEMORY, k, int.from_bytes(b[k:k + 2], "big"), HEAD_BUS)
            for _ in range(20):                         # the memory answers nobody while it writes: 5 ms at most
                self.d.sleep(1e-3)
                try:
                    if self._read(MEMORY, k) == int.from_bytes(b[k:k + 2], "big"):
                        break
                except DigitizerError:
                    pass
            else:
                raise DigitizerError("the head's memory does not keep what it is told")
        return self.label()


def least(label, asked=None):
    """The least attenuation a board may be given: its label's, or more if asked. Without a label only what is asked; None: the controller stays at 14 dB."""
    if label is None:
        return asked
    own = label["mw100"] if label["only100"] else label["mw250"]
    if asked is not None and asked < own:
        raise DigitizerError("this head's label allows no less than %.2f dB, and %.2f were asked" % (own, asked))
    return own if asked is None else asked


def setting(label, mw):
    """The attenuator for so many milliwatts at the jack, by the label."""
    if label is None:
        raise DigitizerError("the head has no label: power is asked for by --att and --least until step 7 of docs/BRINGUP.md has written one")
    if mw not in (100, 250) or mw == 250 and label["only100"]:
        raise DigitizerError("this head's label has no setting for %g mW" % mw)
    return label["mw%d" % mw]


def tell(label):
    return "no label: nobody has measured this head, and the controller keeps to 14 dB" if label is None else "DroneSAR-%s number %d: 100 mW at %.2f dB, 250 mW at %.2f%s" % (
        label["band"], label["number"], label["mw100"], label["mw250"], "; **stays at 100 mW**" if label["only100"] else "")


def main():
    from .udpbus import UdpBus
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    d = Digitizer(UdpBus(sys.argv[1]))
    d.check_rails()
    d.head(True)
    try:
        b = HeadBoard(d)
        if sys.argv[2:3] == ["label"]:
            a = dict(w.split("=") for w in sys.argv[3:] if "=" in w)
            b.write_label(int(a["number"]), float(a["mw100"]), float(a["mw250"]), "only100" in sys.argv)
        print("serial number %s; %s" % (b.serial(), tell(b.label())))
        print("%.1f C beside the amplifier; " % b.temperature() + ", ".join("%s %.2f V" % (n, b.volts(n)) for n in INPUTS))
    finally:
        d.head(False)


if __name__ == "__main__":
    main()
