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
