# Every assumption tried once more, from the concept to the copper: 2026-12-28 and 29

Jason, Prompt 40: "Do simulations and optimizations and checks of all assumptions, from the conceptual level, through the circuit and component choices, down to the layout and 3D electromagnetic simulation." This page says
what was asked, what it changed, and where the reports are. **Everything is computed. No board exists, and nothing here has been measured.**

## The reports

| level | what was tried | report |
|---|---|---|
| the whole chain | a recording written as the recorder writes it, from a farm, through every stage as designed, read back and made into an image; eight cases of distance, power and isolation | [chain](2026-12-28-chain.md), [`processing/`](../../processing/README.md) |
| the drone's path | a flight in wind; the path from the satellite receiver and the motion sensor; the path found in the echoes; then all of it again from nothing but the recording's own records | [`processing/README.md`](../../processing/README.md#from-a-recordings-own-records) |
| other people's radio | Wi-Fi as over a suburb and over a campus, and our own computers' clocks, put into the recording; found, and weighed out of it | [`processing/README.md`](../../processing/README.md#somebody-elses-radio) |
| the circuit | every part at its data sheet's limits, -40 to +85 C, both ends of the sweep; 400 to 1000 boards drawn at random | [circuit](2026-12-28-circuit.md) |
| the head's copper | the 5.8 GHz lines as laid, with their pads, in windows, solved in 3D; then each shield whole, with its cover on | [field](2026-12-28-field.md) |
| the antennas | the panels with the pod, the leads and the aircraft round them; what the boards' makers do not promise | [antenna](2026-12-28-antenna.md) |
| the promises | every sentence of the plan and the interface that says "the firmware does", held against the code | below, "Promised and not there" |
| the words | the three tutorials, read by somebody new to them; then every sentence of them, and every box on both schematics, held against its source by readers who had not written it | [tutorials](2026-12-28-tutorials.md); below, "What the words had wrong" |

## What changed because of it

**The head** (made again, with its order files):
- R501, 115 to 91 ohm. The loop often starts with the oscillator at the top of its range, and there 13 boards of 100 would have given the synthesizer too little of it to count: whether such a board
  locks would have hung on how it was switched on.
- The harmonic filter's two end lands: the ground under them is open, and three vias stand between. They sent back so much at 5.8 GHz that the amplifier saw 8 dB of return loss; it sees 17.
- The dummy load: a ladder of five resistors for two. Two of 0402 that make 50 ohms at DC send half of a 5.8 GHz wave back.
- A gate that asks every pad on an RF line for its capacitance (number 36), so that the next one is found in seconds.

**The transmitter's shield**: a piece of absorber sheet inside its cover, and a step in the bring-up. The box under the cover rings at 7.0 GHz, where the power amplifier still has 16 dB of gain, and its own output came back
to it somewhere between 13 dB short of making an oscillator and 6 dB over. With the sheet it is 21 dB short at worst. No copper changes ([field](2026-12-28-field.md), section 3.5). The receivers' cover gets a piece too; the synthesizer's needs none.

**The controller**: the least attenuation that a host may ask for is a number of each board's own, behind a key, and 14 dB after every reset. The amplifier's gain differs by 6.5 dB from part to part.

**The digitizer's gateware**: the motion sensor's "data ready" line is taken by its level too. It stays up until it is read, and a recording that began with it up would have held no motion record.

**The processing**: a cleaner for other people's transmitters, and a report on a recording in which nothing was sent (`processing/interference.py`). Wi-Fi was the plan's largest known risk to the image near houses; in the simulation a suburb's 5.2 dB of extra
noise become 0.2 (0.6 with channels of 80 MHz) and a campus's 12.5 become 2.9. The digitizer's bring-up has a step for our own computers' clocks, which nobody had asked about: ten tones of 0.2 pW at the jack would cost 3 dB.

**The pod**: the printed arm stands 2 mm off the panel's feed lines and clear of a jack that it had overlapped; the fence between the panels reaches 35 mm in front of them, not 20.

**The antenna's patch board**: no solder mask within 5 mm of a patch.

## What would have spoiled the first flight

None of these is a wrong part or a wrong track, and none would have shown on the bench before somebody looked for it. They were found by writing the first flight's own script and by carrying one
recording from end to end:

1. The motion sensor's records would have been missing altogether (above).
2. The reader would have thrown every real sweep away: it expected the "sent" mark in all 21 packets of a sweep, and the hardware clears it in the last.
3. The satellite receiver's raw data, which the path to centimetres rests on, are off in its default settings, and its default serial rate cannot carry them. `firmware/dronesar_rec/gnss.py` sets both.
4. A receiver's record with every second message lost was called complete.
5. The motion sensor's axes had been taken as if the board lay face up. It hangs face down.

## Promised and not there

Writing [the way from the bench to the first image](../FIRST_FLIGHT.md) step by step, with the command for each step, showed five things that the documents spoke of as done and no code did. A gate cannot see these: every test passed, because nobody had written the test either.

1. **The call sign.** The plan and the rules page both said that the firmware sends it in Morse, as 47 CFR 97.119 asks. Nothing did, and the controller could not have: it lets the amplifier on only inside a sweep. It has a register for a standing carrier now, which the
   bring-up's steps 7 and 8 also needed without anybody having noticed ([the controller's page](../../gateware/README.md#a-carrier-that-stands-still-the-call-sign-and-the-bench)). Tried on a real FPGA the same morning, without a head.
2. **The head's thermometer, power detector and memory.** All three are on the board and were read by nobody. Now the board's own power limits stand in its memory, and the sweeps stop at 85 C beside the amplifier ([the firmware's page](../../firmware/README.md#what-the-head-says-of-itself)).
3. **From RTKLIB to the track.** "Its answer, brought to the picture's axes": by whom? RTKLIB counts GPS time and the recording UTC, 18 s and 90 m of track apart, and nothing afterwards would have complained. `processing/fixes.py` does it, and holds the answer against what the receiver itself
   wrote into the recording.

4. **The quick look.** The plan gives the recorder one; there was none, and the first look at a flight would have been at home, after RTKLIB. `processing/quicklook.py` says in the field whether the ground is there, how the noise compares with the computed noise, and by how many degrees the
   nose was off. Writing it taught two things: noise must not be read from "quiet distances", since real ground leaves none (it is read from the edge of the Doppler band, where no echo can be); and the planted noise of its first test was white, which no receiver of ours makes: the program
   was right to call it strange.

5. **"The reflectors are points, where they were put."** That was the condition for going on to the next outing, and nothing measured it. `processing/reflectors.py` does: place, width, sidelobes, and the strength against the radar equation. On the made flight, from latitude and longitude to the last number, the three lie
   within 4 cm of their places, 3 % of the width that the band and the track allow, and 0.2 dB of the equation.

The plan also spoke of the autopilot's log over MAVLink and of a mission that starts the recording. Neither is written, neither is needed for a picture, and the plan says so now.

## What the words had wrong

Jason asked for schematics that say in boxes what each section does and why. A box states a fact, and no check of a netlist reads it. So two fresh readers held some 245 boxes against the data sheets, the scripts and the
code, and two more did the same with the three tutorials, their pictures and films. About 40 boxes and 47 sentences were wrong or said more than their source does; all are mended. No part, value or track was wrong. The ones worth knowing:

- **The sweep climbs in 50,000 steps of 5.3 kHz every 20 ns.** The tutorial, its film and the simulation had 100,000 of 2.65 every 10, one step for each phase comparison, and the script that checks the tutorial's numbers agreed, because it assumed the same. The synthesizer's registers, as our own driver writes them, say 20 ns. The
  sweep's error with the true steps is the same to every digit that the report gives (`sim/pll_sweep.py`).
- **Echoes do not add up because the sweeps start alike**, but because each is compared with the very wave that was sent; a start that differs cancels.
- **The two waves behind a balun are nearly opposite, not exactly** (2.5 dB and 10 degrees by its data sheet), and the picture that shows them alike says now that it is drawn ideal.
- **Not every check of the boards has caught a planted fault**: the ten main ones have.

## What is still open, in the order of what it could cost

| | why it is open | what settles it |
|---|---|---|
| how well the two panels are parted | 55.5 dB as solved with the aircraft, 56 asked at 250 mW; materials are estimates | the network analyzer on the first pod. If it says less: a whole sheet of metal, 90 by 98 mm, on each side (4 dB in the solver; foil on the small printed plates does nothing or harm), or 100 mW, which asks 52 dB |
| the antenna's frequency | the solver was 0.8 % low against one measured antenna and did not reproduce another | two trial panels, a micrometer, shims |
| how bright real ground is | the grass was the plan's own estimate until this night, -15 dB over the sine of the grazing angle. Published averages for farmland agree with it to 1 to 3 dB (`sim/system_budget.py` says which), and one field differs from another by 5. Flat bare land is 5 dB darker: at 300 m the picture has 35 dB of room for that, at 1 km 19 | the first image |
| how much Wi-Fi and how many of our own clocks the receivers hear | the two cases that were tried are made from others' measurements; nobody has listened over the field, or beside this Raspberry Pi | the digitizer's bring-up, step 9, and a flight that only listens |
| the path | good to 1 mm in the simulated flight with a base station, 6 without; propellers' shaking of the motion sensor is a guess | a flight with two or three corner reflectors in the scene, everything recorded raw |
| four parts of which few are left in stock | [`tools/consign.py`](../../tools/consign.py) counts them | buying them ahead of the order |
