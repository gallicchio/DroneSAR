# Review of DroneSAR-D rev A, the digitizer: the brief

**Only files count. Your review exists only if it is in `REPORT.md`, beside the folder `project/` that you were given.** Write its skeleton first (section 5), and
each table row and finding the moment it is verified: a run can end at any moment.

You see one board for the first time. It has been drawn and routed, by a program, and **has not been ordered**, so anything can still change. Its author believes it is right.
Your work is to find where it is not. Nothing has been built or measured.

## 1. What the board has to do

It is the lower of two boards of a small radar for a drone. The upper board, the RF head, sends a frequency sweep of 1 ms 909 times a second and gives this board four analog
signals (two receivers, I and Q each, balanced, 150 kHz to 3.6 MHz, up to 2 V peak on each leg, more when overloaded) and a 50 MHz clock (balanced). This board

- samples the four signals at 50 MS/s with two dual converters (AD9251), clocked from the head's 50 MHz through a fan-out chip (CDCLVD1204),
- thins them in an ECP5 FPGA (LFE5U-25F, 256 balls) and sends them out by gigabit Ethernet (RTL8211F, jack with transformers inside), 24 MB/s,
- takes the battery (4 to 6 lithium cells, 10.5 to 26 V, with a lead that rings when it is plugged in) and makes every supply, the head's switched 6 V among them,
- commands the head over 16 slow lines, listens to a satellite receiver and to the autopilot, and has a motion sensor, a slow ADC and a power monitor,
- is programmed over USB (FT2232H) or a header.

It is flown, so it must not hurt the aircraft: it shares the flight battery. `project/interface/HEAD_INTERFACE.md` is the contract with the head.

## 2. What you have, and the rules

| in `project/` | |
|---|---|
| `board/` | the board (`.kicad_pcb`, text), its rules, its netlist (`netlist.net`, from the drawn schematic), KiCad's own findings, the layer stack |
| `schematic/` | the sheets as a PDF and as KiCad files |
| `pictures/` | every copper layer and both silkscreens. **The file is drawn as seen from the lower face**: F.Cu is the lower face, where nearly every part stands; B.Cu the upper |
| `interface/` | what crosses to the head |
| `gen/fpga.py` | which signal is on which ball, and each bank's voltage |
| `datasheets/` | the makers' sheets. Cite document, page and table. **Do not copy their text or pictures into your report** |
| `read_last/` | the author's own reasons and simulations. **Read it only when the tables of section 3 are written**: it says what was already looked at |

- Write only in your own folder, outside `project/`. Change nothing in `project/`. Use no network. Nobody will answer questions: make a reasonable choice and write it down.
- **Every claim has its evidence**: a page and table, a netlist line, a coordinate, or a number with the script that made it (keep scripts in `work/`).
- Confidence for each finding: verified (you reproduced it), likely, suspected. **Do not raise a severity to be heard**: a false blocker costs more than a missed note.
- Take the numbers from the files with a script, not from the pictures: pads, tracks, vias and zones in the `.kicad_pcb` are plain text.

## 3. The tables

**T1. Every pin of every chip**, from `netlist.net` against the data sheet's pin table: pin, name in the sheet, net, what the sheet asks of it, agrees or not. For the FPGA: every
configuration pin, every supply ball, each bank's voltage against what is wired to it, and whether each clock comes in on a ball that can take a clock.
Transistors, diodes, the crystals, the jack and the connectors count as chips. Say which footprint pad is which pin: a mirrored footprint is a dead board.

**T2. Every supply**, from the battery to the last pin: the parts it passes, the voltage and tolerance set by its resistors, the current it carries, the width of its narrowest copper and
the number of vias at each change of layer, the ripple and the rating of each capacitor at its voltage, what happens at power-up, at power-down, with the battery backwards, with USB
alone, with a short at each connector. Who may drive a pin of a chip that has no supply?

**T3. The converters and their surroundings, measured in the board file**: for each of U1, U2, U3, U5, U7, U10, U20, U22, U23, U40, U50 and the motion sensor hold the layout section of its data
sheet against the copper. Input capacitor to pin and back to ground (mm, vias), the switching node's area, the feedback's place and what runs under it, the exposed pad's vias, each supply pin's nearest
capacitor (distance, own via or not).

**T4. Every fast or quiet line**: clock pairs, converter data, Ethernet both sides, USB, the four analog pairs. Length, layers, what is under it on the next layer the whole way, the nearest
ground via at each change of layer, its neighbours and their spacing, its termination, its timing (setup and hold at both edges for the converters' data at 50 MHz on both edges, and for RGMII with
the delay on one side or the other).

**T5. Can it be built and brought up?** Hole and ring sizes, gaps, mask between pads, vias in pads, thermal reliefs on pads that take 1 A or more, parts near the edge or a screw, polarity
marks, what a person can probe, what the first power-on would show, what cannot be rescued if a guess was wrong.

## 4. Questions

1. What are the three likeliest reasons that the first board is dead or useless?
2. What can this board do to the head or to the aircraft when a part of it fails, when the FPGA is empty, and while it loads?
3. Can the FPGA be loaded in every state the board can be in? Can an image lock the owner out?
4. Do the four channels treat I and Q alike? What in the layout makes them differ, and by how much?
5. Which noise of this board falls between 150 kHz and 3.6 MHz at the converters' inputs, by which way, and how strong?
6. Is anything here too clever, or missing, that a person building one for the first time will curse?

## 5. The report, in this order

1. **Verdict** in at most eight lines: order, order after the listed changes, or do not order.
2. **Findings**, worst first: number, severity (blocker: does not work, cannot be built, or damages something; major: misses what section 1 asks or stresses a part; minor; note), confidence, place, title.
3. Each finding in full: evidence, consequence, the smallest mending.
4. T1 to T5. 5. Section 4 answered. 6. What you checked and found right. 7. What you could not check, and what would settle it.
