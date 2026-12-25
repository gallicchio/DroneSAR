# DroneSAR

**A synthetic aperture radar small enough for a drone, designed in the open as something to teach from.** It sweeps 265 MHz around
5.8 GHz, sends in two polarizations, listens with two I/Q receivers, and turns a straight flight into a radar image of the ground
beside it, by day or by night, through haze or smoke.

[![The RF head, DroneSAR-C, rendered from its KiCad files](docs/images/head_3d.png)](docs/images/head_3d.png)

> **Status, 2026-12-24: nothing is built or measured yet.** The RF head above has a schematic and a routed six-layer board. It passes its
> checks, and the eight reviews it has had, all by AI models, are answered; it is ready to order and has not been ordered. The digitizer has a
> checked circuit and no board. The pictures are renders (chips without a maker's 3D model are plain blocks of the right size), and every figure below is
> computed or from a data sheet.

| the front, shield frames left off | the back |
|---|---|
| [![Front of the RF head, every part](docs/images/head_front.png)](docs/images/head_front.png) | [![Back of the RF head: the connector to the digitizer](docs/images/head_back.png)](docs/images/head_back.png) |

## Why

A radar's sharpness along its path comes from the size of its antenna. A synthetic aperture radar carries a small antenna along a
line, records every echo, and lets a computer do afterwards what an antenna tens of metres long would have done. Satellites do it from
orbit; the same arithmetic works from a drone, at a scale where one person can build every part and see why each is there.

- **Images worth showing**: about 0.6 m of resolution out to about a kilometre, first in one polarization, then in all four as colour.
- **Something to learn from**: every choice is written down with what it costs, every number names the script or data sheet it came from,
  and each piece (synthesizer, receiver, sampling, navigation, image formation) can be opened, measured and redone.
- **Open from end to end**: a survey of what others have published ([docs/reference/PRIOR_ART.md](docs/reference/PRIOR_ART.md)) found no
  drone SAR with complete open hardware.

## How it works

![Block diagram: the RF head, the digitizer and the recorder](docs/images/system.svg)

Two boards, stacked on one connector with no cable between them. **The head** holds everything that belongs to the band, so another band is
another head. **The digitizer** holds everything that does not. One clock, the head's, makes the sweep, samples the echoes and counts the
satellites' second. Nothing the aircraft needs in order to fly passes through either.

## The numbers

| | designed for | computed | measured | from |
|---|---|---|---|---|
| Sweep | inside the 5650 to 5925 MHz amateur band | 5655 to 5920 MHz in 1 ms, 909 a second | TBD | [`system_budget.py`](sim/system_budget.py) |
| Resolution in range | 0.6 m | 0.57 m | TBD | the same |
| Resolution along the track, at 300 m | | 0.69 m from 16 m of track | TBD | [`image.py`](sim/image.py) |
| Weakest ground seen at 1 km, 250 mW | under the ground's own echo, about -25 dB (estimate) | -30 dB with 10 dBi antennas, -38 with 14 | TBD | [`system_budget.py`](sim/system_budget.py) |
| Power at the antenna jack | 100 to 250 mW at first | 0.4 mW to 0.6 W, in steps of 0.25 dB | TBD | [`level_plan.py`](sim/level_plan.py) |
| Receiver noise figure | | 2.9 dB; 3.8 beside strong leakage | TBD | the same |
| Receiver gain, jack to connector | | 54.8 dB | TBD | [docs/SYSTEM.md](docs/SYSTEM.md) |
| Error of the sweep | | 0.03 kHz rms; false echoes 77 dB down at 300 m | TBD | [`pll_sweep.py`](sim/pll_sweep.py) |
| Phase noise, 100 kHz from the carrier | | -103 dBc/Hz | TBD | the same |
| Fastest flight, two polarizations | 5 m/s | 9.3 m/s | TBD | [`system_budget.py`](sim/system_budget.py) |
| Data to the recorder | | 24 MB/s | TBD | the same |
| Power from the battery, 4S to 6S | | 14 W, 20 at most, without the recorder | TBD | [`digitizer_power.py`](sim/digitizer_power.py) |
| Size of the head | | 100 by 58 mm, six layers, 333 parts | | [docs/LAYOUT.md](docs/LAYOUT.md), [`circuit.py`](head/gen/circuit.py) |
| Mass in the air, all of it | 350 g | 360 g (estimate) | TBD | [PLAN.md](PLAN.md), section 8 |
| Cost of a first system | a few thousand dollars | $2,400 to $3,200 (estimate), of which five heads, two of them assembled, $1,050 | | [PLAN.md](PLAN.md), section 12 |

## A look inside

![A simulated scene focused with the track known, with the track wrong by 1 cm, and mended by autofocus](docs/images/torchbp_sim.png)

**What it should see.** Simulated samples of three corner reflectors and the letters SAR, 300 m away, focused with Henrik Forstén's
[torchbp](https://github.com/Ttl/torchbp). In the middle the drone was 1 cm rms from where it was believed to be, which is satellite
positioning at its best. On the right, autofocus has found most of that error from the echoes alone.
([`sim/torchbp_check.py`](sim/torchbp_check.py))

[![Schematic of the first receiver](docs/images/sheet_receiver.png)](docs/DroneSAR-C_schematic.pdf)

**One of the two receivers.** Filter, one low-noise amplifier, and a mixer whose oscillator is the sweep being sent, so that an echo comes
out as a tone. The notes on each sheet say why a part is there. [The whole schematic, 11 pages](docs/DroneSAR-C_schematic.pdf).

![The top copper of the RF head](docs/images/head_top.png)

**The top copper.** The signal goes round the board once: oscillator in the middle, transmitter to the left, the two receivers to the right as
one drawing used twice. The lines are 50 ohm, 0.32 mm wide, with ground beside and under them. [docs/LAYOUT.md](docs/LAYOUT.md) takes the
layout choice by choice.

| | |
|---|---|
| [![Frequency, tuning voltage and error of the loop over a sweep](docs/images/pll_sweep.png)](docs/images/pll_sweep.png) | [![One antenna patch with its two slots and feed lines](docs/images/antenna_element.png)](docs/images/antenna_element.png) |
| **The sweep.** A phase-locked loop drives the oscillator up the band and back in 30 µs, and has settled again long before the next sweep. Any curve left in the ramp would blur range. ([`sim/pll_sweep.py`](sim/pll_sweep.py)) | **One antenna patch, two polarizations**, solved in 3D with openEMS. Each slot in the ground feeds one polarization; in the T they form, almost nothing couples from one to the other: 44 dB or better. The panel of four is not designed yet. ([docs/ANTENNA.md](docs/ANTENNA.md)) |

## Where it stands

| | |
|---|---|
| **DroneSAR-C**, the RF head | schematic, board and order files made; next is the order, then [the bench, step by step](docs/BRINGUP.md) |
| **Its controller and driver** | in Verilog and Python, tested against models of the head's chips; never run on hardware ([gateware/](gateware/README.md)) |
| **DroneSAR-D**, the digitizer | circuit generated and checked; schematic and layout to do ([docs/DIGITIZER.md](docs/DIGITIZER.md)) |
| **Antennas** | one patch solved; panel to do ([docs/ANTENNA.md](docs/ANTENNA.md)) |
| **DroneSAR-X**, a head for 10 GHz | a plan and candidate parts ([docs/XBAND.md](docs/XBAND.md)) |
| **Flight** | first on a Tarot X6, once it works on the bench and on the ground |

## Find your way

| to | read |
|---|---|
| see the plan, the decisions and the risks | [PLAN.md](PLAN.md) |
| follow the numbers | [docs/SYSTEM.md](docs/SYSTEM.md) |
| know why each part was chosen, and what it costs | [docs/PARTS.md](docs/PARTS.md), [the bill of materials](head/docs/BOM.md) |
| open the board | [`head/hardware/`](head/hardware), in KiCad 10 |
| change the board | [`head/gen/`](head/gen): the circuit, the drawing and the layout are Python, and the KiCad files are written from them |
| build a head or a digitizer of your own that fits | [docs/HEAD_INTERFACE.md](docs/HEAD_INTERFACE.md) |
| see what reviewers found, and what was done | [design_reviews/](design_reviews/README.md), [docs/reviews/](docs/reviews/) |

`python3 head/build.py` makes the head from its Python and runs every check on it, in one to two minutes. The commands for everything else are in
[AGENTS.md](AGENTS.md); `python3 tools/render.py` makes the pictures above from the board as it is.

## It transmits

It is a radar, and no unlicensed rule in the United States covers one like it on an aircraft. It is designed for the US amateur 5 cm band, to be operated by a
licensed amateur, with one question about that still to be confirmed, or under an experimental licence.
[docs/reference/REGULATORY.md](docs/reference/REGULATORY.md) has the position and its sources. Work on the bench goes into cables and loads. If
you build one, the rules where you are, are yours to check.

## Where it comes from

Henrik Forstén built a polarimetric drone SAR and wrote it up, with its schematic and his processing library, at <https://hforsten.com/>. This
project follows his architecture and is a new design with its own files. It differs on purpose in several places: two receivers sampled
together, I/Q mixers, filters at the antenna jacks, a split into two boards, satellite timing on the radar's own clock, and an open toolchain.
Our notes on his work, and on what else exists, are in [docs/reference/](docs/reference/).

## Licence and credit

Hardware: CERN-OHL-P-2.0. Software: MIT. See [LICENSE](LICENSE).

Designed by Jason Gallicchio and Claude, in conversation: every prompt and every response is in [CLAUDE_CODE_CHAT.md](CLAUDE_CODE_CHAT.md). The lessons that
carry from board to board are in [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design). Questions and corrections are welcome as
[issues](https://github.com/gallicchio/DroneSAR/issues).
