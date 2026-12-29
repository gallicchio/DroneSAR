#!/usr/bin/env python3
"""The wave at the antenna: python3 tutorial/fig_field.py [space patch leaving]  -> docs/images/sar/. COMPUTED, NOT MEASURED.

space: the solved panel's field carried out into the air in front of it (Huygens: the fields on a box round it, antenna/sim/out/p_q_*_box.npz, are the sources), kept in
tutorial/build/space_H.npz and _V.npz (a minute). patch: a cut through two patches (tutorial/panel_field.py). leaving: both jacks' waves in space."""
import math
import os
import subprocess
import sys

import numpy as np

import draw as D
import numba as nb
import radar as R
from draw import INK, SOFT, plt

sys.path.insert(0, os.path.join(os.path.dirname(R.HERE), "antenna", "sim"))
STEP = 5.0                                              # mm
LO, HI = np.array([-190.0, -190.0, 10.0]), np.array([190.0, 190.0, 345.0])
W, Hh = 480 * D.K, 430 * D.K


@nb.njit(parallel=True, fastmath=True, cache=True)
def _radiate(p, r, J, M, k, eta):
    """E at the points p (m) from electric and magnetic currents J, M at r: antenna/sim/couple.py's sum, compiled."""
    out = np.zeros((len(p), 3), np.complex128)
    for n in nb.prange(len(p)):
        ex = ey = ez = 0j
        for q in range(len(r)):
            dx, dy, dz = p[n, 0] - r[q, 0], p[n, 1] - r[q, 1], p[n, 2] - r[q, 2]
            d = np.sqrt(dx * dx + dy * dy + dz * dz)
            ux, uy, uz = dx / d, dy / d, dz / d
            G = np.exp(-1j * k * d) / (4 * np.pi * d)
            s = 1 / (1j * k * d)
            c1, c2, c3 = -1j * k * eta * G * (1 + s + s * s), 1j * k * eta * G * (1 + 3 * s + 3 * s * s), (1j * k + 1 / d) * G
            jx, jy, jz = J[q, 0], J[q, 1], J[q, 2]
            mx, my, mz = M[q, 0], M[q, 1], M[q, 2]
            dot = c2 * (ux * jx + uy * jy + uz * jz)
            ex += c1 * jx + dot * ux - c3 * (my * uz - mz * uy)
            ey += c1 * jy + dot * uy - c3 * (mz * ux - mx * uz)
            ez += c1 * jz + dot * uz - c3 * (mx * uy - my * ux)
        out[n, 0], out[n, 1], out[n, 2] = ex, ey, ez
    return out


def currents(pol, step=2):
    import couple
    b = couple.Box("p_q_" + pol, step)
    i = int(np.argmin(abs(b.f - R.FC)))
    return b, i, np.cross(b.dS, b.H[i]), -np.cross(b.dS, b.E[i]), 2 * np.pi * b.f[i] / R.C


def space():
    import couple
    ax = [np.arange(LO[k], HI[k] + 0.1, STEP) for k in range(3)]
    pts = np.stack([q.ravel() for q in np.meshgrid(*ax, indexing="ij")], 1) * 1e-3
    for pol in "HV":
        b, i, J, M, k = currents(pol)
        few = pts[:: len(pts) // 40]
        want, _ = couple.field(b, i, few)
        got = _radiate(few, b.r, J, M, k, couple.ETA)
        E = _radiate(pts, b.r, J, M, k, couple.ETA)
        far = np.array([[0, 0, 300.0]])
        e = np.linalg.norm(_radiate(far, b.r, J, M, k, couple.ETA))
        gain = e ** 2 / 2 / couple.ETA * 4 * np.pi * 300 ** 2 / 1.0
        print("%s: against couple.py %.1e; %d sources, %d points; straight ahead at 300 m, 1 sqrt(W) as a peak: %.2f dBi (%.2f if the unit is 1 W)" % (
            pol, abs(got - want).max() / abs(want).max(), len(b.r), len(pts), 10 * math.log10(gain * 2), 10 * math.log10(gain)))
        np.savez(os.path.join(R.BUILD, "space_%s.npz" % pol), E=E.reshape(len(ax[0]), len(ax[1]), len(ax[2]), 3).astype(np.complex64), x=ax[0], y=ax[1], z=ax[2])


@nb.njit(parallel=True, fastmath=True, cache=True)
def _march(o, d, depth, f, lo, step, turn, img, cut):
    """Front to back through the field f (scaled to about 1 on the beam's middle, complex): crests red, troughs blue. The quarter towards the camera (x > 0 and
    y > 0) is taken out, and the two cut faces show the field."""
    nx, ny, nz = f.shape
    c, s = np.cos(turn), np.sin(turn)
    out = np.empty_like(img)
    for j in nb.prange(o.shape[0]):
        for i in range(o.shape[1]):
            left, r, g, b = 1.0, 0.0, 0.0, 0.0
            ox, oy, oz, dx, dy, dz = o[j, i, 0], o[j, i, 1], o[j, i, 2], d[j, i, 0], d[j, i, 1], d[j, i, 2]
            t, stop, open_ = 250.0, depth[j, i], False
            while t < stop and left > 0.02:
                px, py, pz = (ox + t * dx - lo[0]) / step, (oy + t * dy - lo[1]) / step, (oz + t * dz - lo[2]) / step
                if t > 1100.0:
                    break
                xx, yy, zz = ox + t * dx, oy + t * dy, oz + t * dz
                rad = np.sqrt(xx * xx + yy * yy + zz * zz)
                gone = xx > 0 and yy > 0
                if gone:
                    open_ = rad < 335.0 and zz > lo[2]
                elif rad < 340.0 and px >= 0 and py >= 0 and pz >= 0 and px < nx - 1 and py < ny - 1 and pz < nz - 1:
                    side = max(abs(xx), abs(yy))
                    fade = min(1.0, (340.0 - rad) / 25.0) * min(1.0, max(0.0, (188.0 - side) / 40.0))
                    a, e, k = int(px), int(py), int(pz)
                    u, v, w = px - a, py - e, pz - k
                    q = 0j
                    for ia in range(2):
                        for ie in range(2):
                            for ik in range(2):
                                q += (u if ia else 1 - u) * (v if ie else 1 - v) * (w if ik else 1 - w) * f[a + ia, e + ie, k + ik]
                    val = q.real * c - q.imag * s
                    size = abs(q)
                    if open_:                           # a cut face, where the ray comes in from the part taken out
                        al = min(0.95, 1.3 * abs(val) ** 0.8) * fade
                        lit = 0.86 if xx > yy else 1.0
                    else:                               # the shells: where the wave is near its crest
                        al = 0.16 * max(0.0, abs(val) / (size + 1e-9) - 0.75) * 4 * min(1.0, 1.5 * size) * fade
                        lit = 0.94
                    open_ = False
                    if val > 0:
                        cr, cg, cb = 0.93, 0.27, 0.26
                    else:
                        cr, cg, cb = 0.14, 0.49, 0.89
                    r += left * al * cr * lit
                    g += left * al * cg * lit
                    b += left * al * cb * lit
                    left *= 1 - al
                t += 3.0
            out[j, i, 0], out[j, i, 1], out[j, i, 2] = r + left * img[j, i, 0], g + left * img[j, i, 1], b + left * img[j, i, 2]
    return out


def leaving():
    still = os.path.join(R.BUILD, "panel.png")
    if not os.path.exists(still) or os.path.getmtime(still) < os.path.getmtime(os.path.join(R.HERE, "scene_panel.py")):
        with open(still[:-4] + ".log", "w") as log:
            subprocess.run(["nice", "-n", "15", "blender", "-b", "-t", "6", "--python-exit-code", "1", "--python", os.path.join(R.HERE, "scene_panel.py"), "--",
                            os.path.join(os.path.dirname(R.HERE), "mech", "build", "panel"), "300", still, "%dx%d" % (W, Hh)], stdout=log, stderr=subprocess.STDOUT, check=True)
    s = D.Still("panel")
    scaled = []
    for pol in "HV":
        d = np.load(os.path.join(R.BUILD, "space_%s.npz" % pol))
        e = d["E"][..., "HV".index(pol)].astype(complex)
        X, Y, Z = np.meshgrid(d["x"], d["y"], d["z"], indexing="ij")
        r = np.sqrt(X ** 2 + Y ** 2 + Z ** 2)
        mid = abs(e[len(d["x"]) // 2, len(d["y"]) // 2])                            # along the axis; the fall with distance is taken out
        fall = np.interp(r, d["z"], mid)
        scaled.append((e / fall).astype(np.complex128))
    fig = plt.figure(figsize=(9.6, 0.42), dpi=D.DPI)
    fig.text(0.012, 0.4, "Into the H jack: the field lies along the track", fontsize=12, weight="medium", va="center")
    fig.text(0.512, 0.4, "Into the V jack: the field stands up", fontsize=12, weight="medium", va="center")
    head = D.shot(fig)
    frames = []
    base = np.clip(s.rgb * 1.0, 0, 1)
    base[~np.isfinite(s.depth)] = 1.0
    for n in range(24):
        two = [_march(s.o, s.d, np.where(np.isfinite(s.depth), s.depth, 1e5), f, LO, STEP, 2 * np.pi * n / 24, base, 0.0) for f in scaled]
        frames.append(np.vstack([head, (np.clip(np.hstack(two), 0, 1) * 255).astype(np.uint8)]))
    D.gif("leaving", frames, fps=12, colours=128, dither="none")
    from PIL import Image
    Image.fromarray(frames[3]).save(os.path.join(R.BUILD, "look", "leaving.png"))


def patch():
    """A slice across the panel through its upper two patches, along the track: the solved field, H jack, 100 mW."""
    from scipy.interpolate import RegularGridInterpolator
    import couple
    from fig_phase import field_map
    d = np.load(os.path.join(R.BUILD, "panel_H.npz"))
    y0 = 18.5
    x, z = np.arange(-36, 36.01, 0.25), np.arange(-4, 33.01, 0.25)
    near = z < 10.3                                     # the solver's own cells; the box whose field is carried outward lies at 8.7 mm, and is no use nearer than 1.5 mm to itself
    X, Z = np.meshgrid(x, z[near], indexing="ij")
    p = np.stack([X.ravel(), 0 * X.ravel() + y0, Z.ravel()], 1)
    E = [RegularGridInterpolator((d["x"], d["y"], d["z"]), d["E"][k])(p).reshape(X.shape) for k in (0, 2)]
    out_ = z >= 13.0
    X, Z = np.meshgrid(x, z[out_], indexing="ij")
    b, i, J, M, k = currents("H", 1)
    q = np.stack([X.ravel(), 0 * X.ravel() + y0, Z.ravel()], 1) * 1e-3
    f = _radiate(q, b.r, J, M, k, couple.ETA) * math.sqrt(2)                       # couple's unit is a peak wave of 1 sqrt(W), half a watt; panel_field's is 1 W
    # the two solves agree where they meet, but for the phase each was given: taken from the row they share
    P = np.stack([x, 0 * x + y0, 0 * x + 10.4], 1)
    own = RegularGridInterpolator((d["x"], d["y"], d["z"]), d["E"][0])(P)
    out = _radiate(P * 1e-3, b.r, J, M, k, couple.ETA)[:, 0] * math.sqrt(2)
    c = np.vdot(own, out) / np.vdot(own, own)
    print("10.4 mm above the ground plane the box's field over the volume's: %.3f at %.1f degrees" % (abs(c), math.degrees(np.angle(c))))
    from scipy.interpolate import CubicSpline
    both = near | out_

    def joined(a, b):                                   # between 10.3 and 13 mm neither is good: a spline through both sides
        v = np.concatenate([a, b.reshape(len(x), -1)], 1)
        return CubicSpline(z[both], v, axis=1)(z) * math.sqrt(0.1)
    ex, ez = joined(E[0], f[:, 0]), joined(E[1], f[:, 2])
    for h in (1.5, 5.0, 25.0):
        n = np.argmin(abs(z - h))
        print("at %4.1f mm: Ex to %6.0f, Ez to %6.0f V/m" % (h, abs(ex[:, n]).max(), abs(ez[:, n]).max()))
    show = lambda v: np.sign(v) * np.sqrt(abs(v) / 1500.0)                         # noqa: E731
    fig = plt.figure(figsize=(9.6, 5.3), dpi=D.DPI)
    a = fig.add_axes((0.055, 0.10, 0.935, 0.82))
    im = a.imshow(show(ex.real).T, origin="lower", extent=(x[0], x[-1], z[0], z[-1]), cmap=field_map(33), vmin=-1, vmax=1, interpolation="bilinear", aspect="equal")
    step = 8
    xs, zs = x[4::step], z[2::step]
    QX, QZ = np.meshgrid(xs, zs, indexing="ij")
    vx, vz = ex[4::step, 2::step], ez[4::step, 2::step]
    qv = a.quiver(QX, QZ, vx.real, vz.real, color=INK, pivot="mid", angles="xy", scale_units="xy", scale=1, width=0.0018, headwidth=3.4, headlength=3.8, headaxislength=3.6, alpha=0.85)
    a.plot([-36, 36], [0, 0], color="#a8672f", lw=3.4, solid_capstyle="butt")
    a.fill([-36, 36, 36, -36], [3.1, 3.1, 3.7, 3.7], color="#0c7a3a", alpha=0.35, lw=0)
    a.fill([-36, 36, 36, -36], [-0.51, -0.51, 0, 0], color="#b9a55a", alpha=0.5, lw=0)
    for u in (-17.5, 17.5):
        a.plot([u - 8.9, u + 8.9], [3.05, 3.05], color="#a8672f", lw=4, solid_capstyle="butt")
        a.text(u, 5.0, "patch", ha="center", fontsize=10, bbox=dict(fc=(1, 1, 1, 0.75), ec="none", pad=1))
    a.text(0, -2.4, "ground plane, the feed behind it", ha="center", fontsize=10, va="center", bbox=dict(fc=(1, 1, 1, 0.75), ec="none", pad=1))
    for u in (-17.5, 17.5):
        a.annotate("slot", (u, -0.1), (u - 7, -2.4), fontsize=10, ha="center", va="center", bbox=dict(fc=(1, 1, 1, 0.75), ec="none", pad=1), arrowprops=dict(arrowstyle="-", color=INK, lw=0.8, shrinkB=1))
    a.set(xlim=(-35, 35), ylim=(-3.8, 32), xlabel="along the track, mm", ylabel="in front of the panel, mm", title="The electric field in a slice through two of the four patches, H jack")
    frames = []
    for n in range(24):
        w = np.exp(2j * np.pi * n / 24)
        im.set_data(show((ex * w).real).T)
        u, v = (vx * w).real, (vz * w).real
        m = np.hypot(u, v) + 1e-9
        ln = 2.3 * np.clip(m / 1500.0, 0, 1) ** 0.4                                # lengths squeezed: near the edges it is a hundred times stronger
        qv.set_UVC(u / m * ln, v / m * ln)
        frames.append(D.shot(fig))
    D.gif("patch", frames, fps=12, colours=96, dither="none")
    from PIL import Image
    Image.fromarray(np.vstack([frames[0], frames[6]])).save(os.path.join(R.BUILD, "look", "patch.png"))


ALL = dict(space=space, patch=patch, leaving=leaving)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
