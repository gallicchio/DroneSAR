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
| 4 of the first list (new 2026-12-26) | every footprint compared with its part | `tools/check_lands.py` in the release: 427 by JLCPCB's drawing, 9 bare test pads (`digitizer/gen/lands.json`), 4 screw holes, none passed over |
| 1, 4 | ERC; no overlaps on the sheets | `digitizer/gen/draw.py`: 0 and 0 |
| 2, 2c, 3 | pins against the figure; every path walked | `wires.py`, a second list by pin number; both reviewers' tables |
| 5 | DRC as strict as the house, with parity | `tools/pcb_check_d.py`, nothing ignored |
| 6 | pads where KiCad puts them, a 3D model each | the pod is built from the board's own models (`mech/build.py`) |
| 7, 10, 18 | silkscreen; revision and date | `digitizer/gen/dsilk.py` drops nothing without saying so; the pictures looked at |
| 8, 9, 12, 17 | codes, stock, placements, nothing for a hand, the release read | `digitizer/mfg/make_release.py`, `prove_release.py` |
| **11, 16** | **each rail's width against its current** | **was missing. `tools/neck_check.py`: each current's way from source to load, and every net at a coil, bead, fuse or switch is listed or the check fails.** 46 ways, none too thin |
| 13, 14 | no one-pin nets; the design's sums against the netlist | `circuit.py`: none; its regulators, dividers and start voltages, now over the parts' limits |
| 15 | fiducials, layer markers, paste | three on each face, numbers in each layer's copper (`dboard.py`); `tools/mask_check.py`; since 2026-12-26 `tools/plotted.py` counts the fiducials in the plotted files |
| **solder mask (new 2026-12-26)** | **the strip between two openings, and copper beside an opening, on the plotted files** | **the second half was missing, and the board had the fault: 137 places at the FPGA where a track or via stood 0.062 mm or more from a ball's opening and JLCPCB asks 0.09.** Found by another board's session. The footprint now opens the mask 0.04 mm round a land, not KiCad's 0.075; nearest copper 0.097 mm, narrowest strip 0.150 of 0.10. `tools/mask_dams.py` in both releases, with four planted faults each time |
| **16** | **copper balance by quarters** | **was missing. `tools/balance_check.py`: F.Cu 77 against B.Cu 83 %, the planes 94 and 94, inside 90 and 82; no layer's quarters differ by more than 18 points** |
| 19 | clock lengths against the last revision | the first revision; `tools/net_lengths_d.py` holds them for the next |
| **20** | **every class binds the nets it was written for** | **was missing. `balance_check.py`: 49 patterns, none binds nothing** |
| 21 | vias in every exposed pad | `tools/layout_review_d.py`: U1 15, U20 4, U21 17, U22 22, U40 14 |
| 22, 24 to 32, 34 | RF lines | none here: the fastest line is a 125 MHz clock. The head has them |
| 33 | ground under every accurate analog line | `tools/ground_check_d.py`, `layout_review_d.py` |
| **35** | **every neck opened and the nets joined again** | **was missing. `tools/neck_check.py`, both halves.** None under its limit; the 1.1 V plane is 0.64 mm at its narrowest (0.14 before). Among the FPGA's vias, 0.8 mm apart, no gap can be over 0.25 mm: there each is asked for 0.15, and `sim/digitizer_supply_drop.py` asks 2 A/mm of all of them together. The changed gates still fail the old board |
| 36 | every pad on an RF net as a capacitor | does not apply, as 22: no RF line on this board |
| return vias at fast vias | | `ground_check_d.py`, 1 mm |
| drop on the extracted copper | | `sim/digitizer_supply_drop.py`; **now also the fullest via (0.47 A) and the densest copper (1.95 A/mm of 2)** |
| pair skew | | `net_lengths_d.py` |
| a drilled hole and another net's copper inside the board | | the rules of the board file. **This row said "0.20 mm or more at 1361 vias" until 2026-12-26, and that was so inside the board only**: on the front, 13 vias in U40's pads stand 0.175 mm from the next pad (reason in [DIGITIZER.md](../../docs/DIGITIZER.md#the-board)), and two pegs of J4 0.195 from its own ground pads. Holes that take leads: 0.33 or more |
| **34, 35 on what is sent (new 2026-12-26)** | **the plotted copper joined by the plotted holes, against the circuit** | **`tools/plotted.py` in the release, after BenchPower's: nets, necks, gaps, holes, rings, edge, mask, paste, parts; 14 planted faults a time, all found** |
| **under metal (new 2026-12-26)** | **nothing but ground, or copper under ink, below a connector's grounded body** | **was missing, and the board had the fault: a track under the USB shell, now on the back; the same evening, eight lines under the Ethernet jack, now under ink. `tools/under_metal.py` in the release; it stops at a connector nobody has looked under** |
| **a pack plugged in (new 2026-12-26)** | **the surge against the pulse limits of the parts in its way** | **was missing: 70 to 145 A through a transistor for 60. Q1 changed; `sim/plug_in.py`** |
| lines under a screw's washer | | `ground_check_d.py`, check 6: nothing but ground within 4.0 mm of a hole's middle on the outsides; **since 2026-12-26 also nothing but ground within 0.45 mm of its wall inside the board: the 3.3 V plane stood 0.21 mm off at all four** |
| gates that had never run | each run once here, each with a planted fault | `prove` in `neck_check.py`, `prove_digitizer.py`, `prove_draw.py`, `prove_release.py`, `gateware/digitizer_pins.py`; `mate_check.py` plants its own |

| **10 (2026-12-26)** | **the printed date** | **said 2026-12-24 on a board changed on the 26th. `tools/release_age.py` holds it against git, and the release stops on it** |
| **23 (2026-12-26)** | **every page is filled** | **the assembly drawings filled a third of their page. `tools/fit_pdf.py`, in the release** |
| 14, the currents and capacitors (2026-12-26) | | the necks and drops now take each rail's current from the circuit's own sum and stop when they were given less; every regulator's output capacitance is held to its sheet |
| **5, 23 (2026-12-29)** | **what the sheets' boxes name is on the board** | **`tools/sheet_words.py`: references, part names, values, nets, addresses, files; and the sheets against the board, pin for pin. Whether a sentence is true only a reader can say ([the report](../../docs/reviews/2026-12-29-comments.md))** |
| 3.3 V for the Ethernet chip (2026-12-26) | rises in 0.5 to 100 ms | `sim/digitizer_power.py`: 5.0 ms, 3.9 to 6.4 |

`python3 tools/gates.py` runs every one of these for both boards, side by side in half a minute; `--prove` adds the planted faults. A check in `tools/` that nobody runs makes it fail.

What the list cannot settle for this board: the loads are estimates until one is measured, and so is the heat that follows from them (`sim/digitizer_thermal.py`).
