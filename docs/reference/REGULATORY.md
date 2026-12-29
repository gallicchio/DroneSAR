# What the FCC's rules allow a drone radar to transmit

Read on 2026-12-23. **Not legal advice.** The rule text is quoted in short fragments from
Cornell's copies of 47 CFR (amended through January 2026, by their footers) or taken from
search results, as each line says. What is marked **our reading** is an interpretation by a
language model, to be confirmed by Jason as the licensee before anything radiates. Bench
work into cables, attenuators and loads needs none of it.

FAA rules for flying the aircraft are a separate matter and were not researched.

## Three corrections, 2026-12-24

Another of Jason's Claude sessions is planning the licences for all his drone transmitters. It read this note against the eCFR text of that
day and sent three corrections. I read each quoted passage in the saved rule text and the quotes are right; **what they mean for a radar is
still a reading, and nobody has asked the FCC or ARRL.** Nothing radiates until section 9 of the plan is settled.

1. **The larger question is who the radar is for.** 97.113(a)(3) forbids "communications in which the station licensee or control operator has
   a pecuniary interest, including communications on behalf of an employer". The exception for teachers, (iii), covers a station "used by that
   teacher as a part of classroom instruction". So Jason's own experiments may use his amateur licence; funded research or a student project
   run for the College probably may not, and needs an experimental licence (Part 5) from its first radiated test.
   **Jason, 2026-12-24: it is his own hobby, and there is no current plan to make it part of anything at the College.** So his own licence is the footing.
   Two points the review of 2026-12-24 adds, both to be read in the rule's own text before relying on them: a station flown and commanded from the ground is under
   telecommand, and 97.213(b) wants its transmission to end within three minutes if the control link fails, which a timer in the firmware does; and in 5650 to 5725 MHz
   the sweep looks, pulse for pulse, like the long-pulse radar that Wi-Fi access points are tested against (channels 132 to 144), so an outdoor access point within some 160 to
   330 m in the beam may leave its channel for half an hour. Part 15 devices must accept that (15.5(b)); neighbours need not like it. A sweep that starts at 5735 MHz avoids it.
2. **"Brief periods" is probably not the limit in this band.** 97.305(b) allows a test emission for brief periods on *any* amateur frequency;
   97.305(c) lists test and pulse among the 5 cm band's own emissions, with no such words.
3. **A beacon may be a better footing for a one-way signal**: a station "transmitting communications for the purposes of observation of
   propagation and reception or other related experimental activities" (97.3(a)(9)), which "may transmit one-way communications" (97.203(g)).
   97.203 has conditions of its own on channels, power and control, which a 275 MHz sweep would have to meet. No ruling on a radar was found.

The question to put to ARRL or the FCC becomes: *may an amateur station operating as a beacon under 97.203 send an FMCW sweep in the 5 cm band
and receive its own echoes, and does that change if the operator is a professor and the images are used in research or teaching?*

Also: at 10 to 10.5 GHz "pulsed emissions are prohibited" (footnote US128, 2.106), so a later X-band head has to stay FMCW, as planned.

## The short version

1. **No unlicensed rule fits** a radar with useful range and resolution on a drone, except
   60 to 64 GHz at tens of metres.
2. **The amateur 5 cm band (5650 to 5925 MHz) fits the hardware** and Jason holds a licence.
   The emission is permitted there as we read it. **What is not settled is whether a radar,
   a one-way transmission, is an authorized amateur transmission for more than "brief
   periods for experimental purposes".** See "the open point" below.
3. **An experimental licence (Part 5) through the College** removes that doubt, lets
   unlicensed students operate, and could allow more bandwidth. It takes weeks to months.
4. The design is the same under 2 and 3: same band, same power, same boards. So the choice
   does not hold up the design; it has to be settled before the first radiated test.

**Recommended** (before the corrections above; read point 1 first): design for 5650 to 5925 MHz; ask ARRL's regulatory desk the two questions
below; and if this becomes a class with students operating it, apply for a Part 5
conventional licence for the field site in parallel.

## 1. Unlicensed operation (Part 15)

| rule | what it allows | use to us | checked |
|---|---|---|---|
| 15.245, field disturbance sensors | 5785 to 5815 MHz at 500 mV/m at 3 m; 10500 to 10550 and 24075 to 24175 MHz at 2500 mV/m at 3 m (also 902 to 928 and 2435 to 2465 MHz at 500 mV/m) | 30 MHz is 5 m of resolution; 50 and 100 MHz are 3 m and 1.5 m | search results of the rule |
| the same, as power | 500 mV/m at 3 m is 75 mW EIRP (18.8 dBm); 2500 mV/m is 1.9 W (32.7 dBm) | antenna gain included | our arithmetic: EIRP = (E d)² / 30 |
| 15.521(a), ultra-wideband | UWB devices may not operate on board an aircraft | rules out the UWB route | search results |
| 15.255, 57 to 71 GHz, as amended in 2023 (FCC 23-35) | Field disturbance sensors **on unmanned aircraft**, 60 to 64 GHz, 20 dBm peak EIRP, below 400 ft | Legal with no licence; centimetres of resolution; range of tens of metres at that power (our estimate) | search results; a duty-cycle condition reported by a law firm's summary was not verified |
| 15.247 and 15.407 (Wi-Fi and the like at 5.8 GHz) | Digital modulation or frequency hopping for communication | A swept radar is neither | memory |

## 2. Amateur operation (Part 97)

### The band

- 97.301(a): the 5 cm band is **5.650 to 5.925 GHz** in ITU Region 2 and the 3 cm band is
  **10.0 to 10.5 GHz**, for Technician class and above. (Cornell, read by an agent)
- 97.305(c): emissions authorized across the whole 5 cm band are "MCW, phone, image, RTTY,
  data, SS, test, pulse"; across the 3 cm band the same **without pulse**. Both rows cite
  only 97.307(f)(7), (8) and (12), which concern data codes. (Cornell)
- 97.313: "the minimum transmitter power necessary", and no more than 1.5 kW. No limit
  particular to these bands. (Cornell)
- 97.307(a) to (c): no more bandwidth than necessary "for the information rate and emission
  type"; emissions confined to the band; spurious emissions "reduced to the greatest extent
  practicable". The numeric limits of (d) and (e) stop at 225 MHz. (Cornell)

### The emission

- 97.3(c)(9), **Test**: "Emissions containing no information having the designators with N
  as the third symbol." It excludes unmodulated pulse emissions "unless pulse emissions are
  also authorized in the frequency band". (Cornell)
- 97.3(c)(6), **Pulse**: designators with K, L, M, P, Q, V or W as the first symbol. (Cornell)
- **Our reading**: a continuous linear sweep that carries no information has N as its third
  symbol (no information) and so is a test emission; if it were classed as pulse instead
  (Q: a carrier angle-modulated during each pulse), pulse is authorized on 5 cm as well. On
  5 cm the emission is covered either way. On 3 cm only the test reading is available.
- 97.305(b) limits test emissions to "brief periods for experimental purposes". (Cornell,
  fragment; the whole paragraph was not quoted to us: on [TO_FETCH.md](../TO_FETCH.md))

### The open point: a radar is a one-way transmission

- 97.113(b): an amateur station may not "transmit one-way communications except as
  specifically provided in these rules". (Cornell)
- 97.111(b) lists the one-way transmissions allowed "in addition to one-way transmissions
  specifically authorized elsewhere in this part": brief transmissions to adjust the
  station, brief transmissions to establish contact, telecommand, emergency
  communications, Morse practice, information bulletins, telemetry. **Radar is not in the
  list.** (Cornell)
- 97.3(a)(46), telemetry: "A one-way transmission of measurements at a distance from the
  measuring instrument." A radar's own illumination is not that. (Cornell)
- **Our reading**: the only footing for a radar is the test emission of 97.305(b), "for
  brief periods for experimental purposes". A few minutes of imaging by a licensee
  experimenting with his own equipment is arguably that. A scheduled class exercise, run
  term after term, is harder to call brief. Amateurs have long built and run radars, and
  that pulse is authorized on this band at all suggests the rules had them in mind, but we
  found no FCC statement that says so.

**Two questions for ARRL's Regulatory Information desk** (or the FCC):

1. Is a linear FM sweep carrying no information, about 265 MHz wide in the 5 cm band at
   1 W or less, a "test" emission (or a "pulse" emission) under 97.3(c)?
2. Is transmitting it for a few minutes at a time, to form a radar image with one's own
   station, within 97.305(b), given 97.111(b) and 97.113(b)?

### What Part 97 asks of the design and the operation

| rule | requirement | consequence |
|---|---|---|
| 97.119(a), (b) | Call sign at the end of each communication and at least every 10 minutes, by CW (20 words a minute at most from an automatic keyer), phone, or the digital code in use | The head keys its own carrier at 5787.5 MHz, 18 words a minute, before the first sweep and after the last; `fly.py` refuses an antenna without `--call`, and more than nine minutes in one recording (`firmware/dronesar_head/morse.py`; simulated, 2026-12-29). A CW emission is allowed on any frequency the operator may use (97.305(a), read 2026-12-29) |
| 97.307(b) | Emissions confined to the band; no keyclick interference beside them | 5 MHz guards; PA blanked during retrace and settling. The Morse's edges are walked, 0.25 dB each 41 us: 1/280000 of its power lies more than 5 kHz off, a hard switch puts 1/3300 there (`sim/key_click.py`) |
| 97.313(a) | Minimum power necessary | Step attenuator; the detector reports the power |
| 97.307(c) | Spurious emissions as low as practicable | Low-pass after the PA |
| 97.303(b) | No harmful interference to, and accept interference from, US Government radiolocation, in both bands | Amateurs are secondary; choose site and sub-band accordingly |
| 97.303(r)(2) | 5.850 to 5.925 GHz: likewise toward fixed-satellite uplinks and the Intelligent Transportation System service | The top 75 MHz is the delicate part; a setting to sweep 5650 to 5850 MHz only (200 MHz, 0.75 m) is worth having |
| 97.303(e) | Accept interference from ISM equipment in 5.725 to 5.875 GHz | Wi-Fi will be in the receiver: hence the band-pass and the IF filtering |
| 97.11 | On an aircraft: approved by the pilot in command, separate from and independent of the aircraft's other radio apparatus, no interference to it, no hazard | The payload is self-contained already. Whether 97.11 is meant for unmanned aircraft we did not establish |
| 97.113(a)(3)(iii) | A teacher may be paid while an amateur station is used "as a part of classroom instruction at an educational institution" | Jason may run it in a class |
| 97.7, 97.105 (memory) | A licensed control operator is responsible for every transmission | Jason (or another licensee) at the controls; unlicensed students do not operate it alone |
| 97.13(c) (memory) | The licensee evaluates RF exposure | Our arithmetic: 1 W into 10 dBi is 10 W EIRP, which falls to 1 mW/cm² (the general-population limit from 1.5 to 100 GHz: [47 CFR 1.1310](https://www.law.cornell.edu/cfr/text/47/1.1310), table 1, by a search of 2026-12-29) at 0.28 m on boresight; at 100 mW, 0.09 m. Nobody is that near a flying antenna; keep clear of it on the bench |

Jason holds the highest class of licence (Amateur Extra; he wrote "Expert Class",
2026-12-23), and will operate on it himself at this stage. Any class from Technician up has
the whole band.

From memory, not checked: analog and digital FPV video links use 5.65 to 5.95 GHz, the
radar's own band, so none can run on the airframe during a radar flight (PLAN.md,
section 8); terminal Doppler weather radars operate at 5600 to 5650 MHz, just
below the band; the amateur-satellite service has sub-bands near 5650 to 5670 and 5830 to
5850 MHz; Wi-Fi's upper band is 5725 to 5850 MHz (with newer rules extending it to 5895).

## 3. Experimental licence (Part 5)

From search results of Part 5 and the FCC's pages; not read in full.

- A **conventional experimental licence** is applied for on Form 442 in the Experimental
  Licensing System, for a stated place, band, emission and power. A **special temporary
  authority** covers up to six months.
- **Program licences** are for colleges and research bodies meeting set criteria; the
  summaries we saw tie them to graduate research programmes, which an undergraduate college
  may not meet. Not confirmed.
- Radar bands are shared with federal users, so an application is coordinated with NTIA,
  which takes time.
- What it buys: operation by people without amateur licences; no question about one-way
  transmissions; possibly more bandwidth than an amateur band (resolution), if granted.

## 4. Other bands, if the band is ever reopened

| band | bandwidth, resolution | how | note |
|---|---|---|---|
| 5650 to 5925 MHz | 275 MHz, 0.55 m | amateur, or experimental | the plan |
| 10.0 to 10.5 GHz | 500 MHz, 0.30 m | amateur (test only: no pulse), or experimental | the later head |
| 24.00 to 24.25 GHz | 250 MHz, 0.60 m | amateur; or 100 MHz unlicensed at 1.9 W EIRP | radar chips exist; short range |
| 60 to 64 GHz | 4 GHz, 4 cm | unlicensed on drones, 20 dBm peak EIRP | tens of metres |
| 3.3 to 3.5 GHz (9 cm) | | amateur status changed in recent years (memory) | not looked into |

## Sources

Rule text read (Cornell Legal Information Institute, by a fetch agent, 2026-12-23):

- <https://www.law.cornell.edu/cfr/text/47/97.3>, <https://www.law.cornell.edu/cfr/text/47/97.11>,
  <https://www.law.cornell.edu/cfr/text/47/97.111>, <https://www.law.cornell.edu/cfr/text/47/97.113>,
  <https://www.law.cornell.edu/cfr/text/47/97.119>, <https://www.law.cornell.edu/cfr/text/47/97.301>,
  <https://www.law.cornell.edu/cfr/text/47/97.303>, <https://www.law.cornell.edu/cfr/text/47/97.305>,
  <https://www.law.cornell.edu/cfr/text/47/97.307>, <https://www.law.cornell.edu/cfr/text/47/97.313>

Found by search (result text, not the full documents):

- Part 15.245: <https://www.law.cornell.edu/cfr/text/47/15.245>,
  <https://www.ecfr.gov/current/title-47/chapter-I/subchapter-A/part-15/subpart-C/subject-group-ECFR2f2e5828339709e/section-15.245>
- Part 15 subpart F (ultra-wideband): <https://www.ecfr.gov/current/title-47/chapter-I/subchapter-A/part-15/subpart-F>,
  <https://ecfr.io/Title-47/Section-15.521>
- Part 15.255 and the 2023 order: <https://www.federalregister.gov/documents/2023/07/24/2023-15367/fcc-empowers-short-range-radars-in-the-60-ghz-band>,
  <https://www.fcc.gov/document/fcc-empowers-short-range-radars-60-ghz-band-0>,
  <https://www.govinfo.gov/content/pkg/CFR-2024-title47-vol1/pdf/CFR-2024-title47-vol1-sec15-255.pdf>,
  <https://www.wiley.law/alert-New-60-GHz-Rules-Offer-Flexibility-for-Radar-and-WiGig-Innovation>
- Part 97: <https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97>,
  <https://www.arrl.org/part-97-text>,
  <https://www.govinfo.gov/content/pkg/CFR-2024-title47-vol5/pdf/CFR-2024-title47-vol5-sec97-305.pdf>
- Part 5: <https://www.ecfr.gov/current/title-47/chapter-I/subchapter-A/part-5>,
  <https://www.law.cornell.edu/cfr/text/47/part-5/subpart-B>,
  <https://www.federalregister.gov/documents/2013/04/29/2013-08528/radio-experimentation-and-market-trials-streamlining-rules>,
  <https://apps.fcc.gov/oetcf/els/misc/ELS>

## Added 2026-12-24: the X-band survey, and two things it settles here

[XBAND_RULES.md](XBAND_RULES.md) is the same reading for 10.0 to 10.5 GHz, from the eCFR's own text (issue of 2026-12-18). Two of its
findings bear on this page:

- **The whole of 97.305(b)**, which this page had only in part: "A station may transmit a test emission on any frequency authorized to
  the control operator for brief periods for experimental purposes, except that no pulse modulation emission may be transmitted on
  any frequency where pulse is not specifically authorized and no SS modulation emission may be transmitted on any frequency where SS
  is not specifically authorized." "Brief periods" is in (b); the band rows of (c) list "test" without those words, at 5 cm and at
  3 cm alike.
- **The 5 cm row of 97.305(c) lists pulse; the 3 cm row does not**, and footnote US128 forbids pulsed emissions at 10 to 10.5 GHz to
  all but the military. So the C-band head may switch its amplifier off between sweeps without a question, and an X-band head may not
  until somebody with authority says that a sweep with gaps is not a pulse. No ruling either way was found.

