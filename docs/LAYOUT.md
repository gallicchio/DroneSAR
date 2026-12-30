# The head's layout, choice by choice

DroneSAR-C rev A, 100 by 58 mm, six layers, parts on the top only but for the connector. **Everything here is computed; nothing is built or measured.**
The board is written by `python3 head/gen/board.py` from three plans that a person can read: [`place.py`](../head/gen/place.py) says where each part stands,
[`rfplan.py`](../head/gen/rfplan.py) draws every 50 ohm line, [`copper.py`](../head/gen/copper.py) does the rest and hands the slow lines to a router.
Coordinates below are millimetres from the north-west corner, y to the south.

![the top copper](images/head_top.png)

## Where things stand

- **The signal goes round the board once.** Oscillator in the middle; west of it the attenuator, amplifier and switch, to the two transmit jacks on the
  north edge; east of it the two receivers, to their jacks on the east edge. So the strongest place (the transmit jacks, 24 dBm) and the weakest (the receive
  jacks, -100 dBm) are on different edges and 70 mm apart, with the synthesizer between.
- **The two receivers are one drawing, twice, 18 mm apart.** Their difference is what interferometry measures, so nothing about them may differ but the
  place. The two LO lines from the splitter are 8.5 and 10.5 mm: a fixed phase of some 25 degrees, the same in every sweep, taken out by calibration.
- **Supplies and digital lines stay south.** The connector is on the south edge, on the back, where the digitizer will be.

## The six layers

| layer | what is on it |
|---|---|
| F.Cu | the parts, every 50 ohm line but two, ground |
| In1 | ground, whole, but for small openings under parts that stand in a line |
| In2 | control lines; receiver 1's echoes; ground |
| In3 | the supplies as areas; receiver 2's echoes; ground |
| In4 | ground, whole |
| B.Cu | ground; the calibration line; the bench jack of the synthesizer |

*The trade.* Four layers would cost some $40 less for five boards. They would put supplies and control lines in the plane under the RF lines, and the 50 ohm
line and the jack's launch would have to be solved again. BenchRF has both for this stack-up, solved to 6 GHz.

## The lines

0.32 mm wide with ground 0.25 mm away on both sides, over In1: 50.6 ohm, 0.027 dB/mm at 6 GHz. Ground vias stand beside each line at most 3 mm apart: a tenth of a
wave. Ground beside a line with no via of its own for a long way rings: on BenchRF 19 mm of it rang at 4.1 GHz.
**The same holds for the pours at the edges**: after the last track a step looks for the place farthest from a ground via and sets one there, until none is over 1.8 mm near RF or 3 mm elsewhere, or there is no
room (`loose()` in `copper.py`, 230 vias; since 2026-12-26). It keeps out of the four launches, whose vias are part of what was solved.

| line | mm | dB at 5.8 GHz |
|---|---|---|
| calibration, transmit switch to the receivers, on the back | 83 | 2.2 |
| oscillator to the receivers' splitter | 17.5 | 0.47 |
| switch to the V jack, to the H jack | 16.7, 12.6 | 0.44, 0.33 |
| splitter to the attenuator | 15.9 | 0.42 |

**An 0402 part is wider than the line**, so its pads are a small capacitor to ground. Where a part stands in a line, In1 is open under it (0.7 by 1.6 mm) and the
ground it sees is In2, three times as far. BenchRF solved that in 3D: 10 dB of return loss without the opening, more than 25 with it.

**The receive jacks showed how much it is worth.** An ESD diode and the calibration tap hang on that line, before the first amplifier, where every tenth of a dB is
lost for good. The first layout had no opening under them. The circuit calculation found it, and a 3D solution of the board's own copper
([`sim/field/groups.py`](../sim/field/groups.py), openEMS) settled the size:

| In1 under the diode and the tap | return loss at 5.8 GHz | lost on the way |
|---|---|---|
| whole | 11.9 dB | 0.49 dB |
| open under each part, 0.70 mm wide | 17.6 | 0.27 |
| open under both, 1.55 by 1.42 mm | 22.6 | 0.22 |
| **open under both, 1.95 by 1.42 mm** | **27.9** | **0.20** |
| the same, with the diode of 0.15 pF in place of 0.13 since 2026-12-30 | 24.4 | 0.21 |

The last 0.2 dB are the tap itself: 1 k beside a 50 ohm line.

**Two places had been left out, and on 2026-12-28 a field solve of the whole transmit output found both** ([the review](reviews/2026-12-28-field.md)). The rule above was asked of 0402
parts only.

| | as laid until then | now |
|---|---|---|
| **the harmonic filter's two end lands**, 1.80 by 1.04 mm, over whole In1: 0.48 pF each, where the board its data sheet was measured on has 0.11 | the amplifier's pin sees 8 dB of return loss | In1 open under both and 0.10 mm round them, over whole In2: 0.10 pF, 17 dB |
| **the dummy load**, two resistors of 100 ohm in 0805 | 3 dB: 9 ohm, not 50 | a ladder of five in 0402 along one line over opened ground: 21 dB |

- *The filter.* A part's figures hold on the land they were measured on. So the opening is sized to give the **same** capacitance as the maker's board (its drawing is on the data sheet: 0.508 mm of
  RO4350B over ground), not the least. Three ground vias in a row between the two openings close the way under the filter from one to the other. The model's ladder of the filter on this copper loses 0.7 to
  1.4 dB from the amplifier to the switch, where on the old copper it lost 2.3 to 4.0 and the plan has 0.75.
- *The load.* Every resistor to ground has about a nanohenry in its body and its via, 38 ohm at 5.8 GHz, and its lands are capacitors. Put side by side they do not add up to 50 ohm: four of 200 ohm in 0402
  gave 8 dB. A ladder takes the power out step by step, so what is wrong with the last resistor is hidden behind the ones before it. *The trade*: five parts for two, all but one of values that cost no feeder.

[`sim/as_laid.py`](../sim/as_laid.py) solves each RF path with these lengths and with the chips' reflections at their data sheets' size and any phase:

| at | computed | window |
|---|---|---|
| the demodulators' LO pins | -1 to +2 dBm | -6 to +6 |
| the synthesizer's Fin | +1 to +4.4 dBm (its tap is 91 ohm since 2026-12-28) | -5 to +5 |
| the amplifier's input, attenuator at 0 dB | -3 to -1 dBm | under +5 |
| from the amplifier to a transmit jack, the copper and its reflections alone | 0.5 dB to H, 0.7 to V; -3.3 to +1.8 as the phases fall | the level plan has 0.4; 1.0 in the middle stops the build |

The level over the 265 MHz of a sweep changes by 0.3 dB, 0.6 at worst. That matters: a ripple of 0.5 dB from crest to trough makes a false echo on each side of the true one, 37 dB under it.

## Shields

Three bought frames, Laird BMI-S-205 (38 by 25 mm) over the transmitter and over the receivers, BMI-S-203 (26 by 26 mm) over the synthesizer. Jason solders them
after the first tests; the covers snap on and off.

- **A can is a cavity, and a cavity rings.** The first resonance has to lie over 5.925 GHz, or the can couples what it should part. Computed in
  [`sim/can_modes.py`](../sim/can_modes.py), with the parts in it: 7.0 GHz for the larger, 7.9 for the smaller. The next size up would ring at the sweep's upper edge. (Until 2026-12-29 this said 6.7 and 7.6: the parts under the
  cover were a guess. Two shields solved in 3D have set it right.)
- **The transmitter's cover gets a sheet of absorber inside.** A ring outside the sweep is only half of the question; the other half is whether the amplifier under the cover still has gain there. The power
  amplifier has 16 dB at 7.0 GHz, where the whole shield rings when it is solved in 3D, and without a sheet it stands between 13 dB short of oscillating and 6 dB over. A tenth of a millimetre of iron-filled rubber stuck to the cover
  ends the ring: 21 dB short at worst. No copper changes for it. The receivers' cover gets a piece of the same sheet, for good measure; the buffer's needs none ([the report](reviews/2026-12-28-field.md), section 3.5; solved, not measured).
- **The lines go under the wall.** The frame's foot is cut away every 6 mm; each notch is 3 mm wide and 0.5 mm high. RF lines cross there on the top. Slow lines cross on
  inner layers, so none needs a filter at the wall.
- **Soldering the frames.** They stand 1.1 mm apart and no iron gets between them. Covers off; paste on the lands, the frame set down, hot air from inside, and the middle one (SH2) first. Or
  an iron from inside, a corner first and then the opposite one. The nearest parts inside are 0.44 mm from a land (C3422, C3412). Point the SYN jack's cable south, away from the can.
  No washers under the screws by the receivers' can.
- **Both receivers share one can.** Two cans would part them by 20 dB more, but the wall between them would take 5 mm of board, and what they hear is the same scene. Solved with the cover on, one
  receiver's amplified echo reaches the other's input some 55 dB down in the sweep: under the antennas' own cross-polarization, about 25 dB.

## Ground, supplies, heat

- **Vias stand in the pads**, filled and capped. A capacitor's ground is then 0.2 mm from its plane. JLCPCB does this at no charge on six layers.
- **Each supply is an area on In3**, not a track. From a regulator to its farthest load 9 to 10 mV are lost ([`sim/supply_drop.py`](../sim/supply_drop.py)). The first
  routing had cut the receivers' supply nearly in two with one slow track, and every rule check passed; the loss was 30 mV. Now the router keeps out of the areas' necks.
- **A supply pin meets its capacitor on the top**, before any via. The first layout had each pin and each capacitor go down to the supply's area by a via of its own, and what a mixer draws at
  5.8 GHz then went through both. The mixers have the nine vias under them that their maker's board has.
- **The board makes 8.4 W at 250 mW sent and needs moving air on both faces, or a plate** ([`sim/thermal.py`](../sim/thermal.py), rough; corrected by the review of 2026-12-24).
  The amplifier is a linear one that idles at 0.35 A, so 2.8 W of that is in it at 250 mW and 2.3 W at 100 mW; its junction's limit for a long life is 170 C. With 40 C around it:

  | case | amplifier's junction | board, mean |
  |---|---|---|
  | a small fan on both faces, 250 mW | 156 C | 69 C |
  | the same, 100 mW | 137 C | 67 C |
  | the same, an amplifier at the top of its data sheet's current | **186 C** | 72 C |
  | **stacked on the digitizer, the fan reaching the top face only** ([`sim/plate.py`](../sim/plate.py), as the next row; the coarser `sim/thermal.py` says 186 and 98) | **174 C** | 88 C |
  | the same with a plate in the gap against the back, at its drawn shape ([`sim/plate.py`](../sim/plate.py)) | 148 C | 75 C |
  | still air, 250 mW | **200 C** | 113 C |
  | still air, amplifier asleep | 74 C; 128 C in the low-noise amplifiers | 83 C |
  | stacked, top face only, the amplifier on 3.4 V (its current there is a guess) | 110 C | 87 C |

  So: **never run the board without a fan**, amplifier on or off. In the stack the back needs its own way out: the back under the amplifier and the regulators is flat ground, bare of
  parts, for a plate on a thermal pad (the header sets the gap; the plate is drawn in [MECHANICS.md](MECHANICS.md)). And the amplifier's supply can be moved from 5.0 to 3.4 V by moving one resistor (R4101 to R4102, beside U41), which by
  an estimate halves its heat and costs some 3 dB of the power to be had: its data sheet allows 3.15 to 5.5 V and gives curves at 5 V only, so it is a bench trial (BRINGUP.md, step 8b).

## The echoes

Four balanced pairs from the amplifiers to the connector. None crosses another. Receiver 1's are on In2 and receiver 2's on In3, one above the other with their own ground on
both sides, going down inside the receivers' can along its east wall, and out below its south wall. They carry under 6 MHz: their impedance does not matter, only that both legs of a pair see the same things.

The supply and the clock of the calibration's chopper go round outside them. The chopper runs at 500 kHz, in the middle of the echoes' band.

## What checks it

`python3 head/build.py` runs all of these; `python3 tools/prove_checks.py` plants a fault for each in a copy and sees that it is found.
`python3 tools/prove_circuit.py` does the same to the circuit's own check, in memory: a suppressor reversed, a regulator's enable on
ground, a divider's value changed, the clock's pair or the chopper's lines exchanged. The first time it ran, eight of ten passed unseen.

| check | asks |
|---|---|
| `pcb_check.py` | KiCad's rules, anything not joined, the board against the schematic |
| `ground_check.py` | loose ground; a via at every part that shunts RF; ground beside and under each line; the launches; each line against its plan |
| `rf_gates.py` | holes under each chip, detours, bypass parts' distances, the pours' farthest place from a via, ground beside the quiet lines, no pad on an RF line that is more than 0.05 pF over the line itself; eight planted faults |
| `etch_check.py` | does a net fall apart when 0.04 mm is etched off every edge? do two nets touch? |
| `mask_check.py` | is a strip of mask kept between neighbouring pads of different nets (0.10 mm at JLCPCB)? is there paste where no part is placed? |
| `supply_drop.py` | is every load reached, and what is lost on the way? |
| `as_laid.py` | the levels along the RF paths, with the real lengths |
| `under_metal.py` | does anything but ground run bare below a connector's grounded body? The lines of J6 to J10 leave under their own jacks: silkscreen ink lies over them, since mask alone is scratched through by a body that is pressed on and turned. J5's leaves on another layer |
| `../sim/plate.py` | the amplifier's temperature with the drawn plate, in the cases the design rests on |

## What is not known

- No RF number here is measured. The first board's first task is to compare the jacks and lines with them on the network analyzer.
- The amplifier is specified to 5900 MHz; the sweep ends at 5920.
- What the shields are worth. By the usual rule for a slot a 3 mm notch passes 19 dB less than an open wall, so the two walls between transmitter and receivers make
  some 38 dB; the bench has the last word ([BRINGUP.md](BRINGUP.md), step 8). What a wall does to the line under it is computed and is nothing: 48.5 ohm for 0.2 mm,
  54 dB of return loss (`sim/notch.py`).
- The heat's largest unknown is the air.
