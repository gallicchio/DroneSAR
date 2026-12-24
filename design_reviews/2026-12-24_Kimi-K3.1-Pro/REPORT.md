# DroneSAR-C rev A outside design review

Reviewed commit: `61fc7ae`. Reviewer: Kimi-K3.1-Pro via GitHub Copilot CLI 1.0.129.

## 1. Verdict

**Do not order as it is.** First fix/prove the V12 protection (F-03) and the controller-to-unpowered-head interface (F-01); then close the spur-edge convention in firmware/bench test (F-04).
The three most important findings are: SMAJ26A clamps above U43's 36 V absolute maximum; four LMX2491 inputs can exceed VCC+0.3 V while the circuit gate is blind; the published “quiet” sweep starts work under only one of two one-cycle ramp sums.
Likely dead-board causes are battery-lead overvoltage, back-powered/sequenced logic, and an open/short TX jack or direct TX-to-RX connection. Catch them respectively with a sourced surge test, an independently powered controller test, and mandatory loads/attenuators plus the stated interlocks.
All committed automated gates pass, but they do not cover these cases. F-02 is a smaller oscillator-rail evidence gap. This review was stopped at the spending cap; unfinished areas are explicitly marked below.

## 2. Findings

| ID | Severity | Confidence | Question | Title | Smallest fix |
|---|---|---|---|---|---|
| F-01 | major | verified | A2, G3 | Powered controller can overdrive unpowered LMX2491 inputs; the circuit gate is blind to it | Isolate the four lines with `Ioff` buffers, or guarantee/document tri-state until the head is powered; model the controller's independent 3.3 V domain |
| F-03 | major | verified | A1 | SMAJ26A's rated 42.1 V clamp exceeds the 36 V regulator absolute maximum it is said to protect | Re-select/prove the clamp for the real battery-lead pulse, or add a higher-voltage/active input limit |
| F-04 | major | verified arithmetic; silicon not verified | B6 | “Quiet” spur starts depend on an unresolved one-cycle ramp-edge convention | Measure the LMX2491 update edge and recompute start/period before relying on coherent spur cancellation |
| F-02 | minor | verified | A1, C4 | Oscillator supply tolerance and absolute maximum are not in its datasheet | Obtain the maker's limits or change/guarantee the rail; remove the invented ±10%/4 V model entries |

## 3. Findings in full

### F-01 — Powered controller can overdrive unpowered LMX2491 inputs

- **Severity/confidence/question:** major; verified; A2 and G3. This is a printed-limit and resting-state failure, not a claim that damage was measured.
- **Place:** `head/gen/circuit.py:352-355`, J20 pins 21/22/24/26 through R2011/R2021/R2031/R2051 (330 Ω), with R2012/R2022/R2032/R2052 (10 kΩ) to ground, to U1 pins 14/15/16/20 (`SCK_R`, `MOSI_R`, `PLL_LE_R`, `RAMP_TRIG_R`). The same error is encoded at `head/gen/lib.py:87-94`: external FPGA outputs are assigned domain `V6`, so the model turns the controller off whenever the head's V6 is off.
- **Datasheet evidence:** LMX2491 datasheet, PDF page 4, §6.1 *Absolute Maximum Ratings*: I/O input voltage is −0.3 V to **VCC + 0.3 V**. There is no rated clamp current in that table. Its VCC pins 6–8/18/19 are on `3V3_PLL`, which is zero when V6 is off.
- **Reproduction/calculation:** with the controller at 3.3 V and the head off, the unclamped resistor-divider voltage is `3.3 × 10000/(10000+330) = 3.193 V`, versus the permitted 0.3 V. If a clamp holds a pin at 0.3 V, the resistor current is `(3.3−0.3)/330 − 0.3/10000 = 9.06 mA`; that is current-limited but still outside the voltage rating and can back-power `3V3_PLL`. The committed `circuit.py` gate reports zero errors because its controller driver incorrectly uses the head's `V6` domain and is therefore silenced in the `head unpowered` state.
- **Smallest fix:** put logic with specified partial-power-down/`Ioff` isolation between J20 and the four LMX2491 inputs (and retain the safe PE43711 interface), or make controller tri-state/no-pull-up before head power an explicit, enforced interface requirement rather than relying on 330 Ω. Give the external controller its own 3.3 V model domain and add a high-drive/head-off test so the gate catches this. Merely increasing the series resistance limits current but does not make the open-circuit voltage compliant.

### F-03 — SMAJ26A's rated clamp exceeds the regulator absolute maximum

- **Severity/confidence/question:** major; verified; A1. This disproves the written claim that D2 holds the regulator below 36 V; it does not assert that every hot-plug will destroy U43.
- **Place:** `head/gen/circuit.py:66-73`, R4003/D2/C4003/C4301 and U43 pin 8; `docs/HEAD_INTERFACE.md`, “Supplies”.
- **Evidence:** the ordered part is Brightking SMAJ26A/TR13, JLCPCB C309879. Its cached catalogue entry in `tools/jlc_cache.json` gives 26 V standoff, 28.9 V breakdown and **42.1 V clamp at 9.5 A**. TPS7A4901 PDF page 5 §6.1 gives **36 V absolute maximum** on IN (35 V recommended maximum). The generator comment says the suppressor holds the regulator input under 36 V; the selected part's own rated clamp does not guarantee that.
- **Calculation/limits:** at the rated clamp point, R4003 would have to drop `42.1−Vsource` in series with 9.5 A, so this is not a prediction of 9.5 A from a 6S battery. Conversely, without the TVS's actual V/I curve and a battery-lead L/R/C pulse, there is no defensible clamp voltage at the smaller surge current either. The 100 Ω resistor limits current but cannot turn a 42.1 V rated clamp into a 36 V guarantee. C4003/C4301's 50 V rating does not repair U43's lower limit.
- **Reverse polarity (partially verified):** the unidirectional TVS is after R4003, not a series reverse blocker. U43's IN absolute minimum is −0.3 V; the TVS's actual forward voltage at the reverse-battery current was not available, so compliance in that state is also unproven rather than guaranteed by the resistor.
- **Smallest fix:** define the worst battery-lead/hot-plug waveform and choose/prove protection whose voltage at that current stays below 35 V recommended (36 V absolute) with margin, or use a higher-voltage regulator/active surge limit. Record the source and pulse test; remove the unconditional “holds under 36 V” statement until then. A different nominal TVS alone must not be substituted without repeating the standoff-versus-26 V battery check. Add/prove reverse-polarity blocking at the same time.

### F-04 — “Quiet” spur starts have an unresolved one-cycle ambiguity

- **Severity/confidence/question:** major for image quality if the wrong convention is used; the arithmetic and the datasheet ambiguity are verified, but the actual silicon update edge is **not verified**; B6.
- **Place:** `sim/boundary_spurs.py` `ramp_sum()` and `quiet_start()`; `docs/HEAD_INTERFACE.md` and `docs/BRINGUP.md` step 9b.
- **Evidence:** LMX2491 PDF page 12, Table 6 defines RAMPx_LEN and RAMPx_INC but not whether the increment applies before or after the cycle in which it is counted. The implementation sums indices 1…N. My independent `work/spur_conventions.py` evaluated both conventions: the sums are 2,291,975,350,000 and 2,291,953,125,000, a difference of 22,225,000 numerator counts.
- **Consequence:** at 110,000 phase-detector cycles per trigger, the current start 5655 MHz moves 0.377882 turns under the implemented convention but 0.053168774 under the other. The documented starts 5654.2160 and 5657.3410 MHz give 0 and 0.5 turns under the current convention, but 0.675286770 and 0.175286770 under the other; under that second convention **no exact quiet start exists** at 110,000 cycles. The cancellation claim is therefore conditional, not established arithmetic. BRINGUP 9b already acknowledges that the edge may be wrong, which is necessary but not sufficient evidence for publishing precise quiet starts as settled.
- **Smallest fix:** determine the update edge on an LMX2491 and recompute the start and trigger period before using mean-sweep cancellation; adjust the period if needed so the chosen convention has an exact in-band solution. Keep the existing thousand-sweep cable/Doppler test as a release requirement.

### F-02 — Oscillator supply tolerance and absolute maximum are not in its datasheet

- **Severity/confidence/question:** minor; verified; A1 and C4.
- **Place:** Y1 pin 4 (`VDD`) on `3V3_PLL`; `head/gen/lib.py` `xo50()` supply declaration.
- **Evidence:** the stocked YXC YSO110TR datasheet, PDF page 1, *Specifications*, states `VDD 1.8 V to 3.3 V`; it gives no ±10% supply tolerance and no absolute-maximum rating. In contrast, the model uses 1.62–3.63 V recommended and 4.0 V absolute maximum while its own citation says “maximum not found.” U44's LP5907 output has ±2% tolerance (`lp5907`, PDF page 1 and §6.5), so `3V3_PLL` can be 3.366 V before copper drop, 66 mV above a literal reading of Y1's stated 3.3 V endpoint.
- **Impact:** this is a small margin/documentation gap, not evidence of imminent damage; it does mean the blanket claim that every supply pin is within its sourced range is not established, and the circuit checker can never flag an overvoltage because it accepts 3.63/4.0 V without a source.
- **Smallest fix:** obtain YXC's allowable supply tolerance and absolute maximum and cite them, or guarantee a rail within the documented endpoint (for example, a tighter/lower nominal rail after checking LMX2491's 3.15 V minimum). Remove the unsupported 1.62/3.63/4.0 V entries until then.

## 4. Section 7 answered by number

### A1. Power
Steady-state rails, regulator straps, dropout and nominal capacitor ranges pass the independent table in §5.1, including 5.7/6.5 V V6 and 10.5/26 V V12. F-03 disproves the claimed 36 V surge guarantee, reverse polarity is unproven, and F-02 leaves Y1's rail tolerance without a maker source.
### A2. Resting state
With the header open or its inputs low/floating, PA off, full attenuation, dummy throw and chopper termination all follow the datasheets. A powered controller driving the four LMX lines while V6 is off violates its input limit and is hidden from the model (F-01).
### A3. Transmitter limits
`sim/as_laid.py` gives PA input −2.6 to −1.1 dBm at 0 dB attenuation against +5 dBm maximum; the typical-path PA/filter/switch levels are below their rated CW inputs, and the documented cold-switch sequence meets the 1 µs quiet intervals. Open or shorted TX jacks are not protected by the 6:1 VSWR stability specification and remain forbidden.
### A4. Receiver limits
At +28 dBm through 40 dB, the demodulator sees about +7.6 dBm: below its +15 dBm absolute maximum but only 0.6 dB below typical P1dB, so use 50 dB for a clean test. Direct connection grossly exceeds the mixer rating and can destroy it; the calibration injection is much smaller.
### A5. What it can do to others
TX jacks are DC-blocked and logic is 3.3 V, but F-01 is an external-device sequencing hazard and pin 40 carries 26 V beside V6. The second/third harmonic rejection is only a typical-filter estimate; no conducted harmonic/spurious-compliance measurement exists, so radiation must wait for an analyzer covering 11.6 and 17.4 GHz.
### B1. Sweeping loop
The committed model computes 252–334 kHz bandwidth and 68° margin from 1.6 mA, 620 Ω, 4.7 nF, 82 pF, 100 Ω/330 pF and the HMC431 curve, with 2.27–5.49 V tune range inside the op-amp capability. The 50,000 delayed steps give 264.9426 MHz and a 31.25 µs inverse retrace, but I did not independently re-verify every register bit.
### B2. Levels
The hand cascade supports the stated typical 0.6 W/250 mW/100 mW settings and LO/Fin windows, but it relies on typical gains, a buffer already near compression, and QPA9501 data ending at 5900 MHz. A 1–2 dB transmit error at the top of sweep would not be surprising; measurement is required.
### B3. Noise
The Friis/leakage model gives 2.9 dB quiet NF and the documented degradation with delay/power; 495 nV/√Hz at the header correctly counts both sidebands on each real output. I did not settle the ADL5380 SSB-versus-DSB convention independently, and reference phase noise is only a jitter-limit estimate.
### B4. Baseband
Values give high-pass poles near 91 and 82 kHz, a 5.58 MHz feedback pole, and 28.5 dB loaded IF gain; stability analysis reports at least 91° after the 10 pF input capacitors. Vocm is DC-open and correctly defaults near 2.5 V, not grounded; a 30 m echo is roughly 10–11 dB down through the two high-pass poles.
### B5. Calibration path and chopper
`sim/as_laid.py` computes about −67.6/−67.7 dB from TX switch to the two receive-filter inputs, and the truth table isolates that path at rest. A chopped 500 kHz tone is suitable for relative channel/I-Q amplitude and phase tracking, not an absolute calibrated power measurement; its absolute level was not independently measured.
### B6. Boundary spurs and 50 MHz harmonics
The crossings at 5700, 5800 and 5900 MHz and the phase-sum concept are sound, but F-04 shows the exact quiet starts depend on an undocumented one-cycle convention and fail under the alternative. The −40 dBc spur level and all radiated clock-harmonic levels remain unmeasured.
### C1. LMX2491, HMC431LP4E and OPA1611
Power pins, CPPOL=1/1.6 mA settings, reference amplitude, inverting active-filter topology and tuning swing are consistent with the datasheets. Reference edges around 0.5 V/ns are below the 3 V/ns noise optimum, so the noise claim remains conditional.
### C2. RF parts
QPL9503 bias/shutdown networks match the maker's EVB, QPA9501 uses its 27 Ω/5 V topology, and attenuator/switch/chopper logic and DC blocks match their truth tables. PA gain/harmonics above 5900 MHz and switch/filter losses read from curves are not guaranteed values.
### C3. ADL5380 and THS4541
ADJ open correctly selects the 5.8 GHz ADL5380 mode, and THS4541's bypassed-but-open Vocm gives a valid midsupply output common mode. Differential mapping, near-high-impedance mixer loading and feedback networks are correct; absolute echo sign remains a bench test.
### C4. Small ICs
The 0x48/0x49/0x50 I2C addresses, 4.7 kΩ pull-ups, LVDS polarity, logic pinouts and LVC `Ioff` behavior check out. F-02 is the exception: the oscillator model invents supply tolerances not present in its sheet.
### C5. Equation inputs
I independently reproduced the 9.065 V regulator divider, 2.05 Vpp reference divider, 82/91 kHz and 5.58 MHz poles, attenuator bit reversal, 40 dB abuse level and off-state resistor currents. A complete proof of every equation in every simulation was not reached.
### D1. RF lines
The committed 0.32/0.25 mm geometry, 50.6 Ω field-solved result and as-laid RF windows pass, and ground checking reports solid reference under 99–100% of RF lines. I did not complete an independent second impedance solve or re-run a 3D launch simulation.
### D2. Grounding
Ground/etch checks report zero faults, and placed-paddle extraction found nine vias for LMX/HMC/ADL/TPS7A47, 25 for QPA9501, three for QPL9503 and four for THS4541/TPS7A4901. Etch still skips four jack nets, and cavity/copper resonances are not experimentally established.
### D3. Bypassing and supplies
Supply-drop simulation reports at most 9.9 mV, and the earlier two-via bypass issue is corrected with top-side pin-to-capacitor connections. The 0.5–0.7 A PA steps are represented in the power plan, but no independent transient/PI simulation was completed.
### D4. Synthesizer corner
The serial line previously under the oscillator/loop-filter corner has been rerouted away, and the loop parts and reference network match the simulated topology. Coupling to VTUNE/LF nets was not independently solved.
### D5. Baseband pairs
All four differential pairs have correct pin order and are segregated receiver 1 on In2 and receiver 2 on In3, with ground above/below and no crossing. No connector transmission-line, skew or serial-crosstalk simulation was completed.
### D6. Heat
The rough model gives 156°C for a typical PA at 250 mW with air on both faces, but 186°C at maximum current or with top-only airflow, and 128°C with a back plate. Thermal interface mechanics and actual airflow must be treated as order requirements, not optional conveniences; no measurement exists.
### D7. DRC rules
Committed DRC has zero errors, one warning and zero unconnected, using 0.45 mm vias with 0.25 mm holes; 1091 holes attract an unpriced drilling charge. Full independent comparison of every rule, dam and Gerber job setting against JLCPCB's current limits was not reached.
### E1. Order package
The offline release generated successfully: 319 placements, 81 codes (61 Extended), estimated $1051.27 excluding drilling, with HMC431/ADL5380/HHM1907/132322 consignment and several thin-stock warnings. Every Gerber/drill/BOM line and every placement preview was not independently inspected before the stop.
### E2. End-launch jacks and rear header
SMA centre/ground pads match Amphenol's top/bottom drawing, MMCX drills match the maker's PCB pattern, and J20's back-side coordinates match the interface document. The 1.73 mm SMA slot needs written production-fit acceptance, and the selected mating-header drawing/orientation remains unproven.
### E3. Assembly
The release correctly leaves J20 and three shield frames for hand soldering and asks JLCPCB to fit/solder all four SMA ground legs on both faces. Paddle via/paste strategies were spot-checked, but full stencil, edge-clearance and placement-preview review was not completed.
### E4. Silkscreen
The board shows TX/RX power limits, supply names, SYN/CLK and back-side connector guidance; the RX label is correctly −10 dBm maximum. A complete legibility/reference-by-reference bring-up audit was not completed.
### F1. Head interface
The 40-pin table matches the netlist and the document supplies unusually detailed ramp, attenuator, ADC, clock and timing requirements. F-01, F-04 and the not-yet-selected mating receptacle must be resolved before the digitizer is fixed; its converter and anti-alias filter remain undesigned.
### F2. Bring-up
The ten steps are generally consistent with the computed rails, levels, noise and thermal limits and explicitly require loads, attenuators, fan and harmonic measurements. The first likely failures are V12 hot-plug stress, externally driven back-power, PA damage from an unloaded/short jack, or a spur start chosen with the wrong edge convention; not every expected reading was recomputed.
### G1. Right board
The two-board architecture and RF partitioning are reasonable for a first teaching radar, but the linear PA's heat and protection/interface gaps make the present package unready to order. Before purchase I would require the F-03/F-01 fixes, a defined back plate/airflow path and a frozen digitizer connector/mechanical drawing rather than adding more RF features.
### G2. Documents
Most detailed numbers agree with the scripts, and stale PLAN sections are explicitly marked as plans. The unconditional 36 V clamp statement and precise quiet-start claims are not supported (F-03/F-04); exhaustive cross-document checking was not completed.
### G3. Blind gates
The supplied fault injector found all six planted copper/ground/supply faults. F-01 demonstrates a separate blind gate: external FPGA drivers are incorrectly assigned to head V6, so head-off overvoltage disappears from the model; diode reversal, I/Q swap and regulator-strap mutation tests were not reached.
### G4. X-band transmitter (only if time remains)
Not reached; no X-band conclusion is offered.

## 5. Section 4 required independent tables

### 5.1 Every IC power/reference/enable/feedback pin

Extracted independently with `work/netlist_extract.py` (390 U/Y net nodes) and checked against the local maker PDFs, not against `lib.py`'s verdicts. Repeated references are grouped only where the pinout and connection are identical. Rail ranges are the model's stated regulator tolerances (`work/circuit.log`) less the separately reported copper drop; transient/brownout states are in §5.4. “Open” means intentionally not DC-driven, not accidentally floating.

| Reference | Pin | Datasheet pin name/function | Required range; page/table | Connected rail/net | Rail range incl. 10.5/26 V and 5.7/6.5 V cases | Verdict |
|---|---|---|---|---|---|---|
| U1 LMX2491 | 6,7,8,18,19 | Vcc (Fin buffer, LDOs, OSCin, modulator, general) | 3.15–3.45 V; abs. −0.3–3.6 V, PDF p4 §§6.1/6.4 | `3V3_PLL` | 3.23–3.37 V | Pass |
| U1 | 22 | Vcp, charge-pump supply | VCC–5.25 V; abs. 5.5 V, p4 §§6.1/6.4 | `5V_CP` from `5V_RX` through R111 10 Ω | about 4.78–5.02 V including pump-current drop | Pass |
| U1 | 13 | CE | high 1.4 V–VCC, low 0–0.6 V; I/O abs. VCC+0.3 V, p4–5 | `PLL_CE`, R112 10 kΩ to `3V3_PLL` | 0 at off; 3.23–3.37 V on | Pass when head-powered |
| U1 | 14,15,16,20 | CLK/DATA/LE/TRIG1 | same logic and VCC+0.3 V absolute limit, p4–5 | J20 through 330 Ω, 10 kΩ down | 0 when idle; external 3.3 V can remain present when VCC=0 | **F-01** |
| U1 | 9,10 | OSCin/OSCin* reference input | 0.5 Vpp to VCC−0.5 Vpp, p5 §6.6 | AC-coupled `OSCIN`, `OSCIN_N`; R101–104 | about 2.05 Vpp at REF_D; complementary terminations about 117/100 Ω | Pass on amplitude; slew only about 0.5 V/ns vs 3 V/ns noise optimum |
| U2 HMC431LP4E | 20 | VCC | 2.75–3.25 V operating; abs. 3.5 V, PDF p1 table/p3 abs. max | `3V0_VCO` | 2.94–3.06 V | Pass |
| U2 | 22 | VTUNE | 0–10 V table; abs. 0–11 V, p1/p3 | `VTUNE`, OPA1611 through R303 100 Ω | calculated 2.27–5.49 V over sweep/temperature; startup bounded by 9 V rail | Pass |
| U3 OPA1611 | 7,4 | V+, V− | 4.5–36 V total; abs. 40 V, PDF p4 §§6.1/6.3 | `9V0`, GND | 8.74–9.38 V | Pass |
| U3 | 3 | IN+ reference/common-mode | V−+2 to V+−2 = 2–7 V, p5 §6.4 | `LF_REF`, 10 kΩ/10 kΩ from `5V_CP` | about 2.39–2.51 V | Pass |
| U3 | 2,6 | IN−/OUT active loop | output within rails with light VTUNE load, p6 | `LF_IN`, `LF_OUT` | about 2.5 V virtual ground; output 2.27–5.49 V required | Pass |
| U4,U21,U31 QPL9503 | 7 | RFOUT/VDD through choke | VDD 3.3–5.25 V; abs. 7 V, PDF p2 operating/abs. max | 5V rail through 18 nH | 4.88–5.12 V (`5V_RX`; buffer uses same rail) | Pass |
| U4,U21,U31 | 1 | Vbias/current setting | maker EVB 4.3 kΩ to VDD, PDF p3 | R401/R2101/R3101 4.3 kΩ to 5 V | same 5 V topology as EVB | Pass |
| U4,U21,U31 | 5 | SD shutdown | on 0–0.63 V; off 1.17 V–VDD, p2 | GND | 0 V, always on | Pass |
| U6 SN65LVDS1 | 1 | VCC | 2.4–3.6 V; abs. 4 V, PDF p4 §§7.1/7.3 | `3V3_D` | 3.23–3.37 V | Pass |
| U7 SN74LVC1G17-Q1 | 5 | VCC | 1.65–5.5 V; abs. 6.5 V, PDF p4–5 §§5.1/5.3 | `3V3_D` | 3.23–3.37 V | Pass; input also 5.5 V tolerant/`Ioff` |
| U11 PE43711 | 2 | VDD | 2.3–5.5 V; abs. 5.5 V, PDF p2–3 Tables 1/2 | `3V3_D` | 3.23–3.37 V | Pass |
| U11 | 3 | P/S mode | high selects serial; digital −0.3–3.6 V, p3/p8 | `3V3_D` | 3.23–3.37 V | Pass; parallel pins 1,19–24 grounded as required |
| U11 | 16,17,18 | LE/CLK/SI | digital −0.3–3.6 V independent of VDD; p2–3,8–10 | `ATT_LE_R`, `SCK_R`, `MOSI_R` | 0 idle, external 3.3 V driven | Pass, including head-off voltage rating |
| U12 QPA9501 | 20 | VCC1 | 3.15–5.5 V; device abs. 6 V, PDF p2 | `PA_V1`, R1201 27 Ω from `5V_PA` | maker's 5 V/27 Ω EVB topology; about 5 V before first-stage drop | Pass at 5 V; change to 0 Ω for documented 3.4 V option |
| U12 | 19; 9,18 | VCC2; VCC3 | 3.15–5.5 V; abs. 6 V, p2 | `5V_PA` | 4.88–5.12 V | Pass |
| U12 | 5 | PA_EN | low 0–0.45 V; high 1.8 V–VCC1; 100 µA max, p2–3 | `PA_EN_R`, 330 Ω/10 kΩ | 0 idle; 3.3 V driven | Pass powered; high-after-brownout sequencing is not protected (§5.4) |
| U13 PE42442 | 16 | VDD | 2.3–5.5 V; abs. 5.5 V, PDF p3 Tables 3/4 | `3V3_D` | 3.23–3.37 V | Pass |
| U13 | 20 | VSS_EXT | GND enables internal negative generator, p3 Table 2 note 3 | GND | 0 V | Pass |
| U13 | 19,17,18 | V3/V1/V2 | V3=GND for 2-pin control; inputs −0.3–3.6 V, p3–4 | GND; `TX_SEL0_R`; `TX_SEL1_R` | 0 idle, 3.3 V driven | Pass |
| U14 SKY13351 | 4,6 | VCTL2/VCTL1 (no VDD pin) | low 0–0.2 V; high 1.8–5.0 V, PDF p2 Table 3 | `CHOP`, `CHOP_N` | complementary 0/3.3 V | Pass |
| U15 SN74LVC2G04 | 5 | VCC | 1.65–5.5 V; abs. 6.5 V, PDF p4 §§5.1/5.3 | `3V3_D` | 3.23–3.37 V | Pass; `Ioff` protects driven input while off |
| U22,U32 ADL5380 | 6,13,24 | VCC1/VCC2/VCC3 | 4.75–5.25 V; abs. 5.5 V, PDF p3 Table 1/p5 Table 2 | `5V_RX` | 4.88–5.12 V | Pass |
| U22,U32 | 7 | ENBL | grounded/open enables; high ≥2.5 V partial disable, p3/p21 | GND | 0 V | Pass, always enabled |
| U22,U32 | 19 | ADJ bias/reference | open selects 5.8 GHz mode, output CM about 3.2 V, p3 Table 1/p21 Table 4 | open with no DC connection | internal approximately 2.5 V | Pass |
| U23,U24,U33,U34 THS4541 | 5–8 | Vs+ | 2.7–5.4 V; abs. 5.5 V total, PDF p4 §§7.1/7.3 | `5V_RX` | 4.88–5.12 V | Pass |
| U23,U24,U33,U34 | 13–16,17 | Vs− and isolated EP | Vs−=0 here; EP must go to power/ground plane, p3 note/p4 | GND | 0 V | Pass |
| U23,U24,U33,U34 | 12 | PD | enable ≥Vs−+1.7 V; disable ≤Vs−+0.7 V, p7 | `5V_RX` | 4.88–5.12 V | Pass |
| U23,U24,U33,U34 | 9 | Vocm | open defaults midsupply ±40 mV; loop headroom ≥0.94 V negative/1.2 V positive, p7 | only 100 nF to GND, DC open | internal about 2.5 V, within 0.94–3.8 V | Pass; **not grounded** |
| U41,U42 TPS7A4700 | 15,16 | IN | 3–35 V; abs. 36 V, PDF p5–6 §§6.1/6.3 | `V6` | 5.7–6.5 V | Pass |
| U41,U42 | 13 | EN | 0–VIN; abs. 36 V, p5–6 | `V6` | 5.7–6.5 V | Pass |
| U41,U42 | 1,20; 3 | OUT; SENSE | 1.4–34 V; sense at output, p4–6 | `5V_PA`/`5V_RX` | 4.88–5.12 V | Pass |
| U41,U42 | 14 | NR | CNR up to 1 µF; input/output ≥10 µF, PDF p17 §8.2.2 | 1 µF to GND; two 22 µF output capacitors | 44 µF nominal output, ≥10 µF even with 50% derating | Pass; startup about 140 ms |
| U41 | 4,5,6,8,9,10,11,12 | ANY-OUT straps 6P4V2/6P4V1/3P2V/1P6V/0P8V/0P4V/0P2V/0P1V | VOUT=1.4 V+grounded increments, PDF p13–14 Eq.2/Table 1 | 3P2V via fitted R4101; 0P4V grounded; 1P6V via DNP R4102; all others open | 1.4+3.2+0.4=5.0 V; alternate 1.6+0.4 gives 3.4 V | Pass; one link only must move |
| U42 | same 8 strap pins | ANY-OUT straps | same p13–14 | 3P2V and 0P4V grounded; all others open | 5.0 V | Pass |
| U43 TPS7A4901 | 8 | IN | 3–35 V; abs. 36 V, PDF p5 §§6.1/6.3 | `V12F` after R4003 100 Ω | 10.0–26 V steady state | Pass steady state; clamp/ringing remains unverified |
| U43 | 5 | EN | 0–VIN; high ≥2.1 V, low ≤0.4 V, p5–6 | `V12F` | 10.0–26 V | Pass |
| U43 | 1; 2 | OUT; FB | VOUT VREF–33 V; FB abs. 2 V, p5–6 | `9V0`; 66.5 kΩ/10 kΩ divider | nominal `1.185×(1+6.65)=9.065 V`; model range 8.74–9.38 V | Pass |
| U43 | 6 | NR/SS | 0–10 nF; CIN/COUT ≥2.2 µF, p5 §6.3 | 10 nF; 6.9 µF nominal input, 10 µF output | within range before bias derating; effective input estimated 2.5 µF | Pass, marginal effective CIN needs bench confirmation |
| U44,U45,U46 LP5907 | 1 | IN | 2.2–5.5 V; abs. 6 V, PDF p5 §§6.1/6.3 | `5V_RX` | 4.88–5.12 V | Pass |
| U44,U45,U46 | 3 | EN | 0–5.5 V; may tie to IN, p5/p22 §7.3.5 | `5V_RX` | 4.88–5.12 V | Pass |
| U44,U46; U45 | 5 | OUT 3.3 V; OUT 3.0 V | fixed output ±2%; COUT 0.7–10 µF, PDF p1/p8 §6.6 | `3V3_PLL`/`3V3_D`; `3V0_VCO` | 3.23–3.37 V; 2.94–3.06 V; totals 6.3/1.8/5.7 µF | Pass nominal capacitance |
| U51 24AA025E48 | 6 | VCC | 1.7–5.5 V; abs. 6.5 V, PDF p3/p6 Table 2-1 | `3V3_D` | 3.23–3.37 V | Pass |
| U51 | 4,5 | A1/A0 address | grounded selects 0x50; inputs VSS−0.3 to VCC+1 V, p3/p6 | GND | 0 V | Pass |
| U52 TMP1075 | 8 | V+ | 1.7–5.5 V; abs. 6.5 V, PDF p6 §§8.1/8.3 | `3V3_D` | 3.23–3.37 V | Pass |
| U52 | 5,6,7 | A2/A1/A0 | all low selects 0x48, p14 address table; A2 abs. V++0.3 V | GND | 0 V | Pass |
| U53 ADS1115 | 8 | VDD | 2.0–5.5 V; abs. 7 V, PDF p6 §§7.1/7.3 | `3V3_D` | 3.23–3.37 V | Pass |
| U53 | 1 | ADDR | tied VDD selects 0x49; digital abs. 5.5 V, p5–6 | `3V3_D` | 3.23–3.37 V | Pass |
| U53 | 4,5,6,7 | AIN0–3 | operating GND–VDD; abs. GND−0.3 to VDD+0.3 and ±10 mA, p6 | PA_DET, VTUNE/3, V6/3, 9V0/3 through 100 kΩ/49.9 kΩ | on-state below 3.3 V; V12-before-V6 puts about 3.02 V on AIN3 with VDD=0 | On state pass; off-state clamp current about 80 µA, see §5.4 |
| Y1 YSO110TR | 4 | VDD | page 1 states only 1.8–3.3 V, no tolerance/abs. max | `3V3_PLL` | 3.23–3.37 V | **F-02: literal upper endpoint exceeded by 66 mV; maker limit missing** |
| Y1 | 1 | OE/Tri-state | enable ≥0.7VDD or open; disable ≤0.3VDD, PDF p1 | `3V3_PLL` | 3.23–3.37 V | Pass electrically, subject to F-02 rail evidence |

### 5.2 Ordered sets and differential pairs

These rows come from the exported net nodes, with passive designators checked on the rendered sheets. The ADL5380 datasheet names the differential pins but does **not** specify the sign of an FMCW echo in `I+jQ`; that remains an explicit bench measurement, not a hidden assumption of correctness.

| Path/ordered set | End-to-end connection and polarity/order | Datasheet/truth-table evidence | Verdict |
|---|---|---|---|
| Receiver 1 I pair | U22 IHI pin3→C2301/R2301→U23 IN+ pin2; ILO pin4→C2302/R2302→IN− pin3. U23 OUT+ pin10→R2331/C2331→`I1P` J20.1; OUT− pin11→R2332/C2332→`I1N` J20.2. | ADL5380 PDF p6 pin table; THS4541 PDF p3 pin table | Differential polarity is not swapped. Absolute echo sign: bench step 6. |
| Receiver 1 Q pair | U22 QHI pin16→C2401/R2401→U24 IN+ pin2; QLO pin15→C2402/R2402→IN− pin3. OUT+→`Q1P` J20.5; OUT−→`Q1N` J20.6. | same | Differential polarity is not swapped. |
| Receiver 2 I pair | U32 IHI pin3→C3301/R3301→U33 IN+; ILO pin4→C3302/R3302→IN−. OUT+→`I2P` J20.9; OUT−→`I2N` J20.10. | same | Differential polarity is not swapped. |
| Receiver 2 Q pair | U32 QHI pin16→C3401/R3401→U34 IN+; QLO pin15→C3402/R3402→IN−. OUT+→`Q2P` J20.13; OUT−→`Q2N` J20.14. | same | Differential polarity is not swapped. |
| Receiver 1 RF balanced port | U21→T20 UNBAL pin1; BAL1 pin2→C2201→U22 RFIP pin22; BAL2 pin3→C2202→U22 RFIN pin21; T20 pin4=GND. | ADL5380 PDF p22–24 Figures 77/80/81; HHM1907B1 PDF p2 top-view terminal table | Correct AC-coupled differential drive; not reversed. |
| Receiver 2 RF balanced port | U31→T30 UNBAL pin1; BAL1 pin2→C3201→U32 RFIP pin22; BAL2 pin3→C3202→U32 RFIN pin21. | same | Correct AC-coupled differential drive. |
| Receiver 1 LO balanced port | `LO_1`→T21 UNBAL pin1; BAL1 pin2→C2203→U22 **LOIN pin10**; BAL2 pin3→C2204→U22 **LOIP pin9**. | same; ADL5380 LO range −6 to +6 dBm, PDF p3 | Deliberate 180° LO inversion; valid differential drive, not a short/swap. As-laid −1.0 to +2.4 dBm passes. |
| Receiver 2 LO balanced port | `LO_2`→T31 UNBAL pin1; BAL1 pin2→C3203→U32 **LOIN pin10**; BAL2 pin3→C3204→U32 **LOIP pin9**. | same | Same deliberate inversion as receiver 1. |
| 50 MHz to synthesizer | Y1 OUT3→R101 33 Ω→R102 150 Ω→REF_D; R103 300 Ω down; C102→U1 OSCin9. C103/R104 100 Ω terminate OSCin*10. | LMX2491 PDF p3 pin table/p5 §6.6; YXC p1 | About 2.05 Vpp, within 0.5–2.8 Vpp; roughly matched source impedances. Slow-edge phase-noise risk is documented. |
| 50 MHz LVDS to header | Y1 OUT3→R101→U6 D5; U6 Y4→`CLKP` J20.17; Z3→`CLKN` J20.18. | SN65LVDS1 PDF p3 pin table/p17 truth table: Y true, Z inverted | Correct polarity and ordering; terminate 100 Ω at digitizer. |
| 50 MHz bench output | Y1→U7 A2 (non-inverting Schmitt buffer); U7 Y4→R701 39 Ω→J6. | SN74LVC1G17-Q1 PDF p3/p11 function table | Correct, non-inverted. |
| Shared serial clock/data | J20.21 SCK→R2011→U1 CLK14 and U11 CLK17. J20.22 MOSI→R2021→U1 DATA15 and U11 SI18. | LMX2491 PDF p3/p6 timing; PE43711 PDF p8–10 serial interface | Correct shared wires; 330 Ω and 10 kΩ down on each external input. |
| Independent latches | J20.24 PLL_LE→R2031→U1 LE16 only. J20.25 ATT_LE→R2041→U11 LE16 only. | LMX rising LE latches; PE43711 rising LE transfers shift register | Correct and separately controllable. |
| LMX TRIG1 | J20.26 RAMP_TRIG→R2051→U1 TRIG1 pin20. | LMX2491 PDF p3 pin table | Correct external ramp-trigger route. |
| LMX MUXout readback | U1 MUXout17→`MISO_R`→R2111 100 Ω→J20.23. | LMX2491 PDF p13 §7.3.13 | Correct; floats until push-pull readback is programmed. |
| LMX MOD flag | U1 MOD12→`RAMP_FLAG_R`→R2121 100 Ω→J20.27. | LMX2491 PDF p3 pin table | Correct net; ramp-function register settings checked under B1. |
| LMX TRIG2 lock | U1 TRIG2 pin21→`LOCK_R`→R2131 100 Ω→J20.28. | same | Correct net; lock-function register settings checked under B1. |
| Attenuator serial word | PE43711 requires eight bits, **D0 first**, value=`4×dB`; last eight clocks of a 24-bit LMX read command are used. | PE43711 PDF p7 example/p8 “LSB first”; LMX2491 PDF p13–14: R/W=1, 15 address bits, final 8 data ignored | `0x80 0x00 0x08` gives 4 dB; `0x80 0x00 0xFE` gives 31.75 dB; bit reversal is correct. Pulse both latches only after all 24 bits. |
| TX switch ordered truth set | J20.32/31→`TX_SEL1/0`→U13 V2/V1. Rest 00→RF4 `TX_LOAD`; 01→RF1 `TX_H`; 10→RF2 `TX_V`; 11→RF3 `TX_NC` (49.9 Ω load). | PE42442 PDF p4 Table 5A; V3 pin19=GND | Matches all four states. At rest PA is disabled, attenuator is maximal, and dummy/calibration throw is selected. |
| Chopper ordered truth set | CAL_CHOP→U15 two inverters: low gives VCTL1=`CHOP_N`=high, VCTL2=`CHOP`=low; high reverses them. | SKY13351 PDF p5 Table 5: 10 isolates OUT1/selects OUT2; 01 selects OUT1/isolates OUT2 | Low: U14 IN5→OUT2 499 Ω termination, receiver OUT1 isolated. High: IN5→OUT1 receiver split. Correct. |
| Housekeeping I2C | J20.33/34=SDA/SCL; R5101/R5102 4.7 kΩ to 3V3_D. U52 A2/A1/A0=000→0x48; U53 ADDR=VDD→0x49; U51 A1/A0=00→0x50. | TMP1075 PDF p14 address table; ADS1115 PDF p5 pin table; 24AA025E48 PDF p6/p8 control byte | Three unique addresses, correct bus and pull-ups; no I2C traffic during a sweep is a firmware rule. |

### 5.3 Connector and IC pin 1 / paddle orientation

Source: `work/netlist/placements.json`, extracted from the committed PCB. Coordinates are board-frame mm from the northwest corner, y south; rotations/quadrants are **top view unless explicitly back view**. NW/NE/SW/SE describe pad 1 relative to the part origin. Paddle via counts include separate board vias within the paddle (`work/ep_vias.log`). The drawings were checked at their stated top/bottom viewpoint; a rotation of a drawing is not a pin swap.

| Reference | Placed pad 1/paddle and viewpoint | Maker drawing evidence | Verdict |
|---|---|---|---|
| J1,J2 north SMA | rot 90°; centre pad1 at (10.85/28.85,2.125); two GND lands at x±2.77 on both faces | Amphenol 132322 rev D p1 **top/bottom recommended PCB**: centre 1.50×4.25 mm, grounds 1.50×3.95 mm, ±2.77 mm | Pads and outward direction match. Slot is 1.73 mm for nominal 1.57 mm board; production-fit tolerance still needs assembler acceptance. |
| J3,J4 east SMA | rot 0°; centre pad1 at (97.875,11.5/29.5); grounds y±2.77 on both faces | same p1 | Pads and outward direction match. |
| J5–J10 MMCX | all rot 0°, vertical; centre pin1 carries signal; four GND holes at (±1.27,±1.27) | BWMMCX-KE PDF p6 drawing; DL-MMCX-KE-180 p1 **PCB view**: 1.0 mm centre, four 0.84 mm grounds on 2.54/1.27 mm pattern | Pinout/drills match; correct signal nets SYN, CLK, I1P, Q1P, I2P, Q2P. |
| J20 rear 2×20 | **B.Cu**, rot 90°; pin1 (90.2,54.74), pin2 (90.2,52.2); odd row runs west along south edge, even row 2.54 mm inboard | Interface drawing/table; generic 2.54 mm pin-header numbering | Placement matches the written interface: 9.8 mm from east, 3.26 mm from south, pin2 inboard. The mating receptacle must use these same physical coordinates. Maker drawing was not supplied, so this is not independently keyed/proven against a selected digitizer footprint. |
| U1 LMX2491 | (57.2,19.4), rot 0°, pad1 NW; EP25=GND with 9×0.25 mm vias | LMX2491 PDF p3 top view/p46 land | Correct pin numbering and paddle. |
| U2 HMC431LP4E | (45.6,11.9), rot −90°, pad1 NE; EP25=GND, 9 vias | HMC431 PDF p1/p3–4 outline and pin descriptions | Correct; all N/C lands grounded as allowed and RF/DC paddle grounded. |
| U3 OPA1611 | (53.1,11.75), rot 180°, pad1 SE; no EP | OPA1611 PDF p3 SOIC top view | Correct. |
| U4 QPL9503 | (45.6,22.4), rot −90°, pad1 NE; EP9=GND with 3×0.25 mm vias | QPL9503 PDF p1 top view/p6 mounting pattern | Correct; maker's three-paddle-via pattern is present. |
| U6 SN65LVDS1 | (65.6,42.2), rot 0°, pad1 NW | SN65LVDS1 PDF p3 DBV top view | Correct. |
| U7 SN74LVC1G17-Q1 | (51.2,40.8), rot 180°, pad1 SE | SN74LVC1G17-Q1 PDF p3 SC-70 top view | Correct. |
| U11 PE43711 | (31.7,30.25), rot 180°, pad1 SE; EP25=GND with 9 vias | PE43711 PDF p28 top-view pinout/p29 bottom view and recommended land | Correct cyclic pin order and 2.75 mm paddle. |
| U12 QPA9501 | (24.0,24.6), rot 180°, pad1 SE; EP21=GND with 25×0.25 mm vias | QPA9501 PDF p1 top view/p7 **top-view** metal/via pattern | Correct; maker's 5×5 paddle-via pattern is present. |
| U13 PE42442 | (18.4,14.6), rot 180°, pad1 SE; EP25=GND with 9 vias | PE42442 PDF p3 top view/p10 bottom view/land | Correct cyclic pin order and paddle. |
| U14 SKY13351 | (98.0,20.5), rot 0°, pad1 NW; custom pad2 joins exposed centre and left ground land to GND | SKY13351 PDF p1 top view/p7 Figure 12 **top-view footprint** | Correct six-pin ordering and ground/paddle shape. |
| U15 SN74LVC2G04 | (97.2,16.6), rot 0°, pad1 NW | SN74LVC2G04 PDF p3 SC-70 top view | Correct. |
| U21 QPL9503 | (85.9,11.25), rot 180°, pad1 SE; EP9 with 3 vias | same as U4 | Correct. |
| U22 ADL5380 | (75.6,11.775), rot −90°, pad1 NE; EP25=GND with 9 vias | ADL5380 PDF p6 Figure 2 **top view**/p22 thermal instructions | Correct; maker's nine ground vias are present. |
| U23,U24,U33,U34 THS4541 | (85.6,5.8/17.6/23.8/35.6), all rot 0°, pad1 NW; EP17=GND with 4 vias each | THS4541 PDF p3 RGT **top view** and exposed-pad note | Correct pin order; isolated paddle is grounded as required. |
| U31 QPL9503 | (85.9,29.25), rot 180°, pad1 SE; EP9 with 3 vias | same as U4 | Correct. |
| U32 ADL5380 | (75.6,29.775), rot −90°, pad1 NE; EP25 with 9 vias | same as U22 | Correct. |
| U41,U42 TPS7A4700 | (14.5/32.0,41.0), rot 0°, pad1 NW; EP21=GND with 9 vias each | TPS7A4700 PDF p4 RGW **top view** | Correct pin order and paddle. |
| U43 TPS7A4901 | (21.5,47.8), rot 0°, pad1 NW; EP9=GND with 4 vias | TPS7A4901 PDF p4 DGN **top view** | Correct. |
| U44,U45 LP5907 | (62.2/55.6,30.9), rot 0°, pad1 NW | LP5907 PDF p4 SOT-23 **top view** | Correct. |
| U46 LP5907 | (61.2,43.9), rot 180°, pad1 SE | same | Correct. |
| U51 24AA025E48 | (46.8,47.4), rot 0°, pad1 NW | 24AA025E48 PDF p2 SOT-23 pin diagram | Correct. |
| U52 TMP1075 | (14.5,28.6), rot 0°, pad1 NW | TMP1075 PDF p5 DGK VSSOP **top view** | Correct. |
| U53 ADS1115 | (42.6,44.2), rot 0°, pad1 NW | ADS1115 PDF p5 DGS MSOP **top view** | Correct. |
| Y1 oscillator | (55.6,38.0), rot 0°, pad1 SW | YSO110TR PDF p2 **top view** (pin1 lower-left) and bottom-view land | Correct OE/GND/OUT/VDD ordering. |
| T20,T30 baluns | both rot 180°, pad1 NE; pin4=GND | HHM1907B1 PDF p2 **top view** and recommended land | UNBAL faces LNA; BAL1/BAL2 order matches §5.2. |
| T21,T31 baluns | both rot 0°, pad1 SW; pin4=GND | same | UNBAL faces LO input; BAL1/BAL2 order matches §5.2. |
| FL1 BPF | (48.45,26.9), rot 0°, pad1 west=`BUF_IN`; pad2=GND, pad3 east=`SYN` | DEA165538BT PDF p2 terminal drawing/p5 recommended land | Correct signal direction and ground. |
| FL20,FL30 BPF | both rot 180°, pad1 east=antenna; pad2=GND, pad3 west=LNA | same | Correct signal direction and ground. |
| FL2 LFCN-6000+ | (18.65,20.1), rot 90°, pad1=`PA_F`, pad3=`TX_SW`, pads2/4=GND | LFCN-6000+ PDF p1 pin-connection drawing | Correct. |
| D1,D2 TVS | pad1 cathode=`V6`/`V12F`; pad2 anode=GND; D2 rot 180° | generator's SMA convention; no stocked-part drawing in the provided datasheet set | Net polarity is correct **if** the ordered part follows SMAJ cathode-band/pad1 convention; maker-specific orientation is not independently closed. |
| D20,D30 ESD | pad1=`ANT_R1/R2`, pad2=GND; rotations ±90° | Infineon TSLP-2 footprint; maker drawing not present | Placement/net mapping recorded; orientation and electrical bidirectionality could not be independently verified from a supplied maker sheet. |

### 5.4 Autonomous and abuse states

These are topology/limit checks, not measured survival tests. “Safe at rest” means no intentional PA drive and the dummy throw selected; it is not a claim that residual VCO feedthrough was measured.

| State | RF pins, controls and supplies | Consequence and evidence | Verdict |
|---|---|---|---|
| V12 before V6 | U43/OPA1611 and 9 V monitor come up; U1/U2, all 5 V/3.3 V logic, PA, attenuator and switches remain off. PA_EN is held low by 10 kΩ. | No RF source is powered, so no intentional transmission. U53 AIN3 receives `9.065×49.9/(100+49.9)=3.017 V` through a 33.3 kΩ Thevenin source while VDD=0. Clamp current at 0.3 V is about 82 µA, below ADS1115's ±10 mA absolute rating (PDF p6), but above its VDD+0.3 voltage endpoint. | Functionally off; minor formal off-state voltage-limit exception. No damage predicted at 82 µA; record rather than claim every pin is strictly within voltage limits. |
| V6 before V12 | Both 5 V rails and LP5907 outputs rise (about 140 ms with 1 µF NR); VCO/buffer and synthesizer are powered, 9 V/OPA is off. PA_EN=0, TX_SEL=00, attenuator wakes at 31.75 dB, chopper selects its 499 Ω termination. | VTUNE has DC paths through the loop-filter resistors/LMX CP node and 330 pF to ground; its exact brownout voltage is not proven. PA is disabled and output is on dummy load. | Resting RF state is correct; residual VCO leakage is unmeasured. |
| V6 at 5.7 V minimum, then falling under load | At 5.7 V, 5 V regulation has ≥0.7 V before dropout; RX load about 0.83–0.88 A and PA worst about 0.85 A remain within the TPS7A4700's 1 A operating rating. Below regulation, all rails and logic thresholds degrade together. | TPS7A4700 PDF p6/p17 dropout scales with current; no exact whole-board brownout threshold is guaranteed. The digitizer's documented LOCK→PA_EN hardware gate must remove drive as LOCK collapses; the head alone has no brownout comparator. | Pass at 5.7 V. Below that, safe only with the required external gate/firmware; not an independent hardware interlock. |
| Header unplugged with power on | Nine incoming controls have 10 kΩ down: PA_EN=0, TX_SEL=00, CAL_CHOP=0, serial/latches/trigger=0. PE43711 powers at 31.75 dB; U13 selects RF4 dummy; U14 isolates receivers. MISO/RAMP_FLAG/LOCK are open. | PE43711 PDF p8 power-up settings; PE42442 Table 5A; SKY13351 Table 5 | Safe rest state verified. |
| Controller in reset, lines floating or low | Same pull-down state. Controller inputs need their own pull-downs for the three floating LMX outputs. | Same; HEAD_INTERFACE explicitly specifies the external pull-downs | Safe rest state verified. |
| Controller outputs high while head V6 is off | External 3.3 V remains on SCK/MOSI/PLL_LE/RAMP_TRIG while U1 VCC=0. PA_EN may still be low independently. | Open-circuit pin voltage is 3.193 V against U1's VCC+0.3=0.3 V limit; estimated clamp current 9.06 mA/line. | **F-01 major.** Printed limit exceeded and back-power possible; circuit gate misses it. |
| PA_EN high with a transmit jack open | QPA9501 enabled, selected antenna port sees an open circuit; no isolator. Attenuator setting determines drive. | QPA9501 PDF p2 guarantees stability only at VSWR=6:1 all phases for +28 dBm, not survival at infinite VSWR. | Unsafe/forbidden; open-circuit damage is possible, not proven. Load both TX jacks before enable. |
| Transmit jack shorted | Selected antenna port sees a short; no isolator. | Same evidence; short-circuit survival is not specified. | Unsafe/forbidden; do not enable. A shorted-cable test is not supported by this rev A. |
| +28 dBm TX jack to RX jack through 40 dB | RX jack −12 dBm; after about 20.0 dB net LNA/filter/balun gain, ADL5380 RF input about +7.6 dBm. | ADL5380 PDF p3/p5 at 5.8 GHz: P1dB +8.2 dBm typical, absolute RF input +15 dBm. Only 0.6 dB below typical compression; extrapolated output about 1.5 V peak exceeds its approximately 1 V peak linear level plan. | Absolute input maximum is not exceeded, but linear operation is not assured. Use ≥50 dB for a clean sweep test. |
| +28 dBm TX jack directly to RX jack | RX jack +28 dBm; demodulator input after LNA/balun is tens of dBm, far beyond +15 dBm absolute maximum. | QPL9503 input +30 dBm absolute is nearly reached; ADL5380 +15 dBm is grossly exceeded. | Damage expected; explicitly forbidden by BRINGUP. Not a protected abuse state. |

## 6. What was checked and found right

- **Committed gates:** `head/build.py --checks` passed: 333 parts/196 nets, zero circuit errors, 40/40 interface pins, zero DRC errors (one warning), zero unconnected, zero ground/etch/as-laid failures. Output: `work/build_checks.log`.
- **Independent pin/power/orientation extraction:** 333 components, 232 netlist nets and 390 U/Y nodes were parsed directly from KiCad's netlist; every IC supply/reference/enable/feedback group is in §5.1. Placed pads and maker pinouts are in §5.3; no wrong IC pin 1, paddle polarity, balun terminal or baseband differential order was found.
- **Regulators and logic:** TPS7A4700 straps produce 5.0 V (and 3.4 V with the single moved link), TPS7A4901's 66.5/10 kΩ divider gives 9.065 V nominal, LP5907 rail capacitances are 6.3/5.7/1.8 µF, and all three I2C addresses are unique. PE43711's 4 dB/31.75 dB byte order, PE42442's four throws and SKY13351's resting termination are correct.
- **RF/baseband:** as-laid LO, Fin and PA-input levels fit their windows; LO polarity inversions are valid differential drive. IF networks have the intended poles and 10 pF stabilization capacitors; the model reports at least 91° margin.
- **Layout checks:** ground check found zero faults and etch found zero failures after removing 0.04 mm per edge; all six supplied planted faults were caught. Paddle via counts match or exceed the relevant maker patterns, and supply drops are at most 9.9 mV.
- **Release:** the offline manufacturing release completed with value/package/rating/land checks and $1051.27 estimated cost before the separately charged drilling. It correctly identifies consigned parts, hand-soldered parts and the rear connector.
- **Prior reviews:** after completing all four independent tables I read the three earlier reviews and Response 5 onward. Their earlier findings were not copied into the new findings table; F-01 through F-04 are additional issues or quantifications from this run.

## 7. What could not be checked

- **Surge/reverse protection:** no network and no SMAJ26A maker PDF or measured battery-lead waveform was available. Use the Brightking datasheet's V/I curve, a hot-plug/reverse-polarity fixture, and oscilloscope measurements at V12 and V12F. This is why F-03 is a rating failure rather than a prediction of failure on every insertion.
- **Silicon ramp behavior:** no LMX2491 hardware was available. Measure ramp-update/readback/lock edges and thousand-sweep Doppler lines on the first board to settle F-04.
- **RF reality:** nothing is built. Use a VNA for launches/baluns/filters, a phase-noise analyzer for Y1/PLL, and a spectrum analyzer covering at least 18 GHz for PA harmonics. PA gain at 5920 MHz, switch losses, shield isolation, clock harmonics and actual calibration level remain unmeasured.
- **Thermal/mechanical:** `sim/thermal.py` is a lumped estimate. Use thermocouples/IR with the actual fan, stacked digitizer, back plate and maximum-current PA; dry-fit SMAs and the mating header before production.
- **Baseband stability:** TI's SPICE model is known not to represent the relevant plateau; use a high-bandwidth oscilloscope/spectrum analyzer for the specified 600–900 MHz oscillation check and ADC loading/common-mode tests.
- **Layout/manufacturing completeness:** no new 3D field solve, connector transmission-line/crosstalk simulation, full Gerber-by-Gerber diff, JLC placement preview or every-rule comparison was completed. Required tools are openEMS/KiCad DRC plus the assembler's production-file review.
- **Digitizer and system:** the ADC, anti-alias filters, FPGA logic, GNSS, antennas, aircraft EMI and regulatory authorization do not exist or were outside this board's available evidence. No X-band G4 review was reached.
- **Stoppage:** the spending cap stopped further independent calculations and fault mutations. Sections marked “not reached” must not be read as passing checks.

## 8. Publishing concerns and unsupported claims

No project data was uploaded or sent to a third party, and no network was available. The report cites only maker page/table numbers and calculated results; temporary datasheet text/rendered pages were removed from the review directory. No personal site, callsign, credentials or private-board identity is included.

The README correctly says nothing is ordered, built or measured, so “checked circuit” must not be read as proven hardware. Specific unsupported claims are the generator's statement that D2 holds U43 under 36 V (F-03), precise quiet-start frequencies without a proven ramp edge (F-04), every-pin-in-range language while Y1 lacks a supply tolerance (F-02), typical-only PA/harmonic/filter performance, 38 dB shield isolation, and thermal survival without a defined mechanical implementation. Amateur spurious-emissions compliance is not demonstrated by LFCN-6000+ typical rejection alone.

## 9. Commands, scripts and patches

1. Read `design_reviews/DESIGN_REVIEW_PROMPT.md` in full.
2. Recorded the reviewed commit with `git -C ~/pcbs/DroneSAR log -1 --format='%h %ci %s'`.
3. Created `RUN.md` and this report skeleton before design inspection.
4. Cloned commit `61fc7ae` into `project/`, linked the read-only datasheets, copied the two offline JLCPCB caches, and redirected all temporary files to `work/big/tmp/`.
5. Read `README.md`, `AGENTS.md`, `PLAN.md` sections 2–6, `docs/SYSTEM.md`, `docs/HEAD_INTERFACE.md`, `docs/LAYOUT.md`, `docs/BRINGUP.md`, and `docs/PARTS.md` in the required order; rendered and inspected all eight circuit sheets and began reading `head/hardware/checks/netlist.net`.
6. `python3 head/build.py --checks` — passed all committed gates: 333 parts, 196 nets, zero circuit errors, stable-baseband model, 40 interface pins, zero DRC errors (one warning), zero unconnected, zero ground/etch/as-laid failures. Full output: `work/build_checks.log`. This validates only what those scripts encode, not the independent datasheet review.

7. `python3 head/gen/circuit.py`, `python3 sim/system_budget.py`, `python3 sim/level_plan.py`, and `python3 sim/if_stability.py` — outputs in `work/circuit.log`, `system_budget.log`, `level_plan.log`, and `if_stability.log`.
8. Ran the EM tools sequentially with four threads and low priority: `tools/ground_check.py`, `tools/etch_check.py`, `sim/supply_drop.py`, `sim/as_laid.py`, `sim/thermal.py`, `sim/pll_sweep.py`, `sim/boundary_spurs.py`, `sim/can_modes.py`, `sim/notch.py`, and `tools/prove_checks.py`. Combined output: `work/em_checks.log`.
9. `python3 tools/plot_layers.py` and `python3 head/mfg/make_release.py` — outputs in `work/plot_layers.log`, `work/make_release.log`, and the clone's `head/build/pdf/` and `head/mfg/release/`.
10. `work/netlist_extract.py` — standard-library S-expression parser; produced `work/netlist/components.json`, `nets.json`, `components.tsv`, and `ic_pins.tsv` directly from `netlist.net`.
11. `work/placement_extract.py` and `work/via_extract.py` (KiCad 10 `pcbnew`) — produced `placements.json` and `vias.json`; derived `work/connectors.log`, `ic_orientations.log`, `ic_paddles.log`, and `ep_vias.log`.
12. `work/page_map.py` — mapped already extracted datasheet evidence to PDF pages; `datasheet_pages.log` and `package_pages.log`. Temporary datasheet text/images were deleted after use and are not part of the publication.
13. `work/spur_conventions.py` — independently evaluated both ramp-index conventions; `spur_conventions.log`. `spur_periods.log` and `spur_robust_period.log` record the follow-on trigger-period arithmetic.
14. Inspected the previously committed schematic/layer renders and generated release reports, then read `docs/reviews/` and `CLAUDE_CODE_CHAT.md` Response 5 onward only after §§5.1–5.4 were complete.

No source-tree edits or proposed patch were made: `patches/` is intentionally empty. The clone was used only for generation and inspection; the main repository was never modified. The run stopped at the spending cap before the remaining independent calculations and mutations, and this report was finalized from the established evidence on resume.
