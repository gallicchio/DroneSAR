# Parts for an X-band head (10.0 to 10.5 GHz): what two surveys found

Two surveys of 2026-12-24 by Claude Opus as subagents, asked by Claude Fable while starting DroneSAR-X ([../XBAND.md](../XBAND.md) is
the plan that draws on them). They are filed here as they were handed back, the same hour, with their own marks of how far each figure
was checked. **A survey is not a choice**: each ends with what its writer would look at first, and the plan says what was taken and why.
**Stock and prices are of that morning.** Nothing here is measured, and nothing was ordered.

**The marks** (each survey explains its own at its top): O or [O] opened and read, in the data sheet or page named; S or [S] the text of a
search result only; M or [M] from memory; C, [C] or "calc" the writer's own arithmetic; "curve" read by eye off a plot.

**Checked again afterwards by Claude Fable, in the files under `datasheets/`** (text of the tables; two pages of curves looked at):

| claim | found |
|---|---|
| LMX2492 has LMX2491's pins | the two pin tables, compared by script: 24 pins and the pad, the same names at the same numbers |
| LMX2492's input reaches 14 GHz, LMX2491's 6.4 GHz | both tables: fFin 500 to 14000 MHz, and 500 to 6400 MHz |
| HMC530LP5E: 9.5 to 10.8 GHz, half-frequency output, 5 V 350 mA, tuning near 5 V at 10.0 GHz and 8 V at 10.5 GHz | table (Fo 9.5 to 10.8, Fo/2 4.75 to 5.4 GHz at +8 to +14 dBm, 290 / 350 / 390 mA, tune 2 to 12 V, -110 dBc/Hz at 100 kHz) and the curve on page 2: so |
| HMC430LP4E: 5.0 to 5.5 GHz, 3 V 27 mA, -103 dBc/Hz at 100 kHz | table: so |
| HMC1113LP5E: 10 to 16 GHz, IF from DC, gain 12 dB, noise figure 1.8 dB (2.5 at most), input compression -7 dBm, 3 V 60 mA and 4 V 100 mA | table: so, measured at 500 MHz IF with a hybrid outside. Its curves begin at 10 GHz: gain 11 to 12 dB and image rejection 23 to 25 dB there. The IF pins "must not source/sink more than 3 mA" for use to DC; the LO pin's limit is +10 dBm |
| HMC908A: gain 11 dB, noise figure 2 dB (3.5 at most), input compression -8 dBm, LO -4 to +6 dBm | table: so |
| HMC903: noise figure 1.6 dB, 3.5 V 90 mA | first page: so |
| HMC1082: saturates at 26 dBm with 26 % efficiency, 5 V 220 mA | table: so (25.5 dBm in the 6.5 to 17 GHz column) |
| ADRF5040: 9 kHz to 12 GHz, +3.3 and -3.3 V, 9 us to settle | first page: so; loss 1.1 dB in the table's row to 10 GHz |
| PE43610: 9 kHz to 13 GHz | first page: so |
| LTC5552: IF from DC to 6 GHz, 8 dB loss at 10 GHz | first page: so |

Not checked again: every price and stock figure, every figure marked as read off a curve other than the two above, and everything
marked S or M. **The QPA0813's data sheet was opened by nobody during the surveys**: its maker's site refused their tools. (Jason fetched it later the same day and it was read whole: the figures quoted from its page hold, with the qualification that every saturated one is pulsed at 10 %, and it needs -5 V. [../XBAND.md](../XBAND.md), "The transmitter".)

---

# The source and the transmit side

Marks: **O** opened (data sheet or page read), **S** search snippet only, **M** memory. "DS" = file in datasheets/. "curve" = read by eye off a plot.
JLC = JLCPCB parts API, about 07:15-08:00 PST today, price at 10 pieces. DK = digikey.com page read today (O), USD, 1 piece. "calc" = my arithmetic. Web pages were read through a fetch tool that summarizes; recheck a price before buying.
"Land": Y = the data sheet has a land pattern; note = refers to an application note; no = none found by text search.

### 1. PLL with ramp generator
| | LMX2492 (O: DS lmx2492, p3-9 and register map) | ADF4159 (O: DS adf4159, p4-5) |
|---|---|---|
| RF input | 0.5-14 GHz (tested to 13.5, 14 by characterization) | 0.5-13 GHz |
| Input level | -5 to +5 dBm specified; typical sensitivity about -26 to -30 dBm at 10-10.6 GHz (curve, fig 4, p7) | -10 to 0 dBm |
| Phase detector max | 200 MHz | 110 MHz |
| Normalized floor | -227 dBc/Hz | -224 integer, **-217 fractional** |
| Normalized 1/f (10 kHz, 1 GHz) | -120 dBc/Hz | -120 dBc/Hz |
| In-band floor at 10.25 GHz, 100 MHz PFD (calc) | -107 dBc/Hz | -97 (its own figure: -96 at 12 GHz, 50 kHz offset) |
| N minimum | 16 to 25 by modulator order | 23 |
| Charge pump | 3.1 mA, supply to 5.25 V (best 0.5-4.5 V out) | 4.8 mA, supply to 3.45 V |
| Reference | 600 MHz single-ended; 300 with doubler | 260 MHz; 50 with doubler |
| Supply | 3.15-3.45 V, 50 mA + 10 mA pump | 2.7-3.45 V 26 mA, plus 1.8 V 7.5 mA |
| Package, land | WQFN-24 4x4, Y | LFCSP-24 4x4, no |
| JLC | C2664952 (Q1, reel) **17**, $14.98; C2664080 13, $26.46; C2662837 7, $39.81 | C495333 **2176**, $8.97; C459155 103, $12.14 |
| Second source | DK LMX2492RTWT 84, $30.28 (+109 Rochester) | not checked |

**LMX2492 against LMX2491** (both sheets O): the 24 pin names and numbers are the same. The register tables, compared line by line by script, match in address, field and reset value (only typography and the reserved rows differ). Supply, pump, phase detector, noise and minimum-N figures are the same. Differences found: RF input 14 against 6.4 GHz; the LMX2492 sheet adds a 0.24 Vpp minimum reference level for a 30-100 MHz crystal oscillator, Q1 version only; Q1 is rated to 125 C, plain to 85 C. No ramp difference found.
ADF4169 (13.5 GHz): JLC stock 0.
LMX2491 (6.4 GHz; JLC C2651213, **37**, $6.98) becomes usable if the loop is closed on a VCO's half-frequency output or a 5 GHz VCO.

### 2a. VCO (all O; page 1 tables and page 2 curves)
| | HMC512LP5E | HMC530LP5E | HMC430LP4E, then doubled |
|---|---|---|---|
| Range | 9.6-10.8 GHz | 9.5-10.8 GHz | 5.0-5.5 GHz |
| Tuning for 10.0 GHz: -40/25/+85 C (curve) | 4.7 / 5.0 / 5.4 V | 4.9 / 5.2 / 5.6 V | 1.5 / 1.7 / 2.0 V (5.0 GHz) |
| Tuning for 10.5 GHz (curve) | 7.5 / 8.0 / 8.5 V | 7.7 / 8.1 / 8.6 V | 3.5 / 3.9 / 4.4 V (5.25 GHz) |
| Over 5 V needed? | **yes, about 9 V** | **yes, about 9 V** | **no** |
| Kvco across the sweep (curve) | 190 to 145 MHz/V | 205 to 155 MHz/V | 130 to 90; 260 to 180 after doubling |
| Noise at 100 kHz | -110 dBc/Hz | -110 | -103; **-97 at 10 GHz** (calc, +6 dB) |
| Noise at 1 MHz (curve) | about -135 | about -135 | about -126; **-120 at 10 GHz** |
| Output (curve, 25 C) | 9.5 falling to 7 dBm; +85 C about 5.5 at the top | about 12 dBm | about 2.5 dBm |
| Pushing | 30 MHz/V | 20 MHz/V | 12 MHz/V (24 doubled) |
| Other outputs | Fo/2 about +10 dBm, Fo/4 about -6.5 | Fo/2 about +12 dBm, Fo/4 about -6 | none |
| Supply | 5 V 330 mA (370 max) | 5 V 350 mA (390 max) | 3 V 27 mA |
| Thermal resistance | 23 C/W | 23 C/W | 482 C/W, 104 mW max at 85 C |
| Package, land | QFN-32 5x5, note | QFN-32 5x5, note | QFN-24 4x4, note |
| JLC | C706737 **0**; C17269927 0 | C1519698 **0**; C2650821 0 | C661862 **0** |
| Second source | DK 17, $51.33 | DK 24, $51.33 | DK 37, $29.99 (factory 426); Rochester 15,127, $15-19 (O, findchips) |

On HMC512/530 the divide-by-4 and Fo/2 stages switch off by leaving Vcc(Dig) or Vcc(Amp) open; the current saved is not given.
Out of band (O): HMC511 9.05-10.15 GHz, HMC513 10.43-11.46 GHz. HMC587 (5-10 GHz) and HMC733 (10-20 GHz) are wideband: -95 and -90 dBc/Hz at 100 kHz, tuning to 18 and 23 V. Synergy DXO10021022-5: guaranteed only 9700-10225 MHz, 0.5-15 V, 5 V 25 mA, 0 dBm, -78 dBc/Hz at 10 kHz (O).
Fairview FMVC019 10-11 GHz, 0-11 V, -72 dBc/Hz at 10 kHz (S; file saved, not read).
JLC keyword searches for these part families returned no in-band 10 GHz VCO in stock.

### 2b. Doublers, 5.0-5.25 in, 10.0-10.5 out
| | HMC368LP4E (O) | HMC369LP3E (O) | HMC561LP3E (O, table) | CY2-143+ passive (O) |
|---|---|---|---|---|
| Drive | 0 to +10 dBm (rated at +2) | -5 to +5 dBm | 0 to +6 dBm | +12 to +18 dBm |
| Output at 10-10.5 GHz | about 15.5 dBm (curve; 12 min) | about 2.3-3.5 dBm (curve; -1 min) | 14 dBm (11 min) | loss 12.3-14.3 dB |
| Fundamental | 18 dB down in table; curve near 28 dB at 10 GHz | 30 dBc | 15 dBc | 24-28 dBc |
| Third (15-15.75 GHz) | about 18 dB down | not given | 15 dBc | 34-50 dBc |
| Supply | 5 V 75 mA **and negative gates (-2 to 0 V)** | 5 V 46 mA, single | 5 V 98 mA and gate -1.2 to -2 V | none |
| Added noise, 100 kHz | -140 dBc/Hz | -142 | -139 | - |
| Package | QFN-24 4x4 | QFN-16 3x3 | QFN-16 3x3 | QFN-24 4x4 |
| JLC | C605262, C579541: 0 | C662573: 0 | C496517, C579560: 0 | **C5373217: 16, $8.96** |
| Second source | DK 7, $85.28 | not found | not checked | not checked |

HMC573LC3B (O): 8-22 GHz out, +12 dBm, needs -1.25 V gate; JLC 0. HMC576: output starts at 18 GHz, wrong band.

### 3. Power amplifier
Switch, filter and line loss between amplifier and jack is about 2 dB (1.15 + 0.4 + lines; my estimate), so 20-24 dBm at the jack is about 22-26 dBm at the amplifier.
| | QPA0813 (**data sheet not opened**) | HMC1082LP4E (O, p1-5) | QPA0812 (S; DK page O) | HMC608LC4 (O) | HMC451LP3E (O) | HMC441LP3E (O) |
|---|---|---|---|---|---|---|
| Band, GHz | 8-11 | 5.5-18 | 8.5-10.5 | 9.5-11.5 | 5-18 | 6.5-13.5 |
| Psat | 28.5 dBm | 26 (curve about 26 at 10 GHz) | 30.8 at +6 dBm in | 27.5 | 21 | 20 |
| P1dB | 19 (distributor's page) | 24 (21 min) | not found | 27 (23 min) | 19.5 | 18 |
| Gain | 19 dB | 22.5 dB | 34.4 dB | 29.5 dB | 18 dB | 14 dB |
| Supply, idle | 5 V, 140 mA (0.70 W) | 5 V, 220 mA (1.10 W) | 6 V, 156 mA (0.94 W) | 5 V, 310 mA (1.55 W) | 5 V, 120 mA (0.60 W) | 5 V, 90 mA (0.45 W) |
| PAE at Psat | **50 % at +16 dBm in** | 26 % | 48 % | 23 % (21 % curve at 10.3 GHz) | 18 % | 20 % |
| Supply power at Psat | 1.3 W (calc) | 1.5-1.75 W (curve, 300-350 mA, 12 GHz) | 2.5 W (calc) | 2.4 W (calc) | 0.7 W (calc) | 0.46 W (calc) |
| Heat at Psat | 0.67 W (calc) | about 1.1-1.2 W (curve, 10 GHz) | 1.3 W (calc) | 1.4-2.4 W, varies steeply with frequency and drive (curve) | 0.6 W (calc) | 0.37 W (calc) |
| At 24 dBm out | **not found** | about 235-240 mA, 1.2 W in, 0.95 W heat (curve, 12 GHz) | not found | about 20 % PAE or less | cannot | cannot |
| Negative gate | not found | **yes**, -2 to 0 V, set for 220 mA | yes, -5 to 0 V range (S) | **yes**, about -2.6 V | no | no (optional) |
| Enable | **yes, "fast RF on/off"** (O, page); speed not found; 3.5 mA max (S) | none; gate only | not found | Vpd pin: low-gain mode 22 dB, 67 mA | none | gate optional |
| Thermal resistance | not found; 2.8 W max (S) | 49.8 C/W | not found | 45 C/W | 78 C/W | 118 C/W |
| Detector | not found | yes | not found | no | no | no |
| Package | QFN 3x3 | QFN-24 4x4 | QFN-20 4x3 | ceramic 4x4 | QFN-16 3x3 | QFN-16 3x3 |
| JLC | not listed | **C662542: 4, $89.12** | C39560864: 0 | C662656: 0 | 0 | 0 |
| Second source | Qorvo store 40, $31.67; RFMW 38 (S) | DK 474, $104.23 | DK 500, $36.42 | not checked | DK 1075, $52.59 | DK 2029, $48.37 |

- QPA0813 figures: 8-11 GHz, 28.5 dBm, 50 % PAE, 19 dB, P1dB 19 dBm, 5 V 140 mA from rf-design.co.za (O). Its sheet is marked **Preliminary**, Rev A, 2025-06-11 (S). Second harmonic only -20 dBc at that drive (O), so the low-pass carries it.
- HMC1082 at 4 V: Psat about 24.5-25 dBm (curve).
- Bare-die HMC441 and HMC451 sheets show 1-2 dB more power than the packaged parts; use the LP3 sheets.
- AVA-183MP+ (O): P1dB 23.8 dBm at 10 GHz, 16.3 dB, **8 V 160 mA (190 mA at P1dB)**, -1.3 V gate: 1.3-1.5 W. JLC 0.
- Too large or out of band (O unless marked): HMC487 33 dBm, 7 V 1.3 A; HMC952 35 dBm, 6 V 1.4 A; PMA5-123-3W+ 35.7 dBm (S); HMC590/591 end at 9.5 GHz; HMC490 starts at 12 GHz. UMS CHA5266 is 10-16 GHz, 27 dBm, 5 V 320 mA (S).
- JLC stocks no packaged 23-27 dBm part for 10 GHz except the 4 HMC1082.

### 4. Driver and LO buffer
| | Gain at 10 GHz | P1dB at 10 GHz | Supply | Thermal | Package | JLC |
|---|---|---|---|---|---|---|
| AVA-183A+ (O) | 14 dB | 19 dBm (16 min) | 5 V 131 mA, single; built-in bias tee | 61 C/W | 3x3, land Y | **C2911574: 253, $8.24** |
| MAAM-011101 (O) | 16-19 dB (12 / 8 GHz) | 17-19 dBm (8 / 12 GHz) | 45 mA, needs a bias choke; 5 V in JLC listing | 40 C/W | 1.5x1.2 | C3189934: 100, $15.43 |
| HMC903LP3E (die sheet hmc903, O) | 19 dB | 16 dBm, Psat 18 | 3.5 V 90 mA, self-biased | LP3 not read | 3x3 | C661910: 475, $35.90 |
| PMA3-14LN+ (O) | 21.6 dB | 16.6 dBm | 6 V 67 mA | 53.9 C/W | 3x3 | C5373215: 2059, $16.99; **specified only to 10.0 GHz** |
| HMC441LP3E (O) | 14 dB | 18 dBm, Psat 20 | 5 V 90 mA | 118 C/W | 3x3 | 0 |
| GVA-123+ (O) | 12.5 dB | 7.4 dBm | 5 V 52 mA | 156 C/W | SOT-89 | 15; too weak here |

### 5. Digital step attenuator (31.5 dB in 0.5 dB steps)
| | PE43610 (O) | HMC424ALP3E (O) | ADRF5720 (O) | ADRF5730 (O) |
|---|---|---|---|---|
| Range | 9 kHz-13 GHz | 0.1-13 GHz | 9 kHz-40 GHz | 0.1-40 GHz |
| Loss at 10-10.5 GHz | 2.5 typ, 3.0 max | 3.9 typ, 4.4 max | 1.5-2.0 | 1.6-2.1 |
| Error | up to 1.0 dB + 4.5 % | 0.3 dB + 5 % | 0.2 dB + 1 % | 0.1 dB + 1 % |
| Speed | 330 ns switch, 500 ns settle | 50 ns | 8 us settle | 250 ns settle |
| Control | serial or parallel, 1.8 V logic; **wakes at 31.5 dB if LE is low** | 6 parallel lines **at 0 / -3 to -5 V** | SPI or parallel, CMOS | same |
| Supply | **single 2.3-5.5 V**, 0.17 mA | single **-3 to -5 V** | +3.3 and **-3.3 V** | +3.3 and **-3.3 V** |
| RF power | 28 dBm CW | P0.1dB 22 dBm | 27 dBm | 27 dBm |
| Package | LGA-24 4x4 | LFCSP-16 3x3 | LGA-24 4x4 | LGA-24 4x4 |
| JLC | C37909260: 0 | C579544, C662588: 0 | 0 | 0 |
| Second source | DK 3246, $30.79 | not checked | not checked | not checked |

F1951/F1956/F1912 stop at 4-6 GHz by listing. HMC425A stops at 8 GHz. ADRF5731 is 2 dB steps: C659637, 14, $134.64.

### 6. Transmit switch (three or more throws)
| | ADRF5040 SP4T (O, p1, 3, 8) | HMC641ALP4E SP4T (O, p3-4) | MASW-003103 SP3T PIN (O) |
|---|---|---|---|
| Range | 9 kHz-12 GHz | 0.1-20 GHz | 50 MHz-20 GHz |
| Loss | about 1.15 dB at 10.5 GHz, 25 C; about 1.5 at 85 C (curves) | 2.0 typ, 3.2 max | 0.8 typ, 1.1 max at 13 GHz |
| Isolation | 29 dB to 10 GHz worst path; about 28 at 10.5 (curve); 20 at 12 | 42 typ, 30 min | 40 typ at 13 GHz |
| Return loss | 13.5 dB to 10 GHz, 8 dB to 12 | 18 dB | 22 dB |
| P0.1dB / power | 34 dBm / 33 dBm through, 27 dBm into an off port, **27 dBm hot switching** (ratings at 2 GHz) | P1dB 24; 26.5 dBm absolute max: **not enough** | 36 dBm (2 GHz); 28 dBm CW at 20 GHz, 85 C |
| Speed | 1.3 us edge, 3.5 us on/off, 7-9 us settled | 100 ns | 75 ns |
| Control | 2 lines, CMOS | 2 lines, negative | bias currents, both polarities, one per arm |
| Supply | +3.3 and **-3.3 V**, 0.02 mA each | -3 to -5 V | driver needed |
| Package | LFCSP-24 4x4 | LFCSP-24 4x4 | bare surface-mount chip |
| JLC | **C481900: 613, $13.02** | C662669: 5, $94.01; C605643: 3, $79.76 | C3303576: 3, $49.05 |
| Second source | DK 3647, $35.60 | not checked | not checked |

PE42524, PE42525 and PE426525 are two-throw flip-chip dies; PE42545 is a four-throw flip-chip die needing -3.3 V (O). PE42441 and PE42562 stop at 8 GHz (listing).

### 7. Filters (all O)
| | Type | Loss at 10-10.5 GHz | 20-21 GHz | 30-31.5 GHz | Power | Size | JLC |
|---|---|---|---|---|---|---|---|
| **BFCN-1052+** | band-pass 9.7-11.95 GHz | 1.3 dB typ; 3.0 max in band | 28 typ, 20 min | **25 typ** (28.5-44 GHz) | 2 W | 1206 | C2912217: 24, $7.43 |
| **LFCW-143+** | low-pass to 14 GHz | 0.40 dB at 10 GHz | **38 / 36 dB** | no data above 26.5 GHz (34 there) | 2.5 W | 0603 | C4980675: 9, $5.37 |
| LFCN-113+ | low-pass to 11 GHz | 0.97 dB at 10.05 GHz | 36 dB at 20 GHz; no data above | none | 8 W | 1206 | C4989856: 20, $2.15 |
| LFCN-123+ | low-pass to 12 GHz | 1.07 dB at 10.07 GHz | 40 dB at 20 GHz; no data above | none | 8 W | 1206 | C4989807: 64, $2.89 |
| B102MC1S (Knowles) | band-pass 10.0-10.5 GHz | 2.0 typ, 2.5 max | rejection given 11.35-16.5 GHz only | none | 5 W | 11.4x5.1 mm | not in stock; DK 0, $166 |
| B100MC5S (Knowles) | band-pass 9.5-10.5 GHz | 2.0 typ, 2.5 max | 40 dB to 20.0 GHz | none | TBD | 10.2x3.8 mm | C1235346: 0 |

- BFCN-1052+ also rejects 53 dB at 5 GHz (doubler leak-through), but at 15 GHz 43 dB and at 13 GHz only 13 dB.
- LFCW-1062+, -1142+ and -133+ have specified stopbands ending near 15-17 GHz: they do not cover the second harmonic by specification.
- Mini-Circuits sheets carry a land pattern (PL- number).

### 8. Coupler and splitter
| | What | Figures | Stock |
|---|---|---|---|
| Knowles FPC06074 | 10 dB coupler, 8-12 GHz, 4.3x2.0 mm | S only | Mouser 81 (S); JLC not listed |
| TTM XMC0812F1-20G | 20 dB coupler, 8-12 GHz | loss < 0.5 dB, directivity > 20 dB (S) | JLC not listed; price not found |
| EP2C+ | 2-way, 1.8-12.5 GHz | 1.8 dB typ above 3 (2.1 max), 17 dB isolation, 0.7 dB / 11 deg unbalance, 1.85 W, 4x4 mm (O) | **C3154934: 42, $10.20** |
| EP2K+ | 2-way, 5-20 GHz | listing only: 2.1 dB, 22 dB | C3154931: 6, $29.17 |
| EP2K1+ | 2-way, 2-26.5 GHz | 1.1 dB to 10 GHz, 1.7 above; 20-22 dB isolation (O) | not found at JLC |
Printed couplers and Wilkinson dividers are common at 10 GHz (**M**).

### What I would look at first (observations, not decisions)
1. PLL: LMX2492 keeps the LMX2491 pinout and registers and is 10 dB quieter than ADF4159 in fractional mode; JLC holds 37 LMX2492 in all against 2279 ADF4159.
2. VCO: HMC530 has more and flatter output than HMC512 at the same price and noise. Both need about 9 V of tuning and 1.7 W. HMC430 plus a doubler tunes under 5 V and saves over 1 W, but is about 13 dB noisier at 100 kHz and 15 dB at 1 MHz.
   Both 10 GHz VCOs give Fo/2 at about +10 dBm, inside LMX2491's range.
3. Amplifier: QPA0813 is the only part found of the class asked for; its data sheet must be read before anything rests on it. HMC1082 is the documented alternative at three times the price.
4. Driver / LO buffer: AVA-183A+, 253 in stock, single 5 V. QPA0813 wants +16 dBm in, which it can typically give (19 dBm typ, 16 min at 1 dB compression).
5. Attenuator: PE43610, single supply and wakes at full attenuation, like the PE43711; consigned.
6. Switch: ADRF5040, 613 in stock; needs a small -3.3 V, and settles in 7-9 us.
7. Filters: LFCW-143+ after the amplifier for the second harmonic; BFCN-1052+ where the third matters. JLC stock of both is small.
8. Coupler: printed, or the two chip couplers once their sheets are read.
No JLC stock at all: VCO, active doubler, QPA0813, PE43610.

### Not found or not read
- **QPA0813 data sheet**: qorvo.com answered 429 every time, Mouser served a web page instead of the PDF, RFMW and the Qorvo store 403. Unknown: gate bias, enable speed, thermal resistance, land pattern, current at 22-26 dBm out. **A person can open it in a browser.**
- QPA0812 data sheet: same obstacle. It lists -5 to 0 V gate and 6 V (S).
- Current of HMC512/530 with dividers off. Amplifier curves for HMC1082 at 10 GHz (12 GHz used; dissipation curve is at 10 GHz).
- LFCW-143+ and LFCN-1x3+ at 30-31.5 GHz; HMC369 third harmonic.
- Crystek, Z-Communications, MACOM and Mini-Circuits VCO catalogues: one search found nothing in band; the catalogues themselves were not gone through. Guerrilla RF and Microchip amplifiers: same.
- FPC06074 and XMC0812F1-20G data sheets. DigiKey/Mouser for the parts marked "not checked".

### Files
Several dozen data sheets were added under datasheets/ (git-ignored), some for parts ruled out above. No other file of the repository was changed.

### Sources
- O: https://www.ti.com/lit/ds/symlink/lmx2492.pdf
- O: https://www.analog.com/media/en/technical-documentation/data-sheets/NAME.pdf, NAME = hmc512, hmc511, hmc530, hmc513, hmc430, hmc587, hmc733, hmc368, hmc369, hmc576, hmc573, hmc561, hmc441, hmc441lp3e, hmc451, hmc451lp3, hmc608, hmc1082, hmc487, hmc952, hmc590, hmc591, hmc490, hmc424alp3e, adrf5720, adrf5730, adrf5040, hmc641alp4e (adf4159, lmx2491 and hmc903 were already in datasheets/)
- O: https://www.psemi.com/pdf/datasheets/peNNNNNds.pdf, NNNNN = 43610, 42524, 42525, 42545, 426525
- O: https://www.minicircuits.com/pdfs/ AVA-183MP+, PMA3-14LN+, CY2-143+, EP2C+, EP2K1+, BFCN-1052+ (.pdf)
- O: https://www.lcsc.com/datasheet/CODE.pdf for C2911574, C5445200, C3189934, C4989807, C4989856, C4980675, C6217524, C5663971, C4980550, C3303576, C3155368, C1235346
- O: https://synergymwave.com/products/vco/datasheet/DXO10021022-5.pdf
- O: https://rf-design.co.za/?p=27711 ; https://www.incbtech.com/new-component/28131-qorvo-qpa0813-0-5w-x-band-driver-amplifier.html
- O: https://www.findchips.com/search/HMC430LP4E
- O: digikey.com/en/products/detail/... : LMX2492RTWT/4876345, HMC530LP5E/3985004, HMC512LP5E/5359965, HMC430LP4E/5359936, HMC368LP4E/5359927, HMC1082LP4E/4476104, HMC441LP3E/5359946, HMC451LP3E/5359948, ADRF5040BCPZ-R7/7732409, QPA0812TR7/25855603, PE43610A-X/22251085 (es page), B102MC1S/11481543
- O: JLCPCB parts API through tools/jlc_api.py
- S: https://www.qorvo.com/products/p/QPA0813 , https://www.qorvo.com/products/p/QPA0812 , https://store.qorvo.com/ProductDetail/QPA0813-Qorvo/862832/ , https://rfmw.com/products/detail/qpa0813-qorvo/862832/ , https://www.mouser.lt/pdfDocs/QPA0813DataSheet.pdf , https://www.mouser.com/en/new/qorvo/qorvo-qpa0813-amplifier/ , https://eu.mouser.com/en/new/qorvo/qorvo-qpa0812-power-amplifiers/
- S: https://www.fairviewmicrowave.com/content/dam/infinite-electronics/product-assets/fairview-microwave/product-datasheets/FMVC019.pdf , https://minicircuits.com/pdfs/PMA5-123-3W+.pdf , https://shop.richardsonrfpd.com/docs/rfpd/UMS_Selection_Guide.pdf
- S: https://everythingrf.com/products/directional-couplers/ttm-technologies/45-1726-xmc0812f1-20g , https://www.mouser.in/en/c/passive-components/filters/?series=FPC


---

# The receive side, connectors and boards

**Marks.** [O] opened: read in the data sheet or page (file, page). [S] search-result text only. [M] memory. [C] my own calculation.
**JLC** = JLCPCB parts API, queried today: code, stock, price at 10. **DK** = DigiKey product page read today by a fetch tool that summarizes the page: stock, price at 1.
Data sheets are in `datasheets/`; the file name is in the last column.
**Land patterns** seen in the sheet: HMC908A p23 (layout section), HMC8191 p43, LTC5552 p17, B102MC1S, B100MC5S, 132322, 901-10510-2, SMP-MSLD-PCE-5T. For every other part I did not confirm one: look at its drawing.

### Main findings
- **Complete I/Q receivers with their own LNA exist for this band and reach DC**: HMC908A (9-12 GHz) and HMC1113 (10-16 GHz). About 2 dB noise figure, LO of 0 to +6 dBm. HMC908A's sheet shows gain and image rejection flat **from 1 Hz to 100 MHz at LO = 10.5 GHz**. Neither is in stock at JLC.
- **No data sheet opened gives noise at an IF of 100 kHz to 1 MHz**, so it is unknown for every candidate. The lowest claim is Marki's, above 5 MHz.
- **LTC5549 and LTC5553 are ruled out**: IF starts at 500 MHz. Their sisters **LTC5548 and LTC5552 go to DC**, differential, with 0 dBm LO.
- **HMC6147A and HMC977 are the wrong band** (37-44 GHz; tables at 20 GHz and up). HMC951B stops at 8.6 GHz, LTC5594 at 9 GHz.
- **Amphenol 132322 is drawn as DC-18 GHz, VSWR 1.3 max** [O].
- **JLCPCB's Rogers and PTFE are two-layer only**; I found no hybrid or low-loss multilayer.

### 1. Low-noise amplifiers
All are matched to 50 ohm inside unless said.

| part | range GHz | NF dB | gain dB | out P1dB / OIP3 dBm | supply | package | JLC | second source | read |
|---|---|---|---|---|---|---|---|---|---|
| **HMC903LP3E** | 6-18 | 1.6 typ, 2.1 max | 19 | 16 / 27 | 3.5 V 90 mA, self-biased | QFN-16 3x3 | C661910: **475**, $35.90 | DK 301, $69.81 | [O] hmc903 p3 |
| **ADL8107** | 6-18 (table 7-16) | 1.3 | 24 (21.5 min) | 18.5 / 29 | 5 V 90 mA | LFCSP-8 2x2 | C3190099: 0 (its $9.01 is probably stale) | DK 798, $124.84 | [O] adl8107 p3 |
| **PMA-183PLN+** | 6-18 | 1.3 at 10 GHz | 26.3 (19 min) | 8.6 / 22 | 2.6 V 57 mA | 3.5x2.5, 16 pad | C3188145: 0, $28.82 | DK 491, $37.30 | [O] pma-183pln p2 |
| **PMA3-14LN+** | 0.05-10, **ends at our lower edge** | 2.1 at 10 GHz | 21.6 at 10 GHz | 16.6 / 26 at 10 GHz | 6 V 90 mA (current from JLC) | 3x3, 12 pad | C5373215: **2059**, $16.99 | not read | [O] pma3-14ln p2 |
| HMC564LC4 | 7-13.5 | 1.8 | 17 | 12 / 24 | 3 V 51 mA | 4x4 ceramic | 0 | DK 0 (500 due 2027-05), $67.67; Newark 110 (reel), $70.65 | [O] hmc564 p1 |
| HMC516LC5 | 9-18 | 2.0 (2.5 max) | 20 | 13 / 25 | 3 V 65 mA | 5x5 | 0 | Newark 306 (reel), $95.79 | [O] hmc516 p1 |
| HMC565LC5 | 6-20 | 2.5 | 21 | 10 / 20 | 3 V 53 mA | 5x5 | 0 | - | [O] hmc565 p1 |
| HMC963LC4 | 6-26.5 | 2.5 | 22 | 10 / 18 | 3.5 V 45 mA | 4x4 | C661765: 78, $81.47 | - | [O] hmc963 p1 |
| HMC902LP3E | 5-11 | 1.8, 2.2 max | 19.5 (17 min) | 16 / 28 | 3.5 V 80 mA | QFN-16 3x3 | C661909: 21, $42.59 | - | [O] hmc902 p3 |
| CMD319C3 | 8-12 | under 0.92 | not found | not found | not found | 3x3 | 0, $137.61 | - | [S] brochure |

- Input P1dB is roughly output P1dB minus gain plus 1: HMC903 about -2 dBm, ADL8107 about -4.5, PMA-183PLN about -17, PMA3-14LN about -4 [C].
- **Discrete devices need a matching and bias design of their own, and all show stock 0 at JLC**: CE3512K2 (C146230), CE3520K3 (C3288015), NE3515S02 (C3277290), NE3503M04 (C5686361), BFU910F (C515502). BFP840FESD has 1. No data sheets opened.
- PMA3-153LN+, CMD270, CMD328, CMD157, CMD185: not listed at JLC. MAAL-011111 is 22-38 GHz; MAAL-011078 and -011134 are sub-6 GHz-class parts. Guerrilla RF: only GRF2505 (4-6 GHz) appeared.

### 2. Down-conversion to I and Q at zero IF

#### 2a. I/Q parts
| part | RF GHz | IF | gain | NF dB | LO needed | LO-RF / LO-IF dB | in P1dB dBm | I/Q balance | supply | price, stock | read |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **HMC908ALC5** (LNA + LO amp) | 9-12 | **DC-3.5 GHz** | +11 (8 min) | 2 typ, 3.5 max | **-4 to +6, 0 nom** | 46 / 26 | **-8** | +-1 dB, +-6 deg typ | LNA 3 V 53 mA; LO amp 5 V 100 mA (125 max) | JLC 0 (C605585; C1518926 $29.16); DK 0, 25 due 2027-04-15, $112.15; Rochester 8, $78.65 at 25 | [O] hmc908a p1, 3, 5, 6, 25 |
| **HMC1113LP5E** (LNA + LO amp) | 10-16 | **DC-3.5 GHz** | +12 (9 min) | 1.8 typ, 2.5 max | 2-6 plotted, 6 in table | 45 / 22 | **-7** | +-1 dB, +-6 deg typ; at 10.0-10.5 GHz about +0.5 dB, within 4 deg (p4 curves) | LNA 3 V 60 mA; LO amp 4 V 100 mA | JLC 0 (C496515, $53.09); DK 168 (reel type), $99.82; Newark 10, $106.81 | [O] hmc1113 p1, 4, pin table |
| **HMC1056LP4BE** (passive) | 8-12 | DC-4 GHz | -8 (-11 max) | not in table | **+10** | 40 / 40 | plotted, not read | +0.5 dB, +2.5 deg (8-10 GHz); +1.5, -2.5 (10-12) | none | JLC 0 (C662537, $35.92); **DK 2191, $53.04** | [O] hmc1056 p1 |
| **HMC521ALC4** (passive) | 8.5-13.5 | DC-3.5 GHz | -9 (-9.5) | 14 (10 in the 10.5-11.7 table), with LO amp | **+15** in the table (11-19 plotted) | 39 / 18.5 | 7.5 | 0.1 dB, 6.5 deg | none | JLC 0, $56-60 | [O] hmc521a p1, 3, 5 |
| HMC520ALC4 | 6-10, **ends at our edge** | DC-3.5 GHz | -8 | 8.5 | **+15** | 43 / 25 | 10.5 | 0.3 dB, 5 deg | none | JLC 0, $35-68 | [O] hmc520a p3 |
| HMC8191LC4 | 6-26.5 | DC-5 GHz | -9 | 9 SSB | **+18** | 40 / 40 | 15 | +-0.5 dB, +-5 deg | none | JLC not listed | [O] hmc8191 p1, 3 |
| Marki MMIQ-0416LSM-2 | 4-16 | 0-6 GHz | -12 per port | 12, IF up to 0.2 GHz | **+13** (7-16) | 51 / 39 | 7.3 | 0.5 dB, 2 deg | none | no price shown | [O] web data sheet |
| CMD183C4 | 7.5-13 | DC-4.5 GHz | -5.5 | 18 (labels ambiguous) | +15 | 43 / 23 | unclear | - | none | not listed at JLC | [S] |

- **The DC limit, in words.** HMC908A: IF pins must not source or sink more than 5 mA (p5). HMC1113 and HMC1056: 3 mA. HMC521A: 2 mA.
- **Only HMC908A shows it as a curve**: p25, fig. 83, gain about 10 dB and image rejection about 23 dB, flat from 1 Hz to 100 MHz, LO 10.5 GHz at 0 dBm. The others claim "DC"; their tables are taken at 100 or 500 MHz IF.
- Noise figures in these tables are measured as image-reject mixers with an external IF hybrid. One of I or Q alone is about 3 dB worse, the same bookkeeping as the C-band review [C].
- HMC1113's noise figure against IF (p4) is given for 500, 1800 and 3500 MHz only.
- HMC908A's sheet does not quite agree with itself: figs. 72-75 (p19) show 2 dB of amplitude imbalance near zero IF for the lower sideband, more than the +-1 dB of the table.
- **Ruled out:** HMC6147A (37-44 GHz), HMC977 (20 GHz up), HMC951B (5.6-8.6), HMC8193 (2.5-8.5, from the JLC line), LTC5594 (0.3-9 GHz; the only one with a DC-offset specification and trim: 19 mV unadjusted, +-75 mV range, p4). ADMV1009 to 1012 are listed at JLC, stock 0, not opened.

#### 2b. Single double-balanced mixers
| part | RF GHz | IF port | loss dB | NF dB | LO dBm | LO-RF / LO-IF | in P1dB dBm | supply | JLC | DK / other | read |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **LTC5552** | 3-20 | **DC-6 GHz, differential** | 8.0 at 10 GHz | 9.8 SSB at 10 GHz | **0** (-6 to +6) | leakage under -24 / -19 dBm | 14.6 at 10 GHz | 3.3 V 132 mA | C580930: 1, $57.13 | DK 3583, $67.00; Newark 632, $68.61 | [O] 5552f p1-3 |
| **LTC5548** | 2-14 | **DC-6 GHz, differential** | 8.5 at 9, 10.2 at 12 GHz | 9.6 at 8.5 GHz | 0; **a doubler can take half-frequency LO** | under -25 / -26 dBm | 15.2 at 5.8 GHz | 3.3 V 120 mA (136 doubling) | C688669: 3, $57.31 | - | [O] 5548f p1-3 |
| **MDB-24H+** | 5-21.5 | DC-5 GHz | 7.9 at 15 GHz | 6.9 at 5 GHz | **+15** | 35 / 44 at 15 GHz | 10 | none | **C2911575: 95, $12.75** | - | [O] mdb-24h p1-2 |
| HMC220BMS8GE | 5-12 | DC-4 GHz, DC-coupled | 9.5 (LO 10); 9 (LO 13) | 9.5; 9 | +7 to +13 | 40 / 38 | 9.5; 11 | none | C1526040: 8, $40.12 | - | [O] hmc220b p3, 5 |
| HMC553ALC3B | 6-14 | DC-5 GHz, DC-coupled | 7 (6-11 GHz) | 8.5 | +13 (9-15) | 36 / 32 | 9.5 | none | 0, $47-63 | - | [O] hmc553a p3, 5 |
| HMC412BMS8GE | 8-16 | DC-2.5 GHz | 8 | 8 SSB | +13 | 44 / 38 | 10 | none | 0, $13.41 (C579543) | - | [O] hmc412b p1 |
| HMC787ALC3B | 3-10, **ends at our edge** | DC-4 GHz | 9 | 9 | **+17** | 47 / 42 | 15 | none | C662744: 19, $41.49 | - | [O] hmc787a p3 |
| SIM-24MH+ | 7.3-20 | DC-7.5 GHz | 5.7 | - | +13 | 36 / - | 9 | none | C3176637: 2, $24.72 | - | [O] sim-24mh p1 |
| LTC5549 | 2-14 | **0.5-6 GHz: no** | 9.4 at 9 GHz | 10.4 | 0 | | | | 60 | | [O] 5549fa p1-3 |
| LTC5553 | 3-20 | **above 500 MHz only: no** | | | | | | | 0 | | [O] 5552f p1 |

HMC554A starts at 10 GHz (loss 8.5, LO +13, P1dB 10, IF DC-6 GHz; JLC 0) [O] hmc554a p3. MAMX-011035 5.5-19 GHz, IF DC-6 GHz, LO +15, loss 6 (JLC 0) [O].

#### 2c. Noise near DC
- **Nothing measured was found for any part above.** Marki says noise figure is within 0.5 dB of conversion loss "for IF above 5 MHz", and is silent below [O].
- HP Application Note 956-3, fig. 1 (silicon Schottky diodes at 1 mA) [O]: the X-band passivated n-type mixer diode is about 30 dB over thermal at 100 Hz, about 10 at 10 kHz, **about 3 at 100 kHz and near 0 at 1 MHz**. The low-noise mesh type is near 0 by 10 kHz.
- GaAs pHEMT has the higher corner of the technologies compared in a Custom MMIC article [S]; one glossary gives 100 kHz-1 MHz in one place and 10-100 MHz in another, so it settles nothing [S].
- Not found: the diode or FET process of each mixer core as it bears on this. A bench check of one evaluation board from 50 kHz to 5 MHz would answer it.
- DC offset: no figure for any 10 GHz candidate. What bears on it is the LO-to-RF isolation in the tables.

### 3. LO distribution
| part | what | figures | JLC | read |
|---|---|---|---|---|
| **EP2K+** | 2-way splitter, 5-20 GHz | 1.7 dB over 3 (10-18 GHz; 1.1 for 5-10), isolation 20, balance 0.1 dB / 3.7 deg | C3154931: 6, $29.17 | [O] ep2k p2 |
| **EP2C+** | 2-way splitter, 1.8-12.5 GHz | 1.8 dB over 3, isolation 17, balance **0.7 dB / 11 deg** (8.5-12.5 GHz) | C3154934: 42, $10.20 | [O] ep2c p2 |
| Marki MQH-0612CSP3 | 90 deg hybrid, 6-12 GHz | 0.5 dB, 0.5 deg, isolation 27, loss 0.6 [S]; 3.5x3.5 mm | not listed; no price | [O] product page |
| TTM XMC0812F1-03G | 90 deg hybrid, 8-12 GHz | loss under 0.5, isolation over 20 | not listed | [S]; page refused |
| Mini-Circuits EPQ-133+ | 90 deg hybrid, 7-12.5 GHz | - | C34361421: 0, $11.60 | [S] |
| MAAM-011101 | driver, 4-20 GHz | P1dB +19 at 12 GHz, NF 4, 5-12 V, 45 mA (at 8 V) | C3189934: **100**, $15.43 | [O] maam-011101 p1-2 |
| GVA-123+ | driver, to 12 GHz | P1dB 13.4 **at 6 GHz**, 5 V 52 mA | C5445200: 15, $7.21 | [O] gva-123 p2 |
| HMC441 | driver, 7-15.5 GHz | 8-12.5 GHz: gain 16.5 (14 min), P1dB 18.5 (16 min), Psat 21, NF 4.5, 5 V 90 mA | not listed | [O] hmc441 p1 |

QCS-722+ and QCS-83+ (JLC, 4 and 7 in stock) stop near 7 and 8 GHz. No Xinger part reaching 10.5 GHz was confirmed.

### 4. Receive filter and ESD
| filter | passband GHz | loss dB | 5-6 GHz | 9.3-9.5 | 11.7-12.7 | 20-21 | size | stock, price | read |
|---|---|---|---|---|---|---|---|---|---|
| **Knowles B102MC1S** | **10.0-10.5** | 2.0, 2.5 max | 50 typ, 40 min (DC-8.85) | not specified; **typical curve about 32 at 9.3, 19 at 9.5** (p2, by eye) | 40 (11.35-16.5) | **not specified over 16.5**; the curve rises to about -35 near 17-18 | 11.4x5.1x2.6 mm | JLC not listed; a DigiKey $102.74 line may be this part [S] | [O] b102mc1s p1-2 |
| Knowles B100MC5S | 9.5-10.5 | 2.0, 2.5 max | 50 typ (DC-8.25) | about none | 40 (11.75-20) | 40 to 20 GHz | 10.2x3.8x2.5; layout given | JLC 0, $25.51 | [O] b100mc5s p1-2 |
| **BFHK-9901+** | 8.6-10.9 | 3.0 typ, 4.2 max; table 1.9 at 9.7, 2.75 at 10.9 | 88.8 at 5.5 | **none** | 32 at 12.0, 79 at 13.0 | 106 at 20 | 4.5x3.2 mm | JLC 0; DK 31, $30.11 | [O] bfhk-9901 p2-3 |
| BFHKI-9901+ | 8.6-10.9 | 3.7 typ | 65 typ, 55 min (to 5.8) | none | 35 typ in the upper stopband | about 35 | 4.95x3.65 | JLC 0, $41.21 | [O] |
| **BFCN-1052+** | 9.7-11.95 | 1.5 typ | 38 typ, 30 min (DC-8.1) | skirt | **passes 11.7-11.95**; 28 only from 14 | 28 | 3.2x1.6 | C2912217: 24, $7.43 | [O] bfcn-1052 |
| HFCN-9700+ (high-pass) | 9.7-17 | 1.98 at 9.7, 1.21 at 11.5 | 44 at 5.5 | 3.9 at 9.1 | none | none | 3.2x1.6 | C4989969: 54, $4.39 | [O] hfcn-9700 |

**No chip filter found has a specified rejection at 9.3-9.5 GHz (marine radar); only B102MC1S shows a useful one, on its typical curve.** Its fixture was 10 mil RO4350B, not FR-4. Knowles B099NC4S (9-11.25) and B105MB5S (10-11.2): JLC 0.

| ESD part | C | loss at 10 GHz | JLC | read |
|---|---|---|---|---|
| PESD5V0R1BSF | 0.10 typ, 0.15 max | about 0.2-0.3 dB (fig. 6, by eye) | C461221: 338k, $0.018 | [O] p5 |
| TPD1E0B04DPLR | 0.13 typ, 0.15 max | about 0.5 dB (fig. 10, by eye) | C913830: 14k, $0.21 | [O] p6-7 |
| PGB1010402KR (polymer) | 0.04 (JLC) | not given | C10676: 79k, $0.041 | sheet saved, value not verified |
| ESD8011MUT5G | 0.10 typ, 0.20 max at 1 MHz | - | C462721: 5.8k, $0.106 | [O] |

0.1 pF is 152 ohm of reactance at 10.5 GHz: 16 dB return loss untuned, 0.12 dB of mismatch [C].

### 5. Calibration chopper switch
| part | GHz | loss / isolation at 10 GHz | on-off | settling to 0.1 dB | supplies | stock, price | read |
|---|---|---|---|---|---|---|---|
| **ADRF5020** (silicon) | 0.1-30 | 1.2 / 65 | 10 ns | **15 ns** | +3.3 to 5 and -2.5 V; CMOS control | JLC 0; DK 4901, $144.67 | [O] adrf5020 p3-4 |
| ADRF5024 (silicon) | 0.1-44 | about 35 dB isolation | 10 | 17 | +-3.3 V | JLC 0, $95 | [O] adrf5024 p1, 3 |
| HMC232A (GaAs) | 0.1-12 | under 2.5 / 45 at 12 | 25 | not given | control 0 and -3 to -7 V | JLC 0; DK 1541, $90.09 | [O] hmc232a p1, 3 |
| HMC347B | 0.1-20 | 1.6 / 52 | 10 | not given | 0 / -5 V control. **The B sheet is a bare chip**; packaged HMC347ALP3E is another sheet | - | [O] hmc347b p1, 3 |
| MASW-008322 | DC-20 | 1.9 / 40 at 20 GHz | 12 | **1 us** | 0 / -5 V | C3304131: 1, $24.15 | [O] p1-2 |
| CMD196C3 | DC-18 | - | 11 / 4 ns | - | - | not listed at JLC | [S] |
| ADRF5019 | 0.1-13 | 0.8 / 45 at 8 | 150 | **300 ns** | +3.3, -2.5 V | C659612: 10, $14.91 | [O] p1, 3 |
| PE42520C | to 13 | 1.2 / 20 (10-12 GHz) | **5.5 us** | 15 us (to 0.05 dB) | 2.3-5.5 V | C500478: 14, $8.27 | [O] |
| PE42522 | to 26.5 | 1.7 / - | **3 us** | 7 us | same | 3, $32.82 | [O] p3-6 |

- The first five and CMD196C3 switch in under 100 ns; only ADRF5020 and ADRF5024 **state settling** under 100 ns.
- **No video-feedthrough figure was found** in any sheet by text search.
- None of the fast ones runs from a single positive supply with positive control.
- CMD195C3 is discontinued; last orders closed 2026-04-30 [S].

### 6. Connectors and cables
| part | what | rating | JLC | DK | read |
|---|---|---|---|---|---|
| **Amphenol 132322** | SMA end launch, for 1.57 mm board, 0.76 mm pin | **DC-18 GHz, VSWR 1.3 max** | 1 in stock (docs/PARTS.md) | 2918, $10.50 | [O] drawing rev D, **in BenchRF/datasheets, not DroneSAR's** |
| **Amphenol 901-10510-2** | SMA high-frequency end launch, 0.25 mm pin, legs through the board | 0-26.5 GHz; VSWR 1.05+0.02f max to 18 GHz (1.26 at 10.5) | C3172623: **1709**, $6.22 | not read | [O] drawing with footprint |
| Molex 73251-1350 | SMA | 18 GHz | C3175073: 3931, $3.03 | - | JLC line only; mounting style unknown |
| HL-SMA-KHD4 | vertical through-hole SMA | DC-18 GHz | C19712118: 134, $2.46 | - | [O] drawing |
| **Amphenol SMP-MSLD-PCE-5T** | SMP edge mount, limited detent, body 4 mm high, 7.4 mm long | DC-26.5 GHz; VSWR 1.22 max, 6-18 GHz | C6297051: **943**, $4.57 | - | [O] drawing with layout |
| Rosenberger 19S101-40ML5 | SMP | 26.5 GHz | C6073316: 675, $5.84 | - | JLC line only |

- A DigiKey search result calls 901-10510-2 right-angle. The drawing title is "High freq end launch SMA jack assembly".
- SMPM: families quoted to 65 GHz [S]; no price or mated height for a board part, none at JLC.
- **Cable**: Mini-Circuits 086-6SM+, 6 in (152 mm) hand-formable, SMA both ends: 0.57-0.66 dB at 16.5-18 GHz [S], so roughly 0.4-0.5 dB at 10.5 GHz [C]. $19.39 (Octopart) [S].

### 7. Board materials

#### 7a. The head: FR-4 multilayer
| outer prepreg | thickness mm | JLC's Dk | 50 ohm microstrip width mm [C] | loss at 10.25 GHz, dB/mm [C] | at 5.8 GHz [C] |
|---|---|---|---|---|---|
| **7628** | 0.2104 | 4.4 | 0.37 | **0.050** (0.063 if Df is 0.025) | 0.032 |
| 2116 | 0.127 | 4.16 | 0.22 | 0.065 | 0.043 |
| 3313 | 0.0994 | 4.1 | 0.17 | 0.076 | 0.051 |
| 1080 | 0.0764 | 3.91 | 0.13 | 0.092 | 0.063 |
| for scale: OSH Park FR408HR | 0.200 | 3.61 | 0.41 | 0.035 (Df 0.0095 [M]) | 0.023 |
| for scale: RO4350B | 0.508 | 3.66 | 1.07 | 0.013 | 0.009 |

- Dk and thickness: jlcpcb.com/impedance [O]. JLCPCB's pages disagree: another gives 7628 as 4.6 (reported in JITX's source [O]).
- **Loss is my closed-form estimate**: plain microstrip, no solder mask, 1.5 um roughness (assumed), smooth-copper loss x1.9. The existing coplanar line is 0.32 mm wide with 0.25 mm gaps and the project carries 0.027 dB/mm at 6 GHz, where this method gives 0.032. **Good to perhaps 30 %.**
- **Thinner prepreg is lossier**, because the line narrows and copper loss dominates.
- JLCPCB states no Df on its impedance page. JITX uses 0.0168, labelled 1 GHz, an average from a GitHub issue I could not open. JLCPCB's blog says 0.017-0.025 at 10 GHz for standard FR-4 [S].
- Laminate brands named on JLCPCB pages: Nan Ya, KB, Shengyi [O]. NP-155F at 1 GHz: Dk 4.3-4.5, Df 0.013-0.016, from a reseller's page [S].
- **No measurement of these exact stack-ups at 10 GHz was found.** Nearest: a 2018 ring-resonator log on Hackaday.io, 1.6 mm FR-4, usable to about 13 GHz, permittivity above 4.4, no loss given; the page does not name the fab [O].
- **No low-loss or hybrid multilayer**: the capabilities page lists none, high-frequency boards are two-layer only [O]. A customer's hybrid question on their site showed no official answer [S].
- The home page announces that **epoxy-filled and capped vias are suspended for 2- and 4-layer boards**, with changed multilayer lead times [O]. Six layers are not named; an August notice titled "Temporary Adjustments for Resin Plugging Process & 6+ Layer PCB Orders" could not be opened. **The present head relies on vias in pads.**

#### 7b. Antennas: two-layer microwave laminates at JLCPCB [O, page or notice]
| | RO4350B | PTFE (ZYF255DA / 265D / 300CA-C / 300CA-P) |
|---|---|---|
| Dk | 3.48 (Rogers' design value 3.66) | 2.55 / 2.65 / 2.94 / 3.00 |
| Df | 0.0037 | 0.0018 / 0.0019 / 0.0016 / 0.0018 |
| laminate mm | 0.51, 0.76, 1.52 | 0.76, 1.52 |
| finished mm | 0.65, 0.9, 1.65 | not separated |
| price, 5 pcs 100x100 mm (2023 notice) | from $99.5 | from $50.5 |

- Today's home page: high-frequency from **$47 for 5, 4-5 days**. Rogers and Teflon prices were adjusted on 2026-06-26, so the 2023 figures are a guide only.
- Copper 1 oz, finish ENIG only (no HASL), green mask, white legend.
- RO4003C, RO3003, Taconic: not offered on any JLCPCB page read.
- Tolerances: track width +-20 %; thickness +-10 % from 1.0 mm up, +-0.1 mm below (stated for FR-4). No Dk tolerance given.
- **No price for 130x100 or 70x60 mm**: that needs the order form. **Assembly on Rogers or PTFE is not stated anywhere I could read.**

**Thin FR-4, two-layer** [O]: 0.4, 0.6, 0.8 mm and up. At +-0.1 mm, 0.4 mm board is +-25 %. Dk 4.5; Df about 0.02, stated at 1 MHz. From $2 for 5 (size basis not stated).

#### 7c. Other fabs
- **OSH Park** [O]: 4 layers, FR408HR, prepreg 0.200 mm +-0.020, Dk 3.61 at 1 GHz, ENIG; $10 per square inch for three, 9-14 days. A 100x58 mm board is 9.0 sq in: about $90 for three [C]. 6 layers FR408 too, $15 per square inch [S]. 2 layers $5 per square inch, FR-4 only. No filled-via option seen.
- PCBWay, Aisler: no RO4350B price readable. Others [S]: 4PCB $99 each, minimum 3, 0.031 in RO4350, up to 25 sq in; a vendor blog's $150-300 for five 100x100 mm.

### What I would look at first (observations)
1. LNA: HMC903LP3E, the only one with a full specification over the band and real JLC stock.
2. I/Q: HMC1113LP5E and HMC908A, one part per receiver with 0 to +6 dBm LO; **their input compression of -7 to -8 dBm already includes an LNA**, so a second LNA ahead lowers it by that gain. HMC1056 is the best-stocked passive one; LTC5552 the best-stocked single mixer with low LO.
3. LO: EP2K+ for balance; at 0 to +6 dBm a big driver may not be needed.
4. Filter: B102MC1S matches the band exactly and is the only one with rejection at 9.4 GHz (typical curve), but it is large and I found no confirmed stock; BFHK-9901+ is stocked and strong at 5-6 and 20 GHz, with nothing at 9.4.
5. Switch: ADRF5020, fast and settled, at a high price.
6. Connector: 132322 is within its rating; 901-10510-2 has the lower specified VSWR and JLC stock. Either launch needs solving again at 10.5 GHz.
7. Board: loss per mm is about 1.6 times that at 5.8 GHz on the present stack, so line length ahead of the LNA is the lever.

### Not found or not read
- Noise at 100 kHz to 5 MHz IF, and DC offset, for every 10 GHz mixer.
- Measured loss of JLCPCB's laminates at 10 GHz; JLCPCB's order-form prices for the two antenna sizes; assembly on Rogers.
- Mouser: not read directly. findchips.com answered the first few queries, then returned "no results" for everything, which I take as throttling, **not as zero stock**.
- Qorvo (429), RFMW, everythingRF and Mini-Circuits (403), Mouser's CMD183C4 sheet and analog.com product pages (timeouts).
- UMS, Gotmic, MACOM MAIQ and Mini-Circuits MIQ/MLIQ I/Q mixers: only JLC searched (nothing suitable), no maker's catalogue read.
- Typical curves at exactly 10.0-10.5 GHz were read only for HMC908A and HMC1113; other figures are table values for wider bands.

### Sources
**Opened, data sheets:** analog.com/media/en/technical-documentation/data-sheets/ + hmc903, hmc564, hmc565, hmc516, hmc902, hmc963, adl8107, hmc521a, hmc520a, hmc8191, hmc908a, hmc6147a, hmc1113, hmc977, hmc1056, hmc220b, hmc412b, hmc553a, hmc787a, hmc554a, hmc951b, ltc5594, 5548f, 5549fa, 5552f, hmc347b, hmc232a, adrf5019, adrf5020, adrf5024, hmc441 (.pdf). Through lcsc.com/datasheet/<code>.pdf: C5373215, C3188145, C2911575, C3176637, C3187746, C2912217, C4989969, C20199915, C35330217, C3154934, C3154931, C3155368, C1235346, C461221, C913830, C5445200, C3189934, C3304131, C500478, C20590642, C19712118, C3172623, C6297051.
**Opened, pages:**
- https://jlcpcb.com/impedance ; https://jlcpcb.com/capabilities/Capabilities ; https://jlcpcb.com/capabilities/pcb-assembly-capabilities ; https://jlcpcb.com/pcb-fabrication/high-frequency-pcb ; https://jlcpcb.com/pcb-fabrication/fr4-pcb ; https://jlcpcb.com/
- https://jlcpcb.com/news/rogers-ptfe-high-frequency-pcb-available ; https://jlcpcb.com/news/jlcpcb-pcb-pricing-notice ; https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026 ; https://jlcpcb.com/blog/low-loss-pcb ; https://jlcpcb.com/help/article/jlcpcb-base-material
- https://docs.jitx.com/en/latest/_modules/jitxlib/jlcpcb/materials.html ; https://hackaday.io/project/158175/log/146873
- https://docs.oshpark.com/services/four-layer ; https://oshpark.com/pricing
- https://www.qsl.net/iv3cve/hp/an/pdf/an_956-3.pdf
- https://markimicrowave.com/products/surface-mount/iq-mixers/mmiq-0416lsm-2/datasheet/ ; https://markimicrowave.com/products/surface-mount/quad-hybrids/mqh-0612csp3/
- https://www.findchips.com/search/ + HMC1113LP5E, HMC908ALC5, LTC5552, HMC564LC4, HMC516LC5
- https://www.digikey.com/en/products/detail/ + analog-devices-inc/HMC1113LP5ETR/5269242, /HMC908ALC5/10270886, /ADL8107ACPZN/16187375, /HMC903LP3E/5360018, /HMC1056LP4BE/4476100, /LTC5552IUDB-TRPBF/7431463, /ADRF5020BCCZN/6189761, /HMC564LC4/5359973, /HMC232ALP4E/5177240; amphenol-rf/132322/2181040; mini-circuits/BFHK-9901/18733223, /PMA-183PLN/15295893

**Snippet only:**
- https://www.qorvo.com/products/p/CMD183C4 ; https://www.qorvo.com/design-hub/brochures/qorvo-high-performance-defense-and-aerospace-solutions-brochure (CMD319C3) ; https://www.mouser.com/datasheet/2/412/CMD196C3_Data_Sheet-1950064.pdf ; https://store.qorvo.com/ProductDetail/CMD195C3-Qorvo/676432/
- https://everythingrf.com/products/ninety-degree-hybrid-couplers/ttm-technologies/48-1726-xmc0812f1-03g ; https://www.microwavejournal.com/articles/28913-mmic-surface-mount-power-splittercombiner-epq-133
- https://www.microwavejournal.com/articles/30284-low-phase-noise-amplifiers-improve-receiver-and-radar-performance ; https://rfessentials.com/resources/rf-glossary/flicker-noise/
- https://www.minicircuits.com/pages/s-params/086-6SM+_VIEW.pdf ; https://octopart.com/part/mini-circuits/086-6SM+ ; https://www.samtec.com/rf/connectors/smpm/
- https://jlcpcb.com/blog/pcb-dielectric-constant ; https://jlcpcb.com/help/answers/detail/907-RF-PCB-Stackup ; https://pcbsync.com/nanya-np-155f-low-cte-laminate/ ; https://oshpark.com/home ; https://4pcb.com/RF-Material-Pricing.html ; https://atlaspcb.com/blog/rf-pcb-cost-breakdown-rogers-high-frequency-laminate-pricing

