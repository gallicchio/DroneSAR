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
| `quicklook.py` | A picture of a recording before anything is added up, and four lines about it: did the sweeps go out, is the noise the computed one, from where to where is there ground, how far off square did the antennas look. It reads 300 short pieces of a flight and not all of it |
| `focus.py` | The command: a recording and a track into an image file. The adding up is `tutorial/radar.py`'s `focus` |
| `twin.py` | The farm through the modelled chain, at the converter's 50 MS/s, into a recording. The FPGA's arithmetic is `gateware/dsp/ddc_design.py`'s `ddc`, which `gateware/test/test_ddc.py` holds against the Verilog; the file is written by the recorder's own `Disk` (`firmware/dronesar_rec/record.py`) |
| `test_roundtrip.py` | Stage 4b's test, with seven planted faults that it must find (a minute) |
| `compare.py` | Eight cases (300 m and 1 km, 100 and 250 mW, the panels as computed and only 45 dB apart), each focused and measured against the ideal image (25 min) |
| `checks.py` | The assumptions, one by one, each with a number (4 min after `compare.py` has run, or one by name) |
| `flight.py`, `selfcal.py` | A flight in wind, its sensors' records and the track made from them; and the track mended by the echoes. [Below](#the-drones-path) |
| `track.py` | The command: a recording's motion records and the receiver's fixes into the track that `focus.py` asks for |
| `flown.py`, `test_motion.py` | A flight in wind from the air to the picture, with nothing handed over but the recording and the fixes; and the motion sensor alone, from its place on the board to the track, with four planted faults |
| `reflectors.py` | The one measurement that tries the whole radar: is a corner reflector's image a point, where the rover says it stands, and as bright as the radar equation makes it? |
| `interference.py` | Other people's transmitters and our own clocks: put into the model, found in a recording, weighed out of it. [Below](#somebody-elses-radio) |
| `fig_twin.py` | The two pictures, with `tutorial/draw.py`'s colours and letters |
| `results/` | What the last runs gave: `cases.md`, `cases.json`, `checks.json`, `flight.json`, `selfcal.json`, `selfcal_bare_*.json`, `flown.json`, `interference.json` |
| `build/` | Scratch: recordings (205 MB each), images, the compiler's cache. git ignores it; `PROCESSING_BUILD` puts it elsewhere |

## The commands

    python3 processing/test_roundtrip.py                 does the farm come back as the tutorial's image? And are seven planted faults found? (a minute; a minute and a half the first time)
    python3 processing/twin.py [300 20 57] [quiet]       a recording of the farm: distance of its middle in m, dBm at the jack, dB between the panels (57: as computed for
                                                         each pair of jacks); quiet: nothing in front of the radar. -> processing/build/farm300_20dBm_57dB.rec and .rec.track (1 min, 205 MB)
    python3 processing/reader.py RECORDING               what is in a recording: sweeps, polarizations, losses, pulses, sentences
    python3 processing/quicklook.py RECORDING [OUT.png]  is the ground in it? Echoes by distance and time, for the field: no track needed (seconds); test: ten checks, spoiled recordings among them (10 s)
    python3 processing/focus.py RECORDING TRACK IMAGE.npz [across=279.106] [sweep=plan|registers] [fill=1] [profiles=FILE.npz] [clean] [png]
                                                         the image (20 s for the farm). Its top says the rest
    python3 processing/compare.py                        the eight cases -> results/cases.md (25 min the first time; then it only measures)
    python3 processing/checks.py [NAME ...]              tones ddc verilog stopgo filters droop transient quantize clutter iq lost jitter slope -> results/checks.json
    python3 processing/chain.py                          the chain's numbers, and what each distance meets on its way
    python3 processing/flight.py [prove]                  how far the track made from the receiver and the motion sensor is off, in 13 cases (20 s); prove: four planted faults
    python3 processing/selfcal.py [test|table|bare WHAT|TRACK ...]     the farm from a crooked flight, focused with nine tracks, before and after autofocus (3 min; its top says how to split it)
    python3 -m dronesar_rec.gnss RECORDING OUT.ubx       (from firmware/) the receiver's raw file, for RTKLIB; its answer, a .pos file, goes through the next line
    python3 processing/fixes.py SOLUTION.pos RECORDING look=350 [pass=1 OUT.fixes]        the straight passes in a flight; one of them as the FIXES that track.py takes. map IMAGE.npz FIXES OUT.kml: the picture on a map; test_fixes.py: made flights and a person's mistakes (5 s)
    python3 processing/track.py RECORDING FIXES OUT.track [heading=0] [base=no]       where the antennas were, from the recording's motion sensor and the fixes
    python3 processing/focus.py RECORDING OUT.track IMAGE.npz selfcal between=SEC,SEC png       one pass out of a long flight, with autofocus
    python3 processing/reflectors.py PROFILES.npz FIXES LAT,LON,HEIGHT ...            corner reflectors in a focused pass: place, width, sidelobes, strength against the radar equation (focus.py profiles= first); test_reflectors.py: with planted faults (half a minute)
    python3 processing/flown.py [again]                  a whole flight in wind, from the air to the picture (2.5 min); test_motion.py: the motion sensor's way alone (7 s)
    python3 processing/interference.py [table]           the farm among other people's transmitters, as recorded and cleaned (half an hour the first time); test: half a minute, planted faults
    python3 processing/interference.py look RECORDING    a recording made with nothing sent: who is in the band, how strong, what it would cost an image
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

The reader itself has no autofocus and does not use the motion sensor. Where a track comes from, and how the echoes mend it, is [below](#the-drones-path).

## The twin: what the model holds

A sweep is worked out as 55,000 samples at 50 MS/s, one whole period from trigger to trigger, for each receiver.

| step | what | the number | whose it is |
|---|---|---|---|
| echoes | the tutorial's farm, 142,415 scatterers, by its own arithmetic; carried on 50 us beyond each end of the sweep | 100 mW, 13.9 and 13.4 dBi | `tutorial/radar.py` (`farm`, `_tones`) |
| the leads | both antenna leads with their plugs | 0.25 dB each | `docs/MECHANICS.md`, an estimate |
| leakage | the sending panel heard by the receiving one: a tone at the sweep's slope times its delay | 63 dB (H to H), 56.8 dB (V to V), 67 and 70 dB crossed; 5 ns late, so 1.3 kHz | `antenna/PANEL_NUMBERS.md` (the pod solved whole); the delay is an estimate |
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
| 300 m | 100 mW | as computed: 63 dB (HH), 57 dB (VV) | 35.5, 36.1 dB | 3.4, 3.6 dB | 1 %, 6 % | never |
| 300 m | 250 mW | as computed | 39.4, 39.7 dB | 3.5, 4.1 dB | 4 %, 16 % | never |
| 300 m | 100 mW | 45 dB | 32.2, 33.0 dB | 6.8 dB | 55 % | after every sweep, not within one |
| 300 m | 250 mW | 45 dB | 33.7, 34.5 dB | 9.3 dB | 75 % | after every sweep, not within one |
| 1 km | 100 mW | as computed | 19.3, 20.2 dB | 3.4, 3.6 dB | 1 %, 6 % | never |
| 1 km | 250 mW | as computed | 23.2, 23.7 dB | 3.5, 4.0 dB | 3 %, 15 % | never |
| 1 km | 100 mW | 45 dB | 16.2, 17.3 dB | 6.6 dB | 52 % | after every sweep, not within one |
| 1 km | 250 mW | 45 dB | 17.8, 18.8 dB | 9.0 dB | 73 % | after every sweep, not within one |

- **The converter is not what limits anything.** During a sweep it sees noise of 3.5 steps rms and, at 300 m, echoes of 44 steps at most: 6.5 of its 14 bits.
  At 1 km the echoes reach 3.4 steps and are 0.7 steps rms, under the noise in every sample, and the image still has the grass 19 dB over its noise. Rounding
  to whole steps adds 0.007 dB to the noise (`checks.py quantize`), because the receiver's noise is larger than a step and makes the rounding's error random.
- **The largest thing a converter sees is the leakage being switched**, not an echo: 2417 steps of 8192 at 100 mW (V to V, 57 dB), 3926 at 250 mW, at the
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

## The drone's path

An image needs the way from the antennas to the scene to about 3.2 mm (an eighth of a turn) over the 8 s in which one place is seen; only its *change* counts, since a constant or steadily drifting error moves the picture and
blurs nothing. The twin above knows its track exactly. These two scripts ask where a track comes from. Both are models; nothing has flown.

**[`flight.py`](flight.py): from the records to a track.** A multirotor holds a line by tilting, in gusts (Dryden's, at 110 m) and with its own half degree of shiver; the payload's receiver and motion sensor write their records; a Kalman filter run forward and
then backward makes a track of them, and the two arms (from the motion sensor to the receiver's antenna, and to the panels) are turned with the attitude it finds. Error in the distance to the scene, rms over the 8 s, mean and drift taken off; the mean of eight flights
(20 s to run; `prove` plants four faults and finds them):

| wind at 6 m; the receiver | strays from its line | a curve near the fixes | with the motion sensor | the place itself is off by |
|---|---|---|---|---|
| 1 m/s of wind, with a base | 23 mm | 2.5 mm | **0.9 mm** | 17 mm |
| 1 m/s of wind, no base | 23 mm | 7.8 mm | **5.8 mm** | 2.3 m |
| 4 m/s of wind, with a base | 61 mm | 2.3 mm | **0.9 mm** | 18 mm |
| 4 m/s of wind, no base | 61 mm | 7.6 mm | **5.9 mm** | 2.3 m |
| 7 m/s of wind, with a base | 123 mm | 2.5 mm | **0.9 mm** | 17 mm |
| 7 m/s of wind, no base | 123 mm | 7.5 mm | **6.3 mm** | 2.3 m |
| 4 m/s: the receiver wanders in 5 s, not 40 | 61 mm | 4.0 mm | **1.4 mm** | 18 mm |
| its errors three times as large | 61 mm | 4.3 mm | **1.8 mm** | 48 mm |
| one fix a second | 61 mm | 4.3 mm | **1.7 mm** | 45 mm |
| ten times the sheet's noise | 61 mm | 2.3 mm | **1.2 mm** | 17 mm |
| vector to its antenna 1 cm wrong | 61 mm | 2.4 mm | **0.9 mm** | 21 mm |
| the pod swings at 2 Hz | 61 mm | 2.5 mm | **0.9 mm** | 17 mm |
| all five at once | 61 mm | 8.4 mm | **4.6 mm** | 45 mm |

- **With a base station the plain curve is good enough and the motion sensor makes it comfortable**: 2.3 mm and 0.9 against 3.2. Every estimate at its worst at once is 4.6, and then the echoes have to help.
- **Without a base station the motion sensor changes little.** The receiver's error then drifts by centimetres a second and changes that drift within half a minute: slow, smooth, and to an accelerometer the same as a real movement.
- **The wind hardly matters**: a gust that both sensors feel is no error. Nor does 1 cm of error in the arm to the receiver's antenna, nor a time that is 50 ms off: such things move the picture (by 25 cm for the time) and do not blur it.

**What it assumes.** From the maker's sheet: the motion sensor's noise, offsets and scale. From its maker's figure of 10 mm + 1 ppm, split by us: 4 mm that changes from fix to fix and 8 that wander within 40 s (8 and 15 in height). Estimates: the propellers make the accelerometer three times
as noisy as its sheet, evenly over frequency (a real propeller shakes at 50 to 100 Hz, which can alias); the receiver without a base drifts by 3 cm a second; the pod swings on its rings at 5 Hz; the arms' lengths. And the autopilot of the model knows its own place exactly; a real one follows its own receiver, which wanders by a metre and more over minutes: the drone then really flies there, and what was told to
it is worth less than here. **To be measured first: the motion sensor's record with the propellers turning.**

**[`selfcal.py`](selfcal.py): the echoes' own correction** (autofocus; to a radio astronomer self-calibration, with the phases only). Focus; take the brightest spots; of each, every sweep's answer turned back for that spot; what all of them turn by together is the track's error at that
sweep. It goes two ways and keeps the sharper picture: *boldly*, adding up the turning from one sweep to the next over the 150 brightest spots (phase-gradient autofocus, which cannot lose a whole turn), and *carefully*, with 1000 spots asked in two halves, taking only what the halves agree on.
The farm from one flight (the one nearest the mean of the eight), whole turns and drift left out, three corner reflectors' peaks against the true track's:

| the path as believed | in step to, before | after | a reflector's peak, before | after |
|---|---|---|---|---|
| where it truly was | 0.0 mm | **0.0 mm** | 0.0 dB | 0.0 dB |
| receiver with a base, and motion sensor | 1.1 mm | **0.2 mm** | -0.3 dB | 0.0 dB |
| receiver with a base, a curve near its fixes | 2.6 mm | **0.3 mm** | -1.7 dB | 0.0 dB |
| receiver with a base, a curve through them | 4.3 mm | **0.5 mm** | -5.0 dB | -0.1 dB |
| every estimate of the sensors at its worst | 2.9 mm | **0.2 mm** | -2.6 dB | -0.1 dB |
| receiver without a base, and motion sensor | 3.0 mm | **0.3 mm** | -2.3 dB | -0.1 dB |
| receiver without a base, near its fixes | 4.2 mm | **0.4 mm** | -3.7 dB | -0.1 dB |
| receiver without a base, through them | 6.3 mm | **4.0 mm** | -11.4 dB | -3.9 dB |
| nothing: the line it was told to fly | 4.6 mm | **0.4 mm** | -5.2 dB | -0.2 dB |

And where nobody has put reflectors out (mm, after):

| the path as believed | before | with the reflectors (above) | without them: barn, fence, tractor, trees, grass | trees and grass | grass alone |
|---|---|---|---|---|---|
| every estimate of the sensors at its worst | 2.9 mm | 0.2 | 1.4 | 1.1 | 2.4 |
| receiver with a base, a curve near its fixes | 2.6 mm | 0.3 | 0.7 | 1.3 | 2.4 |
| receiver without a base, near its fixes | 4.2 mm | 0.4 | 0.5 | 1.2 | 4.0 |
| nothing: the line it was told to fly | 4.6 mm | 0.4 | 0.7 | 2.2 | 4.8 |

- **With something to look at it needs no instruments at all**: from the line the drone was told to fly, 7 cm off, to less than half a millimetre. The picture then lies a metre or two beside its place, which the echoes cannot know.
- **Over grass alone it has nothing to ask**, and leaves the track nearly as it was. That took work: the first version believed itself and made a 1.8 mm track into 2.8. **An estimator that corrects data must also be tried where there is nothing to find.**
- **How it was judged matters as much.** The usual sharpness (the mean of the squared powers) preferred a picture with ghosts in the barn's shadow, because it hangs on a few bright spots; the mean power over the square of the mean size chose rightly in all 19 pairs tried.
- **For the first flights**: the base station, two or three corner reflectors on the ground, and the motion sensor's records kept raw.

Not in it: one phase is found for each sweep and for the whole scene, right for a scene 90 m wide at 300 m and not for a kilometre of swath, where the error has to be found piece by piece, and targets that move.

### From RTKLIB's answer to the track

[`fixes.py`](fixes.py) stands between RTKLIB and `track.py`, and until 2026-12-29 nothing did: the documents said "brought to the picture's axes" and left it to the reader. Three things have to be right there, and a mistake in any of them is quiet:

- **The second.** RTKLIB writes GPS time unless told otherwise, a recording counts UTC, and they are 18 s apart: 90 m of track at 5 m/s, and nothing later on would complain. The file's header says which it is, the receiver's raw data say how many seconds, and then
  the solution is held against the plain positions that the receiver itself wrote into the recording with their UTC times. Not within 15 m: it stops, and says which shift would bring them together.
- **The side.** The aircraft flies sideways, so "along the flight" does not say which way the pod points. The axes are set by where the antennas look: `look=` takes the compass bearing of the nose. The same axes serve a pass flown back.
- **The pass.** Straight stretches at a steady speed are found and listed with their seconds; one is written out, with the 20 s on each side that the filter learns in.

`fixes.py map` lays the finished picture on the ground for Google Earth. The made flight in wind (`flown.py`), its fixes written as RTKLIB would, went through the printed commands word by word and came out as the farm. [The whole way, from the bench](../docs/FIRST_FLIGHT.md).

### From a recording's own records

What a flight leaves behind is a file of packets, and the fixes that the receiver's raw data give together with a base station's. [`track.py`](track.py) makes the track of the two: the motion sensor's 16-bit numbers out of the log, through the sensor's
place in the pod, averaged by the head's clock to 208 a second, into `flight.py`'s filter. [`flown.py`](flown.py) tries the whole way in one piece: the crooked flight's echoes through the twin's chain, converters, FPGA and recorder, the motion records beside them, and out again, with nothing
handed over but the recording and the fixes (2.5 minutes):

| the farm, H, at 300 m | in step to | the path itself off by | three reflectors' peaks |
|---|---|---|---|
| the true path, which nobody would have | 0.0 mm | 0 mm | 0.0 dB |
| the line it was told to fly | 4.6 mm | 79 mm | -5.2 dB |
| receiver and motion sensor | 1.1 mm | 13 mm | -0.3 dB |
| the same, and autofocus | 0.2 mm | 13 mm | 0.0 dB |
| the line, and autofocus | 0.4 mm | 79 mm | -0.2 dB |

One path has one error, so autofocus finds it in the H sweeps' echoes and hands it to the V sweeps between them; V gets sharper by it too.

**Writing it found five things that would have spoiled the first flight, and that every earlier test had passed:**

1. **The reader would have thrown every sweep away.** The FPGA's mark "sent, and nothing wrong by the packet's end" is never set in a sweep's last packet, which ends after the sweep. The reader asked for it in all 21, and the twin wrote it into all 21. Now the true pattern stands once, in
   `firmware/dronesar_rec/stream.py`; the twin writes it, the reader asks by it and the gateware's own test (`firmware/test/test_core.py`) holds it against the Verilog.
2. **No motion records at all, if the sensor was started before the log.** The gateware waited for an edge of the sensor's INT1, which stays up until it is read. It now reads an INT1 that has stood for 0.66 ms.
3. **Nobody set the sensor.** Its registers for a flight, what a count is worth and how it sits are in `firmware/dronesar_rec/motion.py`. The digitizer hangs face down, so two axes are exchanged and one is turned over; [`test_motion.py`](test_motion.py) derives that from the board file and the pod, not from us.
4. **The GNSS receiver would have been deaf and half empty.** It speaks 38400 baud from the maker and sends no raw data; the gateware listens at 115200; and raw data ten times a second for 60 signals are 19 kB/s, where 115200 baud carry 11.5: every second epoch would have been dropped, evenly, so that a
   look at the spacing alone says "none missing". `firmware/dronesar_rec/gnss.py` sets it to 460800 and compares with what was asked for.
5. **The filter agreed with its own model and not with time**: both counted places half a step late (2.4 to 4.8 ms, half a millimetre at worst). Now a record is the mean over its step in both.

`firmware/dronesar_rec/fly.py` is the order of a flight from switch-on to switch-off, into the dummy load unless told otherwise, simulated with the whole digitizer and its head. **All of it is simulation; the first real recording is still to come.**

## Somebody else's radio

Wi-Fi shares 240 of the sweep's 265 MHz, and the Raspberry Pi, the Ethernet and the clocks stand a hand's breadth from the receivers. `interference.py` asks what that does to the image, and takes out what it can.

**Why it can be seen at all.** A transmitter stands still in frequency while the sweep runs past it. After the mixer a steady tone comes down through the receiver's band and out at the other side in some 12 us, a Wi-Fi channel in 80, and
that short piece spreads evenly over all distances, as noise does. A transmitter as strong at the jack as the noise of the whole swept band, -87 dBm, doubles the image's noise. But the receiver listens to 3.3 MHz at a time, not to 265, and there
the same transmitter stands up to 19 dB over the noise. **What is strong enough to spoil an image is strong enough to be seen in the sweep.**

**How it is told from the ground.** The drone moves a centimetre between two sweeps of one polarization, so the ground looks nearly the same in both, and somebody else's radio does not. Each sweep is foretold from its six neighbours; what is left over
is looked at in pieces of 4.8 us, singly and in runs of up to sixteen, the strongest first (radio astronomers' SumThreshold, [Offringa and others 2010](https://arxiv.org/abs/1002.1957), with neighbours in place of a smooth surface).

**What is done about it.** Not cutting: a sweep with a gap answers one echo at many distances, and the farm's own echoes, 36 dB over the noise, then smear over the picture. The ground is worked out from everything that was measured, each sample
trusted as far as it deserves, and stands in where the sweep was hit (a weighted least-squares fit, with the ground's own spectrum, read from the recording, as what is expected of it).

The farm at 300 m, 100 mW, HH; how much noise the image has over what the receiver alone puts there:

| who is there | samples hit | as recorded | **weighed** | cut, filled from six neighbours | cut, the holes left |
|---|---|---|---|---|---|
| nobody | 0.3 % | +0.0 dB | **+0.0 dB** | +0.0 dB | +0.7 dB |
| a suburb's Wi-Fi: 45 transmitters, each on for 2 % of the time | 6.3 % | +5.2 dB | **+0.2 dB** | +1.2 dB | +21.7 dB |
| the suburb with channels of 80 MHz and not 20 | 11.7 % | +5.2 dB | **+0.6 dB** | +4.0 dB | +26.2 dB |
| a campus: 60 transmitters, each on for 3.5 % of the time | 20.3 % | +12.5 dB | **+2.9 dB** | +15.1 dB | +29.4 dB |
| the pod's own computers: 15 steady tones of -95 dBm at the jack | 1.2 % | +4.7 dB | **+0.4 dB** | +0.4 dB | +0.8 dB |
| the suburb and the tones together | 7.2 % | +7.1 dB | **+0.7 dB** | +1.5 dB | +21.8 dB |

- **Of a suburb next to nothing is left; a campus still costs 3 dB.** The grass stands 35 dB over the noise at 300 m, so there even a campus as recorded would leave a picture. At 1 km, where it stands 19 dB over, the cleaning is what decides.
- **Wide channels cost a little more** (2026-12-29). Access points now often use 80 MHz, close to a third of the sweep, where the other cases have 20. The same power then lies four times as thin and is there four times as long: harder to find and more to fill. Of 5.2 dB 0.6 are left and not 0.2, and filling from six neighbours, which was nearly as good before, is not any more.
- **Filling the holes matters more than finding the strangers.** The same bursts cut out and left empty are far worse than the bursts were.
- **Where nobody is, nothing changes**: 0.3 % of the samples are suspected, and the noise changes by 0.0 dB.
- **Steady tones are found by their direction, not by their strength**: a tone comes with a phase of its own in every sweep but always runs the same way through the receiver's band. Tones 10 dB weaker than a single sweep would show are found in a thousand.

`python3 processing/interference.py look RECORDING` reads a recording made with nothing sent and lists who is in the band, how strong at the jack, and what it would cost an image: for the bench (does the pod's own computer blind it?,
[step 9](../docs/BRINGUP_DIGITIZER.md)) and for the listen-only flight.

**What is not known**: how much Wi-Fi there is 60 m over a real field. The two cases are made so that the noise comes out as [the review of 2026-12-24](../docs/reviews/2026-12-24-first-principles.md) computed it from others' measurements; bursts are
noise of one channel's width with a random start and length, and their strength holds while they last. A transmitter stronger than -33 dBm
at the jack (an access point sending 1 W, some 25 m away in the middle of the beam) drives the converter over its range while the sweep passes it; that piece is lost and counts as hit, and what the amplifiers do afterwards is not in the model.

## What the model leaves out

It is a model of the chain as drawn, with typical values. A first board will differ, and these are not in it at all:

- **The ground that is not the farm.** No echo from straight below or from the ground between, and no antenna pattern beyond each panel's gain at the farm.
  A strong near echo carries the synthesizer's noise to every distance as the leakage does (`checks.py clutter` puts a number on the level plan's estimate of it).
- **The synthesizer as it really sweeps**: its settling after the trigger, the spurs where the sweep crosses 5700, 5800 and 5900 MHz (`sim/boundary_spurs.py`),
  a slope that is not straight. Its phase noise is that of a loop standing at mid-band.
- **Anything not linear before the converter** except the baseband amplifier's rails as a plain limit: no compression, no second-order products of the leakage,
  and **no recovery time** of amplifier, driver or converter after being overdriven.
- **Leakage on the board itself**, which the level plan puts under the antennas'; the leakage's change across the band (one level and one delay are used, the
  delay an estimate); echoes from the airframe and the propellers (`sim/propellers.py` has them apart: all below 6 kHz, 0.2 dB of noise at most).
- **The flight**: the twin's track is straight, level and known to the reader exactly. A crooked one, the sensors and autofocus are tried apart from the chain ([above](#the-drones-path)).
- **The clocks' wander**: the head's oscillator is a steady 2 parts in a million off, and the receiver's pulse is exact.
- **The converter's own faults** beyond noise, offset and rounding: no nonlinearity, no spurs, no crosstalk between its two halves.
- **Supplies**: no ripple. Other people's transmitters are put in only where they are asked for ([above](#somebody-elses-radio)). No cross-polar leakage in the panels' beams.
- **The head's calibration path** (the chopper) and what it would measure: the reader takes the chain's response from the design's numbers, which a real radar
  cannot.
- The packets' headers are filled as `pkt_samples.v` describes them, but the header's time and power sums are not proven against the Verilog here
  (`firmware/test/test_digi.py` does that for the gateware itself).
