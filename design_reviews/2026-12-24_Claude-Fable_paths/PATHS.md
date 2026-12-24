# DroneSAR-C rev A: every path and every port, walked from the netlist

> **Filed 2026-12-24.** Written by a Claude Fable agent that was given the netlist, the board file, the interface and the data sheets as a
> made copy (`project/` below is that copy: `design_reviews/make_package.py`), and none of the design's history. Its scripts and their
> outputs are in `work/`; the data sheet pages it rendered are not kept. What was done about each difference it lists is in
> [`../README.md`](../README.md), "What the walk of every path found". Nothing in it is measured.

A fresh reading of `project/board/netlist.net` (333 parts, 232 nets) against the makers' data sheets in
`project/datasheets/`, with `project/interface/HEAD_INTERFACE.md` as the only statement of intent. Nothing
outside `project/` was read. Nothing here is measured: every level is computed from data-sheet figures.

## How to read it

Each claim carries where it comes from:

| mark | meaning |
|---|---|
| **W nn** | shown by the walker: `work/walk.py`, its output in `work/walks/nn_*.txt` (pins and nets also in `work/ports.txt`, `work/nets.txt`) |
| **S** | computed by a script: `work/levels.py` → `work/levels.txt` unless another script is named |
| **P** | read from the placed board by `work/pcb.py` (pad positions), or from `order/` by `work/bomcheck.py` |
| **R** | read by me in the data sheet named (file, page, table or figure); figures were rendered to `work/fig/` and looked at |
| **E** | my estimate; the reasoning is given |

Data sheets are cited by file name without extension, e.g. `qpl9503 p3` = `datasheets/qpl9503_C470924.pdf`, page 3.
Short names: `lmx2491`, `hmc431`, `opa1611` (`opa1611_C86723`), `qpl9503` (`qpl9503_C470924`), `pe43711`
(`pe43711_C470929`), `qpa9501` (`qpa9501_C2911573`), `pe42442` (`pe42442_C470913`), `sky13351` (`sky13351_C129189`),
`adl5380`, `ths4541` (`ths4541_C2868716`, the -Q1 sheet), `dea2263` (`dea165538-2263_C2835388`), `lfcn6000`
(`lfcn-6000_C879870`), `hhm1907` (`hhm1907b1_C531388`).

"Order" in the last column of Table 1 is counted from the IC's pin outwards: which part sits on the pin's own node
(shunt) and which leads away from it (series). A netlist gives the electrical order, node by node; where the place of
a part along one node matters (the amplifiers' matching parts) the board was measured as well (P).

**Receiver 2 repeats receiver 1 part for part** (S: `work/same.py` → `work/same.txt` compares the walks with the
references removed: jack, amplifier, mixer inputs, oscillator inputs, all eight mixer outputs, all eight amplifier
outputs are the SAME circuit). Its rows are therefore given as the second reference in each cell (`R2301 / R3301`),
not as a second table; Q repeats I the same way.

Reactances and corners used below (S):

| part | at | value |
|---|---|---|
| 10 pF | 5650 / 5925 MHz | 2.82 / 2.69 Ω |
| 5.6 pF | 5650 MHz | 5.03 Ω |
| 1.5 pF | 5650 / 5925 MHz | 18.8 / 17.9 Ω |
| 0.2 pF, 0.4 pF | 5800 MHz | 137 Ω, 68.6 Ω |
| 100 pF, 220 pF | 5650 MHz | 0.28 Ω, 0.13 Ω (ideal; an 0402 of this size is past its self-resonance there, E) |
| 18 nH | 5650 MHz | 639 Ω (if below its self-resonance; the part's data sheet is not in the folder) |
| 100 nF | 50 MHz | 0.03 Ω |
| 10 nF with 150 + 25 Ω | | corner 90.9 kHz; 318 Ω at 50 kHz |
| 3.3 nF with 49.9 + 536 Ω | | corner 82.3 kHz; 965 Ω at 50 kHz |
| 5.6 pF with 5.1 kΩ | | corner 5.57 MHz |

---

# TABLE 1: every signal path, hop by hop

Columns: **node** | **series part** (the part that leads to the next row's node) | **shunt parts** on this node |
**DC** on the node and its source | **coupling**, with reactance or corner | **data sheet's application circuit** at
this place, and whether this circuit agrees in topology and in order.

## 1.1 The sweep: oscillator to buffer

### P1. VCO output to the buffer's input (W 01)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `VCO` (U2.16 RFOUT) | R202 37R4 | R201 150R to GND | 0 V through R201. The pin sources none: "RF output (AC coupled)" (R: hmc431 p4) | DC coupled | hmc431 p5 (evaluation board): RFOUT straight to a 50 Ω line. Here a 6.0 dB pad follows (S: 6.01 dB, 50.0 Ω in). Nothing in the sheet forbids a resistor to ground on an AC-coupled output. **Agrees** |
| `BUF_IN` | C402 10p RF | R203 150R to GND | 0 V through R203 | AC: 10 pF = 2.8 Ω | the pad's far end; no sheet applies |
| `LNA4_I` (U4.2 RFIN) | — | C401 0p2 RF to GND | the amplifier's own input bias; "A DC Block is required" (R: qpl9503 p5). C402 is that block: without it R203 would load the bias | — | qpl9503 p3 (evaluation board schematic): C8 0.2 pF from pin 2 to ground, C1 10 pF in series towards the source. Same values, same order (shunt on the pin's node, series leading away; P: C401 0.8 mm from the pin of the like stage U21, C2102 1.6 mm). **Agrees** |

Level (S, from data-sheet typical values): VCO +2 dBm (min −1; R: hmc431 p1) − 6.0 dB = −4 dBm at U4.2.

### P2. Buffer output through the band-pass filter to the node `SYN` (W 02)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `LNA4_O` (U4.7 RFOUT) | C406 5p6 RF | L401 18n to 5V_RX | 5.0 V, fed through L401 from 5V_RX ("DC bias will also need to be injected through a RF bias choke", R: qpl9503 p5) | choke 639 Ω at 5.65 GHz if below self-resonance; C406 5.0 Ω | qpl9503 p3: L1 18 nH from pin 7 to VDD with C3 100 pF and C4 1 µF at its cold end; C2 5.6 pF series; C9 0.4 pF shunt after it. Same values and order. Cold end of L401: C404 100p at 1.0 mm, C405 1u at 1.9 mm (P). **Agrees** (the inductor's type cannot be told: the BOM gives only code C82917; the sheet names a wire-wound Coilcraft 0402CS-18NXJL) |
| `BUF_OUT` (FL1.1 IN) | FL1 (through) | C407 0p4 RF to GND | none applied: between C406 and the filter. Whether the filter's port is a DC open or a DC short the sheet does not say (R: dea2263 p2, p3: silent) | — | qpl9503 p3: C9 0.4 pF; dea2263 p5: 50 Ω lines to both ports. **Agrees** |
| `SYN` (FL1.3 OUT) | R411, R501, R503 (below) | none | 0 V: through R411, R412 and R1101 to ground (and R501, R502) | DC coupled | filter output into a resistive node: see P3 to P5 |

Level (S; E for the choice of figures): buffer gain 21.6 dB typ at 5.5 GHz (min 18.5; R: qpl9503 p2), so +17.6 dBm typ at
U4.7 by the small-signal sum. Its output 1 dB compression point is +19 dBm at 5.5 GHz (p2), about +19 dBm at 5.65 GHz
and +17.5 dBm at 5.9 GHz (R: p4, "P1dB vs Frequency", read from the plot): **the buffer works at its compression point,
0 to 1.5 dB under it**, so the real output is up to 1 dB less than the sums in this report, most at the top of the band.
The sheet does not forbid it (absolute maximum input +30 dBm, p2); its harmonics meet the filter (25 dB or more at
10.3 to 11.85 GHz, R: dea2263 p3). Filter loss 0.63 dB typ, 1.0 max, pass band 5150 to 5925 MHz, 31 dBm CW allowed
(R: dea2263 p3). Available at FL1.3: +17.0 dBm typ.

### P3. `SYN` to the synthesizer's RF input (W 02, W 03)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `SYN` | R501 115R | — | 0 V | DC | — |
| `FIN_T` | C501 100p | R502 49R9 to GND | 0 V through R502 | AC: 100 pF = 0.28 Ω ideal | lmx2491 p27 fig. 14: a resistive tee from the VCO (18 Ω, 68 Ω to ground, 36 Ω) then 10 pF to Fin. Here an L pad (115 Ω, 49.9 Ω) then 100 pF. Order the same (resistors, then the capacitor on the pin); **differs** in the pad's form and in the capacitor (100 pF for 10 pF): nothing follows from either |
| `FIN` (U1.4 Fin) | — | none | the chip's own bias; "Should be AC-coupled" (R: lmx2491 p3) | — | as above |
| `FIN_N` (U1.5 Fin*) | C502 100p | none | chip's own bias | AC | lmx2491 p27 fig. 14: Fin* through 10 pF and 51 Ω to ground. **Agrees** in topology and order (capacitor on the pin, resistor to ground); 100 pF for 10 pF |
| `FIN_R` | — | R504 49R9 to GND | 0 V | — | "impedance as seen from Fin and Fin* pins looking outwards … should be roughly the same" (R: lmx2491 p3): Fin sees 49.9 ‖ (115 + about 33) = 37 Ω (E), Fin* sees 49.9 Ω. **Agrees** |

Level (S): the voltage at `FIN_T` is 11.6 dB under the power available from FL1 (pin taken as high impedance), +5.3 dBm
as a voltage across 50 Ω; that is what a 50 Ω generator set to about −0.7 dBm puts on a high-impedance pin (E: half
the open-circuit voltage rule), or +0.6 dBm delivered if the pin is 50 Ω. **Required: −5 to +5 dBm, single-ended**
(R: lmx2491 p5). Typical: inside. With the VCO at its minimum (−1 dBm), the buffer at its minimum gain (18.5 dB) and
the filter at 1.0 dB all at once: about −7 dBm, **2 dB under the minimum** (S: `work/sums.txt`; E). The sheet gives no
input impedance for Fin and no typical sensitivity, so the figure cannot be made firmer.

Why the margin matters more at one place: when the loop stands at its upper rail (P31) the VCO is near 6.2 GHz, where
the buffer has some 2.5 dB less gain (R: qpl9503 p4, "Gain vs. Frequency", from the plot; the filter is still flat
there, 0.7 dB or less from 5.0 to 6.3 GHz, R: dea2263 p4 plot; the synthesizer counts to 6.4 GHz, lmx2491 p5). Typical:
−3.4 dBm, inside. All minimums at once: −9.8 dBm. A divider that miscounts low there reads "too slow" and drives the
loop further up: it would stay at the rail. At the lower rail a miscount pushes the right way.

### P4. `SYN` to the monitor jack (W 02)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `SYN` | R503 270R | — | 0 V | DC | none applies |
| `SYN_J` (J5.1) | — | none | 0 V through R503 and the network | DC coupled to the jack | — |

Level (S): −1.0 dBm into a 50 Ω instrument (typ). The interface says "about 0 dBm": agrees. Plugging 50 Ω into J5 lowers
every other level by 0.5 dB (S).

### P5. `SYN` through the first splitter and the pad to the attenuator (W 02, W 04)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `SYN` | R411 16R5 | — | 0 V | DC | — |
| `STAR_41` | R412 16R5 (to TX), R413 16R5 (to LO, P18) | none | 0 V | DC | a three-way 6 dB star |
| `TX_A` | R1102 52R3 | R1101 115R to GND | 0 V through R1101 | DC | 8.0 dB pad (S: 8.00 dB, 49.6 Ω) |
| `TX_B` (U11.5 RF1) | — | R1103 115R to GND | 0 V through R1103. Required: "RF pins 5 and 14 must be at 0 VDC. The RF pins do not require DC blocking capacitors … if the 0 VDC requirement is met" (R: pe43711 p28 note 2) | DC coupled, no capacitor | pe43711 p28: RF1 is the RF input; no part required. **Agrees** |

Level at U11.5 (S): +1.7 dBm typ (−4.7 to +4.1 over the cases in `work/levels.txt`); allowed +23 dBm CW (R: pe43711 p3).

## 1.2 The transmitter

### P6. Attenuator to power amplifier (W 04, W 05)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `TX_C` (U11.14 RF2) | C1201 10p RF | none | nothing outside drives it: the attenuator's own 0 V (required 0 VDC, pe43711 p28 note 2) | AC: 2.8 Ω | — |
| `PA_IN` (U12.3 RFIN) | — | none | the amplifier's own; the sheet does not give it | — | qpa9501 p4 (evaluation board): C1 10 pF in series with RF_IN, nothing else. **Agrees** in topology, order and value |

Level at U12.3 (S, E): U11.5 level − 2.4 dB insertion loss (typ at 4 to 6 GHz, max 2.8; R: pe43711 p4) − setting. At
0 dB: −0.7 dBm typ, +1.7 dBm with the buffer saturated. **Absolute maximum +5 dBm CW** (R: qpa9501 p2): not reached
at any setting, with 3.3 dB to spare in the worst case computed. At the 4 dB the interface names as least: −4.7 dBm.

### P7. Power amplifier through the low-pass filter to the switch's common port (W 05, W 06)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `PA_OUT` (U12.13 RFOUT) | C1209 10p RF | none | the amplifier's own; the sheet does not say whether the output carries DC | AC: 2.8 Ω (0.01 dB) | qpa9501 p4: RF_OUT goes straight to the 50 Ω line, no capacitor. **Differs**: one capacitor more. Nothing follows; it serves the next row |
| `PA_F` (FL2.1 IN) | FL2 (through) | none | none applied | — | lfcn6000 p1 note 1: "where DC isolation to ground is required, coupling capacitors are recommended to avoid DC leakage" (this filter leaks DC to ground). C1209 is that capacitor. **Agrees** |
| `TX_SW` (FL2.3 OUT, U13.22 RFC) | — | R1301 10k to GND | 0 V through R1301 (and the filter's leakage). Required: "RF pins 5, 8, 11, 14 and 22 must be at 0 VDC" (R: pe42442 p3 note 1) | DC coupled to the switch | pe42442 p3 note 1: no capacitor needed at 0 VDC. **Agrees** |

Level (S, E): gain 32 dB typ at 5.8 GHz (29.5 to 36; R: qpa9501 p2); at 4 dB of attenuation +27.3 dBm at U12.13,
−0.7 dB in FL2 (R: lfcn6000 p1, 0.57 dB at 5 GHz, 0.75 at 6), −1.9 dB in the switch at 6 GHz (R: pe42442 p2):
**+24.7 dBm, 0.3 W, at a transmit jack** against the interface's "250 mW" (+24.0). FL2 passes 9 W (p1); the switch
33 dBm CW (pe42442 p3).

### P8, P9. The two antenna throws (W 06)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `TX_H` (U13.14 RF1) / `TX_V` (U13.11 RF2) | C1303 / C1304 10p RF | none | the switch's own 0 V; only the capacitor is on the node | AC: 2.8 Ω | pe42442 p3 note 1: capacitor not required; present. **Agrees** |
| `ANT_H` (J1.1) / `ANT_V` (J2.1) | — | none | **nothing**: the centre pin of each transmit jack has no DC path on the board (only C1303 / C1304 and the jack are on the net). What is plugged in sets it | — | no sheet applies. No protection part and no bleed resistor (the receive jacks have both, P14). The switch stands 4 kV HBM on its RF pins (pe42442 p1), behind a 10 pF capacitor whose rating is not in the folder |

Which throw answers which code: P34 below.

### P10. The fourth throw (W 06)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `TX_NC` (U13.8 RF3) | — | R1302 49R9 to GND | 0 V through R1302 | DC coupled | pe42442 p3 note 1. **Agrees.** R1302 is an 0402 (P: BOM): see the list of differences, D6 |

### P11. The load throw with its calibration tap (W 06, W 07)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `TX_LOAD` (U13.5 RF4) | R1403 1k | R1401 100R, R1402 100R to GND (0805 each, P) | 0 V through the load | DC coupled | pe42442 p3 note 1. **Agrees** |
| `CAL_A` | C1401 10p RF | none | 0 V through R1403 | AC: 2.8 Ω | — |
| `CAL_B` (U14.5 IN) | — | none | the switch's own (a GaAs switch: its RF ports sit near the control voltage); "RF port. Must be DC blocked" (R: sky13351 p2 table 1) | — | sky13351 p6 fig. 10: C5 100 pF in series with INPUT. **Agrees** in topology; 10 pF for 100 pF (2.8 Ω for 0.3 Ω: nothing) |

Level (S): the tap takes 26.6 dB off the power in the load.

### P12, P13. The chopper's two outputs (W 07, W 08)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `CAL_C` (U14.1 OUT1) | C1403 10p RF | none | the switch's own; "Must be DC blocked" (sky13351 p2) | AC: 2.8 Ω | sky13351 p6 fig. 10: C1 100 pF. **Agrees** (10 pF) |
| `CAL_D` | R1411 16R5 | none | 0 V through the star and R1421, R1422 | DC | — |
| `STAR_141` | R1412 16R5 / R1413 16R5 | none | 0 V | DC | three-way star |
| `CAL_1` / `CAL_2` | R1431 1k / R1432 1k | R1421 / R1422 49R9 to GND | 0 V | DC | — |
| `ANT_R1` (J3.1, FL20.1) / `ANT_R2` (J4.1, FL30.1) | — | D20 / D30 ESD103-B1 to GND | 0 V: the return is R1431 + R1421 = 1.05 kΩ | DC coupled into the receive jack's node | joins P14 |
| `CAL_P` (U14.3 OUT2) | C1402 10p RF | none | the switch's own | AC | sky13351 p6 fig. 10: C3 100 pF. **Agrees** (10 pF) |
| `CAL_Q` | — | R1404 49R9 to GND | 0 V | — | the dump for the "off" state |

Level (S): from the power in the dummy load to the receive filter's input: −65.7 dB with 50 Ω on the receive jack,
−59.9 dB with the jack open (ideal resistors; a 1 kΩ 0402 has some 0.05 pF across it, which at 5.8 GHz would raise the
coupling by several dB: E). With 8 dB in the attenuator the load takes +20.7 dBm = 0.12 W (S; the interface says 0.11 W)
and about −45 dBm reaches each receiver while the chopper is on.

## 1.3 The receivers

### P14 (receiver 1), P16 (receiver 2). Jack through the filter to the amplifier (W 08, W 10)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `ANT_R1` / `ANT_R2` (J3.1 / J4.1) | FL20 / FL30 (through) | D20 / D30 ESD103-B1 to GND; R1431 / R1432 1k towards `CAL_1` / `CAL_2` | 0 V through 1.05 kΩ (P12) | DC coupled to the filter's input | dea2263 p5: 50 Ω line. The diode's data sheet is **not in the folder** (other makers' ESD parts are): its capacitance, working voltage and pinning cannot be checked here |
| `RX1_F` / `RX2_F` (FL20.3 / FL30.3 OUT) | C2102 / C3102 10p RF | none | none applied | AC: 2.8 Ω | — |
| `LNA21_I` / `LNA31_I` (U21.2 / U31.2 RFIN) | — | C2101 / C3101 0p2 RF to GND | the amplifier's own; "A DC Block is required" (qpl9503 p5): C2102 | — | qpl9503 p3: C8 0.2 pF on the pin, C1 10 pF series. Same values and order (P: 0.8 mm and 1.6 mm from the pin). **Agrees** |

### P15 (receiver 1), P17 (receiver 2). Amplifier through the balun to the demodulator's RF input (W 09)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `LNA21_O` / `LNA31_O` (U21.7 / U31.7 RFOUT) | C2106 / C3106 5p6 RF | L2101 / L3101 18n to 5V_RX | 5.0 V through the choke | choke 639 Ω; C 5.0 Ω | qpl9503 p3: L1 18 nH, C2 5.6 pF, C9 0.4 pF. Cold end: C2104 100p at 1.0 mm, C2105 1u at 1.6 mm (P). **Agrees** |
| `RX1_A` / `RX2_A` (T20.1 / T30.1 UNBAL) | T20 / T30 (through) | C2107 / C3107 0p4 RF to GND | none applied; the balun's DC behaviour is not in its sheet (R: hhm1907 p2, p3: silent) | — | qpl9503 p3: C9. **Agrees** |
| `RX1_BP`, `RX1_BN` / `RX2_BP`, `RX2_BN` (T.2 BAL1, T.3 BAL2) | C2201, C2202 / C3201, C3202 1p5 RF | none | none applied | AC: **18.8 Ω each leg** at 5.65 GHz | adl5380 p22 fig. 77 and p23 fig. 81: balun, then 100 pF in each leg. Topology and order agree; **differs in value: 1.5 pF for 100 pF** |
| `RX1_P` → U22.22 RFIP, `RX1_N` → U22.21 RFIN (/ U32) | — | none | the demodulator's own input bias; "both the LO and RF ports should be ac-coupled" (R: adl5380 p23) | — | as above. Balun: TDK HHM1907B1, 50 Ω : 50 Ω, 4900 to 5950 MHz, ≤ 0.8 dB (R: hhm1907 p3), where the sheet names Johanson 5400BL15B050 (p23): another maker's part of the same kind |

What the 1.5 pF does (S, E): with the RF port as the sheet draws it at 5.8 GHz (about 90 Ω in parallel with nearly no
capacitance, R: adl5380 p23 fig. 78, read from the plot), two 1.5 pF capacitors give 8.5 dB return loss and 0.66 dB
mismatch loss; two 10 pF or 100 pF would give 10.9 dB and 0.37 dB. **About 0.3 dB of gain lost, if the port is as
drawn.** A series capacitor helps only into an inductive load, which fig. 78 does not show; whether the balun or the
copper between ask for it cannot be told from the netlist.

### P18 (receiver 1), P19 (receiver 2). The oscillator's signal to the demodulators (W 02, W 11)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `SYN` | R411 16R5 | — | 0 V | DC | — |
| `STAR_41` | R413 16R5 | — | 0 V | DC | first three-way star (the other arm is the transmitter, P5) |
| `LO` | R421 16R5 | none | 0 V | DC | — |
| `STAR_42` | R422 16R5 / R423 16R5 | none | 0 V | DC | second three-way star |
| `LO_1` / `LO_2` (T21.1 / T31.1 UNBAL) | T21 / T31 (through) | none | 0 V through the resistors to R1101 | DC coupled into the balun | hhm1907 p2: unbalanced port, 50 Ω |
| `LO1_BP` (T21.2 BAL1), `LO1_BN` (T21.3 BAL2) / `LO2_BP`, `LO2_BN` | C2203, C2204 / C3203, C3204 10p RF | none | none applied | AC: 2.8 Ω each leg | adl5380 p22 fig. 77, p23 fig. 80: balun, then 100 pF in each leg. **Agrees** in topology and order; 10 pF for 100 pF: nothing |
| `LO1_P` → U22.10 **LOIN**, `LO1_N` → U22.9 **LOIP** (/ U32.10, U32.9) | — | none | the demodulator's own; "Pins must be ac-coupled" (R: adl5380 p6) | — | The nets' names and the pins' names are crossed (the net called P ends on LOIN). Electrically it is a balun leg to each pin either way; it is the same in both receivers (S: `same.txt`), so both turn I and Q by the same half turn: nothing follows |

No divider stands in this path: two resistive stars and one balun per receiver.
Level (S): at each balun's input 13.2 dB under the power available from FL1: +3.7 dBm typ (−2.7 to +6.1 over the
cases), less up to 0.8 dB in the balun. **Required: −6 to +6 dBm, 0 dBm nominal** (R: adl5380 p3, p23); absolute
maximum 13 dBm (p5). Inside in every case computed.

## 1.4 The baseband

### P20 to P23. Each demodulator output to its amplifier (W 12, W 14)

Four amplifiers, each with two legs: I1 → U23, Q1 → U24, I2 → U33, Q2 → U34. Row references: I1 / Q1 / I2 / Q2.

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `I1_HI` (U22.3 IHI) / `Q1_HI` (U22.16 QHI) / `I2_HI` (U32.3) / `Q2_HI` (U32.16) | C2301 / C2401 / C3301 / C3401 10n C0G | none | the demodulator's output common mode with ADJ open: VS − 1.2 V = 3.8 V by adl5380 p3, 3.2 V by its p21 table 4 (**the sheet gives both**) | AC: corner 90.9 kHz with 150 Ω + the output's 25 Ω per pin (adl5380 p6); 318 Ω at 50 kHz | ths4541 p40 fig. 73 ("down-converting mixer delivering an AC-coupled differential signal"): blocking capacitor, then Rg, into the summing node. **Agrees** in topology and order |
| `A23_C1` / `A24_C1` / `A33_C1` / `A34_C1` | R2301 / R2401 / R3301 / R3401 150R | none | 2.5 V, through the 150 Ω from the next row | DC | fig. 73: Rg |
| `A23_IP` (U23.2 IN+) / `A24_IP` / `A33_IP` / `A34_IP` | to `A23_FN` (U23.1 FB−): R2311 5k1 ‖ C2311 5p6 RF / R2411 ‖ C2411 / R3311 ‖ C3311 / R3411 ‖ C3411; to `A23_IN`: C2324 / C2424 / C3324 / C3424 10p RF | none | 2.5 V: the output common mode (Vocm open, "defaults midsupply", ths4541 p5, p35) reaches the input through the 5.1 kΩ; "that DC bias also sets the input pins common-mode" (p40). Allowed 0 to 3.7 V (p6) | — | ths4541 p35: "connect external resistors from the FB– pin to the IN+ pins, and the FB+ pin to the IN– pins". FB− (pin 1) to IN+ (pin 2): **agrees**. The 5.6 pF across each feedback resistor and the 10 pF across the inputs are the compensation of p46 fig. 78 in form |
| `I1_LO` (U22.4 ILO) / `Q1_LO` (U22.15) / `I2_LO` (U32.4) / `Q2_LO` (U32.15) | C2302 / C2402 / C3302 / C3402 10n C0G | none | as the HI leg | AC, as above | as above |
| `A23_C2` / … | R2302 / R2402 / R3302 / R3402 150R | none | 2.5 V | DC | — |
| `A23_IN` (U23.3 IN−) / … | to `A23_FP` (U23.4 FB+): R2312 5k1 ‖ C2312 5p6 RF / R2412 ‖ C2412 / R3312 ‖ C3312 / R3412 ‖ C3412 | none | 2.5 V | — | FB+ (pin 4) to IN− (pin 3): **agrees** |

Gain 5100 / (150 + 25) = 29.1 = 29.3 dB; one low-pass pole at 5.57 MHz (S). The load each demodulator output pair sees
is 300 Ω differential: the sheet allows "as low as 200 Ω (with some degradation in gain)" (R: adl5380 p24).

### P24 to P27. Each amplifier output to the header (W 13)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `A23_OP` (U23.10 OUT+) / `A24_OP` / `A33_OP` / `A34_OP` | R2331 / R2431 / R3331 / R3431 49R9 | none | 2.5 V: Vocm default, set inside by two 100 kΩ (ths4541 p35) | DC | ths4541 p32 fig. 71: a resistor in series with each output before a capacitive load. **Agrees** |
| `A23_HP` / `A24_HP` / `A33_HP` / `A34_HP` | C2331 / C2431 / C3331 / C3431 3n3 C0G | none | 2.5 V | AC: corner 82.3 kHz into 536 Ω (and a high-impedance receiver) | no sheet shows an output high-pass: silent |
| `I1P` (J20.1, J7.1) / `Q1P` (J20.5, J8.1) / `I2P` (J20.9, J9.1) / `Q2P` (J20.13, J10.1) | — | R2341 / R2441 / R3341 / R3441 536R to GND | 0 V through 536 Ω | — | interface: "50 ohm behind a 3.3 nF capacitor with 536 ohm to ground … the middle is at 0 V". **Agrees** |
| `A23_ON` (U23.11 OUT−) / … | R2332 / R2432 / R3332 / R3432 49R9 | none | 2.5 V | DC | as above |
| `A23_HN` / … | C2332 / C2432 / C3332 / C3432 3n3 C0G | none | 2.5 V | AC, 82.3 kHz | — |
| `I1N` (J20.2) / `Q1N` (J20.6) / `I2N` (J20.10) / `Q2N` (J20.14) | — | R2342 / R2442 / R3342 / R3442 536R to GND | 0 V | — | the N legs have no jack; the P legs have one each (J7 to J10) |
| `A23_CM` (U23.9 Vocm) / `A24_CM` / `A33_CM` / `A34_CM` | — | C2321 / C2421 / C3321 / C3421 100n to GND | 2.5 V from the chip | — | ths4541 p36: "simply letting the Vocm control pin float is usually preferred … place a 0.1-µF decoupling capacitor on the Vocm pin". **Agrees** |

Sign: a rise on IHI goes through the IN+ summing node to a fall on OUT− and a rise on OUT+, so IxP follows IHI (E, from
the inverting-summing-node description on ths4541 p35). All four channels are wired alike (S).

## 1.5 The clock

### P28. Oscillator to the synthesizer's reference input (W 15)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `XO` (Y1.3 OUT) | R101 33R | none | the oscillator's CMOS output: mean about 1.6 V | DC | see section 1.9 (P29) for the oscillator |
| `XO_R` (also U6.5 D, U7.2 A) | R102 150R | none (450 Ω to ground through R102 + R103) | mean about 1.5 V | DC; swing 2.8 to 3.1 Vpp for a source of 50 to 0 Ω (S) | — |
| `REF_D` | C102 100n | R103 300R to GND | mean about 1.0 V | AC: 0.03 Ω at 50 MHz | lmx2491 p27 fig. 14: 18 Ω, 68 Ω to ground, 18 Ω, then a capacitor to OSCin. Here a divider by 1.5 and the capacitor. Order agrees (resistors, capacitor on the pin). **Agrees** in kind |
| `OSCIN` (U1.9 OSCin) | — | none | the chip's own | — | level 1.9 to 2.05 Vpp (S). **Required 0.5 Vpp to VCC − 0.5 = 2.8 Vpp** (R: lmx2491 p5). Inside. The sheet's note 1 (p5) recommends a slew of 3 V/ns or more for best phase noise: not shown either way |
| `OSCIN_N` (U1.10 GND/OSCin*) | C103 100n | none | chip's own | AC | lmx2491 p9 §7.3.1: "better performance is attained by connecting the GND/OSCin* terminal through a series resistance and capacitance to ground to match the OSCin terminal impedance". **Agrees** (fig. 14 simply grounds it) |
| `REF_N` | — | R104 100R to GND | 0 V | — | OSCin sees 300 ‖ (150 + 33 + source) ≈ 115 Ω (E); OSCin* sees 100 Ω |

The branches to the LVDS driver and to the clock jack (P29, P30) are in section 1.9.

## 1.6 The loop

### P31. Charge pump through the loop filter and the op amp to the tuning pin (W 16)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `CP` (U1.24 CPout) | R301 49R9 | C301 100p to GND | = `LF_REF`, held by the op amp: Vcp / 2 ≈ 2.4 to 2.5 V | DC | lmx2491 p27 fig. 14 shows a passive filter only; p10 §7.3.7: "The loop filter is external … application specific". **The sheet is silent on an active filter.** The charge pump is specified at VCPout = Vcp / 2 (p5): met |
| `LF_IN` (U3.2 −IN) | feedback to `LF_OUT`: C303 82p, and R302 620R + C302 4n7 C0G in series (through `LF_Z`) | none | as `LF_REF` | — | an inverting integrator with a lead: zero 54.6 kHz, pole 3.1 MHz (S) |
| `LF_REF` (U3.3 +IN) | — | R304 10k to 5V_CP, R305 10k to GND, C305 1u to GND | 5V_CP / 2. 5V_CP is 5V_RX less 10 Ω × (up to 19 mA at the highest charge-pump setting, lmx2491 p5): 4.8 to 5.0 V, so 2.4 to 2.5 V | — | **Required: common mode (V−) + 2 V to (V+) − 2 V = 2.0 to 7.1 V** (R: opa1611 p5). Inside by 0.4 to 0.5 V |
| `LF_OUT` (U3.6 OUT) | R303 100R; R5311 100k to the monitor (P47) | none | the tuning voltage: 2.6 V for 5650 MHz and 5.3 V for 5925 MHz at 25 °C; 2.2 V to 5.9 V over −40 to +85 °C (R: hmc431 p2, the two "Frequency vs. Tuning Voltage" plots, read by eye, ±0.3 V). The op amp reaches 0.6 to 8.5 V into 2 kΩ on its 9.1 V (R: opa1611 p6) | DC | — |
| `VTUNE` (U2.22) | — | C304 330p to GND | as `LF_OUT` (leakage 10 µA × 100 Ω = 1 mV; hmc431 p1) | DC; pole 4.8 MHz | hmc431 p4: "Control Voltage Input. Modulation port bandwidth dependent on drive source impedance". Range 0 to 10 V, absolute 0 to +11 V (p1, p3). **Agrees**: the resistor comes from the op amp, the capacitor is on the pin |

The loop's sign: more voltage is more frequency (hmc431 p2); the op amp inverts; so the charge pump must sink when the
reference leads: CPPOL = 1 (R: lmx2491 p19), as the interface says. At reset CPG = 0 (charge pump off, p19): until the
registers are written the integrator runs to a rail on the op amp's bias current (up to 250 nA into 4.8 nF: tens of
volts a second, E; which rail depends on the sign of that current, which the sheet gives as ±) and the VCO stands
outside the band, near 5.3 GHz at 0.6 V or 6.2 GHz at 8.5 V (hmc431 p2 plot). The amplifier is off and the attenuator
at 31.75 dB then. Whether the loop comes back from the upper rail is the question under P3.
With the loop at a rail the op amp's two inputs are no longer equal: the charge pump pulls −IN to one of its rails and
the back-to-back diodes between the inputs (R: opa1611 p14 fig. 31, "input signal current must be limited to 10 mA or
less"; p4: ±10 mA) carry its current, 3.1 mA at most: within the rating (E).
Loop check (S: `work/sums.txt`; the op amp taken as ideal): the VCO's slope is 130 MHz/V at 2.6 V and 85 MHz/V at 5.3 V
(R: hmc431 p2, "Sensitivity vs. Tuning Voltage"); with 3.1 mA and N = 58 the crossover is 670 kHz at the bottom of the
sweep and 440 kHz at the top, with 64° to 69° of phase margin; at 1.6 mA, 350 and 230 kHz. Not a design review, only a
check that the parts make a loop.
One supply without the other (the interface asks no order): V6 without V12 leaves −IN and +IN at 2.4 V on an op amp
with no supply, 0.4 mA through R304 ‖ R305 into its protection, within 10 mA (opa1611 p4). V12 without V6 leaves both
inputs at 0 V = V−, 2 V under the common-mode range: where the output then stands the sheet does not say; the VCO has
no supply and its tuning pin allows 0 to 11 V (hmc431 p3, no condition on Vcc given).

## 1.7 The control lines, header to chip (W 17, W 07)

All nine are built alike (S: `same.txt`): header pin, 330 Ω in series, then a node with 10 kΩ to ground and the chip's
pin(s). DC at rest and with the header unplugged: 0 V through the 10 kΩ. Driven from 3.3 V: 3.19 V at the pin.

| path | header pin | series | node, shunt | chip pin(s) | what the pin wants (R) | agrees? |
|---|---|---|---|---|---|---|
| P32 | J20.21 SCK | R2011 330R | `SCK_R`, R2012 10k | U1.14 CLK and U11.17 CLK | lmx2491 p5: high ≥ 1.4 V, low ≤ 0.6 V, never over VCC + 0.3 V (p4). pe43711 p3: high 1.17 to 3.6 V, low ≤ 0.6 V; ≤ 10 MHz (p10) | **Agrees** |
| P33 | J20.22 MOSI | R2021 330R | `MOSI_R`, R2022 10k | U1.15 DATA and U11.18 SI | as above | **Agrees** |
| P34a | J20.24 PLL_LE | R2031 330R | `PLL_LE_R`, R2032 10k | U1.16 LE | lmx2491 p5 | **Agrees** |
| P34b | J20.25 ATT_LE | R2041 330R | `ATT_LE_R`, R2042 10k | U11.16 LE | pe43711 p8, p9 table 6: shift while LE is low, latch on its rising edge | **Agrees** |
| P35 | J20.26 RAMP_TRIG | R2051 330R | `RAMP_TRIG_R`, R2052 10k | U1.20 TRIG1 | lmx2491 p22 table 14: the pin wakes tri-stated; as an input, p5 levels | **Agrees** |
| P36 | J20.29 PA_EN | R2061 330R | `PA_EN_R`, R2062 10k | U12.5 PA_EN | qpa9501 p2: high 1.8 V to VCC1 (3.0 typ), low 0 to 0.45 V, 100 µA; p3: low = disabled | **Agrees**: low at rest, 3.16 V when driven (100 µA more through 330 Ω, E) |
| P37 | J20.30 CAL_CHOP | R2071 330R | `CAL_CHOP_R`, R2072 10k | U15.1 (1A) | inverter input | see below |
| P38 | J20.31 TX_SEL0 | R2081 330R | `TX_SEL0_R`, R2082 10k | U13.17 V1 | pe42442 p3: high 1.17 to 3.6 V, low ≤ 0.6 V | **Agrees** |
| P39 | J20.32 TX_SEL1 | R2091 330R | `TX_SEL1_R`, R2092 10k | U13.18 V2 | as above | **Agrees** |

**The transmit switch's code** (W 06; R: pe42442 p4 table 5A, two-pin control, pin 19 V3 grounded as its note 1 asks):

| TX_SEL1 (V2) | TX_SEL0 (V1) | throw by the sheet | where that pin goes (W 06) | interface says |
|---|---|---|---|---|
| 0 | 0 | RF4 (pin 5) | `TX_LOAD`: dummy load and calibration tap | "00: the dummy load and the calibration path" ✓ |
| 0 | 1 | RF1 (pin 14) | C1303 → J1, which stands 10.85 mm from the west on the north edge (P) | "01: H antenna", H at 10.85 ✓ |
| 1 | 0 | RF2 (pin 11) | C1304 → J2, at 28.85 mm (P) | "10: V antenna", V at 28.85 ✓ |
| 1 | 1 | RF3 (pin 8) | R1302 49R9 | "11: a spare throw, 50 ohm" ✓ |

**The chopper** (W 07): `CAL_CHOP_R` → U15.1 (1A); U15.6 (1Y) → `CHOP_N` → U14.6 VCTL1 and U15.3 (2A), C1405 100p to GND;
U15.4 (2Y) → `CHOP` → U14.4 VCTL2, C1404 100p to GND. With CAL_CHOP low (rest, unplugged): VCTL1 high, VCTL2 low,
which by sky13351 p5 table 5 is INPUT to OUTPUT2 = insertion loss, INPUT to OUTPUT1 = isolation: the signal goes to the
dump R1404 and the receivers are isolated. "low, which is off": **agrees**. High: INPUT to OUTPUT1, to the receivers.
The two control pins are always complementary (the table calls any other state undefined). Control levels 0 to 0.2 V and
1.8 to 5 V (p2 table 3): a 3.3 V gate gives them. Bypass capacitors: 33 pF in the sheet (p6 fig. 10), 100 pF here:
nothing follows at 500 kHz (3.2 kΩ).

## 1.8 The status lines, chip to header (W 18)

| path | chip pin | series | header pin | DC | what the sheet says (R) | agrees? |
|---|---|---|---|---|---|---|
| P41 | U1.17 MUXout | R2111 100R | J20.23 MISO | floats until programmed | lmx2491 p22 table 14: the four multiplexed pins are "TRISTATE (default)"; as push-pull outputs 0.8 × VCC high, 0.2 × VCC low (p5) | **Agrees** with the interface ("They float until the synthesizer has been programmed … give the FPGA's three inputs pull-downs"). There is no pull-down or pull-up on the head: an open-drain setting (table 14, value 1 or 5) would give no high level |
| P42 | U1.12 MOD | R2121 100R | J20.27 RAMP_FLAG | floats until programmed | as above | as above |
| P43 | U1.21 TRIG2 | R2131 100R | J20.28 LOCK | floats until programmed | as above | as above |

**P40.** `PLL_CE` (U1.13 CE): R112 10k to 3V3_PLL, nothing else (W 18). High. The sheet's reset state ignores CE all the same
(R: lmx2491 p18 table 10: POWERDOWN = 0, "Power Down, ignore CE"), as the interface says.

## 1.9 The clock's other branches

From the second pass (`work/fork_power.md`, a fork of this session given the power, clock-distribution, logic and
housekeeping parts). Its marks are in square brackets: [S] a script (the walker, W 31 to W 36, or `work/fork_calc.py`),
[R] read in the data sheet named, [E] an estimate. Its data sheets: `ot2el_50m_C5203552.pdf` (YXC YSO110TR family
sheet, no text layer, read as pictures), `sn65lvds1_C465731`, `ti/sn74lvc1g17.pdf`, `ti/sn74lvc2g04.pdf`.

### P29a. Oscillator output to the LVDS driver's and the buffer's inputs (W 31, W 15)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees in topology and order |
|---|---|---|---|---|---|
| XO (Y1.3 OUT) | R101 33R to XO_R [S] | none [S] | A CMOS square wave from Y1, fed from 3V3_PLL. The sheet gives VOH 90 % of VDD minimum (2.97 V) and VOL 10 % maximum **for a 15 pF load** (ot2el p1, "Output Load 15 pF") [R]. Mean about 1.5 V | DC | Test circuit, ot2el p4: OUT to 15 pF and nothing else [R]. Here the first part from the pin is a series 33R, and behind it a resistive path of 450 ohm to ground (next row) plus two gate inputs. **Differs: a resistive load is not in the sheet**, which gives no output current, so VOH under this load cannot be told. |
| XO_R | R102 150R to REF_D; behind it R103 300R to GND and C102 100n to U1.9 (P28) [S] | none on this node; pins U6.5 D and U7.2 A [S] | High level = VOH x 450/483: 2.77 V with VOH at its 2.97 V minimum, 3.07 V with VOH = 3.3 V; low about 0 [S calc]. From Y1 through R101 | DC. The path to ground is 33 + 150 + 300 = 483 ohm: 6.1 to 6.8 mA while the output is high, 3.1 to 3.4 mA mean [S calc]. Capacitive load: U6 3 pF (sn65lvds1 p5, Ci), U7 4.5 pF (sn74lvc1g17 p6, CI) [R], plus copper [E a few pF] | SN65LVDS1: D is an "LVTTL input", VIH 2 V minimum, VIL 0.8 V maximum (p4, 7.3) [R]: 2.77 V agrees. SN74LVC1G17-Q1: VT+ at most 2.04 V and VT- at least 0.77 V at VCC 3 V (p6, 5.5) [R]: agrees. Neither sheet draws a source for its input; nothing to compare in order. |

### P29b. LVDS driver to the header (W 31, W 15)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CLKP (U6.4 Y to J20.17) | none: pin to pin [S] | none [S] | Common mode 1.125 to 1.375 V, from the driver's own loop, **given with 100 ohm between the legs** (sn65lvds1 p5, 7.5, VOC(SS)) [R] | DC. No part of any kind on the pair on this board | Figure 18, p19 (point to point) and 10.2.1.2.7, p22: one 100 ohm resistor across the pair, "as close as possible to the receiver" [R]. Here the resistor is not on the head; the interface document puts it at the digitizer. **Agrees if the digitizer has it.** With nothing plugged in the pair is unterminated: the sheet gives a supply current for "no load" (p5: 2 mA typical, 4 maximum) and says the output stage is a pair of 3.5 mA current sources (p15, 9.3.1.5) [R], but gives no output voltage for that state. It is not a forbidden state; how large the 50 MHz swing on pins 17 and 18 then is, the sheet does not say. |
| CLKN (U6.3 Z to J20.18) | none [S] | none [S] | as CLKP | DC | as CLKP. Y is the non-inverting output (p3, pin table) [R] and goes to CLKP: polarity agrees with the interface document's pin 17 and 18. |

### P30. Buffer to the clock jack (W 31, W 15)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CLK_Y (U7.4 Y) | R701 39R to CLK_J [S] | none [S] | Square wave 0 to 3.3 V from U7 (VCC = 3V3_D); mean 1.65 V | DC | Figure 8-1, p10: a bare buffer; the text asks only that load current stay under IO max (p10) [R]. A series resistor at the output is not drawn and not forbidden. |
| CLK_J (J6.1) | none | none; J6.2 on GND [S] | Open jack: the same 0 to 3.3 V. Into 50 ohm at the far end of a cable: 1.4 to 1.85 V peak to peak, and U7 gives **28 to 37 mA** while high (driver taken as 29 to 0 ohm) [S calc] | DC, no blocking capacitor: an instrument with a 50 ohm input sees 0.7 to 0.9 V of DC | SN74LVC1G17-Q1 recommended operating conditions, p5: IOH at most -24 mA at VCC 3 V; absolute maximum +-50 mA continuous (p4, 5.1) [R]. **Differs when the jack is loaded with 50 ohm: over the recommended current, under the absolute maximum.** Into a high-impedance input (what the interface document names) it agrees. |

## 1.10 The I2C lines

### P44, P45. SDA and SCL (W 32, W 19)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| SDA (J20.33, U51.3, U52.1, U53.9) | none: the header pin is on the node itself [S] | R5101 4k7 to 3V3_D [S] | 3.3 V at rest through R5101; 0.70 mA when a chip pulls low [S calc] | DC. Rise time 0.85 x 4.7 k x C: 400 ns at 100 pF, 800 ns at 200 pF [S calc] | TMP1075 Figure 10-1 and 10.2.1, p26: pull-ups of 5 k, at most 3 mA [R]: agrees. 24AA025E48 2.1, p6: "typical 10 k for 100 kHz, 2 k for 400 kHz" [R]; its table p4 row 4 allows 300 ns of rise time at 400 kHz and 1000 ns at 100 kHz [R]. ADS1115 10.1.1 and Figure 39, p31: pull-ups on both lines, "1 k to 10 k (typ)" [R]. **Agrees in topology. At 400 kHz the bus must stay under about 75 pF; with a bench cable use 100 kHz.** |
| SCL (J20.34, U51.1, U52.2, U53.10) | none [S] | R5102 4k7 to 3V3_D [S] | as SDA | as SDA | as SDA |

Addresses, from each chip's table and the netlist's strapping:

| chip | strapping in the netlist [S ports.txt] | data sheet | address | interface document says |
|---|---|---|---|---|
| U52 TMP1075 | A2 (pin 5), A1 (6), A0 (7) all on GND | Table 9-2, p15: 0 0 0 gives 1001000 [R] | 0x48 | 0x48: agrees |
| U53 ADS1115 | ADDR (pin 1) on 3V3_D | Table 4, p23: VDD gives 1001001 [R] | 0x49 | 0x49: agrees |
| U51 24AA025E48 | A1 (pin 4), A0 (pin 5) on GND; the 6-lead SOT-23 has no A2 | p8, control byte 1010 A2 A1 A0; 2.3, p6: in the 6-lead SOT-23 "pin A2 is not connected and its corresponding bit in the slave address should always be set to 0" [R] | 0x50 | 0x50: agrees. **"256 bytes for calibration" differs: 128.** The array is two blocks of 128 bytes (p1), and "the upper half of the array (80h-FFh) is permanently write-protected" (p9; also 9.0, p14) [R]. |

## 1.11 The slow converter's inputs

### P46 to P49. The four inputs: detector, tuning voltage, V6, 9 V (W 33, W 20)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| PA_DET (U53.4 AIN0; also U12.10 DET) | none: the detector pin is on the node [S] | R1204 27k4 to GND, C1208 220p to GND [S] | What U12's DET pin gives into 27k4: 0.25 to about 1 V (qpa9501 p2, p5 plot; below). The ADC allows GND to VDD = 3.3 V (ads1115 p6, 7.3) [R] | DC. 27k4 with 220p alone is 26 kHz; the true corner is higher by the detector's own output resistance in parallel | ADS1115 9.3.2, p16: the input looks like 3 to 10 Mohm common mode and 0.7 to 22 Mohm differential, by range (p7) [R]. Against 27k4 or less: an error under 1 %. Agrees. |
| MON_TUNE (U53.5 AIN1) | R5311 100k to LF_OUT (U3.6) [S] | R5312 49k9 to GND, C5311 100n to GND [S] | 0.3329 x LF_OUT [S calc]: 1.83 V at 5.5 V, **3.02 V if the op amp is at its 9 V rail** | DC. Low-pass 48 Hz (33.3 k with 100n) [S calc] | ADS1115 p15, equation 3: keep the pin between GND - 0.3 V and VDD + 0.3 V [R]: 3.02 V under 3.3 V, agrees. 9.3.2, p16: "for sources with high output impedance, buffering may be necessary" [R]: the 33.3 k source against 4.3 Mohm (range +-4.096 V) reads **0.8 % low**, against 2.7 Mohm (+-2.048 V) 1.2 % low [S calc]. A gain error to calibrate, not a fault. |
| MON_V6 (U53.6 AIN2) | R5321 100k to V6 (the walker lists it as a shunt to the rail V6) [S] | R5322 49k9 to GND, C5321 100n to GND [S] | 1.90 V at 5.7 V, 2.16 V at 6.5 V [S calc] | DC, 48 Hz | as MON_TUNE: agrees |
| MON_9V (U53.7 AIN3) | R5331 100k to 9V0 [S] | R5332 49k9 to GND, C5331 100n to GND [S] | 3.02 V at 9.07 V [S calc] | DC, 48 Hz | as MON_TUNE: agrees, **but only in the +-4.096 V or +-6.144 V range**: the default +-2.048 V (p28, Config register, PGA = 010) clips it. A rule for the firmware, as is the input selection: the default is AIN0 against AIN1 (p28, MUX = 000), not one input against ground. |

With V12 present and V6 absent (no order is asked of the two): 9V0 is up, 3V3_D is at 0 V, and AIN3 and AIN1 stand over VDD + 0.3 V.
The current into each pin's protection diode is then 9.07 V / 100 k = 91 uA at most [S calc], against the 10 mA continuous of the
absolute maximum table (ads1115 p6, "Input current, continuous, any pin except power supply pins") [R]; p15 names exactly this
remedy, series resistance. Within the rating. It feeds some 0.2 mA into the dead 3V3_D rail.

What the detector gives (this pass; R: qpa9501 p5, "Vdet vs. Output Power", read from the plot): 0.36 V with no signal,
0.68 V at +22 dBm, 0.97 V at +28 dBm, the same within the line's width at 5200, 5500 and 5855 MHz; p2 gives 0.25 to
0.40 V with no signal and 0.68 V at +22 dBm. R1204 27k4 and C1208 220p are the evaluation board's R4 and C2 (p4).
So U53.4 sees 1 V or little more: inside its range, and inside the converter's default ±2.048 V.

## 1.12 The supplies

### P50, P51. V6 to the two 5 V regulators and their rails (W 34, W 36, W 21)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| V6 (J20.37, 38, 39; U41.15, 16 IN and U41.13 EN; U42.15, 16 IN and U42.13 EN) | none: header pins, regulator inputs and enables are one node [S] | D1 SMAJ7.0A, cathode here, anode on GND; C4001 22u 16V, C4002 22u 16V, C4101 10u 16V (5.7 mm from U41), C4201 10u 16V (5.7 mm from U42) to GND; R5321 100k to MON_V6 [S; distances S dist] | 5.7 to 6.5 V from the header (interface document) | DC | tps7a47 Figure 24, p16: 10 uF from IN to GND, EN on IN; pin table p4: at least 1 uF, 10 uF recommended, "if enable is not required, tie EN to IN" [R]. Agrees in topology and order (capacitor at the pin, nothing in series). D1: stand-off 7.0 V, breakdown 7.78 to 8.60 V at 10 mA, at most 200 uA at 7 V, clamps at 12.0 V at 33.3 A; band is the cathode (smaj7a p1, p2 table) [R]: agrees with 6.5 V. |
| 5V_PA (U41.1 and .20 OUT, U41.3 SENSE; U12.9, .18, .19) | none between regulator and amplifier pins; R1201 27R to PA_V1 (U12.20) is in P57 [S] | C4102 22u 10V (5.7 mm), C4103 22u 10V (5.1 mm), C1204 10u 16V (14.9 mm), C1206 10u 16V (22.9 mm), C1203 100n; C1205 220p + R1202 2R and C1207 220p + R1203 2R (P57) [S] | **5.0 V**: 1.4 V + 3.2 V (pin 6 grounded through R4101 0R) + 0.4 V (pin 10 on GND), tps7a47 p13 equation 2 and Table 1; Table 2, p14, row "5" [R; S calc] | DC | Figure 24, p16: 47 uF at OUT, SENSE to the load; pin table p5: at least 10 uF, 47 uF "highly recommended" [R]. Here 64 uF nominal [S]; what is left of it at 5 V of bias is not in any sheet in the folder [E: more than 10 uF]. Agrees. |
| SET32_41 (U41.6 3P2V) | none | R4101 0R to GND [S] | 0 V | DC | p4: "do not connect any voltage other than GND to this pin" [R]: a 0R to GND agrees. |
| SET16_41 (U41.8 1P6V) | none | R4102 "0R DNP" to GND [S] | floating: R4102 is not fitted. It carries the attribute `dnp` on the board and is in neither the BOM nor the placement file [S: fork_fp.txt; grep of `order/*.csv`] | - | p4: "if not used, leave this pin floating" [R]: agrees. Fitted, it would ask for 6.6 V [S calc]. |
| NR_41 (U41.14) | none | C4104 1u to GND (4.2 mm) [S] | Equal to the output, 5 V, in ANY-OUT use (p7, VNR) [R] | - | p4: at least 10 nF, 1 uF recommended [R]: agrees. Start-up is then about 65 ms (Figure 21, p11, with 1 uF) [R]. The capacitor's voltage rating is not in the netlist or the BOM: cannot tell that it is over 5 V. |
| 5V_RX (U42.1 and .20 OUT, U42.3 SENSE, and 74 more pins) | none between regulator and loads; R111 10R to 5V_CP, the bias resistors and chokes of the three QPL9503 are in P2, P15, P17, P58 [S] | C4202 22u 10V (5.7 mm), C4203 22u 10V (5.1 mm), ten of 1u, and the 100n and 100p at each chip [S] | **5.0 V**: 1.4 + 3.2 (pin 6 on GND) + 0.4 (pin 10 on GND) [R; S] | DC | as 5V_PA: agrees |
| NR_42 (U42.14) | none | C4204 1u to GND [S] | 5 V | - | as NR_41 |

### P52. V12 to the 9 V regulator (W 34, W 36)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| V12 (J20.40) | R4003 100R (0603) to V12F [S] | none [S] | 10.5 to 26 V from the header | DC | not in the regulator's sheet: a resistor before the input capacitor |
| V12F (U43.8 IN, U43.5 EN) | none | D2 SMAJ26A, cathode here; C4003 4u7 50V (7.4 mm from U43); C4301 2u2 50V (5.2 mm) [S; S dist] | V12 less 0.5 to 0.6 V at 5 to 6 mA: 9.9 to 10.0 V at the least [S calc] | DC. Low-pass with R4003: 231 Hz at the nominal 6.9 uF, 531 Hz if 3.0 uF is left under bias [S calc] | tps7a49 Figure 29, p16: 10 uF at IN, EN on IN; p5 (6.3): CIN minimum 2.2 uF, nominal 10; p14 (9.1.3): stable from 2.2 uF [R]. **Differs in value: 6.9 uF nominal, and less at 25 V.** The interface document's own "300 to 600 Hz" means 5.3 to 2.7 uF; the minimum is 2.2. The capacitors' bias curves are not in the folder: cannot tell the margin at a full 6S pack. D2: stand-off 26.0 V, breakdown 28.90 to 31.90 V at 1 mA, 42.1 V at 9.5 A, 1 uA at 26 V (smaj26a p3 table) [R]: the interface document's figures agree with the sheet. |
| 9V0 (U43.1 OUT; U3.7 V+) | none | C4302 10u 25V (5.6 mm), C306 100n; R4301 66k5 and C4304 10n to FB_9V; R5331 100k to MON_9V [S] | **9.07 V**: 1.185 V x (1 + 66.5/10), tps7a49 p14 equation 2 with VFB of p6; 9.00 to 9.27 V over the reference's 1.176 to 1.212 V [R; S calc] | DC | Figure 29, p16: 10 uF at OUT [R]: agrees. Headroom at V12 = 10.5 V: 0.83 to 0.93 V [S calc]; dropout 260 mV typical at 100 mA (p6) [R]; the accuracy figures are for 1 V or more (p6, conditions). |
| FB_9V (U43.2) | none | R4301 66k5 to 9V0, C4304 10n to 9V0, R4302 10k to GND [S] | 1.185 V (p6, VFB) | - | Figure 29: R1 from OUT to FB with CFF 10 nF across it, R2 from FB to GND [R]: agrees in topology and order. R2 at most 237 k (p5); 118 uA through the divider against 5 uA asked (p6 note 2) [S calc]. FB absolute maximum 2 V (p5). |
| NR_43 (U43.6) | none | C4303 10n to GND (4.6 mm) [S] | 1.19 V (p6 note 1: VREF is measured at this pin) | - | Figure 29: 10 nF [R]: agrees. Soft start 14 ms (p12, equation 1) [S calc]. |

### P53 to P55. 5V_RX to the three small regulators (W 36)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| 5V_RX at U44.1, U45.1, U46.1 (IN) and U44.3, U45.3, U46.3 (EN) | none | C4401, C4501, C4601 1u each, 2.6 to 2.9 mm from its regulator [S; S dist] | 5.0 V +-2.5 % (tps7a47 p7, overall accuracy) = 4.88 to 5.13 V | DC | lp5907 Figure 21, p14 and pin table p4: 1 uF at IN, EN driven high [R]. Input 2.2 to 5.5 V in use, 6 V absolute maximum, EN the same (p5) [R]: agrees, with 0.37 V to the 5.5 V limit. EN on IN is not drawn in the sheet and is not forbidden; the sheet has no under-voltage lockout and says the output "is not regulated" until IN reaches 2.2 V (7.4.2, p13) [R], which here lasts some of U42's 65 ms ramp. |
| 3V3_PLL (U44.5 OUT; U1.6, 7, 8, 18, 19; Y1.4 and Y1.1; R112) | none | C4402 1u (2.4 mm), C116 4u7, C101, C111 to C115 100n [S] | 3.3 V +-2 % (lp5907 p6) | DC | p4, p7 (6.6): output capacitance 0.7 uF at least, **10 uF at most**; here 6.3 uF nominal [S calc]: agrees |
| 3V0_VCO (U45.5 OUT; U2.20) | none | C4502 1u (2.4 mm), C202 4u7, C201 10n [S] | 3.0 V +-2 % | DC | 5.71 uF nominal [S calc]: agrees |
| 3V3_D (U46.5 OUT; U6.1, U7.5, U11.2 and .3, U13.16, U15.5, U51.6, U52.8, U53.8 and .1; R5101, R5102) | none | C4602 1u (2.8 mm), eight of 100n, two of 100p [S] | 3.3 V +-2 % | DC | 1.8 uF nominal [S calc]: agrees |

What each rail feeds [S: nets.txt], with the current where a sheet in this part's scope gives it:

| rail | from | feeds | current |
|---|---|---|---|
| V6 | header | U41, U42, the 150 k divider to U53 | interface document: 0.8 A amplifier asleep, up to 1.7 A; not added up here |
| 5V_PA | U41 | U12 only | interface document: up to 1 A at 0 dB of attenuation. U41: 1 A recommended maximum (p6), current limit 1 A minimum, 1.26 typical (p7) [R] |
| 5V_RX | U42 | U22, U32, U23, U24, U33, U34, the three QPL9503, 5V_CP through R111, U44, U45, U46 | the interface document's 0.8 A with the amplifier asleep is nearly all U42's: about 80 % of its 1 A. **The sum of the consumers' data sheets has to stay under 1.0 A: it is 0.78 A typ, 0.93 A with every maximum at once (S: `work/sums.txt`).** |
| 3V3_PLL | U44 (250 mA, lp5907 p5) | U1, Y1, R112 | Y1: 12 mA at most with 15 pF (ot2el p1, 41 to 54 MHz, 3225, 3.3 V) [R] plus 3.1 to 3.4 mA into the resistors [S calc]; U1: 50 mA typ at a 100 MHz phase detector (lmx2491 p5) |
| 3V0_VCO | U45 | U2 | 27 mA typical (hmc431 p1) |
| 3V3_D | U46 | U6, U7, U11, U13, U15, U51, U52, U53, pull-ups | U6 5.5 mA typical, 8 maximum into 100 ohm (p5); U7 3.6 mA of its own at 50 MHz (22 pF, p7) [S: 22 pF x 3.3 V x 50 MHz] plus its load, 0 to 19 mA mean [S calc]; U51 1 mA reading (p1); U53 150 to 300 uA (p8); U52 under 0.1 mA (p8). Some 10 to 35 mA [E] |
| 9V0 | U43 (150 mA) | U3, the two dividers | interface document: 5 mA |

### P56. 5V_RX to the charge pump's supply (W 21)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `5V_RX` | R111 10R | — | 5.0 V (4.88 to 5.13) | DC | — |
| `5V_CP` (U1.22 Vcp; R304) | — | C117 1u, C118 100n to GND (C118 1.2 mm from the pin, C117 2.1 mm, P: `work/bypass.txt`) | 5V_RX less 10 Ω × the charge pump's supply current: 2 mA at 0.1 mA, 10 mA at 1.6 mA, 19 mA at 3.1 mA (R: lmx2491 p5): 4.7 to 5.1 V | DC; with R111 a low-pass at 14 kHz | lmx2491 p4: VCC ≤ Vcp ≤ 5.25 V, absolute 5.5 V; p39: 100 nF at each supply pin. **Agrees.** Both rails come from 5V_RX, so Vcp is never under VCC while they rise (E) |

### P57. The power amplifier's supply pins and detector (W 20, W 21)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `5V_PA` (U12.9 VCC3, U12.18 VCC3, U12.19 VCC2) | R1201 27R to `PA_V1` | C1203 100n; C1204, C1206 10u 16V; C1205 220p + R1202 2R; C1207 220p + R1203 2R (through `PA_D1`, `PA_D2`, each to GND) | 5.0 V from U41 | DC | qpa9501 p4: C7 0.1 µF on VCC2; C8 10 µF and C9 220 pF + R5 2 Ω on pin 18; C11 10 µF and C10 220 pF + R6 2 Ω on pin 9. Same parts and values; each within 1.3 to 2.4 mm of its pin (P). **Agrees** |
| `PA_V1` (U12.20 VCC1) | — | C1202 100n to GND | 5.0 V less 27 Ω × the first stage's current (not given in the sheet) | — | qpa9501 p4: R7 27 Ω and C6 0.1 µF, "5 V operation". **Agrees** in topology, order and value |
| `PA_DET` (U12.10 DET; U53.4) | — | R1204 27k4, C1208 220p to GND | 0.25 to about 1 V (above) | DC | qpa9501 p4: R4 27.4 kΩ, C2 220 pF. **Agrees** |

### P58. The three amplifiers' bias pins (W 10)

| node | series | shunt | DC and its source | coupling | application circuit; agrees? |
|---|---|---|---|---|---|
| `LNA4_B` (U4.1 Vbias) / `LNA21_B` (U21.1) / `LNA31_B` (U31.1) | R401 / R2101 / R3101 4k3 from 5V_RX | none on the pin's node | set by the chip through the 4.3 kΩ ("Sets the Icq bias point", qpl9503 p5); the sheet gives no voltage | DC | qpl9503 p3: R4 4.3 kΩ from VDD to pin 1, with 100 pF on the supply side. Here a 100 pF stands 1.0 mm from each resistor's supply end (P). **Agrees**: 56 mA typ per stage with this value at 5 V (p2) |

## 1.13 The chopper's inverter pair (P37, continued)

### The inverter pair between CAL_CHOP and the switch (W 35, W 07)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CAL_CHOP (J20.30) | R2071 330R to CAL_CHOP_R [S] | none | driven by the digitizer, 0 or 3.3 V; open when unplugged | DC | - |
| CAL_CHOP_R (U15.1, 1A) | none | R2072 10k to GND [S] | 0 V when the header is open or the FPGA is not configured | DC | sn74lvc2g04 p5 note 1: unused or undriven inputs "must be held at VCC or GND"; input edge no slower than 10 ns/V at 3.3 V (p5) [R]. The 10 k holds it; agrees. Input may be up to 5.5 V whatever VCC is (p4) [R]: a driven line with the head unpowered does not harm U15. |
| CHOP_N (U15.6 1Y; U15.3 2A; U14.6 VCTL1) | none | C1405 100p to GND [S] | the inverse of CAL_CHOP: **3.3 V at rest** | DC | Y = not A (p1) [R]. 100 pF on an output: within what the part drives (24 mA, p4); the edge into 2A stays far under 10 ns/V [E]. Agrees. |
| CHOP (U15.4 2Y; U14.4 VCTL2) | none | C1404 100p to GND [S] | equal to CAL_CHOP: **0 V at rest** | DC | as above. By sky13351 p5 table 5 "VCTL1 high, VCTL2 low" is INPUT to OUTPUT2, the dump, with OUTPUT1 (the receivers) isolated: section 1.7. |

---

# TABLE 2: every port of every IC and RF part

Columns: **reference and pin** | **the sheet's name and function** | **what the sheet requires at the pin** (with
page) | **what this circuit presents** (from `work/ports.txt`, the walker's pin list, unless marked) | **verdict**.
Pins that are alike (grounds, a repeated supply) share a row; every pin of every part is in a row. Parts that repeat
(receiver 2, the four baseband amplifiers) share rows where `work/same.txt` and the pin lists show them strapped alike.

## 2.1 The synthesizer

### U1, LMX2491 (lmx2491; pin table p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U1.25 (pin 0) | DAP, die attach pad | "Connect to PCB ground plane" (p3) | GND | agrees |
| U1.1 | GND, charge pump | ground (p3) | GND | agrees |
| U1.2, U1.3 | GND, Fin buffer | ground | GND | agrees |
| U1.4 | Fin, RF input | "Should be AC-coupled"; the two inputs should see about the same impedance (p3). 500 to 6400 MHz, −5 to +5 dBm single-ended (p5). Fig. 14 (p27): resistive pad, 10 pF | C501 100p from the tap R501 115R / R502 49R9 on `SYN`. Level as a generator's setting: −0.7 dBm typ, −7 dBm with three minimums at once; −3.4 and −9.8 dBm with the loop at its upper rail (S: `work/sums.txt`) | **differs** in value (100 pF for 10 pF: nothing) and in the pad's form (nothing). Level agrees at typical values; under the minimum by 2 to 5 dB in the stacked worst case. The sheet gives no impedance or typical sensitivity: cannot be made firmer |
| U1.5 | Fin*, complementary input | as Fin; fig. 14: 10 pF and 51 Ω to ground | C502 100p, R504 49R9 to GND | **differs** in value only (100 pF): nothing follows |
| U1.6, .7, .8, .18, .19 | Vcc: Fin buffer, LDOs, OSCin buffer, delta-sigma, general | 3.15 to 3.45 V (p4, p5), absolute 3.6 V (p4); 100 nF at each pin (p39; fig. 14) | 3V3_PLL, 3.23 to 3.37 V (LP5907, ±2 %); C111 to C115 100n, one within 1.3 to 1.4 mm of each pin, C116 4u7 (P: `work/bypass.txt`) | agrees |
| U1.9 | OSCin, reference input | 0.5 Vpp to VCC − 0.5 V; 10 to 300 MHz with the doubler, single-ended (p5); slew 3 V/ns or more advised (p5 note) | C102 100n from R102 150R / R103 300R: 1.9 to 2.05 Vpp at 50 MHz (S) | agrees. The slew is not shown either way: the oscillator's edges are 4 ns at most (second pass), about 0.5 V/ns after the divider (E), under the advice; the cost is reference phase noise, which the sheet does not put a number on |
| U1.10 | GND/OSCin* | match OSCin's termination, or ground (p3, p9 §7.3.1) | C103 100n, R104 100R to GND | agrees |
| U1.11 | GND, OSCin buffer | ground | GND | agrees |
| U1.12 | MOD, multiplexed in/out | tri-state at reset; push-pull, open-drain or input by register (p22 table 14); as output 0.8 / 0.2 × VCC (p5) | R2121 100R to J20.27 RAMP_FLAG; no pull resistor | agrees, with the interface's rule (pull-down at the FPGA; set push-pull). No high level if set open-drain |
| U1.13 | CE, chip enable | logic input, high ≥ 1.4 V (p5); ignored at reset (p18 table 10) | R112 10k to 3V3_PLL, nothing else | agrees: never floats |
| U1.14 | CLK | high ≥ 1.4 V, low ≤ 0.6 V (p5); not over VCC + 0.3 V (p4) | `SCK_R`: R2011 330R from J20.21, R2012 10k to GND; shared with U11.17. Edge through 330 Ω into some 15 pF: about 300 V/µs (E) against the 30 V/µs asked (p6) | agrees powered. With the head unpowered and the line driven high the limit is passed (9.6 mA through 330 Ω by the interface's sum): the interface forbids it by rule |
| U1.15 | DATA | as CLK | `MOSI_R`: R2021 330R, R2022 10k; shared with U11.18 | as U1.14 |
| U1.16 | LE | as CLK | `PLL_LE_R`: R2031 330R, R2032 10k | as U1.14 |
| U1.17 | MUXout, multiplexed in/out | as MOD | R2111 100R to J20.23 MISO | as U1.12 |
| U1.20 | TRIG1, multiplexed in/out | as MOD; here an input | `RAMP_TRIG_R`: R2051 330R from J20.26, R2052 10k to GND | agrees: held low when undriven; the unpowered rule as U1.14 |
| U1.21 | TRIG2, multiplexed in/out | as MOD | R2131 100R to J20.28 LOCK | as U1.12 |
| U1.22 | Vcp, charge pump supply | VCC ≤ Vcp ≤ 5.25 V; absolute 5.5 V (p4, p5) | 5V_CP: 4.7 to 5.1 V; C118 100n at 1.2 mm, C117 1u (P56) | agrees |
| U1.23 | Rset | "NC. No connect" (p3); open in fig. 14 | on no net | agrees |
| U1.24 | CPout | to the loop filter, which is "application specific" (p10); specified at Vcp / 2 (p5) | C301 100p to GND, R301 49R9 to the op amp's inverting input, which holds it at Vcp / 2 | agrees with what the sheet states; it shows no active filter (P31). CPPOL must be 1 (p19) |

### U2, HMC431LP4E (hmc431; pin table p4)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U2.16 | RFOUT | "RF output (AC coupled)" (p4): no DC on it, none needed. +2 dBm typ, −1 min (p1) | R201 150R to GND, R202 37R4 onward: a 6 dB pad, 50 Ω | agrees |
| U2.20 | Vcc | +3 V, 27 mA (p1); absolute 3.5 V (p3). Evaluation board: 4.7 µF and 10 nF (p5) | 3V0_VCO, 2.94 to 3.06 V; C201 10n at 1.4 mm, C202 4u7 at 2.5 mm (P) | agrees |
| U2.22 | VTUNE | 0 to 10 V in use (p1), 0 to +11 V absolute (p3); leakage 10 µA (p1) | R303 100R from the op amp (0.6 to 8.5 V), C304 330p to GND | agrees. The op amp cannot pass 9.3 V |
| U2.15 | GND | "must be connected to RF & DC ground" (p4) | GND | agrees |
| U2.25 | paddle | "must be RF & DC grounded" (p4; p3 note 6) | GND | agrees |
| U2.1 to .14, .17, .18, .19, .21, .23, .24 (20 pins) | N/C | the table says "No Connection" and no more (p4) | all on GND | **cannot tell**: the sheet neither allows nor forbids grounding them, and its evaluation board's picture (p5) is too coarse to show. Unbonded leads are usually grounded without effect (E) |

### U3, OPA1611 (opa1611; pin drawing p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U3.2 | −IN | common mode (V−) + 2 V to (V+) − 2 V (p5); not more than 0.5 V beyond a rail, 10 mA (p4); diodes between the inputs, 10 mA (p14 fig. 31) | `LF_IN`: R301 49R9 from CPout; C303 82p and R302 620R + C302 4n7 from the output. At Vcp / 2 = 2.35 to 2.55 V | agrees; 0.35 to 0.55 V over the lower limit |
| U3.3 | +IN | as −IN | `LF_REF`: R304 10k to 5V_CP, R305 10k to GND, C305 1u | agrees, with the same thin margin. With V12 absent: 0.4 mA into the protection, within 10 mA |
| U3.6 | OUT | swings to within 0.6 V of each rail into 2 kΩ (p6) | R303 100R to VTUNE; R5311 100k to the monitor; the feedback network. Wanted 2.2 to 5.9 V | agrees |
| U3.7 | V+ | 4.5 to 36 V total (p4); 3.6 mA (p6) | 9V0, 9.0 to 9.3 V; C306 100n at 2.5 mm (P) | agrees |
| U3.4 | V− | — | GND | agrees |
| U3.1, .5, .8 | NC | no internal connection (p3) | open | agrees |

## 2.2 The three QPL9503 (qpl9503; pin table p5, application circuit p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U4.1, U21.1, U31.1 | Vbias | "Sets the Icq bias point" (p5); 4.3 kΩ to VDD in the application circuit (p3) | R401 / R2101 / R3101 4k3 to 5V_RX; 100 pF 1.0 mm from the resistor's supply end (P) | agrees |
| U4.2, U21.2, U31.2 | RF In | "A DC Block is required" (p5); p3: 0.2 pF shunt on the pin, 10 pF series. Absolute +30 dBm (p2) | C401 / C2101 / C3101 0p2 to GND on the pin; C402 / C2102 / C3102 10p in series. U4 is driven at −4 dBm; U21, U31 from the receive filters | agrees in topology, order and value |
| U4.7, U21.7, U31.7 | RF Out / DC bias | bias "injected through a RF bias choke" (p5); p3: 18 nH (Coilcraft 0402CS-18NXJL) to VDD with 100 pF and 1 µF; 5.6 pF series; 0.4 pF shunt. VDD 3.3 to 5.25 V (p2) | L401 / L2101 / L3101 18n to 5V_RX (4.88 to 5.13 V), 100p at 1.0 mm and 1u at 1.6 to 1.9 mm from the cold end (P); C406 / C2106 / C3106 5p6; C407 / C2107 / C3107 0p4 | agrees in topology, order and value. **Cannot tell** whether the inductor (LCSC C82917, maker and type not in the folder) behaves at 5.8 GHz as the wire-wound part the sheet names. U4 alone is driven to its compression point (P2) |
| U4.5, U21.5, U31.5 | Shut Down | on below 0.63 V, off above 1.17 V (p5) | GND | agrees: always on |
| U4.3, .8; U21.3, .8; U31.3, .8 | NC | "Provide grounded land pads" (p5) | GND | agrees |
| U4.4, .6, .9; U21.4, .6, .9; U31.4, .6, .9 | GND and paddle | RF/DC ground (p5) | GND | agrees |

## 2.3 The transmitter

### U11, PE43711 (pe43711; pin table p28 table 9)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U11.5 | RF1, "RF input" | 0 VDC; no capacitor needed then (p28 note 2). +23 dBm CW in use, +31 dBm absolute (p3, p2) | `TX_B`: R1103 115R to GND, R1102 52R3 from the pad: 0 V. +1.7 dBm typ, +4.1 at most (S) | agrees |
| U11.14 | RF2, "RF output" | as RF1 | C1201 10p to the amplifier; nothing else: the chip's own 0 V | agrees |
| U11.2 | VDD | 2.3 to 5.5 V (p3) | 3V3_D; C1102 100p at 1.4 mm, C1101 100n at 1.7 mm (P) | agrees |
| U11.3 | P/S | high: serial (p8) | 3V3_D | agrees. It wakes at 31.75 dB (p8) |
| U11.16 | LE | high 1.17 to 3.6 V, low ≤ 0.6 V (p3); 3.6 V absolute (p2) | `ATT_LE_R`: R2041 330R from J20.25, R2042 10k to GND | agrees. The sheet does not relate this limit to VDD, so it is silent on a line driven with the head unpowered |
| U11.17 | CLK | as LE; 10 MHz at most (p10) | `SCK_R`, shared with U1.14 | agrees |
| U11.18 | SI | as LE | `MOSI_R`, shared with U1.15 | agrees |
| U11.1, .19 to .24 | C0.25, C16, C8, C4, C2, C1, C0.5: parallel bits | "Ground C0.25 to C16 if not in use" (p28 note 1); low in serial mode (p8) | GND, all seven | agrees |
| U11.4, .6 to .13, .15, .25 | GND and pad | ground | GND | agrees |

### U12, QPA9501 (qpa9501; pin table p6, application circuit p4)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U12.3 | RF_IN | +5 dBm absolute (p2); 10 pF in series on the evaluation board (p4) | C1201 10p from U11.14. −0.7 dBm typ, +1.7 at most at 0 dB of attenuation (S) | agrees |
| U12.13 | RF_OUT | straight to the line on the evaluation board (p4). The sheet does not say whether the pin carries DC | C1209 10p, then FL2 | **differs**: one capacitor more. Nothing follows (2.8 Ω); it keeps any DC out of FL2, which leaks to ground (lfcn6000 p1 note 1) |
| U12.5 | PA_EN | high 1.8 V to VCC1, 3.0 typ; low 0 to 0.45 V; 100 µA (p2). VCC before PA_EN, RF off before PA_EN falls (p3) | `PA_EN_R`: R2061 330R from J20.29, R2062 10k to GND: 3.16 V when driven, 0 V at rest and unplugged | agrees; the order is the controller's (interface) |
| U12.20 | VCC1 | 3.15 to 5.5 V, 6 V absolute (p2); p4: 27 Ω and 0.1 µF for 5 V | R1201 27R from 5V_PA, C1202 100n at 1.4 mm (P) | agrees |
| U12.19 | VCC2 | p4: 0.1 µF | 5V_PA; C1203 100n at 1.3 mm (P) | agrees |
| U12.9, U12.18 | VCC3 | p4: 10 µF, and 220 pF + 2 Ω, at each | 5V_PA; C1206 10u and C1207 220p + R1203 2R at pin 9; C1204 10u and C1205 220p + R1202 2R at pin 18; 1.3 to 2.2 mm (P) | agrees |
| U12.10 | DET | p4: 27.4 kΩ and 220 pF to ground. 0.25 to 0.40 V idle, 0.68 V at +22 dBm (p2), 0.97 V at +28 dBm (p5 plot) | R1204 27k4, C1208 220p; U53.4 | agrees |
| U12.7 | DET_ALT | "Alternate Detector Output" (p6); open on the evaluation board (p4) | on no net | agrees |
| U12.1, .6, .8 | NC | "can be grounded or N/C" (p6) | GND | agrees |
| U12.2, .4, .11, .12, .14 to .17, .21 | GND and paddle | ground (p6) | GND | agrees |

### FL2, LFCN-6000+ (lfcn6000; p1)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| FL2.1 | IN | 50 Ω; 9 W; "coupling capacitors are recommended" where DC isolation to ground is needed (p1 note 1) | C1209 10p from the amplifier | agrees |
| FL2.3 | OUT | as IN | `TX_SW`: U13.22, R1301 10k to GND; 0 V | agrees |
| FL2.2, FL2.4 | GND | ground | GND | agrees |

### U13, PE42442 (pe42442; pin table and ranges p3, truth table p4)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U13.22 | RFC | 0 VDC (p3 note 1); 33 dBm CW, 34 dBm absolute (p3) | FL2.3; R1301 10k to GND. +26.6 dBm typ at 4 dB; up to +32 dBm with a high-gain amplifier (S: `work/sums.txt`) | agrees |
| U13.14 | RF1 | 0 VDC | C1303 10p to J1: the chip's own 0 V | agrees |
| U13.11 | RF2 | 0 VDC | C1304 10p to J2 | agrees |
| U13.8 | RF3 | 0 VDC | R1302 49R9 (0402) to GND | agrees with the sheet. The resistor takes the whole transmit power in state 11: see D11 |
| U13.5 | RF4 | 0 VDC | R1401 ‖ R1402 100R (0805) to GND; R1403 1k to the calibration tap | agrees |
| U13.17, U13.18 | V1, V2 | high 1.17 to 3.6 V, low −0.3 to 0.6 V; 3.6 V absolute on any DC input (p3) | `TX_SEL0_R`, `TX_SEL1_R`: 330R from J20.31 / .32, 10k to GND. 00 at rest and unplugged = RF4, the load (p4 table 5A) | agrees. Silent on a line driven with the head unpowered, as U11.16 |
| U13.19 | V3 | "must be grounded for 2-pin control" (p3 note 2) | GND | agrees |
| U13.20 | VSS_EXT | to GND: the internal negative generator runs (p3 notes 1, 3) | GND | agrees |
| U13.16 | VDD | 2.3 to 5.5 V (p3) | 3V3_D; C1302 100p at 1.4 mm, C1301 100n at 1.7 mm (P) | agrees |
| U13.1 to .4, .6, .7, .9, .10, .12, .13, .15, .21, .23, .24, .25 | GND and pad | ground | GND | agrees |

### U14, SKY13351 (sky13351; pin table p2, truth table p5, application circuit p6)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U14.5 | INPUT | "Must be DC blocked" (p2); p6 fig. 10: 100 pF. +32 dBm absolute (p2) | C1401 10p from the tap; nothing else | **differs** in value only (2.8 Ω for 0.3 Ω): nothing follows. Level −2 dBm typ with 4 dB in the attenuator, +4 dBm with a high-gain amplifier (S) |
| U14.1 | OUTPUT1 | as INPUT | C1403 10p to the star | **differs** in value only |
| U14.3 | OUTPUT2 | as INPUT | C1402 10p to R1404 49R9 | **differs** in value only |
| U14.6 | VCTL1 | 1.8 to 5 V high, 0 to 0.2 V low (p2 table 3); p6: 33 pF bypass | U15.6 (1Y) direct, C1405 100p; high at rest | **differs** in value only (100 pF); agrees in level and sense |
| U14.4 | VCTL2 | as VCTL1 | U15.4 (2Y) direct, C1404 100p; low at rest | **differs** in value only |
| U14.2 | GND, with the centre pad (p7 fig. 12) | ground | GND; pad 2 is the centre pad of the footprint (P) | agrees |

## 2.4 The receivers

### FL1, FL20, FL30, DEA165538BT-2263A1 (dea2263; terminals p2, figures p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| FL1.1, FL20.1, FL30.1 | (1) input port | 50 Ω; 31 dBm CW (p3). Silent on DC | FL1: after C406, with C407 0p4; +17.6 dBm. FL20, FL30: the receive jacks' nodes, at 0 V through 1.05 kΩ | agrees. No DC is put across any of the three |
| FL1.3, FL20.3, FL30.3 | (3) output port | 50 Ω | FL1: `SYN`, the resistive node at 0 V. FL20, FL30: C2102 / C3102 10p | agrees |
| FL1.2, FL20.2, FL30.2 | (2) GND | ground | GND | agrees. Pads at −0.555, 0, +0.555 mm as the sheet's terminals (P; R: p2 drawing) |

### T20, T21, T30, T31, HHM1907B1 (hhm1907; terminals p2, figures p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| T20.1, T30.1 | 1, unbalanced port | 50 Ω; 4900 to 5950 MHz (p3). Silent on DC and on power | after C2106 / C3106, with C2107 / C3107 0p4 | agrees |
| T21.1, T31.1 | 1, unbalanced port | as above | R422 / R423 16R5 from the star; at 0 V through the resistors | agrees; no DC applied |
| T20.2, .3; T30.2, .3 | 2, 3, balanced ports | 50 Ω (p3) | C2201, C2202 / C3201, C3202 1p5 to the demodulator's RF pins | agrees for the balun; the capacitors are D1 |
| T21.2, .3; T31.2, .3 | 2, 3, balanced ports | 50 Ω | C2203, C2204 / C3203, C3204 10p to the LO pins | agrees |
| T20.4, T21.4, T30.4, T31.4 | 4, GND | ground | GND | agrees. Pads 1 and 2 on one long side, 4 and 3 on the other, 0.50 by 0.55 mm apart, as the sheet's top view and land pattern (P; R: p2) |

### U22, U32, ADL5380 (adl5380; pin table p6, basic connections p22 fig. 77)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| U22.22, .21; U32.22, .21 | RFIP, RFIN | AC-coupled (p23); fig. 77, fig. 81: balun, then 100 pF in each leg; 50 Ω differential (p21) | C2201, C2202 / C3201, C3202 **1p5** from T20 / T30 | **differs**: 1.5 pF for 100 pF, 18.8 Ω in each leg. About 0.3 dB if the port is as fig. 78 draws it (S) |
| U22.10, .9; U32.10, .9 | LOIN, LOIP | "Pins must be ac-coupled" (p6); −6 to +6 dBm (p3, p23); 13 dBm absolute (p5); fig. 77: 100 pF | C2203 (to pin 10), C2204 (to pin 9) / C3203, C3204 10p from T21 / T31; +3 dBm typ, −3.5 to +6 (S) | **differs** in value only (10 pF): nothing follows |
| U22.3, .4; U32.3, .4 | IHI, ILO | 50 Ω differential outputs, 25 Ω a pin (p6); loads of 200 Ω or more (p24); 12 mA peak a pin (p3) | C2301, C2302 / C3301, C3302 10n, then 150 Ω into a summing node: 300 Ω differential, AC | agrees |
| U22.16, .15; U32.16, .15 | QHI, QLO | as I | C2401, C2402 / C3401, C3402 10n, then 150 Ω | agrees |
| U22.7; U32.7 | ENBL | "If ENBL is grounded or left open, the part is fully enabled" (p21; p6) | GND | agrees. (p32 table 5 words the evaluation board's switch the other way round; p6, p21 and the current figures of p3 agree with each other) |
| U22.19; U32.19 | ADJ | "For operation >5 GHz, RADJ = open" (p6); 5800 MHz figures are with it open (p4) | on no net | agrees |
| U22.12; U32.12 | NC | "Do not connect" (p6) | on no net | agrees |
| U22.6, .13, .24; U32.6, .13, .24 | VCC1, VCC2, VCC3 | 4.75 to 5.25 V (p3), 5.5 V absolute (p5); fig. 77: 0.1 µF and 100 pF at each | 5V_RX, 4.88 to 5.13 V; 100p at 1.0 to 1.3 mm and 100n at 1.7 to 2.2 mm from each pin (P) | agrees. About 220 mA each with ADJ open at 5.8 GHz (p14 fig. 39, from the plot) |
| U22.1, .2, .5, .8, .11, .14, .17, .18, .20, .23, .25; U32 the same | GND1 to GND4 and pad | ground; the pad soldered to ground (p6) | GND | agrees |

### U23, U24, U33, U34, THS4541 (ths4541; pin table p3)

| reference and pin | name and function | the sheet requires | this circuit presents | verdict |
|---|---|---|---|---|
| each .2 | IN+ | common mode (Vs−) − 0.1 V to (Vs+) − 1.3 V (p6); ±1 V differential absolute (p4) | summing node: 150 Ω from the mixer's HI leg behind 10 nF, 5.1 kΩ ‖ 5.6 pF from FB−, 10 pF to IN−; at 2.5 V | agrees |
| each .3 | IN− | as IN+ | the LO leg's 150 Ω, 5.1 kΩ ‖ 5.6 pF from FB+, the 10 pF; at 2.5 V | agrees |
| each .1 | FB− | the feedback resistor goes from FB− to IN+ (p35) | 5k1 ‖ 5p6 to pin 2 | agrees |
| each .4 | FB+ | from FB+ to IN− (p35) | 5k1 ‖ 5p6 to pin 3 | agrees |
| each .10, .11 | OUT+, OUT− | to within 0.2 to 0.25 V of the rails (p6); a series resistor before a capacitive load (p32) | 49R9 each, then 3n3 and 536R to GND, the header and (P leg) an MMCX jack | agrees |
| each .9 | Vocm | left open it sits at mid-supply; 0.1 µF then (p36) | 100n to GND, nothing else | agrees |
| each .12 | PD | high for use, threshold (Vs−) + 1.7 V (p7); "cannot float", tie to the positive supply (p35) | 5V_RX | agrees |
| each .5 to .8 | Vs+ | 2.7 to 5.4 V (p7), 5.5 V absolute (p4) | 5V_RX; 100n at 1.1 to 1.4 mm, 1u at 2.3 to 3.7 mm (P) | agrees; 0.27 V under the upper operating limit at the rail's maximum |
| each .13 to .16 | Vs− | — | GND | agrees |
| each .17 | pad | isolated inside; tie it to a plane (p3) | GND | agrees |

## 2.5 The jacks and the header

| reference and pin | name and function | what applies | this circuit presents | verdict |
|---|---|---|---|---|
| J1.1, J2.1 | transmit jacks, centre | no sheet sets a requirement; interface: H at 10.85 mm, V at 28.85 mm from the west | C1303 / C1304 10p only: no DC path, no protection part. Positions as the interface (P) | agrees with the interface; see D14 |
| J3.1, J4.1 | receive jacks, centre | interface: 11.5 and 29.5 mm from the north | D20 / D30, the filter, R1431 / R1432 1k: 1.05 kΩ to ground. Positions as the interface (P) | agrees |
| J5.1 | synthesizer monitor | interface: "about 0 dBm" | R503 270R from `SYN`, DC coupled, 0 V; −1.0 dBm into 50 Ω (S) | agrees |
| J6.1 | clock monitor | — | R701 39R from U7.4, DC coupled | agrees open; see D20 for 50 Ω |
| J7.1 to J10.1 | baseband monitors | interface: high-impedance receiver | on I1P, Q1P, I2P, Q2P with the header pin | agrees. A 50 Ω instrument here moves that leg's corner to about 500 kHz and unbalances the pair (interface says so) |
| J1.2 to J10.2 | shells | ground | GND | agrees |
| J20.1 to J20.40 | the header | interface's pin table | signal for signal as that table (W 13, W 15, W 17, W 18, W 19, W 21): 1, 2, 5, 6, 9, 10, 13, 14 the four pairs; 17, 18 the clock; 21 to 32 control and status; 33, 34 I2C; 37 to 39 V6; 40 V12; the rest GND. On the back, pin 1 at 9.80 mm from the east and 3.26 mm from the south, pin 2 inboard (P) | agrees |

Outside the table's scope and listed for completeness: TP1 to TP9 are single pads on V6, V12F, 5V_PA, 5V_RX, 9V0, 3V3_PLL,
3V0_VCO, 3V3_D and GND; SH1 to SH3 are shield parts (BMI-S-205-F, BMI-S-203-F, BMI-S-205-F) on GND.

## 2.6 Power, housekeeping, clock distribution and logic

From the second pass (`work/fork_power.md`); marks in square brackets as in section 1.9. Pin numbers and nets are from
`work/ports.txt`. One row is settled by this pass: **U53.4** (AIN0) is marked there "cannot tell from this scope"; the
detector gives 1 V or little more (section 1.11), so it **agrees**.

### U41 and U42, TPS7A4700 (tps7a47_C114839; pin table p4 to p5, package RGW)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U41.1, U41.20; U42.1, U42.20 | OUT | At least 10 uF to ground for stability, 47 uF "highly recommended" (p5). At most 36 V (p5, 6.1). Up to 1 A (p6, 6.3) | 5V_PA: 22u + 22u within 6 mm, 10u + 10u at the amplifier. 5V_RX: 22u + 22u within 6 mm and ten of 1u | agrees |
| U41.3; U42.3 | SENSE | "must be connected to OUT", at the load for accuracy (p5) | on the output net | agrees (where on the copper it joins was not looked at) |
| U41.2, .17, .18, .19; U42.2, .17, .18, .19 | NC | "can be left open or tied to any voltage between GND and IN" (p4) | open, each on a net of its own | agrees |
| U41.4, .5; U42.4, .5 | 6P4V2, 6P4V1: add 6.4 V each when grounded | "If not used, leave this pin floating"; no voltage other than GND (p4) | open | agrees |
| U41.6 | 3P2V: adds 3.2 V | grounded to use it (p13, Table 1) | R4101 0R to GND, fitted (BOM line 50, placement file) | agrees |
| U42.6 | 3P2V | as above | GND directly | agrees |
| U41.8 | 1P6V: adds 1.6 V | float if unused (p4) | R4102 to GND, **not fitted** [S: attribute `dnp` on the board, absent from BOM and placement] | agrees |
| U42.8 | 1P6V | float if unused | open | agrees |
| U41.9, .11, .12; U42.9, .11, .12 | 0P8V, 0P2V, 0P1V | float if unused | open | agrees |
| U41.10; U42.10 | 0P4V: adds 0.4 V | grounded to use it | GND | agrees: 1.4 + 3.2 + 0.4 = 5.0 V, Table 2 p14 row "5" |
| U41.7; U42.7 | GND | ground | GND | agrees |
| U41.13; U42.13 | EN | High is 2.0 V to VIN, low under 0.4 V (p7). "If enable is not required, tie EN to IN" (p4). EN to IN at most +0.4 V (p5) | on V6 with IN. Header unplugged: no supply at all, so off | agrees |
| U41.14; U42.14 | NR | At least 10 nF to ground "to assure stability", 1 uF recommended (p4). Sits at VOUT in ANY-OUT use (p7) | 1u to GND, 4.2 mm away | agrees; the capacitor's voltage rating (it sees 5 V) is not in the BOM: cannot tell |
| U41.15, .16; U42.15, .16 | IN | At least 1 uF, 10 uF recommended, close (p4). 3 to 35 V in use, 36 V at most (p5 to p6). Accuracy and PSRR are given for VIN at VOUT + 1 V or more (p7 conditions); dropout 307 mV typical, 450 maximum at 1 A (p7) | 10u at 5.7 mm, 2 x 22u shared; 5.7 to 6.5 V, so **0.7 to 1.5 V of headroom** | agrees with the limits. Differs from the test condition below 6.0 V: at 0.7 V and 1 A the rejection lies between the 0.5 V and 1 V curves of Figure 16, p10, about 45 to 60 dB above 100 kHz [R from the figure]; at 0.3 V it would be 15 to 30 dB. The interface document's "45 to 60 dB" holds while V6 at the regulator stays over about 5.5 V. |
| U41.21; U42.21 | thermal pad | "Connect the thermal pad to a large-area ground plane"; internally on GND (p5) | GND | agrees. Heat [S calc, E]: at V6 = 6.5 V U41 dissipates 1.05 W at 0.7 A and 1.5 W at 1 A, U42 1.2 W at 0.8 A; with the sheet's 32.5 C/W (p6) that is 34 to 49 C over the board. No limit of the sheet is clearly passed. |

### U43, TPS7A4901 (tps7a49_C16430; pin table p4, package DGN)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U43.1 | OUT | 2.2 uF or more to ground "to ensure stability" (p4); 10 uF nominal (p5); at most 33 V (p5) | 9V0: 10u 25V at 5.6 mm, 100n at U3; 9.07 V | agrees |
| U43.2 | FB | Sets the output; absolute maximum 2 V (p5); lower resistor at most 237 k (p5); CFF 0 to 10 nF (p5) | 66k5 up, 10k down, 10n across the upper | agrees; 9.07 V |
| U43.3 | NC | "can either be left open or tied to GND" (p4) | open | agrees |
| U43.4 | GND | ground | GND | agrees |
| U43.5 | EN | High 2.1 V to VIN, low under 0.4 V (p6). "can be connected to IN, if not used. VEN <= VIN" (p4). At most 36 V (p5) | on V12F with IN. Header unplugged: off | agrees |
| U43.6 | NR/SS | Capacitor to ground; 10 nF nominal (p5); absolute maximum 2 V (p5) | 10n to GND | agrees |
| U43.7 | DNC | "Do not route this pin to any electrical net, not even GND or IN" (p4) | on a net of its own, nothing else on it [S: ports.txt, fork_fp.txt] | agrees |
| U43.8 | IN | 3 to 35 V in use, 36 V at most (p5); 2.2 uF at least, 10 nominal (p5) | V12F: 9.9 to 25.5 V; 2u2 + 4u7, both 50 V, behind 100 ohm; D2 before it | agrees with the limits. Capacitance differs from Figure 29's 10 uF and is near the 2.2 uF minimum at 25 V: **cannot tell the margin** without the capacitors' bias curves |
| U43.9 | PowerPAD | "Must either be left open or tied to ground" (p4) | GND | agrees |

### U44, U45, U46, LP5907 (lp5907_C182423; pin table p4, package DBV)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U44.1, U45.1, U46.1 | IN | 2.2 to 5.5 V in use, 6 V at most (p5); 1 uF (p4), 0.7 uF at least (p7) | 5V_RX, 4.88 to 5.13 V; 1u at 2.6 to 2.9 mm | agrees. It leaves 0.37 V to the limit in use: a 5V_RX that rose with V6 (a bridge from U42's pin 5 or 4 to ground, or a failed U42) would pass 6 V. |
| U44.2, U45.2, U46.2 | GND | ground | GND | agrees |
| U44.3, U45.3, U46.3 | EN | High over 1.2 V, low under 0.4 V; 1 Mohm to ground inside; up to 5.5 V in use (p4, p5, p7) | on 5V_RX with IN. Header unplugged: off | agrees |
| U44.4, U45.4, U46.4 | N/C | "No internal electrical connection" (p4) | open | agrees |
| U44.5 | OUT, 3.3 V | 1 uF, low ESR; for stability 0.7 to 10 uF, ESR 5 to 500 mohm (p7, 6.6); 250 mA (p5) | 3V3_PLL: 6.3 uF nominal | agrees |
| U45.5 | OUT, 3.0 V | as above | 3V0_VCO: 5.71 uF nominal; 27 mA | agrees |
| U46.5 | OUT, 3.3 V | as above | 3V3_D: 1.8 uF nominal | agrees |

### D1, D2

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| D1.1 | cathode (the band), SMAJ7.0A | Stand-off 7.0 V; breakdown 7.78 to 8.60 V at 10 mA; 200 uA at 7 V; 12.0 V at 33.3 A (smaj7a p2) | V6, 5.7 to 6.5 V | agrees |
| D1.2 | anode | - | GND | agrees |
| D2.1 | cathode, SMAJ26A | Stand-off 26.0 V; breakdown 28.90 to 31.90 V at 1 mA; 1 uA at 26 V; 42.1 V at 9.5 A (smaj26a p3) | V12F, behind R4003 100R; up to 25.5 V | agrees. The sheet gives no temperature coefficient, as the interface document says. |
| D2.2 | anode | - | GND | agrees |

### U51, 24AA025E48 (24aa025e48_C129895; 6-lead SOT-23, p1 drawing and Table 2-1, p6)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U51.1 | SCL | Pull-up; any input or output at most VCC + 1.0 V (p3, absolute maximum) | SCL, 4k7 to 3V3_D, and straight to header pin 34 | agrees with power on. **Differs in one state the interface document does not exclude: head unpowered and the bus held high from the digitizer's side (its own pull-ups or a driven line).** Then the pin is over VCC + 1 V = 1 V. The document's rule names SCK, MOSI, PLL_LE, RAMP_TRIG and PA_EN, not the I2C pair. The other two chips on the bus allow it (ADS1115 p6: 5.5 V; TMP1075 p6: 6.5 V, and p26). |
| U51.2 | VSS | ground | GND | agrees |
| U51.3 | SDA, open drain | Pull-up to VCC, "typical 10 k for 100 kHz, 2 k for 400 kHz" (p6); VCC + 1.0 V at most (p3) | SDA, 4k7 to 3V3_D, straight to header pin 33 | as U51.1 |
| U51.4 | A1 | "must be connected to either VSS or VCC" (2.3, p6) | GND | agrees |
| U51.5 | A0 | as A1 | GND | agrees: 1010 000 = 0x50 |
| U51.6 | VCC | 1.7 to 5.5 V (p6) | 3V3_D; 100n at 3.2 mm | agrees |

### U52, TMP1075 (tmp1075_C2864807; package DGK, Figure 7-2 and Table 7-1, p5)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U52.1 | SDA, open drain | "requires a pullup resistor" (p5); 5 k recommended, 3 mA at most (p26); up to 6.5 V whatever V+ is (p6) | 4k7 to 3V3_D | agrees |
| U52.2 | SCL | pull-up "if needed" (p26) | 4k7 to 3V3_D | agrees |
| U52.3 | ALERT, open drain | "When the ALERT pin is not used, it can either be connected GND or left floating" (p26) | open | agrees |
| U52.4 | GND | ground | GND | agrees |
| U52.5 | A2 | "Connect to GND or V+" only (p5); at most V+ + 0.3 V (p6) | GND | agrees |
| U52.6 | A1 | GND, V+, SDA or SCL (p5) | GND | agrees |
| U52.7 | A0 | GND, V+, SDA or SCL (p5) | GND | agrees: 0x48 |
| U52.8 | V+ | 1.7 to 5.5 V; a 0.01 uF bypass "is also required" (p26) | 3V3_D; 100n at 3.4 mm | agrees. The sheet covers four packages and the "N" variant (four addresses, 3.6 V); **which orderable LCSC C2864807 is cannot be told from the folder.** If it is the DGK part this row and the footprint hold. |

### U53, ADS1115 (ads1115_C2651328; VSSOP-10 drawing and pin table p5)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U53.1 | ADDR | GND, VDD, SDA or SCL (Table 4, p23); at most 5.5 V (p6) | 3V3_D | agrees: 0x49 |
| U53.2 | ALERT/RDY, open drain | Unused: "leave the pin unconnected or tie the pin to VDD using a weak pullup resistor" (10.1.4, p32) | open | agrees |
| U53.3 | GND | ground | GND | agrees |
| U53.4 | AIN0 | GND to VDD in use; GND - 0.3 V to VDD + 0.3 V at most; 10 mA continuous into any pin (p6) | PA_DET: U12.10 with 27k4 and 220p to ground | agrees: the detector gives 0.25 to about 1 V (qpa9501 p2 and p5 plot; section 1.11). The second pass had left this row open |
| U53.5 | AIN1 | as AIN0 | MON_TUNE: 0.333 x LF_OUT, 3.02 V at most; 100n at the pin | agrees; needs the +-4.096 V range above 6.15 V of LF_OUT |
| U53.6 | AIN2 | as AIN0 | MON_V6: 1.90 to 2.16 V | agrees |
| U53.7 | AIN3 | as AIN0 | MON_9V: 3.02 V | agrees in the +-4.096 V range; clips in the default +-2.048 V. With VDD absent and 9V0 present: 91 uA into the pin, within 10 mA |
| U53.8 | VDD | 2.0 to 5.5 V; "at least a 0.1 uF" (11.2, p40; p5) | 3V3_D; 100n at 4.1 mm | agrees |
| U53.9 | SDA | pull-up (p31); at most 5.5 V (p6) | 4k7 | agrees |
| U53.10 | SCL | pull-up (p31); at most 5.5 V | 4k7 | agrees |

The BOM orders U53 as LCSC C37593; the sheet in the folder is filed under C2651328. Both are named ADS1115; that they are the same
package cannot be checked without the network. The netlist's pin numbers are the VSSOP-10's (p5).

### U6, SN65LVDS1 (sn65lvds1_C465731; package DBV, p3)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U6.1 | VCC | 2.4 to 3.6 V (p4); bypass: a large capacitor and 0.001 uF "as close as possible to the chip" (10.2.1.2.2, p20) | 3V3_D; 100n at 3.0 mm, 1u at the regulator | agrees in kind; differs in value (100 nF, no 1 nF). Nothing follows at 50 MHz. |
| U6.2 | GND | ground | GND | agrees |
| U6.3 | Z, inverting LVDS output | Drives a 100 ohm line ended in 100 ohm at the receiver (p14, p19, p22); output -0.5 to 4 V at most (p4); high impedance below 1.5 V of supply (p14) | CLKN, straight to J20.18; no termination on the head | agrees if the digitizer terminates (interface document: it does). Unplugged: unterminated, an allowed state whose swing the sheet does not give |
| U6.4 | Y, non-inverting LVDS output | as Z | CLKP, straight to J20.17 | as Z |
| U6.5 | D, LVTTL input | High 2 to 5 V, low 0 to 0.8 V (p4); at most VCC + 2 V (p4); 300 k to ground inside (Figure 15, p15) | XO_R: 0 and 2.77 to 3.07 V at 50 MHz, from Y1 through 33R | agrees. 9.3.1.3, p15: a CMOS swing on TTL thresholds gives some duty-cycle distortion; with edges of 4 ns at most (ot2el p1) that is a fraction of a nanosecond [E]. |

### U7, SN74LVC1G17-Q1 (ti/sn74lvc1g17.pdf; package DCK, Figure 4-2 and Table 4-1, p3)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U7.1 | N.C. | "No internal connection" (p3) | open | agrees |
| U7.2 | A, Schmitt input | 0 to 5.5 V (p5); VT+ 1.36 to 2.04 V, VT- 0.77 to 1.35 V at 3 V (p6) | XO_R, as U6.5 | agrees |
| U7.3 | GND | ground | GND | agrees |
| U7.4 | Y | 0 to VCC; IOH -24 mA and IOL 24 mA at 3 V in use (p5); +-50 mA at most (p4) | R701 39R, then the MMCX jack J6. Always running: the part has no enable | agrees with the jack open or into a high impedance. **Differs into 50 ohm: 28 to 37 mA while high.** |
| U7.5 | VCC | 1.65 to 5.5 V (p5); 0.1 uF close to the pin (p11) | 3V3_D; 100n at 2.2 mm | agrees |

### U15, SN74LVC2G04 (ti/sn74lvc2g04.pdf; package DCK, Figure 4-1, p3)

The pin table of this revision (Table 4-1, p3) has two descriptions exchanged ("2A ... Ground Pin", "GND ... Input channel 2"); the
drawing above it and the pin numbers are unambiguous: 1A 1, GND 2, 2A 3, 2Y 4, VCC 5, 1Y 6.

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| U15.1 | 1A | High 2 V, low 0.8 V at 3 to 3.6 V; 0 to 5.5 V; never floating (p4, p5 note 1) | CAL_CHOP through 330R, 10 k to ground | agrees; low when the header is open |
| U15.2 | GND | ground | GND | agrees |
| U15.3 | 2A | as 1A | CHOP_N, driven by 1Y; 100p to ground | agrees |
| U15.4 | 2Y | 24 mA at 3 V in use (p4, p5) | CHOP: U14.4 and 100p | agrees |
| U15.5 | VCC | 1.65 to 5.5 V (p4) | 3V3_D; 100n at 1.9 mm | agrees |
| U15.6 | 1Y | as 2Y | CHOP_N: U14.6, U15.3 and 100p | agrees |

### Y1, 50 MHz oscillator (ot2el_50m_C5203552.pdf, YXC YSO110TR)

| reference and pin | data sheet's name and function | what the data sheet requires, with page | what this circuit presents | verdict |
|---|---|---|---|---|
| Y1.1 | #1 Tri-state | Enabled when high (70 % of VDD or more) "or floating"; disabled when low (p1) | 3V3_PLL | agrees: always on |
| Y1.2 | #2 GND | ground | GND | agrees |
| Y1.3 | #3 OUTPUT, CMOS | Load 15 pF; VOH 90 % of VDD, VOL 10 %, duty 45 to 55 %, edges 4 ns at most, all for that load (p1; test circuit p4) | 33R, then 450 ohm to ground and about 10 pF | **cannot tell**: the sheet has no output current. 6 to 7 mA while high is ordinary for a 3.3 V CMOS oscillator [E], and the levels wanted (2 V at U6, 2.04 V at U7) leave 0.7 V of room below the sheet's own minimum high level |
| Y1.4 | #4 VDD | "1.8 V ~ 3.3 V" (p1), no tolerance given; "a capacitor value 0.01 uF ~ 0.1 uF or higher between Vdd and GND is required" (p3 note 1) | 3V3_PLL; C101 100n at 3.1 mm | agrees |

The pads [S: fork_pads.txt]: pad 1 lower left, 2 lower right, 3 upper right, 4 upper left, seen from above, as in the sheet's
3.2 x 2.5 drawing (p3: #1 and #2 below, #4 and #3 above) [R from the picture]. Pad centres are 2.10 by 1.65 mm apart against the
sheet's 2.10 by 1.90 mm: the 1.1 mm pads still cover the part's 1.0 mm terminals.

### D20, D30, ESD103-B1

| reference and pin | data sheet's name and function | what the data sheet requires | what this circuit presents | verdict |
|---|---|---|---|---|
| D20.1, D30.1 | A1 (the netlist's name) | **no data sheet in the folder** | ANT_R1, ANT_R2: the receive jacks, before the filters | cannot tell: capacitance, working voltage, and what RF level it stands or distorts at are all unknown here |
| D20.2, D30.2 | A2 | no data sheet in the folder | GND | cannot tell |

---

# Where the circuit differs from the data sheets' application circuits

Each with what follows from it. "Nothing" means I found no consequence; "cannot tell" names what is missing.

## RF and baseband (this pass)

| | where | the sheet | what follows |
|---|---|---|---|
| D1 | U22.22, .21 and U32.22, .21: C2201, C2202, C3201, C3202 are **1p5** | adl5380 p22 fig. 77, p23 fig. 81: 100 pF | a level: **about 0.3 dB** of receiver gain, if the RF port is as p23 fig. 78 draws it (S: return loss 8.5 dB for 10.9 dB). Nothing, if the value was chosen against the balun and the copper: that cannot be told from a netlist |
| D2 | T20, T21, T30, T31 are TDK HHM1907B1 | adl5380 p13, p23: Johanson 5400BL15B050 | nothing found: 4900 to 5950 MHz, 0.8 dB at most, 50 Ω on both sides (hhm1907 p3). Its balance is ±2.5 dB and 170° to 190°, wider than a mixer likes: LO leakage and second-order products may be worse than the sheet's figures; gain is not touched (E) |
| D3 | U22.10, .9 and U32.10, .9: C2203, C2204, C3203, C3204 are 10p | adl5380 fig. 77: 100 pF | nothing (2.8 Ω) |
| D4 | U1.4, U1.5: C501, C502 are 100p; the tap is R501 115R with R502 49R9 | lmx2491 p27 fig. 14: 10 pF, a tee pad | nothing from the values. The level they set: −0.7 dBm typ against −5 to +5 dBm (p5); **−7 dBm in the stacked worst case, −9.8 dBm with the loop at its upper rail** (S) |
| D5 | U1.24 into U3: an inverting active loop filter on 9 V | lmx2491 fig. 14: passive; p10: "application specific" | the sheet is silent. It needs CPPOL = 1 (p19; the reset value is 0), V12 present, and it keeps the op amp's inputs 0.35 to 0.55 V above the lower end of their range (opa1611 p5) |
| D6 | U12.13: C1209 10p | qpa9501 p4: no capacitor | nothing; it serves FL2 (lfcn6000 p1 note 1) |
| D7 | U14: C1401, C1402, C1403 are 10p; C1404, C1405 are 100p | sky13351 p6 fig. 10: 100 pF and 33 pF | nothing |
| D8 | U2: twenty N/C pins on GND | hmc431 p4: "No Connection" | cannot tell; the sheet says no more |
| D9 | L401, L2101, L3101: 18 nH, LCSC C82917 | qpl9503 p3: Coilcraft 0402CS-18NXJL | **cannot tell**: neither part's data sheet is in the folder. At 5.8 GHz an 18 nH 0402 is near or past its self-resonance, so its type is part of the match. If it differs: gain and output match of all three amplifiers move together, by tenths of a dB to a dB or two (E) |
| D10 | U4 is used as a limiting buffer: +17.6 dBm by the small-signal sum | qpl9503 p2, p4: P1dB +19 dBm at 5.5 GHz, about +17.5 at 5.9 GHz | a level: up to 1 dB less than the sums at the top of the band; harmonics, which FL1 takes (dea2263 p3) |
| D11 | U13.8 (RF3): R1302 49R9 is an 0402 | pe42442 p3 asks only 0 VDC | **a part outside its rating** if state 11 is ever used with the amplifier on: 0.30 W at 4 dB, 0.12 W at 8 dB, 0.05 W at 12 dB (S: `work/sums.txt`; an 0402 is commonly 1/16 W, its sheet is not in the folder). The interface calls 11 "a spare throw, 50 ohm" and gives no rule for it |
| D12 | "4 dB is 250 mW" | qpa9501 p2: gain 29.5 to 36 dB at 5.8 GHz; qpl9503 p2: 18.5 dB at least; hmc431 p1: −1 dBm at least | **a level off by −9 to +6 dB** from part to part: +15 to +30 dBm at the jack with the attenuator at 4 dB (S). At the upper end the amplifier is at its compression point, asks more than U41's 1 A, and the dummy load (two 0805, 0.25 W by the interface) takes 1 W. The attenuator's setting for 250 mW is then 11 dB, not 4. The detector on U53.4 is the means to set it per board |
| D13 | J1.1, J2.1: nothing but C1303 / C1304 on the centre pin | none; J3, J4 have a diode and a 1.05 kΩ return | nothing in use. A charged antenna cable discharges into a 10 pF capacitor (rating not in the folder) and U13's RF pin (4 kV HBM, pe42442 p3) |
| D14 | U1.12, .17, .21: no pull resistors on the head | lmx2491 p22: tri-state at reset | nothing if the firmware sets them push-pull and the FPGA pulls its inputs down, as the interface asks. Set open-drain there is no high level |
| D15 | the nets `LO1_P`, `LO2_P` end on LOIN, `LO1_N`, `LO2_N` on LOIP | adl5380 p6 | nothing: both receivers alike, a half turn of I and Q |
| D16 | U23, U24, U33, U34: 3.3 nF and 536 Ω after the output resistors | ths4541: no such circuit shown | the sheet is silent; it is the interface's second high-pass |

Not differences of the board, but found on the way: the ADL5380 sheet contradicts itself twice (ENBL, p6 and p21 against
p32 table 5; output common mode with ADJ open, VS − 1.2 V on p3 against 3.2 V on p21). The board follows p6 and p21, and
couples the outputs through capacitors, so neither touches it.

## Power, clock, logic and housekeeping (second pass)

| | where | the sheet | what follows |
|---|---|---|---|
| D17 | Y1.3 drives R101 33R, R102 150R, R103 300R: 483 Ω to ground | `ot2el_50m_C5203552.pdf` p1, p4: a 15 pF load only | cannot tell the high level; expected 2.77 V or more where U6.5 wants 2.0 V and U7.2 2.04 V. Look at `XO_R` first on the bench |
| D18 | U7.4 through R701 39R to J6, no capacitor, no enable | `ti/sn74lvc1g17.pdf` p5: 24 mA recommended; p4: 50 mA absolute | nothing into a high impedance. Into 50 Ω: 28 to 37 mA while high, and DC on the jack |
| D19 | U6.3, U6.4 straight to J20.18, J20.17 | sn65lvds1 p19, p22: 100 Ω at the receiver | nothing if the digitizer terminates, as the interface says. On a bench with loose leads the swing is not what the sheet gives |
| D20 | U43.8: C4301 2u2 and C4003 4u7 behind R4003 100R | tps7a49 p16 fig. 29: 10 µF; p5, p14: 2.2 µF at least | cannot tell the margin at a full 6S pack: the capacitors' bias curves are not in the folder. Nothing at 12 V |
| D21 | U41, U42 IN: 0.7 V of headroom at V6 = 5.7 V | tps7a47 p7: figures given for 1 V or more; dropout 0.45 V at most at 1 A | regulation holds; rejection of the digitizer's converter is less under about 5.5 V at the pin (p10 fig. 16) |
| D22 | U51.1, U51.3 on the bus, straight to the header | 24aa025e48 p3: no pin more than 1 V over VCC | a rating passed in one state the interface does not exclude: head unpowered and the bus held high from the digitizer's side. The interface's rule for an unpowered head names five lines, not SDA and SCL |
| D23 | interface: "256 bytes for calibration" | 24aa025e48 p1, p9, p14: the upper half is write-protected | a sentence to correct: 128 bytes |
| D24 | U53.5, U53.7 reach 3.02 V | ads1115 p28: the reset range is ±2.048 V, the reset input pair AIN0 against AIN1 | a rule for the firmware: range ±4.096 V, single-ended inputs. The dividers read 0.8 % low |
| D25 | U6.1: 100 nF | sn65lvds1 p20: 1 nF and a large one | nothing |

## Found beside the tables

- **The shield covers SH1 to SH3 are on the board and in no order file**: not in `order/DroneSAR-C_bom.csv`, not in the
  placement file, not in `order/hand_solder.csv`, which lists J20 alone (P: `work/bomcheck.py`). If nobody buys and
  solders them the head flies without its covers.
- **5V_RX carries 0.78 A typ and 0.93 A with every maximum at once, of U42's 1 A** (S: `work/sums.txt`, the consumers'
  data sheets; the two ADL5380 are 0.44 A of it). The interface's 0.8 A agrees. U42 then dissipates 1.2 to 1.4 W at
  V6 = 6.5 V.
- R4102 (0R, on U41's 1.6 V pin) is marked not fitted on the board and is in neither order file. Fitted, U41 would be
  set to 6.6 V and 5V_PA would follow V6 less the dropout: over the amplifier's 6 V absolute maximum (qpa9501 p2) at
  the top of V6's range. Both passes checked that it is left out (P).

---

# The five likeliest reasons for a board that is dead or badly wrong on arrival

None is an error found in the netlist: no pin's strapping, no enable's sense, no DC block and no bias feed that I
traced contradicts its data sheet (the VCO's N/C pins and the parts without a sheet are the ones I could not judge).
These are the places where the margin is thin, or where the board is right only if something outside it is. Most
likely first.

**1. The loop does not lock, and nothing after it works.**
What would have to be true, any one of: (a) the firmware leaves CPPOL (R28 bit 5) at its reset value 0 with the
inverting filter R301, C303, R302, C302 around U3 (lmx2491 p19; the interface names it); (b) V12 is absent or 9V0 is
not up: U3's only supply is U43, and with V6 alone the loop has no amplifier; (c) the lock pin U1.21 is believed while
still tri-stated (p22 table 14) and the FPGA's input has no pull-down.
How to see it: U53.5 (`MON_TUNE`, 0.333 × the tuning voltage through R5311 100k / R5312 49k9) reads 0.87 V at 5650 MHz
and 1.76 V at 5925 MHz at 25 °C (hmc431 p2 plot, ±0.1 V); 0.2 V or 2.8 V and more means a rail. J5 shows the VCO
itself at about −1 dBm.

**2. The synthesizer's RF input is fed too little, and the loop hangs at its upper rail.**
The tap R501 115R / R502 49R9 / C501 100p gives U1.4 the equal of a −0.7 dBm generator at typical values, where
lmx2491 p5 asks −5 to +5 dBm. At the upper rail (VCO near 6.2 GHz, buffer gain 2.5 dB down) it is −3.4 dBm.
What would have to be true: the VCO at its −1 dBm minimum (hmc431 p1), U4 at its 18.5 dB minimum (qpl9503 p2), FL1 at
1.0 dB (dea2263 p3), together: −7 dBm in band, −9.8 dBm at the rail; and the divider no better than its guaranteed
−5 dBm. Then a start from the upper rail never comes down, while a start from the lower rail locks. Which rail the
integrator drifts to before the first write depends on the sign of U3's bias current.
How to see it: lock that depends on the power-up, `MON_TUNE` near 2.9 V when it fails. What would widen the margin
without new copper: a smaller R501 (68 Ω gives about 2.5 dB more at the pin for some 0.4 dB less everywhere else, E).

**3. All three QPL9503 stages are off their match, so every level is low together.**
L401, L2101, L3101 are "18n", LCSC C82917; the sheet's circuit (qpl9503 p3) names a wire-wound Coilcraft
0402CS-18NXJL, and at 5.8 GHz such an inductor works near or above its self-resonance, where maker and construction
decide what it is. Neither part's sheet is in the folder. U4 besides runs at its compression point (+17.6 dBm asked,
P1dB +17.5 to +19 dBm, p2 and p4).
What would have to be true: C82917 is a multilayer part with a much lower self-resonance than the Coilcraft's. Then:
the buffer's output, and with it the LO (+3 dBm typ at each balun, wanted −6 to +6: adl5380 p3), the RF input of reason
2 and the transmitter's drive all drop by the same amount, and both receivers lose gain and noise figure.
How to check before ordering: the maker and series behind C82917, its self-resonant frequency against the Coilcraft's.

**4. The transmitter is several dB from the power the settings' table promises.**
"4 dB is 250 mW" holds for typical parts (+24.7 dBm by my sum). The amplifier's gain is 29.5 to 36 dB (qpa9501 p2) and
the drive varies by −6 to +2 dB: **+15 to +30 dBm at the jack at the same setting** (S). What would have to be true for
the bad end: a U12 near 36 dB. Then at 4 dB it stands at its compression point with more than 1 W leaving the jack, U41
(1 A, tps7a47) in its current limit, the dummy load R1401 ‖ R1402 at four times its 0.25 W, and R1302 (0402), if state
11 is used, at many times its rating. Its input stays under the +5 dBm absolute maximum in every case (+1.7 dBm at
0 dB).
How to see it: U12.10 on U53.4 reads 0.68 V at +22 dBm and 0.97 V at +28 dBm at the amplifier's pin (p2, p5 plot);
set the attenuator from that, starting high.

**5. The receivers are weaker than the budget, at the three places between jack and mixer that the sheets do not
cover.** D20, D30 (ESD103-B1) sit on both receive inputs and have no data sheet in the folder: capacitance, working
voltage and polarity are unchecked. C2201, C2202, C3201, C3202 are 1.5 pF where adl5380 fig. 77 has 100 pF. The baluns
are another maker's than the sheet's.
What would have to be true: a diode of more than a few tenths of a picofarad (across a matched 50 Ω line at 5.8 GHz
0.3 pF costs 0.3 dB and 0.5 pF 0.8 dB, ahead of the amplifier, so in noise figure too: E, from 1 + (ωC·25 Ω)²), or one
that is not a bidirectional low-capacitance part at all; 1.5 pF not chosen against the balun (0.3 dB).
The result is deafness by a few dB on both channels, not a dead board.

Less likely, each named in the tables: 9V0 unsteady at a full 6S pack (D20); the oscillator's high level under its
resistive load (D17); a 5V_RX above 5.5 V from a solder bridge on U42's pins 4 or 5 (second pass); a line driven
into the unpowered head (U1.14 to .16, U1.20, U12.5, and by D22 the I2C pair).

---

# What was covered

- **Paths: 60**: P1 to P58, with P29 and P34 each two. All that the brief lists.
  **13 differ somewhere from an application circuit** (P3, P7, P11, P12, P13, P15, P17, P18, P19, P30, P50, P51, P52).
  In seven of them it is a capacitor's value or one part more, with nothing following; P15 and P17 are the 1.5 pF;
  P30 and P50 to P52 are the second pass's. A sheet is silent, or a part's sheet is missing, at one place in P2
  (the choke; the same in P15, P17), P14 and P16 (the diodes), P29a (the oscillator's load), P29b (the pair with no
  termination plugged in) and P31 (an active loop filter).
- **Ports: 487 pins** of 52 parts: 369 in sections 2.1 to 2.5, 118 in section 2.6. **Agree: 433. Differ: 24.
  Cannot tell: 30.**
  Differ: U1.4, U1.5; U12.13; U14.1, .3, .4, .5, .6; U22 and U32 pins 9, 10, 21, 22 (8); and from the second pass U7.4,
  U51.1, U51.3, U6.1, U41.15, .16, U42.15, .16. Of the 24, 13 are a capacitor's value or one part more with nothing
  following; 4 are the 1.5 pF at the mixers; 4 are the 5 V regulators' headroom against a test condition; U7.4 and the
  two EEPROM pins are a rating in one state.
  Cannot tell: the VCO's 20 N/C pins; U4.7, U21.7, U31.7 (the inductor); Y1.3; U43.8; U52.8; D20 and D30 (4).
- Every hop is from `work/walk.py`; every level from `work/levels.py` or `work/sums.py`; pad positions and distances
  from `work/pcb.py`, `work/bypass.py`.

# What was not reached

- **Passive parts' own data sheets**: none is in the folder. So no self-resonance for the 18 nH or the "RF" capacitors,
  no power rating for R1302, R1401, R1402, no bias curve for the ceramic capacitors, no voltage rating for C1303, C1304.
- **D20, D30 (ESD103-B1)**: no data sheet in the folder.
- **The copper**: line impedances, the length between each balun and its mixer, via fences, the shield walls. Only pad
  positions and distances between pads were read from the board.
- **The jacks' and shields' data sheets** (`sma-j-p-h-st-em1`, the MMCX files, `laird_*`) are in the folder and were
  not compared with the footprints.
- **The firmware and the controller**: not in the folder. Every rule the interface puts on them is taken as kept.
- **Serial timing** of the LMX2491 and the PE43711 beyond levels and edge rate; the register values.
- **Heat**, beyond the two regulators' dissipation.
- From the second pass: where the SENSE pins join the copper; which orderable the TMP1075 and the oscillator codes are.
