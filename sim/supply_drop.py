#!/usr/bin/env python3
"""What each supply loses between its regulator and its loads, from the copper as it is laid: a resistor network of the finished board.

    ~/.local/micromamba/envs/em/bin/python sim/supply_drop.py [net]        exit 1 where a load loses more than LIMIT, or cannot be reached

Every layer's copper of the net (pours as filled, tracks, pads) is laid on squares of 0.1 mm, each square one sheet resistance to its neighbour; a via
joins the layers with its barrel's resistance. The source is held at 0 V, each load draws its current, and the network is solved. The currents are
the plan's estimates (sim/level_plan.py, docs/SYSTEM.md); the copper is at 60 C. The geometry comes from tools/copper_dump.py (KiCad's Python).
"""
import json
import os
import subprocess
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from matplotlib.path import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = 0.1                                              # mm
MOST = 1.0                                              # A in one via: a barrel of 0.25 mm with 18 um warms by some 20 K at 1 to 1.8 A (IPC-2221, by the reviewer of 2026-12-25)
RHO = 1.72e-8 * (1 + 0.0039 * 40)                       # ohm m at 60 C
THICK = {"F.Cu": 35e-6, "B.Cu": 35e-6}                  # m; the inner layers 15.2 um (gen/stack.py)
BARREL = RHO * 1.55e-3 / (np.pi * 0.25e-3 * 18e-6)      # a via's whole barrel, 18 um of plating (JLCPCB's figure for a mean): about 2 mohm
LIMIT = 0.05                                            # V
VIAS = []                                               # after solve(): [(A, x, y)] of every via, the fullest first
DENSEST = 2.0                                           # A/mm of inner copper, 15 um thick, all loads at once: as sim/digitizer_supply_drop.py asks. Not asked here until 2026-12-26
DENSE = []                                              # after solve(): [(A/mm, layer, x, y)], the most in the copper of each layer; the outer layers' halved, they are twice as thick
CROWD = lambda ref, pins: 1.5 if pins < 5 else 0.3      # mm round the middle of a source's or load's pad where the current crowds into the pad itself, whose size is the maker's (the power switches' are 2.4 mm long and 0.3 wide: half of that and 0.3); a ball's is small  # noqa: E731
# net: (where the current comes in, {load: amperes})
NETS = {
    "V6": (["J20.37", "J20.38", "J20.39"], {"U41": 0.85, "U42": 0.85}),
    "5V_PA": (["U41.1", "U41.20"], {"U12": 0.85}),
    "5V_RX": (["U42.1", "U42.20"], {"U22": 0.22, "U32": 0.22, "L2101": 0.09, "L3101": 0.09, "L401": 0.09, "U23": 0.012, "U24": 0.012, "U33": 0.012, "U34": 0.012,
                                    "U44": 0.06, "U45": 0.03, "U46": 0.03}),
    "3V3_D": (["U46.5"], {"U6": 0.02, "U11": 0.001, "U13": 0.001, "U15": 0.005}),
}


def solve(d, net):
    src, loads = NETS[net]
    layers = sorted({s["layer"] for s in d["shapes"]})
    nx, ny = int(d["w"] / STEP) + 1, int(d["h"] / STEP) + 1
    xs, ys = np.meshgrid(np.arange(nx) * STEP, np.arange(ny) * STEP)
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    on = {}
    for L in layers:
        m = np.zeros(nx * ny, bool)
        for s in d["shapes"]:
            if s["layer"] != L:
                continue
            for k, ring in enumerate(s["rings"]):
                q = np.array(ring)
                x0, y0, x1, y1 = q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()
                box = (pts[:, 0] >= x0 - 1e-6) & (pts[:, 0] <= x1 + 1e-6) & (pts[:, 1] >= y0 - 1e-6) & (pts[:, 1] <= y1 + 1e-6)
                idx = np.nonzero(box)[0]
                inside = idx[Path(q).contains_points(pts[idx], radius=1e-9)]
                m[inside] = (k == 0)
        on[L] = m
    num, n = {}, 0
    for L in layers:
        num[L] = np.full(nx * ny, -1)
        k = np.nonzero(on[L])[0]
        num[L][k] = np.arange(n, n + len(k))
        n += len(k)
    I, J, G = [], [], []

    def join(a, b, g):
        I.extend((a, b, a, b)); J.extend((b, a, a, b)); G.extend((-g, -g, g, g))           # noqa: E702
    for L in layers:
        g = THICK.get(L, 15.2e-6) / RHO
        a = num[L].reshape(ny, nx)
        for p, q in ((a[:, :-1], a[:, 1:]), (a[:-1], a[1:])):
            ok = (p >= 0) & (q >= 0)
            p, q = p[ok], q[ok]
            I.extend(np.concatenate([p, q, p, q])); J.extend(np.concatenate([q, p, p, q]))  # noqa: E702
            G.extend(np.concatenate([np.full(2 * len(p), -g), np.full(2 * len(p), g)]))
    at = lambda L, x, y: num[L][int(round(y / STEP)) * nx + int(round(x / STEP))]           # noqa: E731
    barrels = []
    for x, y in d["vias"]:
        nodes = [at(L, x, y) for L in layers if at(L, x, y) >= 0]
        for p, q in zip(nodes, nodes[1:]):
            join(p, q, 1 / BARREL)
            barrels.append((p, q, x, y))
    pins = {}
    for p in d["pads"]:
        k = [at(L, *p["at"]) for L in p["layers"] if L in num and at(L, *p["at"]) >= 0]
        if k:
            pins.setdefault(p["ref"] + "." + p["num"], []).extend(k)
    rhs = np.zeros(n)
    for ref, amps in loads.items():
        mine = [k for name, k in pins.items() if name.split(".")[0] == ref]
        assert mine, "%s has no pad on %s" % (ref, net)
        for k in mine:
            for q in k:
                rhs[q] -= amps / len(mine) / len(k)
    A = sp.csr_matrix((G, (I, J)), shape=(n, n))
    comp = sp.csgraph.connected_components(A, directed=False)[1]
    root = [q for name in src for q in pins[name]]
    lost = [ref for ref in loads for name, k in pins.items() if name.split(".")[0] == ref and comp[k[0]] not in {comp[q] for q in root}]
    keep = np.isin(comp, [comp[q] for q in root])
    A = A + sp.csr_matrix((np.full(len(root), 1e6), (root, root)), shape=(n, n))
    idx = np.nonzero(keep)[0]
    v = np.zeros(n)
    v[idx] = sl.spsolve(A[idx][:, idx].tocsc(), rhs[idx])
    VIAS[:] = sorted(((abs(v[p] - v[q]) / BARREL, x, y) for p, q, x, y in barrels), reverse=True)
    DENSE.clear()
    for L in layers:
        g, a = THICK.get(L, 15.2e-6) / RHO, num[L].reshape(ny, nx)
        va = np.where(a >= 0, v[a], np.nan)
        flow = []
        for ax in (0, 1):                               # through each square: the mean of what comes in and what goes out, along x and along y
            step = np.nan_to_num(np.diff(va, axis=ax)) * g
            flow.append((np.pad(step, [(1, 0) if k == ax else (0, 0) for k in (0, 1)]) + np.pad(step, [(0, 1) if k == ax else (0, 0) for k in (0, 1)])) / 2)
        j = np.hypot(*flow) / STEP / (2 if L in ("F.Cu", "B.Cu") else 1)
        for p in d["pads"]:
            if p["ref"] in loads or p["ref"] + "." + p["num"] in src:
                j[np.hypot(xs - p["at"][0], ys - p["at"][1]) < CROWD(p["ref"], sum(q["ref"] == p["ref"] for q in d["pads"]))] = 0
        k = int(np.argmax(j))
        DENSE.append((float(j.flat[k]), L, k % nx * STEP, k // nx * STEP))
    DENSE.sort(reverse=True)
    return {ref: min(v[q] for name, k in pins.items() if name.split(".")[0] == ref for q in k) for ref in loads}, lost


def main():
    want = sys.argv[1:] or list(NETS)
    if len(want) > 1:                                   # each net in a process of its own
        ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), n], stdout=subprocess.PIPE, text=True) for n in want]
        bad = 0
        for p in ps:
            print(p.communicate()[0], end="")
            bad |= p.returncode
        return bad
    net = want[0]
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import kienv
    out = os.path.join(ROOT, "head", "build", "copper_%s.json" % net)
    subprocess.run(kienv.python() + [os.path.join(ROOT, "tools", "copper_dump.py"), net, out], check=True, stderr=subprocess.DEVNULL)
    drop, lost = solve(json.load(open(out)), net)
    worst = min(drop, key=drop.get)
    amps = NETS[net][1]
    print("%-6s %.2f A: worst at %s, %.1f mV; %s" % (net, sum(amps.values()), worst, -1e3 * drop[worst],
                                                  ", ".join("%s %.1f" % (r, -1e3 * v) for r, v in sorted(drop.items(), key=lambda q: q[1])[1:5])))
    print("       the fullest vias: %s" % ", ".join("%.2f A at (%.1f, %.1f)" % q for q in VIAS[:3]))
    print("       the densest copper: %.2f A/mm on %s at (%.1f, %.1f)%s" % (*DENSE[0], "  TOO NARROW" if DENSE[0][0] > DENSEST else ""))
    asked = json.load(open(os.path.join(ROOT, "head", "build", "model.json"))).get("amps", {}).get(net, 0.0)
    if sum(amps.values()) < asked - 0.005:
        print("       TOO LITTLE ASKED: the circuit's own model gives this rail %.2f A" % asked)
        return 1
    if lost:
        print("       NOT REACHED: %s" % ", ".join(sorted(set(lost))))
    return 1 if DENSE[0][0] > DENSEST or lost or -drop[worst] > LIMIT or (VIAS and VIAS[0][0] > MOST) else 0


if __name__ == "__main__":
    sys.exit(main())
