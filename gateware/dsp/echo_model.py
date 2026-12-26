"""bench/echo_gen.v in Python, number for number, and the sine table that it reads (python3 gateware/dsp/echo_model.py writes gateware/bench/sine1024.hex)."""
import os

import numpy as np

TABLE = np.round(8191 * np.sin(2 * np.pi * np.arange(1024) / 1024)).astype(int)
OFF = 15


class Target:
    """An echo: its beat frequency (Hz, above zero or below), its phase at the trigger of the first sweep and the step from sweep to sweep (turns), its strength in halvings."""

    def __init__(self, hz, shift=0, phase=0.0, step=0.0):
        self.inc, self.phase, self.step, self.shift = (round(v * 2 ** 32) % 2 ** 32 for v in (hz / 50e6, phase, step, 0.0))
        self.shift = shift

    def words(self):
        return self.inc, self.phase, self.step, self.shift


def echoes(targets, sweep, n):
    """What the generator gives after the trigger of sweep number `sweep` (0: the first since the phases were loaded), as I and Q."""
    i, q = np.zeros(n, int), np.zeros(n, int)
    for t in targets:
        if t.shift >= OFF:
            continue
        p = (t.phase + t.step * sweep + t.inc * np.arange(n, dtype=object)) % 2 ** 32
        p = (p.astype(np.int64) >> 22)
        i += TABLE[(p + 256) & 1023] >> t.shift
        q += TABLE[p] >> t.shift
    return np.clip(i, -8191, 8191), np.clip(q, -8191, 8191)


if __name__ == "__main__":
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench", "sine1024.hex"), "w") as f:
        f.write("\n".join("%04x" % (v & 0x3FFF) for v in TABLE) + "\n")
