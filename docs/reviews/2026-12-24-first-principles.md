# A review from first principles, 2026-12-24

Jason's question: *"Are there things that were unduly influenced from the blog's design that should have been approached differently if
we had thought about the project from first principles? If the current design is still good, do the review."*

**Everything here is computed or read from data sheets and published measurements. Nothing is measured: no board exists.**

## Who looked at what

Six reviewers, each given one question and no sight of the others. The lead (Claude Fable 5.2) checked each claim against the files, the
data sheets and the project's own scripts before acting on it; what was checked is said with each finding.

| reviewer | model | question |
|---|---|---|
| clean sheet | Fable | Design a drone SAR from Jason's requirements alone, forbidden to open this repository or the blog |
| interference and band | Fable | What 5650 to 5925 MHz does to the radar at 110 m over a suburb; is C-band first still right |
| receive side | Fable | I/Q or real mixers, gain and noise, filters, sweep rate, what limits the image |
| sweep source, transmitter, power, heat | Fable | PLL or DDS, the clock, the amplifier, where the watts go |
| what was taken from the blog | Opus | Side by side, every choice, with the reason on record |
| the synthesizer against its data sheet | Opus | Can the LMX2491 do what the interface promises, to the register bit |

One caveat: the clean-sheet reviewer reports that this repository's AGENTS.md reached it before it began, so it knew the band and the
two-board split. Its numbers stand on their own; its agreement on those two choices is weaker evidence than was intended.

## The answer

**The architecture holds.** A design from the requirements alone arrives at the same skeleton: C-band first, FMCW with deramp, a
fractional-N ramp into a single-band oscillator, two receivers, two boards cut at the baseband, one clock, backprojection with autofocus.
Where this design departs from the blog (I/Q receivers, the oscillator tapped ahead of the amplifier, one low-noise amplifier, a real
high-pass, shields, a calibration path, linear regulators, a recorder off the board) the departures have reasons that stand.

**Four things came with the blog and should have been thought through.** One is on the board; three are outside it and still free.

1. **The amplifier's class** (on the board). A linear 1 W Wi-Fi amplifier for a steady 0.1 to 0.25 W. It is the root of the heat.
2. **The setting.** His flights were over fields. "Near campus and in public parks" was written down with his geometry and without a number
   for Wi-Fi, which shares 240 of the sweep's 265 MHz.
3. **The antenna figures**: 10 dBi, 50 by 60 degrees, 50 dB of isolation. First principles ask for about 14 dBi and for isolation that follows the power.
4. **The synthesizer's known weakness.** He met spurs at the integer boundaries and narrowed his loop; ours was five times wider and nothing had modelled them.

Besides these the reviewers found **errors of our own**, most of them in what the bench should read, and a set of **rules the firmware
needs** that no document had.

## What came from the blog, choice by choice

"Reason" is whether our own documents gave one that stands without him (the Opus comparison, with file and line for each; summarized).

| choice | his | ours | reason on record | verdict of this review |
|---|---|---|---|---|
| band | about 6 GHz | 5650 to 5925 MHz | yes: the licence, the parts, the bench | holds; X-band becomes the planned answer near buildings |
| waveform | FMCW, deramp | the same | partly: no alternative was compared | holds, decisively: pulsed needs 688 MS/s and blinds 150 m; an SDR gives 2.7 m |
| sweep source | PLL and separate VCO | the same, the same two parts | **none** for PLL over DDS | holds: a DDS costs 1 to 3 W and a second synthesizer; a toss-up to moderate |
| reference | 50 MHz | 50 MHz | **none** | open: 100 MHz would leave one boundary in the sweep, not three |
| loop bandwidth | 60 kHz after his cure | 290 kHz | settling only | open: narrower is better on three counts; values, no layout |
| amplifier | SE5004L, 1 W linear | QPA9501, 1 W linear | price and stock; "more current" was wrong | **inherited without need**: finding 1 |
| power | 30 dBm | 20 to 24 dBm | yes, computed | holds to 600 m; finding 3 beyond |
| receivers | one, real mixer | two, I/Q | yes; Jason chose | a toss-up leaning right: 3.0 dB for 2.2 W and two more channels; keep |
| oscillator tap | after the amplifier | before it | yes | holds |
| antennas | 10 dBi horn, 50 dB | the same figures | **none** | **inherited**: finding 3 |
| altitude, speed | 110 m, 5 m/s | the same | **none** | harmless; the rate allows 9.3 m/s |
| sweep-rate rule | a quarter wavelength | the same | **none** | **stricter than needed**: finding 7 |
| far range | 1.5 km and more | sampled to 1.5 km | none | 1 km is a stretch at 6 degrees; say so |
| gap between sweeps | 20 to 30 us lock | 100 us, "a guess" | none | holds, now with its sum: 30 retrace, 7 settle, 11 switch |
| IF low-pass | LC near 21 MHz | one pole at 5.6 MHz | follows the beat | **not an anti-alias filter**: finding 4 |
| boards | one | two | yes, four reasons | holds |
| recorder | Zynq on the board | Pi over Ethernet | yes | holds |

His own regrets, and what we did: a DDS (not acted on, and that stands); I/Q or two receivers (both done); the amplifier runs hot
(**repeated**); loop too wide and boundary spurs (**not modelled until now**); patches 150 MHz low on FR-4 (not yet in our antenna plan);
storage, attenuator stock, buck spurs, separate clocks (all acted on).

## Findings, and what was done

### Inherited, and to change

**1. The amplifier turns 2.3 to 2.8 W into heat to send 0.1 to 0.25 W, and in the stack it is over its limit.**
The QPA9501 is a linear amplifier that idles at 0.35 A. Its data sheet does give current against power, as efficiency on page 5, which
DATASHEETS.md said it did not: 0.50 A at 100 mW at our jack, 0.66 A at 250 mW. Its heat hardly follows its power.
*Checked:* the curve read again by the lead; `sim/thermal.py` rewritten with it. The model's old 154 C "with a small fan" was right for a
typical part with air on both faces, and that is all it was right for:

| case, 40 C air | junction (limit 170 C) |
|---|---|
| fan on both faces, 250 mW, typical part | 156 C |
| the same, a part at the top of its current | **186 C** |
| stacked on the digitizer, air on the top face only | **186 C** |
| the same with a plate against the bare back | 128 C |
| stacked, top face only, amplifier on 3.4 V (current a guess) | 110 C |
| still air, amplifier asleep | board 83 C, low-noise amplifiers 128 C |

*Done:* **U41's voltage is selectable**: R4101 fitted gives 5.0 V as before; moved to R4102 it gives 3.4 V. Two 0402 positions beside
the regulator; board rebuilt, every gate passed, release regenerated. The amplifier's maker allows 3.15 to 5.5 V and gives curves at 5 V
only, so 3.4 V is a bench trial (BRINGUP.md step 8b). "Never run the amplifier without a fan" is now "never run the board without one".
The gap to the digitizer is named as a thermal matter in HEAD_INTERFACE.md. PLAN.md's line that the amplifier "can be backed off for the
sake of heat" is corrected.
*For Jason:* whether a second version gets a saturating 0.3 to 0.5 W amplifier (about 0.5 W of heat, junction near 71 C in the same model;
none in stock at JLCPCB today, so consigned, and the transmitter corner laid again).

**2. Wi-Fi will limit the image near houses, and nothing had put a number on it.**
A burst of power P at the jack, on while the sweep crosses its channel, multiplies that sweep's noise by 1 + w P / (N0 B), with
N0 B = -86.8 dBm for the whole sweep and w the window's weight there (2.2 mid-sweep for a Hann window). Channel width cancels. A
sample-level model agrees within 0.5 dB. Averaged over a suburb's access points seen from 110 m:

| image noise raised by (median) | duty 0.4 % | 2 % | 3.5 % |
|---|---|---|---|
| open country | 0.0 dB | 0.1 | 0.2 |
| a park in a suburb | 0.7 | 2.7 | 3.9 |
| suburb, 800 homes/km2 | 1.7 | 5.4 | 7.2 |
| campus with outdoor access points | 2.5 | 7.0 | 13.4 |

Its check: the model's suburb gives -91 dBm per 20 MHz at the jack; Ofcom measured about -88 from an aircraft over a town.
*How sure:* of the formula, high; of the rise, its order of magnitude (duty and channel shares move it dB for dB).
- No stage of the head overloads; the converter clips first, at -51 to -46 dBm, and only during the crossing.
- **No sub-band escapes**, and 5650 to 5725 MHz, which PLAN.md offered as a refuge, is the worst place: Wi-Fi channels 132 to 144 must
  vacate for radar, and our sweep is pulse for pulse inside the long-pulse test waveform. An outdoor access point within some 160 to
  330 m in the beam may leave its channel for half an hour.
- Antenna gain raises echoes and leaves a field of emitters where it was. Sweep time and IF bandwidth change nothing.
- With I/Q the negative half of the band holds no echo: it is a free interference detector.

*Done:* PLAN.md (sites, risks), REGULATORY.md and HEAD_INTERFACE.md corrected. The head needs no change.
*For Jason:* first flights over open land; **a listen-only flight** (receivers on, amplifier asleep, no licence question) gives the missing
number; X-band moves from "possible later" to the planned head for flying near buildings.

*2026-12-29:* the bursts can be taken out after the flight, and more fully than was thought here. Not by cutting: a sweep with holes smears the strong echoes over the weak. The ground is worked out from everything else that was measured. Simulated on
the farm at 300 m, a suburb's 5.2 dB leave 0.2 and a campus's 12.5 leave 2.9 ([`processing/`](../../processing/README.md#somebody-elses-radio)).

**3. The antenna figures were his. The antenna is the largest lever left, and it is free.**
- 0.3 m of azimuth resolution needs 5 degrees of beam; 50 to 60 wastes the rest. About **14 dBi, 20 to 30 degrees along the track**
  (10 to 15 cm long), 35 degrees in elevation aimed 10 to 15 down: 8 dB of image, where I/Q bought 3.
- **Isolation: the power in dBm plus 32 dB**, with the leakage under 5 ns late. Not a flat 50.
- **At a kilometre the cross-polarized ground is under the noise** with 10 dBi (-34 dB against -28 to -32), and the co-polarized 3 to
  5 dB over it. PLAN.md said "transmit power is not the limit": true to 600 m. More power is the weakest cure, because the leakage's
  noise rises with it (24 to 28 dBm: 4 dB of power, 1.5 dB of image).

*Checked:* `sim/level_plan.py` now carries the demodulator's noise against leakage (its figure 40, read again) and the oscillator's
noise; `sim/system_budget.py` prints the table with 10 and 14 dBi and an estimate of the ground. *Done:* PLAN.md sections 4 and 8.
The ground's reflectivity is an estimate from memory of handbook values, good to 5 dB: the conclusion moves with it.

**4. One pole at 5.6 MHz is not an anti-alias filter, and it decides whether interference can be removed.**
It leaves a burst a multiple of the sample rate away only 14 dB down at 50 MS/s and 6 dB at 20. With three more poles, cutting a -57 dBm
burst out of a sweep costs 0.5 to 2.3 dB; without them 16 to 18. Wi-Fi at 5170 to 5650 MHz passes the head's band-pass and comes in
the same way. *Done:* "What the digitizer must do with the four pairs" in HEAD_INTERFACE.md: 50 MS/s from the head's clock (not 20 to
40), three more poles, full scale 4 V, one-sided decimation, out-of-band power in the stream. The head is unchanged.

**5. Integer-boundary spurs: his hardest lesson, unmodelled here.**
The sweep crosses 5700, 5800 and 5900 MHz. `sim/boundary_spurs.py` (new, by the lead) finds, for an assumed -40 dBc inside the loop:
beside an echo, nothing (-77 dBc); on the leakage, 14 dB under one sweep's noise but the same in every sweep, so some 20 dB over the
image's noise along a pass, as lines at one Doppler frequency. **Where they fall is arithmetic**: the sum of the fraction over one
trigger period. A start of 5655.000 MHz puts them at 111 Hz either side of zero; 5654.2160 or 5657.3410 MHz puts them at zero, with
the leakage, where the mean sweep removes both. That also explains his "lines at 0.08 of the Doppler span".
*Done:* SYSTEM.md section; firmware rule in HEAD_INTERFACE.md; BRINGUP.md steps 4b (measure the spur) and 9b (confirm the arithmetic);
PLAN.md's risk row. *Not settled:* the spur's level, and whether the sum counts the part's steps exactly.

**6. The loop is wider than first principles ask.** Leakage weights the oscillator's noise by the square of its distance from the carrier,
so what matters is 0.3 to 3 MHz out. A 110 kHz loop gives -122 dBc/Hz at 1 MHz against -115, takes the floor's rise at 24 dBm from 1.7 to
0.6 dB, settles in 35 us, and shortens the spurs' reach. (A 56 kHz loop, his cure, does not settle in our 100 us.) Also missing from the
model: the fractional modulator's own noise, -128 dBc/Hz at 3 MHz, which makes the total there -125, not -129; second order would be
15 dB worse. *Done:* the modulator is in `sim/pll_sweep.py`. *Not done:* the loop's values stay as drawn; they are three parts and a
bench decision, with the spur measurement.

**7. The sweep-rate rule was stricter than an image needs.** A quarter wavelength a sweep keeps every direction unambiguous. An image
to one side needs 2v/lambda, a tenth for squint, and its own band: 243 Hz at 5 m/s. 455 Hz serves 9.3 m/s. *Done:* the script and the plan.

### Errors of our own, corrected

| # | where | was | is | checked by |
|---|---|---|---|---|
| 8 | level plan, BRINGUP | noise at the header 324 nV/rtHz "is the 2.9 dB noise figure" | **495 nV/rtHz** across a pair: each of I and Q carries both sidebands. A healthy board would have read as 6.6 dB | derived again; script corrected |
| 9 | level plan, BRINGUP | jack to header 53.9 dB | **54.8 dB**: the demodulator's 5.8 dB is into 450 ohm, ours is nearly unloaded | data sheet page 4 |
| 10 | SYSTEM, PARTS, DATASHEETS | the oscillator's data sheet gives no noise | 0.7 ps at most, 12 kHz to 20 MHz: -149 dBc/Hz if flat, 6 dB worse than assumed. Predicted noise 2 dB worse | page 1 looked at |
| 11 | lib.py | oscillator 5 mA | 12 mA at most | the same page |
| 12 | PARTS, lib.py | low-pass 30 dB at both harmonics | about 33 dB at the second, 22 at the third | reviewer's reading of the table |
| 13 | BRINGUP step 4 | "read a register back first" | impossible: the pin wakes tri-stated. Write R2 and R39 first | data sheet register map |
| 14 | HEAD_INTERFACE | band from 50 kHz | 135 kHz at 3 dB down; the high-pass removes leakage and does not level the ranges (straight below: 1.7 dB) | computed |
| 15 | HEAD_INTERFACE | dummy load only at 31.75 dB | 8 dB or more freely: calibrate at the setting flown | 0.11 W into 0.25 W |
| 16 | thermal model | four vias under each mixer; low-noise amplifiers at 90 mA | nine; 65 mA | copper.py; circuit.py |
| 17 | system budget | noise figure a guess from *his* part's note; 30 dBm a case | from the level plan; 20, 24, 28 dBm | script |
| 18 | PLAN section 7 | converters at 20 to 40 MS/s | 50 MS/s from the head's clock | finding 4 |
| 19 | make_release.py | divided by a resistor's value | a 0 ohm link is allowed | found on adding one |

### The synthesizer: no pin wrong, rules missing

TRIG1, TRIG2, MOD and MUXout can each be any of the functions, so the wiring stands. The loop's sign, the pump's working voltage, Fin's
level and the shared serial wires all check against the data sheet. What the firmware must know is now in HEAD_INTERFACE.md:

- A 1 ms sweep needs the delay bit (50,000 steps of 20 ns); the step rounds, so the sweep is **264.9426 MHz**, not 265.
- **The way back is a ramp of 30 us or more**: a jump reaches 5639 MHz and 15 us reaches 5647.7, out of the band (`sim/pll_sweep.py`, now printed).
- PA_EN gated by LOCK in logic; nothing on the head does it.
- The trigger from the head's own clock; the lock window 3 ns because the doubler meets a 45 to 55 % clock.
- Write every register: the data sheet contradicts itself on three reset values.

The register table as the reviewer derived it. **Read from the data sheet, arithmetic checked by the lead, not tried on a part.**
Order: R2 = 0x04 (reset), R2 = 0x01, then R141 down to R17, R16 last (it starts the ramp). Unlisted registers 0x00.

| register | value | meaning |
|---|---|---|
| R16, R17 | 0x38, 0x00 | N = 56 |
| R18 | 0x3C | third-order modulator, dither off |
| R19 to R21 | 0xCD, 0xCC, 0x8C | fraction 9,227,469 (5655 MHz; a quiet start is 9,095,939 or 9,620,227) |
| R25, R26 | 0x01, 0x00 | R = 1 |
| R27 | 0x09 | doubler on, single-ended, 860 ps pump delay |
| R28 | 0x30 | CPPOL = 1, 1.6 mA |
| R30, R31 | 0x0B, 0x20 | pump monitor 1.45 and 3.5 V |
| R33, R34 | 0x40, 0x44 | 64 good edges to lock; 3 ns window |
| R35 | 0x41 | fixed bits |
| R36 to R39 | 0x0F, 0x52, 0xF2, 0x3A | TRIG1 input; TRIG2 lock and pump monitor; MOD ramp flag; MUXout read-back |
| R58 | 0x11 | trigger A = TRIG1 rising; ramp on |
| R70 | 0x00 | bit 32 of both limits |
| R75 to R78 | 0xB8, 0x1E, 0x85, 0x00 | low limit 5652 MHz |
| R79 to R82 | 0xEC, 0x51, 0x38, 0x03 | high limit 5922 MHz |

| segment | increment | length | bytes, lowest register first | does |
|---|---|---|---|---|
| RAMP0, R86 to R92 | 0 | 100 | 00 00 00 00 64 00 2C | waits at the start for the trigger |
| RAMP1, R93 to R99 | +889, delay bit | 1000 (20 us) | 79 03 00 80 E8 03 40 | lead-in while the loop settles |
| RAMP2, R100 to R106 | +889, delay bit | 49,000 (980 us) | 79 03 00 80 68 BF 61 | the linear part, flag high |
| RAMP3, R107 to R113 | -14,224 | 3125 (31.25 us) | 70 C8 FF 3F 35 0C 00 | the way back, to exactly the start |

Not settled by the data sheet: which reference the ramp limits count from (first run with them wide open), the trigger's latency, which
clock edge changes read-back data.

### What holds, each checked

- Deramp FMCW, 265 MHz, 1 ms: the far echo asks for 0.2 ms or more and two polarizations cap the period at 2 ms.
- One low-noise amplifier, then the mixer: 19 dB and 10.6 dB under compression at 28 dBm and 50 dB. Noise figure 2.92 dB quiet.
- The high-pass ahead of the gain: leakage 73 dB down, 3 mV at the converter. Baseband gain right within 6 dB. Twelve bits are enough.
- No range equalizer is wanted: all clutter together is -32 dBFS, thermal -54.
- Synthesizer noise on clutter is 45 dB under the clutter it rides on: not a limit.
- The chopped calibration path measures what polarimetry and interferometry need of the head: channel to channel and I to Q, amplitude and phase.
- The op-amp integrator on 9 V; the pad and attenuator ahead of the amplifier; H/V after it in a four-throw switch (the two-throw part has 15 dB).
- The plain oscillator, given the GNSS count: 13.9 degrees per ppm at 1 km, and the count resolves 0.02 ppm.
- Linear regulation, two 5 V rails, 1 V of headroom.

### Offered, not taken up here

- **A 100 MHz oscillator on the same pads** (C7425458, in stock): one boundary in the sweep, 15 dB less modulator noise. It changes the clock
  the digitizer is given. A bench swap once the spurs are seen.
- **V12 from the filtered battery**: the 9 V regulator takes 36 V and draws 4 mA, so with a 30 V suppressor and 50 V capacitors (D2, C4003,
  C4301) the digitizer needs no 12 V converter. To decide with the digitizer.
- A delay-matched oscillator path for a second version: 5 ns to 1 ns of mismatch is 14 dB less leakage noise. Only if 28 dBm is wanted.
- Passive I/Q mixers with one driver: about 1.5 W less. A second version.

## Left to Jason

**Answered on 2026-12-24 (Prompt 7):** 1, the amplifier stays as it is unless a better one is in stock right before the build, and is
marked for a possible rev B (`docs/PARTS.md`, "For a second version"; the release prints a watch list). 2, yes. 3, yes, and the design is
started (`docs/ANTENNA.md`). 4 waits for the bench. 5: the system takes one XT60 from a 4S to 6S battery, and a 12 V bench supply
should work too; so the head's V12 pin was made to take 10.5 to 26 V (R4003, D2, C4003, C4301), and the digitizer needs no converter for
it. Also started on his word: an X-band head and its antennas (`docs/XBAND.md`).

As they were put:

1. A second version with a saturating amplifier, or rev A as it is with the 3.4 V option and a plate.
2. The order of flights: open land first; a listen-only flight before any image near houses.
3. The antenna: design to the figures of finding 3, which are not the bought 5.8 GHz antennas' figures.
4. The loop's width and the 100 MHz reference: after bench steps 4b and 9b.
5. V12 from the battery, with the digitizer.

## Could not be settled

- Whether the ADL5380's 15.5 dB is single- or double-sideband: its data sheet says "SSB NF" once. If single, the receiver is 2.5 dB.
- The ground's reflectivity at 6 degrees: handbook memory, good to 5 dB.
- The amplifier at 3.4 V; its harmonics at any voltage.
- The boundary spurs' level; the oscillator's real noise; isolation, patterns and leakage delay on an airframe; Wi-Fi's strength at altitude.
- Whether a sustained radar is a permitted amateur transmission at all: REGULATORY.md, unchanged and still Jason's to settle.
- The January 2026 revision of footnote US128 (10 GHz), seen only as a search snippet.

## Sources the reviewers used

Rules, read at eCFR on 2026-12-22 to 24: 47 CFR 15.5, 15.245, 15.255, 15.407, 97.3, 97.101, 97.111, 97.203, 97.213, 97.301, 97.303, 97.305,
97.307 (<https://www.law.cornell.edu/cfr/text/47/97.307>), 2.106 (US103, US128).

- Wi-Fi's test radars and channel vacating: <https://its.ntia.gov/publications/download/TR-20-544.pdf>
- Duty factors: <https://docs.fcc.gov/public/attachments/FCC-20-51A1.pdf>; ECC Report 302, <https://docdb.cept.org/download/1397>
- Airborne measurement of 5 GHz Wi-Fi (Ofcom): <https://www.itu.int/dms_pub/itu-r/md/15/wp5a/c/R15-WP5A-C-0976!N17-P4!MSW-E.docx>
- Weather radars and unlicensed devices: <https://its.ntia.gov/publications/download/11-473.pdf>, <https://its.ntia.gov/publications/download/11-479.pdf>
- Building entry loss and clutter: ITU-R P.2109-2, P.2108
- Interference methods: doi 10.3390/rs11202438, 10.3390/rs9111183, 10.1109/TMTT.2021.3090798, 10.1109/TVT.2019.2901493;
  <https://pure.tudelft.nl/ws/portalfiles/portal/69959909/08551288.pdf>
- Other drone SARs: UPC ARBRES, <https://www.mdpi.com/1424-8220/13/3/3204>; DLR, <https://elib.dlr.de/202949/1/2023145311.pdf>; FOI, doi 10.1017/S1759078721000416
- Forstén on interference and his loop: <https://hforsten.com/synthetic-aperture-radar-autofocus-and-calibration.html>,
  <https://hforsten.com/interferometric-synthetic-aperture-radar-drone.html>
- Video links: <https://www.dji.com/o4-air-unit/specs>, <https://oscarliang.com/fpv-channels>
- Data sheets in `datasheets/`: LMX2491 (SNAS711A), QPA9501 rev J pages 2 and 5, ADL5380 pages 4, 14 and 21, YXC YSO110TR page 1,
  LFCN-6000, PE43711, TPS7A47.
- JLCPCB's catalogue, queried 2026-12-24.

How far each was checked: the rules marked "read" were read by a reviewer in the rule's text; 97.119 and the US128 revision were not.
Search snippets are marked as such in the reviewers' reports and are not relied on for any change made here.
