# Data sheets

Vendors' documents are copyrighted and are **not in this repository**: they are kept in `datasheets/`, which git ignores.
`tools/fetch_datasheet.py C5137198=name` gets one by its JLCPCB code; `tools/adi_datasheet.py` gets Analog Devices' own, because the
distributor serves a stub for theirs. All read on 2026-12-23.

## Parts on DroneSAR-C

| part | file | what was read |
|---|---|---|
| LMX2491 | `lmx2491.pdf` | Pins, limits, electrical table, noise model, ramp generator's registers. Not: every register's detail |
| HMC431LP4E | `hmc431.pdf` | All six pages: tuning curve over temperature, noise, pins, land |
| QPL9503 | `qpl9503_C470924.pdf` | Table at 5.5 GHz, the 5 to 6 GHz board's parts, pins, land |
| Littelfuse SP3522-01ETG, the diode on each receive jack since 2026-12-30 | `sp3522_C1976555.pdf` | Two-way; works to +-7 V, breaks down at 9.2 V typical; 0.15 pF typical at 3 GHz, **no maximum given**; clamps to 14.5 V at 2.5 A; +-22 kV by contact. SOD-882: body 1.0 by 0.6 mm, terminals 0.25 by 0.50 mm, 0.65 mm between their middles, the same as the TSLP-2-20 before it, so the lands stay |
| Texas Instruments TPD1E01B04DPYR, its second source (C779389) | `tpd1e01b04_C779389.pdf` | Two-way; works to +-3.6 V; 0.20 pF typical and 0.23 at most in this package; the same terminals. Not used: more capacitance |
| Infineon ESD103-B1-02EL, that diode until 2026-12-30 (3 free at JLCPCB that day) | `esd103_C535146.pdf` (BenchRF's copy, brought here on 2026-12-24 when a walk of every path found no sheet for it) | Bidirectional; works to +-15 V; 0.13 pF typical and 0.2 pF at most at 1 MHz, 0.09 pF at 1 GHz: 0.2 pF across a 50 ohm line costs 0.1 dB at 5.8 GHz. Not in it: large-signal RF |
| QPA9501 | `qpa9501_C2911573.pdf` | Table, limits, pins, the test board's parts, land. Current against power **is** given, as efficiency against power on page 5 (read 2026-12-24): 0.35 A idle, 0.50 A at 100 mW at our jack, 0.66 A at 250 mW, about 0.88 A at 600 mW. Supply 3.15 to 5.5 V, curves at 5 V only |
| PE43711 | `pe43711_C470929.pdf` | Serial port, state at power-up, limits, loss curves |
| PE42442 | `pe42442_C470913.pdf` | Tables 1 to 5A, truth table, power limits, land |
| SKY13351-378LF | `sky13351_C129189.pdf` | Tables 1 to 6, timing, land (its paddle is joined to pin 2) |
| DEA165538BT-2263A1 | `dea165538-2263_C2835388.pdf` | All |
| LFCN-6000+ | `lfcn-6000_C879870.pdf` | All (one page) |
| HHM1907B1 | `hhm1907b1_C531388.pdf` | All |
| HHM1908A2, the balun's possible stand-in, not on the board | `hhm1908a2_C531389.pdf` | Read 2026-12-31: body, lands, terminals and band as the HHM1907B1's; balanced side 100 ohm and not 50; 0.26 dB typical, 0.55 at most; amplitude 1.6 dB and phase 2.7 degrees off balance, typical |
| ADL5380 | `adl5380.pdf` | 5.8 GHz table, curves for the ADJ pin and oscillator level, interfaces |
| THS4541 | `ths4541_C2868716.pdf` | Pins of the 16-pin package, limits, noise, common-mode ranges |
| OPA1611 | `opa1611_C86723.pdf` | Pins, limits, input range |
| TPS7A47, TPS7A49, LP5907 | `tps7a47_C114839.pdf`, `tps7a49_C16430.pdf`, `lp5907_C182423.pdf` | Pins, limits, capacitors |
| Brightking SMAJ26A and SMAJ7.0A, the suppressors on V12 and V6 | `smaj26a_C309879.pdf`, `smaj7a_C266335.pdf` | Read 2026-12-24, after an outside review asked what the V12 one really clamps at. The table: SMAJ26A stands off 26.0 V (1 uA), breaks down at 28.9 to 31.9 V (1 mA), clamps at 42.1 V at 9.5 A; SMAJ7.0A 7.0 V, 7.78 to 8.60 V (10 mA), 12.0 V at 33.3 A. 400 W for 10/1000 us; 3.3 W steady at 50 C; -65 to 150 C. No temperature coefficient of the breakdown, no curve of voltage against current between the two points |
| YXC YSO110TR 50 MHz | `ot2el_50m_C5203552.pdf` | Images only, so text search finds nothing in it. Page 1, read 2026-12-24: jitter 0.7 ps at most (12 kHz to 20 MHz), duty cycle 45 to 55 %, edges 4 ns at most, 12 mA at most at 3.3 V. No phase noise curve. **Supply: "VDD 1.8 V ~ 3.3 V" and nothing more**: no tolerance and no absolute maximum (seen again 2026-12-24, after an outside review). The circuit's model took 10 % each way and 4.0 V; those are assumptions and are now marked so |
| SN74LVC1G17-Q1 (SCES663E), SN74LVC2G04 (SCES195O) | [1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17-q1.pdf), [2G04](https://www.ti.com/lit/ds/symlink/sn74lvc2g04.pdf) | Pin tables, against `head/gen/parts/` (2026-12-24): agree |
| SN65LVDS1, ADS1115, TMP1075, 24AA025E48 | by name | Pins, limits, addresses |
| Amphenol 901-10510-2 | `901-10510-2_C3172623.pdf` (one page, a drawing: customer outline, rev A) | Everything the coupon's footprint and its field model take (`xband/gen/coupon.py`), 2026-12-29: pin 0.25 mm round, reaching 0.76 +-0.25 on to the line; four legs of 0.81 at 1.75 and 3.96 mm; two shelves 1.27 mm apart that lie on the top ground; VSWR at most 1.05 + 0.02 f to 18 GHz, so 1.26 at 10.5 |
| Amphenol 132322 | `amphenol_132322_C42394535.pdf` (BenchRF's copy, brought here on 2026-12-24: two reviewers of this board's folder found no drawing of the jack in it) | The drawing: the slot of 1.73 mm, the lands, the 9.5 mm it stands out. Read for BenchRF, whose footprint and solved launch this board uses. Read again on 2026-12-26 for the jack itself: pin and legs, all 3.81 mm long, lie on their pads on both faces; the legs' first 0.30 mm at the edge has no pad, as in the maker's own land (`head/gen/lands.json`) |
| XFCN PZ254V-12-40P | `pz254v-12-40p_C22465944.pdf` (LCSC, 2026-12-26) | The 2x20 header J20: pins 0.64 mm square, 0.91 across the corners, in our 1.0 mm holes (the maker asks 1.02); 6.1 mm of pin above 2.5 mm of plastic, 3.0 mm below. Any 2x20 header of 2.54 mm with such pins will do |
| BWMMCX-KE, DL-MMCX-KE-180 | by name | Drawings: the same part from two makers; the second has the land |

| KEMET Flex Suppressor EFG3 (the absorber sheet under two of the head's covers; not in the order) | `KEMET_FlexSuppressor_FS8004.pdf` (38 pages, KEM_FS8004, from KEMET's site, 2026-12-29), page 6 and the list of numbers | Permeability at 7 GHz read by eye from the curve: 6, and its lossy part 11 (12.5 at 6 GHz, 8.5 at 10). -40 to 105 C, 0.1 to 0.3 mm, pieces of 80 x 80 mm with 0.03 mm of adhesive. Its permittivity is not given |
| Laird BMI-S-203-F, BMI-S-205-F | `laird_standard_shields_catalog_2016.pdf` (Laird's 26-page catalogue, the source KiCad's footprints name; from the Internet Archive), pages 9 and 11; `laird_3196380.pdf` (BMI-S-209, the same family), `laird_3196379.pdf`, `laird_bls_catalog.pdf` | **The two frames' own drawings, first read 2026-12-24, 20:15** (until then only the family's BMI-S-209 had been). Frames 26.21 x 26.21 x 5.08 and 38.10 x 25.40 x 6.00 mm, covers 0.23 mm wider on each side; notches 3.00 x 0.50 mm, feet 3.00 mm, corner feet 2.61, and 2.55 by 2.20. The catalogue's footprints are not symmetric, and the 205's leaves up to 0.15 mm of some feet on the short side without land; KiCad's differ from them by up to 0.33 mm and are centred on the feet. **Every foot of the three frames stands on its land on the board**, with 0.15 mm (205) and 0.23 mm (203) to spare along the wall and 0.40 mm across it; the covers clear each other by 0.63 mm (`design_reviews/2026-12-24_Claude_by-eye/work/frames_on_lands.py`) |

## Parts on DroneSAR-D

Read on 2026-12-24 unless a row says otherwise. "Another board" means that the pins were transcribed and checked for one of Jason's, and are used from there.

| part | file | what was read |
|---|---|---|
| AD9251-80 | `ad9251.pdf` (Analog Devices' own) | Pins, limits, supplies, input range, output timing, registers 0x08 to 0x18 and 0xFF; pin table from another board |
| THS4521 | `ths4521_C170157.pdf` | Pins (DGK), limits, the 3.3 V table, common-mode range at 3.3 and 5 V, enable |
| CDCLVD1204 | `cdclvd1204_C485561.pdf` | Pins, input thresholds and terminations; pin table from another board |
| LFE5U-45F (until 2026-12-31 the LFE5U-25F) | `FPGA-SC-02034-3-0-ECP5U-45-Pinout.csv`, `FPGA-SC-02033-2-0-ECP5U-25-Pinout.csv`, Lattice FPGA-DS-02012 and FPGA-TN-02032 | Every ball of the 256-ball package, levels, which banks take LVDS and which may be driven unpowered |
| TPS54560 | `tps54560_C31966.pdf` | Pins, start threshold, clock input, compensation, tables |
| TPS62913 | `tps62913_C5189914.pdf` | Pins, tables, clock input, S-CONF, output filter, feedback resistors |
| TPS259470 | `tps259470_C3662799.pdf` | Tables, thresholds; pin table from another board |
| TPS7A2018, LP5907 | `tps7a2018_C963430.pdf`, `lp5907_C182423.pdf` | Pins, limits, enable |
| SQD50P06-15L | `sqd50p06-15l_C3281500.pdf` | Limits (60 V, gate 20 V, 200 A in pulses of 300 us in the channel and in the diode), resistance, pins. The AOD409 before it (`aod409_C36220.pdf`): the same, 60 A in pulses |
| ISM330DHCX | `ism330dhcx_C2655101.pdf` | Pins in mode 1, supplies, noise; on 2026-12-29 the registers of chapter 9 for `firmware/dronesar_rec/motion.py`, the axes of figure 4, notes 6 and 8 to table 2: the noise does not depend on the range |
| ZED-F9P (a module of Jason's, on J5) | `zed-f9p-04b_datasheet_UBX-21044850.pdf`, `ublox-f9-hpg-1.32_interface_UBX-22008968.pdf`, `zed-f9p_integration_UBX-18010802.pdf` | On 2026-12-29: raw output at 15 Hz at most, 38400 baud from the maker and 921600 at most, the raw message's length, the keys that `firmware/dronesar_rec/gnss.py` writes, messages dropped when the line is too slow |
| XT60PW-M | `xt60pw-m_C98732.pdf` | A drawing. **Which pad is minus is to be held against it at layout** |
| INA237 | `ina237_C2864837.pdf` (SBOSA20A) | Read on 2026-12-29, when it took the INA226's place: the same ten pins (table 5-1), 85 V on the sense pins and VBUS (6.1), supply and logic levels (6.3, 6.5), registers 4 and 5 and their steps (7.6.1) |
| INA226-Q1, on the board until 2026-12-29 | `ina226-q1_C2653835.pdf` (SBOS743C), beside the plain grade's `ina226_C49851.pdf` | Pins, limits (36 V in use, 40 V at most; SCL no more than 0.3 V over the chip's supply), thresholds, register steps, die number, package: the two agree |
| CRCW0402-HP, Vishay | `crcw-hp_C844112.pdf` | 0.2 W at 70 C in 0402, its resistive layer on one face in this size (on two in the larger ones), land. In the head's dummy load since 2026-12-29 |
| RTL8211F, W25Q128JV, 93LC56B, USB4105, USBLC6, HR911130A, CO32H4 | by name | Pins from another board |
| FT2232H | ft2232h_DS_v2.8.pdf (FT_000061) | The self-powered wiring; table 3.4 and figure 6.3: the memory's pull-up stands on the memory's own output, before the 2.2 k. **ft2232h_C27882.pdf, which the parts search gives for this code, is the sheet of FTDI's Mini Module and not of the chip** |
| F1, Littelfuse 0440005 | `fuse_0440005_C1972666.pdf` | 63 V, 12 milliohm, breaks 50 A at 63 V DC (32 V AC). Not over 80 % of its rating for long: 4 A, where 1.7 is the most |
| F2, BSMD0805-005-60V | `bsmd0805-005-60v_C960019.pdf` | Holds 50 mA, trips at 150, 1.5 s at 0.5 A, 60 V, 40 A at most, 1.5 to 20 ohm |
| Coils FXL0630-100-M, FXL0420-4R7-M, -2R2-M | `fxl0630_C167223.pdf` (the whole series) | 10 uH: 68 milliohm, saturates at 4.9 A at least, 3.8 A for heat; peak here 3.3, load 2.8. 4.7 uH: 2.4 and 2.2 A, load 1.0. 2.2 uH: 4.0 and 3.8 A, load 1.0 |
| Crystals X322525MOB4SI, X322512MSB4SI | `x322525mob4si_C9006.pdf` (the series), the listing for each load | 25 MHz: 12 pF, 50 ohm; the Ethernet chip allows 50, and 18 pF a side with some 3 of stray is 12. 12 MHz: 20 pF, 80 ohm; 27 pF a side is FTDI's own drawing |
| SMDJ26A, B560C, BZT52C12, B5819W | by name | 26 V stand-off, 28.9 to 31.9 V breakdown, 42.1 V at 71.3 A; 60 V 5 A; 11.4 to 12.6 V at 5 mA; 40 V 1 A, 0.6 V at 1 A |
| Beads BLM31KN121SH1, BLM21PG221SN1 | `blm31kn121sh1_C710515.pdf`, `blm21pg221_C85840.pdf`; `blm31kn121_C337884.pdf`, the plain grade until 2026-12-28 | 6 A at 85 C, 4 A at 125 C, 9 mohm at most, body 3.2 x 1.6 x 1.6 mm, the same in both grades; 2 A and 1.25 A |
| Bead BLM18KG601SN1D | `blm18kg601_C85833.pdf` | 600 ohm, 1.3 A, 0.15 ohm. Until 2026-12-25 a 200 mA bead stood here, and the Ethernet chip behind it may take 200 (an estimate: its sheet gives no supply current) |

## Parts on the antenna panel, DroneSAR-A

| part | file | what was read |
|---|---|---|
| J1, J2, Samtec SMA-J-P-H-ST-TH1 | `samtec_sma-j-p-h-st-th1.pdf` | The print, revision H: base 7.00 mm square and flat, legs on 5.08 mm, 3.95 mm long, thread 1/4-36. No figure for its match at 6 GHz: it is solved with the board |
| corner spacers, Harwin R30-6200314 | `harwin_r30-620xx14.pdf` (looked at: the sheet is a picture) | Aluminium, 5.00 mm across, 3.20 mm hole, 3.00 +-0.10 mm long. **The series has nothing shorter than 3.00** |
| inner spacers, Harwin R30-6700394 | `harwin_r30-670xx94.pdf` (looked at) | Nylon 66, 5.00 across, 3.20 mm hole, 3.00 +-0.20 mm long: to be measured one by one |

## Read and not used

`adf4159`, `se5004l`, `sky65404`, `ltc5586`, `adl5611`, `hmc219b`, `gva-84`, `pma3-83ln`, `bfcn-5750`, `lfcn-5850`, `dea165150ht`,
`dea165538-2236`, `hhm1752a2`, `tcm1-63ax`, `mtx2-73`, `pe42422`, `sky13317`, `sky13330`, `sky13370`, `bgs12p2`, `bgs12sn6`, `ad8317`,
`opa1612`, `2541fv`, `bwmmcx-kef`, `mmcx-ke`: front pages and the tables that ruled each in or out.

No PDF could be had for BGU7258X.

## Fetched for the X-band head, 2026-12-24

About ninety files, fetched by the two surveys in [reference/XBAND_PARTS.md](reference/XBAND_PARTS.md), which says for each figure
what was read and where. No block has been designed from them. Read again by Claude Fable, tables and the pages named:

| file | part | read |
|---|---|---|
| `lmx2492` | TI LMX2492, the LMX2491 to 14 GHz | pin table against LMX2491's (the same), input range |
| `hmc530` | ADI HMC530LP5E oscillator, 9.5 to 10.8 GHz with a half-frequency output | table; page 2's curves: tuning, sensitivity, output, noise |
| `hmc430` | ADI HMC430LP4E oscillator, 5.0 to 5.5 GHz | table |
| `hmc1113` | ADI HMC1113LP5E, amplifier and I/Q mixer, 10 to 16 GHz | table, page 2's curves, the pin notes, the limits |
| `hmc908a` | ADI HMC908A, the same kind for 9 to 12 GHz | table; **its pin table against the HMC1113's (the same 32 terminals at the same numbers)**, its package (ceramic, 4.9 mm) and supplies (3 V, and 5 V where the HMC1113 has 4 V) |
| `qpa0813` | Qorvo QPA0813 amplifier, 8 to 11 GHz, Rev. C of July 2026 (fetched by Jason 2026-12-24, with a preliminary Rev. A of 2025 that has the same typical figures) | **all 16 pages**: limits, both tables, the thermal table (the only row for a carrier that stays on), pins, the order of supplies, the evaluation board's parts; curves looked at on pages 3 to 8 (gain and match, power and current against frequency, drive and drain voltage, the enable's edges, harmonics). Not yet: the land pattern on page 11, for when the footprint is drawn |
| `hmc903`, `hmc1082`, `adrf5040`, `pe43610`, `5552f` | amplifiers, the four-way switch, the step attenuator, a mixer | first pages and tables |

**`qpa0813` came on 2026-12-24** (the row above). The others (oscillators, doublers, amplifiers, mixers, filters, switches, connectors
that were ruled in or out) are named in the survey's own source lists.

