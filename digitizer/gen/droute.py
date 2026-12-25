#!/usr/bin/env python3
"""Route the digitizer with KiCadRoutingTools and keep the result in gen/routes.json, so that a build needs no router.

    python3 digitizer/gen/droute.py                every stage in order
    python3 digitizer/gen/droute.py pairs bus      these stages; the ones before them are kept as they are, the ones after them dropped
    python3 digitizer/gen/droute.py --log rest     the same, the router's whole output on the screen

Each stage starts from a board that dboard.py writes afresh: the planned copper and the earlier stages' routes, locked but for what MOVES names. What the
router adds is what is not locked in its answer. The router (MIT licence, github.com/drandyhaas/KiCadRoutingTools, commit f7229e7) is in build/kct, which git
ignores; how to set it up, and why each option: ECP5-white-rabbit's tools/ROUTER.md, whose route.py this follows.
"""
import fnmatch
import json
import math
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
import dstack as stack                                                  # noqa: E402
sys.path.append(BI.TOOLS)
import kienv                                                            # noqa: E402
from sexp import parse, kids, kid, val                                  # noqa: E402

KCT = os.path.join(BI.REPO, "build", "kct")
KEPT = os.path.join(HERE, "routes.json")
W = os.path.join(BI.ROOT, "build", "route")
X0, Y0 = 150.0, 100.0                                                   # dboard.py's ORIGIN
FINE = ["--escalation", "board", "--via-size", "0.45", "--via-drill", "0.25", "--grid-step", "0.05", "--fab-tier", "standard", "--clearance", "0.127"]
OUTER = ["--layers", "F.Cu", "B.Cu", "--layer-costs", "1", "1.5"]       # the fast ones: over a solid ground, never beside the supplies
ALL = ["--layers", "F.Cu", "In3.Cu", "B.Cu"]
ONE = ["--track-width", "0.15", "--class-track-widths"] + FINE + ["--keep-input-copper", "--max-iterations", "3000000"]


def pair(wg):
    return ["--track-width", str(wg[0]), "--diff-pair-gap", str(wg[1])] + FINE


RAILS = [n for n in stack.RAILS if not n.endswith("_SW")]
THIN = {"1V8A_A": "0.2", "1V8A_B": "0.2", "2V5_CLK": "0.2", "1V8_USB": "0.2", "3V3_USB": "0.2", "3V3_ETH": "0.2", "1V0": "0.2", "2V5": "0.2", "VBAT_H": "0.2"}
WIDE = ["--power-nets"] + RAILS + ["--power-nets-widths"] + [THIN.get(n, "0.3") for n in RAILS]
OTHER = re.compile("|".join(fnmatch.translate(n) for n in stack.RAILS + ["GND"]))
LAID = re.compile(r"^(ETH_[RT]X|PHY_|AD[AB]_|U2[12]_(D\d|OR)|FL_)")                         # what stages of our own lay: not the router's, however short
STAGES = {"rgmii": ("drgmii", None, None),                              # laid by plan: that file's plan(), no router
          "head": ("dhead", None, None),
          "pairs": ("route_diff.py", ["CLK50*"], OUTER + pair(stack.PAIR)),
          "base": ("route.py", ["I1?", "Q1?", "I2?", "Q2?", "I?_*", "Q?_*"], ["--layers", "F.Cu", "B.Cu", "--layer-costs", "1", "3"] + ONE),
          "leads": ("route.py", ["U21_D*", "U21_OR", "U22_D*", "U22_OR", "FL_*"], OUTER + ONE),      # the converters' pins to their resistors; the flash
          "near": ("route.py", lambda far: sorted(n for n, mm in far.items() if mm < 6 and not OTHER.match(n) and not LAID.match(n)), ALL + ONE),
          "bus": ("dbus", None, None),                                  # by the search that chooses their balls
          "rails": ("route.py", RAILS, ALL + ONE + WIDE + ["--layer-costs", "1.5", "1", "1", "--rip-existing-nets", "*"]),
          "rest": ("route.py", ["*", "!GND"], ALL + ONE + WIDE + ["--rip-existing-nets", "*"])}
MOVES = {"rails": ["near"], "rest": ["near", "rails"]}    # the stages whose copper this one may move; it then holds theirs too


def full(copper):
    """Without the nets that the router laid thinner than any class of this board: where it finds no way at the asked width it takes a narrower one, down to the fab's least,
    with the clearance to match, and says so only in its log. Those nets are left open for dslow.py, which keeps the width."""
    thin = {t[0] for t in copper["tracks"] if t[6] < stack.PAIR[0] - 1e-6}
    if thin:
        print("        laid too thin, and so left open: " + " ".join(sorted(thin)), flush=True)
    return {k: [q for q in v if q[0] not in thin] for k, v in copper.items()}


def num(e):
    return [float(x[1]) for x in e[1:]]


def reach(path):
    """net -> how far its pads lie apart, in mm: the longer side of the box round them."""
    doc, at = parse(open(path, encoding="utf-8").read())[0], {}
    for fp in kids(doc, "footprint"):
        x, y, turn = (num(kid(fp, "at")) + [0])[:3]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for pad in kids(fp, "pad"):
            n = kid(pad, "net")
            if n:
                a, b = num(kid(pad, "at"))[:2]
                at.setdefault(val(n, len(n) - 1), []).append((x + a * c + b * s, y - a * s + b * c))
    return {n: max(max(q[k] for q in v) - min(q[k] for q in v) for k in (0, 1)) for n, v in at.items() if len(v) > 1}


def new_copper(path):
    """Tracks and vias of the router's board that are not locked, in board millimetres."""
    doc = parse(open(path, encoding="utf-8").read())[0]
    names = {val(n): val(n, 2) for n in kids(doc, "net")}

    def net(e):
        v = val(kid(e, "net"))
        return names.get(v, v)

    def locked(e):
        k = kid(e, "locked")
        return "locked" in [x for x in e if isinstance(x, str)] or (k is not None and val(k) != "no")

    def xy(e):
        return round(float(val(e)) - X0, 4), round(float(val(e, 2)) - Y0, 4)
    out = {"tracks": [], "vias": []}
    for s in kids(doc, "segment"):
        if not locked(s):
            out["tracks"].append([net(s), val(kid(s, "layer")), *xy(kid(s, "start")), *xy(kid(s, "end")), float(val(kid(s, "width")))])
    for v in kids(doc, "via"):
        if not locked(v):
            out["vias"].append([net(v), *xy(kid(v, "at")), float(val(kid(v, "size"))), float(val(kid(v, "drill")))])
    out["tracks"].sort(key=str)
    out["vias"].sort(key=str)
    return out


def kicad_python():
    """KiCad's Python as one executable, for the router's exact zone fills."""
    path = os.path.join(W, "kicad_python.sh")
    with open(path, "w") as f:
        f.write("#!/bin/sh\nexec " + " ".join("'%s'" % x for x in kienv.python()) + ' "$@"\n')
    os.chmod(path, 0o755)
    return path


def write(kept):
    """routes.json, one track a line, so that a diff can be read."""
    with open(KEPT, "w") as f:
        f.write("{\n" + ",\n".join('"%s": {"tracks": [\n%s],\n"vias": [\n%s]%s}' % (s, ",\n".join(map(json.dumps, d["tracks"])), ",\n".join(map(json.dumps, d["vias"])),
                                                                                 ', "replaces": %s' % json.dumps(d["replaces"]) if "replaces" in d else "") for s, d in kept.items()) + "\n}\n")


def run(stage, loud, extra=None):
    kept = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    order = list(STAGES)
    script, nets, options = STAGES[stage]
    before = [s for s in order[:order.index(stage)] if s in kept]
    subprocess.run([sys.executable, os.path.join(HERE, "dboard.py"), "--router"] + [("+" if s in MOVES.get(stage, ()) else "") + s for s in before], check=True, stdout=subprocess.DEVNULL)
    a, b, log = os.path.join(W, "in.kicad_pcb"), os.path.join(W, stage + ".kicad_pcb"), os.path.join(W, stage + ".log")
    if os.path.exists(b):
        os.remove(b)
    if callable(nets):
        nets = nets(reach(a))
    if not script.endswith(".py"):
        import onenet
        onenet.dump(a)
        copper, lost = __import__(script).plan(onenet.Board)
        write(dict({s: kept[s] for s in before}, **{stage: {k: sorted(copper.new[k], key=str) for k in ("tracks", "vias")}}))
        print("%-7s %4d tracks, %3d vias; no way: %s" % (stage, len(copper.new["tracks"]), len(copper.new["vias"]), " ".join(lost) or "none"), flush=True)
        return
    env = dict(os.environ, PYTHONHASHSEED="0", KICAD_PLANE_FINALIZE="0", KICAD_PYTHON=kicad_python(), RAYON_NUM_THREADS="3", OMP_NUM_THREADS="3")
    cmd = ["nice", "-n", "19", os.path.join(KCT, ".venv", "bin", "python"), os.path.join(KCT, "py_router", script), a, b, "--nets"] + (extra or nets) + options
    t = time.time()
    with open(log, "w") as f:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=BI.REPO)
        for line in p.stdout:
            f.write(line)
            f.flush()
            if loud:
                sys.stdout.write(line)
        p.wait()
    if not os.path.exists(b):
        raise SystemExit("%s: the router wrote no board; see %s" % (stage, os.path.relpath(log, BI.REPO)))
    kept = {s: kept[s] for s in before}
    gone = MOVES.get(stage, [])
    kept[stage] = dict(full(new_copper(b)), **({"replaces": gone} if gone else {}))
    write(kept)
    print("%-7s %4d tracks, %3d vias, %4.0f s" % (stage, len(kept[stage]["tracks"]), len(kept[stage]["vias"]), time.time() - t), flush=True)
    for line in open(log):
        if re.search(r"^\s+(Diff pairs|Single-ended|SE fallback|Member-incomplete|Failed|Multi-point:|Unrouted)", line) or "FAILED:" in line:
            print("   ", line.strip()[:300], flush=True)


if __name__ == "__main__":
    os.makedirs(W, exist_ok=True)
    for s in [a for a in sys.argv[1:] if not a.startswith("--")] or list(STAGES):
        run(s, "--log" in sys.argv)
