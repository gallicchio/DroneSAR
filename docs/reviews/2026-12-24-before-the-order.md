# Before the order: the author's review of DroneSAR-C rev A (2026-12-24)

Jason asked for "a reviewed board ready to submit". This is the last review before that: every gate run and read, each gate
shown able to fail, the order's own files read by two reviewers who had nothing else, what is still a guess, and the list of
what is his to do. **Nothing is ordered. Nothing here is measured: no board exists.**

**Where it stands: ready to submit once the steps in the last section are done.** The order's review found one fault that would
have cost both assembled boards (a regulator a quarter turn off its pads in the placement file) and it is mended, with a stop in
the release script so that the same kind cannot pass again. The release in `head/mfg/release/` is made from the committed board
(`made_from.txt` holds its hash; `head/build.py` says OLD when the two differ).

## Every gate, what it said, and what it cannot see

`python3 head/build.py` (65 s), then `python3 head/mfg/make_release.py`.

| gate | said | does not see |
|---|---|---|
| circuit (`gen/circuit.py`) | 333 parts, 196 nets, 0 errors, 5 notes | The five notes are the lines a powered controller could drive into an unpowered head: kept low by rule in the controller ([HEAD_INTERFACE.md](../HEAD_INTERFACE.md)), by no part here. RF levels are not its business (`sim/level_plan.py`). The transmit switch's two select lines exchanged would pass: both rest low; the bench finds it at step 7 |
| stability (`sim/if_stability.py`) | 91 degrees at least | Computed from the amplifiers' data sheet model, with the board's estimated strays |
| interface | 40 pins agree | Compares the header in the circuit with [HEAD_INTERFACE.md](../HEAD_INTERFACE.md): one author wrote both. Two reviewers read pin 1's place on the back from the board file and agree with it |
| footprints, geometry | 38 footprints measured | Against the data sheets' land patterns as typed in; JLCPCB's own drawings are compared in the release (below) |
| schematic | ERC 0 errors, 0 warnings | The drawing is written from the circuit: it cannot disagree with it |
| lines | 79 lines on 62 nets, 0 clashes | |
| DRC (`tools/pcb_check.py`) | 0 errors, 1 warning, 0 unconnected | The warning is below |
| ground (`tools/ground_check.py`) | 0 faults | |
| etch (`tools/etch_check.py`) | 232 nets, 0.04 mm off every edge, 0 faults | The four jack nets, whose pads reach the board's edge on purpose. The ground check has the launches |
| mask and paste (`tools/mask_check.py`, new) | narrowest strip kept 0.130 mm (the chopper, 0.35 mm pitch), none under 0.10 mm; no paste where nothing is placed | Openings drawn by hand on the mask layers: there are none |
| copper beside a mask opening (`tools/mask_dams.py`, in the release since 2026-12-26) | nearest 0.109 mm, at the filter FL30; JLCPCB asks 0.09 | Measured on the plots. KiCad's own rule sees about half of such places, once its limit is set |
| supplies (`sim/supply_drop.py`) | worst 1.5 mV, on 3V3_D | DC only |
| as laid (`sim/as_laid.py`) | 0 figures out of their windows | Computed |
| under metal (`tools/under_metal.py`, 2026-12-26) | nothing but ground, or copper under ink, below the grounded bodies of J5 to J10 | It found the signal lines of J6 to J10 bare under their own jacks but for the mask; there is ink over them now. Ohms from pin to shell at step 0 of the bring-up |
| heat plate (`sim/plate.py`, run by the build since 2026-12-26) | 152 C at most in the cases the rule allows, limit 170 | Computed. It failed before and nobody ran it: an amplifier at the top of its current at 250 mW comes to 174 C. Such a part stays at 100 mW |
| release: the plotted files against the circuit (`tools/plotted.py`, 2026-12-26) | every net whole and none joined, from the Gerbers and the drill file alone; 14 of 14 planted faults | What JLCPCB does with the files |
| release: codes, values, ratings | every part has a code whose description matches its value and package | |
| release: rotations (`laid_down()`, new) | every chip's rotation agrees with JLCPCB's drawing of its own code, pad for pad | Parts of two pads: a number does not say where a cathode is. D1, D2, D20, D30 are read in the preview. One code has no drawing (eight 536 ohm resistors, 0402). **Since 2026-12-26 the finished upload file is also judged by the digitizer's judge**, which shares nothing with the script that writes it and does see a cathode: 307 parts, none wrong, 948 planted turns and shifts all seen |
| release: every footprint compared with its part (`tools/check_lands.py`, 2026-12-26) | 316 by JLCPCB's drawing; the four jacks, three frames and the header by their makers' outlines (`head/gen/lands.json`); 9 bare test pads | A wrong number in the table. `tools/prove_lands.py` plants 12 faults and finds them |
| release: edge (new) | nothing JLCPCB places is on the outline; the nearest pad is C1501's, 0.5 mm inside | |
| gateware (`gateware/run_tests.sh all`) | all seven ok, run earlier today on the code as committed | Models written from the same data sheets as the design |

**The one warning.** KiCad reports a neck of 0.0992 mm in the top layer's ground pour, under its 0.127 mm. The etch check was run
twice more with 0.05 and 0.065 mm taken off every edge, which removes that neck: 0 faults both times. The ground does not depend on it.

## The gates, proved

A gate that has never failed proves nothing. Each was given the fault it exists for.

- `tools/prove_checks.py`, on copies of the board: **8 planted, 8 found** (a diode's ground via gone, a line without vias, a piece
  of line missing, a track that holds by 0.02 mm, two pins bridged, a regulator cut off from its pour, mask openings 0.05 mm too
  large, paste back on an unfitted resistor).
- `tools/prove_circuit.py`, in the circuit in memory: **11 planted, 10 of 10 that must be found are found**. The first run found 2
  of 10. Both suppressors reversed, both regulators' enables on ground, the 9 V divider set for 12 V, the clock's pair exchanged
  at the header, the chopper's lines exchanged and the amplifier's enable tied to its supply all passed, because the model had
  been told each answer instead of deriving it. `circuit.settings()` now derives each regulator's voltage from its pins and
  resistors, its enable, each diode's direction, the header's nets, the pair's sense and each control pin's level at rest. The
  circuit itself had none of these faults.
- The release's rotation stop was seen to work on the real thing: it stopped at U45 and at nothing else.

## Who has read it

| when | who | what | found |
|---|---|---|---|
| 12-23 | a second Claude agent | the schematic against 20 data sheets | 10 findings, no wrong pin; all acted on ([2026-12-23-schematic.md](2026-12-23-schematic.md)) |
| 12-24 | Claude agents | the layout | 12 findings, no wrong pin, net or orientation ([2026-12-24-layout.md](2026-12-24-layout.md)) |
| 12-24 | six Claude agents | the design from first principles | the architecture sound; six things taken from Forstén without a reason ([2026-12-24-first-principles.md](2026-12-24-first-principles.md)) |
| 12-24 | Kimi K3.1 Pro, effort max | circuit, layout, release, documents | "do not order as it is" on four findings; each answered, none by a changed part ([design_reviews](../../design_reviews/README.md)) |
| 12-24 | Claude Opus, and Kimi K3.1 Pro at effort high | **the order's files alone**, each on its own copy | both: "upload after these changes". One blocker both found (U45), one that is not so, ten more: [design_reviews](../../design_reviews/README.md) has each |
| 12-24 | Claude Fable, with the netlist and the data sheets alone | every signal path hop by hop and every port of every chip against the data sheets' application circuits: 60 paths, 487 pins | **no wiring error**; 433 pins agree, 24 differ, 30 cannot be told. 25 differences, five with a consequence: [the walk](../../design_reviews/2026-12-24_Claude-Fable_paths/PATHS.md), [its answers](../../design_reviews/README.md) |

What changed on the board after the order's review: U45's rotation in the upload; the four edge jacks are soldered by hand, like
the frames and the header, and their lands lost their paste; R4102 (not fitted) lost its paste; nine parts gained a pin 1 dot;
thin silkscreen strokes are 0.15 mm. No net, no part and no copper changed. After the walk of the paths nothing on the board changed:
one rule went into the controller's logic (the amplifier is never on with the switch on its spare throw, whose resistor is a sixteenth of a
watt), and five into the interface and the bring-up.

Not run: GPT-6.3 Astra, which the shared guide names first among outside reviewers. It is paid from Copilot's plan, which
Jason has not offered for this board.

## What would most likely make the first board a dead one

In the order I would bet on them, with what stands against each. None is known to be wrong.

| | what | what stands against it |
|---|---|---|
| 1 | **A part turned at JLCPCB.** The upload's rotations are predictions from JLCPCB's drawings; none of this board's codes has been seen in a preview | The release stops unless every chip agrees with its own drawing. The preview is still the authority: `PLACEMENT_CHECKS.txt` lists all 30 groups of parts that can be turned wrong. Look hardest at D1 and D2: a suppressor reversed is a short across a supply |
| 2 | **Holes under the chips left open.** 54 of the 1017 small holes stand in pads under paste and are labelled component holes; open, they drink the solder from under the power amplifier | The remark names them by size and count. Look for them among the filled holes in the production file before confirming |
| 3 | **The chopper (SKY13351), 1 x 1 mm at 0.35 mm pitch**, bridged or open | 0.13 mm of mask between its pads; JLCPCB's X-ray is in the estimate. The radar's own path does not pass through it: it switches the calibration signal (step 10 of the bring-up) |
| 4 | **The synthesizer does not lock, or not over the whole sweep.** The loop is simulated (`sim/pll_sweep.py`), not measured; the VCO's tuning curve is its data sheet's; its RF input has -0.1 dBm typical in a window of -5 to +5 but -7 with three parts at their minimums together (the walk of the paths) | Step 4 of [BRINGUP.md](../BRINGUP.md) tunes one frequency first, and says what a starved input looks like and which resistor cures it. The loop filter's parts are 0402 and 0603 on the top: changeable |
| 5 | **The amplifier's heat.** 186 C at the junction when the head is stacked on the digitizer with air on its top face only (`sim/thermal.py`, rough) | Moving air on both faces or a plate against the back is part of the build ([LAYOUT.md](../LAYOUT.md), "Ground, supplies, heat"); the bench never runs it without a fan; the amplifier stays off until step 7, and LOCK low switches it off in logic |
| 6 | **The edge too thick for the jacks.** JLCPCB's tolerance on 1.6 mm allows 1.76 mm; the slot is 1.73 mm | The remark asks for 1.45 to 1.70 mm at the edge. The jacks go on by hand, so a tight edge costs a few strokes of a file, not a board |
| 7 | **A consigned reel mixed up or late.** Three parts are sent to JLCPCB | Order only when all three show in the account; one spare of each |
| 8 | **A header line driven while the head has no power** | A rule in the controller, simulated; step 1 of the bring-up powers the head with the header open |
| 9 | **A level off by several dB.** The amplifier's gain alone is 29.5 to 36 dB by its data sheet: one attenuator setting gives 15 to 30 dBm from board to board | Step 7 sets each board's power from the analyzer or the amplifier's own detector, not from a table |
| 10 | **Something else off by a few dB** somewhere along 30 parts at 5.8 GHz | Each stage can be measured alone: MMCX jacks at the synthesizer, the clock and the four baseband outputs, a test pad on every supply |

## Not verified

- Anything on hardware. Every RF number is computed, from data sheets and from field solutions of pieces of the copper.
- JLCPCB's placement preview, their rules of the day, the drilling charge (1318 holes since 2026-12-26, 227 thousand a square metre, over their 150), and whether
  Standard PCBA has a limit on holes a board. Their help pages were read once today for the rails (5 mm on two opposite sides,
  added to a board under 70 x 70 mm).
- The oscillator's phase noise and its supply's upper limit (its data sheet gives neither): [TO_FETCH.md](../TO_FETCH.md).
- Which of two readings of the synthesizer's ramp timing is true: the bench decides, and the driver takes either (`start_for()`).
- The controller and the driver on a real board.

## What is Jason's to do

Before paying:

1. **Bought on 2026-12-30, at JLCPCB itself:** HMC431LP4ETR x 2 and LMX2491RTWR x 3 from its shelf; ADL5380ACPZ-R7 x 5 and HHM1907B1 x 80 as a pre-order, confirmed or refunded within 48 hours. **Wait until all four lie in the account under
   My parts lib, and take them from there on the order's parts page.** The rest of this step is what was planned before, for a pre-order that falls through; the jacks, frames and header are still to buy.
   **Three parts have to reach JLCPCB. Look first whether its Global Sourcing buys them for you** ([PARTS.md](../PARTS.md), "Two ways", 2026-12-26). If not: **apply to JLCPCB to send them in, and buy them once it agrees** (table in [PARTS.md](../PARTS.md), with the export numbers to name; `python3 tools/consign.py` says if each is
   still needed): for JLCPCB, HMC431LP4E x 3, ADL5380ACPZ x 5 (none free there since 2026-12-28), HHM1907B1 x 12, and send them as consigned parts; for the lab, ten
   132322 jacks, the three frames with covers (their drawings were read and their feet laid on the board's lands on 2026-12-24, evening: they fit), the header. Wait until the three show in JLCPCB's account.
   Meanwhile the thin parts of the shelf can be bought into the account's own library, so that they are still there: [PARTS.md](../PARTS.md), "Going from the shelf" (2026-12-28).
2. **Make the release again on the day** (`python3 tools/release_age.py` says whether the folder is older than its board or its scripts; made again on 2026-12-26, 11:44, with the rails' request): `python3 head/build.py --checks`, then `python3 head/mfg/make_release.py` (stock and prices are the day's;
   it stops if anything no longer agrees). It orders nothing. Do it before the order form is open: it rewrites the folder that is uploaded.
3. **Upload** `DroneSAR-C_gerbers.zip`, `DroneSAR-C_bom.csv`, `DroneSAR-C_cpl_jlcpcb_upload.csv`, and set the form from top to bottom as `FABRICATION_NOTES.txt`
   says: it follows JLCPCB's form line by line, and `>>` marks what is not the form's default. Paste its two remarks, each in its own box: the PCB Remark (every small hole filled and capped; the
   edge's thickness) and, since the evening of 2026-12-24, the Assembly remark (how the rails are joined). Until the afternoon of 2026-12-24 there were two remarks, too long together for the box, which takes 200 characters; the release now stops
   on that, on a field that is missing or out of order, and on a Gerber zip without the impedance table (`tools/check_order_notes.py`).
4. **In the placement preview**, go through `PLACEMENT_CHECKS.txt`: U45 first, then D1 and D2, then the rest. Write down what is wrong and by how much;
   it goes into `mfg/jlc_rotation.py` and the release is made again.
5. **Read the drilling charge off the cart**, and ask whether 1318 holes on a board is accepted under Standard PCBA.
6. **In the production file** ("confirm production file" is ticked): the holes under U11, U12, U13, U4, U21, U31 and in FL2's pads are among the filled
   ones; the rails are on the two 100 mm edges, joined by tabs
   and not by a V-cut, with no tab at the lands of J1 and J2 (`PANEL_REQUEST.txt`, in the Gerber zip); the four jack lands reach the edge.

When the boards come: [BRINGUP.md](../BRINGUP.md), from step 0. Nothing radiates until section 9 of the plan is settled: loads and attenuators only.
