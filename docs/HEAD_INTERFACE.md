# The head interface

What crosses between an RF head and whatever is behind it: the digitizer in the air, a bench in the lab. This page is what lets a second
head exist (another band) and what lets the first one be tested before a digitizer does. `python3 head/build.py` checks the pin table
against the circuit. Levels are computed or from data sheets; **nothing is measured yet.**

**Status: draft of 2026-12-24, for DroneSAR-C rev A.** It is fixed when the head is ordered.

## The connector

2 x 20 pins, 2.54 mm. Pin 1 is square; odd pins in one row, even in the other.

| pin | signal | pin | signal | |
|---|---|---|---|---|
| 1 | I1P | 2 | I1N | receiver 1, in phase |
| 3 | GND | 4 | GND | |
| 5 | Q1P | 6 | Q1N | receiver 1, quadrature |
| 7 | GND | 8 | GND | |
| 9 | I2P | 10 | I2N | receiver 2, in phase |
| 11 | GND | 12 | GND | |
| 13 | Q2P | 14 | Q2N | receiver 2, quadrature |
| 15 | GND | 16 | GND | |
| 17 | CLKP | 18 | CLKN | 50 MHz, LVDS, **from the head** |
| 19 | GND | 20 | GND | |
| 21 | SCK | 22 | MOSI | serial clock and data, to the synthesizer and the attenuator |
| 23 | MISO | 24 | PLL_LE | registers read back; the synthesizer's latch |
| 25 | ATT_LE | 26 | RAMP_TRIG | the attenuator's latch; starts a sweep |
| 27 | RAMP_FLAG | 28 | LOCK | high in the linear part; the lock detector |
| 29 | PA_EN | 30 | CAL_CHOP | amplifier on; the calibration path's chopper |
| 31 | TX_SEL0 | 32 | TX_SEL1 | the transmit switch |
| 33 | SDA | 34 | SCL | I2C |
| 35 | GND | 36 | GND | |
| 37 | V6 | 38 | V6 | |
| 39 | V6 | 40 | V12 | |

**Why an ordinary header.** The fastest thing here is a 50 MHz pair; the echoes are under 6 MHz. A 2.54 mm header is 14 cents, stands
vibration when standoffs hold the boards, and takes the loose leads of a lab bench. A finer connector would save 20 mm of board and cost
the bench its access. **It is not a Raspberry Pi header and must not be mistaken for one**: up to 25 V is on pin 40. The boards' outline and
standoffs have to make that impossible, not a label.

## The boards' shape

| | mm |
|---|---|
| outline | 100 by 58, corners rounded 2 |
| holes | four for M3, 3.5 from each edge: 93 by 51 between them |
| connector | on the **back** of the head, along the south edge; pin 1 is 9.8 from the east edge and 3.3 from the south, pin 2 inboard of it |
| antenna jacks | transmit H and V on the north edge at 10.85 and 28.85 from the west; receivers 1 and 2 on the east edge at 11.5 and 29.5 from the north. They stand out 9.5 |
| height over the head's top | the shield covers: 6.0 over the transmitter and receivers, 5.1 over the synthesizer (Laird's catalogue) |

**The digitizer is 100 by 66**: the same width, holes and connector, and 8 mm more past the head's south edge, beyond the connector, because its parts did not fit into 58 with room to route. The pod is drawn and
checked with that ([MECHANICS.md](MECHANICS.md)).

The digitizer lies under the head, parts facing down or away from the head's flat back. Between them air has to pass, **or a plate has to lie against the head's bare back**: the head makes 8.4 W, and with air on its top face
only the amplifier passes its limit ([LAYOUT.md](LAYOUT.md)). The digitizer's mechanical design owns that gap; [MECHANICS.md](MECHANICS.md) fills it: 11 mm, a 2 mm plate on a 1 mm pad, a wing past the west edge. Two boards with the same header and different pins must not fit each other: the holes at 93 by 51 are no Raspberry Pi's (58 by 49).

## Echoes

- Four differential pairs. Each leg is 50 ohm behind a 3.3 nF capacitor with 536 ohm to ground on the head's side: the middle is at 0 V.
- How large: the head can swing 9.2 V peak to peak between the legs before it clips, and its own noise is about 1.2 mV rms. What the receiving end should take is under rule 4 below.
- **The receiving end must be high impedance.** The 536 ohm and the 3.3 nF are the second high-pass filter, near 85 kHz. A 50 ohm
  input on each leg would move it to 500 kHz and halve what is left.
- Band: 135 kHz to 5.6 MHz at 3 dB down (two high-pass poles at 91 and 82 kHz; 50 kHz is 12 dB down). Range is 1.77 kHz a metre with the standard sweep, so the ground
  straight below from 110 m, at 194 kHz, loses 1.6 dB and everything farther nearly nothing: the high-pass removes the leakage and does not level the ranges.
- Noise with a load on the receive jack: 495 nV/rtHz across a pair. Gain from jack to pair: 54.8 dB.
- An echo farther away has a higher frequency. Which sign it has in I + jQ is settled on the bench with a cable of known length.

## What the digitizer must do with the four pairs

From the review of 2026-12-24. The head has one low-pass pole at 5.6 MHz and no more; the rest is the digitizer's.

1. **Each leg sees 10 k or more and 20 pF or less** (that keeps the 82 kHz pole within 5 %), and survives +-2.3 V a leg.
2. **Sample at 50 MS/s, straight from the head's clock.** Not 20 to 40: every Wi-Fi channel that is a multiple of the sample rate away from
   the sweep folds onto the echoes, and the slower the converter the nearer and the more of them.
3. **Three more low-pass poles, near 6 to 10 MHz, before each converter**: 60 dB or more from 46 MHz up with the head's own, flat to
   0.5 dB from 0.15 to 3.6 MHz, the four channels alike to 0.1 dB and 1 degree or calibrated by the chopper. Without them a strong burst
   cannot be cut out of a sweep: one pole leaves its folds only 14 dB down. With them, cutting a -57 dBm burst leaves 0.5 to 2.3 dB of
   loss where it left 16 to 18.
4. **Full scale 4 V peak to peak between the legs or more**, not 2: thermal noise is 21 dB over a 12-bit converter's own, and
   6 dB of it is better spent as room for interference. Twelve bits are enough. (DroneSAR-D takes 7.9 V with 14 bits: with the converter full at
   4 V, the +-2.3 V of rule 1 would have broken it. [DIGITIZER.md](DIGITIZER.md).)
5. **Decimate one-sided**: the echoes are all on one side of zero, so shift by half the output band and then low-pass (60 dB), which is what
   makes 3.3 MS/s enough. Keep the other side's power, and the power 3 to 6 MHz out, as a few numbers per sweep: nothing but noise and
   interference ever lands there, so they are the interference detector.
6. **Drop the first 20 us of each sweep**; make every trigger from the head's clock (see the synthesizer's rules below).
7. **V6**: any line of its converter inside 50 kHz to 5.6 MHz under about 10 mV, or locked to the sweep. An estimate; the head's regulators take
   off 45 to 60 dB.

**Two receivers on two channels.** I1 and I2 alone are a complete two-receiver radar with real mixers: 3 dB more noise, and both
polarizations at once. So ECP5-2ADC-2DAC rev A, with two channels, can record quad-pol or two antennas before the digitizer exists.

## Clock

The head owns the clock. The synthesizer multiplies the clock's noise by 116; the converters do not multiply it at all, so the oscillator
belongs on the synthesizer's board. The digitizer runs its converters and FPGA from the pair, terminated in 100 ohm at its end. Every sample
then has a fixed place in the sweep, and no beat between two clocks can appear in an image. The GNSS second is counted in this clock, which
is also how its true frequency is known.

## Control lines

3.3 V logic. Into the head a high is 2.0 V or more, a low 0.4 V or less, never over 3.6 V. Out of it the synthesizer gives 0.66 V or less
for a low and 2.64 V or more for a high (0.2 and 0.8 of its supply, data sheet page 5), which a 3.3 V FPGA input reads correctly.

| line | at rest | what it does |
|---|---|---|
| SCK, MOSI, PLL_LE | low | LMX2491: 24-bit words, highest bit first, latched by PLL_LE rising |
| ATT_LE | low | PE43711: the last 8 bits before ATT_LE rises, **lowest bit first**, at 10 MHz or slower. It wakes at 31.75 dB. How to share the wires: below |
| RAMP_TRIG | low | rising edge starts the sweep the synthesizer has been loaded with |
| PA_EN | low | high: the amplifier is on. When to change it: below |
| TX_SEL1, TX_SEL0 | 00 | 01: H antenna. 10: V antenna. 00: the dummy load and the calibration path. 11: a spare throw, 50 ohm, **never with the amplifier on**: its resistor is one 0402 of a fifth of a watt, and 4 dB would put 0.3 W into it (the controller's logic refuses). Change them only with PA_EN low, at most 25,000 times a second |
| CAL_CHOP | low | some 500 kHz in a calibration sweep; else low, which is off |

- Each has 330 ohm in series and 10 k to ground on the head. **Unplugged, or with an FPGA that is not configured, nothing is sent**: the
  amplifier is off, its input is at full attenuation and its output is on the dummy load. That is three things; the first is enough by itself (at full attenuation alone 0.4 mW would still reach a jack).
- **No line is driven high while the head has no power.** Four of them (SCK, MOSI, PLL_LE, RAMP_TRIG) go to the synthesizer,
  whose inputs may be 0.3 V over its supply at most; with its supply at zero a 3.3 V output would put 9.6 mA through each 330 ohm
  into its protection diodes and feed its rail from behind. A fifth, PA_EN, goes to the amplifier, whose data sheet says "Turn off PA
  enable prior to turning off VCC". The resistors bound the current; they do not make it allowed. The digitizer switches the head's
  V6 itself and so knows; on a bench the head's clock is the sign of its power, and the controller holds every line low without it
  ([`gateware/`](../gateware/README.md)); PA_EN needs LOCK besides, which a head without power cannot give. The circuit's check
  lists the five at every build, in a state of its own ("head unpowered, its controller powered and driving"), as notes: until
  2026-12-24 it took the digitizer's outputs to be powered from the head's V6 and saw nothing. (An outside review that day, finding
  F-01, named the four; the corrected check found the fifth. A buffer on the head that tolerates a driven input without supply,
  one more part and a new layout of that corner, is the other answer: Jason took the rule alone on 2026-12-24. It was looked at once more on 2026-12-29, before the order, and left out: the only free place is
  west of the header and four of the five lines stand 6 to 10 mm east of it, so each would cross the corner twice; larger resistors would slow the clock's edge until a bit might count twice. Both controllers hold the lines low, and that is tested.)
  **SDA and SCL are open drain and have no pull-up on the controller's side**: the head's own 4.7 k to its 3.3 V are their only source, so they are low when
  the head has no power. The memory on them may be 1 V over its supply at most; a bus held high from outside would pass that.
- **On the dummy load: 8 dB of attenuation or more for as long as wanted, less only for single sweeps.** The load is a ladder of five resistors, none of
  which takes more than 28 % of the power: four of a fifth of a watt and one of a tenth (all but that one a sixteenth until 2026-12-29). It bears half a watt and gets 0.10 W at 8 dB, 0.25 at 4: twice what the rule lets it have. **Those are a typical amplifier's figures.** Its gain is 29.5 to 36 dB by its data sheet and its drive varies by some 8 dB more, so one
  setting gives 15 to 30 dBm from board to board (the walk of every path, 2026-12-24): "4 dB is 250 mW" and "8 dB is safe on the load" hold only once step 7 of
  the bring-up has measured this board. Until then: 14 dB or more on the load for anything longer than a sweep, and the attenuator is set from the analyzer
  or the amplifier's detector, not from the table. (The first version said 31.75 dB only. But a calibration then sees the amplifier 24 dB under its working level and the attenuator in another state: calibrate at the
  setting that is flown.)
- MISO, RAMP_FLAG and LOCK leave through 100 ohm. **They float until the synthesizer has been programmed** (its four multiplexed pins wake
  tri-stated): give the FPGA's three inputs pull-downs, and do not believe LOCK before the registers are written.
- **Nothing on the serial wires or the I2C while a sweep runs.** Their edges would be in the echoes. (One exception: the thermometer, once in ten seconds, spoils one sweep of nine thousand; `firmware/dronesar_rec/headboard.py`.)

**Two chips on one pair of serial wires.** The synthesizer has no chip select: with PLL_LE low it takes every clock as its own, and after a
full word it goes on writing into its next lower register. Its data sheet does not say what clocks do while PLL_LE is high. So an attenuator
setting is never sent as 8 bits alone. It is sent as the last 8 bits of a 24-bit *read* command to the synthesizer, where they mean nothing,
and then both PLL_LE and ATT_LE are pulsed. Each chip sees a whole and harmless word.

**Between sweeps.** The amplifier's maker wants its input quiet for 1 us before PA_EN falls and until 1 us after it rises. The attenuator does
that, 32 dB down. In the 100 us from one sweep to the next:

1. RAMP_FLAG falls. Attenuator to 31.75 dB: 2.4 us to send, 1.6 to settle.
2. 1 us later PA_EN low, then TX_SEL to the other antenna (0.3 us).
3. When the synthesizer is back at the start and settled, PA_EN high. 1 us later the attenuator to its setting.

That is about 11 us in all. **The attenuator's two changes are kept 40 us apart or more**: its data sheet gives "a maximum 25 kHz
switching rate" (page 6) and does not say whether that is the least time between two changes or an average; the other switch's
sheet defines the same figure as a least time. The way back takes 31 us, so the setting returns in the 100 us between sweeps and
not as soon as the synthesizer is back: the controller sends it 8 us before the next trigger, 89 us after the 31.75 dB.

## The synthesizer: what the firmware must know

Found by the review of 2026-12-24 ([reviews/2026-12-24-first-principles.md](reviews/2026-12-24-first-principles.md)), which has a whole
register table, read from the data sheet and not yet tried on a part. None of this needs a change to the board.

- **It wakes asleep and mute.** POWERDOWN is 0 at reset whatever CE says: write R2 first. Nothing reads back until R39 has made MUXout a
  push-pull read-back pin (0x3A); then register 0 answers 0x18.
- **Every register is written, none trusted.** The data sheet gives two different reset values for four of them (the fourth,
  found on 2026-12-24 by the author of the chips' models and seen again in the text: register 70, with the top bit of each ramp
  limit, is 0x08 in the register map and 0x10 by the table of its fields).
- **The loop's sign.** The op amp inverts: CPPOL = 1. At reset it is 0, and the loop would run to a rail.
- **A 1 ms sweep is two phase-detector cycles a step.** One ramp segment counts 65,536 steps at most and 1 ms is 100,000 cycles of 100 MHz,
  so RAMPx_DLY = 1: 50,000 steps of 20 ns. The step is a whole number, 889 of 2^24 parts of 100 MHz, so the sweep is **264.9426 MHz,
  not 265**: the image is made with the slope the registers give (264.9426 GHz/s), or ranges are 0.2 m out at 1 km.
- **The way back is a ramp of 30 us or more, never a jump.** The loop overshoots below the start by an amount that grows with the speed of
  the return (`sim/pll_sweep.py`):

  | retrace | lowest frequency reached, start at 5655 MHz |
  |---|---|
  | a jump (clearing the ramp) | 5639.3 MHz, out of the band |
  | 15 us | 5647.7 MHz, out of the band |
  | 30 us | 5651.4 MHz |
  | 31.25 us, **what the driver sets** (`back=3125` steps of 10 ns) | 5651.5 MHz |
  | 60 us | 5653.2 MHz |

  PA_EN is low through all of it (below), so what leaves the antenna there is what leaks through a sleeping amplifier at 31.75 dB of
  attenuation. The rule keeps even that inside the band.
- **PA_EN is gated by LOCK in logic, not in software.** High only after LOCK has been high and the sweep settled; low at once if LOCK falls
  while RAMP_FLAG is high. Nothing on the head does this: LOCK only goes to the header. LOCK falling during the retrace is normal.
  Lock window 3 ns, not the 1.7 ns the table suggests for 100 MHz: the oscillator's duty cycle may be 45 to 55 %, which moves every
  second edge of the doubled clock by up to 0.5 ns.
- **The trigger is made from the head's clock**, at a period that is a whole number of 20 ns. It passes a synchronizer in the synthesizer,
  so a trigger from any other clock would start each sweep up to 10 ns early or late: 6 degrees of phase at 1 km, different every sweep.
- **The start frequency and the period are chosen together**, so that the synthesizer's integer-boundary spurs come at the same phase in
  every sweep and the mean sweep removes them with the leakage: [SYSTEM.md](SYSTEM.md), "Spurs where the sweep crosses 5700, 5800 and
  5900 MHz". With a period of 1100 us that is a start of 5654.2160 or 5657.3410 MHz, not 5655 (`sim/boundary_spurs.py`),
  **if the synthesizer makes a step in the tick that counts it; if it makes it one tick later, 5653.6502 or 5656.7752 MHz.** The
  data sheet does not say, and the two differ by 0.65 of a turn a sweep. Step 9b of the bring-up measures where the spurs' line
  stands, and `lmx2491.start_for()` in `firmware/` turns that into the start, however the part counts.
- **An attenuator word is `0x80 0x00` and then the setting with its bits reversed**: a read of register 0, so MISO answers 0x18 each time,
  a free check of the wires. 4 dB is 0x08, 31.75 dB is 0xFE. Pulse PLL_LE after every word. ATT_LE stays low while the synthesizer is
  written, because the attenuator's shift register then holds whatever went by.

**Never less attenuation than gives 250 mW on this very board.** That is the most this radar is meant to use: 4 dB on a typical board, anything from 0 to 14 on others. At 0 dB a typical amplifier could ask its
regulator for the whole 1 A that is guaranteed. The controller's logic enforces it with a register that each board's bring-up fills (`LIMITS`, `gateware/rtl/head_ctrl.v`); until it is filled the least is 14 dB.

**A carrier that stands still** is the one thing sent between sweeps: a call sign in Morse, and the bench's steps 7 and 8. The controller's register `KEY` asks for it (2026-12-29): the amplifier comes on at 31.75 dB, the attenuator walks to its setting a
quarter decibel each 41 us and back again before the amplifier goes off, and it ends by itself after 335 ms at most unless it is asked for again. The limits above hold; LOCK falling takes the amplifier off at once, as in a sweep.

### What the controller's logic must also do

Found on 2026-12-24 by writing that logic ([`gateware/`](../gateware/README.md)) and running it against models of the head's chips,
before any board. Each is a rule for whatever stands behind the head; none changes the head.

- **A second clock watches the head's.** The controller runs on the head's 50 MHz, and that clock stops when the head loses its
  supply. Logic without a clock keeps its outputs where they were: PA_EN high into a head without power, and still high when the
  power comes back to a synthesizer that has forgotten its registers. So a clock of the digitizer's own holds every line low while
  the head's is still, or is not at 50 MHz within an eighth (an input with nothing on it can pick up anything), and holds the
  controller in reset until it has run again, at its frequency, for half a millisecond.
- **After a reset, no word until RAMP_FLAG has been low for 80 us.** A trigger given just before the reset is answered by the flag
  20 us after it, and the logic no longer knows that it gave one.
- **When LOCK falls in a sweep the amplifier goes off with a signal at its input.** "Low at once" and "quiet for 1 us before PA_EN
  falls" cannot both be kept at that instant; staying inside the band comes first. Every other way off goes through the attenuator.
- **A missing RAMP_FLAG ends the sweep.** If the flag has not risen 40 us after the trigger the synthesizer is not sweeping
  (not programmed, reset by a dip of its supply), and the amplifier is taken off, in the proper order.
- **The synthesizer is programmed in two passes**: everything from R141 down to R16 with RAMP_EN clear, so that it locks at the
  start frequency as a plain synthesizer; then RAMP_EN, and R16 once more, which puts the ramp at its first segment. In one pass the
  jump from the part's waking frequency to ours would happen with the ramp enabled.
- **Read-back is tried both ways.** The data sheet gives neither the clock edge on which MISO changes nor which bit comes first,
  and the fixed 0x18 of register 0 reads the same from both ends. Sample MISO in both halves of SCK and keep the half that reads
  0x18; then read a register just written (R39, 0x3A) for the order.
- **The trigger's own delay is unknown until a board exists.** The synthesizer samples RAMP_TRIG with its doubled clock, an edge
  every 10 ns. Made from the head's clock the trigger always falls at the same place between two of those edges, but where depends
  on the FPGA's pin and the wires. If it is at an edge, sweeps start 10 ns early or late at random. The controller counts the
  sweeps whose flag came at another clock than the sweep before (T_JITTER); if that counts, delay the trigger at its pin.
- **The dummy load's rule, as the logic keeps it**: with less than the board's limit for the load (4 dB over its limit for the antennas: 8 dB on a typical board, 14 until it is set) one sweep in sixteen is sent and the rest are skipped
  and counted, so the load carries a sixteenth of what the same setting would put into it without a pause.
- **The antenna follows the count of triggers**, A and B in turn, whether or not a sweep is sent.
- I2C has its 4.7 k pull-ups on the head: 0x48 thermometer, 0x49 slow ADC, 0x50 serial number and **128 bytes** for calibration (addresses 0x00 to 0x7F;
  the upper half of the memory is read-only and ends in the serial number: its data sheet, 6.3). **Its first sixteen bytes are the board's label** (2026-12-29): `DS`, version 1, the band's letter, the board's number (two bytes, high first), the attenuator's
  settings in quarter decibels for 100 mW, for 250 mW and the least on the dummy load, a byte whose lowest bit says "stays at 100 mW", four empty, and a CRC-16 (CCITT, from FFFF) of the fourteen before it.
- **85 C at the thermometer: stop sending.** It reads 93 to 98 C when an allowed amplifier reaches 170 C inside, by `sim/plate.py`.
- **The slow ADC is set to its +-4.096 V range and to single inputs against ground** before it is believed: it wakes at +-2.048 V measuring input 0 against
  input 1, and two of its inputs (a third of the tuning voltage and a third of the 9 V rail) reach 3.0 V.

## Supplies

| pin | volts | at most | what for |
|---|---|---|---|
| V6 | 5.7 to 6.5 | 0.8 A with the amplifier asleep, 1.2 A with it awake and silent, 1.5 A at 250 mW, 1.7 A at full power (from its efficiency curve); allow 2 A. It steps by 0.5 to 0.7 A in 0.4 us each time PA_EN changes, 909 times a second | two 5 V regulators |
| V12 | **10.5 to 26** | 10 mA | the oscillator's tuning voltage. 12 V on the bench; **in flight the battery itself, 4S to 6S** (12.0 V empty to 25.2 V full), which is why the digitizer needs no converter for it |

All the head's regulators are linear. The digitizer's switching converter that makes V6 has to stay out of 50 kHz to 5.6 MHz or be
filtered; how far down is a number for the digitizer's design. **No order is asked of the two supplies**, for these reasons (2026-12-24, when the
digitizer's design asked): with V12 alone, the loop's op amp puts up to 9.4 V on the tuning pin of an oscillator that has no supply, and that pin is
rated 0 to 11 V with no word of the supply (HMC431, absolute maximum ratings); with V6 alone, the synthesizer's charge pump drives the op amp while
that is off, with 3.1 mA at most where the op amp's inputs stand 10 mA.

**The system's power comes in on one XT60 from a 4S to 6S battery, split off the flight battery** (Jason, 2026-12-24); a 12 V bench supply
should work as well, which it does: 12 V is the bottom of a 4S pack. The digitizer makes V6 from it with a switching converter. The pin
called V12 it does not have to make at all. All that pin feeds is one 9 V regulator drawing 5 mA for the oscillator's tuning voltage,
and a linear regulator cannot make 12 V from a 4S pack that is itself at 12 to 13 V when nearly empty: asking for "12 V" would have
cost the digitizer a second, step-up converter, one more thing that switches beside a receiver. So the head takes the battery on that
pin as it is. Behind the pin stand R4003 (100 ohm), then a 26 V suppressor and 50 V capacitors, then the regulator, which is good to
35 V. The resistor limits what the suppressor must carry when the battery's lead rings, and with the capacitors takes the motor
controllers' ripple off above some 300 to 600 Hz before the regulator takes off 50 dB more. It drops 0.5 V, so the pin wants 10.5 V at
least. The digitizer adds a fuse and its own suppressor at the XT60, **and keeps this pin under 60 V in any pulse**. What the head's own
protection is good for, from the suppressor's data sheet (Brightking SMAJ26A: it stands off 26 V, breaks down between 28.9 and 31.9 V
at 1 mA, and clamps at 42.1 V only at 9.5 A): with 100 ohm before it the current stays small, and between those two points its
voltage rises at most 1.07 V for each ampere. A lead that rings to twice a full pack, 50.4 V, sends 0.18 A through it and leaves
32.1 V at the regulator, or 34.0 V with the diode at 85 C (breakdown taken 6 % higher there: an estimate, its sheet gives no
coefficient); the regulator is made for 35 V in use and 36 V at most. A pulse has to reach 145 V at the pin before the regulator
sees 35 V with the diode hot, 324 V with it cold. Computed, not tried. (An outside review of 2026-12-24 found the earlier words,
"holds it under 36 V", resting on the 42.1 V of a listing.) (Until 2026-12-24 this pin was 10.5 to 13 V, with a 13 V suppressor
and 25 V capacitors.)

## On the bench, before there is a digitizer

Step by step, with the values to expect: [BRINGUP.md](BRINGUP.md). In short:

- A lab supply on V6 and V12 with its current limit at 2 A and 50 mA: 6.0 V and 12 V (V12 takes anything from 10.5 to 26 V).
- **A fan, whenever the board has power.** In still air the amplifier passes its maker's 170 C limit, and with it asleep the board still settles near 83 C (computed, `sim/thermal.py`).
- Loose leads from any 3.3 V FPGA board or microcontroller to the control lines.
- Six MMCX jacks: SYN (the sweep, about 0 dBm), CLK (50 MHz), and one leg each of I1, Q1, I2 and Q2. One leg is half of the pair's voltage.
- ECP5-2ADC-2DAC rev A takes two of the four at a time, **with its inputs set to high impedance**, and runs from CLK.
