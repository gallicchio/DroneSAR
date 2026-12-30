# DroneSAR

**A synthetic aperture radar small enough for a drone, designed in the open as something to teach from.** It sweeps 265 MHz around
5.8 GHz, sends in two polarizations, listens with two I/Q receivers, and turns a straight flight into a radar image of the ground
beside it, by day or by night, through haze or smoke.

[![The drone flies 40 m past a farm, and the radar image made from its echoes sharpens](docs/images/sar/hero.gif)](#how-a-flight-becomes-an-image)

*Simulated with this radar's numbers: a farm 300 m away, seen from a drone that flies 40 m. **[How that works, from the antenna to the image](#how-a-flight-becomes-an-image)**, is the tutorial further down
this page.*

[![The RF head, DroneSAR-C, rendered from its KiCad files](docs/images/head_3d.png)](docs/images/head_3d.png)

> **Status, 2026-12-29: nothing is ordered, built or measured yet.** Both boards, the RF head above and the digitizer under it, have a schematic, a
> routed six-layer board and order files; they pass their checks, and the reviews they have had (all by AI models) are answered. The digitizer's FPGA design is written,
> and its core has streamed from a real FPGA board over real Ethernet. The antenna panel is two boards, solved in 3D, with order files too. The pictures are renders (chips without a
> maker's 3D model are plain blocks of the right size), and every figure below is computed or from a data sheet.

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

## Three tutorials

This page is three tutorials, each resting on the one before. They are written for someone who meets these techniques for the first time: the radar is there to give each idea
a number and a place to go. Every picture and film in them is made by a script from the design's own numbers.

| | asks | answers |
|---|---|---|
| **1. [How a flight becomes an image](#how-a-flight-becomes-an-image)** | the method: how can an antenna 9 cm wide make a picture as sharp as one of 80 m? | waves, echoes, tones, phases, and the sum that focuses them |
| **2. [How the circuit does it](#how-the-circuit-does-it)** | what must electronics do for that method to work? | first [eight ideas, a film each](#the-ideas-before-any-detail): a delay line of air, an amplifier before all else, a mixer, a pitch for each distance, an arrow from two mixers, a loop, numbers, a chord taken apart, after one film that follows a sweep through the whole radar. Then the design: a sweep held to a clock, a receiver that hears a tenth of a picowatt beside its own transmitter, one clock for everything; and at the end [the whole chain tried on a model](#8-the-whole-chain-tried-before-it-is-built) |
| **3. [How the board is made for it](#how-the-board-is-made-for-it)** | why does each part stand where it stands? | the same circuit as copper: lines, ground, shields, heat, and the field solver's word on each |

If you build receivers for a telescope or read out qubits, [a short section after the third](#for-radio-astronomers-and-for-quantum-physicists) says what this radar is in your words.

[![Five things the method asks, the block of the circuit that answers each, and where that block stands on the board](docs/images/board/five.png)](docs/images/board/five.png)

**For a talk**: [docs/SLIDES.md](docs/SLIDES.md) lists every picture at slide size, each animation as a film, and what each one is there to say.

## How a flight becomes an image

*The first tutorial, from the antenna to the picture. It asks for fields and waves at the level of Purcell, and for what an FFT and I/Q samples are. Nothing in it has been
flown or measured: the antenna's field is solved from its own copper, and the farm exists only in [`tutorial/radar.py`](tutorial/radar.py), which works out the I/Q samples this
radar would record over it and makes the images from those samples alone. The sweep, the antennas, the power and the geometry are this design's. The drone is drawn 24 times
too large, the corner reflectors 4 times. Blue is what goes out and orange is what comes back; only in pictures of a field do red and blue stand for its two directions.*

**The whole idea.** A radar tells distance well and direction badly: this one's antenna is 9 cm wide, and its beam covers 190 m of ground at a distance of 300 m. But an
echo has a phase as well as a size, and the phase follows the distance to a millimetre. So fly past, record thousands of echoes with their phases, and afterwards ask of every
spot on the ground: *if something stood here, how would the phase of its echo have turned while I flew by?* Turn all the echoes back by just that much and add them. If something is
there, they line up. If not, they cancel. The rest of this section is that paragraph, one step at a time.

### 1. The wave leaves the antenna

![The electric field in a slice through two antenna patches over one period](docs/images/sar/patch.gif)

One panel has four copper patches, 17.9 by 18.3 mm, 3 mm in front of a ground plane. A slot in the ground plane behind each patch drives it. Charge sloshes from one edge of
the patch to the other and back 5.8 billion times a second, and the patch is as long as makes it ring: half a wave, less what the slot and the field bulging past its ends add to the 17.9 mm of copper. Under the patch the field points up at one end and down at the other. At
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
  reflects 58 % of the power in H and 0.2 % in V. The solver knows nothing of either man and finds 57 % and 0.2 %.

Three mirrors at right angles do it from any side they are open to, and such a corner reflector, 30 cm on an edge, is the calibrated target of the trade. It catches only 0.1 µW, but sends it back in a narrow beam, and at the drone that looks like
27 µW scattered evenly to all sides. The area that would catch 27 µW, 12.6 m², is called its **cross-section**. A mirror ball with the same one is 4 m across.

### 3. The echo comes home

![One sweep travels over the farm, and the echoes come back to the drone](docs/images/sar/echo.gif)

The shell spreads at the speed of light. Everything it touches becomes a source of its own, and the echoes reach the drone in the order of their distances: from 300 m
after 2.00 µs, there and back. The trace underneath is what one sweep over the simulated farm gives. The panel catches with an area of 52 cm², so the corner reflector's
echo is 0.13 pW, −99 dBm. The receiver's own noise in one sweep is −139 dBm (counted with the plan's noise figure of 4.6 dB: by so much a receiver narrows the gap between an echo and the hiss that any warm thing makes. The circuit in the second tutorial comes out better, 2.9). Even the grass is well above it, at about −114 dBm in each step of distance.

The radar does not really send so thin a shell; that would need all of its energy in 4 ns. It sends for a whole millisecond, a wave 300 km long, and has the next step squeeze it. The picture shows what that amounts to.

*A word on units, since the rest of the page uses them.* Ratios like these are awkward to write, so engineers count them in decibels: 10 dB is ten times the power, 20 dB a
hundred times, 3 dB twice, and where ratios multiply, decibels add. (A ratio of voltages is the root of the ratio of powers: 20 dB is ten times the voltage.) A power written in dBm is counted from
one milliwatt: 100 mW sent are +20 dBm, and −99 dBm is 119 dB less.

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

(The images below fade each sweep, and the track, in and out at the ends, to keep a bright thing from throwing ripples over its neighbours. That costs a factor of 1.44: 0.81 m here. A real recording also leaves out the first 20 µs of a sweep and a little at its end, which costs 3 % more and is not counted in the round numbers of this page.)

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
the mixer *subtracts* the echo's frequency from the one being sent, so on record it runs the other way, from below zero to above.) The arrow is the tone's
own bin of the FFT, which is a complex number; why this radar mixes each echo twice, as I and Q, is in [the second tutorial](#idea-5-two-mixers-make-an-arrow).

![What the recorder holds: sizes over the whole farm, and the phase of one reflector](docs/images/sar/matrix.png)

This is what the recorder has after the flight, 3636 sweeps side by side: those of one polarization, which is every other one. On the left the sizes: stripes, each thing at its distance, no picture. On the right one reflector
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

**So two things at the same distance can be told apart**, which no single sweep can do. Here are two reflectors, both 300 m away, 5 m apart along the track:

[![Two reflectors at one distance are one peak in every sweep; turned back for the place of the first, its arrows line up and the other's curl up, and the other way round](docs/images/sar/pair.gif)](docs/slides/pair.mp4)

In every sweep they are one peak: their distances never differ by more than 0.33 m, and a cell is 0.57 m. But their arrows do not turn together. A's stand still when the drone is abreast of A, and B's five metres
later. Turn every sweep back as an echo from A must have turned, and A's 3636 arrows line up, while B's go round nearly 26 times and end where they began. Turn the same sweeps back for B, and it is the
other way about. Nothing was pointed anywhere, and nothing new was measured: the same recording was added up twice, with two different sets of phases.

The same thing seen on the ground. One echo, turned back by distance, paints rings round the drone, one for each 2.6 cm of distance, which is 2.8 cm along the ground: "something here, or here, or here". From another place the rings have another slant. **They agree at one spot
only:**

![Each sweep paints rings on the ground; their sum gathers at the reflector](docs/images/sar/rings.gif)

Red and blue are the crests and troughs of the sum, and the picture is 3 m wide but only 20 cm high, so the slants are exaggerated. Along the track the sum gathers to a spot. Across the track it goes on as stripes,
and only its size fades, over the 0.57 m of step 4: that direction is the sweep's work, not the flight's.

It is the interference of waves from 3636 places, done by a computer after landing. If you know Young's two slits, you know it already:

[![One place gives a broad patch, two places a metre apart give stripes, forty give a grating's sharp stripes, and with the gaps between the places filled one stripe is left](docs/images/sar/slits.gif)](docs/slides/slits.mp4)

One place on the track is one slit, and what it lights is the panel's whole beam. Two places a metre apart are two slits, and the ground is striped, one stripe every 7.8 m (half of the textbook's $\lambda R/d$, because here the path changes on the way out and on the way back): here, or here, or here. Forty places a metre
apart are a grating: the stripes are sharp now, but there are as many as before (the outer ones blur, because the sum is focused for the middle). Fill the gaps, and the false ones move outward, twice as far for every halving, until with an echo every 43 mm none is left in the beam, wherever in it the thing stands. One
is left, as narrow as 40 m of track can make it. The difference from the optical bench is that these slits are open one after another. That is allowed because the phase of each echo was written down, against the same clock.

The longer the track, the sharper the spot:

```math
\Delta x = \frac{\lambda R}{2L} = \frac{51.8\ \mathrm{mm} \times 300\ \mathrm{m}}{2 \times 40\ \mathrm{m}} = 0.19\ \mathrm{m}
```

A real antenna would have to be 80 m long to do as well: twice the track, because here both the way out and the way back change from place to place. The 40 m take 8 seconds to fly. (With the ends of the track faded, the images have 0.28 m.) The sum also lifts a single reflector 36 dB further over the receiver's
noise. Grass was above the noise already, but as one number for the whole width of the beam; adding with the phase is what parts it into pieces.

[![Two halves: across a sweep of 265 MHz and across a flight of 40 m the arrows of a thing at the asked spot agree, and those of a thing one cell beside it go once round and cancel](docs/images/sar/twice.png)](docs/images/sar/twice.png)

**It is the same sum as in step 4.** There the frequency was changed step by step, 265 MHz in all, and a thing one cell farther off turned its arrows once round: that is all an FFT looks for. Here the place is changed step by step, 40 m in all,
and a thing one cell to the side does the same. A band of frequencies makes the picture sharp in distance, a length of track makes it sharp along the track, and the two formulas are one: the step that makes one turn of difference from end to end, with a 2 for the way there and back.

To be convinced that it is the phase, throw it away, or spoil it:

![The same samples added without phase, with phase, and with the track wrong by 1 cm](docs/images/sar/compare.png)

These are views from above; the drone flies along the bottom, 244 m below the edge of the picture. The black square is the barn's shadow and the six dark ovals are the shadows of trees. The grain in the grass is
phase at work as well: each cell holds many small scatterers at random distances, whose arrows sometimes add and sometimes cancel. It is called speckle.

The same samples three times. Left: the sizes are added and the phases ignored, and what remains is arcs. Middle: with the phase. Right: with the phase, but the drone believed 1 cm (rms) from where it
was, and every point smears along the track. This decides much of the design:

- **The drone's distance to the scene must be known to about 3.2 mm**, an eighth of a turn, in how it changes during the pass (an error that stays the same only shifts the image). How that is
  done comes next. The satellite receiver's time pulse is counted by the radar's own clock, so that every sweep has its place.
- **Echoes must be taken often enough.** This is Nyquist's rule along the track: from one sweep to the next the phase may turn by less than half a turn. An echo every 43 mm is enough for what comes from within this beam, and one every 13 mm, a quarter of a
  wavelength, for any direction at all. At 5 m/s and 909 sweeps a second, sending H and V by turns, it is every 11 mm.
- **One oscillator drives everything.** A phase is worth nothing against a clock that wandered in between.

#### Where the drone really was

No drone flies a ruler's line. In a moderate wind this one strays by some 6 cm (a model's figure, like the others here: the mean of eight flights, of which the picture below shows one), and leans and sways as it corrects itself. For the picture that is twenty times too much. So its path has to be measured, and there are three witnesses:

- **A satellite receiver** gives a place ten times a second. With a second receiver standing still nearby, a *base station*, whose errors are the same and can be taken off, it is right to a centimetre or two. Alone it is metres off.
- **A motion sensor** on the board feels every push and turn, hundreds of times a second. It has no idea where it is, but between two fixes nothing knows better how the drone moved. Put together, the two give the path to 0.9 mm, where the receiver
  alone, with its base, gives 2.3. (That is smaller than a centimetre or two because it is another question: a constant error and a steady drift do not blur a picture, and this is what is left after them. On the map the picture may still lie a centimetre or two off.)
- **The echoes themselves.** This is the one that surprises people:

[![A satellite receiver's error bends one reflector's row of arrows and smears its spot; read off the brightest echoes and taken away, the row straightens and the picture sharpens](docs/images/sar/selfcal.gif)](docs/slides/selfcal.mp4)

A thing that stands still must give arrows that all point one way, once they are turned back for its place. If they do not, the drone was not where it was thought to be, and the angle says by how much: 26 mm for a whole turn. One bright
thing would be enough; the brightest spots of the picture are asked together, so that no single one is believed. Take off what they agree on, make the picture again, ask again. Radio astronomers know this as self-calibration, where each antenna of an array has
an unknown phase; radar people call it autofocus. Here each of the 3636 sweeps has one.

"In step to", in the next picture, is that same number: what is left of the error in distance once a steady drift is taken off, counted within one turn, so that 7.5 mm is pure chance. It is why 7 cm off the line, in the left column, need not look worse than 1 cm of scatter did above.

![The farm focused with three beliefs about the path: the line the drone was told to fly, a satellite receiver alone, and a receiver with a base station and the motion sensor; and each after self-calibration](docs/images/sar/tracks.png)

The left column has nothing at all to go by but the line that the drone was told to fly, and still ends sharp. Two things the echoes cannot tell. **A steady drift** moves the whole picture sideways and blurs nothing, so nobody notices; if the picture must
lie rightly on a map, the receiver has to say so. And **where nothing stands out there is nothing to ask**: over grass alone the method is no better than the path it was given, and a careless version made it worse. So a first flight takes the base
station along, and two or three corner reflectors to put on the grass.
(A model of the wind, the aircraft and the sensors, not a flight: [`processing/flight.py`](processing/flight.py), [`processing/selfcal.py`](processing/selfcal.py), and [what they assume](processing/README.md#the-drones-path).)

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

HV and VH are the same here, since a path works equally well in both directions and the two panels stand side by side, so three images are left. Compare phases once more, this time between those images. HH + VV is what comes back alike (blue), HH − VV what comes back reversed (red), and the crossed echo is what was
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

The mound, which cannot be told from flat grass in the images of step 7 except by its shading, stands out as rings, like the contours on a map. It is 4 m high, more than one turn, so this pair alone leaves a doubt; a pair 1.2 m apart, 6.5 m for a turn, settles it (right). Satellites map mountains this way, and with passes months apart they see
a volcano swell. It asks a lot: in the pair on the right, one millimetre between the tracks that nobody knew of is 0.25 m of height.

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
| tone into numbers | four converter channels at 50 MS/s on the digitizer; an FPGA thins them out and a Raspberry Pi writes them down, 25.7 MB/s |
| where the drone was | a GNSS receiver, its time pulse counted by the clock that also makes the sweep |
| the FFTs, the sums, the colours | on a laptop after landing: [torchbp](https://github.com/Ttl/torchbp), or the twenty lines above |

[**How the circuit does it**](#how-the-circuit-does-it) takes each of these rows apart.

**What the simulation leaves out**: losses in the cables, at the beam's edges and by the FFT's window (the plan counts 4 dB for them), ground nearer or farther than the farm (which is why the trace of step 3 is empty before the farm's first echo), leakage from one panel into the other, the oscillator's noise, wind in the trees, the 5 mm flown during a sweep, echoes of more than two bounces, the beam's fall-off across
this small scene, and that a smooth wall answers only while the drone is square to it (here it is bright from the whole track). How strongly each thing on the farm reflects was chosen, within what is usual at 5 cm.

**Do it yourself.** `python3 tutorial/make.py` makes the samples, the images and all of these pictures, in five to fifteen minutes (numpy, scipy, matplotlib, numba, Pillow, ffmpeg, Blender). [`tutorial/radar.py`](tutorial/radar.py) alone needs only
numpy and numba and leaves the raw I/Q samples in a file: take the phase away, bend the track, thin out the sweeps, and see what happens to the farm.
[`tutorial/check_numbers.py`](tutorial/check_numbers.py) works out every number above and complains if this page says otherwise.

## How the circuit does it

*The second tutorial: the same radar as electronics. **It begins with eight ideas, a film for each, for a reader who has met none of them.** After those come eight sections for a
reader who designs: every stage with its numbers and the choice behind it. The colours go on from the first tutorial: blue is the sweep, orange its echoes, green their
difference, which is the tone; violet is the clock. The numbers are this board's, worked out from data sheets by the scripts named beside them;
[`tutorial/anim_circuit.py`](tutorial/anim_circuit.py) makes the films and [`tutorial/fig_circuit.py`](tutorial/fig_circuit.py) the stills from the same scripts. Nothing is measured.*

### The ideas, before any detail

The radar does eight things, one after the other: seven in the air and on the two boards, and the eighth in a computer. Each is an idea that is far older than the board and is used far outside radar. The radar is here to give each of them a
number and a place to go. (Click a film for the same at full size, as it would go on a slide.)

[![One sweep followed through the whole radar in thirteen steps: clock, loop and oscillator, power amplifier, transmit panel, the air, receive panel, amplifier, two mixers, filters, converter, FPGA, recorder, and the computer that makes the image](docs/images/circuit/whole.gif)](docs/slides/whole.mp4)

**First the whole of it, in one film to come back to.** One sweep is followed from the clock's tick to the picture of the ground, in thirteen steps, and at each step the film
says what the signal is there and how large. The upper row sends, the middle row listens, the lower row counts. The eight ideas below are the steps that need explaining.

#### Idea 1. The air is a delay line

[![One piece of the sweep is followed out to a reflector 300 m away and back: it keeps its frequency while the oscillator climbs on, and it spreads twice](docs/images/circuit/air.gif)](docs/slides/air.mp4)

The radar wants to know how long a wave takes to reach the ground and come back: 2 µs for ground 300 m away. To time that directly, as finely as half a metre of distance asks,
would take electronics many times faster and dearer than anything on this board. So it times nothing. It sends a tone whose frequency climbs steadily, 265 MHz in a millisecond,
and goes on sending while it listens. A piece of the wave keeps the frequency it left with. When it comes back, the oscillator has climbed on. **How far apart the two are in
frequency says how long the piece was away**: 265 Hz for every nanosecond, 530 kHz for 300 m. A difference of half a megahertz is easy to measure well.

The film shows a second thing: how little comes back. The wave spreads on the way out, and what the reflector returns of it spreads again. Of 100 mW sent, 0.13 pW arrives: about
a millionth of a millionth. The rest of the circuit is built round these two facts, a small difference of frequency to be taken and a very weak signal to take it from.

In [decibels](#3-the-echo-comes-home), from what is sent down to what comes back is 119 dB.

#### Idea 2. Amplify first

[![The echo and the noise followed through the receiver as built and through the same parts without the amplifier: the gap between them ends at 42 dB and at 27.5 dB](docs/images/circuit/first.gif)](docs/slides/first.mp4)

A tenth of a picowatt is small, but small is not the trouble: an amplifier makes anything larger. The trouble is noise. Every warm thing sends a faint hiss at every frequency,
the ground that the antenna looks at among them, and every part of a receiver adds some of its own. What counts is the gap between the echo and the noise, and no later part of the circuit can
widen it again; only listening for longer can ([section 8](#8-the-whole-chain-tried-before-it-is-built)). By how many decibels a part narrows the gap, when what comes in is as noisy as a body at 290 K, is called its **noise figure**: 0.95 dB is
a part that adds what 70 K would, 15.5 dB one that adds what 10,000 K would. So the order of the parts decides. An amplifier lifts the echo and the noise before it together, by 21.6 dB here, and adds very little itself. After it the gap is
safe: whatever the next stages add is small beside noise that has already been made over a hundred times larger. The mixer is a noisy part, 15.5 dB. Behind the amplifier it and the
small transformer before it cost 0.9 dB; without the amplifier the receiver would lose 17.5 dB of the gap where it now loses 2.9, and the same image would need 29 times the
transmitter. **Whatever stands before the first amplifier costs its whole loss**: a filter, a line, a connector. That is why those are kept short on this board, and why a radio
telescope puts its first amplifier at the feed and cools it.

#### Idea 3. A mixer multiplies, and multiplying subtracts frequencies

[![The oscillator's wave, the echo's wave, their product, and what a low-pass filter leaves of the product: a slow tone at the difference of the two frequencies](docs/images/circuit/mixer.gif)](docs/slides/mixer.mp4)

To take the difference of two frequencies, multiply the two waves. That is school trigonometry: the product of two tones is one tone at the sum of their frequencies and one at the
difference. The sum, near 11.6 GHz, dies in the first filter it meets. The difference is the tone that is wanted. The part that multiplies is called a mixer: a few transistors which
the oscillator's wave switches, so that the echo passes now upright and now upside down. In the film the fast waves have 24 periods to a picture; in the radar there are 11,000 of
them for each period of the slow one. **This is the step that brings a signal from 5.8 GHz, which no converter here could follow, down to half a megahertz, which a cheap one
can.** Radio astronomers call it heterodyning and most receivers of theirs do it (the lowest bands can now be sampled as they are); a lock-in amplifier does it at audio frequencies; the readout of a superconducting qubit does it
with the same kind of part as this board's.

#### Idea 4. One distance, one pitch

[![A reflector moves away: its echo comes later and its tone climbs, while the transmitter's own tone stays at 1.3 kHz, under the filter](docs/images/circuit/delay.gif)](docs/slides/delay.mp4)

Put the two together. Every reflector gives a tone, and the tone's pitch is the reflector's distance: 1.77 kHz for each metre. A field full of reflectors gives a chord, and the
Fourier transform of the first tutorial takes the chord apart into distances. The film also shows the one signal that nobody wants. The transmit panel stands 22 cm from the receive
panel, and a little of what it sends goes straight across, a million times stronger than that reflector's echo. But that is only some 5 ns late (0.7 of them in the air, the rest in filters, leads and the antennas' own feeds: an estimate, 3 to 5), so its tone is the lowest of all, 1.3 kHz, and a
filter that passes high pitches and stops low ones removes it. **To sort by pitch is to sort by distance**, and a few capacitors can do it.

#### Idea 5. Two mixers make an arrow

[![An arrow turns in the plane of I and Q while the two outputs are drawn out in time: for a reflector at 300 m, for one twice as far, and for the first one moved by half a wavelength](docs/images/circuit/arrow.gif)](docs/slides/arrow.mp4)

A tone has a strength and a pitch, and it has a phase: where in its cycle it stands at a given instant. The radar needs the phase. It goes through one whole cycle when the
reflector's distance changes by half a wavelength, 2.6 cm, and the first tutorial makes its sharp image by adding up just that along the flight. One mixer cannot give it at any one instant: a single
voltage does not say whether the wave is strong and near its zero or weak and at its top. So each receiver has two mixers, and the second gets the oscillator a
quarter of a period late. Their outputs are called I and Q. Take them as the two coordinates of a point, and the echo is an arrow: **its length is the echo's strength, its angle the
echo's phase, and how fast it turns is the distance.** These are the arrows of the first tutorial. Here is where they are made.

#### Idea 6. A loop makes the sweep exact

[![A phase-locked loop in three scenes: the oscillator alone drifts; the loop closed holds it at N times the clock; N stepped at every tick is the sweep](docs/images/circuit/lock.gif)](docs/slides/lock.mp4)

All of this leans on the sweep being a straight line in time. If the frequency climbs unevenly, one reflector gives a tone that wavers, and the image blurs. An oscillator at
5.8 GHz is tuned by a voltage, but not exactly: its curve is bent, and it moves by 75 to 100 MHz between −40 and +85 °C. What is exact is a quartz clock. So a counter gives one
tick for every N waves of the oscillator, and a comparison with the clock's tick, a hundred million times a second, nudges the tuning voltage until the two ticks come together.
Then the oscillator's frequency is N times the clock's, whatever the weather. (The clock here is a quartz of 50 MHz, doubled inside the chip to 100. N need not be whole. Here it starts at 56.55: the counter counts 56 or 57 most often and now and then a few more or fewer,
in a pattern whose average is the number wanted.) **To sweep, the chip changes N**, a little at every tick of that quartz: 50,000 steps of 5.3 kHz in a millisecond, and the oscillator
follows. This is a phase-locked loop. The same loop stands behind nearly every local oscillator of a radio telescope and every microwave source in a quantum laboratory.

#### Idea 7. From volts to numbers, and only the numbers worth keeping

[![A converter samples the tone 50 million times a second; the FPGA's filter removes what no echo can have made; then one sample in fifteen is kept](docs/images/circuit/bits.gif)](docs/slides/bits.mp4)

The tones are still voltages. A converter measures each of them 50 million times a second and writes every measurement down as a number of 14 bits, which is one part in 16,384.
With I and Q of two receivers that makes 350 megabytes every second, more than the line to the recorder can carry. And nearly all of it describes nothing: the ground between 123 m
and 1.76 km away can only make tones from 0.22 to 3.12 MHz. So a chip of programmable logic, an FPGA, filters the numbers down to that band and then keeps one in fifteen, because a
wave that changes slowly is fully described by few points. (Before that it turns the middle of the band to zero, so that nothing left is faster than 1.45 MHz either way; and every number kept is a
pair, I and Q. That is why 3.3 million of them a second are enough.) **25.7 megabytes a second go to the recorder, and no echo from nearer than 1.8 km is lost.** From there on the radar
is arithmetic.

[![A wave of 3 MHz speeds up to 47 MHz while it is measured 50 million times a second; at the end every measurement is where it was at the start; a filter in front of the converter takes the fast wave away](docs/images/circuit/fold.gif)](docs/slides/fold.mp4)

**Why must the filter come first?** You have seen the reason in films, when the wheels of a coach turn slowly backwards: a camera sees a wheel only at its own instants, and a wheel that
has gone almost once round looks as if it had gone a little back. A converter is such a camera. Of a wave of 47 MHz, measured 50 million times a second, it writes down exactly the numbers
that a wave of 3 MHz would have given, and 3 MHz is ground 1.7 km away. Once they are numbers, nothing can tell the two apart. (That is one converter. I and Q together also know which side of zero it was on; there are strangers on both.) So the thinning is done twice in the same order, first the filter and then
the measuring: coils and capacitors in front of the converter leave a thousandth of the voltage at 47 MHz (62 dB down), and the FPGA's filter goes before its one in fifteen. Radio astronomers know the
effect as aliasing.

[![Bytes fill a packet, a head goes in front that says which sweep, when and which antenna, and 21 packets carry a sweep down the wire; one is lost and its number is missing](docs/images/circuit/packet.gif)](docs/slides/packet.mp4)

**And then down a wire.** At every instant that is kept there are four numbers, I and Q of two receivers: eight bytes. 160 instants make a packet, with a head in front that says which sweep it belongs to, when it was
measured in ticks of the one clock, and whether H or V was being sent. 21 packets carry a sweep. Each is on the wire for 11 µs, so the wire is busy a fifth of the time. If one is lost, nobody asks for it again: its number is missing, the
computer knows the gap, and it fills that sweep from the ones beside it. The bytes in the film are those of the simulated flight in [section 8](#8-the-whole-chain-tried-before-it-is-built).

#### Idea 8. A chord taken apart

[![One reflector gives one tone and one peak; three give a sum that looks like nothing, and three peaks; two brought together become one when they are nearer than about a cell of 0.57 m](docs/images/circuit/chord.gif)](docs/slides/chord.mp4)

The first piece of that arithmetic is one more old idea. Three reflectors give three tones at once, and their sum looks like nothing at all. A Fourier transform asks of every
pitch how much of it the sum holds. Since a pitch is a distance, its answer is a list of what stands at each distance. How finely it tells two distances apart is set by one number
of the circuit, the width of the sweep: the speed of light over twice 265 MHz is 0.57 m. A wider sweep would give a finer picture; the band this radar may use is what ends it
there. Along the track there is no sweep to do this work, and that is where [the first tutorial](#how-a-flight-becomes-an-image) begins: it plays [the same trick](#6-adding-up-with-the-phase) with the flight itself.

| the idea | the part that does it on this board | its number here |
|---|---|---|
| 1. the air as a delay line | two panels of four patches each, one to send and one to listen | 265 Hz of tone for each nanosecond of delay |
| 2. amplify first | a low-noise amplifier at each receive jack (QPL9503), behind one small filter | 2.9 dB lost in all, where 17.5 would be without it |
| 3. multiplying | a mixer chip in each receiver (ADL5380) | 5.8 GHz comes down to 0.2 to 3 MHz |
| 4. one distance, one pitch | two high-pass filters, each a capacitor in each wire | the leakage's tone 73 dB down, the reflector's only 0.24 |
| 5. an arrow from two mixers | the same chip: it holds both, and makes the quarter period itself | half a wavelength, 2.6 cm, is one turn |
| 6. a loop | a synthesizer chip (LMX2491), an oscillator (HMC431), an op amp, a 50 MHz clock | 50,000 steps of 5.3 kHz in each sweep |
| 7. volts to numbers | four converters (two AD9251) and an FPGA (ECP5) on the second board | 350 megabytes a second in, 25.7 out |
| 8. a chord taken apart | the computer that reads the recording | cells of 0.57 m, from a sweep 265 MHz wide |

[The third tutorial](#how-the-board-is-made-for-it) follows ideas 2 to 6 round the real copper, in a film of its own.

### The same, as a design

**What the method asks of a circuit** is five things, and they are the sections below. The last column is the circuit itself: every sheet of the schematic says in its boxes what each part does and why it is done this way.

| the method needs | so the circuit must | what does it here | drawn on |
|---|---|---|---|
| a sweep that is a straight line in time | steer an oscillator along a ramp and hold it to a clock | a phase-locked loop (section 2) | [the synthesizer's sheet](docs/images/sheets/c_synthesizer.png) |
| echoes that stand over the noise | send a tenth to a quarter of a watt, and add little noise of its own | a power amplifier; a low-noise amplifier first in each receiver (3) | [transmitter](docs/images/sheets/c_transmitter.png), [receiver](docs/images/sheets/c_receiver_1.png) |
| a tone for each distance | multiply each echo with the sweep that is being sent | two I/Q mixers fed by the oscillator itself (1) | [oscillator and splitters](docs/images/sheets/c_oscillator.png), [receiver](docs/images/sheets/c_receiver_1.png) |
| to listen while it sends | live with its own transmitter, a million times stronger than such a reflector's echo | two antennas, a filter that sorts by pitch, one oscillator for both arms (4, 5) | [baseband](docs/images/sheets/c_baseband_1.png) |
| a phase that can be compared from sweep to sweep | start every sweep and take every sample on one clock | a single 50 MHz oscillator (6) | [the clock's way](docs/images/sheets/d_clock.png) |

### 1. The whole circuit on one page

[![The whole circuit: clock, synthesizer, oscillator, transmitter, two receivers with I/Q mixers, converters, FPGA, recorder](docs/images/circuit/chain.png)](docs/images/circuit/chain.png)

Read it from the clock. An oscillator makes the sweep, a buffer lifts it and a filter takes its harmonics off, which leaves 49 mW. There it is split three ways: to the transmitter and to the two receivers' I/Q mixers.
**The split comes before the attenuator and the power amplifier**, so the mixers' reference has one size and one phase whatever the transmitter is set to or is switching.
The transmitter is an attenuator (how much power), the amplifier, a low-pass filter, and a switch that gives one sweep to the H port of the transmit panel and the next to its V port.
Each port of the receive panel has a whole receiver to itself: filter, amplifier, mixer. Out of each mixer come two tones a quarter turn apart, I and Q. They are amplified and filtered,
and leave the board as balanced pairs. The second board turns them into numbers and keeps the part that can hold an echo.

Three choices shape everything else:

- **Two panels, and no switch between sending and listening.** An echo from 300 m is 2 µs late and the sweep lasts 1000: the radar has to hear while it sends. The price is
  its own transmitter in its receiver, which sections 4 and 5 pay.
- **The echo is multiplied by the very sweep it came from**, straight down to a tone of some hundreds of kilohertz, with no second oscillator and no stage between. So there is nothing to
  drift between the two, no second frequency that would fall on the same tone and need a filter at 5.8 GHz, and the oscillator's own noise largely cancels (section 5). The price is that everything near zero pitch is lost with
  the leakage: the nearest hundred metres. The drone flies at 110 m.
- **Each mixer is two, a quarter turn apart.** Over a whole sweep the FFT could find the phase from one mixer too, since it sees the tone go through many cycles. What only two can tell is a tone above zero from one below. No echo
  can lie below (it would have come back before it left), so that half holds only noise, interference and a faint mirror image, 39 dB down, that is left because no two mixers are quite alike: left out of the image
  it is 3 dB of noise saved.

### 2. A sweep held to a clock

[![The loop that steers the oscillator, the oscillator's own bent tuning curve, and the error of the sweep with the loop](docs/images/circuit/loop.png)](docs/images/circuit/loop.png)

The oscillator (HMC431) goes where its tuning voltage sends it, along a curve that is bent and that moves by 75 to 100 MHz between −40 and +85 °C (its curves say the one, its table the other). A sweep that is not a
straight line gives an echo a tone that wanders, and the FFT then smears one reflector over several cells of distance. So the oscillator sits in a loop. A chip (LMX2491) divides
its frequency by a number N, compares what comes out with the clock a hundred million times a second, and pumps a little charge into or out of a filter whose voltage tunes the
oscillator. **To sweep, the chip never touches the oscillator: it lets N climb, a step of 5.3 kHz every 20 ns, and the loop pulls the oscillator after it.**

Simulated cycle by cycle ([`sim/pll_sweep.py`](sim/pll_sweep.py)): from the corner where the climb begins, the loop is within 10 kHz after 7 µs, and over the part of the sweep that is used (it begins 20 µs after the corner)
the error is 0.03 kHz rms of 265,000. What that leaves beside a reflector at 300 m is 77 dB under it.

- **The loop is 250 to 335 kHz wide** (the oscillator's slope falls from 121 to 94 MHz per volt along the sweep, and the loop's width with it), with 68 degrees of phase margin (the distance from a loop that swings by itself, which has none; 45 is usually thought enough).
  Half as wide would still settle in time, and is three values on the board if the bench asks for it. A fifth as wide, which cured the spurs below on the radar this one follows,
  would not settle in the 100 µs between sweeps.
- **The filter is an op amp on 9 V**, where a few resistors and capacitors would do in most loops: on a hot day the top of the sweep needs 5.5 V, and the chip's own pump does
  not reach that.
- **A separate oscillator**, though chips exist with one inside: those switch between dozens of narrow tuning bands, and a 265 MHz sweep would cross several, each with a jump of phase in mid-sweep.
- **Where the sweep starts has to be chosen to the kilohertz.** Each time it crosses a whole multiple of 100 MHz (at 5700, 5800, 5900) the chip makes a short burst of spurious modulation.
  The burst rides on the transmitter's leakage and has the same shape in every sweep, but its phase steps on by 0.38 of a turn from one sweep to the next. That is what a thing drifting by at a steady speed looks like,
  so the sum along the track gathers it into lines across the image. With the start moved by about a megahertz the phase stands still from sweep to sweep, as the leakage's does, and taking away the average sweep removes both: 5654.216 MHz or 5653.650, by one detail of the chip that its data sheet leaves out and the bench will show ([`sim/boundary_spurs.py`](sim/boundary_spurs.py); the burst's size is assumed until a board is measured).

### 3. A ladder of powers

[![Power along the transmitter, stage by stage, and along a receiver for the leakage, an echo and the noise](docs/images/circuit/levels.png)](docs/images/circuit/levels.png)

**Out.** The oscillator gives 1.6 mW. A 6 dB attenuator of three resistors comes first, so that whatever is reflected further on hardly pulls the oscillator's frequency. The buffer is driven up to where it
starts to flatten, on purpose: a sweep has one size, so nothing is lost, and its output moves a little less than the oscillator's does. Splitters and one more attenuator follow, of plain resistors: a splitter
loses 6 dB, but they are flat over the whole band, they are three small parts, and they keep every stage from seeing the next one's reflections. The attenuator sets the power in
steps of 0.25 dB, and the amplifier adds 32 dB: 0.6 W at most, 236 mW with 4 dB set, 94 mW with 8.

**Back.** The echo of a 30 cm corner reflector at 300 m is 0.13 pW. The first amplifier decides how well it is heard: 21.6 dB of gain with 0.95 dB of noise of its own, so that the
mixer behind it, which adds over a hundred times as much noise of its own, hardly counts. The filter before that amplifier costs 0.6 dB and is worth it: without it every telephone near by and all Wi-Fi at 2.4 GHz would be amplified too.
Together a receiver adds 2.9 dB to the noise that physics puts there. From jack to connector the gain is 55 dB, which turns that 0.13 pW into 2 mV at its peaks and lifts the receiver's own noise 13 dB
over the converter's: any more gain would only use up the converter's range.

The right half of the picture is the awkward fact of this kind of radar. The same chain carries the echo, the noise 42 dB under it, and the transmitter's leakage 62 dB over it,
and nothing in it may bend under the largest while the smallest is still wanted.

### 4. The transmitter is in the room

[![Everything that comes out of a mixer, by pitch: the leakage near 1 kHz, the echoes from 0.2 MHz up, the noise, and what the filters let through](docs/images/circuit/band.png)](docs/images/circuit/band.png)

The receive panel stands 22 cm from the transmit panel, with a metal fence between. As solved, with the pod round them, 57 dB are lost on the way from one jack to the other
([`antenna/PANEL_NUMBERS.md`](antenna/PANEL_NUMBERS.md)); that loss is called the isolation, and that is still 62 dB more than comes back from the reflector. Without a remedy the leakage alone would take 61 % of the
converter's range at 100 mW and nearly all of it at 250.

The remedy is the method itself: to sort by pitch is to sort by distance ([idea 4](#idea-4-one-distance-one-pitch), with its film). **Two high-pass filters, each a capacitor in each wire (engineers say: two poles), near 90 kHz, take 73 dB off the leakage at 1.3 kHz and 0.24 dB off the
reflector's echo at 530 kHz**, before either is ever a number.

- **The corner at 90 kHz is a choice of how near the radar may see.** The ground straight below, at 110 m, is 194 kHz and loses 1.6 dB. A lower corner would let more of the
  leakage through, and more of what the amplifiers add at low frequencies.
- **One pole stands before the gain and one after it.** The first takes 37 dB off the leakage before the 29 dB of gain, which it would otherwise fill; the second takes off what the amplifier itself adds near zero.
- **Above the echoes** a pole at 5.6 MHz and three more on the second board keep everything from 46 MHz up, which sampling would fold on to the echoes, 61 dB down.

### 5. An interferometer with unequal arms

[![The radar as an interferometer: the oscillator feeds the mixer directly and through the leakage and the echo; how much of its noise cancels; what the leakage costs the receiver](docs/images/circuit/arms.png)](docs/images/circuit/arms.png)

The filter removes the leakage's tone. It cannot remove the oscillator's noise that rides on the leakage, because that noise is spread over every pitch, the echoes' among them: at
1 MHz beside the oscillator's own frequency its noise is 115 dB under it in each hertz (data sheets write −115 dBc/Hz), and on a leakage of this size that would stand 19 dB over the receiver's own noise.

[![An oscillator's wandering phase, the same wander a delay ago, and their difference: nearly nothing for the leakage's 5 ns, the whole of it for an echo's 2 microseconds](docs/images/circuit/wander.gif)](docs/slides/wander.mp4)

**For a first meeting with this.** No oscillator keeps perfect time: its phase wanders, slowly by much and quickly by little. A mixer does not see that wander itself. It sees
the difference between the wave that comes in and the oscillator as it is at that moment, and here the wave that comes in *is* the oscillator, as it was a little earlier. If
the detour was short, the oscillator has not had time to wander, the two agree, and the difference is nearly nothing: the film's first scene. Lengthen the detour and the
difference grows, 6 dB for every doubling, until the two have nothing in common any more. It is why one laser, split in two and joined again, makes steady fringes where two
lasers would not, as long as its two paths are nearly as long as each other.

What saves it is that the mixer compares the leakage with **the same oscillator**. Write the oscillator's phase as $\phi(t)$. What reaches the mixer by the leakage is $\phi(t-\tau)$,
and the mixer takes the difference:

```math
\phi(t) - \phi(t-\tau) \quad\Longrightarrow\quad S_{\text{out}}(f) = 4\sin^2(\pi f \tau)\; S_\phi(f)
```

For slow changes the two arms carry the same noise, and it cancels. With $\tau$ = 5 ns the factor is 1/1000 at 1 MHz: **1.5 m of path difference is worth 30 dB of oscillator.**
The echo's own arm is 600 m longer and nothing cancels there, but the echo is so weak that the noise it carries is far below everything else.

Anyone who has built a homodyne detector, or a correlator fed from one local oscillator, knows this arrangement: noise common to both arms drops out, and what remains grows with the
square of the difference in delay. Here it says how good the antennas must be. With the mixer's own dislike of a strong signal beside a weak one counted in
([`sim/level_plan.py`](sim/level_plan.py)), the receiver's 2.9 dB becomes 3.3 at 100 mW, 3.8 at 250 mW and 4.8 at 0.6 W: **the isolation between the panels has to be the power in dBm
and 32 dB more**, and even then the transmitter costs 1.1 dB of sensitivity. That one line is why the pod has a fence, and why the first flights use a tenth to a quarter of a watt and not all the amplifier has.

### 6. One clock for everything

[![Four sweeps with the amplifier, the antenna and the samples of each, and the 100 microseconds between two sweeps](docs/images/circuit/timing.png)](docs/images/circuit/timing.png)

The sweep is stepped by a 50 MHz crystal oscillator on the head. The same oscillator, sent down the connector, takes the samples, starts each sweep exactly 55,000 of its ticks after the
last, and counts the arrival of the satellite receiver's pulse each second. So a sample's place in a sweep is built never to move by even a fraction of a tick, and the phase of an echo can be
compared between sweeps, which is all the first tutorial rests on, and between flights, which is what its section on height rests on.

The clock stands on this board, on the synthesizer's own ground and 19 mm from it, and not on the digitizer, because the synthesizer multiplies its clock's noise by 116 and the converters by nothing.

Between two sweeps there are 100 µs, and an order to keep. The power amplifier's maker wants no signal at its input while it is switched on or off, and the H/V switch must not move
under power. So the attenuator goes to its full 31.75 dB first, then the amplifier off, then the switch; the oscillator flies back in 31 µs and settles; then the amplifier on, and last
the attenuator back to its setting. **That order is kept in logic that the host computer cannot overrule**, with a handful of other rules of the same kind: an amplifier burnt by a
slip in a script is a week lost.

### 7. From tones to numbers

[![The filter in the FPGA, which keeps 0.22 to 3.12 MHz on one side of zero, and the bytes before and after](docs/images/circuit/thin.png)](docs/images/circuit/thin.png)

On the second board ([its converters](docs/images/sheets/d_receiver_1.png), [its FPGA](docs/images/sheets/d_fpga.png)) four converters take the two receivers' I and Q 50 million times a second, with 14 bits: 350 million bytes a second, three times what its network line carries.
Nearly all of that is empty. Echoes from 123 m to 1.76 km lie between 0.22 and 3.12 MHz on one side of zero, and the FPGA keeps just that: it turns the middle of the band to zero,
filters, and passes on one sample in fifteen. What would fold on to the echoes at the new rate is 76 dB down (55 at the very edges); the band is flat to 0.03 dB. 25.7 million bytes a second leave for the
recorder, each packet stamped with its sweep, the time, the antenna and the attenuator's setting, so that a packet that arrives alone still says where it belongs.

- **Fifty million samples a second, for echoes that end at 3 MHz**: with a slower converter the Wi-Fi channels a multiple of the sample rate away from the sweep fold straight on to the
  echoes, and the analog filter that would stop them has no room.
- **What lies beside the band is not thrown away unseen**: every packet carries the power of the whole 10 MHz before the last filter. What the packet's own samples do not explain of it is noise, somebody
  else's transmitter, or the faint mirror image of the echoes that two mixers not quite alike leave on the other side of zero, 39 dB down.

### 8. The whole chain, tried before it is built

[![The farm focused from ideal samples and from what the modelled circuit records; and one sweep at the converter on one axis of frequency: the leakage, the baseband's gain, the farm's echoes at 300 m and at 1 km, the noise](docs/images/twin.png)](docs/images/twin.png)

Do the seven sections above, together, make the first tutorial's image? That can be asked before anything is soldered. [`processing/twin.py`](processing/twin.py) takes the first
tutorial's farm and sends its echoes through a model of this circuit as designed: the transmitter's leakage and the synthesizer's noise on it, the receiver's noise, both
high-passes, the second board's filter, the converter and its 14 bits, the FPGA's arithmetic bit for bit, and the recorder's own packets in the recorder's own file.
[`processing/reader.py`](processing/reader.py) then reads that file as it will read a flight's, and the first tutorial's sum makes the image. On the left, the image from
ideal samples and the one from the modelled recording. They agree: the brightest echo is 0.5 dB weaker, which is the two leads to the panels, and the image's noise
lies 36 dB under the grass.

On the right is why, and it is the second tutorial on one axis. Frequency after the mixer is distance (idea 4), so everything the receiver hears has its place along the bottom.
The leakage arrives as the largest thing by far (a little less of it than in section 4, since the leads to the panels are in this model), 5 dB under the converter's full scale had nothing been done; but it stands at 1.3 kHz, where two high-passes have taken 73 dB
off. The farm stands at 530 kHz, where the gain is level, and the FPGA keeps the shaded band. The same farm at 1 km gives echoes that are together 0.7 of one step of the
converter, under the noise in every single sample (the curves here are after a whole sweep has been added, which is what lifts them out of it), and still makes an image: the noise is larger than a step, so the rounding loses nothing, and twelve million samples are
added in step.

[![The sum for one distance, arrow by arrow: the echo's arrows in a row, the noise's at random; and the echoes by distance as sweeps are added, in step and as averaged powers](docs/images/circuit/sum.gif)](docs/slides/sum.mp4)

**For a first meeting with adding in step.** An echo that is weaker than the noise is not lost, as long as its phase is known. Take the far flight, and beside the 30 cm
reflector put a metal ball of some 4 cm, which sends back a ten-thousandth as much, and suppose that nothing but the receiver's noise is there. (A meadow round it would send back as much from the same cell: this is about noise, not about grass.) In each sample its echo is 56 dB under the receiver's noise (the plan's 4.6 dB again): drawn as arrows, its arrow is
610 times shorter than the noise's. A sweep is 3333 samples (3360 are sent, and the rest fall outside it). Add them, each turned back by the phase the tone would have for one distance, which is all a Fourier
transform does. The echo's arrows now point one way and lie end to end. The noise's arrows point anywhere, and 3333 steps at random end only about 58 away. In power
that is 35 dB: after one sweep the small echo is still 20 dB under the noise. Then the same again along the track, 3636 sweeps, each turned back by the phase its
place gives, which is the first tutorial's sum: 36 dB more. That makes 12 million samples and 71 dB, and the echo that began 56 dB under the noise stands 15 dB over it.

The grey curve is the same data with the phase thrown away and the powers averaged, as a radiometer must do with a signal that is noise itself. Averaging does not
lower the noise, it makes it smoother (the film divides every sum by the number of sweeps, so there the echo stands still and the noise sinks): after 3636 sweeps the floor is level to 1.7 %. The echo adds 0.9 % to it, and is lost. (An echo as strong as the noise of one sweep would be found either way. It is the
fainter ones that need the phase: in step N sweeps reach N times fainter, averaged only √N times. And only the sum in step says where along the track the thing stands.) Keeping the phase is what the second
tutorial's circuit is for: one oscillator, one clock, and I and Q.

*Simulated samples and a plain sum. The windows that keep a strong echo from spilling over its neighbours, and the edges of the beam, give a few dB of it back.*

[![A sweep crosses a Wi-Fi channel and hears a short streak; sorted by distance it covers the weak echoes; cut out, the barn smears; filled from the next sweep, the weak echoes are back](docs/images/circuit/streak.gif)](docs/slides/streak.mp4)

**And when somebody else is on the air?** Wi-Fi shares this band, and the computers that ride along have clocks. No filter helps against a transmitter in the band itself. What helps is the sweep. A stranger stands still in frequency
while the sweep runs past, so it is heard only for the moment in which the sweep crosses it: a short streak. It is no echo, so it has no distance, and spreads evenly over all of them, as noise does. But the ground looks nearly the same from one
sweep to the next, and a stranger does not: that gives it away. Radio astronomers find interference in much the same way ([SumThreshold](https://arxiv.org/abs/1002.1957)). Cutting the streak out is no cure: a sweep with a hole in it answers one
echo at many distances, and the strong echoes smear over the weak. The hole has to be filled with what the ground would have said there.

[![Sweeps under each other, with bursts of Wi-Fi as short dashes and steady tones as upright lines; and the farm four times: as recorded, with the hits cut out, with them weighed, and with nobody there](docs/images/circuit/strangers.png)](docs/images/circuit/strangers.png)

The same with a whole flight. On the left every line is one sweep with the ground taken away. The bursts of Wi-Fi are dashes, as long as their channel is wide; clocks, which never pause, are upright lines. On the right is the farm. With the
hits cut out it is far worse than as it was recorded (2). What works (3) is to ask everything else that was measured what the ground would have said in the holes, and to let each sample count for as much as it deserves. Of 7.1 dB of extra noise 0.7 dB are left ([`processing/interference.py`](processing/interference.py); more cases, a campus among them, [here](processing/README.md#somebody-elses-radio)).

*Simulated. How much Wi-Fi there is above a real field is not known: the first flight will only listen.*

- **What the model says to measure first** is the isolation between the two panels. Here it is the computed 57 dB. Were it 45 dB, the synthesizer's noise on the leakage would
  be half of all noise and the receiver 3 dB worse at 100 mW; more power would then buy little
  ([the eight cases](docs/images/twin_cases.png), [`processing/README.md`](processing/README.md)).
- **A test keeps it true**: `python3 processing/test_roundtrip.py` writes the recording, reads it back and compares, in a minute, and seven planted faults (I and Q exchanged, the
  sweep read backwards, H taken for V, the track mirrored and others) must each be found.

*A model of a design, from data sheets' typical values: it shows that the parts of the plan fit each other, not what a built board will do.*

[**How the board is made for it**](#how-the-board-is-made-for-it) goes on from here: where each of these blocks stands, and why.

## How the board is made for it

*The third tutorial: the same circuit as copper. At 5.8 GHz a board is not a neutral carrier of a circuit. A centimetre of track is a third of a wavelength, a metal cover is a
resonator, and the ground is a conductor like any other. Each section takes one thing the circuit needs and shows what the board does about it, with what that costs. The copper
in the pictures is read from the board's own file ([`tutorial/board_shapes.py`](tutorial/board_shapes.py)); [`fig_board.py`](tutorial/fig_board.py) and
[`fig_layout.py`](tutorial/fig_layout.py) draw them. No board is built yet: every number here is computed, and [docs/LAYOUT.md](docs/LAYOUT.md) has the layout choice by choice.*

| the circuit needs | so the board | section |
|---|---|---|
| a tenth of a watt and a tenth of a picowatt on one board of 100 by 58 mm | keeps them on different edges, 70 mm apart, each under a shield of its own | 1, 4 |
| two receivers that differ in nothing but what they hear | is one drawing, laid twice | 1 |
| lines that carry 5.8 GHz and turn none of it back | has one width of strip over a ground that is never cut, but where section 3 says | 2, 3 |
| tones of millivolts beside logic of volts | carries them as balanced pairs between grounds, and keeps logic on the south side | 1 |
| 8 W to go somewhere | has a bare back for a plate | 5 |
| to be right the first time, since a second try costs weeks | is written by scripts, and checked by scripts that have been checked themselves | 6 |

### 1. The block diagram, bent once round

[![One sweep's way round the board's own copper: the clock, the sweep out to the jacks and across to the mixers, a sample along the back, the echoes in, the tones away](docs/images/board/journey.gif)](docs/slides/journey.mp4)

*Follow one sweep. The order in which the copper lights is its distance along the copper from where each signal begins; it shows where things go, not how fast.*

[![The head's top copper coloured by what it carries, with seven numbered reasons for where things stand](docs/images/board/tour.png)](docs/images/board/tour.png)

Lay the circuit's diagram on the board and bend it once. The oscillator stands in the middle. The transmitter runs west from it and then north, to its two jacks on the north
edge; the receivers stand east of it, with their jacks on the east edge. The colours are the circuit's: blue the sweep, orange the echoes, green the tones.

- **Strong and weak are on different edges.** The transmit jacks carry 100 mW, the receive jacks an echo of 0.13 pW, 119 dB less, and they are 70 mm apart with the synthesizer between.
  The price is a longer way from the oscillator to the mixers (17.5 mm to their splitter, half a decibel): cheap, since the buffer has power to spare.
- **The two receivers are one drawing, laid twice, 18 mm apart.** One hears H and the other V, and the first tutorial's step 7 tells a wall from a tree by comparing the two, so nothing about them may differ but
  the place. The two lines that bring them the sweep are 8.5 and 10.5 mm long: a phase of some 25 degrees between them, the same in every sweep, which calibration takes out.
- **The tones leave as balanced pairs, inside the board.** Receiver 1's are on layer 3 and receiver 2's on layer 4, each with ground beside it and a ground plane on its outer side, under the receivers' shield and out below its south wall.
  They carry less than 6 MHz, so their impedance does not matter; what matters is that both legs of a pair pass the same things, so that what they pick up is common to both and drops out.
- **A sample of the transmitter goes to both receivers**, 83 mm along the back, to a switch between the receive jacks. That much copper is half a nanosecond, which would be a tone of 130 Hz, far under
  the filters: so the switch chops it at 500 kHz, and it arrives in the middle of the echoes' band, where it is a known signal to compare the two receivers by.
- **Supplies and logic stay south**, where the connector to the digitizer is, on the back.

*The film's last frame, as a still to put beside the circuit's diagram:*

[![The same board, larger, with every block of the circuit's diagram named where it stands](docs/images/board/path.png)](docs/images/board/path.png)

### 2. A line is a strip over a ground

[![A wave runs along a strip over a ground; a wider pad turns 6 % of its power back; with the ground cut away under the pad, 0.2 %](docs/images/board/line_wave.gif)](docs/slides/line_wave.mp4)

**For a first meeting with a line.** At low frequencies a track is a wire: what goes in at one end is at the other end at once, and its shape does not matter. At 5.8 GHz the
signal is a wave that takes its time along the track, and one wavelength is 29 mm, the length of a few parts side by side. The wave travels in the glass between the strip and
the ground under it, as a voltage between the two and a current along them, and the ratio of that voltage to that current is fixed by the shape of the cross-section alone: how
wide the strip is and how far the ground. That ratio is the line's impedance. Nothing is special about 50 ohms except that every chip and every cable here is made for it.
While the cross-section stays the same, the wave runs on and nothing comes back. Where it changes, at a wider pad, a corner cut wrongly, a gap in the ground, the ratio that the
wave brings no longer fits, and part of the wave turns back. **So the whole craft of a board at these frequencies is to keep one shape from end to end**, and to know what to do
where a part makes that impossible. The film shows the case that section 3 solves.

[![The current in a ground plane under a line that turns a corner: spread wide at 100 Hz, a stripe under the line from a few MHz; then a slot under the line, and the current going round it](docs/images/board/back.gif)](docs/slides/back.mp4)

**For a first meeting with a ground plane.** Current runs in loops: what goes out along a track must come back, and on a board it comes back through the plane below.
Which way through the plane? The way that costs least. For a slow signal the cost is the copper's resistance, so the current spreads wide and takes the short way home,
wherever the track went: the film's first scene, at 100 Hz. For a fast one the cost is the loop's inductance, the magnetic field that the loop must fill, and the smallest
loop has its return right under the track. For this piece the two costs are level near 400 kHz. From a few MHz up the return is a stripe, half of it within 0.21 mm of the line
to either side, which is the line's height over the plane. The radar's tones lie across the change (within 0.6 mm runs 37 % of the return at 0.2 MHz, 71 % within 0.6 mm at 1 MHz, 81 % at 3),
and for the sweep at 5.8 GHz the stripe is as narrow as it gets.

That stripe is the other conductor of the line in the film before, **so what lies under a line is part of the line**. Cut a slot under it and the current must go round the
slot's ends. A slot 2.8 mm long adds 0.23 nH, which at 5.8 GHz turns back 0.7 % of the power, a return loss of 22 dB; a notch from the board's edge that reaches 3.1 mm past
the line adds 1.1 nH and turns back 13 %. Cut the plane right through and there is no way back at all. This is why layer 2 below is ground and nothing else, and why the
openings made in it on purpose, all of them under parts (section 3), are sized by a field solver.

*Solved for a piece of this board's own plane and line by [`tutorial/return_current.py`](tutorial/return_current.py), which checks itself against the textbook's profile of
the current and against the 50 ohm line's own inductance. What a slot costs at 5.8 GHz is an estimate from the inductance it adds, and a low one for the longest.*

[![The six layers of the board, and the electric field of a 50 ohm line in a cut across it](docs/images/board/line.png)](docs/images/board/line.png)

So this is the shape. With the ground 0.21 mm below, a strip 0.32 mm wide makes 50.6 ohms and loses 0.027 dB in each millimetre
([`sim/em_lib/xsec.py`](sim/em_lib/xsec.py), a finite-element solve of this cross-section).

- **Six layers, for the sake of the second one.** A ground 0.21 mm under the top makes a 50 ohm strip narrow enough to run between the pins of these chips. On a common two-layer
  board, 1.6 mm thick, the same line would be 3 mm wide. Four layers would have done and saved some $40 on five boards, but then supplies and logic share the planes under the lines.
- **Layer 2 is ground and nothing else**, for the reason the second film shows. No track is ever laid in it, however short, since a line that has to go round a slot also radiates there and receives.
- **Vias along both sides, every 2.4 mm where there is room**, a twelfth of a wave, tie the ground beside the strip to the ground below, so that the two stay one conductor at 5.8 GHz.
- **Ordinary board material, and its price.** A decibel is lost in every 37 mm. On the way out that is paid by the amplifier; on the way in, each millimetre before the
  first amplifier is sensitivity lost, so the receivers' amplifiers stand as near their jacks as the filter between allows. The antennas' feed boards, where the lines are longer and come before any amplifier, are of a low-loss laminate instead.

### 3. Where a part sits in a line

[![The echo's wave on the board's own copper, solved in 3D: in from the antenna, through the filter and the first amplifier, split by the balun into two opposite waves, into the mixer](docs/images/board/walk_in.gif)](docs/slides/walk_in.mp4)

**For a first meeting with the parts.** Here is the way of an echo from its jack to the mixer, 24 mm of receiver 1, with the wave drawn on the copper as a field solver finds it there.
Each part does one thing. The **band filter** lets 5.15 to 5.93 GHz pass and turns everything else round, so that a telephone near by does not reach the amplifier. The **first amplifier**
makes the wave 12 times larger with little noise of its own; it stands 12 mm from the jack, because what is lost before it is lost for good. The **balun** (from *balanced* and
*unbalanced*) has one line in and two out: the same wave on both, nearly as large and nearly opposite (within 2.5 dB and 10 degrees by its data sheet; drawn as an ideal one). The **mixer** then works on the difference between the two. The echo, opposite on
them, counts twice; whatever both lines caught alike on their way, from a supply or from a neighbour, cancels. That is the same idea by which the tones later leave the board as pairs.

Two things to see in passing. The wave is 29 mm long, about as long as the picture: at one moment the voltage at the jack and the voltage at the filter are different, and to call them
"the same wire" would be wrong. And its strength hardly changes at the pads, though they are twice as wide as the line. That is no accident, and it is what this section is about.

*Solved from the board's own file with openEMS ([the review](docs/reviews/2026-12-28-field.md)); the chips are joined on with their data sheets' figures, the balun is an ideal one. A real echo here is 3.6 millionths of a volt at its peaks.*

[![The receive jack's line with a diode and a tap on it, and the reflection solved in 3D with the ground whole and cut away](docs/images/board/opening.png)](docs/images/board/opening.png)

Rules have exceptions, and a field solver says how large they should be. Between each receive jack and its filter two small parts hang on the line: a diode that takes static discharges, and the
resistor that lets the calibration signal in. A part's pad is wider than the strip, and over a ground 0.21 mm below, a wider strip is a line of lower impedance: a dip, from which
part of the wave turns back. Solved in 3D with openEMS ([`sim/field/groups.py`](sim/field/groups.py)), 6 % of the echo's power turned back there (a return loss of 11.9 dB),
and 0.49 dB was lost in all.

The cure breaks the rule of section 2 on purpose: layer 2 is cut away under those two pads, 1.95 by 1.42 mm, a fifteenth of a wavelength. The pads then see the next copper down,
three times as far, and are a 50 ohm line again. Return loss 27.9 dB, loss 0.20 dB: **0.3 dB of every echo won back, before the first amplifier, where a decibel lost is a decibel of
sensitivity lost.** Three shapes of the cut were solved beside the whole ground: one under each pad alone gave 17.6 dB, one under both
pads 22.6, and this one, a little longer, 27.9. (All four were solved with the diode the board had then, of 0.13 pF. The one it has since 2026-12-30 is of 0.15 pF: 24.4 dB, and 0.21 dB lost.)
Openings of the same kind lie under most of the other parts that stand in a line.

[![Two loads of 50 ohms while the frequency climbs from 0.1 to 5.8 GHz: in front of two resistors side by side half of the power turns back, in front of a ladder of five almost nothing](docs/images/board/load.gif)](docs/slides/load.mp4)

**And where a line ends?** When neither antenna is to send, a switch leads the transmitter's power into resistors, the dummy load, where it becomes heat. A line of 50 ohms ends quietly in a
resistor of 50 ohms: the wave cannot tell it from more line, and nothing turns back. Two resistors of 100 ohms side by side make 50, so that is what this board had first. At 5.8 GHz they are 8.6 ohms, with 6.6 ohms of a coil in series, and **51 %
of the power turns back**. Every pad is also a capacitor to the ground below it: here that is what pulls the 50 ohms down. And every resistor's body, with the via that takes it to ground, is also a coil of 1.05 nH, which at this frequency
is 38 ohms by itself: that is why smaller pads alone do not mend it (four small resistors side by side still sent 15 % back). The cure is not a better resistor but a gentler end: **a ladder of five small ones, in which the wave loses a part of its power at
every rung**. A fifth of the power reaches the last one, and what turns back there is weakened again on its way out: under 1 % comes back, in the whole band.

No check of this board had asked for it, since at low frequency both are 50 ohms, or near enough. The field solver found it on 2026-12-28, and the check that now looks at every pad on such a line came out of it.

### 4. Three shields, each too small to ring

[![One lid over the whole RF part, seen from above: at 4.2, 5.0 and 6.1 GHz the amplifier's leak fills it from end to end; three small frames ring only above the sweep](docs/images/board/ring.gif)](docs/slides/ring.mp4)

[![The lowest resonance of each shield frame that Laird makes, beside the sweep's band](docs/images/board/cans.png)](docs/images/board/cans.png)

The transmitter and the receivers each stand under a soldered metal frame with a lid, and so does the synthesizer between them. A lid over a circuit is a cavity, and a cavity
resonates: at its lowest resonance half a wave fits along each side, and at that frequency the cover couples together everything under it. One cover over the whole RF part
of this board would resonate at 4.2, 5.0 and 6.1 GHz, with the sweep between the second and the third. A frame of 37 by 34 mm would do it at 5.9 GHz, at the sweep's upper edge.

So there are three. For the transmitter and for the two receivers it is the largest that still resonates clear of the band, 38 by 25 mm at 7.0 GHz; the synthesizer needs less, 26 by 26 mm at 7.9 GHz ([`sim/can_modes.py`](sim/can_modes.py), with the parts inside). The lines pass under the walls through notches 3 mm wide.

[![What is left of a wave after each trip through the amplifier and back through the box: two thirds, one and a half times as much in the cold, more once the filter's echo is added, which is an oscillator; and nearly nothing with absorber under the lid](docs/images/board/threshold.gif)](docs/slides/threshold.mp4)

Ringing above the sweep is only half of what a box must do. The other half was asked last: does the amplifier under it still have gain at that pitch? An amplifier in a box that rings is a laser's recipe. If the
gain, times the share that the box brings back, is more than one, and the wave comes back in step, every trip round adds, and the amplifier oscillates, here at 7 GHz, where nobody looks. Solved in 3D with everything in it, the transmitter's box brings back
1.9 parts in 100 of the power at most, and the amplifier makes them 35 times as strong, or 79 times at −40 °C. So 66 % of a wave's power is left after a trip, and it dies; in the cold it is 148 %, past the threshold, and it grows. The filter behind the amplifier, which at 7 GHz sends part of the wave back, can lift even a warm one to 170 %. The cure is a tenth of
a millimetre of plastic filled with magnetic powder, stuck under the lid. It eats the ringing, 0.9 % is left at worst, and the board stays as it is ([the solve](docs/reviews/2026-12-28-field.md), section 3.5).

**What is not known here is what the shields are worth.** By the usual rule for a slot, the two walls between transmitter and receivers give some 38 dB; only the bench can say.
It is one of the first things the first board will be asked ([docs/BRINGUP.md](docs/BRINGUP.md), step 8).

### 5. Eight watts on a playing card

[![The board's temperature, stacked on the digitizer, without and with the aluminium plate behind it](docs/images/board/heat.png)](docs/images/board/heat.png)

At 250 mW sent the head turns 8.4 W into heat, and 2.8 W of that in the power amplifier, one small chip. It is a linear amplifier, whose heat falls little when it sends less:
2.3 W at 100 mW. Its maker gives 170 °C inside as the limit for a long life.

Alone on a bench with a fan, both faces of the board give heat to the air. In the pod the digitizer stands 11 mm behind the head, and the back has little air: the amplifier
comes to 174 °C ([`sim/plate.py`](sim/plate.py), the board as a sheet that conducts, each chip a source). So the back under the amplifier and the regulators is flat ground with no
parts, and a plate of aluminium 2 mm thick lies against it on a thermal pad. The plate runs out past the board's west edge into a wing in the air, by which 1.7 W leave: 148 °C.

- **The amplifier is the part most open to question.** It was taken over from the radar this one follows, and a first-principles review found no reason of our own for a linear one:
  a sweep has one size and could use an amplifier that saturates and wastes less. It stays for the first build and is marked for the next revision.
- **The largest unknown is the air.** With the propellers' wash through the gap between the boards the model gives 135 °C; in still air nothing saves it, plate or no plate. Hence a rule
  for the bench: never without a fan.

### 6. Written by scripts, checked by scripts

[![The board's making, from circuit to order, with the check under each step and the proof of each check](docs/images/board/gates.png)](docs/images/board/gates.png)

Nobody drew this board. The circuit is a Python file that names every part, pin and net, with the pins taken from the data sheets. Other scripts draw the 12 sheets of the
schematic from it, place the parts, lay every 50 ohm line by a plan, hand the rest to a router, and write the files a factory is sent: some 9,200 lines in 34 files for the head.
A change is made in a script, and everything after it is made again, in one to two minutes.

That makes checking cheap, and the checks are where the work went. Both boards pass 38 gates, 22 of them the head's: the design rules, the ground under every line, what etching and
solder mask do at the factory's tolerances, the voltage lost in each supply, the heat, and at the end the order's own files read back against the circuit, as a tester would
see the finished board.

**A check that has never failed has shown nothing.** So the main ones are proved: a fault is planted in a copy (a track cut, two pins exchanged, a part a quarter turn round) and the
check must find it. The first time that was tried on the circuit's own check, eight of ten faults passed unseen. And reviewers that had seen none of the design, other AI
models with the order's files and nothing else, found one fault that every gate had passed: a regulator a quarter turn off its pads in the placement file. Finds of that kind became new gates.

For anyone who builds instruments, this may be the part that carries furthest: the board is the output of a program, the program can be read, and what was not checked is written down
([head/docs/GATES.md](head/docs/GATES.md), [docs/reviews/](docs/reviews/)).

## For radio astronomers and for quantum physicists

Most of this radar is something you already own under another name. (What people ask after the talk, from "does it work?" to "would squeezed light help?", has [short answers of its own](docs/QUESTIONS.md).)

[![Three rows of the same blocks: this radar, a radio telescope of many dishes, and the readout of a superconducting qubit, each with an oscillator, what the wave meets, a first amplifier, mixers, a sum, and what the phase says](docs/images/circuit/three.png)](docs/images/circuit/three.png)

*The two lower rows are outlines, after [Hunter and Napier's review of receivers in radio interferometry](https://arxiv.org/abs/1609.09376) and [Krantz and others' guide to superconducting qubits](https://arxiv.org/abs/1904.06560).*

In these three a weak wave is amplified before anything else is done to it, multiplied by an oscillator that both arms share, turned back in phase and added. They differ in what is added: a flight's places one after another,
the products of pairs of dishes, all at once, or the length of one pulse. And in how cold the first amplifier has to be: as cold as what it looks at. The ground is at 290 K, so this one stays warm.

The numbers below are worked out with the rest ([`tutorial/circuit_numbers.py`](tutorial/circuit_numbers.py)).

**From radio astronomy**

- **It is aperture synthesis with the roles turned.** You synthesize an aperture from antennas that exist at the same time; this radar from one antenna at 3636 places, one after another.
  Because it lights the scene itself, the phase is counted there and back, and an aperture of length L resolves λR/2L, twice as fine as the same aperture would passively.
- **The scene is deep in the near field of the aperture.** For 40 m of track, with the phase counted there and back, the far field begins at 124 km, and the farm is 300 m away. So there is no single Fourier transform from
  what was recorded to the image: the sum is done spot by spot, each with its own curved phase ([step 6](#6-adding-up-with-the-phase)). It is a cousin of your w-term: a curvature that one flat Fourier transform cannot hold.
- **Autofocus is self-calibration.** Both find one unknown phase for each element from the scene itself: there for each antenna, here for each sweep, since the drone was not quite where it was thought to be.
- **The integration is coherent.** A radiometer gains as the square root of the number of samples. Here the signal has a known phase, so 3636 sweeps give 36 dB, the whole factor
  ([a film of both, on the same samples](#8-the-whole-chain-tried-before-it-is-built)).
- **The receiver in your units**: a noise figure of 2.9 dB is a receiver temperature of 280 K. The antenna looks at ground at 290 K, so the system is at 570 K, and a receiver with no noise at all
  would win 2.9 dB at most. Cooling is not where the decibels are: at 250 mW the transmitter's leakage alone adds 0.9 dB ([section 5 of the second tutorial](#5-an-interferometer-with-unequal-arms)), as much as the first amplifier.
- **Polarimetry** is the 2 by 2 scattering matrix, with phases, where yours is usually the Stokes parameters of what arrives. And you will know the interference: it shares its band with wireless networks,
  finds them [much as you do](#8-the-whole-chain-tried-before-it-is-built), and writes down the power round about its band as a monitor.

**From quantum optics and circuit QED**

- **It is homodyne detection with the transmitted wave as local oscillator**, homodyne as radio people say it: the oscillator is at the signal's own frequency. Since both quadratures are taken at once, you would call it double homodyne. And because that wave is swept, it is the microwave twin of swept-source optical coherence tomography:
  delay becomes beat frequency, and a Fourier transform is the depth scan.
- **Each receiver's pair of mixers measures both quadratures**, as a readout chain for a superconducting qubit does, and for the same reason one generator feeds both the outgoing tone and the mixers: phase noise
  that is common to the two arms cancels, by 4 sin²(πfτ), as long as their delays differ little.
- **It is nowhere near the quantum limit, and need not be.** At 5.8 GHz and 290 K a mode holds about 1000 thermal photons. The echo of a 30 cm reflector at 300 m brings 33 million photons in one sweep.
- **The image is a sum over paths.** For each spot on the ground the echoes of every sweep are added with the phase that spot would have given. Where something stands, the phase is stationary and the arrows line up;
  everywhere else they curl up ([the animation in step 6](#6-adding-up-with-the-phase)).

**For building instruments of your own**, three habits of this project carry over whatever the instrument is: the board is the output of a program, so a change is made in one place and everything after it is made again;
the main checks have been shown to catch planted faults; and copper that matters is solved as fields in the shape it has on the board, not as a symbol.
A fourth is older than all of them: **what you cannot know, arrange to cancel.** To learn what 10 GHz loses on this board's laminate, you must plug something in, and the plugs lose about as much as the line. So the same plugs are
measured on two lengths of the same line, and one matrix is undone with the other: what is left is line alone. Low-temperature laboratories do the same at the cold end of a dilution refrigerator, to take the wiring out of what they
measure of a qubit chip or an amplifier. Here it is a small bare board of its own ([docs/XBAND.md](docs/XBAND.md#the-coupon)).

[![Four lines on one board, and how two of them give the line without its jacks](docs/images/xband/coupon.png)](docs/images/xband/coupon.png)

The lessons that carry from board to board are kept in [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design).

## The radar as a thing

Two boards, stacked on one connector with no cable between them. **The head** holds everything that belongs to the band, so another band is
another head. **The digitizer** holds everything that does not. One clock, the head's, makes the sweep, samples the echoes and counts the
satellites' second. Nothing the aircraft needs in order to fly passes through either.

| the head on the digitizer on a Raspberry Pi 5 | the same drawn apart, seen from underneath |
|---|---|
| [![The three boards on each other](docs/images/stack_above.png)](docs/images/stack_above.png) | [![The three boards drawn apart](docs/images/stack_apart.png)](docs/images/stack_apart.png) |

*The head and the digitizer are drawn from their finished board files, the Raspberry Pi from its maker's dimensions. The digitizer hangs with its parts downward, which also puts its own ground between its switching converters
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
| Weakest ground seen at 1 km, 250 mW | under the ground's own echo, about -25 dB (estimate) | -38 dB with antennas of 14 dBi; the panels as solved give 13.9 (H) and 13.4 (V) before the copper's own loss, so up to 1.8 dB less with it. Reckoned with the panels 50 dB apart, as the plan asks; at the 57 dB computed the receiver is 2.5 dB quieter | TBD | [`system_budget.py`](sim/system_budget.py) |
| Power at the antenna jack | 100 to 250 mW at first | 0.4 mW to 0.6 W, in steps of 0.25 dB | TBD | [`level_plan.py`](sim/level_plan.py) |
| Receiver noise figure | | 2.9 dB; 3.8 beside strong leakage | TBD | the same |
| Receiver gain, jack to connector | | 54.8 dB | TBD | [docs/SYSTEM.md](docs/SYSTEM.md) |
| Error of the sweep | | 0.03 kHz rms; false echoes 77 dB down at 300 m | TBD | [`pll_sweep.py`](sim/pll_sweep.py) |
| Phase noise, 100 kHz from the carrier | | -103 dBc/Hz | TBD | the same |
| Fastest flight, two polarizations | 5 m/s | 9.3 m/s: by a stricter rule than the 43 mm of [the first tutorial](#how-a-flight-becomes-an-image), an echo every 20 mm of each polarization | TBD | [`system_budget.py`](sim/system_budget.py) |
| Data to the recorder | | 25.7 MB/s, as the FPGA packs it | 25.7 MB/s from a development board over Ethernet, nothing dropped; no head yet | [gateware/](gateware/README.md#the-digitizers-gateware) |
| Power from the battery, 4S to 6S | | 14 W, 20 at most, without the recorder | TBD | [`digitizer_power.py`](sim/digitizer_power.py) |
| Size of the head | | 100 by 58 mm, six layers, 339 parts | | [docs/LAYOUT.md](docs/LAYOUT.md), [`circuit.py`](head/gen/circuit.py) |
| Leakage from the sending antennas into the receiving ones | 56 dB down at 250 mW | 57 dB from V to V with the fence between them and the pod round them, 55.5 with the aircraft too, 63 or more the other ways | TBD | [`antenna/PANEL_NUMBERS.md`](antenna/PANEL_NUMBERS.md) |
| Size of the digitizer | | 100 by 66 mm, six layers, 437 parts | | [docs/DIGITIZER.md](docs/DIGITIZER.md) |
| Mass in the air, all of it | 350 g for a 7-inch aircraft; no limit that matters on a large one | 513 g, half of it from estimates | TBD | [docs/MECHANICS.md](docs/MECHANICS.md) |
| Cost of a first system | a few thousand dollars | $2,700 to $3,200 (estimate), of which five of each board, two of them assembled: heads $1,050, digitizers $965 | | [PLAN.md](PLAN.md), section 12 |

## A look inside

![A simulated scene focused with the track known, with the track wrong by 1 cm, and mended by autofocus](docs/images/torchbp_sim.png)

**What it should see.** Simulated samples of three corner reflectors and the letters SAR, 300 m away, focused with Henrik Forstén's
[torchbp](https://github.com/Ttl/torchbp). In the middle the drone was 1 cm rms from where it was believed to be, which is satellite
positioning at its best. On the right, autofocus has found most of that error from the echoes alone.
([`sim/torchbp_check.py`](sim/torchbp_check.py))

[![Schematic of the first receiver](docs/images/sheets/c_receiver_1.png)](docs/DroneSAR-C_schematic.pdf)

**One of the two receivers, as its schematic sheet.** Filter, one low-noise amplifier, and a mixer whose oscillator is the sweep being sent, so that an echo comes
out as a tone. **Every sheet of both boards can be read without a data sheet beside it**: a dashed frame round each part of the circuit says what it does, blue boxes say why
it is done this way, yellow ones what a part is and what its values were chosen for, green ones what a probe should find on the wire, red ones what breaks if it is ignored.
The second page of each explains the board in nine steps. [The head's whole schematic, 12 pages](docs/DroneSAR-C_schematic.pdf), and [the digitizer's, 14](docs/DroneSAR-D_schematic.pdf); [each sheet as a picture for a slide](docs/SLIDES.md#the-schematics-sheet-by-sheet).

[![One antenna patch with its two slots and feed lines](docs/images/antenna_element.png)](docs/images/antenna_element.png)

**One antenna patch, two polarizations**, solved in 3D with openEMS. Each slot in the ground feeds one polarization; in the T they form, almost nothing couples from one to the other: 44 dB or better. Four of them make a panel. ([docs/ANTENNA.md](docs/ANTENNA.md))

## Where it stands

| | |
|---|---|
| **DroneSAR-C**, the RF head | schematic, board and order files made; next is the order, then [the bench, step by step](docs/BRINGUP.md) |
| **Its controller and driver** | in Verilog and Python, tested against models of the head's chips, and in a real FPGA without a head ([gateware/](gateware/README.md)) |
| **DroneSAR-D**, the digitizer | schematic, board and order files made ([docs/DIGITIZER.md](docs/DIGITIZER.md)) |
| **Its FPGA's design** | written; its core has streamed 25.7 MB/s from a real FPGA over real Ethernet, the rest is simulated ([gateware/](gateware/README.md#the-digitizers-gateware)) |
| **The recorder** | a Raspberry Pi 5 wrote ten minutes of the full stream to its memory card without losing a packet, the digitizer played by a program ([firmware/](firmware/README.md#a-raspberry-pi-needs-no-drive)) |
| **Antennas** | a panel of four patches, solved alone and as a pair in the pod; its order files made, the first two panels to be a trial ([docs/ANTENNA.md](docs/ANTENNA.md)) |
| **DroneSAR-X**, a head for 10 GHz | a plan and candidate parts ([docs/XBAND.md](docs/XBAND.md)); a trial antenna and a coupon that measures its board material, both solved, with order files |
| **The pod** that carries it all | drawn, checked for clashes, not printed ([docs/MECHANICS.md](docs/MECHANICS.md)) |
| **Flight** | first on a Tarot X6, once it works on the bench and on the ground: [six outings, from listening only to a picture on a map](docs/FIRST_FLIGHT.md) |

## Find your way

| to | read |
|---|---|
| learn how a synthetic aperture radar works | [the tutorials above](#three-tutorials) |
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
[docs/reference/REGULATORY.md](docs/reference/REGULATORY.md) has the position and its sources. Work on the bench goes into cables and loads. Over
the air it says who it is: it stops sweeping, stands still at 5787.5 MHz and spells its operator's call sign in Morse, as the rules ask of every amateur station. If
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
