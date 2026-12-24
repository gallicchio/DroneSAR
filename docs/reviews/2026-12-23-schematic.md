# Review of DroneSAR-C's schematic, 2026-12-23

By a second Claude agent that had the circuit and the data sheets but not the design's reasoning. Each finding was then checked against the data
sheet by the designer before anything was changed. Nothing here was measured or run in SPICE.

**It compared 20 pinouts with the makers' figures and found none wrong**, and found no footprint numbered the wrong way round.

| # | finding | checked | what was done |
|---|---|---|---|
| 1 | The four baseband amplifiers oscillate near 765 MHz: 5.6 pF in the feedback and nothing across the inputs | **True**, by the data sheet's own method, rebuilt as `sim/if_stability.py` | 10 pF across each pair of inputs. The check is a step of the build |
| 2 | The synthesizer's input gets -5 dBm, its minimum, and not the +1 the comment said | **True**: the comment counted the power in the wrong resistor | 270 ohm became 115: +0.5 dBm, -3.1 at worst. `sim/level_plan.py` now computes it |
| 3 | Its other input half goes straight to ground through 100 pF | True: the two should see alike | 49.9 ohm in series |
| 4 | The power amplifier is switched with a signal at its input | True: the maker asks for 1 us of quiet each side | No part. The attenuator goes to 31.75 dB first: `HEAD_INTERFACE.md` |
| 5 | Attenuator words can write into the synthesizer's registers | True. The review's rule, latch line high, is not promised by the data sheet | No part. An attenuator word is sent inside a harmless read command: `HEAD_INTERFACE.md` |
| 6 | 11.6 uF on a regulator that is stable to 10 | True | 10 uF became 4.7. The circuit check now adds up every LP5907's capacitors |
| 7 | Both 5 V regulators come near their 1 A | True of the amplifier's at full power; the receivers' is 0.82 A typical | At least 4 dB in the attenuator, as a rule for the firmware. Measure the receivers' supply on the first board |
| 8 | The calibration chopper's two lines are swapped, so it rests connected to the receivers | **True**: the truth table was misread | Swapped |
| 9 | The clock's edges may be slower than the synthesizer's best noise wants | True as a possibility | Nothing yet: measure, with the doubler on and off |
| 10 | The buffer is at compression; the attenuator loses 2.4 dB, not 2; a bias capacitor is not where the maker has it | True | Numbers corrected. The three QPL9503 circuits now match the maker's board part for part, which also moved a 0.2 pF to the other side of its 10 pF |

**Still open**

- The amplifier's stability in TI's SPICE model, before the order. **Read 2026-12-24, and it cannot answer**: the model (SBOM932A, version 2.0) has one plain pole at
  2.1 GHz where the data sheet's own curves have a plateau of 7 dB with the phase running through -180 degrees. It calls the circuit that oscillates by the curves
  stable, with 84 degrees. `sim/if_stability.py` works from the curves. Look for a line at 600 to 900 MHz on the first board.
- Which of two paddle sizes the ordered THS4541 has (1.45 or 1.66 mm). The land is 1.68: settle it with the solder paste opening in layout.
  **Settled 2026-12-24: either will do.** The paste is four windows of 0.68 mm, 1.7 mm2 in all; TI's own stencil for the 1.45 mm paddle is 1.34 mm square, 1.8 mm2, and
  under the larger paddle ours covers 63 %, a usual share.
- SN74LVC1G17 and SN74LVC2G04: pins came from other boards' part files and were not compared with a data sheet here. (TMP1075 was, afterwards:
  pins and address agree.) **Compared 2026-12-24** with SCES663E and SCES195O: every pin agrees.
