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
| Murata LQW15AN18NJ00D (the 18 nH choke on each QPL9503): its data sheet, for its self-resonance | Qorvo's circuit names Coilcraft 0402CS-18NXJL. Both are wire-wound. Listings give 4.5 GHz for the Murata and Coilcraft's page 3.1 GHz typical: above either the choke is a small capacitance across the line, 0.03 pF against 0.10 pF by those figures (an estimate; nothing read from a maker's sheet) |
| The bias curves of the two capacitors at the 9 V regulator's input (4.7 uF and 2.2 uF, 50 V) | The regulator asks 2.2 uF; some 2.5 uF are left at a full 6S pack by typical curves, which is an estimate |
| YXC YSO110TR: how far over 3.3 V its supply may be, and its absolute maximum | Its sheet says "1.8 V ~ 3.3 V" and no more. Its regulator is 3.3 V within 2 %, so up to 3.37 V: 66 mV over a literal reading. Nearly every oscillator of this kind allows 10 %, but that is not this maker's word (an outside review, 2026-12-24) |
| ~~Qorvo QPA9501: supply current against output power~~ | Found on 2026-12-24 in the data sheet we had: the efficiency curve on page 5 gives it (0.35 A idle, 0.50 A at 100 mW, 0.66 A at 250 mW at our jack). **Still wanted from Qorvo: any curve at 3.3 V**, which the data sheet allows and does not show |

## For the X-band head ([XBAND.md](XBAND.md))

| what | why |
|---|---|
| ~~Qorvo QPA0813's data sheet~~ | **Fetched by Jason and read, 2026-12-24** (Rev. C, July 2026; kept as `datasheets/qpa0813.pdf` beside his two files). It asks a -5 V rail, an order of supplies and an inverted enable, and its saturated figures are for pulses: [XBAND.md](XBAND.md), "The transmitter" |
| ~~An HMC1113LP5E evaluation board~~ | **Not to be bought: Jason, 2026-12-24, "I'll risk it."** The first X-band board measures its own receivers' noise, and its pads and rails take the HMC908A as well ([XBAND.md](XBAND.md), "The risk taken") |
| ~~Is the 8720ES network analyzer at hand?~~ | **Yes, and it works; Jason has it until May 2027** (2026-12-24). `~/lab-instrument-control/hp/hp.md` has its calibration with the 3.5 mm kit and the scripts that drive it. So the X-band panel and a coupon of the head's stack-up are made first |
| ~~May the FieldFox N9918B be used?~~ | **Jason, 2026-12-24: it is shared, and can be used for bring-up.** To look at on the instrument: whether it has its spectrum mode (the inventory says "by option") |
| Where is the 8719ES (to 13.5 GHz), and whose? | It would do the network analyzer's work at 10 GHz after May |
| What the QPA0813's bias network draws from -5 V, and whether its saturated figures hold with the carrier always on | Neither is in its data sheet (the limit on VSS is 20 mA; every saturated figure is pulsed at 10 %). Qorvo's applications people would know; otherwise the first board answers both |
| A 3.5 mm or SMA cable pair good to 18 GHz, and two SMA end launches of the kind the board will carry, for the coupon | A 10 GHz measurement is as good as its cables; the bench's are known to 6 GHz |
| **A question for ARRL or the FCC, with the two C-band ones**: is a 1 ms sweep with the amplifier off for 0.1 ms between sweeps a pulse emission at 3 cm? And is a carrier that never goes off, switched between an H and a V antenna every millisecond, one? | Pulse is not listed for 10.0 to 10.5 GHz (97.305(c)), and US128 forbids it. The plan avoids the first by sweeping up and down with the carrier on; the second it cannot avoid if both polarizations are sent in one pass ([reference/XBAND_RULES.md](reference/XBAND_RULES.md), section A) |
| The FCC's licence search for Part 90 radiolocation at 10.0 to 10.5 GHz within some 10 km of each flying site | Licensed FMCW perimeter radars at substations and plants: one within 3 km raises our noise 14 dB when the beams meet, and our sweep cuts its range. They are site licences, so a search by place finds them. (The survey did not send a place to any outside service.) |
| JLCPCB's price for two-layer RO4350B, 0.51 mm, five pieces of 90 x 90 mm and five of 62 x 62: put the two feed zips of `antenna/mfg/release/` into the form as their notes say, and read the cart | The antennas' feed boards (**RO4350B confirmed by Jason, 2026-12-24**; the files made on 2026-12-29). The notice of 2023 said from $99.50; prices changed in June 2026 and the form needs a login |

## To measure, for the pod

| what | why |
|---|---|
| ~~The Tarot X6's rails: diameter and distance~~ | **12 mm tubes, 165 mm between centres** (Jason's ruler and photographs, 2026-12-25). The pod hangs from their ends on four arms, below the battery plate ([MECHANICS.md](MECHANICS.md), "The Tarot X6") |
| The same X6 (the one that will carry the radar, without the other payload's arms), six lengths: (1) a rail's whole length, and how much is free beyond the last hanger at each end; (2) from a rail's middle down to the lowest thing under the battery plate, strap included, with a battery in it; (3) between the legs, inside to inside, at the rails' height and 150 mm lower; (4) a leg's thickness, and how far the legs stand from the rails' middle, to the front or the back; (5) from a rail down to the table; (6) a rubber ring's outer diameter and width | The arms and the plate are drawn on estimates (`mech/settings.json`, `x6`). **(2) and (3) before anything is printed**: (2) is the arms' length, where the slots cannot help; (3) says whether the pod goes between the legs. The rest: whether the arms fit on the rails' ends, and the room above the ground |
| The Raspberry Pi's heat sink with its fan: height above the board, and what it weighs | It hangs under the stack beside the USB jacks, which are 15.8 mm high: higher than that, and it is the pod's lowest point |
| The SparkFun ZED-F9P module you would fly: its holes, and which way its SMA looks | It is drawn from the shop's outline, 43.5 by 43.2 mm; the holes are a guess |
| A straight and a right-angle SMA plug for 0.141 in cable: length from the nut's face to where the cable comes out | The leads' lengths rest on estimates: 12 mm for the straight plug; 8.6 mm up and 8 mm out for the right-angle one |

## To buy

The table is in [PARTS.md](PARTS.md): the jacks, frames and header that are soldered by hand are still to be bought. The four parts that JLCPCB has few of were
bought there on 2026-12-30; two of them are pre-orders that it has still to confirm.

## Before the order is paid

The list is in [reviews/2026-12-24-before-the-order.md](reviews/2026-12-24-before-the-order.md), "What is Jason's to do".
