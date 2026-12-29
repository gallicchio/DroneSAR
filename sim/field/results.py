#!/usr/bin/env python3
"""What the solved windows of sim/field/stretches.py mean: each stretch's numbers, with the chips joined on (cascade.py).

    EM=~/.local/micromamba/envs/em/bin/python
    $EM sim/field/results.py tx [NAME]     the transmit output: what the amplifier sees, loss to each jack's line, H into V
    $EM sim/field/results.py fl [NAME ...] the harmonic filter's lands alone, one line for each variant solved
    $EM sim/field/results.py rx            a receive input
    $EM sim/field/results.py lo            the oscillator's second splitter
    $EM sim/field/results.py anim tx|rx    the field for an animation: sim/em_lib/data/em3d/anim_*.npz

Computed, not measured. The copper has no loss in these solves: where a loss is given, the line's own (0.0266 dB/mm at 6 GHz, head/gen/stack.py)
is added by its length and said so.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cascade as CA                                                    # noqa: E402
import fieldmodel as FM                                                 # noqa: E402
import stretches as ST                                                  # noqa: E402

BAND = (5.65e9, 5.8e9, 5.925e9)
LINE_DB_MM = 0.0266                                                     # head/gen/stack.py LINE_LOSS at 6 GHz
PA_RL = 8.0                                                             # QPA9501's output return loss at 5.8 GHz, data sheet, typical


def db(x):
    return 20 * np.log10(np.abs(x) + 1e-30)


def at(f, g):
    return int(np.argmin(np.abs(f - g)))


def block(name, ports=None):
    """(f, S with nan as 0, window): what is not known (between two ports that no run drove) is second order where it is used."""
    w = ST.window(name)
    f, S, z, drv = FM.solved(w, ports)
    return f, np.nan_to_num(S), w


def spread(v):
    """(middle, low, high) of a set of values in dB: the median and the 5th and 95th of a hundred."""
    return tuple(float(np.percentile(v, q)) for q in (50, 5, 95))


def fmt(v, digits=1):
    m, lo, hi = spread(v)
    return ("%." + str(digits) + "f (%." + str(digits) + "f to %." + str(digits) + "f)") % (m, lo, hi)


# ---- the transmit output
def tx_join(f, S, on, rng, first="C", c_ref=0.0, spec=CA.PE42442, filt=None):
    """The copper's ten ports with the filter between 2 and 3 and the switch on 4 (common), 5 (H), 6 (V), 9, 10. Outer ports: the amplifier's pin, the
    H line, the V line. c_ref: the capacitance of the maker's own land, taken off at each end of the filter (the data sheet's table holds it)."""
    nf = len(f)
    blocks = {"cu": S, "fl": CA.lfcn(f, first) if filt is None else filt, "sw": CA.switch(nf, on, rng, spec),
              "da": CA.shunt_c(f, -c_ref), "db": CA.shunt_c(f, -c_ref)}
    links = [(("cu", 1), ("da", 0)), (("da", 1), ("fl", 0)), (("fl", 1), ("db", 0)), (("db", 1), ("cu", 2)),
             (("cu", 3), ("sw", 0)), (("cu", 4), ("sw", 1)), (("cu", 5), ("sw", 2)), (("cu", 8), ("sw", 3)), (("cu", 9), ("sw", 4))]
    return CA.connect(blocks, links, [("cu", 0), ("cu", 6), ("cu", 7)])


def ideal_tx():
    """The same ten ports with nothing between them but straight joins: what the chips alone would give."""
    s = np.zeros((10, 10), complex)
    for a, b in ((1, 2), (3, 4), (5, 7), (6, 8)):
        s[a - 1, b - 1] = s[b - 1, a - 1] = 1
    return s


def tx(name="tx", draws=300, out=print):
    f, S, w = block(name)
    k = [at(f, g) for g in BAND]
    fk = f[k]
    out("%s %s, board %s. dB at 5.65, 5.8, 5.925 GHz." % (w.name, w.key(), getattr(w, "board", "")))
    out("\nThe copper alone, every port in 50 ohm:")
    rows = [("amplifier's pin: return loss", 1, 1), ("amplifier's pin to filter's land", 2, 1), ("filter's input land: return loss", 2, 2),
            ("filter's output land: return loss", 3, 3), ("filter's land to switch's pin", 4, 3), ("switch's common pin: return loss", 4, 4),
            ("switch's H pin: return loss", 5, 5), ("H pin to the H jack's line", 7, 5), ("switch's V pin: return loss", 6, 6),
            ("V pin to the V jack's line", 8, 6), ("round the filter: land to land", 3, 2), ("H pin to V pin", 6, 5), ("H pin to the V jack's line", 8, 5),
            ("V pin to the H jack's line", 7, 6), ("common pin to H pin (round the switch)", 5, 4), ("common pin to V pin", 6, 4),
            ("amplifier's pin to the switch's common pin", 4, 1), ("amplifier's pin to the H jack's line", 7, 1),
            ("amplifier's pin to the V jack's line", 8, 1)]
    for t, i, j in rows:
        out("  %-46s %s" % (t, " ".join("%7.1f" % db(S[q, i - 1, j - 1]) for q in k)))
    hk = [at(f, g) for g in (11.3e9, 11.6e9, 11.85e9)]
    if f[-1] > 11.8e9:
        out("  at the second harmonic (11.3, 11.6, 11.85 GHz), land to land round the filter: %s dB; the filter itself gives 30.8 dB at 12 GHz (data sheet)" % (
            " ".join("%.1f" % db(S[q, 2, 1]) for q in hk)))
    # each land as a capacitance: what the filter's terminal sees more than 50 ohm
    for n, t in ((2, "input"), (3, "output")):
        y = (1 - S[:, n - 1, n - 1]) / (1 + S[:, n - 1, n - 1]) / 50
        out("  the filter's %s land looks into the board: %s mS in parallel with %s pF" % (
            t, " ".join("%.1f" % (1e3 * y[q].real) for q in k), " ".join("%.2f" % (1e12 * y[q].imag / (2 * np.pi * f[q])) for q in k)))
    res = {}
    for first in "CL":
        for c_ref in (0.0, 0.12e-12):
            for on, pol in ((1, "H"), (2, "V")):
                rng = np.random.default_rng(7)
                g11, thru, leak = [], [], []
                for _ in range(draws):
                    sx, _ = tx_join(fk, S[k], on, rng, first, c_ref)
                    g11.append(db(sx[:, 0, 0]))
                    thru.append(db(sx[:, on, 0]))
                    leak.append(db(sx[:, 3 - on, 0]) - db(sx[:, on, 0]))
                res[(first, c_ref, pol)] = [np.array(v) for v in (g11, thru, leak)]
    rng = np.random.default_rng(7)
    idl = []
    for _ in range(draws):
        sx, _ = tx_join(fk, np.tile(ideal_tx(), (3, 1, 1)), 1, rng, "C", 0.0)
        idl.append([db(sx[:, 0, 0]), db(sx[:, 1, 0]), db(sx[:, 2, 0]) - db(sx[:, 1, 0])])
    idl = np.array(idl)
    out("\nWith the filter's ladder and the switch joined on (%d draws of the switch's unknown phases; middle, and 5th to 95th of a hundred), at 5.8 GHz:" % draws)
    out("  %-58s %-24s %-24s %s" % ("", "amplifier sees, dB", "pin to jack's line, dB", "other jack's line, dB under"))
    out("  %-58s %-24s %-24s %s" % ("the chips alone, joined straight (no copper)", fmt(idl[:, 0, 1]), fmt(idl[:, 1, 1], 2), fmt(idl[:, 2, 1])))
    for (first, c_ref, pol), (g11, thru, leak) in res.items():
        t = "%s, ladder begins with %s, maker's land %s" % (pol, "C" if first == "C" else "L", "not taken off" if not c_ref else "%.2f pF taken off" % (c_ref * 1e12))
        out("  %-58s %-24s %-24s %s" % (t, fmt(g11[:, 1]), fmt(thru[:, 1], 2), fmt(leak[:, 1])))
    out("\nThe same over the band (ladder C and L together, the maker's land taken off and not; H then V): pin to jack's line, dB")
    for pol in "HV":
        v = np.concatenate([res[(a, c, pol)][1] for a in "CL" for c in (0.0, 0.12e-12)])
        out("  %s: %s" % (pol, "   ".join("%.3g GHz %s" % (g / 1e9, fmt(v[:, q], 2)) for q, g in enumerate(BAND))))
    return res


# ---- the transmit output from the three fine windows
def path_blocks(fq, flname="fl", wallname="wallw", swname="sw"):
    """The copper of the transmit output at the frequencies fq, from three windows: the amplifier's pin to the filter's input land (fl), the filter's output
    land with the switch and the first millimetres of both lines (sw), and the H line on through the wall and its 10 pF to 0.6 mm short of the jack's launch
    (wall or wallw). The piece of H line that sw and the wall window both hold (1.8 mm) is taken out again by a line of that length backwards."""
    f, Sf, wf = block(flname)
    k = [at(f, g) for g in fq]
    _, Ss, ws = block(swname)
    _, Sw, ww = block(wallname)
    d = dict(np.load(ww.file(2)))
    beta = float(np.real(d["beta2"][k[len(k) // 2]])) * f[k] / f[k[len(k) // 2]]      # rad/m at each frequency, from the wall window's own line
    over = (ww.rect[3] - 0.6) - (ws.rect[1] + 0.6)                      # mm between the two port planes: the wall window's lies south of sw's
    back = np.zeros((len(k), 2, 2), complex)
    back[:, 0, 1] = back[:, 1, 0] = np.exp(1j * beta * over * 1e-3)
    ix = {n: i for i, n in enumerate(ws.ports)}
    return f[k], Sf[k], Ss[k], Sw[k], back, ix


def path_join(P, on, rng, first="C", c_ref=0.0, spec=CA.PE42442, pa=None):
    """Outer ports: the amplifier's pin, the H line 0.6 mm short of the launch, the V line 6 mm from the switch. pa: the amplifier's own reflection, to see
    what stands on its pin from both sides (None: the pin is an outer port)."""
    fq, Sf, Ss, Sw, back, ix = P
    nf = len(fq)
    blocks = {"fl": Sf, "lad": CA.lfcn(fq, first), "da": CA.shunt_c(fq, -c_ref), "db": CA.shunt_c(fq, -c_ref), "sw": CA.switch(nf, on, rng, spec), "cu": Ss,
              "back": back, "wall": Sw}
    links = [(("fl", 1), ("da", 0)), (("da", 1), ("lad", 0)), (("lad", 1), ("db", 0)), (("db", 1), ("cu", ix[3])), (("cu", ix[4]), ("sw", 0)),
             (("sw", 1), ("cu", ix[5])), (("sw", 2), ("cu", ix[6])), (("sw", 3), ("cu", ix[9])), (("sw", 4), ("cu", ix[10])),
             (("cu", ix[11]), ("back", 0)), (("back", 1), ("wall", 1))]
    return CA.connect(blocks, links, [("fl", 0), ("wall", 0), ("cu", ix[12])])


def txpath(flname="fl", wallname="wallw", swname="sw", draws=300, out=print, quiet=False):
    P = path_blocks(BAND, flname, wallname, swname)
    fq, Sf, Ss, Sw, back, ix = P
    straight = (fq, np.tile(np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], complex), (3, 1, 1)), None, np.tile(np.array([[0, 1], [1, 0]], complex), (3, 1, 1)),
                np.tile(np.array([[0, 1], [1, 0]], complex), (3, 1, 1)), ix)
    s0 = np.zeros((len(ix), len(ix)), complex)
    for a, b in ((3, 4), (5, 11), (6, 12)):
        s0[ix[a], ix[b]] = s0[ix[b], ix[a]] = 1
    straight = (fq, straight[1], np.tile(s0, (3, 1, 1)), straight[3], straight[4], ix)
    res = {}
    for label, PP in (("copper", P), ("straight", straight)):
        for first in "CL":
            for c_ref in (0.0, 0.15e-12):
                for on, pol in ((1, "H"), (2, "V")):
                    rng = np.random.default_rng(7)
                    v = []
                    for _ in range(draws):
                        sx, _ = path_join(PP, on, rng, first, c_ref)
                        v.append([db(sx[:, 0, 0]), db(sx[:, on, 0]), db(sx[:, 3 - on, 0]) - db(sx[:, on, 0])])
                    res[(label, first, c_ref, pol)] = np.array(v)
    if quiet:
        return res
    out("The transmit output from the windows %s, %s and %s; filter as a ladder, switch from its data sheet with %d draws of its unknown phases." % (flname, swname, wallname, draws))
    out("Middle, and 5th to 95th of a hundred, at 5.8 GHz. 'straight': the same chips joined with no copper between them. Line loss is not in these (no loss in the solve).")
    out("  %-66s %-24s %-26s %s" % ("", "amplifier's pin sees, dB", "pin to line at the jack, dB", "other line, dB under"))
    for (label, first, c_ref, pol), v in res.items():
        t = "%s, %s, ladder begins with %s, maker's land %s" % (label, pol, first, "not taken off" if not c_ref else "%.2f pF taken off" % (c_ref * 1e12))
        out("  %-66s %-24s %-26s %s" % (t, fmt(v[:, 0, 1]), fmt(v[:, 1, 1], 2), fmt(v[:, 2, 1])))
    out("Over the band, H, every ladder and land together: pin to line at the jack %s dB at 5.65 / 5.8 / 5.925 GHz; straight %s" % (
        " / ".join(fmt(np.concatenate([res[("copper", a, c, "H")][:, 1, q] for a in "CL" for c in (0.0, 0.15e-12)]), 2) for q in range(3)),
        " / ".join(fmt(np.concatenate([res[("straight", a, c, "H")][:, 1, q] for a in "CL" for c in (0.0, 0.15e-12)]), 2) for q in range(3))))
    return res


# ---- the filter's lands alone
def fl(names=("fl",), draws=200, out=print):
    out("The amplifier's pin to the switch's common pin through the filter's ladder; the switch's pin ends in its 12 dB return loss with an unknown phase.")
    out("%-8s %-22s %-22s %-30s %-30s %s" % ("window", "land in: mS, pF", "land out: mS, pF", "loss dB, ladder C (5.65/5.8/5.925)", "loss dB, ladder L", "amplifier sees dB: C, L at 5.8"))
    for name in names:
        try:
            f, S, w = block(name)
        except FileNotFoundError:
            out("%-8s not solved" % name)
            continue
        k = [at(f, g) for g in BAND]
        land = []
        for n in (2, 3):
            y = (1 - S[:, n - 1, n - 1]) / (1 + S[:, n - 1, n - 1]) / 50
            land.append("%.1f, %.2f" % (1e3 * y[k[1]].real, 1e12 * y[k[1]].imag / (2 * np.pi * f[k[1]])))
        cols = []
        for first in "CL":
            sx, _ = CA.connect({"cu": S[k], "fl": CA.lfcn(f[k], first)}, [(("cu", 1), ("fl", 0)), (("fl", 1), ("cu", 2))], [("cu", 0), ("cu", 3)])
            cols.append((" ".join("%.2f" % -db(sx[q, 1, 0]) for q in range(3)), "%.1f" % -db(sx[1, 0, 0])))
        out("%-8s %-22s %-22s %-30s %-30s %s, %s" % (name, land[0], land[1], cols[0][0], cols[1][0], cols[0][1], cols[1][1]))


# ---- generic: a window's table over 5.0 to 6.5 GHz
def table(name, pairs=None, out=print, ports=None):
    """S in dB at 5.0, 5.65, 5.8, 5.925, 6.5 GHz for the pairs given (to, from), or all that were driven; then the checks of the solve itself."""
    f, S, w = block(name, ports)
    names = list(ports or w.ports)
    nm = getattr(w, "names", {})
    k = [at(f, g) for g in (5.0e9, 5.65e9, 5.8e9, 5.925e9, 6.5e9)]
    drv = [j for j, m in enumerate(names) if os.path.exists(w.file(m))]
    out("%s %s: dB at 5.0, 5.65, 5.8, 5.925, 6.5 GHz" % (w.name, w.key()))
    for i, j in (pairs or [(a, b) for b in [names[d] for d in drv] for a in names]):
        out("  S(%2s,%2s) %-34s <- %-34s %s" % (i, j, nm.get(i, ""), nm.get(j, ""), " ".join("%7.1f" % db(S[q, names.index(i), names.index(j)]) for q in k)))
    band = (f >= 5.0e9) & (f <= 6.5e9)
    full = len(drv) == len(names)
    pw = [(np.abs(S[band][:, :, j]) ** 2).sum(axis=1).max() for j in drv]
    rc = max([np.abs(S[band][:, i, j] - S[band][:, j, i]).max() for i in drv for j in drv] or [0])
    out("  the solve itself, 5.0 to 6.5 GHz: most power out for one in %.3f (1 or less: nothing is made); S(i,j) against S(j,i) differ by %.4f at most%s" % (
        max(pw), rc, "" if full else "; %d of %d ports driven" % (len(drv), len(names))))
    info = [dict(np.load(w.file(names[j])))["info"] for j in drv]
    import json
    inf = [json.loads(str(q)) for q in info]
    out("  %d cells, least step %s mm, %s s each, ran %s ns, what still went on at the end: %s dB" % (
        inf[0]["cells"], inf[0]["least"], "/".join(str(q["seconds"]) for q in inf), "/".join(str(q["steps_ns"]) for q in inf), "/".join(str(q.get("tail_db")) for q in inf)))
    return f, S, w


def land_c(f, S, n, q):
    """What a 50 ohm port sees more than 50 ohm, as a capacitance in pF (the other ports ended in 50 ohm)."""
    y = (1 - S[q, n, n]) / (1 + S[q, n, n]) / 50
    return 1e12 * y.imag / (2 * np.pi * f[q]), 1e3 * y.real


# ---- a receive input
BALUN = np.array([[1, 2, -2], [2, 1, 2], [-2, 2, 1]], complex) / 3      # a 1:1 transformer with no centre tap, each port in 50 ohm: single side, leg P, leg N
FL20 = dict(loss=0.63, rl=17.0)                                        # DEA165538BT-2263A1, data sheet, typical (0.85 dB and 12 dB at worst)
LNA_RL_IN, LNA_RL_OUT, BALUN_LOSS = 10.0, 9.0, 0.8                     # QPL9503 data sheet; HHM1907B1 data sheet, at most


def mixer_in(z_odd=25.0, z_even=1e6):
    """The mixer's two RF pins as a load: z_odd from each pin to the middle (50 ohm across the pair), z_even from each pin to ground when both move together."""
    go, ge = (z_odd - 50) / (z_odd + 50), (z_even - 50) / (z_even + 50)
    return np.array([[ge + go, ge - go], [ge - go, ge + go]], complex) / 2


def rxb_ideal(f):
    """The same parts between the amplifier's output pin and the mixer's pair with no copper at all, each an ideal part, in 50 ohm: the choke
    (18 nH with its own capacitance, stretches.CHOKE) to ground, 5.6 pF in the line, 0.4 pF to ground, an ideal balun, 1.5 pF in each leg, the
    mixer as 50 ohm across the pair. (dB that reach the mixer, return loss at the pin)"""
    w = 2 * np.pi * np.asarray(f)
    zl = 50 + 2 / (1j * w * 1.5e-12)
    y = 1 / zl + 1j * w * 0.4e-12
    z = 1 / y + 1 / (1j * w * 5.6e-12)
    y = 1 / z + 1 / (1j * w * ST.CHOKE[0]) + 1j * w * ST.CHOKE[1]
    g = (1 / 50 - y) / (1 / 50 + y)
    return 10 * np.log10(1 - np.abs(g) ** 2), -db(g)


def rx(draws=300, out=print):
    f, S, w = table("rxa", [(1, 1), (2, 1), (2, 2), (3, 3), (4, 3), (4, 4), (3, 2), (4, 1), (5, 4), (5, 3)], out)
    q = at(f, 5.8e9)
    for n, t in ((2, "jack side"), (3, "amplifier side")):
        c, g = land_c(f, S, n - 1, q)
        out("  the band filter's land on the %s looks into the board: %.1f mS with %.2f pF" % (t, g, c))
    k = [at(f, g) for g in BAND]
    rng = np.random.default_rng(3)
    got = {"copper": [], "straight": []}
    straight = np.zeros((5, 5), complex)
    for i, j in ((0, 1), (2, 3)):
        straight[i, j] = straight[j, i] = 1
    for _ in range(draws):
        ph = np.exp(2j * np.pi * rng.uniform(size=4))
        fl_ = CA.flat_two_port(f[k], FL20["loss"], FL20["rl"], np.angle(ph[0]), np.angle(ph[1]), np.angle(ph[2]))
        gl = 10 ** (-LNA_RL_IN / 20) * ph[3]
        for name, cu in (("copper", S[k]), ("straight", np.tile(straight, (3, 1, 1)))):
            sx, wv = CA.connect({"cu": cu, "fl": fl_, "lna": CA.one_port(gl, 3)}, [(("cu", 1), ("fl", 0)), (("fl", 1), ("cu", 2)), (("cu", 3), ("lna", 0))], [("cu", 0)])
            a = wv([1.0])[("lna", 0)]
            got[name].append(10 * np.log10(np.abs(a) ** 2 * (1 - abs(gl) ** 2)))
    out("  jack's line to the power the amplifier's input takes (filter %.2f dB and %.0f dB, amplifier's input %.0f dB, phases drawn), at 5.65, 5.8, 5.925 GHz:" % (
        FL20["loss"], FL20["rl"], LNA_RL_IN))
    for name in ("straight", "copper"):
        v = np.array(got[name])
        out("    %-9s %s" % (name, "   ".join(fmt(v[:, i], 2) for i in range(3))))
    d = np.array(got["copper"]) - np.array(got["straight"])
    out("    the copper costs %s dB at 5.8 GHz draw by draw (its own loss, about %.2f dB for the 7.4 mm of line on ANT_R1, RX1_F and LNA21_I, comes on top)" % (fmt(d[:, 1], 2), 7.4 * LINE_DB_MM))

    try:
        f, S, w = table("rxb", [(1, 1), (2, 1), (2, 2), (5, 3), (6, 4), (3, 3), (4, 4), (5, 5), (6, 6), (6, 3), (5, 4), (4, 3), (6, 5), (7, 1), (5, 1)], out)
    except FileNotFoundError:
        out("rxb: not solved")
        return
    k = [at(f, g) for g in BAND]
    r = S[:, 5, 3] / S[:, 4, 2]
    out("  the pair from the balun to the mixer, leg N against leg P: %s dB, %s degrees at 5.65, 5.8, 5.925 GHz (the balun itself: 2.5 dB and 10 degrees at most)" % (
        " ".join("%+.2f" % db(r[i]) for i in k), " ".join("%+.1f" % np.angle(r[i], deg=True) for i in k)))
    for ze in (1e6, 100.0):
        res = []
        for cu in (S[k], None):
            if cu is None:
                cu = np.zeros((7, 7), complex)
                for i, j in ((0, 1), (2, 4), (3, 5)):
                    cu[i, j] = cu[j, i] = 1
                cu = np.tile(cu, (3, 1, 1))
            mx = np.tile(mixer_in(z_even=ze), (3, 1, 1))
            sx, wv = CA.connect({"cu": cu, "bal": np.tile(BALUN, (3, 1, 1)), "mix": mx},
                                [(("cu", 1), ("bal", 0)), (("cu", 2), ("bal", 1)), (("cu", 3), ("bal", 2)), (("cu", 4), ("mix", 0)), (("cu", 5), ("mix", 1))], [("cu", 0)])
            ww = wv([1.0])
            a = np.array([ww[("mix", 0)], ww[("mix", 1)]]).T
            b = np.einsum("fij,fj->fi", mx, a)
            res.append((10 * np.log10((np.abs(a) ** 2).sum(axis=1) - (np.abs(b) ** 2).sum(axis=1) + 1e-30), db(sx[:, 0, 0])))
        out("  amplifier's output pin (50 ohm) to the power the mixer's pair takes (ideal 1:1 balun, mixer 50 ohm across the pair, %s to ground in common):" % (
            "open" if ze > 1e5 else "%.0f ohm" % ze))
        idl = rxb_ideal(f[k])
        out("    with the copper %s dB, the pin sees %s dB; the same parts as ideal ones with no copper %s dB, %s dB" % (
            " ".join("%.2f" % v for v in res[0][0]), " ".join("%.1f" % -v for v in res[0][1]), " ".join("%.2f" % v for v in idl[0]), " ".join("%.1f" % v for v in idl[1])))
    y = (1 - S[:, 1, 1]) / (1 + S[:, 1, 1]) / 50
    q = k[1]
    out("  seen from the balun's single side toward the amplifier's pin (50 ohm): %.1f mS with %.2f pF, where the amplifier's application circuit draws 0.4 pF" % (
        1e3 * y[q].real, 1e12 * y[q].imag / (2 * np.pi * f[q])))


# ---- the oscillator's second splitter
def lo(draws=300, out=print):
    f, S, w = table("lo", None, out)
    k = [at(f, g) for g in BAND]
    out("  an ideal star of three 16.5 ohm resistors gives -6.0 dB to each arm, -6.0 dB from arm to arm and a perfect match; the lines LO_1 and LO_2, 8.5 and 10.5 mm on the board, lose %.2f and %.2f dB more" % (
        8.5 * LINE_DB_MM, 10.5 * LINE_DB_MM))
    rng = np.random.default_rng(5)
    v = []
    for _ in range(draws):
        g = 10 ** (-10.0 / 20) * np.exp(2j * np.pi * rng.uniform(size=2))
        sx, wv = CA.connect({"cu": S[k], "b1": CA.one_port(g[0], 3), "b2": CA.one_port(g[1], 3)}, [(("cu", 1), ("b1", 0)), (("cu", 2), ("b2", 0))], [("cu", 0)])
        ww = wv([1.0])
        v.append([10 * np.log10(np.abs(ww[("b1", 0)]) ** 2 * (1 - abs(g[0]) ** 2)), 10 * np.log10(np.abs(ww[("b2", 0)]) ** 2 * (1 - abs(g[1]) ** 2))])
    v = np.array(v)
    out("  with each balun's 10 dB return loss at an unknown phase, the power each takes of what comes down the line, at 5.8 GHz: receiver 1 %s dB, receiver 2 %s dB" % (
        fmt(v[:, 0, 1], 2), fmt(v[:, 1, 1], 2)))
    out("  ripple over the band, middle: %.2f and %.2f dB" % (np.median(np.ptp(v[:, 0, :], axis=1)), np.median(np.ptp(v[:, 1, :], axis=1))))


# ---- a line under a frame's wall
def wall(out=print):
    f, S0, w0 = table("wall", [(1, 1), (2, 2), (2, 1)], out)
    f, S1, w1 = table("wallw", [(1, 1), (2, 2), (2, 1)], out)
    k = [at(f, g) for g in (5.0e9, 5.65e9, 5.8e9, 5.925e9, 6.5e9)]
    out("  what the wall adds, seen from the switch's side (S22 with the wall less S22 without, same plane): %s dB" % " ".join("%.1f" % db(S1[q, 1, 1] - S0[q, 1, 1]) for q in k))
    out("  through: %s dB with the wall, %s dB without" % (" ".join("%.3f" % db(S1[q, 1, 0]) for q in k), " ".join("%.3f" % db(S0[q, 1, 0]) for q in k)))
    lost = lambda S: [10 * np.log10(max(1e-9, 1 - abs(S[q, 0, 1]) ** 2 - abs(S[q, 1, 1]) ** 2)) for q in k]      # noqa: E731
    out("  power that neither comes back nor goes through (leaves the copper; the solve has no loss): %s dB with the wall, %s dB without" % (
        " ".join("%.1f" % v for v in lost(S1)), " ".join("%.1f" % v for v in lost(S0))))
    out("  sim/notch.py (a cross-section): 50.7 ohm in the open, 48.5 ohm under the wall, 54 dB of return loss for the 0.2 mm")


# ---- the dummy load on the switch's fourth way
def ld(names=("ld", "lda", "ldb", "ldc"), draws=400, out=print):
    out("The dummy load seen from the switch's load pin (50 ohm): return loss at 5.0, 5.65, 5.8, 5.925, 6.5 GHz; what it is as a conductance with a capacitance")
    out("beside it at 5.8 GHz; the sample that leaves through the 1 kohm and the 10 pF into 50 ohm; and what the switch's common pin then shows")
    out("(PE42442: 1.9 dB through, 12 dB of its own at an unknown phase; middle, 5th and 95th of a hundred).")
    for name in names:
        try:
            f, S, w = block(name)
        except FileNotFoundError:
            out("  %-4s not solved" % name)
            continue
        k = [at(f, g) for g in (5.0e9, 5.65e9, 5.8e9, 5.925e9, 6.5e9)]
        q = k[2]
        c, g = land_c(f, S, 0, q)
        rng = np.random.default_rng(11)
        t, own = 10 ** (-CA.PE42442["loss"] / 20), 10 ** (-CA.PE42442["rl_on"] / 20)
        seen = [db(own * np.exp(2j * np.pi * rng.uniform()) + t * t * S[q, 0, 0] * np.exp(2j * np.pi * rng.uniform())) for _ in range(draws)]
        out("  %-4s return loss %s dB; %.1f mS with %+.2f pF; sample %s dB; the common pin shows %s dB" % (
            name, " ".join("%.1f" % -db(S[i, 0, 0]) for i in k), g, c, " ".join("%.1f" % db(S[i, 1, 0]) for i in k), fmt(-np.array(seen))))


# ---- from the transmit copper to a receiver's input
def iso(names=("iso", "isow", "isol"), out=print):
    for name in names:
        try:
            table(name, [(2, 1), (1, 1), (3, 1), (4, 1), (5, 1), (6, 1)], out)
        except FileNotFoundError:
            out("%s: not solved" % name)


# ---- the field, for pictures
def field(w, n, fq=5.8e9):
    """(x, y, E): the vertical field midway between the top copper and In1 when port n is driven, for a wave of 1 (root watt) running into that port,
    at the kept frequency nearest fq. V/m. Positive is up; under a line at +V it points down."""
    d = np.load(w.file(n))
    f = d["f"]
    q = int(np.argmin(np.abs(d["dump_f"] - fq)))
    i = at(f, d["dump_f"][q])
    assert abs(f[i] - d["dump_f"][q]) < 1e6, "the kept frequency is not on the ports' list"
    z = 50.0 if w.P[n]["kind"] == "pad" else float(np.real(d["z%s" % n][i]))
    a0 = (d["v%s" % n][i] + z * d["i%s" % n][i]) / 2 / np.sqrt(z)
    return d["dump_x"], d["dump_y"], d["Ez"][q] / a0


def on_grid(x, y, E, gx, gy):
    """E[nx, ny] on the solver's own lines, laid on the even grid gx, gy: [ny, nx], 0 outside."""
    from scipy.interpolate import RegularGridInterpolator
    out = np.zeros((len(gy), len(gx)), complex)
    X, Y = np.meshgrid(gx, gy)
    for part in (np.real, np.imag):
        r = RegularGridInterpolator((x, y), part(E), bounds_error=False, fill_value=0.0)
        out += (1 if part is np.real else 1j) * r(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
    return out


def copper(w, layer="F.Cu"):
    """The layer's copper in the window as text (WKT), with the net of each piece."""
    return [g.wkt for l, g, net in w.shapes() if l == layer], [net for l, g, net in w.shapes() if l == layer]


def save_anim(name, gx, gy, E, w_list, note, extra=None, frames=32):
    ph = np.arange(frames) * 2 * np.pi / frames
    fr = np.real(E[None] * np.exp(1j * ph)[:, None, None])
    peak = float(np.abs(E).max())
    wkt, nets = [], []
    for w in w_list:
        a, b = copper(w)
        wkt += a
        nets += b
    out = dict(x=gx.astype("f4"), y=gy.astype("f4"), E=E.astype(np.complex64), frames=(fr / peak).astype("f2"), peak=peak, phases=ph.astype("f4"), f=5.8e9,
               copper_wkt=np.array(wkt), copper_net=np.array(nets), note=note)
    out.update(extra or {})
    path = os.path.join(FM.RAW, "anim_%s.npz" % name)
    np.savez_compressed(path, **out)
    print("wrote sim/em_lib/data/em3d/anim_%s.npz: %d by %d points, %d frames, %.1f MB" % (name, len(gx), len(gy), frames, os.path.getsize(path) / 1e6))


def tx_weights(on=1, first="L", rng=None, flname="fl", swname="sw", c_ref=0.15e-12):
    """The waves that run into the copper's ports 1 to 6 at 5.8 GHz for a wave of 1 out of the amplifier (taken as a matched source), from the fine
    windows: `fl` to the switch's common pin, the filter's ladder between its lands (c_ref: the maker's own land, taken off at each end), the switch
    with the data sheet's figures and phases of zero."""
    f, Sf, wf = block(flname)
    q = [at(f, 5.8e9)]
    _, Ss, ws = block(swname)
    names = list(ws.ports)
    ix = {n: names.index(n) for n in names}
    sw_ = CA.switch(1, on, np.random.default_rng(0)) if rng is None else CA.switch(1, on, rng)
    if rng is None:
        sw_ = np.abs(sw_) * np.exp(1j * np.pi * (np.abs(sw_) > 0.5))    # no phase known: through path turned by half a turn, the rest in phase
    blocks = {"fl": Sf[q], "lad": CA.lfcn(f[q], first), "da": CA.shunt_c(f[q], -c_ref), "db": CA.shunt_c(f[q], -c_ref), "sw": sw_, "cu": Ss[q]}
    links = [(("fl", 1), ("da", 0)), (("da", 1), ("lad", 0)), (("lad", 1), ("db", 0)), (("db", 1), ("fl", 2)), (("fl", 3), ("sw", 0)), (("sw", 1), ("cu", ix[5])),
             (("sw", 2), ("cu", ix[6])), (("sw", 3), ("cu", ix[9])), (("sw", 4), ("cu", ix[10]))]
    sx, wv = CA.connect(blocks, links, [("fl", 0), ("cu", ix[11]), ("cu", ix[12])])
    ww = wv([1.0, 0, 0])
    a = {1: ww[("fl", 0)][0], 2: ww[("fl", 1)][0], 3: ww[("fl", 2)][0], 4: ww[("fl", 3)][0], 5: ww[("cu", ix[5])][0], 6: ww[("cu", ix[6])][0]}
    return a, sx[0]


def anim_tx(name="txc", on=1, step=0.06, flname="fl", swname="sw", tag=""):
    """The transmit output's field at 5.8 GHz from the whole-path window: the sum of the driven runs, each weighed by the wave the chips send into that port."""
    w = ST.window(name)
    a, sx = tx_weights(on, flname=flname, swname=swname)
    print("%s: the amplifier's pin sees %.1f dB; to the H line %.2f dB, to the V line %.1f dB (no loss in the copper)" % (name, db(sx[0, 0]), db(sx[1, 0]), db(sx[2, 0])))
    x0, y0, x1, y1 = w.rect
    gx, gy = np.arange(x0, x1 + 1e-9, step), np.arange(y0, y1 + 1e-9, step)
    E = np.zeros((len(gy), len(gx)), complex)
    used = []
    for n, an in a.items():
        if os.path.exists(w.file(n)):
            x, y, e = field(w, n)
            E += an * on_grid(x, y, e, gx, gy)
            used.append(n)
    print("waves into the copper's ports (root watt, for 1 out of the amplifier): " + ", ".join("%d: %.3f at %.0f deg" % (n, abs(v), np.angle(v, deg=True)) for n, v in a.items()))
    print("ports whose runs are in the picture: %s" % used)
    note = ("Vertical electric field (V/m, positive up) midway between the top copper and In1, 5.8 GHz, for 1 W out of the amplifier's pin taken as a matched "
            "source, the switch set to %s. COMPUTED (openEMS, window %s %s of the board %s; copper and dielectric without loss), not measured. "
            "The filter and the switch are not field problems: the waves that leave them into the copper are from sim/field/cascade.py (a ladder fitted to the "
            "filter's data sheet, the one that begins with an inductor, with 0.15 pF taken off each end for the maker's own land, an estimate; the switch's "
            "data-sheet loss with a phase of half a turn, its true phase is not known), so the phase steps across the two chips "
            "are a choice and the field inside their outlines means nothing. Runs summed: ports %s of %s. E is complex [y, x]: a frame at phase p is Re(E exp(jp)); "
            "frames holds 32 of them divided by peak. x, y in board millimetres (y grows southward). copper_wkt: the top layer's copper in the same millimetres."
            % ("H" if on == 1 else "V", w.name, w.key(), getattr(w, "board", ""), used, sorted(a)))
    save_anim("tx_%s%s" % ("h" if on == 1 else "v", tag), gx, gy, E, [w], note, dict(weights=np.array([a[n] for n in sorted(a)]), weight_ports=np.array(sorted(a))))


def anim_rx(step=0.04, gain_db=21.6):
    """Receiver 1 from the jack's line to the mixer's pins: two windows side by side, joined in the middle of the low-noise amplifier."""
    fa, Sa, wa = block("rxa")
    fb, Sb, wb = block("rxb")
    q = [at(fa, 5.8e9)]
    ph0 = 0.0
    fl_ = CA.flat_two_port(fa[q], FL20["loss"], FL20["rl"], -np.pi / 2, ph0, ph0)
    gl = 10 ** (-LNA_RL_IN / 20)
    sx, wv = CA.connect({"cu": Sa[q], "fl": fl_, "lna": CA.one_port(gl, 1)}, [(("cu", 1), ("fl", 0)), (("fl", 1), ("cu", 2)), (("cu", 3), ("lna", 0))], [("cu", 0)])
    ww = wv([1.0])
    a_a = {n + 1: ww[("cu", n)][0] for n in range(4)}
    into_lna = ww[("lna", 0)][0]
    g = 10 ** (gain_db / 20)
    mx = mixer_in()[None]
    sy, wv2 = CA.connect({"cu": Sb[q], "bal": BALUN[None] * 10 ** (-BALUN_LOSS / 20), "mix": mx},
                         [(("cu", 1), ("bal", 0)), (("cu", 2), ("bal", 1)), (("cu", 3), ("bal", 2)), (("cu", 4), ("mix", 0)), (("cu", 5), ("mix", 1))], [("cu", 0)])
    w2 = wv2([-g * into_lna])                                           # the amplifier turns the wave over (a choice: its phase is not in the data sheet)
    a_b = {n + 1: w2[("cu", n)][0] for n in range(6)}
    x0, x1 = wb.rect[0], wa.rect[2]
    y0, y1 = max(wa.rect[1], wb.rect[1]), min(wa.rect[3], wb.rect[3])
    gx, gy = np.arange(x0, x1 + 1e-9, step), np.arange(y0, y1 + 1e-9, step)
    Ea, Eb = np.zeros((len(gy), len(gx)), complex), np.zeros((len(gy), len(gx)), complex)
    for n, an in a_a.items():
        x, y, e = field(wa, n)
        Ea += an * on_grid(x, y, e, gx, gy)
    for n, an in a_b.items():
        x, y, e = field(wb, n)
        Eb += an * on_grid(x, y, e, gx, gy)
    seam = 85.9                                                         # the middle of the low-noise amplifier's ground pad
    Ea[:, gx < seam] = 0
    Eb[:, gx >= seam] = 0
    E = Ea + Eb / g
    note = ("Vertical electric field (V/m, positive up) midway between the top copper and In1, 5.8 GHz, receiver 1, for 1 W arriving on the jack's line "
            "(far more than any echo: the field scales with the root of the power). COMPUTED (openEMS, windows rxa %s east of x = %.1f mm and rxb %s west of it, "
            "board %s; no loss in copper or dielectric), not measured. The band filter, the amplifier, the balun and the mixer are not field problems: band filter "
            "%.2f dB and %.0f dB return loss, the amplifier's input %.0f dB, its gain %.1f dB with the wave turned over, an ideal 1:1 balun with %.1f dB of loss, "
            "the mixer 50 ohm across its pair; phases across the chips are a choice. E_before and E_after are the two halves at their true size; E (and frames) "
            "has the half after the amplifier divided by its voltage gain (%.1f) so that both can be seen with one scale. A frame at phase p is Re(E exp(jp)). "
            "x, y in board millimetres (y grows southward)."
            % (wa.key(), seam, wb.key(), getattr(wa, "board", ""), FL20["loss"], FL20["rl"], LNA_RL_IN, gain_db, BALUN_LOSS, g))
    save_anim("rx1", gx, gy, E, [wa, wb], note, dict(E_before=Ea.astype(np.complex64), E_after=Eb.astype(np.complex64), seam=seam, lna_voltage_gain=g))


def main(a):
    if not a:
        print(__doc__)
    elif a[0] == "tx":
        tx(*(a[1:2] or ["tx"]))
    elif a[0] == "wall":
        wall()
    elif a[0] == "iso":
        iso(a[1:] or ("iso", "isow", "isol"))
    elif a[0] == "txpath":
        txpath(*a[1:4])
    elif a[0] == "fl":
        fl(a[1:] or ["fl", "fla", "flb", "flc", "flf"])
    elif a[0] == "anim":
        if a[1] == "rx":
            anim_rx()
        elif a[1] in ("txo", "txvo"):                                   # the board with the openings and vias proposed under the harmonic filter
            anim_tx("txchd", on=2 if a[1] == "txvo" else 1, flname="flhd", swname="swh", tag="_opened")
        else:
            anim_tx(*(a[2:3] or ["txc"]), on=2 if a[1] == "txv" else 1)
    elif a[0] == "ld":
        ld(a[1:] or ("ld", "lda", "ldb", "ldc"))
    elif a[0] == "rx":
        rx()
    elif a[0] == "lo":
        lo()
    elif a[0] == "table":
        for n in a[1:]:
            table(n)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
