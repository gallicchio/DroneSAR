#!/usr/bin/env python3
"""Make DroneSAR-C from its source, each step with its check, and stop at the first that fails.

    python3 head/build.py               everything (nice -n 19 on a machine with other work); about two minutes
    python3 head/build.py --checks      all but drawing the schematic and routing the board again

  circuit      gen/circuit.py: the netlist as a typed model; supplies, logic levels, resting states, loads
  stability    ../sim/if_stability.py: the baseband amplifiers do not oscillate, by the data sheet's method
  interface    docs/HEAD_INTERFACE.md's pin table is the connector of gen/lib.py
  footprints   gen/footprints.py: those KiCad's library does not have
  geometry     ../tools/fp_geometry.py: every footprint in use, measured by KiCad, for the placement (a new part's size is not remembered)
  schematic    gen/draw.py: the sheets; KiCad's netlist of them against the model, ERC, text that overlaps
  lines        gen/rfplan.py: every RF line's planned copper against pads and other lines
  router       gen/router.py --selftest: the router's search on cases with a known answer
  board        gen/board.py: placement, planned copper, routing, pours, silkscreen -> hardware/DroneSAR-C.kicad_pcb
  drc          ../tools/pcb_check.py: KiCad's design rules, unconnected items, parity with the schematic
  ground       ../tools/ground_check.py: loose ground, shunts' vias, ground beside and under each RF line, the launches, lines against the plan
  etch         ../tools/etch_check.py: no net held together by a touch, no two nets touching
  mask         ../tools/mask_check.py: a strip of solder mask the fab will keep (0.10 mm) between every two pads of different nets
  supplies     ../sim/supply_drop.py: what each supply loses in its copper; every load reached
  as laid      ../sim/as_laid.py: levels along the RF paths with the lines' lengths on the board
  under metal  ../tools/under_metal.py: nothing but ground, or copper under ink, below a connector's grounded metal; both boards
  heat plate   ../sim/plate.py: the amplifier's junction with the drawn plate, in the cases the design rests on
  lands        ../tools/check_lands.py: every footprint compared with its part, by JLCPCB's drawing (the release's report) or the maker's outline (gen/lands.json)
Steps that do not wait for each other run together. Those that need numpy, scipy or shapely run with EM_PYTHON (default: the "em" environment).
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


EM = os.environ.get("EM_PYTHON") or os.path.expanduser("~/.local/micromamba/envs/em/bin/python")


def script(*argv, py=sys.executable):
    def run():
        p = subprocess.run([py] + [os.path.join(HERE, "gen", argv[0])] + list(argv[1:]), capture_output=True, text=True)
        return p.returncode, (p.stdout + p.stderr).strip()
    return run


def lands():
    """JLCPCB's drawings are asked for by the release alone, so without one only its report is missing: say so, and leave the question to the release."""
    report = os.path.join(HERE, "mfg", "release", "FOOTPRINT_CHECK.txt")
    if not os.path.exists(report):
        return 0, "not asked: no release, so no report of JLCPCB's drawings. The release asks it"
    code, text = script("../../tools/check_lands.py", os.path.join(HERE, "hardware", "DroneSAR-C.kicad_pcb"), os.path.join(HERE, "gen", "lands.json"), "--report", report)()
    return code, text if code else text.split("\n")[0]


STAGES = [[("circuit", script("circuit.py")), ("stability", script("../../sim/if_stability.py")), ("interface", interface), ("footprints", script("footprints.py"))],
          [("geometry", script("../../tools/fp_geometry.py"))],
          [("schematic", script("draw.py")), ("lines", script("rfplan.py")), ("router", script("router.py", "--selftest"))],
          [("board", script("board.py"))],
          [("drc", script("../../tools/pcb_check.py")), ("ground", script("../../tools/ground_check.py", py=EM)), ("etch", script("../../tools/etch_check.py", py=EM)),
           ("mask", script("../../tools/mask_check.py", py=EM)),
           ("supplies", script("../../sim/supply_drop.py", py=EM)), ("as laid", script("../../sim/as_laid.py", py=EM)), ("lands", lands),
           ("under metal", script("../../tools/under_metal.py")), ("heat plate", script("../../sim/plate.py", py=EM))]]


def stale_release():
    """The files for the maker are made by hand (they ask the network for stock): say so when they are of another board than this one."""
    out = os.path.join(HERE, "mfg", "release")
    if not os.path.isdir(out):
        return ""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
    import release_age
    old = release_age.old("head", out, os.path.join(HERE, "hardware", "DroneSAR-C.kicad_pcb"))
    return "" if old == "" else "OLD    head/mfg/release: %s. Run head/mfg/make_release.py before sending anything" % (old or "it was not finished")


def main():
    t0 = time.time()
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    for stage in STAGES:
        if "--checks" in sys.argv:
            stage = [s for s in stage if s[0] not in ("schematic", "board")]
            if not stage:
                continue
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
    old = stale_release()
    if old:
        print("%-11s %s" % ("release", old))
    print("%.0f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
