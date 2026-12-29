# The system's numbers, and the choices they settled

Everything here is **computed**, from data sheets' typical values, by four scripts that print the full tables:

    python3 sim/level_plan.py                                       levels, noise, leakage, the baseband's filters
    python3 sim/if_stability.py                                     do the baseband amplifiers oscillate?
    python sim/pll_sweep.py --plot                                  the sweeping loop (needs numpy, scipy, matplotlib)
    python sim/image.py                                             raw data, and the image it makes (needs numpy, matplotlib)

Nothing is measured. Change a script, not a number on this page.

## What the radar does with frequency

The transmitter sweeps from 5655 to 5920 MHz in 1 ms. An echo from a target at range R arrives 2R/c late, so it is a copy of the sweep a
little behind. Multiply it by the sweep being sent now, and what is left is the difference: a steady tone, 1.77 kHz for every metre. A
kilometre is 1.77 MHz. That is why the "receiver" after the mixer is an audio-like chain and the converters can be slow.

## The sweeping loop

The part is LMX2491 with an HMC431LP4E oscillator and an active loop filter ([images/pll_sweep.png](images/pll_sweep.png),
[images/pll_noise.png](images/pll_noise.png)).

| | |
|---|---|
| loop bandwidth, over the sweep | 334 to 252 kHz (the oscillator's slope falls from 121 to 94 MHz/V) |
| phase margin | 68 degrees |
| settled to 10 kHz after the sweep's corner | 7 us |
| error left in the used sweep | 0.03 kHz rms |
| highest false echo that error makes | -77 dBc at 300 m, -63 dBc at 1500 m |
| phase noise at 100 kHz, 1 MHz, 3 MHz | -103, -115, -125 dBc/Hz with the clock at its data sheet's limit (-105, -117, -125 with the clock first assumed). At 3 MHz the fractional modulator's own noise, -128, is the largest part; it joined the model on 2026-12-24 |
| lowest frequency in the retrace, start at 5655 MHz | 5651.5 MHz in the 31.25 us that the driver sets (5651.4 in 30); 5647.7, out of the band, if 15 us |
| tuning voltage, -40 to +85 C | 2.27 to 5.49 V |

**Why an op amp.** The last line is the reason: the oscillator needs 5.5 V hot, and the charge pump, on 5 V, stops short of that. The op amp
on 9 V makes the voltage, and the pump works into a node that never moves, which also keeps its up and down currents matched.

**Why a separate oscillator.** Synthesizers with the oscillator inside (LMX2594 and its kind) switch between dozens of narrow tuning bands.
A 265 MHz sweep would cross several, each with a recalibration and a jump in phase in the middle of the sweep.

## Spurs where the sweep crosses 5700, 5800 and 5900 MHz

A fractional-N synthesizer makes a spur at the distance between its oscillator and the nearest whole multiple of its phase-detector
frequency (100 MHz here). In a sweep that distance falls to zero and grows again at each crossing: a burst of phase modulation a few
microseconds long, at the same three places in every sweep. Forstén met it with this same part: lines in his Doppler spectrum and a false
target, cured with a loop of 60 kHz. Ours is 290 kHz, and until the review of 2026-12-24 nothing here had asked what that costs.
`sim/boundary_spurs.py` does. **The spur's level inside the loop is assumed** (-40 dBc; the data sheet gives none; step 4b of
[BRINGUP.md](BRINGUP.md) measures it), and every figure below moves dB for dB with it.

| loop | bandwidth | settles after the corner | beside each echo, worst bin | on the leakage, one bin near 1 km | against one sweep's noise |
|---|---|---|---|---|---|
| as drawn | 287 kHz | 7 us | -77 dBc | -153 dBm | 14 dB under |
| half as wide (R302 300 ohm, C302 18 nF, C303 330 pF) | 139 kHz | 16 us | -79 dBc | -162 dBm | 23 dB under |
| a fifth as wide, his cure | 56 kHz | not within our 100 us | | | |

- **Beside an echo it does not matter**: 54 dB less energy than the echo, spread over hundreds of metres.
- **On the transmitter's own leakage it does**, though one sweep hides it. The leakage is some 100 dB stronger than an echo, the burst
  is the same in every sweep, and so along a pass it adds up as an echo does (36 dB at 1 km) while noise does not: some 20 dB over the
  image's noise, as lines at one Doppler frequency across every range. That is what he saw.
- **Where the lines fall is arithmetic.** Locked, the oscillator's phase against the grid of 100 MHz multiples moves on each cycle by the
  fraction then in the registers. Summed over one period from trigger to trigger, what is left over after whole turns is how far the
  burst's phase has moved by the next sweep. With the start at 5655.000 MHz and a period of 1100 us it is 0.378 of a turn: lines at
  111 Hz either side of zero in each polarization. **With the start at 5654.2160 or 5657.3410 MHz it is nothing or a half** (if the synthesizer makes a step in the tick that counts
  it; if one tick later, at 5653.6502 or 5656.7752 MHz: the data sheet does not say, and the bench decides, [BRINGUP.md](BRINGUP.md) step 9b), the burst
  is identical in every sweep of one polarization, and it sits at 0 Hz with the leakage, where taking the mean sweep away removes both.
- So the wide loop stays, the firmware chooses its start frequency by this sum, and the bench checks it (step 9b). The narrower loop
  is three values on the board if the spur turns out stronger than -30 dBc. The trigger must come from the head's own clock, or none
  of this holds.
- The harmonics of the 50 MHz clock that reach the receivers by any other way (5750 and 5850 MHz too) keep the same phase rule, because
  the period is an even number of cycles.

## The levels

| point | level |
|---|---|
| oscillator | +2 dBm |
| after the 6 dB pad and the buffer | +17.5 dBm, where the buffer begins to compress at the top of the sweep. That only steadies the level |
| into the synthesizer's own input | +1.9 dBm by this plan, +0.6 at the top of the sweep with the buffer's own curve (`sim/tolerance.py`); it takes -5 to +5. R501 is 91 ohm since 2026-12-28 (115 before, 1.3 dB less): it centres the parts' spread in that window |
| to the transmitter, after the first splitter | +9.2 dBm |
| at each mixer's oscillator input | +2 dBm (specified at 0) |
| at the antenna jack, attenuator at 0, 4, 8 and 31.75 dB | 0.57 W, 236 mW, 94 mW, 0.4 mW. **A typical board at the bottom of the sweep**: the buffer's gain falls 0.9 dB to the top, and boards differ by more (`sim/tolerance.py`: 18 to 26 dBm at 4 dB for 90 of 100), so each board's setting comes from its own measurement |

| receiver, jack to mixer output | |
|---|---|
| gain | 25.4 dB, then 28.5 dB at baseband |
| noise figure | 2.9 dB; 3.8 beside strong leakage |
| what the second board adds, its driver and its converter | 0.2 dB |

**Leakage rules the design**, not echoes. The strongest echo listed, a large building at 150 m, reaches 26 dB under the converter's full
scale (until 2026-12-28 this page said 15: the sum had left out the second board's gain of a quarter). That is with 100 mW sent from the panels as they came out, 13.9 dBi; the plan's table reaches the same with 28 dBm and
10 dBi; at 250 mW it is 22 dB. The transmitter heard directly, 57 dB down across the gap as computed for our panels, arrives 21 dB over that building, and 28 dB over it if the gap were worth only 50:

- It must not overload the mixer. With 28 dBm sent and 50 dB between the antennas it is 11 dB under, and the isolation could fall to 42 dB before it came within 3 dB.
- It must not reach the baseband gain. It beats at about 1 kHz, and two high-pass filters near 90 kHz take 73 dB off it.
- It raises the noise, in two ways that both grow with power: the demodulator is noisier beside a strong signal (its data sheet's figure 40),
  and the leakage brings the oscillator's phase noise with it. Sent and heard 5 ns apart, most of that noise cancels in the mixer. What is left
  (`sim/level_plan.py`, corrected by the review of 2026-12-24):

  | at the transmit jack | receiver alone | with the leakage's noise, 3 ns late | 5 ns | 10 ns |
  |---|---|---|---|---|
  | 20 dBm | 3.2 dB | 3.7 dB | 4.6 dB | 7.2 dB |
  | 24 dBm | 3.6 dB | 4.8 dB | 6.3 dB | 10.1 dB |
  | 28 dBm | 4.2 dB | 6.5 dB | 8.8 dB | 13.5 dB |

  **So: short antenna leads; isolation of the power in dBm plus 32 dB, not a flat 50; and from 24 to 28 dBm the 4 dB of power buy 1.5 dB of
  image** if the antennas are 50 dB apart, and 2.9 dB at the 57 that are computed for ours. The noise that matters is 0.3 to 3 MHz from the carrier, weighted by the square of that distance, which argues for a narrower loop
  than the one drawn: 110 kHz (R302 240 ohm, C302 33 nF, C303 680 pF, C304 1 nF) gives -122 dBc/Hz at 1 MHz against -115 and settles in
  35 us, a reviewer's figures from this model, to be decided on the bench with the spur measurement of step 4b.
- **One of I or Q carries the noise of both sidebands**, 3 dB more than the single-sideband sum that the first version of the level plan
  printed: 495 nV/rtHz across a pair at the header, not 324. Together, as I + jQ, the two sidebands separate again, which is why this
  receiver has no image noise. The gain from jack to header is 54.8 dB (the demodulator's 5.8 dB is into 450 ohm; here it is nearly unloaded).

## The baseband amplifiers' stability

`sim/if_stability.py`, a step of the build. The 5.6 pF across each feedback resistor makes the low-pass, and by itself it also makes this
amplifier an oscillator: near 765 MHz the signal comes round the loop upside down and 4.6 dB larger than it left. 10 pF between the two inputs
sends less of it back up there. With them the margin is 93 degrees, and the echoes change by less than 0.1 dB. The independent review of the
schematic found this; the first drawing did not have them.

## From sweeps to an image

`sim/image.py` makes the samples the radar would record over a small scene 300 m away, three corner reflectors and the letters SAR in points
of 0.1 m2, and focuses them by backprojection. Reading it is the shortest way to see how the radar works.

![The simulated image, with the track known exactly and with 1 cm of error](images/image_sim.png)

| 100 mW, 10 dBi antennas, 16 m of track | simulated | by formula |
|---|---|---|
| resolution along the track | 0.69 m | 0.70 m |
| resolution across, on the ground | 0.88 m | 0.88 m |
| a 30 cm corner reflector over the noise | 63.0 dB | 62.8 dB |

**The right half is the lesson**: the same samples, with the drone believed to be 1 cm rms from where it was. The peak falls by only 1.3 dB,
but every target smears for metres along the track. That is satellite positioning at its best, so autofocus is a part of this radar and not a
refinement.

**The same samples through torchbp**, Forstén's library, with its autofocus (`sim/torchbp_check.py`, 2026-12-24):

![The same scene focused by torchbp: track known, track wrong, and mended by its autofocus](images/torchbp_sim.png)

| | |
|---|---|
| his picture against ours, both with the true track | correlation 0.997 |
| brightest corner reflector with 1 cm rms of track error | -1.3 dB |
| the same after his autofocus | -0.1 dB |
| the track's error, its straight-line part taken out | 5.0 mm before, 0.8 mm after |

- **Everything has moved half a metre along the track in the third picture.** A track that slips steadily moves the whole scene and blurs nothing, so no autofocus can see it. Where things
  *are* has to come from satellites; how sharp they are comes from the data.
- **The estimator matters.** torchbp's default left this track as it was. With `estimator="wls"`, which weighs each target by how clean it is, it works.
- **Where the track comes from was tried on 2026-12-29** ([`processing/`](../processing/README.md#the-drones-path)): a model of a flight in wind, the receiver and the motion sensor give 0.9 mm with a base station and 6 mm without; our own autofocus then ends at 0.2 to 0.5 mm where
  something stands out on the ground, and has nothing to go by over bare grass. So the base station comes along, and a few reflectors.
- It ran on a processor in seconds. The graphics card is for real flights: a strip of 250 m by 1 km at 0.3 m has 16 times the sweeps and 120 times the points.

Both leave out ground clutter, the antennas' pattern, phase noise, leakage and the filters' own phase. Real ground has few such clean points, so this is the easy case.

## The choices of PLAN.md section 5, settled

| choice | settled as | because |
|---|---|---|
| Where the mixers' oscillator is tapped | **before the power amplifier** | The receivers work with the transmitter off, and the attenuator sets the power without starving the mixers. The amplifier's own ripple is measured by the calibration path instead of cancelling |
| How much amplifier | QPA9501, 0.1 to 0.25 W in use, 0.6 W there | Its price is $7. The power is a setting |
| Layers | **six**, BenchRF's stack | Its 50 ohm line and its end launch are solved to 6 GHz already |
| Shield cans | **three Laird frames, soldered by hand**: transmitter, synthesizer, both receivers together | JLCPCB has none. The sizes are the largest whose first resonance is over the band: `sim/can_modes.py` |
| Blanking | PA_EN, one line, timed by the FPGA | Off outside the linear sweep |

Three more came up on the way:

- **The clock is on the head, not on the digitizer** (PLAN.md had it the other way). The synthesizer multiplies its clock's noise by 116
  and the converters by nothing, so it sits on the synthesizer's board and the digitizer gets a copy.
- **One low-noise amplifier per receiver, not two.** One with 21.6 dB already sets the noise figure. A second would bring the leakage 22 dB
  nearer the mixer's limit.
- **The calibration path is chopped.** With its chips and filters it is some 2 ns long (an estimate from before the layout; its longest piece of copper as laid, 83 mm, is
  0.5 ns of that), which is a beat of 530 Hz: the same high-pass filters that stop the leakage would take 89 dB off it, and more if it is shorter. A switch that takes 0.1 us chops it at some 500 kHz, which puts it in the middle of the echoes' band.

## What is assumed

- The crystal oscillator's phase noise. Its data sheet gives one number, on a page that is a picture and was misread as giving none:
  0.7 ps of jitter at most, 12 kHz to 20 MHz, which is -149 dBc/Hz if it is flat. The loop model now uses that limit (it was -155, a
  guess); -145 dBc/Hz at 10 kHz is still a guess. It counts for more than the synthesizer's own noise from 10 kHz to 3 MHz, so it is the
  first thing to measure, and a quieter oscillator on the same pads is the first thing to change.
- The synthesizer's best noise figure is quoted for clock edges of 3 V/ns. Ours may be as slow as 0.4 by the oscillator's limits. Measure with
  the clock doubler on and off.
- The switches' losses at 5.8 GHz are read off curves, and so are the gain and phase in the stability check (about 1 dB, 3 degrees).
- The 5 V receive supply carries 0.82 A typical of the 1 A its regulator guarantees, perhaps 0.9 at worst: measure it on the first board.
- 50 dB between transmit and receive antennas is what these sums assume. Our two panels, solved whole with the pod and its fence round them, have 57 dB from V to V, 55.5 with the aircraft above them, and 63 or more the other ways
  ([MECHANICS.md](MECHANICS.md)): computed.
- **Harmonics of 50 MHz fall in the band** (5700, 5750, 5800, 5850, 5900 MHz). The sweep crosses each in microseconds: a short blip at five
  known times in every sweep. How large is not known; what they do and how the firmware disarms them is the section above on spurs.
