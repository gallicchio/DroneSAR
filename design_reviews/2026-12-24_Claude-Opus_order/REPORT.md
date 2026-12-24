# DroneSAR-C rev A: review of the order's files

## 1. Verdict: upload after these changes to the files

One line of the upload file turns a regulator a quarter turn off its pads on every assembled board. The Gerbers, drills, BOM and every
other placement agree with the board file. Likeliest reasons for unusable boards, from the files alone:
1. U45 (3.0 V for the VCO) is placed 90 degrees wrong (F1). It is also listed as already seen right, so the preview check skips it.
2. The edge jacks and the rails: the notes ask for rails on two adjacent edges of a 58 mm deep board, which JLCPCB may refuse or change (F2).
3. Holes under exposed pads left unfilled, because 54 of them are labelled component holes and no remark names them (F3).

## 2. Findings

| ID | severity | confidence | table | title | smallest fix |
|---|---|---|---|---|---|
| F1 | blocker | verified | T1 | U45 is uploaded at 180; its JLCPCB drawing needs 270 | upload CSV line 315: 180 -> 270; correct the rule per code; put U45 back on the preview list |
| F2 | major | likely | T5 | "Rails on the south and west edges only" may not make a Standard PCBA panel | ask JLCPCB before paying; or let them rail as they like and fit J1-J4 after depanelling |
| F3 | minor | labels and paste verified; consequence a guess | T2/T5 | 52 holes of 0.25 mm and 2 of 0.30 mm are labelled ComponentDrill, take paste, and no remark says to fill them | add a remark: fill and cap every plated hole of 0.25 and 0.30 mm |
| F4 | minor | verified | T2 | R4102 is not fitted but has paste on both pads | take its paste out |
| F5 | minor | verified | T4 | The three shield frames are missing from hand_solder.csv | add SH1, SH2, SH3 with their part numbers |
| F6 | minor | copper verified; difficulty likely | T2 | Shield frame pads join the ground pour solidly, though soldered by hand | note preheat or hot air, or use thermal spokes |
| F7 | note | verified | T5 | Small mismatches in the notes | see below |

**F1.** `order/DroneSAR-C_cpl_jlcpcb_upload.csv` line 315: `U45,55.600mm,27.100mm,Top,180`. C475492 is drawn lying down in the cache
(package `SOT-23-5_...-BL`; pad 1 at (-0.95, -1.15), pads 1-2-3 along the bottom). C80670 (U44, U46), on the same footprint, is drawn
`-BR` (pad 1 at (1.30, -0.95)). `jlc_rotation.py` line 53 gives all SOT-23-5 parts 180. Laid down at 180, U45's worst pad is 2.11 mm
off and each pad is nearest a wrong one (1->5, 2->5, 3->1, 4->3, 5->4). At 270 the worst is 0.02 mm. `PLACEMENT_CHECKS.txt` line 98
says "Read right in a preview already: U6 U44 U45 U46", which covers the footprint, not this code. Consequence: no 3V0_VCO, so no
transmitter or receiver LO. Script: `work/t1.py`, output `work/t1_full.txt`.

**F2.** `FABRICATION_NOTES.txt`, assembly remark. J1, J2 overhang the north edge and J3, J4 the east. From memory, not checked:
JLCPCB's Standard PCBA minimum is about 70 x 70 mm and rails normally go on two opposite edges. The board is 58 mm deep, so one 5 mm
south rail gives 63 mm. The form's "Added by JLCPCB" does not carry the south-and-west request. Look up: the minimum size for Standard
PCBA, whether adjacent-edge rails are accepted, and the rail width.

**F3.** `DroneSAR-C-PTH.drl`: T2 (0.25 mm, 52 holes) and T3 (0.30 mm, 2 holes) carry `ComponentDrill`; T1 (963) carries `ViaDrill`.
The 52 are in the exposed pads of U12 (25), U11 (9), U13 (9), U4, U21, U31 (3 each). The two of 0.30 mm are in FL2 pads 2 and 4, at
(19.755, 37.900) and its mirror about x = 18.65. Paste is printed over FL2's two and over or against those under the chips
(`work/t2_out.txt`). The form line "EPOXY FILLED & CAPPED" does ask for filling; whether JLCPCB's CAM applies it to holes with this label
is not known. If not, solder drains from under the power amplifier.

**F4.** `F_Paste` has two apertures for R4102, at (14.600, 13.600) and (15.620, 13.600). The part is `dnp` in the board and in neither
list. Consequence: solder bumps on an empty site, no short found.

**F5.** `hand_solder.csv` holds only J20. SH1, SH3 (BMI-S-205-F) and SH2 (BMI-S-203-F) are in the netlist, in no list, and named in the
notes only as "the three shield frames".

**F6.** All 80 frame pads have zone_connect 2 (solid) and 75 to 100 % copper round them on F.Cu; 138 vias stand in them. J20's
ground pins are better: spokes, about 18 % of the ring, on each of the six layers.

**F7.** (a) The notes say 132322 has "1 in stock" and, under THIN STOCK, "0 free". HHM1907B1 is 7 and 6. (b) HMC431: 2 in stock for 2
needed, ADL5380: 4 for 4, so no spare for a lost part. (c) The notes say 1060 pads a board; I count 1053 distinct or 1067 numbered pads
(estimate line only). (d) `B_Paste` holds 8 apertures under J1-J4 though only the top is assembled: harmless if no bottom stencil is
bought. (e) Silkscreen has some strokes of 0.12 and 0.13 mm and text 0.8 mm high: check JLCPCB's minimum. (f) TP4 has its net name
(5V RX) but no "TP4". (g) `made_from.txt` is not the hash of the board file in this copy. Names in the copy appear to have been
replaced ("the owner"), which would explain it; the copper comparison in T3 stands on its own.

## 3. Tables

### T1. Which way round: 54 rows, 1 fails (U45); 4 have no drawing (J1-J4)

| part | code | board pad 1 (top) | board rot | pad 1 in JLC drawing | upload rot | every pad on its number | worst mm | data sheet pin 1 / how known |
|---|---|---|---|---|---|---|---|---|
| D1 | C266335 | (33.00, 3.40) | 0 | (-2.10, -0.00) | 0 | yes | 0.10 | smaj7a p1: band = cathode; JLC bar at pad 1; pad 1 = V6 |
| D2 | C309879 | (36.40, 7.00) | 180 | (-2.20, -0.00) | 180 | yes | 0.20 | smaj26a p1,p5: band = cathode; JLC bar at pad 1; pad 1 = V12F |
| D20 | C535146 | (94.95, 46.92) | 90 | (-0.33, -0.00) | 90 | yes | 0.01 | bidirectional part: turn harmless |
| D30 | C535146 | (94.95, 28.08) | 270 | (-0.33, -0.00) | 270 | yes | 0.01 | bidirectional part: turn harmless |
| FL1 | C2835388 | (47.89, 31.10) | 0 | (-0.57, 0.00) | 0 | yes | 0.01 | dea165538-2263 p2: mark at (1) |
| FL2 | C879870 | (18.65, 36.28) | 90 | (-1.63, -0.00) | 90 | yes | 0.00 | lfcn-6000 p1: 1 in, 3 out; reciprocal |
| FL20 | C2835388 | (91.31, 46.50) | 180 | (-0.57, 0.00) | 180 | yes | 0.01 | dea165538-2263 p2: mark at (1) |
| FL30 | C2835388 | (91.31, 28.50) | 180 | (-0.57, 0.00) | 180 | yes | 0.01 | dea165538-2263 p2: mark at (1) |
| J1 | C42394535 | (10.85, 55.88) | 90 | none | 90 | no drawing | - | no drawing; footprint only fits threaded end off the edge |
| J2 | C42394535 | (28.85, 55.88) | 90 | none | 90 | no drawing | - | no drawing; footprint only fits threaded end off the edge |
| J3 | C42394535 | (97.88, 46.50) | 0 | none | 0 | no drawing | - | no drawing; footprint only fits threaded end off the edge |
| J4 | C42394535 | (97.88, 28.50) | 0 | none | 0 | no drawing | - | no drawing; footprint only fits threaded end off the edge |
| J5 | C5137198 | (48.85, 21.40) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| J6 | C5137198 | (42.60, 20.60) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| J7 | C5137198 | (89.50, 11.75) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| J8 | C5137198 | (83.20, 11.75) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| J9 | C5137198 | (76.90, 11.75) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| J10 | C5137198 | (70.60, 11.75) | 0 | (-1.25, 1.25) | 0 | yes by position (0.03 mm); names differ | 0.03 | bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5 |
| L401 | C82917 | (44.88, 33.80) | 0 | (-0.42, -0.00) | 0 | yes | 0.07 | unpolarized |
| L2101 | C82917 | (83.95, 45.53) | 90 | (-0.42, -0.00) | 90 | yes | 0.07 | unpolarized |
| L3101 | C82917 | (83.95, 27.53) | 90 | (-0.42, -0.00) | 90 | yes | 0.07 | unpolarized |
| T20 | C531388 | (80.70, 46.50) | 180 | (-0.25, -0.25) | 180 | yes | 0.02 | hhm1907b1 p2: mark at (1), 1 = unbalanced |
| T21 | C531388 | (70.45, 45.95) | 0 | (-0.25, -0.25) | 0 | yes | 0.02 | hhm1907b1 p2: mark at (1), 1 = unbalanced |
| T30 | C531388 | (80.70, 28.50) | 180 | (-0.25, -0.25) | 180 | yes | 0.02 | hhm1907b1 p2: mark at (1), 1 = unbalanced |
| T31 | C531388 | (70.45, 27.95) | 0 | (-0.25, -0.25) | 0 | yes | 0.02 | hhm1907b1 p2: mark at (1), 1 = unbalanced |
| U1 | C2651213 | (55.24, 39.85) | 0 | (-1.25, -1.91) | 270 | yes | 0.05 | lmx2491 p4 pin table |
| U2 | C661863 | (46.85, 48.04) | 270 | (-1.25, -2.00) | 180 | yes | 0.06 | hmc431 p3 outline: dot, pin 1 top left |
| U3 | C86723 | (55.57, 44.34) | 180 | (-1.91, -2.60) | 90 | yes | 0.13 | opa1611 (JLC dot at 1) |
| U4 | C470924 | (46.35, 36.48) | 270 | (-0.75, -0.93) | 180 | yes | 0.04 | qpl9503 p5-6: terminal 1 mark |
| U6 | C465731 | (64.46, 16.75) | 0 | (1.20, -0.95) | 180 | yes | 0.06 | sn65lvds1 |
| U7 | C205900 | (52.04, 16.55) | 180 | (-0.65, -0.84) | 90 | yes | 0.01 | ti/sn74lvc1g17 |
| U11 | C470929 | (33.60, 26.50) | 180 | (-1.25, -1.99) | 90 | yes | 0.10 | pe43711 p28-29: dot |
| U12 | C2911573 | (25.85, 32.40) | 180 | (-1.00, -1.90) | 90 | yes | 0.05 | qpa9501 p6: reference mark |
| U13 | C470913 | (20.30, 42.15) | 180 | (-1.25, -2.00) | 90 | yes | 0.10 | pe42442 p10: dot |
| U14 | C129189 | (97.52, 37.85) | 0 | (-0.35, -0.48) | 270 | yes | 0.26 | sky13351 p1-2, p7 fig 12-13 |
| U15 | C105251 | (96.36, 42.05) | 0 | (0.90, -0.65) | 180 | yes | 0.06 | ti/sn74lvc2g04 |
| U21 | C470924 | (86.79, 46.00) | 180 | (-0.75, -0.93) | 90 | yes | 0.04 | qpl9503 p5-6: terminal 1 mark |
| U22 | C579152 | (76.85, 47.94) | 270 | (-1.25, -2.00) | 180 | yes | 0.29 | adl5380 table 3, p34 fig 104 |
| U23 | C2868716 | (84.14, 52.95) | 0 | (-1.50, 0.75) | 0 | yes | 0.04 | ths4541 p3 |
| U24 | C2868716 | (84.14, 41.15) | 0 | (-1.50, 0.75) | 0 | yes | 0.04 | ths4541 p3 |
| U31 | C470924 | (86.79, 28.00) | 180 | (-0.75, -0.93) | 90 | yes | 0.04 | qpl9503 p5-6: terminal 1 mark |
| U32 | C579152 | (76.85, 29.94) | 270 | (-1.25, -2.00) | 180 | yes | 0.29 | adl5380 table 3, p34 fig 104 |
| U33 | C2868716 | (84.14, 34.95) | 0 | (-1.50, 0.75) | 0 | yes | 0.04 | ths4541 p3 |
| U34 | C2868716 | (84.14, 23.15) | 0 | (-1.50, 0.75) | 0 | yes | 0.04 | ths4541 p3 |
| U41 | C114839 | (12.14, 18.30) | 0 | (-2.47, 1.30) | 0 | yes | 0.11 | tps7a47 |
| U42 | C114839 | (29.64, 18.30) | 0 | (-2.47, 1.30) | 0 | yes | 0.11 | tps7a47 |
| U43 | C16430 | (19.35, 11.17) | 0 | (-0.98, -2.20) | 270 | yes | 0.05 | tps7a49 |
| U44 | C80670 | (61.06, 28.05) | 0 | (1.30, -0.95) | 180 | yes | 0.16 | lp5907 |
| U45 | C475492 | (54.46, 28.05) | 0 | (-0.95, -1.15) | 180 | **NO** | 2.11 | lp5907 |
| U46 | C80670 | (62.34, 13.15) | 180 | (1.30, -0.95) | 0 | yes | 0.16 | lp5907 |
| U51 | C129895 | (45.66, 11.55) | 0 | (1.35, -0.95) | 180 | yes | 0.21 | 24aa025e48 |
| U52 | C2864807 | (12.39, 30.38) | 0 | (-0.98, -2.20) | 270 | yes | 0.09 | tmp1075 |
| U53 | C37593 | (40.50, 14.80) | 0 | (-1.00, -2.11) | 270 | yes | 0.01 | ads1115 |
| Y1 | C5203552 | (54.55, 19.18) | 0 | (-1.10, -0.88) | 0 | yes | 0.07 | ot2el p2-3: #1 lower left, #1 tri-state |

- The other 265 placements are R and C, unpolarized (no tantalum or electrolytic in the BOM). 257 land on their pads, worst 0.12 mm.
  The 8 of C5153974 (R2341, R2342, R2441, R2442, R3341, R3342, R3441, R3442) have no drawing; they are 0402 resistors.
- No upload position differs from the native one, and native equals the board to 0.0005 mm. No drawing's origin needs a shift.
- Chips: the pin functions of the data sheets were compared with the nets on the board's pads; none disagreed. For HMC431 and the
  baluns the numbering direction was read from the drawing.
- J20 is on the back: pin 1 at (90.20, 3.26), pin 2 inboard at (90.20, 5.80), pin 39 at x = 41.94. This matches HEAD_INTERFACE.md
  (9.8 from the east, 3.3 from the south), and all 40 nets match its table. The back's printed names match pin by pin.

### T2. Paste, mask, silkscreen: 333 parts checked, 1 part fails (R4102)

| check | result |
|---|---|
| Paste on every surface pad of placed parts | yes. J5-J10 have none, being through-hole |
| Paste on J20, SH1-SH3, test points | none |
| Paste on parts not fitted | R4102, both pads (F4) |
| Exposed pads | paste covers 56 to 68 % in 2 to 9 pieces; holes stand in every one (`work/t2d_out.txt`). U14 has no separate pad: its ground pad 2 takes full paste, as Skyworks draws it (p7, fig 12) |
| Paste over holes | many 0.25 mm vias in pads, and FL2's two of 0.30 mm; relies on filling (F3) |
| Mask opening on every pad | yes, top and bottom |
| Narrowest mask strip between pads | 0.13 mm at U14 pads 2 and 5; 0.14 at U4, U21, U31, U11, U13, U14. The zero strips are overlapping pads of one shield frame |
| Vias open outside pads | none |
| Silkscreen in mask openings | none (cut out in the Gerber) |
| Smallest text | 0.8 mm high, 0.15 mm stroke |
| Pin 1 or polarity marks | seen on the plotted layer for the chips, D1, D2, Y1, FL and T parts |
| Jacks and test points named | yes, except the reference TP4 (F7) |

### T3. Gerbers and drills: 18 files, none fails

| check | result |
|---|---|
| Format | Gerbers metric 4.6; drills metric decimal; layer attributes match the names |
| Copper against the board | tracks and filled zones of all six layers compared at 0.02 mm a pixel: nothing missing. The only extras on F.Cu are the four drawn tapers at J1-J4, which are in the board |
| Drills | 1091 in both, worst position difference 0.0007 mm: NPTH 3.2 x 4; PTH 0.25 x 1015, 0.30 x 2, 0.84 x 24, 1.00 x 46. No slots |
| Hole to hole, hole to edge | 0.258 mm and 0.675 mm at the least |
| Outline | closed, 100 x 58 mm, corners 2 mm, no cut-outs |
| Copper to edge | 0.30 mm on every layer, except the centre pads of J1-J4 on F.Cu, which reach the edge as intended |
| Job file | six layers, 1.6 mm, ENIG, impedance control; stack-up equals `stack.py` |
| Zones | 62 filled polygons, as the notes say |
| Drill maps | two `*_map.gbr` files are in the archive; they are labelled Drillmap, not layers |

### T4. The lists: 81 BOM lines, none fails; 22 capacitor codes, none under-rated

- For all 319 designators, value, footprint and code agree between BOM, netlist and board. Every maker's part number in the cache or
  cost list fits its value. BOM and upload hold the same 319, all on top, none twice, none absent from the board.
- Tightest capacitor ratings, read from the part numbers: 10 V on 5V_PA and 5V_RX (C4102, C4103, C4202, C4203); 16 V on 9V0 (the 100n);
  25 V on 9V0 (C4302); 50 V on V12F, up to 26 V (C4003, C4301).
- In the netlist but in neither list: J20 (hand_solder.csv), SH1-SH3 (F5), R4102 (not fitted), TP1-TP9 (bare pads).

### T5. The order form: 20 statements, 2 fail (rails F2, stock figures F7)

- Follow from the board: 6 layers; 100 x 58 mm; 1.6 mm; stack-up name; 0.32 mm lines with 0.25 mm gap on top and bottom; ENIG; smallest
  via 0.45/0.25; 1091 holes, 188 thousand a square metre; the tool list; pads at the edge; 319 placements; 81 codes, 61 Extended; J20 on
  the back; jacks on north and east with legs on both sides; 62 polygons; DRC 0 errors, 1 warning.
- Not checkable here: the jack's 1.73 mm slot and 9.5 mm overhang (no 132322 data sheet).
- Within JLCPCB's limits as I remember them: 0.15 mm tracks, 0.127 mm gap, 0.10 mm ring, 0.258 mm between holes.
- Look up: Standard PCBA minimum size and rails (F2); the mask strip limit against 0.13 mm; the largest hole they fill and cap against
  0.30 mm; whether component-labelled holes are filled (F3); the drilling charge.
- Missing from the notes: the filling remark (F3) and the frames' part numbers (F5).

## 4. Not reached

- T1, T5: J1-J4's land pattern and slot, for want of a data sheet and a JLCPCB drawing. The preview will show nothing for them.
- T2: pin 1 marks were judged by eye from the small picture, not by script.
- T3: pads and vias were compared through the drill positions and the pads' mask and paste, not aperture by aperture on copper.
- T4: ratings and packages of R and C come from the makers' part numbers; there are no data sheets for them in the copy.
- T5: every JLCPCB limit is from memory.

## 5. Finished

2026-12-24 13:13 PST. Claude Opus 5.6 (claude-opus-5-6). Reasoning effort: not stated to me by name.
