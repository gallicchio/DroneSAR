# The antenna panel in numbers, for whoever has to place it

2026-12-25. **Everything electrical here is computed (openEMS, the whole panel in 3D), nothing is measured.** The mechanics come from
`antenna/gen/panel.py`, which also writes the boards; if a number here differs from that file, the file is right.

One design, used four times or fewer: every panel has an H jack and a V jack and may send or receive.

| 5650 to 5925 MHz, the worst of the band | H jack | V jack | asked |
|---|---|---|---|
| gain straight ahead (without the copper's loss: 0.1 dB for H, 0.3 for V, an estimate) | 13.9 dBi | 13.4 dBi | about 14 |
| beam along the track x up and down | 33 to 35 x 35 to 37 deg | 37 to 38 x 33 deg | 20 to 40 x about 35 |
| return loss | **17.3 dB** | **16.4 dB** | 14 |
| 14 dB or better | 5.41 to 6.01 GHz | 5.51 to 6.00 GHz | 5.65 to 5.925 |
| both again, on a finer mesh | 16.7 dB; 5.42 to 6.00 GHz | 17.0 dB; 5.51 to 6.01 GHz | |
| H jack to V jack of one panel | -35 dB | -35 dB | -30 |
| **two panels as the pod holds them, 216 mm apart, the fence between, the pod's plastic, boards and leads round them: into the other's same jack** | **-63 dB** | **-56.8 dB** | -56 dB at 250 mW, -52 at 100 |
| the same with the Tarot's legs, rails and battery | not solved | **-55.5 dB** | the same |
| into the other's crossed jack, with the pod | -70 dB | -67 dB (-64 with the Tarot) | the same |

## Mechanics (settled)

| | |
|---|---|
| outline | 90 x 90 mm, corners 3 mm round |
| depth of the two boards | 4.1 mm: feed board 0.51 (RO4350B), air 3.0, patch board 0.6 (FR-4). The patch board is the outside |
| behind the feed board | jacks 9.6 mm; with a right-angle plug on them allow 20 mm (estimate: measure the plug that is bought) |
| holes to mount it | four, 3.2 mm, for M3, on an 82 x 82 mm square; plated and on the feed board's ground, so a metal frame is at the panel's ground |
| other holes | four, 2.7 mm, for M2.5 nylon screws, at x, y = (0, +23), (0, -23), (+32, 0), (-29.5, -6). Nothing of the mount may lean on them |
| spacers | corners: Harwin R30-6200314, aluminium, 3.00 +-0.10 mm long, 5.0 mm across, for M3 (maker's drawing). Inside: nylon R30-6700394, 3.00 +-0.20: measure them and take those within 0.1. **For the two trial panels sooner stacks of steel shim rings, 3 x 6 mm (DIN 988), at the corners and printed rings inside**: the air is what trims the frequency, and it is chosen by the patch board's measured thickness ([how](../docs/ANTENNA.md#how-far-to-trust-the-frequency-and-how-to-trim-a-built-panel)); 3.0 to 3.4 mm, so nothing else moves by more |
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

**Keep metal away from the back**, except the four corners: the feed's lines are on that face, unshielded. **And keep everything but air 2 mm off the lines**: plastic that lies on an open line is part of it (the wave on it 9 % slower, under 1 % with 1.5 mm of air between: `antenna/sim/tol_cover.py`). `mech/pod.py` asks for 1.5 mm. A plate has to be 13 mm behind
it or more (not solved yet). Carbon fibre counts as metal.

## Where to put two panels: the short answer

**Corner to corner: the receiving panel at least 130 mm along the track and 130 mm up (or down) from the sending one, better 150 and 150.** Then all four
ways from jack to jack are 56 dB down or more (130 read between the rows for 110 and 150; 59 at 150) with nothing between the panels. **Or side by side with a metal fence between them**, as the pod has it. The two
obvious places each spoil one polarization, because a panel throws its field sideways where that field lies in the panel's own plane: H above and below, V along the track.

Worst frequency of the band, free space (no aircraft, no mount, no cables, no fence). Asked: 56 dB at 250 mW, 52 at 100 mW. The mixer overloads only near 42.

| the second panel's centre from the first's | H to H | V to V | H to V | V to H |
|---|---|---|---|---|
| 110 mm along and 110 mm up | -55 | -55 | -55 | -53 |
| **150 mm along and 150 mm up** | -61 | -61 | -60 | -59 |
| 200 mm along and 200 mm up | -66 | -65 | -63 | -65 |
| 200 mm along and 110 mm up | -68 | -60 | -68 | -61 |
| 110 mm along and 200 mm up | -55 | -58 | -58 | -59 |
| beside it, 110 mm along the track | -61 | **-44** | -58 | -66 |
| beside it, 150 mm | -62 | **-46** | -67 | -68 |
| beside it, 200 mm | -67 | **-49** | -72 | -72 |
| **beside it, 216 mm (the pod, without its fence)** | -67 | **-50** | -74 | -72 |
| beside it, 300 mm | -70 | **-54** | -75 | -74 |
| beside it, 400 mm | -72 | -57 | -78 | -76 |
| above it, 110 mm | **-40** | -46 | -48 | -54 |
| above it, 150 mm | **-43** | -56 | -56 | -63 |
| above it, 200 mm | **-46** | -62 | -61 | -70 |
| above it, 300 mm | **-51** | -69 | -67 | -77 |
| above it, 400 mm | **-54** | -74 | -70 | -79 |
| back to back, 150 mm between them, facing away | **-36** | **-28** | -55 | -55 |

From the solved near field of one panel, by reciprocity (`antenna/sim/couple.py`; its arithmetic agrees with dipoles in closed form to 0.01 dB, and
with Friis at 30 m to 0.01 dB). **Checked by a full solve of two panels** side by side at 150 mm, V to V (`antenna/sim/results/q_a_V.json`, 4.7 million cells): -47 to -48 dB,
where the near field said -46 to -47: the two agree to 1 dB at every frequency. V to H: -66 against -67. (Both with an earlier copper, whose match was worse.)

**If they have to stand side by side: 150 mm and a fence.** A metal sheet half way between the panels, square to their faces, 90 mm long (the panel's height),
from the jacks' depth to 20 mm in front of the patch boards (34 mm in all), takes V to V from -47 to **-57 dB** and leaves V to H at -65 (solved whole,
`q_a_Vf.json`, 5.4 million cells). That is 56 dB in all four ways, by 1 dB. Not solved with it: H to H (-58 without it), and what it does to the beam.

**As the pod holds them** (V sending: `pod_q_V.json`, the final copper, 12.7 million cells; H sending: `pod_H.json`, 12.1 million): 216 mm between centres along the track, and half way an aluminium sheet
1 mm thick, 90 mm high, from 19.5 mm behind the feed boards' front to 23.6 mm before it (19.5 mm past the patch boards), with its two 10.4 mm holes for the tubes. **H sending was solved before the last trim** (0.1 mm on the stubs and patches, 0.12 mm on H's narrow lines) and on the mesh that was then found
wrong under the lines ([docs/ANTENNA.md](../docs/ANTENNA.md), series u). V sending was solved both ways (`pod_V.json` is the earlier): V to V went from -56.0 to -56.9 dB and V to H from -70.5 to -70.3,
so the trim and the mesh together are worth about 1 dB here. H's have 18 dB to spare and were not solved again. The table of free space above is all of the final copper.

| from one panel into the other, the worst of the band | with the fence, solved whole | without it, from the near field |
|---|---|---|
| V to V (final copper) | **-56.9 dB** | -50 |
| H to H (before the last trim) | -75 dB | -67 |
| V to H (final copper) | -70 dB | -72 |
| H to V (before the last trim) | -74 dB | -74 |

| what the fence does to the panel that sends | H jack | V jack |
|---|---|---|
| gain ahead | 0.1 dB less at the low edge, else the same | 0.1 to 0.2 dB more |
| beam along the track; its middle | the same within 1 deg; it leans up to 1 deg toward the free side | 1 to 2 deg narrower; 0.4 deg at most |
| return loss, worst, against the same panel alone | 1 dB better | the same (16.6 dB) |

Those tables are of two panels and a sheet in empty space. **On 2026-12-28 the pod and the aircraft were put round them** (`antenna/sim/tol_solve.py`, on a mesh that gives the bare pair 0.8 dB less;
[the report](../docs/reviews/2026-12-28-antenna.md)):

| V sending, into the other panel's V jack | the fence 20 mm in front, as it was | **35 mm in front, as it is** |
|---|---|---|
| two panels and the fence | -57.7 dB | -62.7 |
| and the pod: tubes, plastic, three boards, heat plate, leads | -51.6 | **-56.8** |
| and the Tarot's legs, rails and battery | -50.6 | **-55.5** |

**So V to V is where 250 mW asks it to be, within half a decibel and with no margin, and 3.5 dB better than 100 mW asks.** The taller sheet costs 0.2 dB of gain and lets V's side lobe along the track rise from -19 to -16 dB.
Panels farther apart (300 mm: 4 dB more) would buy some; not solved with the pod. If the bench shows less than 56, lower the power first: the radar does not break, its noise rises.

## What it radiates

`antenna/sim/results/p_q_H.json` and `p_q_V.json`, 4.2 million cells each, the copper of the boards.

| 5650 to 5925 MHz | H jack | V jack | asked |
|---|---|---|---|
| gain straight ahead, referred to the wave into the jack, without copper loss | 13.9 to 14.2 dBi | 13.4 to 13.5 dBi | about 14 |
| radiated, of the power accepted | 93 % | 89 % | |
| beam along the track (x) | 33 to 35 deg | 37 to 38 deg | 20 to 40 |
| beam up and down (y) | 35 to 37 deg | 33 deg | about 35 |
| the beam's middle moves over the band | 1.7 deg along x, 0.3 along y | 0.2 deg along x, 1.5 along y | |
| crossed polarization straight ahead; worst within 20 deg | -38 dB; -25 dB | -34 dB; -24 dB | -25 dB |
| straight below the aircraft, the panel leaning 8 to 20 deg | 17.5 dB down or more | 25 dB down or more | 15 dB down |
| **straight back** | **-1 to 0 dBi** | **+3 to +4 dBi** | |

The V jack's long lines lie on the back and radiate there: V is only 10 dB weaker backwards than forwards, H 14 to 16 dB.

**In the panel's own plane**, dBi, the worst of the band:

| towards | H jack: field square to the face / in the plane | V jack: square to the face / in the plane |
|---|---|---|
| +x (along the track) | -15 / -38 | -17 / **-7** |
| -x | -16 / -43 | -23 / -11 |
| +y (above) | -14 / **-7** | -15 / -23 |
| -y (below) | -14 / **-7** | -18 / -25 |

## How far to trust it

| number | how far |
|---|---|
| outline, holes, jacks | exact: the boards' own files |
| gain, beams | 0.5 dB, 2 deg. The textbook's array factor gave 13.5 dBi and 37 x 36 deg before anything was solved |
| backwards | 2 dB; the cables, the mount and the aircraft are not in it and will change it |
| in the panel's plane | 3 dB, more where it is under -20 dBi. It comes from the board's edges |
| match | see the two meshes at the top, and what moves it in [docs/ANTENNA.md](../docs/ANTENNA.md) |
