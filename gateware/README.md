# Gateware and host software for the head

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
  in sixteen; the amplifier on the switch's spare throw at all (its resistor is a sixteenth of a watt; sweeps asked for there are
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
    ./run_tests.sh all                     and the driver against the models, twice (15 minutes more)
    ./build.sh                             the bitstream for ECP5-2ADC-2DAC (1 minute); it stops if yosys tied an inout pin to a constant (check_inout.py)

| test | what it shows |
|---|---|
| `firmware/test/test_lmx2491.py` | The register calculator against the table a reviewer derived from the data sheet (every byte), against `sim/boundary_spurs.py`'s closed form and its quiet start frequencies, and against its own decoder |
| `test/models/run_selftest.sh` | The models' own: each rule is broken on purpose and must be caught |
| `test/tb_uart.v` | The serial bridge: what is typed and what must come back, wrong lines refused |
| `test/tb_smoke.v` | The controller alone with the least head there can be; prints the timeline above. Then sweeps are asked for on the switch's spare throw and none may be sent |
| `test/tb_reset.v` | **A reset at every one of the 2400 clocks of a shortened period**: on the next clock every line is low, the one word that follows comes with the flag down, every register reads as at power-on |
| `firmware/test/test_sim.py` | **The host's own Python against the design and the models**, through the lines a serial port would carry: wires and registers, sweeps on H and V, a burst, the 4 dB floor, the load's rule, the chopper, the spare throw, LOCK lost in a sweep and between sweeps, a quiet host, refused writes, a synthesizer that does not sweep, the head's supply cut in the middle of a sweep. The models count four kinds of breach in the whole run, each expected and checked to be only that: the amplifier taken off at once when LOCK fell (V1), the instant the supply went (V13, V19), and the triggers the test itself sent to a synthesizer it had disabled (V21) |
| the same with `ALT` | The models told to read their data sheets the other way wherever those leave it open: read-back on the other edge and lowest bit first, clocks ignored while PLL_LE is high, the last byte acting at its eighth clock, a later and remembered trigger, the ramp started by RAMP_EN |

## On the bench

`bench/ecp5_2adc_2dac.lpf` has the pins: the head's CLK jack to the board's CLK IN, twelve leads from the two Pmod sockets to
the header, the USB's serial channel. Then, from `firmware/`:

    from dronesar_head.ctrl import Head, UartBus
    h = Head(UartBus("/dev/ttyUSB1"))
    h.check_wires()                                        # register 0 answers 0x18
    h.program(lmx2491.Sweep(low_hz=None))                  # the first time with the ramp's limits wide open
    h.start(armed=False)                                   # triggers only: look at SYN on the analyzer
    h.start(att_db=31.75, antennas=("load",), sweeps=1)    # one sweep with the amplifier on, into the load
    h.status()

LED 0 blinks while the head's clock is missing, and the serial port does not answer then.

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

- **The two limits as settings of the board.** 4 dB and 8 dB are fixed numbers, right for a typical amplifier. Its gain varies by
  6.5 dB from part to part, so each board's own limits come from its bring-up (step 7) and belong in two registers that the
  driver writes from the board's calibration memory.

- **The I2C to the head's thermometer, slow ADC and serial-number memory.** On the bench a USB adapter or the Raspberry Pi
  reads them. The rule that nothing moves on I2C during a sweep will be the controller's to keep when it is added.
- **Recording.** `sweep_tick`, `sweep_gate`, `sweep_pol` and `sweep_ok` are what a recorder needs from here; the converters and
  what stores their samples are the digitizer's.
- **A second look at the clock crossing in `clk_watch`** by a tool made for it, and the trigger's delay at a real pin (item 5).
