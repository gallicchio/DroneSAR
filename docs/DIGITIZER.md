# DroneSAR-D, the digitizer

The board under the radio head. It takes the head's four signals, turns them into numbers at 50 MS/s, thins them out, and sends them to the
recorder by Ethernet with the time and the motion they belong to. It also feeds and commands the head.

**Status, 2026-12-24: the circuit exists as a checked netlist (`digitizer/gen/circuit.py`, 431 parts). There is no drawn schematic, no layout and
no FPGA design for this board yet, and nothing is ordered. Every number here is computed or from a data sheet; nothing is measured.**
Parts for one board cost $149 at JLCPCB's prices that day, half of it the two converters.

    python3 digitizer/gen/circuit.py            the circuit's own checks, and the power tree
    python3 tools/prove_digitizer.py            can those checks fail? 45 planted faults; "sweep": every neighbouring pin pair exchanged
    $EM sim/digitizer_frontend.py               from the head's pair to the converter
    python3 sim/digitizer_power.py              the supplies: ripple, stability, heat

## The signal path

`head's pair -> 10 k -> driver (gain 1/4, one pole) -> 47 ohm, 2.2 uH, 82 pF (two poles) -> converter`, four times.

| choice | why | what it costs |
|---|---|---|
| **Two AD9251 (dual, 14 bits, 80 MS/s)**, not one quad with serial outputs | Every quad with serial outputs was out of stock at JLCPCB on 2026-12-24 (AD9253, AD9633, AD9259, LTC2171, HMCAD1520: none; AD9228 and AD9257: 3). The AD9238 of ECP5-2ADC-2DAC was in stock (52) at $64.66 against $36.28, with 12 bits | 32 data lines instead of 6 pairs, and 169 in stock: buy them with the head |
| **Both channels of a chip on channel A's pins**, one at each clock edge | Halves the lines: 16 a chip instead of 32, and one FPGA bank a chip | It is switched on over the serial port (register 0x14). If that failed, only channel A would arrive. So I1 and I2 are the two channel A's: with those alone the radar still makes images, 3 dB noisier ([HEAD_INTERFACE.md](HEAD_INTERFACE.md)) |
| **Converters and their FPGA banks at 1.8 V** | Small swings beside the signal, and the chip's control pins stand only their supply + 0.3 V | Nothing at 3.3 V may touch them; the checks see to it |
| **THS4521 driver at 3.3 V**, 1 mA each | The band ends at 3.6 MHz, so a fast amplifier would only be hotter | Its common mode is guaranteed from 1.0 V, so it runs at 1.07 V and not at the converter's own 0.9 V |
| **Gain of a quarter** | See below | The digitizer adds 0.2 dB to the receiver's noise instead of 0.06 dB |
| **Filter values chosen for four channels alike**, not for the least ripple | A calibration can take out a ripple all four share. What differs between I and Q is a ghost image | 0.16 dB of ripple where 0.5 is allowed |

**Why the gain is a quarter.** The first choice was a half, so that the head's 4 V filled the converter. But the head's amplifiers can swing
2.3 V a leg when something overloads the receiver, and a half would then put 2.5 V on a pin that stands 1.93 V. Clamping diodes would add a
capacitance that changes with the signal, at the one place where the four channels must agree. At a quarter the head clips before the converter is
in danger (0.19 to 1.90 V), with no part added.

Computed: 61 dB down from 46.4 MHz up, where strong Wi-Fi would fold onto the echoes (60 asked, with the head's pole; 60.2 with the coils 10 % low);
two channels agree within 0.004 dB and 0.02 degrees once the head's chopper has measured them.

## One clock

The head's 50 MHz comes in on its pair, goes to a fan-out chip (CDCLVD1204), and from there to both converters and the FPGA. The converters are
never clocked through the FPGA, whose own clocks jitter. The fan-out has a second input that the FPGA can drive, so the board can be tried with no
head on it. The FPGA also has a 25 MHz oscillator of its own: it runs Ethernet, and it notices if the head's clock stops.

## Power

    battery 12 to 25.2 V -> fuse, reverse protection, suppressor -> 6.12 V (TPS54560, 500 kHz)
        6.12 V -> switch with a current limit -> the head
               -> 3.3 V (TPS62913, 1 MHz) -> 1.8 V analog, 1.8 V digital, 2.5 V (linear)
               -> 1.1 V (TPS62913, 1 MHz), the FPGA's core
        battery -> 100 ohm -> the head's pin 40

**The converters switch inside the radar's band, on purpose.** Echoes lie between 150 kHz and 3.6 MHz, and so do switching converters with
reasonable parts. Rather than filter hard, all three are locked to the head's clock over a whole number (100 and 50), and a sweep's 1100 us holds a whole
number of their cycles (550 and 1100). Their ripple is then the same in every sweep, and it goes away with the average sweep, as the
transmitter's own leakage does. Until the FPGA runs, each converter runs on a resistor of its own.

Computed: 0.05 mV of ripple at the head, where 10 mV is allowed; 41 mV of dip when the amplifier is keyed; 14 W from the battery in use, 20 W at most.
Many of the loads behind that are estimates, marked in the script.

- **The reverse protection stands before the suppressor**, so a battery put in backwards blows no fuse: the transistor simply stays off.
- **The head's 6 V has a switch** (TPS259470): off until the FPGA asks, limited to about 2.5 A, and off above 6.4 to 6.9 V, since the head stands 7.0 V.
- **Every supply can be read** over one bus, with the battery's voltage and current. ECP5-2ADC-2DAC had nothing of the kind.

## FPGA and what leaves the board

LFE5U-25F in the 256-ball package, as on ECP5-2ADC-2DAC. `digitizer/gen/fpga.py` says which signal is on which ball, and why each bank has the voltage
it has. All lines that leave the board are on the top side, the one side that may be driven while the FPGA has no supply.

| block | choice | why, and the trade-off |
|---|---|---|
| Ethernet | RTL8211F as on ECP5-2ADC-2DAC, but a jack with its transformers inside (HR911130A) | Saves the area of a separate transformer. That jack was chosen for DroneChirp-ECP5 and is not proven by us |
| USB | FT2232H: programming and a serial line, with that board's three mistakes left out | Its reset now comes from the cable's 5 V. With no cable, in flight, the chip stays in reset. **57 in stock** |
| GNSS | a six-way plug for a ZED-F9P module: serial both ways, its time pulse in, and a mark out | The mark lets the module time one of our edges: a check on the time pulse that costs one wire. The cable to a SparkFun module is soldered at its end |
| Motion | ISM330DHCX on the board | Quieter and cheaper than the BMI088 it was held against |
| Autopilot | a second six-way plug, listening only | Only the autopilot's transmit line is connected, into a buffer. A check fails if any other pin ever is |
| Recorder | nothing on this board feeds it | It keeps a 5 V converter of its own, so its trouble and ours stay apart |

## How the circuit was checked

The rules are the head's: every supply within its part's range, every logic level against the one it drives, nothing driven while it is off. The first run
found two errors in 431 parts, which proves little. So faults were planted, as for the head, and **17 of 45 went unseen**: a crossed USB pair, a crossed
clock, a wrong Ethernet line. Each is electrically harmless and leaves a dead board.

`digitizer/gen/wires.py` therefore says the connections a second time, by pin number from the data sheets. Since that was written knowing the 17, the fair
test is the mechanical one: of 521 exchanges of neighbouring pins 512 are found (the other nine are on the spare header, where the order is free), and
all 204 omissions of a resistor, coil or bead. The pin tables of ten chips were also held against KiCad's own symbols, and agree.

**What none of this sees**: a missing bypass capacitor, a wrong footprint, a data sheet misread the same way twice, and whether the parts do what their
sheets say. The AD9251, TPS259470 and HR911130A have no exact footprint in KiCad; theirs are still to be drawn from the makers' drawings.

## Rules for the FPGA's design

1. The drivers (`DRV_EN`) stay off until the converters have their supply.
2. The head's switch (`HEAD_EN`) comes on first, and only then may any line to the head go high: `gateware/rtl/head_ctrl.v` keeps that rule already.
3. The converters are set over the serial port before use, and each group of settings needs a write of 0x01 to register 0xFF to take effect. The port then stays silent while recording.
4. The clocks to the three supplies start once the 50 MHz is steady, at 45 to 55 % duty, and go back to floating if it stops.
5. The bench clock is off whenever the head's is in use.
6. A pin that is only read is an `input`, never an `inout` left alone or assigned a plain `1'bz`: yosys ties such a bit to 0, and the FPGA then drives the pin low. The build
   stops on it with `gateware/check_inout.py`, as the head's does. (Found on ECP5-2ADC-2DAC, 2026-12-24; tried here with the same yosys)

## Next

The drawn schematic, the three footprints, then the layout: the head's outline (100 by 58 mm), holes and connector are fixed, and the converters go beside the
FPGA's left edge. Before that, Jason reads this page and asks.
