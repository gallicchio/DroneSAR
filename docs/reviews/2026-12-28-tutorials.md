# The three tutorials, read by a fresh reader, 2026-12-28

A fresh agent (Claude Opus) read the README's three tutorials and saw every picture and film as somebody of the talk's audience would: a physicist who has not built radio electronics. It changed nothing. Its report
is below as it was written, with line numbers of that evening. **What was done about each point is in the table above it**; each was checked at its source first.

## What was done

All 70 points were followed up the same evening. None was wrong in its finding; two were mended otherwise than proposed, and one was left as it is.

| points | outcome |
|---|---|
| 1, 2, 3, 6 to 11, 17, 18, 20, 21, 24, 25, 27 to 29, 31 to 34, 40 to 42, 44, 47 to 49 | The page's words changed as proposed, each number from its script again. For 2 the page says that the first tutorial counts with the plan's more careful 4.6 dB. |
| 4, 5, 12 to 16, 19, 23, 26, 30, 35, 36, 38, 39, 41, 43, 45, 46, 51, 56 to 69 | The picture or film changed. The colours now hold through all three tutorials: blue is the sweep, orange an echo, green the tone, magenta what leaks from transmitter to receiver, violet the clock. |
| **22, the bump of 3 dB** | **The example was wrong for what it was there to show**, and is another now: a stone of 4 cm, an echo 20 dB under the noise even after a whole sweep. Averaged as powers it is a bump of 0.9 % in a scatter of 1.7 %: lost. Added in step it stands 15 dB over the noise. |
| **55, captions too fast** | Mended for good and not by hand: the function that saves a film counts the words of each caption and holds the picture until they can be read, at three and a half words a second. |
| 37, 50, 52, 53 | Order: decibels are explained in step 3, before the first dBm; the path through the slides has the chord before the sum; the third tutorial begins with `journey`; what its section 2 said twice is said once. |
| 54 | Every still and film of the first tutorial has a headline, a line under it and the word "simulated", all from one table (`HEADLINES` in `tutorial/draw.py`). `chain` and `twin` have theirs too. |
| the film to add | Made: `pair` (`tutorial/anim_method.py`), in step 6 of the first tutorial. |
| the weakest link of the third | `line_wave` now says why part of a wave turns back: the ratio of voltage to current that the wave has no longer fits the shape it meets. |
| 70, small second lines | Left. They are for a reader at a desk; every picture's message is in its headline, and the diagrams are there as SVG for a slide of one's own. |

While these were mended, the same fault turned up four times more: a line of text that ran off the picture. The savers of stills and films now measure every text and stop with an error (`outside` in `tutorial/draw.py`).

## The report

Critical reading of the three tutorials: README.md lines 35 to about 795, every still, every film, and docs/SLIDES.md.

**How it was read**
- Paths are under the repository. Line numbers are README.md as it stood at 22:28 on 2026-12-28. It changed while I read, so search for the quoted words.
- I saw films as sheets of frames, about 1 to 2.5 s apart, not played. A fault that lasts under a second could be missed.
- I re-looked at `line_wave` after its 22:24 version and saw the new `fold` and `load`.
- I ran no project script. I read sources, did my own arithmetic, and read two stored .npz files for point 25. Nothing in the repository was changed.
- **[S]** = sure: recomputed, read in the source, or plainly visible. **[P]** = probable. **[J]** = judgement.

### 1. Numbers that disagree

1. **L451, timing.png, `lock` caption 2: when the 7 µs happen. [S]** The text says "after the jump back to the start the loop has settled in 7 µs". timing.png says "back at the start in 30 µs, settled 7 µs later, then it waits".
   - `circuit_numbers.loop_numbers` counts from `T_SWEEP+T_GAP`, the corner where the NEXT ramp starts, and to within 10 kHz.
   - loop.png panel 2 shows that corner: about −9 kHz still left at 7 µs, near zero after 12 to 15 µs, 20 µs not used.
   - → "after the corner where the climb begins, the error is under 10 kHz in 7 µs; the first 20 µs are not used". Move or drop the "settles" block in timing.png.
2. **L105 against L525 and the `first` film: the receiver's noise. [S]** "−139 dBm" and "40 dB under it" (L478) rest on a noise figure of 4.6 dB (`radar.py` line 41, from `system_budget.py`).
   - The second tutorial says 2.9 dB, and 3.3 dB at 100 mW. That gives −140.7 dBm and a gap of 41.5 dB. `first` ends at 42.1 dB.
   - The `sum` film's 36 and 35 dB also use 4.6.
   - → one noise figure everywhere, or one sentence: "the first tutorial counts with an older, more careful 4.6 dB".
3. **L621 and tour.png point 1: two different powers. [S]** 24 dBm sent (250 mW) is paired with an echo of −100 dBm. −99 dBm belongs to 100 mW; at 250 mW it is −95. → "20 dBm at 100 mW … −99 dBm".
4. **line_wave: heat. [S]** "4.4 % becomes heat" under an axis of 60 mm. At the page's 0.027 dB/mm, 60 mm lose 31 %; 4.4 % is 7 mm of line. Scene 1 also says "all of it arrives" above "95.6 % goes on". → "none of it turns back"; label the bar "for the 7 mm that were solved".
5. **line.png's subtitle: "30 mm". [S]** The README, `line_wave` and `walk_in` say 29. The two sources are 29.7 (the cross-section, rounded up) and the 3D solve. → 29 in line.png.
6. **L676 and line.png: "Vias every 2.4 mm … a tenth of a wave". [S]** 29/2.4 = 12. → "a twelfth of a wave".
7. **L270: "24 MB/s". [S]** 25.7 everywhere else.
8. **Clock and N. [S]** Clock 50 MHz (L404, L536), comparison 100 million times a second, N = 56.55, yet noise is multiplied "by 116" (L536). Nowhere is it said that the chip first doubles the clock. → add that once in idea 6 and in loop.png's "Compare" box.
9. **L461 against L113, L365 and `lock`: start of the sweep. [S]** "Started at 5654.216 MHz" against 5655 and N = 56.55. → "moved by less than 1 MHz, to 5654.216".
10. **L148: "after the flight, 3636 sweeps". [S]** 909 a second for 8 s is 7272. 3636 is one polarization's share, explained nowhere near. → "3636 sweeps of one polarization (half of all)". The same at L176 and L772 ("3636 places").
11. **L285: "After those come seven sections". [S]** There are eight. At L560 "the seven sections" can only mean those before it. → "the seven sections above".
12. **load film, caption 1, and L715. [S]** "both are 50 ohms … nothing comes back" stands over "0.5 % of the power turns back". The ladder is 45 Ω by its values and 43 Ω in the solve. → "both are near 50 ohms … almost nothing".
13. **thin.png: 124 m; L374, L548 and `bits`: 123 m. [S]** thin.png uses a rounded 0.22 MHz. → 123.
14. **Fly-back. [S]** timing.png 30 µs, L539 31 µs. docs/SYSTEM.md line 31 says the driver sets 31.25. → 31 in the picture.
15. **Filter loss. [S]** `first`, caption 2: "A filter … loses 1.0 dB"; L474: 0.6 dB. The film adds the jack and its line. → "the jack, its line and a filter lose 1.0 dB".
16. **Samples in a sweep. [S for the numbers]** timing.png "21 packets of 160" = 3360; L578 and `sum` 3333; sweep.png panel 4 "800 samples". → one clause: 3360 are sent, 3333 fall inside the sweep, and the first tutorial simulates 800.
17. **Openings in layer 2. [S]** L661 says "the one place where it is opened on purpose"; L705 says "A smaller opening of the same kind lies under every other part that stands in a line". `back` caption 6 and line.png say the plane is whole. → "opened only under parts, each sized by a field solver".
18. **L725 and cans.png: "each is the largest that still resonates clear". [S]** The synthesizer's 26 × 26 (7.6 GHz) is smaller than the 38 × 25 that also clears. → "the first two are the largest that…".
19. **cans.png's formula. [S]** It gives 6.0 and 7.2 GHz for 37 × 34 and 38 × 25; the plot shows 5.7 and 6.7. → "empty box; the board inside lowers it by 5 to 7 %".
20. **Leakage against full scale. [P]** 61 % (−4.3 dB) at L486, band.png and `delay`; "5 dB under" at L568 and twin.png. Probably the leads. → say so, or use one.
21. **L276 "about 4 dB" of losses left out, against 0.5 dB weaker with everything in (L566 ff.). [P]** A careful listener will ask where 3.5 dB went. → one sentence.

### 2. Wrong or misleading physics and electronics

22. **`sum` caption 5, L582 to L583: "a bump of 3 dB". [S]** This audience will object at once. After 3636 averages the floor scatters by 1/60, so a doubling is a 60 sigma detection. In step, the film's own numbers are 3434 against 60, or 57. In this example averaging powers detects just as well.
    - It is so because the echo already equals the noise after one sweep.
    - → take an echo 20 dB weaker: averaged it is a bump of 1 % in a scatter of 1.7 %, lost; in step it is still 15 dB over the noise. And add: only the sum in step says where along the track it is.
23. **`fold`, scene 3 to 4. [S]** In scene 3 the orange 3 MHz curve is the false echo. In scene 4 the filter removes the 47 MHz, yet the orange 3 MHz curve and dot stay, now called "the echo alone". The script quietly fades in a real echo (`echo=0.8*e`). A first-time viewer concludes that the filter did not remove the false one. → let the false one die to a flat line first; then "now a real echo of 3 MHz: it passes".
24. **Idea 5, L353, against L438. [S]** "One mixer cannot give it [the phase]" and "One mixer would already give the FFT a complex number" contradict each other. Over a whole sweep one mixer does give the phase; the second tells above zero from below and saves the noise of the other side. → in idea 5: "One mixer cannot give it at a single instant".
25. **L711 to L712: why the pair is 10 Ω. [S]** The text blames chiefly the coil (38 Ω, "leaves the coil"). Two 100 Ω resistors with 1 nH each turn back only 3 %. The stored solve is capacitive up to at least 3 GHz (19 − 11j) and 8.6 + 6.7j at 5.8. → "the pads' capacitance pulls it down, and the coil keeps smaller pads from mending it". Also "Little reaches the last one": by the resistor values about a fifth of the power does.
26. **`wander` caption 4: "The loudest thing the receiver hears carries the least noise". [S]** False in absolute terms. The leakage is 62 dB over the echo and keeps −30 dB of its noise, the echo +3 dB. So the leakage brings about 29 dB MORE noise, and section 5 is about that cost. → "The loudest thing keeps only a thousandth of its noise at 1 MHz". Caption 3's "the whole of the noise" is drawn as +3 dB. → "twice: two independent noises add".
27. **L474: "without it every Wi-Fi network at 5.2 GHz would be amplified too". [S]** The filter passes 5.15 to 5.93 GHz (`walk_in`, chain.png, PARTS.md), so 5.2 GHz goes through. → "2.4 GHz Wi-Fi and every telephone".
28. **L474: "adds thirty times as much noise of its own". [S]** 15.5 dB against 0.95 dB is 34.5 against 0.245 in added noise: about 140 times. Thirty is the ratio of the noise factors. → "over a hundred times".
29. **L384 and `fold`: "leave a thousandth (62 dB down)". [S]** L312 has just taught that 10 dB is ten times the power, so 62 dB is a millionth of the power. → "a thousandth of the voltage", and one sentence at L312 on voltage.
30. **`mixer` subtitle: "a fast wave that swells and fades". [S]** That describes a sum (beats). The product, as drawn, is a fast wave of constant size riding on a slow one. → "is a fast wave riding on a slow one".
31. **Idea 7, L374 to L376, and `bits` caption 3. [S]** One sample in 15 is 3.33 MS/s for tones up to 3.12 MHz. The listener will say Nyquist, now more than ever, since `fold` follows directly. It works because the samples are pairs (I and Q) and the band is first shifted to zero (L548). → one clause here.
32. **L363, L446, `lock`: 75 MHz "between a cold day and a hot one". [S]** It is −40 to +85 °C (loop.png). → "between −40 and +85 °C".
33. **`echo` film and L276. [S]** The trace holds only noise from 0 to 1.78 µs, though the shell reaches open grass at 0.73 µs. The simulation has ground only from 267 to 338 m (sweep.png). → add to the list of what is left out, and to the film: "only the farm's ground is simulated".
34. **L655: "The radar's echoes, at 0.2 to 3 MHz". [S]** Those are the tones; the echoes are at 5.8 GHz. tour.png point 5 has the same slip ("Echoes leave as balanced pairs"). → "tones".
35. **`chord` at "0.6 m apart" (about 14.5 s). [S]** The two peaks stand about 1.1 m apart with a deep notch between them, then merge a moment later. That is interference of the chosen phases plus the window, not resolution. → choose equal phases at the middle of the sweep, or say it.
36. **`line_wave` scene 2. [P]** The pad is drawn 6 mm long; the solved opening is 1.95 mm, and the solved case is two small parts hanging on the line. → "drawn three times too long".

### 3. Used before it is explained

37. **dBm and dB** (quantum physicist: dBm; both: which ratio): used from L105 and in step 7's table, explained at L312. → move the note on units to step 3.
38. **"Two mixers" has two meanings** (everyone): two inside each receiver (idea 5, `whole` step 8, L584); two chips, one per receiver (L417, five.png, `journey` caption 2 "both mixers"). → call the chip "I/Q mixer" and its halves "I" and "Q".
39. **"Pad"** (everyone): an attenuator in levels.png and the text under it ("6 dB pad"), a copper land in the third tutorial. → "attenuator" in the second.
40. **"no image to filter away"** (L436, quantum physicist): the image frequency, on a page about images. → "no second frequency that would land on the same tone".
41. **"1 MHz from the carrier", arms.png "Noise at each distance from the carrier"** (quantum physicist): distance means metres everywhere else, and dBc/Hz is not explained. → "1 MHz beside the oscillator's own frequency"; "dBc/Hz: under the carrier, in each hertz".
42. **"zero Doppler" (L462), "phase margin" (L454), "pump" (L448 to L457)** (radio astronomer and quantum physicist): a clause each, or move them to docs/.
43. **sweep.png panel 4, unit "µ√W"** (everyone). → "voltage, relative".
44. **L168: rings "2.8 cm apart"** (radio astronomer): one turn was 2.6 cm at step 5. → "2.6 cm of distance, 2.8 cm along the ground".
45. **fringes.png: what grey means.** Not said. The dashed line crosses grey at 22 to 30 m, where the right panel still shows heights. → "grey: too little echo in this pair".
46. **twin.png "range cell" and "beats"; `sum` label "a hundredth of its echo".** → "a reflector of 9.5 cm: a hundredth of the echo".

### 4. Pointers and order

47. **L623: "Their difference is what the first tutorial's section on height measures". [S]** The two receivers are H and V: step 7, two polarizations. Height (step 8) compares two passes.
48. **L407: the third tutorial "follows the first seven round the real copper". [S]** `journey` has neither the air (1) nor converters and FPGA (7, on the other board). → "ideas 2 to 6". L292, "seven on the board", likewise.
49. **L144 sends the reader to section 1 for I and Q. [S]** The explanation is idea 5. → link idea 5 (after point 24 is mended).
50. **SLIDES.md line 15, the path for a first talk. [J]** `chord` (how echoes are sorted by distance) comes after `walk` and `voxels`, which need it. → air, first, mixer, delay, chord, arrow, walk, voxels, lock, bits, fold.
51. **`whole` subtitle: "Each step has a film of its own". [S]** 13 steps; clock, power amplifier and recorder have none. → "Most steps…".
52. **Third tutorial, section 1. [J]** tour.png opens with unnamed white boxes; the names come only in path.png and `journey`. → start with `journey`.
53. **Third tutorial, section 2, L668 to L675. [J]** After the two "first meeting" texts it says again that a track is a line, 29 mm, and what a slot does. → cut to the bullets.
54. **SLIDES.md against the files. [S]** `hero` is "fifteen seconds" (it is 10.5). `leaving` promises 190 m and direction, which the film does not show. chain.png has neither headline nor small print, twin.png no overall headline. About a dozen first-tutorial pictures (hero, patch, leaving, bounce, echo, phase, walk, rings, pol_turns, pol_kinds, pol_images, voxels, compare) carry no message as headline and no "simulated".

### 5. Faults to be seen

55. **Captions that go too fast. [S, from the frame counts]** Reading takes about 3 words a second.
    - `sum`: caption 1 stands 1.5 s and caption 3 1.2 s, each some 25 words.
    - `first`: captions 1 to 5 stand 2 s each, up to 27 words; the last stands 7 s.
    - `back`: 1, 3, 4 and 5 stand 1.8 to 2.5 s. `chord` 1: 2.3 s. `whole`: 3.6 s a step.
    - → hold each for words/3 seconds. **This matters most for the talk.**
56. **band.png [S]:** the magenta sentence "the transmitter, straight from one panel…" is struck through by the full-scale line and crossed by the filter curve and by its label. → move it under the open circle.
57. **bits, 0 to about 8 s [S]:** "350 MB/s" is cut off at the right edge ("350 ME"). → put it inside the bar.
58. **back, last scene [S]:** the caption says the plane is whole while the picture that stays shows it cut nearly through. "90 %" of what is not said. → end on the whole plane; "at least 90 % of the ground beside and below".
59. **pol_images.png [S]:** the label "two plates turned by 45°" covers the very spot it names in the HV panel, and "three plates" part of its own in VV. "wall" stands in the shadow, 7 m behind the wall. "shadows of the trees" hides the shadows.
60. **L189 and compare.png [S]:** "six dark ovals" are named, but there are seven; the pond is one. The lane is not named either. → label one image.
61. **Colours that mean two things [S]:** leakage is magenta in delay, band, levels and arms, but blue in twin.png. The tone after the mixer is orange in delay, band and levels, though green by the rule at L286. In `arrow` I is blue and Q violet (sweep and clock). In `fold` orange is "what the dots say". In loop.png "the sweep" is green. In `load` the good load is the tone's green.
62. **`walk_in` caption 3 [S]:** "makes it 12 times larger" while the wave drawn does not grow. The note "drawn 12 times smaller" is small grey print under the curve. → put it in the caption.
63. **`sum`, scene 3 to 4 [S]:** the arrows' unit changes silently from samples to sweeps (58 long, then 2.6). → "now one arrow is a whole sweep".
64. **`air` near 1.42 µs [S]:** "0.74 pW" lies on "is left at the receive jack"; the dotted line crosses "what the oscillator is making".
65. **path.png and journey [S]:** "calibration switch" lies on a track, "receiver 2" touches its frame, "FRAME 2 · SYNTHESIZER" runs into frame 3. Both transmit jacks light at once, though one sweep uses one.
66. **`phase` and `rings` [S]:** the views from above are squeezed (300 m) and do not say so. `patch` and `leaving` do not say what red and blue are.
67. **gates.png [S]:** the headline says every check first caught a planted fault; the fifth check has no red arrow.
68. **Smaller [S]:** loop.png "LMX2491" touches its box's edge. In back's inductance plot the last tick, "10 MHz", runs to the picture's edge. In layover.png a dashed line crosses "eave". In `chord`, "B and C" lies on the left peak. In `line_wave` "wider than the strip" is drawn as thicker (a side view).
69. **twin.png is V sent and V received, compare.png looks like HH [S for twin, P for compare]:** fence and wall look much weaker in the twin, and a listener will think the real chain loses them. → say it in the headline.
70. **Second-line labels are about 1.8 % of the picture's height [J]:** not readable at the back of a room.

### The weakest links

- **Tutorial 1:** from "the phase turns as the drone flies" to "so the sum finds the place". That two things at the SAME distance can be told apart is said and never shown.
- **Tutorial 2:** I and Q. Idea 5 and section 1 contradict each other, "two mixers" means two things, and all of tutorial 1's arrows rest on it.
- **Tutorial 3:** why a change of shape turns a wave back. The words at L648 explain it (the ratio of voltage to current no longer fits); `line_wave` only asserts it.
- **The one film to add (for tutorial 1):** two reflectors at the same distance, 5 m apart along the track. One sweep: one peak, no telling. Fly past: their two arrows turn at different moments. Undo the turning for place A: A's arrows line up end to end and B's curl up; then for place B, the reverse. No numbers are needed, and it carries `walk`, `rings` and `sum` after it.
- **If only three things are mended before a talk:** the caption times (55), the 3 dB bump (22), and `fold`'s scene 4 (23).

## A second reading, 2026-12-29

After those changes, and with a dozen new films and pictures, another fresh agent (Claude Opus) read the page and the slides' index whole and looked at frames of the new films. It made 31 points. Five of its sums were done again here before
anything was changed (the lid's three rings, where the slits' copies leave the beam, the scale of `tracks`, the stone against the grass, the far field) and came out as it said; the wording of the rest was held against the page and the pictures,
not derived again. Two rest on judgement, its own and ours: the w-term, now called a cousin, and the attenuators in a cryostat. The ones that this audience would have found first:

| point | what was wrong | now |
|---|---|---|
| **the one lid over the RF part** (`ring`, `cans`, the board tutorial's section 4) | it was reckoned as 93 by 33 mm, and the receivers' frame alone is 38 mm tall: such a lid would not have covered them | 93 by 38 mm: it rings at 4.0, 4.8 and 5.9 GHz, the third at the sweep's upper edge. The case for three small shields is stronger than it was |
| `ring`: what the walls are worth | the empty boxes looked like a result; perfect walls were put in | the caption says so, and that the real ones have notches and only the bench can say |
| **`three`: a telescope of many dishes** | "sum over pairs of dishes": the multiplying of the pairs, which is the correlator, was missing | "multiply pairs, add" |
| "homodyne" | to quantum opticians that is one quadrature, and this receiver takes both | said, with their name for it, double homodyne |
| the far field of 40 m of track | 62 km is the figure for one way, two lines after the text says that the phase counts there and back | 124 km |
| `sum`: a stone of 4 cm | the grass in the same cell sends back as much: over the noise, but not over a meadow | "alone", and the page says what it leaves out |
| `selfcal` | a receiver alone "a little wrong, millimetres"; it is metres off, and what blurs is the change, 5 cm in 8 seconds. And the path found is right only but for a steady drift | both said in the captions |
| `chord` | two reflectors became one at 1.1 m where the caption said 0.57 | the film fades each sweep in and out, which makes the peaks twice as wide: caption and foot say so |
| `slits` | "closer than 43 mm the last copy has left the beam" is true for a thing anywhere in the beam; for the one drawn it is 82 mm | "wherever the thing stands" |
| `tracks` | "in step to 4.6 mm" beside a need of 3.2 looks nearly good enough | the foot gives the scale: 3.2 needed, 7.5 pure chance |
| the attenuators in a cryostat | likened to the dummy load's ladder; they are spread over the cold stages for another reason | taken out |
| the paths in `docs/SLIDES.md` | `slits` and `pair` used the turning back of phases before `walk` explains it | `phase`, `walk`, `pair`, `slits`, `voxels` |
| colours and labels in `walk_in`, `load`, `pair`, `three`, `twin`, `twin_cases` | the leak's magenta and the clock's violet used for other things; labels across curves; a headline that said nothing | mended |

Left as it is: in `twin` the curve of the gain stands on an axis of power against full scale. Two axes in one picture would be worse, and its own label says what it is.

What this reader did not look at: the films `air`, `patch`, `leaving`, `bounce`, `phase`, `pol_kinds` and `voxels`, every SVG, and most of the older stills. (The seven films were looked at once more by their maker the same night: in `bounce` the wall's foot struck
the words under it, and `air` gave a power to three digits; both mended.) It saw frames and no film running, so it could not judge how fast they go.

## A third reader, 2026-12-29

Claude Opus, new to the project, read the three tutorials as they stood that morning, with all pictures and three frames of every film: 25 points. Checked one by one against the scripts that own the numbers before anything was changed.

**Wrong, and mended.** The film `threshold` printed the amplifier's gain at the box's old ring beside a loss at another frequency, so its sum on the screen was false by 15 dB. The film `load` and the page called the dummy load "11 ohms", which is the size of 8.6 ohms and a coil of 6.6, and does not give the 51 % beside
it. The page explained the boundary spurs wrongly: their phase steps on by 0.38 of a turn a sweep, and the cure is to make it stand still. The sample of the transmitter was called 2 ns long; 83 mm of this board's line are half a nanosecond, a number that no script had owned. The tones were said to run round the outside of
the receivers' shield; they run under it. The high-passes' loss was counted from the middle of the band without saying so: 0.24 dB at 300 m and 1.6 straight below. The picture `levels` counted the noise with the plan's 4.6 dB and the film `first`, minutes earlier in a talk, with the circuit's 2.9: both 2.9 now.

**Unclear, and mended.** What a noise figure is; why 2.3 mm can follow "a centimetre or two"; why the stripes stand half as far apart as in a textbook; that 5 ns of leakage delay is mostly not air, and an estimate; that an oscillation needs the phase as well as the gain. A scale and the direction of flight on the farm seen from above.
Magenta is no longer the oscillator's own past, and the farm's tones are green in `twin` as elsewhere.

**Added at the reader's suggestion**: `twice`, one still that puts the sweep's sum and the flight's side by side.

**Not taken**: 38 ohms for the coil was right (it is 1.05 nH, which the page now says); the film `ring` does say, a scene earlier, that its walls are drawn perfect; and the leakage's sorting by pitch is still told in three places, the last two shorter, since each tutorial may be read alone.
