"""How far beside the carrier does the call sign's Morse reach? python3 sim/key_click.py (numpy; 2 s)

47 CFR 97.307(b): emissions outside the necessary bandwidth "must not cause splatter or keyclick interference". The controller (gateware/rtl/head_ctrl.v, KEY)
switches the amplifier on behind 31.75 dB of attenuation and then walks the attenuator to its setting a quarter decibel each 41 us. Compared here with an
amplifier that is simply switched on and off at its setting: the power of a row of dots that lies more than so far from the carrier, against all of it.
Computed for ideal steps; the amplifier's own rise (0.4 us) and the attenuator's phase from step to step are not in it."""
import numpy as np

STEP = 2048 / 50e6                                      # s, head_ctrl.v KEY_STEP
DOT = 1.2 / 18                                          # s, 18 words a minute


def envelope(att_db, walk, fs, dots=4):
    n = round(2 * DOT * fs)
    a = np.zeros(n)
    if walk:
        q = np.arange(31.75, att_db - 0.01, -0.25)      # each setting for one step of time
        k = np.round(np.arange(len(q) + 1) * STEP * fs).astype(int)
        on = round(DOT * fs)
        for v, i, j in zip(q, k, k[1:]):
            a[i:j] = 10 ** (-(v - att_db) / 20)
        a[k[-1]:on] = 1
        for v, i, j in zip(q[::-1], k, k[1:]):          # and home again when the time is over
            a[on + i:on + j] = 10 ** (-(v - att_db) / 20)
    else:
        a[:round(DOT * fs)] = 1
    return np.tile(a, dots)


def outside(a, fs, hz):
    p = np.abs(np.fft.rfft(a)) ** 2
    f = np.fft.rfftfreq(len(a), 1 / fs)
    return 10 * np.log10(p[f > hz].sum() * 2 / (p[0] + 2 * p[1:].sum()))


def main():
    fs = 4e6
    hard, soft = envelope(10, False, fs), envelope(10, True, fs)
    far = (1e3, 5e3, 20e3, 100e3, 500e3)
    print("a row of dots at 18 words a minute, 10 dB of attenuation; the part of its power that lies farther from the carrier than")
    print("%-34s" % "" + "".join("%9g kHz" % (f / 1e3) for f in far))
    for name, a in (("switched on and off", hard), ("walked, 0.25 dB each 41 us", soft)):
        print("%-34s" % name + "".join("%10.1f dB" % outside(a, fs, f) for f in far))
    assert outside(soft, fs, 5e3) < outside(hard, fs, 5e3) - 15


if __name__ == "__main__":
    main()
