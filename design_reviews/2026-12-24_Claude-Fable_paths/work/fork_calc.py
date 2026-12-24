#!/usr/bin/env python3
"""fork_calc.py: the arithmetic behind work/fork_power.md (standard library).
Values of parts are the netlist's (work/nets.txt); data sheet numbers carry their page."""
from math import pi
def par(*r): return 1/sum(1/x for x in r)
print("== regulators")
print("U41/U42 TPS7A4700 ANY-OUT (tps7a47 p13 eq.2, table 1): 1.4 + 3.2 (pin 6) + 0.4 (pin 10) = %.1f V" % (1.4+3.2+0.4))
print("   U41 with R4102 fitted (pin 8, 1.6 V): %.1f V  (R4102 is DNP)" % (1.4+3.2+0.4+1.6))
for name, vfb in (("VFB typ 1.185", 1.185), ("VREF min 1.176", 1.176), ("VREF typ 1.188", 1.188), ("VREF max 1.212", 1.212)):
    print("U43 TPS7A4901 (tps7a49 p14 eq.2) R1=66k5 R2=10k, %s: Vout = %.3f V" % (name, vfb*(1+66.5/10)))
print("   divider current = %.1f uA (>= 5 uA asked, p6 note 2); R2 = 10k <= 237k (p5)" % (1.185/10e3*1e6))
print("   soft start tSS = 1.4 ms/nF x 10 nF = %.0f ms (p12 eq.1)" % (1.4*10))
print("== V12 input")
for c in (6.9e-6, 3.0e-6):
    print("R4003 100R with %.1f uF: corner %.0f Hz" % (c*1e6, 1/(2*pi*100*c)))
for i in (0.005, 0.006):
    print("R4003 drop at %.0f mA: %.2f V; V12F at V12=10.5: %.2f V; headroom over 9.07 V: %.2f V" % (i*1e3, 100*i, 10.5-100*i, 10.5-100*i-9.07))
print("U43 dissipation at V12 = 26 V, 5 mA: %.0f mW" % ((26-0.5-9.07)*5))
print("== V6 regulators: headroom and heat (estimates; currents from the interface document)")
for v6 in (5.7, 6.0, 6.5):
    for (nm, i) in (("U41 5V_PA 0.7 A", 0.7), ("U41 5V_PA 1.0 A", 1.0), ("U42 5V_RX 0.8 A", 0.8)):
        p = (v6-5.0)*i
        print("V6=%.1f %s: headroom %.2f V, P = %.2f W, rise at RthJA 32.5 C/W (p6) = %.0f C" % (v6, nm, v6-5.0, p, p*32.5))
print("== ADS1115 dividers 100k / 49k9")
k = 49.9/(100+49.9)
print("ratio = %.4f, source resistance = %.1f k" % (k, par(100, 49.9)))
for nm, v in (("LF_OUT 9.07 V (op amp at its rail)", 9.07), ("LF_OUT 5.5 V (top of sweep, hot)", 5.5), ("V6 6.5 V", 6.5), ("V6 5.7 V", 5.7), ("V6 at D1's clamp 12.0 V", 12.0), ("9V0 9.07 V", 9.07), ("9V0 = V12F 26 V (U43 shorted)", 26.0)):
    print("   %-36s -> pin %.2f V" % (nm, v*k))
print("   corner of 33.3k with 100n: %.0f Hz" % (1/(2*pi*par(100e3, 49.9e3)*100e-9)))
for fsr, zcm, zd in (("+-4.096", 6e6, 15e6), ("+-2.048", 6e6, 4.9e6), ("+-6.144", 10e6, 22e6)):
    z = par(zcm, zd)
    print("   FSR %s: Zcm %.0fM || Zdiff %.1fM = %.1fM -> reads low by %.2f %%" % (fsr, zcm/1e6, zd/1e6, z/1e6, 100*33.3e3/(z+33.3e3)))
print("   with VDD = 0 and the source up: current into the pin's diode <= %.0f uA (9.07 V / 100k), limit 10 mA (ads1115 p6)" % (9.07/100e3*1e6))
print("== Y1 load")
r = 33+150+300
for voh in (3.3, 2.97):
    print("Voh %.2f V: DC load %d ohm -> %.1f mA when high, %.1f mA mean at 50 %% duty; XO_R high = %.2f V; REF_D high = %.2f V" % (voh, r, voh/r*1e3, voh/r*1e3/2, voh*450/r, voh*300/r))
print("== U7 into J6")
for rl, nm in ((50, "50 ohm load at the cable's end"),):
    for ro in (0, 15, 29):
        i = 3.3/(39+rl+ro)
        print("%s, driver %d ohm: %.0f mA when high (%.0f mA mean), %.2f Vpp at the load (%.1f dBm in the fundamental of a square wave)" % (nm, ro, i*1e3, i*1e3/2, i*rl, 10*__import__('math').log10(((i*rl*2/pi)**2/2/rl)/1e-3)))
print("cable 1 m of 50 ohm coax (about 100 pF) into high impedance: C V f = %.1f mA" % (100e-12*3.3*50e6*1e3))
print("== I2C")
print("pull-up 4k7 to 3.3 V: %.2f mA per line when low (TMP1075 asks <= 3 mA, tmp1075 p26; 24AA025E48 VOL at 3 mA, p3)" % (3.3/4.7))
print("rise time 0.8473 x 4k7 x Cb: 100 pF -> %.0f ns, 200 pF -> %.0f ns (limit 300 ns at 400 kHz, 24aa025e48 p4)" % (0.8473*4.7e3*100e-12*1e9, 0.8473*4.7e3*200e-12*1e9))
print("== LP5907 output capacitance (limit 10 uF, lp5907 p7 table 6.6)")
print("3V3_PLL: 1u + 4u7 + 6 x 100n = %.1f uF; 3V0_VCO: 1u + 4u7 + 10n = %.2f uF; 3V3_D: 1u + 8 x 100n + 2 x 100p = %.1f uF" % (1+4.7+0.6, 1+4.7+0.01, 1+0.8))
