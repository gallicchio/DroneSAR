#!/usr/bin/env python3
"""Small linear nodal solver (standard library) for the resistor networks the
walker found.  Every element below is copied from work/walks/*.txt; port
impedances are the nominal ones of the data sheets (50 ohm unless said).
Ideal parts: no parasitics, no line lengths.  Results are estimates of level,
good to a decibel or so, not a field solution."""
import cmath, math

def solve(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        piv = M[i][i]
        for j in range(i, n + 1):
            M[i][j] /= piv
        for r in range(n):
            if r != i and M[r][i] != 0:
                f = M[r][i]
                for j in range(i, n + 1):
                    M[r][j] -= f * M[i][j]
    return [M[i][n] for i in range(n)]

class Net:
    def __init__(self, f):
        self.f = f; self.nodes = {}; self.el = []; self.src = []
    def n(self, name):
        if name == '0': return -1
        return self.nodes.setdefault(name, len(self.nodes))
    def Z(self, a, b, z): self.el.append((self.n(a), self.n(b), z))
    def R(self, a, b, r): self.Z(a, b, complex(r))
    def C(self, a, b, c): self.Z(a, b, 1 / (2j * math.pi * self.f * c))
    def L(self, a, b, l): self.Z(a, b, 2j * math.pi * self.f * l)
    def V(self, node, v, rs):   # Thevenin source v (rms) behind rs to ground
        self.src.append((self.n(node), v, rs))
    def run(self):
        N = len(self.nodes)
        A = [[0j] * N for _ in range(N)]; b = [0j] * N
        for a, c, z in self.el:
            y = 1 / z
            for i, j in ((a, c), (c, a)):
                if i >= 0:
                    A[i][i] += y
                    if j >= 0: A[i][j] -= y
        for nd, v, rs in self.src:
            A[nd][nd] += 1 / rs; b[nd] += v / rs
        x = solve(A, b)
        return {k: x[i] for k, i in self.nodes.items()}

def dbm(v, r=50.0):
    return 10 * math.log10(abs(v) ** 2 / r / 1e-3)

def vrms(p_dbm, r=50.0):
    return math.sqrt(10 ** (p_dbm / 10) * 1e-3 * r)

def lo_network(f, p_avail_dbm, fin_z=None, j5=None, verbose=True):
    """Sweep distribution from FL1's output.  p_avail_dbm: power available
    from FL1.3 into 50 ohm."""
    net = Net(f)
    net.V('SYN', 2 * vrms(p_avail_dbm), 50.0)
    # walk 02: SYN -R411- STAR_41 -R412- TX_A ; -R413- LO
    net.R('SYN', 'STAR_41', 16.5); net.R('STAR_41', 'TX_A', 16.5); net.R('STAR_41', 'LO', 16.5)
    # pad R1101/R1102/R1103 into U11.5 (50 ohm, PE43711 p4 return loss 16 dB typ)
    net.R('TX_A', '0', 115); net.R('TX_A', 'TX_B', 52.3); net.R('TX_B', '0', 115); net.R('TX_B', '0', 50)
    # LO -R421- STAR_42 -R422- LO_1 (T21, 50 ohm) ; -R423- LO_2 (T31, 50 ohm)
    net.R('LO', 'STAR_42', 16.5); net.R('STAR_42', 'LO_1', 16.5); net.R('STAR_42', 'LO_2', 16.5)
    net.R('LO_1', '0', 50); net.R('LO_2', '0', 50)
    # SYN -R501 115- FIN_T (R502 49.9 to ground) -C501 100p- FIN
    net.R('SYN', 'FIN_T', 115); net.R('FIN_T', '0', 49.9); net.C('FIN_T', 'FIN', 100e-12)
    net.R('FIN', '0', fin_z if fin_z else 1e6)
    # SYN -R503 270- SYN_J (J5: open or 50 ohm)
    net.R('SYN', 'SYN_J', 270); net.R('SYN_J', '0', j5 if j5 else 1e9)
    v = net.run()
    out = {k: dbm(v[k]) for k in ('SYN', 'TX_A', 'TX_B', 'LO', 'LO_1', 'LO_2', 'FIN_T', 'FIN', 'SYN_J')}
    return out

def cal_network(f, p_load_dbm, ant=50.0):
    """Calibration path.  p_load_dbm: power the transmit switch delivers into
    a 50 ohm load at U13.5.  Chopper on: U14 IN to OUT1, 0.5 dB (sky13351 p3)."""
    net = Net(f)
    net.V('TX_LOAD', 2 * vrms(p_load_dbm), 50.0)
    net.R('TX_LOAD', '0', 100); net.R('TX_LOAD', '0', 100)        # R1401, R1402
    net.R('TX_LOAD', 'CAL_A', 1000); net.C('CAL_A', 'CAL_B', 10e-12)  # R1403, C1401
    net.R('CAL_B', '0', 50)                                        # U14.5 in the through state
    v1 = net.run()
    p_in = dbm(v1['CAL_B'])
    net2 = Net(f)
    net2.V('CAL_C', 2 * vrms(p_in - 0.5), 50.0)                    # U14.1 as a 50 ohm source
    net2.C('CAL_C', 'CAL_D', 10e-12); net2.R('CAL_D', 'STAR', 16.5)
    for k in ('1', '2'):
        net2.R('STAR', 'CAL_' + k, 16.5); net2.R('CAL_' + k, '0', 49.9)
        net2.R('CAL_' + k, 'ANT_R' + k, 1000)
        net2.R('ANT_R' + k, '0', 50)        # FL20/FL30 input
        net2.R('ANT_R' + k, '0', ant)       # the antenna or a load on the jack
    v2 = net2.run()
    return p_in, dbm(v2['CAL_1']), dbm(v2['ANT_R1'])

if __name__ == '__main__':
    f = 5.8e9
    print("== sweep distribution, 5.8 GHz, resistors ideal ==")
    for label, p in (("typ: VCO +2 dBm, pad 6 dB, buffer 21.6 dB, FL1 0.63 dB", 2 - 6.0 + 21.6 - 0.63),
                     ("low: VCO -1 dBm, pad 6 dB, buffer 18.5 dB, FL1 1.0 dB", -1 - 6.0 + 18.5 - 1.0),
                     ("high: buffer saturated near +20 dBm, FL1 0.63 dB", 20 - 0.63)):
        for j5 in (None, 50.0):
            o = lo_network(f, p, j5=j5)
            print(f"{label}; available from FL1 {p:+.1f} dBm; J5 {'open' if j5 is None else '50 ohm'}")
            print("   " + "  ".join(f"{k} {val:+.1f}" for k, val in o.items()) + "   (dBm re 50 ohm at each node)")
    o0 = lo_network(f, 0.0)
    print("losses from the power available at FL1.3 (dB):", {k: round(-v, 2) for k, v in o0.items()})
    o50 = lo_network(f, 0.0, fin_z=50.0)
    print("same with the Fin pin taken as 50 ohm:", {k: round(-v, 2) for k, v in o50.items()})
    print()
    print("== pads alone ==")
    for name, (r1, r2, r3) in {'VCO pad R201/R202/R203': (150, 37.4, 150), 'TX pad R1101/R1102/R1103': (115, 52.3, 115)}.items():
        net = Net(f); net.V('a', 2 * vrms(0), 50); net.R('a', '0', r1); net.R('a', 'b', r2); net.R('b', '0', r3); net.R('b', '0', 50)
        v = net.run()
        zin = 1 / (1 / r1 + 1 / (r2 + 1 / (1 / r3 + 1 / 50)))
        print(f"{name}: loss {-dbm(v['b']):.2f} dB, input resistance {zin:.1f} ohm")
    print()
    print("== calibration path, 5.8 GHz ==")
    for ant in (50.0, 1e9):
        p_in, p_cal, p_ant = cal_network(f, 0.0, ant)
        print(f"jack {'in 50 ohm' if ant == 50 else 'open'}: load to U14.5 {p_in:+.1f} dB; to CAL_1 {p_cal:+.1f} dB; to the receive filter's input {p_ant:+.1f} dB (re power into the load)")
    print()
    print("== reactances ==")
    for name, c, fr in (("10 pF", 10e-12, 5.65e9), ("10 pF", 10e-12, 5.925e9), ("5.6 pF", 5.6e-12, 5.65e9), ("1.5 pF", 1.5e-12, 5.65e9), ("1.5 pF", 1.5e-12, 5.925e9),
                        ("0.2 pF", 0.2e-12, 5.8e9), ("0.4 pF", 0.4e-12, 5.8e9), ("100 pF", 100e-12, 5.65e9), ("220 pF", 220e-12, 5.65e9),
                        ("100 nF", 100e-9, 50e6), ("10 nF", 10e-9, 50e3), ("3.3 nF", 3.3e-9, 50e3), ("100 pF", 100e-12, 500e3), ("330 pF", 330e-12, 5e6)):
        print(f"  {name} at {fr/1e6:g} MHz: {1/(2*math.pi*fr*c):.3g} ohm")
    print(f"  18 nH at 5650 MHz: {2*math.pi*5.65e9*18e-9:.0f} ohm (if below its self-resonance)")
    print("== corners ==")
    print(f"  10 nF with 150 + 25 ohm: {1/(2*math.pi*175*10e-9)/1e3:.1f} kHz")
    print(f"  3.3 nF with 49.9 + 536 ohm: {1/(2*math.pi*585.9*3.3e-9)/1e3:.1f} kHz")
    print(f"  5.6 pF with 5.1 k: {1/(2*math.pi*5100*5.6e-12)/1e6:.2f} MHz")
    print(f"  gain 5100/(150+25) = {5100/175:.2f} = {20*math.log10(5100/175):.1f} dB; output divider 536/(536+49.9) = {20*math.log10(536/585.9):.2f} dB")
    print(f"  100 nF with 100 ohm (OSCin*): {1/(2*math.pi*100*100e-9)/1e3:.1f} kHz")
    print(f"  loop filter zero 620 ohm, 4.7 nF: {1/(2*math.pi*620*4.7e-9)/1e3:.1f} kHz; pole with 82 pF: {1/(2*math.pi*620*82e-12)/1e6:.2f} MHz; 100 ohm, 330 pF: {1/(2*math.pi*100*330e-12)/1e6:.2f} MHz; 49.9 ohm, 100 pF: {1/(2*math.pi*49.9*100e-12)/1e6:.1f} MHz")
    # reference divider
    for rout in (0, 25, 50):
        vx = 3.3 * 450 / (450 + 33 + rout); vd = vx * 300 / 450
        print(f"  XO 3.3 V swing, source {rout} ohm: XO_R {vx:.2f} Vpp, REF_D {vd:.2f} Vpp (dc load {33+450} ohm: {3.3/2/(483+rout)*1e3:.1f} mA mean)")
    # ADL5380 RF port with series capacitors
    for c in (1.5e-12, 10e-12, 100e-12):
        x = -2 / (2 * math.pi * 5.8e9 * c)
        zl = complex(90, x)
        g = (zl - 50) / (zl + 50)
        print(f"  ADL5380 RF port 90 ohm (fig. 78) behind 2 x {c*1e12:g} pF from 50 ohm: return loss {-20*math.log10(abs(g)):.1f} dB, mismatch loss {-10*math.log10(1-abs(g)**2):.2f} dB")
