# DroneSAR-X: the X-band head, begun

**A plan, begun 2026-12-24 on Jason's word ("Start the X band design and antennas too"). No part is chosen for good, no schematic is
drawn, nothing is ordered.** Jason the same day: the receiver chip is taken without an evaluation board ("I'll risk it"); the
20 GHz network analyzer is his until May 2027, which puts the antenna and a coupon first; a shared 26.5 GHz handheld analyzer can be
used for bring-up; and the amplifier's data sheet is in and read. Every number is computed or read from a data sheet, and says which; nothing is measured. What two surveys
found about parts is in [reference/XBAND_PARTS.md](reference/XBAND_PARTS.md), what a third found about the rules and the band's other
users in [reference/XBAND_RULES.md](reference/XBAND_RULES.md). This page is what was made of them.

## Why a second head at all

The C-band head shares 240 of its 265 MHz with Wi-Fi, and near houses that noise can cost the image 2 to 13 dB
([the review](reviews/2026-12-24-first-principles.md)). The amateur band at 10.0 to 10.5 GHz has no Wi-Fi in it, is 500 MHz wide where
ours at C-band is 275, and its antennas are 1.8 times smaller for the same beam. That is what it buys:

| | C-band head | X-band head | from |
|---|---|---|---|
| sweep | 5655 to 5920 MHz | 10005 to 10495 MHz | the amateur band, 5 MHz inside each edge |
| range resolution | 0.57 m | **0.31 m** | c / 2B |
| wavelength | 51.8 mm | 29.2 mm | |
| beat frequency at 1500 m, 1 ms sweep | 2.65 MHz | 4.90 MHz | the same header's 5.6 MHz band holds it |
| stream to the recorder | 24 MB/s | 45 MB/s | two receivers, I and Q |
| sweep rate needed at 5 m/s, per polarization | 243 Hz of 455 | 418 Hz of 500 | fastest speed 9.3 and **6.0 m/s** |
| the sweep's shape | up, then 0.1 ms dark for the return | **up and down by turns, never dark** | the rules, below |
| position error for 45 degrees of phase | 3.2 mm | 1.8 mm | wavelength / 16 |
| a panel with a 19 by 35 degree beam | 140 x 74 mm | 80 x 42 mm | `sim/antenna_plan.py` |
| noise-equivalent sigma-zero at 1000 m, 24 dBm, 16 dBi | -42 dB | **-32 dB** | `sim/system_budget.py` and `... x` |

And what it costs: **10 dB of sensitivity at the same power and the same beam.** The echo's power goes as the wavelength cubed (7.4 dB),
the receiver is noisier by a guessed 0.2 dB, and the finer resolution cell reflects less (2.7 dB), of which rougher-looking ground
gives 2 dB back (an estimate; the published averages for farmland give nothing back). At 1000 m the ground itself is at about -23 dB, so there are still 9 dB over the noise for
co-polarized echoes, and none to spare for cross-polarized ones (-32 dB). X-band is the head for 300 to 800 m near buildings; C-band
stays the head for range and for polarimetry over open land. Three further costs: twice the navigation accuracy, a flight at 5 m/s that
is already near the sweep rate's limit, and a bench that cannot yet see 10 GHz (below).

## The rules, and what they ask of the hardware

From [reference/XBAND_RULES.md](reference/XBAND_RULES.md), which quotes each rule. **It is a reading, not advice, and the licensee decides.**

- **The band is ours to use and nobody's to lose soon.** 10.0 to 10.5 GHz is amateur, secondary to military radar, for every licence
  class; "test" is among its emissions. No proposal to take it was found: the 2023 world conference's mobile-broadband footnote names
  twelve countries and not the United States.
- **No pulse.** The 5 cm band's row in 97.305(c) lists pulse; the 3 cm band's does not, and the allocation table's footnote US128
  forbids pulsed emissions at 10 to 10.5 GHz to all but the military. The C-band head switches its amplifier off for 0.1 ms between
  sweeps. Is a sweep with gaps a "sequence of pulses in which the carrier is angle-modulated" (class Q) or a frequency-modulated
  carrier (class F)? The rules give no duty factor at which one becomes the other, and no ruling was found; the FCC did certify an
  FMCW radar in this band as F3N under a grant that repeats the ban. **So this head does not raise the question: its carrier stays on,
  and the sweep goes up for a millisecond and down for the next.** Both directions make image, so nothing is wasted, and three
  other things come right with it: no return to settle after (which is what lets the loop be narrow), no step in the receivers' baseband
  at each return (a published X-band drone radar went to a triangle for that reason), and no overshoot past the band's edge (a
  hobbyist's synthesizer overshot "by almost 100 MHz" at its return).
- **One question the hardware cannot avoid**: with the carrier always on, switching it between the H and the V antenna every
  millisecond still makes each antenna's emission come and go. Whether that is a pulse is for ARRL or the FCC
  ([TO_FETCH.md](TO_FETCH.md)); until it is answered, a pass sends one polarization and the next pass the other.
- **Where in the band is a setting, not hardware.** The head can sweep all of it. A considerate default is 10.025 to 10.450 GHz
  (425 MHz, 0.35 m): clear of the edge where the Los Angeles survey still saw radars, and of the amateur-satellite segment at the top.
  It crosses the weak-signal segment at 10.368 GHz for 5 ns in each sweep, which a dish pointed at the aircraft hears as a buzz at
  its noise level out to the horizon: not on the two contest weekends a year (the third full weekends of August and September).
- **What is in the band besides us: almost nothing, and one thing that matters.** The steady rise of the image's noise over a suburb
  computes to under 0.1 dB, against 2 to 7 dB at 5.8 GHz (`sim/xband_rfi.py`; an order of magnitude, resting on what the rules allow
  to exist and one survey of 1995, not on a count). The exception is licensed FMCW perimeter radars at substations, refineries and
  the like: 0.17 W into 14 dBi, on all the time. One 500 m away with the beams meeting raises our noise 34 dB, and **our sweep cuts
  its range to a fifth**. It ranks below an amateur station, and it is somebody's security system: a licence search by place comes
  before a flying site is chosen.
- **What is beside the band.** Below 10.0 GHz are marine and airborne radars: a ship's at 40 km in line of sight is -28 dBm peak at
  the jack, 21 dB under the receiver chip's compression, and comes out of its mixer at 0.6 to 1 GHz, where a passive low-pass
  ahead of the first baseband amplifier removes it. Above 10.5 GHz are door openers and alarm sensors at 10.525 GHz, 25 MHz or more
  outside the sweep and 80 dB inside the margin.
- **What we must not send**: the oscillator's half frequency (5.0 to 5.25 GHz) and the amplifier's second harmonic (20 to 21 GHz) are
  both outside any amateur band. A band-pass before the driver takes the first, the low-pass after the amplifier the second.

The same listen-only flight that the C-band review asked for settles the occupancy here too.

## What does not change

**The digitizer, the header and the software.** DroneSAR-X plugs into the same 2 x 20 header with the same pins
([HEAD_INTERFACE.md](HEAD_INTERFACE.md)): 6 V and the battery in, four differential pairs of I and Q out, the same serial lines to a
synthesizer, an attenuator and a switch, the same trigger, the same identity memory to say which head is fitted. Same sweep time, one
transmitter that can be switched between H and V, two receivers, a chopped calibration sample. (The sweep's shape differs, and that
is a setting of the same synthesizer: the rules, below.) The reason is the rule of one cut: a head is
the only thing that differs between bands, and a class can swap it with four screws.

So the questions for this head are only those the frequency changes: where the sweep comes from, what amplifies it, what converts the
echo to I and Q (the C-band head's ADL5380 stops at 6 GHz), and what a board loses at 10 GHz.

## The sweep's source: a 10 GHz oscillator, locked through its half-frequency output

Two ways to make 10.0 to 10.5 GHz were compared. Both keep the C-band head's synthesizer chip, the LMX2491, which accepts up to 6.4 GHz.

| | A: HMC530LP5E, oscillating at 10 GHz | B: HMC430LP4E at 5.0 to 5.25 GHz, then a doubler |
|---|---|---|
| its own noise at 100 kHz, 1 MHz | -110, -135 dBc/Hz (data sheet, the second off its curve) | -97, -120 after doubling (data sheet + 6 dB) |
| supply | 5 V, 350 mA: **1.75 W** | 3 V, 27 mA, and the doubler's 0.23 W; with a passive doubler, a 5 GHz amplifier of 0.4 W instead |
| tuning voltage over the sweep, -40 to +85 C | 4.9 to 8.6 V (curve): the 9 V rail must rise to about 9.6 V | 1.5 to 4.4 V |
| output | +12 dBm at 10 GHz, and +8 to +14 dBm at half frequency for the synthesizer | about +2 dBm at 10 GHz after an active doubler: an amplifier must follow |
| RF parts between oscillator and splitter | none | doubler, band-pass filter (5 and 15 GHz come out too), amplifier |
| what the amplifier's switching pulls on | an oscillator at its own frequency: a buffer or pad must isolate it | an oscillator at half the frequency: little |
| stock, 2026-12-24 | DigiKey 24 at $51; JLCPCB none | HMC430: DigiKey 37 at $30, a broker 15,000; the single-supply doubler HMC369: none found |

**What decides it is the loop.** `sim/pll_sweep.py`, with each oscillator's curve put in place of the C-band one, gives the
synthesizer's noise at the offsets where echoes are (computed; dBc/Hz):

| | 0.1 MHz | 0.3 MHz | 1 MHz | 3 MHz | 5 MHz | largest part at 1 MHz |
|---|---|---|---|---|---|---|
| the C-band head as built | -103 | -106 | -115 | -125 | -127 | reference |
| A, with the C-band loop (42 kHz) | -99 | -102 | -112 | -124 | -128 | reference |
| B, with the C-band loop | -98 | -101 | -110 | -122 | -126 | reference |
| **A, loop three times narrower (14 kHz)** | -100 | -109 | **-122** | **-135** | -140 | the oscillator's supply |
| B, loop three times narrower | -96 | -104 | -117 | -128 | -132 | the oscillator |

With the loop as it is, the two differ by 2 dB: the noise in the echo band is the reference oscillator's and the synthesizer chip's,
multiplied up by 20 log N, which is 5 dB more at 10 GHz than at 5.8, and the quiet oscillator is hidden under it. **Narrow the loop to a
third and the quiet oscillator shows: 10 dB better than the same loop buys with the doubled one at 3 MHz, and 7 to 10 dB better than
the C-band head.** That matters because this noise rides in on the transmitter's leakage and sets how much isolation the two antennas
must have (PLAN.md section 4): each dB here is a dB less to ask of two panels a hand's width apart. A narrower loop takes about
three times as long to settle after a return; this head's sweep has no return (the rules, above), only a corner where the slope
turns round, and what the loop does at the corner is to be simulated before the schematic. For scale, TU Delft's flown X-band
radar of 2005 had an oscillator of -113 dBc/Hz at 1 MHz.

**Taken: A.** One part where B has four, no doubler's by-products to filter, and the lower noise once the loop is narrowed. It costs
1.75 W, about a quarter of the head's whole heat, in a package of 23 C/W. If the stack's heat turns out short, B is the way back, at 5
to 7 dB of noise.

**The loop closes at half frequency.** The oscillator's second output, 5.0 to 5.25 GHz at +8 to +14 dBm, goes to the LMX2491 through a
pad, exactly as the C-band oscillator's output does. The division inside the oscillator is inside the loop, so nothing is lost by it.
What it saves: the line to the synthesizer carries 5 GHz, not 10; the chip is the one already bought, drawn and (by then) proven; and
the sweep crosses the spur-making boundaries of the synthesizer, every 100 MHz at its input, only twice (10.2 and 10.4 GHz) where a
loop closed at 10 GHz crosses four. The same footprint takes the LMX2492 (same pins and registers by a script's comparison of the two
data sheets; input to 14 GHz; 17 at JLCPCB) if a loop at 10 GHz is ever wanted.

Three things this route asks, none of them solved here:

- **A tuning rail of about 9.6 V.** At +85 C the oscillator wants 8.6 V at the top of the sweep (its curve, by eye) and the op amp
  stops 0.2 V under its rail. The V12 pin gives 10.5 V at least, the regulator needs 0.3 V: it fits, with a smaller series resistor
  than the C-band head's 100 ohm.
- **A quieter supply for the oscillator.** With the loop narrowed, the largest part at 1 MHz is the 5 V regulator's noise through the
  oscillator's 20 MHz/V of pushing (30 nV/rtHz was assumed). A filter after the regulator is cheap.
- **A reference to match.** At 100 kHz the reference still sets the total (-100). The 50 MHz oscillator's noise is known only by a
  jitter limit ([BRINGUP.md](BRINGUP.md), step 5 measures it on the C-band head): that measurement decides whether X-band wants a better one.

## The transmitter

```
oscillator +12 dBm ── split ──┬── step attenuator ── driver ── power amplifier ── low-pass ── switch ──┬── H
                             │                                                                         ├── V
                             └── split ──┬── receiver 1's mixer                                        ├── load and calibration sample
                                         └── receiver 2's mixer                                        └── (spare)
```

Levels, from the data sheets' typical figures (an estimate; `sim/level_plan.py` has to be given an X-band table before the schematic):

| after | level | part considered | why this one |
|---|---|---|---|
| the oscillator | +12 dBm (8 at least) | HMC530LP5E | above |
| the first split | +8.5 dBm each way | printed Wilkinson, or EP2K+ (1.7 dB over the 3; 6 at JLCPCB) | a printed divider costs nothing and is two quarter-wave lines and a 100 ohm resistor; it has to be field-solved |
| the second split, at each mixer | **+4 dBm** | the same | the receiver chip asks +2 to +6 dBm and has its own amplifier: **no amplifier is needed in the oscillator's path to the mixers** |
| a band-pass | +7 dBm | BFCN-1052+: 9.7 to 11.95 GHz, 1.3 dB, 53 dB at 5 GHz; 24 at JLCPCB | the oscillator's main output carries its half frequency 30 dB down, and the driver amplifies 5 GHz too |
| the step attenuator | +4.5 dBm at 0 dB | PE43610: to 13 GHz, 2.5 dB loss, one positive supply, wakes at full attenuation | the C-band head's PE43711 in its 13 GHz form; DigiKey only (3246), so it is consigned |
| the driver | +7 to +10 dBm wanted, +18 dBm to be had | AVA-183A+: 14 dB, 5 V 131 mA, 253 at JLCPCB at $8 | single supply, bias tee inside; it also isolates the oscillator from the amplifier. **It has 9 to 12 dB more than the amplifier asks, for 0.65 W**: a smaller one is worth a search when the schematic begins |
| the amplifier | **26 dBm, carrier always on** | **QPA0813** (data sheet Rev. C read 2026-12-24): 8 to 11 GHz, 19.5 dB of gain at 10 to 10.5 GHz, 5 V 140 mA at rest and 215 to 265 mA at this level | see below |
| the low-pass | -0.4 dB | LFCW-143+: 36 to 38 dB at 20 to 21 GHz | a saturated amplifier's second harmonic is only 20 dB down |
| the switch | -1.2 dB | ADRF5040: four ways, to 12 GHz, 27 dBm switched hot, 613 at JLCPCB | the only four-way switch found with the power; it wants -3.3 V at 0.02 mA |
| the jack | **20 to 24 dBm** | | as the C-band head; the amplifier's 26 dBm less 0.4, 1.2 and the lines |

**The amplifier is chosen by the review's rule, not by habit.** A sweep has a constant envelope, so the amplifier may saturate, and a
saturated one wastes half its supply where a linear one wastes nine tenths. The C-band head got a linear 1 W part because Forstén's
had one, and pays 2.3 to 2.8 W of heat for 0.1 to 0.25 W.

**The QPA0813's data sheet, read on 2026-12-24** (Rev. C, July 2026, the production sheet; Jason fetched it, and an older preliminary
one of June 2025 with the same typical figures and no limits). Its page's figures hold, and four things in the sheet change the
design. Figures marked "curve" were read by eye off its plots, at 10.0 to 10.5 GHz and 25 °C.

| | the sheet says | what follows |
|---|---|---|
| Saturated | 28.5 dBm typical, 26 dBm at least at 10.5 GHz, 50 % efficient (35 % at least), at 16 dBm in. Curve: 29.3 to 30 dBm in our band, 300 to 370 mA | **All of it measured in pulses of 0.1 ms at 10 %.** Our carrier never goes off |
| **Carrier always on** | one row of the thermal table: 26.4 dBm at 10 dBm in, 260 mA, 0.89 W of heat, the channel 36 °C over the package's base (40 °C/W), at 9 GHz | **This is the point the head is planned at**: 26 dBm at the amplifier is 24 dBm at the jack, which is what the level plan asks. About a third of the supply becomes signal, not half (0.44 W of 1.3 W) |
| At 10.5 GHz against drive (curve, pulsed) | 5 dBm in: 24.5 dBm out, 200 mA. 7 dBm in: 26.5 dBm. 10 dBm in: 28 dBm, 265 mA, 46 % | In our band it reaches 26 dBm with less drive than at 9 GHz. Heat at 26 dBm: about 0.7 W, a quarter of the C-band amplifier's |
| Against the drain voltage (curve, pulsed, saturated) | 5.0 V: 29.3 to 30 dBm. 4.5 V: 28.4 to 29.2. 4.0 V: 27.4 to 28.4, and still 50 % | **Power can be set by the drain voltage with the efficiency kept.** A drain supply settable from 4 to 5 V is on the sheet; lower is not, and would be found on the bench, as the C-band head's 3.4 V is |
| **Supplies** | **-5 V on its bias network (VSS)**, which then sets the 140 mA by itself; or a gate voltage of -1.5 to 0 V set by hand. Limits: 6.5 V on the drain, 20 mA into VSS | The head gets a -5 V rail. What VSS draws is not stated: to measure |
| **Enable** | **-5 V is on, 0 V is off** (VEN, 3.5 mA at most); the signal follows within 40 ns up and 15 ns down (curve) | A level shifter from the 3.3 V logic, and its sense is inverted. At X-band it is used to turn the transmitter off, not to blank each sweep |
| **Order of the supplies** | up: bias network and enable, then the drain; down: signal off, drain to 0 V, then the enable | The drain needs a switch that closes only when -5 V is there and opens first. The C-band amplifier needs none |
| Second harmonic | 23 to 25 dB down saturated, about 30 dB down at 5 to 10 dBm in (curve); third 37 dB down | 0 to +3 dBm at 20 to 21 GHz ahead of the low-pass filter, -33 to -36 dBm after it |
| Match and gain | input 25 dB, output 17 to 22 dB (curves); gain falls 0.016 dB per °C | no matching parts; nothing to isolate it from the filter |
| Package | 3 mm QFN, 16 leads and a paddle; RF in on 2, out on 10, both blocked for DC; moisture level 3; ESD class 1A | the paddle carries the heat: vias under it, as the C-band amplifier's. The land is on the sheet's page 11, to be drawn from when the footprint is |
| Input limit | 23 dBm (pulsed) | the driver's +18 dBm cannot harm it |

So it stays, and for reasons that are now its own: a third of its supply into the antenna where the C-band part manages under a tenth,
0.7 to 0.9 W of heat, and no matching. What it costs is the negative rail, the order of the supplies and an inverted enable. **Not in
the sheet: the saturated figures with the carrier always on.** They may well hold (1 W of heat is within its limits by the thermal
table), but the plan does not lean on it. The fallback, the HMC1082LP4E (26 dBm saturated at 26 %, 5 V 220 mA, a negative gate,
$104), is worse on every count and stays a fallback.

**A negative supply, now certain.** -5 V for the amplifier's bias network and its enable, and from it -3.3 V at 20 uA for the switch
and the calibration chopper. The C-band head has none. A charge pump from the 5 V rail makes it, and three things are asked of it:
its clock stays out of 50 kHz to 5.6 MHz; its ripple is kept off the amplifier's gate, where it would become sidebands on the
leakage (the evaluation board has 5.1 ohm and 10 uF there, which is a 3 kHz corner: more is needed); and the drain switch watches it.

## The receivers: one chip each

**HMC1113LP5E: a low-noise amplifier, an I/Q mixer and an amplifier for the oscillator's signal in one 5 mm package.** 10 to 16 GHz,
outputs from DC, gain 12 dB, noise figure 1.8 dB (2.5 at most), input compression -7 dBm, 3 V 60 mA and 4 V 100 mA; DigiKey 168 at $100
(data sheet, table and first curve page read).

Why this and not the C-band head's arrangement of amplifier, then demodulator:

- **There is no ADL5380 for 10 GHz.** The parts that reach DC are passive I/Q mixers (HMC1056: 8 dB loss, +10 dBm of oscillator
  signal) or pairs of single mixers (LTC5552: 8 dB loss, 0 dBm). Either needs a low-noise amplifier ahead (HMC903, $36), and the
  first needs a driver amplifier of 0.65 W for each receiver. That is two or three parts and two or three 10 GHz lines per receiver
  where the HMC1113 has none, and a line at 10 GHz on this board loses 0.5 dB per centimetre.
- **Its compression point suits the leakage.** At 24 dBm and 56 dB between the antennas, -32 dBm arrives: 25 dB under compression.
  Nothing may be put ahead of it but the filter.
- **The noise figure counts in full.** The table's figure is for an image-reject receiver, which is what I and Q together are once
  the software combines them. With a filter of 2 to 3 dB and the board's line ahead, the receiver comes to about 5 dB (the budget's guess).

What is not known, and decides whether this stands:

- **Its noise at 100 kHz to 5 MHz.** No data sheet read gives a mixer's noise below 5 MHz, and gallium arsenide is the noisy
  technology at low frequencies. The amplifier ahead of the mixer inside the chip covers the mixer's noise by its gain, so there is reason to
  expect it to be fine, and no number. An evaluation board on the bench would have settled it before a board is laid out.
  **Jason, 2026-12-24 (Prompt 8): no evaluation board; "I'll risk it."** What the risk is and what holds it in is the next section.
- **10.0 GHz is the bottom of its band.** Its curves begin there, with 11 to 12 dB of gain and 23 to 25 dB of image rejection, and show
  no cliff; below 10.0 GHz there is no curve at all. The HMC908A (9 to 12 GHz, the same kind of part, and the only one whose sheet shows
  the outputs flat from 1 Hz) would sit in the middle of its band, and has no stock anywhere before April 2027.
- **Its outputs are single-ended and must not carry more than 3 mA of DC**, so the first baseband stage differs from the C-band
  head's: capacitors, then a single-ended amplifier that makes the pair.

### The risk taken on the receiver's noise, and what holds it in

**What a noisy receiver would cost** (`sim/system_budget.py x`, its last sensitivity table; 24 dBm, 16 dBi). Flicker noise is taken
as the flat figure times (1 + corner / frequency). A near echo has a low beat frequency, where that is worst, and is strong, where it
matters least:

| slant range | beat frequency | sensitivity, flat | corner at 0.3 MHz | 1 MHz | 3 MHz | 10 MHz | cross-polarized ground (estimate) |
|---|---|---|---|---|---|---|---|
| 300 m | 0.98 MHz | -48 dB | -47 dB | -45 dB | -42 dB | -38 dB | -26 dB |
| 600 m | 1.96 MHz | -39 dB | -38 dB | -37 dB | -35 dB | -31 dB | -29 dB |
| 1000 m | 3.27 MHz | -32 dB | -32 dB | -31 dB | -30 dB | -26 dB | -32 dB |
| 1500 m | 4.90 MHz | -27 dB | -27 dB | -26 dB | -25 dB | -22 dB | -33 dB |

So a corner up to 1 MHz costs 1 dB where the image has nothing to spare, one at 3 MHz costs 2 dB, and only a corner near 10 MHz
(6 dB at 1 km) would change what the head can do. Out to 600 m there is room for any of them. That is the size of the bet.

**Three things hold it in, and the design keeps all three:**

1. **The first board measures it by itself.** With the transmitter's switch on its load, the digitizer records each receiver's
   noise from 50 kHz to 5 MHz, and the calibration sample gives the gain to refer it to the input. No instrument above 6 GHz is
   needed, and it is the first step of the X-band head's bring-up.
2. **The HMC908A fits the same pads.** Read in both data sheets on 2026-12-24: the two chips have the same 32 terminals in a 5 mm
   square, with RF on 3, the oscillator on 11, the outputs on 18 and 20, the supplies on 6, 28 and 29 and ground on the same seven
   pins. The HMC908A is the one whose sheet shows its outputs flat from 1 Hz, and it sits in the middle of its band at 10 GHz. It
   differs in three ways the board must allow for: a ceramic package (4.9 mm) where the HMC1113 is plastic (5.0 mm), so the land
   pattern is drawn from both drawings; 5 V on pin 6 where the HMC1113 takes 4 V, so that regulator's voltage is set by a resistor;
   and its outputs may carry 5 mA where the HMC1113's may carry 3. The survey found no stock of it before April 2027 (not checked
   again).
3. **The sweep time is a setting.** Beat frequencies go as one over the sweep time: at 0.5 ms each is doubled and the flicker
   counts half as much, at the price of the 5.6 MHz the interface carries being reached at 860 m, not 1700 m.

**The filter ahead of each receiver** has less to keep out than at C-band, and one thing more: marine radars at 9.3 to 9.5 GHz, a megawatt
of pulses near any coast. No chip filter found has a specified rejection there. Two candidates: BFHK-9901+ (8.6 to 10.9 GHz, 3 dB, 89 dB
at 5.5 GHz and 106 dB at 20 GHz, nothing at 9.4; DigiKey 31) and the Knowles B102MC1S (10.0 to 10.5 GHz exactly, 2 dB, about 20 to 30 dB at
9.3 to 9.5 on its typical curve, 11 mm long, no stock confirmed). Which is needed is a question for the rules and users survey, and
for a listen-only flight.

**The calibration sample** is taken as in the C-band head: the switch's fourth way ends in the dummy load, a sample 25 dB down is
chopped at some 500 kHz and fed to both receivers. The chopper is not in the echo's path, so its loss does not matter; it must switch in
0.1 us at 10 GHz, which every candidate does only with a negative supply (ADRF5019: 10 at JLCPCB, $15).

## The board

**Six layers of FR-4 at JLCPCB, as the C-band head, with the 10 GHz lines kept short: taken, with its cost stated.** A 50 ohm line on
the outer 0.21 mm prepreg is 0.37 mm wide and loses about 0.5 dB per centimetre at 10.25 GHz (a closed-form estimate, good to 30 %;
0.32 dB at 5.8 GHz). JLCPCB makes low-loss laminate in two layers only, and a head with eight supplies and two receivers does not
route in two. What the choice costs is 0.5 dB of noise figure for each centimetre between the jack and the receiver chip, and the same
of power after the amplifier: so the jacks stand at the chips, and the long runs are the oscillator's, where 1 dB is cheap. The
alternative is four layers of FR408HR from another maker (0.35 dB/cm), unassembled: 0.3 dB better for two centimetres, and every part
soldered by hand.

**The shields: at 10 GHz a can that holds the amplifier rings where the amplifier has gain** (added 2026-12-29, from what the C-band
head's shields taught: [field](reviews/2026-12-28-field.md), section 3.5). There the question "does the box ring in the sweep?" was answered no,
and the one that counts had not been asked: "has the amplifier under the cover still gain where the box rings?" Here both answers are bad. By the
formula that was fitted to the C-band solves (`sim/can_modes.py`), with the same parts inside:

| Laird frame | rings at, GHz | against a sweep in 10 to 10.5 GHz and the QPA0813's band of 8 to 11 GHz (19.5 dB) |
|---|---|---|
| 38 x 25 mm, the C-band transmitter's | 6.97, **9.67**, 12.2 | the second ring stands beside the sweep |
| 29 x 18 mm | **9.44**, 12.8 | inside the amplifier's band |
| 26 x 26 mm | 7.92, 12.5 | the first ring at the band's lower edge |
| 16.5 x 16.5 mm | 12.5 | the only one clear of both; the amplifier with its capacitors has to fit |

So a sheet of absorber under the cover is part of this head's circuit from the first sketch and not a cure found later, or the frame is the smallest
one. The C-band head's sheet (KEMET EFG3) still serves: the lossy part of its permeability is 8.5 at 10 GHz where it is 11 at 7, read by
eye from its curve. And the whole can is solved with the amplifier's gain at the ring before the frame is chosen (`sim/field/can.py` is written for that).

To be solved in 3D before anything is drawn, as the C-band lines were (`sim/field/groups.py`): the line itself at 10 GHz, the jack's
launch (the C-band head's SMA has a 0.76 mm pin on a 0.37 mm line; Amphenol's 901-10510-2 has a 0.25 mm pin, is rated to 26.5 GHz and
stands at JLCPCB, 1709 at $6), the printed divider, and each filter's land.

## The antennas

The same construction as the C-band panel ([ANTENNA.md](ANTENNA.md)), every length times 0.565: patches about 12 mm square on thin
FR-4, 1.7 mm of air, slots in the ground of a low-loss feed board. From `sim/antenna_plan.py x` (textbook models):

| patches | aperture | beam, along the track x elevation | gain on RO4350B 0.508 mm | on FR-4 0.8 mm | may point off the track by |
|---|---|---|---|---|---|
| **4 x 2** | 80 x 42 mm | 19 x 35 degrees | **16.1 dBi** | 14.2 dBi | 8 degrees |
| 4 x 4 | 80 x 84 mm | 19 x 18 degrees | 18.7 dBi | 16.0 dBi | 8 degrees |
| 8 x 2 | 160 x 42 mm | 9 x 35 degrees | 18.5 dBi | 15.1 dBi | 3 degrees |

**The construction itself is tried first, as a panel of 2 x 2** (2026-12-29): the C-band panel of four shrunk, 62 mm square, solved whole, with its two boards drawn and the order's files made
([ANTENNA.md](ANTENNA.md#the-x-band-panel)). 14.3 dBi at best (H), 13.3 to 13.5 (V), before the copper's loss. It asks the questions that only a built one answers (what this laminate, these slots and this jack do at 10 GHz) for the price of two small boards, while the
8720ES is here. The panel of eight is it with another splitter in front, 2.6 dB more by the table above.

**Taken for the radar: 4 x 2.** It is the C-band panel of eight shrunk: the same beam, so the same flying and the same swath, in a panel the size of a
playing card. Sixteen patches would give 2.5 dB more each way, and pay for it either with a beam 9 degrees wide, which a small
aircraft cannot hold on its track, or one 18 degrees high, which lights only half the swath from 110 m. **At 10 GHz the feed board has to
be the low-loss one**: on FR-4 the lines to eight patches lose 2.6 dB, and the panel is no better than four patches.

## The bench at 10 GHz: a network analyzer, until May 2027

The bench's own network analyzer stops at 6 GHz, its spectrum analyzer at 7.5 GHz and the software radios at 6 GHz. From
`~/lab-instrument-control/inventory.csv` and `hp/hp.md` (read 2026-12-24) and Jason's word the same day:

| instrument | reaches | what it does for this head | at hand? |
|---|---|---|---|
| **HP 8720ES network analyzer** | 50 MHz to 20.05 GHz, two ports | Return loss and port-to-port coupling of the antennas, coupling between two panels, and the lines, launches, dividers and filters of the board. A full two-port calibration with the 3.5 mm kit (85052B/D) was made on it on 2026-10-19 with `hp/hp_87xxES.py` and `vna_measure.py`, which write Touchstone files. A good load then read 41 and 46 dB down on its two ports from 8 to 20 GHz (medians; the load was the calibration's own, so that reads kindly) | **Jason: it works, and he has it until May** |
| HP 8719ES network analyzer | 50 MHz to 13.51 GHz | The same, and enough for 10.5 GHz | named in the inventory with no room: to ask |
| **Keysight FieldFox N9918B** | 30 kHz to 26.5 GHz | With its spectrum mode, the one instrument listed that shows the head's own output at 10 GHz and its harmonic at 20 to 21 GHz. Which modes this one has is to be looked at on it | **Jason: shared, and it can be used for bring-up** |
| The bench's spectrum analyzer and software radios | 7.5 and 6 GHz | The synthesizer, watched on the oscillator's half-frequency output at 5.0 to 5.25 GHz: the lock, the sweep's shape, the spurs and the noise (6 dB under what they are at 10 GHz) | yes |
| The head with the digitizer | | The receivers' noise and gain, as above | when built |

**A network analyzer measures what it drives: it does not show the head's own spectrum or power.** (Its option 089, frequency
offset, may allow more; that is to be read in its manual, not assumed.) For those there is the FieldFox for the bring-up, since it is shared and not to be counted on from day to day; and for every day, the transmitter's power
from a detector on the head itself (the C-band head reads its amplifier's own; whether the QPA0813 has one is in the data sheet
nobody has opened), and its harmonic taken on the low-pass filter's data sheet.

**What "until May" asks.** The parts of this head that only the 8720ES can measure are passive, cheap and quick to make, and none
of them needs the head: the lines and launches of its stack-up, its divider and filter lands, and the antenna panel. So they go
first, as two boards: a coupon on the head's own six layers, and the X-band panel on RO4350B. A board ordered at JLCPCB is on the
bench in two to three weeks (my estimate, not a quote), so both can be measured in February or March, with time for a second try. The head itself should be on the bench in April to have the analyzer on its ports. [TO_FETCH.md](TO_FETCH.md) has the rest.

## The coupon

*Drawn on 2026-12-29: [`xband/`](../xband/). Computed; nothing is made or measured.*

A bare board of the head's own six layers (JLC06161H-7628), 80 x 56 mm with two steps, that carries nothing but the head's 50 ohm line in four lengths and seven jacks. It answers the two numbers that nobody has published for this stack-up at 10 GHz and
that every length and every decibel of the head's layout hangs on: **how slow a wave runs on this line, and what it loses.** The plan goes by computed ones: an effective permittivity of 3.18, and 0.043 dB/mm (the 2D solver, with a loss tangent of 0.02 that is a
guess; the earlier closed-form estimate said 0.050, good to 30 %).

[![The coupon's four lines, and how two lengths of the same line between the same jacks give the line alone](images/xband/coupon.png)](images/xband/coupon.png)

**Why four lines and not one.** Whatever is plugged into the board has a jack at each end, and a jack at 10 GHz reflects and loses about as much as the line between. Nobody knows it to a tenth of a decibel. So the same jacks are measured with
two lengths of line between them. The difference is line alone, and the sum that takes it out (thru, reflect, line: Engen and Hoer, 1979) needs no knowledge of the jacks at all, only that they are alike.

| rung | edge to edge | what it is for |
|---|---|---|
| THRU | 20 mm | the two jacks with nothing between them: the planes meet in the middle |
| OPEN | 10 mm, one jack | the "reflect": any reflection will do if it is the same one, so one end serves both ports |
| THRU + 4.1 | 24.1 mm | a quarter wave more at 10.2 GHz. Counts the turns without doubt from 2.3 to 18 GHz |
| THRU + 60 | 80 mm | 2.6 dB more: a jack that repeats to 0.1 dB then costs 4 % of the loss |

**The jack is Amphenol's 901-10510-2**, with a pin of 0.25 mm on a line of 0.32 (the C-band head's has 0.76). Solved in 3D from its coax to the line ([`xband/sim/launch.py`](../xband/sim/launch.py)), from the maker's drawing:

| | return loss at 5.8, 10, 10.5, 15 GHz |
|---|---|
| as drawn: the line straight to 0.2 mm from the edge, solid ground under it | 27, 27, 26, 22 dB |
| finest mesh | 26, 25, 24, 21 |
| the pin at the ends of its tolerance (0.51 and 1.01 mm long) | 27, 26 to 27, 25 to 26, 21 |
| an opening in the plane under the pin, 0.9 x 0.8 mm | 25, 23, 23, 19 |
| the line narrowed to 0.22 mm under the pin | 24, 23, 22, 19 |

The plain one is the best, so the plain one is drawn. The jack's own inside comes on top: its maker allows 19 dB at 10.5 GHz (VSWR 1.26). *The head takes the same launch.*

**Rehearsed before it is built** ([`xband/sim/rungs.py`](../xband/sim/rungs.py)). The rungs were solved whole, jack to jack, and what the analyzer would read of them was put through the same sum as the real files will be. The first
rehearsal went wrong at 9 to 10 GHz: from the two short rungs the sum read anything from 0.003 to 0.087 dB/mm where 0.030 had been put in. The strip of board beside the line's fence was a duct for waves of its own, from 8 GHz up. In part that was
the model's fault (it had lost the vias at the board's edge between two mesh lines), but the drawing itself had room for the same from 14 GHz. So the board got a second row of ground vias, at 3.5 mm from each line as well as 6, 3 mm apart. **The head
needs the same: at 10 GHz no strip of ground wider than some 3 mm without a via.** With them:

| put in, and found again | 5 GHz | 8 | 10 | 10.5 | 12.4 |
|---|---|---|---|---|---|
| from the 4.1 mm longer rung, dB/mm (put in: 0.0296) | 0.0297 | 0.0296 | 0.0299 | 0.0290 | not to be read: the jack rings here |
| effective permittivity (in this mesh 3.157 at 5 GHz) | 3.157 | 3.162 | 3.164 | 3.164 | |
| from the 60 mm longer rung, dB/mm (put in: 0.0296) | 0.0297 | 0.0298 | 0.0299 | 0.0299 | 0.0310 |
| effective permittivity | 3.157 | 3.162 | 3.167 | 3.168 | 3.171 |

(Put in is the dielectrics' loss alone; the solver's copper has none.) The ring at 12.4 GHz is each jack's own, 0.3 dB of it, the same in every rung.
So in the band the sum finds the loss to 1 % and the permittivity to 0.01, before the bench adds its own errors: a jack that repeats to 0.1 dB costs 4 % of the loss.

**A fault that the script's own test had passed.** Where the 60 mm are a whole number of half waves (every 1.4 GHz) the line's two eigenvalues differ only in that one shrinks and the other grows. The script told them apart by phase, took the wrong one there, and
gave a loss below nothing; its test looked at the middle value of a band and saw none of it. The picture showed it at once. It goes by size as well now, and the test asks every frequency by itself.

**What it will not say.** The divider and the filters' lands are not on it: their shapes hang on the permittivity that this board measures. They come on a second coupon, while the analyzer is still here.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/gen/board.py               the board from xband/gen/coupon.py's numbers, KiCad's rules, the plotted copper against the solver's (prove: seven planted faults)
    $PY xband/mfg/make_release.py        the order's zip and notes (prove: seven more; --stale)
    $PY xband/measure/trl.py FOLDER      what the measurement says; test: on made-up jacks, with noise and planted faults

**To do with it**: seven jacks to a board ($6.22 each, on the lab list), then an hour at the 8720ES with the 3.5 mm kit.
## What others built

From the survey's second half ([reference/XBAND_PRIOR_ART.md](reference/XBAND_PRIOR_ART.md)). **No hobby-built X-band drone SAR on a
circuit board was found.** Two radars have flown nearly this waveform: TU Delft's demonstrator of 2005 (10 GHz, 520 MHz in 1 ms, on a
motor glider) and ImSAR's NanoSAR-B (10.0 to 10.5 GHz, 1 ms, 1 W, under a kilogram). The nearest drone radar in kind is UPC's ARBRES-X:
four 2 by 2 patch arrays of 36 by 42 degrees, two sending with the polarization switched each sweep and two receiving, 30 dBm, a
triangular sweep, an octocopter at 50 to 150 m: this plan with a quarter of the bandwidth. What they report that bears on ours:

- **Nobody states a measured isolation between X-band antennas on a drone.** One 35 GHz radar gives 52 dB; a 24 GHz paper measured 55 dB
  with the two boards back to back and about 27 dB side by side in one plane. An amateur's 10 GHz radar was "limited by the unwanted
  crosstalk between the transmitting and receiving antennas" at +15 dBm. The 56 dB this plan asks for will not come from two panels
  laid side by side: it has to be designed ([ANTENNA.md](ANTENNA.md)).
- **FR-4 at 10 GHz has been measured**: 0.31 dB/cm on 0.76 mm by a laminate maker, against 0.07 for a low-loss one. This plan's
  estimates (0.38 dB/cm on 0.8 mm, 0.5 on the head's thin outer layer) are on the careful side of that.
- **FR-4 moves.** A builder's printed filters all shifted when the board house changed laminate. So no printed filters here: bought
  ones, and a printed divider only because it is broad.
- **Planes must be tied.** A four-layer board whose planes were not stitched by vias had "several large suckouts, especially one at
  about 10.35 GHz which would not tune". The head's via fences along every RF line matter more here.
- **Jacks**: cheap SMA jacks were "at least 1 dB worse at 10 GHz".

## What comes next, in order

Changed on 2026-12-24 by two things Jason said (Prompt 8): no evaluation board, and the 8720ES only until May.

1. **The X-band panel and a coupon of the head's stack-up, for the 8720ES while it is here.** Both are drawn, solved and have their order's
   files (2026-12-29): [`antenna/mfg/release/`](../antenna/mfg/release/), [`xband/mfg/release/`](../xband/mfg/release/); order them with the C-band panels. The coupon carries the line and the jack alone ([below](#the-coupon)).
   **The divider and the lands of both filters are not on it**: their shapes hang on the permittivity that it measures, so they are drawn after it, on a second one, while the analyzer is still here.
2. ~~Jason opens the QPA0813's data sheet~~ Done 2026-12-24, and read: the transmitter section above. It adds a -5 V rail, a drain
   switch and an inverted enable to the schematic.
3. `sim/pll_sweep.py` and `sim/level_plan.py` given X-band tables properly (today's figures come from the C-band scripts with numbers
   swapped in a session), then the loop's values, the retrace and the levels.
4. The field solves: the divider and the filters' lands (the line and the launch are done, [below](#the-coupon)).
5. Stock and price by script for every part named here, on the day the schematic begins.
6. `xhead/gen/circuit.py`, begun from the C-band head's: the header, power, clock, housekeeping and baseband blocks carry over nearly
   whole. The receiver's pads and rails take either chip (above), and its noise is the first thing the first board measures.
7. The two questions for ARRL, and a licence search at the flying site ([TO_FETCH.md](TO_FETCH.md)): before anything radiates, not
   before the design.

**The C-band head is still built first**: it is laid out and passes its gates, and its bring-up answers four things this plan
guesses at: the reference's real noise, the leakage between two real antennas, how well the loop model predicts, and whether the
stack sheds its heat. What moved ahead is only the passive X-band hardware, because of the analyzer.
