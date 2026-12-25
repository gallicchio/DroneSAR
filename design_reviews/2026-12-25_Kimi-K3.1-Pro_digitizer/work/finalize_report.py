#!/usr/bin/env python3
from pathlib import Path
R=Path(__file__).resolve().parents[1];p=R/'REPORT.md';s=p.read_text()
verdict='''**Do not order this revision.** Correct the 10.5 V cold-start/head-feed defects (F-01, F-06).
Either obtain signed mechanical approval for 100 × 66 mm and update the contract, or re-layout (F-04).
Add the pack-end lead fuse to the aircraft wiring before flight (F-05).
Document that USB programming also needs main input power (F-02), and require filled/capped vias.
Complete and test the absent gateware, especially ADC interleaving and head safety, before calling the board functional.
No verified pinout, FPGA-bank, DRC, or fatal high-speed-routing error was found.'''
answers='''### 1. Three likeliest reasons the first board is dead or useless

1. **Low-battery cold start:** F-01; the author's typical start is 10.7 V, above the required 10.5 V. F-06 separately leaves the head's V12 below contract at that endpoint.
2. **The FPGA design does not exist yet.** Without a valid image, and specifically AD9251 Register 0x14 interleaving plus the 0xFF transfer, only the A-side buses can work; default ADC settings leave Q1/Q2 absent. The power-sync pulses and head safety rules are also unimplemented in the supplied materials.
3. **Mechanical/integration rejection:** the board is deliberately 8 mm deeper than the current head contract (F-04). On a bench, assuming USB alone powers the programmer is a simpler way to see a dead board (F-02).

### 2. What it can do to the head or aircraft

- **Empty FPGA / while loading:** HEAD_EN and DRV_EN have local 10 kΩ pull-downs; the head's PA_EN, attenuation and switch inputs have their own 10 kΩ pull-downs. V6H therefore stays off and PA stays off. MISO/RAMP_FLAG/LOCK have 100 kΩ pull-downs. SDA/SCL have no digitizer pull-ups. VBAT_H remains connected through R706 even while V6H is off; the head contract explicitly permits that order.
- **Part failure:** U7 limits a V6H short and reports FLT. R706 limits VBAT_H current but its short-circuit energy rating is unresolved (F-06). U2 limits 3V3/GNSS/header shorts. Q1 blocks reverse battery. F1 does not protect the upstream aircraft lead (F-05).
- **Configured but wrong/malicious image:** there is no independent hardware PA_EN/TX_SEL safety interlock. A bad image can enable the head, select the forbidden 11 throw, overheat its dummy load, or drive lines at unsafe times. The head's passive pull-downs protect only before configuration. The required LOCK gating and sweep sequencing must be in gateware and tested.
- **While supplies fail:** the head's pull-downs return it to the safe state as 3V3/FPGA control disappears. V12 remains until battery removal; no hazardous reverse feed from the digitizer's SDA/SCL was found.

### 3. Can the FPGA always be loaded; can an image lock the owner out?

With **main input power**, CFG[2:0] = 010 loads master SPI ×2 from U11. J7 provides dedicated TCK/TMS/TDI/TDO, 3V3 and GND; U50 provides the same JTAG through USB. TCK has 4.7 kΩ down and TMS/TDI 4.7 kΩ up. A blank flash does not remove the JTAG route. JTAG access therefore provides a recovery path even after a bad image, although the actual flash-erase/recovery procedure was not run. Power-cycling alone simply reloads the bad flash.

With **USB alone**, nothing can be loaded (F-02). With main power removed, neither header may be driven into the FPGA. There is no PROGRAMN pin on J7, so recovery instructions must use JTAG rather than assume an external PROGRAMN button. A bad image can be unsafe while it runs, but no permanent hardware lockout was found.

### 4. Do the four channels treat I and Q alike?

The nominal schematics are identical: 10.0k/2.49k, 5.1 pF, 47 Ω, 2.2 µH and 82 pF on every channel. Both channels of each ADC must share interleaved A outputs; this is the largest functional dependency, not an analog mismatch. U21 handles I1/Q1 and U22 I2/Q2.

Measured input P/N mismatch is exactly 6.889 mm on every channel (about 0.054° at 3.6 MHz using 6 ps/mm). Output mismatch ranges from +1.168 to −5.336 mm (up to 0.041°). I1's complete input route is 22.260 mm longer than Q2's, about 0.173°. These are below the 1° requirement before component tolerances. The author's full nodal/Monte-Carlo model reports 0.004 dB and 0.017° at the 95th percentile after the four-point chopper calibration, but only physical comparison can prove it.

### 5. Noise between 150 kHz and 3.6 MHz

- **U1 at 500 kHz and U2/U3 at 1 MHz:** conduction through V6/3V3/1V1 and ground, plus magnetic/electric coupling from SW pours (39.206/6.490/6.490 mm²). The author's harmonic model gives 0.05 mV maximum at head V6 and 0.02 mV back-injection from the small converters. Once gateware locks them to 50 MHz, a 1.1 ms sweep contains exactly 550/1100 cycles, so the residual is stationary and averages with leakage. Before that lock they free-run.
- **U40's internal 1.0 V buck:** it is not synchronized to the radar clock. Its fundamental/ripple frequency is not stated in the supplied PHY datasheet; conducted ground/3V3 noise and the 6.675 mm² REG_OUT pour remain an unbounded in-band risk requiring spectrum measurement.
- **Load keying:** the 0.7 A PA step at 909 Hz is below the band, but its edges generate broadband content. The model predicts a coherent 41 mV V6 dip; the head regulators provide further rejection.
- **Digital noise:** ADC DDR, RGMII, USB and 25/50 MHz clocks are above the band fundamentally; coupling of envelopes/ground bounce is the route back into AVDD/VREF/VCM and the analog pours. Local decoupling is unusually short and ground planes are continuous.
- **Circuit noise:** the author's front-end model calculates 0.16–0.20 dB added noise over the band. That is thermal/quantization noise, not switching ripple.

No supplied measurement establishes the final in-band spectrum; the numbers above are simulations.

### 6. Too clever, missing, or likely to be cursed

The coherent switching plan and ADC interleaving save real filtering and pins, but both are easy to get wrong: SYNC6 must be a 60–100 ns pulse (never a square), the two 1 MHz enables use AC-coupled recovery networks, and the ADC needs non-default SPI setup. There is no FPGA design yet. The simulated first SYNC6 pulse reaches 3.57 V against a 3.6 V rating using an assumed 2–6 pF pin capacitance; scope-check it.

The 714 via-in-pad locations demand filled/capped manufacture. USB needs main power. The 66 mm outline conflicts with the document. Finally, procurement still needs exact inductor, crystal and capacitor ratings. Conversely, the rail test points, JTAG header, local clock input, power monitor and head-current protection are useful bring-up features.'''
checked='''- **Connectivity/footprint pads:** all 1,570 netlist nodes have same-number PCB pads; every connected pad net matches. The 179 parity messages are expected no-connect net-name differences and four mechanical extras, not copper errors. Supplied DRC: zero violations and zero unconnected items.
- **FPGA:** all 256 balls tabulated. `gen/fpga.py` reports zero assignment/bank/clock/pair errors against the manufacturer CABGA256 CSV. Configuration pulls, master-SPI flash and JTAG are present.
- **Head contract:** every J2 signal/power/ground pin agrees. Pin 1 is square and on B.Cu; east offset is 9.8 mm. Only the intentionally changed outline/offsets are a finding.
- **ADCs:** correct reference mode (SENSE low), RBIAS 10 kΩ, VREF 1 µF + 100 nF, VCM 100 nF, 1.8 V supplies and 100 Ω/AC-coupled clocks. Interleaving is explicitly accounted for, not mistaken for missing Q outputs.
- **Receiver model:** `project/read_last/digitizer_frontend.py` was run after the tables. Every check passed: 0.16 dB ripple, 61.1 dB rejection, 7.9 V full-scale input, 0.19–1.90 V overload estimate, 72° loop phase margin and all listed tolerance corners. An earlier simplified LC-only calculation was discarded because it omitted the full source/load/amplifier network.
- **Power model:** `digitizer_power.py` completed with “all ok” for its tested 12.0/16.8/25.2 V inputs: loads, stability, ripple, synchronization, head step and heat. F-01/F-06 are endpoint omissions, not contradictions of those printed cases.
- **Decoupling/thermal:** every requested supply pin measured. Worst ADC supply-cap centre distance is 2.042 mm; FPGA 1.600 mm; U40 0.500 mm. Ground returns are predominantly via-in-pad. EP via counts: U1 15, U20 4, U21 17, U22 22, U40 14.
- **High-speed routing:** continuous adjacent ground references; 33 Ω ADC and 22 Ω RGMII series resistors; both PHY 2 ns delays enabled; RGMII routing skew ≤25.1 ps. USB and MDI pair mismatches are 1.923 mm and ≤2.900 mm.
- **USB:** correct FT2232H power/core/EEPROM wiring; 93LC56B is fixed ×16 as FTDI requires. CC1/CC2 each have 5.1 kΩ down and the ESD flow-through pairs are consistent.
- **Ethernet:** correct external 3.3 V RGMII strap (CFG_EXT high, CFG_LDO = 00), RSET 2.49 kΩ, local 1.0 V regulator/inductor and reset delay.
- **Protection:** Q1/D3 reverse/gate network is oriented correctly; U7 has OVLO, soft-start, current limit and FLT. INA226 shunt polarity and monitor addresses are consistent.
- **Manufacturing geometry:** minimum via annulus 0.075 mm and minimum measured fast-track foreign gap 0.133 mm meet the stated rules. High-current zones are solid-connected.'''
unknown='''- **No FPGA/gateware source, constraints, bitstream or timing report.** Actual ADC interleaving, data capture at both edges, RGMII TX closure, 24 MB/s throughput, head LOCK gating and recovery remain to be proved by build and test.
- **No physical measurements.** Power-up/down overshoot, in-band spectra, jitter, SNR, channel matching, thermal rise, conducted/radiated EMI and overload behaviour need a populated board and the real head.
- **SYNC6 first-pulse margin.** The model's 3.57 V maximum is only 30 mV below U1's 3.6 V rating and assumes 2–6 pF pin capacitance. Measure with the final FPGA drive, temperature and supply corners; change the network if any corner exceeds ratings.
- **Mechanical fit.** The pod, screw-head model, head 3D model and thermal plate were not supplied. J3/H3's waived courtyard and the extra 8 mm need a real assembly check.
- **BOM ratings.** Exact inductor saturation/current and DCR, crystal load/ESR, ceramic DC-bias/voltage, resistor tolerance and R706 pulse/fusible rating are absent. The front-end model explicitly assumes the amplifier's second pole/output resistance and several parasitics.
- **Impedance and mask.** The quoted 99.8/89.1 Ω values come from the author's field solve and were not independently re-solved. Mask-sliver checks are disabled by zero-width rules; run the fabricator's mask/DFM check on Gerbers.
- **USB unpowered pin stress and GNSS receiver load.** Host data/reset behaviour with U50 off, and the external GNSS module's current and logic levels, need the actual devices.
- **U40 regulator noise.** Its switching spectrum and final in-band contribution need a spectrum analyser at V6H, AVDD and the ADC inputs.
- **Assembly process.** The 714 filled/capped via locations need the selected fab's via-in-pad process and an assembly drawing; no Gerber, paste, BOM or CPL outputs were supplied for a production-output review.'''
for start,end,content in [('## 1. Verdict','## 2. Findings',verdict),('## 9. Answers to the brief\'s questions','## 10. Checked',answers),('## 10. Checked and found right','## 11. Not checked',checked),('## 11. Not checked / what would settle it','## Assumptions',unknown)]:
 a=s.index(start)+len(start);b=s.index(end,a);s=s[:a]+'\n\n'+content.strip()+'\n\n'+s[b:]
s=s.replace('Pending placeholder removed: all rows below','All rows below')
p.write_text(s)
