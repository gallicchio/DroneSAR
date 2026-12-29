# The antennas (DroneSAR-A)

**One panel of four patches, two polarizations, 90 x 90 mm, drawn as two KiCad boards (`antenna/hardware/`) by a generator (`antenna/gen/`) and solved whole in
a 3D field solver (`antenna/sim/`). Nothing is ordered, built or measured, and the first two panels are to be ordered as a trial** ([why, and how to trim one](#how-far-to-trust-the-frequency-and-how-to-trim-a-built-panel)). Every figure below is computed, and says by what. What to know to place a panel (jacks, holes,
depth, coupling) is on one page: [`antenna/PANEL_NUMBERS.md`](../antenna/PANEL_NUMBERS.md).

## What the radar asks

From the review of 2026-12-24 ([reviews/](reviews/2026-12-24-first-principles.md), finding 3) and PLAN.md section 8:

| | asked | why |
|---|---|---|
| band | 5650 to 5925 MHz, return loss 14 dB or better | the whole sweep; the amplifier has no isolator, so what the antenna reflects comes back to it |
| polarizations | two on each panel, H and V, each with its own jack | the transmitter switches between them, the two receivers take one each |
| panels | two: one sends, one receives | an FMCW radar sends while it listens |
| gain | about 14 dBi | each dB counts twice; 14 against the 10 first assumed is 8 dB of image |
| beam along the track | 20 to 40 degrees | wide enough to forgive the aircraft's heading, narrow enough for gain; 0.3 m of azimuth resolution needs only 5 |
| beam in elevation | about 35 degrees, leaning 12 to 15 degrees down | the swath from 150 m to 1 km out, from 110 m up, spans 41 degrees |
| straight below | 15 dB down or more | the ground under the aircraft is a mirror at 110 m: the strongest echo there is |
| cross-polarization | 25 dB down | or the HV image is a ghost of the HH one |
| from one panel into the other | the power in dBm plus 32 dB: 56 dB at 250 mW | the transmitter's noise leaks in with it ([SYSTEM.md](SYSTEM.md)) |
| mass | tens of grams each | it flies |

## How many patches

One patch over air has about 8.8 dBi. More gain means more patches side by side, fed together, and the beam narrows the way they are
lined up. From `sim/antenna_plan.py` (the gain column is for the low-loss feed board, below):

| patches, along the track x in elevation | aperture | beam | gain | may point off the track by | looks at 0.3 m |
|---|---|---|---|---|---|
| 1 x 1 | 35 x 37 mm | 66 x 73 degrees | 8.1 dBi | | |
| **2 x 2** | 70 x 74 mm | 37 x 36 degrees | **13.5 dBi** | 16 degrees | 8 |
| 3 x 2 | 105 x 74 mm | 25 x 36 degrees | 15.0 dBi | 10 degrees | 6 |
| **4 x 2** | 140 x 74 mm | 19 x 36 degrees | **16.0 dBi** | 7 degrees | 4 |
| 4 x 3 | 140 x 111 mm | 19 x 24 degrees | 17.5 dBi | 7 degrees | 4 |

(Gain: the script's directivity, less the feed's loss on the low-loss board, 0.2 dB in the patch and 0.3 dB for jack, splits and
mismatch. The field solver's single patch has 10.3 dBi where the textbook model has 8.8, because its ground plane is finite; the
panel solved whole has 13.4 to 14.3, below.)

**Two rows, because of the ground below.** One row is 70 degrees high and only 16 dB down straight below; two rows are 36 degrees
high, 21 dB down, and put their first null 44 degrees under the beam, which is the near edge of the swath when the panel leans 12
degrees. Three rows (24 degrees) light less than the swath. *(That is the textbook's sum of two equal rows. The panel solved whole has the null for H only, at
45 to 48 degrees; V has none and falls smoothly, 17 to 18 dB down at 45 degrees. Straight below, which is what the two rows are for, H is 18 dB down and V
28 or more at a lean of 12 degrees: [the review](reviews/2026-12-28-antenna.md), 2.2.)*

**Taken: 2 x 2 as the panel, and 4 x 2 as two of them on one board.** Four patches come to the 14 dBi that was asked, in a board
under 90 mm square that a 7 inch frame can carry twice, and 37 degrees forgive a heading 16 degrees off the track. Eight are 2.5 dB
better each way, 5 dB in the image, for an aircraft with room for two boards 160 mm long that can hold its heading within 7 degrees.

**Why not 3 x 2**, which is the only one inside the 20 to 30 degrees first asked for: a feed that only ever splits in two reaches every
patch by the same length, by symmetry, so the patches stay in step over the whole band whatever the board's permittivity turns out
to be. Three columns need a split of one part to two, which wants a line of about 106 ohm, 0.22 mm wide, on a board whose
tracks are promised within 20 %. And mirrored pairs cancel each other's cross-polarization; a third column has no partner. The 20 to
30 degrees was a round figure for "gain without losing the heading": 37 and 19 degrees stand either side of it for the same reasons.
**Jason, 2026-12-24 (Prompt 8): "lets stick with the easier panel."** So 2 x 2 it is, with the feed that splits in two.

## How a patch is fed: through a slot, over air

**Each feed line needs a path to ground for DC on the feed board** (10 k at the jack, or a shorted quarter-wave stub). A line that ends open under a slot
has none, and neither have the head's transmit jacks: behind each stands a 10 pF capacitor and then the switch. A patch in dry wind or under a rotor
charges, and that charge would have nowhere to go but through them. The receive jacks have a diode and a return of their own. (Found by the walk of every
path of the head, 2026-12-24.)

```
          patch board, 0.6 mm FR-4      ───────────────────────────────
          the patch, on its under side        ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
          air, 3 mm (nylon spacers)
          ground, with two slots        ━━━━━━━━━━━  ━━━━━━━━━━━━━━━━━━   <- top of the feed board
          feed board, 0.5 mm low-loss   ───────────────────────────────
          two lines, one under each slot      ════════╧══                 <- its under side, with the jacks
```

**Air under the patch, for bandwidth.** A patch is a resonator, and how wide a band it covers goes with how far it stands off its
ground. On 1.6 mm of FR-4 a patch covers 2 to 3 %, and loses a quarter of its power in the laminate. The band here is 4.8 % at 14 dB
of return loss, which needs a quality factor near 9 (an estimate, from the usual rule that the fractional bandwidth is the mismatch
allowed over Q): air 0.05 wavelengths deep or more, so 3 mm. Air also costs nothing and loses nothing.

**No pin across the air.** With 3 mm of air between two boards, a feed pin would be a soldered post at every patch, eight joints a
panel that carry the mechanical load of a vibrating aircraft. Instead each line passes under a slot cut in the ground plane; the
slot lets the line's field through, and the patch above picks it up (Pozar's aperture coupling, 1985). The two boards touch only at
their spacers. The feed lines are behind the ground, so what they radiate goes backwards, not into the beam.

**Two slots, one a polarization, in a "T".** A slot drives the patch's currents across itself. One slot lies along y, on the
patch's centre line, and makes the H port; the other lies along x, across the same line and below the first, and makes the V
port. Copper and slots are then mirror images of themselves in that line, and the mirror keeps the two ports apart: the V
port's fields are even in it, the field in the H port's slot is odd, and an even field cannot drive an odd one. The first
arrangement tried, each slot slid along itself and the pair mirrored in the diagonal (an "L"), has no such plane, and joined the
ports at -20 dB whatever was tuned (the solver's story, below). Each slot is a dog-bone, a bar with a cross-bar at each end,
because two plain slots long enough to couple do not fit under one patch.

**The patch faces down**, on the under side of thin FR-4 that is its own radome. The field is in the air under it, so the FR-4's loss
hardly counts.

**What was set aside:**

| | why not |
|---|---|
| A patch on the head's own FR-4, fed by a pin | 2 to 3 % of bandwidth, a quarter of the power lost, and the head would have to face the ground |
| Two stacked patches, as Forstén's | wider band than is needed here, and a third board to space |
| A horn | 10 dBi takes a mouth of 60 mm and a depth of 80 mm, for one polarization |
| A bought 5.8 GHz panel | single polarization, unknown isolation; good for the bench and the first transmissions into the air |

## The feed board: where the money goes

The lines that join the patches lose power on the way, and they lose it twice, sending and receiving. From `sim/antenna_plan.py`
(microstrip formulas; loss per centimetre is dielectric plus copper, with copper's roughness taken as 30 % more):

| panel | feed board | loss per cm | to the farthest patch | gain |
|---|---|---|---|---|
| 2 x 2 | FR-4, 0.8 mm | 0.20 dB | 63 mm: 1.3 dB | 12.7 dBi |
| 2 x 2 | **RO4350B, 0.51 mm** | 0.07 dB | 0.4 dB | **13.5 dBi** |
| 4 x 2 | FR-4, 0.8 mm | 0.20 dB | 109 mm: 2.2 dB | 14.5 dBi |
| 4 x 2 | **RO4350B, 0.51 mm** | 0.07 dB | 0.8 dB | **16.0 dBi** |

**Taken, and confirmed by Jason on 2026-12-24 ("RO4350B is fine"): RO4350B, 0.51 mm, two layers, which JLCPCB makes.** For four patches it buys 0.8 dB an antenna, 1.6 dB in the image, and for
eight 3 dB; its permittivity is also held where FR-4's is not, and the slots' tuning depends on it. What it costs is not yet known:
JLCPCB's notice of 2023 said from $99.50 for five boards of 100 x 100 mm, and prices changed in 2026 ([TO_FETCH.md](TO_FETCH.md)). The
patch board stays FR-4 at a few dollars. **A first panel on FR-4 throughout is a fair way to learn the construction for $10**, and
the generator will take the laminate as a setting: the slots and stubs have to be solved again for each.

## One patch in the field solver

`antenna/sim/element.py` models one patch with both its slots and lines on a 64 mm ground, in openEMS (FDTD), with the laminates'
loss, and gives each port's match, the coupling between the two ports, the pattern in both polarizations, and what fraction of the
power is radiated. One solve is 15 minutes on two threads. **It is a model: nothing is built.**

![One patch as the solver has it](images/antenna_element.png)

*The patch of series e to j, drawn from the solver's own copper (`element.py draw`). The H port's line comes from the left and
its slot stands on the centre line; the V port's line comes from below along that line, and its stub is wide and short to stay
clear of the other slot. Each stub's length sets where its port's match falls.*

What the solves have taught so far, in the order they were run on 2026-12-24:

| series | what was solved | what it showed |
|---|---|---|
| a | patch 20.8 mm; plain slots 9, 10, 11 mm long, slid 6 mm along themselves; wide stubs | **Two faults of the model, not of the antenna.** The absorbing layer stood 5 mm from the boards (it is the outer 8 cells *inside* the box, which the air margin had not counted), and the far-field step was given its centre in millimetres where it wants metres, which turned the radiated power negative. Also: the two stubs' ends were 0.45 mm apart, and joined the ports at -15 dB. The dip was at 5.15 GHz: the patch was too large |
| b | patch 18.0 and 18.6 mm; slots 11.5 and 12.5 mm; narrow stubs 3 mm long | **The match is as wide as is needed**: 14 dB or better over 4.8 to 5.0 % (5.47 to 5.76 GHz), 92 % of the accepted power radiated, 10.3 dBi. But centred 170 MHz low, the ports joined at -16 to -20 dB, cross-polarization only 17 dB down, and **the patch's size changed nothing at all**: 18.0 and 18.6 mm gave the same curves to an ohm. The slots, 11.5 mm long and slid 6.5 mm, reached 3 mm out from under the patch, and their ends were 1 mm from each other: they were radiating by themselves and into each other |
| c | **dog-bone slots** (a bar with a cross-bar at each end) 7 and 8 mm long, moved 4 to 4.5 mm along themselves and 3 mm across, both wholly under the patch; patches 18.2 and 17.4 mm | **Now it is a patch.** 18.2 mm matches at 5.61 GHz and 17.4 mm at 5.92 GHz, 390 MHz for each millimetre, so 17.75 mm should sit on 5.79. With the 8 mm slot: 14 dB or better over 4.8 to 5.0 % (the band is 4.8 %), 92 to 94 % radiated, 10.3 to 10.6 dBi, 16 to 17 dB less backwards. The 7 mm slot couples too little (4.0 %). **Still short**: the ports are joined at -18 to -20 dB and cross-polarization is 19 to 21 dB down, where 25 to 30 are wanted |
| d | the patch at 17.75 mm; the same with the slots 4 mm across; and 3.5 mm of air with an 8.5 mm slot | The 17.75 mm patch matches at 5.74 GHz, 50 MHz under the straight-line estimate: 14 dB or better from 5.59 to 5.87 GHz (4.8 %), 11.8 dB at the band's top edge, so one more step of about 0.1 mm. **Moving the slots 1 mm farther apart changed the coupling between the ports by 0.5 dB** (-20.6): it does not come from their nearness. More air with a larger slot was narrower (4.0 %), but its stub was not tuned again, so that is no verdict on the air |
| e | **the "T"**: the H slot (7.5 mm, bars 3.25) on the centre line, slid 3 mm up it; the V slot (8.3 mm, bars 3.75) across the line, 4.5 mm below the centre; patch 17.7 mm; each port solved by itself | **The ports part: -44 dB or better across the band, where the "L" gave -20**, and the two solves agree on it to 0.2 dB, as reciprocity says they must. Cross-polarization 23 to 27 dB down (was 19 to 21). Both ports alike at the first try: best match at 5.81 and 5.82 GHz, but only 16 dB deep and 12.8 dB at the band's low edge, each stub a little short |
| f | the same with the stubs lengthened (3.0 to 3.5 mm, and 1.9 to 2.15 mm) and the patch at 17.6 mm, as circuit arithmetic on series e's curves says | Deeper, wider, and **160 MHz too high**: best match at 5.95 and 5.97 GHz, 34 and 25 dB deep, 14 dB or better over 4.8 and 4.3 %; the ports at -45 dB; cross-polarization 25 to 29 dB down. The arithmetic had said 5.65 to 5.92 GHz. It moved the solved impedance from the port to the slot along 14 mm of line, nearly half a wavelength, with a guessed permittivity, and so had the stub's effect backwards: a longer stub moves the match *up*, about 180 MHz per mm of the narrow one. Back to one change at a time, in the solver |
| g | the same with only the patch enlarged, to 18.0 mm | Too far the other way: 5.69 and 5.71 GHz. In the "T" the patch's size moves the match 650 MHz per mm, not the 390 of the "L". Both ports now 14 dB or better over 4.7 %, 24 and 34 dB deep, within 20 MHz of each other; the ports at -48 dB. Series f and g stand on either side of the band, and a straight line between them says 17.86 mm |
| h | the patch at 17.86 mm | 5.73 and 5.75 GHz: 50 MHz under the straight line, as series d's patch had been. Both ports 14 dB or better over 4.7 to 4.8 %, 26 and 39 dB deep; the ports at -48 dB; cross-polarization 23 to 26 dB down; 93 % radiated; 10.1 dBi |
| i | series h with the patch board misplaced 0.2 mm across the mirror plane (the H port driven) | **The isolation holds: -47 dB**, 1.4 dB worse. **But the match moved up 90 MHz, which 0.2 mm cannot do to a patch.** The mesh had done it: in some cases the smoothing had put a line between the two lines that belong to a patch edge, and in others not, and with one there the metal is in effect a little larger. That is the 50 MHz of series d and h. The mesher now takes such a line out (`keep_edges`) |
| j | 17.92 mm, with the mesh corrected | Higher again: the H port at 5.87 GHz (52 dB deep; 14 dB or better from 5.73 to 6.01 GHz, 4.8 %), the V port at 5.94 GHz and only 17 dB deep, its short wide stub now out of tune. The ports at -45 dB; cross-polarization 24 to 28 dB down. **So the mesh, not the copper, has been setting the last 1 to 2 % of frequency all day**, and more tuning on this mesh is not worth its fifteen minutes: the next solve is this case on a finer one |
| k | series j on a mesh one and a half times finer in the plane (0.13 mm at the edges where j had 0.2; 2.0 million cells, 23 minutes a port) | **The corrected mesh was right to 10 and 20 MHz**: the H port at 5.86 GHz (14 dB or better from 5.72 to 5.99 GHz, 4.7 %), the V port at 5.92 GHz (5.78 to 6.05 GHz, 4.7 %) and now 29 dB deep, so its stub was not out of tune: series j's mesh had been too coarse for a stub 2 mm wide. The ports at -44 dB; cross-polarization 24 to 29 dB down; 93 %. **The two ports sit 60 MHz apart and both too high**, by 65 and 125 MHz at the middle of their 14 dB widths |
| l | **the patch no longer square**: 18.02 mm along x, which the H port's resonance follows, and 18.11 mm along y for the V port; the finer mesh | Each port moved with its own side: the H port to 5.83 GHz (14 dB or better from 5.69 to 5.97 GHz, 4.8 %), the V port to 5.87 GHz (5.72 to 6.01 GHz, 5.0 %); in the band 12.8 and 11.4 dB at worst. The ports at -45 dB; cross-polarization 24 to 28 dB down. **But by 270 MHz for each millimetre, not the 650 that series e to h had given**: those were on the mesh that was then found wrong. 270 is what a half-wave patch must give (its frequency divided by its length with the fringes, 5.8 GHz over some 21 mm), and that sum would have shown the 650 to be wrong the day it was written down |
| m | **18.17 by 18.39 mm**, by the 270 MHz a millimetre | **Both ports centred**: the H port matches best at 5.787 GHz, the V port at 5.798 GHz, where the band's middle is 5.7875. Return loss 14.7 and 14.8 dB at worst in the band, and 14 dB or better from 5.647 to 5.928 GHz for both (4.8 %), which is the band with 3 MHz over at each end. The ports -45.3 dB apart; cross-polarization 25 dB down within 30 degrees; 93 % radiated; 10.1 and 10.2 dBi. (It was to be the panel's; series u, below, took its place) |

The second lesson is the one worth keeping: *an aperture-coupled patch needs a slot about a fifth of a wavelength long to couple
through 3 mm of air, a patch is under half a wavelength, and two such slots at right angles do not fit under it side by side.* That
is why published dual-polarized patches use crossed or dog-bone slots, and why the first sketch here did not work.

**What joined the two ports, and what parted them.** In a square patch the two polarizations are two separate resonances, and a
slot along x cannot drive, through the magnetic field, the one whose magnetic field lies along y. What is left is the slot's
coupling through the patch's *electric* field, which the other resonance has everywhere but on its own centre line. In the "L"
both slots were 4.5 mm off that line, and series d showed that moving them apart did nothing: the coupling was each slot's own
position, not the pair's nearness. In the "T" the mirror plane forbids it. What is left at -44 dB is what the H port's line,
the one thing not mirrored, picks up from the V slot behind the ground.

**The mirror is only as good as the boards' alignment, and that is good enough.** The patch board is held over the feed board by
spacers, and if it sits to one side the plane is broken by that much. Series i misplaced it by 0.2 mm and lost 1.4 dB of the 48.
If the leak grows as the offset does, from the "L"'s -20 dB at 4.5 mm, it is about -39 dB at 0.5 mm and -33 dB at 1 mm: one solved
point and a rule of proportion, so an estimate. Boards located on their spacers' holes to a few tenths of a mm keep the 30 dB
with room. The other remedy, mirroring neighbours in the panel so that what leaks cancels, is still to be had on top of this one.

What is believed and what is not: the solver's numbers are of a model with the laminates' loss right at one frequency and copper
without loss or thickness; one patch on a 64 mm ground is not a patch among
neighbours (the panel is solved whole, below). The targets of the table at the top are for the panel. For one patch in the model, over series e to j:

| | asked | one patch, solved |
|---|---|---|
| between the two polarizations' ports | 30 dB | 44 to 48 dB |
| cross-polarization within 30 degrees of straight ahead | 25 dB down | 23 to 29 dB down |
| return loss of 14 dB or better | over the band, 4.8 % | over 4.7 to 4.8 %, on a port whose stub is in tune |
| that match centred on the band | | **not yet**: within 60 MHz in series h, 80 and 150 MHz high in series j, the same copper to 0.06 mm |
| radiated, of the power accepted | | 93 to 95 % |
| gain of one patch on its 64 mm ground | | 10.1 dBi |
| backwards, against forwards | | 15 to 18 dB down |

**Settled to about 20 MHz in the model, and centred (series m).** A mesh one and a half times finer (series k) moved the two matches
by 10 and 20 MHz, so the model's own error is now a third of a percent, where the uncorrected mesh had been wrong by 1 to 2 %.
Each port's resonance follows the patch's side that its current runs along (series l showed it: 270 MHz for each millimetre of its
own side), so the patch is not square: 18.17 mm along x for the H port and 18.39 mm along y for the V port, whose slot loads it more.
With that both ports are within 11 MHz of the band's middle and hold 14 dB over the whole band, with 3 MHz to spare at each end.
**(Not so: series n and u, next. Two faults of the mesh hid 15 ohm.)**
**The model is one thing and the board another**: the FR-4 above the patch (4.4 assumed) and the 3 mm of air
move a real patch by more than 20 MHz, and the band has 3 MHz to spare at each end. A first panel on the network analyzer and a second
panel will finish it, as for any patch antenna.

**The match is as wide as the band and no wider.** 4.7 to 5.0 % at 14 dB is 270 to 290 MHz, and the band is 275. Nothing is left for
the air gap's tolerance (0.1 mm in 3 mm moves the resonance by tens of MHz, an estimate) or for the etch. At 10 dB of return loss,
which costs 0.3 dB more than 14 dB does, the same patch is good over about 8 %. So either the target is the wrong one for the edges
of the band, or the patch needs more width: more air with the slot and stub tuned again, or a second patch stacked over the first.
That is a choice to make with the panel's solve in hand, not before.

### Series n and u: two faults of the mesh, and the sizes that are drawn

**Series n: an edge without a line.** The panel solved whole matched far worse than its circuit said, and one patch alone on the panel's mesh showed why: 34 ohm at 5.8 GHz where series m
had 49. Neither mesh was right. The mesher wants a line on both sides of every copper edge and leaves one out where two would be too close; in series m the lines at x = +-0.56, the edges of
the V port's 1.12 mm line, had gone, and the V line was solved 0.9 mm wide. The dry run (`antenna/sim/solve_panel.py dry`) now prints every edge that has no line of its own.

**Series u: a tall cell under the lines.** Asked for a third, finer mesh, the patch answered with 10 to 16 ohm of reactance that two coarser meshes had not shown, though those two agreed with each other
to 1 ohm. The finer one was right. In the two others the first cell of air under the feed lines was 1.7 mm high beside the board's cells of 0.17: the smoothing leaves a gap alone that is under the
largest cell allowed, however sudden the step. The field at a line's edge lives in just that cell, so every line, stub and split was a little wrong, the same on both. The solver now steps
up by 1.4 at a time below and above the board, and says when a cell is more than 3.5 times its neighbour. **Two meshes that agree prove nothing about what they share.**

| | series m | series n | **series u, as drawn** |
|---|---|---|---|
| patch, along x and along y | 18.17 x 18.39 mm | 17.90 x 18.25 | **17.86 x 18.33 mm** |
| H slot: bar, cross-bars, stub past it | 7.5, 3.25, 3.5 mm | 7.75, 3.4, 3.0 | **7.75, 3.4, 2.9 mm** |
| V slot | 8.3, 3.75, 2.15 mm | 8.7, 3.95, 1.75 | **8.7, 3.95, 2.15 mm** |

**Three meshes, and where they point** (series n's sizes with V's stub at 2.05 mm; `antenna/sim/anchor.py mesh`, which lays one mesh's whole curve over another's by moving it in frequency):

| cells at the edges | H port | V port |
|---|---|---|
| 0.100 mm (1.3 million cells, the panel's own mesh) | +17 MHz | +3 MHz |
| 0.071 mm (2.1 million) | +9 | +3 |
| 0.045 mm (4.5 million) | 0 | 0 |
| cells to nothing, the error taken as their size, or as its square | -14, -3 | -2, 0 |

So the panel's mesh reads the H port 20 to 30 MHz high and the V port within 5, of a band 275 MHz wide.

## The panel's feed: two networks on one layer

Drawn in copper by `antenna/gen/panel.py`, which is the one source of every width, length and hole: the circuit check, the field solver and the
KiCad files all read it. Both networks lie on the back of the feed board and may not cross. With the "T" patch each line comes to its slot from one
fixed side, and a patch may be mirrored to choose which. Mirroring a patch left to right turns its H port over (its neighbour must then be fed half a
wavelength of line later, 15 mm); mirroring it top to bottom does the same to its V port.

![The feed board from behind](images/antenna_feed_back.png)

*The feed board from behind, as KiCad has it. In the middle the H network: a bar joins each row's two patches, a trunk joins the bars, its jack stands
between the rows. Around it the V network: a bar above the top row and one below the bottom row, joined down one side. The slots shimmer through from
the other face.*

**Why one inside the other.** If both networks are fed from the middle they cross at the middle, and if each is fed from an edge they cross in a corner.
The mirrored pairs also cancel the leak between the two polarizations and the crossed field at the beam's centre, on top of what the "T" does in each
patch: the panel solved whole has the crossed field 34 dB or more down straight ahead, where one patch alone had 25.

**How the power is split.** Two 50 ohm lines side by side are 25 ohm. A quarter wave of 35.4 ohm line turns that to 50 and one of 70.7 ohm to 100, and
two hundreds in parallel at the jack are 50 again. There is no resistor between the halves, so what one patch reflects goes partly into the others: the
price of a splitter made of nothing but copper, small while all four patches reflect alike.

**The half wave that makes a mirrored patch agree** is right at one frequency only: 176 degrees at the band's low edge, 184 at the high one. The solver
found it 4 to 6 degrees short as first drawn (a bend and a split are not where a line's middle is), and 0.35 mm of line put it right.

**The wide quarter wave has to be drawn 1.2 mm longer than a quarter wave.** Where a wide line leaves a T, it begins electrically some 1.3 mm out from the
crossing line's middle (`antenna/sim/split.py`, twenty seconds a length: the split alone returns 21 dB when drawn by the formula, 7.45 mm, and 31 to 33 at
8.3 to 8.75). It is drawn 8.65 mm in V. The H network's T has the same fault and a step from wide to narrow that happens to cancel it, so it stays.

**The narrow quarter waves are 0.72 mm wide in H and 0.80 in V, not the 0.60 of 70.7 ohm.** The jack's own transition is not perfect (15 dB, next section), and a feed's match is what is left when
its reflection and the split's have met. A narrow line of lower impedance makes the split's reflection the size and sign that cancels the jack's: the H feed went from 16 dB to 30, V's stands at 19 to 21.
The width was not guessed: the jack solved alone was taken off the solved feed, and what remained said "a quarter less impedance at the split".

**Which of the parts sets the match?** With the sizes that suited one patch, the whole panel was poor at V's lower edge. Three things could do that, and each was solved by itself
(`antenna/sim/join.py` puts them together again; joined, they gave the panel solved whole back within 2 dB over most of the band):

| what | solved | verdict |
|---|---|---|
| the mesh | one patch on the panel's own mesh | no, it seemed: 6 ohm. (It was, by a fault that both meshes had: series u, above) |
| the neighbours | the four patches, each with a port of its own, all driven, no feed (`q4_u_*`) | some: they add 13 to 17 ohm of inductive reactance at the lower edge |
| the feed | each network alone, from its jack and then from the four slots' places (`f_w*`, `b_w*`) | yes: it reflects by itself, and the patches' share adds at one end of the band and cancels at the other |

A circuit of ideal lines (`feed.py`) had the feed's reflection wrong by 10 dB, and the first trim made with it went the wrong way. So the stubs and the patch's sides were set from the solved halves:
H's patch 0.04 mm shorter, V's 0.08 longer, V's stubs 0.10 longer, H's 0.10 shorter.

### The jacks stand on the back, and that is harder than it looks

Vertical SMA jacks on the back point the cables at the aircraft and shorten both networks. But the lines are on that face too, and **a vertical jack's
grounded base would lie on the line that leaves its pin.** So the signal goes round: the pin is soldered on the *front*, a short coplanar line there, in
an opening of the ground plane, takes it out from over the base, and a via brings it to the back where the network begins.

![The feed board's front](images/antenna_feed_front.png)

*The front: a ground plane with eight slots in it, two to a patch, and the two jacks' lines, each a tongue 1.7 mm wide in an opening.*

- **The part**: Samtec SMA-J-P-H-ST-TH1, because its base is flat and grounded all round (its print, revision H: 7.00 mm square, 9.55 mm high). Others
  that look alike stand on feet 2 mm high with the pin in the air between.
- **SMA and not MMCX**: a thread stays tight under vibration, where a snap can turn and wear; the head has SMA, so one kind of cable does; Jason's
  boards take SMA wherever it fits. It costs height and mass (about 3 g each, an estimate).
- **Its legs and pin are 3.95 mm long and the patch board is 3.0 mm above: cut them to 0.8 mm in front.** The board says so in print.
- **The transition is the worst single thing on the panel: 15 dB by itself**, and nearly the same whatever is tried: a front line 1.1 or 1.7 mm wide, 4.5 to 5.5 mm long, all gave 13 to 15,
  and an opening of 4.8 to 6.2 mm round the pin changed 1 dB. (An earlier 19 dB was the tall cell's doing, above.) It is left at 1.7 mm, 5.0 mm and 5.4 mm, and the feed behind it is drawn to cancel it, as the last section says.
  The price: the cancelling holds for this jack and this laminate. With another jack, solve it again.

### Spacers

Four aluminium ones in the corners set the air: Harwin R30-6200314, 3.00 mm long to 0.10 mm by the maker's drawing. Four nylon ones inside take out the
boards' bow, where no field is; theirs (R30-6700394) are only good to 0.20 mm, so measure them and use those that are within 0.1. The side ones are not
placed alike, so that the two boards go together one way only.

### Solder mask over the lines

Yes. Without it the lines are plated with nickel and gold, and nickel at a line's edge, where the current is, is expected to cost more than the mask does (an estimate, not solved). The mask
costs about 0.01 dB a cm and makes a wavelength 1.7 % shorter; the copper's thickness makes it 1.2 % longer, so the two nearly cancel against the
solver's bare, thin copper (`antenna/sim/lines.py`, a field solve of the cross-section).

## The panel solved whole

The generator's copper, both boards, spacers, screws and jacks, read into openEMS (`antenna/sim/solve_panel.py whole`): 4.2 million cells, 15 to 20 minutes a jack (`p_q_H`, `p_q_V`).

| | asked | H jack | V jack |
|---|---|---|---|
| return loss, the worst from 5650 to 5925 MHz | 14 dB | **17.3 dB** | **16.4 dB** |
| the same on a mesh a quarter finer (5.5 million cells) | | 16.7 dB | 17.0 dB |
| 14 dB or better | 5.65 to 5.925 GHz | 5.41 to 6.01 (finer: 5.42 to 6.00) | 5.51 to 6.00 (finer: 5.51 to 6.01) |
| gain, referred to the wave into the jack | about 14 dBi | 13.9 to 14.2 | 13.4 to 13.5 |
| less the copper's loss, which the model leaves out (estimate) | | 0.1 dB | 0.3 dB |
| beam along the track, up and down | 20 to 40, about 35 degrees | 33 to 35, 35 to 37 | 37 to 38, 33 |
| crossed polarization straight ahead; the worst within 20 degrees | 25 dB down | 38; 25 | 34; **24** |
| straight below, the panel leaning 8 to 20 degrees | 15 dB down | 17.5 or more | 25 or more |
| H jack to V jack | 30 dB | 35 | 35 |
| straight back | | -1 to 0 dBi | +3 to +4 dBi |

- **All that was asked, but for 1 dB of crossed polarization at the beam's edge** and half a decibel of gain in V, whose lines are three times as long.
- **V sends a tenth of what it sends forward straight back.** Its long lines lie bare on the back. A metal plate 13 mm behind would turn that round and was not solved: the two
  panels do not need it (below), and it costs depth.
- **What the finer mesh changes** (`p_q2_H`, `p_q2_V`): the reflection moves by 0.02 at most for H and 0.06 for V, as a part of the wave sent (1 is all of it), the gain by 0.1 dB, the coupling
  between the jacks by 0.2 dB. For V that is 16.4 dB against 20.3 at the band's low edge, and 18.5 against 17.4 in its middle. So of V's return loss "about 16 dB" is known and the shape of its curve is not. This is
  the mesh's error alone; what the materials and the solver itself may add is the next section.
- **How long a solve must run.** A feed without resistors rings on after the pulse, and a solve stopped while it rings may show ripples that are not there. These ran until a five-hundredth of the energy was left, 4 ns for H and 7 for V.

## How far to trust the frequency, and how to trim a built panel

**Against a measurement** (`antenna/sim/anchor.py`). A solver can be wrong the same way on every mesh, so an antenna that somebody built and measured was solved with the panel's own mesher: Sullivan and
Schaubert's slot-fed patch of 1985 (report RADC-TR-85-274, page 39), 40 x 30 mm on 1.6 mm of er 2.54, whose impedance is printed at the slot's own middle.

| | resonance | resistance there |
|---|---|---|
| measured | 2.2095 GHz | 58 ohm |
| solved, on three meshes, coarse to fine | 2.1917, 2.1924, 2.1922 | 52, 50, 51 |

**0.8 % low, on every mesh alike.** Their 2.54 is the laminate's nominal value, and 1.6 % less would explain all of it (an estimate), so 0.8 % is the most that is the solver's: 46 MHz at our frequency.
Our patch has air under it, so a laminate's error weighs less there. If the solver does read low, a built panel sits *higher* than drawn, by up to 46 MHz.

*A second, nearer to ours in its construction, does not come out, and why is not known*: a Middle East Technical University thesis of 2012 with two H-shaped slots, foam and the patch under a laminate, at 9 to
10 GHz. Measured dips at 8.55 and 9.87 GHz on one port, 8.57 and 9.91 on the other; solved, one dip of 10 dB at 9.40, and dips at 8.05 and 9.86. The slots couple more in our model than in theirs. Either a size
is not what its table says, or slots with cross-bars over foam are where this solver is weak. **That is a warning about the depth of our match, more than about its frequency.**

**What cannot be held**, from one patch solved with each thing changed (at the panel's mesh), and put together with the solved feed (`join.py ... tol`):

| | H: moves by; worst match in the band | V: moves by; worst match |
|---|---|---|
| as drawn | 17.3 dB | 16.4 dB |
| air 0.1 mm less | +26 MHz; 17.1 | +32 MHz; **14.3** |
| air 0.1 mm more | -29; 16.5 | -41; 17.1 |
| air 0.2 mm less, more | +58, -58; 15.8, 15.3 | +69, -72; **12.7**, 14.6 |
| the patch board's FR-4 4.7, where 4.4 is assumed | -46; 14.8 | -46; 17.7 |
| the patch board's FR-4 4.2 | +31; 19.2 | +32; 14.8 |
| the patch board 0.7 mm thick, where 0.6 is ordered | **-86; 13.4** | **-80**; 15.6 |
| the patch board 0.5 mm thick | **+84**; 15.6 | **+86; 12.4** |
| 0.7 mm thick, and the air set to 2.75 mm for it | -20; 13.6 | -4; 15.0 |
| 0.5 mm thick, and the air set to 3.25 mm for it | +51; 17.6 | +31; 13.6 |
| 0.45 mm thick, and the air set to 3.375 mm for it | +80; 15.6 | +53; **12.6** |
| solder mask of 0.03 mm on both faces of the patch board, and on the ground plane | -61; 14.5 | -54; 17.1 |
| the ground plane's mask alone | -11; 17.0 | -10; 16.6 |
| RO4350B's permittivity 0.05 less, more | 0, -3; 16.7, 17.8 | -3, -3; 17.8, 15.3 |
| patch board 0.4 mm to one side, along x and y | +2; 17.6 | -3; 16.3 |
| the patch's mesh twice as fine | 16.1 | 17.4 |

The spacers and the FR-4 are what matters, its thickness first; the expensive laminate's tolerance hardly shows, and nor does a crooked patch board. **Solder mask had been forgotten**: no solve had it, the board had it on
both faces, and it always pulls down, where there is the least room. So the patch board has none within 5 mm of a patch (2026-12-29), and of the 55 to 60 MHz 10 are left. **Measure the patch board's thickness with a
micrometer when it comes.** JLCPCB holds +-0.1 mm on a board under 1 mm (its [capabilities page](https://jlcpcb.com/capabilities/pcb-capabilities), read 2026-12-29), not the tenth that was assumed here before: that is 85 MHz either way. And its 0.6 mm is the finished board, with copper and mask,
where the solver has 0.6 mm of laminate, so 0.5 is as likely as 0.6. Both boards of an order are likely to be alike. **A thin board gets more air, 0.25 mm for each 0.1 that is missing; a thick one stays at 3.0**: less air brings its frequency back and loses as much in depth (the rows above, solved together). Nothing between 0.45 and 0.7 mm falls under 12 dB,
which costs 0.3 dB. **Set the air by measuring, and sooner 3.1 than 2.9.** The corners' spacers are stacks of steel shim rings, 3 x 6 mm (DIN 988, sold in 0.1, 0.2, 0.3, 0.5 and 1.0 mm, true to 0.02 to 0.05): any air from 2 mm up, taken apart with a screwdriver. The four inner ones carry no load and are printed to the same height. The FR-4's
+-0.3 is an assumption: nobody states it for a 0.6 mm board.

**The sum: a trial.** The match at 14 dB may move up by 240 MHz (H) and 140 (V) before the band's lower end falls out of it, and down by 85 and 75 before the upper end does. It was drawn so, low, because the solver
may read low. Upward the three add to about 125 MHz (the solver 46, the spacers 26 to 32, an FR-4 of 4.1 another 46): inside. Downward to 75 or 87 (the spacers 29 to 41, an FR-4 of 4.7 46): just what there is, if
both go the wrong way at once. That is for the frequency. For the depth there is the second reference that does not come out, and a feed that leans on this jack's own reflection. **So the first two panels are a trial, and to be
ordered as one**: most likely they hold 14 dB over the band, and nobody can promise it from here. At 10 dB of return loss a panel still works and loses 0.3 dB more than at 14, while a second patch board is made.

**How to trim a built panel.** Measure both jacks first (mounted, with the other jack in 50 ohm). Then:

| the band sits | do | how much for 50 MHz |
|---|---|---|
| too high, both ports | **more air**: shims under the patch board at all eight spacers | 0.13 to 0.17 mm |
| too low, both ports | less air: fewer shims. A stack of shim rings is open both ways, a turned spacer of 3.0 mm is not | the same |
| too high or low, one port only | that port's own side of the patch: x for H, y for V, 270 MHz for each millimetre. Shave copper off both ends to go up, add foil tape to go down | 0.19 mm in all, 0.09 at each end |
| in the right place but shallow | the stubs past the slots, on the back: shave to shorten. It moves the depth, hardly the frequency | 0.1 mm at a time |

The air gap is the one to use: it is done on the finished board with a screwdriver, it can be undone, and it moves both ports together, H by 29 MHz and V by 35 for each 0.1 mm. **The second order would change the
patch board alone** (the FR-4 one, a few dollars): its two sides by what the shims and the tape say, and the spacers back to 3.0 mm. The RO4350B board with the feed stays, unless both ports are shallow at the right frequency; then the
stubs' lengths, and that board is made again.

## Two panels: what one hears of the other

56 dB is asked at 250 mW. From one panel's solved near field, by reciprocity, for any placement (`antenna/sim/couple.py`; the table is in
[PANEL_NUMBERS.md](../antenna/PANEL_NUMBERS.md)), checked against two panels solved whole, which agreed to 1 dB:

- **A panel throws its field sideways where that field lies in the panel's own plane**: H above and below it, V along the track. Side by side at 150 mm V to V is -46 dB; one above the other
  H to H is -43. Corner to corner, 150 mm along and 150 up, all four ways are -59 or better.
- **A fence cures it side by side.** A metal sheet half way between the panels, reaching 20 mm in front of them, took V to V at 150 mm from -47 to -57 dB (solved whole, an earlier copper).
- **As the pod holds them, 216 mm apart with a sheet between: V to V -56.8 dB, H to H -63, crossed -67 and -70**, solved with the pod's plastic, boards, plate and leads round them (10 million cells); **V to V -55.5 with
  the Tarot's legs, rails and battery too**. Two panels and a sheet alone had -56.9 with a sheet that reached 20 mm in front of them, and that figure stood here until the pod was put into the model on
  2026-12-28: it took 6 dB away and the aircraft 1 more. The sheet now reaches 35 mm in front, which gives back 5.
  **So the 56 dB that 250 mW ask are met with no margin, and the 52 of 100 mW by 3.5 dB.** What it costs: 0.2 dB of gain, and V's side lobe along the track 3 dB higher (-16 dB). The report, and what was tried
  that did not help: [reviews/2026-12-28-antenna.md](reviews/2026-12-28-antenna.md). The bench has the last word.
  (A network analyzer on a panel sends its milliwatt into the air: section 9 of [PLAN.md](../PLAN.md) comes before that too.)

## Where to point it

A panel looking sideways and leaning down. The echo from ground at slant range R comes back as G² / R³ (a synthetic aperture earns
one power of R back). For the two-row panel from 110 m, relative to its peak gain used at 1000 m (`sim/antenna_plan.py`):

| slant range | below the horizon | leaning 9 degrees | 12 degrees | 15 degrees | 20 degrees |
|---|---|---|---|---|---|
| 150 m | 47 degrees | -14 dB | -5 dB | +1 dB | +9 dB |
| 300 m | 21.5 degrees | +13 dB | +14 dB | +15 dB | +16 dB |
| 600 m | 10.6 degrees | +7 dB | +7 dB | +6 dB | +5 dB |
| 1000 m | 6.3 degrees | 0 dB | -1 dB | -1 dB | -4 dB |
| 1500 m | 4.2 degrees | -6 dB | -6 dB | -8 dB | -10 dB |

*(From the solved panel instead of the textbook's pattern the near edge is better lit: at 150 m and a lean of 12 degrees 0 dB for both polarizations where the table has -5, and at 1000 m
the same to 1 dB. [The whole table](reviews/2026-12-28-antenna.md), 2.4.)*

**Lean it 12 to 15 degrees.** Less starves the near swath for nothing gained far out; more gives up the far swath, which is the part
that needs the gain. The mount should allow 10 to 20 degrees, because the first flights will tell.

## The two boards

`antenna/gen/boards.py` writes both from the numbers that were solved (`antenna/gen/panel.py`), runs KiCad's rules, plots the gerbers and holds the plotted copper against the solved copper.
On the final sizes: **0 errors, 0 warnings, 0 unconnected on both boards; the copper is the solved one to 0.05 mm on its three layers; no solder mask within 5 mm of a patch; seven planted faults of seven found.**

**The order's files are in [`antenna/mfg/release/`](../antenna/mfg/release/)** (2026-12-29; until then the plots lay in a folder that git ignores, and nobody had asked for the drill files): a zip for each board and a page of notes that follows JLCPCB's form line by line, says what
is meant to look odd (eight slots, lines that end in nothing, a layer without copper), and what to do when the boards come, the micrometer first. What is in the zips is read back and held against the solver's shapes: copper, mask, and each hole's place and size. The price of RO4350B is not known: the cart will say.

**When the patch board is ordered, say that the four windows in its solder mask are meant**, on both faces, bare laminate included: a factory may ask, or "mend" them.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/gen/boards.py            both boards, KiCad's rules, gerbers, the comparison (10 s)
    $PY antenna/gen/boards.py -v         with every finding and its place
    $PY antenna/gen/boards.py prove      the planted faults
    $PY antenna/mfg/make_release.py      the order's two zips and their notes, in antenna/mfg/release/; prove: nine planted faults; --stale

**What the rules are told not to report**, found by running them once more on a copy with everything switched on:

| finding | how many | why it is left out |
|---|---|---|
| hole clearance, pad to hole 0 mm (an error) | 4, feed board, all at the footprints NTH and NTV | the end of each shorted stub is joined to the ground plane by a via, on purpose: the short at DC that drains static |
| no courtyard | 2, the same two footprints | they are copper, no part stands there |
| footprint library not in KiCad's table | 12 on the feed board, 8 on the patch board | the library lies beside the boards (`DroneSAR-A.pretty`) and is written by the same script |

Also switched off, with nothing found when on: isolated copper, dangling vias, holes inside a courtyard, a footprint that differs from its library.

## Not done

1. **Measurement.** At C-band the bench can do all of it: return loss and port-to-port coupling on the network analyzer (to 6 GHz), panel-to-panel coupling the same way, the pattern roughly with the
   head itself and a corner reflector. A first panel and a corrected second one is the usual way with patches: the FR-4's permittivity (4.4 assumed) is not known better than a few percent.
2. **The second reference antenna** (METU, 2012) that the solver does not reproduce: until somebody knows why, the slots' coupling is the least certain number here.
3. **The plate behind** (13 mm), if the back lobe turns out to matter on the aircraft.
4. **The aircraft, the cables and the pod's plastic** are in the solves of the leak from panel to panel since 2026-12-28, as estimates of what they are made of. The aircraft's effect on the beam is not solved.
5. **A price for the feed board.** RO4350B at JLCPCB: [TO_FETCH.md](TO_FETCH.md).

## The X-band panel

For the second head ([XBAND.md](XBAND.md)): the same construction, every length times 0.565, 10.0 to 10.5 GHz. **A trial of 2 x 2, 62 mm square, is solved whole and its two boards and the order's files are made** (2026-12-29), so that it can be ordered
with the C-band panels and measured on the 8720ES, which is here until May 2027.

    $PY antenna/gen/boards.py band=x         its boards: DroneSAR-X_trial_feed, DroneSAR-X_trial_patch
    $PY antenna/mfg/make_release.py band=x   the order's zips and notes
    $PY antenna/sim/tol_join.py x            the table of thicknesses below

| 10.0 to 10.5 GHz, the worst of the band (computed, without the copper's loss) | H jack | V jack |
|---|---|---|
| return loss | **15.1 dB** | **12.7 dB** |
| gain straight ahead | 13.7 to 14.3 dBi | 13.3 to 13.5 dBi |
| beam along the track x up and down | 32 to 34 x 34 to 37 deg | 35 to 39 x 28 to 31 deg |
| crossed polarization within 20 deg of ahead | -21 dB | -20 dB |
| backwards | -3 dBi | 0 to 1 dBi |
| H jack to V jack | -32 dB | |

**What does not scale is what had to be found.** Shrinking the drawing gave 10 dB of return loss, because the laminate stays 0.51 mm thick, the jack keeps its size and a via its diameter: at 10 GHz each is nearly twice as long in waves.

1. The jack's own way in (pin, line on the front, via) returned 10.5 dB by itself. Fifteen shapes were tried: a front line of 1.2 mm where the C-band panel has 1.7 gives 14.4.
2. With that, V came to 12.8 dB and H stayed at 10. So the panel was taken apart as the C-band one had been (`join.py`): the feed solved alone from both ends, the four patches alone, and the two joined. The feed was innocent. The slots of H showed 20 ohms too much of series
   reactance, which is what the open stub behind a slot is there to cancel, and at 10 GHz its open end counts for more.
3. The stub cut from 2.0 to 1.55 mm (V's from 1.35 to 1.25): the join foretold 17 dB for H, the whole solve gives 15.1 at worst and 38 at best.

**The patch board's thickness counts for more here.** JLCPCB's +-0.1 mm is a quarter of 0.4 mm:

| the patch board | moves H, V by | the worst return loss, H, V |
|---|---|---|
| 0.4 mm, 1.7 mm of air | | 15.1, 12.7 dB |
| 0.3 mm | +230, +240 MHz | 9.5, 10.2 |
| 0.3 mm, and the air set to 1.95 mm | +130, -5 | 13.6, 11.4 |
| 0.5 mm | -230, -190 | 11.8, 10.2 |

So the micrometer comes first here too, and the shim rings; at 10 dB a panel loses 0.5 dB and still works. One difference of kind to the C-band panel remains: the feed board has to be the low-loss one, since on FR-4 the lines to eight patches would lose 2.6 dB ([XBAND.md](XBAND.md)).

Not solved: two of these beside each other, a finer mesh of the whole, the pod round it.
