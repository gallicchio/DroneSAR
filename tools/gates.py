#!/usr/bin/env python3
"""Every gate of both boards in one run, each with its number in the shared guide, side by side. It changes no board, sheet or release.

    python3 tools/gates.py [head|digitizer] [--prove]     about 20 s; --prove: the planted faults of each check as well, about two minutes. Exit 1 if one fails

Until 2026-12-26 the digitizer had no such run: its gates stood in a list of commands, and each was run when somebody thought of it. The neck check had never been asked of the head by its build, and
sim/plate.py had been failing unseen. **A check in tools/ that is neither here nor in ELSEWHERE, with where it is run, fails this one.** What the numbers mean: ai-pcb-design,
guide/verification/gates.md; what each board answers: head/docs/GATES.md and digitizer/docs/GATES.md.
"""
import concurrent.futures
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EM = os.path.expanduser(os.environ.get("EM_PYTHON") or "~/.local/micromamba/envs/em/bin/python")
C, D = "head/hardware/DroneSAR-C.kicad_pcb", "digitizer/hardware/DroneSAR-D.kicad_pcb"
CZ, DZ = "head/mfg/release/DroneSAR-C_gerbers.zip", "digitizer/mfg/release/DroneSAR-D_gerbers.zip"
CT, DT = "head/mfg/release/FOOTPRINT_CHECK.txt", "digitizer/mfg/release/FOOTPRINT_CHECK.txt"
# board, the guide's gates, what it asks, the command (a leading * is the python with numpy and shapely)
GATES = [
    ("head", "A1 A2 3 13 14", "circuit", "head/gen/circuit.py"), ("head", "14", "the amplifiers' stability", "sim/if_stability.py"),
    ("head", "5", "KiCad's rules, the sheets' nets", "tools/pcb_check.py"), ("head", "21 22 27 30 32", "ground, launches, RF lines", "*tools/ground_check.py"),
    ("head", "21 24 26 28 30 32 33", "RF parts, stitching, quiet lines", "*tools/rf_gates.py"),
    ("head", "35", "nets held by a touch", "*tools/etch_check.py"), ("head", "11 16 35", "supply necks and ways", "*tools/neck_check.py " + C),
    ("head", "16", "drop and density", "*sim/supply_drop.py"), ("head", "25", "RF paths as laid", "*sim/as_laid.py"), ("head", "15", "mask between pads, paste", "*tools/mask_check.py"),
    ("head", "mask", "mask as plotted", "*tools/mask_dams.py " + CZ), ("head", "34 35", "the plotted files", "*tools/plotted.py head"),
    ("head", "A4 8", "every footprint and its part", "tools/check_lands.py %s head/gen/lands.json --report %s" % (C, CT)), ("head", "17", "the amplifier's heat", "*sim/plate.py"),
    ("head", "17", "the board's heat", "*sim/thermal.py"), ("head", "9 17", "order notes", "tools/check_order_notes.py head/mfg/release/FABRICATION_NOTES.txt"),
    ("digitizer", "A1 A2 3 13 14", "circuit", "digitizer/gen/circuit.py"), ("digitizer", "14", "supplies", "sim/digitizer_power.py"),
    ("digitizer", "5", "KiCad's rules, the sheets' nets", "tools/pcb_check_d.py"), ("digitizer", "30 33", "ground, return vias, screws", "*tools/ground_check_d.py"),
    ("digitizer", "19", "lengths and pairs", "tools/net_lengths_d.py"), ("digitizer", "21 26 33", "the data sheets' layout rules", "*tools/layout_review_d.py"),
    ("digitizer", "11 16 35", "supply necks and ways", "*tools/neck_check.py " + D), ("digitizer", "16", "drop and density", "*sim/digitizer_supply_drop.py"),
    ("digitizer", "mask", "mask as plotted", "*tools/mask_dams.py " + DZ), ("digitizer", "34 35", "the plotted files", "*tools/plotted.py digitizer"),
    ("digitizer", "A4 8", "every footprint and its part", "tools/check_lands.py %s digitizer/gen/lands.json --report %s" % (D, DT)), ("digitizer", "17", "heat", "*sim/digitizer_thermal.py"),
    ("digitizer", "25", "the receivers' filters", "*sim/digitizer_frontend.py"), ("digitizer", "17", "a pack plugged in", "sim/plug_in.py"),
    ("digitizer", "2", "the FPGA's balls", "gateware/digitizer_pins.py"), ("digitizer", "9 17", "order notes", "tools/check_order_notes.py digitizer/mfg/release/FABRICATION_NOTES.txt"),
    ("both", "16 20", "copper balance, net classes", "*tools/balance_check.py"), ("both", "A3", "the socket on the pins", "tools/mate_check.py"), ("both", "metal", "under the connectors' metal", "tools/under_metal.py"),
    ("both", "23", "every PDF fills its page", "tools/fit_pdf.py check docs/DroneSAR-C_schematic.pdf docs/DroneSAR-D_schematic.pdf " + " ".join(
        "%s/mfg/release/%s_assembly_%s.pdf" % (b, n, s) for b, n in (("head", "DroneSAR-C"), ("digitizer", "DroneSAR-D")) for s in ("top", "bottom"))),
    ("both", "5 23", "what the sheets' boxes name", "tools/sheet_words.py"),
    ("both", "17", "are the releases current", "tools/release_age.py"),
]
PROOFS = [("head", "tools/prove_circuit.py"), ("head", "*tools/prove_checks.py"), ("head", "*tools/rf_gates.py --planted"), ("head", "*tools/plotted.py head --planted"), ("head", "*tools/mask_dams.py --planted " + CZ),
          ("digitizer", "tools/prove_digitizer.py"), ("digitizer", "*tools/plotted.py digitizer --planted"), ("digitizer", "gateware/digitizer_pins.py prove"),
          ("both", "tools/prove_lands.py"), ("both", "tools/sheet_words.py prove"), ("both", "*tools/neck_check.py prove")]
ELSEWHERE = {"sch_text_check.py": "both boards' draw.py", "check_order_notes.py": "", "prove_lands.py": "", "prove_circuit.py": "", "prove_digitizer.py": "", "prove_checks.py": ""}
SHOW = {"tools/release_age.py"}


def run(job):
    board, numbers, what, cmd = job
    t = time.time()
    argv = cmd.split()
    argv = [EM if argv[0].startswith("*") else sys.executable, os.path.join(ROOT, argv[0].lstrip("*"))] + argv[1:]
    p = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="2"))
    return job, p.returncode, (p.stdout + p.stderr).strip().split("\n"), time.time() - t


def main():
    a = sys.argv[1:]
    if set(a) - {"head", "digitizer", "--prove"}:
        sys.exit(__doc__)
    want = {x for x in a if x[0] != "-"} or {"head", "digitizer"}
    named = {os.path.basename(c.split()[0].lstrip("*")) for *_x, c in GATES} | {os.path.basename(c.split()[0].lstrip("*")) for _b, c in PROOFS} | set(ELSEWHERE)
    lost = sorted(f for f in os.listdir(os.path.join(ROOT, "tools")) if re.search(r"check|review|lengths|prove|plotted|under_metal|mask", f) and f.endswith(".py") and f not in named)
    jobs = [g for g in GATES if g[0] in want | {"both"}] + ([(b, "proof", "planted faults", c) for b, c in PROOFS if b in want | {"both"}] if "--prove" in a else [])
    bad = len(lost)
    slow = ("neck_check", "supply_drop", "plotted", "prove")                # started first, so that nothing long is left for the end
    order = sorted(jobs, key=lambda g: not any(s in g[3] for s in slow))
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        done = {g: (rc, out, t) for g, rc, out, t in ex.map(run, order)}
    for g in jobs:
        rc, out, t = done[g]
        stale = g[3] in SHOW and any("AGAIN" in x for x in out)
        bad += bool(rc)
        print("%-9s %-15s %-32s %s %5.1f s  %s" % (g[0], g[1], g[2], "FAILED" if rc and not stale else "OLD   " if stale else "ok    ", t, g[3].replace("*", "")[:60]))
        for x in (out[-12:] if rc else []):
            print("            " + x[:220])
    for f in lost:
        print("tools/%s is a check that nobody runs: put it into GATES, or into ELSEWHERE with the place that runs it" % f)
    print("%d gates%s, %d failed" % (len(jobs), " and proofs" if "--prove" in a else "", bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
