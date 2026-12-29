# From a recording to an image (`processing/`)

Stage 4b of [`PLAN.md`](../PLAN.md): a reader that takes the recorder's file and a track and gives the image that the tutorial makes; and with it a twin, the
tutorial's farm passed through a model of the signal chain as designed and written out as a recording, packet for packet. The stage is done when "the tutorial's
simulated farm, written out in the recorder's own format, comes back as the tutorial's image". It does: `python3 processing/test_roundtrip.py`.

**Everything here is simulated.** No head, no digitizer and no antenna exists; the chain's numbers are data sheets' typical values and the repository's own
estimates, each named with the script it comes from. Nothing here has met a real recording.

![The farm focused from ideal samples and from what the modelled circuit records, and one sweep at the converter by frequency](../docs/images/twin.png)

Left: the tutorial's farm at 300 m, V sent and V received, focused from ideal samples and from the recording that the modelled circuit writes; one grey scale.
Right: why the second is as good as the first. One sweep at the converter, in dB under its full scale. The transmitter's leakage arrives 62 dB over the farm's
brightest range cell and 5 dB under full scale, but it beats near 1 kHz, where the baseband's two high-passes take 73 dB off; the echoes beat at 0.5 MHz (300 m)
to 1.8 MHz (1 km), where the gain is level. At 1 km all the farm's echoes together are 0.7 of the converter's steps rms, under the noise in every sample, and
still make an image ([`twin_cases.png`](../docs/images/twin_cases.png)): the receiver's noise is larger than a step, so nothing is lost in the rounding, and 12
million samples are added in step.

![The same farm through the modelled circuit, eight ways](../docs/images/twin_cases.png)

## The files

| file | what it does |
|---|---|
| `chain.py` | The chain's numbers from the antenna jack to the recording, every one taken from the script that owns it (`sim/level_plan.py`, `sim/digitizer_frontend.py`, `sim/pll_sweep.py`, `gateware/dsp/ddc_design.py`, `firmware/dronesar_head/lmx2491.py`) or from a page (`antenna/PANEL_NUMBERS.md`, `docs/MECHANICS.md`), and the chain's response at any frequency. Run it for a table |
| `reader.py` | A recording into sweeps with their polarization, time and place, and each sweep into echoes by distance. The packets are taken apart by `firmware/dronesar_rec/stream.py` and by nothing else |
| `focus.py` | The command: a recording and a track into an image file. The adding up is `tutorial/radar.py`'s `focus` |
| `twin.py` | The farm through the modelled chain, at the converter's 50 MS/s, into a recording. The FPGA's arithmetic is `gateware/dsp/ddc_design.py`'s `ddc`, which `gateware/test/test_ddc.py` holds against the Verilog; the file is written by the recorder's own `Disk` (`firmware/dronesar_rec/record.py`) |
| `test_roundtrip.py` | Stage 4b's test, with seven planted faults that it must find (a minute) |
| `compare.py` | Eight cases (300 m and 1 km, 100 and 250 mW, the panels as computed and only 45 dB apart), each focused and measured against the ideal image (25 min) |
| `checks.py` | The assumptions, one by one, each with a number (4 min after `compare.py` has run, or one by name) |
| `fig_twin.py` | The two pictures, with `tutorial/draw.py`'s colours and letters |
| `results/` | What the last runs gave: `cases.md`, `cases.json`, `checks.json` |
| `build/` | Scratch: recordings (205 MB each), images, the compiler's cache. git ignores it; `PROCESSING_BUILD` puts it elsewhere |

## The commands

    python3 processing/test_roundtrip.py                 does the farm come back as the tutorial's image? And are seven planted faults found? (a minute; a minute and a half the first time)
    python3 processing/twin.py [300 20 57] [quiet]       a recording of the farm: distance of its middle in m, dBm at the jack, dB between the panels (57: as computed for
                                                         each pair of jacks); quiet: nothing in front of the radar. -> processing/build/farm300_20dBm_57dB.rec and .rec.track (1 min, 205 MB)
    python3 processing/reader.py RECORDING               what is in a recording: sweeps, polarizations, losses, pulses, sentences
    python3 processing/focus.py RECORDING TRACK IMAGE.npz [across=279.106] [sweep=plan|registers] [fill=1] [profiles=FILE.npz] [png]
                                                         the image (20 s for the farm). Its top says the rest
    python3 processing/compare.py                        the eight cases -> results/cases.md (25 min the first time; then it only measures)
    python3 processing/checks.py [NAME ...]              tones ddc verilog stopgo filters droop transient quantize clutter iq lost jitter slope -> results/checks.json
    python3 processing/chain.py                          the chain's numbers, and what each distance meets on its way
    python3 processing/fig_twin.py [cases]               docs/images/twin.png (twin_cases.png), from compare.py's images

They need numpy, scipy, numba and matplotlib (`python3` here has them; the `em` environment has no numba). `checks.py verilog` needs iverilog.

## How a recording becomes an image

1. **Packets** (`reader.Recording`). `stream.packets` reads the file, `stream.sweeps` puts 21 packets together into a sweep of 3360 samples for each receiver
   and leaves out a sweep with a packet missing; `stream.records` gives the log: the GNSS receiver's pulses, its sentences, the motion sensor.
2. **Which polarization** was sent: bits 7:6 of a packet's flags, the transmit switch (1 is H, 2 is V, `dronesar_head.ctrl.ANTENNA`).
3. **When.** Triggers are counted by the head's 50 MHz clock. The receiver's pulse comes each second and is logged with that clock's count; the sentence that
   follows a pulse names its second. A trigger's time is counted between the two pulses about it, so the clock's own error (2 parts in a million in the twin)
   does not matter.
4. **Where.** The track is a text file, `seconds x y z`, from whatever knows the aircraft's path; a cubic spline gives the place at any time. **The place that
   counts is that of the sweep's middle**, 500 us after the trigger, where the frequency passes the 5787.5 MHz that the focusing counts phases at.
5. **Echoes by distance** (`reader.compress`). Four things are undone, each known and none fitted: the FPGA's oscillator (1.667 MHz), its filters' delay
   (`stream.DELAY`, 218.5 clocks), the time from the trigger to the sweep's middle, and the chain's gain and phase at each distance's own frequency
   (`chain.counts`), so that what comes out is in root-watts at the antenna jack. **Of a sweep's 1000 us, 970 are used**: the 20 us of lead-in and half the
   filters' length (4.65 us) at each end are left off. A Hann window, and a transform whose bins are those `tutorial/radar.py` expects.
6. **Missing sweeps** (`reader.mend`). A single sweep lost with a packet is put back as the mean of its two neighbours.
7. **The image.** `tutorial/radar.py`'s `focus`: for every point of the ground, each sweep's echo at that point's distance, its phase turned back, added up.

There is no autofocus here and no use of the motion sensor: a real flight's image will be as sharp as the track it is given.

## The twin: what the model holds

A sweep is worked out as 55,000 samples at 50 MS/s, one whole period from trigger to trigger, for each receiver.

| step | what | the number | whose it is |
|---|---|---|---|
| echoes | the tutorial's farm, 142,415 scatterers, by its own arithmetic; carried on 50 us beyond each end of the sweep | 100 mW, 13.9 and 13.4 dBi | `tutorial/radar.py` (`farm`, `_tones`) |
| the leads | both antenna leads with their plugs | 0.25 dB each | `docs/MECHANICS.md`, an estimate |
| leakage | the sending panel heard by the receiving one: a tone at the sweep's slope times its delay | 75 dB (H to H), 56.9 dB (V to V), 70 and 74 dB crossed; 5 ns late, so 1.3 kHz | `antenna/PANEL_NUMBERS.md` (the pod solved whole); the delay is an estimate |
| its switching | the amplifier comes on 12 us before the trigger with the attenuator at 31.75 dB, the attenuator goes to its setting at -8 us, back at +1003 us, off at +1006 us | edges of 1 and 1.6 us, estimates | `gateware/README.md` |
| phase noise | the synthesizer's, on the leakage and on the echoes, less what cancels because the mixer's own input carries it too: 4 sin^2(pi f tau) | -109 dBc/Hz at 530 kHz, -120 at 1.77 MHz | `sim/pll_sweep.py`, the loop as drawn |
| I/Q error | a mirror image of everything at minus its frequency | 0.07 dB, 1.25 degrees: 38.7 dB down | ADL5380's data sheet, typical |
| receiver | gain and noise to the demodulator's output; the demodulator is noisier beside strong leakage | 26.3 dB; 2.9 dB, rising | `sim/level_plan.py` |
| baseband | a high-pass, 29.3 dB, a low-pass pole; the amplifier's own noise; its rails as a plain limit | 90.9 kHz; 5.57 MHz; 4.6 V between the legs | `head/gen/circuit.py`, `sim/level_plan.py`, `docs/HEAD_INTERFACE.md` |
| digitizer | the second high-pass, a gain of a quarter, the coil and capacitor before the converter; the driver's noise | 84 kHz; 0.2245 | `sim/digitizer_frontend.py` |
| converter | noise, offset, rounding to 14 bits, its range | 74.3 dBFS; 0.1 % of the span; 122 uV a step, full at -32.6 dBm at the jack | AD9251's data sheet, typical |
| FPGA | times the 1.667 MHz oscillator, CIC by 5, 90 taps by 3, 16 bits | whole-number arithmetic | `gateware/dsp/ddc_design.py`, bit for bit `gateware/rtl/ddc.v` |
| packets | 21 of 1344 bytes a sweep with their headers; the log's pulses and sentences between them | | `firmware/dronesar_rec/stream.py`, `gateware/rtl/pkt_samples.v`, `pkt_log.v` |
| file | through the recorder's writer | | `firmware/dronesar_rec/record.py` (`Disk`) |

## What was found

All of it computed, on this model; the numbers are in [`results/cases.md`](results/cases.md) and `results/checks.json`, the ranking and what to do about each in
[`docs/reviews/2026-12-28-chain.md`](../docs/reviews/2026-12-28-chain.md).

**The farm comes back as the tutorial's image.** At 300 m and 100 mW the two images' sizes agree to 0.9995, the corner reflector is 0.5 dB smaller (the two
antenna leads, which the tutorial does not have) and its phase 0.04 degrees off. The image's noise lies 36 dB under the grass; the tutorial drew 35, because it
takes a noise figure of 4.6 dB and the chain computes 3.4.

| farm at | at the jack | between the panels | grass over the image's noise, HH and VV | noise figure, all in | the leakage's share of the noise | a converter over its range |
|---|---|---|---|---|---|---|
| 300 m | 100 mW | as computed: 75 dB (HH), 57 dB (VV) | 35.6, 36.1 dB | 3.4, 3.6 dB | under 1 %, 6 % | never |
| 300 m | 250 mW | as computed | 39.6, 39.7 dB | 3.4, 4.1 dB | under 1 %, 16 % | never |
| 300 m | 100 mW | 45 dB | 32.2, 33.0 dB | 6.8 dB | 55 % | after every sweep, not within one |
| 300 m | 250 mW | 45 dB | 33.7, 34.5 dB | 9.3 dB | 75 % | after every sweep, not within one |
| 1 km | 100 mW | as computed | 19.3, 20.2 dB | 3.3, 3.6 dB | under 1 %, 6 % | never |
| 1 km | 250 mW | as computed | 23.3, 23.7 dB | 3.4, 4.0 dB | under 1 %, 14 % | never |
| 1 km | 100 mW | 45 dB | 16.2, 17.3 dB | 6.6 dB | 52 % | after every sweep, not within one |
| 1 km | 250 mW | 45 dB | 17.8, 18.8 dB | 9.0 dB | 73 % | after every sweep, not within one |

- **The converter is not what limits anything.** During a sweep it sees noise of 3.5 steps rms and, at 300 m, echoes of 44 steps at most: 6.5 of its 14 bits.
  At 1 km the echoes reach 3.4 steps and are 0.7 steps rms, under the noise in every sample, and the image still has the grass 19 dB over its noise. Rounding
  to whole steps adds 0.007 dB to the noise (`checks.py quantize`), because the receiver's noise is larger than a step and makes the rounding's error random.
- **The largest thing a converter sees is the leakage being switched**, not an echo: 2389 steps of 8192 at 100 mW (V to V, 57 dB), 3881 at 250 mW, at the
  moments the attenuator and the amplifier change, before and after the sweep. Steady, the same leakage is 1.1 steps.
- **The panels' isolation decides more than the power does.** With the panels 45 dB apart the synthesizer's noise comes in on the leakage and is a half to
  two thirds of all noise; 250 mW in place of 100 then buys 1.5 dB, not 4. And the leakage's switching drives the baseband amplifier to its rails and the converter
  over its range once after every sweep, when the attenuator shuts. None of that falls in the part of a sweep that is used, in a model whose amplifier
  recovers at once.
- **The over-range flag cannot be read as "this sweep is spoiled"**: at 45 dB it is up in every sweep's last packet, where the amplifier is switched off.
  `reader.Recording.over_in` counts only the packets wholly inside a sweep.
- **One lost packet costs a whole sweep, and a missing sweep shows**: every bright thing appears faintly along its arc, 34 dB under the grass on average, which
  is as much as the image's noise. Filled in from its two neighbours (`reader.mend`, on by default) it is 60 dB under. One sweep in fifty lost at random is still
  45 dB under when mended; 0.2 s lost in one piece cannot be mended (`checks.py lost`).
- **A real recording must be read with `sweep=registers`.** The synthesizer's registers make 264.943 MHz in the millisecond, not the plan's 265: every distance
  would come out 0.022 % short, 70 mm at 300 m (`checks.py slope`).

**The assumptions**, each by `python3 processing/checks.py NAME`:

| assumption | what the check gives | name |
|---|---|---|
| the drone stands still during a sweep (it flies 5 mm) | a reflector at 300 m, 45 m along the track: 0.001 dB, 0.02 degrees, 10 mm across the track; 30 mm at 9.3 m/s. Each sweep must have the place of its middle | `stopgo` |
| the high-passes' phase does not matter | 17, 9 and 3 degrees at 230, 300 and 370 m, the same in every sweep, and taken out by the reader. Two receivers of parts within tolerance differ by 0.9 degrees and 0.19 dB. Two passes 2.4 m apart in height: 0.08 degrees, 0.7 mm of height | `filters` |
| the FPGA's filter is level over the swath | 0.006 dB over the farm at 300 m, 0.001 dB at 1 km; 0.04 dB over all it keeps (124 to 1765 m). The analog chain: 0.23 dB across the farm at 300 m, taken out | `droop` |
| nothing folds into the swath | 69 dB down or more from 132 to 1754 m; 55 dB in the last 9 m at each end | `droop` |
| 14 bits are enough | 0.007 dB of noise added at 1 km | `quantize` |
| the switching has settled when the sweep is used | under the noise 10 to 13 us after the trigger; 24.65 us are left off | `transient` |
| I and Q need not be matched | the mirror image is 38.7 dB down, on the side of zero that the FPGA throws away: 98 dB more | `iq` |
| a sweep's start may jitter by one clock | two starts 10 ns apart: 0.002 dB off the reflector; the barn's shadow 0.4 dB brighter at 300 m | `jitter` |
| the synthesizer's noise on echoes is small | the twin against P L(f) 4 sin^2(pi f tau): within 0.1 dB. For the farm alone it adds 0.01 dB. For the ground near the aircraft, which the farm does not have, see the review | `clutter` |
| the twin's arithmetic is the gateware's | `gateware/rtl/ddc.v` in iverilog on two of the twin's sweeps: all 13,440 numbers bit for bit | `verilog` |

## What the model leaves out

It is a model of the chain as drawn, with typical values. A first board will differ, and these are not in it at all:

- **The ground that is not the farm.** No echo from straight below or from the ground between, and no antenna pattern beyond each panel's gain at the farm.
  A strong near echo carries the synthesizer's noise to every distance as the leakage does (`checks.py clutter` puts a number on the level plan's estimate of it).
- **The synthesizer as it really sweeps**: its settling after the trigger, the spurs where the sweep crosses 5700, 5800 and 5900 MHz (`sim/boundary_spurs.py`),
  a slope that is not straight. Its phase noise is that of a loop standing at mid-band.
- **Anything not linear before the converter** except the baseband amplifier's rails as a plain limit: no compression, no second-order products of the leakage,
  and **no recovery time** of amplifier, driver or converter after being overdriven.
- **Leakage on the board itself**, which the level plan puts under the antennas'; the leakage's change across the band (one level and one delay are used, the
  delay an estimate); echoes from the airframe and the propellers.
- **The flight**: the track is straight, level and known to the reader exactly. No lever arm, no attitude, no motion sensor, no autofocus.
- **The clocks' wander**: the head's oscillator is a steady 2 parts in a million off, and the receiver's pulse is exact.
- **The converter's own faults** beyond noise, offset and rounding: no nonlinearity, no spurs, no crosstalk between its two halves.
- **Supplies and interference**: no ripple, no Wi-Fi, no cross-polar leakage in the panels' beams.
- **The head's calibration path** (the chopper) and what it would measure: the reader takes the chain's response from the design's numbers, which a real radar
  cannot.
- The packets' headers are filled as `pkt_samples.v` describes them, but the header's time and power sums are not proven against the Verilog here
  (`firmware/test/test_digi.py` does that for the gateware itself).
