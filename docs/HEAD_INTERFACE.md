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
the bench its access. **It is not a Raspberry Pi header and must not be mistaken for one**: 12 V is on pin 40. The boards' outline and
standoffs have to make that impossible, not a label.

## The boards' shape

| | mm |
|---|---|
| outline | 100 by 58, corners rounded 2 |
| holes | four for M3, 3.5 from each edge: 93 by 51 between them |
| connector | on the **back** of the head, along the south edge; pin 1 is 9.8 from the east edge and 3.3 from the south, pin 2 inboard of it |
| antenna jacks | transmit H and V on the north edge at 10.85 and 28.85 from the west; receivers 1 and 2 on the east edge at 11.5 and 29.5 from the north. They stand out 9.5 |
| height over the head's top | the shield covers: 6.0 over the transmitter and receivers, 5.1 over the synthesizer (Laird's catalogue) |

The digitizer lies under the head, parts facing down or away from the head's flat back. Between them air has to pass: the head makes 9.4 W
([LAYOUT.md](LAYOUT.md)). Two boards with the same header and different pins must not fit each other: the holes at 93 by 51 are no Raspberry Pi's (58 by 49).

## Echoes

- Four differential pairs. Each leg is 50 ohm behind a 3.3 nF capacitor with 536 ohm to ground on the head's side: the middle is at 0 V.
- Full scale: 2 V peak to peak between the legs.
- **The receiving end must be high impedance.** The 536 ohm and the 3.3 nF are the second high-pass filter, near 85 kHz. A 50 ohm
  input on each leg would move it to 500 kHz and halve what is left.
- Band: 50 kHz to 5.6 MHz. Range is 1.77 kHz a metre with the standard sweep.
- An echo farther away has a higher frequency. Which sign it has in I + jQ is settled on the bench with a cable of known length.

## Clock

The head owns the clock. The synthesizer multiplies the clock's noise by 116; the converters do not multiply it at all, so the oscillator
belongs beside the synthesizer. The digitizer runs its converters and FPGA from the pair, terminated in 100 ohm at its end. Every sample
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
| TX_SEL1, TX_SEL0 | 00 | 01: H antenna. 10: V antenna. 00: the dummy load and the calibration path. 11: a spare throw, 50 ohm. Change them only with PA_EN low, at most 25,000 times a second |
| CAL_CHOP | low | some 500 kHz in a calibration sweep; else low, which is off |

- Each has 330 ohm in series and 10 k to ground on the head. **Unplugged, or with an FPGA that is not configured, nothing is sent**: the
  amplifier is off, its input is at full attenuation and its output is on the dummy load. That is three things, any one enough.
- **On the dummy load, transmit only at 31.75 dB of attenuation.** The load is two resistors of an eighth of a watt.
- MISO, RAMP_FLAG and LOCK leave through 100 ohm. **They float until the synthesizer has been programmed** (its four multiplexed pins wake
  tri-stated): give the FPGA's three inputs pull-downs, and do not believe LOCK before the registers are written.
- **Nothing on the serial wires or the I2C while a sweep runs.** Their edges would be in the echoes.

**Two chips on one pair of serial wires.** The synthesizer has no chip select: with PLL_LE low it takes every clock as its own, and after a
full word it goes on writing into its next lower register. Its data sheet does not say what clocks do while PLL_LE is high. So an attenuator
setting is never sent as 8 bits alone. It is sent as the last 8 bits of a 24-bit *read* command to the synthesizer, where they mean nothing,
and then both PLL_LE and ATT_LE are pulsed. Each chip sees a whole and harmless word.

**Between sweeps.** The amplifier's maker wants its input quiet for 1 us before PA_EN falls and until 1 us after it rises. The attenuator does
that, 32 dB down. In the 100 us from one sweep to the next:

1. RAMP_FLAG falls. Attenuator to 31.75 dB: 2.4 us to send, 1.6 to settle.
2. 1 us later PA_EN low, then TX_SEL to the other antenna (0.3 us).
3. When the synthesizer is back at the start and settled, PA_EN high. 1 us later the attenuator to its setting.

That is about 11 us in all.

## The synthesizer: what the firmware must know

Found by the review of 2026-12-24 ([reviews/2026-12-24-first-principles.md](reviews/2026-12-24-first-principles.md)), which has a whole
register table, read from the data sheet and not yet tried on a part. None of this needs a change to the board.

- **It wakes asleep and mute.** POWERDOWN is 0 at reset whatever CE says: write R2 first. Nothing reads back until R39 has made MUXout a
  push-pull read-back pin (0x3A); then register 0 answers 0x18.
- **Every register is written, none trusted.** The data sheet gives two different reset values for three of them.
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
  5900 MHz". With a period of 1100 us that is a start of 5654.2160 or 5657.3410 MHz, not 5655 (`sim/boundary_spurs.py`).
- **An attenuator word is `0x80 0x00` and then the setting with its bits reversed**: a read of register 0, so MISO answers 0x18 each time,
  a free check of the wires. 4 dB is 0x08, 31.75 dB is 0xFE. Pulse PLL_LE after every word. ATT_LE stays low while the synthesizer is
  written, because the attenuator's shift register then holds whatever went by.

**Never less than 4 dB in the attenuator.** It is the 250 mW this radar is meant to use at most. At 0 dB the amplifier could ask its regulator
for the whole 1 A that is guaranteed. The digitizer's firmware enforces it.
- I2C has its 4.7 k pull-ups on the head: 0x48 thermometer, 0x49 slow ADC, 0x50 serial number and 256 bytes for calibration.

## Supplies

| pin | volts | at most | what for |
|---|---|---|---|
| V6 | 5.7 to 6.5 | 1.7 A typical with the amplifier at 0.85 A, an estimate for full power; allow 2 A | two 5 V regulators |
| V12 | 10.5 to 13 | 10 mA | the oscillator's tuning voltage |

All the head's regulators are linear. The digitizer's switching converter that makes V6 has to stay out of 50 kHz to 5.6 MHz or be
filtered; how far down is a number for the digitizer's design. No order is asked of the two supplies.

## On the bench, before there is a digitizer

Step by step, with the values to expect: [BRINGUP.md](BRINGUP.md). In short:

- A lab supply on V6 and V12 with its current limit at 2 A and 50 mA.
- **A fan.** In still air the amplifier passes its maker's 170 C limit (computed, `sim/thermal.py`).
- Loose leads from any 3.3 V FPGA board or microcontroller to the control lines.
- Six MMCX jacks: SYN (the sweep, about 0 dBm), CLK (50 MHz), and one leg each of I1, Q1, I2 and Q2. One leg is half of the pair's voltage.
- ECP5-2ADC-2DAC rev A takes two of the four at a time, **with its inputs set to high impedance**, and runs from CLK.
