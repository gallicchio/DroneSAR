# The head as its controller sees it: models and monitors

Behavioural Verilog models of the DroneSAR-C head's control side, for the controller's test benches: the synthesizer (LMX2491) and the
step attenuator (PE43711) as chips, the two switches, the chopper and the amplifier's enable as truth tables, wired as the board's netlist
wires them, and monitors that count every breach of the interface's rules.

**Everything here is read from data sheets and tried in simulation. Nothing is measured and no part has been programmed.** It is a second
reading of the data sheets, made without looking at the controller (`gateware/rtl/`) and, for the synthesizer, before looking at the
review's register table. Where a data sheet says something, the model does that and this file gives the page. Where it says nothing, or
two things, a parameter picks the reading and the list [below](#what-the-data-sheets-do-not-say) names it.

| file | what it is |
|---|---|
| `lmx2491_model.v` | The synthesizer: serial port with read-back, registers, pins, phase detector clock, ramp engine, an ideal lock detector |
| `pe43711_model.v` | The attenuator: shift register, transparent latch, timing checks |
| `head_model.v` | The header's control pins, the two chips, the switches' states, and rules V1 to V26 |
| `models_selftest.v` | No controller: a clean sequence of three sweeps, then one planted breach for each rule |
| `models_unit.v` | The two chip models alone, on what the self-test does not reach (65 checks) |
| `review_table.v` | The review's register table run for one sweep, under both readings of the ramp limits |
| `run_selftest.sh` | Runs both; the last line is `selftest: N rules, N caught`, the exit status 0 only if all passed |

## Running it

    sh gateware/test/models/run_selftest.sh          5 to 10 s on a busy machine
    sh gateware/test/models/run_selftest.sh --all    under a minute: every open reading by itself, and the model's general path

`iverilog` and `vvp` (oss-cad-suite) on the PATH; plain Verilog-2005 (`-g2005 -Wall` gives no warning). The script writes nothing into
the repository.

What the self-test shows, and what it does not:

- **The clean sequence** programs a ramp of this bench's own arithmetic (fPD 100 MHz, start 5654.216 MHz, 50,000 steps of 889 with the
  delay bit, 50 us back), reads register 0 and seven others back, and runs three sweeps as "Between sweeps" in
  `docs/HEAD_INTERFACE.md` has them: H at 4 dB, V at 4 dB, the dummy load at 8 dB with the chopper at 500 kHz. It must leave no
  violation. It also checks the frequency against the bench's own figures: start, top, and a third of a millisecond in, each to 1 Hz;
  RAMP_FLAG high for 1 ms to the picosecond; RAMP_FLAG rising two phase detector cycles after the trigger.
- **The same clean sequence passes with every open reading set the other way**, together and (with `--all`) one at a time. So the rules
  can all be kept at once whichever way the part turns out to behave, at least by this sequence.
- **Each planted breach must trip its rule and no other**, except those it cannot help breaking as well (listed in the bench beside each).
  A rule tripping between two planted breaches fails the test too.
- It does not show that the models are right. They are one reading. `models_unit.v` checks them against figures worked out by hand
  from the data sheet's formulas, which is the same reader checking himself.

## Using the models in a bench

    wire clk50, miso, ramp_flag, lock;
    head_model head (.clk50(clk50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso),
                     .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
                     .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .power(power));
    pulldown (miso); pulldown (ramp_flag); pulldown (lock);

- **MISO, RAMP_FLAG and LOCK are `z` until the synthesizer's pin registers are written** (they are tri-state at reset, and the head has
  no pull-downs on them). A bench without pull-downs reads X; HEAD_INTERFACE asks the FPGA for pull-downs.
- **Counts**: `head.n_viol`, `head.viol[k]` for k = 1 to 26 (the array is longer than the 16 first asked for), `head.report` prints them.
  A breach prints `VIOLATION V<k> at <time> ns: <what>`; after `MAX_PRINT` (50) lines of one rule the rest are counted, not printed.
  `RULE_EN[k] = 0` switches a rule off.
- **State**: `head.tx_throw` (0 dummy load and calibration path, 1 H, 2 V, 3 the spare throw; -1 without power), `head.chop_to_rx`,
  `head.pa_on`, `head.att_qdb` (also `head.u_att.att_qdb`), `head.u_pll.freq_hz`, `head.u_pll.r[k]`, `head.u_pll.ramps_started` (every
  segment begun), `head.u_pll.seg_started[s]` (by segment: with the ramp in segment 1, `seg_started[1]` counts sweeps),
  `head.u_pll.sweeps_triggered`, `head.u_pll.seg`, `head.u_pll.dld`, `head.u_pll.pll_on`, `head.u_pll.written[k]`.
- **LOCK is ideal**: high once the part is powered up with a valid N, a charge pump gain that is not 0 and CPPOL = 1, after
  DLD_PASS_CNT cycles. It does not fall on the way back, as the real loop's will. `head.u_pll.drop_lock(seconds)` makes it fall for a
  time; `always @(negedge ramp_flag) head.u_pll.drop_lock(40.0e-6);` imitates the way back.
- **Parameters** of the head are set at the instance; those of the chips with `defparam head.u_pll.RB_EDGE = 1;` and the like.
- **An X on an input while `power` is 1 is counted** (V24), at time 0 too. A controller whose outputs are X until its reset has run
  should be given the head's `power` only after that, or the rule switched off: `RULE_EN[24] = 0`.
- **The delay of `clk50`** (`CLKOUT_DELAY_NS`, 3 ns, an estimate) puts the controller's edges 3 ns after the synthesizer's own. Rule V21
  needs it to be right to within the 10 ns between two phase detector edges; see the findings below.
- **Speed**: the synthesizer model sleeps while nothing can happen and writes out the plain step of a ramp. A 1 ms sweep costs about a
  quarter of a second; a second of idle head costs about 40 s, all of it the 50 MHz clock.

**A trap in Icarus that cost an hour here.** A task with arguments that several `always` blocks call on the same edge must be
`task automatic`. Icarus copies the arguments in, then lets the other blocks woken by that edge run before the task's body: all of them
then run with the last caller's arguments. Three blocks calling one static task on one edge counted 3, 0, 0 instead of 1, 1, 1; here it
showed as rule V20 counted as a second V19. Functions are not affected. Every task with an argument in these files is automatic.

## Wiring, as the netlist has it

Read from `head/hardware/checks/netlist.net` with a script, not from the prose. J20 is the 2x20 header.

| header pin | net | through | net at the chip | chip pin |
|---|---|---|---|---|
| 17, 18 | CLKP, CLKN | | | U6 SN65LVDS1 Y (4), Z (3); its D is XO_R, the oscillator Y1 through R101 (33 ohm) |
| 21 | SCK | R2011 330 ohm; R2012 10 k to ground | SCK_R | U1 LMX2491 CLK (14) **and** U11 PE43711 CLK (17) |
| 22 | MOSI | R2021 330 ohm; R2022 10 k | MOSI_R | U1 DATA (15) **and** U11 SI (18) |
| 23 | MISO | R2111 100 ohm; no pull-down | MISO_R | U1 MUXout (17) |
| 24 | PLL_LE | R2031 330 ohm; R2032 10 k | PLL_LE_R | U1 LE (16) |
| 25 | ATT_LE | R2041 330 ohm; R2042 10 k | ATT_LE_R | U11 LE (16) |
| 26 | RAMP_TRIG | R2051 330 ohm; R2052 10 k | RAMP_TRIG_R | U1 TRIG1 (20) |
| 27 | RAMP_FLAG | R2121 100 ohm; no pull-down | RAMP_FLAG_R | U1 MOD (12) |
| 28 | LOCK | R2131 100 ohm; no pull-down | LOCK_R | U1 TRIG2 (21) |
| 29 | PA_EN | R2061 330 ohm; R2062 10 k | PA_EN_R | U12 QPA9501 PA_EN (5) |
| 30 | CAL_CHOP | R2071 330 ohm; R2072 10 k | CAL_CHOP_R | U15 SN74LVC2G04 1A (1) |
| 31 | TX_SEL0 | R2081 330 ohm; R2082 10 k | TX_SEL0_R | U13 PE42442 V1 (17) |
| 32 | TX_SEL1 | R2091 330 ohm; R2092 10 k | TX_SEL1_R | U13 V2 (18) |

On the head, not on the header:

| net | from | to |
|---|---|---|
| REF_D | XO_R through R102 (150 ohm), then C102 | U1 OSCin (9): the same 50 MHz the controller gets |
| PLL_CE | R112, 10 k to the synthesizer's supply | U1 CE (13): high whenever there is power |
| CHOP_N | U15 1Y (6) | U14 SKY13351 VCTL1 (6) and U15 2A (3) |
| CHOP | U15 2Y (4) | U14 VCTL2 (4) |
| | U11 P/S (3) to its supply; its seven parallel pins to ground | the attenuator is in serial mode |
| | U13 V3 (19) and VSS_EXT (20) to ground | two-pin control, normal mode |
| TX_H, TX_V | U13 RF1 (14), RF2 (11) | the H and V antenna connectors, each through a capacitor |
| TX_NC | U13 RF3 (8) | 49.9 ohm to ground |
| TX_LOAD | U13 RF4 (5) | two 100 ohm to ground, and 1 k to the chopper's input: the dummy load and the calibration tap |
| CAL_C | U14 OUT1 (1) | through 16.5 ohm and a splitter to the two receivers' couplers |
| CAL_P | U14 OUT2 (3) | 49.9 ohm to ground |
| | U1 CPout (24) to the inverting input of the op amp U3, its output to the VCO's tuning pin | the loop filter inverts; the VCO tunes upward: CPPOL = 1 |

So `tx_throw` follows {TX_SEL1, TX_SEL0}: 00 the dummy load, 01 H, 10 V, 11 the spare throw. CAL_CHOP high passes the calibration signal
to the receivers; low ends it in 49.9 ohm.

## What is modelled, and where the data sheet says it

### LMX2491 (`datasheets/lmx2491.pdf`, SNAS711A, January 2017; pages of the PDF)

| behaviour | where |
|---|---|
| A word is 24 bits: R/W first (1 reads), 15 bits of address, 8 of data, highest bit first; DATA taken on CLK rising; LE rising ends the word | p.6 text and Figure 1; p.14, 7.5 |
| More clocks before LE: each further byte goes to the register one below. Registers are written from high to low | p.6; p.14 |
| Timing: data 4 ns before and after CLK rising; CLK high and low 10 ns; last CLK to LE 10 ns; LE high 10 ns; LE falling to CLK 10 ns. The same for read-back. Each breach is counted | p.6, 6.7 |
| Read-back: on a pin whose multiplexer is 7; the eight bits come with the 17th to 24th clock | p.13, 7.3.13 and Figure 13 |
| Reset values, at power-up and by SWRST | p.13, 7.3.12; Table 9, p.14 to 17; Table 10, p.18 |
| POWERDOWN: 0 down, 1 up, 2 as CE says, 3 reserved. The part wakes in power-down whatever CE is | Table 10, p.18 |
| Reserved registers and fixed bits; reserved values of fields. Writing them is counted | Table 9; Tables 10 to 14 |
| fPD = fOSCin, doubled if OSC_2X (both edges of OSCin), divided by PLL_R | p.9, 7.3.2 and 7.3.3; p.10, 7.3.6 |
| fVCO = fPD x (N + NUM / DEN); integer mode when FRAC_ORDER is 0; N's least value 16, 17, 19, 25 by order, its most 262132 | p.10; Table 1, p.9; p.13, 7.4; Table 11, p.19 |
| With RAMP_EN the denominator is 2^24 | p.12, 7.3.11; Table 11 |
| A charge pump gain of 0 is tri-state: no lock | Table 11, p.19 |
| Fast lock: a write of R16 starts a timer of FL_TOC x 32 cycles; FL_CPG is the gain meanwhile; cycle slip reduction divides the phase detector's rate by 2 or 4 meanwhile | p.10, 7.3.8; Table 12, p.20 |
| The four pins: state (tri-state at reset, open drain, push-pull, ground, the two inverted, input) and what each shows | Tables 14 and 15, p.22 and 23 |
| The ramp starts at RAMP0 when R16 is written with RAMP_EN set, and runs until RAMP_EN is cleared | p.12, 7.3.11 and 7.3.11.1; Table 16, p.24 |
| A segment: a signed 30-bit increment added to the numerator each cycle, for RAMPx_LEN counts; with RAMPx_DLY each count is two cycles | Table 6, p.12; Table 17, p.26; p.36, 8.2.9 |
| RAMPx_RST clears the accumulated steps at the segment's start; RAMPx_NEXT names the next; RAMPx_NEXT_TRIG: on length or on trigger A, B, C | Table 17, p.26 |
| RAMPx_FLAG: two flags, levels for the length of the segment; RAMPx_FL: the fast-lock gain in this segment | Table 17; Figure 32, p.39 |
| Trigger sources: never, each pin rising or falling, lock detect, comparators, the ramp's gain bit, flag 0, always | Table 16, p.24 |
| Ramp limits: 33-bit two's complement, the top bit in R70; the ramp is held at them; applied before the FSK deviation | p.12, 7.3.11.2 and Equation 1 (explained on p.13); Table 16, p.25 |
| Comparators: flag while an increasing ramp is above (a decreasing one below) the value, in the segments enabled | Table 7, p.13; Table 16 |
| RAMP_COUNT, counted at each change of segment or on a trigger; RAMP_AUTO clears RAMP_EN at the end | p.12, 7.3.11.1; Table 16, p.25 |
| RAMP_CLK: the MOD pin steps the ramp instead of the phase detector | Table 16, p.24 |
| FSK_DEV added to the numerator (with RAMP_PM_EN = 0) | p.12, 7.3.10 and Table 5 |
| Lock detect: DLD_PASS_CNT good cycles in a row | p.11, 7.3.9.2; Table 13, p.21 |

### PE43711 (`datasheets/pe43711_C470929.pdf`, DOC-84940-2; printed pages)

| behaviour | where |
|---|---|
| Serial when P/S is high. Eight bits, D0 first; the setting is the word divided by 4 dB; D7 must be low | p.8; Table 5, p.6; Figure 2, p.7 |
| An 8-bit shift register clocked on CLK rising, behind a latch that is **transparent while LE is high**: the word is to be clocked with LE low | p.8; Figure 3 and Table 6, p.9 |
| After power-up 31.75 dB in serial mode, until a word is latched | p.8 |
| Timing: 10 MHz at most, CLK high and low 30 ns, data 10 ns before and after CLK rising, last CLK to LE 10 ns, LE high 30 ns. Checked on the eight bits that are latched | Table 7, p.10 |
| With P/S low a latch takes the parallel pins (all grounded on the head) | p.8 |

### The rest

| behaviour | where |
|---|---|
| PE42442, two-pin control: V2 V1 = 00 RF4, 01 RF1, 10 RF2, 11 RF3 | `pe42442_C470913.pdf`, Table 5A, p.4 |
| SKY13351: VCTL1 low and VCTL2 high joins the input to output 1; the reverse to output 2 | `sky13351_C129189.pdf`, Table 5, p.5 |
| SN74LVC2G04: each half inverts; 1A 1, 1Y 6, 2A 3, 2Y 4 | `ti/sn74lvc2g04.pdf`, Table 4-1, p.3 and Table 7-1, p.9 |
| QPA9501: PA_EN high enables | `qpa9501_C2911573.pdf`, p.3 |
| The clock: the 50 MHz oscillator to the synthesizer and, through the LVDS driver, to the header | netlist; `sn65lvds1` data sheet for the 1.5 to 3.1 ns |

Not modelled at all: the loop (settling, overshoot, the lock detector's window and error count, the charge pump voltage monitor, so the
"lock detect" multiplexer state is the digital lock detect alone), spurs, every RF level, the switches' and the attenuator's switching
and settling times (states change at once), the 330 ohm and 10 k at each input (edges are ideal), the LVDS pair (`clk50` is one wire),
the supplies beyond one `power` input, and the pin fight if TRIG1 is programmed as an output (counted, not resolved).

## The rules

V1 to V14 are the interface's, as the lead listed them. V15 to V26 are added here; the last column says why.

| rule | counted when | source, parameter |
|---|---|---|
| V1 | PA_EN changes while the attenuator is not at 31.75 dB, or less than 1 us after it changed | QPA9501 p.3 (Td); `TD_NS`, `T_ATT_NS` |
| V2 | the attenuator leaves 31.75 dB less than 1 us after PA_EN rose | the same |
| V3 | TX_SEL changes while PA_EN is high | HEAD_INTERFACE (not in the switch's data sheet) |
| V4 | PA_EN high with less than 4 dB | HEAD_INTERFACE; `ATT_MIN_QDB` |
| V5 | PA_EN still high 20 ns after LOCK went low with RAMP_FLAG high | HEAD_INTERFACE; `V5_NS` |
| V6 | an edge on SCK, MOSI, PLL_LE or ATT_LE while RAMP_FLAG is high | HEAD_INTERFACE |
| V7 | ATT_LE rises on a stream the synthesizer did not see as one whole 24-bit read of register 0, or that changed a register of it; or clocks go on after ATT_LE before PLL_LE closes the word | LMX2491 p.6, p.14 |
| V8 | ATT_LE high while a synthesizer write is clocked | PE43711 p.8: the latch is transparent |
| V9 | RAMP_TRIG rises more than 5 ns from a rising edge of clk50, or not a whole number of 20 ns after the one before | HEAD_INTERFACE; `V9_ALIGN_NS`, `V9_PERIOD_NS` |
| V10 | the commanded frequency outside 5650 to 5925 MHz while the part is up and PA_EN is high | `F_LO_HZ`, `F_HI_HZ`, `V10_WHEN` |
| V11 | PA_EN high on the dummy load with less than 8 dB for more than 10 ms | HEAD_INTERFACE; `V11_NS`, `LOAD_MIN_QDB` |
| V12 | TX_SEL changes less than 40 us after its change before | PE42442 p.4: 25 kHz, defined there as the time between switching events; `SW_MIN_GAP_NS` |
| V13 | a control input high while `power` is 0 | LMX2491 p.4 (inputs to VCC + 0.3 V); QPA9501 p.3 (supply before PA_EN) |
| V14 | CAL_CHOP changes while the switch is not on the load throw | HEAD_INTERFACE |
| **V15** | a breach of the synthesizer's serial timing | LMX2491 p.6. A controller that is too fast writes nothing, silently |
| **V16** | a word or setting the synthesizer's data sheet forbids or leaves undefined: a reserved register or value, a fixed bit wrong, a word that is not 24 bits plus whole bytes, a clock while PLL_LE is high, register 0 written, R16 written with the ramp enabled in power-down, TRIG1 made an output | Table 9 and the field tables. These are the mistakes a register table makes |
| **V17** | a breach of the attenuator's timing on the bits latched, D7 high, a latch with fewer than 8 bits clocked, a clock while ATT_LE is high | PE43711 Table 7 p.10, Figure 2 p.7, p.8. SCK may run at 20 MHz for the synthesizer and not for the attenuator |
| **V18** | the attenuator changes less than 40 us after its change before | PE43711 p.6: 25 kHz. Read as an interval, as the switch's sheet defines it; `ATT_MIN_GAP_NS` |
| **V19** | PA_EN rises less than 1 us after the supplies, or is high when they come or go, or fell less than 1 us before they go | QPA9501 p.3, the same diagram as V1 |
| **V20** | PA_EN rises while LOCK is low | HEAD_INTERFACE says it in words; V5 only covers a fall during a sweep |
| **V21** | RAMP_TRIG rises within 1 ns of an edge that clocks the synthesizer's phase detector, or while the ramp is not waiting for TRIG1, or stays high less than one cycle | LMX2491 p.23 names a synchronizer and gives it no set-up time. With the doubler it is clocked every 10 ns; a trigger that lands on an edge is taken a cycle early or late, which is the 10 ns of jitter the trigger rule exists to prevent; `TRIG_GUARD_NS` |
| **V22** | PA_EN rises with a synthesizer register never written since its last reset (R2, R16 to R39, R58 to R84, R86 to R141) | HEAD_INTERFACE: every register written, none trusted; the data sheet gives two reset values for four |
| **V23** | on the dummy load with less than 8 dB for more than 10 ms in all within 100 ms | HEAD_INTERFACE: "less only for single sweeps". V11 alone passes any number of sweeps one after another; `V23_ON_NS`, `V23_WINDOW_NS`, both this file's guess at what was meant |
| **V24** | a control input is X while the head has power | a bench matter: an output the controller never drove |
| **V25** | a ramp segment moves the frequency faster than 265 MHz in 30 us, or a segment's reset or a register write makes it jump by more than that rate allows in one cycle, while the ramp runs | HEAD_INTERFACE: the way back is a ramp of 30 us or more, never a jump; `V25_SPAN_HZ`, `V25_MIN_NS` |
| **V26** | PA_EN high with the transmit switch on its spare throw (TX_SEL 11) | HEAD_INTERFACE since 2026-12-24: that throw ends in one 0402 resistor, a sixteenth of a watt, and 8 dB puts a ninth of a watt into it. Found by a walk of every path of the netlist against the data sheets; no rule had named the state |

## What the data sheets do not say

Each line: the question, what the model does by default, and the parameter that turns it the other way. "Counted" means the monitors
report it whichever way the parameter stands, so a controller that never does it need not care.

**LMX2491** (parameters of `lmx2491_model`)

| the data sheet does not say | default | parameter |
|---|---|---|
| Which reset values are right where the register map and the field tables differ: PLL_N (100 on p.15, 16 on p.19), PLL_R (4, 1), DLD_PASS_CNT (0x0F on p.15, 0xFF on p.21), and bit 32 of the two ramp limits (R70 = 0x08 on p.15: low limit negative, high positive; p.25: low 0, high 0x1FFFFFFFF) | the map | `POR_SET` |
| What a clock does while LE is high (Figure 1 draws none) | it shifts; counted | `CLK_WHILE_LE_HIGH` |
| Whether a byte acts at its eighth clock or when LE rises (it matters only in a long word) | the last byte at LE, the others when the next byte begins | `COMMIT_LAST_ON_LE` |
| Which clock edge moves read-back data: the text says from the 17th clock, Figure 13 draws the data moving where the 16th falls | falling | `RB_EDGE` |
| How long after that edge the data is valid | 5 ns | `RB_DELAY_NS` |
| The order of the bits read back | highest first, as written | `RB_MSB_FIRST` |
| Whether a long read goes on to the registers below | it does | none |
| How many phase detector cycles a pin's edge takes to act | 2 | `TRIG_SYNC_TICKS` |
| What happens to a trigger that comes while no segment waits for it | lost; counted (V21) | `TRIG_LATCHED` |
| Whether a trigger ends a waiting segment whose length has not run out | at once | `TRIG_CUTS_LEN` |
| Whether a segment waiting for a trigger goes on stepping after its length | it stops | `INC_PAST_LEN` |
| What the ramp limits count from: N x fPD with the numerator included (Equation 1 read literally), or the start frequency | Equation 1 | `LIMIT_REF` |
| What RAMPx_LEN = 0 means (the most is given as 65536, which 16 bits cannot hold) | 65536 | `LEN0_IS_65536` |
| What FRAC_DEN = 0 means | 2^24 | `DEN0_IS_2P24` |
| Whether R17 to R24 act when written or when R16 is | when written | `N_ACTS_ON_R16` |
| Whether setting RAMP_EN alone starts the ramp | only a write of R16 does | `RAMP_START_ON_EN` |
| Whether a pin must be in the state "input" for its trigger to be seen | it must | `IN_NEEDS_PIN7` |
| Whether POWERDOWN bits written in the same byte as SWRST survive | no: all registers reset, R2 too | `SWRST_KEEPS_PD` |
| Whether R16 written in power-down with RAMP_EN set arms the ramp | it does; counted (V16) | none |
| Whether clearing RAMP_EN takes the accumulated steps away | it does | none |
| Where the frequency stays when RAMP_COUNT is reached | where it is; at the start if RAMP_AUTO cleared RAMP_EN | none |
| Whether the FSK deviation needs RAMP_EN, and whether its trigger is a level | it needs it; a level | none |
| What the pins do in power-down | what their registers say | none |
| Whether register 0 can be written | ignored; counted (V16) | none |
| How long after power, CE or POWERDOWN the part answers | at once | none |
| Set-up and hold of a trigger pin against the phase detector's clock | none given: V21 keeps 1 ns | `TRIG_GUARD_NS` of the head |

**The data sheet's own slips** (not modelled either way): the field table puts FSK_TRIG at "R76[4] to R75[3]" (p.24); the map has it at
R70[6:5] (p.15), which is where the model reads it.

**PE43711** (parameters of `pe43711_model`)

| the data sheet does not say | default | parameter |
|---|---|---|
| What is in the shift register after power-up (the setting is given: 31.75 dB) | 0x7F | `SR_POWERUP` |
| Whether the setting really follows the shift register bit by bit while LE is high | it does (p.8 calls the latch transparent); counted (V17) | `LATCH_TRANSPARENT`, `CLK_WHILE_LE_HIGH` |
| Whether "25 kHz switching rate" is a least time between two changes or an average rate | a least time, 40 us (V18) | `ATT_MIN_GAP_NS` of the head |
| When the RF follows the latch: 275 ns to switch and 1.6 us to settle are typical figures (p.5) | at once; rule V1 can be made to wait for it | `T_ATT_NS` of the head |

**The rest** (parameters of `head_model`)

| not said | default | parameter |
|---|---|---|
| The delay from the oscillator to the controller's clock pin, and from there back to RAMP_TRIG at the synthesizer | 3 ns, an estimate from the LVDS driver's 1.5 to 3.1 ns | `CLKOUT_DELAY_NS` |
| The oscillator's duty cycle, which with the doubler makes the phase detector's cycles alternately long and short | 50 % | `OSC_HIGH_NS` |
| What "RF off" means for the amplifier's 1 us | 31.75 dB of attenuation, as HEAD_INTERFACE reads it | `ATT_MAX_QDB` |
| What "unmuted" means for rule V10 | PA_EN high | `V10_WHEN` |
| How close together TX_SEL1 and TX_SEL0 may change and count as one switching event | 100 ns | `SW_SKEW_NS` |

## What this reading found

For the lead to weigh; each is a reading or a simulation, none a measurement.

1. **Four registers have two reset values, not three.** PLL_N, PLL_R, DLD_PASS_CNT, and R70: the map's 0x08 makes the low limit negative
   and the high one positive (wide open), the field table's values make the high limit -1. "Write every register" covers it.
2. **The attenuator's two changes between sweeps must be 40 us apart** if its 25 kHz is read as the switch's sheet defines the same
   figure (V18). With a way back of 31.25 us a controller that raises PA_EN and sends the word as soon as it may is about 8 us early.
   The 100 us between sweeps has room; "about 11 us in all" counts only the controller's own steps.
3. **The latch of the attenuator is transparent**, which is the data sheet's reason for rule V8, and its clock is 10 MHz at most with
   30 ns high and low: three times slower than the synthesizer allows on the same wires (V17).
4. **Where RAMP_TRIG lands between two phase detector edges is fixed by delays nobody has measured** (V21): the LVDS driver, the
   FPGA's clock tree and output, 330 ohm into the pin. The synthesizer's clock ticks every 10 ns with the doubler. If the edge lands
   on a tick, sweeps start 10 ns apart at random, which is what the trigger rule is there to prevent. On the bench: look at RAMP_FLAG
   against the trigger over many sweeps; if it wanders, move the trigger by half a clock (the other edge of clk50).
5. **The review's register table runs clean through these models** (`review_table.v`: 0 violations, RAMP_FLAG high 980 us from 20 us
   after the trigger, 5655.000001 to 5919.942647 MHz and back) **if the limits count from N x fPD as Equation 1 reads. If they count
   from the start frequency**, the same table sweeps 52 MHz high, to 5971.9 MHz, and jumps 52 MHz at the reset of RAMP0. The review
   says to make the first run with the limits wide open; this is what it avoids.
6. **Read-back: sample MISO while SCK is high**, late in the high time. That is right under both readings of Figure 13.
7. **Four inputs are rated to take 3.3 V with the head's supplies off** by their own data sheets: ATT_LE (PE43711, p.2), TX_SEL0 and
   TX_SEL1 (PE42442, p.3), and CAL_CHOP (SN74LVC2G04 has the partial power-down feature). Rule V13 is needed for SCK, MOSI, PLL_LE,
   RAMP_TRIG (LMX2491: inputs to its supply plus 0.3 V) and PA_EN. One rule for all nine is simpler and costs nothing.
8. **Rule V3 is the interface's own.** The PE42442's sheet does not ask that the switch be moved with the RF off.
