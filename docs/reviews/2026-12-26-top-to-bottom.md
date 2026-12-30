# A review from the concept down to the pads, 2026-12-26

Asked for by Jason (Prompt 38): "another big top to bottom design review yourself, from concept all the way down to PCB pads and mechanical issues", against every relevant lesson of
[ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) and with the sessions that review the other boards. Done by Claude Opus, who also made the design: **an author's review, not an outside one.**
It looked where the earlier ones had not: at what each check leaves out, at the files that are sent, and at the moments between two states (a pack plugged in, a jack turned, a script run twice).

**Result: the concept holds and no wrong pin or net was found. Five faults on the digitizer, one on the head and one on both were worth a change, and all are mended. A second pass that night walked the head
through the shared list of gates, which nobody had done, and found the last two rows below. Nothing is ordered, built or measured.**

## Changed on the boards

| | board | found | done |
|---|---|---|---|
| 1 | digitizer | **A flight pack pushed on to the XT60 puts 70 to 145 A through Q1's diode for some 20 us in likely cases**; the AOD409 is rated for 60 A in pulses. Two reviews had looked at its steady current. Simulated: `sim/plug_in.py` | Q1 is an SQD50P06-15L: 200 A, same package and pins, $0.65 more |
| 2 | digitizer | **The 3.3 V plane stood 0.21 mm from the wall of all four screw holes**, and the screws are at ground. The gate said "nothing but ground" but had not asked the planes. BenchPower's and BenchRF's sessions found the same on theirs | 0.5 mm; the gate asks every layer |
| 3 | digitizer | The track `GNSS_MARK` ran under the USB connector's grounded shell with only solder mask between | It passes on the back, by one more via |
| 4 | head | **The signal lines of five bench jacks (J6 to J10) ran out under the jacks' own grounded bases**, with only solder mask between | 20 pieces of silkscreen ink over them. The head's copper, mask, paste and holes are the same as before, compared as shapes |
| 5 | digitizer | **The 2.5 V regulator U6 had 10.8 uF at its output; its data sheet allows 10**, what stands behind a bead included. Found the same evening by a hint of another board's session. The head's check had the rule, the digitizer's had not inherited it | C1011 is 1 uF; the rule is in both checks, each with a planted fault |
| 6 | digitizer | Eight lines ran under the back wall of the Ethernet jack with only solder mask between, and one of them under the tab by its post too. By the maker's drawing that metal ends 0.25 mm above the board, with a tolerance of 0.25 mm. The check had left this jack out, with a wrong reason. Found the same evening by a hint of CostasLink-FMC's session: look at photographs of a connector's underside | Silkscreen ink over them, no change of copper; the check stops at a connector that is not in its lists |
| 7 | head | **The ground pours hung loose at the edges**: up to 7.3 mm from the nearest ground via beside a transmit jack, and 18 % of the ground near RF farther than the 1.8 mm that Jason's own rule allows. A strip of 7.3 mm is a quarter of a wave at 5 GHz. The first pass had measured 8.4 mm and written it off as "no RF part within 9 mm", which was wrong | 230 ground vias more, after the last track, where there was room, and three stand elsewhere. All 1322 tracks and 1271 pads are where they were, compared one by one; the supply areas lost at most 2 %. **The board has 1318 holes now, 227 thousand a square metre (188 before): JLCPCB charges over 150, by a table it shows only in the cart.** 6 % is left, under chips and between tracks. `tools/rf_gates.py` asks |
| 8 | both | The boards print a date, 2026-12-24, that is older than their last change | 2026-12-26 on both, and in every sheet's corner; a release stops when the printed date is older than git's last change |

## Changed in the order

- **Both forms now ask JLCPCB to bake the parts** (about $8 a board type): loose chips draw moisture and can crack in the oven.
- **The files that are sent are now read as a tester would read them** (`tools/plotted.py`, after BenchPower's): the copper put together from the Gerbers, joined by the drill file, held against the circuit. 14 faults planted in each run, all found.
- **The head's placement file has an independent judge**: the digitizer's, which lays JLCPCB's drawings on the plotted pads. 307 parts, none wrong; 948 planted turns and shifts, all seen. Eight resistors of one code have no drawing.
- A release that fails no longer takes the good one with it, and a word the scripts do not know stops them. Both boards' releases wrote to one scratch file and could read each other's placements when run together: each has its own now.
- **The assembly drawings fill their page** (they took a third of it). Jason had asked for that on another board on 2026-10-29.

## Checks that were missing (the second pass)

- [`head/docs/GATES.md`](../../head/docs/GATES.md): the head against the shared list, one gate after another, as the digitizer had been. `tools/rf_gates.py` asks the six that no script had asked.
- `python3 tools/gates.py`: all gates of both boards in half a minute, side by side. A check in `tools/` that nobody runs makes it fail.
- What the head's check knew and the digitizer's had not inherited is in the shared model now: each regulator's output capacitance, for every regulator of both boards; one whose limits nobody wrote down is an error.
- The checks of necks and drops take each rail's current from the circuit's own sum. The table kept by hand had left out a quarter of the amplifier's supply current.

## Rules that were missing

- **An amplifier at the top of its current stays at 100 mW.** The heat plate's model gives it 174 C at 250 mW, where 170 is allowed, and 152 C at 100 mW. The script had been failing on this unnoticed, because no build ran it; `head/build.py` does now. Step 7 of
  [BRINGUP.md](../BRINGUP.md) measures the current that decides.
- **Ohms from every jack's pin to its shell before power**, with the value the netlist gives for each.
- **The satellites are checked with the pod on before it flies**: the 25 MHz crystals have a harmonic at 1575.0 MHz, inside GPS L1. Arithmetic, not a known fault. Step 9 of [BRINGUP_DIGITIZER.md](../BRINGUP_DIGITIZER.md).
- The converters' four channels are tried one at a time; edge jacks are turned with two wrenches.

## Looked at and kept

| what | why it stays |
|---|---|
| 13 vias in the Ethernet chip's pads stand 0.175 mm from the next pad on the outside; JLCPCB's page asks 0.20 to a track and names no pad | the copper gap is 0.10 mm, as allowed, and a hole that wanders by its ring stays in its own copper. [GATES.md](../../digitizer/docs/GATES.md) had claimed 0.20 everywhere and is corrected |
| The head has no fiducials of its own | JLCPCB's rails, asked for on the form, carry them in the same copper; own ones are on the rev B list |
| ~~Ground pour on the head up to 8.4 mm from a via~~ | **wrong, and mended the same night (row 7): 7.3 mm of it stood beside a transmit jack** |
| The FPGA's design uses seven of the chip's eight clock trees | enough. The build stops above eight; since this evening it also asks whether every clock that was given a tree was routed on it (`gateware/check_clocks.py`): on another board one was not, and nothing said so |
| The digitizer's coils saturate before their converters' limits act | only with a supply shorted on the board |
| USB plugged in with the board off puts about 1 mA into the USB chip's reset pin | the divider FTDI draws at PWRSAV# |

## Found right

- **The radar's sums, done again from the equations** without looking at the script: range cell 0.566 m, wavelength 51.8 mm, beat 1.77 MHz at 1000 m, sampling fast enough for the beam; the noise floor agrees with `sim/system_budget.py` within 1.5 dB.
- The synthesizer's loop: the two factors of 2 pi in its model cancel as they should, and the model in time agrees with it.
- The supply drop on the head's copper, solved on a grid twice as fine: within 3 %.
- Every gate of both boards, the pod's clash check and its 15 planted faults, and all 13 of the gateware's simulated tests.

## What this review cannot say

- Nothing is measured: levels, noise, heat and the antennas are computed, and the digitizer's loads are partly estimates.
- The field solutions of the antennas and the launches were read, not solved again.
- **Between a recording and an image there is no program yet.** The recorder, the simulated farm and the focusing exist, each alone. It needs no hardware, and is stage 4b of the [plan](../../PLAN.md).
