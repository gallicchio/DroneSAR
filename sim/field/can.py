#!/usr/bin/env python3
"""Does an amplifier under its shield's cover hear itself? The whole shield solved in 3D (openEMS) with the board's own copper: the frame with its notches, the cover, the
parts' bodies, 50 ohm at every RF pin. COMPUTED, NOT MEASURED. docs/reviews/2026-12-28-field.md, section 3.5, has what it showed.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY sim/field/can.py run tx|rx|syn [open] [bare] [ns=12] [dry]     one run: the amplifier's INPUT pin is driven (about an hour on six threads; ns=4 is enough). open: the frame without its cover; bare: no parts in it
                                     sheet=0.3,efg3: absorber of that thickness under the cover, a material of SHEETS (ns=2.6 is enough); drive=2: another port driven, to see that the way back is the same both ways
    $PY sim/field/can.py show tx|rx|syn [the same words]               the way back from each pin to the amplifier's input, the box's rings, and the loop's gain with the amplifier's own

Why: a cover makes a box, and a box rings (sim/can_modes.py, by a formula and a guess about the parts). An amplifier whose output reaches its own input with less loss than it has gain is an
oscillator, and it may oscillate where nobody looks: at the ring, outside the band, as soon as the cover is on.

By reciprocity what comes from the output to the input is what goes from the input to the output: one run, driven at the input, gives the way back from every other pin.
The field model has no losses; a box without loss would ring for ever. The air under the cover is given a conductivity that stands for all of them, so that a mode's quality without the pins is
Q0 = w e0 / kappa. The run is stopped after some nanoseconds; what is left is a few dying tones, whose pitch and decay are fitted (matrix pencil) and carried on to the end, with the same loss or
another (show prints three: as run, 300, and 2200, which is about the most the metal and the parts allow: best_quality).
The solve ends every line in 50 ohm. with_filter() puts the harmonic filter's own reflection there, which matters: at the ring it adds up to 5 dB to the way back.
    $PY sim/field/can.py table                                     the report's tables from the stored runs, and can_loop.json, which the tutorials read
    $PY sim/field/can.py compare tx [sheet=0.1,efg3] [drive=2]        what the ground vias did that the mesh had lost in the runs before 2026-12-29
    $PY sim/field/can.py test                                      that fit on made-up signals whose tones are known (a second)
"""
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fieldmodel as FM                                                 # noqa: E402  (sets the paths)
import stretches as ST                                                  # noqa: E402

E0 = 8.8541878e-12
Q_RUN = 600.0                                                           # the loss that is put in the run, as a quality at 6.5 GHz
KAPPA = 2 * np.pi * 6.5e9 * E0 / Q_RUN
# bodies: (reference, length along x, along y, height, dielectric constant or None for metal), and what metal a package's floor has: from the packages' drawings, heights at most
QFN = lambda r, s, h, ep: [(r, s, s, 0.0, h, 4.0), (r, ep, ep, 0.0, 0.2, None)]                    # noqa: E731
# Magnetic absorber, rubber full of iron powder, stuck under a cover: (permittivity, its loss tangent, permeability, its lossy part) near 7 GHz.
# "iron70": measured, 70 % iron by mass: Gama and Rezende, J. Aerosp. Technol. Manag. 2 (2010) 59, doi 10.5028/jatm.2010.02015962, figures 2 and 3, read by eye.
# What a sheet under the cover does goes by its lossy permeability times its thickness: 1/Q = mu'' t / h. 0.5 mm of iron70 in a box 6 mm high: Q = 18, by this and in the solve.
# "efg3": the one to buy, KEMET's Flex Suppressor EFG3, 0.1 to 0.3 mm with adhesive: permeability at 7 GHz read by eye from its data sheet (KEM_FS8004), 6 and 11 (12.5 at 6 GHz, 8.5 at 10). Its permittivity is not
# printed and hardly matters under a metal cover, where the electric field stands upright and is weak in it: 50 is a guess.
SHEETS = {"iron70": (6.9, 0.02, 1.5, 0.65), "efg3": (50.0, 0.05, 6.0, 11.0)}
CANS = {
    "tx": dict(frame="SH1", drive=1, res=(0.15, 0.4, 0.6),
               ports={1: ("pad", "U12", "3"), 2: ("pad", "U12", "13"), 3: ("plane", "FL2", "1", (18.65, 21.40)), 4: ("plane", "FL2", "3", (18.65, 18.80)),
                      5: ("pad", "U13", "22"), 6: ("pad", "U13", "14"), 7: ("pad", "U13", "11"), 8: ("pad", "U11", "14"), 9: ("pad", "U11", "5")},
               names={1: "amplifier's input pin", 2: "amplifier's output pin", 3: "filter, amplifier side", 4: "filter, switch side", 5: "switch, common pin", 6: "switch, H pin",
                      7: "switch, V pin", 8: "attenuator's output pin", 9: "attenuator's input pin"},
               focus=[(16.4, 12.6, 20.4, 16.6), (17.8, 17.9, 19.6, 22.3), (19.8, 24.1, 28.6, 25.1), (29.2, 28.9, 34.0, 30.0)],
               bodies=QFN("U11", 4, 0.9, 2.7) + QFN("U12", 4, 0.85, 2.7) + QFN("U13", 4, 0.9, 2.7) + [("FL2", 1.6, 3.2, 0.0, 0.94, 7.0), ("U52", 3, 3, 0.1, 1.1, 4.0),
                      ("C1204", 2.0, 1.25, 0.0, 1.25, None), ("C1206", 2.0, 1.25, 0.0, 1.25, None)],
               only={"PA_IN", "PA_OUT", "PA_F", "TX_SW", "TX_H", "TX_V", "TX_C", "TX_B", "TX_A"}),
    # driven: receiver 1's amplifier, its input. What comes from receiver 2's output is the one channel's echo in the other's.
    "rx": dict(frame="SH3", drive=1, res=(0.15, 0.4, 0.6),
               ports={1: ("pad", "U21", "2"), 2: ("pad", "U21", "7"), 3: ("plane", "FL20", "3"), 4: ("plane", "FL20", "1"), 5: ("plane", "T20", "1"), 6: ("pad", "U22", "22"),
                      7: ("pad", "U22", "21"), 8: ("pad", "U31", "2"), 9: ("pad", "U31", "7"), 10: ("plane", "T30", "1"), 11: ("pad", "U32", "22"), 12: ("pad", "U32", "21"),
                      13: ("plane", "T21", "1"), 14: ("plane", "T20", "2"), 15: ("plane", "T20", "3"), 16: ("plane", "T30", "2"), 17: ("plane", "T30", "3"), 18: ("plane", "FL30", "3")},
               names={1: "amplifier 1's input pin", 2: "amplifier 1's output pin", 3: "filter 1, amplifier side", 4: "filter 1, jack side", 5: "balun 1, single side", 6: "mixer 1, RF pin P",
                      7: "mixer 1, RF pin N", 8: "amplifier 2's input pin", 9: "amplifier 2's output pin", 10: "balun 2, single side", 11: "mixer 2, RF pin P", 12: "mixer 2, RF pin N",
                      13: "oscillator's balun 1", 14: "balun 1, leg P", 15: "balun 1, leg N", 16: "balun 2, leg P", 17: "balun 2, leg N", 18: "filter 2, amplifier side"},
               focus=[(76.8, 10.6, 81.2, 12.6), (84.4, 10.6, 91.6, 12.4), (76.8, 28.6, 81.2, 30.6), (84.4, 28.6, 91.6, 30.4)],
               bodies=QFN("U21", 2, 0.85, 0.9) + QFN("U31", 2, 0.85, 0.9) + QFN("U22", 4, 0.85, 2.1) + QFN("U32", 4, 0.85, 2.1)
                      + [b for u in ("U23", "U24", "U33", "U34") for b in QFN(u, 3, 1.0, 1.6)]
                      + [(u, 1.6, 0.8, 0.0, 0.6, 7.0) for u in ("FL20", "FL30")] + [(u, 0.65, 0.5, 0.0, 0.4, 7.0) for u in ("T20", "T21", "T30", "T31")]
                      + [(u, 1.6, 0.8, 0.0, 0.8, None) for u in ("C2301", "C2302", "C2401", "C2402", "C3301", "C3302", "C3401", "C3402")],
               only={"ANT_R1", "RX1_F", "LNA21_I", "LNA21_O", "RX1_A", "RX1_BP", "RX1_BN", "RX1_P", "RX1_N", "ANT_R2", "RX2_F", "LNA31_I", "LNA31_O", "RX2_A", "RX2_BP", "RX2_BN", "RX2_P",
                     "RX2_N", "LO", "LO_1", "LO_2"}),
    # driven: the buffer after the oscillator, its input
    "syn": dict(frame="SH2", drive=1, res=(0.15, 0.4, 0.6),
                ports={1: ("pad", "U4", "2"), 2: ("pad", "U4", "7"), 3: ("plane", "FL1", "1"), 4: ("plane", "FL1", "3"), 5: ("pad", "U2", "16")},
                names={1: "buffer's input pin", 2: "buffer's output pin", 3: "filter, buffer side", 4: "filter, star side", 5: "oscillator's output pin"},
                focus=[(45.2, 13.2, 46.6, 24.0), (45.0, 24.0, 49.8, 27.6)],
                bodies=QFN("U4", 2, 0.85, 0.9) + QFN("U2", 4, 0.9, 2.6) + QFN("U1", 4, 0.8, 2.7) + [("U3", 3.9, 4.9, 0.1, 1.75, 4.0), ("FL1", 1.6, 0.8, 0.0, 0.6, 7.0),
                       ("U44", 1.6, 2.9, 0.1, 1.45, 4.0), ("U45", 1.6, 2.9, 0.1, 1.45, 4.0), ("C302", 1.6, 0.8, 0.0, 0.8, None)],
                only={"VCO", "BUF_IN", "LNA4_I", "LNA4_O", "BUF_OUT", "SYN", "FB_RF", "TX_A", "LO"}),
}


class Can(FM.Window):
    """A window with a shield round it: the air inside has a loss, and the parts that are not on an RF line stand there as blocks."""
    loss, blocks, zmore = None, (), ()

    def key(self):
        import hashlib
        return hashlib.sha1((super().key() + json.dumps([self.loss, self.blocks] + ([self.zmore[:2]] if self.zmore else []))).encode()).hexdigest()[:10]

    def build(self, CSX, FDTD, excite):
        Z = FM.ZF1
        if self.loss:
            a, b, k = self.loss
            CSX.AddMaterial("lossyair", epsilon=1.0, kappa=k).AddBox([a[0], a[1], Z], [b[0], b[1], Z + b[2]], priority=3)
        met = CSX.AddMetal("bodymetal")
        for i, (a, b, er) in enumerate(self.blocks):
            if isinstance(er, str):
                e1, tan_e, m1, m2 = SHEETS[er]
                w = 2 * np.pi * 7e9
                p = CSX.AddMaterial("body%d" % i, epsilon=e1, mue=m1, kappa=w * E0 * e1 * tan_e, sigma=w * 4e-7 * np.pi * m2)      # openEMS's sigma: the magnetic loss, ohm/m
            else:
                p = met if er is None else CSX.AddMaterial("body%d" % i, epsilon=er)
            p.AddBox([a[0], a[1], Z + a[2]], [b[0], b[1], Z + b[2]], priority=33 if er is None else 25)       # under the walls (36) and the ports (50), over the air
        return super().build(CSX, FDTD, excite)


def window(name, opened=False, bare=False, drive=None, sheet=None, tied=None):
    """tied: every ground via in the model, those that no mesh line meets as wires on the nearest one. Until 2026-12-29 the shields were solved without them (38 of the transmitter's 259 were not there,
    56 of the receivers' 283, 43 of the synthesizer's 180) and nobody knew. None: the run with all of them if it is stored, else the older one. New runs have them all."""
    if tied is None:
        w = window(name, opened, bare, drive, sheet, True)
        old = window(name, opened, bare, drive, sheet, False)
        return old if os.path.exists(old.file(old.drive)) and not (os.path.exists(w.file(w.drive)) and load(w)[1][-1] > 2.5e-9) else w      # shorter than that and the dying tones cannot be fitted
    c = CANS[name]
    B, V, h = ST.board()
    x0, y0, x1, y1, hf = ST.FRAMES[c["frame"]]
    rect = (x0 - 1.0, y0 - 1.0, x1 + 1.0, y1 + 1.0)
    w = Can(B, "can_" + name, rect, c["ports"], focus=c["focus"], floor="In2.Cu", res=c["res"], parts=V, air=hf + 2.4, only=c["only"])
    w.zair = 0.5
    w.tied = tied
    w.name += ("_open" if opened else "") + ("_bare" if bare else "")
    w.sheets = ST.walls(B, [c["frame"]], rect, lid=not opened)
    if not opened:
        w.loss = [[x0, y0], [x1, y1, hf], KAPPA]
    out = []
    for ref, lx, ly, z0, z1, er in ([] if bare else c["bodies"]):
        ps = [p["shape"].bounds for p in w.W.pads if p["ref"] == ref]
        cx, cy = (min(p[0] for p in ps) + max(p[2] for p in ps)) / 2, (min(p[1] for p in ps) + max(p[3] for p in ps)) / 2
        out.append(([round(cx - lx / 2, 3), round(cy - ly / 2, 3), z0], [round(cx + lx / 2, 3), round(cy + ly / 2, 3), z1], er))
    if sheet:                                           # an absorber on the cover's inner side: its thickness, and the material by name
        t, m = sheet
        out.append(([round(x0 + 0.6, 3), round(y0 + 0.6, 3), round(hf - t, 3)], [round(x1 - 0.6, 3), round(y1 - 0.6, 3), hf], m))
        w.loss[1][2] = round(hf - t, 3)
        w.zmore = (round(hf - t, 3), round(hf - t / 2, 3), round(hf, 3))
        w.zfine = (hf - t, hf, t / 2)
        w.name += "_%s%02.0f" % (m, 10 * t)
    w.blocks = tuple(out)
    w.board, w.drive, w.names = h, drive or c["drive"], c["names"]
    return w


def run(w, ns=12.0, threads=6, dry=False, f_max=10e9):
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    os.makedirs(FM.RAW, exist_ok=True)
    sim = os.path.join(FM.TMP, "%s_%d" % (w.name, os.getpid()))
    shutil.rmtree(sim, ignore_errors=True)
    os.makedirs(sim)
    FDTD = openEMS(NrTS=10 ** 8, EndCriteria=1e-7, MaxTime=ns * 1e-9)
    FDTD.SetGaussExcite(f_max / 2, f_max / 2, dc_free=True)
    FDTD.SetBoundaryCond(["PML_%d" % FM.NPML] * 4 + ["PEC", "PML_%d" % FM.NPML])
    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    ports, info = w.build(CSX, FDTD, w.drive)
    if dry:
        shutil.rmtree(sim, ignore_errors=True)
        return info
    t = time.time()
    FDTD.Run(sim, cleanup=True, numThreads=threads, verbose=0)
    f = np.arange(1e9, 10.001e9, 0.05e9)
    out = {}
    for m, p in ports.items():
        p.CalcPort(sim, f)
        sg = -1 if w.P[m]["kind"] == "pad" else 1
        out["u%d" % m], out["i%d" % m], out["t%d" % m] = sg * np.asarray(p.ut_tot), sg * np.asarray(p.it_tot), np.asarray(p.u_data.ui_time[0])
        out["ti%d" % m] = np.asarray(p.i_data.ui_time[0])
    info.update(seconds=round(time.time() - t), name=w.name, key=w.key(), ns=ns, q_run=Q_RUN, board=w.board, samples=len(out["t%d" % w.drive]))
    out = {k: np.asarray(v, "f8" if k[0] == "t" else "f4") for k, v in out.items()}
    np.savez_compressed(w.file(w.drive), info=json.dumps(info), **out)
    shutil.rmtree(sim, ignore_errors=True)
    return info


# ---- what comes of it
# small-signal gain, dB, read by eye from the data sheets' curves (QPA9501 page 5, QPL9503 page 4): GHz, typical at 25 C, and at -40 C, which is also the most the table allows
GAIN = {"tx": ("QPA9501", [(4.2, 9.5, 11), (4.6, 24.5, 27), (5.0, 33, 36), (5.4, 32, 34.3), (5.8, 31.5, 34), (6.1, 31.7, 35), (6.2, 31, 34.6), (6.6, 23, 27), (7.0, 15, 18.5), (7.4, 7.5, 10.5), (7.8, 0, 3)]),
        "rx": ("QPL9503", [(1.0, 21.2, 22), (2.0, 18, 19), (3.0, 16.7, 17.7), (4.0, 17.4, 18.6), (5.0, 20.3, 21.5), (5.5, 21.7, 22.7), (5.8, 21.5, 22.7), (6.0, 20.8, 22), (6.5, 17.2, 18.4), (7.0, 13.3, 14.4),
                           (8.0, 6, 7)])}                               # the last point is carried on by hand: the curve ends at 7 GHz
GAIN["syn"] = GAIN["rx"]
TOP = 18e9                                                              # tones above this are not looked for: the pulse has nothing there
T0 = 1.6e-9                                                             # from here on the signals are the box's own tones: the pulse is over and what ran along the lines has gone


def poles(x, dt, tol=1e-4, most=30):
    """Common damped tones of several signals (rows of x): their complex rates s in exp(s t). ESPRIT on stacked Hankel matrices."""
    n = x.shape[1]
    m = n // 2
    H = np.hstack([np.lib.stride_tricks.sliding_window_view(r / (np.abs(r).max() + 1e-300), n - m).copy() for r in x])
    U, sv, _ = np.linalg.svd(H, full_matrices=False)
    k = min(most, int((sv > tol * sv[0]).sum()))
    z = np.linalg.eigvals(np.linalg.lstsq(U[:-1, :k], U[1:, :k], rcond=None)[0])
    s = np.log(z) / dt
    return s[(s.real < 0) & (np.abs(s.imag) < 2 * np.pi * TOP)]


def analyse(b, a1, t, f, q_run, q_new=(None,), t0=T0, rate=45e9):
    """b: outgoing waves (ports, time); a1: the wave sent in; t: seconds, even. Returns {q: S(port, f)} and the tones [(GHz, Q as run, share of each port)]."""
    dt = t[1] - t[0]
    step = max(1, int(1 / rate / dt))
    j0 = int(np.searchsorted(t, t0))
    td, x = t[j0::step], b[:, j0::step]
    s = poles(x, step * dt)
    V = np.exp(np.outer(td - td[0], s))
    c = np.linalg.lstsq(V, x.T.astype(complex), rcond=None)[0]          # (tone, port), at t0
    left = np.sqrt((np.abs(x.T - V @ c) ** 2).sum() / (np.abs(x) ** 2).sum())
    w = 2 * np.pi * f
    E = np.exp(-1j * np.outer(w, t[:j0])) * dt
    A = np.exp(-1j * np.outer(w, t)) @ a1 * dt
    early = b[:, :j0] @ E.T
    peak = t[np.argmax(np.abs(a1))]
    out = {}
    for q in q_new:
        da = 0.0 if q is None else np.pi * 6.5e9 * (1 / q - 1 / q_run)     # the loss is the air's: every tone in it loses at one rate
        late = np.zeros_like(early)
        for k, sk in enumerate(s):
            sn = sk - da
            if sn.real > -1e6:
                sn = -1e6 + 1j * sn.imag
            late += c[k][:, None] * np.exp(-da * (td[0] - peak)) * (np.exp(-1j * w * td[0]) / (1j * w - sn))[None, :]
        out[q] = (early + late) / A
    tones = sorted((sk.imag / 2 / np.pi / 1e9, -sk.imag / 2 / sk.real, np.abs(c[k])) for k, sk in enumerate(s) if sk.imag > 0)
    return out, tones, left


def load(w):
    d = dict(np.load(w.file(w.drive)))
    n = sorted(w.P)
    t = d["t%d" % w.drive]
    u = np.array([np.interp(t, d["t%d" % m], d["u%d" % m]) for m in n])
    i = np.array([np.interp(t, d["ti%d" % m], d["i%d" % m]) for m in n])
    return n, t, (u - 50 * i) / 2, (u + 50 * i)[n.index(w.drive)] / 2, json.loads(str(d["info"]))


def compare(name, sheet=None, drive=None):
    """The same shield with every ground via and without those that the mesh had lost: plain spectra of both, over the time that both have."""
    A, B = [load(window(name, sheet=sheet, drive=drive, tied=t)) for t in (False, True)]
    end, f = min(A[1][-1], B[1][-1]), np.arange(4e9, 8.0001e9, 0.01e9)
    names = window(name, tied=False).names

    def spec(D, j):
        t = D[1][D[1] <= end]
        w = np.where(t > 0.8 * end, 0.5 + 0.5 * np.cos(np.pi * (t - 0.8 * end) / (0.2 * end)), 1.0)
        E = np.exp(-2j * np.pi * np.outer(f, t))
        return 20 * np.log10(np.abs(E @ (D[2][j][:len(t)] * w)) / np.abs(E @ D[3][:len(t)]))
    print("%s, the first %.2f ns: largest in the sweep and from 6.8 to 7.15 GHz, dB, without them -> with every via" % (window(name, sheet=sheet, tied=True).name, end * 1e9))
    for j, m in enumerate(A[0]):
        a, b = spec(A, j), spec(B, j)
        s, r = (f > 5.65e9) & (f < 5.925e9), (f > 6.8e9) & (f < 7.15e9)
        print("  %d %-26s %6.1f -> %6.1f    %6.1f -> %6.1f" % (m, names[m], a[s].max(), b[s].max(), a[r].max(), b[r].max()))


def best_quality(a=38.1, b=25.4, h=6.0, f=6.97e9):
    """How long the empty box could ring if it lost nothing through its notches and pins: tin on the cover and the walls, copper on the floor, the parts spread flat (sim/can_modes.py's layer)."""
    skin = lambda rho: np.sqrt(rho / (np.pi * f * 4e-7 * np.pi)) * 1e3  # noqa: E731  (mm)
    tin, cu = skin(1.15e-7), skin(1.72e-8)
    face, wall = (a * a + b * b) * a * b, 2 * h * (a ** 3 + b ** 3)
    metal = h * face / (face / 2 * (tin + cu) + wall * tin)
    diel = h / (0.245 / 6.0 * 0.01)                                     # thickness / permittivity * loss tangent (an estimate)
    return metal, diel, 1 / (1 / metal + 1 / diel)


def show(name, w, qs=(None, 300.0, 2200.0)):
    n, t, b, a1, info = load(w)
    f = np.arange(4.0e9, 8.0001e9, 0.005e9)
    S, tones, left = analyse(b, a1, t, f, info["q_run"], qs)
    db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9))           # noqa: E731
    print("%s %s, board %s, %.1f ns in %d min; the fit leaves %.1f %% of the late signal" % (w.name, w.key(), info["board"], t[-1] * 1e9, info["seconds"] / 60, 100 * left))
    big = max(max(c) for _, _, c in tones) if tones else 1
    print("the box's tones, GHz (quality as run):", ", ".join("%.2f (%.0f)" % (g, q) for g, q, c in tones if max(c) > 0.02 * big and q > 15))
    at = [np.argmin(abs(f - g)) for g in (5.0e9, 5.655e9, 5.8e9, 5.92e9, 6.5e9)]
    part, tab = GAIN[name]
    G = [np.interp(f / 1e9, [r[0] for r in tab], [r[k] for r in tab]) for k in (1, 2)]
    print("dB to %s from: at 5.0, 5.655, 5.8, 5.92, 6.5 GHz | largest from 4 to 8 GHz, where" % w.names[w.drive])
    for j, m in enumerate(n):
        v = db(S[None][j])
        k = int(np.argmax(v))
        print("  %2d %-26s %s | %6.1f at %.2f" % (m, w.names[m], "  ".join("%6.1f" % v[q] for q in at), v[k], f[k] / 1e9))
    j = n.index(2 if w.drive == 1 else 1)                               # the amplifier's other pin: the same number both ways
    print("the loop: %s's own gain, less the way back from its output pin to its input" % part)
    if w.drive > 2:
        print("  (from %s, not from the output pin itself)" % w.names[w.drive])
    for q in qs:
        v = db(S[q][j])
        band = (f >= 5.655e9) & (f <= 5.92e9)
        for nm, g in zip(("typical", "most   "), G):
            k = int(np.argmax(v + g))
            print("  box's quality %-5s gain %s: worst %6.1f dB at %.2f GHz (way back %.1f, gain %.1f); in the sweep %.1f" % ("%.0f" % (q or info["q_run"]), nm, (v + g)[k], f[k] / 1e9, v[k], g[k], (v + g)[band].max()))
    return n, f, S, tones


def with_filter(sheet=None, qs=(None, 300.0, 2200.0)):
    """The transmitter's shield with the harmonic filter in its place, and not 50 ohm. At the ring, 7 GHz, the filter is at its corner and sends more than a third of the power back, and from its pads the way to the
    amplifier's input is as short as from the amplifier's own pin: the two add. From three stored runs (driven at ports 1, 2 and 3) and the filter's two models (cascade.py). Port 4's own reflection was not solved:
    port 3's is taken. Returns f and {(quality, model): 2 x 2 S as the amplifier sees it at its input and output pin}."""
    import cascade as CA
    f = np.arange(5.5e9, 7.6e9, 0.002e9)
    D, q_run = {}, None
    for d in (1, 2, 3):
        n, t, b, a1, info = load(window("tx", drive=d, sheet=sheet))
        D[d], q_run = analyse(b, a1, t, f, info["q_run"], qs)[0], info["q_run"]
    s = lambda q, i, j: D[j][q][n.index(i)] if j in D else D[i][q][n.index(j)]                       # noqa: E731  (what leaves i when j is driven; both ways the same)
    out = {}
    for q in qs:
        for first in "CL":
            F = CA.lfcn(f, first)
            A = np.array([[s(q, i, j) for j in (1, 2)] for i in (1, 2)]).transpose(2, 0, 1)
            B = np.array([[s(q, i, j) for j in (3, 4)] for i in (1, 2)]).transpose(2, 0, 1)
            C = np.array([[s(q, 3, 3), s(q, 4, 3)], [s(q, 4, 3), s(q, 3, 3)]]).transpose(2, 0, 1)
            out[q or q_run, first] = A + B @ np.linalg.solve(np.linalg.inv(F) - C, B.transpose(0, 2, 1))
    return f, out


def filter_loops(sheet=None, own=((0.32, 0.40), (0.50, 0.70))):
    """{(quality, model): (GHz, way back, loop typical, loop coldest, what the amplifier's own reflections could add at the worst phases)}. own: their sizes at the input and the output: as at 6 GHz, where the data
    sheet's curves end, and a guess at how bad they could be at 7."""
    f, P = with_filter(sheet)
    G = [np.interp(f / 1e9, [r[0] for r in GAIN["tx"][1]], [r[k] for r in GAIN["tx"][1]]) for k in (1, 2)]
    out = {}
    for key, S in P.items():
        v = 20 * np.log10(np.abs(S[:, 0, 1]))
        k = int(np.argmax(v + G[1]))
        more = [-20 * np.log10((1 - a * abs(S[k, 0, 0])) * (1 - c * abs(S[k, 1, 1]))) for a, c in own]
        out[key] = (f[k] / 1e9, v[k], (v + G[0]).max(), (v + G[1]).max(), more)
    return out


def table():
    """The report's tables from the stored runs, and what the tutorials take from them (sim/field/can_loop.json)."""
    f = np.arange(4.0e9, 8.0001e9, 0.005e9)
    band = (f >= 5.655e9) & (f <= 5.92e9)
    db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9))           # noqa: E731
    kept, qs = {}, (None, 300.0, 2200.0)
    print("| shield | box's quality | ring, GHz | way back there, dB | loop, typical part | loop, coldest curve | in the sweep, worst |\n|---|---|---|---|---|---|---|")
    for label, name, sheet in (("transmitter", "tx", None), ("transmitter, 0.5 mm of iron rubber", "tx", (0.5, "iron70")), ("transmitter, 0.3 mm of EFG3", "tx", (0.3, "efg3")), ("transmitter, 0.1 mm of EFG3", "tx", (0.1, "efg3")), ("receivers", "rx", None), ("synthesizer", "syn", None)):
        try:
            n, t, b, a1, info = load(window(name, sheet=sheet))
        except FileNotFoundError:
            print("| %s | not solved |" % label)
            continue
        S, _, _ = analyse(b, a1, t, f, info["q_run"], qs)
        G = [np.interp(f / 1e9, [r[0] for r in GAIN[name][1]], [r[k] for r in GAIN[name][1]]) for k in (1, 2)]
        for q in (300.0, None, 2200.0):
            v = db(S[q][n.index(2)])
            k = int(np.argmax(v))
            row = dict(ring=round(f[k] / 1e9, 2), back=round(v[k], 1), gain=[round(float(g[k]), 1) for g in G], loop=[round(float((v + g).max()), 1) for g in G], sweep=round(float((v + G[1])[band].max()), 1))
            kept["%s, %.0f" % (label, q or info["q_run"])] = row
            print("| %s | %.0f | %.2f | %.1f | %.1f | %.1f | %.1f |" % (label, q or info["q_run"], row["ring"], row["back"], row["loop"][0], row["loop"][1], row["sweep"]))
        if name == "rx":
            kept["from receiver 2's amplifier to receiver 1's"] = round(max(float(db(S[q][n.index(9)])[band].max()) for q in qs), 1)
    print("\nwith the harmonic filter in its place (cascade.py's two models of it):\n| absorber | box's quality | model | way back, dB | loop, typical part | loop, coldest curve | the amplifier's own reflections add at most |\n|---|---|---|---|---|---|---|")
    for label, sheet in (("none", None), ("0.1 mm of EFG3", (0.1, "efg3"))):
        try:
            L = filter_loops(sheet)
        except FileNotFoundError:
            print("| %s | not solved from all three pins |" % label)
            continue
        for (q, first), (g, back, lo, hi, more) in L.items():
            kept["transmitter, filter in place, %s, %.0f, %s" % (label, q, first)] = dict(ring=round(g, 2), back=round(back, 1), loop=[round(float(lo), 1), round(float(hi), 1)], more=[round(float(m), 1) for m in more])
            print("| %s | %.0f | %s | %.1f | %.1f | %.1f | %.1f to %.1f |" % (label, q, first, back, lo, hi, *more))
    json.dump(kept, open(os.path.join(HERE, "can_loop.json"), "w"), indent=1)


def test():
    """Made-up signals with known tones, cut off at 8 ns: are the tones found, and is the spectrum the whole one, for the loss in them and for another?"""
    dt = 2e-12
    t = np.arange(0, 8e-9, dt)
    g = lambda tt: np.exp(-((tt - 0.5e-9) / 0.08e-9) ** 2) * np.cos(2 * np.pi * 5.5e9 * (tt - 0.5e-9))    # noqa: E731
    tones, q = [(6.6e9, 900.0), (7.9e9, 700.0)], 1000.0
    f = np.arange(6.0e9, 8.2e9, 0.005e9)

    def made(extra):                                                    # an impulse response of two tones and a direct part; extra: more loss (1/s)
        long = np.arange(0, 400e-9, dt)
        h = sum(1e-3 * w * np.exp((-np.pi * p / qq - extra) * long) * np.sin(2 * np.pi * p * long) for w, (p, qq) in zip((1e9, 4e8), tones))
        return h
    from numpy.fft import irfft, rfft
    ok = True
    n = len(np.arange(0, 400e-9, dt))
    src = np.zeros(n)
    src[:len(t)] = g(t)
    for qn in (None, 200.0):
        da = 0.0 if qn is None else np.pi * 6.5e9 * (1 / qn - 1 / q)
        want = rfft(made(da)) * dt
        fr = np.fft.rfftfreq(n, dt)
        b = irfft(rfft(made(0.0)) * dt * rfft(src), n)[:len(t)]
        S, tn, left = analyse(np.array([b]), g(t), t, f, q, (qn,), t0=1.5e-9)
        err = np.abs(S[qn][0] - np.interp(f, fr, want.real) - 1j * np.interp(f, fr, want.imag)).max() / np.abs(want).max()
        got = [(round(a, 3), round(b_)) for a, b_, c in tn if max(c) > 1e-3 * max(max(c2) for _, _, c2 in tn)]
        print("loss %-6s spectrum wrong by %.2f %% of its peak; tones found %s" % ("as made" if qn is None else "Q %.0f" % qn, 100 * err, got))
        ok &= err < 0.02 and len(got) >= 2 and all(any(abs(a - p / 1e9) < 0.002 and abs(b_ / qq - 1) < 0.03 for a, b_ in got) for p, qq in tones)
    print("ok" if ok else "FAULT")
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]:
        sys.exit(test())
    if a == ["table"]:
        sys.exit(table())
    if len(a) < 2 or a[1] not in CANS:
        sys.exit(__doc__)
    opt = dict(q.split("=") for q in a if "=" in q)
    W = window(a[1], "open" in a, "bare" in a, int(opt["drive"]) if "drive" in opt else None, (float(opt["sheet"].split(",")[0]), opt["sheet"].split(",")[1]) if "sheet" in opt else None, tied=True if a[0] == "run" else None)
    if a[0] == "run":
        ns = [float(q[3:]) for q in a if q.startswith("ns=")]
        print(json.dumps(run(W, ns=(ns or [12.0])[0], threads=ST.THREADS, dry="dry" in a)))
    elif a[0] == "compare":
        compare(a[1], (float(opt["sheet"].split(",")[0]), opt["sheet"].split(",")[1]) if "sheet" in opt else None, int(opt["drive"]) if "drive" in opt else None)
    elif a[0] == "show":
        show(a[1], W)
