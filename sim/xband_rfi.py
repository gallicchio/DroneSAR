#!/usr/bin/env python3
"""What a side-looking 10.0-10.5 GHz deramp FMCW receiver at 110 m collects, and what its sweep puts into others' receivers.
COMPUTED, nothing measured. Inputs marked ESTIMATE are guesses; the others have a source in docs/reference/XBAND_RULES.md.
Written by the rules survey's agent on 2026-12-24 and kept as it was.

    nice -n 19 ~/.local/micromamba/envs/em/bin/python sim/xband_rfi.py      (numpy, scipy; 2 s)

Formula (docs/reviews/2026-12-24-first-principles.md, finding 2): an emitter of power P at the jack that is on while the sweep
crosses it multiplies that sweep's noise by 1 + w P / (N0 B). N0 B: thermal noise in the whole swept band. w: the Hann window's
weight where the emitter lies in the sweep, sin^4(pi u) / 0.375 (2.67 mid-sweep, 0 at the ends). It holds for a carrier as for a
Wi-Fi channel: the carrier is inside the IF band for 2 f_IF / k seconds, and f_IF cancels.
"""
import numpy as np
from scipy.special import ndtri

rng = np.random.default_rng(5)
C = 299792458.0
H = 110.0
NF = 3.0                                   # ESTIMATE: the X-band head's noise figure (the C-band head computes 2.9 dB)
G0, DEP = 16.0, 12.0                       # antenna gain (dBi) and depression (deg): the task's 14-18 dBi, 10-15 deg


def n0b(b):
    return -173.98 + NF + 10 * np.log10(b)


def fspl(d, f):
    return 20 * np.log10(4 * np.pi * d * f / C)


def w_hann(f, f0, f1):
    u = (f - f0) / (f1 - f0)
    return np.sin(np.pi * u) ** 4 / 0.375 if 0 < u < 1 else 0.0


def rise(p_dbm, w, b):
    return 10 * np.log10(1 + w * 10 ** ((p_dbm - n0b(b)) / 10))


def bel(n, el_deg, kind, f):
    """ITU-R P.2109 building entry loss, dB, random locations. f in GHz."""
    r, s, t, u, v, w, x, y, z = dict(trad=(12.64, 3.72, 0.96, 9.6, 2.0, 9.1, -3.0, 4.5, -2.0),
                                     eff=(28.19, -3.00, 8.48, 13.5, 3.8, 27.8, -2.9, 9.4, -2.1))[kind]
    lf = np.log10(f)
    mu1 = r + s * lf + t * lf ** 2 + 0.212 * np.abs(el_deg)
    mu2, s1, s2 = w + x * lf, u + v * lf, y + z * lf
    q = ndtri(rng.uniform(0.001, 0.999, n))
    return 10 * np.log10(10 ** (0.1 * (q * s1 + mu1)) + 10 ** (0.1 * (q * s2 + mu2)) + 10 ** -0.3)


def clutter(n, el_deg, f):
    """ITU-R P.2108 section 3.3 (slant paths; valid 10-100 GHz), dB, random percentage of locations."""
    k1, a1 = 93 * f ** 0.175, 0.05
    p = rng.uniform(0.01, 0.99, n)
    th = np.clip(el_deg, 0.5, 89.9)
    a = -k1 * np.log(1 - p) / np.tan(a1 * (1 - th / 90) + np.pi * th / 180)
    return np.maximum(a ** (0.5 * (90 - th) / 90) - 1 - 0.6 * ndtri(p), 0.0)


def gain(x, y, g0=G0, dep=DEP, floor=-8.0):
    th3 = np.sqrt(30000.0 / 10 ** (g0 / 10))
    r = np.sqrt(x * x + y * y + H * H)
    d = np.radians(dep)
    psi = np.degrees(np.arccos(np.clip((y * np.cos(d) + H * np.sin(d)) / r, -1, 1)))
    return np.maximum(g0 - 12 * (psi / th3) ** 2, floor)


def field(density, eirp, sig, indoor, f, rmax=8000.0):
    """A Poisson field of emitters on the ground; returns dBm at the jack of each."""
    n = rng.poisson(density * 1e-6 * np.pi * rmax ** 2)
    rr, ph = rmax * np.sqrt(rng.uniform(0, 1, n)), rng.uniform(0, 2 * np.pi, n)
    x, y = rr * np.cos(ph), rr * np.sin(ph)
    r = np.sqrt(x * x + y * y + H * H)
    el = np.degrees(np.arcsin(H / r))
    loss = fspl(r, f * 1e9) + clutter(n, el, f)
    isin = rng.uniform(0, 1, n) < indoor
    loss = loss + np.where(isin, bel(n, el, "trad", f), 0.0)
    return eirp + sig * rng.standard_normal(n) - loss + gain(x, y)


def main():
    print("N0 B at the jack (noise figure %.0f dB, an estimate): %.1f dBm for 500 MHz, %.1f for 450, %.1f for 400; the C-band head: -86.8 for 265 MHz\n"
          % (NF, n0b(500e6), n0b(450e6), n0b(400e6)))

    print("## 1. Single emitters inside 10.0-10.5 GHz: at the jack, and the floor of a sweep that meets them (sweep 10.0-10.5, Hann)\n")
    print("| emitter | frequency | EIRP toward us | distance | our gain | at the jack | w | that sweep's floor | time fraction (ESTIMATE) | image |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    rows = [
        ("amateur beacon on a mountain, 1.3 W into 14 dBi omni less 1.5 dB", 10.3683, 43.6, 100e3, 12.0, 1.0),
        ("the same at 50 km", 10.3683, 43.6, 50e3, 12.0, 1.0),
        ("the same, off our beam (-8 dBi)", 10.3683, 43.6, 50e3, -8.0, 1.0),
        ("amateur SSB station, 3 W into a 60 cm dish (33 dBi), its beam on us", 10.3681, 67.8, 50e3, 12.0, 0.001),
        ("the same, its sidelobes (0 dBi)", 10.3681, 34.8, 20e3, 12.0, 0.01),
        ("amateur FM video link into a 10.4 GHz repeater input, 1 W into 20 dBi, sidelobe 0 dBi", 10.400, 30.0, 10e3, 12.0, 0.01),
        ("perimeter radar, FMCW, 0.166 W into 14 dBi at most (an FCC grant): its beam on us, ours on it", 10.25, 36.2, 500.0, 16.0, 1.0),
        ("the same at 3 km", 10.25, 36.2, 3e3, 12.0, 1.0),
        ("the same at 3 km, outside our beam (-8 dBi) and its (0 dBi)", 10.25, 22.2, 3e3, -8.0, 1.0),
        ("military airborne CW/FMCW track radar, 1.5 kW into 35.5 dBi: its sidelobe (0 dBi) at 50 km", 10.25, 61.8, 50e3, -8.0, 0.0),
        ("the same, main beam on us", 10.25, 97.3, 50e3, -8.0, 0.0),
        ("imaging satellite, 500 W into about 48 dBi, 700 km, into our -10 dBi back lobe; 1200 MHz pulses, duty 0.2", 9.8, 75.3 + 30, 700e3, -10.0, 0.0),
        ("ultra-wideband device at the Part 15 mask, all of 10.0-10.5 (-41.3 dBm/MHz), outdoors at 150 m", 10.25, -41.3 + 27, 150.0, 16.0, 1.0),
    ]
    for nm, f, eirp, d, g, frac in rows:
        pj = eirp - fspl(d, f * 1e9) + g
        if nm.startswith("imaging satellite"):
            # a pulsed chirp 1200 MHz wide: what counts is its mean density against N0
            dens = pj + 10 * np.log10(0.2) - 10 * np.log10(1200e6)
            r_ = 10 * np.log10(1 + 10 ** ((dens - (-173.98 + NF)) / 10))
            print("| %s | 9.2-10.4 GHz | %.0f dBm peak | %.0f km | %.0f dBi | %.0f dBm peak | n/a | %+.1f dB over 400 of the 500 MHz | seconds, when it images this place | 0 |" % (
                nm, eirp, d / 1e3, g, pj, r_))
            continue
        w = 1.0 if nm.startswith("ultra-wideband") else w_hann(f * 1e9, 10.0e9, 10.5e9)   # an emitter filling the sweep: 1
        r1 = rise(pj, w, 500e6)
        img = 10 * np.log10(1 + frac * (10 ** (r1 / 10) - 1))
        print("| %s | %.4f GHz | %.1f dBm | %s | %.0f dBi | %.0f dBm | %.2f | %+.2f dB | %s | %+.2f dB |" % (
            nm, f, eirp, ("%.0f km" % (d / 1e3)) if d >= 1e3 else ("%.0f m" % d), g, pj, w, r1, ("%g" % frac) if frac else "rare", img))

    print("\n## 2. The 10.525 GHz sensors (outside the sweep): how much arrives, and what rejection it needs\n")
    print("Densities are ESTIMATES. EIRP 13 dBm +-3 (HB100 data sheet: 12 / 15 / 20 dBm); 90 % indoors; carrier always on.\n")
    print("| site | sensors per km2 (ESTIMATE) | all of them at the jack, median of 30 (10 to 90 %) | strongest one | rejection for under 0.1 dB if it aliased onto mid-sweep |")
    print("|---|---|---|---|---|")
    for nm, dens in (("open country", 0.5), ("suburb, 800 homes/km2: 3 % of homes and a few shops", 35.0), ("commercial district or campus", 300.0)):
        tot, mx = [], []
        for _ in range(30):
            p = field(dens, 13.0, 3.0, 0.9, 10.525)
            tot.append(10 * np.log10(np.sum(10 ** (p / 10)) + 1e-30))
            mx.append(p.max() if len(p) else -200)
        t = np.median(tot)
        need = t - n0b(500e6) + 10 * np.log10(2.67) + 16.3          # w P / (N0 B) < 0.023
        print("| %s | %g | %.0f dBm (%.0f to %.0f) | %.0f dBm | %.0f dB |" % (nm, dens, t, np.percentile(tot, 10), np.percentile(tot, 90), np.median(mx), need))
    for nm, eirp, d, g in (("one outdoor sensor or speed sign at the Part 15 limit (32.7 dBm), 200 m, in the beam", 32.7, 200.0, 16.0),
                           ("a door opener behind glass (6 dB), 15 dBm, 300 m, in the beam", 9.0, 300.0, 16.0),
                           ("a licensed 10.525 GHz speed radar: 0.5 W into 21 dBi (ITU-R M.1796 system G12), 300 m, its beam on us", 48.0, 300.0, 16.0)):
        print("single: %s: %.0f dBm at the jack" % (nm, eirp - fspl(d, 10.525e9) + g))
    print("\nWhere it can enter (sweep to 10.495 GHz, converter at 50 MS/s, IF 0.1-5 MHz, one pole at 5.57 MHz and three more at 6 MHz: ESTIMATE of the digitizer):")
    for k in (1, 2, 3):
        off = 50e6 * k
        att = 10 * np.log10(1 + (off / 5.57e6) ** 2) + 10 * np.log10(1 + (off / 6e6) ** 6)
        flo = 10.525e9 - off
        print("  synthesizer at %.3f GHz (carrier %d MHz away, folds to 0): filter %.0f dB, Hann weight there %.4f, together %.0f dB"
              % (flo / 1e9, off / 1e6, att, w_hann(flo, 10.0e9, 10.5e9), att - 10 * np.log10(max(w_hann(flo, 10.0e9, 10.5e9), 1e-9) / 2.67)))
    print("  nearest approach 30 MHz (sweep end 10.495): never inside the 5 MHz IF. A sweep that ends at 10.450 GHz stays 75 MHz away.")

    print("\n## 3. Radars below the band (8.9-10.0 GHz), the other neighbour\n")
    print("| emitter | EIRP, peak | distance | our gain | at the jack, peak | note |")
    print("|---|---|---|---|---|---|")
    for nm, f, eirp, d, g, note in (
            ("small-boat marine radar, 4 kW into 27 dBi", 9.41, 66 + 27, 30e3, 12.0, "main beam sweeps past every 2-4 s; needs line of sight to the sea"),
            ("ship radar, 25 kW into 30 dBi", 9.41, 74 + 30, 40e3, 12.0, "the same"),
            ("airliner weather radar, 150 W into 35 dBi, main beam", 9.375, 51.8 + 35, 10e3, -8.0, "seen from above: our back lobe"),
            ("military airborne multifunction radar, 17 kW into 32.5 dBi (M.1796 A1, 9.3-10.0 GHz), its sidelobe 7.5 dBi", 9.9, 72.3 + 7.5, 30e3, -8.0, "can sit 0-100 MHz under the sweep's start"),
            ("the same, main beam on us", 9.9, 72.3 + 32.5, 30e3, -8.0, "rare")):
        print("| %s | %.0f dBm | %.0f km | %.0f dBi | %.0f dBm | %s |" % (nm, eirp, d / 1e3, g, eirp - fspl(d, f * 1e9) + g, note))
    print("\nNTIA's survey on a peak above the Los Angeles basin (1995, omni antenna, 3 MHz, peak): -42 to -70 dBm from 8.9 to 10.0 GHz, "
          "a few signals to -73 dBm at 10.0-10.1 GHz, noise only (-82 to -86 dBm) from 10.1 to 10.6 GHz.")

    print("\n## 4. What the sweep puts into others (0.25 W into 16 dBi: EIRP 40 dBm, 10 W; 500 MHz in 1 ms, every 1.1 ms)\n")
    eirp = 24.0 + G0
    print("mean density: %.1f dBm/Hz = %.1f dBm/MHz EIRP in the beam (a UWB device may put -41.3 dBm/MHz)" % (eirp - 10 * np.log10(500e6) - 0.4, eirp - 10 * np.log10(500) - 0.4))
    k = 500e6 / 1e-3
    print("sweep rate %.1e Hz/s; a receiver B wide has the sweep inside it for B/k: 2.5 kHz 5 ns, 17 MHz 34 us, 24 MHz 48 us" % k)
    print("\n| victim | bandwidth | its antenna toward us | noise | our mean power in it at 1 / 10 / 50 km (in our beam) | distance at which we equal its noise |")
    print("|---|---|---|---|---|---|")
    for nm, b, gv, nfv, f in (("weak-signal station at 10.368 GHz, dish pointed at us", 2500.0, 33.0, 1.5, 10.368e9),
                              ("the same, dish pointed elsewhere (0 dBi)", 2500.0, 0.0, 1.5, 10.368e9),
                              ("FM video repeater input at 10.4 GHz, omni 12 dBi", 17e6, 12.0, 2.0, 10.4e9),
                              ("QO-100-type narrowband downlink receiver (none in North America)", 2700.0, 36.0, 1.0, 10.4897e9)):
        pin = eirp - 0.4 - 10 * np.log10(500e6 / b)                 # mean EIRP inside the victim's bandwidth
        noise = -173.98 + nfv + 10 * np.log10(b)
        ps = [pin - fspl(d, f) + gv for d in (1e3, 10e3, 50e3)]
        deq = C / (4 * np.pi * f) * 10 ** ((pin + gv - noise) / 20)
        print("| %s | %s | %.0f dBi | %.0f dBm | %.0f / %.0f / %.0f dBm | %.0f km (line of sight; %.0f km in our -8 dBi sidelobes) |" % (
            nm, ("%.1f kHz" % (b / 1e3)) if b < 1e6 else ("%.0f MHz" % (b / 1e6)), gv, noise, ps[0], ps[1], ps[2], deq / 1e3, deq / 1e3 * 10 ** (-(G0 + 8) / 20)))
    # an FMCW perimeter radar as victim: 76.5 MHz sweep, noise figure 5 dB (ESTIMATE), antenna 14 dBi
    for d, g_ours, nm in ((500.0, 16.0, "in our beam"), (500.0, -8.0, "in our sidelobes"), (3e3, 12.0, "in our beam"), (10e3, 12.0, "in our beam"), (10e3, -8.0, "in our sidelobes")):
        pr = 24.0 + g_ours - fspl(d, 10.25e9) + 14.0
        dens = pr - 0.4 - 10 * np.log10(500e6)
        r_ = 10 * np.log10(1 + 10 ** ((dens - (-173.98 + 5.0)) / 10))
        print("perimeter radar as victim, %.1f km, %s: %.0f dBm at its jack, its noise up %.1f dB, its range down to %.0f %%" % (d / 1e3, nm, pr, r_, 100 * 10 ** (-r_ / 40)))
    print("\nIn a narrow receiver the sweep is a comb of lines 909 Hz apart (it repeats), not noise: an SSB listener hears a buzz.")
    print("During one crossing the peak in a filter B wide is P B^2 / k below... for B = 2.5 kHz: %.0f dB under the carrier power; for 17 MHz: full power for 34 us."
          % (-10 * np.log10(2500.0 ** 2 / k)))
    # satellite TV: image of a DBS block converter (LO 11.25 GHz, IF 950-1450 MHz) is 9.80-10.30 GHz
    c_sat = 52.0 + 30 - fspl(38000e3, 12.45e9) + 34.0
    for nm, gd in (("far sidelobe of the dish (0 dBi)", 0.0), ("main beam of the dish (34 dBi): the drone on the line from dish to satellite", 34.0)):
        pi = eirp - fspl(300.0, 10.2e9) + gd
        for irr in (20.0, 40.0):
            print("satellite TV, 12.2-12.7 GHz converter with LO 11.25 GHz (image 9.80-10.30 GHz), 300 m, %s: sweep %.0f dBm at the feed; image rejection %.0f dB; "
                  "carrier %.0f dBm in 24 MHz; C/I %.0f dB during the 48 us crossing, %.0f dB on the mean" % (nm, pi, irr, c_sat, c_sat - (pi - irr), c_sat - (pi - irr - 10 * np.log10(1.1e-3 / 48e-6))))
    # a 10.525 GHz Doppler sensor
    for d in (150.0, 300.0, 1000.0):
        print("10.525 GHz Doppler sensor outdoors (8 dBi), %.0f m, in our beam: %.0f dBm at its mixer, 25 to 525 MHz off its carrier; "
              "a person at 5 m returns about -69 dBm (ESTIMATE: 15 dBm EIRP, 1 m2)" % (d, eirp - fspl(d, 10.5e9) + 8))
    print("\nexposure: 10 W EIRP falls to 1 mW/cm2 at %.2f m on boresight" % np.sqrt(10.0 / (4 * np.pi * 10.0)))


if __name__ == "__main__":
    main()
