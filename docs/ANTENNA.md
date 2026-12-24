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
**This is Jason's to overrule**: if 15 dBi in 105 mm matters more than the simpler feed, the unequal split can be drawn and solved.

## How a patch is fed: through a slot, over air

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

**Two slots, one a polarization.** A slot drives the patch's currents across itself. One slot lies along y and makes the H port, the
other along x and makes the V port. Each is slid along its own length away from the patch's centre, which does not change how
strongly it couples (the patch's field is uniform that way) and keeps the two from crossing: an "L". The arrangement is the
same seen from either port, mirrored in the diagonal.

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

**Taken: RO4350B, 0.51 mm, two layers, which JLCPCB makes.** For four patches it buys 0.8 dB an antenna, 1.6 dB in the image, and for
eight 3 dB; its permittivity is also held where FR-4's is not, and the slots' tuning depends on it. What it costs is not yet known:
JLCPCB's notice of 2023 said from $99.50 for five boards of 100 x 100 mm, and prices changed in 2026 ([TO_FETCH.md](TO_FETCH.md)). The
patch board stays FR-4 at a few dollars. **A first panel on FR-4 throughout is a fair way to learn the construction for $10**, and
the generator will take the laminate as a setting: the slots and stubs have to be solved again for each.

## One patch in the field solver

`antenna/sim/element.py` models one patch with both its slots and lines on a 64 mm ground, in openEMS (FDTD), with the laminates'
loss, and gives each port's match, the coupling between the two ports, the pattern in both polarizations, and what fraction of the
power is radiated. One solve is 15 minutes on two threads. **It is a model: nothing is built.**

What the solves have taught so far, in the order they were run on 2026-12-24:

| series | what was solved | what it showed |
|---|---|---|
| a | patch 20.8 mm; plain slots 9, 10, 11 mm long, slid 6 mm along themselves; wide stubs | **Two faults of the model, not of the antenna.** The absorbing layer stood 5 mm from the boards (it is the outer 8 cells *inside* the box, which the air margin had not counted), and the far-field step was given its centre in millimetres where it wants metres, which turned the radiated power negative. Also: the two stubs' ends were 0.45 mm apart, and joined the ports at -15 dB. The dip was at 5.15 GHz: the patch was too large |
| b | patch 18.0 and 18.6 mm; slots 11.5 and 12.5 mm; narrow stubs 3 mm long | **The match is as wide as is needed**: 14 dB or better over 4.8 to 5.0 % (5.47 to 5.76 GHz), 92 % of the accepted power radiated, 10.3 dBi. But centred 170 MHz low, the ports joined at -16 to -20 dB, cross-polarization only 17 dB down, and **the patch's size changed nothing at all**: 18.0 and 18.6 mm gave the same curves to an ohm. The slots, 11.5 mm long and slid 6.5 mm, reached 3 mm out from under the patch, and their ends were 1 mm from each other: they were radiating by themselves and into each other |
| c | **dog-bone slots** 7 to 8 mm long with 3 mm cross-bars, moved 4 mm along and 3 mm across, both wholly under the patch | running as this is written |

The second lesson is the one worth keeping: *an aperture-coupled patch needs a slot about a fifth of a wavelength long to couple
through 3 mm of air, a patch is under half a wavelength, and two such slots at right angles do not fit under it side by side.* That
is why published dual-polarized patches use crossed or dog-bone slots, and why the first sketch here did not work.

What is believed and what is not: the solver's numbers are of a model with the laminates' loss right at one frequency and copper
without loss or thickness; the mesh has not yet been refined to see what moves; one patch on a 64 mm ground is not a patch among
neighbours. The targets of the table at the top are for the panel, and none of them is met yet.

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

1. **The patch matched over the whole band**, both ports, with the coupling between them and the cross-polarization at their
   targets. (Under way: the table above.)
2. **The panel of four**: two feed networks on one layer, each splitting twice, with the pairs mirrored. Solved whole: about 4
   million cells, an hour or two.
3. **What goes backwards.** A slot radiates both ways, and the feed lines are bare on the back: the back of the panel faces the
   aircraft, its GNSS antenna and the other panel. If the solved panel shows more than a few percent, a plate a quarter wavelength
   behind (13 mm) turns it round, at the cost of depth and of modes between the plates that have to be looked for.
4. **Two panels side by side**: the 56 dB. Patches end to end couple far more than patches side by side; which way the panels sit, how
   far apart, and whether a fence between them is needed are one solve each.
5. **Boards from a generator**, as the head's are: the same numbers that were solved, written as KiCad files, with the solver reading
   the generated copper back (`sim/field/groups.py` does this for the head).
6. **Measurement.** At C-band the bench can do all of it: return loss and port-to-port coupling on the network analyzer (to 6 GHz),
   panel-to-panel coupling the same way, the pattern roughly with the head itself and a corner reflector.

## The X-band panel

The same construction scaled by 0.565: [XBAND.md](XBAND.md) has its table. One difference of kind: at 10 GHz the feed board has to be
the low-loss one, and the air gap is 1.7 mm, where the spacers' tolerance of 0.1 mm is 6 % and starts to count.
