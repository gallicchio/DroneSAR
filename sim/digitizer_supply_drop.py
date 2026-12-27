#!/usr/bin/env python3
"""What each supply of the digitizer loses between its regulator and its loads, from the copper as it is laid.

    ~/.local/micromamba/envs/em/bin/python sim/digitizer_supply_drop.py [net ...]       exit 1 where a load loses more than its limit, or cannot be reached

sim/supply_drop.py's network (squares of 0.1 mm, each via's barrel) on DroneSAR-D. The currents are those of the circuit's own power tree
(digitizer/gen/circuit.py, typical), shared among the parts of a net as LOADS says; the FPGA's are the estimates of docs/DIGITIZER.md. Computed, not measured.
The densest copper is held against 2 A/mm of inner copper (tools/neck_check.py's 0.5 mm an ampere) at the most amperes that file gives the net: what several gaps
side by side carry together, as between the FPGA's vias, no width of one gap says.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sim"), os.path.join(ROOT, "tools")]
import neck_check                                                       # noqa: E402
import supply_drop                                                      # noqa: E402

BOARD = os.environ.get("EM_BOARD") or os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
BUILD = os.path.join(ROOT, "digitizer", "build")
DENSEST = 2.0                                                           # A/mm of inner copper, 15 um thick
SOUTH = 8.0                                                             # the file's board begins at y = -8 (digitizer/gen/dplace.py)
# net: (where the current comes in, {load: A}, the most that may be lost, V)
NETS = {
    "VBAT": (["R102.2"], {"U1": 0.95}, 0.05),
    "V6": (["L1.2"], {"U2": 0.42, "U3": 0.09, "FB1": 1.5}, 0.05),
    "V6_S": (["FB1.2"], {"U7": 1.5}, 0.05),
    "V6H": (["U7.6"], {"J2": 1.5}, 0.06),
    "3V3": (["L2.2"], {"U10": 0.10, "U50": 0.07, "FB40": 0.13, "U4": 0.16, "U5": 0.04, "U6": 0.09, "FB30": 0.06, "D6": 0.13}, 0.05),
    "1V1": (["L3.2"], {"U10": 0.40}, 0.02),
    "1V8A": (["U4.5"], {"FB21": 0.08, "FB22": 0.08}, 0.02),
    "1V8D": (["U5.5"], {"U21": 0.012, "U22": 0.012, "U10": 0.01}, 0.02),
    "2V5": (["U6.5"], {"U10": 0.015, "FB20": 0.075}, 0.02),             # no plane: a track, routed
}


def main():
    names = sys.argv[1:] or list(NETS)
    if len(names) > 1:                                  # each rail in a process of its own, four at a time
        import concurrent.futures
        run = lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), n], capture_output=True, text=True)      # noqa: E731
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            done = list(ex.map(run, names))
        for p in done:
            print(p.stdout + (p.stderr if p.returncode and not p.stdout else ""), end="")
        return 1 if any(p.returncode for p in done) else 0
    import kienv
    bad = 0
    for net in names:
        src, loads, most = NETS[net]
        out = os.path.join(BUILD, "copper_%s.json" % net)
        subprocess.run(kienv.python() + [os.path.join(ROOT, "tools", "copper_dump.py"), net, out], check=True, stderr=subprocess.DEVNULL, env=dict(os.environ, EM_BOARD=BOARD))
        d = json.load(open(out))
        have = {p["ref"] for p in d["pads"]}
        assert set(loads) <= have, "%s: no pad of %s" % (net, sorted(set(loads) - have))
        for s in d["shapes"]:
            s["rings"] = [[[x, y + SOUTH] for x, y in r] for r in s["rings"]]
        d["vias"] = [[x, y + SOUTH] for x, y in d["vias"]]
        for p in d["pads"]:
            p["at"][1] += SOUTH
        d["w"], d["h"] = 100.0, 58.0 + SOUTH
        supply_drop.NETS[net] = (src, loads)
        drop, lost = supply_drop.solve(d, net)
        worst = min(drop, key=drop.get)
        print("%-5s %.2f A: worst at %s, %.1f mV of %.0f allowed; %s" % (net, sum(loads.values()), worst, -1e3 * drop[worst], 1e3 * most,
                                                                        ", ".join("%s %.1f" % (r, -1e3 * v) for r, v in sorted(drop.items(), key=lambda q: q[1])[1:6])))
        full = supply_drop.VIAS[:3]
        if full:
            print("      the fullest vias: %s%s" % (", ".join("%.2f A at (%.1f, %.1f)" % (a, x, y - SOUTH) for a, x, y in full), "  TOO MUCH FOR ONE" if full[0][0] > supply_drop.MOST else ""))
            bad |= full[0][0] > supply_drop.MOST
        k = max(1.0, neck_check.AMPS.get(net, 0.0) / sum(loads.values()))
        j, layer, x, y = supply_drop.DENSE[0]
        print("      the densest copper: %.2f A/mm on %s at (%.1f, %.1f) with %.2f A%s" % (j * k, layer, x, y - SOUTH, k * sum(loads.values()), "  TOO NARROW" if j * k > DENSEST else ""))
        bad |= j * k > DENSEST
        asked = json.load(open(os.path.join(ROOT, "digitizer", "build", "model.json"))).get("amps", {}).get(net, 0.0)
        if sum(loads.values()) < asked - 0.005:
            print("      TOO LITTLE ASKED: the circuit's own model gives this rail %.2f A" % asked)
            bad = 1
        if lost:
            print("      NOT REACHED: %s" % ", ".join(sorted(set(lost))))
        bad |= bool(lost) or -drop[worst] > most
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
