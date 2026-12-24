# Prior art: low-cost and open drone SAR, beyond Forstén

A survey made on 2026-12-23 by a research agent with web search, filed here the same hour.
It is a list of leads with how far each was checked, not a literature review.

**How far each item was checked** is the last column of every table:

- **opened**: the page or PDF was read.
- **snippet**: search-result text only.
- **memory**: the agent's recollection, unchecked.

Nothing here has been checked by a person. Before a number from this file goes into a
design decision, open its source.

## What it comes to

- **Nothing found argues against a PLL-swept C-band deramp FMCW radar.** The three
  independent low-cost systems that produced good drone or UAV images (BYU's microASAR,
  FOI in Sweden, Forstén) are all C-band linear-FM CW at 23 to 30 dBm.
- **The closest independent replication is FOI's** (Svedin and others, 2021): they built
  Forstén's earlier `fmcw2` board unchanged and flew it with RTK, an autopilot's IMU and a
  Jetson. The paper is open access.
- **No open raw drone-SAR data set with its trajectory was found.** Testing before hardware
  has to use simulation, or airborne, rail or spaceborne data.
- **No complete open-hardware drone SAR was found.** The other KiCad FMCW projects are
  ground radars, altimeters or unbuilt. Forstén's drone radar itself is a schematic PDF.
- **The one real caution is the chirp source.** microASAR used a DDS; the University of
  Cape Town reportedly found fractional-N "spur-chirps" and phase instability between two
  independent synthesizers (snippet only: their repository was down). So: one synthesizer,
  the ramp and the ADCs from one reference, and an early bench test of sweep-to-sweep phase
  repeatability. A DDS chirp is the upgrade if that test fails.

## 1. Documented hobby, course and SDR radars

| item | band, bandwidth, power | platform | files and licence | worth borrowing | checked |
|---|---|---|---|---|---|
| MIT RES.LL-003 "coffee can" radar, <https://ocw.mit.edu/courses/res-ll-003-build-a-small-radar-system-capable-of-sensing-range-doppler-and-synthetic-aperture-radar-imaging-january-iap-2011/pages/projects> | S-band FMCW (2.4 GHz, about 10 mW: memory) | moved by hand in 2-inch steps | Slides with schematics, parts list, MATLAB and sample `.wav` data; CC BY-NC-SA 4.0. No PCB: connectorized modules on wood. A $360 kit; 7 of 9 teams got SAR images | The Doppler, then range, then SAR ladder of labs | opened |
| Charvat's garage rail SAR, <https://hackaday.com/2014/03/17/radar-imaging-in-your-garage-synthetic-aperture-radar/> | X-band, about 5 GHz of chirp | 8 ft garage-door-opener rail | Block diagram; S and X-band data and MATLAB range-migration code linked from his site (not opened) | A cheap rail for ground tests | opened |
| FOI: Svedin and others, <https://doi.org/10.1017/S1759078721000416> | 5.4 to 6.0 GHz, +23 dBm, 1060 µs sweep period, 10-bit ADC | 85 cm quadcopter, about 0.5 kg payload, 25 to 30 m up, 0 to 5 m/s | Paper CC BY 4.0; the hardware is `Ttl/fmcw2`; no code or data | The whole-system recipe (sections 3 and 6) | opened |
| `Ttl/fmcw3`, <https://github.com/Ttl/fmcw3> | 6 GHz, 2 receivers | ground | Apache-2.0: hardware, FPGA, backprojection and omega-k scripts | A licence-clean reference for this architecture | opened |
| `Ttl/fmcw2`, <https://github.com/Ttl/fmcw2> | not stated | ground, bicycle | KiCad boards and firmware. **No licence shown on the repository page** | Reference only | opened |
| `ckflight/FMCW3-Kicad`, <https://github.com/ckflight/FMCW3-Kicad> | 5.8 GHz | bench | KiCad 9; HMC431 VCO, ADF4158 PLL, ADL5802, LTC2292, Artix-7, FT2232H; VHDL. GPLv3. Range-Doppler results, no SAR images | A recent KiCad example; copyleft, so read, do not copy | opened |
| `loxodes/mr_radar`, <https://github.com/loxodes/mr_radar> | not stated | quadcopter altimeter | KiCad, MIT, "in development" | little | opened |
| AERIS-10, <https://github.com/NawfalMotii79/PLFM_RADAR> | 10.5 GHz pulsed linear-FM phased array | ground | CERN-OHL-P v2 and MIT; alpha. Commenters doubt its claims | Not SAR; with caution | opened |
| Friedt's SDR ground-based SAR, <https://github.com/jmfriedt/SDR-GB-SAR> | 5.8 GHz, a Wi-Fi dongle as illuminator, an Ettus B210 as receiver | motorized rail | Readme and drawings; about €6.7k; no licence stated | SAR from a noise-like waveform, as a contrast in class | opened |
| Stanford ORCA, <https://github.com/radioglaciology/uhd_radar> | Coherent chirped radar on Ettus USRPs | snowmobile and fixed-wing UAV | MIT; documentation at <https://orca.radioglaciology.com/>. The UAV unit uses a B205mini (cheapest build about $1,500: snippet) | The SDR fallback | opened (repository) |
| UT Austin, Li and Ling, <https://users.ece.utexas.edu/~ling/DroneSAR_Li_Ling.pdf> | PulsON P410 UWB, 3.1 to 5.3 GHz | DJI Phantom 2, under 300 g | Slides | Rail SAR matched simulation; drone SAR was blurred without navigation data | opened |
| Tufts 2017 capstone, <https://sites.tufts.edu/eeseniordesignhandbook/?p=2467> | PulsON P410 | DJI S900 with Piksi DGPS | Poster and notes | Their stated problem: time-aligning radar and GPS | opened |
| `g4belo/fmcw-radar-tracker`, `Emilio-Guadarrama/fmcw-radar-5g8` | 4 GHz; 5.8 GHz | | Unfinished; no hardware built | nothing yet | snippet |

Searched and found nothing usable: a "Tony Long" RTL-SDR SAR (only a coffee-can kit credited
to him), "OpenSAR", KrakenSDR or RTL-SDR SAR (KrakenSDR is passive radar at 2.4 MHz of
bandwidth), PlutoSDR, bladeRF, LimeSDR or RFSoC drone SAR, uRAD (closed 24 GHz modules),
KIT's `gr-radar` (FMCW blocks, no SAR, stale).

## 2. Drone SAR from millimetre-wave modules: what was achieved

| system | radar | flight | result and limit | checked |
|---|---|---|---|---|
| Birmingham (Bekar, Antoniou, Baker), <https://pure-oai.bham.ac.uk/ws/portalfiles/portal/136457382/Final_Version_TGRS.pdf> | INRAS RadarBook, 77 GHz, 1 GHz, 10 dBm, 0.41 kg | hexacopter, 20 m, 5 m/s | 67 by 43 m scene, under 2 cm cross-range, 15 cm range. Drone GPS for coarse correction, then map-drift and PGA in blocks; "SNR rather low" | opened |
| POSTECH 2026, <https://mdpi-res.com/d_attachment/remotesensing/remotesensing-18-01369/article_deploy/remotesensing-18-01369.pdf> | 77 GHz FMCW module with a raw-capture board, 1 GHz | 2.4 kg drone, 2 m/s | No navigation sensors. Says conventional autofocus fails because the motion error far exceeds a quarter wavelength (about 1 mm); discards up to 60% of the aperture | opened |
| SNU and DLR, Kim and others 2020, <https://elib.dlr.de/136628/1/Multichannel_W-Band_SAR_System_on_a_Multirotor_UAV_Platform_With_Real-Time_Data_Transmission_Capabilities.pdf> | Custom 77 GHz MMICs, 1 GHz, 21.7 dBm, PicoZed, 0.77 kg, 25.6 W | DJI M600 Pro with D-RTK, 30 m | Longest range 180 m, set by the sample rate | opened |
| Fraunhofer FHR, <https://www.fhr.fraunhofer.de/en/sections/Multifunctional-RF-and-Radar-Systems-MFR/Imaging-radar-carried-by-a-drone-JB2022.html> | 94 GHz, under 5 kg | 30 to 70 m | 2.5 to 5 cm resolution, real time on board; navigation sensors "under €20k" | opened |
| U. Alabama, <https://repository.library.noaa.gov/view/noaa/52285/noaa_52285_DS1.pdf> | TI AWR1843 board, chirp mixed down to 3.25 to 5.15 GHz and back | 100 m, 2.5 kg | A nadir sounder, not SAR | opened |
| U. Delaware thesis 2025, <https://udspace.udel.edu/server/api/core/bitstreams/0bf98296-5fa1-4b72-8550-66eaddfd5c16/content> | ADI TinyRad (ADF5901, ADF5904, ADF4159), 24 to 24.25 GHz, 8 to 10 dBm | 1.5 m rail, target at about 1 m | Tabletop only | opened |
| Yanik and Torlak's toolbox, <https://github.com/meminyanik/MIMO-SAR-mmWave-Imaging-Toolbox> | TI xWR1xxx on a two-axis scanner | bench | MATLAB and sample data; no licence stated | opened |
| UZH, Brotzer and others 2024 | Modified INRAS Radarbook2, 24 GHz, 700 MHz | DJI M600 Pro | Time-domain autofocus | snippet |

What these say: ranges are tens of metres to about 180 m; at 77 GHz the track has to be
known to a millimetre, which RTK cannot give, so every one of them leans wholly on
autofocus; the radar is a sealed chip, so there is little circuit design to teach. They
suit a tabletop rail lab, not this payload. No drone SAR built on BGT24 or ADF5901 parts
was found, nor SAR material published by TI (snippet).

## 3. University and institute systems with hardware detail

| system | radar | antennas | navigation | processing | checked |
|---|---|---|---|---|---|
| FOI (link above) | `fmcw2`, 5.4 to 6.0 GHz, +23 dBm, 1 kHz sweep rate | Home-made copper-foil horns: 92 g, 15 dBi, 30° | Piksi Multi RTK at 10 Hz; Pixhawk IMU for the lever arm | Backprojection on a Jetson Nano, nearly real time; 150 by 100 m scenes; 5 cm by 25 cm resolution in theory | opened |
| BYU and Artemis microASAR, <https://directory.eoportal.org/other-space-activities/microasar> | 5.43 GHz, 80 to 200 MHz, 30 dBm, 7 to 14 kHz, **DDS chirp**, under 35 W, 2.5 kg | Two 2 by 8 patch arrays, 15.5 dBi, 8.5° by 50° | not described | 88 cm range resolution; flew on NASA's SIERRA | opened |
| BYU microSAR | 5.56 GHz homodyne linear-FM CW, 18 W, a 3 by 3.4 by 4 inch stack | | | | snippet |
| Ulm, Schartel 2019, <https://mwt-www.e-technik.uni-ulm.de/world/data/downloads/papers/2019/2019_IRS_Schartel_Position_Acquisition_for_a_Multicopter-Based_Synthetic_Aperture_Radar.pdf> | 1 to 4 GHz bistatic FMCW, 30 sweeps a second | 3D-printed horns | RTK at 5 Hz against a total station at 20 Hz | Backprojection; needs ±1 cm | opened |
| DLR and Ulm 2025, <https://elib.dlr.de/218357/2/Generation_of_Accurate_High-Resolution_Digital_Elevation_Models_from_Ultra-Wideband_Drone-Borne_Repeat-Pass_Interferometric_SAR.pdf> | 1 to 4 GHz at 15 dBm and 6 to 9 GHz at 10 dBm, interleaved, 300 Hz, 12 bits | 6 dBi, 50° by 60° | RTK and IMU, under 1 cm | Omega-k; repeat-pass elevation model to about a decimetre; 12 kg hexacopter; warns of 2.4 GHz telemetry interference | opened |
| Radaz, Luebeck and others 2020, <https://mdpi.com/2072-4292/12/5/778> | P, L and C bands, 150 MHz, 100 mW peak | Dipoles; two C-band for interferometry | Single-frequency GNSS and IMU, differential; about 5 mm relative | Range-Doppler with motion compensation; 120 m, 2 m/s; deformation to under 1 cm at L-band | opened |
| Florence 2026, <https://www.mdpi.com/2072-4292/18/24/4410> | X-band 10.5 to 10.6 GHz, 522 µs sweep | 1 transmit, a vertical line of receivers | Two RTK receivers and an IMU ("VESTA") | Backprojection; DJI M350 | opened |
| UPC ARBRES-X, <https://ars.upc.edu/projects/sar-in-drone> | 9.65 GHz stepped linear-FM CW, fully polarimetric | | | Octocopter; single-pass interferometry | opened |
| Ulm 2025, <https://arxiv.org/abs/2507.20792> | L-band OFDM, direct RF sampling | | | Multistatic, offline | opened (abstract) |
| UCT miloSAR (Jordan 2021, Gwasira 2024), <https://open.uct.ac.za/items/f8aa787c-bfdb-4cc0-8806-b3f4a68fa234> | 2.4 GHz, two time-offset fractional-N PLLs, heterodyne deramp, over 500 m at 10 mW | | | Reports PLL "spur-chirps" degrading images, and phase instability between the two synthesizers | snippet |
| Gamma Remote Sensing L-band (Frey, Werner) | Compact L-band FMCW | | Honeywell HGuide n580 (on a car) | Repeat-pass interferometry over 43 days | snippet |
| IMSAR NSP-2 | Ku-band, under 3.5 lb, 56 W | | | Vendor sheets only | snippet |

No C-band multicopter FMCW SAR paper from 2024 to 2026 turned up other than Forstén's work.

## 4. Processing software and data

| tool | what a class gets from it | licence | checked |
|---|---|---|---|
| torchbp, <https://github.com/Ttl/torchbp> | Forstén's library: GPU backprojection, autofocus, polarimetric calibration, interferometry | MIT | see [FORSTEN_BLOG.md](FORSTEN_BLOG.md) |
| `ims-as-luh/sar-sim`, <https://github.com/ims-as-luh/sar-sim> | An FMCW SAR simulator with a GUI and live plots; backprojection by Numba and CUDA; can load real sweeps | not stated | opened |
| RITSAR, <https://github.com/dm6718/RITSAR> | Python polar-format, omega-k, backprojection, fast factorized backprojection, PGA; a Gotcha subset and a Sandia set included | licence file present, kind not seen | opened |
| FastSAR, <https://github.com/saulpingerman/FastSAR> | Python, C++, CUDA, JAX; exact and factorized backprojection, autofocus; no FMCW reader | MIT | opened |
| NVIDIA cuRF SAR, <https://nvidia.github.io/cuRF/reference/core/sar/> | Range compression, backprojection, PGA, CPHD files | not seen | opened |
| rad-lab, <https://johnnehls.github.io/rad-lab/api/sar.html> | A Python stripmap and spotlight simulator; no backprojection | not seen | opened |
| `sarpy` (NGA) | SICD and CPHD file reading only | MIT | snippet |

Data to test with before hardware exists:

- MIT's coffee-can SAR `.wav` files and Charvat's rail sets (FMCW, very small).
- Yanik and Torlak's 77 GHz rail data.
- AFRL Gotcha (X-band, 640 MHz; registration).
- Umbra's open CPHD (spaceborne).
- **BYU's microASAR CASIE sample**,
  <https://www.scp.byu.edu/mers/microASAR/CASIE_sample/default.htm>: the best match (C-band
  linear-FM CW raw data with MATLAB backprojection), but known from a snippet only; the
  server timed out three times. On [TO_FETCH.md](../TO_FETCH.md).

## 5. Courses

| course | what students build | sequence | checked |
|---|---|---|---|
| MIT Professional Education, five days, <https://prolearn.mit.edu/build-small-radar-system> | Lincoln Laboratory's kit | Lectures; build and Doppler; pulse compression and ranging; two days of SAR and an image competition | opened |
| UC Davis EEC 134A/B, <https://ucdart.github.io/education/eec134>, <https://github.com/ucdart/UCD-EEC134> | First quarter: an FMCW radar from structured labs. Second: each team's own PCB radar, judged on accuracy, weight and power | Baseband, amplifier, oscillator, mixer, radar. No SAR lab | opened |
| U. Washington, Reynolds, <https://peden.ece.uw.edu/pmp/wp-content/uploads/sites/2/2022/12/Reynolds_EEPxx_Radar-Signals-and-Systems_Fall-2022-1.pdf> | An SDR radar; students make their own antennas | One hardware lab, then six processing assignments ending in SAR and ISAR | opened |
| WPI 2023, <https://digital.wpi.edu/downloads/9s1619456> | MIT's radar redrawn as a KiCad PCB ($75) for a physics lab | A handout and an instructor's guide; MIT's SAR script needed the most repair | opened |
| Gardill and Tandon, <https://arxiv.org/abs/2301.08447> | A take-home radar kit from commercial front ends | | opened (abstract) |

## 6. Navigation and time-tagging in the systems above

- **FOI**: Piksi Multi at 10 Hz. The radar's trigger drives the receiver's event input on
  every sweep, and positions are interpolated linearly per sweep. Raw GNSS is logged for
  PPK. The IMU's attitude improved images noticeably only on zigzag or variable-speed
  flights. (opened)
- **Florence "VESTA"**,
  <https://flore.unifi.it/retrieve/4d9ba317-cd25-44b5-89dd-ecc4592bb1e4/sensors-26-04907.pdf>
  (opened): two ZED-F9Ps and a 1 kHz IMU on a microcontroller logger; `RXM-RAWX` and `SFRBX`
  saved to SD; PPK in RTKLIB. **The pulse-per-second resets the radar's sweep counter, and
  the UTC message supplies the second.** Against a Leica MS60 total station, RTK and PPK
  both showed about 5 to 7 cm RMS error in good conditions; PPK recovered more slowly after
  a degradation (whole-flight 0.39 m and 0.21 m, against 0.13 m and 0.12 m for RTK).
- **Ulm 2019**: software arrival-time stamps with no PPS; the paper itself names the timing
  error that results. (opened)
- **Others**: DJI D-RTK (SNU and DLR); single-frequency GNSS and IMU (Radaz); Piksi (Tufts);
  drone GPS and autofocus (Birmingham).

Receiver facts:

- **The ZED-F9P's time mark does not stamp every sweep.** `UBX-TIM-TM2` reports only the
  last rising and falling edge in each measurement epoch (integration manual,
  <https://cdn.sparkfun.com/assets/learn_tutorials/2/7/8/1/ZED-F9P_IntegrationManual_UBX-18010802.pdf>,
  opened). At a kilohertz of sweeps, take the pulse-per-second into the FPGA and count, as
  the plan does.
- Septentrio mosaic-X5: two event inputs, under 20 ns (snippet).
- ZED-X20P: fits the F9P's footprint, about $137 bare (snippet).

**What it means here**: measured RTK error of several centimetres is as large as the
5.2 cm wavelength, so autofocus is needed whichever receiver is chosen.

## 7. Does anything argue for a different architecture?

- **An SDR (USRP B205mini with ORCA)** is the quickest coherent radar, but its bandwidth is
  56 MHz or less (memory), about 2.7 m of resolution, and there is no board to design. A
  fallback or a comparison.
- **A millimetre-wave module**: cheap, short range, millimetre navigation, no circuit to
  learn from. A rail lab at most.
- **A lower band (1 to 4 GHz)**: every repeat-pass interferometry success found is at L or S
  band or low-band UWB, where navigation tolerance is looser. Antennas grow and spectrum is
  harder. Only if interferometry becomes the main aim.
- **Direct sampling (RFSoC class)**: beyond this budget, mass and power.

## 8. What could not be opened

BYU's `scp.byu.edu` (timeouts), UCT's repository (down for maintenance), Bekar's thesis, some
PDFs behind bot checks, UIUC's ECE 445 reports (login). Searches that returned nothing:
Michigan State and Ohio State radar courses, open drone raw-SAR data sets on Zenodo,
mosaic, UM980, X20P or LC29H in a drone SAR, commercial low-cost drone SAR products.
