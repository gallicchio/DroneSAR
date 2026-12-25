# The antenna panel in numbers, for whoever has to place it

2026-12-25. **Everything electrical here is computed (openEMS, the whole panel in 3D), nothing is measured.** The mechanics come from
`antenna/gen/panel.py`, which also writes the boards; if a number here differs from that file, the file is right.

One design, used four times or fewer: every panel has an H jack and a V jack and may send or receive.

## Mechanics (settled)

| | |
|---|---|
| outline | 90 x 90 mm, corners 3 mm round |
| depth of the two boards | 4.1 mm: feed board 0.51 (RO4350B), air 3.0, patch board 0.6 (FR-4). The patch board is the outside |
| behind the feed board | jacks 9.6 mm; with a right-angle plug on them allow 20 mm (estimate: measure the plug that is bought) |
| holes to mount it | four, 3.2 mm, for M3, on an 82 x 82 mm square; plated and on the feed board's ground, so a metal frame is at the panel's ground |
| other holes | four, 2.7 mm, for M2.5 nylon screws, at x, y = (0, +23), (0, -23), (+32, 0), (-29.5, -6). Nothing of the mount may lean on them |
| spacers | corners: Harwin R30-6200314, aluminium, 3.00 +-0.10 mm long, 5.0 mm across, for M3 (maker's drawing). Inside: nylon R30-6700394, 3.00 +-0.20: measure them and take those within 0.1 |
| mass | about 32 g (estimate from volumes: boards 20, two jacks 6, screws and spacers 6) |
| top edge | the arrow and TOP on both boards |

**Axes.** Seen from the front, the side that radiates: x to the right, y to the top edge, zero in the middle of the board. Along the track is x.
Turned half round (top edge down) the panel works the same, with the phase of both ports reversed: turn all panels of one aircraft the same way.

**Jacks**, both on the back, standing straight off it (SMA female, Samtec SMA-J-P-H-ST-TH1):

| jack | x | y (from the front) | seen from behind |
|---|---|---|---|
| H (field along the track) | -2.8 mm | 0.0 | 2.8 mm right of the middle |
| V (field up and down) | -32.2 mm | +7.8 mm | 32.2 mm right of the middle, 7.8 mm up |

The cable leaves straight back, or in any direction in the panel's plane with a right-angle plug, since the jack is round. A frame behind the panel must
leave a hole of at least 16 mm at each jack for the plug's nut and a wrench. **Tighten with a second wrench on the jack's body**: the
board is 0.5 mm thick.

**Keep metal away from the back**, except the four corners: the feed's lines are on that face, unshielded. A plate has to be 13 mm behind
it or more (not solved yet). Carbon fibre counts as metal.

## Where to put two panels: the short answer

**Corner to corner: the receiving panel at least 110 mm along the track and 110 mm up (or down) from the sending one, better 150 and 150.** Then
all four ways from jack to jack are 56 dB down (at 110) or 62 dB (at 150) with nothing between the panels. The two obvious places each spoil one
polarization, because a panel throws its field sideways where that field lies in the panel's own plane: H above and below, V along the track.

Worst frequency of the band, free space (no aircraft, no mount, no cables). Asked: 56 dB at 250 mW, 52 at 100 mW. The mixer overloads only near 42.

| the second panel's centre from the first's | H to H | V to V | H to V | V to H |
|---|---|---|---|---|
| **110 mm along and 110 mm up** | -56 | -60 | -60 | -57 |
| **150 mm along and 150 mm up** | -62 | -71 | -68 | -63 |
| 200 mm along and 200 mm up | -68 | -76 | -73 | -69 |
| 200 mm along and 110 mm up | -66 | -60 | -62 | -67 |
| beside it, 110 mm along the track | -54 | **-43** | -59 | -61 |
| beside it, 150 mm | -58 | **-46** | -61 | -67 |
| beside it, 200 mm | -68 | **-49** | -66 | -70 |
| beside it, 300 mm | -72 | **-53** | -74 | -74 |
| beside it, 400 mm | -73 | -56 | -76 | -77 |
| above it, 110 mm | **-39** | -46 | -47 | -48 |
| above it, 150 mm | **-43** | -56 | -53 | -56 |
| above it, 200 mm | **-46** | -59 | -58 | -63 |
| above it, 300 mm | **-51** | -63 | -64 | -70 |
| above it, 400 mm | **-53** | -66 | -67 | -74 |
| back to back, 150 mm between them, facing away | **-36** | **-29** | -61 | -61 |

From the solved near field of one panel, by reciprocity (`antenna/sim/couple.py`; its arithmetic agrees with dipoles in closed form to 0.01 dB, and
with Friis at 30 m to 0.01 dB). **Checked by a full solve of two panels** side by side at 150 mm, V to V (`antenna/sim/results/q_a_V.json`, 4.7 million cells): -47 to -48 dB,
where the near field says -46 to -47: the two agree to 1 dB at every frequency. V to H: -66 against -67.

**If they have to stand side by side: 150 mm and a fence.** A metal sheet half way between the panels, square to their faces, 90 mm long (the panel's height),
from the jacks' depth to 20 mm in front of the patch boards (34 mm in all), takes V to V from -47 to **-57 dB** and leaves V to H at -65 (solved whole,
`q_a_Vf.json`, 5.4 million cells). That is 56 dB in all four ways, by 1 dB. Not solved with it: H to H (-58 without it), and what it does to the beam.

## What it radiates

First coarse solves (`antenna/sim/results/p_a_H.json` and `p_b_V.json`, 2.1 million cells). The jacks' transition has been improved since, which
changes the match and not the pattern.

| 5650 to 5925 MHz | H jack | V jack | asked |
|---|---|---|---|
| gain straight ahead, referred to the wave into the jack, without copper loss | 13.7 to 14.0 dBi | 13.3 to 13.6 dBi | about 14 |
| copper loss to take off that (estimate, 0.03 dB a cm) | 0.1 dB | 0.3 dB | |
| beam along the track (x) | 33 to 35 deg | 37 to 38 deg | 20 to 40 |
| beam up and down (y) | 35 to 38 deg | 32 to 33 deg | about 35 |
| crossed polarization straight ahead; worst within 20 deg | -48 dB; -24 dB | -37 dB; -24 dB | -25 dB |
| H jack to V jack | -36 dB | -36 dB | |
| straight below the aircraft, the panel leaning 12 to 15 deg | 16 to 17 dB down | 28 dB down or more | 15 dB down |
| **straight back** | **-2 to 0 dBi** | **+3 to +4 dBi** | |

The V jack's long lines lie on the back and radiate there: V is only 10 dB weaker backwards than forwards, H 14 to 16 dB.

**In the panel's own plane**, dBi, the worst of the band:

| towards | H jack: field square to the face / in the plane | V jack: square to the face / in the plane |
|---|---|---|
| +x (along the track) | -15 / -27 | -21 / **-6** |
| -x | -13 / -31 | -22 / -11 |
| +y (above) | -12 / **-8** | -12 / -22 |
| -y (below) | -16 / **-6** | -17 / -27 |

## What is still moving (2026-12-25, night)

**The patches' and slots' sizes are being tuned again**: the solve they came from had a line and a slot at the wrong width in its mesh. That changes the
match at the jacks (now 9 to 12 dB at the band's upper edge on a good mesh, 14 asked) by a millimetre at most in the patches, hidden between the boards. **Outline, holes,
spacers and depth stay; the jacks may move by a millimetre; gain, beams and the coupling table by about 0.5 dB and 3 dB.** Do not order the boards.

## How far to trust it

| number | how far |
|---|---|
| outline, holes, jacks | exact: the boards' own files |
| gain, beams | 0.5 dB, 2 deg. The textbook's array factor gave 13.5 dBi and 37 x 36 deg before anything was solved |
| backwards | 2 dB; the cables, the mount and the aircraft are not in it and will change it |
| in the panel's plane | 3 dB, more where it is under -20 dBi. It comes from the board's edges, and one mesh only has been solved |
