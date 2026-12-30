# The first head on the bench

What to do with the first DroneSAR-C, in an order in which each step only trusts what the step before has shown. Each has what to expect, and what it
means if something else comes. Expected values are computed (`sim/level_plan.py`, `sim/pll_sweep.py`, `sim/supply_drop.py`, `sim/thermal.py`) or typical values from data
sheets. **Nothing here is measured yet**: write what you find beside them.

**Nothing radiates.** Every jack goes into a cable, an attenuator or a load. That needs no licence; an antenna does ([PLAN.md](../PLAN.md) section 9).

## Four ways to break it

| do not | because |
|---|---|
| switch the amplifier on with a transmit jack open | it has no isolator. A 50 ohm load on both transmit jacks, always |
| join a transmit jack to a receive jack without 40 dB between them | the receive jack takes -10 dBm at most: 19.6 dB of gain stand before a mixer that takes 15. The transmitter gives up to 28 |
| power the head through loose leads or a ribbon without looking where pins 1 and 40 are, or from a battery through either | the header has no shroud; its four corner pins are numbered on both faces, its names are on the back. One column off joins V12 to V6 (its suppressor D1 and both 5 V regulators) and shorts V6 to ground; turned round, V12 stands on I1P's 536 ohm resistor, a sixteenth of a watt: 0.27 W at 12 V, 1.2 W at 25 V. **Before power, from the far end of the leads: V12's to TP2 100 ohm (R4003), V6's to TP1 0, ground's to a jack's shell 0** (the mounting holes are not plated). All three together are true of the right way only. A bench supply's limits (1.2 A, 50 mA) make the mistake mild; a battery has none. In the stack the standoffs prevent it |
| run the board for more than a few minutes without a fan, amplifier on or off | with the amplifier on, its junction passes the maker's 170 C in still air (200 C computed at 250 mW with 40 C air); with it off the board still makes 5 W and settles near 83 C, 128 C in the low-noise amplifiers |

**Write the first and the last on the transmitter's cover** (a label: "50 ohm on BOTH TX jacks. Fan."). The board says them on its back only, and the back is down.

The spectrum analyzer wants its own 30 dB attenuator, good for 1 W, on the transmit side.

## What is needed

- Two supplies: 6.0 V with its limit at 1.2 A to begin with, 12 V with its limit at 50 mA (the pin takes 10.5 to 26 V: in flight it is the battery). A fan.
- Any 3.3 V board that can shift bits on the header's control lines ([HEAD_INTERFACE.md](HEAD_INTERFACE.md) has pins and rules).
  **One is prepared**: [`gateware/`](../gateware/README.md) has a design for ECP5-2ADC-2DAC rev A that keeps the amplifier's and the
  synthesizer's rules in logic, and a Python driver for it (`firmware/dronesar_head`). Both are simulated against models of the
  head's chips and have never met a board: the first hour with them is a bring-up of its own. They do steps 4 to 7's bit shifting
  (`check_wires`, `tune`, `program`, `start`); the I2C of step 2 they do not do yet.
- The spectrum analyzer (to 7 GHz), an oscilloscope of 100 MHz or more, the VNA (to 6 GHz).
- A signal at 5.8 GHz a megahertz from the oscillator's: the X310 with a UBX board, whose clock is not the head's.
- A sheet of magnetic absorber with adhesive (KEMET EFG3(01)-80X80T0800, 0.1 mm) for the covers of the transmitter and the receivers: step 8.
- Two 50 ohm loads, attenuators of 30, 20 and 10 dB, two MMCX cables (straight plugs under 6 mm thick: J7 to J10 stand 6.3 mm apart), 20 to 30 m of low-loss coax.

## The steps

**0. Before power.** The board comes without its four edge jacks, its header and its shield frames: those are yours to solder
(`hand_solder.csv` in the release). Jacks first: push each on to the edge until its centre pin lies flat on its land (the lands have
no paste, so the 1.6 mm edge enters the 1.73 mm slot; if it will not, the edge is over 1.70 mm and wants a few strokes of a file on
the mask, not force). Solder the centre pin, then both legs on the top, then turn the board over and solder both legs on the back.
Then the header, on the back. The frames wait until step 8.

Look at every jack and chip under a microscope. JLCPCB's drawing of each chip was laid on its pads by the release script, but a
diode's two pads are alike: since 2026-12-26 the script lays the bar of the drawing on the bar of the board, and you look once more at **D1 and D2** (the supplies'
suppressors, their cathode bars toward the supply), then U45, whose rotation was wrong in the first release and was mended. Leave the shield covers off. Ohms from each
test point to GND, one lead each way: none near zero.

Then **from each jack's pin to its own shell**, no cable on it. A jack's grounded body lies on the board over its own line, with mask and ink between them, and solder that crept under it shows here:

| jack | ohms, from the netlist | |
|---|---|---|
| J1, J2, transmit | 10,000 | R1303, R1304: what lets a charged antenna down. The way on is 10 pF in series |
| J3, J4, receive | 1050, or near zero | R1431 and R1421 to ground; what the filter FL20 is for direct current its data sheet does not say. **The two must read alike** |
| J5, SYN | 270 or more | R503 stands in series |
| J6, CLK | open | C702 stands in series |
| J7 to J10, the echoes | 536 | R2341 and its three sisters. A plug-in amplifier with a low input would halve it |

On an edge jack hold the body with a second wrench whenever a nut is turned, or the nut bends the board at the solder.

**1. Supplies, header lines open.** Bring V6 up slowly with V12 off, then V12.

| test point | volts | |
|---|---|---|
| TP1 V6 | as supplied | its protection diode stands across it, not in series: a supply the wrong way round is short-circuited, and its current limit does the rest |
| TP2 V12F | 0.4 to 0.5 V under V12 | the pin reaches the regulator through R4003, 100 ohm: the drop is the 9 V rail's current, 4 to 5 mA. Much more drop: something draws from 9 V. Then raise V12 to 25 V once: TP5 must not move |
| TP3 5V PA, TP4 5V RX | 5.0 | |
| TP5 9V | 9.0 | needs V12 |
| TP6 3V3 PLL, TP8 3V3 D | 3.3 | |
| TP7 3V VCO | 3.0 | |

About 0.8 A from V6 with the amplifier off (its typical values added up). Much more: something is in backwards or shorted. Much less: a receiver chip is not soldered under its middle.
The 5 V regulator for the receivers carries 0.82 of its 1 A: **feel it, then measure its drop and its temperature** with the fan off and on.
With V12 at 25 V, look at TP5 with an oscilloscope as well as a meter: the 9 V regulator's two input capacitors keep an estimated 2.2 to 3.9 uF of their 9.4 at that voltage, where
its data sheet recommends 2.2 (`sim/tolerance.py`; one of them was 2.2 uF until 2026-12-29). Its output capacitor is what keeps it stable, so nothing is expected; the estimate rests on other makers' curves.

**2. The I2C parts.** The identity chip, the thermometer (0x48) and the monitor converter (0x49) answer. The converter's readings of V6 and 9 V, each a third of the truth, agree with a voltmeter. This proves the header, the pull-ups and your bit shifting.

**3. The clock.** 50 MHz at the CLK jack, behind 50 ohm: 3.3 V from top to bottom, half of that into 50 ohm, and LVDS on pins 17 and 18 with 100 ohm across them. **Measure its phase noise**: its data sheet gives only a
limit (0.7 ps from 12 kHz to 20 MHz, which is -149 dBc/Hz if it is flat) and the synthesizer multiplies it by 116 (41 dB). Measure its duty cycle too: the synthesizer's doubler
wants 50 % and the oscillator promises 45 to 55.
The jack carries no DC (C702, since 2026-12-29), and into 50 ohm the buffer gives some 17 mA either way, where its data sheet recommends 24 at most. +8 dBm is more than some analyzers like: a 10 dB pad. With a probe, look at the oscillator's own high level on R101's far pad:
it drives 483 ohm of resistors where its sheet names 15 pF, and the two gates behind it want 2.04 V. 2.8 V and more is expected.

**4. The synthesizer, one frequency.** Write R2 (wake) and R39 = 0x3A (MUXout becomes the read-back pin) first: until then nothing answers, because the pin wakes tri-stated.
Then read register 0: 0x18. Then 5787.5 MHz: LOCK high, one line at the SYN jack near 0 dBm. The rules the firmware needs are in
[HEAD_INTERFACE.md](HEAD_INTERFACE.md), "The synthesizer: what the firmware must know".

| offset | expected, dBc/Hz: clock as good as assumed (-155 dBc/Hz) | clock at its data sheet's limit (-149) |
|---|---|---|
| 100 kHz | -105 | -103 |
| 1 MHz | -117 | -115 |
| 3 MHz | -125 | -125 |

At 3 MHz the fractional divider's own noise (-128 dBc/Hz, third order) is the largest part: it was left out of the first version of this table.

Worse by the same amount everywhere inside 300 kHz: the clock. A hump near 300 kHz: the loop's phase margin. Then 5655 and 5920 MHz, and both ends again with a hair drier on the
oscillator: the monitor converter shows a third of the tuning voltage, which on a typical board stays between 2.2 and 5.6 V, and between 0.8 and 8.3 at the parts' corners (`sim/tolerance.py`). It is
filtered; the live voltage is on the inner pad of R5311, with the cover off.
**If lock depends on how the board was powered up**, and the tuning voltage sits at its upper rail when it fails (the converter reads 2.8 V and more), the
synthesizer's RF input is starved: it asks -5 to +5 dBm and gets +0.6 typical at the top of the sweep, but -6 with the oscillator, the buffer and the filter all at their minimums
and hot, and -8 at the rail, where the buffer has 2.75 dB less gain (`sim/tolerance.py`). R501 (91 ohm since 2026-12-28, beside the filter FL1) to 68 ohm gives 1.6 dB more there for 0.4 dB less elsewhere.
**Why it would start at a rail:** until the synthesizer is written its pump is off, and the op amp's own input current (60 nA typical, of either sign) moves the loop filter's 4.7 nF by 13 V and more a second;
nothing else holds that node. The lower rail is safe (a starved divider there pushes upward, into the band), the upper is not. Not tried, and it needs no part: write the pump's polarity inverted with a
frequency above the band for a millisecond before each lock, so that the loop always comes from below.

**4b. The spur beside a boundary.** No data sheet gives this number and one check of the design waits for it. Set 5800 MHz plus 50 kHz, then plus 100, 200 and 500 kHz, 1 and 2 MHz,
and at each read the line that stands that far from the carrier, in dBc. Then the same beside 5700 and 5900 MHz, and beside 5750 MHz (a harmonic of the 50 MHz clock that is not a
multiple of the doubled one). Inside 300 kHz the lines should be equal and, by other parts of this kind, somewhere between -30 and -50 dBc: an estimate. Put the number into
`sim/boundary_spurs.py`, which says what it does to an image: at -40 dBc, nothing in one sweep, and lines some 20 dB over the noise in the Doppler spectrum of a whole pass unless the
start frequency is one of the quiet ones. Stronger than -30 dBc: halve the loop's width (three values: R302 300 ohm, C302 18 nF, C303 330 pF), which costs 9 us of settling.

**5. The sweep.** 5655 to 5920 MHz in 1 ms. On the analyzer a flat top 265 MHz wide, falling by 0.9 dB from the bottom to the top (the buffer's own curve: 0.8 to 1.0; more than 1.2 dB is worth a look).
**The first sweep is made with the synthesizer's two ramp limits wide open** (`Sweep(low_hz=None)` in `firmware/dronesar_head/lmx2491.py`),
at the SYN jack with the amplifier off, and its ends are read on the analyzer. Then the limits (5652 and 5922 MHz) are written and
the same picture must stay. The data sheet does not say from where a limit is counted. Read one way the registers are right; read the
other way (from the start frequency, not from the whole number N) the same registers sweep 5712 to 5972 MHz, 47 MHz out of the band at
the top, with a jump of 52 MHz at each start: found by running the register table in a model of the chip with that reading set
(`gateware/test/models/review_table.v`). Into a load it harms nothing; it must be known before anything radiates.

**6. The receivers, transmitter off.** The oscillator stands still at 5787.5 MHz; the X310 gives a line 1 MHz above it, -60 dBm at a receive jack through a 20 dB attenuator at the jack.

- 1 MHz on I and Q, 90 degrees apart. **Which one leads tells the sign**: write it into HEAD_INTERFACE.md. The gain from jack to header is 54.8 dB (the pair; a bench jack has one leg, 6 dB less).
- **A 50 ohm analyzer on an echo jack reads 12 to 13 dB less than that**: 6 because the jack is one leg of two, 6.6 because its 50 ohm load a leg made for a high impedance. A
  high-impedance probe reads 6 dB less.
- Move the X310 to 1 MHz below: the other one leads. How well one side is suppressed is the I/Q balance; expect 30 dB before any correction, more after it.
- **Look for a line at 600 to 900 MHz on every echo jack.** There should be none. If there is, the baseband amplifiers oscillate; a larger capacitor in place of the 10 pF across
  each one's inputs is the first cure (`sim/if_stability.py`).
- Load on the jack: noise of **495 nV/rtHz across a pair at the header** around 1 MHz, 248 on a bench jack. That is the 2.9 dB noise figure. (The first version said 324: it counted one
  sideband, and each of I and Q carries both. A healthy board would have read as 6.6 dB.)
- **The noise figure is the noise and the gain together.** A receiver with little gain reads *less* noise at the header and is the worse one: divide the noise by the gain
  that the -60 dBm line showed. From the parts' limits a board may lie anywhere from 2.7 to 8.4 dB, and 95 in 100 under 4.8 (`sim/tolerance.py`): 1 dB of noise figure is
  1 dB of every image, so write the number on the board.
- **Signal into receive jack 1, read receiver 2**: both live in one can. 40 dB down or better (the solver says about 55, with the cover on; the traces, supplies and baseband are not in that).
- Covers on: do it again. Anything that changes is worth a note.

**7. The transmitter.** Loads on both jacks, fan on, V6's limit to 2 A. TX_SEL 00 (the dummy load), attenuator 31.75 dB, PA_EN high: the current steps up. PA_EN low, TX_SEL 01, PA_EN
high: about -4 dBm at H through the 30 dB attenuator. Then down in steps:

| attenuator | at the jack | |
|---|---|---|
| 20 dB | 8 dBm | |
| 8 dB | 20 dBm | 100 mW |
| 4 dB | 24 dBm | 250 mW: no further |

The commands (from `firmware/`, `h` as in [the controller's page](../gateware/README.md#on-the-bench)): `h.tune(5787.5e6)`, then `h.carrier("load", 5)` for the first line and `h.carrier("H", 20, att_db=20)` for the others: seconds, and
decibels. It ends by itself, also when the program dies. The attenuator walks there and back within 4 ms.

**The table is a typical amplifier's.** Its gain is 29.5 to 36 dB by its data sheet, and the oscillator and buffer before it vary too: the same setting can give
15 to 30 dBm. Go down by what the analyzer shows, a step at a time, and **write down the setting that gives 24 dBm on this board: that, not 4 dB, is where its
firmware stops**, and 4 dB more than it is what the dummy load takes for long. The amplifier's own detector says the same without an analyzer: the monitor
converter's input for it reads 0.68 V at 22 dBm and 0.97 V at 28 dBm at the amplifier's pin (its data sheet's curve). **The controller must be told**:
after every reset it uses 14 dB at least, whatever is asked. `Head.set_limits(14 - n)` opens the way for each step down (sweeps stopped); the last one, this board's setting for 24 dBm, and the one
for 20 dBm go into the board's own memory, where every later flight finds them: `python3 -m dronesar_rec.headboard ADDRESS label number=1 mw100=... mw250=...` once the digitizer is under it (on paper until then), with `only100` for an amplifier that stays at 100 mW (below).

- The second and third harmonics, 11.6 and 17.4 GHz, are above the spectrum analyzer. The 8720ES (to 20 GHz) shows what the low-pass filter takes off there; the harmonics themselves need an
  analyzer that reaches them, borrowed, before anything radiates.
- Write down the current at each step. The data sheet's efficiency curve gives 0.35 A awake with nothing sent (0.25 to 0.45), 0.50 A at 100 mW at the jack, 0.66 A at 250 mW and about
  0.88 A at 600 mW. **A part whose current steps up by more than 0.42 A when PA_EN rises stays at 100 mW**: write it on the
  board and set its firmware's limit there. At 250 mW, on the drawn plate in 40 C air, a part at 0.45 A comes to 174 C where the maker allows 170; at 100 mW to 152 (`sim/plate.py`; 0.42 A is where
  the same model says 166).
- **The call sign, into the load and the 30 dB attenuator**: `morse.identify(h, "N0CALL", "H", att_db=14)`. The spectrum analyzer in zero span at 5787.5 MHz shows the letters, 67 ms a dot; read them once against a table, with your own call sign.
- V lies some 32 dB under H while H transmits, 27 at least: that is the switch's own figure at 6 GHz, and the limit of how pure a polarization this head can send. The thermometer inside the can tells the fan's story; watch it for ten minutes.

**8. Can the transmitter be heard in the receivers?** First the shield frames, all power off ([LAYOUT.md](LAYOUT.md), "Soldering the frames"). No signal via stands nearer than 0.5 mm to their
lands since 2026-12-29 (five stood at 0.17 to 0.28, with only solder mask over them). Measure to ground all the same, **before the frames go on and again after**: it takes a minute:

| line | where | a good board | bridged to a frame |
|---|---|---|---|
| SCK (two vias) | J20 pin 21 | 10.3 k | 330 ohm |
| PA_EN | J20 pin 29 | 10.3 k | 330 ohm |
| RAMP_FLAG | J20 pin 27 | no fixed value: as before | 100 ohm |
| the synthesizer's reference | across R103 | 300 ohm or somewhat less: as before | 0 |

**Does the power amplifier hear itself under its cover?** The transmitter's cover first, before the other two. Under it is a box that rings at about 7.0 GHz by the field solver, where the amplifier still has 16 dB of
gain; without absorber its own output comes back to it somewhere between 13 dB short of what makes an oscillator and 6 dB more than it takes ([the report](reviews/2026-12-28-field.md), section 3.5). So stick a piece of the absorber sheet, 36 by 23 mm, to
the inside of that cover, and one to the inside of the receivers'. Then, with loads on both jacks, the 30 dB attenuator before the analyzer, the oscillator standing still at 5787.5 MHz, TX_SEL 01 and the attenuator at 31.75 dB (`h.tune(5787.5e6)`, `h.carrier("H", 30)`):

| | look for |
|---|---|
| cover off, PA_EN high | the carrier alone, and the supply's current: write both down |
| cover on, with its sheet | the same. **A line that comes with the cover, or a current that changes by more than 20 mA, is an oscillation**: PA_EN low at once, the cover off, and the head flies without it |
| the spare cover, without a sheet, if you are curious | here a line near 7 GHz would be no surprise. It is the measurement that tells whether the solver was right: a minute, no longer |

Look from 4.5 GHz as far up as the analyzer goes. Ours ends at 7.0 GHz, just where the line would be: borrow the FieldFox (26.5 GHz) for this. Do the second row once more with the cover cold from a
freezer spray: at -40 C the amplifier has 3.5 dB more gain, and a winter morning is a part of the way there.

Then all three covers. Loads on all four jacks, 24 dBm, the sweep running. Whatever is above the noise of step 6 leaks inside the head. The covers and the walls
between them are estimated at 38 dB; the first number for that is this one.

**8b. The amplifier on 3.4 V.** Only after steps 7 and 8 have their numbers at 5 V. Power off; move the link from R4101 to R4102 (beside U41: grounding the 1.6 V pin in place of the 3.2 V
pin), and change R1201 from 27 ohm to 0 (the amplifier's data sheet has 0 to 27 ohm there by supply). TP3 must read 3.4 V. Then repeat step 7: the current asleep, awake, and at each
attenuator setting; the power at the jack; the second harmonic. What is hoped for, none of it in the data sheet: 250 mW still to be had, about 0.4 A where 5 V took 0.66, and the
thermometer some 10 C lower. If so it flies on 3.4 V.

**9. A cable as the only target.** H, 50 dB of attenuators, the long coax, receive jack 1.

**The standard sweep hides a cable.** Its beat is 265 Hz for each ns, and the receivers' high-pass filter near 90 kHz is made to silence exactly such near things:

| cable (0.85 c) | delay | beat, 1 ms sweep | through the filter | beat, 0.2 ms sweep | through the filter |
|---|---|---|---|---|---|
| 10 m | 39 ns | 10 kHz | -38 dB | 52 kHz | -12 dB |
| 20 m | 78 ns | 21 kHz | -26 dB | 104 kHz | -5 dB |
| 30 m | 118 ns | 31 kHz | -19 dB | 156 kHz | -2 dB |

So sweep in 0.2 ms. The loop follows it: settled 11 us after the corner, 0.8 kHz rms of error (computed). One clean peak at the right place, and as wide as 265 MHz allows, closes stage 3 of the plan. The attenuators'
and the cable's loss are known, so its height checks the whole level plan at once.

**9b. The same cable, a thousand sweeps.** Keep the range profiles of a thousand sweeps and transform them across the sweeps, bin by bin: a Doppler spectrum of a thing that does not
move. Everything belongs at 0 Hz. Lines elsewhere, the same at every range, are the synthesizer's boundary spurs coming round at a different phase in each sweep, and their place
says by how much: at 0.378 of a turn a sweep (the start at 5655.000 MHz, by `sim/boundary_spurs.py`) they stand at 0.378 of the sweep rate. Move the start to a quiet one
(5654.2160 or 5657.3410 MHz with a period of 1100 us) and they must fall onto 0 Hz. If they fall elsewhere the sum in that script counts the synthesizer's steps wrongly by one:
correct it there until it predicts what is seen. Two ways of counting are worked out already: a step made in the tick that counts it
(those two starts), or one tick later (5653.6502 or 5656.7752 MHz); and whatever the line's place, `start_for(start, place, period)`
in `firmware/dronesar_head/lmx2491.py` gives the start that puts it at 0 Hz.

**10. The calibration path.** TX_SEL 00, attenuator 31.75 dB, CAL_CHOP at 500 kHz: a line 500 kHz from the leakage in both receivers. It is worth nothing as a number, everything as a habit: the same
number tomorrow means the same radar.
Then the same with PA_EN low: a line that stays is the chopper's own edge leaking, not the path. And the chop frequency is a variable (0.1 to 3 MHz): a square wave's odd harmonics
give three points of the baseband response at once.

## What the first board has to answer

| question | step |
|---|---|
| Is the clock quiet enough? | 3, 4 |
| Do the baseband amplifiers oscillate? | 6 |
| What does the power amplifier draw, and how hot does it get? | 7 |
| Does the amplifier hold its gain to 5920 MHz? It is specified to 5900 | 7 |
| Does the receivers' regulator stay in its limits? | 1 |
| How much leaks from transmitter to receivers inside the head? | 8 |
| Which sign has an echo in I + jQ? | 6 |
