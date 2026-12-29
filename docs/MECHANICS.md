# The pod: how it all goes together

**Drawn and checked against itself on 2026-12-24; nothing is printed, bought or weighed.** The boards on each other, the plate that takes the head's heat, the
two antenna panels, every lead, and what meets the aircraft. The numbers are computed by `mech/pod.py` from the boards' own files and `mech/settings.json`.

    python3 mech/build.py            the solids, the clash check at three tilts, lengths, bends, weight, the printed parts (1 min)
    python3 mech/prove.py            plants 15 faults and sees that the check finds them (1 min)
    python3 tools/render_stack.py    the pictures below (KiCad's export and Blender); quick: rough ones
    ~/.local/micromamba/envs/em/bin/python sim/plate.py     the heat plate (2 s)
    ~/.local/micromamba/envs/em/bin/python sim/x6_plate.py  does the plate under the Tarot shake in the propellers' band? (5 s)

| the stack | the same, drawn apart, from underneath |
|---|---|
| ![the three boards on each other](images/stack_above.png) | ![drawn apart](images/stack_apart.png) |

| the pod, from the side that is looked at | from behind |
|---|---|
| ![the pod from the front](images/pod_front.png) | ![the pod from behind](images/pod_back.png) |

*The head is its real board. The digitizer is its board file, as far as its layout has come. The Raspberry Pi is drawn from its maker's sheet of dimensions.*

## The stack

From the top: the RF head, the digitizer, the Raspberry Pi. Heights from the head's top face:

| from | to | mm | why |
|---|---|---|---|
| shield covers | head's top | 6.0 | Laird's covers |
| head | digitizer | 11.0 | the header's 2.54 mm of plastic in an 8.5 mm socket; a standard spacer |
| digitizer | carrier ring | 10.0 | a standard spacer; the ring is notched for the Ethernet jack |
| digitizer | Raspberry Pi's board | 18.0 | the Ethernet jack is 13.5 mm high; the Raspberry Pi's soldered pins stand 2.1 mm out of its back |
| the whole stack | | 55 | without a drive for the Raspberry Pi |

**The digitizer's parts look down.** Its Ethernet jack is higher than the 11 mm between the boards, so it cannot look at the head. That leaves the digitizer's
upper face as bare ground, a shield between its own switching converters and the head, and it leaves room for the heat plate.

**The Raspberry Pi hangs upside down.** Then its processor looks into the open air under the pod and not at the digitizer, its card and drive can be reached,
and a second ground plane lies between its switching converters and the digitizer's amplifiers. Its jacks look the same way as the digitizer's, so the Ethernet lead is
one short loop. The price: its USB and Ethernet jacks (15.8 mm) are the lowest thing under the stack, and somebody has to turn the pod over to read the print.

**Its holes are not the boards' holes** (58 by 49 against 93 by 51), on purpose: a Raspberry Pi must never go on the head's header, which has the battery's voltage on
it. So a printed ring carries it.

**The converter for the Raspberry Pi** stands on edge beside it: 5 V at 5 A from the same battery lead. None is chosen. Through its USB-C jack the
Raspberry Pi 5 limits its own USB jacks to 0.6 A unless the supply says it can give 5 A or a setting says so (from memory: to be read in its documents when the converter is chosen).

## The head's heat

The head makes 8.4 W and its back is bare but for the header. A plate of 2 mm aluminium on a 1 mm silicone pad covers the transmitter, the receivers and the regulators, and
runs out past the west edge, the one with no jack, where a wing stands up. The amplifier is 24 mm from that edge. Computed ([`sim/plate.py`](../sim/plate.py); the
air's part is a guess), with 40 C around it:

| case | heat | board, mean | amplifier's junction (limit 170 C) |
|---|---|---|---|
| no plate, a fan on the head's top only | 8.4 W | 88 C | **174 C** |
| the plate without its wing | 8.4 W | 84 C | 159 C |
| **the plate as drawn**, a fan or the propellers' wash | 8.4 W | 75 C | **148 C** |
| the same, 100 mW sent | 7.8 W | 72 C | 132 C |
| the same, strong wash | 8.4 W | 62 C | 135 C |
| the same, an amplifier at the top of its data sheet's current | 9.4 W | 79 C | **174 C**: against the rule below |
| the same amplifier at 100 mW | 8.5 W | 75 C | 152 C |
| still air: the bench without a fan | 8.4 W | 117 C | **190 C** |

- **It is worth 26 degrees.** [LAYOUT.md](LAYOUT.md) had said 46 to 58, from a plate guessed at 0.30 W/K before one was drawn. At its drawn shape it is 0.13.
- **An amplifier at the top of its data sheet's current still passes 170 C**, by a few degrees. **The rule: such a part stays at 100 mW** (step 7 of [BRINGUP.md](BRINGUP.md) measures it), and
  `head/build.py` runs `sim/plate.py`, which stops if any case the rule allows passes the limit. Other ways: a finned heat sink stuck on the wing (three times its area takes
  8 degrees off), or the bench trial of the amplifier at 3.4 V.
- A larger wing hardly helps (1 or 2 degrees). **Air through the gap between the boards does** (10 degrees), so nothing may close the gap's north side.
- Still: never without moving air.

## The antennas

**Two equal panels side by side along the track, one sending, one receiving**, both on two tubes: the upper one is the hinge, the lower one sets the lean.

| | |
|---|---|
| looking | across the track and down; 12 degrees below the horizon, to be set from 8 to 20 |
| middle to middle | 216 mm; less does not clear the side plates, more is a longer tube |
| panel | 90 by 90 mm, 2 boards with 3 mm of air ([ANTENNA.md](ANTENNA.md)), its two jacks on the back |
| holds | four nylon M3 screws a panel, 82 mm apart, into printed arms clamped round the tubes. **An arm stands on two feet at its screws and is 2 mm clear of the feed board between them**, open toward the panel's middle where the V jack stands |

- **Why side by side and not one above the other:** the pod stays 99 mm high, which is what fits under an airframe, and it is the better of the two: one above the other, the
  H jacks hear each other 46 dB down at 200 mm.
- **What side by side costs.** 56 dB between sender and receiver is asked at 250 mW ([ANTENNA.md](ANTENNA.md)). Computed from one panel's solved field, in free space, the worst of the
  band (`antenna/sim/couple.py`; not measured, and without the boards and the frame that stand between the two):

  | the receiving panel, from the sending one | H to H | **V to V** | H to V | V to H |
  |---|---|---|---|---|
  | **216 mm along the track, as drawn** | -67 | **-50** | -74 | -72 |
  | 260 mm along | -69 | -52 | -74 | -74 |
  | 216 mm along, 50 mm lower | -69 | -54 | -59 | -62 |
  | 216 mm along, 90 mm lower | -73 | -58 | -63 | -67 |
  | 216 mm along, 60 mm further forward, toward the ground looked at | -59 | -53 | -68 | -66 |

  A panel throws its field sideways where that field lies in the panel's own plane, so V leaks along the track. **V to V falls 6 dB short; the other three have 11 dB to spare.**
  In the image that is **1.5 to 2 dB more noise in the V to V channel alone** at 250 mW, under 1 dB at 100 mW (`sim/level_plan.py`, "What it costs to have less"): the leads are short, so
  the leak comes only 3 to 4 ns late (an estimate) and most of the synthesizer's noise in it cancels in the mixer. The mixer itself is not near its limit, which is at 42 dB.
- **So the frame stays side by side, and a fence stands between the panels**: a sheet of aluminium, 90 by 58 by 1 mm, across the two tubes half way, 35 mm out in front of the
  panels. It leans with them, since the tubes do. Two panels solved whole at 150 mm had 47 dB from V to V without such a sheet and **57 with it**
  (`antenna/sim/results/q_a_V.json`, `q_a_Vf.json`); the same two solves agree with the table above to 1 dB. **The pair as the pod holds it, 216 mm
  apart, solved whole with the tubes, the plastic, the three boards, the heat plate and the leads: V to V -56.8 dB**, V to H -67, H to H -63, H to V -70; **with the Tarot's legs, rails and battery too, V to V -55.5**
  ([PANEL_NUMBERS.md](../antenna/PANEL_NUMBERS.md)). That is half a decibel short of what is asked at 250 mW and 3.5 dB over what 100 mW asks, by a method good to a decibel or two.
  Until 2026-12-28 the sheet reached 20 mm out, and the pair had been solved with nothing round it: -56.9 dB then, but -51.6 with the pod and -50.6 with the aircraft put in. The wave that goes over the
  sheet's front edge is the largest part of the leak, and 15 mm more of sheet took 5 dB off it each time. **What it costs:** 0.2 dB of gain, and a side lobe of V along the track 3 dB higher, at -16 dB. It weighs 19 g with its two printed rings, and 17 mm more across the track. It can be left out for the first flight and put on without taking anything apart but one side plate.
- **The first thing to measure is this number**, with the network analyzer: TX V to RX 2, the pod hung in the open, with the fence and without. If it is worse than 46 dB with everything
  mounted: first a whole sheet of aluminium on each side, 90 mm high and 98 deep, 56 mm from the fence, the leads' shields clamped to it where they pass (4 dB more in the solver, and no gain lost). **Foil on the printed side plates is not that**: plates of the drawn size taken as metal gave 0.9 dB, and with the Tarot under them took 1.4 away. Then the receiving panel 50 to 90 mm lower on longer arms where the aircraft's legs allow it, or less power for V.
- **Nothing of metal stands within 13 mm of a panel's back** but the leads' own plugs: the feed lines are bare there. `mech/build.py` checks it at every lean.
- **Why tubes:** the best distance and the best lean are not known until the panels are measured. On tubes both are set with a screwdriver, and the first experiment (coupling against distance) needs
  no new part. The lean is locked by a screw through a slot, not by friction.
- **Glass-fibre tubes first, not carbon.** Carbon conducts, and a conductor along the track joins the two panels in just the direction in which the H antennas are polarized. Whether that
  costs isolation is a ten-minute measurement; glass is the safe one to begin with.
- **The aircraft flies sideways**, its nose toward the ground that is looked at. A multirotor does not mind, and its legs (left and right on the Tarot) are then
  90 degrees out of the beam and not in the middle of it. With the pod turned a quarter turn the nose flies first and one leg stands in front of the antennas.
- **What stands near the beams**, computed for a sketch of a 960 mm hexacopter (`mech/aircraft.py`; the half-power beam ends 18 degrees off its middle):

  | | nearest to the beam's middle | away |
  |---|---|---|
  | propellers | 34 degrees, straight above | 63 cm |
  | the two forward arms and their motors | 38 degrees | 44 cm |
  | legs' feet, to the left and right | 64 degrees | 22 cm |
  | the rails | 81 degrees | 12 cm |

  So nothing is in the main beam, and the propellers are well above it (computed with the pod on its plate under the battery, 2026-12-25; closer under the belly they were at 25 degrees). Their echo comes from under 1 m, at a kilohertz or so, where the head's high-pass
  filters take it out. **Computed on 2026-12-29** (`sim/propellers.py`; the blade's cross-section is a textbook's estimate): a blade square to the line of sight flashes 124 times a second at -44 to -46 dBm at 250 mW, 13 dB under the V panels' leak and 7 dB over the H
  panels'; everything of it beats below 6 kHz, and where the ground's echoes are it is 50 dB under the noise. It costs 0.2 dB of noise at most, while the flash lasts. To be looked for in the first recordings.

![the pod under a sketch of a hexacopter, the half-power beams in blue](images/pod_flying.png)

## The leads

| lead | from the head | to the panel | cable | tightest bend | delay | loss in the cable |
|---|---|---|---|---|---|---|
| TX H | J1, north edge | sending panel, H jack | 51 mm | 26 mm | 0.24 ns | 0.05 dB |
| TX V | J2, north edge | sending panel, V jack | 39 mm | 16 mm | 0.18 ns | 0.04 dB |
| RX 1 | J3, east edge | receiving panel, H jack | 55 mm | 18 mm | 0.26 ns | 0.05 dB |
| RX 2 | J4, east edge | receiving panel, V jack | 91 mm | 33 mm | 0.43 ns | 0.09 dB |

(Cable between the plugs; each plug adds about a tenth of a decibel and 10 mm of its own, an estimate.)

- **0.141 in hand-formable coax** (sold as RG-402 with a tinned braid), jacketed, with SMA plugs: some 1.0 dB a metre at 5.8 GHz (0.91 at 5 GHz by Multicomp's sheet,
  scaled by the root of the frequency), bent once to 12.5 mm or more. RG-316 would lose 2.6 dB a metre (from Fairview's 54.5 dB per 100 ft at 3 GHz, scaled the same way), is rated to 3 GHz by Pasternack, and moves. **A lead that
  keeps its shape also keeps its phase**, and a phase that shakes with the motors is what a radar image cannot stand.
- **All four stay under half a nanosecond**; the way from the transmitter to the receiver is then about 3.2 ns, where the head's numbers allow 5: 0.6 ns in both leads, some 0.2 in four plugs, and 2.4 from the sending panel's V jack to the receiving panel's, solved (each panel's own network of lines is half of a nanosecond long for H and a whole one for V; [the review](reviews/2026-12-28-antenna.md), 1.2 and 2.5).
- The two transmit leads begin with right-angle plugs, because the jacks point at the ground between the panels; the receive leads need none.
- **They pass through nothing and rub on nothing** in the model at any lean from 8 to 20 degrees. Changing the lean by more than 5 degrees moves a panel's jack by up to 6 mm: loosen the plugs first.
- Torque: 0.56 N m (5 in lb) for brass SMA nuts, with a wrench, a second one holding the jack's body (the nut alone bends the board at the solder), and a dab of removable thread lock for flight.

| other leads | from | to |
|---|---|---|
| battery | an XT60 split off the aircraft's 4S to 6S pack, **with a fuse of its own at the pack** (the digitizer's breaks 50 A, a pack gives more) | the digitizer's XT60 at the west edge, and the Raspberry Pi's converter |
| 5 V | converter | the Raspberry Pi's USB-C, south side, 10 cm |
| Ethernet | the digitizer, west edge | the Raspberry Pi, west edge: a loop that stands 37 mm out with short boots |
| GNSS | the digitizer's 6-pin plug | the ZED-F9P module under the mount |
| GNSS antenna | the module's SMA, through the east side plate's window | an antenna on top of the aircraft, with a clear sky |
| autopilot | the digitizer's other 6-pin plug, listening only | a serial port of the autopilot |

## Navigation: what has to be stiff

The motion sensor on the digitizer, the head and both panels are screwed to each other and move as one body. Any damper goes **between the pod and the aircraft**, never inside the pod. The GNSS antenna is
not on that body, and wants distance from the boards: their 25 MHz crystals have a harmonic on GPS L1 (step 11 of [BRINGUP_DIGITIZER.md](BRINGUP_DIGITIZER.md) measures what it does). Of its place: the vector from it to the panels has to be measured (to a centimetre, which autofocus then takes over), and it changes by what the dampers give.

## Meeting the aircraft

The top plate has holes at 30.5 by 30.5 mm (M3) for a small frame and four slots each side for rail clamps or damper balls.
The pod is 320 mm along the track, 125 across and 99 high.

### The Tarot X6: four arms from the rails' ends, a plate below the battery

| the pod under the Tarot's battery, from the side that is looked at | from behind |
|---|---|
| ![the pod hung from the rails, from the front](images/pod_x6_front.png) | ![the same from behind](images/pod_x6_back.png) |

*Rails, battery, hangers and legs are blocks at measured or estimated places, the legs cut short for the picture. Everything else is as it would be made.*

Two carbon tubes run from nose to tail under the X6's belly. The battery plate hangs between them, on their middle, by four small rubber-ringed clamps of its own. (Jason has two of these aircraft; this is the one without a
payload on it, and the one that will carry the radar: 2026-12-25.)

| | mm | how it is known |
|---|---|---|
| between the rails' centres | **165** | Jason's ruler, 2026-12-25; read off the photograph by the ruler's own lines: 165.8. Shops' listings (as a search engine reads them; the pages refuse scripts) give 165 for Tarot's X4, X6 and X8, and 155 for the T series |
| the tube | **12.0** outside | the same photograph: 12.0 and 11.7. Listings of parts for these rails say 12 |
| the rubber ring's seat | **a hole of 19.2 in a web of 4.2** | measured in the model of the arms that hang a payload from Jason's other X6 |
| the battery plate | 198 by 154 | listings of TL8X017; others say 197 by 163. **Not measured**, nor that this is the plate |
| from a rail down to the lowest thing under the battery | 40 | a guess from photographs. **To measure: the arms' length hangs on it** |
| between the legs, at the rails' height; a leg's thickness | 230 centre to centre; 24 | estimates from two photographs (230 to 255). **To measure** |
| a rail's length; rail to ground | 300; 320 | a guess; a shop's listing. **To measure** |

**Four arms, one near each end of each rail beyond the battery plate, down to a flat plate under the battery, and the pod's mount screwed under that plate** (`mech/x6.py`).

- **Not from the battery plate.** It hangs on small rubber rings chosen for a battery, its strap goes round underneath, and the pod would have to come off, or shift, at each change of the battery. A shift is an error in where the antennas are.
- **Rubber belongs between arm and rail**: Tarot's 12 mm silicone rings in the arms' eyes. That is the damper this page asks for, between the pod and the aircraft and nowhere inside the pod. The price is that the pod swings by a little against the GNSS antenna.
- **The rings hold along the rail by friction alone**: a cable tie or a clamp on the rail against each eye, outside it, keeps the pod from walking off, and a short lanyard to the belly catches it if an arm breaks. Neither is drawn.
- **The arms are our own, 60 mm from the rail to the plate.** The other X6's arms were looked at first. They are somebody else's drawing, kept in a repository under the GPL, which this one's licence cannot take in, so only the ring's seat is the same: a fact of the ring's.
  They would be the wrong ones too: 110 mm long, which takes 50 mm more of the room above the ground, and bowed 33 mm outward, which puts their feet where this aircraft's legs are. Ours are straight, with the flat side inward.
- **One arm four times**, 23 g, printed lying on its flat side so that the layers run from the eye to the foot and the weight does not pull them apart. Tarot's TL8X026, an aluminium hanger 88 mm long, may do instead, turned over; that needs a longer drop.
- **The plate is 6 mm plywood**, cut by laser or router from `mech/print/x6_plate.step`. Thinner shakes at the propellers' rate ([below](#stiffness-by-hand)). Not carbon, this near to the antennas. It keeps the pod free of the aircraft: another frame needs another plate and not another pod.
- **It takes up what the estimates are wrong by.** The arms' feet sit in slots (180 to 220 mm apart along the rails) and the eyes slide on the rails. What it cannot take up is the drop.

**The legs and the antennas decide where along the rails.** The legs stand left and right, closer together than the pod is wide (320). The pod's middle goes between them, and its two wings, the panels and their tubes, in front of them.
At 30 mm forward of the rails' middle that was free of clashes, and wrong: the steel screws of the front feet stood 11 to 15 mm in front of the antennas' faces, just above their upper edge, and an upright screw there picks up V and sends it out again. A clash check
does not see that, so it now asks for metal before a panel as well. **At 45 mm forward they are behind the faces at every lean.** The leads are then well clear of the legs; what comes nearest is the plate's edge, 37 mm. The price is balance: pod and
hangings pull the aircraft's middle forward by some 4 mm, which a battery of 2 kg takes back by going 15 mm toward the tail (estimates).

The pod's lowest point is then 163 mm below the rails, some 157 above the ground if the listing's 320 is right.

**Before printing**, measure the six lengths in [TO_FETCH.md](TO_FETCH.md), put them into `mech/settings.json` under `x6`, and run `mech/build.py`. The check passes with four of the estimates wrong at once to the bad side (legs 25 mm closer and 4 thicker,
the battery 14 mm lower, the rails' hangers 1 mm nearer to each arm), so the shape should stand and only numbers move. What is under the 650-class frame is not known either.

## Weight

| | g | from |
|---|---|---|
| printed parts: carrier 8, four arms 34, two side plates 38, two collars 6, two fence rings 5, mount 21 | 110 | volume, solid PETG |
| two panels | 35 | volume |
| two glass-fibre tubes, 320 mm | 34 | volume |
| heat plate and pad 33, fence 14 | 47 | volume |
| spacers, screws, nuts (aluminium spacers) | 18 | volume |
| coaxial cable, eight plugs, four jacks | 44 | volume, and an estimate of 3 g each |
| the head with frames and covers; the digitizer; the Raspberry Pi 5 | 141 | estimates: 50, 45, 46 |
| GNSS module 7, its antenna and lead 40, converter 12, Ethernet lead 10, battery's plug and lead 15 | 84 | the module: SparkFun's listing; the rest estimates |
| **together** | **513** | |
| for the Tarot: four arms 90, the plate 127, screws and rings 20 | 237 | volume; the last an estimate |

**That is over the 350 g that [PLAN.md](../PLAN.md) set for a 7-inch aircraft.** On the Tarot it does not matter. What would bring it down: printed parts with ribs, thinner tubes, and the Raspberry Pi as a compute module.

## Stiffness, by hand

- The tubes carrying the panels: some 450 Hz (two glass tubes 10 by 8 mm, 35 GPa, 50 g a panel at 54 mm from the plate). Not the weak place.
- **The side plates are**: 5 mm of PETG, swaying along the track with both panels on them, come to about 140 Hz, inside a multirotor's 50 to 200 Hz. In carbon-filled nylon or PETG some 200 Hz; as 3 mm aluminium
  about 390 (and the panels' isolation 1.4 dB worse, by the solver: [antenna report, 5.2](reviews/2026-12-28-antenna.md)). Print the first pair to try the fit, and tap it with the panels on before it flies.
- **The plate under the Tarot's battery** (`sim/x6_plate.py`, finite elements, checked on a square plate with a known answer). An 18 inch propeller turns some 44 to 62 times a second here and its two
  blades pass at twice that (an estimate from the thrust). The lowest mode with the pod on it, feet free to tilt ... held flat:

  | plate | g | Hz | |
  |---|---|---|---|
  | 3 mm birch plywood | 65 | 36 ... 44 | just under the propellers' rate |
  | 3 mm glass-fibre laminate | 177 | 54 ... 65 | on it |
  | **6 mm birch plywood** | **130** | **102 ... 123** | well over it, but where the blades pass |
  | 9 mm birch plywood | 195 | 185 ... 224 | over both |

  Thickness buys more than material does: stiffness goes with its cube. **What this does not know is the rubber rings**, whose stiffness nobody gives. They are softer than the plate and may bring the whole
  down to the propellers' rate again. To be measured: hang the pod, tap it, and read the digitizer's motion sensor. If it rings between 40 and 125 Hz, 9 mm plywood or other rings come before the first flight.

## What the check sees, and what it does not

It takes every part of the head and of the digitizer as a box from the board file with a height from a table, the connectors from their makers' drawings, the
Raspberry Pi from its maker's drawing ("all dimensions are approximate"), and looks for two bodies nearer than 0.4 mm that are not meant to touch. It does not know tolerances, how a print shrinks, fingers and wrenches, or
the heights that are only an estimate (the plugs' lengths, the converter, the GNSS module's holes: marked in `mech/parts.py`; all of the Tarot but its rails: `mech/x6.py`). It also asks what metal stands behind
a panel's feed lines, and what metal stands before its face.

It has found, so far: the sketch's Ethernet jack and XT60 facing into the board; panels too close for the side plates at 200 mm; two transmit leads through each other; the converter inside the Raspberry Pi's card; the screws of the Tarot's front arms 11 to 15 mm in
front of the antennas' faces.

**What it did not find, and why (2026-12-28).** Until that day each arm lay flat on its panel's feed board. The V network's side line ran under the left arm's rail for 77 mm, and the
same rail stood 0.7 mm inside the V jack's base. The check passed both: plastic was no fault behind a panel (only metal was asked about), and arm against panel was on the list of pairs
that are meant to touch, which covered the panel's jacks too. The antenna's review found it by reading the solids ([reviews/2026-12-28-antenna.md](reviews/2026-12-28-antenna.md), 1.1). A
feed line is open microstrip: half its field is in the air behind the board, and plastic lying on it made the wave 9 % slower there and V's upper row of patches 9 to 14 degrees late
(solved; the plastic's permittivity, 2.8, is an estimate). The radar would have worked, with V's beam 2 degrees off and a panel on the bench that was not the panel in the air.
Now the arm is 2 mm off the board (under 1 % at 1.5 mm), **the check asks that nothing but air stands within 1.5 mm behind a feed line** (`on_lines` in `mech/pod.py`), the list of
meant pairs names the feed board and no longer the whole panel, and `mech/prove.py` plants both faults. The rule that would have caught it: **a pair is meant to touch by its bodies, not by its assembly.**

## Open

1. **The digitizer is still being laid out.** The check runs on its board file as it is each time; when a connector or its edge moves, run it again. The board is 8 mm deeper to the south than the head
   (100 by 66 mm), and fits.
2. The arms and the plate for the Tarot are drawn (above) on estimates: six lengths are to be measured before they are printed. The frame of a 7-inch aircraft if one is chosen.
3. The plugs, the converter: choose, measure, put into `mech/parts.py`. The Raspberry Pi needs no drive, whose board would have added some 22 mm under it: its memory card keeps up ([measured](../firmware/README.md#a-raspberry-pi-needs-no-drive)). It needs no fan to record; its heat sink stays on ([measured](../firmware/README.md#a-raspberry-pi-needs-no-drive)). The heat sink is not drawn yet: its height and its weight are to be measured, and it must stay lower than the USB jacks' 15.8 mm or become the lowest thing under the stack.
4. A cover against rain and dust. None is drawn; it must not close the gap's north side, nor lie in front of the panels.
5. Print one set, screw the bare boards in, bend the first lead over it.
