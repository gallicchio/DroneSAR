# The digitizer against the shared guide's gates

[ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) keeps a numbered list of what every board is held against (`guide/verification/gates.md`), gathered from the faults of the boards
before this one. **This page goes through it one by one, because on 2026-12-25 a reviewer found a fault here that the list already named** (gate 35 and the rule beside it in `guide/power/power.md`,
added the evening before): the board had been held against its data sheets and never against that list. Each row says which script asks, or why the gate does not apply.

| gate | asks | here |
|---|---|---|
| A1 | every power pin by voltage | `digitizer/gen/circuit.py` (limits from the data sheets, every pin in six power states); `prove_digitizer.py` plants wrong rails. Two reviewers did it again by hand |
| A2, 2b | each pair's polarity, connector to chip | `circuit.py` and `wires.py`, through the USB protector's own pin pairs; both reviewers |
| A3, 2d | connectors against the standard's drawing | USB-C, the Ethernet jack and XT60 by JLCPCB's drawings laid on the pads (`digitizer/mfg/placement_check.py`); the head's socket by `tools/mate_check.py` |
| A4 | parts not fitted | none on this board |
| 1, 4 | ERC; no overlaps on the sheets | `digitizer/gen/draw.py`: 0 and 0 |
| 2, 2c, 3 | pins against the figure; every path walked | `wires.py`, a second list by pin number; both reviewers' tables |
| 5 | DRC as strict as the house, with parity | `tools/pcb_check_d.py`, nothing ignored |
| 6 | pads where KiCad puts them, a 3D model each | the pod is built from the board's own models (`mech/build.py`) |
| 7, 10, 18 | silkscreen; revision and date | `digitizer/gen/dsilk.py` drops nothing without saying so; the pictures looked at |
| 8, 9, 12, 17 | codes, stock, placements, nothing for a hand, the release read | `digitizer/mfg/make_release.py`, `prove_release.py` |
| **11, 16** | **each rail's width against its current** | **was missing. `tools/neck_check.py`: each current's way from source to load, and every net at a coil, bead, fuse or switch is listed or the check fails** |
| 13, 14 | no one-pin nets; the design's sums against the netlist | `circuit.py`: none; its regulators, dividers and start voltages, now over the parts' limits |
| 15 | fiducials, layer markers, paste | three on each face, numbers in each layer's copper (`dboard.py`); `tools/mask_check.py` |
| **16** | **copper balance by quarters** | **was missing. `tools/balance_check.py`: F.Cu 77 against B.Cu 83 %, the planes 94 and 94, inside 90 and 82; no layer's quarters differ by more than 18 points** |
| 19 | clock lengths against the last revision | the first revision; `tools/net_lengths_d.py` holds them for the next |
| **20** | **every class binds the nets it was written for** | **was missing. `balance_check.py`: 49 patterns, none binds nothing** |
| 21 | vias in every exposed pad | `tools/layout_review_d.py`: U1 15, U20 4, U21 17, U22 22, U40 14 |
| 22, 24 to 32, 34 | RF lines | none here: the fastest line is a 125 MHz clock. The head has them |
| 33 | ground under every accurate analog line | `tools/ground_check_d.py`, `layout_review_d.py` |
| **35** | **every neck opened and the nets joined again** | **was missing. `tools/neck_check.py`, both halves** |
| return vias at fast vias | | `ground_check_d.py`, 1 mm |
| drop on the extracted copper | | `sim/digitizer_supply_drop.py`; **now also the fullest via** |
| pair skew | | `net_lengths_d.py` |
| gates that had never run | each run once here, each with a planted fault | `prove` in `neck_check.py`, `prove_digitizer.py`, `prove_draw.py`, `prove_release.py`, `gateware/digitizer_pins.py`; `mate_check.py` plants its own |

What the list cannot settle for this board: the loads are estimates until one is measured, and so is the heat that follows from them (`sim/digitizer_thermal.py`).
