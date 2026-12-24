# Things only a person can fetch or settle

Each with why it matters and what waits on it. Papers and other people's files go in
`reference/`, which git ignores; write what was learned from them in `docs/reference/`.

## Before the first radiated test

| what | why | waits on it |
|---|---|---|
| ARRL Regulatory Information's answer (or the FCC's) to the two questions in [reference/REGULATORY.md](reference/REGULATORY.md), section 2 | Whether a radar sweep is an authorized amateur transmission for more than brief experiments | Any transmission into an antenna |
| The whole of 47 CFR 97.305(b) | We have only the fragment "brief periods for experimental purposes" | The same |
| Whether the College would file a Part 5 experimental application, and who signs | The route that covers a class with unlicensed students | Class use |
| A flying site, and what else uses 5.6 to 5.9 GHz near it | Amateurs are secondary in the band | Flight |

## Would help the design

| what | where | why |
|---|---|---|
| BYU microASAR CASIE sample data | <https://www.scp.byu.edu/mers/microASAR/CASIE_sample/default.htm> (timed out for the agent) | C-band FMCW raw data with a trajectory: the closest thing to ours to test processing on |
| Svedin and others, 2021 (FOI) | <https://doi.org/10.1017/S1759078721000416>, open access | The one independent build of a Forstén radar on a drone. An agent read it; a person should, too |
| IEEE papers Forstén cites: generalized phase gradient autofocus (document 8642429), Ding and others (9380507), phase gradient autofocus (303752), Ainsworth's polarimetric calibration (1610834) | IEEE Xplore, through the library | The autofocus and calibration methods torchbp implements |
| The IET paper Forstén's slot-fed stacked-patch antenna follows | cited in his polarimetric SAR post | The starting point for our own antenna |
| The UCT miloSAR theses (Jordan 2021, Gwasira 2024) | <https://open.uct.ac.za/items/f8aa787c-bfdb-4cc0-8806-b3f4a68fa234> (was down) | The report of fractional-N "spur-chirps" in SAR images: the main caution about our chirp source |

## Data sheets

None fetched yet. The parts survey (PLAN.md, stage 1) will list which could not be
downloaded by a script; those come here.
