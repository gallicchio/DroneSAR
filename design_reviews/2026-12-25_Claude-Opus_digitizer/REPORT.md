# Review of DroneSAR-D rev A (digitizer), by Claude

All numbers were taken from `board/DroneSAR-D.kicad_pcb`, `board/netlist.net` and the data sheets in `datasheets/` by the scripts in `work/`. "Lower face" is F.Cu, as the
board file has it. Coordinates are the board file's, in mm. Currents marked (est.) are my estimates, not measurements.

## 1. Verdict

**Order after the listed changes.** I found no blocker: every pin agrees with its sheet, the netlist and the board agree, the FPGA can always be reloaded.
One change is needed before the files go out: finding 1, the FPGA's 1.1 V plane hangs on a strip 0.13 mm wide, which no rule in the check would see.
Findings 2 to 4 are cheap to mend in the same pass and I would take them along. Finding 5 is a line of the order, not of the board: 674 vias lie wholly in pads
and the board file itself says they are neither filled nor capped. The rest can go to a rev B or the bring-up notes.

## 2. Findings

| no | severity | confidence | place | title |
|---|---|---|---|---|
| 1 | major | verified | In2.Cu, 1V1 zone, (203.6 to 203.7, 121.9 to 122.5) | The whole core supply of the FPGA passes a neck of 0.13 mm of half-ounce copper, the only connection |
| 2 | minor | verified | FB1 pad 1 (200.22, 114.9); In2.Cu V6 at (192.1, 117.7) | The head's 2 A pass one 0.25 mm via, and the V6 plane narrows to 0.5 to 0.7 mm |
| 3 | minor | verified (arithmetic), likely (consequence) | U7 pin 2, R702, R703 | After one overvoltage trip the head's switch does not close again at the normal 6.12 V |
| 4 | minor | verified | FPGA configuration pins, U11 | Pull-ups that Lattice asks for on MCLK, MOSI and MISO are missing |
| 5 | minor, major if the order omits it | verified (file), the order's text not seen | whole board; `(capping no) (filling no)` in the board's setup | Vias in pads: the design needs them filled and capped, the board file says they are not |
| 6 | minor | verified | J2 pin 40, R706 | The battery pin to the head has no switch and no fuse of its own; its 100 ohm burns on a short |
| 7 | minor | verified (geometry) | H2 (246.5, 103.5), B.Cu | I1P runs 3.33 mm from the hole's centre: a 7 mm washer would lie on it |
| 8 | note | verified | R111, R112; silkscreen "10.5-26 V" | The board does not start under about 10.7 V |
| 9 | note | verified | U8 pin 8, R802 | The bus-voltage input shares the shunt's filter resistor: about 30 mA of offset |
| 10 | note | verified | U8, D1 | The current monitor's inputs bear 40 V, the suppressor clamps at 42.1 V at full pulse current |
| 11 | note | verified | D6, J5 pin 1 | The GNSS connector gives about 3.0 V, not 3.3 and not 5 V |
| 12 | note | verified | B.Cu | Parts on both faces: 27 capacitors and J2 above, all else below |
| 13 | note | verified | C3102, C3202, C3302, C3402 | The VOCM capacitors stand 5 to 6 mm from the drivers' pins |
| 14 | note | likely | U40 straps, the FPGA's rule 8 | Both 2 ns delays are strapped on in the PHY; the rule for the gateware asks for a delay on the receiving side as well |
| 15 | note | verified | J7 | The programming header is not on the hot-socket side of the FPGA either, and the silkscreen warns only at J8 |

## 3. Findings in full

**1. The 1.1 V plane's neck.** *Evidence:* the 1V1 zone on In2.Cu is drawn as two rectangles that meet only along x = 203.6 between y = 121.9 and 122.5, and the antipad
of the INITN via at (204.05, 122.25) cuts into that edge. Eroding the filled copper shows it holds at 0.13 mm and parts at 0.14 mm (`work/neck2.py`, `work/img/neck.png`).
It is the only way: with that piece of copper taken out, U3, L3, C304 to C306 and TP4 are one island and the FPGA's six core balls with C1001 to C1009 and the feedback
tap R305 are another (`work/cut.py`; F.Cu, In3 and B.Cu carry nothing across). KiCad's check cannot see it, because the board's rule for the least connection
width is 0 (`board/dstack.py`, `min_connection: 0.0`). *Consequence:* at 0.6 A (est.) the neck carries over 5 A per mm of width in 15 um copper, at 1.0 A (the author's most) 11 (`work/ir3.py`). It is short, so the
drop to the balls is only 13 to 20 mV and it would probably work on the bench; but 0.13 mm is close to the least width a house etches on an inner layer, an
over-etched panel can leave less or nothing, and the feedback R305 sits behind the neck: if it opens, the loop loses its feedback and U3 goes to full duty with its output capacitors at up to 6.1 V. The FPGA
is then without core supply, but one bad contact there puts more than 1.1 V on it. *Mending:* let the first rectangle overlap the second (carry it to x = 205 and y = 123.5), or move the INITN via 1 mm; then set the least connection width in the rules to 0.3 mm
and refill. On a board already made: a wire from C304 pad 1 to C1001 pad 1, both on the lower face.

**2. The head's 2 A.** *Evidence:* FB1 pad 1 has no V6 copper on its own layer (0.0 mm of pour crosses its edge, `work/spoke.py`) and one via of 0.45/0.25 mm. All of the head's current, 2 A as the interface allows
and up to 2.5 A at the switch's limit, passes that one barrel. In front of it the V6 plane on In2 is 0.5 to 0.7 mm wide at (192.1, 117.7) with 2.95 A (0.95 A of it for U2). *Consequence:* no failure in cool
air: the via's 0.8 mohm makes 3 mW and the computed drop from L1 to FB1 is 25 mV; but by the usual rule (IPC-2221, 20 degrees) this barrel is good for about 1 to 1.8 A, and it is a single point whose loss switches the head off. *Mending:* four
more vias in and beside the pad, or join the pour under C202 (it ends 4 mm away) to the pad; widen the plane at (192.1, 117.7) to 2 mm.

**3. The switch that does not come back.** *Evidence:* R702 45.3 k and R703 10 k put 1.107 V on U7's OVLO pin at V6 = 6.12 V. The rising threshold is 1.183/1.20/1.223 V, the falling one 1.076/1.09/1.116 V (tps259470_C3662799, electrical
characteristics, OVLO). So the switch opens at 6.64 V typically and closes again only under 6.03 V typically (5.95 to 6.17): below V6's own set point. *Consequence:* on a typical part an excursion over 6.64 V leaves the head without power, with no flag.
The author's rule 7 for the FPGA (take HEAD_EN low and lift it again) should bring it back, because a shut-down part starts from the rising threshold; the sheet does not say that the comparator forgets, so it is likely and not proven. No excursion is expected: L1's stored
energy raises V6 by about 75 mV when the head lets go. *Mending:* the window is narrow, because the head stands 7.0 V: R702 = 46.4 k opens at 6.77 V (6.97 V at the threshold's upper limit) and closes at 6.15 V typically. Or leave it, let the gateware watch V6H through U61 and apply rule 7, and try it once
on the bench by lifting V6 with a supply.

**4. Pull-ups at the configuration port.** *Evidence:* fpga-tn-02039, notes under the pin table: MCLK should have 1 k up, MOSI and MISO 10 k up in master SPI mode; fpga-tn-02038 Table 6.2 repeats them. The netlist has pull-ups on CS, IO2, IO3, PROGRAMN, INITN and DONE and none
on FL_CLK, FL_D0, FL_D1. *Consequence:* probably none (the clock is driven once configuration starts; before, it floats at the flash with its CS high). *Mending:* three 0402 resistors.

**5. Vias in pads.** *Evidence:* of 1346 vias 674 lie wholly inside a soldered pad and 85 partly (`work/dfm.py`), among them those under U10's balls and all 0.35/0.2 vias in the 0402 pads. `board/dstack.py` says they are "all filled and capped"; the setup block of the
board file says `(capping no)` and `(filling no)`, and I was not given the order's text. *Consequence if they come open:* solder runs down the holes; open balls and starved joints under the FPGA, which nobody can mend. *Mending:* resin-filled and capped vias (IPC-4761 type VII) named in the order, the fabrication notes and the board file alike.

**6. J2 pin 40.** *Evidence:* VBAT to R706 (100 ohm, 0603) to J2.40; no switch. Its neighbours on the header are pins 38 and 39, both V6H. *Consequence:* the pin is live whenever the battery is, also when the head's 6 V is off; a short to ground at 26 V puts 0.26 A and 6.8 W into R706, which burns
open or sets the board smoking; F1 (5 A) does not notice. A short to V6H lifts V6H through 100 ohm: the head's own load holds it down when it runs, not when it sleeps. The interface asks 10.5 V at the pin at the lowest battery; with the 100 ohm it is less by 0.1 V per mA. *Mending:* a small PTC of 50 mA, 30 V in series with it, or accept and write "one short, one resistor" in the bring-up.

**7. The washer at H2.** *Evidence:* the I1P track on B.Cu passes with its edge 3.33 mm from the centre of H2; at H4 a capacitor pad (C3111) is 3.66 mm and a track 3.64 mm from the centre on F.Cu. A hexagonal M3 standoff of 5.5 mm across the flats reaches 3.18 mm, an M3 washer 3.5 mm. *Consequence:* a washer or a 6 mm standoff on the
upper face at H2 rests on a signal line under solder mask, and can short receiver 1. *Mending:* a keep-out of 4 mm around the holes, or "no washers on the upper face, 5.5 mm standoffs only" on the silkscreen.

**8. Starting voltage.** R111 301 k and R112 36.5 k with the sheet's 1.2 V threshold and its currents give a start at 10.7 V and a stop at 9.7 V. The silkscreen and the interface say 10.5 V. A 4S battery is at 12 V when it is empty, so this matters only to somebody with a bench supply at 10.5 V. *Mending:* write 11 V.

**9. Offset of the current monitor.** U8's VBUS pin (830 kohm to ground, ina226 electrical characteristics) hangs behind R802 (10 ohm) with IN-. At 25 V 30 uA flow through it: 0.3 mV, or 30 mA in 10 mohm. *Mending:* VBUS straight to VBAT, or subtract it in software.

**10. The monitor and the suppressor.** IN+ and IN- bear 40 V at most (ina226 absolute maximum), the SMDJ26A clamps at 42.1 V at its rated pulse current. At the currents of hot plugging a 6S pack with C101's 100 uF in place it stays far below. For a rev B: a 24 V suppressor cannot stand 25.2 V, so accept it.

**11. GNSS supply.** D6 (B5819W) takes 0.2 to 0.35 V from 3.3 V. The silkscreen says "3V OUT", which is honest. The intended ZED-F9P module takes it if it is fed at its 3.3 V pin and not through a regulator of its own; its sheet is not in the set. *Mending:* say so beside the cable's drawing.

**12. Both faces.** `dstack.py`'s remark "all parts are on one face" no longer holds: 27 capacitors under U10, U21, U22 and U40, and J2, are on B.Cu. The assembly must be ordered two-sided, and J2 soldered after or by hand.

**13. VOCM capacitors.** One 0.1 uF for each driver, 5 to 6 mm of track from pin 2 (netlist U31.2 to U34.2; positions (243.1, 149.9) and so on). The bias is common to both legs, so its noise is common-mode and the converter does not see it; stability is not touched. No change.

**14. Who delays the Ethernet clock.** The straps set TXDLY = 1 and RXDLY = 1 (rtl8211f sheet, hardware configuration), so the PHY shifts both clocks by 2 ns. Rule 8 in DIGITIZER.md asks for "a delay on the receiving side". If that is 2 ns more on the clock, the eye is gone; if it is a delay of the data
that makes up for the FPGA's own clock tree, it is right. *Mending:* write the straps beside the rule. No change of the board.

**15. The programming header.** TCK, TMS, TDI are not hot-socket capable balls and an external programmer drives them at 3.3 V directly. The rules say so (rule 10); the board says it only at the spare lines. *Mending:* "only with this board on" beside J7.

## 4. Tables

### T1. Every pin against its sheet

"Agrees" means: the pin's number, its name on the sheet, its net, and the pad on the board that carries that number, with the numbering's sense seen from the lower face (`work/chir.py`: no footprint is mirrored).

| part | what | sheet | pins as wired (number name = net) | verdict |
|---|---|---|---|---|
| U1 | TPS54560 | tps54560_C31966, pin functions (sect. 6) | 1 BOOT = U1_BOOT; 2 VIN = VBAT; 3 EN = U1_EN; 4 RT/CLK = U1_RT; 5 FB = U1_FB; 6 COMP = U1_COMP; 7 GND = GND; 8 SW = U1_SW; 9 EP = GND | agrees |
| U2 | TPS62913 | tps62913_C5189914, sect. 5, land pattern checked against the top view | 1 EN/SYNC = U2_EN; 2 SW = U2_SW; 3 VO = 3V3; 4 PGND = GND; 5 PG = nc; 6 VIN = V6; 7 PSNS = GND; 8 NR/SS = U2_SS; 9 FB = U2_FB; 10 S-CONF = U2_CONF | agrees |
| U3 | TPS62913 | as U2 | 1 EN/SYNC = U3_EN; 2 SW = U3_SW; 3 VO = 1V1; 4 PGND = GND; 5 PG = nc; 6 VIN = V6; 7 PSNS = GND; 8 NR/SS = U3_SS; 9 FB = U3_FB; 10 S-CONF = U3_CONF | agrees |
| U4 | TPS7A2018 | tps7a2018_C963430, sect. 5 (SOT-23-5) | 1 IN = 3V3; 2 GND = GND; 3 EN = 3V3; 4 NC = nc; 5 OUT = 1V8A | agrees |
| U5 | TPS7A2018 | as U4 | 1 IN = 3V3; 2 GND = GND; 3 EN = 3V3; 4 NC = nc; 5 OUT = 1V8D | agrees |
| U6 | LP5907-2.5 | lp5907_C182423, sect. 5 (SOT-23-5) | 1 IN = 3V3; 2 GND = GND; 3 EN = 3V3; 4 NC = nc; 5 OUT = 2V5 | agrees |
| U7 | TPS259470A | tps2594x sheet in datasheets/, sect. 6 and land pattern p. 70 | 1 EN/UVLO = HEAD_EN; 2 OVLO = U7_OVLO; 3 AUXOFF = nc; 4 FLT = HEAD_FLT; 5 IN = V6_S; 6 OUT = V6H; 7 DVDT = U7_DVDT; 8 GND = GND; 9 ILM = U7_ILM; 10 ITIMER = U7_ITIMER | agrees |
| U8 | INA226 | ina226, sect. 5 | 1 A1 = GND; 2 A0 = GND; 3 ALERT = nc; 4 SDA = MON_SDA; 5 SCL = MON_SCL; 6 VS = 3V3; 7 GND = GND; 8 VBUS = U8_N; 9 IN- = U8_N; 10 IN+ = U8_P | agrees |
| U10 | LFE5U-25F | FPGA-SC-02033 pinout file, caBGA256 column | 256 balls: see the text under this table | agrees |
| U11 | W25Q128JVS | w25q128jvsiq_C97521, sect. 3 (SOIC-8) | 1 CS = FL_CS; 2 IO1 = FL_D1; 3 IO2 = FL_D2; 4 GND = GND; 5 IO0 = FL_D0; 6 CLK = FL_CLK_R; 7 IO3 = FL_D3; 8 VCC = 3V3 | agrees |
| U20 | CDCLVD1204 | cdclvd1204_C485561, pin functions | 1 GND = GND; 2 IN_SEL = U20_SEL; 3 INP1 = TEST_CLK_D; 4 INN1 = U20_VREF; 5 VCC = 2V5_CLK; 6 INP0 = CLKP; 7 INN0 = CLKN; 8 VAC_REF = U20_VREF; 9 OUTP0 = CKA_P; 10 OUTN0 = CKA_N; 11 OUTP1 = CKB_P; 12 OUTN1 = CKB_N; 13 OUTP2 = CLK50P; 14 OUTN2 = CLK50N; 15 OUTP3 = nc; 16 OUTN3 = nc; 17 EP = GND | agrees |
| U21 | AD9251-80 | ad9251, Table 8 | 1 CLK+ = CKA_PC; 2 CLK- = CKA_NC; 3 SYNC = GND; 4 NC = nc; 5 NC = nc; 6 D0B = nc; 7 D1B = nc; 8 D2B = nc; 9 D3B = nc; 10 DRVDD = 1V8D; 11 D4B = nc; 12 D5B = nc; 13 D6B = nc; 14 D7B = nc; 15 D8B = nc; 16 D9B = nc; 17 D10B = nc; 18 D11B = nc; 19 DRVDD = 1V8D; 20 D12B = nc; 21 D13B = nc; 22 ORB = nc; 23 DCOB = nc; 24 DCOA = U21_DCO; 25 NC = nc; 26 NC = nc; 27 D0A = U21_D0; 28 DRVDD = 1V8D; 29 D1A = U21_D1; 30 D2A = U21_D2; 31 D3A = U21_D3; 32 D4A = U21_D4; 33 D5A = U21_D5; 34 D6A = U21_D6; 35 D7A = U21_D7; 36 D8A = U21_D8; 37 DRVDD = 1V8D; 38 D9A = U21_D9; 39 D10A = U21_D10; 40 D11A = U21_D11; 41 D12A = U21_D12; 42 D13A = U21_D13; 43 ORA = U21_OR; 44 SDIO/DCS = ADC_SDIO; 45 SCLK/DFS = ADC_SCLK; 46 CSB = ADC_CSA; 47 OEB = GND; 48 PDWN = GND; 49 AVDD = 1V8A_A; 50 AVDD = 1V8A_A; 51 VIN+A = I1_AP; 52 VIN-A = I1_AN; 53 AVDD = 1V8A_A; 54 AVDD = 1V8A_A; 55 VREF = U21_VREF; 56 SENSE = GND; 57 VCM = U21_VCM; 58 RBIAS = U21_RBIAS; 59 AVDD = 1V8A_A; 60 AVDD = 1V8A_A; 61 VIN-B = Q1_AN; 62 VIN+B = Q1_AP; 63 AVDD = 1V8A_A; 64 AVDD = 1V8A_A; 65 GND = GND | agrees |
| U22 | AD9251-80 | ad9251, Table 8 | 1 CLK+ = CKB_PC; 2 CLK- = CKB_NC; 3 SYNC = GND; 4 NC = nc; 5 NC = nc; 6 D0B = nc; 7 D1B = nc; 8 D2B = nc; 9 D3B = nc; 10 DRVDD = 1V8D; 11 D4B = nc; 12 D5B = nc; 13 D6B = nc; 14 D7B = nc; 15 D8B = nc; 16 D9B = nc; 17 D10B = nc; 18 D11B = nc; 19 DRVDD = 1V8D; 20 D12B = nc; 21 D13B = nc; 22 ORB = nc; 23 DCOB = nc; 24 DCOA = U22_DCO; 25 NC = nc; 26 NC = nc; 27 D0A = U22_D0; 28 DRVDD = 1V8D; 29 D1A = U22_D1; 30 D2A = U22_D2; 31 D3A = U22_D3; 32 D4A = U22_D4; 33 D5A = U22_D5; 34 D6A = U22_D6; 35 D7A = U22_D7; 36 D8A = U22_D8; 37 DRVDD = 1V8D; 38 D9A = U22_D9; 39 D10A = U22_D10; 40 D11A = U22_D11; 41 D12A = U22_D12; 42 D13A = U22_D13; 43 ORA = U22_OR; 44 SDIO/DCS = ADC_SDIO; 45 SCLK/DFS = ADC_SCLK; 46 CSB = ADC_CSB; 47 OEB = GND; 48 PDWN = GND; 49 AVDD = 1V8A_B; 50 AVDD = 1V8A_B; 51 VIN+A = I2_AP; 52 VIN-A = I2_AN; 53 AVDD = 1V8A_B; 54 AVDD = 1V8A_B; 55 VREF = U22_VREF; 56 SENSE = GND; 57 VCM = U22_VCM; 58 RBIAS = U22_RBIAS; 59 AVDD = 1V8A_B; 60 AVDD = 1V8A_B; 61 VIN-B = Q2_AN; 62 VIN+B = Q2_AP; 63 AVDD = 1V8A_B; 64 AVDD = 1V8A_B; 65 GND = GND | agrees |
| U31 | THS4521 | ths4521_C170157, DGK pin functions | 1 VIN- = I1_XN; 2 VOCM = VOCM; 3 VS+ = 3V3_DRV; 4 VOUT+ = I1_OP; 5 VOUT- = I1_ON; 6 VS- = GND; 7 PD = DRV_EN; 8 VIN+ = I1_XP | agrees |
| U32 | THS4521 | as U31 | 1 VIN- = I2_XN; 2 VOCM = VOCM; 3 VS+ = 3V3_DRV; 4 VOUT+ = I2_OP; 5 VOUT- = I2_ON; 6 VS- = GND; 7 PD = DRV_EN; 8 VIN+ = I2_XP | agrees |
| U33 | THS4521 | as U31 | 1 VIN- = Q1_XN; 2 VOCM = VOCM; 3 VS+ = 3V3_DRV; 4 VOUT+ = Q1_OP; 5 VOUT- = Q1_ON; 6 VS- = GND; 7 PD = DRV_EN; 8 VIN+ = Q1_XP | agrees |
| U34 | THS4521 | as U31 | 1 VIN- = Q2_XN; 2 VOCM = VOCM; 3 VS+ = 3V3_DRV; 4 VOUT+ = Q2_OP; 5 VOUT- = Q2_ON; 6 VS- = GND; 7 PD = DRV_EN; 8 VIN+ = Q2_XP | agrees |
| U40 | RTL8211F | rtl8211f-cg_C187932, Tables 1 to 9 | 1 MDI0+ = MDI0P; 2 MDI0- = MDI0N; 3 AVDD10 = 1V0; 4 MDI1+ = MDI1P; 5 MDI1- = MDI1N; 6 MDI2+ = MDI2P; 7 MDI2- = MDI2N; 8 AVDD10 = 1V0; 9 MDI3+ = MDI3P; 10 MDI3- = MDI3N; 11 AVDD33 = 3V3_ETH; 12 PHYRSTB = ETH_RST; 13 MDC = ETH_MDC; 14 MDIO = ETH_MDIO; 15 TXD3 = PHY_TXD3; 16 TXD2 = PHY_TXD2; 17 TXD1 = PHY_TXD1; 18 TXD0 = PHY_TXD0; 19 TXCTL = PHY_TXCTL; 20 TXC = PHY_TXC; 21 DVDD10 = 1V0; 22 RXD3 = PHY_RXD3; 23 RXD2 = PHY_RXD2; 24 RXD1 = PHY_RXD1; 25 RXD0 = PHY_RXD0; 26 RXCTL = PHY_RXCTL; 27 RXC = PHY_RXC; 28 DVDD_RG = 3V3; 29 DVDD33 = 3V3_ETH; 30 REG_OUT = U40_SW; 31 INTB = ETH_INT; 32 LED0 = ETH_LED0; 33 LED1 = ETH_LED1; 34 LED2 = ETH_LED2; 35 CLKOUT = nc; 36 XTAL_IN = Y2_A; 37 XTAL_OUT = Y2_B; 38 AVDD10 = 1V0; 39 RSET = U40_RSET; 40 AVDD33 = 3V3_ETH; 41 EP = GND | agrees |
| U50 | FT2232HL | ft2232h_DS_v2.8, Tables 3.1 to 3.6, LQFP-64 | 1 GND = GND; 2 OSCI = Y3_A; 3 OSCO = Y3_B; 4 VPHY = 3V3_USB; 5 GND = GND; 6 REF = U50_REF; 7 DM = USB_DM; 8 DP = USB_DP; 9 VPLL = 3V3_USB; 10 GND = GND; 11 GND = GND; 12 VCORE = 1V8_USB; 13 TEST = GND; 14 RESET = USB_RST; 15 GND = GND; 16 TCK = FT_TCK; 17 TDI = FT_TDI; 18 TDO = FT_TDO; 19 TMS = FT_TMS; 20 VCCIO = 3V3; 21 NC = nc; 22 NC = nc; 23 NC = nc; 24 NC = nc; 25 GND = GND; 26 NC = nc; 27 NC = nc; 28 NC = nc; 29 NC = nc; 30 NC = nc; 31 VCCIO = 3V3; 32 NC = nc; 33 NC = nc; 34 NC = nc; 35 GND = GND; 36 NC = nc; 37 VCORE = 1V8_USB; 38 TXD = UART_TXD; 39 RXD = UART_RXD; 40 RTS = UART_RTS; 41 NC = nc; 42 VCCIO = 3V3; 43 NC = nc; 44 NC = nc; 45 NC = nc; 46 NC = nc; 47 GND = GND; 48 NC = nc; 49 VREGOUT = 1V8_USB; 50 VREGIN = 3V3; 51 GND = GND; 52 NC = nc; 53 NC = nc; 54 NC = nc; 55 NC = nc; 56 VCCIO = 3V3; 57 NC = nc; 58 NC = nc; 59 NC = nc; 60 NC = nc; 61 EEDATA = EE_DATA; 62 EECLK = EE_CLK; 63 EECS = EE_CS; 64 VCORE = 1V8_USB | agrees |
| U51 | 93LC56B | 93lc56bt_C190271, SOT-23-6 | 1 DO = EE_DO; 2 VSS = GND; 3 DI = EE_DATA; 4 CLK = EE_CLK; 5 CS = EE_CS; 6 VCC = 3V3 | agrees |
| U60 | ISM330DHCX | ism330dhcx_C2655101, Table 2 | 1 SDO = IMU_SDO; 2 SDX = GND; 3 SCX = GND; 4 INT1 = IMU_INT1; 5 VDDIO = 3V3; 6 GND = GND; 7 GND = GND; 8 VDD = 3V3; 9 INT2 = IMU_INT2; 10 OCS = nc; 11 SDOX = nc; 12 CS = IMU_CS; 13 SCK = IMU_SCK; 14 SDI = IMU_SDI | agrees |
| U61 | ADS1115 | ads1115_C2651328, sect. 5 | 1 ADDR = GND; 2 ALERT = nc; 3 GND = GND; 4 AIN0 = M_V6; 5 AIN1 = M_V6H; 6 AIN2 = M_3V3; 7 AIN3 = M_1V1; 8 VDD = 3V3; 9 SDA = MON_SDA; 10 SCL = MON_SCL | agrees |
| U62 | ADS1115 | as U61 | 1 ADDR = 3V3; 2 ALERT = nc; 3 GND = GND; 4 AIN0 = M_1V8A; 5 AIN1 = M_1V8D; 6 AIN2 = M_2V5; 7 AIN3 = M_ILM; 8 VDD = 3V3; 9 SDA = MON_SDA; 10 SCL = MON_SCL | agrees |
| U63 | 24AA025E48 | 24aa025e48_C129895, SOT-23-6 | 1 SCL = MON_SCL; 2 VSS = GND; 3 SDA = MON_SDA; 4 A1 = GND; 5 A0 = GND; 6 VCC = 3V3 | agrees |
| U64 | SN74LVC1G17-Q1 | 74LVC1G17 sheet, SOT-23-5 | 1 NC = nc; 2 A = U64_A; 3 GND = GND; 4 Y = AP_RX; 5 VCC = 3V3 | agrees |
| D5 | USBLC6-2SC6 | usblc6_C2827654 | 1 A1 = USB_JM; 2 GND = GND; 3 B1 = USB_JP; 4 B2 = USB_DP; 5 VBUS = VBUS; 6 A2 = USB_DM | agrees |
| Q1 | AOD409 | aod409_C36220, TO-252 | 1 G = Q1_G; 2 D = VIN_F; 3 S = VIN_P | agrees |
| Y1 | 25 MHz | oscillator sheet (4 pads) | 1 EN = 3V3; 2 GND = GND; 3 OUT = Y1_OUT; 4 VDD = 3V3 | agrees |
| Y2 | 25 MHz crystal | land only; no sheet in the set | 1 X1 = Y2_A; 2 GND = GND; 3 X2 = Y2_B; 4 GND = GND | agrees |
| Y3 | 12 MHz crystal | land only; no sheet in the set | 1 X1 = Y3_A; 2 GND = GND; 3 X2 = Y3_B; 4 GND = GND | agrees |
| D1 | SMDJ26A | band = cathode | 1 K = VBAT; 2 A = GND | agrees |
| D2 | B560C | band = cathode | 1 K = U1_SW; 2 A = GND | agrees |
| D3 | BZT52C12 | band = cathode | 1 K = VIN_P; 2 A = Q1_G | agrees |
| D6 | B5819W | band = cathode | 1 K = GNSS_VCC; 2 A = 3V3 | agrees |
| J1 | XT60 | xt60pw-m_C98732 | 1 MINUS = GND; 2 PLUS = VIN | agrees |
| J2 | 2x20 socket | HEAD_INTERFACE.md, pin table | 1 I1P = I1P; 2 I1N = I1N; 3 GND = GND; 4 GND = GND; 5 Q1P = Q1P; 6 Q1N = Q1N; 7 GND = GND; 8 GND = GND; 9 I2P = I2P; 10 I2N = I2N; 11 GND = GND; 12 GND = GND; 13 Q2P = Q2P; 14 Q2N = Q2N; 15 GND = GND; 16 GND = GND; 17 CLKP = CLKP; 18 CLKN = CLKN; 19 GND = GND; 20 GND = GND; 21 SCK = SCK; 22 MOSI = MOSI; 23 MISO = MISO; 24 PLL_LE = PLL_LE; 25 ATT_LE = ATT_LE; 26 RAMP_TRIG = RAMP_TRIG; 27 RAMP_FLAG = RAMP_FLAG; 28 LOCK = LOCK; 29 PA_EN = PA_EN; 30 CAL_CHOP = CAL_CHOP; 31 TX_SEL0 = TX_SEL0; 32 TX_SEL1 = TX_SEL1; 33 SDA = SDA; 34 SCL = SCL; 35 GND = GND; 36 GND = GND; 37 V6 = V6H; 38 V6 = V6H; 39 V6 = V6H; 40 V12 = VBAT_H | agrees |
| J3 | HR911130A | hr911130a_C54408, circuit | 1 TCT = J3_CT; 2 MDI0+ = MDI0P; 3 MDI0- = MDI0N; 4 MDI1+ = MDI1P; 5 MDI2+ = MDI2P; 6 MDI2- = MDI2N; 7 MDI1- = MDI1N; 8 MDI3+ = MDI3P; 9 MDI3- = MDI3N; 10 BS = GND; 11 LEDG_A = J3_G; 12 LEDG_K = GND; 13 LEDY_K = GND; 14 LEDY_A = J3_Y; SH SHIELD = GND | agrees |
| J4 | USB-C | usb4105_C5184243 | A1 GND = GND; A4 VBUS = VBUS; A5 CC1 = CC1; A6 D+ = USB_JP; A7 D- = USB_JM; A8 SBU1 = nc; A9 VBUS = VBUS; A12 GND = GND; B1 GND = GND; B4 VBUS = VBUS; B5 CC2 = CC2; B6 D+ = USB_JP; B7 D- = USB_JM; B8 SBU2 = nc; B9 VBUS = VBUS; B12 GND = GND; SH SHIELD = GND | agrees |
| J5 | GNSS | HEAD_INTERFACE / GH sheet | 1 VCC = GNSS_VCC; 2 TX = J5_TX; 3 RX = J5_RX; 4 PPS = J5_PPS; 5 MARK = J5_MARK; 6 GND = GND; MP = GND | agrees |
| J6 | autopilot | GH sheet | 1 VCC = nc; 2 TX = J6_TX; 3 RX = nc; 4 CTS = nc; 5 RTS = nc; 6 GND = GND; MP = GND | agrees |
| J7 | 1x7 | programming row | 1 3V3 = 3V3; 2 TCK = TCK; 3 TMS = TMS; 4 TDI = TDI; 5 TDO = TDO; 6 USB_RST = USB_RST; 7 GND = GND | agrees |
| J8 | 1x10 | spare lines | 1 3V3 = 3V3; 2 X1 = X1; 3 X2 = X2; 4 X3 = X3; 5 X4 = X4; 6 X5 = X5; 7 X6 = X6; 8 X7 = X7; 9 X8 = X8; 10 GND = GND | agrees |

**U10, all 256 balls** (`work/fpga.py`): every ball's function equals the vendor's pinout file and `gen/fpga.py`. Core VCC G6 G7 G9 L8 L9 L10 = 1V1; VCCAUX G11 L7 = 2V5; VCCIO0, 1, 2, 3, 8 = 3V3; VCCIO6, 7 = 1V8D; all grounds on GND.
Configuration: CFG2:0 = 0 1 0 (R10 GND, P10 3V3, N10 GND), master SPI. Flash: N8 CS, T8 D0, T7 D1, M7 D2, N7 D3, N9 clock through 33 ohm. PROGRAMN, INITN, DONE, TMS, TDI 4.7 k up, TCK 4.7 k down.
Clocks on clock balls: 50 MHz pair K1/K2 (PCLKT7_0/C7_0, 100 ohm R2006 beside it), ADA_DCO J1 (PCLKT7_1), ADB_DCO M1 (PCLKT6_0), ETH_RXC K16 (PCLKT2_0), 25 MHz C8 (PCLKT1_0). The LVDS receiver is fed by VCCAUX, so a 1.8 V bank may hold it (fpga-tn-02032).
Pads of special footprints: exposed pads of U1, U20, U21, U22, U40 are on GND and have paste windows; U7's custom land equals the sheet's (p. 70); Q1's tab is the drain.

### T2. Every supply, from the battery to the last pin

Set points from the netlist's resistors and the sheets' references; drops by a field solution of the filled copper (`work/ir.py`, 0.06 to 0.15 mm grid, 20 um of plating); currents (est.).

| rail | path | volts, with tolerance | current (est.) | narrowest copper and vias | drop | ripple (`work/noise.py`) | capacitor rating |
|---|---|---|---|---|---|---|---|
| VIN, VIN_F, VIN_P | J1.2, F1 5 A, Q1 AOD409, R102 10 mohm | 10.5 to 25.2 | 2.0 at 10.5 V, 0.9 at 24 V | pours on F.Cu, no layer change | 0.7 + 1.0 + 0.9 mV at 2.5 A; R102 25 mV | | none before Q1 |
| VBAT | R102, D1, C101 to C104, U1.2, R706 | as above | 2.0 | In2 plane; busiest via 1.07 A at (181.2, 108.0) 0.35/0.2 | 20 mV | C101 100 uF | 50 V |
| V6 | U1, L1 10 uH, C112 to C115 | 0.8 x (1 + 66.5/10) = 6.12, +-2 % | 2.95 | 6 vias at L1; plane neck 0.5 to 0.7 mm at (192.1, 117.7) | 25 mV to FB1, 18 mV to U2, 3 mV to U3 | 3 to 4 mV pp at 0.5 MHz | 25 V |
| V6_S, V6H | FB1, U7 (switch, 2.5 A limit), J2.37 to 39 | 6.0 at the pins at 2 A | 2.0 (allowed), 1.2 typical | **one 0.45/0.25 via at FB1.1 (finding 2)**; U7 pin 5 is entered through 0.31 mm | 6 + 3 mV, U7 about 60 mV | below V6's | 25 V |
| 3V3 | U2, L2 4.7 uH, C204 to C206 | 3.302 +-2 % | 0.95 from V6, 1.1 at the output | own vias on VIN, PGND, PSNS, VO | 5 mV | 1.0 mV pp at 1 MHz | 10 V |
| 1V1 | U3, L3 2.2 uH, C304 to C306 | 1.103 +-2 % | 0.6, 1.0 at most | **0.13 mm of In2 (finding 1)** | 13 to 20 mV | 1.2 mV pp at 1 MHz | 10 V, 6.3 V |
| 1V8A | U4 (300 mA), FB21, FB22 | 1.8 +-1.5 % | 0.16 | pours | 0.4 mV | LDO: 30 to 40 dB at 1 MHz | 10 V |
| 1V8D | U5 (300 mA) | 1.8 | 0.05 to 0.1 | plane | 0.3 mV | | 10 V |
| 2V5 | U6 (250 mA) | 2.5 +-2 % | 0.12 | one single via at (216.0, 106.6) | 8 mV | | 10 V |
| 2V5_CLK, 3V3_DRV, 3V3_ETH, 3V3_USB | beads FB20, FB30, FB40, FB50 | as their source | 0.08, 0.02, 0.2, 0.1 | | 1.4, under 1, 2.2, under 1 mV | bead and capacitors | 10 V |
| 1V0 | U40's own converter, L40 | 1.0 (inside the chip) | 0.35 | one via at (187.1, 136.8) from the pour | 3.7 mV | | 6.3 V |
| 1V8_USB | U50's own regulator, pin VREGOUT to VCORE | 1.8 | 0.1 | tracks | | | 10 V |

| question | answer |
|---|---|
| Power up | V6 at about 10.7 V of battery, in U1's 2 ms; U2 and U3 together, 5 ms (C201, C301 470 nF); U4, U5, U6 with 3V3 (EN = IN). ECP5 asks no order. The RTL8211F asks 3.3 V in more than 0.5 ms (Table 53): met. The head stays off: R704 holds HEAD_EN low until the FPGA drives it |
| Power down | everything falls with V6; nothing outside drives into the board except the connectors below. The PHY asks 100 ms at 0 V between two starts (Table 53, note 2): do not flick the battery |
| Battery reversed | Q1's body diode blocks; gate to source stays under 12 V by D3; Q1 sees 26 V (60 V part), F1 carries nothing. J1 is keyed. Right |
| USB alone | VBUS reaches only D5, C5201 and the divider at U50's RESET# (4.7 k and 10 k, FTDI's own scheme for self-powered boards). Nothing else wakes; no USB device appears until the battery is on |
| Short at J1, J2.37 to 39 | F1; U7's 2.5 A limit with retries every 110 ms. At J2.40: finding 6. At J5.1: 3V3 through D6 into the short: U2 limits, the whole board goes down, D6 (1 A) suffers. At J7.1, J8.1: 3V3 direct, U2 limits, the board resets |
| Who may drive an unpowered chip | GNSS on its own battery: its two outputs reach B7 and A11 through 330 ohm (top side, hot-socket capable per fpga-tn-02032 sect. 4.6): safe. Autopilot: U64 (inputs bear it). J8 to left and right bank balls through 100 ohm: not hot-socket capable; the silkscreen forbids it. An external programmer on J7: same warning needed; it is not on the board |
| F1 | the netlist says "5A 63V"; the sheet in the set (Littelfuse 440, 005.) is a 32 V part with 4.76 A2s. Either is enough: 25.2 V, and the inrush into C101 is about 0.1 A2s (est.). That C1972666 is that part cannot be seen from the files |

### T3. The converters and regulators against their layout sections

| part | input capacitor to pin, to ground | switch node | feedback and quiet pins | exposed pad, vias | verdict |
|---|---|---|---|---|---|
| U1 TPS54560 | C104 1.9 mm, C102 3.95, C103 6.4; one via at each ground pad, ground also on F.Cu | 39 mm2 on F.Cu, whole ground plane below; under that MON_SCL, MON_SDA, GNSS_PPS on In3 | FB 3.2 mm of track, 3.0 mm from the node; COMP stands 0.95 mm from it (C117); RT resistor 2 mm away | 15 vias; D2's anode 6 | good; the node could lose a third of its area |
| U1 loop | crossover 34 to 55 kHz with the output capacitors at bias, zero 1.5 kHz, pole 330 kHz, clock 480 to 500 kHz | | | | stable by calculation |
| U2 TPS62913 | C203 1.45 mm, C202 3.9; on F.Cu, no via in the loop | 6.5 mm2 | FB and SS 0.7 to 0.8 mm from the node (the package's own pitch), feedback from the output capacitors | own via on VIN, PGND, PSNS, VO | as the sheet asks |
| U3 TPS62913 | the same block | 6.5 mm2 | the same; feedback taken at the FPGA, behind the neck of finding 1 | same; VO by pour | good, but for finding 1 |
| U4, U5, U6 | 1.56/1.59, 1.56/1.38, 1.4/1.56 mm (in/out) | | | one via in the ground pin | good |
| U7 TPS259470 | C703 2.1, C701 3.2, C706 2.6 mm | | ILM to R701 1.1 mm; ITIMER goes to the other face and back to C705 (3.6 mm) | ground via in pin 8; heat leaves by pins 5 and 6 only: about 0.11 W at 2 A | good |
| U10 ECP5 | 1V1: nine capacitors, five of them on the back under the balls (C1002, C1004 to C1007, under 1 mm); 2V5 and each VCCIO bank its own | | | each ball its own via | good |
| U20 CDCLVD1204 | C2003 1.7, C2001 2.7; VAC_REF C2004 1.7 mm | | | 4 paste windows, vias below | good |
| U21, U22 AD9251 | a capacitor for each AVDD pair at 1.5 to 2.0 mm, a via in every AVDD pad; DRVDD 0 to 1.6 mm | | VREF 0.1 uF 1.5 mm, 1 uF 3.6/2.8; VCM 1.5; RBIAS 10 k 1.6 and 2.7 mm | 16 windows, all ground on it | as the sheet asks |
| U40 RTL8211F | each 1.0 V and 3.3 V pin its own capacitor on the back at 0 to 0.5 mm | L40 at REG_OUT | RSET 2.49 k at 2 mm; crystal capacitors 4.1 and 4.8 mm | 9 windows | good |
| U50 FT2232H | VPHY 1.6, VPLL 1.6, VCORE 1.6 to 1.9, VREGOUT 2.2 (4.7 uF), VCCIO 1.7 to 1.9 mm | | REF 12 k at 1.5 mm | | good |
| U60 motion sensor | 1.4 and 2.0 mm | | the ETH_RST via and the INT2 track lie under the body | | works; it stands 47 mm from the nearest screw, in the middle of the board, where vibration is largest: calibrate against the aircraft's own sensor |

### T4. Fast and quiet lines

Ground beneath: every one of these runs over In1 (F.Cu) or In4 (B.Cu); "bare" is the length whose reference has a hole in it, and it is always the antipad at the line's own via or header pin (`work/lens.py`, `work/nb.py`).

| line | length, mm | layers, vias | bare, mm | ground via at the change, mm | nearest neighbour (edge to edge) | end |
|---|---|---|---|---|---|---|
| CLKP/CLKN (from the head) | 9.1/7.8 | F.Cu | 1.6/1.1 | none needed | U20_SEL (static) 0.15 | R2001 100 ohm |
| CKA_P/N | 30.4+1.7/31.0+1.9 | F, B, 2 | 1.5/1.6 | 0.56 to 0.81 | CKB 0.23 over 4 mm; ADC_SDIO (silent in a sweep) 0.16 over 3 mm | 100 ohm at U21, then capacitors |
| CKB_P/N | 6.0+3.0/5.4+1.7 | F, B, 2 | 1.4 | 0.57 to 0.74 | CKA 0.23 | same at U22 |
| CLK50P/N | 26.4/27.9 | F, B, 2 | 1.2/1.4 | 0.58 to 0.70 | ADB_D3 0.30 over 7.6 mm, ADB_D7 0.25 over 4.4 mm | R2006 100 ohm at the balls |
| ADA_D0 to D13, OR | 6.7 to 28.6 | F or B, 0 or 2 | antipads | 0.67 to 1.8 | each other | 33 ohm at the converter |
| ADA_DCO | 10.6 | F.Cu, 0 | 0 | | ADB_D7 0.17 over 8.4 mm | 33 ohm |
| ADB_D0 to D13, OR | 10.3 to 22.9 | F and B, 0 to 4 | antipads | 0.53 to 1.6 | each other | 33 ohm |
| ADB_DCO | 14.3 | F.Cu, 0 | 0 | | ADB_D8 0.20 over 7.9 mm, D6 0.24 over 10 mm | 33 ohm |
| RGMII to the PHY | TXC 25.9, data and control 26.6 to 30.1 | F, B, 2 | 1.3 | 0.6 to 1.8 | PHY_TXCTL 0.25; SYNC1 0.25 beside ETH_TXC over 6.6 mm | 22 ohm at the FPGA |
| RGMII from the PHY | RXC 24.0, others 23.0 to 25.7 | F, B, 2 | 0.8 | 0.58 to 1.75 | ETH_INT, ETH_RST (static), ETH_MDIO 0.25 over 6 mm | 22 ohm at the PHY |
| MDI pairs 0 to 3 | 11.7/9.4, 11.5/10.3, 9.1/12.0, 12.7/10.5 | F.Cu; pair 1 on B.Cu, 1 | 0.9 to 1.6 | 0.5 and 1.0 | pair to pair 0.27 at the nearest | in the PHY |
| USB D+/D- | 21.6/23.5 | F.Cu; D- two vias | 0 | 0.75 | VBUS 0.39, 3V3_USB 0.28 | in the chip |
| I1P/N | 56.3/49.4 | B.Cu | 1.7/1.5 | 0.7 | Q1P 0.25 over 45 mm | 10 k at the driver |
| Q1P/N | 48.8/42.0 | B.Cu | 1.6/1.5 | 0.7 | I1N 0.25, I2P 0.25 | 10 k |
| I2P/N | 41.4/34.5 | B.Cu | 1.6/1.5 | 0.7 | Q1N 0.25, Q2P 0.25 | 10 k |
| Q2P/N | 34.0/27.1 | B.Cu | 1.6 | 0.7 | I2N 0.25 | 10 k |

| timing | what the files give |
|---|---|
| Converter to FPGA | both edges at 50 MHz: 10 ns a word. AD9251: clock and data leave together (3 ns each, skew 0.1 ns typical, no limit given). Board: data minus clock is -0.03 to +0.12 ns (A) and -0.03 to +0.06 ns (B) at 6.7 ps/mm. The edges are aligned, so the FPGA must shift the clock by about 5 ns, or the data by its delay line; then more than 4 ns stay on either side before the FPGA's own setup and hold, whose sheet is not in the set. The converter comes up in another mode: until its register 0x14 is written over SPI, channel A's pins carry only channel A |
| RGMII, FPGA to PHY | TXDLY is strapped on: the FPGA sends clock and data together and the PHY adds 2 ns. Board skew is under 0.03 ns against 1.0 ns of setup and hold asked (rtl8211f sheet, RGMII table) |
| RGMII, PHY to FPGA | RXDLY is on: data are centred to at least 1.2 ns when they leave; board skew under 0.02 ns. The gateware must not shift the clock once more (finding 14) |
| Clock's own quality | a 50 MHz clock with 1 ps of jitter costs nothing at 3.6 MHz; the neighbours above matter only as steady lines |

### T5. Building it and the first hour

| item | found |
|---|---|
| Holes and rings | vias 0.45/0.25 (916) and 0.35/0.20 (430), ring 0.10 and 0.075 mm; the least hole to hole is 0.27 mm. Inside the usual six-layer limits, but the 0.075 ring and 0.2 hole are the paid class at most houses |
| Least gap between neighbouring pads | 0.141 mm (U40, corner), 0.15 (U31 to U34, U60, U61, U62, U8), 0.18 (U21, U22): a strip of mask of 0.10 mm has just room if the mask opens by 0.02 to 0.025 mm a side |
| Vias in pads | 674 whole, 85 part: finding 5 |
| Pads of 1 A and more | poured solid (J1.2, F1, Q1, R102, D1, D2, L1, L2, C101); J1.1 hangs by four spokes, 3.2 mm in all, on each of five layers, which carries 2 A easily and is a slow joint for a hand iron: 80 W tip and preheat |
| Near the edge and the screws | J5, J6 tabs 0.35 mm from the edge (connectors belong there); LEDs 0.68 mm; screws: finding 7 |
| Polarity marks | pin 1 marks at every chip, + at C101, bars at D1, D2, D3, D6, +/- at J1, all legible in the pictures. U10's corner is marked at the lower right in the view of the lower face: tell the assembler that the A1 ball is there |
| Assembly | two-sided (finding 12) |
| Probing | nine test points: V6, V6H, 3V3, 1V1, 1V8A, 1V8D, 2V5, 1V0, GND; one ground only, 25 to 60 mm from most of the others. All are on the lower face, reachable with the head on top |
| First power | without the head, a bench supply at 12 V with 0.3 A of limit; V6, 3V3, 1V1, 1V8, 2V5, 1V0 in that order; then JTAG's IDCODE. Everything needed is on J7 even if USB is dead |
| Not to be rescued by hand | an open ball under U10; an inner-layer break at finding 1 (a wire can bridge it); a swapped strap of the PHY can be mended, all are resistors |

## 5. The questions of section 4

**1. The three likeliest reasons why the first board is dead or useless.**
(a) *Assembly of the 256-ball FPGA.* Vias stand in its pads and in 0402 pads; if they come unfilled (finding 5), or the lower face is badly soldered, nothing on the board can be repaired by hand.
(b) *The core supply.* The 1V1 neck (finding 1): an over-etched panel gives a board on which every other rail is right and the FPGA does not answer.
(c) *No gateware and unproven timing.* The converters say nothing useful until SPI has set them; both words on one set of pins need the clock shifted by about 5 ns inside the FPGA; Ethernet depends on the straps' delays. The circuit allows all three, nothing has shown them, and the FPGA's timing sheet was
not in what I was given. A useless board is likelier than a dead one, and it is mended with a file.

**2. What it can do to the head and to the aircraft.**

| state or failure | head | aircraft |
|---|---|---|
| FPGA empty, or loading | HEAD_EN is held low by R704 (10 k), the head has no 6 V. The FPGA's pins carry weak pull-downs while it loads (fpga-tn-02039), the head has its own pull-downs. Pin 40 (battery through 100 ohm) is live all the time | nothing |
| U1's switch shorted | V6 follows the battery. U7 opens at 6.6 V in about 1.2 us and stands 28 V: the head lives. U2 and U3 see up to 25 V where 18 V is their limit (tps62913, absolute maximum ratings): the digitizer dies | current until F1 opens |
| U7 shorted | the head has 6 V always; PA_EN and the switch lines rest low on the head: no transmission | nothing |
| U2 failing high, or its feedback open | 3V3 up to 6.1 V: the FPGA dies, and its pins can then put up to 6 V through 330 ohm into any of the head's logic lines, PA_EN among them. This is the one single failure I found by which the head can be damaged or made to transmit | nothing |
| An image that lifts the head's lines before HEAD_EN | about 10 mA into each unpowered input through 330 ohm. Rule 2 forbids it; no circuit does | nothing |
| Autopilot's plug | only its transmit line, through 4.7 k into a buffer: it can be loaded by under 1 mA and never driven | its command path is not touched |
| Short on the board | | F1 (5 A) opens; it breaks 50 A at most, so the lead needs its own fuse at the pack, as DIGITIZER.md says |

**3. Can the FPGA be loaded in every state, and can an image lock the owner out?** It can be loaded whenever the battery is on; USB alone does not power the board. The JTAG port is dedicated and always available, over any other configuration source (fpga-tn-02039, sect. on the JTAG port). The FT2232H's reset hangs on
VBUS and on no ball of the FPGA, and shares no line with it but JTAG and the serial port. SYNC3 and SYNC1 reach U2 and U3 through capacitors, so a pin that rests low cannot shut them down (C207, C307; the enable comes back in about 5 to 7 us, a shutdown takes 10). What is left: SYNC6 can clock U1. An image that
puts a fast square there might disturb V6, and with it the FPGA, each time it loads. I did not find this excluded and hold it unlikely. The way out always exists: hold U11 pin 1 to pin 8 (chip select to 3.3 V) while switching on; the flash stays silent and JTAG is free. Add that sentence to the bring-up, or a
two-pin jumper from FL_CS to 3V3 on a rev B.

**4. Are I and Q treated alike?** In the circuit, yes: four equal blocks, and in the layout the drivers and filters are four copies at a pitch of 10.9 mm (tracks of _X, _O and _R nets equal to 0.1 mm). What differs:

| difference | size | effect at 3.6 MHz (`work/fe.py`) |
|---|---|---|
| J2 to the drivers: I1 56.3/49.4, Q1 48.8/42.0 (receiver 2: 41.4/34.5, 34.0/27.1) | 7.5 mm between I and Q, 6.9 mm between the legs | 0.9 pF behind 50 ohm: 0.002 dB, 0.05 degrees |
| Filter to converter: AP/AN 5.4/10.4 against 7.1/6.0 (receiver 1), 5.7/11.1 against 7.0/6.0 (receiver 2) | up to 5 mm, under 1 pF beside 82 pF | under 0.01 dB, 0.1 degrees |
| I2_AN runs beside 1V8A (0.18 mm, 7.8 mm long) and U22_VREF (0.20 mm, 4.1 mm); the others do not | | couples only what is on two quiet nets |
| Neighbours: I1N to Q1P 0.25 mm over 45 mm; Q1_ON beside I1_OP 0.14 mm over 10 mm | about 0.3 and 0.7 pF | -70 to -80 dB of one channel in the other |
| Parts: 5 % inductors | 10 % between a pair at worst | 0.20 dB, 0.3 degrees |
| Parts: 5.1 pF | 0.5 pF | 0.07 dB, 1.5 degrees |
| Parts: 1 % resistors | 2 % | 0.17 dB, level over the band |

The parts outweigh the layout by ten to one. Uncorrected they put the ghost image near -35 dB at the far end of the band; the head's chopper has to measure it over frequency, one number for each channel is not enough. The author's script finds the same (0.25 dB and 1.2 degrees uncorrected).

**5. This board's own noise between 150 kHz and 3.6 MHz.** Reference: the head's 495 nV/rtHz is 15.7 uV in the 1 kHz of a 1 ms sweep, at the head's pair (`work/noise.py`). All of the following is estimated.

| source | way | strength at the pair, against that |
|---|---|---|
| Converters' own noise, 27 nV/rtHz at their pins | | 3.7 uV, -13 dB; with the drivers' 1.6 uV the digitizer adds about 0.2 to 0.3 dB |
| U1, 500 kHz and harmonics, 1.2 mV rms on V6 | U2 (at least 65 dB to 100 kHz, less at 500 kHz), then the bead FB30 and the driver's 70 dB | far under 1 uV |
| U2 and U3, 1 MHz, 2, 3 MHz, 0.3 mV rms on 3V3 | into 1V8A through U4, which rejects only 30 to 40 dB at 1 MHz with 160 mA; then FB21, FB22 | a few uV on 1V8A, under 1 uV behind the beads and the converter's own rejection |
| the same, through the ground between J2 and the converters | common to both legs; 1 % resistors turn about 2 % into signal | 1 to 2 uV if 0.1 mV stands between the boards |
| the same, magnetic, from L1 to L3 to the filter coils | 41 to 58 mm apart; the pairs run 0.1 mm over ground | under 1 uV |
| Converter data at 50 MHz and their returns | aliases to steady values and to the signal's own products | not calculable from the files |

The strongest that is certain is the converters' own white noise. The strongest lines will be 0.5 and 1 MHz and their multiples; at the standard sweep they stand at 282 m and 565 m and so on. Because all three converters follow the sampling clock and make whole cycles in a sweep, their lines stand still and go away with the
mean sweep. That holds only while the FPGA runs the SYNC lines: with the free-running clocks they wander.

**6. What a first-time builder will curse.**
Too clever: supplies clocked by the FPGA they feed (it is made safe by three capacitors, but SYNC6 needs a 60 to 100 ns pulse and not a square, which only a document says); both converters of a chip on one set of pins, dead until SPI has spoken. Missing: a button or jumper on PROGRAMN or on the flash's chip select; a second and third
ground post for the probe (TP9 is the only one); power from USB, so the bench needs a battery or supply to do anything at all; a flag when U7 opens for overvoltage. And the silkscreen says 10.5 V where the board starts at 10.7.

## 6. Checked and found right

- Netlist and board agree pin for pin; all 337 nets are single islands of copper (`work/conn.py`); KiCad's report has 0 violations and 0 unconnected, its 179 parity remarks are the names of pins left open and four holes.
- Every pin of every chip (T1), the FPGA's 256 balls, its bank voltages, clock balls and configuration pins.
- Land patterns that are easily wrong: U2/U3 and U7 against the sheets' lands; no footprint is mirrored; paste windows on all exposed pads.
- J2 against the head's interface: every net, pin 1's corner, the holes at 93 by 51 mm. J1's holes against the drawing. J3's circuit, its light's polarity and its holes.
- Set points of all supplies, U1's loop and start, the soft start against the PHY's 0.5 ms, the reversed battery, USB alone.
- The straps of the PHY, address 1, external 3.3 V for its I/O. I2C addresses 0x40, 0x48, 0x49, 0x50: no clash.
- Termination and coupling of all clocks, clocks on clock balls, ground under every fast and quiet line.
- Front end by a model of my own: the filter peaks 1.2 dB at 3.6 MHz by itself and the head's pole at 5.6 MHz takes it out: flat to about 0.2 dB together; 61 dB down at 46.4 MHz; a full converter is 8 V peak to peak at the pair, so the head's 2 V uses a quarter of it and its overload does no harm.
- `read_last/` was opened after T1 to T5 were written. Its two scripts give the same set points, ripple (2 mV), loop (33 kHz) and front end as mine. It changed two things here: finding 3's consequence and mending (the head stands 7.0 V; rule 7), and the 1 A for the core in finding 1. It led to findings 14 and 15.
  Its status line ("placed and not routed") is out of date, and its table says that all lines leaving the board are on the hot-socket side, which rule 10 rightly takes back for J7 and J8.

## 7. Not checked, and what would settle it

| what | what would settle it |
|---|---|
| Polarity of the XT60: the sheet's drawing has no + or -. I took the square end as plus, as is usual | the part in the hand, before soldering. A mistake costs a board that does not start, not a burnt one: Q1 blocks |
| The FPGA's setup and hold for the converters' data and for RGMII, its currents, the ramp its supplies want | the ECP5 family data sheet (not in the set), and a routed gateware with constraints |
| The crystals' load capacitance (18 pF and 27 pF fitted), saturation and shielding of L1 to L3, the beads' curves, the jack J3 in practice | the sheets of C9006, C9002, C167223, C167208, C167206, C29277 |
| F1: whether C1972666 is the 32 V fuse whose sheet is in the set or a 63 V one as the netlist says | the listing |
| The order: filling and capping, two-sided assembly, the placement file's rotations | the order's own files, which I was not given |
| Loads, temperatures, vibration at U60 | the first board; my currents and the author's are both estimates |
| U1's clock pin with the FPGA's pulse: the author's sum comes within 0.03 V of the pin's rating with a guessed capacitance | an oscilloscope at R116 before SYNC6 is used in earnest |
| What an odd SYNC6 frequency does to V6 | a try on the bench with a load and without the head |
| Interference from the head's 6 GHz into this board, and from this board's Ethernet into the head | the two boards together |
