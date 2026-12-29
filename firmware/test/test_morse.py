"""The call sign as a listener would take it down: python3 firmware/test/test_morse.py (under a second; prove: planted faults)

No call sign here can be anybody's: four letters after N0, a suffix that begins with X (kept for experimental stations), a prefix that begins with 0.

morse.py keys a head that is only a clock here: it writes down when the carrier was on and off. What it wrote is then read back by a decoder that shares
nothing with the sender: it measures the lengths, and finds the letters by walking the old tree of dots and dashes, not in the sender's table."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dronesar_head import ctrl, morse  # noqa: E402

TREE = "  ETIANMSURWDKGOHVF L PJBXCYZQ  54 3   2       16       7   8 90"          # a dot goes to 2n, a dash to 2n + 1, from 1


class Ear:
    """A head that takes KEY and lets time pass; the core's walk of 41 us a step is in it, 21.75 dB there and back."""
    WALK = 87 * 41e-6

    def __init__(self):
        self.t, self.marks, self.off, self.antenna, self.regs = 0.0, [], 0.0, 0, {}
        self.head = ctrl.Head(self, sleep=self.sleep)
        self.head.tune = lambda hz: hz
        self.head.sweep, self.head.period = None, 55000

    def sleep(self, s):
        self.t += s

    def write(self, a, v):
        self.t += 0.3e-3                                 # a network's answer
        if a == ctrl.KEY:
            assert v & 0xFFFF0000 == ctrl.KEY_KEY and self.t > self.off or self.on(), "keyed while the last one was still going out"
            n = (v & 0x3FFF) * ctrl.KEY_UNIT
            if self.on():
                self.marks[-1][1] = self.t + n
            else:
                self.marks.append([self.t, self.t + n])
            self.off, self.antenna = self.marks[-1][1] + self.WALK, v >> 14 & 3
        self.regs[a] = v

    def on(self):
        return bool(self.marks) and self.t < self.marks[-1][1]

    def read(self, a):
        self.t += 0.3e-3
        going = self.t < self.off
        return {ctrl.STATUS: 1 << 20 | (4 | self.antenna << 3 if going else 0), ctrl.KEY: going << 15, ctrl.FAULT: 0}[a]


def listen(marks):
    """Dots and dashes by their length against the shortest mark, letters by the tree."""
    u = min(b - a for a, b in marks)
    text, n = "", 1
    for k, (a, b) in enumerate(marks):
        long = (b - a) / u
        assert abs(long - 1) < 0.15 or abs(long - 3) < 0.3, "a mark of %.2f units" % long
        n = 2 * n + (long > 2)
        gap = (marks[k + 1][0] - b) / u if k + 1 < len(marks) else 9
        assert min(abs(gap - w) for w in (1, 3, 7, 9)) < 0.5, "a silence of %.2f units" % gap
        if gap > 2:
            text, n = text + ("/" if n == 0b110010 else TREE[n] if n < len(TREE) else "?") + (" " if 5 < gap < 9 else ""), 1
    return text, u


def main():
    bad = []

    def check(what, ok):
        print("%-4s %s" % ("ok" if ok else "FAIL", what))
        bad.extend([] if ok else [what])
    for call in ("N0CALL", "W1XXX", "KA2XYZ/7", "0A1BCDE"):
        e = Ear()
        t = morse.identify(e.head, call, "V", 10)
        heard, u = listen(e.marks)
        check("%s is heard as %r in %.1f s, a unit of %.1f ms" % (call, heard, t, 1e3 * u), heard == "DE " + call and e.antenna == 2)
        check("   not faster than 20 words a minute as it goes out", 1.2 / u <= 20)
    e = Ear()
    morse.send(e.head, "ABCDEFGHIJKLM NOPQRSTUVWXYZ 0123456789/", "H", 10, morse.unit(20))
    check("every letter and digit: %s" % listen(e.marks)[0], listen(e.marks)[0] == "ABCDEFGHIJKLM NOPQRSTUVWXYZ 0123456789/")
    check("PARIS and the silence after it are fifty units", sum(a + b for a, b in morse.elements("PARIS")) == 50)
    e = Ear()
    e.head.carrier("H", 2.0, 10)
    check("a carrier of 2 s is one mark (%.3f s)" % (e.marks[0][1] - e.marks[0][0]), len(e.marks) == 1 and abs(e.marks[0][1] - e.marks[0][0] - 2.0) < 0.05)
    for what, do in (("21 words a minute", lambda: morse.unit(21)), ("no call sign", lambda: morse.identify(e.head, "")), ("a word that is none", lambda: morse.identify(e.head, "HELLO")),
                     ("the spare throw", lambda: e.head.carrier("spare"))):
        try:
            do()
            check(what + " is refused", False)
        except (ValueError, ctrl.HeadError):
            check(what + " is refused", True)
    print("test_morse: all ok" if not bad else "test_morse: %d FAILED" % len(bad))
    return len(bad)


def prove():
    import contextlib
    import io
    missed = 0
    for what, a in (("two letters exchanged", dict(CODE=dict(morse.CODE, L=morse.CODE["F"]))), ("a unit half as long", dict(unit=lambda w: 0.6 / w)),
                    ("no silence between letters", dict(elements=lambda t, was=morse.elements: [(x, 1) for x, y in was(t)]))):
        was = {k: getattr(morse, k) for k in a}
        for k in a:
            setattr(morse, k, a[k])
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                found = main() > 0
        except AssertionError:
            found = True
        finally:
            for k in was:
                setattr(morse, k, was[k])
        print("%-6s %s" % ("found" if found else "MISSED", what))
        missed += not found
    return missed


if __name__ == "__main__":
    sys.exit(main() or ("prove" in sys.argv and prove()))
