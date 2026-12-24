# DroneSAR

A synthetic aperture radar that a small drone can carry, designed in the open as something
to teach from.

**Status (2026-12-24): the RF head has a checked circuit, a schematic and a routed six-layer board that passes
its checks. Nothing is ordered, built or measured; the digitizer has a checked circuit and no layout.** The plan is [PLAN.md](PLAN.md); the head's
numbers and choices are in [docs/SYSTEM.md](docs/SYSTEM.md), its layout is explained in [docs/LAYOUT.md](docs/LAYOUT.md), its KiCad files are
in `head/hardware/`.

![the RF head, rendered: nothing is built yet](docs/images/head_3d.png)

## What it will be

- A **C-band FMCW radar**, 5650 to 5925 MHz, 1 W or less: about 0.6 m of range resolution
  and, by the arithmetic in `sim/system_budget.py`, enough sensitivity for a kilometre.
- **One transmitter switched between two polarizations and two receivers, each I/Q**: all
  four polarization combinations in two sweeps, or two receivers for interferometry.
- **Two small boards**: an RF head that holds everything belonging to the band, and a
  digitizer (ECP5 FPGA, four ADC channels, gigabit Ethernet, GNSS and IMU on one clock)
  that does not. A second band is a second head.
- A **Raspberry Pi** records, and images are formed afterwards by backprojection and
  autofocus with [torchbp](https://github.com/Ttl/torchbp).
- First flights on a Tarot X6 hexacopter; small and light enough for something smaller.

## Where it comes from

Henrik Forstén built a polarimetric drone SAR and wrote it up, with its schematic and his
processing library, at <https://hforsten.com/>. This project follows his architecture, is
a new design with its own files, and changes several things on purpose: two receivers
sampled together, I/Q mixers, filters at the antenna jacks, a split into two boards, its
own GNSS on the radar's clock, and an open toolchain. Our notes on his work, and on what
else exists, are in [docs/reference/](docs/reference/).

## It transmits

It is a radar, and nothing in the unlicensed rules covers one like it on an aircraft. It is
designed for the US amateur 5 cm band, to be operated by a licensed amateur, with one
question about that still to be confirmed, or under an experimental licence.
[docs/reference/REGULATORY.md](docs/reference/REGULATORY.md) has the position and its
sources. If you build one, the rules where you are, are yours to check.

## Licence

Hardware: CERN-OHL-P-2.0. Software: MIT. See [LICENSE](LICENSE).

## How it is being made

With Claude Code, in conversation, and every prompt and response is in
[CLAUDE_CODE_CHAT.md](CLAUDE_CODE_CHAT.md). The lessons that carry from board to board are
kept in [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design).
