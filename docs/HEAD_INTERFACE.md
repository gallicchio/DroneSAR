# The head interface

What crosses between an RF head and whatever is behind it: the digitizer in the air, a bench in the lab. This page is what lets a second
head exist (another band) and what lets the first one be tested before a digitizer does. `python3 head/build.py` checks the pin table
against the circuit. Levels are computed or from data sheets; **nothing is measured yet.**

**Status: draft of 2026-12-23, for DroneSAR-C rev A.** It is fixed when the head is ordered.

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

3.3 V logic. A high is 2.0 V or more, a low 0.4 V or less, never over 3.6 V.

| line | at rest | what it does |
|---|---|---|
| SCK, MOSI, PLL_LE | low | LMX2491: 24-bit words, latched by PLL_LE rising (its data sheet's timing) |
| ATT_LE | low | PE43711: its own word on the same two wires, latched by ATT_LE. It wakes at 31.75 dB, and is not touched while PLL_LE is used |
| RAMP_TRIG | low | rising edge starts the sweep the synthesizer has been loaded with |
| PA_EN | low | high: the amplifier is on. Raise it after RAMP_FLAG rises, drop it before the sweep ends |
| TX_SEL1, TX_SEL0 | 00 | 01: H antenna. 10: V antenna. 00: the dummy load and the calibration path. 11: a spare throw, 50 ohm. Change them only with PA_EN low, at most 25,000 times a second |
| CAL_CHOP | low | some 500 kHz in a calibration sweep; else low, which is off |

- Each has 330 ohm in series and 10 k to ground on the head. **Unplugged, or with an FPGA that is not configured, nothing is sent**: the
  amplifier is off, its input is at full attenuation and its output is on the dummy load. That is three things, any one enough.
- **On the dummy load, transmit only at 31.75 dB of attenuation.** The load is two resistors of an eighth of a watt.
- MISO, RAMP_FLAG and LOCK leave through 100 ohm.
- I2C has its 4.7 k pull-ups on the head: 0x48 thermometer, 0x49 slow ADC, 0x50 serial number and 256 bytes for calibration.

## Supplies

| pin | volts | at most | what for |
|---|---|---|---|
| V6 | 5.7 to 6.5 | 1.7 A typical with the amplifier at full power (its 0.85 A is an estimate) | two 5 V regulators |
| V12 | 10.5 to 13 | 10 mA | the oscillator's tuning voltage |

All the head's regulators are linear. The digitizer's switching converter that makes V6 has to stay out of 50 kHz to 5.6 MHz or be
filtered; how far down is a number for the digitizer's design. No order is asked of the two supplies.

## On the bench, before there is a digitizer

- A lab supply on V6 and V12 with its current limit at 2 A and 50 mA.
- Loose leads from any 3.3 V FPGA board or microcontroller to the control lines.
- Six MMCX jacks: SYN (the sweep, about 0 dBm), CLK (50 MHz), and one leg each of I1, Q1, I2 and Q2. One leg is half of the pair's voltage.
- ECP5-2ADC-2DAC rev A takes two of the four at a time, **with its inputs set to high impedance**, and runs from CLK.
