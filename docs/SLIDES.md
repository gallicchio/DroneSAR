# Slides

Every picture and film of [the three tutorials](../README.md#three-tutorials), with the one thing each is there to say. They are made to stand alone on a slide: each carries its own
headline, and the small print in a corner says what kind of number it shows. **Nothing here is measured**: no board is built yet, and every figure is computed from the design's own scripts.

| form | where | for |
|---|---|---|
| PNG, 2560 pixels wide (films' stills smaller) | `docs/images/` | any slide; click a picture below for the full size |
| SVG, letters as outlines | `docs/slides/` | diagrams and charts on a large screen or in print, sharp at any size |
| MP4 | `docs/slides/` | the animations, at twice the page's size, the last frame held for two seconds; each caption stands long enough to be read |
| GIF | `docs/images/sar/`, `circuit/` and `board/` | the same animations as the page shows them, where a film cannot be played |

The page of the tutorials weighs about 100 MB, most of it films: for a talk take a clone of the repository along, not the browser.

`python3 tutorial/make.py` makes all of them again from the design (5 to 15 minutes); `python3 tutorial/slides_index.py` writes this page.

**A path through them for a first talk of half an hour**, by the names in the tables below: `three` (what this has to do with your own instruments: shown quickly here, and once more at the end, when its words have been explained), `hero` (what it makes), `whole` (one sweep through the whole radar), `air`, `first`, `mixer`, `delay`, `chord`, `arrow` (the ideas in the order the signal meets them), `phase`, `walk`, `pair`, `slits` (the sum that makes the picture), `twice` (the same sum as in a sweep) and `voxels` (sixteen flights, one above the other, give height), `selfcal` (the path, found in the echoes), `five` (what the method asks, and which part of the board answers), `lock`, `bits`, `packet`, `fold`, `twin` (the whole chain on a model: it works on paper), `journey`, `line_wave` and `walk_in` (the same as copper), `pod_front` (the thing itself). For a short one: `hero`, `delay`, `phase`, `walk`, `slits`, `selfcal`, `five`, `journey`, `pod_front`. The rest are for the questions afterwards, and [the likeliest questions have answers](QUESTIONS.md). Some tell one thing twice, once as a film and once as a still: show `journey` or else `tour` and `path`, `ring` or else `cans`, `back` or else `opening`. The levels are all drawn for 100 mW; only `heat` speaks of 250. The films of the long path run 11 minutes together, those of the short one 5.

**For an audience that builds receivers and qubit readouts rather than radars**, the electronics by itself, each a thing that any such board meets: `three` (the same blocks in three instruments), `first` (amplify first), `arms` and `wander` (one oscillator in both arms: its noise cancels), `lock` (an oscillator held to a clock), `fold` (filter, then sample), `sum` (averaging arrows and averaging powers), `streak` and `strangers` (interference, found and taken out), `line_wave`, `back` and `load` (what copper does at 5.8 GHz), `ring` and `threshold` (a shield is a cavity, and an amplifier in a cavity is a laser's recipe), `walk_in` (all of it at once, on the real copper), `gates` (a program draws the board, and the main checks have first caught planted faults). Its films run 8 minutes.

## 1. The method: how a flight becomes an image

*The words for these are in [the page](../README.md#how-a-flight-becomes-an-image).*

| | says | files |
|---|---|---|
| <a href="images/sar/hero.gif"><img src="images/sar/hero.gif" width="300"></a> | The whole idea in ten seconds: fly 40 m past a farm, and the picture sharpens as the echoes are added with their phases. | [MP4](slides/hero.mp4) 10 s<br>[GIF](images/sar/hero.gif) 900 × 442 |
| <a href="images/sar/patch.gif"><img src="images/sar/patch.gif" width="300"></a> | An antenna patch is a resonator that leaks: the field under two patches through one period, solved from the panel's own copper. | [MP4](slides/patch.mp4) 4 s<br>[GIF](images/sar/patch.gif) 960 × 599 |
| <a href="images/sar/leaving.gif"><img src="images/sar/leaving.gif" width="300"></a> | The wave leaves the panel as a broad beam, for H and for V. The antenna alone cannot tell one direction from another; the flight will. | [MP4](slides/leaving.mp4) 4 s<br>[GIF](images/sar/leaving.gif) 960 × 541 |
| <a href="images/sar/bounce.gif"><img src="images/sar/bounce.gif" width="300"></a> | Why anything comes back: smooth ground sends the wave onward, rough ground scatters a little home, a wall on the ground sends much. | [MP4](slides/bounce.mp4) 8 s<br>[GIF](images/sar/bounce.gif) 980 × 590 |
| <a href="images/sar/echo.gif"><img src="images/sar/echo.gif" width="300"></a> | One sweep over the farm: the echoes return in the order of their distances, 2 µs for 300 m. | [MP4](slides/echo.mp4) 8 s<br>[GIF](images/sar/echo.gif) 800 × 731 |
| <a href="images/sar/sweep.png"><img src="images/sar/sweep.png" width="300"></a> | The trick of a sweeping radar: multiply the echo by what is being sent, and delay becomes pitch. An FFT then sorts by distance, to 0.57 m. | [PNG](images/sar/sweep.png) 2200 × 1638 |
| <a href="images/sar/phase.gif"><img src="images/sar/phase.gif" width="300"></a> | Fly past one reflector: the echo's size hardly notices, and its phase turns four times. The direction is in the phase. | [MP4](slides/phase.mp4) 8 s<br>[GIF](images/sar/phase.gif) 960 × 669 |
| <a href="images/sar/matrix.png"><img src="images/sar/matrix.png" width="300"></a> | What the recorder holds after a flight: stripes by distance, and in their phase the place along the track. | [PNG](images/sar/matrix.png) 2400 × 1052 |
| <a href="images/sar/walk.gif"><img src="images/sar/walk.gif" width="300"></a> | Feynman's arrows: undo the phase that a guessed spot would have made, and lay the echoes head to tail. For the right spot they run straight; for a wrong one they curl up. | [MP4](slides/walk.mp4) 11 s<br>[GIF](images/sar/walk.gif) 960 × 569 |
| <a href="images/sar/pair.gif"><img src="images/sar/pair.gif" width="300"></a> | Two reflectors at the same distance, 5 m apart along the track: one peak in every sweep, and two in the sum. Turned back for the place of one, its arrows line up and the other's curl up. | [MP4](slides/pair.mp4) 41 s<br>[GIF](images/sar/pair.gif) 1280 × 720 |
| <a href="images/sar/slits.gif"><img src="images/sar/slits.gif" width="300"></a> | For everyone who knows Young's two slits: one place on the track lights a broad patch, two give stripes, forty a grating, and with the gaps filled one stripe is left. Why the flight must be long, and why echoes must be taken close together. | [MP4](slides/slits.mp4) 60 s<br>[GIF](images/sar/slits.gif) 1280 × 720 |
| <a href="images/sar/twice.png"><img src="images/sar/twice.png" width="300"></a> | The hinge between the two halves of the method: a sweep of 265 MHz makes the picture sharp in distance and a flight of 40 m makes it sharp along the track, by one and the same sum of turned arrows. Show it after `slits`, or when somebody asks why the resolution has two formulas. | [PNG](images/sar/twice.png) 2560 × 1440 |
| <a href="images/sar/selfcal.gif"><img src="images/sar/selfcal.gif" width="300"></a> | The drone's path, found in the echoes. A satellite receiver's error bends one reflector's row of arrows and smears its spot; read off the brightest echoes and taken away, the row straightens. For radio astronomers: self-calibration. | [MP4](slides/selfcal.mp4) 47 s<br>[GIF](images/sar/selfcal.gif) 1280 × 720 |
| <a href="images/sar/tracks.png"><img src="images/sar/tracks.png" width="300"></a> | The same echoes focused with three beliefs about the path, before and after self-calibration: the line the drone was told to fly, a satellite receiver alone, a receiver with its base station and the motion sensor. | [PNG](images/sar/tracks.png) 2560 × 1440 |
| <a href="images/sar/rings.gif"><img src="images/sar/rings.gif" width="300"></a> | The same as a picture: each sweep paints rings on the ground, and the rings agree only where something stands. | [MP4](slides/rings.mp4) 10 s<br>[GIF](images/sar/rings.gif) 960 × 679 |
| <a href="images/sar/compare.png"><img src="images/sar/compare.png" width="300"></a> | The same samples added without phase, with phase, and with the track wrong by 1 cm: why the drone's place must be known to millimetres. | [PNG](images/sar/compare.png) 2520 × 1010 |
| <a href="images/sar/pol_turns.png"><img src="images/sar/pol_turns.png" width="300"></a> | Two polarizations are sent by turns, and both receivers always listen: four images from one flight. | [PNG](images/sar/pol_turns.png) 1960 × 640 |
| <a href="images/sar/pol_kinds.gif"><img src="images/sar/pol_kinds.gif" width="300"></a> | What four kinds of things do to H and to V: three plates send both back alike, two turn one over, the same two at 45° exchange them, a twig answers only along itself. | [MP4](slides/pol_kinds.mp4) 4 s<br>[GIF](images/sar/pol_kinds.gif) 1040 × 583 |
| <a href="images/sar/pol_images.png"><img src="images/sar/pol_images.png" width="300"></a> | The farm in HH, VV and HV, and their sums and differences as colours: the image now says what kind of thing reflects, not only how strongly. | [PNG](images/sar/pol_images.png) 2080 × 1868 |
| <a href="images/sar/layover.png"><img src="images/sar/layover.png" width="300"></a> | One pass gives a flat picture: a high thing near by and a low thing further off are the same to it. The barn's eave lands in front of its own wall. | [PNG](images/sar/layover.png) 1960 × 1260 |
| <a href="images/sar/fringes.png"><img src="images/sar/fringes.png" width="300"></a> | Fly the line again 2.4 m higher: the phase between the two images draws height as rings, one turn for each 3.2 m. | [PNG](images/sar/fringes.png) 2400 × 1072 |
| <a href="images/sar/voxels.gif"><img src="images/sar/voxels.gif" width="300"></a> | Sixteen passes are a synthetic antenna 9 m high: the same sum once more, upward, and the farm in three dimensions. | [MP4](slides/voxels.mp4) 7 s<br>[GIF](images/sar/voxels.gif) 760 × 484 |

## From the method to the board, on one page

*The words for these are in [the page](../README.md#three-tutorials).*

| | says | files |
|---|---|---|
| <a href="images/board/five.png"><img src="images/board/five.png" width="300"></a> | Five things the method asks, the block that answers each, and where that block stands on the board. The hinge of the talk. | [PNG](images/board/five.png) 2560 × 1440<br>[SVG](slides/five.svg) |

## 2a. The circuit's eight ideas in films, for a first meeting

*The words for these are in [the page](../README.md#the-ideas-before-any-detail).*

| | says | files |
|---|---|---|
| <a href="images/circuit/whole.gif"><img src="images/circuit/whole.gif" width="300"></a> | The one to show first: one sweep followed through the whole radar in thirteen steps, from the clock's tick to the picture of the ground, with what the signal is and how large at each. | [MP4](slides/whole.mp4) 93 s<br>[GIF](images/circuit/whole.gif) 1280 × 720 |
| <a href="images/circuit/air.gif"><img src="images/circuit/air.gif" width="300"></a> | Idea 1. The air is a delay line: a piece of the sweep keeps its frequency while the oscillator climbs on, and it spreads twice on the way. | [MP4](slides/air.mp4) 28 s<br>[GIF](images/circuit/air.gif) 1280 × 720 |
| <a href="images/circuit/first.gif"><img src="images/circuit/first.gif" width="300"></a> | Idea 2. Amplify first: every stage adds noise, and behind gain it hardly shows. With the amplifier first the receiver loses 2.9 dB of the gap between echo and noise; without it, 17.5. | [MP4](slides/first.mp4) 48 s<br>[GIF](images/circuit/first.gif) 1280 × 720 |
| <a href="images/circuit/mixer.gif"><img src="images/circuit/mixer.gif" width="300"></a> | Idea 3. A mixer multiplies, and the product of two tones holds their difference: 5.8 GHz comes down to half a megahertz. | [MP4](slides/mixer.mp4) 16 s<br>[GIF](images/circuit/mixer.gif) 1280 × 720 |
| <a href="images/circuit/delay.gif"><img src="images/circuit/delay.gif" width="300"></a> | Idea 4. One distance, one pitch: move the reflector away and its tone climbs, while the transmitter's own tone stays where it is, under the filter. | [MP4](slides/delay.mp4) 12 s<br>[GIF](images/circuit/delay.gif) 1280 × 660 |
| <a href="images/circuit/arrow.gif"><img src="images/circuit/arrow.gif" width="300"></a> | Idea 5. Mixed twice, an echo becomes an arrow: its length is the echo's strength, its angle the phase, its rate of turning the distance. | [MP4](slides/arrow.mp4) 23 s<br>[GIF](images/circuit/arrow.gif) 1280 × 720 |
| <a href="images/circuit/lock.gif"><img src="images/circuit/lock.gif" width="300"></a> | Idea 6. A phase-locked loop: count the oscillator's waves against a clock and correct; step the count, and that is the sweep. | [MP4](slides/lock.mp4) 25 s<br>[GIF](images/circuit/lock.gif) 1280 × 720 |
| <a href="images/circuit/bits.gif"><img src="images/circuit/bits.gif" width="300"></a> | Idea 7. From volts to numbers: sample, filter, and keep the one measurement in fifteen that says it all. | [MP4](slides/bits.mp4) 22 s<br>[GIF](images/circuit/bits.gif) 1280 × 720 |
| <a href="images/circuit/packet.gif"><img src="images/circuit/packet.gif" width="300"></a> | Idea 7, and then: what goes down the wire. Four numbers at every instant, 160 instants to a packet, and a head that says which sweep, when, and which antenna. A lost packet is a known gap. | [MP4](slides/packet.mp4) 42 s<br>[GIF](images/circuit/packet.gif) 1280 × 720 |
| <a href="images/circuit/fold.gif"><img src="images/circuit/fold.gif" width="300"></a> | Idea 7, why the filter comes first: 47 MHz and 3 MHz give the same measurements, like a coach wheel in a film. | [MP4](slides/fold.mp4) 43 s<br>[GIF](images/circuit/fold.gif) 1280 × 720 |
| <a href="images/circuit/chord.gif"><img src="images/circuit/chord.gif" width="300"></a> | Idea 8. A chord taken apart: a Fourier transform turns the sum of many tones into a list of distances, in cells of 0.57 m that the sweep's width sets. | [MP4](slides/chord.mp4) 29 s<br>[GIF](images/circuit/chord.gif) 1280 × 720 |

## 2b. The circuit as a design: how the method becomes electronics

*The words for these are in [the page](../README.md#the-same-as-a-design).*

| | says | files |
|---|---|---|
| <a href="images/circuit/wander.gif"><img src="images/circuit/wander.gif" width="300"></a> | For the picture of the two arms, as a film: an oscillator's wandering phase, the same wander a delay ago, and their difference. After the leakage's 5 ns nearly nothing is left (30 dB down at 1 MHz); after an echo's 2 microseconds, all of it. | [MP4](slides/wander.mp4) 35 s<br>[GIF](images/circuit/wander.gif) 1280 × 720 |
| <a href="images/circuit/chain.png"><img src="images/circuit/chain.png" width="300"></a> | The whole radar on one page: one oscillator feeds the transmitter and both mixers; two receivers, each I and Q; one clock. | [PNG](images/circuit/chain.png) 2787 × 1568<br>[SVG](slides/chain.svg) |
| <a href="images/circuit/loop.png"><img src="images/circuit/loop.png" width="300"></a> | The sweep is a straight line because a loop holds it to the clock, not because the oscillator is straight. | [PNG](images/circuit/loop.png) 2560 × 1320<br>[SVG](slides/loop.svg) |
| <a href="images/circuit/levels.png"><img src="images/circuit/levels.png" width="300"></a> | A ladder of powers: 1.6 mW becomes 100 mW on the way out, and 0.13 pW becomes 2 mV on the way back, with the leakage 62 dB over the echo in the same chain. | [PNG](images/circuit/levels.png) 2560 × 1320<br>[SVG](slides/levels.svg) |
| <a href="images/circuit/band.png"><img src="images/circuit/band.png" width="300"></a> | The radar hears its own transmitter 62 dB louder than the echo, but at a pitch 400 times lower: a filter that sorts by pitch has sorted by distance. | [PNG](images/circuit/band.png) 2560 × 1320<br>[SVG](slides/band.svg) |
| <a href="images/circuit/arms.png"><img src="images/circuit/arms.png" width="300"></a> | The radar is an interferometer with unequal arms and one oscillator: its phase noise cancels on the short arm, and that sets how good the antennas' isolation must be. | [PNG](images/circuit/arms.png) 2560 × 1320<br>[SVG](slides/arms.svg) |
| <a href="images/circuit/timing.png"><img src="images/circuit/timing.png" width="300"></a> | One 50 MHz clock steps the sweep, takes the samples and stamps the time, so phase can be compared from sweep to sweep. | [PNG](images/circuit/timing.png) 2560 × 1320<br>[SVG](slides/timing.svg) |
| <a href="images/circuit/thin.png"><img src="images/circuit/thin.png" width="300"></a> | The FPGA keeps the one band that can hold an echo: 350 MB/s become 25.7. | [PNG](images/circuit/thin.png) 2560 × 1320<br>[SVG](slides/thin.svg) |

## 2c. The whole chain, tried on a model before it is built

*The words for these are in [the page](../README.md#8-the-whole-chain-tried-before-it-is-built).*

| | says | files |
|---|---|---|
| <a href="images/twin.png"><img src="images/twin.png" width="300"></a> | The first tutorial's farm through a model of the circuit as designed, read back from the recorder's own file: the same image. And why: one sweep at the converter on one axis, with the leakage, the filters, the echoes and the noise each in its place. | [PNG](images/twin.png) 3200 × 1800 |
| <a href="images/circuit/sum.gif"><img src="images/circuit/sum.gif" width="300"></a> | Why an echo under the noise in every sample is still seen: added in step, echoes grow as N and noise as the square root of N. 12 million samples, 71 dB; the same data averaged as powers, as a radiometer would, shows a bump of 0.9 %, lost in the scatter of 1.7 %. | [MP4](slides/sum.mp4) 41 s<br>[GIF](images/circuit/sum.gif) 1280 × 720 |
| <a href="images/circuit/streak.gif"><img src="images/circuit/streak.gif" width="300"></a> | Interference in six steps, for a first meeting: the sweep crosses a Wi-Fi channel, the short streak lies over every distance, the next sweep gives it away, a hole is no better, and filling the hole brings the weak echoes back. | [MP4](slides/streak.mp4) 43 s<br>[GIF](images/circuit/streak.gif) 1280 × 720 |
| <a href="images/circuit/strangers.png"><img src="images/circuit/strangers.png" width="300"></a> | The same with a whole flight. Every line is one sweep with the ground taken away, and what is left are bursts of Wi-Fi and clocks. Cutting them out makes the picture far worse, because a sweep with holes smears; working out what the ground would have said there brings it back. | [PNG](images/circuit/strangers.png) 2560 × 1440 |
| <a href="images/twin_cases.png"><img src="images/twin_cases.png" width="300"></a> | The same farm eight ways: at 300 m and at 1 km, with 100 and 250 mW, with 57 dB between the panels as computed and with only 45: if they leak, more power buys little. | [PNG](images/twin_cases.png) 3200 × 1800 |

## 3. The board: how the circuit becomes copper

*The words for these are in [the page](../README.md#how-the-board-is-made-for-it).*

| | says | files |
|---|---|---|
| <a href="images/board/tour.png"><img src="images/board/tour.png" width="300"></a> | The board is the block diagram bent once round, with seven reasons for where things stand. | [PNG](images/board/tour.png) 2560 × 1440<br>[SVG](slides/tour.svg) |
| <a href="images/board/journey.gif"><img src="images/board/journey.gif" width="300"></a> | Follow one sweep round the board's own copper: the clock, the sweep out and across, a sample along the back, the echoes in, the tones away to the digitizer. | [MP4](slides/journey.mp4) 36 s<br>[GIF](images/board/journey.gif) 1280 × 720 |
| <a href="images/board/line_wave.gif"><img src="images/board/line_wave.gif" width="300"></a> | What a 50 ohm line is, for a first meeting: a wave runs along a strip over a ground, and where the shape changes part of it turns back. A pad turns back 6 %; with the ground cut away under it, 0.2 %. | [MP4](slides/line_wave.mp4) 31 s<br>[GIF](images/board/line_wave.gif) 1280 × 720 |
| <a href="images/board/back.gif"><img src="images/board/back.gif" width="300"></a> | For a first meeting with a ground plane: the current comes back through the plane, spread wide at 100 Hz and as a stripe under the line from a few MHz up. A slot under the line makes it go round: 0.23 nH for 2.8 mm, 1.1 nH for a notch from the edge. | [MP4](slides/back.mp4) 50 s<br>[GIF](images/board/back.gif) 1280 × 720 |
| <a href="images/board/path.png"><img src="images/board/path.png" width="300"></a> | Every block of the diagram, where it stands: to put beside the circuit's page. | [PNG](images/board/path.png) 2560 × 1440<br>[SVG](slides/path.svg) |
| <a href="images/board/line.png"><img src="images/board/line.png" width="300"></a> | A 50 Ω line is a strip 0.32 mm wide over a ground 0.2 mm below; the wave travels in the glass between. | [PNG](images/board/line.png) 2560 × 1320<br>[SVG](slides/line.svg) |
| <a href="images/board/load.gif"><img src="images/board/load.gif" width="300"></a> | Where a line ends: at 5.8 GHz two resistors that make 50 ohms send half of the power back, and a ladder of five does not. | [MP4](slides/load.mp4) 36 s<br>[GIF](images/board/load.gif) 1280 × 720 |
| <a href="images/board/ring.gif"><img src="images/board/ring.gif" width="300"></a> | Why three small shields and not one lid: a lid makes a box, a box rings, and one over everything would carry the transmitter's leak to the receivers. | [MP4](slides/ring.mp4) 56 s<br>[GIF](images/board/ring.gif) 1280 × 720 |
| <a href="images/board/threshold.gif"><img src="images/board/threshold.gif" width="300"></a> | For quantum physicists above all: an amplifier in a box that rings is a laser's recipe. What is left of a wave after each trip round, for this board's amplifier under its lid: two thirds between matched ends, one and a half times as much in the cold, and more still once the filter behind the amplifier sends its part back: past the threshold it grows. Nearly nothing is left once there is absorber. | [MP4](slides/threshold.mp4) 44 s<br>[GIF](images/board/threshold.gif) 1280 × 720 |
| <a href="images/board/walk_in.gif"><img src="images/board/walk_in.gif" width="300"></a> | An echo walks in: its wave on the board's own copper, solved in 3D, through the filter, the first amplifier and the balun to the mixer. For a first meeting with what each part does, and with a signal that is a wave. | [MP4](slides/walk_in.mp4) 42 s<br>[GIF](images/board/walk_in.gif) 1280 × 720 |
| <a href="images/board/opening.png"><img src="images/board/opening.png" width="300"></a> | Where a part sits in a line, the ground under it is cut away: 0.3 dB of every echo won back, found by a 3D field solve. | [PNG](images/board/opening.png) 2560 × 1320<br>[SVG](slides/opening.svg) |
| <a href="images/board/cans.png"><img src="images/board/cans.png" width="300"></a> | A shield is a cavity: three small ones, each too small to resonate in the band, and not one large one. | [PNG](images/board/cans.png) 2560 × 1320<br>[SVG](slides/cans.svg) |
| <a href="images/board/heat.png"><img src="images/board/heat.png" width="300"></a> | 8.4 W on a board the size of a playing card: an aluminium plate on the back keeps the amplifier 26 °C cooler. | [PNG](images/board/heat.png) 2560 × 1320 |
| <a href="images/board/gates.png"><img src="images/board/gates.png" width="300"></a> | Nobody drew the board: Python writes it, checks stand under every step, and the main ones have first caught planted faults. | [PNG](images/board/gates.png) 2560 × 1440<br>[SVG](slides/gates.svg) |

## For an audience that builds instruments

*The words for these are in [the page](../docs/XBAND.md#the-coupon).*

| | says | files |
|---|---|---|
| <a href="images/xband/coupon.png"><img src="images/xband/coupon.png" width="300"></a> | What you cannot know, arrange to cancel: the same jacks on two lengths of one line, and a matrix undone with another leaves the line alone. The same sum takes the wiring out of a cryostat. | [PNG](images/xband/coupon.png) 2560 × 1440<br>[SVG](slides/coupon.svg) |

## For an audience of radio astronomers or quantum physicists

*The words for these are in [the page](../README.md#for-radio-astronomers-and-for-quantum-physicists).*

| | says | files |
|---|---|---|
| <a href="images/circuit/three.png"><img src="images/circuit/three.png" width="300"></a> | One circuit, three instruments: this radar, a radio telescope of many dishes and the readout of a superconducting qubit are the same blocks in the same order. To open with, or to end on. | [PNG](images/circuit/three.png) 2787 × 1568<br>[SVG](slides/three.svg) |

## The thing itself, rendered from its own files

*The words for these are in [the page](../README.md#the-radar-as-a-thing).*

| | says | files |
|---|---|---|
| <a href="slides/head_3d.png"><img src="slides/head_3d.png" width="300"></a> | The RF head, DroneSAR-C: 100 by 58 mm, six layers, 339 parts. | [PNG](slides/head_3d.png) 2400 × 1519 |
| <a href="slides/head_front.png"><img src="slides/head_front.png" width="300"></a> | Its front, the shield frames left off. | [PNG](slides/head_front.png) 2400 × 1480 |
| <a href="slides/head_back.png"><img src="slides/head_back.png" width="300"></a> | Its back: ground, and the connector to the digitizer. | [PNG](slides/head_back.png) 2400 × 1480 |
| <a href="slides/stack_above.png"><img src="slides/stack_above.png" width="300"></a> | The head on the digitizer on a Raspberry Pi 5. | [PNG](slides/stack_above.png) 2400 × 1631 |
| <a href="slides/stack_apart.png"><img src="slides/stack_apart.png" width="300"></a> | The same drawn apart, seen from underneath, with the heat plate between. | [PNG](slides/stack_apart.png) 2400 × 3863 |
| <a href="slides/pod_front.png"><img src="slides/pod_front.png" width="300"></a> | The pod: the boards between two antenna panels, one to send and one to receive. | [PNG](slides/pod_front.png) 2400 × 1448 |
| <a href="slides/pod_back.png"><img src="slides/pod_back.png" width="300"></a> | The pod from behind. | [PNG](slides/pod_back.png) 2400 × 1402 |
| <a href="slides/panel_front.png"><img src="slides/panel_front.png" width="300"></a> | One antenna panel drawn apart: four patches, and the slots that feed them. | [PNG](slides/panel_front.png) 2400 × 2048 |
| <a href="slides/panel_back.png"><img src="slides/panel_back.png" width="300"></a> | The panel from behind: one network of lines for each polarization. | [PNG](slides/panel_back.png) 2400 × 2050 |
| <a href="slides/pod_flying.png"><img src="slides/pod_flying.png" width="300"></a> | Under a hexacopter that flies sideways, the beams in blue (a sketch). | [PNG](slides/pod_flying.png) 2400 × 1133 |
| <a href="slides/pod_x6_front.png"><img src="slides/pod_x6_front.png" width="300"></a> | Under the battery of the first aircraft, hung from its two rails. | [PNG](slides/pod_x6_front.png) 2400 × 1775 |

## The schematics, sheet by sheet

*The words for these are in [the page](../README.md#a-look-inside).*

| | says | files |
|---|---|---|
| <a href="images/sheets/c_root.png"><img src="images/sheets/c_root.png" width="300"></a> | Head. DroneSAR-C: the radar's microwave half, 5655 to 5920 MHz | [PNG](images/sheets/c_root.png) 2583 × 1748 |
| <a href="images/sheets/c_guide.png"><img src="images/sheets/c_guide.png" width="300"></a> | Head. Read this first: a sweep goes out, comes back late, and the lateness is heard as a pitch | [PNG](images/sheets/c_guide.png) 2671 × 1775 |
| <a href="images/sheets/c_synthesizer.png"><img src="images/sheets/c_synthesizer.png" width="300"></a> | Head. A 50 MHz crystal, multiplied by 116 and swept: 5655 to 5920 MHz in one millisecond, nine hundred times a second | [PNG](images/sheets/c_synthesizer.png) 2679 × 1860 |
| <a href="images/sheets/c_oscillator.png"><img src="images/sheets/c_oscillator.png" width="300"></a> | Head. One oscillator feeds the transmitter and both receivers: that is what makes this a radar and not three radios | [PNG](images/sheets/c_oscillator.png) 2671 × 1511 |
| <a href="images/sheets/c_transmitter.png"><img src="images/sheets/c_transmitter.png" width="300"></a> | Head. The transmitter: off, at full attenuation and on its dummy load until it is told otherwise | [PNG](images/sheets/c_transmitter.png) 2671 × 1860 |
| <a href="images/sheets/c_receiver_1.png"><img src="images/sheets/c_receiver_1.png" width="300"></a> | Head. Receiver 1: what comes back, multiplied by what is being sent | [PNG](images/sheets/c_receiver_1.png) 2671 × 1571 |
| <a href="images/sheets/c_baseband_1.png"><img src="images/sheets/c_baseband_1.png" width="300"></a> | Head. Receiver 1, baseband: take the transmitter's own leakage away, then make the echoes 27 times larger | [PNG](images/sheets/c_baseband_1.png) 2671 × 1732 |
| <a href="images/sheets/c_calibration.png"><img src="images/sheets/c_calibration.png" width="300"></a> | Head. The radar hears itself: a known echo, chopped so that the receivers' high-pass filters let it through | [PNG](images/sheets/c_calibration.png) 2671 × 1647 |
| <a href="images/sheets/c_connector.png"><img src="images/sheets/c_connector.png" width="300"></a> | Head. The connector: with nothing plugged in, or an FPGA that is not awake yet, every line rests where nothing is sent | [PNG](images/sheets/c_connector.png) 2671 × 1749 |
| <a href="images/sheets/c_power.png"><img src="images/sheets/c_power.png" width="300"></a> | Head. Supplies: every regulator here is linear, because a switching converter's lines would fall among the echoes | [PNG](images/sheets/c_power.png) 2671 × 1775 |
| <a href="images/sheets/d_root.png"><img src="images/sheets/d_root.png" width="300"></a> | Digitizer. DroneSAR-D: the radar's digital half, four channels at 50 million samples a second | [PNG](images/sheets/d_root.png) 2584 × 1645 |
| <a href="images/sheets/d_guide.png"><img src="images/sheets/d_guide.png" width="300"></a> | Digitizer. Read this first: the head makes a chord of the echoes, and this board makes a recording of the chord | [PNG](images/sheets/d_guide.png) 2671 × 1775 |
| <a href="images/sheets/d_battery.png"><img src="images/sheets/d_battery.png" width="300"></a> | Digitizer. Power comes in on one lead: a pack of 4 to 6 cells, whichever way round, gives 6.12 V or nothing | [PNG](images/sheets/d_battery.png) 2671 × 1392 |
| <a href="images/sheets/d_supplies.png"><img src="images/sheets/d_supplies.png" width="300"></a> | Digitizer. Our three switching converters keep the head's clock, so their ripple goes with the average sweep. The fourth, inside the Ethernet chip, keeps its own | [PNG](images/sheets/d_supplies.png) 2671 × 1375 |
| <a href="images/sheets/d_clock.png"><img src="images/sheets/d_clock.png" width="300"></a> | Digitizer. One clock: what samples and what counts run from the head's 50 MHz, so that every sample has a fixed place in the sweep | [PNG](images/sheets/d_clock.png) 2671 × 1622 |
| <a href="images/sheets/d_head.png"><img src="images/sheets/d_head.png" width="300"></a> | Digitizer. The head: dark until the FPGA switches its 6 V on, and every line named here is a wire to one pin of the connector | [PNG](images/sheets/d_head.png) 2671 × 1630 |
| <a href="images/sheets/d_receiver_1.png"><img src="images/sheets/d_receiver_1.png" width="300"></a> | Digitizer. Receiver 1: an echo comes in as a tone between two wires and leaves as 14 bits, fifty million times a second | [PNG](images/sheets/d_receiver_1.png) 2662 × 1664 |
| <a href="images/sheets/d_fpga.png"><img src="images/sheets/d_fpga.png" width="300"></a> | Digitizer. The FPGA by itself: it reads its design from the memory at power-up, or takes one by JTAG | [PNG](images/sheets/d_fpga.png) 2620 × 1775 |
| <a href="images/sheets/d_fpga_supply.png"><img src="images/sheets/d_fpga_supply.png" width="300"></a> | Digitizer. The FPGA's supplies: the bank's voltage decides what a pin can speak to | [PNG](images/sheets/d_fpga_supply.png) 2671 × 1341 |
| <a href="images/sheets/d_ethernet.png"><img src="images/sheets/d_ethernet.png" width="300"></a> | Digitizer. Ethernet: what the radar heard leaves here, thinned out by the FPGA, at a gigabit | [PNG](images/sheets/d_ethernet.png) 2671 × 1724 |
| <a href="images/sheets/d_navigation.png"><img src="images/sheets/d_navigation.png" width="300"></a> | Digitizer. Where the aircraft was, and when: without this the echoes are sweeps and not an image | [PNG](images/sheets/d_navigation.png) 2586 × 1554 |
| <a href="images/sheets/d_usb.png"><img src="images/sheets/d_usb.png" width="300"></a> | Digitizer. USB, for the bench: it programs the FPGA and carries a serial line; in flight, with no cable, it sleeps | [PNG](images/sheets/d_usb.png) 2671 × 1639 |
| <a href="images/sheets/d_monitor.png"><img src="images/sheets/d_monitor.png" width="300"></a> | Digitizer. The monitor: while the FPGA runs, the board says which rail is wrong, and nobody needs a meter | [PNG](images/sheets/d_monitor.png) 2671 × 1724 |
