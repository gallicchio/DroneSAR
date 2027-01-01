# DroneSAR-C: the parts and why each

Stock and price are JLCPCB's on 2026-12-24. [../head/docs/BOM.md](../head/docs/BOM.md) has every line: **$192 a board in parts**, of which
$46 is the two mixers, $30 the oscillator and $25 the four baseband amplifiers. Data sheets read: [DATASHEETS.md](DATASHEETS.md).

| job | part | why this one | passed over |
|---|---|---|---|
| Synthesizer | LMX2491 | Ramps by itself from its registers; a trigger pin and a flag pin | ADF4159: does the same, in stock, the second choice |
| Oscillator | HMC431LP4E | 5.5 to 6.1 GHz in one tuning band, quiet, used by Forstén | synthesizers with the oscillator inside: a sweep this wide crosses their bands |
| Loop op amp | OPA1611 | 1.1 nV/rtHz, 27 V/us, 9 V | |
| Clock | YXC 50 MHz, 3225 | In stock by the hundred thousand | its data sheet gives a jitter limit only (0.7 ps, 12 kHz to 20 MHz: -149 dBc/Hz if flat): measure it. A 100 MHz part on the same pads (C7425458) would leave one boundary in the sweep where 50 MHz leaves three, and 15 dB less modulator noise: a bench trial, and it changes the clock the digitizer is given |
| Buffer, low-noise amplifiers | QPL9503 | 0.9 dB, 21.6 dB, 5 V, needs little around it; one part for three places | Forstén's BGU7258: no data sheet to be had |
| Band-pass filters | TDK DEA165538BT-2263A1 | 5150 to 5925 MHz, 0.6 dB, 17 cents | Wi-Fi filters that end at 5850 |
| Step attenuator | PE43711 | 0.25 dB steps, wakes at full attenuation; on BenchRF | |
| Power amplifier | QPA9501 | 32 dB, 33 dBm, 5 V, its own detector, $7, 473 in stock | SE5004L (Forstén). **Both are linear Wi-Fi amplifiers of 1 W, and that class was taken over from him without asking what a steady 0.1 to 0.25 W needs**: this one idles at 0.35 A and turns 2.3 to 2.8 W into heat to send them (review of 2026-12-24). "More current" was no reason: his draws 0.30 A idle. A saturating 0.3 to 0.5 W stage would make about 0.5 W of heat; none is in stock at JLCPCB, so it is a second version's part. Meanwhile its supply can be set to 3.4 V |
| Harmonic filter | LFCN-6000 | 9 W; about 33 dB at the second harmonic and 22 dB at the third (its typical table: 30.8 dB at 12 GHz, 27.4 at 15, 21.3 at 18) | only 18 in stock |
| Transmit switch | PE42442 | 33 dBm at 6 GHz, four throws: H, V, dummy load, spare | |
| Dummy load | 200, 16.5, 100, 22 and 49.9 ohm, 0402 | a ladder: 21 dB of return loss at 5.8 GHz, solved on this board's copper; 0.25 W | two of 100 ohm in 0805: 3 dB; four of 200 ohm in 0402: 8 dB. A termination made for microwaves (Vishay FC0402): not looked for at JLCPCB, since the ladder is good enough |
| Chopper | SKY13351 | 0.1 us | SKY13330 and BGS12P2: over 1 us |
| Mixers | ADL5380 | I and Q to 6 GHz; on CostasLink, whose lessons apply | LTC5586: more to set up |
| Baluns | HHM1907B1 | 4.9 to 5.95 GHz, 1 to 1; on CostasLink | TCM1-63AX: larger |
| Baseband amplifiers | THS4541 | 2.2 nV/rtHz, differential, its feedback pins beside its inputs | |
| 5 V regulators | TPS7A4700 | 4 uV of noise, 1 A | a switching converter: its lines would be among the echoes |
| 9 V, 3.3 V, 3.0 V | TPS7A4901, LP5907 | quiet, small | |
| Antenna jacks | Amphenol 132322 | End launch, solved on BenchRF | through-hole SMAs: poor at 6 GHz |
| Bench jacks | BWMMCX-KE | Vertical, through-hole. Its sister BWMMCX-KEF, listed as "SMD", lies over the board's edge: **the drawing, not the listing, says which** | |

| Shields | Laird BMI-S-205-F and -203-F, covers -C | Two pieces: the cover comes off for a probe. The foot has notches that lines pass through | one-piece cans; the next size up, whose cavity rings near the band |

**Power amplifier's band.** The QPA9501 is specified from 4900 to 5900 MHz; the sweep ends at 5920. 20 MHz past its table it will have a little less gain: to measure.

## To buy and solder by hand

For two boards with one spare set: 6 BMI-S-205-F, 6 BMI-S-205-C, 3 BMI-S-203-F, 3 BMI-S-203-C (DigiKey listed thousands of each at $0.66 to $1.35 on 2026-12-24;
check on the day), and three 2x20 headers, 2.54 mm. The header stands on the back: a second side of assembly costs more than soldering it.

## To buy

For two assembled boards. **The parts that JLCPCB has few or none of were bought there by Jason on 2026-12-30:** the oscillator and the synthesizer from its shelf, the demodulator and the balun as a pre-order, which JLCPCB confirms or refunds within
48 hours. They lie in his own library there (Parts Manager, My parts lib), and **the order waits until all four show in it**; on the order's parts page they are taken from there, this board's share only. `python3 tools/consign.py` says how far each is; `~/pcbs/CONSIGNMENT.md` gathers them with those of the other boards. The jacks, the frames and the header are soldered by hand and go to the lab: `python3 tools/consign.py --lab` counts them, and
`~/pcbs/BUY_FOR_LAB.md` gathers them with those of the other boards.

| part | a board | buy | why not from JLCPCB | from |
|---|---|---|---|---|
| HMC431LP4ETR | 1 | **2 bought** | 2 in stock until 2026-12-28, 26 that evening; Global Sourcing did not offer it. **No spare:** JLCPCB's record asks for none (its loss number is 0) and pre-ordered or shelf pieces of one number go together, so its shelf (24 left that day) is the reserve | JLCPCB's shelf |
| LMX2491RTWR | 1 | **3 bought** | it was going from the shelf: 37, 35, 32 | JLCPCB's shelf |
| ADL5380ACPZ-R7 | 2 | **5 pre-ordered**, not confirmed yet | 1 free | JLCPCB; 3 more in the same purchase are CostasLink-FMC's. If it falls through: its shelf, 10 free on 2026-12-31 (two boards take 4, CostasLink-FMC 2); then DigiKey, $17.96 on 2026-12-24 |
| HHM1907B1 | 4 | **80 pre-ordered**; JLCPCB can get them in 19 working days. Its final price came on 2026-12-31 and is higher: it buys them once Jason has paid the difference, by 2027-01-18, and cancels otherwise | 1 free; 80 is the least it pre-orders | JLCPCB. If it falls through: the same part by Global Sourcing or sent in, 12 of them (DigiKey, $0.22 from 10); then HHM1908A2, [below](#if-the-balun-cannot-be-had) |
| Amphenol 132322 | 4 | 10 | soldered by hand (2026-12-24): they stand past two adjacent edges, where JLCPCB rails two opposite ones, and they had 1 | Digi-Key ACX1652-ND: $10.49, from 10 $8.92, from 50 $7.96 (2026-12-26, asked by BenchRF, which takes 76: buy together) |
| Laird BMI-S-205-F and its cover -C | 2 | 6 | soldered by hand after the first tests | DigiKey, about $1.90 the pair |
| Laird BMI-S-203-F and its cover -C | 1 | 3 | the same | DigiKey, about $2.07 the pair |
| KEMET EFG3(01)-80X80T0800, absorber sheet 80 x 80 x 0.1 mm with adhesive | two pieces of 36 x 23 mm | 1 | stuck inside the covers of the transmitter and the receivers (2026-12-29; [why](reviews/2026-12-28-field.md), section 3.5) | DigiKey, $6.60, 24 there by a web search of 2026-12-29 |
| 2 x 20 header, 2.54 mm (PZ254V-12-40P or any like it) | 1 | 3 | on the back: a second assembly side costs more than soldering it | any |

**For the digitizer two parts are bought ahead, by Jason on 2026-12-31.** The clock buffer CDCLVD1204RGTR (C485561), 2 from the shelf, because 48 were left; two boards take 2, and the shelf is the reserve. Its FPGA, LFE5U-45F-7BG256I (C1550826), of which JLCPCB has none: 5 as a pre-order: 2 for two boards, 2 for
ECP5-2ADC-2DAC, and one spare for both. JLCPCB confirms it or refuses it by about 2027-01-02, and then needs about 11 days by its page; if it is refused, the
LFE5U-25F-7BG256I (C1550762, 658 free) goes on the same pads: git tag `digitizer-25F`. How far it is stands in `AHEAD`, `digitizer/gen/dlib.py`, and `python3 tools/consign.py` prints it.

**Going from the shelf while the order waits** (free on 2026-12-26 in the morning, and at 00:30 on 2026-12-28): the filter LFCN-6000+ 14, then 6; the synthesizer LMX2491 37, then 35; the ESD diode
ESD103-B1-02EL 75, then 74; on the digitizer the clock buffer CDCLVD1204RGTR 660, then 49 (its twin on a small reel, CDCLVD1204RGTT, C701728, has 10). The three parts above take weeks to arrive, and
these may not last so long. Parts in stock can be bought into the account's own library at JLCPCB, where they stay ours and are used by the later order; they are not taken back. Three of each of the
first two and of the clock buffer, and five diodes, are about $47: **Jason's choice, and advised.** `python3 tools/consign.py` asks for every line of both boards (half a minute). *(What was bought in the end is in the table above: of these, the LMX2491.)*

**On 2026-12-30 at 09:50 the diode had 3 free, and JLCPCB places no fewer than 5: the head now has Littelfuse's SP3522-01ETG** (C1976555, 25,017 free, $0.07). Its body and terminals are the same by both makers' drawings, so no copper
moved. What it gives up: 0.15 pF where the other has 0.13, which costs 0.01 dB before the first amplifier (solved in 3D, `sim/field/groups.py` case rx_d), 7 V of working voltage where the other has 15 (nothing stands on the line: it
rests at 0 V, and 7 V is the peak of half a watt in 50 ohm), and its sheet gives no maximum for the capacitance. The filter LFCN-6000+ was back to 105 free the same morning; the LMX2491 stood at 35.

<a id="if-the-balun-cannot-be-had"></a>**If the balun HHM1907B1 cannot be had: TDK's HHM1908A2** (C531389, 57 free on 2026-12-31, $0.20) goes on the same lands. By TDK's two data sheets the body, the land pattern, the terminals' functions and the band, 4.9 to 5.95 GHz,
are the same, so no copper moves. What differs: its balanced side is 100 ohm, and the ADL5380's inputs want 50. The demodulator's input gives back 7.5 dB at 5.8 GHz in a 50 ohm system (its data sheet, typical); fed from 100 ohm the loss by
mismatch is 0.05 to 2.5 dB, by the phase, where it is 0.85 now: **between 0.8 dB better and 1.7 dB worse at each of the mixer's two ports, an estimate** (the data sheet has no such figure for the oscillator's port in its table; the same was taken).
The receiver has 19.6 dB of gain before it and would hardly notice; the oscillator's drive is the one to look at, since it is already 0.6 dB short at one corner of the tolerances ([review](reviews/2026-12-28-circuit.md)). **Simulate that before changing to it.**

**If a pre-order falls through: two other ways to get a part to JLCPCB** (its [help](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) [pages](https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb), read 2026-12-26; the terms side by side are in
ai-pcb-design's `guide/parts/sourcing-and-choosing.md`):

| | Global Sourcing: they buy the part from a distributor | Consigning: Jason buys it and sends it |
|---|---|---|
| where | Parts Manager, Order Parts, Global Sourcing Parts; search by the maker's number, choose the seller | Parts Manager, Consign Parts |
| his work | choose, pay | a form for each part, a purchase, a parcel to their Hong Kong warehouse |
| time | 1 to 3 business days of review, then 9 to 20 | 2 business days of review, then the shipping and Chinese customs |
| cost beside the part | in the price, seen only in the account; some kinds, filters among them, 3 to 30 % duty | at least $10 handling, freight; duty and 13 % tax as a deposit |
| cannot | be cancelled once paid | arrive before it is approved: the parcel may go back |

**Look at Global Sourcing first.** It saves the parcel, the customs form and the deposit. Not known until someone looks in the account: whether it lists the three, at what price, and whether it takes the ADL5380 with its export number. Take the same
numbers, spares included: when fewer than three pieces are missing on arrival they are refunded and not sent after. One part number must come whole from one side: not their shelf's two oscillators and one sourced.

If they are consigned, the form asks for this:

| | HMC431LP4ETR | ADL5380ACPZ-R7 | HHM1907B1 |
|---|---|---|---|
| maker | Analog Devices | Analog Devices | TDK |
| description | voltage-controlled oscillator IC, 5.5 to 6.1 GHz | I/Q demodulator IC, 0.4 to 6 GHz | balun, 4.9 to 5.95 GHz, ceramic, 0402 |
| application | hobby radar prototype | the same | the same |
| pieces, price each | 3, $29.99 | 5, $17.96 | 12, $0.22 |
| weight each | 0.15 g | 0.288 g | 0.07 g |
| HS code, Chinese | 8517799000 | 8517799000 | 8504319000 |
| export number | EAR99 | 5A991.b.1 | EAR99 |
| country of origin; for a chip also where its wafer was made | not found: on the distributor's page or the bag | the same | China, by one listing of 2024 |

Weights, codes and export numbers are LCSC's (2026-12-26), prices Digi-Key's of 2026-12-24. The price has to be what the invoice says.

**Is a chip going out of production?** Asked on 2026-12-26 of Octopart's record of each maker's own status, for 33 parts: the head's and the digitizer's chips, the balun, the filters and the jack. 32 are in production. It has no status for the TDK filter
DEA165538BT-2263A1-H, of which JLCPCB has 2,638. Analog Devices' notices of 2022 and 2025 that a search gave for the oscillator (PDN 22_0023, 25_0079, 25_0093) do not name it.

62 of the 79 lines are not in JLCPCB's basic set, and each such line costs a feeder fee (about $3, from memory). That is as much as a board's
parts, so before the order it is worth a pass to merge odd resistor values.

## For a second version

Marked by Jason on 2026-12-24: **the amplifier stays as it is for the first boards, unless a better one is in stock right before the
build**, and a change of amplifier is the first item of a possible rev B. The second (2026-12-24, after the outside review): a buffer
that tolerates a driven input without supply, between the header and the five lines that must not be high while the head has no power
(SCK, MOSI, PLL_LE, RAMP_TRIG, PA_EN); the first boards keep that as a rule of the interface. **Looked at again before the order (Prompt 41, 2026-12-29) and left there**: the only free place for it is west of the header, four
of the five lines stand 6 to 10 mm east of it, and that corner has passed every check as it is ([HEAD_INTERFACE.md](HEAD_INTERFACE.md)). From the review by eye (2026-12-24, evening): a shrouded header.
**Taken off this list and done while nothing is ordered:** three ground vias under FL2 (2026-12-28, solved in 3D); and on 2026-12-29 10 k to ground at each transmit jack, a capacitor in series with the CLK jack,
and no signal via within 0.5 mm of a shield frame's land ([`reviews/2026-12-29-comments.md`](reviews/2026-12-29-comments.md)); the same evening resistors of a fifth of a watt in the dummy load and on the spare throw,
and on the top "V12: 26 V MAX", the header's corner numbers, and the two warnings (loads on both transmit jacks, moving air).
From the shared guide's gates (2026-12-25, held against the digitizer first): three fiducials on the head's own face. It relies on those of JLCPCB's rails, which is the house's normal way.

| what | why | what would be wanted | what it costs |
|---|---|---|---|
| The power amplifier | The QPA9501 is a linear 1 W Wi-Fi amplifier: 0.35 A with nothing sent, 2.3 W of heat at 100 mW and 2.8 W at 250 mW. In the stack, with air on one face, its junction is over its limit ([LAYOUT.md](LAYOUT.md)) | A stage that saturates at 24 to 27 dBm in 5.65 to 5.925 GHz and takes under 1 W from its supply at 250 mW out: about 0.5 W of heat where there is 2.8 | The transmitter's corner laid again: the amplifier's land, its match and bias, the pad and attenuator's levels ahead of it, the harmonic filter after it (a saturated stage makes more harmonics: the low-pass has 33 dB at the second and 22 dB at the third) |

Candidates named by the review, **none of whose data sheets has been read**: HMC406MS8G, HMC407MS8G, SE5003L1, SKY85402. None was in
JLCPCB's stock on 2026-12-24. `head/mfg/make_release.py` asks for them every time it makes the release and prints what it finds under
WATCH, so "right before the build" needs nobody's memory. If one shows stock, the order of work is: read its data sheet (output and
current against input power, supply, land), put it through `sim/level_plan.py` and `sim/thermal.py`, and only then decide.

Until then the first boards have two helps: the amplifier's supply can be moved from 5.0 to 3.4 V (R4101 to R4102; BRINGUP.md step 8b),
and the board's bare back takes a plate.

