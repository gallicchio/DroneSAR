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
| Chopper | SKY13351 | 0.1 us | SKY13330 and BGS12P2: over 1 us |
| Mixers | ADL5380 | I and Q to 6 GHz; on CostasLink, whose lessons apply | LTC5586: more to set up |
| Baluns | HHM1907B1 | 4.9 to 5.95 GHz, 1 to 1; on CostasLink | TCM1-63AX: larger |
| Baseband amplifiers | THS4541 | 2.2 nV/rtHz, differential, its feedback pins beside its inputs | |
| 5 V regulators | TPS7A4700 | 4 uV of noise, 1 A | a switching converter: its lines would be among the echoes |
| 9 V, 3.3 V, 3.0 V | TPS7A4901, LP5907 | quiet, small | |
| Antenna jacks | Amphenol 132322 | End launch, solved on BenchRF | through-hole SMAs: poor at 6 GHz |
| Bench jacks | BWMMCX-KE | Vertical, through-hole. Its sister BWMMCX-KEF, listed as "SMD", lies over the board's edge: **the drawing, not the listing, says which** | |

| Shields | Laird BMI-S-205-F and -203-F, covers -C | Two pieces: the cover comes off for a probe. The foot has notches that lines pass through | one-piece cans; the next size up, whose cavity rings near the band |

**Power amplifier's band.** The QPA9501 is specified from 4900 to 5900 MHz; the sweep ends at 5925. 25 MHz past its table it will have a little less gain: to measure.

## To buy and solder by hand

For two boards with one spare set: 6 BMI-S-205-F, 6 BMI-S-205-C, 3 BMI-S-203-F, 3 BMI-S-203-C (DigiKey listed thousands of each at $0.66 to $1.35 on 2026-12-24;
check on the day), and three 2x20 headers, 2.54 mm. The header stands on the back: a second side of assembly costs more than soldering it.

## To buy

For two assembled boards, with one spare of each expensive part and a few of each small one. The first three are sent to JLCPCB (consigned), and
the order waits until they show in the account there. **Apply before buying** (JLCPCB's terms say a part with an export number may be sent back or
thrown away, and its representative asked for an application first: ai-pcb-design's sourcing page, 2026-12-24). Name the number: sellers list the ADL5380 as
ECCN 5A991 (.b at Newark, .b.1 at LCSC, .g at Farnell) and the other two as EAR99; web searches of 2026-12-24, not the makers' word. `python3 tools/consign.py` says
whether each is still needed; `~/pcbs/CONSIGNMENT.md` gathers them with those of the other boards. The jacks, the frames and the header are soldered by hand and go to the lab: `python3 tools/consign.py --lab` counts them, and
`~/pcbs/BUY_FOR_LAB.md` gathers them with those of the other boards.

| part | a board | buy | why not from JLCPCB | from |
|---|---|---|---|---|
| HMC431LP4ETR | 1 | 3 | 2 in stock | DigiKey, $29.99; Newark had 37 |
| ADL5380ACPZ-R7 | 2 | 5 | 4 in stock, 3 free | DigiKey, $17.96 |
| HHM1907B1 | 4 | 12 | 7 in stock, 6 free | DigiKey, $0.22 from 10 |
| Amphenol 132322 | 4 | 10 | soldered by hand (2026-12-24): they stand past two adjacent edges, where JLCPCB rails two opposite ones, and they had 1 | Digi-Key ACX1652-ND: $10.49, from 10 $8.92, from 50 $7.96 (2026-12-26, asked by BenchRF, which takes 76: buy together) |
| Laird BMI-S-205-F and its cover -C | 2 | 6 | soldered by hand after the first tests | DigiKey, about $1.90 the pair |
| Laird BMI-S-203-F and its cover -C | 1 | 3 | the same | DigiKey, about $2.07 the pair |
| 2 x 20 header, 2.54 mm (PZ254V-12-40P or any like it) | 1 | 3 | on the back: a second assembly side costs more than soldering it | any |

Watch: LMX2491 (44 in stock), LFCN-6000+ (18).

62 of the 79 lines are not in JLCPCB's basic set, and each such line costs a feeder fee (about $3, from memory). That is as much as a board's
parts, so before the order it is worth a pass to merge odd resistor values.

## For a second version

Marked by Jason on 2026-12-24: **the amplifier stays as it is for the first boards, unless a better one is in stock right before the
build**, and a change of amplifier is the first item of a possible rev B. The second (2026-12-24, after the outside review): a buffer
that tolerates a driven input without supply, between the header and the five lines that must not be high while the head has no power
(SCK, MOSI, PLL_LE, RAMP_TRIG, PA_EN); the first boards keep that as a rule of the interface. From the walk of every path (2026-12-24):
a path to ground for DC at each transmit jack (10 k, or a diode as on the receive jacks: a charged antenna now meets a 10 pF capacitor and
the switch's pin); a capacitor in series with the CLK jack; an 0805 for the spare throw's resistor, or none and the throw left unused.
From the review by eye (2026-12-24, evening): a shrouded header, or "V12 26 V" and "1" printed at J20's ends on the top; the two
warnings (loads on both transmit jacks, moving air) on the top too; the five signal vias near the frames' lands (SCK twice, REF_D, PA_EN,
RAMP_FLAG) moved to 0.5 mm from them; three or four ground vias beside pad 4 of the low-pass filter FL2, whose test board has eight.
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

