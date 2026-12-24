# 10.0 to 10.5 GHz for a drone FMCW radar: rules, neighbours, prior art

**A survey of 2026-12-24 by Claude Fable as a subagent (with a second agent for the prior art), asked while starting DroneSAR-X; filed
as handed back, the same hour.** [../XBAND.md](../XBAND.md) says what the design made of it; [REGULATORY.md](REGULATORY.md) is the
C-band head's. Read by the main session before filing: the whole report; the script, which was run again and gives the same
figures; and, in the eCFR text the survey saved, the three passages the design turns on: the 5 cm and 3 cm rows of 97.305(c)
("... SS, test, pulse" and "... SS, test"), 97.305(b), and footnote US128. They read as quoted below. Not checked again: the
other rule texts and the web pages. **It is not legal advice, and the licensee decides.**

Researched 2026-12-24. **Not legal advice**: what the texts say, what was computed from them, and what stays a question for
the licensee. Nothing here was measured by us.

Marks: **text** = read in the rule's or document's own text (fetched this session); **snippet** = a search result's summary
only; **memory** = recollection, unchecked; **computed** = our arithmetic, script `sim/xband_rfi.py`.

Rule text is from the **eCFR's API, issue of 2026-12-18 ("up to date as of 2026-12-22")**, fetched 2026-12-24, not kept in this repository. Cornell LII was not used.

## The short version

1. **The band and the emission.** 10.0 to 10.5 GHz is amateur, secondary, all classes from Technician; "test" is among the
   3 cm band's emissions and **pulse is not** (97.305(c), confirmed in the table). US128 forbids "pulsed emissions" in the band
   to everyone but the military. So the X-band head must be, and must look like, a frequency-modulated carrier.
2. **The January 2026 change to US128 does not touch amateurs.** It added four words, "except for the military services", so
   the Department of Defense may build pulsed systems there. The same rule added spaceborne radar (Earth exploration-satellite,
   active) at 9.9 to 10.4 GHz. Both mean more primary users over time, not a new limit on a non-pulsed amateur signal.
3. **A point the design has to settle: blanking the amplifier in the 100 us gaps.** By the emission table (2.201) a "sequence of
   pulses in which the carrier is angle-modulated during the period of the pulse" is class Q, which is pulse. A carrier that
   never switches off and flies back inside the band is class F. No ruling on a 91 % duty sweep was found. One fact in favour of
   FMCW as such: the FCC has certified an FMCW radar in this very band as emission **F3N**, under a grant that repeats "Pulsed
   emissions are prohibited".
4. **Nothing is pending that takes the band away.** WRC-23 identified 10 to 10.5 GHz for mobile broadband in twelve Region 2
   countries by footnote; the United States is not one, and Mexico's use needs US agreement. The 2025 budget law tells NTIA to
   find 500 MHz somewhere in 1.3 to 10.5 GHz; its four study bands do not include this one. A 2013 petition (RM-11715) was
   never acted on, as far as found.
5. **Occupancy is the opposite of 5.8 GHz.** No unlicensed population lives inside 10.0 to 10.5 GHz. The steady image-noise
   rise over a suburb computes to **under 0.1 dB**, against 2 to 7 dB at 5.8 GHz. What exists are single emitters, each
   identifiable: an amateur beacon on a mountain (up to 0.2 to 0.6 dB while the beam looks at it), licensed FMCW perimeter
   radars at protected sites (tens of dB within a kilometre or two, and **they would be disturbed by us as much**), military
   radars and imaging satellites (rare). The 10.525 GHz sensors are 25 MHz and more outside the sweep and need 20 to 30 dB of
   rejection; the receiver has over 100.
6. **Both band edges have a neighbour.** Below 10.0 GHz are the busiest radars in the region (measured at Los Angeles: -42 to
   -70 dBm peak into an omni antenna on a mountain, 8.9 to 10.0 GHz); above 10.5 GHz are the motion sensors. The middle,
   10.1 to 10.45 GHz, was empty in that survey.
7. **Whom the sweep reaches**: weak-signal amateurs at 10.368 GHz (a dish pointed at the drone hears a 909 Hz comb at its
   noise level out to the horizon), the two-way and satellite segments by band plan, perimeter radars, and satellite-TV
   converters only if the drone crosses a dish's own beam.
8. **Prior art.** Two radars have flown almost this waveform: TU Delft's demonstrator of 2005 (10 GHz, 520 MHz, 1 ms) and
   ImSAR's NanoSAR-B (10.0 to 10.5 GHz, 1 ms, 1 W). No hobby-built X-band drone SAR was found, and no X-band drone paper
   gives a measured isolation between its antennas. On the board: FR-4 measured 0.78 dB/inch at 10 GHz against 0.18 for
   RO4003, and builders report printed filters that moved from one batch of boards to the next.

## A. The rules

| # | rule | what it says | consequence for this radar | read |
|---|---|---|---|---|
| 1 | 97.301(a) | 3 cm band: 10.0 to 10.5 GHz in all three ITU regions, for Technician, General, Advanced and Extra; sharing notes "(a), (b), (k)" of 97.303 | The whole 500 MHz is available to the licensee | text |
| 1 | 97.303(b) | "Amateur stations transmitting in ... the 3 cm band ... must not cause harmful interference to, and must accept interference from, stations authorized by the United States Government in the radiolocation service." | Secondary to military radar, everywhere in the band. The only paragraph of 97.303 that binds a Region 2 station at 3 cm | text |
| 1 | 97.303(a) | Equality of right between services of the same category in adjacent regions | Nothing practical inland | text |
| 1 | 97.303(k) | "For amateur stations located in ITU Regions 1 and 3": 10.00 to 10.45 GHz, no interference to other nations' fixed and mobile | Does not apply in Region 2 | text |
| 1 | 97.303, note | "The Table of Frequency Allocations contains the complete, unabridged, and legally binding frequency sharing requirements" | So 2.106 below is the binding text | text |
| 1 | 97.207(c)(2), 97.209(b)(2), 97.211(c)(2) | Space, Earth and telecommand stations are each authorized the "10.45-10.50 GHz" segment, among others | The amateur-satellite segment. **No Part 97 rule restricts terrestrial amateur use of 10.45 to 10.5 GHz**; keeping out is band-plan courtesy (section B) | text |
| 2 | 97.305(c)(6)(ii) | 3 cm, entire band: "MCW, phone, image, RTTY, data, SS, test"; standards 97.307(f)(7), (8), (12). The 5 cm row is the same plus "pulse" | **Confirmed: no pulse at 3 cm.** Of the SHF and EHF rows, 3 cm is the only one without it | text |
| 2 | 97.305(b) | "A station may transmit a test emission on any frequency authorized to the control operator for brief periods for experimental purposes, except that no pulse modulation emission may be transmitted on any frequency where pulse is not specifically authorized and no SS modulation emission may be transmitted on any frequency where SS is not specifically authorized." | The whole paragraph, which TO_FETCH.md wanted. "Brief periods" is in (b), not in the 3 cm row of (c), as the earlier correction said. And (b) names the pulse exclusion a second time | text |
| 2 | 97.307(a) to (c) | No more bandwidth than necessary "for the information rate and emission type"; emissions "confined to the band"; spurious "reduced to the greatest extent practicable". Numeric limits stop at 225 MHz | A sub-harmonic of a doubled oscillator (5.0 to 5.25 GHz) or the second harmonic (20 to 21 GHz) is a spurious emission outside any amateur band: filter it | text |
| 2 | 97.313(a), (j) | Minimum power necessary; "No station may transmit with a transmitter output exceeding 10 W PEP when the station is transmitting a SS emission type" | 0.1 to 0.25 W is far inside either | text |
| 3 | 2.106, US Table, 10 to 10.5 GHz (the table's page as amended 2026-01-14, looked at as an image) | Federal 10-10.5: EARTH EXPLORATION-SATELLITE (active) 5.474A 5.474B 5.474C, RADIOLOCATION US108 G32; notes 5.479 US128 US474D. Non-Federal 10-10.45: Earth exploration-satellite (active), Amateur, Radiolocation US108; notes 5.479 US128 US474D NG50. Non-Federal 10.45-10.5: Amateur, Amateur-satellite, Radiolocation US108; notes US128 NG50. Rule parts: 90 and 97 | Amateur is secondary (lower case) to federal radiolocation and federal spaceborne radar | text (image) |
| 3 | US128, now | "In the band 10-10.5 GHz, pulsed emissions are prohibited, except for the military services, and for weather radars on board meteorological satellites in the sub-band 10-10.025 GHz. The amateur service, the amateur satellite service, and the non-Federal radiolocation service, which shall not cause harmful interference to the Federal radiolocation service, are the only non-Federal services permitted in this band. The non-Federal radiolocation service is limited to survey operations as specified in paragraph (c)(108) of this section." | No pulsed emission from an amateur station, by the allocation table as well as by Part 97 | text |
| 3 | US128, before (FCC's own table PDF, "Revised on July 1, 2022") | The same without "except for the military services, and" | The whole change is those words | text |
| 3 | 91 FR 1405 (2026-01-14, effective 2026-02-13), "Implementation of the Final Acts of ... (WRC-15), Other Allocation Issues" | "Revise footnote US128 to support the Department of Defense's development of pulsed emissions systems in the 10-10.5 GHz band for the military services." "The Commission received no comments on this proposal". It also allocates 9.2-9.3 and 9.9-10.4 GHz to Earth exploration-satellite (active), federal primary and non-federal secondary. Its Part 97 changes are to the 60 m band only | **It does not touch amateur non-pulsed emissions.** It does mean pulsed military systems and more imaging satellites will come into the band; an amateur station must accept them | text |
| 3 | US108 | "In the band 10-10.5 GHz, survey operations, using transmitters with a peak power not to exceed five watts into the antenna, may be authorized for Federal and non-Federal use on a secondary basis to other Federal radiolocation operations." | The basis of the licensed FMCW radars in section B | text |
| 3 | NG50 | "In the band 10-10.5 GHz, non-Federal stations in the radiolocation service shall not cause harmful interference to the amateur service; and in the sub-band 10.45-10.5 GHz, these stations shall not cause harmful interference to the amateur-satellite service." | Those licensed radars rank below amateurs | text |
| 3 | G32 | "Except for weather radars on meteorological satellites in the band 9.975-10.025 GHz and for Federal survey operations ..., Federal radiolocation in the band 10-10.5 GHz is limited to the military services." | The primary user is the military alone | text |
| 3 | 5.479 | "The band 9975-10 025 MHz is also allocated to the meteorological-satellite service on a secondary basis for use by weather radars." | Spaceborne; none known operating (memory) | text |
| 3 | 5.474A to D, US474D | Spaceborne radar in 9.9 to 10.4 GHz only for systems needing more than 600 MHz; they "must not cause harmful interference to, or claim protection from, ... the radiolocation service in the band 9.9-10.4 GHz" | The satellites' duty is toward radiolocation, not toward amateurs | text |
| 3 | 5.480, 5.481 | Fixed and mobile primary in 10 to 10.45 GHz in named Latin American countries (Mexico: fixed); 10.45 to 10.5 GHz in others | Not the US | text |
| 3 | 90.103(b), (c)(12), (13), (19) | Part 90 radiolocation at 10,000 to 10,500 MHz: secondary to government radiolocation; "limited to survey operations using transmitters with a peak power not to exceed 5 watts"; "Operations in this band are on a secondary basis to the Amateur Radio Service (part 97). Pulsed emissions are prohibited." | The same band holds licensed non-amateur FMCW radars, below amateurs in rank | text |
| 4 | 97.3(c)(9) | "Test. Emissions containing no information having the designators with N as the third symbol. Test does not include pulse emissions with no information or modulation unless pulse emissions are also authorized in the frequency band." | A sweep carrying no information has N as third symbol. If it is a pulse emission it is not "test" at 3 cm | text |
| 4 | 97.3(c)(6) | "Pulse. Emissions having designators with K, L, M, P, Q, V or W as the first symbol; 0, 1, 2, 3, 7, 8, 9 or X as the second symbol; A, B, C, D, E, F, N, W or X as the third symbol." | | text |
| 4 | 2.201(c) | First symbol F: "Emission in which the main carrier is angle-modulated: Frequency modulation". Under "Emission of pulses": P "Sequence of unmodulated pulses"; Q "A sequence of pulses ... In which the carrier is angle-modulated during the period of the pulse". W: "main carrier modulated, either simultaneously or in a pre-established sequence, in a combination of two or more of ... amplitude, angle, pulse" | **The question.** A carrier swept for 1 ms and switched off for 100 us, 909 times a second, can be described as Q (or W). A carrier that stays on and returns inside the band is F. The rules give no duty factor at which one becomes the other | text |
| 4 | 2.201(e), note 2 | "'information' does not include information of a constant, unvarying nature such as is provided by standard frequency emissions, continuous wave and pulse radars" | A radar's sweep is third symbol N | text |
| 4 | 2.1, "Pulsed FM Systems" | "a spread spectrum system in which a RF carrier is modulated with a fixed period and fixed duty cycle sequence. At the beginning of each transmitted pulse, the carrier frequency is frequency modulated ... In some systems the spreading function is a linear FM chirp sweep" | A third possible label for a gated chirp: spread spectrum. SS is authorized at 3 cm, but 97.311(a) allows it "only for communications between points" and 97.3(c)(8) defines it by X as second and third symbols. Not an obvious home for a radar | text |
| 4 | FCC grant, FCC ID CO6-C550-LIC (a compact FMCW surveillance radar), 2013 and 2023 | Part 90; 10001.8-10497.8 MHz, 10040.0-10460.0 MHz, 10075.0-10425.0 MHz; 0.166 W conducted; emissions **113KF3N, 76M5F3N, 49M8F3N**; antenna not over 14 dBi; "90.103(c)(19) ... Pulsed emissions are prohibited", secondary to the Amateur Radio Service | **The FCC's own designator for an FMCW radar in this band is F3N, and it certified one where pulse is forbidden.** Whether that product switches its carrier off between sweeps is not known | text of a mirror of the grant (fccid.io, through the fetch tool); the FCC's own record not opened |
| 5 | 15.245 | Field disturbance sensors, "excluding perimeter protection systems": 10500-10550 MHz, 2500 mV/m at 3 m (average detector), harmonics 25 mV/m; out-of-band 50 dB down or 15.209 | 32.7 dBm EIRP by our arithmetic. Starts where the amateur band ends | text |
| 5 | 15.205, 15.209 | Restricted bands near here: 9.0-9.2, 9.3-9.5, 10.6-12.7 GHz. 10.0 to 10.5 GHz is not restricted, so the general limit applies: 500 uV/m at 3 m above 960 MHz | -41.2 dBm EIRP: nothing useful, and no band-specific unlicensed rule inside 10.0 to 10.5 GHz | text |
| 5 | 15.517, 15.519, 15.521(a) | Ultra-wideband indoor and hand-held devices may occupy 3100 to 10,600 MHz at -41.3 dBm/MHz EIRP. "Operation onboard an aircraft, a ship or a satellite is prohibited." | The only unlicensed intentional radiators allowed inside the band; none on a drone | text |
| 5 | 90.103(c)(20), (22), (24); US59 | 10.5 to 10.55 GHz licensed: "restricted to radiolocation systems using type N0N emission with a power not to exceed 40 watts into the antenna"; 10,525 MHz "only unmodulated, continuous wave" | Traffic and speed radars beside the band | text |
| 5 | 15.5(b) | Part 15 devices must cause no harmful interference and accept what they receive | The motion sensors have no claim on the radar | text |
| 6 | WRC-23, Resolution 219 and footnote 5.480A | "administrations wishing to implement IMT consider use of the frequency band 10-10.5 GHz identified for IMT in No. 5.480A in countries in Region 2"; microcells only; base stations 30 dBW per 100 MHz at most, pointing at or below the horizon. The footnote names Brazil, Colombia, Costa Rica, Cuba, the Dominican Republic, Ecuador, Guatemala, Jamaica, Mexico, Paraguay, Peru and Uruguay; "The implementation of this identification in Mexico is subject to seeking agreement with the United States under No. 9.21"; such stations "shall not claim protection from systems in the radiolocation service" | **Not a Region 2 allocation and not the US**, which backed "no change" (snippet: a CITEL update, and a joint paper with Argentina and Canada). Near the Mexican border it could one day put base stations in the band | text (the resolution, ITU; the footnote as quoted in a Caribbean Telecommunications Union slide set of 2024, where it still carries its conference number) |
| 6 | Public Law 119-21 (2025), per CRS report R48862 of 2026-02-25 | NTIA with the FCC is "directed to identify 500 megahertz of spectrum in the 1.3-10.5 GHz range (excluding the 3.1-3.45 GHz and 7.4-8.4 GHz bands) for reallocation from federal use"; 200 MHz by July 2027, the rest by July 2029 | 10 to 10.5 GHz is inside the range by 500 MHz exactly. **NTIA's four study bands are 1675-1695, 2700-2900, 4400-4940 and 7125-7400 MHz** (spectrum.gov): not this one | text |
| 6 | Federal Register, full-text search for "10-10.5 GHz" since 2023 | Four documents, all allocation-table housekeeping (the WRC-15 and WRC-19 implementations). The WRC-19 proposal of 2026-01-14 (91 FR 1482) does not mention the band or the amateur service | No notice of proposed rulemaking on the band was found | text (search of federalregister.gov's API) |
| 6 | RM-11715 (Mimosa Networks, 2013): wireless broadband in 10.0 to 10.5 GHz under Part 90 subpart Z | Put on public notice March 2014; ARRL opposed; "The FCC has not acted on the Petition" (ARRL, 2015-03-05) | Dormant as far as found; its present status was not checked in the FCC's filing system | text (ARRL's news items of 2014-03 and 2015-03-05) |
| 6 | 91 FR 83777 (2026-12-18), the amendment the eCFR links at the top of 2.106 | Drones in the 800 MHz cellular band | Unrelated to 10 GHz | text (abstract) |

**What stays a question for the licensee** (none of these was found answered by the FCC or ARRL):

1. Is a 1 ms linear sweep with the amplifier off for 100 us between sweeps a "pulse" emission (Q) or an FM "test" emission
   (F..N)? The rule text supports both descriptions. The hardware can avoid the question: keep the carrier on and make the
   flyback inside the band, or sweep up and down with no flyback. Two facts from section C bear on it: a hobbyist's
   synthesizer overshot "by almost 100 MHz" at flyback, which at a band edge would be an emission outside the band
   (97.307(b)); and UPC's X-band radar used a triangular sweep because a sawtooth's flyback put impulses in its IF.
2. The one-way question of REGULATORY.md is unchanged and is the same at 3 cm.
3. "Test" for more than "brief periods": 97.305(c) lists test for the 3 cm band without those words, as at 5 cm.

## B. Who else is there

### In the band

| emitter | frequency | power | where | effect on the radar | source |
|---|---|---|---|---|---|
| Military radars: "weapons control radar systems onboard aircraft" | 10.0-10.5 GHz | ITU's examples in this range are CW or FMCW track radars: airborne 1.5 kW into 35.5 dBi; shipborne 13.3 kW into 43 dBi; ground (trailer) 14 kW into 42.2 dBi | Ranges, ships, aircraft. Around southern California that means the sea ranges and desert ranges (memory; no source naming a site was opened) | Rare and unpredictable. Computed: an airborne one at 50 km, sidelobe to back lobe, -93 dBm, +1.3 dB on a sweep; main beam on the drone, -57 dBm, +31 dB. Primary user: accept it | NTIA Federal Spectrum Use Summary 2010 (text); ITU-R M.1796-3 tables 1 to 3, systems A4, S2, G4 (text) |
| The same, from 2026 | 10.0-10.5 GHz | pulsed systems now allowed to the military | | Future | 91 FR 1405 (text) |
| **Measured at Los Angeles, 1995** | 8.5-10.55 GHz | From a peak above the basin, omni antenna, 3 MHz, peak detector, 35 scans: radar signals -42 to -70 dBm from 8.9 to 10.0 GHz; a few to about -73 dBm between 10.0 and 10.1 GHz; **noise only (-82 to -86 dBm) from 10.1 to 10.6 GHz**. "All signals observed in this band are generated by radars ... maritime surface-search and airborne search and navigation units." 10.55 to 13.25 GHz: "No signals were observed" | | The only measurement found. Old, and not sensitive enough to see a milliwatt sensor | NTIA TR-97-336, figure 38 and its commentary (text; the figure looked at) |
| **Licensed FMCW perimeter radars** (Part 90, "survey operations") | channels inside 10.0-10.5 GHz; one maker's sheet says "10-10.6 GHz, FCC Certified" | 0.166 W conducted, antenna to 14 dBi: 36 dBm EIRP at most; sweeps of 50 or 77 MHz | Electrical substations, refineries, power plants and the like (the maker's words). **How many, and where, was not found**: they are site licences, so the FCC's licence search by frequency and place would show them | Computed: 500 m away with both beams aligned, -54 dBm, +34 dB; at 3 km +14 dB; at 3 km outside both beams +0.05 dB. On all the time. **And it is a victim: see below** | Grant CO6-C550-LIC (text, mirror); maker's sheet (text) |
| Amateur beacons | 10368.3-10368.4 MHz | One on a southern California mountain: 1.3 W, 1.5 dB of feed loss, "14 dBi gain, omni-directional, horizontal polarization": 44 dBm EIRP; a second on the coast | Mountain tops; continuous | Computed, line of sight, the radar's beam toward it (12 dBi): 50 km, -91 dBm, +0.6 dB; 100 km, +0.2 dB; outside the beam, +0.01 dB. A carrier at a known frequency: it crosses the IF as a chirp in the same 20 us of every sweep and can be cut out. Horizontal polarization: mostly the H channel | The society's beacon pages (text; the pages are years old, present status not checked) |
| Amateur weak-signal stations | 10368.0-10368.4 MHz, calling 10368.1 | Typically a few watts into a 30 to 60 cm dish (memory): 60 to 70 dBm EIRP in a 3 degree beam | Hilltops, mostly the ARRL 10 GHz and Up contest: "Third full weekend of August and September" | Only if a dish points at the drone: -67 dBm at 50 km, +16 dB on the sweeps while it transmits | ARRL band plan and contest page (text) |
| Amateur FM television | 10.4 GHz repeater inputs at two southern California mountain sites ("10.40 gHz FM in"); "10.250 gHz is the design center for Gunnplexer ... ATV" | about 1 W into a small dish (memory) | Pages from the 1990s to 2000s; **their outputs were at 3.38 and 3.48 GHz, a band amateurs have since lost, so present status is unknown** | Negligible unless near a transmitting user | The network's pages (text) |
| Wideband "Gunnplexer" FM | 10.2-10.3 GHz by band plan | 10 to 20 mW (memory) | Historical (memory) | None expected | ARRL band plan (text) |
| Amateur satellites | 10.45-10.5 GHz. QO-100: narrowband downlink 10489.500-10490.000 MHz, wideband 10491-10499 MHz | geostationary at 25.9 E | **Confirmed not visible from North America** (computed elevation from southern California -48 degrees, New York -16, St John's -1). Not true of all the Americas: eastern Brazil sees it (Recife +21 degrees; Wikipedia names Brazil as edge of coverage) | None here. No other amateur satellite downlink in the segment over the Americas is known to me (memory) | AMSAT-DL band plan (text); Wikipedia (text); arithmetic |
| Imaging-radar satellites | Umbra: 9200-10400 MHz, 1200 MHz, centre 9.8 GHz. ICEYE's fourth generation: 1200 MHz bandwidth (range not found). Capella: 9300-10000 MHz, 700 MHz: stops at the band edge | Umbra: 500 W (another line of the same page: 300 W), 10 m2 dish, 560 km | A few seconds, when one images the very place | Computed with an assumed 48 dBi and our -10 dBi back lobe: -74 dBm peak, about +2.7 dB over 400 of the 500 MHz for the seconds of the dwell | eoPortal (text, through the fetch tool); FCC filings and press (snippet) |
| Ultra-wideband devices | to 10.6 GHz | -41.3 dBm/MHz EIRP | Few products reach 10 GHz (memory) | One at the full mask across the band, outdoors at 150 m in the beam: +0.4 dB. A bound, not an expectation | 15.517, 15.519 (text) |
| Second harmonics of 5 GHz Wi-Fi | channels 36 to 48 (5.17-5.25 GHz) fall on 10.34-10.50 GHz | Rule: "All emissions outside of the 5.15-5.35 GHz band shall not exceed an e.i.r.p. of -27 dBm/MHz"; real devices are lower (memory) | Every house | At the rule's limit a harmonic is 25 to 31 dB under its 20 dBm fundamental; with 5 dB more path loss, 3 dB more noise bandwidth and the Hann weight at the sweep's upper end (0.1 to 0.9 against 2.2) it comes to 40 dB and more under the Wi-Fi effect at C-band: **of order 0.001 dB** (arithmetic from the C-band result, not in the script) | 15.407(b)(1) (text) |
| Mobile broadband | 10-10.5 GHz | 30 dBW per 100 MHz per base station at most | Not in the US. Mexico's regulator was reported in January 2026 to have "10 GHz" among bands for fixed wireless (snippet) | None today | Resolution 219 (text) |

### Beside the band

| emitter | frequency | power | where | effect | source |
|---|---|---|---|---|---|
| Motion sensors, door openers, alarm detectors | 10.500-10.550 GHz; a common module 10.520 to 10.530 GHz | Module: EIRP 12 / 15 / 20 dBm (min / typical / max), beam 80 by 40 degrees. Rule limit 32.7 dBm. The ITU's list has "intrusion detection" radars at 10.525 GHz and at **10.15-10.65 GHz** (so partly in the band): CW, 10 W into 38 to 42 dBi, beams of 1 to 2 degrees | Indoors mostly: alarm detectors (one common wired dual-technology model: "Microwave Frequency: 10.525GHz"), shop doors (10.525 or 24.125 GHz), cheap hobby modules. Count unknown | See "the 10.525 GHz sensors" below: 25 MHz or more from the sweep, never inside the IF | HB100 data sheet (text); DT8035V guide (text); 15.245 (text); M.1796-3 table 4 (text); door sensors (snippet) |
| Traffic speed radar, "X band" | 10.525 GHz +- 25 MHz | Unmodulated carrier; up to 40 W by rule; ITU's example 0.5 W into 21 dBi | Largely retired for K and Ka band; forum reports name a few eastern states (snippet, old) | One at 300 m with its beam on the drone: -38 dBm at the jack, still outside the IF | 90.103 (text); M.1796-3 G12 (text); NTIA 2010 ("automobile traffic speed-gun radars and intrusion detection radars") (text) |
| Military track radars | 10.5-10.6 and 10.5-10.68 GHz | CW/FMCW 1.5 to 14 kW; one pulsed, 70 kW peak | Ranges | As in the band | M.1796-3 G13 to G16 (text) |
| Fixed links | 10.55-10.68 GHz | "5 MHz authorized bandwidth"; in 10.6 to 10.68 GHz not over -3 dBW into the antenna | The Los Angeles survey saw none | None | 101.147(m), 5.482 (text) |
| Passive sensing and radio astronomy | 10.6-10.7 GHz | receive only | Satellites and observatories | The radar must not put its flyback, overshoot or spurs here | 2.106 (text) |
| **Radars below the band** | 8.5-10.0 GHz. Marine 9.2 to 9.5 GHz, 5 to 50 kW; airborne weather 9.3 to 9.5 GHz; precision approach and airport surface 9.0 to 9.2 GHz; military airborne multifunction "9 300-10 000" MHz, 17 kW into 32.5 dBi | "A land-based navigation radar tuned to 9400 MHz was present in 100% of ... scans" at Los Angeles | Coast, harbours, every airliner, military aircraft | Computed peaks at the jack: a ship radar at 40 km with line of sight -28 dBm; an airliner's weather radar at 10 km into our back lobe -53 dBm; a military airborne radar's sidelobe at 30 km -70 dBm, its main beam -45 dBm. All are 0.5 GHz below the sweep except the military ones, which reach the band's lower edge. A band-pass ahead of the first amplifier, and a sweep that does not start exactly at 10.000 GHz, are what the numbers ask for | NTIA 2010 (text); M.1796-3 (text); NTIA TR-97-336 (text) |
| Satellite-TV converters' oscillators | 9.75 and 10.6 GHz ("universal", European); 11.25 GHz for the US 12.2 to 12.7 GHz broadcast band; 10.75 GHz for the US 11.7 to 12.2 GHz band (memory) | Leakage at the feed: "-60 dBm max" on one data sheet | Dishes on houses, pointing 30 to 50 degrees up | **None of the US oscillators is in the band**; a European-type converter at 9.75 GHz would be 250 MHz below it. At -60 dBm and pointing at the sky, nothing | data sheets (snippet) |

### The interference estimate

Formula, from the review's finding 2: a sweep that meets an emitter of power P at the jack has its noise multiplied by
1 + w P / (N0 B). It holds for a carrier as for a Wi-Fi channel (the carrier is inside the IF band for 2 f_IF / k seconds and
the IF bandwidth cancels), and on average for another swept or pulsed emitter (P times its duty).

Inputs: B = 500 MHz; noise figure 3 dB (**assumed**; the C-band head computes 2.9): **N0 B = -84.0 dBm** (-86.8 dBm at C-band:
the wider sweep is 2.8 dB more tolerant of the same emitter). w = sin^4(pi u)/0.375 for a Hann window: 2.67 mid-sweep, 0.78 at
10.368 GHz, 0.002 at 10.475 GHz. Antenna 16 dBi, 12 degrees down, 110 m; ITU-R P.2109 building loss and P.2108 clutter at
10.5 GHz, as in the C-band model.

**Steady rise over a suburb: under 0.1 dB (computed), against 2 to 7 dB at 5.8 GHz.** The reason is not a number but an
absence: Wi-Fi's population of some 300 emitters per km2 inside the sweep has no counterpart. What the model can count:

| contribution | computed | note |
|---|---|---|
| Emitters inside 10.0 to 10.5 GHz, spread over a suburb | none to count | No unlicensed rule puts any there except ultra-wideband at -41 dBm/MHz |
| The 10.525 GHz sensors, all of them, at the jack (carrier power, not in the IF) | open country -115 dBm; suburb (35 per km2, **a guess**) **-86 dBm** (-89 to -82); commercial district or campus (300 per km2, **a guess**) **-76 dBm**; strongest single one -91 and -82 dBm | Ten times the density is 10 dB |
| Rejection that would keep them under 0.1 dB if they folded onto mid-sweep | 18 dB (suburb), 29 dB (campus) | |
| Rejection there is: the sweep never comes within 25 MHz (30 with a 5 MHz guard); at 50 MS/s the carrier folds to zero only when the synthesizer is 50, 100, 150 MHz away | filter 74, 98, 112 dB (one pole at 5.57 MHz and three at 6 MHz, **assumed** for the digitizer); with the Hann weight at those points 107 dB and more | A sweep ending at 10.450 GHz stays 75 MHz away |
| One outdoor sensor at the rule's limit, 200 m, in the beam | -50 dBm at the jack | No stage overloads: the carrier is 25 MHz or more outside the IF and is filtered before the converter (at C-band the converter's limit was -51 to -46 dBm, for Wi-Fi inside the IF) |
| A mountain beacon in line of sight | +0.2 to +0.6 dB while the beam looks at it, +0.01 dB otherwise | Removable |
| A licensed perimeter radar | +34 dB at 500 m, +14 dB at 3 km (beams aligned); +0.05 dB at 3 km off both beams | Site-dependent; the one real hazard found |

**How sure.** Of the formula: high (the review checked it against a sample-level model). Of "under 0.1 dB in a suburb":
fairly, as an order of magnitude, because it rests on what the rules allow to exist and on one old survey that saw nothing
above 10.1 GHz, not on a count. It would be wrong near a perimeter radar, near an amateur station in use, or under military
activity; and nobody has published a measurement of 10.0 to 10.5 GHz from the air over houses that I could find. **The same
listen-only flight that the C-band review asked for settles it at X-band too.** The sensor densities are guesses, but 80 dB of
margin makes them harmless.

What the estimate asks of the hardware (facts for the design, not choices): a band-pass ahead of the first amplifier for the
9 to 10 GHz radars; an anti-alias filter of the order assumed; and a sweep whose ends keep off 10.000 and 10.500 GHz.

### Whom the sweep could disturb

0.25 W into 16 dBi is 40 dBm (10 W) EIRP on boresight: +12.6 dBm/MHz mean in the beam, 54 dB over the ultra-wideband mask.
The sweep passes a receiver B wide in B/k: 5 ns for 2.5 kHz, 34 us for 17 MHz. Because it repeats, a narrow receiver hears a
comb of lines 909 Hz apart. All computed, free space, line of sight.

| victim | what it would see | reach | note |
|---|---|---|---|
| Weak-signal station at 10.368 GHz, 2.5 kHz, dish (33 dBi) pointed at the drone | mean power equal to its noise (-139 dBm) | **185 km** in our beam, 12 km in our sidelobes: in practice the radio horizon (43 km to sea level from 110 m; much farther to a mountain top) | A buzz at the noise level, on the contest weekends, from a hilltop. Its own sidelobes (0 dBi): 4 km |
| FM television repeater input, 10.4 GHz, 17 MHz, omni 12 dBi | equal to its noise (-100 dBm) at 15 km in our beam | 1 km in our sidelobes | 34 us in every 1.1 ms: sparkles on a weak picture at worst |
| **Licensed FMCW perimeter radar** (77 MHz sweep, 14 dBi; noise figure 5 dB assumed) | its noise up **29 dB at 500 m** in our beam (range down to a fifth), 6 dB in our sidelobes; 10 dB at 3 km; 2.5 dB at 10 km in our beam; nothing at 10 km in our sidelobes | several km in the beam | It ranks below amateurs (NG50, 90.103(c)(19)), but it is a security system at a substation or a plant, and a drone that blinds it will be noticed |
| Motion sensor at 10.525 GHz, outdoors | -48 to -65 dBm at its mixer at 150 to 1000 m in the beam; a walker at 5 m returns about -69 dBm (**estimate**) | | Our signal is 25 to 525 MHz from its carrier and its amplifier passes audio only. The 909 Hz gating of a blanked amplifier is in its Doppler band (13 m/s) if its mixer detects envelopes. No test or report found. **Unknown, probably harmless** |
| Police-radar detectors in cars | broadband receivers covering 10.5 to 10.55 GHz | | Outside the sweep; unknown; Part 15, no claim |
| Satellite TV, the 12.2 to 12.7 GHz band with an 11.25 GHz oscillator | **its image band is 9.80 to 10.30 GHz**. House 300 m away in our beam, sweep into the dish's far sidelobe: -62 dBm at the feed against a -90 dBm carrier. Carrier-to-interference during the 48 us crossing: 12 dB with 40 dB of image rejection, -8 dB with 20 dB | | Data sheets found give "40 dB minimum" typically and 20 dB for one model (snippet). With 40 dB: probably nothing. If the drone crosses the line from a dish to its satellite (a spot some metres wide, 90 m from the house at 110 m height): a glitch for a second |
| Imaging satellites, receiving 9.2 to 10.4 GHz | our back lobe upward is a few milliwatts EIRP | | Nothing |
| Federal radar (primary) | a 10 W EIRP sweep, less than most amateur 10 GHz stations radiate in their beams | | The duty not to interfere is real; no way to quantify without knowing the receiver |

### The ARRL band plan for 3 cm, and what a considerate sweep would weigh

Read at arrl.org/band-plan on 2026-12-24 (text):

| MHz | bandwidth | use |
|---|---|---|
| 10000-10050 | | Experimental |
| 10050-10100 | <= 100 kHz | Analog and digital; paired with 10300-10350 |
| 10100-10115 | 25 kHz to 1 MHz | paired with 10350-10365 |
| 10115-10117 | <= 50 kHz | paired with 10365-10367 |
| 10117-10120 | | Experimental |
| 10120-10125 | <= 50 kHz | paired with 10370-10375 |
| 10125-10200 | >= 1 MHz | Analog and digital, broadband; paired with 10375-10450 |
| 10200-10300 | | Wideband Gunnplexers |
| 10300-10350, 10350-10365, 10365-10367 | | the pairs of the above |
| **10367-10368.3** | 6 kHz or less | SSB, CW, digital weak-signal, NBFM; **10368.100 is the national weak-signal calling frequency** |
| **10368.3-10368.4** | 6 kHz or less | Beacons |
| **10368.4-10370** | 6 kHz or less | weak-signal |
| 10370-10375 | <= 50 kHz | paired with 10120-10125 |
| 10375-10450 | >= 1 MHz | broadband |
| **10450-10500** | | Space, Earth and Telecommand stations |

The plan has no radar or wide-sweep segment; any 300 MHz sweep crosses several. Segments by how much they matter:

| segment | why | cost of leaving it out |
|---|---|---|
| **10367 to 10370 MHz** | The only place with receivers at the thermal limit and dishes; beacons to listen for. Reach of the sweep: the horizon | Sweep 10.005 to 10.365 GHz: 360 MHz, 0.42 m. Or cross it: 5 ns per sweep. A notch made by switching the amplifier mid-sweep raises the pulse question of section A |
| **10450 to 10500 MHz** | Amateur-satellite segment (97.207, NG50, band plan). Empty over North America today. Also the end nearest the 10.525 GHz sensors, and 10.5 GHz is the band edge the flyback must not cross | Sweep to 10.450 GHz: 445 MHz, 0.34 m |
| 10000 to about 10025 MHz | Band edge beside the busiest radars; the weather-satellite footnote; where the Los Angeles survey still saw radar signals (to about 10.1 GHz) | A start at 10.005 to 10.025 GHz: 1 to 5 % of the sweep |
| 10400 MHz +- 10 | Television repeater inputs on two regional mountains, if they still exist | Reach 15 km in the beam only: flying site and direction decide |
| Channels of licensed perimeter radars | Wherever one is within some kilometres: found by a licence search, not by a band plan | Site choice |
| Contest weekends | Third full weekends of August and September, 0900 UTC Saturday to 0759 UTC Monday | Two weekends a year |

## C. Prior art at X-band

Collected by a second agent the same day; its full report, with every URL and its downloads, is
[XBAND_PRIOR_ART.md](XBAND_PRIOR_ART.md). Its marks are **opened**, **snippet**,
**memory**. It re-checked the quoted numbers against the saved text of each PDF. Pages that came through the summarizing
fetch tool have no saved copy and were not re-checked: Forstén's, the hobbyist's synthesizer, Charvat's, the "Phaser", the
patent, the printed-horn paper. I checked three of its rows against its downloads myself (the NanoSAR-B table, ARBRES's table,
Rogers' loss table): they match. "Not stated" means not in the text read.

**Headline: no hobby-built drone X-band FMCW SAR on a circuit board was found, and no X-band drone paper states a measured
transmit-to-receive isolation.** Two systems have this plan's waveform almost exactly: TU Delft's demonstrator (10 GHz,
520 MHz, 1 ms) and ImSAR's NanoSAR-B (10.0 to 10.5 GHz, 1 ms, 1 kHz, 1 W).

### Airborne and drone FMCW SARs at X-band, and the nearest others

| system | frequency, bandwidth | power | antennas | sweep | platform | range, resolution | leakage | mass, power | what went wrong | mark |
|---|---|---|---|---|---|---|---|---|---|---|
| **TU Delft demonstrator** (Meta, de Wit, Hoogeboom, Ligthart; flown 2005), <https://publications.tno.nl/publication/34609610/mLhyRO/meta-2006-signal.pdf> | 10 GHz, to 520 MHz | not stated | separate transmit and receive; type not stated | 1 ms, 1 kHz; an X-band VCO steered by a 12-bit DAC with predistortion | motor glider, 30 to 60 m/s, 240 to 380 m | 721 m at 240 m; measured 45 cm by 25 cm | IF "high pass filtered in order to remove the strong direct coupled signal"; a 0.5 us SAW delay line as a permanent linearity reference; IF sampled at 5 MHz. Receiver gain 47 dB, noise figure about 3.7 dB; VCO -113 dBc/Hz at 1 MHz | a PXI chassis and battery in a pod | the predistortion "degrades quite drastically as soon as the external conditions, e.g. temperature, change"; no band-pass ahead of the LNA, about 5 dB of noise lost | opened |
| **ImSAR NanoSAR-B**, as flown by a Korean group (Hwang and others, 2017), <https://koreascience.kr/article/JAKO201718555881112.pdf> | **10.0-10.5 GHz**, 5e11 Hz/s | 1 W at most | 12 degree beam, HH, two channels; type not stated | **1 ms, 1000 Hz**; 1.2 MHz sampling, 1024 points | aircraft, 425 m, 320 km/h | 30 to 37 cm in range, 6.5 to 8.9 cm in azimuth on a 50 cm trihedral | a delayed dechirp with about 480 m of range offset, so the slow converter covers the swath | 2008 unit "only 0.9kg"; with gimbal 3.5 lb, 30 W (snippet) | the platform's motion within a sweep had to be corrected | opened |
| **UPC ARBRES-X**, fixed wing 2013 and octocopter 2018, <https://www.mdpi.com/1424-8220/13/3/3204> | 9.65 GHz, 100 MHz, stepped, from a DDS | 30 dBm | 2 by 2 microstrip patch arrays, about 36 by 42 degrees, four of them (two transmit switched per sweep for polarization, two receive) on a levelled bar; gain not stated; cross-polar -22 dB | 20 kHz (fixed wing), 5.44 kHz (octocopter); **triangular, because "the Saw-Tooth abrupt frequency transitions causes unwanted impulses in the IF signal"** | octocopter 10.5 kg, 50 to 150 m, 6 to 9 m/s | 1500 m by 900 m illuminated; 1.5 m | "The isolation requirement has been achieved using separated transmitting and receiving antennas" (no figure); a range-compensating high-pass after the mixer; zero-IF I/Q | sensor about 2 kg, 29 W | DDS spurs; DC/DC converter noise in the image; "antenna coupling complicates notably the antenna design and location in a small UAV"; height data, not RF, limited focus | opened |
| **Florence** (2026), <https://www.mdpi.com/2072-4292/18/24/4410> | 10.5-10.6 GHz, 100 MHz | not stated | one transmit, a vertical line of receivers | 522 us | DJI M350, 12 m, 10 m/s | 30 m scene, 1.5 m | not stated | not stated | hardware is in a 2025 conference paper that could not be opened | opened |
| Dares Technology, Ku-band (2024), <https://www.mdpi.com/2072-4292/16/21/4069> | 17.2 GHz, 200 MHz | 20 to 30 dBm | three patch arrays on one face (one transmit, two receive 15 cm apart), 70 by 11 degrees | 0.1 to 2 ms; DDS and multiplier | hexacopter, to 120 m | to 1.5 km swath; 0.75 m | not stated | 5 kg, 30 W, four boards | attitude: pitch sigma 3.3 degrees | opened |
| Nittetsu, Ku-band (2019) | 12.8-12.95 GHz, 14.8 dBm, 15 dBi horn (snippet for the last three) | | horn, +-9 degrees | sweeps at 10 Hz | DJI M600, 1 m/s | | | 645 g, 5.8 W | sweep rate too slow for the speed: only +-1.5 degrees of beam usable | opened |
| TNO and TU Delft, 35 GHz (2005), <https://publications.tno.nl/publication/34607292/fY16WX/hoogeboom-2005-fmcw..pdf> | 35 GHz, 500 MHz | **18 dBm** | 24 dB gain, 6 by 28 degrees | 1 kHz sawtooth, IF to 2.5 MHz | 25 m/s, 150 m | 730 m | **"antenna isolation 52 dB"**, the only stated figure; leakage's phase-noise sidebands "could mask echo signals" | | "poor linearity of the sweep and the high noise level prevented obtaining a good SAR image" at first; next design used a DDS | opened |
| BYU microSAR and microASAR, C-band | 5.4 to 5.6 GHz, 80 to 200 MHz | 28 to 30 dBm | two 2 by 8 patch arrays, 15.5 dB, 8.5 by 50 degrees, 35 by 12 cm, two coplanar boards | 7 to 14 kHz | small UAS | | "Bi-static operation is used to maximize isolation"; feedthrough "dominates the low end of the dechirped spectrum"; a very low high-pass "has a very long impulse response", so they dechirp to 500 MHz and put the feedthrough in a SAW filter's null, which needs 14 kHz at 100 m | 2.5 kg, 35 W | | opened |
| SlimSAR (X-band converter on an L-band core), BYU YINSAR (9.9 GHz, 200 MHz), Sandia MiniSAR (Ku, 60 W), ISRO MiniSAR (X, 5.5 kg) | | | | | | | | | comparisons only | opened |

### Home-built and teaching hardware at 10 GHz

| what | facts | mark |
|---|---|---|
| **A radio amateur's 10 GHz FM-CW weather radar** (S53MV), <https://antena.fe.uni-lj.si/literatura/S53MV/wxradar/rfhead.html> | Sweep 10240 to 10272 MHz; +15 dBm, **"limited by the unwanted crosstalk between the transmitting and receiving antennas"**; two 23 dBi pyramidal horns side by side ("very low sidelobes and therefore little crosstalk. The latter is a limiting parameter in a FMCW radar"); ferrite isolators; "There are no RF bandpass filters, since bandpass filtering introduces group delays therefore making the unwanted antenna crosstalk worse"; VCO and mixer on 19 mil woven PTFE, PLL on 1 mm FR-4; absorber against box resonances. An amateur station radiating FM-CW radar at 3 cm, in Slovenia | opened |
| A hobbyist's sweeping synthesizer on JLCPCB FR-4, <https://destevez.net/?p=21454> | ADF4158 and a 4.2 to 4.45 GHz VCO; with a 51 us sawtooth the loop **"overshoots by almost 100 MHz" at flyback** | opened |
| Charvat's rail SAR | 8 to 12.4 GHz, 15 dBm, surplus parts | opened |
| ADI's "Phaser" teaching array | 8 columns of 4 patches, about 9.9 to 10.8 GHz; laminate not stated | opened |
| AERIS-10 (open hardware, pulsed, alpha) | 10.5 GHz; hybrid stack with 0.1 mm RO4350B outer cores, no solder mask on RF lines; its own simulation of a patch on that thin core: 0.48 % bandwidth, 57 % efficiency | opened |

### Building at 10 GHz on low-cost boards

| topic | finding | kind | mark |
|---|---|---|---|
| Loss, measured by the laminate's maker | 50 ohm microstrip on 30 mil, at 10 GHz: RO4003 0.176 dB/inch, **FR-4 0.782 dB/inch** (0.07 and 0.31 dB/cm) | maker's measurement | opened |
| Thin low-loss laminate | RO4350B at 10 GHz: 20 mil, conductor and dielectric 0.14 dB/inch each; 6.6 mil, conductor 0.42, dielectric 0.13 | maker's model | opened |
| FR-4 that worked | W1GHZ's 10 GHz transverter is on "ordinary FR-4" 1/32 inch thick, gold plated, with pipe-cap filters. "ordinary 1/16 inch PC boards radiate badly at frequencies above about 7 GHz" | builder | opened |
| Four layers | a 12 mil microstrip layer over planes that plated holes did not tie together: "several large suckouts, especially one at about 10.35 GHz which would not tune" | builder | opened |
| Dielectric constant drifts | "In 2024, I found that the center frequencies of all the printed filters had moved, probably because the PCB house had shifted to material with a slightly higher dielectric constant" | builder | opened |
| The same radio on both | front end on 0.5 mm PTFE-glass gives 1 to 2 dB more power and 1 to 2 dB less noise figure; mixer and 10 GHz band-pass filters stay on 0.8 mm FR-4; low loss lets HEMTs oscillate | builder | opened |
| Solder mask and plating | mask adds loss and pulls an edge-coupled filter down in frequency; ENIG adds about 0.5 dB/inch on microstrip, 1.2 dB/inch on tight coplanar (10 mil laminate) | maker's measurement | opened |
| Connectors and capacitors | cheap SMA jacks "at least 1 dB worse at 10 GHz"; one builder gained over 10 dB by changing them; 1206 capacitors against 0805: 10 dB | builder | opened |
| What others chose | 19 mil woven PTFE; 15 mil RT/duroid; 4 mil RO4350B; FR408-HR at 6.7 mil for a 12 to 18 GHz drone radar | builders | opened |
| Horns | sheet-metal horns to 25 dB from a printed template "almost always" match prediction; printed ABS horn, copper plated: 82 g, 14.7 to 17.7 dB, equal to aluminium (645 g); painted ones lose 3 to 6 dB, and one's feed contact failed "under vibration" on a drone | handbook; measured; builder | opened |
| Patch arrays | 4 by 4 on 1.6 mm RT/duroid 5880 at 10 GHz: 15.5 dBi, 510 MHz (9.69 to 10.20), 86 % (a paper's abstract). Bandwidth follows substrate height | measured | opened |
| Slotted waveguide | a 24-slot WR-90 array: "about 200 MHz bandwidth"; first try came out 150 MHz low | handbook, one measured | opened |
| Isolation between two antennas | side-by-side horns "typically on the order of -20 dB" bare, about -56 dB with wall extensions and a septum (a patent); a quarter by half wavelength wall between patch antennas helped at 6 GHz (Forstén); about 1 m of separation where there was room (Kansas, Florence). At 24 GHz, one paper: transmit and receive patch boards back to back, 55 dB measured; in one plane and close together about 27 dB (the agent's subtraction from the paper's "31.3 dB higher") | patent; builders; paper | opened |

### What the working systems share (the agent's summary, each tied to a row above)

1. Separate antennas always; the leakage that remains is taken out after the mixer: a high-pass, a range-compensating
   high-pass, or an offset dechirp. With 500 MHz in 1 ms the ground at 110 m is a 0.37 MHz beat (arithmetic).
2. 20 to 30 dBm at 9.65 to 17 GHz on drones and light aircraft; short-range systems worked at 14 to 18 dBm. The amateur's
   radar was limited by crosstalk, not by its amplifier.
3. The sweep was the first trouble of every VCO-steered radar (linearity that drifts with temperature), and synthesized
   sweeps had spurs or overshoot. TU Delft built in a delay line as a permanent linearity reference.
4. Patch arrays where mounting matters, horns where sidelobes and crosstalk matter.
5. FR-4 costs about 0.6 dB/inch more than RO4003 at 10 GHz, radiates when thick, and moves printed filters from batch to
   batch; it has been made to work at 0.8 mm where gain was cheap.

## What could not be found or read

- **A ruling or letter on any amateur radar**, FMCW or otherwise, from the FCC or ARRL; and any statement of when a gated
  sweep becomes a "pulse" emission. Neither was found; the designator F3N on a Part 90 FMCW radar is the nearest thing.
- **The FCC's own records**: the equipment grant was read on a mirror (fcc.report refused the fetch, fccid.io answered through
  the summarizing fetch tool); the electronic filing system was not searched for RM-11715's present status; the licence
  database was not searched for Part 90 radiolocation licences at 10.0 to 10.5 GHz near any site (it needs a place, which
  was not sent to an outside service).
- **Footnote 5.480A in the ITU's published Radio Regulations**: read only as quoted in a regional slide set, under its
  conference number. Resolution 219 itself was read at the ITU.
- **The United States' position at WRC-23**: a snippet only (a CITEL update: Canada's "no change" proposal "received support
  from USA"; a joint Argentina, Canada and United States paper against the identification).
- **A current federal description of use.** NTIA's summary is from 2010 and says only "weapons control radar systems onboard
  aircraft"; no source naming a southern California site or system was opened. The ranges named in this report are from
  memory.
- **Any measurement of 10.0 to 10.5 GHz occupancy later than 1995**, or any from the air. NTIA's 2012 San Diego survey
  stops at 10 GHz (snippet).
- **How many 10.525 GHz sensors there are**, and whether any drift into the band: none found; the densities used are guesses.
- **What a swept signal 25 MHz away does to a Doppler motion sensor**: no test or report found.
- **Power and frequency range of ICEYE's 1200 MHz radar; Umbra's EIRP** (a 48 dBi antenna was assumed from its 10 m2 area).
- **Present status of the two regional beacons and the 10.4 GHz television inputs**: their pages are years old.
- **Image rejection and oscillator leakage of US satellite-TV converters**: search snippets of other makers' data sheets only.
- **Police X-band radar**: who still uses it and at what power, beyond forum posts (snippet) and the ITU's 0.5 W example.
- **Mexico's plans for the band**: one snippet.
- Not researched: FAA rules; other countries' rules; RF exposure limits (97.13) beyond the arithmetic already in
  REGULATORY.md, which is the same 0.28 m for 10 W EIRP.
- **Prior art** (the second agent): no measured isolation for side-by-side X-band patch arrays or horns on a drone (a 2025
  BYU thesis on exactly that, "Isolation Structure Simulation and Measurement to Reduce Transmit-Receive Coupling in Compact
  X-band FMCW Radar", has its PDF blocked; a paper claiming "better than 64 dB" is a snippet); no amateur's own measurement of
  FR-4 loss at 10 GHz; transmit power and antennas of the Florence and TU Delft X-band radars; Chinese, Fraunhofer and
  MetaSensing X-band small FMCW SARs with numbers; what laminate consumer satellite converters use.

## Sources

Rules, **text**, eCFR API, issue 2026-12-18, fetched 2026-12-24
(`https://www.ecfr.gov/api/versioner/v1/full/2026-12-18/title-47.xml?part=P&section=S`):

- Part 97: 97.3, 97.11, 97.111, 97.113, 97.119, 97.203, 97.207, 97.209, 97.211, 97.213, 97.301, 97.303, 97.305, 97.307, 97.311, 97.313
- Part 2: 2.1, 2.106 (footnotes as text), 2.201, 2.202
- Part 15: 15.3, 15.5, 15.205, 15.209, 15.245, 15.407 (paragraph (b) only), 15.517, 15.519, 15.521
- Part 90: 90.103. Part 101: 101.147 (paragraph (m)'s heading only)
- The allocation table's page for 8.65 to 11.7 GHz as amended 2026-01-14 (an image in the rule):
  <https://img.federalregister.gov/ER14JA26.023/ER14JA26.023_original_size.png>,
  <https://img.federalregister.gov/ER14JA26.024/ER14JA26.024_original_size.png> (**text**, looked at)

Federal Register and FCC:

- 91 FR 1405, 2026-01-14, the WRC-15 implementation: <https://www.federalregister.gov/documents/2026/01/14/2026-00587/implementation-of-the-final-acts-of-the-world-radiocommunication-conference-geneva-2015-wrc-15-other> (**text**)
- 91 FR 1482, 2026-01-14, the WRC-19 proposal: <https://www.federalregister.gov/documents/2026/01/14/2026-00588/implementation-of-the-final-acts-of-the-world-radiocommunication-conference-sharm-el-sheikh-2019> (**text**, searched for the band)
- 91 FR 83777, 2026-12-18, drones at 800 MHz: <https://www.federalregister.gov/documents/2026/12/18/2026-25770/unleashing-american-drone-dominance-spectrum-rules-and-policies-for-the-operation-of-unmanned> (**text**, abstract)
- Full-text search of the Federal Register's API for "10-10.5 GHz" and "10.0-10.5 GHz" from 2023 (**text**)
- FCC Online Table of Frequency Allocations, "Revised on July 1, 2022": <https://transition.fcc.gov/oet/spectrum/table/fcctable.pdf> (**text**; old, used for the earlier wording of US128)
- Grant of equipment authorization, FCC ID CO6-C550-LIC, on a mirror: <https://fccid.io/CO6-C550-LIC> (**text**, through the fetch tool). <https://fcc.report/FCC-ID/CO6-C550-LIC/6615231.pdf> refused the fetch

International:

- Resolution 219 (WRC-23): <https://www.itu.int/en/ITU-R/terrestrial/fmd/Documents/WRC_23_Resolutions/E/RES_219(WRC-23)-E.pdf> (**text**)
- Caribbean Telecommunications Union, "WRC-23 outcome for Mobile service and IMT", 2024: <https://ctu.int/wp-content/uploads/2024/02/WRC-23-outcome-for-Mobile-service-and-IMT.pdf> (**text**)
- IARU on agenda item 1.2, 2022: <https://www.iaru.org/spectrum/iaru-and-itu/wrc-23/agenda-item-1-2-and-accompanying-resolution/> (**text**)
- Recommendation ITU-R M.1796-3 (02/2022), radars in 8 500-10 680 MHz: <https://www.itu.int/dms_pubrec/itu-r/rec/m/R-REC-M.1796-3-202202-I!!PDF-E.pdf> (**text**)
- The United States at WRC-23: <https://ctu.int/wp-content/uploads/2022/12/May-2023-CITEL-Update-Presentation.pdf>, <https://www.itu.int/dms_pub/itu-r/md/23/wrc23/c/R23-WRC23-C-0119!!MSW-C.docx> (**snippet**)

Federal spectrum use and the pipeline:

- NTIA, Federal Spectrum Use Summary, 2010-06-21: <https://www.ntia.doc.gov/files/ntia/Spectrum_Use_Summary_Master-06212010.pdf> (**text**)
- NTIA TR-97-336, Broadband Spectrum Survey at Los Angeles, 1997: <https://its.ntia.gov/publications/download/97-336_complete_rpt.pdf> (**text**; figure 38 looked at)
- NTIA TR-14-498, San Diego 2012, 108 MHz to 10 GHz: <https://its.ntia.gov/publications/details?pub=2741> (**snippet**)
- CRS R48862, 2026-02-25: <https://www.everycrsreport.com/reports/R48862.html> (**text**)
- <https://spectrum.gov/band-repurposing-studies> (**text**)

Amateur:

- ARRL band plan: <https://www.arrl.org/band-plan> (**text**); 10 GHz and Up contest: <https://www.arrl.org/10-ghz-up> (**text**)
- ARRL news: <https://www.arrl.org/news/fcc-invites-public-comment-on-petition-affecting-10-10-5-ghz-band> (2014), <https://www.arrl.org/news/league-counters-another-mimosa-move-for-10-ghz-wireless-broadband-sharing> (2015), <https://www.arrl.org/news/us-to-propose-additional-sharing-of-10-ghz-band-at-wrc-15> (2015), <https://www.arrl.org/news/just-in-amateur-spectrum-addressed-in-us-house-reconciliation-bill> (2025) (**text**)
- Beacons: <https://ham-radio.com/sbms/beacons/Frzr/FB.html>, <https://ham-radio.com/sbms/beacons/PV/PVB.html> (**text**)
- Television: <https://www.qsl.net/kc6ccc>, <https://www.qsl.net/atn/library/WhatDoYouNeed.htm>, <https://www.qsl.net/atn/library/StandardsAndPractices.htm> (**text**)
- QO-100: <https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/> (**text**), <https://en.wikipedia.org/wiki/Es%27hail_2> (**text**)

Devices:

- HB100 data sheet: <https://www.theremino.com/wp-content/uploads/files/HB100_Microwave_Sensor_Module_Datasheet.pdf> (**text**)
- DT8035V installation guide: <https://www.alarmgrid.com/documents/honeywell-dt8035v-quick-installation-guide-dated-5-2020-rev-c> (**text**, one line)
- Compact surveillance radar data sheet: <https://www.tssgroup.cz/buxus/docs/datasheety/SpotterRF%20C1050%20en%20datasheet.pdf> (**text**); <https://ipvm.com/reports/spotterrf-intensifies-intrusion-radar> (**text**)
- Umbra: <https://www.eoportal.org/satellite-missions/umbra-sar> (**text**, through the fetch tool); FCC filing <https://fcc.report/IBFS/SAT-LOA-20210616-00080/9512305.pdf> (**snippet**)
- ICEYE: <https://www.iceye.com/missions-gen4> (**snippet**). Capella: <https://docs.fcc.gov/public/attachments/DA-24-506A1.pdf> (**snippet**)
- Satellite-TV converters: <https://www.everythingrf.com/products/low-noise-blocks/swedish-microwave-ab/698-771-ku-lnb-11-25>, <https://cdn.shopify.com/s/files/1/1094/0100/files/NEX-500_series.pdf> (**snippet**)
- Police radar: <https://www.escortradar.com/blogs/news/what-band-do-police-radars-use> and forum threads (**snippet**)
- Door sensors: <https://radar-blog.innosent.de/en/10-ghz-vs-24-ghz-radar-en/> (**snippet**)
- Mexico: <https://www.intelligentcio.com/latam/2026/01/13/mexico-faces-defining-moment-for-5g-regulation-and-spectrum-policy-in-2026/> (**snippet**)

Propagation models used in the script: ITU-R P.2109 (building entry loss) and P.2108 section 3.3 (clutter), coefficients
carried over from the C-band review's script (**not re-read this session**).

Prior art: 62 pages opened and 15 snippets, each listed with its mark in section 5 of
[XBAND_PRIOR_ART.md](XBAND_PRIOR_ART.md). Those quoted above (all **opened** by the
second agent): the TU Delft thesis and the TNO 35 GHz paper (publications.tno.nl), the Korean NanoSAR-B paper
(koreascience.kr), ARBRES (<https://www.mdpi.com/1424-8220/13/3/3204> and upcommons.upc.edu), Florence
(<https://www.mdpi.com/2072-4292/18/24/4410>), Dares (<https://www.mdpi.com/2072-4292/16/21/4069>), BYU's papers (read from
web.archive.org copies of scp.byu.edu), S53MV's radar pages (antena.fe.uni-lj.si), <https://destevez.net/?p=21454>, W1GHZ's
papers (<https://www.w1ghz.org/MBT/Simple_and_Cheap_Transverter_for_10_GHz.pdf>, <https://www.w1ghz.org/xvtr/2026_W1GHZ_Transverters_Update.pdf>,
<https://www.w1ghz.org/antbook/chap2.pdf>, <https://www.w1ghz.org/antbook/ch7_part1.pdf>), Rogers' loss comparison (a copy at ure.es) and
<https://www.rogerscorp.com/-/media/project/rogerscorp/documents/articles/english/advanced-connectivity-solutions/circuit-materials-and-high-frequency-losses-of-pcbs.pdf>,
the IPC paper on solder mask and finishes (ipc.org), <https://github.com/NawfalMotii79/PLFM_RADAR>, the printed-horn
measurements (scielo.br), the patch array (jjee.ttu.edu.jo), US patent 6031504.
