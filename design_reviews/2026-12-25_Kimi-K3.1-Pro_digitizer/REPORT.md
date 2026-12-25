# DroneSAR-D rev A digitizer design review

## 1. Verdict

**Do not order this revision.** Correct the 10.5 V cold-start/head-feed defects (F-01, F-06).
Either obtain signed mechanical approval for 100 × 66 mm and update the contract, or re-layout (F-04).
Add the pack-end lead fuse to the aircraft wiring before flight (F-05).
Document that USB programming also needs main input power (F-02), and require filled/capped vias.
Complete and test the absent gateware, especially ADC interleaving and head safety, before calling the board functional.
No verified pinout, FPGA-bank, DRC, or fatal high-speed-routing error was found.

## 2. Findings (worst first)

| No. | Severity | Confidence | Place | Title |
|---|---|---|---|---|
| F-01 | major | verified | R111/R112 → U1 pin 3 | Cold start is not guaranteed over the specified 10.5–26 V input range |
| F-06 | major | verified | R706 → J2 pin 40 | VBAT_H falls below the head's 10.5 V minimum at low battery |
| F-05 | major | verified | J1/F1 and external battery lead | Aircraft integration requires a pack-end lead fuse not supplied here |
| F-04 | major | verified | Edge.Cuts, H1/H2, J2 | PCB is 100 × 66 mm, not the head contract's 100 × 58 mm |
| F-02 | minor | verified | J4, R5006/R5007, VBUS | USB alone cannot power or program the board |

## 3. Findings in full

### F-04 — Outline and north mounting holes violate the head mechanics (major, verified)

**Evidence.** `work/parse_pcb.py` extracted Edge.Cuts: x = 150…250 mm and y = 92…158 mm, hence 100 × 66 mm with 2 mm corner radii. `HEAD_INTERFACE.md`, “The boards' shape,” requires 100 × 58 mm. H1/H2 are at (153.5,103.5) and (246.5,103.5), 11.5 mm from the north edge rather than 3.5 mm; H3/H4 at y = 154.5 are 3.5 mm from the south edge. J2 pin 1 at (240.2,103.26) is 11.26 mm from the north edge, not 3.3 mm from the nearest edge. The east dimension (250 − 240.2 = 9.8 mm) is correct. The relative connector-to-hole geometry is preserved, so this finding does not claim that the boards cannot be stacked; it is the extra 8 mm and contract mismatch that are verified. `read_last/DIGITIZER.md`, Next, confirms that the 66 mm depth was intentional because the parts did not fit with routing room at 58 mm; the interface document was not updated.

**Consequence.** The digitizer extends 8 mm beyond the head and cannot use the specified outline/keep-out without an mechanical concession. It may collide with the pod or other hardware; that depends on mechanics not supplied here. Simply aligning the four holes preserves the header alignment but leaves the extra tab.

**Smallest mend.** Either obtain mechanical approval for 100 × 66 mm and update the head/pod contract, or re-layout to 58 mm. A geometrically simple cut to y = 100…158 mm restores the existing hole/J2 offsets but requires relocating J5, J6, J8 and their routing; the author says lack of routing room motivated the tab, so cutting it without that work is not a complete fix.

### F-06 — R706 makes the head's low-battery input out of contract (major, verified)

**Evidence.** The head contract's Supplies table requires V12 = 10.5–26 V at up to 10 mA. Netlist: VBAT → R706 (100 Ω, 0603) → VBAT_H → J2 pin 40. At the specified 10.5 V battery, even 5 mA leaves 10.0 V; at 10 mA it leaves 9.5 V, before Q1/shunt/lead drops. This follows directly from Ohm's law (`work/power_calcs.py` can reproduce it). The author's power model instead tests a 12.0 V “4S empty” input, so it does not cover the brief's 10.5 V endpoint.

**Consequence.** After a running board discharges toward 10.5 V, the head's tuning-regulator input is below its stated requirement even if the UVLO divider is corrected. The same resistor also dissipates 6.76 W if pin 40 is shorted to ground at 26 V; its exact fusible/pulse rating is absent, so safe fail-open behaviour is not established.

**Smallest mend.** Either document and verify a higher system minimum battery voltage, or redesign this feed with a low-drop current-limit/protection element and prove the head works at its resulting minimum. Select a resistor/protection device with an explicit short-circuit energy rating; do not simply remove R706 and lose the head's surge/current limiting.

### F-05 — The shared flight-battery lead needs its own fuse (major, verified integration requirement)

**Evidence.** The only fuse in the supplied netlist is F1, marked 5 A 63 V, after J1. No battery-to-board lead protection is in the supplied files. `read_last/DIGITIZER.md`, Power, explicitly states that F1 protects the board, breaks at most 50 A, and that a separate fuse at the pack is required to protect the lead and aircraft.

**Consequence.** A short in the lead upstream of F1 is not interrupted by this board. A flight pack can exceed F1's interrupt rating; fitting only the board fuse does not satisfy the brief's aircraft-safety requirement.

**Smallest mend.** Add a correctly DC-voltage- and interrupt-rated fuse at the battery take-off, sized for the lead and maximum 2.77 A converter load/startup, and include it in the aircraft wiring drawing and pre-flight checklist. No PCB change is needed.

### F-01 — UVLO excludes part of the specified battery range (major, verified)

**Evidence.** Netlist: R111 = 301 kΩ from VBAT to U1_EN; R112 = 36.5 kΩ to GND. `work/power_calcs.py` gives EN = 1.1356 V at VBAT = 10.5 V from the divider alone, or about 1.175 V including the typical 1.2 µA internal pull-up. Divider-only ideal start thresholds are 10.171/11.096/12.021 V for the device's 1.1/1.2/1.3 V limits. TPS54560 SLVSBN0A p. 5, Electrical Characteristics, “Enable threshold voltage,” specifies 1.1–1.3 V; p. 13 §8.3.7 gives the divider startup method. The author's own typical-device calculation prints a 10.7 V start. The brief requires 10.5 V.

**Consequence.** A cold board at 10.5 V remains off with the author's typical-device calculation and has still less margin with a maximum-threshold part. Once running, hysteresis helps, but that does not fix cold plug-in near an empty 4S pack. Connector/MOSFET/shunt drops only reduce the available voltage.

**Smallest mend.** Increase the fraction of VBAT reaching EN (lower R111 or raise R112) so the maximum 1.3 V enable threshold is reached below the worst-case 10.5 V input, while retaining useful brownout hysteresis; verify startup at minimum input and maximum load.

### F-02 — USB is not a power source (minor, verified)

**Evidence.** In `netlist.net`, VBUS reaches only J4, C5201, D5 pin 5 and R5006. The FT2232H VREGIN/VCCIO pins and all FPGA supplies are on 3V3, which comes only from U2 ← V6 ← U1 ← VBAT. There is no VBUS-to-system-power path. R5006/R5007 use VBUS only to release USB_RST. The brief says programming is over USB or a header but does not explicitly require bus powering, so this is classified as a limitation rather than a blocker.

**Consequence.** With USB alone there is no enumeration, JTAG, flash load, FPGA configuration, or ADC operation. A bench programmer must supply the main battery input as well; plugging USB first also leaves the FT2232H unpowered while its reset divider is driven.

**Smallest mend.** State “main input required for all programming” at the connector and in bring-up. If standalone USB programming is required, add a properly current-limited, backfeed-isolated USB supply for 3V3 and the downstream rails; do not tie VBUS directly to 3V3.

## 4. T1 — Every pin of every chip

All rows below were generated by `work/make_tables.py` from `work/netlist.json` (itself from `work/parse_design.py`). **Pad = pin** unless noted. Every one of the 1,570 netlist nodes has a same-number PCB pad and every connected pad net agrees; the check is in the review log. Standard manufacturer footprints are not evidence of assembly orientation, so pin-1 marks and the J2 mirrored view were also checked against the silkscreens.

**FPGA summary.** `work/check_fpga.py` applies every rule in `gen/fpga.py` to the manufacturer CSV: zero problems. Banks 0/1/2/3/8 = 3V3, banks 6/7 = 1V8D, VCC = 1V1, VCCAUX = 2V5. CLK50P/N K1/K2, ADA_DCO J1, ADB_DCO M1, ETH_RXC K16 and CLK25 C8 are valid clock balls/pairs. CFG[2:0] = 010 selects master SPI ×2; flash and JTAG nets are present.

**AD9251 caveat.** The B data pins are intentionally NC. This is valid only when SPI Register 0x14 output-mux/interleaved mode is enabled, putting A and B on the A bus on opposite DCO edges; default register 0x00 does not do this. Gateware was not supplied, so the rows remain conditional rather than falsely declaring the default wiring sufficient.

Datasheet references are per device; “OK” means pin number, net, voltage class and required termination/NC state agree. Generic connector signal rows are checked against their stated connector contract.

### D1 — SMDJ26A
Footprint `Diode_SMD:D_SMC`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | VBAT | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |

### D2 — B560C
Footprint `Diode_SMD:D_SMC`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | U1_SW | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |

### D3 — BZT52C12
Footprint `Diode_SMD:D_SOD-123`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | VIN_P | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | Q1_G | A/K polarity as drawn; no reversed-net mismatch | OK |

### D5 — USBLC6-2SC6
Footprint `Package_TO_SOT_SMD:SOT-23-6`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | A1_1 | USB_JM | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | GND_2 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 3 | B1_3 | USB_JP | A/K polarity as drawn; no reversed-net mismatch | OK |
| 4 | B2_4 | USB_DP | A/K polarity as drawn; no reversed-net mismatch | OK |
| 5 | VBUS_5 | VBUS | A/K polarity as drawn; no reversed-net mismatch | OK |
| 6 | A2_6 | USB_DM | A/K polarity as drawn; no reversed-net mismatch | OK |

### D6 — B5819W
Footprint `Diode_SMD:D_SOD-123`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GNSS_VCC | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | 3V3 | A/K polarity as drawn; no reversed-net mismatch | OK |

### D11 — green LED
Footprint `LED_SMD:LED_0603_1608Metric`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | LED1_A | A/K polarity as drawn; no reversed-net mismatch | OK |

### D12 — green LED
Footprint `LED_SMD:LED_0603_1608Metric`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | LED2_A | A/K polarity as drawn; no reversed-net mismatch | OK |

### D13 — green LED
Footprint `LED_SMD:LED_0603_1608Metric`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | LED3_A | A/K polarity as drawn; no reversed-net mismatch | OK |

### D14 — red LED
Footprint `LED_SMD:LED_0603_1608Metric`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | LED4_A | A/K polarity as drawn; no reversed-net mismatch | OK |

### D15 — green LED
Footprint `LED_SMD:LED_0603_1608Metric`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | K_1 | GND | A/K polarity as drawn; no reversed-net mismatch | OK |
| 2 | A_2 | LEDP_A | A/K polarity as drawn; no reversed-net mismatch | OK |

### J1 — XT60
Footprint `DroneSAR-D:XT60PW-M_Amass2025`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | MINUS_1 | GND | Supply/ground at the voltage named by the net | OK |
| 2 | PLUS_2 | VIN | Named signal/connection as drawn | OK |

### J2 — 2x20 socket
Footprint `Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical`. Requirement source: HEAD_INTERFACE.md connector table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | I1P_1 | I1P | Exact HEAD_INTERFACE pin assignment | OK |
| 2 | I1N_2 | I1N | Exact HEAD_INTERFACE pin assignment | OK |
| 3 | GND_3 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 4 | GND_4 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 5 | Q1P_5 | Q1P | Exact HEAD_INTERFACE pin assignment | OK |
| 6 | Q1N_6 | Q1N | Exact HEAD_INTERFACE pin assignment | OK |
| 7 | GND_7 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 8 | GND_8 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 9 | I2P_9 | I2P | Exact HEAD_INTERFACE pin assignment | OK |
| 10 | I2N_10 | I2N | Exact HEAD_INTERFACE pin assignment | OK |
| 11 | GND_11 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 12 | GND_12 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 13 | Q2P_13 | Q2P | Exact HEAD_INTERFACE pin assignment | OK |
| 14 | Q2N_14 | Q2N | Exact HEAD_INTERFACE pin assignment | OK |
| 15 | GND_15 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 16 | GND_16 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 17 | CLKP_17 | CLKP | Exact HEAD_INTERFACE pin assignment | OK |
| 18 | CLKN_18 | CLKN | Exact HEAD_INTERFACE pin assignment | OK |
| 19 | GND_19 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 20 | GND_20 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 21 | SCK_21 | SCK | Exact HEAD_INTERFACE pin assignment | OK |
| 22 | MOSI_22 | MOSI | Exact HEAD_INTERFACE pin assignment | OK |
| 23 | MISO_23 | MISO | Exact HEAD_INTERFACE pin assignment | OK |
| 24 | PLL_LE_24 | PLL_LE | Exact HEAD_INTERFACE pin assignment | OK |
| 25 | ATT_LE_25 | ATT_LE | Exact HEAD_INTERFACE pin assignment | OK |
| 26 | RAMP_TRIG_26 | RAMP_TRIG | Exact HEAD_INTERFACE pin assignment | OK |
| 27 | RAMP_FLAG_27 | RAMP_FLAG | Exact HEAD_INTERFACE pin assignment | OK |
| 28 | LOCK_28 | LOCK | Exact HEAD_INTERFACE pin assignment | OK |
| 29 | PA_EN_29 | PA_EN | Exact HEAD_INTERFACE pin assignment | OK |
| 30 | CAL_CHOP_30 | CAL_CHOP | Exact HEAD_INTERFACE pin assignment | OK |
| 31 | TX_SEL0_31 | TX_SEL0 | Exact HEAD_INTERFACE pin assignment | OK |
| 32 | TX_SEL1_32 | TX_SEL1 | Exact HEAD_INTERFACE pin assignment | OK |
| 33 | SDA_33 | SDA | Exact HEAD_INTERFACE pin assignment | OK |
| 34 | SCL_34 | SCL | Exact HEAD_INTERFACE pin assignment | OK |
| 35 | GND_35 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 36 | GND_36 | GND | Exact HEAD_INTERFACE pin assignment | OK |
| 37 | V6_37 | V6H | Exact HEAD_INTERFACE pin assignment | OK |
| 38 | V6_38 | V6H | Exact HEAD_INTERFACE pin assignment | OK |
| 39 | V6_39 | V6H | Exact HEAD_INTERFACE pin assignment | OK |
| 40 | V12_40 | VBAT_H | Exact HEAD_INTERFACE pin assignment | OK |

### J3 — HR911130A
Footprint `DroneSAR-D:RJ45_Hanrun_HR911130A`. Requirement source: HR911130A contact table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | TCT_1 | J3_CT | Named signal/connection as drawn | OK |
| 2 | MDI0+_2 | MDI0P | Named signal/connection as drawn | OK |
| 3 | MDI0-_3 | MDI0N | Named signal/connection as drawn | OK |
| 4 | MDI1+_4 | MDI1P | Named signal/connection as drawn | OK |
| 5 | MDI2+_5 | MDI2P | Named signal/connection as drawn | OK |
| 6 | MDI2-_6 | MDI2N | Named signal/connection as drawn | OK |
| 7 | MDI1-_7 | MDI1N | Named signal/connection as drawn | OK |
| 8 | MDI3+_8 | MDI3P | Named signal/connection as drawn | OK |
| 9 | MDI3-_9 | MDI3N | Named signal/connection as drawn | OK |
| 10 | BS_10 | GND | Named signal/connection as drawn | OK |
| 11 | LEDG_A_11 | J3_G | Named signal/connection as drawn | OK |
| 12 | LEDG_K_12 | GND | Named signal/connection as drawn | OK |
| 13 | LEDY_K_13 | GND | Named signal/connection as drawn | OK |
| 14 | LEDY_A_14 | J3_Y | Named signal/connection as drawn | OK |
| SH | SHIELD_SH | GND | Supply/ground at the voltage named by the net | OK |

### J4 — USB-C
Footprint `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal`. Requirement source: USB4105 contact table and USB-C CC requirements.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| A1 | GND_A1 | GND | Supply/ground at the voltage named by the net | OK |
| A12 | GND_A12 | GND | Supply/ground at the voltage named by the net | OK |
| A4 | VBUS_A4 | VBUS | Named signal/connection as drawn | OK |
| A5 | CC1_A5 | CC1 | Named signal/connection as drawn | OK |
| A6 | D+_A6 | USB_JP | Named signal/connection as drawn | OK |
| A7 | D-_A7 | USB_JM | Named signal/connection as drawn | OK |
| A8 | SBU1_A8 | unconnected-(J4-SBU1-PadA8) | NC/unused as permitted by pin table | OK |
| A9 | VBUS_A9 | VBUS | Named signal/connection as drawn | OK |
| B1 | GND_B1 | GND | Supply/ground at the voltage named by the net | OK |
| B12 | GND_B12 | GND | Supply/ground at the voltage named by the net | OK |
| B4 | VBUS_B4 | VBUS | Named signal/connection as drawn | OK |
| B5 | CC2_B5 | CC2 | Named signal/connection as drawn | OK |
| B6 | D+_B6 | USB_JP | Named signal/connection as drawn | OK |
| B7 | D-_B7 | USB_JM | Named signal/connection as drawn | OK |
| B8 | SBU2_B8 | unconnected-(J4-SBU2-PadB8) | NC/unused as permitted by pin table | OK |
| B9 | VBUS_B9 | VBUS | Named signal/connection as drawn | OK |
| SH | SHIELD_SH | GND | Supply/ground at the voltage named by the net | OK |

### J5 — GNSS
Footprint `Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VCC_1 | GNSS_VCC | Named signal/connection as drawn | OK |
| 2 | TX_2 | J5_TX | Named signal/connection as drawn | OK |
| 3 | RX_3 | J5_RX | Named signal/connection as drawn | OK |
| 4 | PPS_4 | J5_PPS | Named signal/connection as drawn | OK |
| 5 | MARK_5 | J5_MARK | Named signal/connection as drawn | OK |
| 6 | GND_6 | GND | Supply/ground at the voltage named by the net | OK |
| MP | MP_MP | GND | Supply/ground at the voltage named by the net | OK |

### J6 — autopilot
Footprint `Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VCC_1 | unconnected-(J6-VCC-Pad1) | NC/unused as permitted by pin table | OK |
| 2 | TX_2 | J6_TX | Named signal/connection as drawn | OK |
| 3 | RX_3 | unconnected-(J6-RX-Pad3) | NC/unused as permitted by pin table | OK |
| 4 | CTS_4 | unconnected-(J6-CTS-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | RTS_5 | unconnected-(J6-RTS-Pad5) | NC/unused as permitted by pin table | OK |
| 6 | GND_6 | GND | Supply/ground at the voltage named by the net | OK |
| MP | MP_MP | GND | Supply/ground at the voltage named by the net | OK |

### J7 — 1x7
Footprint `Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | 3V3_1 | 3V3 | Named signal/connection as drawn | OK |
| 2 | TCK_2 | TCK | Named signal/connection as drawn | OK |
| 3 | TMS_3 | TMS | Named signal/connection as drawn | OK |
| 4 | TDI_4 | TDI | Named signal/connection as drawn | OK |
| 5 | TDO_5 | TDO | Named signal/connection as drawn | OK |
| 6 | USB_RST_6 | USB_RST | Named signal/connection as drawn | OK |
| 7 | GND_7 | GND | Named signal/connection as drawn | OK |

### J8 — 1x10
Footprint `Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical`. Requirement source: manufacturer pin table for the named part; passive polarity/contact numbering.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | 3V3_1 | 3V3 | Named signal/connection as drawn | OK |
| 2 | X1_2 | X1 | Named signal/connection as drawn | OK |
| 3 | X2_3 | X2 | Named signal/connection as drawn | OK |
| 4 | X3_4 | X3 | Named signal/connection as drawn | OK |
| 5 | X4_5 | X4 | Named signal/connection as drawn | OK |
| 6 | X5_6 | X5 | Named signal/connection as drawn | OK |
| 7 | X6_7 | X6 | Named signal/connection as drawn | OK |
| 8 | X7_8 | X7 | Named signal/connection as drawn | OK |
| 9 | X8_9 | X8 | Named signal/connection as drawn | OK |
| 10 | GND_10 | GND | Named signal/connection as drawn | OK |

### Q1 — AOD409
Footprint `Package_TO_SOT_SMD:TO-252-2`. Requirement source: AOD409 TO-252 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | G_1 | Q1_G | P-MOS G/D/S; source VIN_P, drain VIN_F for reverse blocking | OK |
| 2 | D_2 | VIN_F | P-MOS G/D/S; source VIN_P, drain VIN_F for reverse blocking | OK |
| 3 | S_3 | VIN_P | P-MOS G/D/S; source VIN_P, drain VIN_F for reverse blocking | OK |

### U1 — TPS54560
Footprint `Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm`. Requirement source: TPS54560 p. 4, Pin Functions; p. 5–6, Electrical Characteristics.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | BOOT_1 | U1_BOOT | Named signal/connection as drawn | OK |
| 2 | VIN_2 | VBAT | Supply/ground at the voltage named by the net | OK |
| 3 | EN_3 | U1_EN | Named signal/connection as drawn | OK |
| 4 | RT/CLK_4 | U1_RT | Named signal/connection as drawn | OK |
| 5 | FB_5 | U1_FB | Named signal/connection as drawn | OK |
| 6 | COMP_6 | U1_COMP | Named signal/connection as drawn | OK |
| 7 | GND_7 | GND | Supply/ground at the voltage named by the net | OK |
| 8 | SW_8 | U1_SW | Named signal/connection as drawn | OK |
| 9 | EP_9 | GND | Supply/ground at the voltage named by the net | OK |

### U2 — TPS62913
Footprint `Package_DFN_QFN:Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm`. Requirement source: TPS62913 p. 3, Pin Functions; Table 7-1.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | EN/SYNC_1 | U2_EN | Named signal/connection as drawn | OK |
| 2 | SW_2 | U2_SW | Named signal/connection as drawn | OK |
| 3 | VO_3 | 3V3 | Named signal/connection as drawn | OK |
| 4 | PGND_4 | GND | Supply/ground at the voltage named by the net | OK |
| 5 | PG_5 | unconnected-(U2-PG-Pad5) | NC/unused as permitted by pin table | OK |
| 6 | VIN_6 | V6 | Supply/ground at the voltage named by the net | OK |
| 7 | PSNS_7 | GND | Supply/ground at the voltage named by the net | OK |
| 8 | NR/SS_8 | U2_SS | Named signal/connection as drawn | OK |
| 9 | FB_9 | U2_FB | Named signal/connection as drawn | OK |
| 10 | S-CONF_10 | U2_CONF | Named signal/connection as drawn | OK |

### U3 — TPS62913
Footprint `Package_DFN_QFN:Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm`. Requirement source: TPS62913 p. 3, Pin Functions; Table 7-1.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | EN/SYNC_1 | U3_EN | Named signal/connection as drawn | OK |
| 2 | SW_2 | U3_SW | Named signal/connection as drawn | OK |
| 3 | VO_3 | 1V1 | Named signal/connection as drawn | OK |
| 4 | PGND_4 | GND | Supply/ground at the voltage named by the net | OK |
| 5 | PG_5 | unconnected-(U3-PG-Pad5) | NC/unused as permitted by pin table | OK |
| 6 | VIN_6 | V6 | Supply/ground at the voltage named by the net | OK |
| 7 | PSNS_7 | GND | Supply/ground at the voltage named by the net | OK |
| 8 | NR/SS_8 | U3_SS | Named signal/connection as drawn | OK |
| 9 | FB_9 | U3_FB | Named signal/connection as drawn | OK |
| 10 | S-CONF_10 | U3_CONF | Named signal/connection as drawn | OK |

### U4 — TPS7A2018
Footprint `Package_TO_SOT_SMD:SOT-23-5`. Requirement source: TPS7A20 p. 4, Pin Functions.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | IN_1 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | EN_3 | 3V3 | Named signal/connection as drawn | OK |
| 4 | NC_4 | unconnected-(U4-NC-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | OUT_5 | 1V8A | Regulator/output power at the voltage named by the net | OK |

### U5 — TPS7A2018
Footprint `Package_TO_SOT_SMD:SOT-23-5`. Requirement source: TPS7A20 p. 4, Pin Functions.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | IN_1 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | EN_3 | 3V3 | Named signal/connection as drawn | OK |
| 4 | NC_4 | unconnected-(U5-NC-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | OUT_5 | 1V8D | Regulator/output power at the voltage named by the net | OK |

### U6 — LP5907-2.5
Footprint `Package_TO_SOT_SMD:SOT-23-5`. Requirement source: LP5907 pin table and recommended operating conditions.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | IN_1 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | EN_3 | 3V3 | Named signal/connection as drawn | OK |
| 4 | NC_4 | unconnected-(U6-NC-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | OUT_5 | 2V5 | Regulator/output power at the voltage named by the net | OK |

### U7 — TPS259470A
Footprint `DroneSAR-D:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm`. Requirement source: TPS25947 pp. 5–6, Pin Functions; p. 8, Electrical Characteristics.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | EN/UVLO_1 | HEAD_EN | Named signal/connection as drawn | OK |
| 2 | OVLO_2 | U7_OVLO | Named signal/connection as drawn | OK |
| 3 | AUXOFF_3 | unconnected-(U7-AUXOFF-Pad3) | NC/unused as permitted by pin table | OK |
| 4 | FLT_4 | HEAD_FLT | Named signal/connection as drawn | OK |
| 5 | IN_5 | V6_S | Supply/ground at the voltage named by the net | OK |
| 6 | OUT_6 | V6H | Regulator/output power at the voltage named by the net | OK |
| 7 | DVDT_7 | U7_DVDT | Named signal/connection as drawn | OK |
| 8 | GND_8 | GND | Supply/ground at the voltage named by the net | OK |
| 9 | ILM_9 | U7_ILM | Named signal/connection as drawn | OK |
| 10 | ITIMER_10 | U7_ITIMER | Named signal/connection as drawn | OK |

### U8 — INA226
Footprint `Package_SO:MSOP-10_3x3mm_P0.5mm`. Requirement source: INA226 pin table and I2C address table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | A1_1 | GND | Named signal/connection as drawn | OK |
| 2 | A0_2 | GND | Named signal/connection as drawn | OK |
| 3 | ALERT_3 | unconnected-(U8-ALERT-Pad3) | NC/unused as permitted by pin table | OK |
| 4 | SDA_4 | MON_SDA | Named signal/connection as drawn | OK |
| 5 | SCL_5 | MON_SCL | Named signal/connection as drawn | OK |
| 6 | VS_6 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 7 | GND_7 | GND | Supply/ground at the voltage named by the net | OK |
| 8 | VBUS_8 | U8_N | Named signal/connection as drawn | OK |
| 9 | IN-_9 | U8_N | Named signal/connection as drawn | OK |
| 10 | IN+_10 | U8_P | Named signal/connection as drawn | OK |

### U10 — LFE5U-25F
Footprint `Package_BGA:BGA-256_14.0x14.0mm_Layout16x16_P0.8mm_Ball0.45mm_Pad0.32mm_NSMD`. Requirement source: ECP5U-25 Pinout CSV, CABGA256 column; FPGA-TN-02038 p. 8 Table 2.1 and p. 15 Tables 6.1–6.3.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| A1 | GND_A1 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| A10 | TEST_CLK_A10 | TEST_CLK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A11 | GNSS_PPS_A11 | GNSS_PPS | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A12 | SYNC6_A12 | SYNC6 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A13 | SCL_A13 | SCL | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A14 | AP_RX_A14 | AP_RX | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A15 | SYNC3_A15 | SYNC3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A16 | GND_A16 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| A2 | SCK_A2 | SCK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A3 | MON_SDA_A3 | MON_SDA | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A4 | PT6B_A4 | unconnected-(U10C-PT6B-PadA4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A5 | LED3_A5 | LED3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A6 | PT18B_A6 | unconnected-(U10C-PT18B-PadA6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A7 | LED1_A7 | LED1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A8 | LED2_A8 | LED2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| A9 | LOCK_A9 | LOCK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B1 | ADA_D0_B1 | ADA_D0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B10 | CAL_CHOP_B10 | CAL_CHOP | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B11 | TX_SEL0_B11 | TX_SEL0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B12 | SDA_B12 | SDA | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B13 | GNSS_MARK_B13 | GNSS_MARK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B14 | PT67A_B14 | unconnected-(U10C-PT67A-PadB14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B15 | ETH_TXD3_B15 | ETH_TXD3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B16 | ETH_TXD2_B16 | ETH_TXD2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B2 | ADA_D2_B2 | ADA_D2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B3 | MOSI_B3 | MOSI | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B4 | DRV_EN_B4 | DRV_EN | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B5 | PT15B_B5 | unconnected-(U10C-PT15B-PadB5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B6 | LED4_B6 | LED4 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B7 | GNSS_RX_B7 | GNSS_RX | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B8 | CLK_SEL_B8 | CLK_SEL | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| B9 | PA_EN_B9 | PA_EN | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C1 | ADA_D1_C1 | ADA_D1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C10 | PT44B_C10 | unconnected-(U10C-PT44B-PadC10) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C11 | PT49B_C11 | unconnected-(U10C-PT49B-PadC11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C12 | TX_SEL1_C12 | TX_SEL1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C13 | PT60B_C13 | unconnected-(U10C-PT60B-PadC13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C14 | UART_RTS_C14 | UART_RTS | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C15 | ETH_RXD3_C15 | ETH_RXD3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C16 | ETH_RXD2_C16 | ETH_RXD2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C2 | ADA_D11_C2 | ADA_D11 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C3 | ADA_D6_C3 | ADA_D6 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C4 | MISO_C4 | MISO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C5 | PT15A_C5 | unconnected-(U10C-PT15A-PadC5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C6 | PT22A_C6 | unconnected-(U10C-PT22A-PadC6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C7 | PT27A_C7 | unconnected-(U10C-PT27A-PadC7) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C8 | CLK25_C8 | CLK25 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| C9 | GNSS_TX_C9 | GNSS_TX | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D1 | ADA_D4_D1 | ADA_D4 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D10 | PT47A_D10 | unconnected-(U10C-PT47A-PadD10) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D11 | PT51A_D11 | unconnected-(U10C-PT51A-PadD11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D12 | HEAD_EN_D12 | HEAD_EN | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D13 | HEAD_FLT_D13 | HEAD_FLT | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D14 | ETH_TXD1_D14 | ETH_TXD1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D15 | GND_D15 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| D16 | ETH_RXD1_D16 | ETH_RXD1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D2 | GND_D2 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| D3 | ADA_D10_D3 | ADA_D10 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D4 | PLL_LE_D4 | PLL_LE | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D5 | ATT_LE_D5 | ATT_LE | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D6 | RAMP_TRIG_D6 | RAMP_TRIG | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D7 | RAMP_FLAG_D7 | RAMP_FLAG | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D8 | PT33B_D8 | unconnected-(U10C-PT33B-PadD8) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| D9 | PT40A_D9 | unconnected-(U10C-PT40A-PadD9) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E1 | ADA_D7_E1 | ADA_D7 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E10 | PT47B_E10 | unconnected-(U10C-PT47B-PadE10) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E11 | PT51B_E11 | unconnected-(U10C-PT51B-PadE11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E12 | MON_SCL_E12 | MON_SCL | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E13 | SYNC1_E13 | SYNC1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E14 | ETH_TXD0_E14 | ETH_TXD0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E15 | UART_RXD_E15 | UART_RXD | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E16 | ETH_TXCTL_E16 | ETH_TXCTL | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E2 | PL8B_E2 | unconnected-(U10C-PL8B-PadE2) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E3 | ADA_D9_E3 | ADA_D9 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E4 | PT9A_E4 | unconnected-(U10C-PT9A-PadE4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E5 | PT13A_E5 | unconnected-(U10C-PT13A-PadE5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E6 | PT20A_E6 | unconnected-(U10C-PT20A-PadE6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E7 | PT24A_E7 | unconnected-(U10C-PT24A-PadE7) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E8 | PT33A_E8 | unconnected-(U10C-PT33A-PadE8) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| E9 | PT40B_E9 | unconnected-(U10C-PT40B-PadE9) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F1 | ADA_D5_F1 | ADA_D5 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F10 | VCCIO1_F10 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| F11 | VCCIO1_F11 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| F12 | UART_TXD_F12 | UART_TXD | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F13 | PR8C_F13 | unconnected-(U10C-PR8C-PadF13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F14 | PR5D_F14 | unconnected-(U10C-PR5D-PadF14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F15 | ETH_RXD0_F15 | ETH_RXD0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F16 | ETH_TXC_F16 | ETH_TXC | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F2 | PL11C_F2 | unconnected-(U10C-PL11C-PadF2) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F3 | ADC_CSA_F3 | ADC_CSA | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F4 | ADC_SCLK_F4 | ADC_SCLK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F5 | ADA_D13_F5 | ADA_D13 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| F6 | VCCIO0_F6 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| F7 | VCCIO0_F7 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| F8 | GND_F8 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| F9 | GND_F9 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| G1 | ADA_D8_G1 | ADA_D8 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G10 | GND_G10 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| G11 | VCCAUX_G11 | 2V5 | FPGA supply/ground ball; bank voltage checked | OK |
| G12 | PR11A_G12 | unconnected-(U10C-PR11A-PadG12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G13 | PR11B_G13 | unconnected-(U10C-PR11B-PadG13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G14 | PR14C_G14 | unconnected-(U10C-PR14C-PadG14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G15 | ETH_MDC_G15 | ETH_MDC | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G16 | ETH_RXCTL_G16 | ETH_RXCTL | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G2 | ADA_D12_G2 | ADA_D12 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G3 | PL14C_G3 | unconnected-(U10C-PL14C-PadG3) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G4 | PL11B_G4 | unconnected-(U10C-PL11B-PadG4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G5 | ADC_SDIO_G5 | ADC_SDIO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| G6 | VCC_G6 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| G7 | VCC_G7 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| G8 | GND_G8 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| G9 | VCC_G9 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| H1 | GND_H1 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| H10 | GND_H10 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| H11 | VCCIO2_H11 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| H12 | PR17A_H12 | unconnected-(U10C-PR17A-PadH12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H13 | PR17B_H13 | unconnected-(U10C-PR17B-PadH13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H14 | PR14D_H14 | unconnected-(U10C-PR14D-PadH14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H15 | IO3_H15 | IO3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H16 | GND_H16 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| H2 | ADA_D3_H2 | ADA_D3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H3 | PL14D_H3 | unconnected-(U10C-PL14D-PadH3) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H4 | PL17B_H4 | unconnected-(U10C-PL17B-PadH4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H5 | PL17A_H5 | unconnected-(U10C-PL17A-PadH5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| H6 | VCCIO7_H6 | 1V8D | FPGA supply/ground ball; bank voltage checked | OK |
| H7 | VCCIO7_H7 | 1V8D | FPGA supply/ground ball; bank voltage checked | OK |
| H8 | GND_H8 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| H9 | GND_H9 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| J1 | ADA_DCO_J1 | ADA_DCO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J10 | GND_J10 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| J11 | VCCIO2_J11 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| J12 | PR17D_J12 | unconnected-(U10C-PR17D-PadJ12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J13 | PR17C_J13 | unconnected-(U10C-PR17C-PadJ13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J14 | PR20C_J14 | unconnected-(U10C-PR20C-PadJ14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J15 | ETH_RST_J15 | ETH_RST | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J16 | IMU_CS_J16 | IMU_CS | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J2 | ADA_OR_J2 | ADA_OR | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J3 | PL20C_J3 | unconnected-(U10C-PL20C-PadJ3) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J4 | PL17C_J4 | unconnected-(U10C-PL17C-PadJ4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J5 | PL17D_J5 | unconnected-(U10C-PL17D-PadJ5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| J6 | VCCIO6_J6 | 1V8D | FPGA supply/ground ball; bank voltage checked | OK |
| J7 | VCCIO6_J7 | 1V8D | FPGA supply/ground ball; bank voltage checked | OK |
| J8 | GND_J8 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| J9 | GND_J9 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| K1 | CLK50P_K1 | CLK50P | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K10 | GND_K10 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| K11 | VCCIO3_K11 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| K12 | PR29B_K12 | unconnected-(U10C-PR29B-PadK12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K13 | PR29A_K13 | unconnected-(U10C-PR29A-PadK13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K14 | PR20D_K14 | unconnected-(U10C-PR20D-PadK14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K15 | PR23D_K15 | unconnected-(U10C-PR23D-PadK15) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K16 | ETH_RXC_K16 | ETH_RXC | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K2 | CLK50N_K2 | CLK50N | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K3 | PL20D_K3 | unconnected-(U10C-PL20D-PadK3) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K4 | ADB_D9_K4 | ADB_D9 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K5 | PL29B_K5 | unconnected-(U10C-PL29B-PadK5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| K6 | GND_K6 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| K7 | GND_K7 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| K8 | GND_K8 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| K9 | GND_K9 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| L1 | ADB_D12_L1 | ADB_D12 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L10 | VCC_L10 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| L11 | VCCIO3_L11 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| L12 | PR29D_L12 | unconnected-(U10C-PR29D-PadL12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L13 | PR29C_L13 | unconnected-(U10C-PR29C-PadL13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L14 | PR32C_L14 | unconnected-(U10C-PR32C-PadL14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L15 | ETH_INT_L15 | ETH_INT | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L16 | IMU_INT2_L16 | IMU_INT2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L2 | ADB_D11_L2 | ADB_D11 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L3 | ADB_D7_L3 | ADB_D7 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L4 | PL29C_L4 | unconnected-(U10C-PL29C-PadL4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L5 | PL29D_L5 | unconnected-(U10C-PL29D-PadL5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| L6 | VCCIO8_L6 | 3V3 | FPGA supply/ground ball; bank voltage checked | OK |
| L7 | VCCAUX_L7 | 2V5 | FPGA supply/ground ball; bank voltage checked | OK |
| L8 | VCC_L8 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| L9 | VCC_L9 | 1V1 | FPGA supply/ground ball; bank voltage checked | OK |
| M1 | ADB_DCO_M1 | ADB_DCO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M10 | TDO_M10 | TDO | Configuration/JTAG pin; pulls/mode checked | OK |
| M11 | PR47A_M11 | unconnected-(U10C-PR47A-PadM11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M12 | PR44C_M12 | unconnected-(U10C-PR44C-PadM12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M13 | PR35C_M13 | unconnected-(U10C-PR35C-PadM13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M14 | IO2_M14 | IO2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M15 | IMU_SCK_M15 | IMU_SCK | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M16 | IMU_SDI_M16 | IMU_SDI | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M2 | ADB_D8_M2 | ADB_D8 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M3 | ADB_OR_M3 | ADB_OR | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M4 | PL35C_M4 | unconnected-(U10C-PL35C-PadM4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M5 | PL44C_M5 | unconnected-(U10C-PL44C-PadM5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M6 | PL47A_M6 | unconnected-(U10C-PL47A-PadM6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M7 | FL_D2_M7 | FL_D2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M8 | PB15B_M8 | unconnected-(U10C-PB15B-PadM8) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| M9 | PB18A_M9 | unconnected-(U10C-PB18A-PadM9) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N1 | ADB_D6_N1 | ADB_D6 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N10 | CFG_0_N10 | GND | Configuration/JTAG pin; pulls/mode checked | OK |
| N11 | PR47B_N11 | unconnected-(U10C-PR47B-PadN11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N12 | PR44D_N12 | unconnected-(U10C-PR44D-PadN12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N13 | PR38A_N13 | unconnected-(U10C-PR38A-PadN13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N14 | PR35D_N14 | unconnected-(U10C-PR35D-PadN14) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N15 | GND_N15 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| N16 | IMU_SDO_N16 | IMU_SDO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N2 | GND_N2 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| N3 | ADB_D10_N3 | ADB_D10 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N4 | PL38A_N4 | unconnected-(U10C-PL38A-PadN4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N5 | PL44D_N5 | unconnected-(U10C-PL44D-PadN5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N6 | PL47B_N6 | unconnected-(U10C-PL47B-PadN6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N7 | FL_D3_N7 | FL_D3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N8 | FL_CS_N8 | FL_CS | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| N9 | CCLK_N9 | FL_CLK | Configuration/JTAG pin; pulls/mode checked | OK |
| P1 | ADB_D5_P1 | ADB_D5 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P10 | CFG_1_P10 | 3V3 | Configuration/JTAG pin; pulls/mode checked | OK |
| P11 | PR47C_P11 | unconnected-(U10C-PR47C-PadP11) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P12 | PR47D_P12 | unconnected-(U10C-PR47D-PadP12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P13 | PR41A_P13 | unconnected-(U10C-PR41A-PadP13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P14 | IO6_P14 | IO6 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P15 | IO4_P15 | IO4 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P16 | IMU_INT1_P16 | IMU_INT1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P2 | ADB_D13_P2 | ADB_D13 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P3 | PL38B_P3 | unconnected-(U10C-PL38B-PadP3) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P4 | PL41A_P4 | unconnected-(U10C-PL41A-PadP4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P5 | PL47D_P5 | unconnected-(U10C-PL47D-PadP5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P6 | PL47C_P6 | unconnected-(U10C-PL47C-PadP6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P7 | PB6B_P7 | unconnected-(U10C-PB6B-PadP7) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P8 | PB13B_P8 | unconnected-(U10C-PB13B-PadP8) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| P9 | DONE_P9 | DONE | Configuration/JTAG pin; pulls/mode checked | OK |
| R1 | ADB_D2_R1 | ADB_D2 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R10 | CFG_2_R10 | GND | Configuration/JTAG pin; pulls/mode checked | OK |
| R11 | TDI_R11 | TDI | Configuration/JTAG pin; pulls/mode checked | OK |
| R12 | PR44A_R12 | unconnected-(U10C-PR44A-PadR12) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R13 | PR41C_R13 | unconnected-(U10C-PR41C-PadR13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R14 | IO1_R14 | IO1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R15 | IO5_R15 | IO5 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R16 | ETH_MDIO_R16 | ETH_MDIO | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R2 | ADB_D0_R2 | ADB_D0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R3 | ADC_CSB_R3 | ADC_CSB | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R4 | ADB_D4_R4 | ADB_D4 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R5 | PL44A_R5 | unconnected-(U10C-PL44A-PadR5) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R6 | PB4B_R6 | unconnected-(U10C-PB4B-PadR6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R7 | PB6A_R7 | unconnected-(U10C-PB6A-PadR7) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R8 | PB13A_R8 | unconnected-(U10C-PB13A-PadR8) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| R9 | PROGRAMN_R9 | PROGRAMN | Configuration/JTAG pin; pulls/mode checked | OK |
| T1 | GND_T1 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| T10 | TCK_T10 | TCK | Configuration/JTAG pin; pulls/mode checked | OK |
| T11 | TMS_T11 | TMS | Configuration/JTAG pin; pulls/mode checked | OK |
| T12 | GND_T12 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| T13 | PR44B_T13 | unconnected-(U10C-PR44B-PadT13) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T14 | IO8_T14 | IO8 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T15 | IO7_T15 | IO7 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T16 | GND_T16 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| T2 | ADB_D3_T2 | ADB_D3 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T3 | ADB_D1_T3 | ADB_D1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T4 | PL44B_T4 | unconnected-(U10C-PL44B-PadT4) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T5 | GND_T5 | GND | FPGA supply/ground ball; bank voltage checked | OK |
| T6 | PB4A_T6 | unconnected-(U10C-PB4A-PadT6) | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T7 | FL_D1_T7 | FL_D1 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T8 | FL_D0_T8 | FL_D0 | CABGA256 pin/bank/direction per CSV and gen/fpga.py | OK |
| T9 | INITN_T9 | INITN | Configuration/JTAG pin; pulls/mode checked | OK |

### U11 — W25Q128JVS
Footprint `Package_SO:SOIC-8_5.3x5.3mm_P1.27mm`. Requirement source: W25Q128JV SOIC-8 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | CS_1 | FL_CS | Named signal/connection as drawn | OK |
| 2 | IO1_2 | FL_D1 | Named signal/connection as drawn | OK |
| 3 | IO2_3 | FL_D2 | Named signal/connection as drawn | OK |
| 4 | GND_4 | GND | Supply/ground at the voltage named by the net | OK |
| 5 | IO0_5 | FL_D0 | Named signal/connection as drawn | OK |
| 6 | CLK_6 | FL_CLK_R | Named signal/connection as drawn | OK |
| 7 | IO3_7 | FL_D3 | Named signal/connection as drawn | OK |
| 8 | VCC_8 | 3V3 | Supply/ground at the voltage named by the net | OK |

### U20 — CDCLVD1204
Footprint `Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm`. Requirement source: CDCLVD1204 p. 4, Pin Functions; p. 11, input/output configuration.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | GND_1 | GND | Supply/ground at the voltage named by the net | OK |
| 2 | IN_SEL_2 | U20_SEL | Named signal/connection as drawn | OK |
| 3 | INP1_3 | TEST_CLK_D | Named signal/connection as drawn | OK |
| 4 | INN1_4 | U20_VREF | Named signal/connection as drawn | OK |
| 5 | VCC_5 | 2V5_CLK | Supply/ground at the voltage named by the net | OK |
| 6 | INP0_6 | CLKP | Named signal/connection as drawn | OK |
| 7 | INN0_7 | CLKN | Named signal/connection as drawn | OK |
| 8 | VAC_REF_8 | U20_VREF | Named signal/connection as drawn | OK |
| 9 | OUTP0_9 | CKA_P | Named signal/connection as drawn | OK |
| 10 | OUTN0_10 | CKA_N | Named signal/connection as drawn | OK |
| 11 | OUTP1_11 | CKB_P | Named signal/connection as drawn | OK |
| 12 | OUTN1_12 | CKB_N | Named signal/connection as drawn | OK |
| 13 | OUTP2_13 | CLK50P | Named signal/connection as drawn | OK |
| 14 | OUTN2_14 | CLK50N | Named signal/connection as drawn | OK |
| 15 | OUTP3_15 | unconnected-(U20-OUTP3-Pad15) | NC/unused as permitted by pin table | OK |
| 16 | OUTN3_16 | unconnected-(U20-OUTN3-Pad16) | NC/unused as permitted by pin table | OK |
| 17 | EP_17 | GND | Supply/ground at the voltage named by the net | OK |

### U21 — AD9251-80
Footprint `DroneSAR-D:ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17`. Requirement source: AD9251 Rev C p. 12, Table 8; p. 32, Register 0x14.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | CLK+_1 | CKA_PC | Named signal/connection as drawn | OK |
| 2 | CLK-_2 | CKA_NC | Named signal/connection as drawn | OK |
| 3 | SYNC_3 | GND | Named signal/connection as drawn | OK |
| 4 | NC_4 | unconnected-(U21-NC-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | NC_5 | unconnected-(U21-NC-Pad5) | NC/unused as permitted by pin table | OK |
| 6 | D0B_6 | unconnected-(U21-D0B-Pad6) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 7 | D1B_7 | unconnected-(U21-D1B-Pad7) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 8 | D2B_8 | unconnected-(U21-D2B-Pad8) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 9 | D3B_9 | unconnected-(U21-D3B-Pad9) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 10 | DRVDD_10 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 11 | D4B_11 | unconnected-(U21-D4B-Pad11) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 12 | D5B_12 | unconnected-(U21-D5B-Pad12) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 13 | D6B_13 | unconnected-(U21-D6B-Pad13) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 14 | D7B_14 | unconnected-(U21-D7B-Pad14) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 15 | D8B_15 | unconnected-(U21-D8B-Pad15) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 16 | D9B_16 | unconnected-(U21-D9B-Pad16) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 17 | D10B_17 | unconnected-(U21-D10B-Pad17) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 18 | D11B_18 | unconnected-(U21-D11B-Pad18) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 19 | DRVDD_19 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 20 | D12B_20 | unconnected-(U21-D12B-Pad20) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 21 | D13B_21 | unconnected-(U21-D13B-Pad21) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 22 | ORB_22 | unconnected-(U21-ORB-Pad22) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 23 | DCOB_23 | unconnected-(U21-DCOB-Pad23) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 24 | DCOA_24 | U21_DCO | Named signal/connection as drawn | OK |
| 25 | NC_25 | unconnected-(U21-NC-Pad25) | NC/unused as permitted by pin table | OK |
| 26 | NC_26 | unconnected-(U21-NC-Pad26) | NC/unused as permitted by pin table | OK |
| 27 | D0A_27 | U21_D0 | Named signal/connection as drawn | OK |
| 28 | DRVDD_28 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 29 | D1A_29 | U21_D1 | Named signal/connection as drawn | OK |
| 30 | D2A_30 | U21_D2 | Named signal/connection as drawn | OK |
| 31 | D3A_31 | U21_D3 | Named signal/connection as drawn | OK |
| 32 | D4A_32 | U21_D4 | Named signal/connection as drawn | OK |
| 33 | D5A_33 | U21_D5 | Named signal/connection as drawn | OK |
| 34 | D6A_34 | U21_D6 | Named signal/connection as drawn | OK |
| 35 | D7A_35 | U21_D7 | Named signal/connection as drawn | OK |
| 36 | D8A_36 | U21_D8 | Named signal/connection as drawn | OK |
| 37 | DRVDD_37 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 38 | D9A_38 | U21_D9 | Named signal/connection as drawn | OK |
| 39 | D10A_39 | U21_D10 | Named signal/connection as drawn | OK |
| 40 | D11A_40 | U21_D11 | Named signal/connection as drawn | OK |
| 41 | D12A_41 | U21_D12 | Named signal/connection as drawn | OK |
| 42 | D13A_42 | U21_D13 | Named signal/connection as drawn | OK |
| 43 | ORA_43 | U21_OR | Named signal/connection as drawn | OK |
| 44 | SDIO/DCS_44 | ADC_SDIO | Named signal/connection as drawn | OK |
| 45 | SCLK/DFS_45 | ADC_SCLK | Named signal/connection as drawn | OK |
| 46 | CSB_46 | ADC_CSA | Named signal/connection as drawn | OK |
| 47 | OEB_47 | GND | Named signal/connection as drawn | OK |
| 48 | PDWN_48 | GND | Named signal/connection as drawn | OK |
| 49 | AVDD_49 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 50 | AVDD_50 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 51 | VIN+A_51 | I1_AP | Named signal/connection as drawn | OK |
| 52 | VIN-A_52 | I1_AN | Named signal/connection as drawn | OK |
| 53 | AVDD_53 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 54 | AVDD_54 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 55 | VREF_55 | U21_VREF | Named signal/connection as drawn | OK |
| 56 | SENSE_56 | GND | Named signal/connection as drawn | OK |
| 57 | VCM_57 | U21_VCM | Named signal/connection as drawn | OK |
| 58 | RBIAS_58 | U21_RBIAS | Named signal/connection as drawn | OK |
| 59 | AVDD_59 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 60 | AVDD_60 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 61 | VIN-B_61 | Q1_AN | Named signal/connection as drawn | OK |
| 62 | VIN+B_62 | Q1_AP | Named signal/connection as drawn | OK |
| 63 | AVDD_63 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 64 | AVDD_64 | 1V8A_A | Supply/ground at the voltage named by the net | OK |
| 65 | GND_65 | GND | Supply/ground at the voltage named by the net | OK |

Exposed paddle: ADI pin 0 is footprint pad 65, GND.

### U22 — AD9251-80
Footprint `DroneSAR-D:ADI_LFCSP-64-1EP_9x9mm_P0.5mm_EP6.2x6.2mm_CP-64-17`. Requirement source: AD9251 Rev C p. 12, Table 8; p. 32, Register 0x14.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | CLK+_1 | CKB_PC | Named signal/connection as drawn | OK |
| 2 | CLK-_2 | CKB_NC | Named signal/connection as drawn | OK |
| 3 | SYNC_3 | GND | Named signal/connection as drawn | OK |
| 4 | NC_4 | unconnected-(U22-NC-Pad4) | NC/unused as permitted by pin table | OK |
| 5 | NC_5 | unconnected-(U22-NC-Pad5) | NC/unused as permitted by pin table | OK |
| 6 | D0B_6 | unconnected-(U22-D0B-Pad6) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 7 | D1B_7 | unconnected-(U22-D1B-Pad7) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 8 | D2B_8 | unconnected-(U22-D2B-Pad8) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 9 | D3B_9 | unconnected-(U22-D3B-Pad9) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 10 | DRVDD_10 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 11 | D4B_11 | unconnected-(U22-D4B-Pad11) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 12 | D5B_12 | unconnected-(U22-D5B-Pad12) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 13 | D6B_13 | unconnected-(U22-D6B-Pad13) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 14 | D7B_14 | unconnected-(U22-D7B-Pad14) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 15 | D8B_15 | unconnected-(U22-D8B-Pad15) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 16 | D9B_16 | unconnected-(U22-D9B-Pad16) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 17 | D10B_17 | unconnected-(U22-D10B-Pad17) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 18 | D11B_18 | unconnected-(U22-D11B-Pad18) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 19 | DRVDD_19 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 20 | D12B_20 | unconnected-(U22-D12B-Pad20) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 21 | D13B_21 | unconnected-(U22-D13B-Pad21) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 22 | ORB_22 | unconnected-(U22-ORB-Pad22) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 23 | DCOB_23 | unconnected-(U22-DCOB-Pad23) | Channel B output; use interleaved Register 0x14 on A bus | CONDITIONAL: gateware must set mux |
| 24 | DCOA_24 | U22_DCO | Named signal/connection as drawn | OK |
| 25 | NC_25 | unconnected-(U22-NC-Pad25) | NC/unused as permitted by pin table | OK |
| 26 | NC_26 | unconnected-(U22-NC-Pad26) | NC/unused as permitted by pin table | OK |
| 27 | D0A_27 | U22_D0 | Named signal/connection as drawn | OK |
| 28 | DRVDD_28 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 29 | D1A_29 | U22_D1 | Named signal/connection as drawn | OK |
| 30 | D2A_30 | U22_D2 | Named signal/connection as drawn | OK |
| 31 | D3A_31 | U22_D3 | Named signal/connection as drawn | OK |
| 32 | D4A_32 | U22_D4 | Named signal/connection as drawn | OK |
| 33 | D5A_33 | U22_D5 | Named signal/connection as drawn | OK |
| 34 | D6A_34 | U22_D6 | Named signal/connection as drawn | OK |
| 35 | D7A_35 | U22_D7 | Named signal/connection as drawn | OK |
| 36 | D8A_36 | U22_D8 | Named signal/connection as drawn | OK |
| 37 | DRVDD_37 | 1V8D | Supply/ground at the voltage named by the net | OK |
| 38 | D9A_38 | U22_D9 | Named signal/connection as drawn | OK |
| 39 | D10A_39 | U22_D10 | Named signal/connection as drawn | OK |
| 40 | D11A_40 | U22_D11 | Named signal/connection as drawn | OK |
| 41 | D12A_41 | U22_D12 | Named signal/connection as drawn | OK |
| 42 | D13A_42 | U22_D13 | Named signal/connection as drawn | OK |
| 43 | ORA_43 | U22_OR | Named signal/connection as drawn | OK |
| 44 | SDIO/DCS_44 | ADC_SDIO | Named signal/connection as drawn | OK |
| 45 | SCLK/DFS_45 | ADC_SCLK | Named signal/connection as drawn | OK |
| 46 | CSB_46 | ADC_CSB | Named signal/connection as drawn | OK |
| 47 | OEB_47 | GND | Named signal/connection as drawn | OK |
| 48 | PDWN_48 | GND | Named signal/connection as drawn | OK |
| 49 | AVDD_49 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 50 | AVDD_50 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 51 | VIN+A_51 | I2_AP | Named signal/connection as drawn | OK |
| 52 | VIN-A_52 | I2_AN | Named signal/connection as drawn | OK |
| 53 | AVDD_53 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 54 | AVDD_54 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 55 | VREF_55 | U22_VREF | Named signal/connection as drawn | OK |
| 56 | SENSE_56 | GND | Named signal/connection as drawn | OK |
| 57 | VCM_57 | U22_VCM | Named signal/connection as drawn | OK |
| 58 | RBIAS_58 | U22_RBIAS | Named signal/connection as drawn | OK |
| 59 | AVDD_59 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 60 | AVDD_60 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 61 | VIN-B_61 | Q2_AN | Named signal/connection as drawn | OK |
| 62 | VIN+B_62 | Q2_AP | Named signal/connection as drawn | OK |
| 63 | AVDD_63 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 64 | AVDD_64 | 1V8A_B | Supply/ground at the voltage named by the net | OK |
| 65 | GND_65 | GND | Supply/ground at the voltage named by the net | OK |

Exposed paddle: ADI pin 0 is footprint pad 65, GND.

### U31 — THS4521
Footprint `Package_SO:VSSOP-8_3x3mm_P0.65mm`. Requirement source: THS4521 VSSOP-8 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VIN-_1 | I1_XN | Named signal/connection as drawn | OK |
| 2 | VOCM_2 | VOCM | Named signal/connection as drawn | OK |
| 3 | VS+_3 | 3V3_DRV | Supply/ground at the voltage named by the net | OK |
| 4 | VOUT+_4 | I1_OP | Named signal/connection as drawn | OK |
| 5 | VOUT-_5 | I1_ON | Named signal/connection as drawn | OK |
| 6 | VS-_6 | GND | Supply/ground at the voltage named by the net | OK |
| 7 | PD_7 | DRV_EN | Named signal/connection as drawn | OK |
| 8 | VIN+_8 | I1_XP | Named signal/connection as drawn | OK |

### U32 — THS4521
Footprint `Package_SO:VSSOP-8_3x3mm_P0.65mm`. Requirement source: THS4521 VSSOP-8 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VIN-_1 | I2_XN | Named signal/connection as drawn | OK |
| 2 | VOCM_2 | VOCM | Named signal/connection as drawn | OK |
| 3 | VS+_3 | 3V3_DRV | Supply/ground at the voltage named by the net | OK |
| 4 | VOUT+_4 | I2_OP | Named signal/connection as drawn | OK |
| 5 | VOUT-_5 | I2_ON | Named signal/connection as drawn | OK |
| 6 | VS-_6 | GND | Supply/ground at the voltage named by the net | OK |
| 7 | PD_7 | DRV_EN | Named signal/connection as drawn | OK |
| 8 | VIN+_8 | I2_XP | Named signal/connection as drawn | OK |

### U33 — THS4521
Footprint `Package_SO:VSSOP-8_3x3mm_P0.65mm`. Requirement source: THS4521 VSSOP-8 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VIN-_1 | Q1_XN | Named signal/connection as drawn | OK |
| 2 | VOCM_2 | VOCM | Named signal/connection as drawn | OK |
| 3 | VS+_3 | 3V3_DRV | Supply/ground at the voltage named by the net | OK |
| 4 | VOUT+_4 | Q1_OP | Named signal/connection as drawn | OK |
| 5 | VOUT-_5 | Q1_ON | Named signal/connection as drawn | OK |
| 6 | VS-_6 | GND | Supply/ground at the voltage named by the net | OK |
| 7 | PD_7 | DRV_EN | Named signal/connection as drawn | OK |
| 8 | VIN+_8 | Q1_XP | Named signal/connection as drawn | OK |

### U34 — THS4521
Footprint `Package_SO:VSSOP-8_3x3mm_P0.65mm`. Requirement source: THS4521 VSSOP-8 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | VIN-_1 | Q2_XN | Named signal/connection as drawn | OK |
| 2 | VOCM_2 | VOCM | Named signal/connection as drawn | OK |
| 3 | VS+_3 | 3V3_DRV | Supply/ground at the voltage named by the net | OK |
| 4 | VOUT+_4 | Q2_OP | Named signal/connection as drawn | OK |
| 5 | VOUT-_5 | Q2_ON | Named signal/connection as drawn | OK |
| 6 | VS-_6 | GND | Supply/ground at the voltage named by the net | OK |
| 7 | PD_7 | DRV_EN | Named signal/connection as drawn | OK |
| 8 | VIN+_8 | Q2_XP | Named signal/connection as drawn | OK |

### U40 — RTL8211F
Footprint `Package_DFN_QFN:QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm`. Requirement source: RTL8211F pp. 7–11, Tables 1–9; pp. 16–17, Tables 10–11.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | MDI0+_1 | MDI0P | Named signal/connection as drawn | OK |
| 2 | MDI0-_2 | MDI0N | Named signal/connection as drawn | OK |
| 3 | AVDD10_3 | 1V0 | Supply/ground at the voltage named by the net | OK |
| 4 | MDI1+_4 | MDI1P | Named signal/connection as drawn | OK |
| 5 | MDI1-_5 | MDI1N | Named signal/connection as drawn | OK |
| 6 | MDI2+_6 | MDI2P | Named signal/connection as drawn | OK |
| 7 | MDI2-_7 | MDI2N | Named signal/connection as drawn | OK |
| 8 | AVDD10_8 | 1V0 | Supply/ground at the voltage named by the net | OK |
| 9 | MDI3+_9 | MDI3P | Named signal/connection as drawn | OK |
| 10 | MDI3-_10 | MDI3N | Named signal/connection as drawn | OK |
| 11 | AVDD33_11 | 3V3_ETH | Supply/ground at the voltage named by the net | OK |
| 12 | PHYRSTB_12 | ETH_RST | Named signal/connection as drawn | OK |
| 13 | MDC_13 | ETH_MDC | Named signal/connection as drawn | OK |
| 14 | MDIO_14 | ETH_MDIO | Named signal/connection as drawn | OK |
| 15 | TXD3_15 | PHY_TXD3 | Named signal/connection as drawn | OK |
| 16 | TXD2_16 | PHY_TXD2 | Named signal/connection as drawn | OK |
| 17 | TXD1_17 | PHY_TXD1 | Named signal/connection as drawn | OK |
| 18 | TXD0_18 | PHY_TXD0 | Named signal/connection as drawn | OK |
| 19 | TXCTL_19 | PHY_TXCTL | Named signal/connection as drawn | OK |
| 20 | TXC_20 | PHY_TXC | Named signal/connection as drawn | OK |
| 21 | DVDD10_21 | 1V0 | Supply/ground at the voltage named by the net | OK |
| 22 | RXD3_22 | PHY_RXD3 | Named signal/connection as drawn | OK |
| 23 | RXD2_23 | PHY_RXD2 | Named signal/connection as drawn | OK |
| 24 | RXD1_24 | PHY_RXD1 | Named signal/connection as drawn | OK |
| 25 | RXD0_25 | PHY_RXD0 | Named signal/connection as drawn | OK |
| 26 | RXCTL_26 | PHY_RXCTL | Named signal/connection as drawn | OK |
| 27 | RXC_27 | PHY_RXC | Named signal/connection as drawn | OK |
| 28 | DVDD_RG_28 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 29 | DVDD33_29 | 3V3_ETH | Supply/ground at the voltage named by the net | OK |
| 30 | REG_OUT_30 | U40_SW | Named signal/connection as drawn | OK |
| 31 | INTB_31 | ETH_INT | Named signal/connection as drawn | OK |
| 32 | LED0_32 | ETH_LED0 | Named signal/connection as drawn | OK |
| 33 | LED1_33 | ETH_LED1 | Named signal/connection as drawn | OK |
| 34 | LED2_34 | ETH_LED2 | Named signal/connection as drawn | OK |
| 35 | CLKOUT_35 | unconnected-(U40-CLKOUT-Pad35) | NC/unused as permitted by pin table | OK |
| 36 | XTAL_IN_36 | Y2_A | Named signal/connection as drawn | OK |
| 37 | XTAL_OUT_37 | Y2_B | Named signal/connection as drawn | OK |
| 38 | AVDD10_38 | 1V0 | Supply/ground at the voltage named by the net | OK |
| 39 | RSET_39 | U40_RSET | Named signal/connection as drawn | OK |
| 40 | AVDD33_40 | 3V3_ETH | Supply/ground at the voltage named by the net | OK |
| 41 | EP_41 | GND | Supply/ground at the voltage named by the net | OK |

### U50 — FT2232HL
Footprint `Package_QFP:LQFP-64_10x10mm_P0.5mm`. Requirement source: FT2232H DS 2.8 LQFP-64 pin tables; p. 27, EEPROM configuration.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | GND_1 | GND | Supply/ground at the voltage named by the net | OK |
| 2 | OSCI_2 | Y3_A | Named signal/connection as drawn | OK |
| 3 | OSCO_3 | Y3_B | Named signal/connection as drawn | OK |
| 4 | VPHY_4 | 3V3_USB | Supply/ground at the voltage named by the net | OK |
| 5 | GND_5 | GND | Supply/ground at the voltage named by the net | OK |
| 6 | REF_6 | U50_REF | Named signal/connection as drawn | OK |
| 7 | DM_7 | USB_DM | Named signal/connection as drawn | OK |
| 8 | DP_8 | USB_DP | Named signal/connection as drawn | OK |
| 9 | VPLL_9 | 3V3_USB | Supply/ground at the voltage named by the net | OK |
| 10 | GND_10 | GND | Supply/ground at the voltage named by the net | OK |
| 11 | GND_11 | GND | Supply/ground at the voltage named by the net | OK |
| 12 | VCORE_12 | 1V8_USB | Supply/ground at the voltage named by the net | OK |
| 13 | TEST_13 | GND | Named signal/connection as drawn | OK |
| 14 | RESET_14 | USB_RST | Named signal/connection as drawn | OK |
| 15 | GND_15 | GND | Supply/ground at the voltage named by the net | OK |
| 16 | TCK_16 | FT_TCK | Named signal/connection as drawn | OK |
| 17 | TDI_17 | FT_TDI | Named signal/connection as drawn | OK |
| 18 | TDO_18 | FT_TDO | Named signal/connection as drawn | OK |
| 19 | TMS_19 | FT_TMS | Named signal/connection as drawn | OK |
| 20 | VCCIO_20 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 21 | NC_21 | unconnected-(U50-NC-Pad21) | NC/unused as permitted by pin table | OK |
| 22 | NC_22 | unconnected-(U50-NC-Pad22) | NC/unused as permitted by pin table | OK |
| 23 | NC_23 | unconnected-(U50-NC-Pad23) | NC/unused as permitted by pin table | OK |
| 24 | NC_24 | unconnected-(U50-NC-Pad24) | NC/unused as permitted by pin table | OK |
| 25 | GND_25 | GND | Supply/ground at the voltage named by the net | OK |
| 26 | NC_26 | unconnected-(U50-NC-Pad26) | NC/unused as permitted by pin table | OK |
| 27 | NC_27 | unconnected-(U50-NC-Pad27) | NC/unused as permitted by pin table | OK |
| 28 | NC_28 | unconnected-(U50-NC-Pad28) | NC/unused as permitted by pin table | OK |
| 29 | NC_29 | unconnected-(U50-NC-Pad29) | NC/unused as permitted by pin table | OK |
| 30 | NC_30 | unconnected-(U50-NC-Pad30) | NC/unused as permitted by pin table | OK |
| 31 | VCCIO_31 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 32 | NC_32 | unconnected-(U50-NC-Pad32) | NC/unused as permitted by pin table | OK |
| 33 | NC_33 | unconnected-(U50-NC-Pad33) | NC/unused as permitted by pin table | OK |
| 34 | NC_34 | unconnected-(U50-NC-Pad34) | NC/unused as permitted by pin table | OK |
| 35 | GND_35 | GND | Supply/ground at the voltage named by the net | OK |
| 36 | NC_36 | unconnected-(U50-NC-Pad36) | NC/unused as permitted by pin table | OK |
| 37 | VCORE_37 | 1V8_USB | Supply/ground at the voltage named by the net | OK |
| 38 | TXD_38 | UART_TXD | Named signal/connection as drawn | OK |
| 39 | RXD_39 | UART_RXD | Named signal/connection as drawn | OK |
| 40 | RTS_40 | UART_RTS | Named signal/connection as drawn | OK |
| 41 | NC_41 | unconnected-(U50-NC-Pad41) | NC/unused as permitted by pin table | OK |
| 42 | VCCIO_42 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 43 | NC_43 | unconnected-(U50-NC-Pad43) | NC/unused as permitted by pin table | OK |
| 44 | NC_44 | unconnected-(U50-NC-Pad44) | NC/unused as permitted by pin table | OK |
| 45 | NC_45 | unconnected-(U50-NC-Pad45) | NC/unused as permitted by pin table | OK |
| 46 | NC_46 | unconnected-(U50-NC-Pad46) | NC/unused as permitted by pin table | OK |
| 47 | GND_47 | GND | Supply/ground at the voltage named by the net | OK |
| 48 | NC_48 | unconnected-(U50-NC-Pad48) | NC/unused as permitted by pin table | OK |
| 49 | VREGOUT_49 | 1V8_USB | Regulator/output power at the voltage named by the net | OK |
| 50 | VREGIN_50 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 51 | GND_51 | GND | Supply/ground at the voltage named by the net | OK |
| 52 | NC_52 | unconnected-(U50-NC-Pad52) | NC/unused as permitted by pin table | OK |
| 53 | NC_53 | unconnected-(U50-NC-Pad53) | NC/unused as permitted by pin table | OK |
| 54 | NC_54 | unconnected-(U50-NC-Pad54) | NC/unused as permitted by pin table | OK |
| 55 | NC_55 | unconnected-(U50-NC-Pad55) | NC/unused as permitted by pin table | OK |
| 56 | VCCIO_56 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 57 | NC_57 | unconnected-(U50-NC-Pad57) | NC/unused as permitted by pin table | OK |
| 58 | NC_58 | unconnected-(U50-NC-Pad58) | NC/unused as permitted by pin table | OK |
| 59 | NC_59 | unconnected-(U50-NC-Pad59) | NC/unused as permitted by pin table | OK |
| 60 | NC_60 | unconnected-(U50-NC-Pad60) | NC/unused as permitted by pin table | OK |
| 61 | EEDATA_61 | EE_DATA | Named signal/connection as drawn | OK |
| 62 | EECLK_62 | EE_CLK | Named signal/connection as drawn | OK |
| 63 | EECS_63 | EE_CS | Named signal/connection as drawn | OK |
| 64 | VCORE_64 | 1V8_USB | Supply/ground at the voltage named by the net | OK |

### U51 — 93LC56B
Footprint `Package_TO_SOT_SMD:SOT-23-6`. Requirement source: 93LC56B DS21794G p. 3, SOT-23 pin table (B = fixed ×16).

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | DO_1 | EE_DO | Named signal/connection as drawn | OK |
| 2 | VSS_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | DI_3 | EE_DATA | Named signal/connection as drawn | OK |
| 4 | CLK_4 | EE_CLK | Named signal/connection as drawn | OK |
| 5 | CS_5 | EE_CS | Named signal/connection as drawn | OK |
| 6 | VCC_6 | 3V3 | Supply/ground at the voltage named by the net | OK |

### U60 — ISM330DHCX
Footprint `Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y`. Requirement source: ISM330DHCX LGA-14 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | SDO_1 | IMU_SDO | Named signal/connection as drawn | OK |
| 2 | SDX_2 | GND | Named signal/connection as drawn | OK |
| 3 | SCX_3 | GND | Named signal/connection as drawn | OK |
| 4 | INT1_4 | IMU_INT1 | Named signal/connection as drawn | OK |
| 5 | VDDIO_5 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 6 | GND_6 | GND | Supply/ground at the voltage named by the net | OK |
| 7 | GND_7 | GND | Supply/ground at the voltage named by the net | OK |
| 8 | VDD_8 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 9 | INT2_9 | IMU_INT2 | Named signal/connection as drawn | OK |
| 10 | OCS_10 | unconnected-(U60-OCS-Pad10) | NC/unused as permitted by pin table | OK |
| 11 | SDOX_11 | unconnected-(U60-SDOX-Pad11) | NC/unused as permitted by pin table | OK |
| 12 | CS_12 | IMU_CS | Named signal/connection as drawn | OK |
| 13 | SCK_13 | IMU_SCK | Named signal/connection as drawn | OK |
| 14 | SDI_14 | IMU_SDI | Named signal/connection as drawn | OK |

### U61 — ADS1115
Footprint `Package_SO:MSOP-10_3x3mm_P0.5mm`. Requirement source: ADS1115 MSOP-10 pin table and address table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | ADDR_1 | GND | Named signal/connection as drawn | OK |
| 2 | ALERT_2 | unconnected-(U61-ALERT-Pad2) | NC/unused as permitted by pin table | OK |
| 3 | GND_3 | GND | Supply/ground at the voltage named by the net | OK |
| 4 | AIN0_4 | M_V6 | Named signal/connection as drawn | OK |
| 5 | AIN1_5 | M_V6H | Named signal/connection as drawn | OK |
| 6 | AIN2_6 | M_3V3 | Named signal/connection as drawn | OK |
| 7 | AIN3_7 | M_1V1 | Named signal/connection as drawn | OK |
| 8 | VDD_8 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 9 | SDA_9 | MON_SDA | Named signal/connection as drawn | OK |
| 10 | SCL_10 | MON_SCL | Named signal/connection as drawn | OK |

### U62 — ADS1115
Footprint `Package_SO:MSOP-10_3x3mm_P0.5mm`. Requirement source: ADS1115 MSOP-10 pin table and address table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | ADDR_1 | 3V3 | Named signal/connection as drawn | OK |
| 2 | ALERT_2 | unconnected-(U62-ALERT-Pad2) | NC/unused as permitted by pin table | OK |
| 3 | GND_3 | GND | Supply/ground at the voltage named by the net | OK |
| 4 | AIN0_4 | M_1V8A | Named signal/connection as drawn | OK |
| 5 | AIN1_5 | M_1V8D | Named signal/connection as drawn | OK |
| 6 | AIN2_6 | M_2V5 | Named signal/connection as drawn | OK |
| 7 | AIN3_7 | M_ILM | Named signal/connection as drawn | OK |
| 8 | VDD_8 | 3V3 | Supply/ground at the voltage named by the net | OK |
| 9 | SDA_9 | MON_SDA | Named signal/connection as drawn | OK |
| 10 | SCL_10 | MON_SCL | Named signal/connection as drawn | OK |

### U63 — 24AA025E48
Footprint `Package_TO_SOT_SMD:SOT-23-6`. Requirement source: 24AA025E48 SOT-23-6 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | SCL_1 | MON_SCL | Named signal/connection as drawn | OK |
| 2 | VSS_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | SDA_3 | MON_SDA | Named signal/connection as drawn | OK |
| 4 | A1_4 | GND | Named signal/connection as drawn | OK |
| 5 | A0_5 | GND | Named signal/connection as drawn | OK |
| 6 | VCC_6 | 3V3 | Supply/ground at the voltage named by the net | OK |

### U64 — SN74LVC1G17-Q1
Footprint `Package_TO_SOT_SMD:SOT-353_SC-70-5`. Requirement source: SN74LVC1G17 SC-70-5 pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | NC_1 | unconnected-(U64-NC-Pad1) | NC/unused as permitted by pin table | OK |
| 2 | A_2 | U64_A | Named signal/connection as drawn | OK |
| 3 | GND_3 | GND | Supply/ground at the voltage named by the net | OK |
| 4 | Y_4 | AP_RX | Named signal/connection as drawn | OK |
| 5 | VCC_5 | 3V3 | Supply/ground at the voltage named by the net | OK |

### Y1 — 25 MHz
Footprint `Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm`. Requirement source: ASE four-pad oscillator pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | EN_1 | 3V3 | Named signal/connection as drawn | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | OUT_3 | Y1_OUT | Named signal/connection as drawn | OK |
| 4 | VDD_4 | 3V3 | Supply/ground at the voltage named by the net | OK |

### Y2 — 25 MHz crystal
Footprint `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm`. Requirement source: four-pad crystal pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | X1_1 | Y2_A | Named signal/connection as drawn | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | X2_3 | Y2_B | Named signal/connection as drawn | OK |
| 4 | GND_4 | GND | Supply/ground at the voltage named by the net | OK |

### Y3 — 12 MHz crystal
Footprint `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm`. Requirement source: four-pad crystal pin table.

| Pad/pin | Sheet name | Net | Sheet requirement | Verdict |
|---|---|---|---|---|
| 1 | X1_1 | Y3_A | Named signal/connection as drawn | OK |
| 2 | GND_2 | GND | Supply/ground at the voltage named by the net | OK |
| 3 | X2_3 | Y3_B | Named signal/connection as drawn | OK |
| 4 | GND_4 | GND | Supply/ground at the voltage named by the net | OK |

## 5. T2 — Every supply

The tree is J1 → F1 → Q1 reverse-polarity MOSFET → R102 shunt → VBAT; D1 clamps VBAT and C101–C104 hold it. U1 makes V6; U2/U3 make 3V3/1V1. U4/U5/U6 make 1V8A/1V8D/2V5. U7 switches V6H to J2; R706 passes VBAT_H to J2 pin 40. Currents below are design budgets or datasheet maxima, not measurements. “Min track” excludes wider pours and direct pad-to-pad switch connections; `work/rail_stats.py` is the source. Via counts are total net vias, not a claim that every via carries the full current.

| Rail | Parts/path; setpoint and tolerance | Current | Narrowest track / vias | Capacitors, ripple and rating |
|---|---|---|---|---|
| VIN | J1 battery 10.5–26 V | Main 5 A fuse; head ≤2 A plus local | Direct F.Cu pour / 0 | Connector/fuse energy set by battery and lead |
| VIN_F | F1 5 A 63 V → Q1 drain | Same | Direct pour / 0 | F1 and Q1 voltage/current choices |
| VIN_P | Q1 source; D3 12 V gate clamp | Same | 0.15 mm sense branch; main 0.30/pour / 4 | Q1 conducts forward and blocks reversed input |
| VBAT | R102 10 mΩ → U1, R706, D1 | Head + local; R102 90 mW at 3 A | 0.15 mm is monitor branch; pour / 18 | 100 µF 50 V + 2×4.7 µF 50 V + 100 nF 50 V |
| VBAT_H | R706 100 Ω → J2.40 | Contract ≤10 mA | 0.30 mm / 0 | Uses VBAT capacitors/clamp; head has its own 50 V parts |
| V6 | U1: 66.5k/10k, 0.8 V ref | 6.0588–6.1812 V reference-only; ≤2 A head + local | 0.30 mm / 25; In2 pour | 4×22 µF 25 V; ideal 2.66 mVpp at 26 V, 500 kHz |
| V6_S | FB1 120 Ω 6 A → U7 input | Head ≤2 A | 0.15 mm sense link / 0; pour | 2×22 µF 25 V + 100 nF |
| V6H | U7 OUT → J2.37–39 | R701 1.33k gives roughly 2.5 A limit; ≥2 A required | 0.15 mm sense, main 0.30/pour / 0 | 22 µF 25 V; U7 limits/OVLO/soft-start |
| 3V3 | U2: 14.7k/4.7k | 3.269–3.335 V reference-only; U4 max 171 mA plus other 3V3 loads | 0.15 mm local / 94; In2 pour | 3×22 µF 10 V; ideal 0.61 mVpp at 1 MHz |
| 1V1 | U3: 1.78k/4.7k | 1.092–1.114 V reference-only; FPGA core load not supplied | 0.20 mm / 15; In2 pour | 3×22 µF 10 V + nine local 100 nF; ideal 0.78 mVpp |
| 1V8A | U4 fixed 1.8 V → FB21/FB22 | Two AD9251 AVDD: 171 mA maximum combined | 0.30 mm / 7 | 1 µF; U4 worst-case power 0.262 W, 49 °C JEDEC rise |
| 1V8A_A/B | Ferrite each to one ADC AVDD group | 85.5 mA maximum each | Direct zone / 14 each | Each 10 µF 10 V + 4×100 nF |
| 1V8D | U5 fixed 1.8 V | ADC outputs plus FPGA banks 6/7; load dependent | 0.30 mm / 25 | 1 µF, two 4.7 µF and local 100 nF |
| 2V5 | U6 LP5907-2.5 | FPGA VCCAUX and clock source | 0.15 mm local / 5 | 1 µF + local 100 nF |
| 2V5_CLK | FB20 220 Ω 2 A → U20 | CDCLVD1204 below 186 mA datasheet example | 0.30 mm / 3 | 4.7 µF + 2×100 nF |
| 3V3_DRV | FB30 220 Ω 2 A → U31–U34 | Four driver quiescents plus signal-dependent output current | Direct zone / 10 | 10 µF 10 V + local 100 nF per driver |
| 3V3_ETH | FB40 600 Ω → U40 | PHY analog/digital 3.3 V | 0.15 mm local / 5 | 10 µF 10 V + local 100 nF |
| 1V0 | U40 REG_OUT → L40 2.2 µH | PHY core only, as required | Direct pour / 5 | 10 µF 10 V + four 100 nF; ripple not specified in supplied PHY sheet |
| 3V3_USB | FB50 600 Ω → U50 VPHY/VPLL | FT2232H analog/PLL | 0.15 mm / 3 | Local 100 nF |
| 1V8_USB | U50 VREGOUT → VCORE | FT2232H core | 0.15 mm / 2 | 4.7 µF + three 100 nF |
| VBUS | J4 → reset divider/ESD only | About 0.34 mA divider; no system power | 0.30 mm / 0 | 1 µF; see F-02 |
| GNSS_VCC | D6 B5819W → J5.1 | External receiver current unspecified; diode is not a current limiter | Direct pour / 0 | 10 µF 10 V |

Ideal ripple calculations are in `work/power_calcs.py`; they exclude capacitor DC-bias loss, ESR and load transients. Unmarked 100 nF capacitor voltage ratings and inductor saturation ratings are absent from the netlist, so they cannot be certified from these files.

### Power state and fault behaviour

| State/short | Result |
|---|---|
| Power-up | F-01 applies first. U1 soft-starts V6. U2/U3 have 470 nF NR/SS (about 5 ms typical); 3V3 and 1V1 rise together. 2V5/1V8 follow 3V3. FPGA POR monitors 1V1, 2V5 and VCCIO8. PHY reset has 4.7k/1 µF delay. |
| Power-down | HEAD_EN and DRV_EN have 10k pull-downs; head control inputs on the head also have 10k. U2/U3 output discharge is off by S-CONF = 9.31k, so decay depends on loads. No supply-order requirement is imposed on V6H and VBAT_H by the head contract. |
| Battery reversed | Q1 is off; D3 clamps gate-source in the safe direction. VBAT, V6H and VBAT_H remain unpowered. |
| USB alone | No system rail; no programming. VBUS drives only the reset divider/ESD. |
| J2 V6H short | U7 fast-trip/current limit and ITIMER act; FLT is pulled to 3V3 and visible to FPGA. Main board remains powered. |
| J2 VBAT_H short | R706 limits to at most 0.26 A at 26 V, but 6.76 W in an 0603 resistor is not a survivable continuous rating; it is expected to fail open. No head overvoltage results. |
| J5 GNSS_VCC short | U2 enters current limit through D6; no dedicated fuse/current limit exists. D6 and the connector are stressed until U2 limits. |
| J7/J8 3V3 short | U2 current limit collapses 3V3 and downstream logic; no independent header fuse. |
| USB VBUS short | Only C5201/D5/reset divider load the host; no battery backfeed path. |
| Ethernet MDI short | Jack magnetics isolate DC from PHY; no battery path. |
| Who drives an unpowered chip? | Head outputs are pulled down while FPGA is empty. SDA/SCL have pull-ups only on the head. USB data may be driven by a host while U50 is off (F-02); V6 monitors use 100k dividers. No other deliberate backfeed driver was found. GNSS_RX has a 100k pull-up through 330 Ω to the external receiver. |

## 6. T3 — Converters and their surroundings

`work/layout_stats.py` measures pin/capacitor centres and ground-via access. Most local capacitors use filled/capped via-in-pad ground returns (0.000 mm in the table), so centre distance is a useful loop proxy, not a routed-loop claim. U23 does not exist in this netlist; U21 is the second ADC and is included. All fast reference layers are solid ground.

| Device | Nearest-cap result across every supply pin | Switch node | Feedback/layout | Exposed pad |
|---|---|---|---|---|
| U1 TPS54560 | VBAT C104 1.929 mm; both ground returns via-in-pad | 39.206 mm² F.Cu, no via | R113/R114 at 3.4 mm; COMP parts east of chip; solid In1 beneath | EP9: 15 GND vias |
| U2 TPS62913 | V6 C203 1.450 mm; ground via-in-pad | 6.490 mm² F.Cu, no via | R205/R206 3.1 mm north; no switch trace under FB on In1 | PGND via-in-pad |
| U3 TPS62913 | V6 C303 1.450 mm; ground via-in-pad | 6.490 mm² F.Cu, no via | R305/R306 about 3.1 mm east; solid In1 beneath | PGND via-in-pad |
| U5 TPS7A2018 | 3V3 C501 1.563 mm; output C502 local | Linear, no SW | Fixed 1.8 V; input/output loops short | None |
| U7 TPS259470 | V6_S C703 2.103 mm; ground via-in-pad | Protected DC output, no SW | OVLO R702/R703 south; ILM R701 north | None |
| U10 ECP5 | 23 supply balls checked; worst nearest-cap centre 1.600 mm, most 0.025/0.775 mm | 1 MHz sync I/O only | Local 100 nF under BGA with short ground vias | BGA, no EP |
| U20 CDCLVD1204 | 2V5_CLK C2003 1.741 mm; cap ground via-in-pad | LVDS only | 100 Ω input/output terminations present | EP17: 4 GND vias |
| U21 AD9251 | 12 supply pins: maximum 1.946 mm; DRVDD28/37 cap centres 0.000 mm | DDR CMOS outputs | VREF 1 µF+100 nF; VCM 100 nF; RBIAS 10k | EP65: 17 GND vias |
| U22 AD9251 | 12 supply pins: maximum 2.042 mm; DRVDD28/37 cap centres about 0.000 mm | DDR CMOS outputs | Same as U21 | EP65: 22 GND vias |
| U23 | No such reference in the supplied design | — | — | — |
| U40 RTL8211F | 8 supply pins: maximum 0.500 mm centre; worst cap-ground-via 0.850 mm | 6.675 mm² F.Cu REG_OUT, no via | RSET 2.49k nearby; internal regulator | EP41: 14 GND vias |
| U50 FT2232H | 11 supply pins: maximum 2.160 mm; cap grounds via-in-pad | USB D+/D− only | 12 MHz crystal local; REF 12k; RESET divider correct | None |
| U60 ISM330DHCX | VDDIO C6012 2.021 mm; VDD C6011 1.358 mm | SPI only | Slow MEMS layout; solid ground | None |

### Every measured supply pin

| Device pin | Rail | Nearest cap | Centre mm | Cap GND-via mm | Rail vias within 2 mm |
|---|---|---|---:|---:|---:|
| U1.2 | VBAT | C104 | 1.929 | 0.000 | 2 |
| U2.6 | V6 | C203 | 1.450 | 0.000 | 2 |
| U3.6 | V6 | C303 | 1.450 | 0.000 | 2 |
| U5.1 | 3V3 | C501 | 1.563 | 0.000 | 3 |
| U7.5 | V6_S | C703 | 2.103 | 0.000 | 0 |
| U10.F10 | 3V3 | C1027 | 0.025 | 0.025 | 3 |
| U10.F11 | 3V3 | C1027 | 0.775 | 0.025 | 3 |
| U10.F6 | 3V3 | C1026 | 0.775 | 0.025 | 2 |
| U10.F7 | 3V3 | C1026 | 0.025 | 0.025 | 2 |
| U10.G11 | 2V5 | C1013 | 0.025 | 0.025 | 1 |
| U10.G6 | 1V1 | C1007 | 0.775 | 0.025 | 2 |
| U10.G7 | 1V1 | C1007 | 0.025 | 0.025 | 3 |
| U10.G9 | 1V1 | C1006 | 0.025 | 0.025 | 2 |
| U10.H11 | 3V3 | C1025 | 0.025 | 0.025 | 5 |
| U10.H6 | 1V8D | C1043 | 0.775 | 0.025 | 4 |
| U10.H7 | 1V8D | C1043 | 0.025 | 0.025 | 4 |
| U10.J11 | 3V3 | C1024 | 0.025 | 0.025 | 4 |
| U10.J6 | 1V8D | C1042 | 0.775 | 0.025 | 4 |
| U10.J7 | 1V8D | C1042 | 0.025 | 0.025 | 4 |
| U10.K11 | 3V3 | C1024 | 0.800 | 0.025 | 4 |
| U10.L10 | 1V1 | C1004 | 0.025 | 0.025 | 3 |
| U10.L11 | 3V3 | C1024 | 1.600 | 0.025 | 3 |
| U10.L6 | 3V3 | C1023 | 0.025 | 0.025 | 1 |
| U10.L7 | 2V5 | C1012 | 0.025 | 0.025 | 1 |
| U10.L8 | 1V1 | C1005 | 0.025 | 0.025 | 3 |
| U10.L9 | 1V1 | C1002 | 0.025 | 0.025 | 3 |
| U20.5 | 2V5_CLK | C2003 | 1.741 | 0.000 | 2 |
| U21.10 | 1V8D | C2107 | 1.532 | 0.000 | 2 |
| U21.19 | 1V8D | C2108 | 1.532 | 0.000 | 2 |
| U21.28 | 1V8D | C2109 | 0.000 | 0.000 | 1 |
| U21.37 | 1V8D | C2110 | 0.000 | 0.000 | 1 |
| U21.49 | 1V8A_A | C2102 | 1.665 | 0.000 | 4 |
| U21.50 | 1V8A_A | C2102 | 1.540 | 0.000 | 4 |
| U21.53 | 1V8A_A | C2103 | 1.545 | 0.000 | 4 |
| U21.54 | 1V8A_A | C2103 | 1.685 | 0.000 | 3 |
| U21.59 | 1V8A_A | C2104 | 1.946 | 0.000 | 3 |
| U21.60 | 1V8A_A | C2104 | 1.685 | 0.000 | 4 |
| U21.63 | 1V8A_A | C2105 | 1.612 | 0.000 | 5 |
| U21.64 | 1V8A_A | C2105 | 1.533 | 0.000 | 3 |
| U22.10 | 1V8D | C2207 | 1.334 | 0.000 | 2 |
| U22.19 | 1V8D | C2208 | 1.563 | 0.000 | 2 |
| U22.28 | 1V8D | C2209 | 0.000 | 0.000 | 1 |
| U22.37 | 1V8D | C2210 | 0.001 | 0.000 | 1 |
| U22.49 | 1V8A_B | C2202 | 1.533 | 0.000 | 3 |
| U22.50 | 1V8A_B | C2202 | 1.612 | 0.000 | 4 |
| U22.53 | 1V8A_B | C2203 | 1.518 | 0.000 | 4 |
| U22.54 | 1V8A_B | C2203 | 1.557 | 0.000 | 3 |
| U22.59 | 1V8A_B | C2204 | 2.042 | 0.000 | 2 |
| U22.60 | 1V8A_B | C2204 | 1.752 | 0.000 | 4 |
| U22.63 | 1V8A_B | C2205 | 1.612 | 0.000 | 5 |
| U22.64 | 1V8A_B | C2205 | 1.533 | 0.000 | 4 |
| U40.3 | 1V0 | C4002 | 0.001 | 0.000 | 1 |
| U40.8 | 1V0 | C4003 | 0.001 | 0.000 | 1 |
| U40.11 | 3V3_ETH | C4012 | 0.001 | 0.000 | 1 |
| U40.21 | 1V0 | C4004 | 0.001 | 0.150 | 1 |
| U40.28 | 3V3 | C4021 | 0.441 | 0.000 | 1 |
| U40.29 | 3V3_ETH | C4013 | 0.500 | 0.850 | 1 |
| U40.38 | 1V0 | C4005 | 0.000 | 0.000 | 1 |
| U40.40 | 3V3_ETH | C4014 | 0.220 | 0.000 | 1 |
| U50.4 | 3V3_USB | C5012 | 1.585 | 0.000 | 1 |
| U50.9 | 3V3_USB | C5013 | 1.628 | 0.000 | 0 |
| U50.12 | 1V8_USB | C5002 | 1.566 | 0.000 | 2 |
| U50.20 | 3V3 | C5022 | 1.936 | 0.000 | 2 |
| U50.31 | 3V3 | C5023 | 1.675 | 0.000 | 2 |
| U50.37 | 1V8_USB | C5003 | 1.925 | 0.000 | 0 |
| U50.42 | 3V3 | C5024 | 1.925 | 0.000 | 2 |
| U50.50 | 3V3 | C5021 | 2.008 | 0.000 | 1 |
| U50.56 | 3V3 | C5025 | 1.925 | 0.000 | 2 |
| U50.64 | 1V8_USB | C5004 | 1.925 | 0.000 | 0 |
| U60.5 | 3V3 | C6012 | 2.021 | 0.000 | 2 |
| U60.8 | 3V3 | C6011 | 1.358 | 0.000 | 4 |

## 7. T4 — Fast and quiet lines

All lengths are copper sums from `work/signal_stats.py`; series-component body lengths are excluded, so end-to-end groups are the sum of the two named nets. There are no track arcs. F.Cu references In1 GND, B.Cu references In4 GND, and In3 references In4 GND; In1/In4 each cover 6,435 mm², the whole board inside a 0.5 mm inset. No fast line crosses a plane split on its adjacent reference layer. `work/neighbors.py` gives nearest foreign track edge clearance; pads are excluded from that neighbour metric. Minimum observed foreign-track clearance is 0.133 mm, above the 0.100 mm rule. Ground-via distance is the worst for that net (zero means no vias).

| Net | Copper mm | Layer:mm | Min width mm | Vias / worst GND-via mm | Nearest foreign net / gap mm | Termination |
|---|---:|---|---:|---|---|---|
| CLKP | 9.090 | F.Cu:9.090 | 0.120 | 0 / 0.000 | CLKN / 0.200 | R2001 100 Ω at fanout input |
| CLKN | 7.818 | F.Cu:7.818 | 0.120 | 0 / 0.000 | U20_SEL / 0.148 | R2001 100 Ω at fanout input |
| CKA_P | 30.366 | F.Cu:2.340,B.Cu:28.026 | 0.120 | 2 / 0.814 | CKA_N / 0.170 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKA_N | 30.950 | F.Cu:3.138,B.Cu:27.813 | 0.120 | 2 / 0.707 | ADC_SDIO / 0.162 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKA_PC | 1.677 | F.Cu:1.677 | 0.120 | 0 / 0.000 | CKA_NC / 0.380 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKA_NC | 1.926 | F.Cu:1.926 | 0.120 | 0 / 0.000 | CKA_PC / 0.380 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKB_P | 6.001 | F.Cu:3.327,B.Cu:2.674 | 0.120 | 2 / 0.650 | CKB_N / 0.200 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKB_N | 5.411 | F.Cu:3.340,B.Cu:2.071 | 0.120 | 2 / 0.743 | CKB_P / 0.200 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKB_PC | 3.023 | F.Cu:3.023 | 0.120 | 0 / 0.000 | CKB_NC / 0.380 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CKB_NC | 1.716 | F.Cu:1.716 | 0.120 | 0 / 0.000 | CKB_PC / 0.380 | R2011/R2021 100 Ω; C2011/12 or C2021/22 AC couple |
| CLK50P | 26.421 | F.Cu:3.201,B.Cu:23.219 | 0.120 | 2 / 0.700 | CLK50N / 0.181 | R2006 100 Ω at FPGA |
| CLK50N | 27.887 | F.Cu:4.500,B.Cu:23.387 | 0.120 | 2 / 0.585 | CLK50P / 0.181 | R2006 100 Ω at FPGA |
| ADA_D0 | 5.048 | F.Cu:5.048 | 0.150 | 0 / 0.000 | ADA_D11 / 0.250 | 33 Ω source series |
| ADA_D1 | 6.157 | F.Cu:0.919,B.Cu:5.238 | 0.150 | 2 / 1.202 | ADA_D0 / 0.300 | 33 Ω source series |
| ADA_D2 | 7.269 | F.Cu:0.250,B.Cu:7.019 | 0.150 | 2 / 1.167 | ADA_D11 / 0.250 | 33 Ω source series |
| ADA_D3 | 13.768 | F.Cu:13.768 | 0.150 | 0 / 0.000 | ADA_D8 / 0.239 | 33 Ω source series |
| ADA_D4 | 10.526 | F.Cu:0.354,B.Cu:10.173 | 0.150 | 2 / 0.906 | ADA_D3 / 0.250 | 33 Ω source series |
| ADA_D5 | 15.555 | F.Cu:0.121,B.Cu:15.434 | 0.150 | 2 / 1.651 | ADA_D7 / 0.200 | 33 Ω source series |
| ADA_D6 | 11.592 | F.Cu:0.271,B.Cu:11.322 | 0.150 | 2 / 1.282 | ADA_D9 / 0.133 | 33 Ω source series |
| ADA_D7 | 13.730 | F.Cu:0.071,B.Cu:13.659 | 0.150 | 2 / 1.803 | ADA_D5 / 0.200 | 33 Ω source series |
| ADA_D8 | 19.659 | F.Cu:0.421,B.Cu:19.239 | 0.150 | 2 / 1.001 | ADA_D3 / 0.239 | 33 Ω source series |
| ADA_D9 | 20.095 | F.Cu:0.250,B.Cu:19.845 | 0.150 | 2 / 1.342 | ADA_D6 / 0.133 | 33 Ω source series |
| ADA_D10 | 21.660 | F.Cu:21.660 | 0.150 | 0 / 0.000 | DRV_EN / 0.250 | 33 Ω source series |
| ADA_D11 | 19.427 | F.Cu:19.427 | 0.150 | 0 / 0.000 | ADA_D9 / 0.250 | 33 Ω source series |
| ADA_D12 | 22.176 | B.Cu:22.176 | 0.150 | 2 / 1.131 | ADA_OR / 0.168 | 33 Ω source series |
| ADA_D13 | 26.933 | F.Cu:26.933 | 0.150 | 0 / 0.000 | 1V1 / 0.295 | 33 Ω source series |
| ADA_OR | 22.806 | F.Cu:0.566,B.Cu:22.241 | 0.150 | 2 / 1.150 | ADB_D9 / 0.133 | 33 Ω source series |
| ADA_DCO | 8.707 | F.Cu:8.707 | 0.150 | 0 / 0.000 | ADB_D7 / 0.168 | 33 Ω source series |
| ADB_D0 | 17.530 | F.Cu:5.215,B.Cu:12.315 | 0.150 | 4 / 1.521 | ADC_CSB / 0.133 | 33 Ω source series |
| ADB_D1 | 17.581 | F.Cu:7.231,B.Cu:10.350 | 0.150 | 4 / 1.254 | ADB_D2 / 0.150 | 33 Ω source series |
| ADB_D2 | 20.725 | F.Cu:6.457,B.Cu:14.268 | 0.150 | 4 / 1.297 | ADB_D1 / 0.150 | 33 Ω source series |
| ADB_D3 | 16.304 | F.Cu:11.338,B.Cu:4.966 | 0.150 | 2 / 1.284 | ADB_D1 / 0.239 | 33 Ω source series |
| ADB_D4 | 10.231 | F.Cu:4.470,B.Cu:5.761 | 0.150 | 2 / 1.131 | ADB_D0 / 0.239 | 33 Ω source series |
| ADB_D5 | 8.751 | F.Cu:4.399,B.Cu:4.353 | 0.150 | 4 / 1.131 | ADB_D12 / 0.150 | 33 Ω source series |
| ADB_D6 | 7.032 | F.Cu:4.782,B.Cu:2.250 | 0.150 | 4 / 1.040 | ADB_DCO / 0.239 | 33 Ω source series |
| ADB_D7 | 19.607 | F.Cu:11.533,B.Cu:8.074 | 0.150 | 4 / 1.154 | ADB_OR / 0.133 | 33 Ω source series |
| ADB_D8 | 11.470 | F.Cu:11.470 | 0.150 | 0 / 0.000 | ADB_D12 / 0.133 | 33 Ω source series |
| ADB_D9 | 17.372 | F.Cu:6.423,B.Cu:10.948 | 0.150 | 2 / 1.600 | ADA_OR / 0.133 | 33 Ω source series |
| ADB_D10 | 18.310 | F.Cu:14.121,B.Cu:4.189 | 0.150 | 2 / 1.074 | ADB_OR / 0.239 | 33 Ω source series |
| ADB_D11 | 13.218 | F.Cu:0.650,B.Cu:12.568 | 0.150 | 2 / 1.600 | ADB_OR / 0.239 | 33 Ω source series |
| ADB_D12 | 13.668 | F.Cu:6.051,B.Cu:7.616 | 0.150 | 2 / 1.188 | ADB_D8 / 0.133 | 33 Ω source series |
| ADB_D13 | 17.637 | F.Cu:0.250,B.Cu:17.387 | 0.150 | 2 / 0.800 | ADB_D7 / 0.239 | 33 Ω source series |
| ADB_OR | 20.868 | F.Cu:17.560,B.Cu:3.308 | 0.150 | 2 / 1.416 | ADB_D7 / 0.133 | 33 Ω source series |
| ADB_DCO | 13.057 | F.Cu:13.057 | 0.150 | 0 / 0.000 | ADB_D8 / 0.204 | 33 Ω source series |
| U21_D0 | 1.626 | F.Cu:1.626 | 0.150 | 0 / 0.000 | ADA_D3 / 0.350 | 33 Ω source series |
| U21_D1 | 1.626 | F.Cu:1.626 | 0.150 | 0 / 0.000 | ADA_D3 / 0.350 | 33 Ω source series |
| U21_D2 | 1.728 | F.Cu:1.728 | 0.150 | 0 / 0.000 | ADA_D3 / 0.350 | 33 Ω source series |
| U21_D3 | 1.450 | F.Cu:1.450 | 0.150 | 0 / 0.000 | U21_D2 / 0.350 | 33 Ω source series |
| U21_D4 | 1.769 | F.Cu:1.769 | 0.150 | 0 / 0.000 | U21_D3 / 0.350 | 33 Ω source series |
| U21_D5 | 1.728 | F.Cu:1.728 | 0.150 | 0 / 0.000 | U21_D6 / 0.350 | 33 Ω source series |
| U21_D6 | 3.447 | F.Cu:1.540,B.Cu:1.907 | 0.150 | 2 / 1.185 | U21_D7 / 0.300 | 33 Ω source series |
| U21_D7 | 6.749 | F.Cu:4.772,B.Cu:1.976 | 0.150 | 2 / 0.602 | U21_D6 / 0.300 | 33 Ω source series |
| U21_D8 | 1.894 | F.Cu:1.894 | 0.150 | 0 / 0.000 | U21_D7 / 0.350 | 33 Ω source series |
| U21_D9 | 1.852 | F.Cu:1.852 | 0.150 | 0 / 0.000 | U21_D10 / 0.350 | 33 Ω source series |
| U21_D10 | 2.819 | F.Cu:2.819 | 0.150 | 0 / 0.000 | U21_D11 / 0.150 | 33 Ω source series |
| U21_D11 | 1.300 | F.Cu:1.300 | 0.150 | 0 / 0.000 | U21_D10 / 0.150 | 33 Ω source series |
| U21_D12 | 2.778 | F.Cu:2.778 | 0.150 | 0 / 0.000 | U21_D13 / 0.300 | 33 Ω source series |
| U21_D13 | 1.676 | F.Cu:1.676 | 0.150 | 0 / 0.000 | U21_OR / 0.200 | 33 Ω source series |
| U21_OR | 1.935 | F.Cu:1.935 | 0.150 | 0 / 0.000 | not in neighbour set / n/a | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| U21_DCO | 1.852 | F.Cu:1.852 | 0.150 | 0 / 0.000 | TEST_CLK / 0.239 | 33 Ω source series |
| U22_D0 | 1.769 | F.Cu:1.769 | 0.150 | 0 / 0.000 | ADB_D0 / 0.400 | 33 Ω source series |
| U22_D1 | 1.728 | F.Cu:1.728 | 0.150 | 0 / 0.000 | U22_D2 / 0.400 | 33 Ω source series |
| U22_D2 | 1.440 | F.Cu:1.440 | 0.150 | 0 / 0.000 | U22_D3 / 0.303 | 33 Ω source series |
| U22_D3 | 1.769 | F.Cu:1.769 | 0.150 | 0 / 0.000 | U22_D4 / 0.231 | 33 Ω source series |
| U22_D4 | 2.018 | F.Cu:2.018 | 0.150 | 0 / 0.000 | U22_D3 / 0.231 | 33 Ω source series |
| U22_D5 | 1.556 | F.Cu:1.556 | 0.150 | 0 / 0.000 | U22_D6 / 0.498 | 33 Ω source series |
| U22_D6 | 3.649 | F.Cu:0.537,B.Cu:3.111 | 0.150 | 2 / 0.700 | U22_D7 / 0.350 | 33 Ω source series |
| U22_D7 | 1.914 | F.Cu:1.914 | 0.150 | 0 / 0.000 | U22_D8 / 0.350 | 33 Ω source series |
| U22_D8 | 1.666 | F.Cu:1.666 | 0.150 | 0 / 0.000 | U22_D7 / 0.350 | 33 Ω source series |
| U22_D9 | 1.314 | F.Cu:1.314 | 0.150 | 0 / 0.000 | U22_D10 / 0.433 | 33 Ω source series |
| U22_D10 | 1.424 | F.Cu:1.424 | 0.150 | 0 / 0.000 | U22_D11 / 0.200 | 33 Ω source series |
| U22_D11 | 4.006 | F.Cu:4.006 | 0.150 | 0 / 0.000 | U22_D12 / 0.150 | 33 Ω source series |
| U22_D12 | 1.423 | F.Cu:1.423 | 0.150 | 0 / 0.000 | U22_D11 / 0.150 | 33 Ω source series |
| U22_D13 | 1.764 | F.Cu:1.764 | 0.150 | 0 / 0.000 | U22_OR / 0.200 | 33 Ω source series |
| U22_OR | 2.076 | F.Cu:2.076 | 0.150 | 0 / 0.000 | not in neighbour set / n/a | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| U22_DCO | 1.250 | F.Cu:1.250 | 0.150 | 0 / 0.000 | ADB_D0 / 0.150 | 33 Ω source series |
| ETH_TXC | 2.869 | F.Cu:2.869 | 0.150 | 0 / 0.000 | SYNC1 / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_TXCTL | 2.952 | F.Cu:2.952 | 0.150 | 0 / 0.000 | ETH_TXD0 / 0.200 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXC | 22.677 | B.Cu:22.677 | 0.150 | 2 / 1.167 | ETH_INT / 0.239 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXCTL | 22.015 | B.Cu:22.015 | 0.150 | 2 / 1.750 | HEAD_EN / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_TXD0 | 5.163 | F.Cu:5.163 | 0.150 | 0 / 0.000 | ETH_TXCTL / 0.200 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_TXD1 | 5.266 | F.Cu:5.266 | 0.150 | 0 / 0.000 | ETH_TXD0 / 0.204 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_TXD2 | 3.242 | F.Cu:3.242 | 0.150 | 0 / 0.000 | ETH_TXD1 / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_TXD3 | 4.799 | F.Cu:4.799 | 0.150 | 0 / 0.000 | SYNC3 / 0.150 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXD0 | 22.747 | F.Cu:15.424,B.Cu:7.323 | 0.150 | 2 / 1.450 | ETH_RXD1 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXD1 | 19.371 | F.Cu:13.075,B.Cu:6.296 | 0.150 | 2 / 1.471 | ETH_RXD0 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXD2 | 19.525 | F.Cu:13.146,B.Cu:6.378 | 0.150 | 2 / 1.131 | ETH_RXD1 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| ETH_RXD3 | 22.635 | F.Cu:15.022,B.Cu:7.613 | 0.150 | 2 / 0.806 | ETH_RXD2 / 0.204 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXC | 22.997 | F.Cu:0.813,B.Cu:22.184 | 0.150 | 2 / 0.803 | PHY_TXCTL / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXCTL | 23.670 | F.Cu:1.313,B.Cu:22.357 | 0.150 | 2 / 1.097 | ETH_RXD0 / 0.239 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXC | 1.311 | F.Cu:1.311 | 0.150 | 0 / 0.000 | PHY_RXCTL / 0.200 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXCTL | 1.021 | F.Cu:1.021 | 0.150 | 0 / 0.000 | PHY_RXC / 0.200 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXD0 | 24.075 | F.Cu:0.813,B.Cu:23.262 | 0.150 | 2 / 1.584 | PHY_TXD1 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXD1 | 24.288 | F.Cu:1.313,B.Cu:22.975 | 0.150 | 2 / 1.800 | PHY_TXD2 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXD2 | 25.040 | F.Cu:0.813,B.Cu:24.227 | 0.150 | 2 / 1.569 | PHY_TXD3 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_TXD3 | 25.254 | F.Cu:1.313,B.Cu:23.941 | 0.150 | 2 / 1.301 | PHY_TXD2 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXD0 | 2.969 | F.Cu:2.969 | 0.150 | 0 / 0.000 | PHY_RXD1 / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXD1 | 3.628 | F.Cu:3.628 | 0.150 | 0 / 0.000 | PHY_RXD0 / 0.250 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXD2 | 3.861 | F.Cu:3.861 | 0.150 | 0 / 0.000 | PHY_RXD3 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| PHY_RXD3 | 2.731 | F.Cu:2.731 | 0.150 | 0 / 0.000 | PHY_RXD2 / 0.133 | 22 Ω series; RGMII 2 ns delays both enabled |
| MDI0P | 11.725 | F.Cu:11.725 | 0.120 | 0 / 0.000 | MDI0N / 0.163 | HR911130A magnetics; no extra R |
| MDI0N | 9.409 | F.Cu:9.409 | 0.120 | 0 / 0.000 | MDI0P / 0.163 | HR911130A magnetics; no extra R |
| MDI1P | 11.505 | F.Cu:1.036,B.Cu:10.468 | 0.120 | 1 / 0.532 | MDI1N / 0.200 | HR911130A magnetics; no extra R |
| MDI1N | 10.256 | F.Cu:1.023,B.Cu:9.233 | 0.120 | 1 / 1.031 | MDI1P / 0.200 | HR911130A magnetics; no extra R |
| MDI2P | 9.069 | F.Cu:9.069 | 0.120 | 0 / 0.000 | MDI2N / 0.163 | HR911130A magnetics; no extra R |
| MDI2N | 11.970 | F.Cu:11.970 | 0.120 | 0 / 0.000 | MDI2P / 0.163 | HR911130A magnetics; no extra R |
| MDI3P | 12.690 | F.Cu:12.690 | 0.120 | 0 / 0.000 | MDI3N / 0.163 | HR911130A magnetics; no extra R |
| MDI3N | 10.511 | F.Cu:10.511 | 0.120 | 0 / 0.000 | MDI3P / 0.163 | HR911130A magnetics; no extra R |
| USB_JP | 4.487 | F.Cu:4.487 | 0.140 | 0 / 0.000 | USB_JM / 0.360 | USBLC6-2SC6; USB high-speed 90 Ω pair geometry |
| USB_JM | 3.690 | F.Cu:2.690,B.Cu:1.000 | 0.140 | 2 / 0.750 | CC1 / 0.322 | USBLC6-2SC6; USB high-speed 90 Ω pair geometry |
| USB_DP | 17.061 | F.Cu:17.061 | 0.140 | 0 / 0.000 | USB_DM / 0.150 | USBLC6-2SC6; USB high-speed 90 Ω pair geometry |
| USB_DM | 19.781 | F.Cu:19.781 | 0.140 | 0 / 0.000 | USB_DP / 0.150 | USBLC6-2SC6; USB high-speed 90 Ω pair geometry |
| I1P | 56.267 | B.Cu:56.267 | 0.150 | 1 / 0.700 | I1N / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1N | 49.378 | B.Cu:49.378 | 0.150 | 1 / 0.700 | I1P / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_XP | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | I1_ON / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_XN | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | I1_OP / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_OP | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | Q1_ON / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_ON | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | I1_XP / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_RP | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V1 / 98.775 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_RN | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V1 / 98.775 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_AP | 5.386 | F.Cu:5.386 | 0.150 | 0 / 0.000 | I1_AN / 0.161 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I1_AN | 10.395 | F.Cu:10.395 | 0.150 | 0 / 0.000 | I1_AP / 0.161 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1P | 48.847 | B.Cu:48.847 | 0.150 | 1 / 0.700 | Q1N / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1N | 41.958 | B.Cu:41.958 | 0.150 | 1 / 0.700 | Q1P / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_XP | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | Q1_ON / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_XN | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | Q1_OP / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_OP | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | I2_ON / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_ON | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | I1_OP / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_RP | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V1 / 98.775 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_RN | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V1 / 98.775 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_AP | 7.142 | F.Cu:7.142 | 0.150 | 0 / 0.000 | Q1_AN / 0.168 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q1_AN | 5.974 | F.Cu:5.974 | 0.150 | 0 / 0.000 | Q1_AP / 0.168 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2P | 41.427 | B.Cu:41.427 | 0.150 | 1 / 0.700 | I2N / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2N | 34.538 | B.Cu:34.538 | 0.150 | 1 / 0.700 | I2P / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_XP | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | I2_ON / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_XN | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | DRV_EN / 0.360 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_OP | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | Q2_ON / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_ON | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | Q1_OP / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_RP | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V8A / 0.774 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_RN | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V1 / 98.775 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_AP | 5.738 | F.Cu:5.738 | 0.150 | 0 / 0.000 | I2_AN / 0.161 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| I2_AN | 11.073 | F.Cu:11.073 | 0.150 | 0 / 0.000 | I2_AP / 0.161 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2P | 34.007 | B.Cu:34.007 | 0.150 | 1 / 0.700 | Q2N / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2N | 27.118 | B.Cu:27.118 | 0.150 | 1 / 0.700 | Q2P / 0.150 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_XP | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | DRV_EN / 0.360 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_XN | 4.926 | F.Cu:4.926 | 0.150 | 0 / 0.000 | Q2_OP / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_OP | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | Q2_XN / 0.375 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_ON | 7.726 | F.Cu:7.726 | 0.150 | 0 / 0.000 | I2_OP / 0.140 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_RP | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V8A / 0.538 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_RN | 1.227 | F.Cu:1.227 | 0.150 | 0 / 0.000 | 1V8A / 0.588 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_AP | 6.976 | F.Cu:6.976 | 0.150 | 0 / 0.000 | Q2_AN / 0.204 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |
| Q2_AN | 6.036 | F.Cu:6.036 | 0.150 | 0 / 0.000 | Q2_AP / 0.204 | Analog RC/LC network; no 50 Ω termination (high-Z contract) |

### Differential-pair mismatch and channel equality

CLK: P=9.090 N=7.818 mismatch=+1.271 mm
CKA: P=32.043 N=32.876 mismatch=-0.833 mm
CKB: P=9.024 N=7.127 mismatch=+1.897 mm
CLK50: P=26.421 N=27.887 mismatch=-1.466 mm
MDI0: P=11.725 N=9.409 mismatch=+2.316 mm
MDI1: P=11.505 N=10.256 mismatch=+1.248 mm
MDI2: P=9.069 N=11.970 mismatch=-2.900 mm
MDI3: P=12.690 N=10.511 mismatch=+2.180 mm
USB: P=21.548 N=23.471 mismatch=-1.923 mm
I1 input: P=56.267 N=49.378 mismatch=+6.889 mm
I1 output: P=14.339 N=19.349 mismatch=-5.010 mm
Q1 input: P=48.847 N=41.958 mismatch=+6.889 mm
Q1 output: P=16.095 N=14.928 mismatch=+1.168 mm
I2 input: P=41.427 N=34.538 mismatch=+6.889 mm
I2 output: P=14.691 N=20.027 mismatch=-5.336 mm
Q2 input: P=34.007 N=27.118 mismatch=+6.889 mm
Q2 output: P=15.930 N=14.990 mismatch=+0.940 mm


Using 6 ps/mm only as an FR-4 estimate, the systematic 6.889 mm analog input-leg mismatch is 41.3 ps = 0.054° at 3.6 MHz; the largest 5.336 mm output mismatch is 32.0 ps = 0.041°. These do not explain a material I/Q error. All four channels use identical nominal R/L/C networks. Longest-to-shortest complete input-route difference is 22.260 mm (I1 versus Q2), about 134 ps or 0.173° at 3.6 MHz, below the 1° budget before component tolerances.

### Timing

- **ADC, both edges.** In interleaved mode each bus carries A and B on opposite DCO edges. At 50 MHz the half-period is 10 ns. AD9251 Rev C Table 2 (p. 7) gives 3 ns tPD/tDCO and 0.1 ns typical DCO/data skew; Figure 3 shows interleaved timing. `work/timing_calcs.py` gives DCO/data routing skew below 0.15 ns at 6 ps/mm. ECP5 GDDRX1 aligned input timing in `lfe5u_C1521614.txt` (Generic DDR input table) is −0.55 ns + ½UI setup and 0.55 ns + ½UI hold, so the board-level window is approximately 9.45 ns setup and 10.55 ns hold before implementation losses. Both edges have the same nominal budget. The 0.1 ns ADC skew is typical, not a guaranteed maximum, and no gateware/timing report was supplied; this is not a proven production timing closure.
- **RGMII.** R4023/R4024 pull RXD0/RXD1 high, enabling the PHY internal 2 ns RX and TX delays (RTL8211F Tables 10–11). Table 60 gives 1.0 ns minimum receiver setup/hold with integrated delay. The ECP5 centered GDDRX1 requirement is 0.52 ns each, leaving 0.48 ns before routing and implementation losses. Measured routing skew is at most +25.1 ps TX and +10.4/−6.0 ps RX. FPGA output timing still requires an ODDR implementation and timing constraints; those files are absent.
- **Clock/MDI/USB pairs.** Pair mismatches are 0.833–1.897 mm clock, at most 2.900 mm MDI and 1.923 mm USB; at 6 ps/mm these are 5.0–11.4 ps, 17.4 ps and 11.5 ps respectively. They are small for 50 MHz clock, gigabit MDI and USB 480 Mb/s. Impedances 99.8/89.1 Ω are the author's field-solve outputs in `dstack.py`, not independently re-solved here.

## 8. T5 — Manufacturability and bring-up

| Check | Measured result / implication |
|---|---|
| Outline and screw pattern | F-04: 100 × 66 mm, not 100 × 58. Four NPTH M3 holes are 3.2 mm diameter; x offsets 3.5 mm, south y offsets 3.5 mm, north y offsets 11.5 mm. Hole spacing is 93 × 51 mm. |
| Vias and rings | 916 vias 0.45/0.25 mm (0.100 mm annulus) and 430 vias 0.35/0.20 mm (0.075 mm annulus), all through F.Cu–B.Cu. The minimum 0.075 mm meets the stated 0.070 mm rule by only 0.005 mm. |
| Connector holes | J2 1.0 mm drills in 1.7 mm pads = 0.35 mm annulus. J1 2.95 mm drills in 4.1 mm pads = 0.575 mm. J3 signal holes 0.9/1.4 mm = 0.25 mm. |
| Via in pad | `work/manufacturing.py` finds 851 via/SMD-pad bounding-box intersections on 668 pads, 714 unique via coordinates. `dstack.py` explicitly assumes every via is filled and capped. The fabrication order must include conductive/nonconductive fill and plating/capping suitable for assembly; ordinary open through-vias would wick solder, especially under the BGA/QFNs. |
| Gaps/mask | Supplied DRC has zero violations and zero unconnected items. The minimum measured foreign fast-track gap is 0.133 mm. The rules set solder-mask minimum width and mask-to-copper checks to zero, so mask slivers are **not** certified by that DRC. |
| Thermal reliefs | High-current J1/J2/power zones use solid connections (`zone_connect 2` / `connect_pads yes`), not one-spoke thermal reliefs. U1 has 15 EP vias; U21/U22/U40 have 17/22/14. |
| Edge/courtyards | XT60, USB-C and RJ45 intentionally overhang their edges. J3/H3 courtyard overlap is explicitly waived in the DRU; the asserted screw-head clearance could not be independently proved without the pod/3D model. |
| Polarity | Lower/upper silkscreens show battery +/−, diode marks, pin-1 squares and FPGA pin-1 corner. J2 upper-face pin labels match the mirrored lower-face viewing convention. LEDs D11–D15 have cathode pad 1 to GND. |
| Probe access | TP1–TP9 expose V6, V6H, 3V3, 1V1, 1V8A, 1V8D, 2V5, 1V0 and GND. J7 exposes 3V3 JTAG and USB_RST; J8 exposes eight spare FPGA I/O. ADC/RGMII signals can be probed at their series resistors, not dedicated coax points. |
| First power-on | With a current-limited supply above the corrected UVLO threshold, D15 PWR should light with 3V3. Expect about 6.12 V at TP1 and 3.302/1.103/2.5/1.8 V elsewhere. PHY reset releases after its RC delay; FPGA should enter MSPI ×2 configuration. Head V6H and drivers remain off until FPGA drives enables. |
| What cannot be rescued | A mirrored BGA/QFN or wrong head pinout would require a new PCB; none was found. Removing the extra outline tab requires moving J5/J6/J8 and their routing. An incorrect FPGA image can command the head after configuration; safety depends on gateware, not a hardware PA interlock. |
| Unspecified purchasing data | Inductor saturation/current, crystal load capacitance/ESR, unmarked ceramic voltage ratings and exact resistor tolerances are not in the netlist. These must be added to the BOM before ordering. |

## 9. Answers to the brief's questions

### 1. Three likeliest reasons the first board is dead or useless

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

The 714 via-in-pad locations demand filled/capped manufacture. USB needs main power. The 66 mm outline conflicts with the document. Finally, procurement still needs exact inductor, crystal and capacitor ratings. Conversely, the rail test points, JTAG header, local clock input, power monitor and head-current protection are useful bring-up features.

## 10. Checked and found right

- **Connectivity/footprint pads:** all 1,570 netlist nodes have same-number PCB pads; every connected pad net matches. The 179 parity messages are expected no-connect net-name differences and four mechanical extras, not copper errors. Supplied DRC: zero violations and zero unconnected items.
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
- **Manufacturing geometry:** minimum via annulus 0.075 mm and minimum measured fast-track foreign gap 0.133 mm meet the stated rules. High-current zones are solid-connected.

## 11. Not checked / what would settle it

- **No FPGA/gateware source, constraints, bitstream or timing report.** Actual ADC interleaving, data capture at both edges, RGMII TX closure, 24 MB/s throughput, head LOCK gating and recovery remain to be proved by build and test.
- **No physical measurements.** Power-up/down overshoot, in-band spectra, jitter, SNR, channel matching, thermal rise, conducted/radiated EMI and overload behaviour need a populated board and the real head.
- **SYNC6 first-pulse margin.** The model's 3.57 V maximum is only 30 mV below U1's 3.6 V rating and assumes 2–6 pF pin capacitance. Measure with the final FPGA drive, temperature and supply corners; change the network if any corner exceeds ratings.
- **Mechanical fit.** The pod, screw-head model, head 3D model and thermal plate were not supplied. J3/H3's waived courtyard and the extra 8 mm need a real assembly check.
- **BOM ratings.** Exact inductor saturation/current and DCR, crystal load/ESR, ceramic DC-bias/voltage, resistor tolerance and R706 pulse/fusible rating are absent. The front-end model explicitly assumes the amplifier's second pole/output resistance and several parasitics.
- **Impedance and mask.** The quoted 99.8/89.1 Ω values come from the author's field solve and were not independently re-solved. Mask-sliver checks are disabled by zero-width rules; run the fabricator's mask/DFM check on Gerbers.
- **USB unpowered pin stress and GNSS receiver load.** Host data/reset behaviour with U50 off, and the external GNSS module's current and logic levels, need the actual devices.
- **U40 regulator noise.** Its switching spectrum and final in-band contribution need a spectrum analyser at V6H, AVDD and the ADC inputs.
- **Assembly process.** The 714 filled/capped via locations need the selected fab's via-in-pad process and an assembly drawing; no Gerber, paste, BOM or CPL outputs were supplied for a production-output review.

## Assumptions and reproducibility

- No physical board or measurements exist; all conclusions are from the supplied files.
- Review copy is read-only. Generated scripts and measurements are kept in `work/`; no network is used.
- Coordinates are in the PCB file's millimetre coordinate system; the supplied lower-face viewing convention is respected.
