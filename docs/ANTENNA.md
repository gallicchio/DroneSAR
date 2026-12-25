# The antennas (DroneSAR-A), begun

**Begun 2026-12-24 on Jason's word. What exists: the plan's numbers (`sim/antenna_plan.py`, textbook models) and one patch in a 3D
field solver (`antenna/sim/element.py`). What does not: a panel, its feed network, a board, a measurement.** Every figure below is
computed, and says by what.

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
panel's figure waits for the panel's solve.)

**Two rows, because of the ground below.** One row is 70 degrees high and only 16 dB down straight below; two rows are 36 degrees
high, 21 dB down, and put their first null 44 degrees under the beam, which is the near edge of the swath when the panel leans 12
degrees. Three rows (24 degrees) light less than the swath.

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
| m | **18.17 by 18.39 mm**, by the 270 MHz a millimetre | **Both ports centred**: the H port matches best at 5.787 GHz, the V port at 5.798 GHz, where the band's middle is 5.7875. Return loss 14.7 and 14.8 dB at worst in the band, and 14 dB or better from 5.647 to 5.928 GHz for both (4.8 %), which is the band with 3 MHz over at each end. The ports -45.3 dB apart; cross-polarization 25 dB down within 30 degrees; 93 % radiated; 10.1 and 10.2 dBi. **This is the patch the panel is drawn with** |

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
without loss or thickness; the mesh has not yet been refined to see what moves; one patch on a 64 mm ground is not a patch among
neighbours. The targets of the table at the top are for the panel. For one patch in the model, over series e to j:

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
**(Not so: series n, next. The model's V line was 0.9 mm wide where 1.12 was drawn, and its H slot too wide.)**
**The model is one thing and the board another**: the FR-4 above the patch (4.4 assumed) and the 3 mm of air
move a real patch by more than 20 MHz, and the band has 3 MHz to spare at each end. A first panel on the network analyzer and a second
panel will finish it, as for any patch antenna.

**The match is as wide as the band and no wider.** 4.7 to 5.0 % at 14 dB is 270 to 290 MHz, and the band is 275. Nothing is left for
the air gap's tolerance (0.1 mm in 3 mm moves the resonance by tens of MHz, an estimate) or for the etch. At 10 dB of return loss,
which costs 0.3 dB more than 14 dB does, the same patch is good over about 8 %. So either the target is the wrong one for the edges
of the band, or the patch needs more width: more air with the slot and stub tuned again, or a second patch stacked over the first.
That is a choice to make with the panel's solve in hand, not before.

### Series n: the same patch, on a mesh that has every edge

The panel solved whole matched far worse than its circuit said, and one patch alone on the panel's mesh showed why: 34 ohm at 5.8 GHz where series m
had 49. Neither mesh was right. The mesher wants a line on both sides of every copper edge and leaves one out where two would be too close; in series m
the lines at x = +-0.56, the edges of the V port's 1.12 mm line, had gone, and the V line was solved 0.9 mm wide. `antenna/sim/solve_panel.py patch` now
prints every edge that has no line of its own, and refuses a mesh that lost a wanted one. On that mesh, and on one a third finer (the two agree within 4 ohm over the band):

| | series m's sizes, solved again | **series n** |
|---|---|---|
| patch, along x and along y | 18.17 x 18.39 mm | **17.90 x 18.25 mm** |
| H slot: bar, cross-bars, stub past it | 7.5, 3.25, 3.5 mm | **7.75, 3.4, 3.0 mm** |
| V slot | 8.3, 3.75, 2.15 mm | **8.7, 3.95, 1.75 mm** |
| return loss at 5.65, 5.80, 5.925 GHz, H | 16, 14, 10 dB | **17, 27, 16 dB** |
| the same, V | 23, 16, 10 dB | **15, 23, 17 dB** |

Longer slots couple more, so the resistance at the band's upper edge comes back up toward 50 ohm; the shorter stub takes off the reactance that adds.
(`antenna/sim/results/c1_*.json`, `c2_*.json` the finer mesh, `n_*.json`.)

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
patch: the panel solved whole has the crossed field 32 dB or more down straight ahead, where one patch alone had 25.

**How the power is split.** Two 50 ohm lines side by side are 25 ohm. A quarter wave of 35.4 ohm line turns that to 50 and one of 70.7 ohm to 100, and
two hundreds in parallel at the jack are 50 again. There is no resistor between the halves, so what one patch reflects goes partly into the others: the
price of a splitter made of nothing but copper, small while all four patches reflect alike.

**The half wave that makes a mirrored patch agree** is right at one frequency only: 176 degrees at the band's low edge, 184 at the high one. The solver
found it 4 to 6 degrees short as first drawn (a bend and a split are not where a line's middle is), and 0.35 mm of line put it right.

**The wide quarter wave has to be drawn 1.2 mm longer than a quarter wave.** Where a wide line leaves a T, it begins electrically some 1.3 mm out from the
crossing line's middle (`antenna/sim/split.py`, twenty seconds a length: the split alone returns 21 dB when drawn by the formula, 7.45 mm, and 31 to 33 at
8.3 to 8.75). It is drawn 8.65 mm in V. The H network's T has the same fault and a step from wide to narrow that happens to cancel it, so it stays.

**V's narrow quarter waves are 0.80 mm wide, not the 0.60 of 70.7 ohm, and its stubs past the slots 2.05 mm long.** With the sizes that suited one patch, the whole panel
returned only 10.7 dB at V's lower edge. Three things could do that, and each was solved by itself (`antenna/sim/join.py` puts them together):

| what | solved | V slot at 5.65, 5.80, 5.925 GHz | verdict |
|---|---|---|---|
| the mesh | one patch on the panel's own mesh (`o_g_V`) | 70-9j, 46-10j, 33-3j ohm; on the patch's mesh 71-3j, 51-8j, 38-3j | no: 6 ohm |
| the neighbours | the four patches, each with a port of its own, all driven, no feed (`q4_n_V`) | 68+9j, 52+2j, 41+5j | hardly: 10 ohm of reactance |
| **the feed** | the V network alone, from its jack and then from the four slots' places (`f_i_V`, `b_f_V`) | | **yes: it returned 13.7 dB itself at the lower edge, and seen from the slots only 11** |

The feed's reflection and the patches' add at the lower edge and cancel at the upper one, so the match looked shifted up when nothing had shifted. Joined, the two solved
halves give the whole panel's match back within 2 dB below 5.80 GHz. A wider narrow line takes the reflection off the lower edge (23.6 dB there, 15 at the upper), and a longer
stub does the rest. A circuit of ideal lines (`feed.py`) had the feed's reflection wrong by 10 dB, and the first trim made with it went the wrong way.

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
- **The transition was the worst thing on the panel at first**: 11 dB return loss as drawn by the rules for a 50 ohm line. A wider opening round the pin
  (5.4 mm), a line of lower impedance (1.7 mm) and a shorter one (5.0 mm) brought it to 19 dB or better; 18 on a finer mesh. A narrower line, the first guess,
  made it 7.5. What is wrong is inductance at the via, and a wide line's capacitance is what cancels it.

### Spacers

Four aluminium ones in the corners set the air: Harwin R30-6200314, 3.00 mm long to 0.10 mm by the maker's drawing. Four nylon ones inside take out the
boards' bow, where no field is; theirs (R30-6700394) are only good to 0.20 mm, so measure them and use those that are within 0.1. The side ones are not
placed alike, so that the two boards go together one way only.

### Solder mask over the lines

Yes. Without it the lines are plated with nickel and gold, and nickel at a line's edge, where the current is, is expected to cost more than the mask does (an estimate, not solved). The mask
costs about 0.01 dB a cm and makes a wavelength 1.7 % shorter; the copper's thickness makes it 1.2 % longer, so the two nearly cancel against the
solver's bare, thin copper (`antenna/sim/lines.py`, a field solve of the cross-section).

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

**Lean it 12 to 15 degrees.** Less starves the near swath for nothing gained far out; more gives up the far swath, which is the part
that needs the gain. The mount should allow 10 to 20 degrees, because the first flights will tell.

## Not done, in the order it will be

1. ~~The patch centred~~ Done in the model (series m, on the finer mesh): the table above.
2. **The panel of four**: two feed networks on one layer, each splitting twice, with the pairs mirrored. Solved whole: about 4
   million cells, an hour or two.
3. **What goes backwards.** A slot radiates both ways, and the feed lines are bare on the back: the back of the panel faces the
   aircraft, its GNSS antenna and the other panel. If the solved panel shows more than a few percent, a plate a quarter wavelength
   behind (13 mm) turns it round, at the cost of depth and of modes between the plates that have to be looked for.
4. **Two panels side by side**: the 56 dB. Patches end to end couple far more than patches side by side; which way the panels sit, how
   far apart, and whether a fence between them is needed are one solve each. What others report says that this is the hard number:
   a 24 GHz paper measured about 27 dB between patch boards side by side in one plane and 55 dB back to back, and nobody found states
   a measured figure for a drone's radar at C or X band ([XBAND_PRIOR_ART.md](reference/XBAND_PRIOR_ART.md); the paper was opened
   by the survey's agent, not by me). If the panels cannot reach it, the transmit power comes down dB for dB, which the head's
   attenuator already allows.
5. **Boards from a generator**, as the head's are: the same numbers that were solved, written as KiCad files, with the solver reading
   the generated copper back (`sim/field/groups.py` does this for the head). To settle there: whether the feed lines lie under
   solder mask or bare. Mask adds a lossy layer on the line; bare lines are plated, and ENIG's nickel sits at the line's edges,
   where the current is densest. Neither is in the model or the loss table yet (both are tenths of a dB over a panel, an estimate).
6. **Measurement.** At C-band the bench can do all of it: return loss and port-to-port coupling on the network analyzer (to 6 GHz),
   panel-to-panel coupling the same way, the pattern roughly with the head itself and a corner reflector.

## The X-band panel

The same construction scaled by 0.565: [XBAND.md](XBAND.md) has its table. One difference of kind: at 10 GHz the feed board has to be
the low-loss one, and the air gap is 1.7 mm, where the spacers' tolerance of 0.1 mm is 6 % and starts to count.
