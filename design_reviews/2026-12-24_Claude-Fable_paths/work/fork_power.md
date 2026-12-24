# Power, housekeeping, clock distribution and logic

Scope of this part: U41, U42 (TPS7A4700), U43 (TPS7A4901), U44, U45, U46 (LP5907), D1, D2, U51 (24AA025E48), U52 (TMP1075),
U53 (ADS1115), U6 (SN65LVDS1), U7 (SN74LVC1G17-Q1), U15 (SN74LVC2G04), Y1 (50 MHz oscillator), D20, D30 (ESD103-B1).

How each statement is marked:

- **[S]** a script showed it. Walker output: `work/walks/31_clock_dist.txt`, `32_i2c.txt`, `33_adc_inputs.txt`, `34_supplies.txt`,
  `35_logic.txt`, `36_rails_depth0.txt`. Pins and nets: `work/ports.txt`, `work/nets.txt`. Board: `work/fork_fp.txt`, `work/fork_pads.txt`,
  `work/fork_dist.txt` (from `board/DroneSAR-C.kicad_pcb`). Arithmetic: `work/fork_calc.txt` (from `work/fork_calc.py`).
- **[R]** read in the data sheet named, with page.
- **[E]** an estimate of mine; no data sheet in the folder carries it.

Data sheets used (all under `project/datasheets/`): `tps7a47_C114839`, `tps7a49_C16430`, `lp5907_C182423`, `smaj7a_C266335.pdf`,
`smaj26a_C309879.pdf`, `24aa025e48_C129895`, `tmp1075_C2864807`, `ads1115_C2651328`, `sn65lvds1_C465731`, `ti/sn74lvc1g17.pdf`
(SN74LVC1G17-Q1, rev. E), `ti/sn74lvc2g04.pdf` (rev. O), `ot2el_50m_C5203552.pdf`. The last one's `.txt` is empty and the PDF has no
text layer: it was read as pictures (`work/fig/fork_ot2el-*.png`). It is YXC's family sheet "YSO110TR Wide Voltage", four pages; it
does not decode an ordering code, so which stability grade C5203552 is cannot be told from it. The two TI logic sheets and the two
suppressor sheets were converted with `pdftotext -layout` into `work/fork_txt/`.

**No data sheet for the ESD103-B1 (D20, D30, LCSC C535146) is in the folder** [S: `ls`, and `grep -il esd103` over every `.txt`].
The ESD sheets that are there (`esd8011`, `pesd5v0r1bsf`, `tpd1e0b04`, `pgb1010402`) are other parts.

A note on the walker: started on a pin that sits on a rail it runs through the whole board (145 kB), because a two-pin part from a
rail to a signal node counts as a series part there. Rail pins were therefore walked with `--depth 0`, which lists the node only.

## A. Table 1: the paths, hop by hop

### A1. Y1 output to the LVDS driver and the buffer (walk `31_clock_dist.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees in topology and order |
|---|---|---|---|---|---|
| XO (Y1.3 OUT) | R101 33R to XO_R [S] | none [S] | A CMOS square wave from Y1, fed from 3V3_PLL. The sheet gives VOH 90 % of VDD minimum (2.97 V) and VOL 10 % maximum **for a 15 pF load** (ot2el p1, "Output Load 15 pF") [R]. Mean about 1.5 V | DC | Test circuit, ot2el p4: OUT to 15 pF and nothing else [R]. Here the first part from the pin is a series 33R, and behind it a resistive path of 450 ohm to ground (next row) plus two gate inputs. **Differs: a resistive load is not in the sheet**, which gives no output current, so VOH under this load cannot be told. |
| XO_R | R102 150R to REF_D; behind it R103 300R to GND and C102 100n to U1.9 (the parent's branch) [S] | none on this node; pins U6.5 D and U7.2 A [S] | High level = VOH x 450/483: 2.77 V with VOH at its 2.97 V minimum, 3.07 V with VOH = 3.3 V; low about 0 [S calc]. From Y1 through R101 | DC. The path to ground is 33 + 150 + 300 = 483 ohm: 6.1 to 6.8 mA while the output is high, 3.1 to 3.4 mA mean [S calc]. Capacitive load: U6 3 pF (sn65lvds1 p5, Ci), U7 4.5 pF (sn74lvc1g17 p6, CI) [R], plus copper [E a few pF] | SN65LVDS1: D is an "LVTTL input", VIH 2 V minimum, VIL 0.8 V maximum (p4, 7.3) [R]: 2.77 V agrees. SN74LVC1G17-Q1: VT+ at most 2.04 V and VT- at least 0.77 V at VCC 3 V (p6, 5.5) [R]: agrees. Neither sheet draws a source for its input; nothing to compare in order. |

### A2. LVDS driver to the header (walk `31_clock_dist.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CLKP (U6.4 Y to J20.17) | none: pin to pin [S] | none [S] | Common mode 1.125 to 1.375 V, from the driver's own loop, **given with 100 ohm between the legs** (sn65lvds1 p5, 7.5, VOC(SS)) [R] | DC. No part of any kind on the pair on this board | Figure 18, p19 (point to point) and 10.2.1.2.7, p22: one 100 ohm resistor across the pair, "as close as possible to the receiver" [R]. Here the resistor is not on the head; the interface document puts it at the digitizer. **Agrees if the digitizer has it.** With nothing plugged in the pair is unterminated: the sheet gives a supply current for "no load" (p5: 2 mA typical, 4 maximum) and says the output stage is a pair of 3.5 mA current sources (p15, 9.3.1.5) [R], but gives no output voltage for that state. It is not a forbidden state; how large the 50 MHz swing on pins 17 and 18 then is, the sheet does not say. |
| CLKN (U6.3 Z to J20.18) | none [S] | none [S] | as CLKP | DC | as CLKP. Y is the non-inverting output (p3, pin table) [R] and goes to CLKP: polarity agrees with the interface document's pin 17 and 18. |

### A3. Buffer to the clock jack (walk `31_clock_dist.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner or reactance at 50 MHz | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CLK_Y (U7.4 Y) | R701 39R to CLK_J [S] | none [S] | Square wave 0 to 3.3 V from U7 (VCC = 3V3_D); mean 1.65 V | DC | Figure 8-1, p10: a bare buffer; the text asks only that load current stay under IO max (p10) [R]. A series resistor at the output is not drawn and not forbidden. |
| CLK_J (J6.1) | none | none; J6.2 on GND [S] | Open jack: the same 0 to 3.3 V. Into 50 ohm at the far end of a cable: 1.4 to 1.85 V peak to peak, and U7 gives **28 to 37 mA** while high (driver taken as 29 to 0 ohm) [S calc] | DC, no blocking capacitor: an instrument with a 50 ohm input sees 0.7 to 0.9 V of DC | SN74LVC1G17-Q1 recommended operating conditions, p5: IOH at most -24 mA at VCC 3 V; absolute maximum +-50 mA continuous (p4, 5.1) [R]. **Differs when the jack is loaded with 50 ohm: over the recommended current, under the absolute maximum.** Into a high-impedance input (what the interface document names) it agrees. |

### A4. I2C (walk `32_i2c.txt`)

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

### A5. The slow ADC's inputs (walk `33_adc_inputs.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| PA_DET (U53.4 AIN0; also U12.10 DET) | none: the detector pin is on the node [S] | R1204 27k4 to GND, C1208 220p to GND [S] | Whatever U12's DET pin gives into 27k4 (the parent's part). The ADC allows GND to VDD = 3.3 V (ads1115 p6, 7.3) [R] | DC. 27k4 with 220p alone is 26 kHz; the true corner is higher by the detector's own output resistance in parallel | ADS1115 9.3.2, p16: the input looks like 3 to 10 Mohm common mode and 0.7 to 22 Mohm differential, by range (p7) [R]. Against 27k4 or less: an error under 1 %. Agrees. |
| MON_TUNE (U53.5 AIN1) | R5311 100k to LF_OUT (U3.6) [S] | R5312 49k9 to GND, C5311 100n to GND [S] | 0.3329 x LF_OUT [S calc]: 1.83 V at 5.5 V, **3.02 V if the op amp is at its 9 V rail** | DC. Low-pass 48 Hz (33.3 k with 100n) [S calc] | ADS1115 p15, equation 3: keep the pin between GND - 0.3 V and VDD + 0.3 V [R]: 3.02 V under 3.3 V, agrees. 9.3.2, p16: "for sources with high output impedance, buffering may be necessary" [R]: the 33.3 k source against 4.3 Mohm (range +-4.096 V) reads **0.8 % low**, against 2.7 Mohm (+-2.048 V) 1.2 % low [S calc]. A gain error to calibrate, not a fault. |
| MON_V6 (U53.6 AIN2) | R5321 100k to V6 (the walker lists it as a shunt to the rail V6) [S] | R5322 49k9 to GND, C5321 100n to GND [S] | 1.90 V at 5.7 V, 2.16 V at 6.5 V [S calc] | DC, 48 Hz | as MON_TUNE: agrees |
| MON_9V (U53.7 AIN3) | R5331 100k to 9V0 [S] | R5332 49k9 to GND, C5331 100n to GND [S] | 3.02 V at 9.07 V [S calc] | DC, 48 Hz | as MON_TUNE: agrees, **but only in the +-4.096 V or +-6.144 V range**: the default +-2.048 V (p28, Config register, PGA = 010) clips it. A rule for the firmware, as is the input selection: the default is AIN0 against AIN1 (p28, MUX = 000), not one input against ground. |

With V12 present and V6 absent (no order is asked of the two): 9V0 is up, 3V3_D is at 0 V, and AIN3 and AIN1 stand over VDD + 0.3 V.
The current into each pin's protection diode is then 9.07 V / 100 k = 91 uA at most [S calc], against the 10 mA continuous of the
absolute maximum table (ads1115 p6, "Input current, continuous, any pin except power supply pins") [R]; p15 names exactly this
remedy, series resistance. Within the rating. It feeds some 0.2 mA into the dead 3V3_D rail.

### A6. V6 to the two 5 V regulators (walks `34_supplies.txt`, `36_rails_depth0.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| V6 (J20.37, 38, 39; U41.15, 16 IN and U41.13 EN; U42.15, 16 IN and U42.13 EN) | none: header pins, regulator inputs and enables are one node [S] | D1 SMAJ7.0A, cathode here, anode on GND; C4001 22u 16V, C4002 22u 16V, C4101 10u 16V (5.7 mm from U41), C4201 10u 16V (5.7 mm from U42) to GND; R5321 100k to MON_V6 [S; distances S dist] | 5.7 to 6.5 V from the header (interface document) | DC | tps7a47 Figure 24, p16: 10 uF from IN to GND, EN on IN; pin table p4: at least 1 uF, 10 uF recommended, "if enable is not required, tie EN to IN" [R]. Agrees in topology and order (capacitor at the pin, nothing in series). D1: stand-off 7.0 V, breakdown 7.78 to 8.60 V at 10 mA, at most 200 uA at 7 V, clamps at 12.0 V at 33.3 A; band is the cathode (smaj7a p1, p2 table) [R]: agrees with 6.5 V. |
| 5V_PA (U41.1 and .20 OUT, U41.3 SENSE; U12.9, .18, .19) | none between regulator and amplifier pins; R1201 27R to PA_V1 (U12.20) is the parent's [S] | C4102 22u 10V (5.7 mm), C4103 22u 10V (5.1 mm), C1204 10u 16V (14.9 mm), C1206 10u 16V (22.9 mm), C1203 100n; C1205 220p + R1202 2R and C1207 220p + R1203 2R (the parent's) [S] | **5.0 V**: 1.4 V + 3.2 V (pin 6 grounded through R4101 0R) + 0.4 V (pin 10 on GND), tps7a47 p13 equation 2 and Table 1; Table 2, p14, row "5" [R; S calc] | DC | Figure 24, p16: 47 uF at OUT, SENSE to the load; pin table p5: at least 10 uF, 47 uF "highly recommended" [R]. Here 64 uF nominal [S]; what is left of it at 5 V of bias is not in any sheet in the folder [E: more than 10 uF]. Agrees. |
| SET32_41 (U41.6 3P2V) | none | R4101 0R to GND [S] | 0 V | DC | p4: "do not connect any voltage other than GND to this pin" [R]: a 0R to GND agrees. |
| SET16_41 (U41.8 1P6V) | none | R4102 "0R DNP" to GND [S] | floating: R4102 is not fitted. It carries the attribute `dnp` on the board and is in neither the BOM nor the placement file [S: fork_fp.txt; grep of `order/*.csv`] | - | p4: "if not used, leave this pin floating" [R]: agrees. Fitted, it would ask for 6.6 V [S calc]. |
| NR_41 (U41.14) | none | C4104 1u to GND (4.2 mm) [S] | Equal to the output, 5 V, in ANY-OUT use (p7, VNR) [R] | - | p4: at least 10 nF, 1 uF recommended [R]: agrees. Start-up is then about 65 ms (Figure 21, p11, with 1 uF) [R]. The capacitor's voltage rating is not in the netlist or the BOM: cannot tell that it is over 5 V. |
| 5V_RX (U42.1 and .20 OUT, U42.3 SENSE, and 74 more pins) | none between regulator and loads; R111 10R to 5V_CP, the bias resistors and chokes of the three QPL9503 are the parent's [S] | C4202 22u 10V (5.7 mm), C4203 22u 10V (5.1 mm), ten of 1u, and the 100n and 100p at each chip [S] | **5.0 V**: 1.4 + 3.2 (pin 6 on GND) + 0.4 (pin 10 on GND) [R; S] | DC | as 5V_PA: agrees |
| NR_42 (U42.14) | none | C4204 1u to GND [S] | 5 V | - | as NR_41 |

### A7. V12 to the 9 V regulator (walks `34_supplies.txt`, `36_rails_depth0.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled; corner | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| V12 (J20.40) | R4003 100R (0603) to V12F [S] | none [S] | 10.5 to 26 V from the header | DC | not in the regulator's sheet: a resistor before the input capacitor |
| V12F (U43.8 IN, U43.5 EN) | none | D2 SMAJ26A, cathode here; C4003 4u7 50V (7.4 mm from U43); C4301 2u2 50V (5.2 mm) [S; S dist] | V12 less 0.5 to 0.6 V at 5 to 6 mA: 9.9 to 10.0 V at the least [S calc] | DC. Low-pass with R4003: 231 Hz at the nominal 6.9 uF, 531 Hz if 3.0 uF is left under bias [S calc] | tps7a49 Figure 29, p16: 10 uF at IN, EN on IN; p5 (6.3): CIN minimum 2.2 uF, nominal 10; p14 (9.1.3): stable from 2.2 uF [R]. **Differs in value: 6.9 uF nominal, and less at 25 V.** The interface document's own "300 to 600 Hz" means 5.3 to 2.7 uF; the minimum is 2.2. The capacitors' bias curves are not in the folder: cannot tell the margin at a full 6S pack. D2: stand-off 26.0 V, breakdown 28.90 to 31.90 V at 1 mA, 42.1 V at 9.5 A, 1 uA at 26 V (smaj26a p3 table) [R]: the interface document's figures agree with the sheet. |
| 9V0 (U43.1 OUT; U3.7 V+) | none | C4302 10u 25V (5.6 mm), C306 100n; R4301 66k5 and C4304 10n to FB_9V; R5331 100k to MON_9V [S] | **9.07 V**: 1.185 V x (1 + 66.5/10), tps7a49 p14 equation 2 with VFB of p6; 9.00 to 9.27 V over the reference's 1.176 to 1.212 V [R; S calc] | DC | Figure 29, p16: 10 uF at OUT [R]: agrees. Headroom at V12 = 10.5 V: 0.83 to 0.93 V [S calc]; dropout 260 mV typical at 100 mA (p6) [R]; the accuracy figures are for 1 V or more (p6, conditions). |
| FB_9V (U43.2) | none | R4301 66k5 to 9V0, C4304 10n to 9V0, R4302 10k to GND [S] | 1.185 V (p6, VFB) | - | Figure 29: R1 from OUT to FB with CFF 10 nF across it, R2 from FB to GND [R]: agrees in topology and order. R2 at most 237 k (p5); 118 uA through the divider against 5 uA asked (p6 note 2) [S calc]. FB absolute maximum 2 V (p5). |
| NR_43 (U43.6) | none | C4303 10n to GND (4.6 mm) [S] | 1.19 V (p6 note 1: VREF is measured at this pin) | - | Figure 29: 10 nF [R]: agrees. Soft start 14 ms (p12, equation 1) [S calc]. |

### A8. 5V_RX to the three small regulators (walk `36_rails_depth0.txt`)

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
| 5V_RX | U42 | U22, U32, U23, U24, U33, U34, the three QPL9503, 5V_CP through R111, U44, U45, U46 | the interface document's 0.8 A with the amplifier asleep is nearly all U42's: about 80 % of its 1 A. **The parent's sum of the consumers' data sheets has to stay under 1.0 A.** |
| 3V3_PLL | U44 (250 mA, lp5907 p5) | U1, Y1, R112 | Y1: 12 mA at most with 15 pF (ot2el p1, 41 to 54 MHz, 3225, 3.3 V) [R] plus 3.1 to 3.4 mA into the resistors [S calc]; U1 is the parent's |
| 3V0_VCO | U45 | U2 | 27 mA typical (hmc431 p1, read by the parent) |
| 3V3_D | U46 | U6, U7, U11, U13, U15, U51, U52, U53, pull-ups | U6 5.5 mA typical, 8 maximum into 100 ohm (p5); U7 3.6 mA of its own at 50 MHz (22 pF, p7) [S: 22 pF x 3.3 V x 50 MHz] plus its load, 0 to 19 mA mean [S calc]; U51 1 mA reading (p1); U53 150 to 300 uA (p8); U52 under 0.1 mA (p8). Some 10 to 35 mA [E] |
| 9V0 | U43 (150 mA) | U3, the two dividers | interface document: 5 mA |

### A9. The chopper's inverter pair (walk `35_logic.txt`)

| node | series part and value | shunt parts and values | DC voltage on the node and where it comes from | AC or DC coupled | data sheet's application circuit here, and whether this agrees |
|---|---|---|---|---|---|
| CAL_CHOP (J20.30) | R2071 330R to CAL_CHOP_R [S] | none | driven by the digitizer, 0 or 3.3 V; open when unplugged | DC | - |
| CAL_CHOP_R (U15.1, 1A) | none | R2072 10k to GND [S] | 0 V when the header is open or the FPGA is not configured | DC | sn74lvc2g04 p5 note 1: unused or undriven inputs "must be held at VCC or GND"; input edge no slower than 10 ns/V at 3.3 V (p5) [R]. The 10 k holds it; agrees. Input may be up to 5.5 V whatever VCC is (p4) [R]: a driven line with the head unpowered does not harm U15. |
| CHOP_N (U15.6 1Y; U15.3 2A; U14.6 VCTL1) | none | C1405 100p to GND [S] | the inverse of CAL_CHOP: **3.3 V at rest** | DC | Y = not A (p1) [R]. 100 pF on an output: within what the part drives (24 mA, p4); the edge into 2A stays far under 10 ns/V [E]. Agrees. |
| CHOP (U15.4 2Y; U14.4 VCTL2) | none | C1404 100p to GND [S] | equal to CAL_CHOP: **0 V at rest** | DC | as above. Which throw of U14 "VCTL1 high, VCTL2 low" selects is the parent's question (SKY13351). |

## B. Table 2: every pin of every part in this scope

Pin numbers and nets are from `work/ports.txt` [S] unless said otherwise.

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
| U53.4 | AIN0 | GND to VDD in use; GND - 0.3 V to VDD + 0.3 V at most; 10 mA continuous into any pin (p6) | PA_DET: U12.10 with 27k4 and 220p to ground | cannot tell from this scope: the detector's largest output is the parent's. If it can pass 3.6 V nothing limits the current but the detector itself. |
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

## C. Where this differs from the data sheets, and what follows

1. **Y1's output drives resistors, not 15 pF** (Y1.3, R101 33R, R102 150R, R103 300R; ot2el p1 and p4). 483 ohm to ground,
   6 to 7 mA while high. The sheet neither allows nor forbids it. Follows: probably nothing; if the part's output were weak, a
   low high level at U6.5 and U7.2 (they want 2.0 and 2.04 V; expected 2.77 V or more) and a smaller reference at the synthesizer.
   First thing to look at on the bench: the level on XO_R.
2. **U7 into a 50 ohm instrument** (U7.4, R701 39R, J6; ti/sn74lvc1g17.pdf p5 and p4). 28 to 37 mA while high, over the
   recommended 24 mA, under the 50 mA maximum; and there is DC on the jack. Follows: nothing into a high-impedance input. For a
   spectrum analyser or a 50 ohm counter use a DC block and a pad, or accept a low level for a short look.
3. **LVDS pair with no termination on the head** (U6.3, U6.4, J20.17, J20.18; sn65lvds1 p19, p22). Right when the digitizer
   terminates. On the bench with loose leads there is no 100 ohm unless someone adds it: the swing is then not the 350 mV of the
   sheet, and whatever receives it should be checked for its input range.
4. **U43's input capacitance** (C4301 2u2, C4003 4u7, R4003 100R; tps7a49 p5, p14, Figure 29). Figure 29 has 10 uF; the minimum
   is 2.2 uF; at 25 V the two 50 V parts may be near it. Follows: nothing at 12 V. At a full 6S pack the margin is unknown. It
   costs a look at the two capacitors' bias curves (LCSC C913904, C437557), which are not in the folder.
5. **Headroom of U41 and U42 below V6 = 6.0 V** (tps7a47 p7 conditions, Figures 14 to 16, p10). The sheet's accuracy and
   rejection are for 1 V or more; at 5.7 V there is 0.7 V. Follows: regulation still holds (dropout 0.45 V at most at 1 A);
   rejection of the digitizer's converter is somewhat less than at 6 V, and falls steeply if V6 at the regulator sags to 5.3 V.
6. **The EEPROM and an unpowered head** (U51.1, U51.3; 24aa025e48 p3). Its pins may not be more than 1 V over its supply. The
   interface document's rule for an unpowered head does not name SDA and SCL, which rest high. Follows: nothing if the digitizer
   has no pull-ups of its own and releases the bus; otherwise current through U51's protection, bounded by those pull-ups.
7. **"256 bytes for calibration"** (interface document; 24aa025e48 p1, p9, p14). 128 bytes can be written; the upper 128 are
   write-protected and hold the serial number. A sentence to correct, and a limit for the calibration table.
8. **MON_TUNE and MON_9V need the +-4.096 V range** (U53.5, U53.7; ads1115 p6, p28). They reach 3.02 V. A rule for the
   firmware; the default range (+-2.048 V) clips them and the default input pair is AIN0 against AIN1. All three dividers read
   about 0.8 % low in that range (33 k of source against 4.3 Mohm, p7).
9. **U6's bypass** is 100 nF where the sheet computes 1 nF plus bulk (p20). Nothing follows.

Not differences, but not checkable here: the voltage rating of C4104 and C4204 (they sit at 5 V on the NR pins); which orderable
of the TMP1075 and which grade of oscillator the LCSC codes are; the ESD103-B1 altogether.

## D. What in this scope could make the board dead or badly wrong

Nothing found that is wrong as drawn. In order of consequence, what would have to be true for each:

1. **No clock, so nothing at all** (the controller holds every line low without the head's clock). Would need: LCSC C5203552
   not to be the 3.2 x 2.5 mm part of the sheet in the folder with tri-state on pin 1 and the output on pin 3. The netlist and
   the pads agree with that sheet; the code itself cannot be checked offline.
2. **5V_RX above 5.5 V**, which is over the LP5907s' range and near their 6 V maximum. Would need: U42's pin 5 or 4 (6.4 V
   each, beside the grounded pin 6) bridged to ground in soldering, so that the output rises to V6 less the dropout. An
   assembly fault, not a design one; a look at TP4 before anything else is powered for long finds it.
3. **5V_PA at V6 less dropout instead of 5.0 V.** Would need: R4102 fitted. It is marked not fitted on the board and is absent
   from the BOM and the placement file.
4. **U42 at its limit.** Would need: the 5 V consumers to add up to more than 1.0 A (the interface document says 0.8 A). The
   sum belongs to the parts outside this scope.
5. **9V0 unstable at a full 6S pack.** Would need: C4301 and C4003 together under 2.2 uF at 25 V (item 4 of section C).

One suspicion, not a finding: U7 cannot be switched off, so J6's pad carries 50 MHz with fast edges in flight, and 5650, 5700,
... 5900 MHz are multiples of 50 MHz. How much of a 113th harmonic a logic buffer makes is not in its sheet.

Counts: 16 paths walked (clock 3, I2C 2, ADC inputs 4, supplies 6 counting each regulator's chain, logic 1); 118 pins in Table 2
(U41 21, U42 21, U43 9, U44 to U46 15, D1 2, D2 2, U51 6, U52 8, U53 10, U6 5, U7 5, U15 6, Y1 4, D20 and D30 4). Differs: 8
pins (U7.4 into 50 ohm; U51.1 and U51.3 in one state; U6.1 in value only; U41.15, .16 and U42.15, .16 against the sheet's test
condition, not against a limit). Cannot tell: 8 pins (Y1.3; U43.8's margin at 25 V; U52.8, the orderable; U53.4, whose source is
outside this scope; D20 and D30, four pins), and one note without a verdict of its own (the rating of the two NR capacitors).
The other 102 agree.
