# DroneSAR

**A synthetic aperture radar small enough for a drone, designed in the open as something to teach from.** It sweeps 265 MHz around
5.8 GHz, sends in two polarizations, listens with two I/Q receivers, and turns a straight flight into a radar image of the ground
beside it, by day or by night, through haze or smoke.

[![The drone flies 40 m past a farm, and the radar image made from its echoes sharpens](docs/images/sar/hero.gif)](#how-a-flight-becomes-an-image)

*Simulated with this radar's numbers: a farm 300 m away, seen from a drone that flies 40 m. **[How that works, from the antenna to the image](#how-a-flight-becomes-an-image)**, is the tutorial further down
this page.*

[![The RF head, DroneSAR-C, rendered from its KiCad files](docs/images/head_3d.png)](docs/images/head_3d.png)

> **Status, 2026-12-25: nothing is ordered, built or measured yet.** Both boards, the RF head above and the digitizer under it, have a schematic, a
> routed six-layer board and order files. They pass their checks, and the reviews they have had (eight and two, all by AI models) are answered.
> The antenna panel is drawn as two boards and solved in 3D. The digitizer's FPGA has no design yet. The pictures are renders (chips without a maker's 3D model are plain blocks of the right size), and every figure below is
> computed or from a data sheet.

| the front, shield frames left off | the back |
|---|---|
| [![Front of the RF head, every part](docs/images/head_front.png)](docs/images/head_front.png) | [![Back of the RF head: the connector to the digitizer](docs/images/head_back.png)](docs/images/head_back.png) |

## Why

A radar's sharpness along its path comes from the size of its antenna. A synthetic aperture radar carries a small antenna along a
line, records every echo, and lets a computer do afterwards what an antenna tens of metres long would have done. Satellites do it from
orbit; the same arithmetic works from a drone, at a scale where one person can build every part and see why each is there.

- **Images worth showing**: about 0.6 m of resolution out to about a kilometre, first in one polarization, then in all four as colour.
- **Something to learn from**: every choice is written down with what it costs, every number names the script or data sheet it came from,
  and each piece (synthesizer, receiver, sampling, navigation, image formation) can be opened, measured and redone.
- **Open from end to end**: a survey of what others have published ([docs/reference/PRIOR_ART.md](docs/reference/PRIOR_ART.md)) found no
  drone SAR with complete open hardware.

## How a flight becomes an image

*A tutorial, from the antenna to the picture. It asks for fields and waves at the level of Purcell, and for what an FFT and I/Q samples are. Nothing in it has been
flown or measured: the antenna's field is solved from its own copper, and the farm exists only in [`tutorial/radar.py`](tutorial/radar.py), which works out the I/Q samples this
radar would record over it and makes the images from those samples alone. The sweep, the antennas, the power and the geometry are this design's. The drone is drawn 24 times
too large. Blue is what goes out and orange is what comes back; only in pictures of a field do red and blue stand for its two directions.*

**The whole idea.** A radar tells distance well and direction badly: this one's antenna is 9 cm wide, and its beam covers 190 m of ground at a distance of 300 m. But an
echo has a phase as well as a size, and the phase follows the distance to a millimetre. So fly past, record thousands of echoes with their phases, and afterwards ask of every
spot on the ground: *if something stood here, how would the phase of its echo have turned while I flew by?* Turn all the echoes back by just that much and add them. If something is
there, they line up. If not, they cancel. The rest of this section is that paragraph, one step at a time.

### 1. The wave leaves the antenna

![The electric field in a slice through two antenna patches over one period](docs/images/sar/patch.gif)

One panel has four copper patches, 17.8 by 18.4 mm, 3 mm in front of a ground plane. A slot in the ground plane behind each patch drives it. Charge sloshes from one edge of
the patch to the other and back 5.8 billion times a second, and the patch is as long as makes it ring: half a wave, less what the slot and the field bulging past its ends add to the 17.8 mm of copper. Under the patch the field points up at one end and down at the other. At
the two edges it bulges out, and there **the parts along the patch point the same way**. Those two edges are what radiates: two sources in step, as in a two-slit experiment. The arrows' lengths and the colours are squeezed, or
the field further out would not show: at the edges it is hundreds of volts per metre with 100 mW going in.

![The solved wave leaving the panel, a quarter cut away, for both polarizations](docs/images/sar/leaving.gif)

Four patches make eight such edges in step. Straight ahead their waves add; to the side they arrive out of step and cancel, and what is left is a beam about 35° wide. Within a few
wavelengths it is the plane wave of the textbook: E across the way it goes, B across both, E/B = c, shrinking as 1/r (taken out in the picture, or the far waves would be
too pale to see). A second set of slots, at right angles to the first, drives the same patches the other way. **One jack sends a field that lies level, along the flight: H for horizontal (not for the
magnetic field). The other sends one that stands up: V for vertical.** That comes back in step 7.

By the farm, 300 m away, 100 mW have become 2.2 µW through each square metre, a field of 40 mV/m at its peak.

### 2. It meets the ground

![A wave packet meets smooth ground, rough ground, and a wall, solved from Maxwell's equations](docs/images/sar/bounce.gif)

The drone flies 110 m up, so 300 m away the wave comes in only 21.5° above the horizon. What happens then decides what the image will show. These are Maxwell's equations solved in a slice 3 m wide, for a short packet
of the radar's own wavelength, 51.8 mm:

- **Smooth ground** (smooth beside 5 cm: a lane, still water) is a mirror. The wave goes on and nothing comes back. Lanes and ponds are black in radar images.
- **Rough ground** sends a little every way. What answers the drone is the part of the roughness that repeats every 2.8 cm along the ground: then the echoes from one ripple and the next
  differ by a whole wavelength there and back, and add. For gentle roughness it is a diffraction grating, picked out of the grass; for coarser ground, roughly so.
- **A wall on the ground** is two mirrors at right angles, and those send a wave back the way it came from any height, as long as the drone is square to the wall. Buildings are bright.
- **The same wall in V** is nearly dark. For soil, Brewster's angle is 19.5° above the horizon, close to where this radar looks: by Fresnel's equations flat ground
  reflects 58 % of the power in H and 0.2 % in V. The solver knows nothing of either man and finds the same, to a few percent.

Three mirrors at right angles do it from any side they are open to, and such a corner reflector, 30 cm on an edge, is the calibrated target of the trade. It catches only 0.1 µW, but sends it back in a narrow beam, and at the drone that looks like
27 µW scattered evenly to all sides. The area that would catch 27 µW, 12.6 m², is called its **cross-section**. A mirror ball with the same one is 4 m across.

### 3. The echo comes home

![One sweep travels over the farm, and the echoes come back to the drone](docs/images/sar/echo.gif)

The shell spreads at the speed of light. Everything it touches becomes a source of its own, and the echoes reach the drone in the order of their distances: from 300 m
after 2.00 µs, there and back. The trace underneath is what one sweep over the simulated farm gives. The panel catches with an area of 52 cm², so the corner reflector's
echo is 0.13 pW, −99 dBm. The receiver's own noise in one sweep is −139 dBm. Even the grass is well above it, at about −114 dBm in each step of distance.

The radar does not really send so thin a shell; that would need all of its energy in 4 ns. It sends for a whole millisecond, a wave 300 km long, and has the next step squeeze it. The picture shows what that amounts to.

### 4. Each distance becomes a tone

![From sweep to tone to distance](docs/images/sar/sweep.png)

While it sends, the frequency climbs steadily from 5655 to 5920 MHz. An echo is a late copy, so it is always a little lower than what is being sent at that moment (2). Multiply the two in a mixer and
keep the difference: a steady tone (3). **The later the echo, the higher the tone**, 530 kHz for 300 m. A radio engineer would call it a direct-conversion receiver whose local oscillator is the
transmitter. The two outputs, I and Q, are the real and imaginary parts of the tone.

The whole farm answers at once, a sum of tones that looks like noise (4). One FFT sorts it by distance (5). Two tones can be told apart if they differ by one cycle in the sweep, and that
fixes the sharpness in distance, whatever the distance:

```math
\Delta R = \frac{c}{2B} = \frac{3\times10^{8}\ \mathrm{m/s}}{2 \times 265\ \mathrm{MHz}} = 0.57\ \mathrm{m}
```

(The images below fade each sweep, and the track, in and out at the ends, to keep a bright thing from throwing ripples over its neighbours. That costs a factor of 1.44: 0.81 m here.)

Notice what is missing. The two reflectors in (5) could stand anywhere in the beam at those distances. One echo has no direction in it.

### 5. The phase knows more than the size

Each bin of that FFT is a complex number. Its size says how much came back. Its angle says how far the wave went, counted in wavelengths, with the whole turns lost:

```math
\varphi = 2\pi\,\frac{2R}{\lambda} = \frac{4\pi R}{\lambda}
```

One turn is 25.9 mm of distance, half a wavelength, because the wave goes there and back. Now fly past a reflector and watch both:

![The echo of one reflector as the drone passes: its size stays, its phase turns](docs/images/sar/phase.gif)

Over 16 m of flight the reflector's distance changes by 0.11 m. That is a fifth of the 0.57 m just found, so **the size of the echo hardly notices. The phase turns 4.1 turns**, down and up again.
With $R \approx R_0 + x^2/2R_0$ the phase is a parabola in $x$, the drone's place along the track. A phase that goes as the square is a frequency that climbs steadily: this is a chirp again,
drawn this time by flying and not by an oscillator. (It is the Doppler effect. While the drone comes nearer the echo is higher than what was sent, and once it has passed, lower;
the mixer takes the echo from what is being sent, so on record it runs the other way, from below zero to above.) I and Q
are both needed here; one alone could not tell turning forward from turning back.

![What the recorder holds: sizes over the whole farm, and the phase of one reflector](docs/images/sar/matrix.png)

This is what the recorder has after the flight, 3636 sweeps side by side. On the left the sizes: stripes, each thing at its distance, no picture. On the right one reflector
with its phase as colour: broad bands where the drone is straight across from it, at $x = 7$ m, crowding together to both sides. **Where the bands are widest is where along the track the thing stands.** A reflector 1 m further
along would have the same bands 1 m further along. The direction was in the phase all the time.

### 6. Adding up with the phase

So, for a spot on the ground $\mathbf p$: take from every sweep $n$ the bin at the spot's distance $R_n(\mathbf p)$, turn it back by the phase that distance would have given it, and add.

```math
I(\mathbf p) = \sum_n S_n\big(R_n(\mathbf p)\big)\; e^{-j\,4\pi R_n(\mathbf p)/\lambda}
```

That is all of it. It is called backprojection, and it is the twenty lines of `_focus` in [`tutorial/radar.py`](tutorial/radar.py) (which also fades the ends of the track, and takes off a small extra term that a sweep adds to the phase). A matched filter, if you come from radio; a lens, if
you come from optics: a lens delays each ray so that all arrive in step at one point, and here the delays are made afterwards, for one point after another.

![The echoes of 40 m of track laid head to tail, with the phase undone for four different guesses](docs/images/sar/walk.gif)

Each echo is an arrow. Laid head to tail as they come, they wind up in a spiral (Cornu's, the one from the diffraction of light at an edge) and the sum is small. Turned back for the place where the reflector
really is, all point one way and the sum is as long as it can be. For a spot only 0.25 m beside it, the sum has curled up again.

The same thing seen on the ground. One echo, turned back by distance, paints rings round the drone, 2.8 cm apart: "something here, or here, or here". From another place the rings have another slant. **They agree at one spot
only:**

![Each sweep paints rings on the ground; their sum gathers at the reflector](docs/images/sar/rings.gif)

Red and blue are the crests and troughs of the sum, and the picture is 3 m wide but only 20 cm high, so the slants are exaggerated. Along the track the sum gathers to a spot. Across the track it goes on as stripes,
and only its size fades, over the 0.57 m of step 4: that direction is the sweep's work, not the flight's.

It is the interference of waves from 3636 places, done by a computer after landing. The longer the track, the more the slants differ, the sharper the spot:

```math
\Delta x = \frac{\lambda R}{2L} = \frac{51.8\ \mathrm{mm} \times 300\ \mathrm{m}}{2 \times 40\ \mathrm{m}} = 0.19\ \mathrm{m}
```

A real antenna would have to be 80 m long to do as well: twice the track, because here both the way out and the way back change from place to place. The 40 m take 8 seconds to fly. (With the ends of the track faded, the images have 0.28 m.) The sum also lifts a single reflector 36 dB further over the receiver's
noise. Grass was above the noise already, but as one number for the whole width of the beam; adding with the phase is what parts it into pieces.

To be convinced that it is the phase, throw it away, or spoil it:

![The same samples added without phase, with phase, and with the track wrong by 1 cm](docs/images/sar/compare.png)

These are views from above; the drone flies along the bottom, 244 m below the edge of the picture. The black square is the barn's shadow and the six dark ovals are the shadows of trees. The grain in the grass is
phase at work as well: each cell holds many small scatterers at random distances, whose arrows sometimes add and sometimes cancel. It is called speckle.

The same samples three times. Left: the sizes are added and the phases ignored, and what remains is arcs. Middle: with the phase. Right: with the phase, but the drone believed 1 cm (rms) from where it
was, and every point smears along the track. This decides much of the design:

- **The drone's distance to the scene must be known to about 3.2 mm**, an eighth of a turn, in how it changes during the pass (an error that stays the same only shifts the image). Satellite positioning at its best gives a centimetre;
  the rest is found from the echoes themselves ([autofocus, below](#a-look-inside)). Its time pulse is counted by the radar's own clock, so that every sweep has its place.
- **Echoes must be taken often enough.** This is Nyquist's rule along the track: from one sweep to the next the phase may turn by less than half a turn. An echo every 43 mm is enough for what comes from within this beam, and one every 13 mm, a quarter of a
  wavelength, for any direction at all. At 5 m/s and 909 sweeps a second, sending H and V by turns, it is every 11 mm.
- **One oscillator drives everything.** A phase is worth nothing against a clock that wandered in between.

### 7. Two polarizations

So far a wave had a size and a phase. It also has a direction in which its field swings, and things on the ground change it. This radar sends H on one sweep and V on the next, and always listens to both:

![H and V are sent by turns; both receivers always listen](docs/images/sar/pol_turns.png)

That gives four echoes for every spot. The first letter is who listens, the second what was sent. Written as a matrix, S = [HH  HV; VH  VV], they take the field that arrives to the field that goes back. In the picture H
is square to the page and drawn aslant, and the things are shown as the drone sees them:

![What four kinds of things do to H and to V](docs/images/sar/pol_kinds.gif)

- **Three plates** (or any one mirror facing you) send H and V back alike.
- **Two plates** with a level edge turn one of them over. Each mirror reverses the field along it, so two of them leave H as it was; V lies partly across the plates and ends upside down. HH and VV have the same size and **opposite
  phase**: no picture of sizes could tell this from three plates.
- **The same two plates turned by 45°** exchange H and V.
- **A twig** is a small wire. Only the field along it moves charge, and it radiates only that same direction again, so a slanted twig turns some of H into V. A tree is thousands of twigs.

HV and VH are always the same, since a path works equally well in both directions, so three images are left. Compare phases once more, this time between those images. HH + VV is what comes back alike (blue), HH − VV what comes back reversed (red), and the crossed echo is what was
turned (green):

![The farm in HH, VV and HV, and the three combined into colours](docs/images/sar/pol_images.png)

Blue is the corner of three plates, red the two plates, green the same two turned by 45°. The fence is magenta, red and blue at once, because it answers in H and not in V; so, nearly, is the foot of the barn's wall. The trees hold all three and come out pale. They are now different *kinds* of
thing, not only brighter or darker. Measured in these images, power over the grass's HH:

| | HH | VV | HV | HH against VV |
|---|---|---|---|---|
| three plates (30 cm) | 33 dB | 33 dB | −9 dB, the grass around it | in step |
| two plates (20 cm) | 33 dB | 33 dB | −5 dB | half a turn apart |
| the same, turned by 45° | −1 dB | −1 dB | 33 dB | |
| the barn's wall, with the ground | 23 dB | 8 dB | 5 dB | VV is lost to Brewster's angle, as in step 2 |
| the fence, wires along the track | 11 dB | 2 dB | −8 dB | wires answer only along themselves |
| trees | 6 dB | 6 dB | 1 dB | only half steady: many small things at random |
| grass | 0 dB | 2 dB | −8 dB | in step |

One detail that phase makes important: V is sent when the drone is 5.5 mm further along than for H. Each image is focused with the places of its own sweeps, and only then may the two be compared.

### 8. Height, the third dimension

One straight pass gives a flat picture, and it is good to see why. Everything on a circle round the track has the same distance at every moment, so also the same phase at every moment. A
high thing near by and a low thing further off are one and the same:

![A slice through the barn: the eave comes before the wall in the image, and the ridge after it](docs/images/sar/layover.png)

The barn's eave is nearer to the drone than the foot of its own wall and lands in front of it. Behind the ridge nothing is lit. That is why buildings lean towards the radar in these images.

What breaks the tie is to look from another height. **Fly the same line again 2.4 m higher and compare the phases of the two images**, spot by spot. Flat ground is taken out by the focusing; what is left is height, one turn for each 3.2 m:

![The phase between two passes shows the mound as rings; the height worked out from it](docs/images/sar/fringes.png)

The mound, which cannot be told from flat grass in the images of step 7 except by its shading, stands out as rings, like the contours on a map. It is 4 m high, more than one turn, so this pair alone leaves a doubt; a pair 1.2 m apart, 6.5 m for a turn, settles it (right). This is how satellites watch the ground swell over
a volcano. It asks a lot: in the pair on the right, one millimetre between the tracks that nobody knew of is 0.25 m of height.

With many passes, step 6 can be done once more, upward. Sixteen of them, 0.6 m apart, are a synthetic antenna 9 m *high*. For every point in space, turn the sixteen images back by that point's distances and
add:

![Points in space found from sixteen passes, against the true outline of the barn and the trees](docs/images/sar/voxels.gif)

In this simulation the barn's ridge comes out at 7.98 m (it is 8) and its eave at 5.01 m (it is 5); things are kept apart in height if they differ by 0.86 m, and heights repeat every 13 m. The simulation knows its tracks exactly.
A real drone does not, so this is where the project may go and not what its first flights are for; those are one pass at a time ([PLAN.md](PLAN.md)).

### 9. Where each step happens

| step | in this design |
|---|---|
| the sweep | a synthesizer (LMX2491) steers an oscillator through 265 MHz in 1 ms ([`sim/pll_sweep.py`](sim/pll_sweep.py)) |
| H or V | a switch (PE42442) after the power amplifier, one sweep each |
| out and back | two equal panels, one to send and one to receive, so that the radar can listen while it sends |
| echo into tone | two I/Q mixers (ADL5380), one for each polarization, both fed with the sweep that is being sent |
| tone into numbers | four converter channels at 50 MS/s on the digitizer; an FPGA thins them out and a Raspberry Pi writes them down, 24 MB/s |
| where the drone was | a GNSS receiver, its time pulse counted by the clock that also makes the sweep |
| the FFTs, the sums, the colours | on a laptop after landing: [torchbp](https://github.com/Ttl/torchbp), or the twenty lines above |

**What the simulation leaves out**: losses in cables and filters (about 4 dB), leakage from one panel into the other, the oscillator's noise, wind in the trees, the 5 mm flown during a sweep, echoes of more than two bounces, the beam's fall-off across
this small scene, and that a smooth wall answers only while the drone is square to it (here it is bright from the whole track). How strongly each thing on the farm reflects was chosen, within what is usual at 5 cm.

**Do it yourself.** `python3 tutorial/make.py` makes the samples, the images and all of these pictures, in five to fifteen minutes (numpy, scipy, matplotlib, numba, Pillow, ffmpeg, Blender). [`tutorial/radar.py`](tutorial/radar.py) alone needs only
numpy and numba and leaves the raw I/Q samples in a file: take the phase away, bend the track, thin out the sweeps, and see what happens to the farm.
[`tutorial/check_numbers.py`](tutorial/check_numbers.py) works out every number above and complains if this page says otherwise.

## How the hardware works

![Block diagram: the RF head, the digitizer and the recorder](docs/images/system.svg)

Two boards, stacked on one connector with no cable between them. **The head** holds everything that belongs to the band, so another band is
another head. **The digitizer** holds everything that does not. One clock, the head's, makes the sweep, samples the echoes and counts the
satellites' second. Nothing the aircraft needs in order to fly passes through either.

| the head on the digitizer on a Raspberry Pi 5 | the same drawn apart, seen from underneath |
|---|---|
| [![The three boards on each other](docs/images/stack_above.png)](docs/images/stack_above.png) | [![The three boards drawn apart](docs/images/stack_apart.png)](docs/images/stack_apart.png) |

*Both are drawn from their finished board files. The digitizer hangs with its parts downward, so that its own ground stands between its switching converters
and the head. The aluminium plate between the two takes the head's heat out past the edge.*

### In the air

[![The pod: the boards between two antenna panels](docs/images/pod_front.png)](docs/images/pod_front.png)

Two equal antenna panels, one to send and one to receive, look sideways and 12 degrees down from two tubes, with the electronics between them, so
that the four coaxial leads are 4 to 9 cm long. The aluminium sheet between the panels keeps what one sends out of the other. Each panel is two boards with 3 mm of air between: four patches in front, and behind them a ground plane with a slot
for each patch and polarization, fed from the back.

| one panel drawn apart: four patches, the slots behind them | from behind: one network of lines for each polarization |
|---|---|
| [![An antenna panel from the front](docs/images/panel_front.png)](docs/images/panel_front.png) | [![An antenna panel from the back](docs/images/panel_back.png)](docs/images/panel_back.png) |

| the pod from behind | under a hexacopter that flies sideways, the half-power beams in blue (a sketch) |
|---|---|
| [![The pod from behind](docs/images/pod_back.png)](docs/images/pod_back.png) | [![The pod under a hexacopter](docs/images/pod_flying.png)](docs/images/pod_flying.png) |

[![The pod under the battery of a Tarot X6, hung from its two rails by four arms and a plate](docs/images/pod_x6_front.png)](docs/images/pod_x6_front.png)

On the first aircraft, a Tarot X6, four printed arms on the ends of its two rails carry a plate under the battery, and the pod is screwed under that plate. The legs, the battery and its hangers are blocks here at estimated places.

The solids in these pictures are the ones that a script tests for clashes. [docs/MECHANICS.md](docs/MECHANICS.md) has the choices, the leads, the
heat and the weight.

## The numbers

| | designed for | computed | measured | from |
|---|---|---|---|---|
| Sweep | inside the 5650 to 5925 MHz amateur band | 5655 to 5920 MHz in 1 ms, 909 a second | TBD | [`system_budget.py`](sim/system_budget.py) |
| Resolution in range | 0.6 m | 0.57 m | TBD | the same |
| Resolution along the track, at 300 m | | 0.69 m from 16 m of track | TBD | [`image.py`](sim/image.py) |
| Weakest ground seen at 1 km, 250 mW | under the ground's own echo, about -25 dB (estimate) | -30 dB with 10 dBi antennas, -38 with 14 | TBD | [`system_budget.py`](sim/system_budget.py) |
| Power at the antenna jack | 100 to 250 mW at first | 0.4 mW to 0.6 W, in steps of 0.25 dB | TBD | [`level_plan.py`](sim/level_plan.py) |
| Receiver noise figure | | 2.9 dB; 3.8 beside strong leakage | TBD | the same |
| Receiver gain, jack to connector | | 54.8 dB | TBD | [docs/SYSTEM.md](docs/SYSTEM.md) |
| Error of the sweep | | 0.03 kHz rms; false echoes 77 dB down at 300 m | TBD | [`pll_sweep.py`](sim/pll_sweep.py) |
| Phase noise, 100 kHz from the carrier | | -103 dBc/Hz | TBD | the same |
| Fastest flight, two polarizations | 5 m/s | 9.3 m/s | TBD | [`system_budget.py`](sim/system_budget.py) |
| Data to the recorder | | 24 MB/s | TBD | the same |
| Power from the battery, 4S to 6S | | 14 W, 20 at most, without the recorder | TBD | [`digitizer_power.py`](sim/digitizer_power.py) |
| Size of the head | | 100 by 58 mm, six layers, 333 parts | | [docs/LAYOUT.md](docs/LAYOUT.md), [`circuit.py`](head/gen/circuit.py) |
| Leakage from the sending antennas into the receiving ones | 56 dB down at 250 mW | 57 dB from V to V with the fence between them, 70 or more the other ways | TBD | [`antenna/PANEL_NUMBERS.md`](antenna/PANEL_NUMBERS.md) |
| Size of the digitizer | | 100 by 66 mm, six layers, 436 parts | | [docs/DIGITIZER.md](docs/DIGITIZER.md) |
| Mass in the air, all of it | 350 g for a 7-inch aircraft; no limit that matters on a large one | 514 g, half of it from estimates | TBD | [docs/MECHANICS.md](docs/MECHANICS.md) |
| Cost of a first system | a few thousand dollars | $2,700 to $3,200 (estimate), of which five of each board, two of them assembled: heads $1,050, digitizers $965 | | [PLAN.md](PLAN.md), section 12 |

## A look inside

![A simulated scene focused with the track known, with the track wrong by 1 cm, and mended by autofocus](docs/images/torchbp_sim.png)

**What it should see.** Simulated samples of three corner reflectors and the letters SAR, 300 m away, focused with Henrik Forstén's
[torchbp](https://github.com/Ttl/torchbp). In the middle the drone was 1 cm rms from where it was believed to be, which is satellite
positioning at its best. On the right, autofocus has found most of that error from the echoes alone.
([`sim/torchbp_check.py`](sim/torchbp_check.py))

[![Schematic of the first receiver](docs/images/sheet_receiver.png)](docs/DroneSAR-C_schematic.pdf)

**One of the two receivers.** Filter, one low-noise amplifier, and a mixer whose oscillator is the sweep being sent, so that an echo comes
out as a tone. The notes on each sheet say why a part is there. [The head's whole schematic, 11 pages](docs/DroneSAR-C_schematic.pdf),
and [the digitizer's, 13](docs/DroneSAR-D_schematic.pdf).

![The top copper of the RF head](docs/images/head_top.png)

**The top copper.** The signal goes round the board once: oscillator in the middle, transmitter to the left, the two receivers to the right as
one drawing used twice. The lines are 50 ohm, 0.32 mm wide, with ground beside and under them. [docs/LAYOUT.md](docs/LAYOUT.md) takes the
layout choice by choice.

| | |
|---|---|
| [![Frequency, tuning voltage and error of the loop over a sweep](docs/images/pll_sweep.png)](docs/images/pll_sweep.png) | [![One antenna patch with its two slots and feed lines](docs/images/antenna_element.png)](docs/images/antenna_element.png) |
| **The sweep.** A phase-locked loop drives the oscillator up the band and back in 30 µs, and has settled again long before the next sweep. Any curve left in the ramp would blur range. ([`sim/pll_sweep.py`](sim/pll_sweep.py)) | **One antenna patch, two polarizations**, solved in 3D with openEMS. Each slot in the ground feeds one polarization; in the T they form, almost nothing couples from one to the other: 44 dB or better. Four of them make a panel. ([docs/ANTENNA.md](docs/ANTENNA.md)) |

## Where it stands

| | |
|---|---|
| **DroneSAR-C**, the RF head | schematic, board and order files made; next is the order, then [the bench, step by step](docs/BRINGUP.md) |
| **Its controller and driver** | in Verilog and Python, tested against models of the head's chips, and in a real FPGA without a head ([gateware/](gateware/README.md)) |
| **DroneSAR-D**, the digitizer | schematic, board and order files made ([docs/DIGITIZER.md](docs/DIGITIZER.md)) |
| **Its FPGA's design** | written; its core has streamed 25.7 MB/s from a real FPGA over real Ethernet, the rest is simulated ([gateware/](gateware/README.md#the-digitizers-gateware)) |
| **The recorder** | a Raspberry Pi 5 wrote ten minutes of the full stream to its memory card without losing a packet, the digitizer played by a program ([firmware/](firmware/README.md#a-raspberry-pi-needs-no-drive)) |
| **Antennas** | a panel of four patches drawn and solved, and two of them side by side; not ordered ([docs/ANTENNA.md](docs/ANTENNA.md)) |
| **DroneSAR-X**, a head for 10 GHz | a plan and candidate parts ([docs/XBAND.md](docs/XBAND.md)) |
| **The pod** that carries it all | drawn, checked for clashes, not printed ([docs/MECHANICS.md](docs/MECHANICS.md)) |
| **Flight** | first on a Tarot X6, once it works on the bench and on the ground |

## Find your way

| to | read |
|---|---|
| learn how a synthetic aperture radar works | [the tutorial above](#how-a-flight-becomes-an-image) |
| see the plan, the decisions and the risks | [PLAN.md](PLAN.md) |
| follow the numbers | [docs/SYSTEM.md](docs/SYSTEM.md) |
| know why each part was chosen, and what it costs | [docs/PARTS.md](docs/PARTS.md), [the bill of materials](head/docs/BOM.md) |
| open the boards | [`head/hardware/`](head/hardware), [`digitizer/hardware/`](digitizer/hardware), [`antenna/hardware/`](antenna/hardware), in KiCad 10 |
| change a board | [`head/gen/`](head/gen), [`digitizer/gen/`](digitizer/gen): the circuit, the drawing and the layout are Python, and the KiCad files are written from them |
| build a head or a digitizer of your own that fits | [docs/HEAD_INTERFACE.md](docs/HEAD_INTERFACE.md) |
| see what reviewers found, and what was done | [design_reviews/](design_reviews/README.md), [docs/reviews/](docs/reviews/) |

`python3 head/build.py` makes the head from its Python and runs every check on it, in one to two minutes. The commands for everything else are in
[AGENTS.md](AGENTS.md); `python3 tools/render.py` and `tools/render_stack.py` make the pictures above from the files as they are.

## It transmits

It is a radar, and no unlicensed rule in the United States covers one like it on an aircraft. It is designed for the US amateur 5 cm band, to be operated by a
licensed amateur, with one question about that still to be confirmed, or under an experimental licence.
[docs/reference/REGULATORY.md](docs/reference/REGULATORY.md) has the position and its sources. Work on the bench goes into cables and loads. If
you build one, the rules where you are, are yours to check.

## Where it comes from

Henrik Forstén built a polarimetric drone SAR and wrote it up, with its schematic and his processing library, at <https://hforsten.com/>. This
project follows his architecture and is a new design with its own files. It differs on purpose in several places: two receivers sampled
together, I/Q mixers, filters at the antenna jacks, a split into two boards, satellite timing on the radar's own clock, and an open toolchain.
Our notes on his work, and on what else exists, are in [docs/reference/](docs/reference/).

## Licence and credit

Hardware: CERN-OHL-P-2.0. Software: MIT. See [LICENSE](LICENSE). Footprints and symbols from KiCad's libraries, some of them changed here, keep [KiCad's licence](https://www.kicad.org/libraries/license/): CC-BY-SA 4.0, with its exception for designs that use them.

Designed by Jason Gallicchio and Claude, in conversation: every prompt and every response is in [CLAUDE_CODE_CHAT.md](CLAUDE_CODE_CHAT.md). The lessons that
carry from board to board are in [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design). Questions and corrections are welcome as
[issues](https://github.com/gallicchio/DroneSAR/issues).
