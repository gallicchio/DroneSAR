# Things only a person can fetch or settle

Each with why it matters and what waits on it. Papers and other people's files go in
`reference/`, which git ignores; write what was learned from them in `docs/reference/`.

## Before the first radiated test

| what | why | waits on it |
|---|---|---|
| ARRL Regulatory Information's answer (or the FCC's) to the two questions in [reference/REGULATORY.md](reference/REGULATORY.md), section 2 | Whether a radar sweep is an authorized amateur transmission for more than brief experiments | Any transmission into an antenna |
| ~~The whole of 47 CFR 97.305(b)~~ | Read on 2026-12-24 from the eCFR; quoted at the end of [reference/REGULATORY.md](reference/REGULATORY.md) | |
| ~~Is the radar Jason's hobby, or work for the College?~~ **His own hobby** (Jason, 2026-12-24) | 97.113(a)(3) bars an amateur station whose operator is paid for it: it does not apply | Settled |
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

[DATASHEETS.md](DATASHEETS.md) lists what was read. Not to be had by script:

| what | why |
|---|---|
| YXC YSO110TR 50 MHz: its phase noise at 100 Hz to 1 MHz offset | Not in its data sheet. It counts as much as the synthesizer's own noise. Ask the maker, or measure the first one |
| ~~Qorvo QPA9501: supply current against output power~~ | Found on 2026-12-24 in the data sheet we had: the efficiency curve on page 5 gives it (0.35 A idle, 0.50 A at 100 mW, 0.66 A at 250 mW at our jack). **Still wanted from Qorvo: any curve at 3.3 V**, which the data sheet allows and does not show |

## For the X-band head ([XBAND.md](XBAND.md))

| what | why |
|---|---|
| **Qorvo QPA0813's data sheet**, saved as `datasheets/qpa0813.pdf` | The only amplifier found of the class the X-band head wants (saturating, 28.5 dBm at 50 %, 5 V). Qorvo's site answered the survey's tools with "too many requests" and the distributors refused; a browser will get it from <https://www.qorvo.com/products/p/QPA0813>. It is marked preliminary. To read in it: gate bias (negative?), the enable pin's speed, current against output power at 22 to 26 dBm, thermal resistance, the land |
| An HMC1113LP5E evaluation board (EVAL-HMC1113LP5E), or two chips | Its noise at 100 kHz to 5 MHz is in no data sheet, and the receiver rests on it. Looking at its outputs with the oscilloscope or the X310 at baseband, input terminated, answers it; the oscillator signal it needs is 10 GHz at +2 to +6 dBm |
| Is the 8720ES network analyzer (to 20 GHz, in `~/lab-instrument-control`) at hand, with its cables and a calibration kit? | It would measure the X-band antennas, filters and lines. The bench's own analyzer stops at 6 GHz |
| Something that shows a spectrum at 10 to 21 GHz, and a power reading at 10 GHz | The spectrum analyzer stops at 7 GHz. A borrowed analyzer, a power sensor to 18 GHz, or a harmonic mixer for the one there is |
| **A question for ARRL or the FCC, with the two C-band ones**: is a 1 ms sweep with the amplifier off for 0.1 ms between sweeps a pulse emission at 3 cm? And is a carrier that never goes off, switched between an H and a V antenna every millisecond, one? | Pulse is not listed for 10.0 to 10.5 GHz (97.305(c)), and US128 forbids it. The plan avoids the first by sweeping up and down with the carrier on; the second it cannot avoid if both polarizations are sent in one pass ([reference/XBAND_RULES.md](reference/XBAND_RULES.md), section A) |
| The FCC's licence search for Part 90 radiolocation at 10.0 to 10.5 GHz within some 10 km of each flying site | Licensed FMCW perimeter radars at substations and plants: one within 3 km raises our noise 14 dB when the beams meet, and our sweep cuts its range. They are site licences, so a search by place finds them. (The survey did not send a place to any outside service.) |
| JLCPCB's price for two-layer RO4350B, 0.51 mm, 100 x 100 mm and 100 x 60 mm, five pieces, from the order form | The antennas' feed boards. The notice of 2023 said from $99.50; prices changed in June 2026 and the form needs a login |

## To buy and send to JLCPCB

The table is in [PARTS.md](PARTS.md). Prices for the ADL5380, the HHM1907B1 and the SMA jack are still to be had from a distributor.
