#!/usr/bin/env python3
"""Does the plate that hangs the pod from the Tarot X6 shake in the propellers' band? $EM sim/x6_plate.py (numpy, scipy, shapely; run mech/build.py first; 15 s)

The plate as drawn (mech/build/x6_plate.json) in thin-plate finite elements, 4 mm squares with 12 terms each (Adini, Clough, Melosh), the pod a rigid body on its four
screws, the arms rigid. Two ways to hold the feet, and the truth lies between: flat on the arms and unable to turn (stiff arms, stiff rubber), or held at their screws
only, free to tilt. The rubber rings are left out: nobody gives their stiffness. They make every figure lower and damp it. First a square plate with a known answer.

Estimates: the pod's mass as in docs/MECHANICS.md, its middle 45 mm under the plate and 15 forward, its inertia that of a box of its size. The materials are handbook figures."""
import json
import math
import os

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from shapely.geometry import Point, Polygon
from shapely.prepared import prep

HERE = os.path.dirname(os.path.abspath(__file__))
H = 4.0                                                                         # mm, the elements' side
MATERIALS = {"birch plywood": (9.0e9, 0.3, 680.0), "glass-fibre laminate": (20.0e9, 0.15, 1860.0)}       # E (plywood: the two directions' mean), Poisson, kg/m3
POD = dict(mass=0.514, below=0.045, ahead=0.015, size=(0.320, 0.125, 0.099))


def element(a, e, nu, rho, t):
    """Stiffness and mass of a square plate element of side a (m); at each corner w, dw/dx, dw/dy."""
    powers = [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2), (3, 0), (2, 1), (1, 2), (0, 3), (3, 1), (1, 3)]

    def term(x, y, dx, dy):
        out = []
        for p, q in powers:
            c = 1.0
            for k in range(dx):
                c *= p - k
            for k in range(dy):
                c *= q - k
            out.append(c * x ** max(p - dx, 0) * y ** max(q - dy, 0) if c else 0.0)
        return np.array(out)
    # in units of a, so that the matrix to invert is a good one
    c = np.array([term(x, y, *d) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)) for d in ((0, 0), (1, 0), (0, 1))])
    ci = np.linalg.inv(c)
    d = e * t ** 3 / 12 / (1 - nu ** 2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    g, w = np.polynomial.legendre.leggauss(4)
    k, m = np.zeros((12, 12)), np.zeros((12, 12))
    for gx, wx in zip((g + 1) / 2, w / 2):
        for gy, wy in zip((g + 1) / 2, w / 2):
            b = np.array([term(gx, gy, 2, 0), term(gx, gy, 0, 2), 2 * term(gx, gy, 1, 1)]) @ ci / a ** 2
            n = term(gx, gy, 0, 0) @ ci
            k += wx * wy * a ** 2 * b.T @ d @ b
            m += wx * wy * a ** 2 * rho * t * np.outer(n, n)
    s = np.diag([1, a, a] * 4)                                                  # slopes in the units of the plate
    return s @ k @ s, s @ m @ s


def assemble(cells, a, *what):
    nodes = sorted({(i + p, j + q) for i, j in cells for p in (0, 1) for q in (0, 1)})
    at = {n: k for k, n in enumerate(nodes)}
    ke, me = element(a, *what)
    dof = np.array([[3 * at[n] + d for n in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)) for d in range(3)] for i, j in cells])
    r, c = np.repeat(dof, 12, 1).ravel(), np.tile(dof, (1, 12)).ravel()
    n = 3 * len(nodes)
    return at, sp.csr_matrix((np.tile(ke.ravel(), len(cells)), (r, c)), (n, n)), sp.csr_matrix((np.tile(me.ravel(), len(cells)), (r, c)), (n, n))


def lowest(k, m, held, how_many=3):
    free = np.setdiff1d(np.arange(k.shape[0]), sorted(held))
    v = sl.eigsh(k[free][:, free].tocsc(), how_many, m[free][:, free].tocsc(), sigma=0.0, which="LM", return_eigenvectors=False)
    return np.sqrt(np.sort(v)) / 2 / math.pi


def known():
    """A square plate held along its edges, free to tilt there: pi / a^2 * sqrt(D / (rho t))."""
    e, nu, rho = MATERIALS["glass-fibre laminate"]
    n, t = 40, 0.003
    a = n * H / 1000
    at, k, m = assemble([(i, j) for i in range(n) for j in range(n)], H / 1000, e, nu, rho, t)
    held = {3 * q for (i, j), q in at.items() if i in (0, n) or j in (0, n)}
    return lowest(k, m, held, 1)[0], math.pi / a ** 2 * math.sqrt(e * t ** 3 / 12 / (1 - nu ** 2) / rho / t)


def plate(g, material, t, flat):
    outline = max(g["rings"], key=lambda r: Polygon(r).area)
    shape = Polygon(outline, [r for r in g["rings"] if r is not outline and Polygon(r).area > 120])              # the big openings; a screw's hole is filled by its screw
    x0, y0, x1, y1 = shape.bounds
    inside = prep(shape)
    cells = [(i, j) for i in range(math.ceil((x1 - x0) / H)) for j in range(math.ceil((y1 - y0) / H)) if inside.contains(Point(x0 + (i + 0.5) * H, y0 + (j + 0.5) * H))]
    at, k, m = assemble(cells, H / 1000, *MATERIALS[material], t / 1000)
    xy = {n: (x0 + n[0] * H, y0 + n[1] * H) for n in at}
    held = set()
    for fx, fy, inward in g["feet"]:
        if flat:                                                                # everything under the foot: 16 mm inward (the arm's flat side), 9 outward, 24 each way
            for n, (x, y) in xy.items():
                if -9 <= (x - fx) * inward <= 16 and abs(y - fy) <= 24:
                    held |= {3 * at[n], 3 * at[n] + 1, 3 * at[n] + 2}
        else:
            for s in (-1, 1):
                held.add(3 * at[min(xy, key=lambda n: math.hypot(xy[n][0] - fx - 3.5 * inward, xy[n][1] - fy - s * g["screw_y"]))])
    # the pod: rigid, its heave and two tilts follow from the plate at its four screws (least squares), so its mass and inertia go onto those four
    spots = [min(xy, key=lambda n: math.hypot(xy[n][0] - hx, xy[n][1] - hy)) for hx, hy in g["holes"]]
    a = np.array([[1, xy[n][1] / 1000, xy[n][0] / 1000] for n in spots])
    p, (lx, ly, lz) = POD["mass"], POD["size"]
    tilt_x, tilt_y = p * (ly ** 2 + lz ** 2) / 12 + p * POD["below"] ** 2, p * (lx ** 2 + lz ** 2) / 12 + p * POD["below"] ** 2
    body = np.array([[p, p * POD["ahead"], 0], [p * POD["ahead"], tilt_x + p * POD["ahead"] ** 2, 0], [0, 0, tilt_y]])
    pinv = np.linalg.pinv(a)
    add = pinv.T @ body @ pinv
    stiff = 1e8 * (np.eye(4) - a @ pinv)                                        # and the four stay in one plane: the pod's mount does not twist
    m, k = m.tolil(), k.tolil()
    for i, n in enumerate(spots):
        for j, o in enumerate(spots):
            m[3 * at[n], 3 * at[o]] += add[i, j]
            k[3 * at[n], 3 * at[o]] += stiff[i, j]
    return lowest(k.tocsr(), m.tocsr(), held), len(cells) * H * H * t * 1e-9 * MATERIALS[material][2] * 1000


def main():
    got, want = known()
    print("a square plate with a known answer: %.1f Hz, by the formula %.1f" % (got, want))
    if abs(got / want - 1) > 0.02:
        raise SystemExit("the elements are wrong")
    g = json.load(open(os.path.join(HERE, "..", "mech", "build", "x6_plate.json")))
    print("the plate with the pod on it, its three lowest modes in Hz (feet free to tilt ... feet held flat):")
    for material, t in (("birch plywood", 3), ("birch plywood", 4), ("birch plywood", 6), ("birch plywood", 9), ("glass-fibre laminate", 3), ("glass-fibre laminate", 4)):
        a, b = plate(g, material, t, False), plate(g, material, t, True)
        print("  %-21s %d mm, %3.0f g: %s" % (material, t, a[1], ", ".join("%.0f ... %.0f" % q for q in zip(a[0], b[0]))))
    for kg in (6.0, 7.5, 12.0):                                                  # hovering, and pulling 1.6 times its weight
        turns = math.sqrt(kg * 9.81 / 6 / (0.10 * 1.17 * (18 * 0.0254) ** 4))
        print("an 18 inch propeller carrying a sixth of %4.1f kg: %2.0f Hz once a turn, %3.0f Hz for its two blades (thrust coefficient 0.10, an estimate)" % (kg, turns, 2 * turns))


if __name__ == "__main__":
    main()
