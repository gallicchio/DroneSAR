#!/usr/bin/env python3
"""Small sums for PATHS.md: the 5 V receiver rail's load, the transmit power's spread, Fin at the rails. Figures are data-sheet values (page in the comment)."""
import math
print("== load on 5V_RX (U42, TPS7A4700, 1 A)")
rows = [  # name, typ mA, max mA, source
 ("U22, U32 ADL5380, ADJ open, 5.8 GHz", 2*220, 2*232, "adl5380 p14 fig. 39, read from the plot at VADJ 2.4 V: 220 mA at 25 C, 232 at 85 C"),
 ("U4, U21, U31 QPL9503",                3*56,  3*90,  "qpl9503 p2: IDD 56 typ, 90 max"),
 ("U23, U24, U33, U34 THS4541",          4*10.1,4*11,  "ths4541 p7: 10.1 typ, 11 max"),
 ("U1 LMX2491 Vcc (through U44)",        50,    55,    "lmx2491 p5: 50 mA at fPD 100 MHz (typ), 55 at 200 MHz"),
 ("U1 LMX2491 Vcp (through R111)",       19,    19,    "lmx2491 p5: 19 mA at 3.1 mA charge pump"),
 ("Y1 and its resistors (through U44)",  12+3.4,12+3.4,"second pass: 12 mA max + 3.4 mA into the resistors"),
 ("U2 HMC431 (through U45)",             27,    27,    "hmc431 p1: 27 mA typ (no max given)"),
 ("3V3_D loads (through U46)",           15,    35,    "second pass: 10 to 35 mA"),
 ("R304 + R305",                         0.25,  0.25,  "5 V / 20 k"),
]
t=m=0
for n,a,b,s in rows:
    t+=a; m+=b; print(f"  {n:40} {a:6.1f} {b:6.1f} mA   {s}")
print(f"  {'sum':40} {t:6.0f} {m:6.0f} mA   of 1000 mA")
for v6 in (5.7, 6.5):
    print(f"  U42 dissipation at V6 = {v6}: {(v6-5.0)*t/1000:.2f} W typ, {(v6-5.0)*m/1000:.2f} W max")

print("== transmit power at a jack, attenuator at 4 dB")
def dbm_w(d): return 10**(d/10)/1000
for name, txb, il, g in (("low", -4.7, 2.8, 29.5), ("typ", 1.7, 2.4, 32.0), ("high", 4.1, 2.4, 36.0)):
    pa = txb - il - 4 + g
    sat = min(pa, 33.0)                      # qpa9501 p2: P1dB 33 dBm typ at 5.8 GHz
    jack = sat - 0.7 - 1.9                   # lfcn6000 p1, pe42442 p2
    print(f"  {name:5} attenuator in {txb:+5.1f} dBm, PA gain {g:4.1f} dB: PA out {pa:+5.1f} dBm (held to {sat:+5.1f}), jack {jack:+5.1f} dBm = {dbm_w(jack)*1000:5.0f} mW")
print("  attenuation that gives +24.0 dBm at the jack:")
for name, txb, il, g in (("low", -4.7, 2.8, 29.5), ("typ", 1.7, 2.4, 32.0), ("high", 4.1, 2.4, 36.0)):
    a = txb - il + g - 0.7 - 1.9 - 24.0
    print(f"    {name:5} {a:5.1f} dB")
print("== power in the 0402 on the spare throw (state 11), typ parts")
for att in (4, 8, 12, 16):
    p = 1.7 - 2.4 - att + 32 - 0.7 - 1.9
    print(f"  {att:2} dB: {p:+5.1f} dBm = {dbm_w(p)*1000:4.0f} mW")
print("== Fin (as a 50 ohm generator's setting, pin high impedance) ")
for name, vco, g, fl in (("typ mid-band", 2, 21.6, 0.63), ("typ, loop at its upper rail (6.2 GHz: buffer gain 19 dB, qpl9503 p4 plot)", 2, 19.0, 0.7),
                         ("all three at minimum, mid-band", -1, 18.5, 1.0), ("all three at minimum, upper rail", -1, 18.5-2.6, 1.0)):
    avail = vco - 6.01 + g - fl
    fin_v = avail - 11.64                    # levels.txt: FIN_T voltage re 50 ohm, pin high impedance
    gen = fin_v - 6.02                       # a 50 ohm generator puts twice its matched voltage on an open pin
    print(f"  {name:75} available at FL1 {avail:+5.1f} dBm, generator-equivalent {gen:+5.1f} dBm  (needs -5 to +5)")
print("== tuning voltage, hmc431 p2 plots (read by eye, +-0.3 V)")
for f,v in ((5.65,(2.2,2.6,3.0)),(5.925,(4.7,5.3,5.9))):
    print(f"  {f} GHz: {v[0]} V at -40 C, {v[1]} V at 25 C, {v[2]} V at 85 C; MON_TUNE {0.3329*v[0]:.2f} to {0.3329*v[2]:.2f} V")
print("== loop crossover: f = Icp * Kvco * R302*C302/(C302+C303) / (2 pi N)")
Rz = 620*4.7/(4.7+0.082)
for icp in (3.1e-3, 1.6e-3):
    for kv in (130e6, 85e6):
        f = icp*kv*Rz/(2*math.pi*58)
        pm = math.degrees(math.atan(f/54.6e3) - math.atan(f/3.13e6) - math.atan(f/4.82e6) - math.atan(f/31.9e6))
        print(f"  Icp {icp*1e3:.1f} mA, Kvco {kv/1e6:.0f} MHz/V: {f/1e3:5.0f} kHz, phase margin about {pm:.0f} deg (op amp taken as ideal)")
