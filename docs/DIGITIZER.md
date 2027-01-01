# DroneSAR-D, the digitizer

The board under the radio head. It takes the head's four signals, turns them into numbers at 50 MS/s, thins them out, and sends them to the
recorder by Ethernet with the time and the motion they belong to. It also feeds and commands the head.

**Status, 2026-12-29: the circuit is checked (`digitizer/gen/circuit.py`, 437 parts, 339 nets) and drawn: 13 sheets and a block diagram
(`digitizer/hardware/DroneSAR-D.kicad_sch`), KiCad's rules 0 errors and 0 warnings, its netlist the same as the circuit's, pin for pin. The board is laid out and
routed (`DroneSAR-D.kicad_pcb`): KiCad's rules 0 errors, 0 warnings, 0 open. Two reviewers who did not draw it have read it, its FPGA design is written and simulated ([gateware/README.md](../gateware/README.md#the-digitizers-gateware)), and its order files are made. Nothing is ordered. Every number here is computed or from a data sheet; nothing is measured.**
Parts for one board cost $149 at JLCPCB's prices that day, half of it the two converters.

    python3 digitizer/gen/circuit.py            the circuit's own checks, and the power tree
    python3 tools/prove_digitizer.py            can those checks fail? 49 planted faults; "sweep": every neighbouring pin pair exchanged
    python3 digitizer/gen/draw.py               the drawn schematic, KiCad's rules, its netlist against the circuit (30 s); --only NAME: one sheet as a picture
    python3 digitizer/gen/prove_draw.py         ten faults planted in copies of the sheets (15 s)
    python3 digitizer/gen/dboard.py             the board from its plans and routes.json; python3 tools/pcb_check_d.py: KiCad's rules, and the board against the sheets
    python3 tools/mate_check.py                 its socket on the head's pins; tools/net_lengths_d.py: the fast lines; $EM tools/ground_check_d.py: ground; $EM sim/digitizer_supply_drop.py
    python3 gateware/digitizer_pins.py prove    can the FPGA do on each ball what the board asks? (20 s)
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
        battery -> a 50 mA fuse that comes back (F2) -> the head's pin 40

**The converters switch inside the radar's band, on purpose.** Echoes lie between 150 kHz and 3.6 MHz, and so do switching converters with
reasonable parts. Rather than filter hard, all three are locked to the head's clock over a whole number (100 and 50), and a sweep's 1100 us holds a whole
number of their cycles (550 and 1100). Their ripple is then the same in every sweep, and it goes away with the average sweep, as the
transmitter's own leakage does. Until the FPGA runs, each converter runs on a resistor of its own.

Computed: 0.03 mV of ripple at the head, where 10 mV is allowed; 41 mV of dip when the amplifier is keyed; 14 W from the battery in use, 20 W at most.
Many of the loads behind that are estimates, marked in the script.

- **The lead needs a fuse of its own at the pack.** F1 on this board breaks at most 50 A, and a flight pack gives more than that into a short. F1 protects the board; the
  fuse at the pack protects the lead and the aircraft.
- **It starts at 9.8 V and stops at 8.8**, with the worst part its sheet allows at 11.1 V, so every board starts on an empty 4S pack (12.0 V). Until the reviews of 2026-12-25 the worst one would have asked 12.1.
- **Pin 40 of the head's connector is the battery, always live.** F2 holds 50 mA and trips at 150. A 100 ohm resistor stood there first: a short would have put 6.8 W into it, and the head has 100 ohm of its own behind the pin.
- **Q1 has to survive a pack pushed on to the plug, not only a pack the wrong way round.** The empty 100 uF behind it draws 70 to 145 A for some 20 microseconds through its diode in likely cases (`sim/plug_in.py`,
  over leads of 0.4 to 1 uH, 30 cm of wire and more, with C101's losses at 0.1 ohm or more; a bare corner, 0.15 uH and no losses, gives 288). The AOD409 that stood here is rated for 60 A in pulses; the SQD50P06-15L (Vishay, same package and pins, 65 cents more) for 200. Two reviews had looked at Q1 with a steady current. The other
  way is a slow start by its gate: more parts, and the diode conducts before the gate has any say. Changed 2026-12-26, before anything was ordered.
- **The three coils saturate before their converters' current limits act** (L1 5.5 A, the limit 6.3 to 8.3; L2 2.4 to 3.0 and L3 4 to 5, the limits 3.7 to 5.1): only with a supply shorted on the board. They are moulded, so their inductance
  sags and does not collapse, and the limits still act cycle by cycle. In use L1 peaks at 3.3 A, and L2 and L3 carry 1.0 A and half their ripple. Larger coils would cost height under the head. Kept.
- **The 2.5 V regulator (LP5907) allows 10 uF at its output, and what stands behind a bead counts.** It had 10.8. C1011 at the FPGA is 1 uF now, not C2001 behind the bead: with the bead C2001 makes a resonance, near 120 kHz as it is
  (estimated from an ordinary bead's 0.35 uH) and near 245 with 1 uF, inside the echoes' band and on the clock's own supply. The head's circuit check had this rule and the digitizer's had not inherited it. Found 2026-12-26 by a hint of another board's session.
- **USB does not power the board.** The USB chip runs from its 3.3 V, so programming needs the battery input as well.
- **The reverse protection stands before the suppressor**, so a battery put in backwards blows no fuse: the transistor simply stays off.
- **The head's 6 V has a switch** (TPS259470): off until the FPGA asks, limited to about 2.5 A, and off above 6.4 to 6.9 V, since the head stands 7.0 V. After that it may stay off
  until `HEAD_EN` is cycled: a divider that lets it close again by itself could let 7.01 V through.
- **Every supply can be read** over one bus, with the battery's voltage and current. ECP5-2ADC-2DAC had nothing of the kind.

## FPGA and what leaves the board

LFE5U-45F in the 256-ball package; ECP5-2ADC-2DAC has the smaller LFE5U-25F in the same one. `digitizer/gen/fpga.py` says which signal is on which ball, and why each bank has the voltage
it has. The lines to the head, to the satellite receiver and to the autopilot are on the top side, which may be driven while the FPGA has no supply; the plugs for the bench (JTAG, serial) are elsewhere.

| block | choice | why, and the trade-off |
|---|---|---|
| Ethernet | RTL8211F as on ECP5-2ADC-2DAC, but a jack with its transformers inside (HR911130A) | Saves the area of a separate transformer. That jack was chosen for DroneChirp-ECP5 and is not proven by us |
| USB | FT2232H: programming and a serial line, with that board's three mistakes left out | Its reset now comes from the cable's 5 V. With no cable, in flight, the chip stays in reset. **57 in stock** |
| GNSS | a six-way plug for a ZED-F9P module: serial both ways, its time pulse in, and a mark out | The mark lets the module time one of our edges: a check on the time pulse that costs one wire. The cable to a SparkFun module is soldered at its end |
| Motion | ISM330DHCX on the board | Quieter and cheaper than the BMI088 it was held against |
| Autopilot | a second six-way plug, listening only | Only the autopilot's transmit line is connected, into a buffer. A check fails if any other pin ever is |
| Recorder | nothing on this board feeds it | It keeps a 5 V converter of its own, so its trouble and ours stay apart |

**The FPGA is the LFE5U-45F since 2026-12-31** (Jason: "Tell DroneSAR to upgrade to the 45F"), for the LFE5U-25F on the same pads. What it gives: 44 k logic cells for 24 k, 72 multipliers for 28, 108 blocks of memory for 56, four clock generators for
two. Nothing written so far needs them; a ball grid cannot be changed for a larger one later. In Lattice's two pinout tables (FPGA-SC-02033, -02034) all 256 balls have the same supply, bank and pair partner. A2, A15, B1, B2, B3, B14, B15 and B16
gain an input for a clock generator and B15 loses one of the slave serial port's, none of which we use. So no track moved: the board file differs in the chip's name and code, and in the date.

- **More room is not more power.** The 45F takes about 39 mA more at rest at 1.1 V (Lattice's table, as the session of ECP5-2ADC-2DAC read it). The copper of that supply and the heat are checked for 1 A on the core, and both are at their limit there (below, and under Heat). So
  1 A stays the ceiling, and it is rule 12 for the FPGA's design. The estimate for the present gateware is 0.44 A.
- **A bit file is for one of the two chips**: the JTAG number is 0x41112043, the 25F's 0x41111043.
- **JLCPCB has none on its shelf**: it is bought ahead (C1550826, $28.77 by its catalogue, the 25F $24.06), and may be refused. Then the git tag `digitizer-25F` is this board with the smaller chip, of which 658 were free that day; the gateware fits that one too.

## How the circuit was checked

The rules are the head's: every supply within its part's range, every logic level against the one it drives, nothing driven while it is off. The first run
found two errors in 431 parts, which proves little. So faults were planted, as for the head, and **17 of 45 went unseen**: a crossed USB pair, a crossed
clock, a wrong Ethernet line. Each is electrically harmless and leaves a dead board.

`digitizer/gen/wires.py` therefore says the connections a second time, by pin number from the data sheets. Since that was written knowing the 17, the fair
test is the mechanical one: of 521 exchanges of neighbouring pins 512 are found (the other nine are on the spare header, where the order is free), and
all 204 omissions of a resistor, coil or bead. The pin tables of ten chips were also held against KiCad's own symbols, and agree.

**What none of this sees**: a missing bypass capacitor, a wrong footprint, a data sheet misread the same way twice, and whether the parts do what their
sheets say. The AD9251, TPS259470 and HR911130A have no exact footprint in KiCad; theirs and the XT60's are drawn from
the makers' drawings and measured back (`digitizer/gen/footprints_d.py`).

### What reading the drawn sheets found

On 2026-12-25 each sheet was read against the data sheets, block by block, and three faults came out that no rule had caught. All three are mended, each is a check now, and each check was tried on a
planted fault.

| fault | what would have happened | mended by |
|---|---|---|
| The FPGA's lines SYNC3 and SYNC1 went straight to the enable pins of the converters that feed the FPGA | An image in the flash whose pin rests low for 10 us switches the 3.3 V off, loads again and does it again. The USB chip that would replace the image runs from the same 3.3 V | a capacitor in each line (C207, C307) and another divider: the pin comes back over its threshold within 6.6 us, whatever the FPGA does |
| SYNC6 reached the 6 V converter through 10 pF as a square | A square through a capacitor centres on 0 V: 1.0 V high where up to 2.0 is needed, -1.7 V low where -0.3 is allowed. The converter would not have followed, and its ripple would have stood among the echoes | 18 pF, and narrow pulses instead of a square (rule 4) |
| The pull-up of the USB chip's memory stood on the wrong side of the 2.2 k | A zero read as up to 0.90 V where 0.8 V is the limit | the resistor moved to the memory's side. ECP5-2ADC-2DAC has it as ours had |

**Two of the three had passed a reading of the text and showed in the maker's figure.** The first two are one lesson: ask of every pin of the FPGA whether it can take away what the FPGA needs to be loaded again.

## Heat

[`sim/digitizer_thermal.py`](../sim/digitizer_thermal.py) solves the laid board as one conducting sheet with a different air on each face. **Computed, not measured, and rough**: the air's part is a guess
and so are several of the loads.

| case | heat | board, mean and hottest | D2 junction | U1 junction | U10 junction | U4 junction | U40 junction | U21 board | U60 board | nearest to its limit |
|---|---|---|---|---|---|---|---|---|---|---|
| the bench, still air of 25 C, no head | 4.1 W | 56, 65 C | 72 C | 66 C | 66 C | 69 C | 68 C | 55 C | 59 C | U60: 59 of 85 C |
| in the stack, moving air of 40 C under it, the plate at 75 C over it | 4.1 W | 66, 75 C | 82 C | 76 C | 76 C | 80 C | 78 C | 66 C | 69 C | U60: 69 of 85 C |
| the same, every part at its most at once | 6.5 W | 78, 92 C | 103 C | 94 C | 100 C | 91 C | 95 C | 78 C | 84 C | U10: 100 of 100 C |
| in the stack with no fan, 40 C, the plate at 110 C | 4.1 W | 104, 114 C | 121 C | 114 C | 114 C | 117 C | 116 C | 104 C | 107 C | U60: 107 of 85 C **over: U10 U21 U22 U50 U20 U60 Y1** |

- **On the bench it needs no fan. In the stack it needs the same moving air as the head**: with it the board stands 26 degrees over the air, some 20 from its own 4 W and 6 from the head's plate over it.
  Without it the lower face cannot give those 4 W away and seven parts pass their limits.
- **The FPGA is the one to watch.** Its limit is 100 C, and with 1 A on its core and every other part at its most it gets there. The ECP5 has a thermometer of its own (the DTR block): the gateware reads it,
  reports it, and takes the head's supply away at 95 C.
- The Ethernet chip's sheet also asks for air of no more than 70 C. In the gap beside the plate that is not far off, which is one more reason to keep the gap's north side open.

## Rules for the FPGA's design

1. The drivers (`DRV_EN`) stay off until the converters have their supply.
2. The head's switch (`HEAD_EN`) comes on first, and only then may any line to the head go high: `gateware/rtl/house.v` waits 30 ms after the switch and `core.v` opens the lines only then.
3. The converters are set over the serial port before use, and each group of settings needs a write of 0x01 to register 0xFF to take effect. **Their clock leaves together with their data (0.1 ns apart): register 0x17 = 0x87 moves it 4.48 ns, into the middle
   of the 10 ns for which a word stands.** The port then stays silent while recording.
4. The clocks to the three supplies start once the 50 MHz is steady. **SYNC3 and SYNC1 are 50 % squares, 50 MHz over 50. SYNC6 is a pulse of 60 to 100 ns every 2 us, never a square**; its converter
   switches on at the pulse's end. When the 50 MHz stops they rest, high or low: the capacitors make either harmless.
5. The bench clock is off whenever the head's is in use.
6. A pin that is only read is an `input`, never an `inout` left alone or assigned a plain `1'bz`: yosys ties such a bit to 0, and the FPGA then drives the pin low. The build
   stops on it with `gateware/check_inout.py`, as the head's does. (Found on ECP5-2ADC-2DAC, 2026-12-24; tried here with the same yosys)
7. After `HEAD_EN` the head's lines wait 30 ms. After an overvoltage the head's switch raises no flag: take `HEAD_EN` low and lift it again.
8. The Ethernet chip's reset is made twice. R4031 with C4031 (4.7 k, 4.7 uF) hold it low for some 20 ms after power, 12 with the capacitor at its least, where the chip's sheet asks 10: so it is right even while the FPGA still loads. Then `ETH_RST` holds it low for 20 ms more, and 130 ms pass before its registers are touched, 22 for the capacitor to fill and the sheet's window of 100 among them. **R4037, 330 ohm, stands between the FPGA's pin and the capacitor**, so that the pin does not empty it with nothing in between. (Until 2026-12-29: 1 uF, 4.4 ms, no resistor. The session of ECP5-2ADC-2DAC, which has the same chip, saw it.) The gigabit lines need `SLEWRATE=FAST`. **The chip's straps already put 2 ns on both clocks** (TXDLY and RXDLY high): send clock and
   data edge on edge, and never shift the received clock by 2 ns again. What the receiving side wants is a small delay of the data, for the FPGA's own clock tree, as on ECP5-2ADC-2DAC (its REVB row 9).
9. No pull-up on `IMU_INT1`: the motion sensor reads that pin as it wakes. At most 8 global clocks.
10. The headers J7 and J8 are not on the FPGA's top side: drive nothing into them while the board is off.
11. Read the FPGA's own thermometer (DTR) once a second, send it with the monitors' readings, and take `HEAD_EN` low at 95 C. (Its code 45, by the table in Lattice's note FPGA-TN-02210, read in its older edition TN1266 of 2015;
    the note gives no accuracy. On ECP5-2ADC-2DAC it read 50 C on 2026-12-25)
12. **The core draws 1 A at most.** Its copper and the heat are checked for no more, and the 45F has room for a design that asks more. Before a much larger one flies: read the DTR thermometer and the battery's current, which the board reports, with that design and with the present one.

The first eleven are kept by `gateware/rtl/house.v` and `digi_top.v`, and `firmware/test/test_digi.py` tries them against models (2026-12-25).

## The board

**What the plotted files say** (`tools/plotted.py`, 2026-12-26; everything before it asked KiCad's file): every net is in one piece and no two are joined, 0.20 mm and more from every hole to another net's track. Under the Ethernet chip, whose pins
stand 0.4 mm apart, thirteen vias in its pads come to 0.175 mm from the next **pad** on the outside. JLCPCB's page asks 0.20 mm between a hole and a track and has no word for a pad. Kept: the copper gap there is 0.10 mm, as allowed, it is
drawn in one picture and so cannot wander, and a hole that wanders by the 0.075 mm of its ring stays in its own copper. The 3.3 V plane keeps 0.5 mm from the screw holes: at 0.21, as it was, a thread that cuts into the wall
would have joined it to the screw. No track passes under the USB connector's shell on its own face: `GNSS_MARK` did, under mask alone, and goes by the back now (`tools/under_metal.py`).
The Ethernet jack rests on two plastic ribs and on a metal strip at its mouth, with only ground below the strip. Its walls and the tabs by its posts end 0.25 mm above the board as drawn, and the drawing's tolerance is 0.25 mm too. Eight lines
leave under the back wall, and the green lamp's runs under one tab as well, so silkscreen ink lies over them there.

100 by 66 mm, six layers on JLCPCB's JLC06161H-3313, drawn as seen from the lower face. The holes, the connector and the north edge are the head's; it is 8 mm deeper to the south, because at
58 mm the west and the middle were 75 to 94 % covered with parts and left no room for vias and copper.

| choice | why | what it costs |
|---|---|---|
| **All parts on the lower face**, but the head's socket and 27 small capacitors | The Ethernet jack is 13.5 mm high and there are 11 mm under the head. The 27 stand straight behind the chips' pins | A second side to assemble: about $34 an order, from the head's fee table |
| **The thin stack-up (3313)**, not the head's 7628 | A 50 ohm line is 0.15 mm wide and passes between two balls, where 0.30 would not; a capacitor's loop is half as high | The 100 ohm pairs are 0.12 mm wide, near what is etched well |
| **Two whole ground planes** (In1, In4), one under each outer face | Every fast line runs on an outer face, 0.1 mm over ground, the whole way | Two of six layers carry nothing else |
| **Supplies as regions of one layer** (In2), slow lines beside them (In3) | Each supply is wide and stands 0.11 mm from ground | 2.5 V had no room and is a 0.3 mm line: 5 mV lost of 20 allowed |
| **Vias in pads, filled and capped** | The shortest way from a capacitor to its plane | The order must ask for "Epoxy Filled & Capped" |
| **The mask opened 0.04 mm round each ball's land**, not KiCad's 0.075 | Between two balls the nearest copper is 0.137 mm from a land, and JLCPCB asks 0.09 from an opening to the next track; nearer, the track's edge can lie bare beside a ball and solder can join them. Now it has 0.097 | The mask may lie 0.04 mm off its place before it touches a land, where it had 0.075. JLCPCB images it by laser and offers openings as small as the land |
| **The lines choose the balls** | With the balls fixed 40 slow lines stayed open. Each now ends at a ball its way reached, inside the bank it needs | `digitizer/gen/fpga.py` is the only list of balls to trust |

The sheets as one PDF: [DroneSAR-D_schematic.pdf](DroneSAR-D_schematic.pdf). Its second page is the one to read first. On every sheet blue boxes say why, yellow ones what and how much,
green ones what is on the wire, red ones what to mind.

[`digitizer/docs/LAYOUT_REVIEW.md`](../digitizer/docs/LAYOUT_REVIEW.md) holds the board against each data sheet's layout section, with distances measured in the file: 53 rules, 13 not followed, each with
its reason. The loss along each supply's copper is computed (`sim/digitizer_supply_drop.py`): at most 22 mV of 60 allowed on the head's 6 V, 14 of 50 on the board's own, 6 of 20 on the FPGA's 1.1 V.
The same script asks that no via carries over 1 A (the fullest has 0.47) and that no inner copper carries over 2 A/mm. **The core's 1.1 V is at 1.95 of those 2**, among the FPGA's vias, if the core
draws 1 A; the estimate for the present design is 0.44.

**The balls were tried with the real tools** (`gateware/digitizer_pins.py`, 2026-12-25): a design that does nothing useful and uses all 109 signal lines with the cells the real one needs. nextpnr places,
routes and packs it; the slowest margin is 153 MHz where 100 is asked. nextpnr also accepts a double-rate cell on balls that have none, so the script checks that itself.

## Next

Jason reads this page and the sheets and asks; then the order, whose files are ready (`digitizer/mfg/`). The reviewers' findings are answered in
[`design_reviews/`](../design_reviews/README.md).

**The Ethernet jack needs no measuring before the order.** The maker's drawing contradicts itself on the four lamp pins (the inner two 8.17 mm apart in numbers, 9.0 in its view from below,
which would miss our holes). A [published board](https://github.com/marsohod4you/GigEth-Shield-Board) settles it: its photograph shows a real HR911130A soldered in, and its file has
1.02 mm holes at the written places, where ours are 1.2 mm.

On the bench: how steeply the FPGA's 2.5 V rises (30 mV/us at most), the levels at the three converters' clock pins, the order in which the supplies start. The pin of the 6 V converter is
taken as 2 to 6 pF, an estimate, and its first pulse comes within 0.03 V of the pin's rating.
