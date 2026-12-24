# Outside design reviews of DroneSAR-C

Reviews by models that are not the author's, each run by the brief and held to its own directory. **To review the board, start with
[`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) and read nothing else here until your report is written.**

The three reviews by agents of the author's own maker (the schematic, the layout, and one from first principles) are in
[`../docs/reviews/`](../docs/reviews/), with what was done about each finding.

| Path | What |
|---|---|
| [`DESIGN_REVIEW_PROMPT.md`](DESIGN_REVIEW_PROMPT.md) | the brief: give it whole to each reviewer |
| `<YYYY-MM-DD>_<Model-Version>/` | one reviewer's directory: `RUN.md`, `REPORT.md`, `work/`, `patches/`. Its `project/` (a clone) and `work/big/` stay out of git |
| [`start_reviewer.sh`](start_reviewer.sh) | starts one reviewer with GitHub's Copilot CLI, held to its own directory (BenchRF's script) |
| [`watch_spend.py`](watch_spend.py) | stops a run paid through OpenRouter at a sum (Hertz to Heart's script) |

## Starting a reviewer

    design_reviews/start_reviewer.sh moonshotai/kimi-k3.1-pro:floor Kimi-K3.1-Pro max
    python3 -I design_reviews/watch_spend.py design_reviews/_runs/<date>_Kimi-K3.1-Pro.pid 10 design_reviews/_runs/<date>_Kimi-K3.1-Pro.spend.log &

- **One run at a time on one OpenRouter deposit**, counting other boards' runs: the watcher reads what the key has spent, and cannot tell two runs apart.
  Look for a running `copilot` first, and read the balance.
- How the launcher, the sandbox and the key are set up, and what earlier runs cost: `guide/reviews/design-reviews.md` in
  [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design).
- **When it stops:** does `REPORT.md` exist, with a verdict? Before committing its directory take out data sheet text and page images, files over 300 kB, and full paths.

## Afterwards

Weigh each finding by its evidence, not by who raised it. Fix it in `head/gen/` and build again, or answer it with a reason, in a table below.
**No board or circuit file changes while a round runs.**

## Rounds

| Date | Reviewer | What was reviewed | Verdict |
|---|---|---|---|
| 2026-12-24 | [Kimi K3.1 Pro](2026-12-24_Kimi-K3.1-Pro/REPORT.md), effort max, 45 min | commit `61fc7ae`: the head's circuit, layout, release and documents | **"Do not order as it is"**: three major findings and one minor, below. Stopped at its spending cap after 40 minutes and written up on a resume; it says under each question what it did not reach (the X-band question, a second impedance solve, every Gerber line, the mating header) |

### What Kimi K3.1 Pro found (2026-12-24), and what was done

Each was checked against the data sheet it cites before anything was changed.

| | finding | is it so? | done |
|---|---|---|---|
| F-01 major | A controller at 3.3 V can drive four of the synthesizer's inputs while the head has no power: 0.3 V over its supply is the limit, and the circuit's check cannot see it, because it models the controller as powered from the head | **Yes.** LMX2491 page 4; 9 mA a line through the 330 ohm. The same morning's gateware had met it from the other side (its models' rule V13) | A rule of the interface, kept by logic and tested: no line high without the head's power (`docs/HEAD_INTERFACE.md`; `gateware/rtl/clk_watch.v`). The check now knows the controller as another board on its own supply and has a state for it (`head/gen/model.py`, `lib.py`, `circuit.py`): it lists the reviewer's four lines **and a fifth it had not named, PA_EN into the amplifier**, at every build. **A buffer on the head that would make the rule unnecessary: not now, by Jason's choice the same day (Prompt 12); it is on the rev B list** |
| F-03 major | The 26 V suppressor is rated to clamp at 42.1 V, over the 36 V the regulator behind it may see; "holds it under 36 V" came from a listing | **Yes as to the words, no as to the danger.** Its data sheet, now on file: 42.1 V is at 9.5 A, and the 100 ohm before it lets 0.18 A flow when a lead rings to twice a full pack: 32.1 V, 34.0 V hot. 35 V is reached by a pulse of 145 V | The sum, with its source and its one estimate, in `docs/HEAD_INTERFACE.md` and beside the part in `head/gen/circuit.py`; the digitizer is asked to keep the pin under 60 V. No part changed |
| F-04 major | The start frequencies that hide the boundary spurs depend on whether the synthesizer makes a step in the tick that counts it or a cycle later, which its data sheet does not say; under the other reading "no exact quiet start exists" | **The first half, yes; the second, no.** The reviewer's other sum takes N squared over 2 where N(N-1)/2 belongs. Counted cycle by cycle the two readings differ by the sweep's whole height (44,450,000, 0.65 of a turn), and both have exact quiet starts at 1100 us | Both pairs of starts are in the documents as conditional; `firmware/dronesar_head/lmx2491.py` counts either way and has `start_for()`, which turns the bench's measurement of the spurs' line into the start whatever the part does (tested both ways) |
| F-02 minor | The oscillator's data sheet gives "1.8 V ~ 3.3 V" and no tolerance or maximum; the model's 10 % and 4.0 V are invented, and its rail can be 3.37 V | **Yes.** Page 1 looked at again | The model's entry says ASSUMED; a row in `docs/TO_FETCH.md` to ask the maker; `docs/DATASHEETS.md` |

Said in its answers and not raised as findings, each worth a line: the demodulator is 0.6 dB under its compression with 40 dB between a
transmit and a receive jack, so 50 dB for a clean test (the bring-up's step 9 has 50); the harmonics at 11.6 and 17.4 GHz are a typical
filter's estimate until measured, and the analyzer for that is the 8720ES or the FieldFox; the amplifier's junction is 186 C at its
greatest current or with air on one face only, so the back plate and the air are part of the order; 1091 holes may carry a drilling charge
the estimate lacks; the 1.73 mm slot for the SMA jacks wants the board house's word; the header's mate is not chosen.

What the run cost: the key paid $14.79 from its start to its end, **for this review and another board's together**: that one began two
minutes after ours on the same deposit, so the two cannot be told apart. The cap was $10 for one run; it was reset once to keep that
meaning, and the write-up on resume cost $0.87.
