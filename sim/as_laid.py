#!/usr/bin/env python3
"""The RF paths of DroneSAR-C with their lines at the length they have on the board: levels, ripple over the sweep, spare branches.

    ~/.local/micromamba/envs/em/bin/python sim/as_laid.py        prints Markdown tables; exit 1 where a level leaves its window (5 s)

COMPUTED, NOT MEASURED. Every planned line of head/gen/rfplan.py is cut where a pad or another line meets it and solved as one circuit with the resistors
and capacitors that stand on it. Lines: impedance, loss and wavelength from head/gen/stack.py (a 2D field solution). An 0402 part is its value between two
pieces of line of 0.5 mm: with the ground opened under it, BenchRF's 3D solution has such a capacitor better than 38 dB at 6 GHz (its sim/aslaid/README.md). Before the ground was
opened under the receive jacks' diode and tap this circuit gave 10.7 dB for the two, the 3D solution (sim/field/groups.py, rx_none) 11.9.
A chip's pin is a 50 ohm load with the data sheet's return loss at an unknown phase: 400 draws; the middle and the 5th and 95th of 100 are given.
"""
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "head", "gen"), os.path.join(ROOT, "sim")]
import place as PL                                                      # noqa: E402
import rfplan as RP                                                     # noqa: E402
import stack                                                            # noqa: E402

FREQS = np.linspace(5.65e9, 5.925e9, 12)
DRAWS = 400
HALF = 0.5                                              # mm of line for each half of an 0402 part
Z_OPEN = 84.0                                           # ohm: a line, or a hanging part's pad, over an opening of rfplan.GROUPS; fitted by group_check()
SOLVED = {3.0e9: 29.6, 5.0e9: 26.0, 5.8e9: 24.4}         # dB of return loss of D20 and R1431 on their line, sim/field/groups.py rx_d
# pin: return loss in dB, where the figure is from
PORTS = {
    "FL1.3": (15.0, "DEA165538 data sheet: 12 least, 17 typical"), "U11.5": (15.0, "PE43711 data sheet, figure 7, read by eye"),
    "U1.4": (10.0, "estimate: the LMX2491's Fin has no figure"), "T21.1": (10.0, "HHM1907B1 data sheet: 10 least"),
    "T31.1": (10.0, "the same"), "U13.5": (12.0, "PE42442 data sheet, active port, near 6 GHz"), "U14.5": (20.0, "SKY13351 data sheet to 3 GHz: 25; less here"),
    "U14.1": (20.0, "the same"), "J3.1": (20.0, "estimate for jack and launch"), "J4.1": (20.0, "the same"),
    "FL20.1": (15.0, "DEA165538"), "FL30.1": (15.0, "DEA165538"), "J5.1": (15.0, "estimate for a cable on the MMCX"),
    "U12.13": (8.0, "QPA9501 data sheet, output, typical"), "FL2.1": (19.4, "LFCN-6000+ data sheet, 6 GHz: VSWR 1.24"), "FL2.3": (19.4, "the same"),
    "U13.22": (12.0, "PE42442 data sheet, active port, near 6 GHz"), "U13.14": (12.0, "the same"), "U13.11": (12.0, "the same"),
    "J1.1": (20.0, "estimate for jack and launch, and a matched antenna"), "J2.1": (20.0, "the same"),
}
CDIODE = 0.15e-12                                       # SP3522-01ETG, typical at 3 GHz


def value(s):
    s = s.split()[0]
    if "R" in s or s[-1:] == "k":
        return "R", float(s.replace("R", ".").rstrip(".")) if "R" in s else 1e3 * float(s[:-1])
    u = {"p": 1e-12, "n": 1e-9}[next(c for c in s if c in "pn")]
    a = s.replace("p", ".").replace("n", ".").rstrip(".")
    return "C", float(a) * u


def split(a, b):
    """[(mm from a, ohm), ..., (None, ohm)]: a straight piece of line, cut where it enters or leaves an opening of rfplan.GROUPS."""
    L = math.dist(a, b)
    ts = {0.0, L}
    for _, (x0, y0, x1, y1) in RP.GROUPS:
        for u, lo, hi in ((0, x0, x1), (1, y0, y1)):
            d = (b[u] - a[u]) / L
            for w in (lo, hi):
                if abs(d) > 1e-6 and 0.05 < (w - a[u]) / d < L - 0.05:
                    ts.add((w - a[u]) / d)
    ts = sorted(ts)
    out = []
    for s, t in zip(ts, ts[1:]):
        m = [a[u] + (b[u] - a[u]) / L * (s + t) / 2 for u in (0, 1)]
        over = any(x0 < m[0] < x1 and y0 < m[1] < y1 for _, (x0, y0, x1, y1) in RP.GROUPS)
        z = Z_OPEN if over else stack.LINE_Z0
        if out and out[-1][1] == z:                     # the box's edge drawn on past its corner cut nothing
            out.pop()
        out.append((None if t == ts[-1] else t, z))
    return out


class Net:
    def __init__(self):
        self.n, self.name, self.lines, self.parts, self.ends = 0, {}, [], [], {}

    def node(self, key):
        if key not in self.name:
            self.name[key] = self.n
            self.n += 1
        return self.name[key]

    def build(self, nets, refs):
        """The lines of `nets`, cut at the pads and at each other's ends; the two-pin parts `refs` between them; every pin named ref.num."""
        C = RP._C
        for net in nets:
            lines = [ln for ln in RP.LINES if ln[0] == net]
            pads = [("%s.%s" % (r, k), PL.pin(r, str(k))) for r, p in C.parts.items() for k, n in p.net.items() if n == net and r in PL.P]
            cuts = [tuple(q) for ln in lines for q in (ln[2][0], ln[2][-1])]
            via = {}                                    # ends that lie over each other are one node, whatever their layer
            for _, layer, pts, w in lines:
                on = []
                s = 0.0
                for a, b in zip(pts, pts[1:]):
                    L = math.dist(a, b)
                    for q in cuts + [p[1] for p in pads]:
                        t = max(0.0, min(1.0, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / L / L))
                        c = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                        if math.dist(q, c) < 0.35:
                            on.append((round(s + t * L, 3), c))
                    s += L
                on = sorted(on)
                last = None
                for pos, c in on:
                    k = next((v for q, v in via.items() if math.dist(q, c) < 0.2), None)
                    if k is None:
                        k = self.node((net, round(c[0], 2), round(c[1], 2)))
                        via[c] = k
                    if last and pos - last[0] > 0.02 and k != last[1]:
                        cuts_ = split(last[2], c)           # an opening is crossed on a straight piece; elsewhere there is one piece, bends and all
                        assert len(cuts_) == 1 or abs(math.dist(last[2], c) - (pos - last[0])) < 0.02, "a line bends inside an opening"
                        done, at = 0.0, last[1]
                        for part, z in cuts_:
                            end = pos - last[0] if part is None else part
                            m = k if part is None else self.node((net, "cut", round(c[0], 3), round(c[1], 3), round(part, 3)))
                            self.lines.append((at, m, end - done, z))
                            done, at = end, m
                    last = (pos, k, c)
            for name, q in pads:
                near = min(via, key=lambda v: math.dist(v, q))
                assert math.dist(near, q) < (3.0 if name[0] == "J" else 0.6), "%s is %.2f mm from its line" % (name, math.dist(near, q))
                self.ends[name] = via[near]
        for r in refs:
            p = C.parts[r]
            kind, v = ("C", CDIODE) if p.value.startswith("SP3522") else value(p.value)
            a, b = (self.ends.get("%s.%s" % (r, k)) if n != "GND" else -1 for k, n in sorted(p.net.items(), key=lambda t: str(t[0])))
            z = Z_OPEN if any(r in name.split(" and ") for name, _ in RP.GROUPS) else stack.LINE_Z0
            self.parts.append((a, b, kind, v, z))

    def solve(self, f, source, gammas):
        """Voltage at each node for 1 V behind the source's impedance (matched power 1/200 W), over the draws."""
        n = self.n + 2 * len(self.parts)
        Y = np.zeros((DRAWS, n, n), complex)
        w = 2 * math.pi * f
        loss = np.interp(f, sorted(stack.LINE_LOSS), [stack.LINE_LOSS[k] for k in sorted(stack.LINE_LOSS)]) / 8.686
        eff = np.interp(f, sorted(stack.LINE_EEFF_AT), [stack.LINE_EEFF_AT[k] for k in sorted(stack.LINE_EEFF_AT)])
        g = loss + 1j * w * math.sqrt(eff) / 2.998e11

        def line(a, b, mm, z0=stack.LINE_Z0):
            y, m = 1 / (z0 * np.tanh(g * mm)), -1 / (z0 * np.sinh(g * mm))
            Y[:, a, a] += y; Y[:, b, b] += y; Y[:, a, b] += m; Y[:, b, a] += m              # noqa: E702
        for a, b, mm, z in self.lines:
            line(a, b, mm, z)
        for k, (a, b, kind, v, z) in enumerate(self.parts):
            y = 1 / v if kind == "R" else 1j * w * v
            p, q = self.n + 2 * k, self.n + 2 * k + 1
            Y[:, p, p] += y; Y[:, q, q] += y; Y[:, p, q] -= y; Y[:, q, p] -= y              # noqa: E702
            for e, i in ((a, p), (b, q)):
                if e == -1:
                    Y[:, i, i] += 1e4
                else:
                    line(e, i, HALF, z)
        cur = np.zeros((DRAWS, n), complex)
        for name, gam in gammas.items():
            k = self.ends[name]
            z = 50 * (1 + gam) / (1 - gam)
            Y[:, k, k] += 1 / z
            if name == source:
                cur[:, k] = (1 - gam) / 50              # a wave source of 50 ohm with this reflection
        return np.linalg.solve(Y, cur[..., None])[..., 0]


def run(title, nets, refs, source, sinks, open_pins=(), rng=np.random.default_rng(1)):
    """{sink: (5th, middle, 95th of the gain in dB, ripple over the sweep: middle, 95th)}: power into the pin's own 50 ohm over the source's available power."""
    N = Net()
    N.build(nets, refs)
    ports = {p: PORTS[p] for p in PORTS if p in N.ends and p not in open_pins}
    gam = {p: 10 ** (-rl / 20) * np.exp(2j * math.pi * rng.random(DRAWS)) for p, (rl, _) in ports.items()}
    got = {s: [] for s in sinks}
    for f in FREQS:
        V = N.solve(f, source, gam)
        for s in sinks:
            a = V[:, N.ends[s]] / (1 + gam[s])          # the wave that goes into the pin
            got[s].append(20 * np.log10(np.abs(a) * 2))
    out = {}
    print("\n**%s**: %d pieces of line, %.1f mm; %d parts\n\n| to | 5th, middle, 95th of 100, dB | ripple over 275 MHz, middle and 95th, dB |\n|---|---|---|"
          % (title, len(N.lines), sum(x[2] for x in N.lines), len(N.parts)))
    for s in sinks:
        G = np.array(got[s])
        q = np.percentile(G, (5, 50, 95))
        r = np.percentile(G.max(0) - G.min(0), (50, 95))
        out[s] = (*q, *r)
        print("| %s | %.1f, %.1f, %.1f | %.1f, %.1f |" % (s, *q, *r))
    return out


def group_check():
    """The circuit of the parts on receive jack 1's line against its 3D solution: how far this page's shorthand can be trusted, dB at each frequency."""
    N = Net()
    N.build(["ANT_R1", "CAL_1"], ["D20", "R1431", "R1421"])
    out = []
    for f, want in sorted(SOLVED.items()):
        z = stack.LINE_Z0
        zero = (z - 50) / (z + 50) * np.ones(DRAWS)
        V = N.solve(f, "J3.1", {"J3.1": zero, "FL20.1": zero})[0]
        i = (1 - zero[0]) / 50
        v = V[N.ends["J3.1"]]
        s11 = 2 * v / (i * z) - 1                       # a current source with z beside it: v = i z / 2 when matched
        out.append((f, want, -20 * math.log10(abs(s11))))
    return out


def main():
    import level_plan as LP
    bad = []
    if RP.GROUPS:
        for f, want, got in group_check():
            print("Parts on a receive jack's line, %.1f GHz: return loss %.1f dB in 3D, %.1f by this page's circuit." % (f / 1e9, want, got))
            bad += ["the circuit of the receive jack's parts is %.1f dB off its 3D solution" % abs(got - want)] * int(f > 5e9 and abs(got - want) > 3)
        print()
    spine = ["SYN", "SYN_J", "FIN_T", "STAR_41", "STAR_42", "TX_A", "TX_B", "LO", "LO_1", "LO_2"]
    parts = ["R501", "R502", "R503", "R411", "R412", "R413", "R421", "R422", "R423", "R1101", "R1102", "R1103", "C501"]
    nets = spine + ["FIN"]
    line = sum(s[1] for s in LP.SYNTH[1:4])             # pad, buffer, filter
    line = min(LP.SYNTH[0][1] + LP.SYNTH[1][1] + LP.SYNTH[2][1], LP.LNA_P1) + LP.SYNTH[3][1]
    print("The synthesizer's level after its filter: %.1f dBm (sim/level_plan.py)." % line)
    for what, opened in (("bench jack empty", ("J5.1",)), ("a 50 ohm cable on the bench jack", ())):
        r = run("From the filter FL1 to its four users, " + what, nets, parts, "FL1.3", ["U1.4", "T21.1", "T31.1", "U11.5"], opened)
        lo = [line + r[t][k] - 0.8 for t in ("T21.1", "T31.1") for k in (0, 1, 2)]
        fin = [line + v for v in r["U1.4"][:3]]
        pa = [line + v - 2.4 for v in r["U11.5"][:3]]
        print("\nAt the demodulators' LO pins %.1f to %.1f dBm (data sheet: -6 to +6); at Fin %.1f to %.1f dBm (-5 to +5); at the PA's input, attenuator at 0 dB,"
              " %.1f to %.1f dBm (limit +5)." % (min(lo), max(lo), fin[0], fin[2], pa[0], pa[2]))
        bad += ["LO"] * int(min(lo) < -6 or max(lo) > 6) + ["Fin"] * int(fin[0] < -5 or fin[2] > 5) + ["PA input"] * int(pa[2] > 5)
    for jack, fl, d, tap in (("J3.1", "FL20.1", "D20", 1), ("J4.1", "FL30.1", "D30", 2)):
        nets = ["ANT_R%d" % tap, "CAL_%d" % tap]
        r = run("Receive jack %s to its filter" % jack[:2], nets, [d, "R143%d" % tap, "R142%d" % tap], jack, [fl])
        bad += ["%s: %.1f dB before the filter" % (jack, r[fl][1])] * int(r[fl][1] < -0.6)
    # The way out. A chip's own loss is its line in the level plan; here is what the copper between them takes, and what their reflections do to each other over it. Every pad counts
    # as a piece of line: that this is so is gate 36's to say (tools/rf_gates.py), and the field solve's (docs/reviews/2026-12-28-field.md).
    way = [("The amplifier to the harmonic filter", ["PA_OUT", "PA_F"], ["C1209"], "U12.13", "FL2.1"), ("The harmonic filter to the four-way switch", ["TX_SW"], ["R1301"], "FL2.3", "U13.22"),
           ("The four-way switch to jack H", ["TX_H", "ANT_H"], ["C1303", "R1303"], "U13.14", "J1.1"), ("The four-way switch to jack V", ["TX_V", "ANT_V"], ["C1304", "R1304"], "U13.11", "J2.1")]
    got = {b: run(title, nets, refs, a, [b])[b] for title, nets, refs, a, b in way}
    plan = next(s[1] for s in LP.TX if s[0] == "line and jack")
    for jack in ("J1.1", "J2.1"):
        q = [got["FL2.1"][k] + got["U13.22"][k] + got[jack][k] for k in (0, 1, 2)]
        print("\nThe copper from the amplifier to jack %s: %.1f dB in the middle, %.1f to %.1f; the level plan has %.1f for line and jack." % ("HV"[jack == "J2.1"], q[1], q[0], q[2], plan))
        bad += ["the way out to %s takes %.1f dB, 0.6 more than the plan" % (jack, q[1])] * int(q[1] < plan - 0.6)
    cal = ["TX_LOAD", "LOAD_A", "LOAD_B", "CAL_A", "CAL_B", "CAL_C", "CAL_D", "STAR_141", "CAL_1", "CAL_2", "ANT_R1", "ANT_R2"]
    # the switch U14 between its pins 5 and 1 is a short piece with 0.5 dB, added below
    r1 = run("Calibration, the PA's load to the switch", cal[:5], ["R1401", "R1402", "R1403", "R1405", "R1406", "R1407", "C1401"], "U13.5", ["U14.5"])
    r2 = run("Calibration, the switch to the receive filters", cal[5:], ["C1403", "R1411", "R1412", "R1413", "R1421", "R1422", "R1431", "R1432", "D20", "D30"],
             "U14.1", ["FL20.1", "FL30.1"])
    for s in ("FL20.1", "FL30.1"):
        print("\nFrom the transmit switch to %s: %.1f dB in the middle." % (s, r1["U14.5"][1] - 0.5 + r2[s][1]))
    for b in bad:
        print("OUT OF ITS WINDOW: " + b)
    print("\nRF paths as laid: %d figures out of their windows" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
