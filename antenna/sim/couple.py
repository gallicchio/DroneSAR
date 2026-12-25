#!/usr/bin/env python3
"""How much of what one panel sends arrives in the jack of another, wherever the two stand, from the fields of one panel alone.
COMPUTED, NOT MEASURED.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/sim/couple.py check                          the arithmetic on two short dipoles, whose fields are known in closed form (seconds)
    $PY antenna/sim/couple.py test  CASE_H CASE_V            is the arithmetic right? (Friis far away; the panel's own gain)
    $PY antenna/sim/couple.py table CASE_H CASE_V            the placements in PLACES below, all four pairs of polarizations

antenna/sim/solve_panel.py keeps, for each jack driven, the electric and magnetic field on a box 5 mm round the panel, at five frequencies in
the band. By Huygens the box's fields are the panel: they give its field anywhere outside. By reciprocity (Lorentz, over the box round
the second panel, field 1 the first panel's and field 2 the second's own when it sends)

    S21 = integral of (E1 x H2 - E2 x H1) . dS / (2 a1 a2)

with a1 and a2 the waves into the two jacks. What this leaves out: what the first panel's field does when it bounces between the two, and
whatever else stands near (the aircraft, a mount, a fence). The boxes must not touch: 100 mm between centres at least, side by side.
One full solve of two panels checks it (solve_panel.py pair).
"""
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):          # or numpy takes every core of a shared machine
    os.environ.setdefault(_v, "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ.get("EM_SCRATCH") or os.path.join(HERE, "out")
C0, ETA = 299792458.0, 376.730313

# what: (shift of the second panel from the first, mm: along x (the track), y (up), z (the way they look); turned in its own plane by, degrees)
PLACES = [("side by side along the track, %d mm between centres" % d, (d, 0, 0), 0) for d in (110, 150, 200, 216, 250, 300, 400)] + \
         [("one above the other, %d mm between centres" % d, (0, d, 0), 0) for d in (110, 150, 200, 216, 250, 300, 400)] + \
         [("corner to corner: %d mm along, %d mm up" % d, (d[0], d[1], 0), 0) for d in ((110, 110), (150, 150), (200, 200), (200, 110), (110, 200), (300, 150))] + \
         [("side by side, 150 mm, the second turned half round", (150, 0, 0), 180), ("one above the other, 150 mm, the second turned half round", (0, 150, 0), 180),
          ("on opposite sides of the aircraft, back to back, 150 mm", (0, 0, -150), "back"), ("back to back, 250 mm", (0, 0, -250), "back")]


class Box:
    """One panel's fields as currents on its box: positions (m), J, M, normal area vectors, at frequency number i, for 1 sqrt(W) into the jack."""

    def __init__(self, name, step=2):
        d = np.load(os.path.join(TMP, name + "_box.npz"))
        self.f = d["f"]
        self.r, self.E, self.H, self.dS = [], [], [], []
        for n in range(6):
            ax = n // 2
            m = [d["E%d%s" % (n, k)].astype(float) * d_unit(d) for k in "xyz"]
            E, H = d["E%d" % n], d["H%d" % n]
            E, H = order(E, m), order(H, m)
            u, v = [k for k in range(3) if k != ax]
            iu, iv = pick(m[u], step), pick(m[v], step)
            wu, wv = weights(m[u][iu]), weights(m[v][iv])
            g = np.meshgrid(m[u][iu], m[v][iv], indexing="ij")
            r = np.zeros((g[0].size, 3))
            r[:, u], r[:, v], r[:, ax] = g[0].ravel(), g[1].ravel(), m[ax][0]
            nrm = np.zeros(3)
            nrm[ax] = 1.0 if n % 2 else -1.0
            sel = [slice(None)] * 5
            sel[2 + ax] = 0
            Es, Hs = E[tuple(sel)], H[tuple(sel)]                                   # f, comp, u, v
            Es, Hs = Es[:, :, iu][:, :, :, iv], Hs[:, :, iu][:, :, :, iv]
            self.r.append(r)
            self.E.append(Es.reshape(Es.shape[0], 3, -1).transpose(0, 2, 1))
            self.H.append(Hs.reshape(Hs.shape[0], 3, -1).transpose(0, 2, 1))
            self.dS.append(np.outer(np.outer(wu, wv).ravel(), nrm))
        self.r, self.dS = np.concatenate(self.r), np.concatenate(self.dS)
        a = d["a"][:, None, None]
        self.E, self.H = np.concatenate(self.E, 1) / a, np.concatenate(self.H, 1) / a

    def moved(self, shift, turn):
        """The same panel elsewhere: turned about z (degrees) or facing the other way ("back", turned about y), then shifted (mm)."""
        if turn == "back":
            R = np.diag([-1.0, 1.0, -1.0])
        else:
            t = np.radians(turn)
            R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1.0]])
        b = object.__new__(Box)
        b.f, b.r, b.dS = self.f, self.r @ R.T + np.array(shift) * 1e-3, self.dS @ R.T
        b.E, b.H = self.E @ R.T, self.H @ R.T
        return b


def d_unit(d):
    return 1.0 if abs(d["E0x"]).max() < 1.0 else 1e-3                               # openEMS writes the mesh in metres


def order(a, m):
    """To (frequency, component, x, y, z), however the file has it."""
    want = (3, len(m[0]), len(m[1]), len(m[2]))
    if a.shape[1:] == want:
        return a
    if a.shape[1:] == (3, want[3], want[2], want[1]):
        return a.transpose(0, 1, 4, 3, 2)
    raise ValueError("fields of shape %s on a mesh %s" % (a.shape, want))


def pick(q, step):
    i = np.arange(0, len(q), step)
    return i if i[-1] == len(q) - 1 else np.append(i, len(q) - 1)


def weights(q):
    w = np.zeros(len(q))
    d = np.diff(q)
    w[:-1] += d / 2
    w[1:] += d / 2
    return w


def field(b, i, pts, chunk=400):
    """The panel's E and H at points pts (m), from the currents on its box."""
    k = 2 * np.pi * b.f[i] / C0
    J, M = np.cross(b.dS, b.H[i]), -np.cross(b.dS, b.E[i])
    Eo, Ho = np.zeros((len(pts), 3), complex), np.zeros((len(pts), 3), complex)
    for s in range(0, len(pts), chunk):
        d = pts[s:s + chunk, None, :] - b.r[None]
        R = np.linalg.norm(d, axis=2)
        u = d / R[..., None]
        G = np.exp(-1j * k * R) / (4 * np.pi * R)
        kr = 1j * k * R
        c1, c2 = 1 + 1 / kr + 1 / kr ** 2, 1 + 3 / kr + 3 / kr ** 2
        c3 = (1j * k + 1 / R) * G

        def far(c):                                                                 # an electric current's E over eta, a magnetic one's H times eta
            dot = np.einsum("pqj,qj->pq", u, c)
            return -1j * k * (np.einsum("pq,qj->pj", G * c1, c) - np.einsum("pq,pqj->pj", G * c2 * dot, u))

        def curl(c):                                                                # c x u, weighed
            return np.einsum("pq,pqj->pj", c3, np.cross(c[None], u))
        Eo[s:s + chunk] = ETA * far(J) - curl(M)
        Ho[s:s + chunk] = far(M) / ETA + curl(J)
    return Eo, Ho


def s21(b1, b2, i):
    E1, H1 = field(b1, i, b2.r)
    return np.sum((np.cross(E1, b2.H[i]) - np.cross(b2.E[i], H1)) * b2.dS) / 2.0


def dipole(p, at, pts, k):
    """E and H (peak phasors) of a short dipole of moment p = I l (A m) at `at`, seen at pts."""
    d = pts - at
    R = np.linalg.norm(d, axis=1)[:, None]
    u, p = d / R, np.asarray(p, complex)
    G, kr = np.exp(-1j * k * R) / (4 * np.pi * R), 1j * k * R
    dot = (u @ p)[:, None]
    E = -1j * k * ETA * G * ((1 + 1 / kr + 1 / kr ** 2) * p - (1 + 3 / kr + 3 / kr ** 2) * dot * u)
    return E, (1j * k + 1 / R) * G * np.cross(p, u)


def check():
    """A panel stood in for by three short dipoles 20 mm off its middle, on the solver's box with the solver's spacing of samples."""
    fq = 5.7875e9
    k = 2 * np.pi * fq / C0
    src = [((1, 0, 0.3j), (0.02, 0.015, 0.0)), ((0.4, -0.7j, 0), (-0.018, 0.01, 0.002)), ((0, 0.5, 0.5), (0.0, -0.02, 0.001))]
    b = object.__new__(Box)
    b.f, r, dS = np.array([fq]), [], []
    lo, hi = np.array([-0.05, -0.05, -0.015]), np.array([0.05, 0.05, 0.009])
    q = [np.linspace(a, c, int(round((c - a) / 0.002)) + 1) for a, c in zip(lo, hi)]
    for ax in range(3):
        u, v = [m for m in range(3) if m != ax]
        for end, sg in ((lo, -1.0), (hi, 1.0)):
            g = np.meshgrid(q[u], q[v], indexing="ij")
            w = np.outer(weights(q[u]), weights(q[v])).ravel()
            s = np.zeros((w.size, 3))
            s[:, u], s[:, v], s[:, ax] = g[0].ravel(), g[1].ravel(), end[ax]
            n = np.zeros(3)
            n[ax] = sg
            r.append(s), dS.append(np.outer(w, n))
    b.r, b.dS = np.concatenate(r), np.concatenate(dS)
    true = lambda pts, sh=np.zeros(3): [sum(x) for x in zip(*[dipole(p, np.array(a) + sh, pts, k) for p, a in src])]      # noqa: E731
    E, H = true(b.r)
    b.E, b.H = E[None], H[None]
    pts = np.array([[0.11, 0.02, 0.0], [0.0, 0.16, 0.01], [0.3, -0.2, 0.4], [0, 0, 30.0]])
    (Ea, Ha), (Eb, Hb) = field(b, 0, pts), true(pts)
    bad = max(np.abs(Ea - Eb).max(axis=1) / np.abs(Eb).max(axis=1)), max(np.abs(Ha - Hb).max(axis=1) / np.abs(Hb).max(axis=1))
    print("fields from the box against the dipoles' own, worst of four points: E %.2f %%, H %.2f %%" % (100 * bad[0], 100 * bad[1]))
    worst = max(bad)
    for sh in ((110, 0, 0), (0, 150, 0), (150, 150, 0), (0, 0, -250), (400, 0, 0)):
        s = np.array(sh) * 1e-3
        got = 2 * s21(b, b.moved(sh, 0), 0)
        want = -sum(np.dot(true(np.array([np.array(a) + s]))[0][0], np.asarray(p, complex)) for p, a in src)     # - E1 . I2 l2
        worst = max(worst, abs(got / want - 1))
        print("second panel at %s mm: coupling %.2f dB from the closed form, phase %.2f deg" % (sh, 20 * np.log10(abs(got / want)), np.degrees(np.angle(got / want))))
    print("ok" if worst < 0.03 else "WRONG")
    return worst < 0.03


def test(names):
    for n in names:
        b = Box(n)
        i = 2
        k = 2 * np.pi * b.f[i] / C0
        P = 0.5 * np.real(np.sum(np.cross(b.E[i], np.conj(b.H[i])) * b.dS))
        R = 30.0
        e, h = field(b, i, np.array([[0, 0, R], [0, 0, -R]]))
        g = [10 * np.log10(np.sum(abs(v) ** 2) / (2 * ETA) * 4 * np.pi * R ** 2 / 0.5) for v in e]
        inside = field(b, i, np.array([[0, 0, 0.0], [0.02, 0.01, 0.002]]))[0]
        s = s21(b, b.moved((0, 0, -R * 1e3), 0), i)                                  # the second panel looks at the first one's back
        fri = g[0] + g[1] + 20 * np.log10(1 / (2 * k * R))
        print("%s: %.0f %% of the jack's wave leaves the box; gain ahead %.2f dBi, back %.2f dBi; at %.0f m one behind the other S21 %.2f dB, Friis %.2f dB; "
              "Huygens' field inside the box %.1f %% of that on its wall" % (n, 200 * P, g[0], g[1], R, 20 * np.log10(abs(s)), fri, 100 * abs(inside).max() / abs(b.E[i]).max()))
        for st in (1, 2, 3):
            c = Box(n, st)
            print("   every %d. sample of the box: side by side at 150 mm %.2f dB" % (st, 20 * np.log10(abs(s21(c, c.moved((150, 0, 0), 0), i)))))


def table(nh, nv=None):
    """The worst of the five frequencies for every placement. With one case only: that jack to the same jack."""
    B = {"H": Box(nh, 3)}                                                           # every third sample: 0.06 dB from every one (test)
    if nv:
        B["V"] = Box(nv, 3)
    pairs = [q for q in ("HH", "VV", "HV", "VH") if set(q) <= set(B)]
    print("| the second panel | " + " | ".join("%s to %s" % tuple(q) for q in pairs) + " |   (dB, the worst of five frequencies in the band)")
    print("|---|" + "---|" * len(pairs))
    for what, sh, tu in PLACES:
        row = []
        for a, b in pairs:
            m = B[b].moved(sh, tu)
            row.append(max(20 * np.log10(abs(s21(B[a], m, i))) for i in range(len(m.f))))
        print("| %s | " % what + " | ".join("%.1f" % v for v in row) + " |", flush=True)


if __name__ == "__main__":
    {"check": lambda a: sys.exit(not check()), "test": test, "table": lambda a: table(*a)}[sys.argv[1]](sys.argv[2:])
