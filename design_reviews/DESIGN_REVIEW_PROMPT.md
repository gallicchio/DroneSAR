# Design review of DroneSAR-C rev A: the brief for a reviewing model

**Only files count. Nothing you say in the chat will be read or kept: your review exists only if it is a file in your own directory.
Making that directory and writing into it is required. It is not a change to the project.**

Your report is `design_reviews/<your directory>/REPORT.md` (section 1 says how to name the directory).

- **Write the report's skeleton first:** the headings of section 9, a provisional verdict and an empty findings table.
- **Write each finding into it the moment it is verified,** before the next check. A run can end at any moment, and only what is in the file counts.

You review one board, top to bottom: the idea, the circuit, the layout, the simulations, the interface to the board that does not exist yet,
the bring-up plan and the order. The board has **not been ordered**, so anything can still change. Written 2026-12-24 for one model working
as an agent with a shell and file access, on the machine **bell**, in `~/pcbs/DroneSAR`.

---

## 1. Your directory, and the only place you write

1. **Name it** `design_reviews/<YYYY-MM-DD>_<Model-Version>/`, e.g. `2026-12-24_Kimi-K3.1-Pro`: today's date, then your model's name and version in
   letters, digits, dots, hyphens and underscores.
   - Use the name that the person who started you gave you. If nobody told you, write what you believe you are, and say in `RUN.md` that it is not
     confirmed: models have signed with another model's name before.
   - If it exists already, add `_r2`. Never write into a directory you did not make, unless it was made for you and named to you.
2. **Write `RUN.md` first:** your model and version and how you know them; the program that runs you and its settings; the start time; the commit you
   review (`git -C <your clone> log -1 --format='%h %ci %s'`).
3. **Every file you create or change is inside your directory.** Everything else is read-only: this project, the other boards in `~/pcbs`, the other
   reviewers' directories, your home directory's settings. In the main project run no `git` command that writes, and no script (even reading it with
   Python leaves `__pycache__`). Your scratch space is in your directory too, not `/tmp`.
4. **Run the project's scripts only in your own clone.** They write into the tree they run in. Set up once (tried in a fresh clone on 2026-12-24:
   every command of section 2 ran there to the end):

   ```
   M=~/pcbs/DroneSAR; D=$M/design_reviews/<your directory>
   git clone -q --no-hardlinks $M $D/project && cd $D/project
   mkdir -p $D/work/big/tmp $D/patches
   ln -s $M/datasheets datasheets                                    # read only: never write through a link
   cp $M/tools/jlc_cache.json tools/; cp $M/head/mfg/jlc_footprint_cache.json head/mfg/     # JLCPCB's answers of today, for work without a network
   export TMPDIR=$D/work/big/tmp EM_SCRATCH=$D/work/big/tmp OMP_NUM_THREADS=4 EM_THREADS=4   # in every shell
   ```

   The clone is yours to change: try a value, move a part, break something to see whether a check notices. Say so in the report.
5. **The layout of your directory:**

   | Path | What goes there |
   |---|---|
   | `RUN.md`, `REPORT.md` | who, what and when; the review |
   | `work/` | your scripts, logs and small results, so that a reader can run them again |
   | `patches/` | each fix you propose, as a `git diff` made in your clone; never applied to the main tree |
   | `project/`, `work/big/` | your clone; anything over 300 kB. Git ignores both |

6. **Your directory will be published.** No data sheet text, page images or crops: cite the page and the table. Paths as `~/...`. Nobody's personal details.
7. **Stay independent.** Three earlier reviews, all by models of the author's maker and all applied to the board you are given, are in `docs/reviews/`,
   and `CLAUDE_CODE_CHAT.md` retells them from Response 5 on. **Read neither until the four tables of section 4 are in your report**: they say which pins
   and values were already looked at, and a table copied from them is worth nothing. After that, read them: a finding that an earlier review already
   answered needs a new number to be raised again. Read nothing else in `design_reviews/`.
8. **The author changes no board or circuit file while a round runs.** Review your clone's commit.

## 2. The machine and its tools

bell has 32 cores and 122 GB, shared with other people's long jobs, and is busy today. Its disk is nearly full: keep your directory under 3 GB.

| Tool | How to run it |
|---|---|
| KiCad 10, no window | `~/.local/kicad10/AppDir/AppRun kicad-cli ...`; its Python with `pcbnew`: `~/.local/kicad10/AppDir/AppRun python3.11 script.py`. `tools/kienv.py` finds both |
| The simulation Python, `EM` below | `~/.local/micromamba/envs/em/bin/python`: openEMS and CSXCAD, NumPy, SciPy, shapely, matplotlib |
| System Python 3 | `python3`: the generator, the gates, and the scripts that say "standard library only" |
| `pdftotext`, `pdftoppm`, ImageMagick | reading data sheets; pictures of the sheets and layers |

**Not installed:** SPICE, Qucs, commercial field solvers. **Install nothing.** Say what you could not check and with what tool you would.

| Command, in your clone | It does and writes | Time |
|---|---|---|
| `python3 head/build.py --checks` | every gate on the committed board: the circuit's model, the baseband amplifiers' stability, the connector's table, footprints, the RF plan, the router's self-test, DRC and parity, ground, etch, supplies' drop, the RF levels as laid | 25 s |
| `python3 head/build.py` | the same, and draws the schematic and **routes the board again**: it rewrites `head/hardware/DroneSAR-C.kicad_pcb`. `git checkout head/hardware` brings the committed board back; review that one | 80 s |
| `python3 head/gen/circuit.py` | the model (`head/build/model.json`) and its findings: supplies, logic levels, resting states, loads | 1 s |
| `python3 head/gen/draw.py --only power` (or `synthesizer`, `oscillator`, `transmitter`, `receiver_1`, `baseband_1`, `calibration`, `connector`) | one sheet as a picture: `head/build/sch_preview/<sheet>.png` | 10 s |
| `python3 tools/plot_layers.py`; with `x0 y0 x1 y1 dpi` for a closer look | every layer as a picture: `head/build/pdf/*.png` | 20 s |
| `python3 tools/pcb_check.py -v` | KiCad's rules, each finding with its place; `head/hardware/checks/drc.json` | 10 s |
| `EM tools/ground_check.py`, `EM tools/etch_check.py`, `EM sim/supply_drop.py`, `EM sim/as_laid.py`, `EM sim/thermal.py` | the checks one at a time, with their full output | seconds each |
| `EM tools/prove_checks.py` | plants six faults in copies of the board and sees that the checks find them | 1 min |
| `python3 sim/system_budget.py`, `sim/level_plan.py`, `sim/if_stability.py` | the plan's numbers; levels, noise and leakage; the baseband amplifiers' loop | seconds |
| `EM sim/pll_sweep.py`, `EM sim/boundary_spurs.py`, `EM sim/can_modes.py`, `EM sim/notch.py` | the sweeping loop; the spurs at 5700, 5800, 5900 MHz; the shields' resonances; a line under a shield wall | seconds |
| `python3 head/mfg/make_release.py` | `head/mfg/release/`: gerbers, BOM, placements, the checks of codes, ratings and land patterns, the notes for the order, the cost. Not in git: make it to review it. It reads the two caches you copied | 1 min |
| `EM sim/field/groups.py show`; `run NAME` | pieces of the RF copper solved in 3D with openEMS; what was solved is in `sim/field/` | `run`: 10 min and more |

- Run long jobs as `nice -n 19 ionice -c 3 ...` on 4 cores at most, one at a time, and only when a finding depends on it. Keep their PIDs in
  `work/pids.txt` and stop only your own, by PID.
- **The network:** when `start_reviewer.sh` started you there is none, neither for the shell nor for a web tool. Work from `datasheets/` (some 400 files:
  a data sheet or drawing for every part on the board); `docs/DATASHEETS.md` says what was read in each. Say in section 7 of the report what you would
  have looked up. With any other agent you may read public pages. **Send nothing of this project anywhere:** no uploads, no design pasted into a form.

## 3. The board, and the claim to break

**DroneSAR is a synthetic aperture radar for a small drone, built to be taught from.** It will be two boards stacked on one 2 x 20 header: an RF head,
**DroneSAR-C, which is the board under review**, and a digitizer, DroneSAR-D (an ECP5 FPGA, four converter channels, Ethernet, GNSS), which is **not
designed yet**: what it must do is `docs/HEAD_INTERFACE.md`, and that document is under review with the head. The first head will be run on a bench from
lab supplies, loose leads and another board's converters.

- **A C-band FMCW radar, 5650 to 5925 MHz** (the US amateur 5 cm band): a sweep from 5655 to 5920 MHz in 1 ms, 0.1 ms between sweeps. An echo beats
  against the sweep at 1.77 kHz per metre, so the receivers' outputs are 50 kHz to 5.6 MHz.
- **The sweep:** an LMX2491 fractional-N synthesizer, a 50 MHz crystal oscillator doubled inside it, an HMC431LP4E oscillator, and an active loop filter
  (OPA1611 on 9 V) because the oscillator needs up to 5.5 V of tuning.
- **The transmitter:** a 6 dB pad, a QPL9503 as buffer and a band-pass, splitters (one way to each receiver's mixer, tapped ahead of the amplifier), a PE43711 step attenuator, a QPA9501 amplifier (a linear 1 W part used at 0.1 to
  0.25 W), an LFCN-6000+ low-pass, a PE42442 switch to two antenna jacks (H, V), a dummy load, or a spare throw; a calibration path from the load's
  throw through a SKY13351 chopper into both receivers.
- **Two receivers,** each: a jack with an ESD diode, a 5.5 GHz band-pass, a QPL9503 low-noise amplifier, baluns, an ADL5380 I/Q demodulator, and two
  THS4541 baseband amplifiers with two high-pass poles near 90 kHz and a low-pass. Four differential pairs leave on the header.
- **Housekeeping on I2C:** ADS1115 (the amplifier's own detector, the tuning voltage, two supplies), TMP1075, a 24AA025E48 for the board's identity.
- **Supplies:** V6 (5.7 to 6.5 V, 2 A) into two TPS7A4700 for the amplifier's 5 V and the receivers' 5 V, LP5907s for 3.3 and 3.0 V; V12 (**10.5 to
  26 V: a 4S to 6S flight battery directly**) through 100 ohm and a 26 V suppressor into a TPS7A4901 for the 9 V.
- **100 x 58 mm, six layers** (JLC06161H-7628, FR-4), parts on top, the header on the back, four end-launch SMA jacks, six MMCX test jacks, three
  shield frames soldered by hand. 333 parts in the model. Assembled by JLCPCB, four parts bought and consigned.
- **All of it is made by scripts:** the circuit is `head/gen/circuit.py` (parts and their pins in `lib.py`), the layout is `place.py`, `rfplan.py`
  and `copper.py`; the KiCad files in `head/hardware/` are written from them. Read the scripts as well as what they make.

Read in this order: `README.md`, `AGENTS.md`, `PLAN.md` (sections 2 to 6), `docs/SYSTEM.md`, `docs/HEAD_INTERFACE.md`, `docs/LAYOUT.md`,
`docs/BRINGUP.md`, `docs/PARTS.md`; then the sheets as pictures and `head/hardware/checks/netlist.net`. `docs/ANTENNA.md` and `docs/XBAND.md` are
plans for later hardware and are **not** under review, except in question G4.

**The claim to break.** Order 5 boards, 2 assembled, from `head/mfg/release/`. Then:

1. With 6.0 V on V6 and 10.5 to 26 V on V12, in either order, the board powers up and harms neither itself nor what its header is joined to.
2. Every supply pin of every part is inside its data sheet's range in every state, and every pair arrives the right way round.
3. **Unplugged from a controller, or with one that drives nothing, it transmits nothing**: the amplifier is off, its input is at full attenuation,
   and its output is on the dummy load.
4. Programmed as `docs/HEAD_INTERFACE.md` says, the synthesizer locks and sweeps 5655 to 5920 MHz in 1 ms, settled to 10 kHz within 7 us of the
   sweep's corner, with the loop at 250 to 330 kHz and 68 degrees of margin (`sim/pll_sweep.py`).
5. At an antenna jack: 0.6 W with the attenuator at 0 dB, 250 mW at 4 dB, 100 mW at 8 dB. The low-pass takes about 33 dB off the second harmonic
   (`docs/PARTS.md`); that this is enough for the amateur rules' limit on spurious emissions is assumed and shown nowhere.
6. Each receiver: 25.4 dB from jack to mixer output and 54.8 dB to the header, a noise figure of 2.9 dB, no oscillation in the baseband amplifiers
   (`sim/level_plan.py`, `sim/if_stability.py`); the transmitter's leakage, 50 dB down from the transmit jack, overloads nothing.
7. As laid, every RF level is inside its window (`sim/as_laid.py`), no supply loses more than its budget in copper (`sim/supply_drop.py`), and with
   a fan the amplifier stays under 170 C at 250 mW (`sim/thermal.py`).
8. JLCPCB can build and assemble it from the files as they are, for about $1,050 for five boards, two of them assembled.
9. `docs/BRINGUP.md`'s ten steps can be done with the instruments it names, and each step's expected reading is right.
10. Nothing blocks the order.

## 4. What every reviewer must do

LLM reviews have missed these before, on boards that were then dead, though each was plain in the netlist and the data sheets. Do them **from the data
sheets themselves** and put the tables in the report. "The circuit check passes" is not an answer: that script's tables were typed by a model too.

1. **Every power pin of every IC, by voltage:** pin number, the data sheet's name for it, the range it needs with page and table, the rail on it
   (`head/hardware/checks/netlist.net`), the rail's own range, the verdict. Every VDD, VCC, reference, regulator input, output, enable and feedback,
   and every pin fed by an internal regulator. Take V12 at 26 V and at 10.5 V, V6 at 5.7 and 6.5 V.
2. **Every pair and every ordered set, end to end:** the four baseband pairs from each demodulator through its amplifier to the header, with the sign
   of I and Q against the data sheet; the oscillator's drive into each demodulator through its balun; the 50 MHz clock to the synthesizer and, as
   LVDS, to the header; the synthesizer's serial wires, latch and its four multiplexed pins; the attenuator's serial word; the transmit switch's and
   the chopper's truth tables against TX_SEL1, TX_SEL0 and CAL_CHOP at rest and driven.
3. **Every connector and every IC's pad 1, from the placed pads,** against the maker's drawing with its viewpoint stated: the 2 x 20 header **on the back**
   (is pin 1 where a board plugged on from behind expects it?), the end-launch SMA on two edges, the MMCX jacks; each QFN's and each small
   package's pin 1 and paddle.
4. **Every state the board can enter by itself:** V12 before V6 and V6 before V12; V6 falling under load; the header unplugged with power on; a
   controller in reset with every line floating or low; PA_EN high with nothing on a transmit jack; a transmit jack shorted; +28 dBm from the
   transmit jack reaching a receive jack through 40 dB, and through nothing. For each: what every RF pin, control line and supply does.

## 5. What has been checked, by which script, and what each one skips

| What | Script | It cannot see |
|---|---|---|
| design rules, unconnected items, parity with the schematic | `tools/pcb_check.py` | a rule that is too weak: read `head/hardware/DroneSAR-C.kicad_dru` and the `.kicad_pro` |
| the schematic against the model, pin by pin; ERC; text that overlaps | `head/gen/draw.py` | a fault in the model itself |
| supplies, logic levels, resting states, loads, each LP5907's capacitance | `head/gen/circuit.py`, `head/gen/model.py` | limits and pins typed wrongly in `head/gen/lib.py`: they were typed by a model from the data sheets |
| the header's pins against the interface document | `head/build.py` (interface) | what the lines do |
| ground: loose copper, a via at every part that shunts RF, ground beside and under each RF line, the launches, each line against its plan | `tools/ground_check.py` | everything that is not on its list of RF nets; resonances |
| a net held together by a touch, two nets touching, after 0.04 mm is etched off every edge | `tools/etch_check.py` | four jack nets, which it says it skips |
| each supply's drop in its copper, every load reached | `sim/supply_drop.py` | the loads' currents, typed from data sheets' typical figures |
| the RF levels along each path with the lines' real lengths | `sim/as_laid.py` | the parts' own gains at 5.8 GHz, read off curves; coupling between paths |
| the baseband amplifiers' loop | `sim/if_stability.py` | it works from the data sheet's curves read by eye (about 1 dB, 3 degrees); TI's SPICE model cannot answer (`docs/reviews/2026-12-23-schematic.md`, after section 4) |
| the sweeping loop, its noise and the boundary spurs | `sim/pll_sweep.py`, `sim/boundary_spurs.py` | the spur's level inside the loop is **assumed** (-40 dBc); the crystal oscillator's noise is its data sheet's limit, assumed flat |
| codes against value and package, ratings, land patterns, stock, rotations, cost | `head/mfg/make_release.py` | the SMA jack and one 0402, of which JLCPCB has no drawing; a rating the script's table does not list |
| that the layout checks can fail | `tools/prove_checks.py` | faults of kinds nobody planted |

**Only read, estimated or not checked at all:** every temperature (`sim/thermal.py` is rough, and the air is its largest unknown); what the shields
are worth (a rule of thumb: 38 dB for two walls); the amplifier above 5900 MHz, where its data sheet ends, and at 3.4 V; its harmonics; the
calibration path's level through the chopper; ESD at the jacks beyond the receivers' one diode; the header's pairs as transmission lines; anything
about the digitizer; EMI. **Nothing is measured: no board exists.**

## 6. Known or decided: do not spend time finding these again

- **Jason chose:** two boards and one header between them, no cable; the band, and to operate under his amateur licence (`docs/reference/REGULATORY.md`:
  one legal question is open and is his); two receivers with I/Q mixers; FR-4 on six layers; shield frames bought and soldered by hand; one XT60 from a
  4S to 6S battery, so V12 is the battery itself.
- **The amplifier is a linear 1 W part used at a tenth to a quarter of that,** and it is the root of the heat: 8.4 W on the board at 250 mW sent. A
  review found this; Jason keeps it for rev A unless a better part is in stock on the day of the order (`docs/PARTS.md`, "For a second version").
- **The board needs a fan whenever it has power,** or a plate against its back: in still air the amplifier passes 170 C (`docs/LAYOUT.md`).
- **The amplifier has no isolator:** both transmit jacks are loaded before PA_EN is raised. **A receive jack takes -10 dBm at most.**
- **The amplifier is switched with the attenuator at 31.75 dB,** and an attenuator word is sent inside a harmless read command to the synthesizer,
  because the two share their serial wires and the synthesizer has no chip select. No part does this: the firmware must (`docs/HEAD_INTERFACE.md`).
- **MISO, RAMP_FLAG and LOCK float until the synthesizer is programmed.**
- **Both 5 V regulators run near their 1 A:** the receivers' at 0.82 A typical; the amplifier's needs 4 dB or more in the attenuator.
- **The loop is wide (290 kHz)** and a narrower one is three values; which is right waits for the bench (steps 4b and 9b). A 100 MHz reference is open.
- **The dummy load is two eighth-watt resistors:** 8 dB of attenuation or more for as long as wanted.
- **The header is not a Raspberry Pi's,** though it has its shape: up to 25 V is on pin 40.
- **No fiducials on the board:** the order asks JLCPCB to put them on rails. **188,000 holes a square metre,** for which JLCPCB adds a charge not in the cost.
- **A 50 ohm analyzer on an echo test jack reads 12 to 13 dB low,** and the test jacks carry one leg of a pair.
- **The shield frames stand 1.1 mm apart.**
- **A full build routes the board again** and the copper differs in detail from the committed board.

You may still challenge any of these, with a number that shows that its cost is higher than the project thinks, or with a cheap fix.

## 7. What to attack: answer each by its number

In the order of what a mistake would cost. The most valuable finding is one that would leave the two assembled boards dead, damage an instrument on the
bench, make the radar transmit when it should not, or make its numbers wrong without anyone noticing.

**A. Would it be dead, or do harm?**
- **A1. Power.** V6 into two TPS7A4700 (their output-setting pins against the data sheet's table), the LP5907s, the TPS7A4901 from V12: dropout at the
  lowest input, heat at the highest (26 V in, 9 V out), start-up, the enables, each regulator's output capacitance against its stable range, the
  current in the worst state. **V12 at 26 V, new on 2026-12-24:** every part between pin 40 and the regulator against its rating, the suppressor's
  clamp against the regulator's limit, a battery lead that rings, a reversed battery.
- **A2. The resting state.** Do the 10 k resistors and the parts' own defaults hold "nothing is sent" from the first millisecond of power, with the
  header open, and with a controller whose pins float, are low, or are high-impedance at 3.3 V before the head has power? Back-powering through the
  330 ohm resistors.
- **A3. The transmitter's limits.** The level into each part from the oscillator to the jack against its maximum, at 0 dB and at 31.75 dB, hot and
  cold: buffer, splitters, attenuator, amplifier, filter, switch (hot switching), dummy load. What a shorted or open transmit jack does to the
  amplifier, the filter and the switch.
- **A4. The receivers' limits.** What reaches the filter, the diode, the low-noise amplifier and the demodulator from a transmit jack through 40 dB,
  through the antennas' 50 dB, and through the calibration path; the demodulator's and the baseband amplifiers' inputs at their common-mode limits.
- **A5. What it can do to others.** DC or RF on a jack that an instrument or an antenna does not expect; the header's pins against a 3.3 V FPGA's
  limits; V12's 26 V beside its neighbours on the header; harmonics and spurs radiated outside the band.

**B. Does it do what it is for?**
- **B1. The sweeping loop.** Derive the loop's bandwidth and margin again from the parts on the sheet and the data sheets' charge-pump current and
  oscillator slope. Can the LMX2491 make this ramp with its registers as `docs/HEAD_INTERFACE.md` says (the ramp's step and length, the trigger, the
  flag, the doubler, the modulator's order)? The op amp's noise, its supply and its output swing against the tuning voltage hot and cold.
- **B2. The levels.** Work the transmit path and one receiver by hand from the data sheets at 5.8 GHz and compare with `sim/level_plan.py` and
  `sim/as_laid.py`. Which figure could be wrong by 2 dB? Is the demodulator's oscillator drive inside its range over the sweep and over temperature?
- **B3. The noise.** The receiver's noise figure by hand; the noise of the leakage (`docs/SYSTEM.md`); the baseband amplifiers' own noise and the
  converter's. Is "one of I or Q carries both sidebands" right?
- **B4. The baseband.** The high-pass and low-pass corners from the values on the sheet; the amplifiers' stability by the data sheet's own method;
  their output swing and common mode into a converter that is not chosen yet; what the 90 kHz high-pass does to an echo at 30 m.
- **B5. The calibration path and the chopper:** its level at the receivers, and whether a chopped tone at 500 kHz tells what the document says it tells.
- **B6. The boundary spurs and the 50 MHz harmonics in the band** (`sim/boundary_spurs.py`): is the arithmetic of the start frequencies sound?

**C. The circuit against the data sheets,** beyond section 4
- **C1. The LMX2491, HMC431LP4E and OPA1611:** every pin, the reference input's level and termination, the charge pump's supply, the loop filter's values.
- **C2. The QPA9501, QPL9503 (three), PE43711, PE42442, SKY13351, LFCN-6000+, the band-pass filters, the baluns:** each against its own typical
  circuit, its bias parts, its limits and its control levels.
- **C3. The ADL5380 (two) and THS4541 (four):** bias, the oscillator port, the baseband outputs' loading and common mode, the feedback network.
- **C4. The small ones:** ADS1115, TMP1075, 24AA025E48 (addresses on one I2C bus, pull-ups), SN65LVDS1, SN74LVC1G17, SN74LVC2G04, the crystal oscillator.
- **C5. Every equation's inputs:** dividers, pads, time constants. Assert them against the netlist.

**D. The layout** (`head/hardware/DroneSAR-C.kicad_pcb`, `head/gen/copper.py`, `rfplan.py`, `place.py`, `docs/LAYOUT.md`)
- **D1. The RF lines:** the 50 ohm line (0.32 mm, ground 0.25 mm beside it, over layer 2) by a second method; the ground under and beside each; every
  layer change's return path; stubs; the end launch.
- **D2. Grounding** of every paddle and every shunt part; the shield frames' lands and the notches the lines pass through; islands of copper.
- **D3. Bypassing and supplies:** each capacitor's way to its pin and its ground; neck-downs; the 0.8 A paths; the amplifier's 0.5 A steps 909 times a second.
- **D4. The synthesizer's corner:** the loop filter's nets, the oscillator's tuning line, what runs under or beside them, the clock.
- **D5. The baseband pairs** from the demodulators to the header: symmetry, what they pass, coupling between receiver 1 and 2 and from the serial wires.
- **D6. Heat:** the copper and vias under the amplifier, the regulators and the low-noise amplifiers against `sim/thermal.py`.
- **D7. DRC rules** against JLCPCB's six-layer limits: the smallest via, ring, gap, dam; filled vias in pads; copper at the edge under the jacks.

**E. Building it**
- **E1. The order package,** made in your clone: gerbers against the board, drill files, BOM codes against value, package, rating and tolerance,
  placements and rotations, the notes, the parts to consign.
- **E2. The end-launch jacks and the header on the back:** pads against the makers' drawings; the board's thickness against the jack's slot; who solders what.
- **E3. Assembly:** paste on the paddles, parts near the edge and near the shield frames, what is soldered by hand and in which order.
- **E4. The silkscreen:** can a person bring this board up from what is printed on it? Is anything on it wrong?

**F. The interface and the bring-up**
- **F1. `docs/HEAD_INTERFACE.md` as the digitizer's designer will read it:** is anything the head needs missing, ambiguous or wrong? Levels, timing
  between sweeps, the supplies' currents and noise, the clock.
- **F2. `docs/BRINGUP.md`:** step by step, is each expected reading right, can each be read with the instruments named, and does any step risk the
  board or an instrument? What is the first thing that will go wrong?

**G. The whole**
- **G1. Is it the right board?** What would you leave out, or add, before spending $1,050? What will the owner wish for after a week on the bench?
- **G2. The documents:** does any number in `README.md`, `PLAN.md`, `docs/` or on the board disagree with another, or with its source?
- **G3. Blind gates:** plant a fault of each kind in your clone (exchange two control lines, turn a diode, cut a ground via, change a regulator's
  setting resistor or strap, swap I and Q) and see which check notices.
- **G4. Only if time is left:** `docs/XBAND.md`'s transmitter section, written today from the QPA0813's data sheet (`datasheets/qpa0813.pdf`). Is
  anything in it misread?

## 8. Rules of the group, as checks

From <https://github.com/gallicchio/ai-pcb-design>, the lessons of earlier boards. Say where this board breaks one.

1. Every equation's inputs come from the data sheet's row at the working frequency, guaranteed limits rather than typical ones.
2. Rate the part that JLCPCB stocks, from its own data sheet.
3. No input floats: logic, ADC channels, spare amplifiers.
4. A printed limit holds in every state the board can enter by itself.
5. At every jack: a shorted cable, a cable charged to some volts, a lead in the wrong place.
6. Back-powering: no pin is driven above a supply that is off.
7. RF: a ground via at every shunt part's ground pad; ground under every RF line on every layer it sees; no supply under an RF line.
8. A pin that takes a battery is rated for the battery's full voltage, its ringing and its ripple, part by part.
9. A figure in a document or a review comes from a script or a page, never from memory.
10. A claim of "checked" names the script and its output.

## 9. The report, in this order

1. **The verdict, in at most ten lines:** order as it is, order after the listed fixes, or do not order. The three findings that matter most. The likeliest causes
   of a dead board, and what would catch each.
2. **The findings table,** worst first: id, severity, confidence, question number, title, fix.
3. **Each finding in full:**
   - severity: **blocker** (does not work, cannot be built, damages something), **major** (misses a claim of section 3 or stresses a part), **minor** (margin, quality), **note**;
   - the place: file and line, reference and pin, coordinates;
   - the evidence: the data sheet's page and table, or your number and how you got it;
   - the smallest fix, in the generator, a value or the order;
   - confidence: verified (you reproduced it), likely, suspected. **Do not raise a severity to be heard:** a false blocker costs more than a missed note.
4. **Section 7 answered by number,** A1 to G4. "Not checked", with the reason, is an answer.
5. **Section 4's four tables.**
6. **What you checked and found right.**
7. **What you could not check,** and with what tool or measurement it could be.
8. **Publishing concerns,** and claims in the README that their evidence does not carry.
9. **Commands, scripts and patches,** in order, so that a reader can repeat the review.

When it is complete, add the time you finished to `RUN.md`, and stop. Do not tidy up anything outside your directory.
