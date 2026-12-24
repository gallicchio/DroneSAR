#!/usr/bin/env python3
"""DroneSAR system arithmetic: every number PLAN.md quotes comes from here.

    python3 sim/system_budget.py            prints the tables as Markdown

Formulas and assumed inputs only: NOTHING HERE IS MEASURED. Each input says where it came
from; those marked "guess" are placeholders until a data sheet or a measurement replaces
them. Standard library only.
"""
import math

C = 299_792_458.0          # m/s
K = 1.380649e-23           # J/K
T0 = 290.0                 # K

# ---------------------------------------------------------------- inputs
P = dict(
    f_lo=5655e6, f_hi=5920e6,   # sweep kept 5 MHz inside the 5650-5925 MHz amateur band (47 CFR 97.301)
    t_sweep=1.0e-3,             # s. A choice: long enough for a low IF, short enough for the PRF below
    t_gap=100e-6,               # s between sweeps (retrace, PLL settling, PA blanked). GUESS:
                                #   Forsten quotes 20-30 us at his first loop bandwidth, longer after his retune
    v=5.0,                      # m/s imaging speed (Forsten's flights)
    h=110.0,                    # m above ground (his flights; under the 400 ft limit)
    n_tx_pol=2,                 # H and V transmitted on alternate sweeps, both received at once
    n_rx=2,                     # receivers, each I/Q
    p_tx_dbm=(30.0, 20.0),      # at the antenna jack. 30 dBm is Forsten's design figure
    g_dbi=10.0,                 # each antenna (his simulated stacked-patch horn)
    nf_db=3.0,                  # GUESS: 1.6 dB LNA (the note on his sheet for the BGU7258) + 1.4 dB of
                                #   loss ahead of it. I/Q receiver, so no image-noise penalty
    loss_db=4.0,                # GUESS: window, pattern taper along the aperture, cables
    oversample=1.25,            # complex sample rate over the highest beat frequency
    bytes_per_sample=2,
    r_max=1500.0,               # m, the far edge the sampling is sized for
)
RANGES = (150.0, 300.0, 600.0, 1000.0, 1500.0, 2000.0)


def db(x):
    return 10.0 * math.log10(x)


def undb(x):
    return 10.0 ** (x / 10.0)


def main():
    p = P
    bw = p["f_hi"] - p["f_lo"]
    fc = 0.5 * (p["f_hi"] + p["f_lo"])
    lam = C / fc
    d_r = C / (2.0 * bw)
    pri = p["t_sweep"] + p["t_gap"]
    rate = 1.0 / pri
    prf_pol = rate / p["n_tx_pol"]
    prf_need = 4.0 * p["v"] / lam          # one sample per quarter wavelength of travel
    v_max = prf_pol * lam / 4.0

    def beat(r):
        return 2.0 * bw * r / (C * p["t_sweep"])

    fs = p["oversample"] * beat(p["r_max"])           # complex samples per second, per receiver
    n_per_sweep = fs * p["t_sweep"]
    rate_bytes = p["n_rx"] * 2 * p["bytes_per_sample"] * fs * p["t_sweep"] / pri

    print("### Waveform and sampling\n")
    print("| quantity | value | from |")
    print("|---|---|---|")
    print(f"| sweep | {p['f_lo']/1e6:.0f} to {p['f_hi']/1e6:.0f} MHz, {bw/1e6:.0f} MHz | amateur band less 5 MHz guards |")
    print(f"| wavelength at centre | {lam*1e3:.1f} mm | c / {fc/1e6:.1f} MHz |")
    print(f"| slant-range resolution | {d_r:.2f} m | c / 2B, before windowing |")
    print(f"| sweep, gap | {p['t_sweep']*1e6:.0f} us, {p['t_gap']*1e6:.0f} us | choice; the gap is a guess |")
    print(f"| sweep rate | {rate:.0f} per second | 1 / (sweep + gap) |")
    print(f"| rate per transmit polarization | {prf_pol:.0f} Hz | {p['n_tx_pol']} polarizations alternate |")
    print(f"| rate needed at {p['v']:.0f} m/s | {prf_need:.0f} Hz | 4 v / wavelength |")
    print(f"| fastest speed at this rate | {v_max:.1f} m/s | rate x wavelength / 4 |")
    print(f"| beat frequency at {p['r_max']:.0f} m | {beat(p['r_max'])/1e6:.2f} MHz | 2 B R / (c T) |")
    print(f"| complex sample rate per receiver | {fs/1e6:.2f} MS/s | {p['oversample']} x the beat frequency |")
    print(f"| samples per sweep per receiver | {n_per_sweep:.0f} I/Q pairs | rate x sweep |")
    print(f"| stream to the recorder | {rate_bytes/1e6:.1f} MB/s | {p['n_rx']} receivers x I and Q x {p['bytes_per_sample']} bytes |")
    print(f"| position error for 45 degrees of phase | {lam/16*1e3:.1f} mm | wavelength / 16, two-way |")

    # noise-equivalent sigma-zero, stripmap, whole aperture integrated:
    #   NESZ = 2 (4 pi)^3 R^3 v k T F L / (Pavg G^2 lambda^3 d_ground)
    g = undb(p["g_dbi"])
    f = undb(p["nf_db"])
    loss = undb(p["loss_db"])
    print("\n### Sensitivity (noise-equivalent sigma-zero)\n")
    print("Stripmap, whole synthetic aperture integrated, one transmit polarization:")
    print("NESZ = 2 (4 pi)^3 R^3 v k T F L / (Pavg G^2 lambda^3 d_ground).\n")
    head = "| slant range | grazing angle | ground resolution | beat frequency |"
    sep = "|---|---|---|---|"
    for pt in p["p_tx_dbm"]:
        head += f" NESZ at {pt:.0f} dBm |"
        sep += "---|"
    print(head)
    print(sep)
    for r in RANGES:
        if r <= p["h"]:
            continue
        graz = math.asin(p["h"] / r)
        d_g = d_r / math.cos(graz)
        row = f"| {r:.0f} m | {math.degrees(graz):.1f} deg | {d_g:.2f} m | {beat(r)/1e6:.2f} MHz |"
        for pt in p["p_tx_dbm"]:
            pavg = undb(pt) * 1e-3 * (p["t_sweep"] / pri) / p["n_tx_pol"]
            nesz = (2.0 * (4 * math.pi) ** 3 * r ** 3 * p["v"] * K * T0 * f * loss
                    / (pavg * g * g * lam ** 3 * d_g))
            row += f" {db(nesz):.0f} dB |"
        print(row)

    print("\n### Leakage into the first LNA\n")
    print("| antenna isolation |" + "".join(f" at {pt:.0f} dBm out |" for pt in p["p_tx_dbm"]))
    print("|---|" + "---|" * len(p["p_tx_dbm"]))
    for iso in (40, 50, 60, 70):
        print(f"| {iso} dB |" + "".join(f" {pt - iso:.0f} dBm |" for pt in p["p_tx_dbm"]))

    print("\n### Trihedral corner reflectors (calibration targets)\n")
    print("| inner edge | peak RCS | from |")
    print("|---|---|---|")
    for a in (0.2, 0.3, 0.5):
        rcs = 4 * math.pi * a ** 4 / (3 * lam ** 2)
        print(f"| {a*100:.0f} cm | {rcs:.1f} m^2 ({db(rcs):.1f} dBsm) | 4 pi a^4 / (3 lambda^2) |")


if __name__ == "__main__":
    main()
