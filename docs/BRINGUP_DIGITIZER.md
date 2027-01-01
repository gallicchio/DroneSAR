# The first digitizer on the bench

As [BRINGUP.md](BRINGUP.md) is for the head: each step trusts only what the step before has shown. The numbers are computed (`sim/digitizer_power.py`,
`sim/digitizer_frontend.py`, `sim/digitizer_supply_drop.py`) or from data sheets. **Nothing here is measured yet**: write what you find beside them.
**The head stays off this board until step 8.** Its gateware is written and simulated ([`gateware/`](../gateware/README.md#the-digitizers-gateware)); this board will be the first to run all of it. `gateware/build.sh digi_top` makes the bit file, and from step 4 on `firmware/dronesar_rec/digitizer.py` does what is asked here: `rails()`, `battery()`, `temperature()`, `bench(True)`, `converters()`, `eye()`, `head(True)`.

## Five ways to break it

| do not | because |
|---|---|
| start on a flight pack | a pack gives hundreds of amperes into a short, and F1 can break 50. Begin on a bench supply at 12 V with its limit at 0.3 A, and raise the limit with the steps: 0.5 A from step 3 on (0.28 A usual, 0.45 at most, computed), 0.8 for step 7's 10 ohm load, 3 for its trip and with the head on |
| drive J7, J8 or the head's connector while the board is off | the balls behind J7 and J8 are not made to be driven without supply (rule 10 of [DIGITIZER.md](DIGITIZER.md)). Those behind J2 are, but its clock pair goes to U20, which is not |
| expect the USB cable to power it | it does not. The USB chip runs from the board's own 3.3 V, so programming needs the battery input too |
| touch pin 40 of J2, or let a probe slip there | it is the battery, live whenever the battery is, with the head's 6 V beside it. F2 opens on a short and comes back when it is cold |
| fly it on a lead without a fuse at the pack | F1 protects the board, not the lead |

## The first flight pack

Not before step 7 has passed on the bench supply. **A pack pushed on to the XT60 fills 100 uF through Q1's diode in some 20 microseconds: 70 to 145 A computed for likely leads** (`sim/plug_in.py`), and it sparks.
Q1 is chosen for 200 A in pulses since 2026-12-26, the fuse sees a tenth to a quarter of what melts it, and nothing behind Q1 passes 34 V in the worst corner, where the weakest part, Q1, is good for 60 (until 2026-12-29 it was the monitor U8, 40). An anti-spark XT60 (one with a resistor on its
first contact) takes the spark away and spares the plug's gold: worth having on the aircraft, not needed by the board.

## Before power

Ohms from each test point to TP9 (ground), black lead on ground. Write down all eight. A supply that reads under 1 ohm waits until you know why; the 1.1 V may read a few ohms, since the
FPGA's core is on it. XT60: the minus pin to TP9 is 0 ohm, the plus pin is not. **Look at every chip's pin 1, at D1's and D2's bars and at C101's stripe.**

## Steps

**1. The battery input alone.** 12.0 V, limit 0.3 A. Raise it slowly from 8 V: the board starts near 9.8 V (8.6 to 11.1 by the data sheet's limits) and stops near 8.8 on the way down.
Turned round (limit 0.1 A), nothing: no current at all.

**2. The supplies**, no head, FPGA empty:

| point | volts | if not |
|---|---|---|
| TP1 V6 | 6.12, 6.0 to 6.25 | R113, R114, D2 the right way round |
| TP3 3V3 | 3.3, 3.2 to 3.4 | the coil L2, R205, R206 |
| TP4 1V1 | 1.10, 1.07 to 1.13 | L3. **Measure it at the FPGA too** (C1001): more than 20 mV less there is copper |
| TP5, TP6 | 1.80 | U4, U5 |
| TP7 2V5 | 2.5 | U6 |
| TP8 1V0 | 1.0 | the Ethernet chip's own converter, L40 |
| TP2 V6H | **0** | HEAD_EN has to rest low |

**Wait a tenth of a second or more between off and on**: the Ethernet chip's sheet asks for it (rtl8211f, Rt2 and its note 2).
On the oscilloscope: V6, 3V3 and 1V1 rise once and without a step back, 3V3 in about 5 ms; **2V5 rises no faster than 30 mV in a microsecond**, which is what the FPGA's sheet allows. Then 16.8 V and 25.2 V, with the same
readings.

**3. JTAG.** With USB, then with J7 and the USB cable pulled out (or pin 6 of J7 grounded: it holds the USB chip in reset, which would otherwise drive the same wires): the FPGA answers with its number (`openFPGALoader --detect`): 0x41112043, the LFE5U-45F's; 0x41111043 is an LFE5U-25F, for which our bit file is not. Load a design that blinks into the FPGA, then into the memory, and take the power away: it has to come back by itself.

**4. Every supply read by the board itself**: the three monitors at 0x40, 0x48 and 0x49, against a voltmeter. The battery's current against the bench supply's display.

**5. The clocks to the converters.** First with the board's own 50 MHz, which the FPGA makes: `bench(True)`. There is no jack for another, and the head comes in step 8. **Before anything else look at pin 4 of U1 (RT/CLK) with a short ground lead**: the first pulse may
reach 3.57 V by computation, where 3.6 is the limit, and that rests on a guess of the pin's capacitance (2 to 6 pF). Over 3.6 V or under 2.1 at its top: stop. A smaller C118 moves both ends down alike (15 pF, computed: 2.08 V at the least, 3.52 at the most), so there is no value that gives room at both; measure before you change. Then the enables of U2 and U3: low under 0.4 V, high over 1.1.
The three switching nodes stand still against the 50 MHz.

**6. The echoes' path without a head.** `DRV_EN` high after the supplies. No input: noise as `sim/digitizer_frontend.py` prints it, and no line over it between 150 kHz and 3.6 MHz. If there is one, find its owner:
500 kHz is U1, 1 MHz U2 or U3, **anything else first the Ethernet chip's own converter**, whose frequency its data sheet does not say and which follows no clock of ours (on ECP5-2ADC-2DAC a free line of unknown owner stood at 586 kHz, 103 dB under full scale: [gateware/README.md](../gateware/README.md)). Then a sine of 1 MHz into each pair, 1 V peak to
peak: the four channels alike to 0.1 dB and 1 degree. **One pair at a time, and look at the other three while you do**: a swapped pair of channels, or two that are joined, looks right when all four carry the same sine.

**7. The head's switch, still without the head.** 10 ohm, 10 W between V6H and ground. `HEAD_EN` high: V6H rises in 10 to 27 ms. A second resistor to 3 A: the switch opens and `HEAD_FLT` goes low. Then once, with the load at
100 ohm: lift V6 from a bench supply through a diode to 7 V. The switch opens near 6.6 V. **Typically it does not close again by itself, and raises no flag; `HEAD_EN` low and high has to bring it back.** The data sheet does not promise it, so this is the time to see it.

**8. The head on it.** Ohms first, as [BRINGUP.md](BRINGUP.md) says for its header, and both transmit jacks in 50 ohm. `HEAD_EN`, 30 ms, then the lines. From here it is the head's own list, with this board in the controller's place.

**9. Does its own computer blind it?** The Raspberry Pi, the Ethernet and this board's clocks stand a hand's breadth from the receivers, and a steady tone of 0.2 pW (-97 dBm) at a receive jack, inside 5655 to 5920 MHz, already
adds 0.4 dB to the image's noise; ten of them, 3 dB. No spectrum analyzer is needed: the radar is a better one. Everything in its place in the pod, panels connected, nothing sent (`fly` sends into the dummy load
unless told otherwise): `python3 -m dronesar_rec.fly ADDRESS FILE --seconds 5` from `firmware/`, then `python3 processing/interference.py look FILE`. It lists every steady tone with its frequency and its strength at the jack,
everybody who comes and goes, and what all of them together would cost an image. (Of a long recording give it a few seconds, `between=SEC,SEC`, in seconds of the UTC day.) Then once more with 50 ohm on both receive jacks: what is still there comes in on the boards, what is gone came in by the panels.
**A tone that moves when the Raspberry Pi is unplugged is the Raspberry Pi's**: ferrite on its lead, then a sheet of metal between it and the head. The same two lines, flown once over the field before the first
transmission, are the listen-only flight that says how much Wi-Fi there is.

**10. The three witnesses of the path, on the bench.** `python3 -m dronesar_rec.fly ADDRESS FILE --seconds 60` (from `firmware/`): everything in a flight's order, into the dummy load. Its last lines say whether time pulses, motion records and raw measurements are all there.
- **The motion sensor's axes.** The pod level and at rest reads +9.8 m/s² along z (`processing/track.py`'s `records`; the board hangs face down, so the sensor itself reads -1 g). Nose down: x goes negative. The side with the antennas down: y goes negative. Any other answer: `motion.TO_POD` is wrong, before any flight.
- **The GNSS receiver.** `python3 -m dronesar_rec.gnss FILE OUT.ubx`: ten epochs a second, none missing. No raw measurements at all: the module refused the message with its settings, which it does as a whole when its firmware does not know one of the keys (they are from HPG 1.32): ask it for its version with u-center.
- Then the same on the aircraft with the propellers turning, held down: how much louder is the motion sensor than its sheet? `processing/flight.py` assumes three times, and still gives 1.2 mm with ten.

**11. The satellites, before the pod flies.** The boards' 25 MHz crystals have a harmonic at 1575.0 MHz, 0.42 MHz from the GPS L1 carrier (the 63rd), and the head's 50 MHz one at 1600, inside GLONASS's band (the 32nd). GNSS module and
antenna in their places on the aircraft, open sky, ten minutes each: signal strength (C/N0) of every satellite with the pod off, with it on, and with it transmitting into its loads. A loss of 1 to 2 dB is nothing. **5 dB or
more on GPS L1 alone is the crystals**: move the antenna up and away first, then copper foil under it, then the lead's ferrite. Nothing on the boards was shown to do this; it is the one meeting of our clocks with a receiver
that the flight depends on.

After that: [from the bench to the first image](FIRST_FLIGHT.md).

## What each reading decides

- 1V1 lower at the FPGA than at TP4 by more than 20 mV, or the 3.57 V of step 5 too high: change the board before a second one is built.
- A line in the band that belongs to the Ethernet chip: record over USB or into the Raspberry Pi with that chip's converter replaced, or keep it and see whether the average sweep takes it out. It is not locked, so it will not.
- The current from 12.0 V: 0.3 to 0.5 A without the head, 1.1 with it at 250 mW. More: something is warm, and a thermal camera finds it.
