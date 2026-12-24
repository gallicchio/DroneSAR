# DroneSAR-C rev A order-file review

Evidence scripts and full tables are in `work/`; paths below are relative to `project/` unless stated otherwise.

## 1. Verdict

**upload after these changes to the files**. Do not send the current archive/CPL.

The three likeliest reasons the current order returns unusable boards are:

1. **F-02 — both legend Gerbers print mask-shaped ink on every pad**, 1,140 top and82 bottom identical flashes, contaminating solder joints.
2. **F-01 — U45 is uploaded at 180° instead of 270°**, putting all five regulator pins 1.62–2.11 mm off their lands despite the checklist claiming it was previewed.
3. **F-03 — DNP R4102 still has two paste windows**, risking an unintended 0 Ω link or loose solder after reflow.

Before upload also repair the hand-frame list/process, missing orientation marks and undersized legend; regenerate the manifest; and obtain the stated SMA/hole-count/via-capping confirmations.

## 2. Findings

| ID | Severity | Confidence | Table | Title | Smallest fix |
|---|---|---|---|---|---|
| F-01 | blocker | verified | T1 | U45's LP5907-3.0 is rotated 180° in the CPL; its drawing requires 270° | Change U45's upload Rotation from `180` to `270`; inspect its pin 1 in the preview. |
| F-02 | blocker | verified | T2/T3 | Both legend Gerbers also contain every solder-mask pad opening | Replot clean F/B silkscreen without pad/mask objects; verify no legend on any pad or hole. |
| F-03 | major | verified | T2 | DNP R4102 still has two stencil apertures | Remove R4102's two paste objects from F_Paste (or disable its pad paste and replot). |
| F-04 | major | verified | T4 | `hand_solder.csv` omits all three shield frames | Add/procure SH1, SH2 and SH3 and record values, footprints and hand-solder reason in `hand_solder.csv`. |
| F-05 | major | likely | T5 | Hand-solder instructions ignore 80 solid-ground shield-frame pads | Specify hot air/preheat (not just an iron) for SH1–SH3 in the hand-solder instructions. |
| F-06 | major | verified | T2 | Polarity/pin-1 marks are absent at D2, T20, T30, U14, U21 and U31 | Add the cathode bar and pin-1 dots when repairing the legend Gerbers. |
| F-07 | minor | verified | T3 | Release manifest does not match the current text files byte-for-byte | Regenerate `RELEASE_FILES.txt` after final files and newline convention are fixed. |
| F-08 | major | verified | T2/T5 | 91 legend text items are below JLCPCB's 0.8 mm minimum height | Raise all 0.60/0.70/0.75 mm text to at least 0.8 mm; retain 0.15 mm strokes and recheck spacing. |
| F-09 | minor | verified | T5 | Cost notes and cost CSV disagree by $3.11 before duty | Refresh the estimate; live cart remains authoritative. |

### F-09 — Estimate inputs are inconsistent

**Place:** `order/FABRICATION_NOTES.txt` parts $464.75/feeders $164.74 versus `order/cost_estimate.csv`.

**Evidence:** summing the CSV's `US$` column gives **$461.68**, $3.07 lower; 61 Extended codes at $2.70 gives **$164.70**, $0.04 lower. The notes' own line items do sum to their stated $1,051.27 total and 35% duty is correctly calculated on $752.79.

**Consequence:** the estimate is $3.11 high before its knock-on duty, not a fabrication defect. **Smallest fix:** regenerate the estimate and use the live cart; also recheck live stock because the notes variously say 132322 has one in stock and zero free.

### F-08 — Undersized legend text

**Place:** 91 F/B.SilkS text objects, especially all 40 back-header signal labels (0.60 mm), front warnings `OUT 28 dBm MAX`/`-10 dBm MAX` (0.60), testpoint labels (0.70/0.75) and many reference labels.

**Evidence:** `work/t2_silk_text.csv`, extracted from actual silk-layer source text, has minima 0.60 mm height and 0.15 mm stroke; the size histogram is 43 at 0.60, 39 at 0.70 and nine at 0.75 mm. JLCPCB's standard legend minimum is 0.8 mm height/0.15 mm stroke (confirm the current capability page when ordering).

**Consequence:** critical interface and RF-power warnings can be illegible or rejected by the CAM review. **Smallest fix:** increase every sub-0.8 mm text height to 0.8 mm or more and replot, checking the dense back-header labels for overlap.

### F-05 — Shield frames need a thermal hand-assembly process

**Place:** SH1 (28 GND pads), SH2 (24), SH3 (28); `order/FABRICATION_NOTES.txt` says only that they are hand soldered.

**Evidence:** `work/check_details.out` shows every one of the 80 pads has KiCad `zone_connect 2` (solid), not a thermal relief. The frames sit on the board's stitched ground system. No hot-air, preheat or high-thermal-mass instruction appears in the notes or one-line `hand_solder.csv`.

**Consequence:** an ordinary iron is unlikely to wet these frame lands reliably, producing open/intermittent shield grounds. **Smallest fix:** add a hot-air/preheat hand-assembly instruction and inspect all frame joints; this finding is `likely` because the files prove the thermal connection but not the assembler's equipment.

### F-06 — Six required orientation marks are missing

**Place:** D2 (unidirectional SMAJ26A), T20/T30 (HHM1907B1), U14 (SKY13351), U21/U31 (QPL9503).

**Evidence:** `work/t2_orientation_silk.out` enumerates actual F.SilkS source objects. D2 has one parallel outline line and no cathode bar; the other five have zero silk graphics. In contrast D1 has a cathode-side vertical bar, T21/T31 have filled pin-1 circles and U4 has a pin-1 circle. The pad-shaped contamination reported in F-02 is not a polarity mark. Datasheet orientation evidence: `datasheets/smaj26a_C309879.pdf`, p.1, Mechanical Data (band=cathode); `datasheets/hhm1907b1_C531388.pdf`, p.2, Shapes and Dimensions (terminal 1); `datasheets/qpl9503_C470924.pdf`, p.1, Functional Block Diagram (pin-1 reference mark).

**Consequence:** visual placement and post-assembly inspection cannot establish polarity at these six parts. **Smallest fix:** add the cathode bar/dots at the board pad-1 locations and replot clean legend layers.

### F-07 — Release manifest integrity mismatch

**Place:** `order/RELEASE_FILES.txt` versus the supplied files.

**Evidence:** `work/release_hashes_normalized.out`: BOM, both CPLs, cost estimate and hand list match their manifest hashes only after normalising LF to CRLF. `FABRICATION_NOTES.txt` (actual 4,914 bytes/hash prefix `01be2563e8ffc2f1`, manifest 4,910/`9443273eb3b64ec1`) and `PLACEMENT_CHECKS.txt` (6,497/`5bf69443034e95d7`, manifest 6,486/`cbb2cb04c5223bcd`) differ even allowing for newline conversion. Gerber/drill sizes match the manifest.

**Consequence:** the manifest cannot establish exactly which notes/checklist accompany the otherwise matching release. **Smallest fix:** after all corrections, regenerate sizes and full hashes from the exact archived/uploaded bytes.

### F-04 — Shield frames are absent from the hand-solder list

**Place:** `order/hand_solder.csv` contains only J20; SH1/SH3 `BMI-S-205-F` and SH2 `BMI-S-203-F` are on the board but in neither uploaded list nor the hand list.

**Evidence:** `work/check_bom.py` / `work/check_bom.out` found exactly 13 netlist parts outside all three lists: nine excluded test points, DNP R4102, and unexplained SH1–SH3. The board marks the frames `smd exclude_from_pos_files`; the notes separately say three frames are hand soldered, but the machine-readable hand list does not say so.

**Consequence:** a downstream purchase/kitting/hand-assembly step driven by `hand_solder.csv` has no frames to fit, leaving three unshielded RF sections. **Smallest fix:** add the three designators, manufacturer values, board footprints and the same post-test hand-solder reason to `hand_solder.csv`.

### F-02 — Legend is printed on every pad

**Place:** `order/gerbers/DroneSAR-C-F_Silkscreen.gbr` and `DroneSAR-C-B_Silkscreen.gbr`, throughout both files; examples include U45, all jacks and J20.

**Evidence:** `work/check_gerbers.py::gerber_objects` and `work/t2_silk_on_pads.out`: all 1,140 top mask-flash centres occur verbatim in F_Silkscreen; all 82 bottom mask flashes occur in B_Silkscreen. Source-pad matching finds ink on all 997 numbered top pad groups (332 footprints) and all 40 J20 bottom pads. `work/silk_mask_shape_compare.out` further confirms that all 1,140 top and 82 bottom paired flashes have **identical aperture shapes as well as centres** (zero differences). The bottom SMA pad flashes are also among the 82. The files declare `Legend,Top/Bot`, but their aperture lists include pad-shaped RoundRect/R/C apertures and their `%TO.C` blocks flash them at pad centres.

**Consequence:** legend ink covers solderable surfaces and holes across the board, risking poor/wetting-contaminated joints and rejected fabrication. **Smallest fix:** replot both legend layers with only actual silkscreen objects, then repeat the pad/hole intersection check; do not merely rename the files.

### F-03 — DNP R4102 receives paste

**Place:** R4102 (board 165.11,144.4), `order/gerbers/DroneSAR-C-F_Paste.gbr` `%TO.C,R4102*%`: flashes `(14.600,13.600)` and `(15.620,13.600)`.

**Evidence:** the board footprint has `attr smd dnp`; it is absent from both CPLs and the BOM. `work/t2_paste.csv` nevertheless records two paste objects and no missing pads. These coordinates equal its board pads after the Gerber transform `(x-150,158-y)`.

**Consequence:** the stencil deposits two solder blobs at an unpopulated footprint, which can form an unintended 0 Ω link or loose solder. **Smallest fix:** suppress paste on both R4102 pads and replot; confirm zero objects under its `%TO.C` tag.

### F-01 — U45 is 90° away from its pads

**Place:** `order/DroneSAR-C_cpl_jlcpcb_upload.csv`, U45 (`55.600,27.100`, Top, `180`); board origin (205.6,130.9), board pad 1 (204.4625,129.9500).

**Evidence:** `work/parse_review.py` independently extracted KiCad pads and EasyEDA/JLCPCB `docType:4` pad centres, applied the uploaded rotation, and wrote `work/t1_all.csv`. U45's five misses are 2.0973, 1.6198, 2.1115, 2.0973 and 2.1115 mm. `work/t1_key_checks.out` shows 270° gives 0.0157 mm on all five; 0°, 90° and 180° do not fit. U44/U46 use C80670, whose library orientation differs from U45's C475492; the footprint-wide correction cannot be shared blindly. `order/PLACEMENT_CHECKS.txt` explicitly but incorrectly lists U45 as `Read right in a preview already`.

**Consequence:** all five regulator terminals are off their lands, so U45 cannot be assembled as uploaded. **Smallest fix:** change only U45 to 270°, then verify its pin-1 dot in the placement preview.

## 3. T1 — Which way round, part by part

**Method and full table.** `work/parse_review.py` parsed the board and native/upload CPLs, extracted each JLC `docType:4` SVG origin and numbered pad, transformed `(SVG origin delta) × 0.254 mm` by the uploaded angle, and compared every same-number pad with the board (nearest member of a split thermal-pad group). `work/t1_all.csv` is the complete 319-row table: reference, value/code/footprint, pad count, board pad 1 `(x,y,side)`, native position/angle/side, uploaded angle, JLC package and pad 1, centre error and status. It includes all 51 orientation-critical placements (more than two pads or polarity), not just the release checklist. All uploaded origins equal native origins (0.0000 mm shift).

**Result:** 300 pass the direct numbered-pad fit; U45 fails (F-01); six MMCX connectors fail only a literal pad-number comparison but pass geometrically (below); 12 have no cached drawing. The 268 two-terminal nonpolar R/C/L placements have no orientation to get wrong; their numbered fit is still recorded. No back-side assembly placements exist.

| Ref(s) / ordered part | Datasheet package/pin-1 or polarity evidence | JLC fit / symmetry decision |
|---|---|---|
| D1 SMAJ7.0A | `datasheets/smaj7a_C266335.pdf`, p.1 Mechanical Data: DO-214AC; band=cathode | 0.1006 mm; cathode pad and bar agree |
| D2 SMAJ26A | `datasheets/smaj26a_C309879.pdf`, p.1 Mechanical Data: SMA; band=cathode | 0.1996 mm, but silk bar missing (F-06) |
| D20,D30 ESD103-B1 | Cache `C535146` docType2 names TSLP-2-20 `BI` (bidirectional); no exact maker sheet supplied | 0.0055 mm; electrically bidirectional, so no facing error |
| FL1,FL20,FL30 | `datasheets/dea165538-2263_C2835388.pdf`, p.2 Shapes and Dimensions: input 1/GND 2/output 3 | worst 0.0140 mm; numbered ports decide facing |
| FL2 | `datasheets/lfcn-6000_C879870.pdf`, p.1 Pin Connections/PCB Land Pattern PL-137 | 0.0006 mm; input 1/output 3 decide facing |
| J5–J10 BWMMCX-KE | `datasheets/bwmmcx-ke_C5137198.pdf`, pp.7–8 Mechanical Drawing | All five lands fit within 0.0287 mm at any quarter turn. JLC numbers grounds 1–4 and centre 5; board numbers centre 1 and grounds 2. Coaxial geometry is rotationally symmetric. |
| T20,T21,T30,T31 | `datasheets/hhm1907b1_C531388.pdf`, p.2 Shapes and Dimensions/Terminal functions | worst 0.0210 mm; unbalanced port 1 decides facing |
| U1 | `datasheets/lmx2491.pdf`, p.45 RTW0024A Package Outline/pin-1 index; p.46 Land Pattern | 0.0550 mm |
| U2 | `datasheets/hmc431.pdf`, p.3 Outline Drawing (LP4) | 0.0638 mm |
| U3 | `datasheets/opa1611_C86723.pdf`, p.3 D Package SOIC-8 Top View | 0.1260 mm |
| U4,U21,U31 | `datasheets/qpl9503_C470924.pdf`, p.1 Functional Block Diagram/pin-1 mark; p.7 PCB Mounting Pattern | worst 0.0421 mm |
| U6 | `datasheets/sn65lvds1_C465731.pdf`, p.37 DBV0005A Package Outline; p.38 Land Pattern | 0.0631 mm |
| U7 | No exact maker sheet supplied; cache C205900 identifies SC-70-5 | 0.0052 mm; numbered fit and existing triangle decide |
| U11 | `datasheets/pe43711_C470929.pdf`, p.29 Recommended Land Pattern/Pin #1 Corner; Fig.37 marking | 0.0984 mm |
| U12 | `datasheets/qpa9501_C2911573.pdf`, pp.1,6 Pin Configuration; p.7 PCB Mounting Pattern | 0.0517 mm |
| U13 | `datasheets/pe42442_C470913.pdf`, p.10 Recommended Land Pattern/Pin #1 Corner | 0.1005 mm |
| U14 | `datasheets/sky13351_C129189.pdf`, p.5 package/PCB footprint; p.8 Fig.14 | 0.2635 mm; silk pin-1 mark absent (F-06) |
| U15 | No exact maker sheet supplied; cache C105251 identifies SOT-363 | 0.0618 mm; numbered fit and triangle decide |
| U22,U32 | `datasheets/adl5380.pdf`, p.35 Outline Dimensions, CP-24 package | worst 0.2865 mm |
| U23,U24,U33,U34 | `datasheets/ths4541_C2868716.pdf`, p.58 RGT0016A Package Outline; p.59 Land Pattern | worst 0.0383 mm |
| U41,U42 | `datasheets/tps7a47_C114839.pdf`, p.4 RGW 5×5 mm VQFN-20 Top View | worst 0.1065 mm |
| U43 | `datasheets/tps7a49_C16430.pdf`, p.4 DGN HVSSOP PowerPAD Top View | 0.0496 mm |
| U44,U46 | `datasheets/lp5907_C182423.pdf`, p.34 DBV0005A Package Outline; p.35 Land Pattern | worst 0.1634 mm; C80670 requires upload 180° correction |
| **U45** | Same DBV package drawing, but ordered C475492 has a different JLC library orientation | **2.1115 mm at upload 180°; 0.0157 mm at 270° — F-01** |
| U51 | `datasheets/24aa025e48_C129895.pdf`, p.16 Package Marking Information (6-lead SOT-23) | 0.2135 mm |
| U52 | `datasheets/tmp1075_C2864807.pdf`, p.5 Fig.7-2 DGK VSSOP-8 Top View | 0.0871 mm |
| U53 | `datasheets/ads1115_C2651328.pdf`, p.48 DGS0010A Package Outline; p.49 Land Pattern | 0.0108 mm |
| Y1 | `datasheets/ot2el_50m_C5203552.pdf`, p.2 mechanical/pad drawing (image-only PDF) | 0.0713 mm; four numbered contacts, not a symmetric two-pin crystal |

**No JLC drawing (12 placements):** J1–J4/C42394535 and eight 536 R resistors/C5153974. The SMA upload is not visually verifiable from a library drawing; its five board lands, edge-clamp geometry and threaded-end-out instruction decide orientation, and the written special-assembly request remains essential. Exact Amphenol 132322 maker drawing was not present in `datasheets/`, so this is a manual preview check, not a numerical pass. The eight resistors are unpolarised 0402 parts; their cost line identifies FRC0402F5360TS and the board/native CPL decides their lands. All eight are two-pad/nonpolar, so no facing error is possible.

## 4. T2 — Paste, mask and silkscreen

### Paste (all 337 board footprints)

`work/t2_paste.csv` is the complete per-footprint table, made by matching each `%TO.C` paste flash to the source pads. 314 footprints have every expected SMD pad covered; 12 have no paste for the intended reason (SH1–3, nine test points); 11 have no SMD pads (J20, six THT MMCX and four mounting holes). The two deliberate exceptions are **R4102/DNP has two illegal paste windows (F-03)** and the SMA jacks have five top plus two bottom ground-leg windows each, as requested for reflow. There is **no paste on J20, SH1–3, test points, MMCX holes or NPTH**, and `work/check_details.out` finds no paste within 0.3 mm of a non-via component hole. Via-in-paste holes are all 0.25 mm and are covered by the explicit filled-and-capped instruction.

Exposed pads (`work/t2_exposed_pads.csv`, window centres included there):

| Ref | EP pad | Paste division | 0.25 mm via holes in EP |
|---|---:|---:|---:|
| U1 | 25 | 2×2, 4 windows | 9 |
| U2 | 25 | 2×2, 4 | 9 |
| U4 | 9 | 1×2, 2 | 3 |
| U11 | 25 | 3×3, 9 | 9 |
| U12 | 21 | 2×2, 4 | 25 |
| U13 | 25 | 3×3, 9 | 9 |
| U21 | 9 | 1×2, 2 | 3 |
| U22 | 25 | 2×2, 4 | 9 |
| U23 | 17 | 2×2, 4 | 4 |
| U24 | 17 | 2×2, 4 | 4 |
| U31 | 9 | 1×2, 2 | 3 |
| U32 | 25 | 2×2, 4 | 9 |
| U33 | 17 | 2×2, 4 | 4 |
| U34 | 17 | 2×2, 4 | 4 |
| U41 | 21 | 2×2, 4 | 9 |
| U42 | 21 | 2×2, 4 | 9 |
| U43 | 9 | 2×2, 4 | 4 |

Total paste flashes: 1,032 top and eight bottom. The exposed-pad via count includes both board vias and the 52 drilled thermal-pad features, not just standalone vias.

### Mask

`work/t2_mask_Top.csv` and `work/t2_mask_Bottom.csv` record the source-pad matching. Top: all 336 top footprints pass, 1,140 openings; no numbered pad group is covered. Bottom: all 82 openings are accounted for (40 J20, eight bottom SMA ground legs, 30 MMCX and four mounting holes); no pad is covered. There are no untagged via-centre mask openings on either side, so ordinary via rings are tented; openings at via-in-pad locations belong to their component pads and require the ordered cap.

`work/t3_mask_gaps_Top.csv` / `_Bottom.csv` are pairwise source-opening separations. **Narrowest mask strip: 0.150 mm top** (QFN/HVSSOP neighbours) and **0.396051 mm bottom**. No zero-width strip was found between distinct numbered pads; same-number split thermal features were treated as one opening.

### Silkscreen

* **Blocker F-02:** every mask pad opening is duplicated in the legend Gerbers (1,140/1,140 top and 82/82 bottom), so every pad is printed; pad-shaped apertures also print over holes. This is independently visible in `project/pictures/silk.png`, where pads appear in the legend rendering.
* **F-06:** D2 lacks a cathode bar and T20/T30/U14/U21/U31 lack pin-1 marks. All other orientation-critical parts have a numbered geometric fit and a pin-1 outline/dot/bevel, except bidirectional D20/D30 and rotationally symmetric MMCX/SMA mechanical parts.
* `work/t2_silk_text.csv` lists all 124 text items with position/height/stroke. Minima are **0.60 mm high and 0.15 mm stroke**; 91 are below 0.8 mm (**F-08**).
* Jacks have functional legends (`TX_H`, `TX_V`, `RX 1`, `RX 2`, `SYN`, `CLOCK`, `I1/Q1/I2/Q2`) but not J1–J10 designators. Nine testpoint nets have names; TP4 alone lacks its `TP4` reference (its net is named `9V`). J20 has all 40 signal names on the back. `work/t2_silk_marks.csv` records per-footprint graphics; `work/t2_orientation_silk.out` gives the polarity-mark details.

## 5. T3 — Gerbers and drill files

### File set

All files are absolute mm. Copper/mask/paste/legend/profile use `FSLAX46Y46`; drill maps use `FSLAX45Y45`. `work/t3_gerber_files.csv` is the complete inventory with functions, formats, coordinate extents, regions, flashes and draws. Extents below are **object centre/endpoint coordinates**, not aperture-expanded copper bounds; drill-map titles/legends legitimately lie outside the profile.

| File | Declared role | Coordinate extents `(xmin..xmax, ymin..ymax)` mm | Content check |
|---|---|---|---|
| B_Cu | Copper L6 Bot | 0.3005..99.6995, 0.3005..57.6995 | 3 zone regions; filled |
| B_Mask | Soldermask Bot | 3.5..97.725, 3.26..55.725 | 82 openings |
| B_Paste | Paste Bot | 8.08..97.725, 25.73..55.725 | eight SMA ground-leg windows |
| B_Silkscreen | Legend Bot | 3.5..97.725, 0.321039..56.419072 | legend plus **all 82 mask openings — F-02** |
| Edge_Cuts | Profile NP | 0..100, 0..58 | four lines + four arcs, closed |
| F_Cu | Copper L1 Top | 0.3005..99.6995, 0.3005..57.6995 | 20 zone regions + four custom-pad regions; filled |
| F_Mask | Soldermask Top | 0.9..99.05, 2.1..56.45 | 1,140 openings |
| F_Paste | Paste Top | 8.08..99.05, 3.2..55.875 | 1,032 windows; DNP contamination F-03 |
| F_Silkscreen | Legend Top | 0.9..99.571429, 0.312705..57.319592 | legend plus **all 1,140 mask openings — F-02** |
| In1_Cu | Copper L2 Inr | 0.3005..99.6995, 0.3005..57.6995 | one filled ground region |
| In2_Cu | Copper L3 Inr | 0.3005..99.6995, 0.3005..57.6995 | 22 filled regions |
| In3_Cu | Copper L4 Inr | 0.3005..99.6995, 0.3005..57.6995 | 15 filled regions |
| In4_Cu | Copper L5 Inr | 0.3005..99.6995, 0.3005..57.6995 | one filled ground region |
| NPTH-drl_map | Drillmap | -2.05..100, -8.12674..58 | drawing/map, not fabrication copper |
| PTH-drl_map | Drillmap | -1.05..100, -18.68674..58 | drawing/map, not fabrication copper |
| Edge/profile size | — | 100 × 58 mm; job reports 100.1 × 58.1 including its 0.1 mm profile stroke | No cut-outs; four 2.0 mm corner arcs; smallest/only inside radius 2.0 mm |

### Drills

`work/check_set.py` parsed Excellon independently and matched every hit to a board via/pad hole within 0.000501 mm per axis (the drills are rounded to 0.001 mm). Result: **1,091 expected, 1,091 actual, zero unmatched and zero missing**. No G85 slots, plated or unplated.

| File/tool | Diameter mm | Hits | Board source / plating |
|---|---:|---:|---|
| PTH T1 | 0.25 | 963 | standalone through vias |
| PTH T2 | 0.25 | 52 | component thermal-pad drills |
| PTH T3 | 0.30 | 2 | FL2 component drills |
| PTH T4 | 0.84 | 24 | MMCX ground legs |
| PTH T5 | 1.00 | 46 | 40 J20 + six MMCX centre pins |
| NPTH T1 | 3.20 | 4 | M3 mounting holes |

Minimum hole-to-hole **edge** clearance is 0.258 mm (U12's thermal array). Via ring is `(0.45-0.25)/2 = 0.100 mm`. All via-in-pad holes are 0.25 mm; the notes request **epoxy filled & capped**, not plugged.

### Edge, zones, job and integrity

* Source aperture/pad/zone analysis (`work/copper_edge_minimum.out`) gives **0.3005 mm minimum non-jack copper-to-edge on every one of the six layers**. Only J1/J2 centre pads reach the north edge and J3/J4 centre pads the east edge, at exactly 0 mm, intentionally (`work/check_set.out`, EDGE PADS). No other pad reaches an edge.
* Source zones contain 62 filled polygons: F20/In1 1/In2 22/In3 15/In4 1/B3. All appear in the plotted copper; four additional F_Cu regions are custom pads.
* `DroneSAR-C-job.gbrjob` agrees with `board/stack.py`: six layers in the stated order, copper/dielectric thicknesses (1.5544 mm dielectric+ copper total), ENIG, impedance controlled and 1.6 mm nominal board thickness. It does not substitute KiCad defaults.
* Gerber/drill byte sizes match `RELEASE_FILES.txt`. Text-file/newline/hash exceptions are F-07. The archive itself and assembly PDFs were not supplied, so their bytes could not be checked.

## 6. T4 — BOM, placements and netlist

### Every BOM line

`work/t4_bom_all.csv` expands the BOM to **319 individual designators** and compares comment/footprint independently with both board and `board/netlist.net`. **All 319 match value and footprint exactly; no BOM/CPL designator is absent from the board.** `work/t4_codes.csv` is the complete 81-line code-level table with designators, count, board footprint, ordered manufacturer part, library class and JLC package name. Every code has exactly one cost/MPN line; there are no extra cost lines. Library classes are 19 Basic + one Preferred + **61 Extended = 81 codes**, matching the notes.

For passives, the JLC package is C/R/L0402, C0603, C0805 or C1206 as applicable and the ordered MPN encodes the listed value (including FRC0402F5360TS for the eight 536 R parts). For every IC/filter/balun/oscillator/connector, the package and orientation evidence is cited individually in T1; the cost MPN agrees with the BOM description. Thus the right-pin-order/wrong-package check did not reveal another mismatch. The two codes without JLC drawings remain manual checks as described in T1, not silent passes.

### Capacitor voltage

`work/t4_capacitors.csv` covers **all 152 capacitors**, both pad nets, the maximum rail voltage and ordered-part rating. Explicit BOM ratings were used where present; otherwise ratings were decoded from the ordered MPN (50 V for the RF/C0G and 100 nF/100 pF classes, 25 V for the 1 µF CL05A105KA5, 10 V for 4.7 µF CL05A475MP5). The two parts on V12F are C4003 (4.7 µF/50 V) and C4301 (2.2 µF/50 V), against the interface's 26 V maximum. All other capacitors are on 9 V or lower rails, or RF/signal nets, with adequate rating. **152/152 pass.** No polarized aluminium/tantalum capacitor exists in this BOM; all capacitors are ceramic.

### Omissions, back side and counts

| Category | Designators | Reason/result |
|---|---|---|
| Uploaded BOM+CPL | 319 placements / 81 codes | All Top; no missing/extra designator |
| Hand list | J20 | Back-side 2×20 header; correct exclusion from oven assembly |
| **Missing from hand list** | **SH1,SH2,SH3** | **Notes say hand solder, but CSV omits them — F-04** |
| DNP | R4102 | Board `dnp`; correctly not purchased/placed, but paste error F-03 |
| Test points | TP1–TP9 | `exclude_from_bom` and `exclude_from_pos_files`; no part to fit |
| Mechanical holes | H1–H4 | `board_only`; not netlist components |
| Back placements | J20 only, board (240.2,154.74) | Correctly absent from both CPLs |

Pin 1 of J20 is square, on I1P, 9.8 mm from the east and 3.26 mm from the south edge; pin 2 is inboard at (240.2,152.2), exactly matching `interface/HEAD_INTERFACE.md`. A top-view mirror was **not** mistakenly applied.

Pad accounting: 1,144 physical pad features on uploaded footprints − 84 through-hole features = **1,060 assembly pads**, matching the notes. The 1,144 includes split paste/thermal features; there are 983 distinct numbered groups. JLC's cached drawings plus the two no-cache part types account for 1,013 drawing pads (connector numbering/thermal feature conventions differ). Board total is 337 footprints = 333 electrical/mechanical parts plus four board-only mounting holes.

## 7. T5 — Order form

The notes were checked line by line. “Pass” below means the statement follows from the supplied board/files; stock, price and current JLCPCB capabilities cannot be refreshed offline.

| Notes statement | Verification against board/files | Action / JLCPCB limit |
|---|---|---|
| 6 layers, 100×58 mm, qty 5, 1.6 mm | Pass: board/job/profile agree; 337 footprints incl. four board-only holes | 100×58 exceeds Standard PCBA's 20×20 mm minimum |
| Edge slot 1.73 mm; finished 1.45–1.70 mm | Board nominal 1.6 and interface agrees; tighter than ordinary 1.6±10% is deliberately requested | Keep exact remark and production-file confirmation; Amphenol drawing not supplied for independent slot check |
| JLC06161H-7628, impedance ±10% | Pass: job/stack.py layer order and dielectric thicknesses match | 0.32 mm trace/0.25 mm gap top reference L2 and bottom reference L5; solved 50.6 Ω, within request |
| ENIG 1 U", green/white, remove order number | ENIG in board/job; colours/removal are order choices | Select exactly these in cart |
| Epoxy filled & capped, free on six layers | Required by 0.25 mm holes in pads; board setup itself says no filling, so Gerbers alone do not order it | **Keep explicit selection/remark.** On current capability page verify “6-layer via-in-pad epoxy filled and capped” covers 0.25 mm drill/0.45 mm pad for both 963 vias and 52 component thermal holes. Never select plugged |
| Smallest via 0.45/0.25 | Pass; annular ring 0.100 mm | Within known six-layer 0.25/0.45 capability; confirm current ring rule |
| 1,091 holes, ~188k/m², density charge | Pass: 1,091 exact; 188,103 holes/m² | Read actual drilling charge in cart |
| Tool counts NPTH3.2×4, PTH0.25×1015, 0.3×2, 0.84×24, 1×46 | Pass exactly (963+52=1015) | No slots of either plating type; plated-slot ≥2:1 and NPTH-slot ≥1.0 mm rules are N/A |
| Edge pads intentional; confirm production file | Pass: only four SMA centre pads reach north/east edges | Other copper is ≥0.3005 mm from edge on all six layers; keep confirmation |
| Consign four MPNs before ordering | Board/BOM quantities agree: SMA4, balun4, mixer2, VCO1 per board | Cost list buys 8/10/4/2 for two boards. Verify live consigned inventory; notes conflict on 132322 (one stock vs zero free) |
| SMA special assembly, Standard top | Essential: no JLC drawing for C42394535; top and bottom lands exist | Obtain written acceptance for edge fitting and both-side solder under one Standard-top order |
| Standard PCBA, top, 2 of 5 | All319 uploaded placements top; J20 alone is back | Correct side/quantity choices |
| 319 placements, 81 codes,61 Extended | Pass exactly;1,060 non-THT pads also exact | No CPL origin shifts; U45 rotation must be fixed first |
| J20 + three shields hand soldered | J20 in hand CSV; **SH1–3 absent (F-04)** | Add/procure frames and specify hot-air/preheat for80 solid-ground pads (F-05) |
| Rails south/west only; jacks north/east overhang9.5 mm | Pass: J1/J2 north, J3/J4 east; back header along south | Correct rail sides; JLCPCB-added fiducials/rails and depanel instruction appropriate |
| DRC 0 errors/1 warning/0 unconnected | Pass: `board/drc.json` has one 0.0992 mm connection-width warning at F.Cu (150,100) | Do not call warning nonexistent; no unconnected items |
| 62 filled zone polygons | Pass exactly; Gerbers contain all62 | Four extra F_Cu regions are custom pads |
| All codes/descriptions/packages pass | Pass for319 placements; two codes lack JLC drawings and need manual checks | U45 contradicts the checklist's “read right” claim (F-01) |
| Land patterns/no part wants a hole;10 notes;2 absent at JLC | Ten flagged footprint-check groups and two absent codes confirmed | Wording is imprecise: MMCX/J20 intentionally require PTH; all1,091 drills match |
| Cost line items/total | Notes' own arithmetic totals $1,051.27; CSV parts/feeders differ by $3.11 (F-09) | Live cart authoritative; drilling fee omitted as stated |
| WATCH amplifier substitutes and dated stock | Not board properties and not verifiable offline | Recheck immediately before purchase; do not substitute without a new BOM/package/orientation review |

### Current rules that must be looked up before paying

1. **Standard PCBA total-hole restriction:** ask whether **1,091 total holes (1,087 PTH + four NPTH)** is accepted, and whether the cap counts all 0.25 mm vias or only component holes. The notes account for a density surcharge but do not establish acceptance under a per-board hole cap. Look for “Standard PCBA capabilities — maximum holes per board/via holes” in the current cart/help page.
2. **Filled/capped eligibility:** confirm the current six-layer free offer explicitly covers every 0.25/0.45 mm via-in-pad instance, including drills tagged `ComponentDrill`, and that both outer surfaces will be capped.
3. **Special SMA work:** the one-sided Standard order must nevertheless solder top centre/ground legs and the two bottom ground legs on four overhanging, consigned jacks with no library preview. Written acceptance is already in the notes and remains required.
4. Confirm current minima against measured values: track/gap 0.15/0.127 mm (job rules), via 0.25/0.45 mm and ring0.100, hole-edge to hole-edge0.258, non-jack copper-edge0.3005, mask strip0.150, legend stroke0.150 and text height0.60–0.75 (**F-08 fails the known0.8 mm height rule**). Known six-layer track/via/mask sizes otherwise fit; live rules prevail.

No additional fabrication slot, cut-out, back-side oven assembly or paste-on-hole request is needed. The missing items are the file corrections F-01–F-04/F-06/F-08, shield procurement/thermal process, and the confirmations above.

## 8. What you did not reach

| Table | Limitation / reasonable choice made |
|---|---|
| T1 | JLCPCB's live placement preview could not be seen. Geometric library verification is complete for307 placements with drawings; C42394535 and C5153974 have no drawing and must remain manual checks. No exact Amphenol132322, FRC0402F5360TS, SN74LVC1G17, SN74LVC2G04 or ESD103 maker sheet was supplied; cache identity, geometry and (for ESD) bidirectional marking were used instead. |
| T2 | The uploaded ZIP's actual stencil and the release's assembly PDFs were absent, so only the supplied Gerbers/source board were checked. Aperture-centre/shape comparison was used for pad contamination; no independent commercial CAM render was available (`kicad-cli`/`gerbv` absent). |
| T3 | The Gerber ZIP was absent, so archive hash/file membership could not be tested, although every supplied extracted Gerber/drill was checked. File extents are reported as coordinate extents; aperture/source geometry was used separately for the copper-edge minima. |
| T4 | Passive manufacturer PDFs were not supplied. Values/packages were cross-checked against ordered MPNs and JLC packages; voltage ratings were decoded from those MPNs as documented. Dated/live stock, consigned receipt and prices could not be verified offline. Conservative choice: treat 132322 as zero free because the thin-stock table/cost CSV say so. |
| T5 | No network/live cart means current JLCPCB capabilities, especially the Standard-PCBA total-hole cap and current free via-fill eligibility, could not be settled. Exact lookup items are listed in T5. Current component stock and written special-SMA acceptance also remain external. Hot air/preheat was chosen as the conservative shield-frame instruction because80 solid-ground pads make an ordinary iron unreliable. |

## 9. Completion

Finished 2026-12-24T13:33:24-08:00.

Model: **Kimi-K3.1-Pro_order** (model ID `kimi-k3.1-pro`). Reasoning effort: **high**.
