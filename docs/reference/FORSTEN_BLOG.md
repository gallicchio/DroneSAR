# Henrik Forstén's radar and SAR posts: what they say

Notes on the blog that this project starts from, <https://hforsten.com/>, read on 2026-12-23.
These are our paraphrased notes, with the numbers the posts give; the posts and their
pictures are his. Where a post does not state something, it says "not stated" here rather
than a guess. What we took from the drone radar's schematic PDF is the section "Its parts" below.

**How it was read.** Each post was fetched by an agent and digested. Three long posts came
back partly as text and partly as a machine summary of the tail; facts that rest only on a
summary are marked **[summary]** and should be checked against the page before a design
decision leans on them. The blog has 38 posts; the 14 about radar are below. Not read:
"Heartbeat detection with radar" (2016) and "RF power detector and scalar network analyzer"
(2016), which are off the path.

| date | post | what it is |
|---|---|---|
| 2014-12-02 | [6 GHz frequency modulated radar](https://hforsten.com/6-ghz-frequency-modulated-radar.html) | v1: MCU DAC drives a VCO; cantennas; about 100 m |
| 2015-02-22 | [Horn antenna for radar](https://hforsten.com/horn-antenna-for-radar.html) | sheet-metal horns, 14.4 dBi simulated |
| 2015-10-14 | [Homemade synthetic aperture radar](https://hforsten.com/homemade-synthetic-aperture-radar.html) | v2: PLL sweep, two boards, first SAR from a bicycle |
| 2017-09-28 | [Third version of homemade 6 GHz FMCW radar](https://hforsten.com/third-version-of-homemade-6-ghz-fmcw-radar.html) | v3: FPGA, two receivers, one clock |
| 2019-08-13 | [Synthetic-aperture radar imaging](https://hforsten.com/synthetic-aperture-radar-imaging.html) | Omega-K on a GPU, entropy autofocus |
| 2019-10-22 | [Backprojection Backpropagation](https://hforsten.com/backprojection-backpropagation.html) | time-domain backprojection, autofocus by automatic differentiation |
| 2021-05-15 | [MIMO radar antenna arrays](https://hforsten.com/mimo-radar-antenna-arrays.html) | virtual arrays, geometry only |
| 2023-05-04 | [Radar phase measurements](https://hforsten.com/radar-phase-measurements.html) | phase noise floor of v3, sub-micrometre motion |
| 2024-04-03 | [Homemade 6 GHz pulse compression radar](https://hforsten.com/homemade-6-ghz-pulse-compression-radar.html) | Zynq, 250 MS/s ADC, 500 MS/s DAC, zero-IF |
| 2025-02-11 | [Homemade polarimetric synthetic aperture radar drone](https://hforsten.com/homemade-polarimetric-synthetic-aperture-radar-drone.html) | **the drone radar** |
| 2025-10-07 | [Synthetic aperture radar autofocus and calibration](https://hforsten.com/synthetic-aperture-radar-autofocus-and-calibration.html) | GPGA autofocus, radiometric and polarimetric calibration |
| 2026-01-05 | [Online radar image formation simulator](https://hforsten.com/online-radar-image-formation-simulator.html) | a browser backprojection demo, <https://hforsten.com/sar-bp-sim.html> |
| 2026-09-14 | [Interferometric Synthetic Aperture Radar Drone](https://hforsten.com/interferometric-synthetic-aperture-radar-drone.html) | RTK, PLL retune, compression, repeat-pass InSAR |

Design files he has published: schematic PDFs and KiCad/firmware for v1 to v3
(<https://github.com/Ttl/fmcw>, <https://github.com/Ttl/fmcw2>, <https://github.com/Ttl/fmcw3>);
for the drone radar **only a schematic PDF** (<https://hforsten.com/img/sar_fmcw/sar_fmcw.pdf>),
no KiCad files, no gateware, no firmware; for the pulse radar a schematic PDF **[summary]**.
The processing library is open: [torchbp](https://github.com/Ttl/torchbp), MIT, PyTorch with
CUDA kernels (docs at <https://ttl.github.io/torchbp/>).

## The drone radar (2025-02-11)

**Goal and cost.** A light, cheap polarimetric SAR that images to at least 1.5 km. Radar
budget under 500 EUR. Actual: drone about 200 EUR, two radar boards about 600 EUR, ten
months of spare time. Whole system under 1 kg (752 g without battery, 948 g with the
1300 mAh 6S pack). Low-loss laminates were ruled out on cost: board and antennas are FR4.

**Architecture.** FMCW, deramp on receive, around 6 GHz ("the highest frequency with cheap
consumer parts"). The sweep comes from a PLL with an external VCO; he notes a DDS would give
better phase noise and faster switching and was left out for cost and space. One transmitter
and one receiver; each antenna is dual-polarized, and a switch at each end selects H or V, so
HH, HV, VH and VV are taken on four successive sweeps. The receiver is a single real mixer
(no image rejection, so 3 dB of extra noise); an I/Q receiver or a second receiver was
rejected for cost and space, and is on his list of things he would change. A variable
attenuator ahead of the PA lets transmit power be cut if antenna isolation is short. The LNA
saturates near -20 dBm in, so +30 dBm out needs more than 50 dB between the antennas.

**Numbers he designed to.**

| quantity | value | source in the post |
|---|---|---|
| sweep bandwidth | 300 MHz in the design example (0.5 m); 500 MHz in the flights | text |
| sweep length | 280 µs design (also 200 µs and 250 µs appear); 400 µs single-pol flight; 200 µs quad-pol | text; the post is not consistent |
| PRF | 1 kHz single-pol; 715 Hz per polarization quad-pol | text |
| PRF rule | quarter-wavelength spacing: 12.5 mm at 6 GHz, so 800 Hz at 10 m/s, 3.2 kHz for four polarizations | text |
| PLL lock time between sweeps | 20 to 30 µs | text |
| transmit power | 30 dBm assumed; measured value not stated | link budget |
| antenna gain | 10 dBi | simulated |
| receiver noise figure | 6 dB in the budget | table |
| ADC | 50 MS/s; 35 MS/s needed for 2 km at 300 MHz in 280 µs (14 MHz IF) | text |
| decimation | FIR by 1, 2 or 4 in the FPGA | text |
| board | six layers, 113 x 48 mm, parts on top only, no shield cans | text |
| input | 12 to 30 V straight from the flight battery | text |
| flight | 110 m altitude (120 m legal limit), 5 m/s, about 500 m track, scene to 1.5 km | text |

The IF frequency of a target at range r is f = 2 B r / (c t_s). Noise bandwidth is the FFT
bin, 1/t_s, not the RF bandwidth. His NESZ table: 30 dBm, 10 dBi, 5.2 cm, 0.3 x 0.3 m pixel,
200 µs, 10,000 sweeps, F = 6 dB, 30 degrees grazing. He expects 1 to 2 km "slightly
optimistically". At 120 m altitude the grazing angle at 2 km is 3.4 degrees, so a 10 m tree
throws a 170 m shadow, and returns are 10 to 20 dB below those at 45 degrees.

**Digital.** Zynq-7020: the fabric runs the sweep timer and takes the ADC, the ARM cores
talk to the autopilot, write files and hold the configuration. Storage was the weak point:
the Zynq's own SD/eMMC controller tops out at 25 MB/s, below the ADC's rate; one DDR3 chip
holds 1 GB and a flight is several. He moved eMMC and SD to the fabric with ZipCPU's sdspi
core. An FT600 USB 3 bridge serves the bench. The SD socket was wired to a 1.8 V bank and
needed an interposer board with a level shifter.

**Antennas.** A dual-polarized, slot-fed, stacked patch inside a short sheet-metal horn,
after a 2001 *Electronics Letters* paper: two FR4 boards, two H-shaped slots at 90 degrees,
an air gap, a 65 x 65 mm aperture, 18 mm high (28 mm with the SMA). Simulated 10.0 dBi,
beamwidth about 50 by 60 degrees, usable 4.5 to 6.2 GHz. A wall of 0.25 by 0.5 wavelength
between the transmit and receive antennas worked better than none or a taller one; copper
sheet on the back cuts back radiation, which otherwise couples transmit into receive. The
receive antenna is turned 90 degrees so the two-way H and V patterns match. Isolation in dB
is not stated. He estimates 0.5 to 1 dB lost to FR4.

**Drone.** A no-name 7 inch FPV quad, SpeedyBee F405 V3 running ArduPilot, ExpressLRS with
MAVLink, a small GPS with compass (not RTK at first). The radar starts on ArduPilot's camera
trigger command and receives position over a serial port. Pointing the antenna at a region
of interest needed an ArduPilot patch (<https://github.com/ArduPilot/ardupilot/pull/28486>).

**Processing.** Time-domain backprojection on a pseudo-polar grid, about 220 billion
backprojections a second on an RTX 3090 Ti. Phase-gradient autofocus failed at first (errors
vary across a wide beam); he used minimum-entropy autofocus by gradient descent in PyTorch,
optimizing velocity.

**What went wrong, and what he would change.**
- The SD socket's bank voltage (above).
- The step attenuator he chose could not be bought by an individual (the maker's reseller
  cancelled a paid order); an older pin-compatible part rated to 4 GHz went on instead.
- The PA runs hot at high duty.
- GPS and IMU alone are not enough: every image needs autofocus.
- Next time: a DDS, an I/Q receiver or two receivers (which would remove the receive switch
  and halve the sweeps needed), storage on the fabric side from the start, an autopilot with
  more flash, a stiffer horn.

### Its parts, as we read them in the schematic PDF

The PDF (<https://hforsten.com/img/sar_fmcw/sar_fmcw.pdf>, twenty sheets) is linked from the post. **It carries no licence, and neither does the site ("© 2026 Henrik
Forstén")**, so only facts in our own words are here. The full reading, sheet by sheet, was a copy of his work in another form: it was in this repository until 2026-12-25
and was then taken out of every commit. For a value or a pin, open his PDF.

| block | what he uses |
|---|---|
| sweep | LMX2491 PLL with an op-amp in its loop filter, HMC431 VCO, a BGU7258 as buffer, a PE43205 step attenuator |
| transmitter | SE5004L Wi-Fi amplifier, a coupler and a detector behind it, a MASW-007588 switch to the H and V jacks |
| receiver | two BGU7258 low-noise amplifiers, an ADL5801 mixer with baluns, an ADA4939-1 amplifier, one LTC2228 converter (12 bit, 65 MS/s) |
| digital | Zynq XC7Z020 with DDR3 and eMMC, FT600Q for USB 3, an LSM6DSO motion sensor, a Si5351A on a plain crystal as the clock |

**What is not there:** a filter before the first amplifier or after the last, a second receiver, I/Q, shield cans, test jacks on the radio chain, GNSS on the board.

**What it told our design.**
- His mixer's LO is taken behind the power amplifier. The amplifier's phase noise is then common to both and cancels, but there is no LO with the amplifier off, and less
  transmit power is less LO drive.
- The radio parts are nearly all Wi-Fi parts for 5 GHz; the PLL, the VCO and the mixer are not.
- An image rests on phase held for seconds, so a better reference than a plain crystal is the first thing to change.
- One fast converter with every sample kept is what made storage his bottleneck. A 1.5 km swath needs far less, so the FPGA should decimate.

## Autofocus and calibration (2025-10-07)

Same hardware plus a GoPro and a second GPS. The software changed.

- **Requirement.** Position error must be far below the wavelength: 1 cm of error at 5 cm
  wavelength already blurs a simulated image. GPS reporting HDOP 0.5 is "still not good
  enough". He had no RTK module small enough for the drone at that point.
- **Autofocus.** Generalized phase-gradient autofocus (GPGA) per sub-image, then a
  least-squares solve for a 3D position error per sweep from the range errors seen by 100
  sub-images in different directions (after Ding et al.). Fifteen iterations, 17.5 s on an
  RTX 3090 Ti, for 20,000 sweeps. Image formation by fast factorized backprojection: 1.3 s.
  Code: `gpga_tde` in torchbp.
- **Radiometric.** Divide the image by a backprojected reference power that carries antenna
  gain squared over r^4 (and the patch area for sigma-0 or gamma-0). He uses the *simulated*
  antenna pattern and warns it can be well off far from boresight. No absolute calibration.
- **Polarimetric.** Channel imbalance between HV and VH from reciprocity (no target needed);
  HH against VV needs a known target, usually a trihedral corner reflector; crosstalk by
  Ainsworth's method. Error sources he lists: the polarization switches, unequal SMA cable
  lengths, antenna differences, finite isolation.
- **Flights quoted.** 5 m/s, 110 m, 180 m track, 36 s, 20,000 sweeps, 1.8 ms between sweeps
  of the same polarization; antenna depressed 10 degrees, boresight meeting the ground at
  about 600 m.
- **Limits he names.** No terrain model (everything on a flat plane), a solved height error
  that is implausibly large, noisy image edges, radio interference visible in some frames.

## Interferometric SAR (2026-09-14)

Still "mostly the same hardware", and no new PCB. The first three-quarters of this post was
read as text; the results, limits and link list are **[summary]**.

- **RTK.** A u-blox ZED-F9P rover on a small board (144 EUR with a helical L1/L2/L5 antenna),
  a second F9P as base (180 EUR). Corrections go up over ExpressLRS in MAVLink mode, through
  his own rate-limiting RTCM server after packets were dropped. Raw GNSS logging for PPK
  needed two fixes to ArduPilot (<https://github.com/ArduPilot/ardupilot/pull/32395>). RTK is
  good to about 2 cm; PPK differs from RTK by about 1 cm horizontally and saved a flight when
  the RTK fix dropped. With RTK the autofocus has less to do.
- **PLL.** Names the part: **LMX2491**, 50 MHz reference. The original loop filter was too
  wide and the charge-pump current too low; integer-boundary spurs appeared as the sweep
  crossed multiples of the reference, as lines at ±0.08 of the Doppler span and a false
  target near 220 m. Vendor PLL tools model only a fixed frequency, so he wrote a simulator
  for a sweeping fractional-N loop and landed on about 60 kHz of loop bandwidth with 55
  degrees of margin. Cleaner maps, lower phase noise, a longer lock time between sweeps.
- **Data rate.** ADC: 50 MS/s, 12 bits, 75 MB/s raw. SD on the fabric: 50 MHz, 4 bits, 25 MB/s
  in theory and about 20 in practice. Rather than a new board he added compression in the
  FPGA: first difference, zigzag, nibble codes, 2.3 times on this data (FLAC would give 2.8).
  A 2 times decimation is also available.
- **Flying.** His own ground station, mission legs at 10 m/s, imaging at 5 m/s.
- **Interferometry.** Repeat pass, two parallel tracks 1 m apart in height, same direction.
  Backprojection onto a flat plane or a reference terrain model, a residual-motion estimate
  of his own from the phase gradient weighted by coherence, Goldstein filtering, SNAPHU
  unwrapping. Mean coherence 0.21 with nothing, 0.30 with autofocus, 0.45 with his residual
  motion estimate **[summary]**. Height against the national lidar model: 0.4 m RMS
  **[summary]**. A 1 m baseline is short for far range.

## The earlier radars: lessons that carry over

- **v1 (2014).** A VCO driven by a DAC sweeps non-linearly and smears the beat tone. A
  Wilkinson splitter throws half the power at the mixer. A cheap SMA's pad on a thin
  microstrip reflected half the power at 6 GHz until the ground under it was cut away
  (S11 from -3 dB to -22 dB in simulation). Antennas limited range more than electronics.
- **v2 (2015).** ADF4158 PLL for a linear sweep; a coupler in place of the splitter; two LNAs
  (system noise figure 6 dB down to 2 dB); ADL5801 active mixer; and a **second-order
  high-pass in the IF (40 dB per decade) that cancels the r^4 fall-off**, so near and far
  targets arrive at the ADC at similar levels and the leakage near DC is removed. The ADC and
  the PLL ran from separate clocks: a mistake.
- **v3 (2017).** Buck converters alone put spurs in the IF: linear regulators after them. One
  clock for the PLL and the ADC, because otherwise the sampling instant wanders by half a
  sample from sweep to sweep. An FPGA to filter and decimate (ADC at 40 MS/s, 2 MHz IF
  filter, 120-tap FIR). Two receivers for angle. Noise floor predicted at -102 dBFS and
  measured at -99 to -100 dBFS. Patch antennas on FR4 came out 150 MHz low: the permittivity
  was 4.58, not the 4.2 assumed.
- **Phase measurements (2023).** With v3: the receiver's best SNR is 75 to 80 dB, limited by
  compression, not by noise; a sweeping PLL has more phase noise than the same PLL at rest;
  the PLL limits the shortest sweep to about 32 µs at 600 MHz.
- **Pulse radar (2024).** A Zynq-7020 with DDR3, 250 MS/s ADC and 500 MS/s DAC on six layers
  of FR4 for about 570 USD of parts and assembly **[summary]**. Relevant here for what a
  Zynq with fast converters costs in design effort: nine supply rails, DDR3 termination
  studied in simulation, a clock generator because the FPGA's own PLL jitter (130 ps
  peak to peak) is too much for the converters, and a supply filter that resonated at 30 kHz
  until it was damped. Supply noise budget: 10 mV of switching ripple needs 120 dB of
  rejection to reach the noise floor, of which the LDO and the RF parts give about 10 dB
  each and the ferrite filter must give the rest.

## Processing posts

- **Omega-K (2019-08).** Needs a straight, evenly sampled track; fast (80 ms on a GPU for
  6,444 sweeps of 1,000 samples). Position must be known to a fraction of a wavelength.
- **Backprojection (2019-10).** Works for any track and for separate transmit and receive
  antennas. One FFT per sweep, then for each pixel sum the interpolated range profile times
  exp(j 4 pi f_c d / c). About ten times slower than Omega-K on the same data. Entropy
  autofocus over the sweep positions needs constraints or it distorts the picture.
  A saturated receiver spoils it.
- **Code for those two:** <https://github.com/Ttl/fmcw3/tree/master/pc/sar> (old TensorFlow).
  torchbp supersedes it.
