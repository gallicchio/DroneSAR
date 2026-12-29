#!/usr/bin/env python3
"""The panel's solved numbers as tables, and as data for slides. COMPUTED, NOT MEASURED: everything here is read from results of
solve_panel.py and tol_solve.py (antenna/sim/results/*.json and *_far.npz); this script solves nothing.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/sim/talk_data.py table CASE_H CASE_V        gain, beams, side lobes, crossed polarization, front to back, match, squint (seconds)
    $PY antenna/sim/talk_data.py below CASE_H CASE_V        how far down the pattern is straight below the aircraft, for leans of 8 to 20 degrees
    $PY antenna/sim/talk_data.py point CASE_H CASE_V        "Where to point it" of docs/ANTENNA.md from the solved cuts
    $PY antenna/sim/talk_data.py pairs CASE ...             two panels solved together, case beside case: match and what arrives in the other panel
    $PY antenna/sim/talk_data.py added REFERENCE CASE ...   what each case adds to the reference's leak from panel to panel, and how late that is
    $PY antenna/sim/talk_data.py make [sphere cuts jacks pair]     the data for slides: antenna/sim/results/talk_*.npz, each with a README string inside (the sphere: 10 minutes)
    $PY antenna/sim/talk_data.py check                      those files against what is known of the panel some other way

Crossed polarization is Ludwig's third definition about the panel's axis z (solve_panel.ludwig): the co-polarized unit vector is the one a
Huygens source along x (H) or along y (V) would radiate, the crossed one is at right angles to it and to the direction. Angles: theta from
the axis z (straight ahead), phi from x (along the track) toward y (up the panel).
"""
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_panel as sp                                # noqa: E402

OUT = sp.OUT
db = lambda v: 20 * np.log10(np.abs(v) + 1e-12)                                     # noqa: E731


def load(name):
    r = json.load(open(os.path.join(OUT, name + ".json")))
    return r, np.load(os.path.join(OUT, name + "_far.npz"))


def cplx(v):
    return np.array([complex(*q) for q in v])


def fields(r, far, i):
    """(co, cross, theta, phi): realized-gain field amplitudes [theta, phi], |co|^2 the gain referred to the wave into the jack."""
    hx, vy, et, ep = sp.ludwig(r, far, i)
    n = "HV"[int(r["s"]["drive"]) - 1]
    return ((hx, vy) if n == "H" else (vy, hx)) + (np.array(r["theta"]), np.array(r["phi"]))


def cut(a, th, ph, plane):
    """A cut through the axis: plane 0 is x-z (along the track), 90 is y-z (up the panel). Returns angle from -180 to 180 and the values."""
    j0, j1 = int(np.argmin(abs(ph - plane))), int(np.argmin(abs(ph - (plane + 180))))
    return np.concatenate([-th[::-1], th[1:]]), np.concatenate([a[::-1, j1], a[1:, j0]])


def lobes(t, g):
    """Of a cut in dB: (width at -3 dB, middle of it, the peak's angle, first nulls left and right, highest side lobe within 90 degrees: level under the peak and angle)."""
    fine = np.linspace(-180, 180, 7201)
    gf = np.interp(fine, t, g)
    k = int(np.argmax(np.where(abs(fine) < 60, gf, -999)))
    pk = gf[k]
    a = k
    while a > 0 and gf[a] > pk - 3:
        a -= 1
    b = k
    while b < len(fine) - 1 and gf[b] > pk - 3:
        b += 1
    lo = k
    while lo > 1 and gf[lo - 1] < gf[lo]:
        lo -= 1
    hi = k
    while hi < len(fine) - 2 and gf[hi + 1] < gf[hi]:
        hi += 1
    side = [(gf[q] - pk, fine[q]) for q in range(1, len(fine) - 1) if (q < lo or q > hi) and abs(fine[q]) <= 90 and gf[q] >= gf[q - 1] and gf[q] >= gf[q + 1]]
    edge = max((gf[q] - pk, fine[q]) for q in (int(np.argmin(abs(fine + 90))), int(np.argmin(abs(fine - 90)))))
    return fine[b] - fine[a], (fine[a] + fine[b]) / 2, fine[k], fine[lo], fine[hi], max(side) if side else edge


def numbers(name):
    """One case: a dict per far-field frequency."""
    r, far = load(name)
    f = np.array(r["f"]) / 1e9
    s11 = db(cplx(r["s11"]))
    s21 = db(cplx(r["s21"]))
    out = []
    for i, (fq, d) in enumerate(sorted(r["far"].items())):
        co, cx, th, ph = fields(r, far, i)
        tot = 10 * np.log10(abs(co) ** 2 + abs(cx) ** 2 + 1e-12)
        g0 = db(co[0, 0])
        q = dict(f=float(fq), gain=g0, eff=d["eff"], rl=-float(np.interp(float(fq), f, s11)), jack=float(np.interp(float(fq), f, s21)))
        q["peak"] = db(co[th <= 60]).max()
        for nm, plane in (("x", 0), ("y", 90)):
            t, g = cut(db(co), th, ph, plane)
            w, mid, pk, n0, n1, (sl, sa) = lobes(t, g)
            q.update({"bw_" + nm: w, "mid_" + nm: mid, "pk_" + nm: pk, "null_" + nm: (n0, n1), "sl_" + nm: sl, "sl_at_" + nm: sa})
        q["x_ahead"] = db(cx[0, 0]) - g0
        for lim in (10, 17.5, 20, 30):
            q["x_%g" % lim] = db(cx[th <= lim + 0.01]).max() - g0
        q["back"] = tot[int(np.argmin(abs(th - 180))), 0]
        q["rear"] = tot[th >= 120].max()
        q["ftb"], q["ftb_rear"] = g0 - q["back"], g0 - q["rear"]
        out.append(q)
    return r, out


def table(names):
    for name in names:
        r, rows = numbers(name)
        n = "HV"[int(r["s"]["drive"]) - 1]
        f = np.array(r["f"]) / 1e9
        s11 = db(cplx(r["s11"]))
        on = lambda v, lo, hi: db(np.interp(np.linspace(lo, hi, 111), f, cplx(v).real) + 1j * np.interp(np.linspace(lo, hi, 111), f, cplx(v).imag))      # noqa: E731    the ends lie between samples
        ok = f[(s11 < -14) & (f > 5.2) & (f < 6.4)]
        ok = ok if len(ok) else np.array([np.nan])
        print("\n%s: the %s jack, %.2f M cells. Return loss: worst in 5650 to 5925 MHz %.1f dB, in the sweep's 5655 to 5920 MHz %.1f dB; 14 dB or better from %.3f to %.3f GHz; "
              "best %.1f dB at %.3f GHz; to the other jack %.1f dB at worst in the band"
              % (name, n, r["cells"] / 1e6, -on(r["s11"], 5.650, 5.925).max(), -on(r["s11"], 5.655, 5.920).max(), ok.min(), ok.max(), -s11[(f > 5.3) & (f < 6.3)].min(), f[(f > 5.3) & (f < 6.3)][np.argmin(s11[(f > 5.3) & (f < 6.3)])],
                 on(r["s21"], 5.650, 5.925).max()))
        print("| MHz | gain ahead, dBi | radiated of accepted | return loss | beam along x; its middle | beam along y; its middle | side lobe along x | along y | crossed ahead | "
              "worst crossed within 10, 17.5, 20, 30 deg | straight back, dBi | front to back | to the worst of the rear 60 deg |")
        print("|" + "---|" * 13)
        for q in rows:
            print("| %.2f | %.2f | %.0f %% | %.1f dB | %.1f; %+.1f | %.1f; %+.1f | %.1f dB at %+.0f | %.1f dB at %+.0f | %.0f dB | %.0f, %.0f, %.0f, %.0f dB | %.1f | %.1f dB | %.1f dB |" % (
                q["f"] * 1e3, q["gain"], 100 * q["eff"], q["rl"], q["bw_x"], q["mid_x"], q["bw_y"], q["mid_y"], q["sl_x"], q["sl_at_x"], q["sl_y"], q["sl_at_y"], q["x_ahead"],
                q["x_10"], q["x_17.5"], q["x_20"], q["x_30"], q["back"], q["ftb"], q["ftb_rear"]))
        a, b = rows[0], rows[-1]
        print("the beam's middle moves from %.0f to %.0f MHz by %+.1f deg along x and %+.1f deg along y; first nulls at mid-band: x %+.0f and %+.0f, y %+.0f and %+.0f deg"
              % (a["f"] * 1e3, b["f"] * 1e3, b["mid_x"] - a["mid_x"], b["mid_y"] - a["mid_y"], *rows[len(rows) // 2]["null_x"], *rows[len(rows) // 2]["null_y"]))


def below(names):
    """Straight below the aircraft: the panel looks sideways and leans down by `lean`, so nadir is 90 - lean degrees from its axis, toward -y."""
    print("| lean, deg | " + " | ".join("%s: total, dB under the peak, worst of the band" % n for n in names) + " |")
    print("|---|" + "---|" * len(names))
    for lean in (8, 10, 12, 15, 20):
        row = []
        for name in names:
            r, far = load(name)
            w = []
            for i in range(len(r["far"])):
                co, cx, th, ph = fields(r, far, i)
                tot = 10 * np.log10(abs(co) ** 2 + abs(cx) ** 2 + 1e-12)
                t, g = cut(tot, th, ph, 90)
                w.append(np.interp(-(90 - lean), t, g) - db(co[0, 0]))
            row.append("%.1f" % max(w))
        print("| %d | " % lean + " | ".join(row) + " |")


def point(names, h=110.0):
    """docs/ANTENNA.md's "Where to point it" again, from the solved cuts instead of the textbook's: the echo from ground at slant range R goes as G^2 / R^3;
    in dB against the same panel's peak gain used at 1000 m, at mid-band, from h metres up."""
    import math
    tilts = (9.0, 12.0, 15.0, 20.0)
    for name in names:
        r, far = load(name)
        i = len(r["far"]) // 2
        co, cx, th, ph = fields(r, far, i)
        t, g = cut(db(co), th, ph, 90)
        g0 = db(co[0, 0])
        print("\n%s, the %s jack, co-polarized, %s GHz" % (name, "HV"[int(r["s"]["drive"]) - 1], sorted(r["far"])[i]))
        print("| slant range | below the horizon |" + "".join(" leaning %.0f deg |" % q for q in tilts) + "\n|---|---|" + "---|" * len(tilts))
        for R in (150.0, 200.0, 300.0, 600.0, 1000.0, 1500.0):
            dep = math.degrees(math.asin(h / R))
            print("| %.0f m | %.1f deg |" % (R, dep) + "".join(" %+.0f dB |" % (2 * (np.interp(-(dep - q), t, g) - g0) - 30 * math.log10(R / 1000.0)) for q in tilts))
        tt, tot = cut(10 * np.log10(abs(co) ** 2 + abs(cx) ** 2 + 1e-12), th, ph, 90)   # under the aircraft both polarizations count: the whole field
        print("| straight below | 90 deg |" + "".join(" %+.0f dB |" % (2 * (np.interp(-(90 - q), tt, tot) - g0) - 30 * math.log10(h / 1000.0)) for q in tilts))
        print("one way, under the peak, toward ground at 300 m (21.5 deg down): " + ", ".join("%.1f dB leaning %.0f" % (np.interp(-(21.5 - q), t, g) - g0, q) for q in tilts))


# ---- data for slides ----------------------------------------------------------------------------------------------------------------------------------
PANEL = ("p_q_H", "p_q_V")              # the panel solved whole, the final copper, 4.2 million cells
FINER = ("p_q2_H", "p_q2_V")            # the same on a mesh a quarter finer: what the mesh alone changes
SWEEP = (5.655, 5.7875, 5.920)          # GHz: the sweep's ends and its middle


def box_far(name, th, ph, R=50.0, only=None):
    """The far field of a panel from the fields kept on the box round it (antenna/sim/out/NAME_box.npz, which git ignores), by couple.py's own arithmetic at R metres:
    (E_theta, E_phi) [frequency, theta, phi] as realized-gain amplitudes (|E|^2 summed = gain over isotropic, referred to the wave into the jack), phase referred to the
    panel's middle. None if the box is not there."""
    import couple
    couple.TMP = os.path.join(HERE, "out")
    if not os.path.exists(os.path.join(couple.TMP, name + "_box.npz")):
        return None
    b = couple.Box(name, 2)
    T, Ph = np.meshgrid(np.radians(th), np.radians(ph), indexing="ij")
    u = np.stack([np.sin(T) * np.cos(Ph), np.sin(T) * np.sin(Ph), np.cos(T)], -1).reshape(-1, 3)
    et_hat = np.stack([np.cos(T) * np.cos(Ph), np.cos(T) * np.sin(Ph), -np.sin(T)], -1).reshape(-1, 3)
    ep_hat = np.stack([-np.sin(Ph), np.cos(Ph), 0 * Ph], -1).reshape(-1, 3)
    out = []
    which = range(len(b.f)) if only is None else only
    for i in which:
        fq = b.f[i]
        E, _ = couple.field(b, i, u * R)
        k = 2 * np.pi * fq / couple.C0
        E = E * np.exp(1j * k * R) * R * np.sqrt(4 * np.pi / (2 * couple.ETA * 0.5))      # the box's fields are for 1 sqrt(W) into the jack: 0.5 W
        out.append((np.sum(E * et_hat, 1).reshape(T.shape), np.sum(E * ep_hat, 1).reshape(T.shape)))
    return b.f[list(which)] / 1e9, np.array([q[0] for q in out]), np.array([q[1] for q in out])


def kept_far(name):
    """The same from the far field that solve_panel.py kept (3 degrees in theta, 5 in phi)."""
    r, far = load(name)
    et, ep = [], []
    for i in range(len(r["far"])):
        _, _, a, b = sp.ludwig(r, far, i)
        et.append(a), ep.append(b)
    return np.array(sorted(float(q) for q in r["far"])), np.array(et), np.array(ep), np.array(r["theta"]), np.array(r["phi"])


def third(et, ep, ph, jack):
    """Ludwig's third definition about z: (co, crossed) for the H jack (co along x) or the V jack (co along y)."""
    p = np.radians(ph)[None, :] if et.ndim == 2 else np.radians(ph)[None, None, :]
    hx, vy = et * np.cos(p) - ep * np.sin(p), et * np.sin(p) + ep * np.cos(p)
    return (hx, vy) if jack == "H" else (vy, hx)


def at_freq(f, a, fq):
    """Fields kept at a few frequencies, at one between them: straight-line in the complex amplitude."""
    k = int(np.clip(np.searchsorted(f, fq) - 1, 0, len(f) - 2))
    w = (fq - f[k]) / (f[k + 1] - f[k])
    return (1 - w) * a[k] + w * a[k + 1]


def make(argv):
    save = lambda n, **k: (np.savez_compressed(os.path.join(OUT, n + ".npz"), **k), print("written: antenna/sim/results/%s.npz" % n))      # noqa: E731
    note = "COMPUTED with openEMS from the panel's own copper (antenna/sim/solve_panel.py), NOT MEASURED. Nothing is built. "
    axes = ("Angles in degrees: theta from the panel's axis z (straight ahead, the side that radiates), phi from x (along the track) toward y (up the panel). "
            "Gain is realized gain over isotropic, referred to the wave into the jack (mismatch and the laminates' loss are in it, the copper's loss is not: "
            "about 0.1 dB for H and 0.3 dB for V, an estimate). co and cx are complex field amplitudes whose squared magnitude is that gain as a ratio (10 log10 |co|^2 is dBi); "
            "their phase is referred to the middle of the panel's ground plane. Co- and cross-polarization are Ludwig's third definition about z: the H jack's co-polarized "
            "direction is the one a Huygens source along x radiates, the V jack's the one of a source along y. ")
    only = set(argv)
    # 1. the whole sphere at mid-band, both jacks
    if not only or "sphere" in only:
        th, ph = np.arange(0.0, 180.5, 1.0), np.arange(0.0, 360.0, 1.0)
        d, src = {}, "the fields kept on a box round the panel (1 degree in theta and phi)"
        for jack, name in zip("HV", PANEL):
            q = box_far(name, th, ph, only=[2])                    # the third of the five kept frequencies is mid-band
            if q is None:
                f, et, ep, th, ph = kept_far(name)
                src = "the far field kept by the solve (3 degrees in theta, 5 in phi)"
                et, ep = at_freq(f, et, 5.7875), at_freq(f, ep, 5.7875)
            else:
                assert abs(q[0][0] - 5.7875) < 1e-6
                et, ep = q[1][0], q[2][0]
            co, cx = third(et, ep, ph, jack)
            d[jack + "_co"], d[jack + "_cx"] = co.astype(np.complex64), cx.astype(np.complex64)
            d[jack + "_gain_dBi"] = (10 * np.log10(abs(co) ** 2 + abs(cx) ** 2 + 1e-12)).astype(np.float32)
        save("talk_sphere", theta=th, phi=ph, f_GHz=5.7875, README=note + "The panel's field over the whole sphere at mid-band, 5787.5 MHz, for the H jack and the V jack "
             "driven in turn (cases %s, %s), from %s. Arrays [theta, phi]: H_co, H_cx, V_co, V_cx (complex amplitudes), H_gain_dBi, V_gain_dBi (both polarizations together). " % (PANEL + (src,)) + axes
             + "theta beyond 90 is behind the panel; theta = 180 is straight back.", **d)
    # 2. the two principal cuts at the sweep's ends and middle
    if not only or "cuts" in only:
        ang = np.arange(-180.0, 180.25, 0.5)
        d, src = {}, "the fields kept on a box round the panel"
        for jack, name in zip("HV", PANEL):
            for plane, p0 in (("x", 0.0), ("y", 90.0)):
                th, ph = np.abs(ang), np.array([p0, p0 + 180.0])
                q = box_far(name, np.arange(0.0, 180.25, 0.5), ph)
                if q is None:
                    f, et, ep, tk, pk = kept_far(name)
                    j = [int(np.argmin(abs(pk - v))) for v in ph]
                    et, ep = et[:, :, j], ep[:, :, j]
                    et = np.array([[np.interp(np.arange(0.0, 180.25, 0.5), tk, e[:, m].real) + 1j * np.interp(np.arange(0.0, 180.25, 0.5), tk, e[:, m].imag) for m in (0, 1)] for e in et]).transpose(0, 2, 1)
                    ep = np.array([[np.interp(np.arange(0.0, 180.25, 0.5), tk, e[:, m].real) + 1j * np.interp(np.arange(0.0, 180.25, 0.5), tk, e[:, m].imag) for m in (0, 1)] for e in ep]).transpose(0, 2, 1)
                    src = "the far field kept by the solve (3 degrees, laid on 0.5)"
                else:
                    f, et, ep = q
                rows_co, rows_cx = [], []
                for fq in SWEEP:
                    co, cx = third(at_freq(f, et, fq), at_freq(f, ep, fq), ph, jack)          # [theta 0..180, (phi0, phi0+180)]
                    rows_co.append(np.concatenate([co[::-1, 1], co[1:, 0]]))
                    rows_cx.append(np.concatenate([cx[::-1, 1], cx[1:, 0]]))
                d["%s_%s_co" % (jack, plane)], d["%s_%s_cx" % (jack, plane)] = np.array(rows_co).astype(np.complex64), np.array(rows_cx).astype(np.complex64)
        save("talk_cuts", angle=ang, f_GHz=np.array(SWEEP), README=note + "The two principal cuts of the panel's pattern at the sweep's ends and middle (5655, 5787.5, 5920 MHz), from %s; "
             "the fields were kept at 5650, 5718.75, 5787.5, 5856.25 and 5925 MHz and are laid on the sweep's frequencies by a straight line in the complex amplitude. "
             "Arrays [frequency, angle], complex amplitudes: J_P_co and J_P_cx with J the jack (H or V) and P the plane: x is the plane of the axis and the track (phi = 0 for positive "
             "angles, 180 for negative), y the plane of the axis and the panel's up (phi = 90 for positive angles, toward the top edge; negative angles are toward the ground when the "
             "panel hangs on the pod). angle is from the axis, -180 to 180 degrees, 0.5 apart; beyond 90 either way is behind the panel. " % src + axes, **d)
    # 3. the jacks: reflection and the leak from one to the other
    if not only or "jacks" in only:
        d = {}
        for tag, names in (("", PANEL), ("_finer", FINER)):
            for jack, name in zip("HV", names):
                r = json.load(open(os.path.join(OUT, name + ".json")))
                f = np.array(r["f"]) / 1e9
                k = (f >= 5.0 - 1e-9) & (f <= 6.5 + 1e-9)
                d["f_GHz"] = f[k]
                d["S11_%s%s" % (jack, tag)] = cplx(r["s11"])[k]
                d["S21_from_%s%s" % (jack, tag)] = cplx(r["s21"])[k]
        save("talk_jacks", README=note + "One panel's two jacks from 5.0 to 6.5 GHz, every 10 MHz (cases %s, %s; _finer: %s, %s, a mesh a quarter finer, which shows what the mesh alone changes). "
             "Complex, 50 ohm, the reference plane inside each jack 5 mm behind the feed board: S11_H and S11_V, the reflection at the H and at the V jack; S21_from_H, the wave out of the V jack for "
             "one into the H jack, and S21_from_V the other way: two separate solves, equal by reciprocity, and their difference is a measure of the solver's own error. "
             "The band is 5.650 to 5.925 GHz, the sweep 5.655 to 5.920; the samples are 10 MHz apart, so the band's upper end lies between two of them (lay a straight line between "
             "them, in the complex value). Asked: 14 dB of return loss, 30 dB between the jacks." % (PANEL + FINER), **d)
    # 4. from one panel into the other
    if not only or "pair" in only:
        d, said = {}, []
        for name, what in COUPLED:
            fn = os.path.join(OUT, name + ".json")
            if not os.path.exists(fn):
                continue
            r = json.load(open(fn))
            f = np.array(r["f"]) / 1e9
            k = (f >= 5.0 - 1e-9) & (f <= 6.5 + 1e-9)
            n = "HV"[int(r["s"]["drive"]) - 1]
            d["f_GHz_" + name] = f[k]
            for o in ("H2", "V2"):
                d["%s_%sto%s" % (name, n, o[0])] = cplx(r["out"][o])[k]
            said.append("%s: %s (%.1f million cells)" % (name, what, r["cells"] / 1e6))
        save("talk_pair", README=note + "From a jack of the sending panel into a jack of the receiving one, 5.0 to 6.5 GHz, complex S21 (50 ohm): arrays NAME_XtoY with X the sending panel's jack and "
             "Y the receiving panel's, H or V, on the frequencies f_GHz_NAME. Asked: 56 dB at 250 mW, 52 dB at 100 mW (docs/SYSTEM.md: the power in dBm plus 32 dB). The method agrees with itself to about 1 dB. "
             "The cases: " + "; ".join(said) + ".", **d)


def check(argv):
    """The four files held against what is known of the panel some other way: a slide should not be the first to find a wrong sign."""
    L = lambda n: np.load(os.path.join(OUT, n + ".npz"))                           # noqa: E731
    d = L("talk_sphere")
    th, ph = d["theta"], d["phi"]
    w = np.sin(np.radians(th))[:, None] * np.radians(th[1] - th[0]) * np.radians(ph[1] - ph[0])
    for j in "HV":
        tot = abs(d[j + "_co"]) ** 2 + abs(d[j + "_cx"]) ** 2
        print("talk_sphere, %s: on the axis %.2f dBi, crossed %.1f dB under it; over the whole sphere %.1f %% of the wave into the jack is radiated, %.1f %% of that into the front half; "
              "straight back %.2f dBi; the pole's values differ over phi by %.4f dB" % (j, db(d[j + "_co"][0, 0]), db(d[j + "_co"][0, 0]) - db(d[j + "_cx"][0, 0]), 100 * (tot * w).sum() / (4 * np.pi),
                                                                                 100 * (tot * w)[th <= 90].sum() / (tot * w).sum(), 10 * np.log10(tot[-1, 0]), np.ptp(db(d[j + "_co"][0]))))
    c = L("talk_cuts")
    a = c["angle"]
    for k in ("H_x", "H_y", "V_x", "V_y"):
        g = db(c[k + "_co"])
        out = []
        for i, fq in enumerate(c["f_GHz"]):
            m = (g[i] > g[i].max() - 3) & (abs(a) < 60)
            out.append("%.0f MHz: %.2f dBi on the axis, %.1f degrees wide, its middle at %+.1f" % (fq * 1e3, g[i][np.argmin(abs(a))], a[m].max() - a[m].min(), (a[m].max() + a[m].min()) / 2))
        print("talk_cuts, %s: " % k + "; ".join(out))
        s, f = db(d[k[0] + "_co"]), None
        j = int(np.argmin(abs(c["f_GHz"] - 5.7875)))
        p0 = 0 if k[2] == "x" else 90
        far = max(abs(np.interp(q, th, s[:, p0]) - np.interp(q, a, g[j])) for q in (0, 10, 20, 30, 45, 60))
        print("    against the sphere's values in the same plane at 0 to 60 degrees: %.3f dB apart at most" % far)
    q = L("talk_jacks")
    f = q["f_GHz"]
    band = np.linspace(5.650, 5.925, 56)
    at = lambda v: np.interp(band, f, v.real) + 1j * np.interp(band, f, v.imag)    # noqa: E731
    print("talk_jacks: " + "; ".join("%s %.1f dB at worst in the band" % (k, db(at(q[k])).max()) for k in q.files if k.startswith("S")))
    print("    S21 one way against the other: %.2f dB apart at most in the band" % abs(db(at(q["S21_from_H"])) - db(at(q["S21_from_V"]))).max())
    p = L("talk_pair")
    for k in p.files:
        if "to" in k.rsplit("_", 1)[-1]:
            f = p["f_GHz_" + k.rsplit("_", 1)[0]]
            v = p[k]
            print("talk_pair: %s %.1f dB at worst in the band" % (k, db(np.interp(band, f, v.real) + 1j * np.interp(band, f, v.imag)).max()))


def pairs(names):
    """Two panels solved together, case beside case: the sending jack's match and what arrives in the receiving panel's two jacks."""
    band = np.linspace(5.650, 5.925, 111)
    print("| case | million cells | sending | its return loss, worst in the band | to the other jack of its own panel | into the receiving panel's H jack: worst; at 5650, 5787.5, 5925 | into its V jack: worst; at 5650, 5787.5, 5925 |"
          "\n|---|---|---|---|---|---|---|")
    for name in names:
        r = json.load(open(os.path.join(OUT, name + ".json")))
        f = np.array(r["f"]) / 1e9
        on = lambda v, q=band: db(np.interp(q, f, cplx(v).real) + 1j * np.interp(q, f, cplx(v).imag))      # noqa: E731
        n = "HV"[int(r["s"]["drive"]) - 1]
        cells = ["%s | %.1f | %s | %.1f dB | %.1f dB" % (name, r["cells"] / 1e6, n, -on(r["s11"]).max(), on(r["s21"]).max())]
        for k in ("H2", "V2"):
            g = on(r["out"][k])
            cells.append("**%.1f** at %.0f MHz; %s" % (g.max(), band[int(np.argmax(g))] * 1e3, ", ".join("%.1f" % v for v in on(r["out"][k], np.array([5.65, 5.7875, 5.925])))))
        print("| " + " | ".join(cells) + " |")


def added(names):
    """What a body adds to the leak from panel to panel: the first case is the reference, and of every other one the difference of the complex
    leak is given, with how late it is (the slope of its phase from 5.4 to 6.2 GHz). A way that is later than the direct one is a detour."""
    band = np.linspace(5.650, 5.925, 111)
    ref = json.load(open(os.path.join(OUT, names[0] + ".json")))
    f = np.array(ref["f"]) / 1e9
    wide = (f >= 5.4) & (f <= 6.2)

    def late(z):
        ph = np.unwrap(np.angle(z[wide]))
        k = np.polyfit(f[wide], ph, 1)
        return -k[0] / 2 / np.pi, np.degrees(ph - np.polyval(k, f[wide])).std()

    print("| case | into the receiving panel's jack | the leak, worst in the band | how late | what the case adds to %s: worst in the band | how late | off a straight line |\n|---|---|---|---|---|---|---|" % names[0])
    for name in names:
        r = json.load(open(os.path.join(OUT, name + ".json")))
        assert np.allclose(np.array(r["f"]) / 1e9, f)
        for k in ("V2", "H2"):
            z, z0 = cplx(r["out"][k]), cplx(ref["out"][k])
            inb = lambda v: db(np.interp(band, f, v.real) + 1j * np.interp(band, f, v.imag)).max()      # noqa: E731
            row = "| %s | %s | %.1f dB | %.2f ns |" % (name, k[0], inb(z), late(z)[0])
            if name != names[0]:
                d, e = late(z - z0)
                row += " %.1f dB | %.2f ns | %.0f degrees |" % (inb(z - z0), d, e)
            else:
                row += " | | |"
            print(row)


# the pairs of panels that were solved, in the order of the talk: (result, what it is)
COUPLED = [("pod_q_V", "two bare panels 216 mm apart with the pod's fence, the V jack sending, the final copper, the fine mesh of 2026-12-25"),
           ("pod_H", "the same, the H jack sending: solved with the copper before its last trim (0.1 mm) and before a fault of the mesh under the lines was mended"),
           ("tol_pairV_bare", "bare panels and fence again on the coarser mesh of 2026-12-28, V sending: the reference for every tol_ case (it does not hold the match: read the coupling)"),
           ("tol_pairV_pod", "with the pod: printed arms as drawn until 2026-12-28 (lying on the feed board), glass tubes, side plates, the three boards as metal slabs, heat plate, plugs, the four leads as wires; V sending"),
           ("tol_pairV_pod2", "with the pod as drawn since 2026-12-28 (the arms 2 mm off the board on two feet); V sending"),
           ("tol_pairV_x6", "the pod as drawn since 2026-12-28 and what is drawn of the Tarot X6 near it: legs, rails, battery and its plate, hangers, the plywood plate; V sending"),
           ("tol_pairV_nolead", "the pod without the four leads: to see what the leads carry; V sending"),
           ("tol_pairV_nostack", "the pod without the leads and without the three boards and the heat plate: to see what the stack carries; V sending"),
           ("tol_pairV_tubes", "bare panels, fence and the two glass tubes only; V sending"),
           ("tol_pairV_walls", "A VARIANT, NOT WHAT IS DRAWN: the pod with a metal sheet on each side of the stack, between it and the panel; V sending"),
           ("tol_pairV_f35", "A VARIANT: bare panels with the fence 35 mm out in front where 20 is drawn; V sending"),
           ("tol_pairV_sidemetal", "A VARIANT, NOT WHAT IS DRAWN: the pod with its two side plates of metal where they are printed; V sending"),
           ("tol_pairH_pod2", "with the pod as drawn since 2026-12-28, the H jack sending"),
           ("tol_pairH_x6", "the pod as drawn since 2026-12-28 and the aircraft, the H jack sending")]


if __name__ == "__main__":
    {"table": table, "below": below, "point": point, "make": make, "check": check, "pairs": pairs, "added": added}[sys.argv[1]](sys.argv[2:])
