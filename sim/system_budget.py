#!/usr/bin/env python3
"""DroneSAR system arithmetic: every number PLAN.md quotes comes from here.

    python3 sim/system_budget.py            the C-band head's tables as Markdown
    python3 sim/system_budget.py x          the same for the X-band head (10.0 to 10.5 GHz)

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
    t_gap=100e-6,               # s between sweeps. Our own loop needs 30 us of retrace and 7 to settle (sim/pll_sweep.py), the
                                #   switching 11 (docs/HEAD_INTERFACE.md): 100 leaves room for a narrower loop (16 to 35 us)
    v=5.0,                      # m/s imaging speed. TAKEN FROM Forsten's flights, not derived: the sweep rate allows 9 (below)
    h=110.0,                    # m above ground. TAKEN FROM his flights; the rule is 122 m (400 ft) at most
    n_tx_pol=2,                 # H and V transmitted on alternate sweeps, both received at once
    n_rx=2,                     # receivers, each I/Q
    # (dBm at the antenna jack, dBi of each antenna, receiver noise figure dB). The noise figure is the receiver's 2.9 dB with what the
    # leakage adds at that power: the demodulator's own rise and the synthesizer's noise riding in, for 50 dB between the antennas
    # and 5 ns (sim/level_plan.py, "Which noise wins"). 10 dBi was TAKEN FROM Forsten's horn; 14 dBi is what the review of
    # 2026-12-24 asks of an antenna 2 to 3 wavelengths long. The panel designed since, solved whole, gives 13.9 dBi on H and 13.4 on V at its
    # jacks (antenna/PANEL_NUMBERS.md): the 14 dBi column, less 0.2 to 1.2 dB for the two ways.
    # The panels of sim/antenna_plan.py on a low-loss feed board (this script's planning numbers; the solved ones are above): four patches, 2 x 2, come to 13.5 dBi,
    # which is the 14 dBi column near enough; eight, 4 x 2, to 16 dBi.
    cases=((20.0, 10.0, 4.6), (24.0, 10.0, 6.3), (28.0, 10.0, 8.8), (24.0, 14.0, 6.3), (24.0, 16.0, 6.3)),
    # Ground reflectivity over the sine of the grazing angle, co-polarized, farmland; +-5 dB from field to field. An estimate until 2026-12-29, when it was held against published figures:
    # the constant-gamma model's own value for farmland is -15 dB (-20 for flat land); Nathanson's averages for farmland at C-band, -29, -25, -15 and -14 dB at 3, 10, 30 and 60 degrees, are -16, -17,
    # -12 and -13 in the same measure. So near the edge of the swath, under 10 degrees, real farmland is 1 to 2 dB darker than this, and from 30 degrees up 2 to 3 dB brighter.
    # Both tables as reprinted by S. Salie, "Site specific radar coverage and land clutter modelling", University of Cape Town 2016, tables 3.1 and 3.4.
    gamma_db=-15.0,
    cross_db=-9.0,              # ESTIMATE: cross-polarized against co-polarized
    loss_db=4.0,                # GUESS: window, pattern taper along the aperture, cables
    oversample=1.25,            # complex sample rate over the highest beat frequency
    bytes_per_sample=2,
    r_max=1500.0,               # m, the far edge the sampling is sized for
)
RANGES = (150.0, 300.0, 600.0, 1000.0, 1500.0, 2000.0)

# The X-band head, DroneSAR-X: the same radar at 10.0 to 10.5 GHz (47 CFR 97.301), 5 MHz inside each edge. Same sweep time, so the same
# digitizer: the beat frequencies are 1.85 times the C-band head's. Its receiver's noise figure is a GUESS until its parts are chosen
# (docs/XBAND.md): 5 dB, with what leakage adds at 24 dBm taken to be as at C-band. 16 dBi is eight patches, 4 x 2, an aperture of
# 80 by 42 mm with the beam of the C-band panel of eight; 18.5 dBi is sixteen, 4 x 4 or 8 x 2 (sim/antenna_plan.py x).
# No gap: at 3 cm the amateur rules list no pulse emission, so the carrier stays on and the sweep goes up and down by turns
# (docs/XBAND.md, "The rules"); both directions make image.
X = dict(P, f_lo=10005e6, f_hi=10495e6, t_gap=0.0,
         cases=((20.0, 16.0, 5.0), (24.0, 16.0, 6.5), (24.0, 18.5, 6.5)),
         gamma_db=-13.0,        # ESTIMATE: +2 dB taken for 3 cm against 5 cm. Nathanson's averages have farmland alike at both (within 2 dB): without the 2 dB the X-band margins shrink by as much
         corners=(0.3e6, 1e6, 3e6, 10e6))   # receiver noise corners to try: its chip's noise below 5 MHz is in no data sheet


def db(x):
    return 10.0 * math.log10(x)


def undb(x):
    return 10.0 ** (x / 10.0)


def main(p=P):
    bw = p["f_hi"] - p["f_lo"]
    fc = 0.5 * (p["f_hi"] + p["f_lo"])
    lam = C / fc
    d_r = C / (2.0 * bw)
    pri = p["t_sweep"] + p["t_gap"]
    rate = 1.0 / pri
    prf_pol = rate / p["n_tx_pol"]
    prf_all = 4.0 * p["v"] / lam           # one sample per quarter wavelength of travel: no direction at all aliases (Forsten's rule)
    # What an image to one side needs is less. Echoes span +-2v/lambda in Doppler, dead ahead to dead astern. The image is made from a
    # band v/d_az wide about the look direction; it is clean if no real direction lands in that band shifted by the sweep rate.
    squint, d_az = math.radians(10.0), 0.3
    need = lambda v: 2.0 * v / lam * (1.0 + math.sin(squint)) + v / d_az     # noqa: E731
    prf_need = need(p["v"])
    v_max = prf_pol / need(1.0)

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
    if p["t_gap"]:
        print(f"| sweep, gap | {p['t_sweep']*1e6:.0f} us, {p['t_gap']*1e6:.0f} us | choice; the gap holds the retrace (30 us), the settling and the switching |")
    else:
        print(f"| sweep | {p['t_sweep']*1e6:.0f} us up, then {p['t_sweep']*1e6:.0f} us down, no gap | the carrier never goes off: no pulse emission is listed for this band |")
    print(f"| sweep rate | {rate:.0f} per second | 1 / (sweep + gap) |")
    print(f"| rate per transmit polarization | {prf_pol:.0f} Hz | {p['n_tx_pol']} polarizations alternate |")
    print(f"| rate needed at {p['v']:.0f} m/s | {prf_need:.0f} Hz | 2 v / wavelength, a tenth more for 10 degrees of squint, and v / 0.3 m for the image's own band |")
    print(f"| rate at which no direction at all aliases | {prf_all:.0f} Hz | 4 v / wavelength: the rule first taken, stricter than an image needs |")
    print(f"| fastest speed at this rate | {v_max:.1f} m/s | the same, turned round |")
    print(f"| beat frequency at {p['r_max']:.0f} m | {beat(p['r_max'])/1e6:.2f} MHz | 2 B R / (c T) |")
    print(f"| complex sample rate per receiver | {fs/1e6:.2f} MS/s | {p['oversample']} x the beat frequency |")
    print(f"| samples per sweep per receiver | {n_per_sweep:.0f} I/Q pairs | rate x sweep |")
    print(f"| stream to the recorder | {rate_bytes/1e6:.1f} MB/s | {p['n_rx']} receivers x I and Q x {p['bytes_per_sample']} bytes |")
    print(f"| position error for 45 degrees of phase | {lam/16*1e3:.1f} mm | wavelength / 16, two-way |")

    # noise-equivalent sigma-zero, stripmap, whole aperture integrated:
    #   NESZ = 2 (4 pi)^3 R^3 v k T F L / (Pavg G^2 lambda^3 d_ground)
    loss = undb(p["loss_db"])
    print("\n### Sensitivity (noise-equivalent sigma-zero)\n")
    print("Stripmap, whole synthetic aperture integrated, one transmit polarization:")
    print("NESZ = 2 (4 pi)^3 R^3 v k T F L / (Pavg G^2 lambda^3 d_ground). The noise figure F rises with power, because the leakage does.\n")
    head = "| slant range | grazing angle | ground resolution | beat frequency |"
    sep = "|---|---|---|---|"
    for pt, gd, nf in p["cases"]:
        head += f" {pt:.0f} dBm, {gd:g} dBi (F {nf:.1f} dB) |"
        sep += "---|"
    print(head + " ground, co- and cross-polarized (estimate) |")
    print(sep + "---|")
    for r in RANGES:
        if r <= p["h"]:
            continue
        graz = math.asin(p["h"] / r)
        d_g = d_r / math.cos(graz)
        row = f"| {r:.0f} m | {math.degrees(graz):.1f} deg | {d_g:.2f} m | {beat(r)/1e6:.2f} MHz |"
        for pt, gd, nf in p["cases"]:
            pavg = undb(pt) * 1e-3 * (p["t_sweep"] / pri) / p["n_tx_pol"]
            nesz = (2.0 * (4 * math.pi) ** 3 * r ** 3 * p["v"] * K * T0 * undb(nf) * loss
                    / (pavg * undb(gd) ** 2 * lam ** 3 * d_g))
            row += f" {db(nesz):.0f} dB |"
        s0 = p["gamma_db"] + db(math.sin(graz))
        print(row + f" {s0:.0f} and {s0 + p['cross_db']:.0f} dB |")

    if p.get("corners"):
        # A receiver whose noise is not flat: power density (1 + fc / f) times the flat figure, the usual shape of flicker noise.
        # A near echo has a low beat frequency, where that is worst, and is strong, where it matters least.
        pt, gd, nf = p["cases"][1]
        print("\n### If the receiver's noise rises at low frequencies\n")
        print(f"The sensitivity at {pt:.0f} dBm and {gd:g} dBi again, with the receiver's noise taken as (1 + corner / beat frequency) times")
        print("its flat figure, and what is left over the cross-polarized ground, the weaker of the two echoes (an estimate):\n")
        print("| slant range | beat frequency | flat |" + "".join(f" corner at {fc/1e6:g} MHz |" for fc in p["corners"]) + " cross-polarized ground |")
        print("|---|---|---|" + "---|" * len(p["corners"]) + "---|")
        for r in RANGES:
            if r <= p["h"]:
                continue
            graz = math.asin(p["h"] / r)
            d_g = d_r / math.cos(graz)
            pavg = undb(pt) * 1e-3 * (p["t_sweep"] / pri) / p["n_tx_pol"]
            flat = db(2.0 * (4 * math.pi) ** 3 * r ** 3 * p["v"] * K * T0 * undb(nf) * loss / (pavg * undb(gd) ** 2 * lam ** 3 * d_g))
            cross = p["gamma_db"] + db(math.sin(graz)) + p["cross_db"]
            row = f"| {r:.0f} m | {beat(r)/1e6:.2f} MHz | {flat:.0f} dB |"
            for fc in p["corners"]:
                n = flat + db(1.0 + fc / beat(r))
                row += f" {n:.0f} dB ({cross - n:+.0f}) |"
            print(row + f" {cross:.0f} dB |")

    print("\n### Leakage into the first LNA\n")
    powers = sorted({c[0] for c in p["cases"]})
    print("| antenna isolation |" + "".join(f" at {pt:.0f} dBm out |" for pt in powers))
    print("|---|" + "---|" * len(powers))
    for iso in (40, 50, 60, 70):
        print(f"| {iso} dB |" + "".join(f" {pt - iso:.0f} dBm |" for pt in powers))

    print("\n### Trihedral corner reflectors (calibration targets)\n")
    print("| inner edge | peak RCS | from |")
    print("|---|---|---|")
    for a in (0.2, 0.3, 0.5):
        rcs = 4 * math.pi * a ** 4 / (3 * lam ** 2)
        print(f"| {a*100:.0f} cm | {rcs:.1f} m^2 ({db(rcs):.1f} dBsm) | 4 pi a^4 / (3 lambda^2) |")


if __name__ == "__main__":
    import sys
    main(X if "x" in sys.argv[1:] else P)
