#!/usr/bin/env python3
"""The antennas' numbers before any copper: how many patches, how far apart, what beam and gain that makes, what the feed lines
lose, and where the beam should point. Standard library only. COMPUTED FROM TEXTBOOK MODELS, NOT SOLVED AND NOT MEASURED: the field
solver (antenna/sim/) replaces the element's pattern, and a range replaces both.

    python3 sim/antenna_plan.py            both bands
    python3 sim/antenna_plan.py c          one band

What the radar asks (docs/reviews/2026-12-24-first-principles.md, finding 3; Jason said yes on 2026-12-24):
  about 14 dBi; 20 to 30 degrees wide along the track; about 35 degrees in elevation, 15 dB down straight below;
  two ports, horizontal and vertical; return loss 14 dB over the whole sweep; 25 dB of polarization purity.

The model of one patch is the cavity model's two radiating slots over an infinite ground plane (Balanis, Antenna Theory, 14.2):
a patch polarized along x, L long and W wide, radiates
    E_theta ~ cos(phi) f,   E_phi ~ -cos(theta) sin(phi) f,   f = cos(k L/2 sin(theta) cos(phi)) sinc(k W/2 sin(theta) sin(phi))
An array multiplies it by the array factor. Directivity is the pattern integrated over the front half-space.
"""
import math
import sys

C0 = 299792458.0
BANDS = {
    "c": dict(name="C-band, 5650 to 5925 MHz", lo=5.650e9, hi=5.925e9, h=110.0,
              # (columns along the track, rows in elevation): what is compared
              arrays=((1, 1), (3, 1), (4, 1), (2, 2), (3, 2), (4, 2), (4, 3)), chosen=((2, 2), (4, 2)), dx=35.0, dy=37.0,
              feeds=(("FR-4, 0.8 mm", 4.4, 0.020, 0.8), ("RO4350B, 0.508 mm", 3.66, 0.0037, 0.508))),
    "x": dict(name="X-band, 10.0 to 10.5 GHz", lo=10.0e9, hi=10.5e9, h=110.0,
              arrays=((1, 1), (2, 2), (4, 2), (6, 2), (8, 2), (4, 4), (8, 4)), chosen=((4, 2), (8, 2), (4, 4)), dx=20.0, dy=21.0,
              feeds=(("FR-4, 0.8 mm", 4.4, 0.022, 0.8), ("RO4350B, 0.254 mm", 3.66, 0.0037, 0.254), ("RO4350B, 0.508 mm", 3.66, 0.0037, 0.508))),
}
PATCH = 0.46            # the patch's side over the wavelength: an air gap under it, thin FR-4 over it (an estimate; the solver sets it)
EFF_PATCH = 0.95        # radiated over accepted power for a patch over air (an estimate: the loss is in the FR-4 that carries it)
SWATH = (150.0, 300.0, 600.0, 1000.0, 1500.0)


def db(x):
    return 10.0 * math.log10(max(x, 1e-30))


def sinc(x):
    return 1.0 if abs(x) < 1e-9 else math.sin(x) / x


def element(th, ph, pol):
    """Power pattern of one patch, front half-space only. pol 'h': the field lies along x (the track); 'v': along y."""
    if th >= math.pi / 2:
        return 0.0
    if pol == "v":
        ph -= math.pi / 2
    s = math.sin(th)
    f = math.cos(math.pi * PATCH * s * math.cos(ph)) * sinc(math.pi * PATCH * s * math.sin(ph))
    return (math.cos(ph) ** 2 + (math.cos(th) * math.sin(ph)) ** 2) * f * f


def af(n, d, u):
    """A uniform row of n, d wavelengths apart, seen at the direction cosine u: field, 1 at broadside."""
    psi = 2 * math.pi * d * u
    s = math.sin(psi / 2)
    return 1.0 if abs(s) < 1e-9 else math.sin(n * psi / 2) / (n * s)


def pattern(th, ph, nx, ny, dx, dy, pol):
    s = math.sin(th)
    return element(th, ph, pol) * (af(nx, dx, s * math.cos(ph)) * af(ny, dy, s * math.sin(ph))) ** 2


def directivity(nx, ny, dx, dy, pol, n=180):
    tot = 0.0
    for i in range(n):
        th = (i + 0.5) * (math.pi / 2) / n
        row = sum(pattern(th, (j + 0.5) * 2 * math.pi / (2 * n), nx, ny, dx, dy, pol) for j in range(2 * n))
        tot += row * math.sin(th)
    tot *= (math.pi / 2 / n) * (2 * math.pi / (2 * n))
    return 4 * math.pi * pattern(0.0, 0.0, nx, ny, dx, dy, pol) / tot


def width(nx, ny, dx, dy, pol, ph):
    """Full width at half power in the plane phi = ph, degrees."""
    p0 = pattern(0.0, ph, nx, ny, dx, dy, pol)
    th = 0.0
    while pattern(th, ph, nx, ny, dx, dy, pol) > 0.5 * p0 and th < 1.57:
        th += 0.0005
    return 2 * math.degrees(th)


def cut(nx, ny, dx, dy, pol, ph, deg):
    """dB under the peak at `deg` off broadside in the plane ph (negative: the other side)."""
    th = math.radians(abs(deg))
    return db(pattern(th, ph if deg >= 0 else ph + math.pi, nx, ny, dx, dy, pol) / pattern(0.0, ph, nx, ny, dx, dy, pol))


# ---- the feed lines: a microstrip's width and loss (Hammerstad and Jensen's closed forms; Pozar 3.8) ----------------------------
def microstrip(er, h, z0=50.0):
    """Width in mm and effective permittivity of a z0 line on a substrate h mm thick."""
    def z(w):
        u = w / h
        ee = (er + 1) / 2 + (er - 1) / 2 / math.sqrt(1 + 12 / u)
        if u <= 1:
            return 60 / math.sqrt(ee) * math.log(8 / u + u / 4), ee
        return 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444))), ee
    lo, hi = 0.02 * h, 20 * h
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if z(mid)[0] > z0 else (lo, mid)
    return mid, z(mid)[1]


def line_loss(er, tand, h, f, rough=1.3):
    """dB per cm of a 50 ohm microstrip: the dielectric's part and the copper's. `rough`: what the copper's tooth and finish add to
    the smooth-copper figure (an estimate)."""
    w, ee = microstrip(er, h)
    lam0 = C0 / f
    a_d = 27.3 * er / math.sqrt(ee) * (ee - 1) / (er - 1) * tand / lam0                      # dB/m
    rs = math.sqrt(math.pi * f * 4e-7 * math.pi / 5.8e7)
    a_c = 8.686 * rs / (50.0 * w * 1e-3) * rough                                              # dB/m, wide-line form
    return w, ee, a_d / 100, a_c / 100


def feed_length(nx, ny, dx, dy):
    """mm from the jack to a patch through a corporate feed: half the array each way, a third more for bends and steps, 15 mm to the jack."""
    return 1.33 * ((nx - 1) * dx / 2 + (ny - 1) * dy / 2) + 15.0


def band(key):
    b = BANDS[key]
    f0 = (b["lo"] + b["hi"]) / 2
    lam = C0 / f0 * 1e3                                                     # mm
    dxl, dyl = b["dx"] / lam, b["dy"] / lam
    print("## %s\n" % b["name"])
    print("Wavelength %.1f mm at %.4f GHz. A patch is about %.1f mm square (%.2f wavelengths: air under it). Patches stand %.0f mm apart along"
          % (lam, f0 / 1e9, PATCH * lam, PATCH, b["dx"]))
    print("the track and %.0f mm apart in elevation (%.2f and %.2f wavelengths): under one wavelength, so no second main beam appears, and far"
          % (b["dy"], dxl, dyl))
    print("enough apart that neighbours' feed slots and edges do not meet. Bandwidth to cover: %.1f %%.\n" % (100 * (b["hi"] - b["lo"]) / f0))

    print("### How many patches\n")
    print("| patches, along the track x in elevation | directivity, H and V | width along the track | width in elevation | straight below, tilted 12 degrees | aperture |")
    print("|---|---|---|---|---|---|")
    for nx, ny in b["arrays"]:
        d = [db(directivity(nx, ny, dxl, dyl, p)) for p in "hv"]
        az = [width(nx, ny, dxl, dyl, p, 0.0) for p in "hv"]
        el = [width(nx, ny, dxl, dyl, p, math.pi / 2) for p in "hv"]
        nad = [cut(nx, ny, dxl, dyl, p, math.pi / 2, 78.0) for p in "hv"]
        print("| %d x %d%s | %.1f and %.1f dBi | %.0f and %.0f deg | %.0f and %.0f deg | %.0f and %.0f dB | %.0f x %.0f mm |"
              % (nx, ny, " **(taken further)**" if (nx, ny) in b["chosen"] else "", d[0], d[1], az[0], az[1], el[0], el[1], nad[0], nad[1],
                 nx * b["dx"], ny * b["dy"]))
    print("\nH: the field along the track. V: across it. \"Straight below\" is 78 degrees off the beam when the panel leans 12 degrees down.")
    print("Powers of two are taken further: a feed that only ever splits in two is the same length to every patch by symmetry, so it holds")
    print("its balance over the whole band and its mirrored pairs cancel each other's cross-polarization. Three columns would need an")
    print("unequal split and leave one column without a partner.")

    print("\n### What the feed lines cost\n")
    print("| patches | board under the feed lines | 50 ohm line | loss per cm: dielectric + copper | to the farthest patch | gain |")
    print("|---|---|---|---|---|---|")
    out = {}
    for nx, ny in b["chosen"]:
        dmean = sum(db(directivity(nx, ny, dxl, dyl, p)) for p in "hv") / 2
        for name, er, tand, h in b["feeds"]:
            w, ee, ad, ac = line_loss(er, tand, h, f0)
            loss = (ad + ac) * feed_length(nx, ny, b["dx"], b["dy"]) / 10
            out[(nx, ny, name)] = dmean + db(EFF_PATCH) - loss - 0.3
            print("| %d x %d | %s | %.2f mm wide | %.2f + %.2f = %.2f dB | %.0f mm: %.1f dB | **%.1f dBi** |"
                  % (nx, ny, name, w, ad, ac, ad + ac, feed_length(nx, ny, b["dx"], b["dy"]), loss, out[(nx, ny, name)]))
    print("\nGain = directivity, less the feed's loss, less 0.2 dB in the patch and 0.3 dB for the jack, the splits and mismatch (estimates).")
    print("Every dB lost here is lost twice, once sending and once receiving.")
    nx, ny = b["chosen"][0]
    print("\n### Where to point it\n")
    print("The panel looks sideways and leans down. An echo from ground at slant range R comes back as G^2 / R^3 (the R^3 is a synthetic")
    print("aperture's: one power of R is earned back by the longer aperture). The table is that product in dB, relative to the same")
    print("panel's peak gain used at 1000 m, for the V port from %.0f m up. Two rows (%d x %d).\n" % (b["h"], nx, ny))
    tilts = (6.0, 9.0, 12.0, 15.0, 20.0)
    print("| slant range | angle below the horizon |" + "".join(" leaning %.0f deg |" % t for t in tilts))
    print("|---|---|" + "---|" * len(tilts))
    for r in SWATH:
        dep = math.degrees(math.asin(b["h"] / r))
        row = "| %.0f m | %.1f deg |" % (r, dep)
        for t in tilts:
            g = cut(nx, ny, dxl, dyl, "v", math.pi / 2, dep - t)
            row += " %+.0f dB |" % (2 * g - 30 * math.log10(r / 1000.0))
        print(row)
    row = "| straight below | 90 deg |"
    for t in tilts:
        row += " %+.0f dB |" % (2 * cut(nx, ny, dxl, dyl, "v", math.pi / 2, 90.0 - t) - 30 * math.log10(b["h"] / 1000.0))
    print(row)
    print("\nThe last row is the ground directly under the aircraft, by the same rule (it is a mirror there, so it is stronger than the rule")
    print("says). Lean the panel so that the far end of the swath is not starved and the first row is not wasted.")

    print("\n### What the beam's width along the track means\n")
    for nx, ny in b["chosen"]:
        az = width(nx, ny, dxl, dyl, "h", 0.0)
        res = 0.886 * lam * 1e-3 / (2 * math.radians(az))
        print("- %d x %d, %.0f degrees: it could give %.0f mm of azimuth resolution where the radar asks 300, so an image can be the mean of %.0f"
              % (nx, ny, az, res * 1e3, 0.3 / res))
        print("  looks, or the aircraft may point %.0f degrees off its track and lose nothing. The ground in the beam spreads over %.0f Hz of"
              % (az / 2 - math.degrees(0.886 * lam * 1e-3 / (2 * 0.3)) / 2, 2 * 5.0 / (lam * 1e-3) * math.radians(az)))
        print("  Doppler at 5 m/s, against 455 sweeps a second per polarization.")
    return out


def main(argv):
    keys = [a for a in argv if a in BANDS] or list(BANDS)
    print("# The antennas' plan (sim/antenna_plan.py: textbook models, nothing solved or measured)\n")
    for k in keys:
        band(k)
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
