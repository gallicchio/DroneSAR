# Gateware and host software

Two designs live here. **The head's controller** comes first on this page; **the digitizer's gateware**, which contains it, has [its own part](#the-digitizers-gateware) below.

# The head's controller

Written and simulated 2026-12-24, before any board exists. **On 2026-12-25 the controller ran in a real FPGA for the first time, without a head (below); it has never met a head.** What it is for: the first head
on the bench needs something that keeps its rules ([`docs/HEAD_INTERFACE.md`](../docs/HEAD_INTERFACE.md)) while a person tries
things, and the digitizer will need the same logic later. Writing it now, against models of the head's chips, is also a check of
the head before it is ordered: a controller that cannot be written to the interface means the interface is wrong.

| file | what |
|---|---|
| `rtl/head_ctrl.v` | **The controller.** Every sweep: amplifier on, attenuator to its setting, trigger, wait for the synthesizer's flag to rise and fall, attenuator to 31.75 dB, amplifier off, transmit switch to the next antenna. 32-bit registers; the map is at the top of the file |
| `rtl/head_spi.v` | One 24-bit word on SCK and MOSI at 8.3 MHz, then PLL_LE, or PLL_LE and ATT_LE together |
| `rtl/clk_watch.v` | Is the head's clock running, and at 50 MHz? Holds every line low when it is not |
| `rtl/uart_bridge.v` | The registers on a serial line, as text a person can type: `W 0C 00000020` answers `K`, `R 20` answers eight hex digits |
| `rtl/head_bench_top.v` | The four above as one design for a bench: 2,000 look-up tables and 860 flip-flops (8 % of the smallest ECP5 in use here), no memory, no PLL |
| `bench/` | That design on ECP5-2ADC-2DAC rev A: a wrapper and its pins. `./build.sh` makes `build/head_bench_ecp5.bit` (100 MHz reached where 50 is asked) |
| `test/models/` | **The head as its controller sees it**: the LMX2491 and the PE43711 from their data sheets, the header from the netlist, and 25 rules that count every breach. Written by a separate agent that was not shown the controller; `MODELS.md` there says what each rule is and what the data sheets leave open |
| `test/tb_*.v` | The tests: below |
| [`../firmware/dronesar_head/`](../firmware/dronesar_head) | The host's side in Python: `lmx2491.py` makes the synthesizer's registers from a sweep's description; `ctrl.py` is the driver (`Head`), over a serial port or over the simulation |
| `../firmware/test/` | The driver's tests, among them the driver against the simulated design |

## What the controller does, and when

With the period at 1100 us and everything at its reset value (times from the simulation, from the trigger):

| at | what |
|---|---|
| -12.0 us | LOCK has been high for 5 us, no fault stands, the switch has rested 1 us: **PA_EN high** (the attenuator is at 31.75 dB) |
| -11.0 to -8.0 us | the attenuator's word; **latched at its setting** at -8.0 us; settled 1.6 us later |
| 0 | **RAMP_TRIG rises**, exactly PERIOD clocks after the last one |
| +20 us | RAMP_FLAG rises (the synthesizer's lead-in is over). From here the serial wires are still |
| +1000 us | RAMP_FLAG falls |
| +1003 us | the attenuator is back at 31.75 dB |
| +1006 us | **PA_EN low**, 3 us after it (1.6 us of settling and the amplifier maker's 1 us of quiet, with room) |
| +1007 us | the transmit switch moves to the next sweep's antenna, and rests |

The choices in it, each with what it costs:

- **In logic, not in the host's software.** A serial port, a Python program and an operating system cannot promise 20 ns, and the
  rules are about microseconds. The host sets things up and looks on; the cost is that every rule has to be thought of beforehand.
- **PA_EN is cleared by the pins themselves when LOCK is low while RAMP_FLAG is high**: an asynchronous clear, no clock between.
  The synchronized copies would be 40 to 60 ns later, and the simulation's rule allows 20. The cost: at that instant the amplifier is
  switched off with a signal at its input, which its maker asks not to do (the model's rule V1). The interface's two rules cannot
  both be kept then, and staying in the band wins. Every other way off goes through the attenuator first.
- **The trigger is never late and never early**: a counter on the head's own clock, so that the spurs of `sim/boundary_spurs.py`
  stand still from sweep to sweep. A sweep that cannot be sent (no LOCK, a fault, the load's rest) still gets its trigger and is
  counted in SKIPPED; only while an emergency is tidied up are triggers withheld, and they come back on the same grid.
- **The antenna follows the count of triggers**: A, B, A, B, whatever is skipped. So a recorder that counts `sweep_tick` knows
  the polarization without being told.
- **The host programs the synthesizer; the controller does not know its registers.** The sweep is a setting (`lmx2491.Sweep`).
  The controller only measures what comes back: T_RISE and T_FALL are the flag's times in clocks, and FLAG_BY is how long it waits
  for the flag before it calls the synthesizer dead.
- **What it refuses**, whatever is written: under 4 dB with the amplifier on; under 8 dB on the dummy load more than one sweep
  in sixteen; the amplifier on the switch's spare throw at all (its resistor bears a fifth of a watt; sweeps asked for there are
  counted in SKIPPED); a move of the switch with the amplifier on; a word on the serial wires during a flag; a word of the host's while
  sweeps run; to go on when the host is quiet for WDOG sweeps.

## What writing and simulating it found

In the head and its interface (now in `docs/HEAD_INTERFACE.md`, "What the controller's logic must also do"):

1. **The controller is clocked by the head, and the head's clock stops when the head loses power.** Logic without a clock keeps
   its outputs: PA_EN high into a dead head, and still high when the power comes back to a synthesizer that has forgotten
   everything. Hence `clk_watch.v` and a second clock, which also refuses a clock that is not at 50 MHz: on the bench the head's
   clock comes in through a comparator, and a comparator with nothing at its input makes edges of its own. The digitizer has to
   have a second clock too.
2. **A reset does not undo a trigger.** Reset 0 to 20 us after a trigger, the controller sent its first word just as the flag
   rose (the reset test, 100 of 2400 reset times). It now waits until the flag has been down for 82 us before any word it sends unasked.
3. **Read-back cannot be relied on to tell which way round it comes.** The data sheet says neither on which clock edge the data
   moves nor which bit is first, and register 0's fixed 0x18 reads the same from both ends. `head_spi` samples MISO in both halves
   of SCK and the driver takes the one that reads 0x18, then reads register 39 for the bit order.
4. **Lock first, then ramp.** Written in the data sheet's one pass, the frequency jumps from the part's waking value to ours with
   the ramp already enabled. The driver now writes everything with RAMP_EN off, R16 last; then RAMP_EN, and R16 again.
5. **The synthesizer takes the trigger with its own 100 MHz clock**, and nothing says how near its edge our trigger falls: that
   depends on the FPGA's pin. If it is near, the sweep starts 10 ns early or late at random. T_JITTER counts the sweeps whose
   flag came at another clock than the sweep before; if it counts, the trigger needs a delay at its pin.

In the controller itself (each found by a test, and fixed):

6. A sweep whose turn came before the last one was tidied up was neither sent nor counted, and the antennas lost step.
7. At RUN the switch went to antenna B for 20 ns and then to A; at RUN with the chopper asked on an antenna, one edge of
   CAL_CHOP got out before the switch had left the load.
8. A missing flag kept the amplifier on for a whole period; now 40 us, and it is taken off in the proper order.
9. The bench top read two signals inside the controller by their path: simulation allowed it, synthesis tied them to nothing.

## Running the tests

    cd gateware && ./run_tests.sh          everything but the long one (4 minutes at the lowest priority)
    ./run_tests.sh all                     and the driver against the models, twice (2 to 15 minutes more)
    ./build.sh                             the bitstream for ECP5-2ADC-2DAC (1 minute); it stops if yosys tied an inout pin to a constant (check_inout.py)

| test | what it shows |
|---|---|
| `firmware/test/test_lmx2491.py` | The register calculator against the table a reviewer derived from the data sheet (every byte), against `sim/boundary_spurs.py`'s closed form and its quiet start frequencies, and against its own decoder |
| `test/models/run_selftest.sh` | The models' own: each rule is broken on purpose and must be caught |
| `test/tb_uart.v` | The serial bridge: what is typed and what must come back, wrong lines refused |
| `test/tb_smoke.v` | The controller alone with the least head there can be; prints the timeline above. Then sweeps are asked for on the switch's spare throw and none may be sent |
| `test/tb_reset.v` | **A reset at every one of the 2400 clocks of a shortened period**: on the next clock every line is low, the one word that follows comes with the flag down, every register reads as at power-on |
| `test/tb_key.v`, `test/prove_key.py` | The carrier that stands still: its walk, its limits, what is refused, LOCK falling under it at forty moments, a reset at sixty; and fourteen planted faults (3 min) |
| `firmware/test/test_sim.py` | **The host's own Python against the design and the models**, through the lines a serial port would carry: wires and registers, a standing carrier and two letters of Morse, sweeps on H and V, a burst, the board's own limits of power (14 dB until they are set, a key to set them, not while sweeps run), the load's rule, the chopper, the spare throw, LOCK lost in a sweep and between sweeps, a quiet host, refused writes, a synthesizer that does not sweep, the head's supply cut in the middle of a sweep. The models count four kinds of breach in the whole run, each expected and checked to be only that: the amplifier taken off at once when LOCK fell (V1), the instant the supply went (V13, V19), and the triggers the test itself sent to a synthesizer it had disabled (V21) |
| the same with `ALT` | The models told to read their data sheets the other way wherever those leave it open: read-back on the other edge and lowest bit first, clocks ignored while PLL_LE is high, the last byte acting at its eighth clock, a later and remembered trigger, the ramp started by RAMP_EN |

## On the bench

`bench/ecp5_2adc_2dac.lpf` has the pins: the head's CLK jack to the board's CLK IN, twelve leads from the two Pmod sockets to
the header, the USB's serial channel. Then, from `firmware/`:

    from dronesar_head.ctrl import Head, UartBus
    h = Head(UartBus("/dev/ttyUSB1"))
    h.check_wires()                                        # register 0 answers 0x18
    h.program(lmx2491.Sweep(low_hz=None))                  # the first time with the ramp's limits wide open
    h.start(armed=False)                                   # triggers only: look at SYN on the analyzer
    h.set_limits(5.25)                                     # what step 7 of the bring-up measured on this board; without it 14 dB is the least that is used
    h.start(att_db=31.75, antennas=("load",), sweeps=1)    # one sweep with the amplifier on, into the load
    h.status()
    h.tune(5787.5e6); h.carrier("load", 5)                 # a carrier that stands still, 5 s into the load at 31.75 dB

LED 0 blinks while the head's clock is missing, and the serial port does not answer then.

### How much power a board may send is the board's own number

One attenuator setting gives 15 to 30 dBm from board to board, by the parts' limits. Until 2026-12-28 the controller held a fixed floor of 4 dB. That fits a typical amplifier and nobody else: 84 boards in 100 would
have reached 100 mW over the whole sweep and 28 of them 250 mW, where 100 and 83 do with their own number, and the strongest would have sent 2 W at 4 dB (`sim/tolerance.py`). So the floor is a register, `LIMITS`:

- **After every reset it is 14 dB**, for the antennas and for the dummy load: safe on the strongest board. A power cut, a lost clock or a new bit file all bring it back.
- **It changes only by a write that carries a key** (`4C4D` in its upper half) and only while no sweeps run. A stray word changes nothing and is reported as a fault.
- **What the host asks for never matters**: a sweep with less attenuation than the floor is sent with the floor's.

The trade-off: a host that forgets `set_limits` gets a weak radar, not a broken one.

### A carrier that stands still: the call sign, and the bench

47 CFR 97.119 wants the operator's call sign at the end of a transmission and every ten minutes. The plan had promised it in Morse from the start, and on 2026-12-29 a search found no code that did it; worse, the controller could not have: it lets the amplifier
on only inside a sweep that the synthesizer answers with its flag. The same rule stood in the way of the bring-up, whose steps 7 and 8 ask for a standing carrier. So there is one register more, `KEY`:

- **A carrier for a stated time, 335 ms at most, that ends by itself.** A host that dies in the middle of a dash leaves nothing on the air. To hold a carrier longer it asks again.
- **It is walked, not switched.** The amplifier's maker wants no signal at its input when it is switched on; and a carrier switched hard clicks far beside its frequency. So the amplifier comes on behind 31.75 dB, and the attenuator goes to its setting a quarter
  decibel each 41 us (its maker's fastest), 3.6 ms for 22 dB, and home the same way. The part of the power that lies more than 5 kHz off falls from -35 to -54 dB (`sim/key_click.py`). A dot is 67 ms, so nobody hears the edges.
- **Every rule of the sweeps holds**: the board's own limits, the load's, never on the spare throw, LOCK falling takes the amplifier off without waiting for a clock. It needs a key, as the limits do, and is refused while sweeps run.

The trade-off against the cheaper way, a sweep without a slope chopped into dots by the host: that needs no new logic, but its flag blinks 909 times a second, so the listener hears a buzz with gaps and not a tone, and the host's timing decides when the amplifier goes off.
Tests: `test/tb_key.v` (with `test/prove_key.py`: fourteen planted faults, each found), `firmware/test/test_sim.py` against the models of the chips, `firmware/test/test_digi.py` over the network, and `firmware/test/test_morse.py`, whose listener shares nothing with the
sender and reads the letters back by their lengths. **And on a real FPGA, 2026-12-29, 06:47**: that board's board A, with LOCK pulled up and nothing on its sockets, spelled DE N0CALL at 18 words a minute; the amplifier's line, read over the serial port as
fast as that goes, gave the same letters to the same decoder. What a listener hears of it needs a head.

### Before there is a head

`./build.sh selfclk` makes a second design, `bench/head_bench_selfclk.v`, that needs nothing but the board, its USB and one SMA cable from CLK OUT to CLK IN: it makes the
head's 50 MHz itself from the board's 25 MHz and sends it round by the cable. The host takes that clock away by holding the serial line low for more than 10 ms, and gives it back
by letting go. So what `clk_watch.v` is for, a head that loses its power, can be tried by a program. `./build.sh selfclk_lock` is the same with LOCK pulled up at the pin: the
controller then believes in a synthesizer that never answers its trigger, and must take the amplifier back.

    openFPGALoader -c ft2232 build/head_bench_selfclk.bit       the FPGA's own memory only: gone at the next power-up. Both Pmod sockets empty
    python3 ../firmware/test/try_board.py PORT                  half a minute; `sim` in place of PORT runs the same steps on the simulated design (2 min)

**Done on 2026-12-25, 15:40 to 15:42, on that board's board A: every step passed, with both designs.** Each run wrote and read back 1500 random register values without an error. A line held low for 7.5 ms left the clock on
twenty times out of twenty; 15 ms stopped it, and the controller came back by itself, reset, twenty times out of twenty. Three runs of ten seconds counted 909.04 to 909.13 triggers a second for 909.09 (the USB's delays make
the last digit uncertain). With LOCK pulled up one sweep began, no flag came, and the controller reported the amplifier's line taken back; no oscilloscope looked at the pin. `head_bench_ecp5.bit`, with no clock on CLK IN, stayed silent.

It shows that the design configures, that the serial port and the registers work, that a lost clock is caught and the controller begins again by itself, that triggers come at
909.09 a second by the host's clock, and that the amplifier's line stays low without LOCK. It does not show the wires to a head, nor two clocks that drift against each other: both
come from one oscillator here.

**The sockets of that board's rev A are mirrored against the Pmod standard.** The head goes on loose leads, pin by pin from the `.lpf`; a ribbon or an adapter for standard Pmods
would put 3.3 V and ground on signals.

### What the models' author found

The models in `test/models/` were written by another agent from the data sheets and the netlist, without seeing the controller
([`MODELS.md`](test/models/MODELS.md) has its page citations and its list of what the data sheets do not say, each a parameter).
What it reported, filed here the same hour; the first four were checked again in the data sheets' text:

- **Four reset values contradict each other in the LMX2491's data sheet, not three**: register 70 is 0x08 in the map and 0x10
  by its fields' table. It changes nothing (every register is written), and `docs/HEAD_INTERFACE.md` now says four.
- **From where a ramp limit is counted is not said.** Read from the start frequency, the review's register table sweeps
  5712 to 5972 MHz and jumps 52 MHz at each start (`test/models/review_table.v` runs both readings). The bring-up's step 5 now
  makes the first sweep with the limits wide open.
- **The attenuator's "25 kHz switching rate"** may be a least interval of 40 us between two changes (rule V18). The
  controller leaves 89 us and 1011 us; the interface document had allowed 11 us.
- **A software reset also puts the read-back pin to sleep**: the presence test (register 0 reads 0x18) must come after
  register 39 is written. The driver's `check_wires()` does it in that order.
- **Where the trigger falls between two edges of the synthesizer's 100 MHz clock** depends on three delays nobody has
  measured; its rule V21 keeps 1 ns on an estimate of 3 ns. The same doubt as item 5 above, from the other side; the cure,
  if T_JITTER counts on the bench, is to move the trigger half a clock.
- **Rule V13 (no line high into a head without power) is asked by data sheet for five lines only**: SCK, MOSI, PLL_LE and
  RAMP_TRIG (the synthesizer) and PA_EN (the amplifier's sequence). The attenuator's and the switch's inputs are rated to
  3.6 V whatever their supply, and the inverter has partial power-down. The same five that the circuit's check now lists.
- **A trap in Icarus Verilog**: a task with arguments that is not `automatic`, called from several `always` blocks on the same
  edge, runs for each with the last caller's arguments (counts of 3, 0, 0 where 1, 1, 1 were due). The models use
  `task automatic`; the benches here call their tasks from one block each.
- Its self-test breaks each of its 26 rules on purpose and sees each caught (`test/models/run_selftest.sh`), and it reports
  having disabled one monitor on a copy to see the script say so. Not exercised in its models: cycle slip reduction, triggers
  B and C, most of the pin multiplexer. Not modelled: the loop, the lock window, RF levels.

## Not here yet

- **The I2C to the head's thermometer, slow ADC and memory, on the bench design.** A USB adapter reads them there. With the digitizer they are read
  since 2026-12-29, and the board's power limits come out of its own memory ([`../firmware/README.md`](../firmware/README.md#what-the-head-says-of-itself)).
- **Recording.** `sweep_tick`, `sweep_gate`, `sweep_pol` and `sweep_ok` are what a recorder needs from here; the converters and
  what stores their samples are the digitizer's.
- **A second look at the clock crossing in `clk_watch`** by a tool made for it, and the trigger's delay at a real pin (item 5).

# The digitizer's gateware

Written on 2026-12-25, before the digitizer is ordered, so that the board is known to be able to do its work. **Its core ran that evening on a real FPGA with real Ethernet and real converters
(ECP5-2ADC-2DAC); the parts that only the digitizer has are simulated against models of its chips. It has never met a digitizer or a head.**

## What goes through it

The head gives each receiver as two signals, I and Q, whose frequency says how far an echo comes from (1.77 kHz a metre). The converters take all four 50 million times a second: 350 MB/s,
three times what a gigabit line carries. Nearly all of that holds no echo, so the FPGA keeps what does:

| step | what it does | why so |
|---|---|---|
| `adc9251.v` | catches a converter's 14 wires at both edges of the converter's own clock and hands the words to the head's clock | always at the same edge and with no counter between: the delay is the same number of clocks after every start, for both receivers. A clock more or less would be 7 degrees at 1 MHz |
| `ddc.v` | the down-converter: turns 1.67 MHz to zero, filters, keeps one sample in 15 | one side of zero from 0.22 to 3.12 MHz stays (echoes to 1.8 km), flat to 0.03 dB; everything that would fold onto it is 75 dB down. The other side of zero holds only noise and the mixers' errors |
| `pkt_samples.v` | 160 samples of both receivers and 64 bytes that say what they are: sweep, time, antenna, attenuator, over-range, the power in each receiver | a packet that comes alone still says where it belongs. 21 packets a sweep, 25.7 MB/s |
| `pkt_log.v`, `imu.v`, `serial_rec.v` | the motion sensor, the GNSS receiver's and the autopilot's lines, its pulse each second, all stamped with **the same clock that samples** | the image needs to know where the antenna was at each sweep; one clock for everything leaves nothing to align later. The sensor is read only between sweeps, so that its wires do not write into the echoes |
| `net.v`, `eth_*.v` | the packets as UDP, and a host's reads and writes of registers | **UDP and no TCP**: nothing is asked for twice, a lost packet is a known gap of 48 us. A request that gets no answer is asked again under its old number, and is then answered but not done again |
| `core.v` | all of that, and the head's controller, on one bus with 16-bit addresses; the map is at its top | |
| `house.v` | the digitizer's switches in their order, the thermometer, the monitors, the Ethernet chip, the board's own address | eleven rules of [`docs/DIGITIZER.md`](../docs/DIGITIZER.md) are its specification |
| `digi_top.v` | the pins. `digi_lpf.py` takes them from the board's own list and stops when a name or a direction does not fit | |

**Two clocks, one of which may vanish.** The head's 50 MHz samples and stamps everything, so that an echo's phase means something. The board's own 25 MHz runs the network and the switches: when the head has no
supply the board still answers, says so, and can switch it on.

The host's side is [`../firmware/dronesar_rec/`](../firmware/dronesar_rec): `stream.py` records and takes recordings apart, `digitizer.py` switches the board on in its order and measures its rails, `udpbus.py` is the bus.

## On a real board, 2026-12-25

`bench/bench_a.v` puts the core on ECP5-2ADC-2DAC, whose Ethernet chip and FPGA are the digitizer's own types. It plays the head: up to four echoes, whose phases move from sweep to sweep. Receiver 1 hears
them through that board's DACs, two cables and its ADCs, receiver 2 straight from the generator, so that its every bit can be computed. `firmware/test/try_stream.py` asks the questions; all of them were answered right:

| asked | measured |
|---|---|
| the stream | 25.7 MB/s (216 Mbit/s on the wire), every byte of the known pattern right |
| lost packets | 1 and 3 in two runs of 916,000. **This computer's network port counted exactly as many frames with a wrong check sum** (its 100 Gbit/s link has errors of its own). In a third run of 1.15 million 4 were lost and that counter was not read. The board dropped none |
| a register, read | 68 us; 1.14 million answered during a full stream, none asked twice |
| receiver 2 | 13 sweeps looked at, each of 3,360 samples the same as the Python model's from sample 32 on, bit for bit |
| the phase from sweep to sweep | as set, to better than 0.0001 turns; scatter 0.0002 through the converters |
| triggers | exactly 55,000 clocks apart |
| the mirror image of a tone | 91 dB down when computed; **26 to 43 dB down through the converters**, because Q comes 5.1 to 5.6 ns after I on that board (two chips, two clocks). The time is the same at every frequency from 0.4 to 3 MHz, so it can be taken out in software. The digitizer has I and Q in one chip |
| the clock taken away | its registers answer with an error, the rest goes on, nothing starts again by itself |
| `house.v`'s small buses | the RTL8211F answers on MDIO with its number, a clock chip on I2C, the thermometer says 50 C |

**In silence, 2026-12-29, 17:05.** The question before the order: the RTL8211F makes its own 1.0 V with a switching converter that follows no clock of ours; does it stand among the echoes? The same board and design, its DACs
playing nothing, two recordings of 7,350 sweeps, their spectra averaged (0 to 3.33 MHz, bins of 1 kHz):

| seen | level, of full scale | |
|---|---|---|
| the floor | -110.5 dB | the head's own noise will stand at about -106 (computed: 125 nV/rtHz on a converter of 1 V peak) |
| 585 to 586 kHz, and faintly twice and three times that | -103 dB | free-running: it moved 1 kHz between the two runs |
| 19, 42, 103 and 121 kHz | -103 to -109 dB | under 0.2 MHz, where the ground is nearer than any flight. The one at 121 kHz is there with the Ethernet chip held in reset too (that board's own session, minutes later): not that chip's |

**The line at 586 kHz may be the Ethernet chip's or one of that board's own converters': which, is not known** (without the Ethernet chip there is no stream to look at; that board's session looked with another design, chip on and chip in reset, and saw no such line in either, down to -102 dB). It does not matter for the order: from sweep to sweep it does not add in step
(its steady part is 40 dB lower), so it is noise in one or two cells of distance, some 4 dB more than the head's own, and `processing/interference.py` finds such a line and weighs it out. It says what couples on that layout, not on ours: the first
digitizer's own silence is worth a recording (`docs/BRINGUP_DIGITIZER.md`).

## What testing it found

- **Two things that only the board could show were in the host's software**: a recording of the log alone ended at the first half second of silence, and the trial began a new recording with packets of the last.
- The receiver's frame check was too slow (118 MHz of 125): the byte's number is now counted one byte ahead.
- A frame that arrived while all four buffers were full could have been written over the one being read: whether there is room is now decided at the frame's first byte.
- A 64-bit time was read in two halves of two moments. Its low half now takes a picture of both.
- The first sums of a sweep's power missed three samples of 480.
- **A simulator can be wrong in silence.** Verilator took the synthesizer's model for plain logic, which then never woke; and it made 19 ns of a delay written as a sum, where Icarus made 7.5. Both looked like faults of the design.
  `firmware/test/fastsim.py` says what has to be written otherwise.
- **Sample 0 was taken 13 clocks before the trigger**, not after: nine in the converter, four on the way in. `START` = 13 makes it the trigger's own moment (`digitizer.py` sets it).

- **The wait of 30 ms before the head's lines may rise was tested by nothing**: a planted fault in it went unseen, because the clock's watcher keeps the lines low until the head's clock is good, which is later
  still. Two safeguards, of which each hid the other from the test. The wait is now measured by itself.

## In the digitizer's own FPGA

`./build.sh digi_top` places it on the board's own balls in the LFE5U-45F: 39 % of the look-up tables, 25 % of the flip-flops, 27 of 108 memories, 21 of 72 multipliers, 7 global clocks of 8. Four placements with different
seeds all meet every clock: 136 to 161 MHz where the network needs 125, 77 to 82 where the head's clock is 50 (2026-12-31). In the LFE5U-25F, which the board had until that day, it was 70 %, 45 %, 27 of 56 and 21 of 28, and it met them too. **It has run in neither on a
digitizer; its core has run in the 25F of ECP5-2ADC-2DAC.** The script refuses what nextpnr lets pass: broken hold times, pads
that are not the board's pins, a ninth global clock.

**The one crossing that no tool checks** is from the converter's clock to the head's, which are one oscillator a fixed time apart. The converter's word is new 8 to 9 ns after an edge of the head's clock, by its data sheet and the
delay that is set, and is taken at the next edge, 11 ns later. The wires between need 1.3 to 1.9 ns of that.

## Its tests

| | |
|---|---|
| `test/test_ddc.py` | the down-converter against `dsp/ddc_design.py`, bit for bit; seven planted faults |
| `../firmware/test/test_net.py [fast] [prove]` | the network side played from Python: 177 things tried, broken frames and lost answers among them; twelve planted faults |
| `../firmware/test/test_core.py [prove]` | the core with the models of the head, a motion sensor, a GNSS receiver: 26,880 samples, every header; the clock and the supply taken away in mid-sweep; the motion sensor set by `dronesar_rec/motion.py` and running before the log begins; thirteen planted faults |
| `../firmware/test/test_digi.py [prove]` | the whole digitizer among models of the converters, the monitors, the supply switch; a flight in small, `dronesar_rec/fly.py` from switch-on to switch-off; fourteen planted faults |
| `../firmware/test/test_gnss.py` | the GNSS receiver's set-up and its raw file against a small model of the module: three rates it may come with, messages dropped by a slow line, one bit broken |
| `../firmware/test/test_record.py` | the recorder against a stand-in for the board: holes counted, disks that pause, are too slow, are full; the pause without the second thread must lose packets, and does |
| `../firmware/test/try_stream.py sim` | the bench board's trial, simulated first. With `--port` and `--ip`: the real one |

They need numpy, scipy and Verilator; `run_tests.sh` runs all but the planted faults.

## Not done yet

- It has not met the digitizer's own converters: the delay of their clock (`0x17` = 87) is chosen from the data sheet, which gives one typical number. `digitizer.py`'s `eye()` measures which settings are right.
- The board has not sent to a Raspberry Pi, only to a much larger computer. A Raspberry Pi 5 has recorded the same stream from a program that plays the board: [`../firmware/README.md`](../firmware/README.md#a-raspberry-pi-needs-no-drive).
- The motion sensor and the GNSS receiver are models here: no register of either was ever written on a real part.
- Nothing writes the configuration memory from the network; that is done over JTAG.
