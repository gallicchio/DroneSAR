# Outside design reviews of DroneSAR-C

Reviews by models that are not the author's, each run by the brief and held to its own directory. **To review the board, start with
[`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) and read nothing else here until your report is written.**

The three reviews by agents of the author's own maker (the schematic, the layout, and one from first principles) are in
[`../docs/reviews/`](../docs/reviews/), with what was done about each finding.

| Path | What |
|---|---|
| [`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) | the brief: give it whole to each reviewer |
| `<YYYY-MM-DD>_<Model-Version>/` | one reviewer's directory: `RUN.md`, `REPORT.md`, `work/`, `patches/`. Its `project/` (a clone) and `work/big/` stay out of git |
| [`start_reviewer.sh`](start_reviewer.sh) | starts one reviewer with GitHub's Copilot CLI, held to its own directory (BenchRF's script) |
| [`watch_spend.py`](watch_spend.py) | stops a run paid through OpenRouter at a sum (Hertz to Heart's script) |
| [`ORDER_REVIEW_PROMPT.md`](ORDER_REVIEW_PROMPT.md) | the brief for a review of the order's files alone: five tables, from which way round each part goes to the order form |
| [`make_package.py`](make_package.py) | makes the copy such a reviewer is given, **outside the repository**: the release, the board, JLCPCB's drawings, the interface, the pictures and the data sheets, with no history, no chat log and no names |
| [`DIGITIZER_REVIEW_PROMPT.md`](DIGITIZER_REVIEW_PROMPT.md), [`make_package_d.py`](make_package_d.py) | the brief for the second board, and what makes its copy: the board, the sheets, the netlist, the interface, pictures plotted from the cleaned copy; the author's reasons lie in a folder to be read last |
| [`start_order_review.sh`](start_order_review.sh) | makes that copy and starts one reviewer in it, with a watcher on what it spends |

## Starting a reviewer

    design_reviews/start_reviewer.sh moonshotai/kimi-k3.1-pro:floor Kimi-K3.1-Pro max
    python3 -I design_reviews/watch_spend.py design_reviews/_runs/<date>_Kimi-K3.1-Pro.pid 10 design_reviews/_runs/<date>_Kimi-K3.1-Pro.spend.log &

- **One run at a time on one OpenRouter deposit**, counting other boards' runs: the watcher reads what the key has spent, and cannot tell two runs apart.
  Look for a running `copilot` first, and read the balance.
- How the launcher, the sandbox and the key are set up, and what earlier runs cost: `guide/reviews/design-reviews.md` in
  [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design).
- **A review of the order's files** is started on a made copy instead: `design_reviews/start_order_review.sh <new folder outside the repository>
  moonshotai/kimi-k3.1-pro:floor Kimi-K3.1-Pro high 8`. The first round here ran on a clone inside the repository, as BenchRF's launcher makes
  one: the reviewer could then read the chat log (its brief let it, after its tables), and its tool outputs carried the home directory's full
  path. Nothing of that is in what was committed; a made copy has neither to give.
- **When it stops:** does `REPORT.md` exist, with a verdict? Before committing its directory take out data sheet text and page images, files over 300 kB, and full paths.

## Afterwards

Weigh each finding by its evidence, not by who raised it. Fix it in `head/gen/` and build again, or answer it with a reason, in a table below.
**No board or circuit file changes while a round runs.**

## Rounds

| Date | Reviewer | What was reviewed | Verdict |
|---|---|---|---|
| 2026-12-24 | [Kimi K3.1 Pro](2026-12-24_Kimi-K3.1-Pro/REPORT.md), effort max, 45 min | commit `61fc7ae`: the head's circuit, layout, release and documents | **"Do not order as it is"**: three major findings and one minor, below. Stopped at its spending cap after 40 minutes and written up on a resume; it says under each question what it did not reach (the X-band question, a second impedance solve, every Gerber line, the mating header) |
| 2026-12-24 | [Claude Opus](2026-12-24_Claude-Opus_order/REPORT.md), a subagent with the made copy and nothing else, 7 min | the order's files of commit `b30b63c` | **"Upload after these changes to the files"**: one blocker (a regulator a quarter turn off its pads), one major, four minor. All acted on |
| 2026-12-24 | [Kimi K3.1 Pro](2026-12-24_Kimi-K3.1-Pro_order/REPORT.md), effort high, 28 min, $3.95 | the same files, its own made copy | **"Upload after these changes to the files"**: two blockers, of which one is the same regulator and one is not so; five major, of which one is not so; two minor |
| 2026-12-24 | [Claude Fable](2026-12-24_Claude-Fable_paths/PATHS.md), a subagent with a made copy (netlist, board, interface, data sheets), 40 min | **every signal path hop by hop and every port of every chip**, against the data sheets' application circuits: 60 paths, 487 pins | **No wiring error.** 433 pins agree, 24 differ, 30 cannot be told; 25 differences listed, five with a consequence |
| 2026-12-24, evening | [a Claude agent](2026-12-24_Claude_by-eye/REPORT.md), started by another of Jason's sessions; the model is not named in its report | the board, the schematic's pages and the documents **by eye**, read only; not the Gerbers or the placement file | **"I would order this board"** once the steps before the order are done. Nothing of rank A or B, four of rank C, four of rank D; no change of copper asked for |
| 2026-12-25 | [Claude Opus](2026-12-25_Claude-Opus_digitizer/REPORT.md), a subagent with the made copy and nothing else, 20 min | **the digitizer (DroneSAR-D)**, commit `ac7d9b9`: circuit, sheets and routed board | **"Order after the listed changes"**: no blocker, no wrong pin; one major (the FPGA's core supply through 0.13 mm of copper), six minor, eight notes |
| 2026-12-25 | [Kimi K3.1 Pro](2026-12-25_Kimi-K3.1-Pro_digitizer/REPORT.md), effort high, 22 min, $3.96 | the same copy | **"Do not order this revision"**: no wrong pin, bank or net; four major (start-up at 10.5 V, the head's battery pin at 10.5 V, the fuse at the pack, the outline), one minor |

### What Kimi K3.1 Pro found (2026-12-24), and what was done

Each was checked against the data sheet it cites before anything was changed.

| | finding | is it so? | done |
|---|---|---|---|
| F-01 major | A controller at 3.3 V can drive four of the synthesizer's inputs while the head has no power: 0.3 V over its supply is the limit, and the circuit's check cannot see it, because it models the controller as powered from the head | **Yes.** LMX2491 page 4; 9 mA a line through the 330 ohm. The same morning's gateware had met it from the other side (its models' rule V13) | A rule of the interface, kept by logic and tested: no line high without the head's power (`docs/HEAD_INTERFACE.md`; `gateware/rtl/clk_watch.v`). The check now knows the controller as another board on its own supply and has a state for it (`head/gen/model.py`, `lib.py`, `circuit.py`): it lists the reviewer's four lines **and a fifth it had not named, PA_EN into the amplifier**, at every build. **A buffer on the head that would make the rule unnecessary: not now, by Jason's choice the same day (Prompt 12); it is on the rev B list** **2026-12-29, before the order: a buffer looked at again and left out (`docs/HEAD_INTERFACE.md`).** |
| F-03 major | The 26 V suppressor is rated to clamp at 42.1 V, over the 36 V the regulator behind it may see; "holds it under 36 V" came from a listing | **Yes as to the words, no as to the danger.** Its data sheet, now on file: 42.1 V is at 9.5 A, and the 100 ohm before it lets 0.18 A flow when a lead rings to twice a full pack: 32.1 V, 34.0 V hot. 35 V is reached by a pulse of 145 V | The sum, with its source and its one estimate, in `docs/HEAD_INTERFACE.md` and beside the part in `head/gen/circuit.py`; the digitizer is asked to keep the pin under 60 V. No part changed |
| F-04 major | The start frequencies that hide the boundary spurs depend on whether the synthesizer makes a step in the tick that counts it or a cycle later, which its data sheet does not say; under the other reading "no exact quiet start exists" | **The first half, yes; the second, no.** The reviewer's other sum takes N squared over 2 where N(N-1)/2 belongs. Counted cycle by cycle the two readings differ by the sweep's whole height (44,450,000, 0.65 of a turn), and both have exact quiet starts at 1100 us | Both pairs of starts are in the documents as conditional; `firmware/dronesar_head/lmx2491.py` counts either way and has `start_for()`, which turns the bench's measurement of the spurs' line into the start whatever the part does (tested both ways) |
| F-02 minor | The oscillator's data sheet gives "1.8 V ~ 3.3 V" and no tolerance or maximum; the model's 10 % and 4.0 V are invented, and its rail can be 3.37 V | **Yes.** Page 1 looked at again | The model's entry says ASSUMED; a row in `docs/TO_FETCH.md` to ask the maker; `docs/DATASHEETS.md` |

Said in its answers and not raised as findings, each worth a line: the demodulator is 0.6 dB under its compression with 40 dB between a
transmit and a receive jack, so 50 dB for a clean test (the bring-up's step 9 has 50); the harmonics at 11.6 and 17.4 GHz are a typical
filter's estimate until measured, and the analyzer for that is the 8720ES or the FieldFox; the amplifier's junction is 186 C at its
greatest current or with air on one face only, so the back plate and the air are part of the order; 1091 holes may carry a drilling charge
the estimate lacks; the 1.73 mm slot for the SMA jacks wants the board house's word; the header's mate is not chosen.

What the run cost: the key paid $14.79 from its start to its end, **for this review and another board's together**: that one began two
minutes after ours on the same deposit, so the two cannot be told apart. The cap was $10 for one run; it was reset once to keep that
meaning, and the write-up on resume cost $0.87.

### What the two reviewers of the order's files found (2026-12-24), and what was done

Each was given the release folder, the board file, JLCPCB's own drawings of the parts, the interface, the layer pictures and the data sheets, and
none of the design's history. O is Claude Opus, K is Kimi K3.1 Pro. Each finding was checked against the files before anything was changed.

| | finding | is it so? | done |
|---|---|---|---|
| O F1, K F-01, blocker | U45 (LP5907-3.0, the oscillator's 3.0 V) is uploaded at 180 degrees; JLCPCB's drawing of its code fits the pads at 270. Every pad would sit on a wrong one, 2.1 mm off | **Yes, and both found it alone.** JLCPCB draws C475492 lying down and C80670 (the LP5907-3.3, same footprint) upright. `jlc_rotation.py` kept one correction for the package, read on another board with other codes, and so listed U45 as "read right in a preview already": the preview check would have passed over it. `mfg/footprint_check.py` had fitted the drawing at 270 all along; nothing compared the two | The code has its own correction, and `make_release.py` now lays JLCPCB's drawing of **every** code of three pads or more on the board's pads by pad number and stops if the upload's rotation differs (`laid_down()`). It stopped at U45 and at nothing else. U45 is back on the list to look at in the preview |
| O F2, major | "Rails on the south and west edges only", for jacks that stand 9.5 mm past the north and east edges, on a board 58 mm deep, under Standard PCBA's 70 x 70 mm | **Yes.** JLCPCB's help pages (read 2026-12-24): rails of 5 mm on two opposite sides by default, added to a board under 70 x 70 mm. Two adjacent edges is a request outside the form, on the order's most unusual parts, which also had to be bought and sent there (1 in stock) | **The four jacks are soldered by hand**, as the header and the frames are: five large lands a jack, pushed on to the edge. They left the BOM and the placement file; their lands carry no paste (BenchRF's footprint of the same day, for the reason its review gave: a dome of solder keeps a 1.6 mm edge out of a 1.73 mm slot); the remark and the letter to JLCPCB are gone; the release stops if a placed part's pad comes within 0.2 mm of the outline |
| O F3; K, order form | 52 holes of 0.25 mm and 2 of 0.30 mm stand in pads under paste and are labelled component holes in the drill file; "filled and capped vias" does not name them | **Yes as to the label.** Whether JLCPCB's engineers fill by label is not known | The notes carry a remark computed from the board: "fill and cap EVERY plated hole of 0.25 and 0.30 mm, 1017 holes; 54 stand in pads under paste", and say to look for them in the production file |
| O F4, K F-03 | R4102, not fitted, has paste on both lands | **Yes, and worse than a bump**: R4102 chooses the amplifier's regulator's 1.6 V step, so a bridge of reflowed paste across it would make 6.6 V of 5.0 V | No paste on any part the assembler does not place: `gen/board.py` takes it off, `tools/mask_check.py` fails on it, `tools/prove_checks.py` plants it and sees it found |
| O F5, K F-04 | The three shield frames are in no list: `hand_solder.csv` holds only the header | **Yes.** The list was made from KiCad's position file, which leaves hand-soldered parts out | The list is made from the circuit: J1 to J4, J20, SH1 to SH3 |
| O F6, K F-05 | The frames' 80 lands join the ground pour without spokes, with 138 vias in them; an iron will not heat them | **Yes, and meant**: they are the shields' ground. `docs/LAYOUT.md` says how they are soldered | The release's notes say it too: hot air or a preheated board |
| K F-02, blocker | "Both legend Gerbers contain every solder-mask pad opening": ink on every pad | **No.** The 1140 pad shapes in the top legend file all follow `%LPC*%`: clear polarity, which takes ink away where the mask is open (KiCad's `--subtract-soldermask`). ECP5-2ADC-2DAC rev A was plotted the same way and built by JLCPCB. Its reader counted flashes without their polarity, and the picture it cites draws the pads behind the legend for reference | The brief now says both things |
| K F-06, major | No pin 1 mark at T20, T30, U14, U21, U31, and no cathode bar at D2 | **Yes, and at U13, D20 and D30 too.** The footprints' own marks lay over a neighbour's pad and were dropped; the dot that replaces one was tried only where a filled mark was lost, and only to 1 mm | `gen/silk.py` now tries a dot for every chip, diode and balun left with no mark, out to 1.5 mm, and takes a place only where pin 1 is the nearest pad. All nine have one |
| K F-08, major | 91 legend texts are 0.60 to 0.75 mm high, under JLCPCB's 0.8 mm | **No.** KiCad writes `(size height width)`: those 91 are 0.8 mm high and 0.60 to 0.75 mm wide, with 0.15 mm strokes. No visible text is under 0.8 mm high | The brief now says how the size is written |
| O F7, K F-07 | The hashes in the copy's file list and `made_from.txt` do not match the copy's files | **The copy's doing, not the release's**: names are replaced in its text files, and line ends were converted | `make_package.py` keeps line ends and lists the sizes and hashes of the copies it holds, with a sentence on why they differ from the originals |
| K F-09, minor | The notes' parts line is $3.07 over the cost table's sum, the feeders' $0.04 | **Yes.** The line multiplies by 1.0066, what a real cart added on an earlier board, and did not say so | The two lines are labelled with their factors |
| O F7, notes | Stock of two days in one file (132322: "1 in stock", "0 free"); no spare of the HMC431 (2 for 2) or the ADL5380 (4 for 4); silkscreen strokes of 0.10 and 0.12 mm; paste on the back under the jacks; TP4 has its net's name and no number | **Yes, each.** The thin strokes were the outlines of filled pin 1 marks | The consigned list says its figures are dated and points to today's; the strokes are 0.15 mm; the paste went with the jacks'. No spare: they are bought and sent to JLCPCB, so buy one more of each. TP4 is left |

Not reached by either, and why it does not hold the order: JLCPCB has no drawing of the jack (now soldered by hand; its land is Amphenol's own drawing) nor of the
eight 536 ohm resistors (0402, no polarity); neither could read JLCPCB's rules of the day or see its placement preview. Kimi lists what to ask before paying: whether
Standard PCBA has a limit on holes a board (1091 here), and that the free filling covers every 0.25 mm hole. Both are in the pre-order list in
[`../docs/reviews/`](../docs/reviews/).

What the second round cost: **$3.95** for Kimi (28 minutes, 21.9 million tokens in, nearly all cached), under its cap of $8; the Opus reviewer ran as a subagent of the
author's session. The key had $20.20 left of $100 afterwards.

### What the walk of every path found (2026-12-24), and what was done

The walker reads the netlist and follows each signal from pin to pin; each hop was then compared with the maker's application circuit. It found no pin
strapped wrong, no enable of the wrong sense, no missing DC block or bias feed. Its 25 differences are in its report; those that asked for something:

| | difference | is it so? | done |
|---|---|---|---|
| D11 | The transmit switch's fourth throw ends in one 0402 resistor; with the amplifier on it takes 0.12 W at 8 dB and 0.30 W at 4 dB, and no rule forbids the state | **Yes.** An 0402 is a sixteenth of a watt | The controller's logic never switches the amplifier on there (`head_ctrl.v`, `spare`); a test asked for sweeps on that throw and got eight before the change, none after. The interface says so; an 0805 is on the rev B list **2026-12-29: a resistor of a fifth of a watt there; the rule stays.** |
| D12 | "4 dB is 250 mW" is a typical amplifier's: its gain is 29.5 to 36 dB, the drive varies too, so one setting gives 15 to 30 dBm | **Yes.** At the high end the dummy load takes four times its rating at 4 dB and the regulator its limit | The interface and the bring-up's step 7 now say that each board's setting comes from the analyzer or the amplifier's detector, and 14 dB on the load until then. The controller's two limits are still fixed numbers: `gateware/README.md`, "Not here yet" |
| D4 | The synthesizer's RF input gets -0.7 dBm typical where it asks -5 to +5, but -7 dBm with oscillator, buffer and filter at their minimums together, and less with the loop at its upper rail | **Yes as a corner.** Our own plan says -0.1 typical and -3.1 with the oscillator alone at its minimum; three minimums at once had not been summed | Left as it is: the typical level is in the middle of the window, and raising it trades this corner for the opposite one. The bring-up's step 4 has the sign (lock that depends on power-up, tuning voltage at the upper rail) and the cure (R501 115 to 68 ohm, 2.5 dB). **Changed on 2026-12-28: R501 is 91 ohm.** The review of the circuit at its limits ([`docs/reviews/2026-12-28-circuit.md`](../docs/reviews/2026-12-28-circuit.md)) summed all the parts' spreads: 11 dB wide in a window of 10, and sitting 2 dB low; and it found that the loop starts from a rail, by the sign of the op amp's input current. 91 ohm centres the spread (-6.3 to +4.9 dBm) for 0.27 dB at the mixers and the transmitter |
| D9 | The 18 nH chokes on the three QPL9503 are "LCSC C82917"; Qorvo's circuit names a wire-wound Coilcraft, and near self-resonance the kind of part decides | **The kind is the same**: C82917 is Murata LQW15AN18NJ00D, wire-wound. Its self-resonance is 4.5 GHz by distributors' listings against 3.1 GHz typical on Coilcraft's page: across the line that is 0.03 pF against 0.10 pF | An estimate from listings, not from a maker's sheet: the Murata sheet is on the fetch list |
| D1 | 1.5 pF in each leg of the demodulators' RF input where the data sheet draws 100 pF: 0.3 dB as ideal capacitors | **The value is CostasLink-FMC's and had no reason written here.** One it can have: an 0402 of 1.5 pF is in series resonance near 5.8 GHz with its own half nanohenry, where 100 pF is 18 ohm of inductance | Marked in the circuit as theirs until measured, with that reason as an estimate |
| the receive jacks' diode | No data sheet for the ESD103-B1 in the folder: capacitance and polarity unchecked | **Yes, it was missing here** (the part came from BenchRF with its figures) | The sheet is brought over and read: bidirectional, +-15 V, 0.2 pF at most, 0.1 dB at 5.8 GHz |
| D13 | The transmit jacks have no path to ground for DC: a charged antenna meets a 10 pF capacitor and the switch's pin | **Yes.** The patches are fed through slots and are open for DC too | `docs/ANTENNA.md`: each feed line gets 10 k or a shorted stub on the feed board. On the head: rev B list |
| D18, D17 | The CLK jack carries DC and the buffer gives 28 to 37 mA into 50 ohm, over its recommended 24; the oscillator drives 483 ohm where its sheet names 15 pF | **Yes, both** | The bring-up's step 3: a DC block or pad at the analyzer, minutes not a day, and the oscillator's high level to look at. A capacitor at the jack: rev B list |
| D22 | SDA and SCL reach the memory directly; held high from outside with the head unpowered they pass its 1 V over supply | **Yes, if a controller had pull-ups of its own** | The interface: open drain, no pull-up on the controller's side |
| D23 | "256 bytes for calibration": the memory's upper half is read-only | **Yes**: 128 | Corrected |
| D24 | The slow converter wakes at +-2.048 V, differential; two inputs reach 3.0 V | **Yes** | The interface: +-4.096 V and single inputs before it is believed |
| D20 | The 9 V regulator's input capacitors at a full 6S pack: bias curves not in the folder | **Known as an estimate** (2.5 uF left, 2.2 asked) | The curves are on the fetch list |
| beside the tables | The shield frames in no order file; 5V_RX at 0.78 A of 1 A; R4102 fitted would make 6.6 V | **Yes, each**; the first was also found by both reviewers of the order's files | The frames are in `hand_solder.csv`; the other two were known and are in the bring-up |

The rest (D2, D3, D5 to D8, D10, D14 to D16, D19, D21, D25) are values or parts other than the application circuit's from which nothing follows, or places
where the sheet is silent; D5 and D14 are rules the interface already had (the charge pump's sign, the lock pin before the registers are written).

### What the review by eye found (2026-12-24, evening), and what was done

Each was measured again on the board file (`2026-12-24_Claude_by-eye/work/`), and all four are so. **The board and the release are unchanged**: none of them asks for
copper, and a new board file would have meant a new release while Jason has the order in hand.

| | finding | is it so? | done |
|---|---|---|---|
| C1 | J20 has no shroud and its names are on the back: one column off or turned round, V12 reaches V6 or a signal line | **Yes.** One column off also shorts V6 to ground | A fourth row in the bring-up's table of ways to break it, with an ohm check before power that only the right way passes (tried on six wrong ones in the netlist); a shrouded header or print on the top: rev B **2026-12-29: "V12: 26 V MAX" and the corner pins' numbers on the top.** |
| C2 | Five tented signal vias 0.17 to 0.28 mm from the lands of frames that are soldered by hand | **Yes**, the same five and the same distances | The bring-up's step 8 has the four lines to measure before and after, with the ohms to expect; it had also never said when the frames go on. Vias moved: rev B |
| C3 | FL2's pad 4 has no other ground hole within 2.65 mm, where the maker's test board has eight round the part | **Yes**; the hole nearer than that is pad 2's own, across the filter | The filter's rejection at 11.6 and 17.4 GHz was already to be measured in step 7. More vias: rev B |
| C4 | The two warnings that protect the transmitter are printed on the back only | **Yes** | A label for the transmitter's cover, in the bring-up; print on the top: rev B **2026-12-29: on the top too.** |
| D3 | A note on the calibration sheet still allows the dummy load only at 31.75 dB | **Yes**, the old rule | The note says 14 dB until the board is measured, then 8 |
| not looked at | The drawings of the two frames to be bought were not in the repository | **Yes, and it mattered**: only a sister part's had been read | Laird's catalogue found; every foot of the three frames stands on its land ([DATASHEETS.md](../docs/DATASHEETS.md)) |

D1 (names under the frames' lips), D2 (TP4) and D4 (the SYN jack's cable) are known and stay.

### What the two reviewers of the digitizer found (2026-12-25), and what was done

O is Claude Opus, K is Kimi K3.1 Pro; each had the same copy and not the other's report. Both compared every pin with its data sheet and every net with the board, and found none wrong.
Each finding was checked on the board file or in the data sheet before anything was changed. **What they found is copper and margins that every gate of ours had passed**, so two gates are new.

| | finding | is it so? | done |
|---|---|---|---|
| O 1, major | The FPGA's 1.1 V region on In2 is two rectangles that meet only beside a via: 0.13 mm of half-ounce copper carries the whole core current, with the converter's feedback behind it | **Yes**: 0.14 mm by our own measure. KiCad's rule for it (`min_connection`) was 0, and the supply-drop network gave 11 mV of 20 allowed, because a short strip has little resistance. Etched a little too far it has none | The regions overlap: 0.64 mm now, and 6 mV lost. KiCad's rule is set, but only as a floor of 0.1 mm: at 0.25 it stops at 199 findings that are none. **`tools/neck_check.py`** shrinks every supply region until its vias come apart; it found three more necks (1V8D, 1V0, V6: widened) and none on the head |
| O 2 | The head's 2 A pass one via at FB1; the V6 plane narrows to 0.5 to 0.7 mm | **Yes**: 1.50 A in one barrel | Six vias (0.32 A in the fullest of that net), the plane 1.04 mm or more. `sim/supply_drop.py` and `sim/digitizer_supply_drop.py` now give the amperes in the fullest via and fail over 1.0. The head's fullest has 0.34 |
| O 8, K F-01 | The board may not start at the 10.5 V it is marked for: 10.7 V typical | **Yes, and worse**: with the enable's limits from the data sheet the worst board asks 12.1 V, which an empty 4S pack does not have | R112 is 40.2 k: 9.8 V typical, 11.1 at worst. The circuit's check and the simulation use the worst part now. The board says 12 to 26 V, which is what 4S to 6S is |
| O 6, K F-06 | R706, 100 ohm in the head's battery pin: 6.8 W in an 0603 on a short, and at 10.5 V the head's pin is under its minimum | **Yes.** The head has 100 ohm of its own behind the pin, so this one did nothing for a surge | F2, a fuse that comes back: 50 mA held, 150 mA trips, 60 V, 1.5 to 20 ohm |
| O 4 | Lattice asks for pull-ups on the memory's clock (1 k) and data (10 k) | **Yes**, fpga-tn-02039, notes 4 and 6 of its pin table | R1012 to R1014 |
| O 3 | After an overvoltage the head's switch may stay open: it closes under 6.03 V typically, and V6 is set to 6.12 | **Yes.** A larger divider would close again, and with 1 % resistors could let 7.01 V pass, where the head stands 7.0 | Kept: off is the safe side for a transmitter. The rule (HEAD_EN low, then high) was there; the bring-up now tries it once |
| O 5 | The board file says vias are neither filled nor capped, and some 700 lie in pads | **Yes** | The file says so now, and the order's notes are checked for it |
| O 7 | A receiver's line runs 3.33 mm from a mounting hole's centre: a 7 mm washer would lie on it | **Yes** | 4.0 mm kept free round each hole, with a check |
| O 9 | The battery monitor's voltage pin shares a filter resistor: 30 mA of false current | **Yes**: 30 uA in 10 ohm across 10 milliohm | The pin goes to the battery's side |
| K F-05 | The lead needs a fuse at the pack | **Yes, and known**: on the sheet and in `docs/DIGITIZER.md` | In the drawing of the leads, `docs/MECHANICS.md` |
| K F-04, major | The board is 100 by 66 mm where the interface says 100 by 58 | **The interface's page was out of date, not the board**: the pod is drawn and checked with 66 mm | `docs/HEAD_INTERFACE.md` gives the digitizer's own outline |
| K F-02 | USB alone does not power the board | **Yes, and meant** | Said in the bring-up and in `docs/DIGITIZER.md` |
| O 14 | The Ethernet chip's straps already delay both clocks by 2 ns; our rule for the FPGA asked for a delay as well | **Yes, the rule was wrong as written** | Rule 8 of `docs/DIGITIZER.md` |
| O 15 | Nothing may drive the programming header while the board is off, and only the spare lines say so | **Yes** | Printed at J7 |
| K, not checked | The coils', crystals' and fuse's ratings were in no sheet of the set | **Yes: only listings had been read** | Read, and all hold: `docs/DATASHEETS.md` |
| O 10 to 13, notes | The monitor stands 40 V and the suppressor clamps at 42 at its full pulse; the GNSS supply is 3.0 V; two faces carry parts; the bias capacitors stand 5 mm away | **Yes, each** | Known, or nothing follows. The GNSS module takes 2.7 to 3.6 V |

One failure either names as able to reach the head: if the 3.3 V converter fails with its switch shorted, the FPGA's lines rise to 6 V. Nothing on the board stops that; it is the price of one converter for both.

**The lesson**: a supply can be joined, pass KiCad and lose no voltage, and still hang on a strip. Measure the narrowest place and the fullest via, not only the drop.
