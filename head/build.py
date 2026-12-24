#!/usr/bin/env python3
"""Make DroneSAR-C from its source, each step with its check, and stop at the first that fails.

    python3 head/build.py

  circuit      gen/circuit.py: the netlist as a typed model; supplies, logic levels, resting states, loads
  stability    ../sim/if_stability.py: the baseband amplifiers do not oscillate, by the data sheet's method
  interface    docs/HEAD_INTERFACE.md's pin table is the connector of gen/lib.py
  footprints   gen/footprints.py: those KiCad's library does not have
  schematic    gen/draw.py: the sheets; KiCad's netlist of them against the model, ERC, text that overlaps
There is no board yet: placement and routing come next. Steps that do not wait for each other run together.
"""
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "gen"))


def interface():
    """The table in docs/HEAD_INTERFACE.md, row by row, against lib.HEADER."""
    import lib
    path = os.path.join(os.path.dirname(HERE), "docs", "HEAD_INTERFACE.md")
    got = {}
    for line in open(path):
        m = re.match(r"\| (\d+) \| `?(\w+)`? \| (\d+) \| `?(\w+)`? \|", line)
        if m:
            got[int(m.group(1))], got[int(m.group(3))] = m.group(2), m.group(4)
    bad = ["pin %d: the table says %s, the circuit %s" % (n, got.get(n), lib.HEADER.get(n))
           for n in sorted(set(got) | set(lib.HEADER)) if got.get(n) != lib.HEADER.get(n)]
    return (1 if bad else 0), "\n".join(bad) or "%d pins agree" % len(got)


def script(*argv):
    def run():
        p = subprocess.run([sys.executable] + [os.path.join(HERE, "gen", argv[0])] + list(argv[1:]), capture_output=True, text=True)
        return p.returncode, (p.stdout + p.stderr).strip()
    return run


STAGES = [[("circuit", script("circuit.py")), ("stability", script("../../sim/if_stability.py")), ("interface", interface), ("footprints", script("footprints.py"))],
          [("schematic", script("draw.py"))]]


def main():
    t0 = time.time()
    for stage in STAGES:
        with cf.ThreadPoolExecutor() as ex:
            done = [(name, ex.submit(f)) for name, f in stage]
        bad = False
        for name, f in done:
            code, text = f.result()
            last = text.split("\n")
            print("%-11s %s" % (name, "ok     " + last[-1] if code == 0 else "FAILED\n" + text))
            bad |= code != 0
        if bad:
            return 1
    print("%.0f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
