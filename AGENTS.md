# AGENTS.md: notes for coding agents working on DroneSAR

DroneSAR is a synthetic aperture radar for a small drone, built to be taught from: a C-band
(5650 to 5925 MHz) FMCW radar as two boards, an RF head (DroneSAR-C) and a digitizer
(DroneSAR-D), with a Raspberry Pi as recorder. It follows Henrik Forstén's drone SAR in
outline and is a new, open design.

**Planning is done; nothing is designed (2026-12-23).** No part is chosen, no data sheet has
been read, no price or stock checked. Jason has answered two rounds of questions; what he
decided is in section 2 of the plan and what is still open in section 14. Start with [`PLAN.md`](PLAN.md): what is decided, the
numbers, the stages, and section 15, the first tasks. The first session was planning by
Claude Fable; the design sessions that follow are expected to be Claude Opus, with Jason
going through each step himself.

## Read first

| file | what it is |
|---|---|
| [`PLAN.md`](PLAN.md) | The plan: decisions, architecture, numbers, stages, risks, open questions |
| [`docs/reference/FORSTEN_SCHEMATIC.md`](docs/reference/FORSTEN_SCHEMATIC.md) | His radar's schematic, transcribed from the PDF: every part, value and note. A summary, then all 20 sheets |
| [`docs/reference/FORSTEN_BLOG.md`](docs/reference/FORSTEN_BLOG.md) | His 14 radar posts, digested: what he built, measured and got wrong |
| [`docs/reference/PRIOR_ART.md`](docs/reference/PRIOR_ART.md) | Other drone SARs, software, data and courses, each marked with how far it was checked |
| [`docs/reference/REGULATORY.md`](docs/reference/REGULATORY.md) | What may be transmitted, under which rule, and the point still to confirm |
| [`docs/TO_FETCH.md`](docs/TO_FETCH.md) | What only a person can fetch or settle |
| [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md) | Every prompt and response |

## Commands

    python3 sim/system_budget.py     the plan's numbers, as Markdown tables (standard library only)

There is no build yet. When there is, it is one command (`python3 build.py`) that makes
everything in order with each step's check, as in `~/pcbs/BenchRF`.

## Ground rules

- **The lessons shared by Jason's boards** are in
  [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) (`../ai-pcb-design` when it
  is cloned beside this repository). Start at its `AGENTS.md`, read what its table lists for
  the stage you are at, and add new lessons there as its `MAINTAINING.md` says, in the
  session that teaches them.
- **Log every prompt** verbatim in [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md), followed by
  your response with the real time range of the work. The response in chat and the one in
  the log should be as nearly the same as is reasonable.
- **This is a teaching project and Jason is going through it himself.** Explain each
  choice as it is made, with its trade-off, in the chat and in `docs/`. A block that works
  but that he could not explain to a student is not finished.
- **Every number has its source** or is marked as an estimate. Computed is not measured:
  say which. The plan's numbers come from `sim/system_budget.py`; change the script, not
  the table.
- **Read the data sheet of every part before designing its block.** The part numbers in
  the plan are candidates read off Forstén's schematic or remembered: none is read. Data
  sheets go in `datasheets/`, which git ignores; list each in `docs/DATASHEETS.md` with
  what was read in it.
- **Survey stock and price with a script before the schematic names a part**
  (`~/pcbs/DroneChirp-TXR/tools/jlc_api.py` and `find_part.py` are the tools to copy).
- **Simulate before drawing**: the system (raw data into an image), the sweeping PLL, the
  level and noise cascade, and each RF structure in the real stack-up.
- **One cut and no more.** Two boards, stacked on one board-to-board connector with no
  cable between them, joined by a written interface (`docs/HEAD_INTERFACE.md`, to be
  written before either is drawn). Jason's words: "The more it's broken up, the more likely
  things are to cause problems on the drone". Section 3 of the plan has the reasons for the
  one cut; do not add a board, a cable or a connector without one as good.
- **Nothing else on the airframe transmits in 5650 to 5925 MHz during a radar flight**: no
  5.8 GHz video, no 5 GHz Wi-Fi.
- **Nothing the aircraft needs to fly passes through the payload.** One power lead and a
  listen-only serial line.
- **Nothing radiates until section 9 of the plan is settled.** Bench work goes into cables,
  attenuators and loads. Never put a call sign, a site or a person's details in the source:
  they are settings.
- **Forstén's hardware is not open.** Learn from the schematic; do not copy his drawing or
  layout. torchbp and `fmcw3` are licensed for reuse (MIT, Apache-2.0); `ckflight/FMCW3` is
  GPL: read, do not copy.
- **What an agent reports is filed the same hour**, with its sources and how far each was
  checked, as `docs/reference/PRIOR_ART.md` is.

## Other repositories

- **Every other board in `~/pcbs` is read-only.** Copy from them; never edit them. The ones
  this design draws on:
  - `ECP5-2ADC-2DAC`: the ECP5, dual ADC, gigabit Ethernet and clock blocks, working on
    rev A; also the first bench back end for the RF head.
  - `CostasLink-FMC`: the ADL5380 I/Q demodulator at 5 GHz, its part definition and layout.
  - `BenchRF`: 6 GHz switches, step attenuator, detector, the field-solved line and end
    launch, the build and check scripts' pattern, and the newest version of every tool.
  - `DroneChirp-TXR`: ZED-F9P with its time pulse into an FPGA; the JLCPCB survey tools.
  - A newer private board of Jason's (December 2026) that joins LVDS converters to an ECP5
    and is generated from ECP5-2ADC-2DAC's generator as a base. Its lessons may be used;
    its name, its purpose and whose project it is may not be written in this repository or
    in ai-pcb-design. Cite it as "a private RF-and-FPGA board, 2026-12". Ask Jason where it
    is if your own notes do not say.
- **`~/pcbs/ai-pcb-design` is public.** Its `MAINTAINING.md` has the privacy rules.

## Git

- This is its own repository and will be public; it has no remote yet. Commit often. Push
  only when Jason asks or at a milestone once a remote exists.
- **A push publishes.** Before each one check for vendors' files (`datasheets/` and
  `reference/` are ignored: keep them so), and for anything that names a place on one
  machine: `git grep -I -n -E '/home/|/Users/|/tmp/|/mnt/'`. Paths outside this repository
  are written from the home directory (`~/pcbs/BenchRF/...`).
- Licences: CERN-OHL-P-2.0 for the hardware, MIT for the software (`LICENSE`).
