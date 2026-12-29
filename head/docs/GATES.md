# The head against the shared guide's gates

[ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) keeps a numbered list of what every board is held against (`guide/verification/gates.md`), gathered from the faults of the boards before this
one. The digitizer had been walked through it on 2026-12-25 ([its page](../../digitizer/docs/GATES.md)); **the head had not until 2026-12-26, and five of the gates written for RF boards had never been asked of
the one RF board here.** Each row says which script asks, or why the gate does not apply. `python3 tools/gates.py` runs them all, `--prove` with a planted fault for each check that has one.

| gate | asks | here |
|---|---|---|
| A1 | every power pin by voltage | `head/gen/circuit.py`: limits from the data sheets, every pin in four power states; `tools/prove_circuit.py` plants wrong rails |
| A2, 3 | each pair's polarity; every path walked | `circuit.py`; [every path hop by hop](../../design_reviews/2026-12-24_Claude-Fable_paths/PATHS.md), from the netlist |
| A3 | connectors against the drawing | the header against the digitizer's socket, `tools/mate_check.py`; the edge jacks by Amphenol's drawing (`gen/launch_geom.py`) |
| A4, 8 | every footprint compared with its part, none passed over | `tools/check_lands.py` in the release |
| 1, 2, 4 | ERC; pins against the figure; no overlaps on the sheets | `gen/draw.py`: 0 and 0; the parts' pins from the data sheets, read again by three reviewers |
| 5 | KiCad's rules, with the sheets' nets | `tools/pcb_check.py`: 0 errors. One warning, known: a strip of ground pour under 0.127 mm that carries nothing |
| 6 | pads where KiCad puts them, a body for each part | `gen/fp_geometry.py`; `tools/render.py` stops at a part without a body |
| 7, 18 | silkscreen | `gen/silk.py` drops nothing without saying so. Since 2026-12-26 twelve names lie over a via: they are filled, capped and under mask |
| **10** | **the printed revision and date** | **was wrong on both boards: they said 2026-12-24 and had been changed since. `tools/release_age.py` holds the printed date against git's last change of the board, and both releases stop on it** |
| 9, 12, 17 | codes, stock, placements, the release read | `mfg/make_release.py`; what is for a hand is listed: frames, edge jacks, header |
| 11, 16, 35 | each rail's width against its current; necks | `tools/neck_check.py`, `sim/supply_drop.py`, `tools/etch_check.py`; the currents from the circuit's own sum |
| 13, 14 | no one-pin nets; the design's sums against the netlist | `circuit.py`; regulators' output capacitance for every regulator, in `gen/model.py` for both boards |
| 15 | fiducials, layer markers, paste | none of its own: JLCPCB's rails carry them, asked for on the form. Own ones are on the rev B list. `tools/mask_check.py` |
| 16, 20 | copper balance; classes that bind | `tools/balance_check.py` |
| 19 | clock lengths against the last revision | the first revision |
| **21** | **ground holes in every exposed pad** | **`tools/rf_gates.py`, by chip: 25 under the amplifier, 9 under the switch, the attenuator, the oscillator and each mixer** |
| 22 | every launch | `tools/ground_check.py` on the filled board; `tools/plotted.py head` holds the plotted files to the same nets and gaps |
| **23** | **every page is filled** | **was not so, on either board: the assembly drawings filled a third of their page. `tools/fit_pdf.py`, CostasLink's, now fits them in both releases** |
| **24** | **RF nets against the shortest tree** | **`tools/rf_gates.py`: the worst is TX_H, 11.9 mm where 8.7 would do** |
| 25 | every RF path simulated as laid | `sim/as_laid.py`, `sim/field/groups.py`: within the windows of the data sheets |
| **26** | **bypass parts close to the pins they serve** | **`tools/rf_gates.py`: 19 supply pins, the farthest 1.17 mm from its capacitor (the amplifier's pin 9), the rest within 0.84** |
| 27 | a via in every shunt's ground pad | `tools/ground_check.py`: 20 shunts, the farthest 0.05 mm |
| **28** | **a small capacitor at each choke's cold end; its resonance** | **`tools/rf_gates.py`: 100 pF at 0.28 to 0.30 mm.** The chokes are wire-wound, Murata's LQW15AN18NJ00D. They resonate at 4.5 GHz by the distributors' listings, and the maker's own circuit has Coilcraft's 0402CS-18N at 3.1. So both are small capacitors in the band: computed from those figures, ours is 990 ohm beside the 50 ohm line at 5.8 GHz and the maker's 260 |
| 29 | which chains share a supply area | the amplifier has its own regulator and area (5V_PA); **both receivers and the buffer share 5V_RX**, each chip behind its own 100 pF. The buffer carries the oscillator, which the mixers are given anyway |
| **30** | **no ground far from a via: 1.8 mm near RF, 4 mm elsewhere** | **failed: up to 7.3 mm beside a transmit jack, 8.9 elsewhere, and 18 % of the ground near RF over the limit. 230 vias more, set after the last track where there was room: 6 % is left, under chips and between tracks, the most 5.4 mm outside the corners, where the screws' heads are** |
| 31 | the isolation budget | `sim/level_plan.py`: 50 dB from antenna to antenna is assumed, and measured first on the bench |
| **32** | **ground vias beside each line** | **0.75 to 1.7 a millimetre, where the guide asks 1.5.** Kept: these lines were drawn for one every 2.4 mm on each side, a tenth of a wave, and the ground beside them is nowhere over 3.3 mm from a via of its own. Gaps and planes: `tools/ground_check.py` |
| **33** | **ground beside every quiet line** | **`tools/rf_gates.py`: 72 runs of the baseband and the tuning voltage, none with less than 95 % (its own pins' openings left out)** |
| 34 | the plotted copper | `tools/plotted.py head`, in the release |
| **36** | **no pad on an RF line is a capacitor: at most 0.05 pF over the line it stands in, as a plate over the ground below; and whole ground on In2 under every opening in In1** | **`tools/rf_gates.py`, since 2026-12-28.** The rule was kept for the 0402 parts and asked of nothing else: a field solve found the harmonic filter's lands at 0.48 pF and the dummy load at 3 dB of return loss. Now 0.01 pF at most. The plates' figure is 1.3 to 1.5 times too low (edges), so this gate finds a wrong pad; it does not say how a pad behaves |
| **by hand** | **no via that is not ground within 0.5 mm of a land that is soldered by hand** | **`tools/rf_gates.py`, since 2026-12-29: the shield frames' lands, the nearest at 0.53 mm.** Five stood at 0.17 to 0.28 |
| **5, 23** | **what the sheets' boxes name is on the board** | **`tools/sheet_words.py`, since 2026-12-29: references, part names, values, nets, addresses, files; and the sheets against the board, pin for pin.** Whether a sentence is true only a reader can say ([the report](../../docs/reviews/2026-12-29-comments.md)) |
| under metal | nothing but ground, or copper under ink, below a jack's body | `tools/under_metal.py`, in the release |

What the list cannot settle: no RF number of this board is measured.

Sources of the chokes' resonances: [Murata's part at RS](https://uk.rs-online.com/web/p/surface-mount-inductors/1669792), [Coilcraft's 0402CS-18N](https://www.coilcraft.com/en-us/products/rf/ceramic-core-chip-inductors/0402-(1005)/0402cs/0402cs-18n) (search listings, 2026-12-26; neither data sheet was read).
