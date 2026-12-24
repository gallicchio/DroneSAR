# DroneSAR-X: the X-band head, begun

**A plan, begun 2026-12-24 on Jason's word ("Start the X band design and antennas too"). No part is chosen for good, no schematic is
drawn, nothing is ordered.** Every number is computed or read from a data sheet, and says which; nothing is measured. What two surveys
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
gives 2 dB back (an estimate). At 1000 m the ground itself is at about -23 dB, so there are still 9 dB over the noise for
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
| the driver | to +18 dBm | AVA-183A+: 14 dB, 5 V 131 mA, 253 at JLCPCB at $8 | single supply, bias tee inside; it also isolates the oscillator from the amplifier's switching |
| the amplifier | 22 to 26 dBm | **QPA0813, if its data sheet bears out its page**: 8 to 11 GHz, saturates at 28.5 dBm with 50 % efficiency, 5 V 140 mA at rest, an enable pin | see below |
| the low-pass | -0.4 dB | LFCW-143+: 36 to 38 dB at 20 to 21 GHz | a saturated amplifier's second harmonic is only 20 dB down |
| the switch | -1.2 dB | ADRF5040: four ways, to 12 GHz, 27 dBm switched hot, 613 at JLCPCB | the only four-way switch found with the power; it wants -3.3 V at 0.02 mA |
| the jack | **20 to 24 dBm** | | as the C-band head |

**The amplifier is chosen by the review's rule, not by habit.** A sweep has a constant envelope, so the amplifier may saturate, and a
saturated one wastes half its supply where a linear one wastes nine tenths. The C-band head got a linear 1 W part because Forstén's
had one, and pays 2.3 to 2.8 W of heat for 0.1 to 0.25 W. The QPA0813's page says 28.5 dBm at 50 %: about 1.3 W in at full power,
and at 24 dBm perhaps 1 W (its curves are needed). **Nobody has opened its data sheet**: the maker's site refused the survey's tools, and
the sheet is marked preliminary ([TO_FETCH.md](TO_FETCH.md)). Unknown until then: whether it needs a negative gate voltage, how fast
its enable is, its land. The fallback that is documented is the HMC1082LP4E: 26 dBm saturated at 26 %, 5 V 220 mA, a negative gate,
$104 at DigiKey (474) and 4 at JLCPCB.

**A negative supply.** The switch needs -3.3 V at 20 uA, and so will the calibration chopper and perhaps the amplifier's gate. The C-band
head has none. The current is so small that a charge pump followed by 10 kohm and 10 uF (a 1.6 Hz corner) leaves nothing of its
switching, but it is one more thing that switches on a receiver's board, and its clock has to stay out of 50 kHz to 5.6 MHz.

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
  expect it to be fine, and no number. **An evaluation board on the bench, its output looked at from 50 kHz to 5 MHz, settles it before
  a board is laid out.**
- **10.0 GHz is the bottom of its band.** Its curves begin there, with 11 to 12 dB of gain and 23 to 25 dB of image rejection, and show
  no cliff; below 10.0 GHz there is no curve at all. The HMC908A (9 to 12 GHz, the same kind of part, and the only one whose sheet shows
  the outputs flat from 1 Hz) would sit in the middle of its band, and has no stock anywhere before April 2027.
- **Its outputs are single-ended and must not carry more than 3 mA of DC**, so the first baseband stage differs from the C-band
  head's: capacitors, then a single-ended amplifier that makes the pair.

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

**Taken: 4 x 2.** It is the C-band panel of eight shrunk: the same beam, so the same flying and the same swath, in a panel the size of a
playing card. Sixteen patches would give 2.5 dB more each way, and pay for it either with a beam 9 degrees wide, which a small
aircraft cannot hold on its track, or one 18 degrees high, which lights only half the swath from 110 m. **At 10 GHz the feed board has to
be the low-loss one**: on FR-4 the lines to eight patches lose 2.6 dB, and the panel is no better than four patches.

## What the bench cannot yet do

The vector network analyzer stops at 6 GHz, the spectrum analyzer at 7 GHz, the software radios at 6 GHz. An X-band head needs, to be
brought up as the C-band one is: something that shows a spectrum at 10 to 10.5 GHz and at 20 to 21 GHz, a power reading at 10 GHz, and a
return-loss measurement of the antennas. `~/lab-instrument-control` lists an 8720ES network analyzer to 20 GHz, which would do the
antennas, the filters and the lines if it is at hand. The synthesizer can be watched at half frequency, on the oscillator's own
second output, with what the bench has now. A list for Jason is in [TO_FETCH.md](TO_FETCH.md).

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

1. **Jason opens the QPA0813's data sheet** and puts it in `datasheets/`: the amplifier's block waits for it.
2. The two questions for ARRL, and a licence search at the flying site ([TO_FETCH.md](TO_FETCH.md)).
3. An HMC1113 evaluation board, or two chips on a scrap board, for the noise below 5 MHz. Without it the receiver is a hope.
4. `sim/pll_sweep.py` and `sim/level_plan.py` given X-band tables properly (today's figures come from the C-band scripts with numbers
   swapped in a session), then the loop's values, the retrace and the levels.
5. The field solves: line, launch, divider, filter lands.
6. Stock and price by script for every part named here, on the day the schematic begins.
7. Only then `xhead/gen/circuit.py`, begun from the C-band head's: the header, power, clock, housekeeping and baseband blocks carry over nearly
   whole.

**The C-band head is built and measured first.** Its bring-up answers four things this plan guesses at: the reference's real noise, the
leakage between two real antennas, how well the loop model predicts, and whether the stack sheds its heat.
