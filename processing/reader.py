"""From a recording to range profiles with a place each.

A recording is what firmware/dronesar_rec/record.py writes: the digitizer's packets as they came. Its bytes are taken apart by firmware/dronesar_rec/stream.py and by
nothing else. This file adds what stream.py does not know: which sweep was sent in which polarization, when each trigger was by the satellites' clock, where
the drone was then, and the Fourier transform that turns a sweep's samples into echoes by distance, in the form that tutorial/radar.py's `focus` takes.

    python3 processing/reader.py RECORDING            what is in it

Nothing here has met a real recording: the only ones there are come from twin.py and from firmware/test (the board's known pattern).
"""
import os
import re
import sys

import numpy as np

import chain as CH
from chain import stream
from dronesar_rec import gnss                           # noqa: E402

import radar as R                                       # noqa: E402  tutorial/radar.py: the focusing, and the frequency its phases are counted at

POL = {v: k for k, v in CH.ctrl.ANTENNA.items()}        # 1: H, 2: V (the transmit switch, flags 7:6 of a packet)
GUARD = ((CH.D.TAPS - 1) / 2 * CH.D.R1 + CH.D.ORDER * (CH.D.R1 - 1) / 2) / CH.FS       # s: half of what the down-converter's filters span, 4.65 us


class Recording:
    """A file of packets. `x[sweep, sample, receiver]` are the whole sweeps (one with a packet missing is left out, by stream.sweeps), `number`, `trigger` (clock
    counts), `pol` ("H" or "V": what was sent) go with them; `pps`, `gnss` and `imu` are the log's. between: two seconds of the UTC day; then only the sweeps between them are
    taken out of the file, and the log whole; log_only: no sweep at all. Five minutes of flight are 7.7 GB, twice that unpacked; the 8 s that see one place are 0.2."""

    def __init__(self, path, between=None, log_only=False):
        raw = np.memmap(path, dtype=np.uint8, mode="r")
        self.cut = len(raw) % stream.SIZE               # bytes of a last packet that was not written whole (a power cut)
        p = self.packets = stream.packets(raw[:len(raw) - self.cut])
        self.lost, self.dropped = stream.missing(p)
        log = p["type"] == stream.LOG
        self._log(stream.records(p[log]))
        s = p[:0] if log_only else p[~log] if between is None else p[self._window(p, log, between)]
        self.number, self.trigger, self.x, flags = stream.sweeps(s)
        self.sample_packets = len(s)
        first = s[s["index"] == 0]
        first = first[np.isin(first["sweep"], self.number)]
        _, k = np.unique(first["sweep"], return_index=True)
        self.head = first[k] if len(first) else first   # the first packet's header of every whole sweep
        self.pol = np.array([POL.get(int(v), "?") for v in (flags[:, 0] >> 6 & 3)]) if len(flags) else np.zeros(0, "U5")
        bit = lambda b: (flags >> stream.FLAGS[b] & 1).astype(bool)              # noqa: E731
        self.sent = stream.sent(flags) if len(flags) else np.zeros(0, bool)      # the sweep went out and nothing had gone wrong
        self.clipped, self.over, self.up = (bit(b).any(1) if len(flags) else np.zeros(0, bool) for b in ("clipped", "over", "up"))
        self.over_in = bit("over")[:, 1:-1].any(1) if len(flags) else np.zeros(0, bool)      # over the converter's range in a packet that lies wholly inside the sweep
        self.rise = self.head["rise"].astype(np.int64) if len(self.head) else np.zeros(0, np.int64)     # clocks from the trigger to the flag: the lead-in

    def _window(self, p, log, between):
        """The sample packets of the sweeps triggered between two seconds."""
        t = p["t_trig"]
        if len(self.pps) < 2:
            raise ValueError("without the receiver's pulses no second has a name: leave `between` away")
        a, b = np.interp(between, self.seconds(self.pps[:, 0])[0], self.pps[:, 0].astype(float), left=-1, right=-1)
        if min(a, b) < 0:
            raise ValueError("the recording's pulses cover the seconds %.1f to %.1f of the day" % tuple(self.seconds(self.pps[[0, -1], 0])[0]))
        return np.flatnonzero(~log & (t >= a) & (t < b))

    def _log(self, rec):
        self.trigger = np.zeros(0, np.int64)            # until the sweeps are read
        self._said = None
        self.pps = np.array([(c, int.from_bytes(d, "little")) for n, c, d in rec if n == "pps"], dtype=np.int64).reshape(-1, 2)    # clock count, pulse number
        self.gnss = [(c, d) for n, c, d in rec if n == "gnss"]                   # (clock count of the first byte, bytes)
        self.autopilot = [(c, d) for n, c, d in rec if n == "autopilot"]
        self.imu = np.array([(c, *np.frombuffer(d[:8], "<i2")) for n, c, d in rec if n == "imu_rates"], dtype=np.int64).reshape(-1, 5)   # clock, temperature, three rates: the sensor's own counts
        self.acc = np.array([(c, *np.frombuffer(d[:6], "<i2")) for n, c, d in rec if n == "imu_acc"], dtype=np.int64).reshape(-1, 4)
        self.events = [(c, d) for n, c, d in rec if n == "event"]

    # ------------------------------------------------------------ time
    def sentences(self):
        """The GNSS receiver's NMEA sentences that carry a time of day: (clock count of the sentence's first byte, seconds of the UTC day, the sentence). They stand between its
        raw measurements, which are bytes of any value."""
        if self._said is None:
            self._said = []
            raw = b"".join(d for _, d in self.gnss)
            at = np.cumsum([0] + [len(d) for _, d in self.gnss])
            for m in re.finditer(rb"\$[A-Z]{2}(RMC|GGA|ZDA|GLL),[ -~]{4,120}\*[0-9A-F]{2}\r?\n", raw):
                f = m.group().decode("ascii").strip().split(",")
                h = f[5 if f[0][3:] == "GLL" else 1]
                if nmea_ok(m.group()) and len(h) >= 6 and h.replace(".", "").isdigit():
                    k = int(np.searchsorted(at, m.start(), "right")) - 1
                    t0 = self.gnss[k][0] + (m.start() - int(at[k])) * 10 * round(CH.FS / gnss.BAUD)       # a character is ten bits
                    self._said.append((t0, int(h[:2]) * 3600 + int(h[2:4]) * 60 + float(h[4:]), m.group().decode("ascii").strip()))
        return self._said

    def seconds(self, clock):
        """Clock counts as seconds of the UTC day: counted between the receiver's pulses, each pulse named by the sentence that follows it. Without pulses the clock
        is taken at its word, 50 MHz, from the first trigger: good for an image, not for a map. -> (seconds, what the time is counted by)."""
        clock = np.asarray(clock, np.float64)
        if len(self.pps) < 2:
            return (clock - float(self.trigger[0] if len(self.trigger) else 0)) / CH.FS, "the head's clock alone, taken to be 50 MHz"
        c = self.pps[:, 0].astype(np.float64)
        n = self.pps[:, 1].astype(np.float64)
        name = None
        for t0, sec, _ in self.sentences():
            if abs(sec - round(sec)) < 1e-6:            # a sentence for a whole second belongs to the pulse just before it
                k = np.searchsorted(c, t0) - 1
                if k >= 0 and t0 - c[k] < 0.9 * CH.FS:
                    name = (n[k], round(sec))
                    break
        base = name[1] - name[0] if name else -n[0]
        rate = np.polyfit(n, c, 1)[0]                   # clocks a second, over the whole recording
        k = np.clip(np.searchsorted(c, clock) - 1, 0, len(c) - 2)
        t = n[k] + (clock - c[k]) / (c[k + 1] - c[k]) * (n[k + 1] - n[k]) + base
        return t, "%d pulses of the GNSS receiver%s; the head's clock is %.6f MHz by them" % (
            len(c), ", named by its sentences" if name else ", not named: seconds are counted from the first pulse", rate / 1e6)

    def select(self, sent, rx):
        """Sweeps sent in `sent` ("H" or "V") as heard by receiver `rx` (0: the H jack, 1: the V jack): (indices, samples[sweep, sample])."""
        k = np.flatnonzero((self.pol == sent) & self.sent)
        return k, self.x[k, :, rx]

    def tell(self):
        o = ["%d packets, %d of them samples; %d lost on the way, %d dropped by the board%s" % (
            len(self.packets), self.sample_packets, self.lost, self.dropped, "; %d bytes of a cut last packet" % self.cut if self.cut else "")]
        if len(self.number):
            o.append("%d whole sweeps of %d samples, numbers %d to %d: %s" % (len(self.number), self.x.shape[1], self.number[0], self.number[-1],
                                                                             ", ".join("%d sent in %s" % ((self.pol == q).sum(), q) for q in np.unique(self.pol))))
            gaps = np.diff(self.number.astype(np.int64)) - 1
            o.append("%d sweeps missing between them; %d not sent; %d with a sample cut to 16 bits, %d with a converter over its range (%d of them between the sweep's first and last "
                     "packet, where it spoils echoes; in those two the amplifier's switching does it)" % (gaps.sum(), (~self.sent).sum(), self.clipped.sum(), self.over.sum(), self.over_in.sum()))
            d = np.diff(self.trigger.astype(np.int64))[gaps == 0]
            if len(d):
                o.append("triggers %d to %d clocks apart; the flag rises %s clocks after them" % (d.min(), d.max(), "/".join(str(v) for v in np.unique(self.rise))))
            o.append("time by " + self.seconds(self.trigger)[1])
        o.append("the receiver: " + gnss.tell(b"".join(d for _, d in self.gnss)))
        o.append("log: %d pulses, %d bytes from the GNSS receiver (%d sentences with a time), %d from the autopilot, %d readings of the motion sensor (track.py uses them)" % (
            len(self.pps), sum(len(d) for _, d in self.gnss), len(self.sentences()), sum(len(d) for _, d in self.autopilot), len(self.imu)))
        return o


def nmea_ok(line):
    """Is the sentence's check sum right?"""
    try:
        body, cs = line.strip()[1:].split(b"*")
        x = 0
        for ch in body:
            x ^= ch
        return x == int(cs[:2], 16)
    except ValueError:
        return False


# ---------------------------------------------------------------- the track
def load_track(path):
    """A text file, one line a fix: seconds of the UTC day, x, y, z in metres. x along the flight, y across it toward the scene, z up: the tutorial's axes, with the scene's
    middle at y = +Y0 from the line flown. Lines that begin with # are remarks."""
    a = np.loadtxt(path, ndmin=2)
    if a.shape[1] != 4 or len(a) < 2 or (np.diff(a[:, 0]) <= 0).any():
        raise ValueError("a track is lines of t x y z with rising times")
    return a


def place(track, t):
    """Where the drone was at the times t: between the fixes by a cubic spline, which is exact for a steady flight and a guess for a real one (the motion sensor is not used)."""
    from scipy.interpolate import CubicSpline
    if t.min() < track[0, 0] - 1e-6 or t.max() > track[-1, 0] + 1e-6:
        raise ValueError("the track covers %.3f to %.3f s and the sweeps %.3f to %.3f" % (track[0, 0], track[-1, 0], t.min(), t.max()))
    return CubicSpline(track[:, 0], track[:, 1:], bc_type="natural" if len(track) > 2 else "not-a-knot")(t) if len(track) > 3 else np.stack(
        [np.interp(t, track[:, 0], track[:, k]) for k in (1, 2, 3)], 1)


# ---------------------------------------------------------------- range
def usable(ramp=CH.PLAN, n=CH.N_OUT, t0=None, t1=None):
    """Which samples of a sweep lie wholly in its linear part: the lead-in and half the filters' length are left off at the start, half their length at the end.
    -> (first, one past the last, the seconds after the trigger that each sample belongs to)."""
    t = (CH.THIN * np.arange(n) + stream.DELAY) / CH.FS
    t0 = ramp.lead + GUARD if t0 is None else t0
    t1 = ramp.lead + ramp.linear - GUARD if t1 is None else t1
    k = np.flatnonzero((t >= t0 - 1e-12) & (t <= t1 + 1e-12))
    return int(k[0]), int(k[-1]) + 1, t


def middle(ramp=CH.PLAN):
    """Seconds after the trigger at which the sweep passes the frequency that the focusing counts its phases at (tutorial/radar.py's FC)."""
    return (R.FC - ramp.f0) / ramp.slope


def compress(x, ramp=CH.PLAN, pad=9, r_max=450.0, response=CH.counts, t0=None, t1=None, chunk=256, f_min=30e3):
    """Samples of sweeps x[sweep, sample], as they stand in the recording, into echoes by distance: prof[sweep, bin], where bin i is the distance i c / (2 B pad) as
    tutorial/radar.py's `focus` wants it, and the phase of an echo is that of its distance at the frequency FC, as there.

    Four things are undone on the way, each of them known and not fitted: the down-converter's oscillator (1.667 MHz, which is every second sample turned over), its
    delay (stream.DELAY), the time from the trigger to the sweep's middle, and, with `response`, the gain and phase of the chain at each distance's own frequency, so
    that what comes out is in root-watts at the antenna jack. response=None leaves the recording's own numbers."""
    k0, k1, t = usable(ramp, x.shape[1], t0, t1)
    t = t[k0:k1]
    w = np.hanning(k1 - k0 + 1)[:k1 - k0]
    turn = np.exp(2j * np.pi * CH.F_NCO * t) * w / w.sum()                      # the oscillator back, and the fading in and out
    df = ramp.slope / (R.BW * pad)                      # Hz from one bin to the next
    nb = int(np.ceil(r_max * 2 * R.BW * pad / CH.C)) + 2
    f = np.arange(nb) * df
    m = CH.FS_OUT / df
    ref = np.exp(-2j * np.pi * f * (t[0] - middle(ramp)))                       # the time is counted from the sweep's middle
    if response is not None:
        h = response(f)
        ref = np.where(f >= f_min, ref / np.where(h == 0, 1, h), 0)
    out = np.empty((x.shape[0], nb), np.complex64)
    import scipy.fft as sf
    for a in range(0, x.shape[0], chunk):
        z = x[a:a + chunk, k0:k1] * turn
        if abs(m - round(m)) < 1e-9 and round(m) >= k1 - k0:
            p = sf.fft(z, n=int(round(m)), axis=1, workers=int(os.environ.get("OMP_NUM_THREADS", "6")))[:, :nb]
        else:                                           # a slope that fits no transform's length: the same sum, by the chirp z-transform
            from scipy.signal import czt
            p = czt(z, m=nb, w=np.exp(-2j * np.pi * df / CH.FS_OUT), axis=1)
        out[a:a + chunk] = p * ref
    return out


def mend(prof, number, trigger, most=1):
    """Sweeps of one polarization with the missing ones put back: where up to `most` in a row are gone (a lost packet takes its whole sweep), their echoes are drawn
    as a straight line between the neighbours on each side, and their triggers are counted on, since triggers come evenly. The drone moves 11 mm from one such sweep
    to the next, a fifth of a wavelength, and a point's phase turns little in that: checks.py `lost` says how much this saves. A longer gap is left a gap.
    -> (profiles, triggers, how many were put back)"""
    number = np.asarray(number, np.int64)
    if len(number) < 3 or not most:
        return prof, trigger, 0
    d = np.diff(number)
    step = int(np.median(d))
    gone = np.rint(d / step).astype(int) - 1
    at = np.flatnonzero((gone >= 1) & (gone <= most) & (d % step == 0))
    if not len(at):
        return prof, trigger, 0
    new_p, new_t, last = [], [], 0
    for i in at:
        new_p.append(prof[last:i + 1]), new_t.append(trigger[last:i + 1])
        w = (np.arange(1, gone[i] + 1) / (gone[i] + 1))[:, None]
        new_p.append(((1 - w) * prof[i] + w * prof[i + 1]).astype(prof.dtype))
        new_t.append(trigger[i] + w[:, 0] * (trigger[i + 1] - trigger[i]))
        last = i + 1
    new_p.append(prof[last:]), new_t.append(trigger[last:])
    return np.concatenate(new_p), np.concatenate(new_t), int(gone[at].sum())


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    r = Recording(argv[0])
    print("\n".join(r.tell()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
