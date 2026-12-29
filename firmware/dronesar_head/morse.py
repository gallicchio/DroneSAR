"""The call sign in Morse, by the head's own transmitter: 47 CFR 97.119 asks for it at the end of a transmission and every ten minutes, and from an automatic
keyer at no more than 20 words a minute.

    from dronesar_head import morse
    morse.identify(head, call, antenna="H", att_db=10)        the oscillator stands still in mid-band, the amplifier spells the call sign, and the sweep's registers are written again

A dot is one unit long, a dash three; one unit of silence inside a letter, three between letters, seven between words. A word is fifty units (PARIS), so at w words a
minute a unit is 1.2 / w seconds: 67 ms at 18. The core keys the carrier for the time it is told and ends it by itself (head_ctrl.v, KEY), so a host that dies in the
middle of a dash leaves no carrier standing. The call sign is never in this repository: it is what the person at the controls types.
"""
import re

CODE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/",
                ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. "
                "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. -..-.".split()))
FASTEST, SLOWEST = 20, 11                               # words a minute: the rule's limit; and the longest carrier the core gives, 335 ms, for a dash
MID_BAND = 5787.5e6


def elements(text):
    """[(units with the carrier on, units of silence after it), ...]"""
    out = []
    for word in text.upper().split():
        for letter in word:
            if letter not in CODE:
                raise ValueError("no Morse here for %r" % letter)
            out += [(1 if mark == "." else 3, 1) for mark in CODE[letter]]
            out[-1] = (out[-1][0], 3)
        out[-1] = (out[-1][0], 7)
    return out


def unit(wpm):
    if not SLOWEST <= wpm <= FASTEST:
        raise ValueError("%g words a minute: 97.119 allows an automatic keyer 20, and a dash slower than %d is longer than the core keys" % (wpm, SLOWEST))
    return 1.2 / wpm


def seconds(text, wpm=18):
    return sum(a + b for a, b in elements(text)) * unit(wpm)


def send(head, text, antenna, att_db, unit_s):
    """Keys it with the oscillator as it stands. Raises HeadError if an element did not go out."""
    for on, off in elements(text):
        head.carrier(antenna, on * unit_s, att_db)
        head.sleep(off * unit_s)


def looks_like_a_call(call):
    """One or two letters or a digit and a letter, a digit, up to four letters; and what may stand behind a slash."""
    return bool(re.fullmatch(r"([A-Z]{1,2}|[A-Z][0-9]|[0-9][A-Z])[0-9][A-Z]{1,4}(/[A-Z0-9]{1,4})?", call.upper()))


def identify(head, call, antenna="H", att_db=31.75, wpm=18, again=True, unit_s=None):
    """DE and the call sign, on the air. again: write the sweep's registers back afterwards. unit_s: a test's. -> how long it was, in seconds"""
    if not looks_like_a_call(call):
        raise ValueError("this does not look like a call sign")
    u = unit(wpm) if unit_s is None else unit_s
    sweep, period = getattr(head, "sweep", None), getattr(head, "period", None)
    head.tune(MID_BAND)
    head.wait_for_lock()
    send(head, "DE " + call, antenna, att_db, u)
    if again and sweep is not None:
        head.program(sweep, period_us=period / 50.0, verify=False)
        head.wait_for_lock()
    return sum(a + b for a, b in elements("DE " + call)) * u
