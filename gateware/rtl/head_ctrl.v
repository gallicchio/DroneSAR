// The controller of one DroneSAR head: everything that docs/HEAD_INTERFACE.md asks to be done "in logic, not in software".
//
// It runs on the head's own 50 MHz clock, so that the trigger it gives the synthesizer is a whole number of 20 ns from the last one,
// and it knows nothing of how the synthesizer is programmed: the host writes those registers through SPI_TX before it sets RUN.
// What it does by itself, every sweep:
//
//      t = PERIOD - T_ON      LOCK has been high for LOCK_MIN clocks? then PA_EN high, 1 us, the attenuator to its setting
//      t = 0                  RAMP_TRIG rises (and exactly PERIOD clocks later again)
//      RAMP_FLAG high         the linear part: the serial wires are still, and PA_EN falls at once if LOCK falls
//      RAMP_FLAG falls        the attenuator to 31.75 dB, 3 us, PA_EN low, 1 us, the transmit switch to the next sweep's antenna
//
// and what it refuses, whatever the host writes:
//   - less attenuation with the amplifier on than this board's own limit (LIMITS; 14 dB until the host has written it);
//   - less than this board's limit for the dummy load, on the load, more often than one sweep in sixteen (its five resistors
//     are of a sixteenth of a watt each, and 0.25 W is all they take);
//   - a change of the transmit switch with the amplifier on; a change of the amplifier with a signal at its input;
//   - a word on the serial wires while a sweep's flag is high, or a host's word while sweeps run;
//   - to go on transmitting when the host has gone quiet (WDOG sweeps without a write of WDOG);
//   - to keep the amplifier on when the synthesizer does not answer the trigger with its flag within FLAG_BY.
//
// And one thing between sweeps: a carrier that stands still, for a call sign in Morse and for the bench (KEY). The amplifier comes on at
// 31.75 dB, the attenuator then walks to its setting a quarter decibel at a time (41 us each, 4 ms for 24 dB), and back again before the
// amplifier goes off: a carrier switched hard would click over the whole band. It ends by itself; to hold it, a host writes KEY again.
//
// At reset every output is low, which is the head's own resting state: amplifier off, switch on the dummy load, latches low.
//
// Registers (32 bits, one clock to write, the answer one clock after the address):
//   00 ID        r    "DSC1"
//   04 CTRL      rw   0 RUN  1 ARM (the amplifier may be switched on)  2 CAL (chop the calibration path; on the load throw only)
//                     3 ALT (antenna A and B in turn)  5:4 antenna A  7:6 antenna B   (0 load, 1 H, 2 V, 3 spare)
//   08 PERIOD    rw   clocks from trigger to trigger (55000: 1100 us). Not while running
//   0C ATT       rw   quarter decibels, 0 to 127. The limit of LIMITS is used if it is less
//   10 T_ON      rw   clocks before the trigger at which the amplifier is switched on (600: 12 us; at least 400). Not while running
//   14 LOCK_MIN  rw   clocks that LOCK must have been high (250: 5 us). Not while running
//   18 N_SWEEPS  rw   ARM clears itself after this many transmitted sweeps; 0: no limit
//   1C WDOG      rw   ARM clears itself after this many triggers without a write of this register, or of CTRL with ARM set
//                     (2048); 0: never. Writing it again is how a host says that it is still there: it arms nothing
//   20 STATUS    r    0 LOCK  1 RAMP_FLAG  2 PA_EN  4:3 TX_SEL  5 running  6 serial busy  7 attenuator known  14:8 attenuator now
//                     19:16 state  20 LOCK long enough
//   24 FAULT     r/w1c 0 LOCK fell in a sweep  1 no flag came  2 the flag rose before the attenuator was set  3 watchdog
//                     4 a write refused while running  5 a serial word refused
//   28 SWEEPS    r    triggers given       2C PA_SWEEPS r  sweeps transmitted      30 SKIPPED r  sweeps not transmitted though armed
//   34 T_RISE    r    clocks from the trigger to RAMP_FLAG rising, as seen two clocks late     38 T_FALL r  the same, falling
//   3C SPI_TX    w    a 24-bit word to the synthesizer, PLL_LE pulsed after it. Only while not running
//   40 SPI_RX    r    7:0 MISO sampled in SCK's low half, bits 17 to 24; 15:8 in its high half; 16 busy; 17 a word has finished
//   44 FLAG_BY   rw   clocks after the trigger by which RAMP_FLAG must have risen in a transmitted sweep (2000: 40 us). Not while running
//   50 LIMITS    rw   6:0 the least attenuation with the amplifier on, 14:8 the least on the dummy load for as long as wanted,
//                     quarter decibels. One setting gives 15 to 30 dBm from board to board, so these are the board's own, found at
//                     its bring-up (step 7). After a reset both are 56 (14 dB: the strongest board the data sheets allow then sends
//                     about 0.2 W). A write counts only with 31:16 = 4C4D and not while running (fault 4): a stray word must not
//                     raise the power
//   54 KEY       rw   the carrier on for 13:0 times 20.48 us (at most 335 ms) into antenna 15:14 (0 load, 1 H, 2 V), with 31:16 = 4B45.
//                     Again while it is on: that long from now. Refused (fault 4) while sweeps run, with a fault standing, without LOCK,
//                     on the spare throw, and into another antenna than the one it is on. LIMITS hold here too, on the load always
//                     the load's. A write of CTRL without ARM ends it. Read: 15 it is on or coming or going, 13:0 what is left
//   4C WIRE_ERRS r    attenuator words since RUN that the synthesizer did not answer with 0x18 on MISO (each is a read of its register 0)
//   48 T_JITTER  r    sweeps since RUN whose flag rose at another clock than the sweep before: the trigger is being taken at the
//                     edge of the synthesizer's own clock, and should be moved (a delay at the pin)
//
// RUN is refused (fault 4) while PERIOD is under 2048 clocks or not longer than T_ON.
`timescale 1ns/1ps
`default_nettype none
module head_ctrl #(
    parameter [31:0] ID = 32'h44534331
) (
    input  wire        clk,          // the head's 50 MHz
    input  wire        rst,          // synchronous
    // the host
    input  wire        bus_we,
    input  wire [7:0]  bus_addr,
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    // the head's header
    output wire        sck,
    output wire        mosi,
    output wire        pll_le,
    output wire        att_le,
    input  wire        miso,
    output reg         ramp_trig,
    input  wire        ramp_flag,
    input  wire        lock,
    output wire        pa_en,
    output reg         cal_chop,
    output reg  [1:0]  tx_sel,       // {TX_SEL1, TX_SEL0}
    // for whatever records the echoes
    output reg         sweep_tick,   // one clock at each trigger
    output wire        sweep_gate,   // RAMP_FLAG, synchronized
    output reg  [1:0]  sweep_pol,    // the transmit switch during this sweep
    output reg         sweep_ok,     // this sweep is being transmitted and nothing has gone wrong in it
    output wire        sweeping,     // triggers are being given
    output wire        any_fault,    // a bit of FAULT is set
    output wire [6:0]  att_set       // the attenuator now, quarter dB
);
    localparam US      = 50;         // clocks in a microsecond
    localparam TRIG_W  = 25;         // the trigger is high for 0.5 us
    localparam SETTLE  = 80;         // the attenuator settles in 1.6 us (its data sheet, table 3)
    localparam QUIET   = 150;        // 1.6 us of settling and 1 us of quiet before the amplifier is switched (its maker's rule)
    localparam ATT_MAX = 7'd127;     // 31.75 dB
    localparam ATT_UNKNOWN = 7'd56;  // 14 dB: both limits of a board that nobody has measured
    localparam [15:0] LIMITS_KEY = 16'h4C4D, KEY_KEY = 16'h4B45;
    localparam KEY_STEP = 11'd2047;  // 41 us from one attenuator word to the next: its maker allows 25 kHz
    localparam LOAD_REST = 5'd16;    // sweeps of rest after one on the load with less than its limit
    localparam T_ON_MIN = 16'd400;   // 8 us: 1 us, the word (3.1 us), the settling (1.6 us), and room
    localparam PERIOD_MIN = 24'd2048;
    localparam QUIET_WIRES = 16'd4096;  // 82 us with the flag down before a word is sent unasked: a trigger given just before a reset is
                                        // answered by the flag 20 us later, and this logic no longer knows that it gave one

    // ---------------------------------------------------------------- inputs, two clocks late
    reg [1:0] lock_q, flag_q, miso_q;
    always @(posedge clk) begin
        lock_q <= {lock_q[0], lock};
        flag_q <= {flag_q[0], ramp_flag};
        miso_q <= {miso_q[0], miso};
    end
    wire lock_s = lock_q[1], flag_s = flag_q[1], miso_s = miso_q[1];
    reg  flag_d;
    always @(posedge clk) flag_d <= flag_s;
    wire flag_rose = flag_s & ~flag_d, flag_fell = ~flag_s & flag_d;
    assign sweep_gate = flag_s;

    // ---------------------------------------------------------------- registers
    reg        run, arm, cal, alt;
    reg [1:0]  pol_a, pol_b;
    reg [23:0] period;
    reg [6:0]  att, att_min, att_load;
    reg [15:0] t_on, lock_min, n_sweeps, wdog, flag_by;
    reg [5:0]  fault;
    reg [31:0] sweeps, pa_sweeps, skipped;
    reg [23:0] t_rise, t_fall;
    reg        spi_seen, rise_seen, chop_on, cal_now;
    reg [15:0] jitter, wire_errs;

    reg        running;
    reg [23:0] t;
    reg [15:0] lock_cnt, burst_left, wd_left;
    wire       lock_ok = lock_cnt >= lock_min;
    assign sweeping = running;
    assign any_fault = |fault;

    // ---------------------------------------------------------------- the serial wires
    reg         spi_start, spi_le_att;
    reg  [23:0] spi_word;
    wire        spi_busy, spi_done;
    wire [7:0]  rx_hi, rx_lo;
    head_spi u_spi (.clk(clk), .rst(rst), .start(spi_start), .word(spi_word), .le_pll(1'b1), .le_att(spi_le_att),
                    .busy(spi_busy), .done(spi_done), .rx_hi(rx_hi), .rx_lo(rx_lo),
                    .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso_s));

    // an attenuator setting, as the last byte of a read of the synthesizer's register 0, lowest bit first
    function [23:0] att_word(input [6:0] q);
        att_word = {8'h80, 8'h00, q[0], q[1], q[2], q[3], q[4], q[5], q[6], 1'b0};
    endfunction

    // ---------------------------------------------------------------- the amplifier's line
    // Cleared without waiting for a clock when LOCK is low while the flag is high: the pins themselves, not their synchronized copies.
    // (With a standing carrier the flag is down, and `holding` stands for it.)
    reg  holding;
    wire kill = (ramp_flag | holding) & ~lock;
    reg  pa_r, pa_set, pa_clr;
    always @(posedge clk or posedge kill)
        if (kill)               pa_r <= 1'b0;
        else if (rst | pa_clr)  pa_r <= 1'b0;
        else if (pa_set)        pa_r <= 1'b1;
    assign pa_en = pa_r;

    // ---------------------------------------------------------------- the sweep
    localparam P_INIT = 0, P_INIT_W = 1, P_OFF = 2, P_ON_1US = 3, P_ATT_SET = 4, P_SETTLE = 5, P_ON = 6, P_BLANK_ATT = 7,
               P_BLANK_WAIT = 8, P_OFF_WAIT = 9, P_EMERG = 10, P_EMERG_W = 11, P_EMERG_ATT = 12, P_KEY = 13;
    reg [3:0]  state;
    reg [15:0] cnt;
    reg [6:0]  att_now;
    assign     att_set = att_now;
    reg        att_known, seen_flag, which;       // which antenna the next trigger's sweep has: 0 A, 1 B. It follows the count of
                                                  // triggers and nothing else, so that even and odd sweeps keep their antennas
                                                  // whatever is skipped
    reg [4:0]  load_rest;
    reg [6:0]  chop, sel_hold;
    reg [5:0]  trig_cnt;
    reg        key_on;                            // a carrier is asked for, on, or going
    reg [1:0]  key_ant;
    reg [23:0] key_left;                          // clocks
    reg [10:0] key_div;
    reg [6:0]  key_att;
    reg [10:0] sel_gap;                           // since the transmit switch last moved

    wire [6:0] att_eff   = (att < att_min) ? att_min : att;
    // where the transmit switch should stand while the amplifier is off: on the load unless sweeps are to be transmitted
    wire [1:0] pol_want  = key_on ? key_ant : (running & arm) ? ((alt & which) ? pol_b : pol_a) : 2'b00;
    wire [6:0] att_key   = (key_left == 24'd0) ? ATT_MAX : (key_ant == 2'b00 && att_eff < att_load) ? att_load : att_eff;      // where a standing carrier's attenuator walks to
    wire       pa_wanted = (state == P_ON_1US) | (state == P_ATT_SET) | (state == P_SETTLE) | (state == P_ON) |
                           (state == P_BLANK_ATT) | (state == P_BLANK_WAIT) | (state == P_KEY);
    wire       at_on     = running & (period > {8'd0, t_on}) & (t == period - {8'd0, t_on});
    wire       load_low  = (tx_sel == 2'b00) & (att_eff < att_load);
    wire       wrap      = (t == period - 24'd1);
    wire       host_spi  = bus_we & (bus_addr == 8'h3C);
    // may the amplifier be switched on for the next trigger's sweep?
    // never on the spare throw: its 50 ohm is one 0402, a sixteenth of a watt, and 8 dB puts a ninth of a watt into it (found by
    // a walk of every path against the data sheets, 2026-12-24). Sweeps asked for there are skipped and counted
    wire       spare     = (pol_want == 2'b11) | (tx_sel == 2'b11);
    wire       go        = run & arm & lock_ok & (fault == 6'd0) & (tx_sel == pol_want) & (sel_hold == 7'd0) & ~(load_low & (load_rest != 5'd0)) & ~spare;
    wire       tidy      = (state == P_EMERG) | (state == P_EMERG_W) | (state == P_EMERG_ATT);
    wire       give      = running & wrap & ~tidy & (run | (state != P_OFF));        // a trigger, on this clock
    wire       period_ok = (period >= PERIOD_MIN) & (period > {8'd0, t_on});
    // the trigger has been given, the flag's time has passed, and it has not been seen: the synthesizer is not sweeping
    wire       no_flag   = ~seen_flag & ~flag_s & (t == {8'd0, flag_by}) & (t < period - {8'd0, t_on});

    always @(posedge clk) if (rst) begin
        run <= 1'b0; arm <= 1'b0; cal <= 1'b0; alt <= 1'b0; pol_a <= 2'b00; pol_b <= 2'b00;
        period <= 24'd55000; att <= ATT_MAX; att_min <= ATT_UNKNOWN; att_load <= ATT_UNKNOWN; t_on <= 16'd600; lock_min <= 16'd250; n_sweeps <= 16'd0; wdog <= 16'd2048;
        flag_by <= 16'd2000; rise_seen <= 1'b0; jitter <= 16'd0; wire_errs <= 16'd0;
        fault <= 6'd0; sweeps <= 32'd0; pa_sweeps <= 32'd0; skipped <= 32'd0; t_rise <= 24'd0; t_fall <= 24'd0; spi_seen <= 1'b0;
        running <= 1'b0; t <= 24'd0; lock_cnt <= 16'd0; burst_left <= 16'd0; wd_left <= 16'd0;
        state <= P_INIT; cnt <= QUIET_WIRES; att_now <= ATT_MAX; att_known <= 1'b0; seen_flag <= 1'b0; which <= 1'b0;
        load_rest <= 5'd0; chop <= 7'd0; chop_on <= 1'b0; cal_now <= 1'b0; cal_chop <= 1'b0; ramp_trig <= 1'b0; tx_sel <= 2'b00; sel_hold <= 7'd0; trig_cnt <= 6'd0;
        spi_start <= 1'b0; spi_word <= 24'd0; spi_le_att <= 1'b0; pa_set <= 1'b0; pa_clr <= 1'b0;
        sweep_tick <= 1'b0; sweep_pol <= 2'b00; sweep_ok <= 1'b0;
        key_on <= 1'b0; key_ant <= 2'b00; key_left <= 24'd0; key_div <= 11'd0; key_att <= ATT_MAX; holding <= 1'b0; sel_gap <= 11'd0;
    end else begin
        spi_start <= 1'b0; pa_set <= 1'b0; pa_clr <= 1'b0; sweep_tick <= 1'b0;

        // LOCK must have stayed high
        if (!lock_s) lock_cnt <= 16'd0;
        else if (lock_cnt != 16'hFFFF) lock_cnt <= lock_cnt + 16'd1;

        // the period, and the trigger exactly at its start
        if (running) begin
            t <= wrap ? 24'd0 : t + 24'd1;
            if (wrap) begin
                if (!run && state == P_OFF) running <= 1'b0;                 // a sweep that has its amplifier on gets its trigger
                else if (give) begin
                    sweep_tick <= 1'b1; sweeps <= sweeps + 32'd1; sweep_pol <= tx_sel; which <= ~which;
                    if (load_rest != 0) load_rest <= load_rest - 5'd1;
                    if (arm && wdog != 0) begin
                        if (wd_left == 0) begin arm <= 1'b0; fault[3] <= 1'b1; end
                        else wd_left <= wd_left - 16'd1;
                    end
                end
            end
        end else begin
            t <= 24'd0;
            if (run && period_ok && state == P_OFF && !spi_busy && !spi_start && !key_on) begin     // not while a word of the host's is on the wires
                running <= 1'b1; which <= 1'b1; t <= period - 24'd1;      // the first trigger comes on the next clock; its sweep is
                rise_seen <= 1'b0; jitter <= 16'd0; wire_errs <= 16'd0;
                sel_hold <= US;                                           // never sent, and the one after it has antenna A. (The
                                                                          // switch waits 1 us, so that it does not visit B on the way.)
            end
        end
        // the trigger rises on the clock at which t becomes 0, and so exactly PERIOD clocks after the last one
        if (give) begin ramp_trig <= 1'b1; trig_cnt <= TRIG_W - 1; end
        else if (trig_cnt != 0) trig_cnt <= trig_cnt - 6'd1;
        else ramp_trig <= 1'b0;

        // the flag's times, for the host: the trigger's latency is one of the things the data sheet does not give
        if (flag_rose) begin
            t_rise <= t; rise_seen <= 1'b1;
            if (rise_seen && t != t_rise && jitter != 16'hFFFF) jitter <= jitter + 16'd1;
        end
        if (flag_fell) t_fall <= t;

        // the calibration path's chopper: 500 kHz from the trigger to the flag's fall, in a sweep that is sent into the load's
        // throw, and at no other time: its edges are in the receivers' band
        // (cal_now: CAL as it stood when the amplifier was switched on, so that a sweep on its way keeps its chopper to the end)
        if (!(cal_now && state == P_ON && tx_sel == 2'b00)) begin chop_on <= 1'b0; chop <= 7'd0; cal_chop <= 1'b0; end
        else if (give) begin chop_on <= 1'b1; chop <= 7'd0; cal_chop <= 1'b0; end
        else if (chop_on) begin
            if (chop == 7'd49) begin chop <= 7'd0; cal_chop <= ~cal_chop; end
            else chop <= chop + 7'd1;
        end

        if (cnt != 0) cnt <= cnt - 16'd1;
        if (sel_gap != 0) sel_gap <= sel_gap - 11'd1;

        case (state)
            P_INIT: if (flag_s) cnt <= QUIET_WIRES;
            else if (cnt == 0 && !spi_busy && !host_spi) begin                 // whatever the attenuator held, it now holds 31.75 dB
                spi_word <= att_word(ATT_MAX); spi_le_att <= 1'b1; spi_start <= 1'b1; state <= P_INIT_W;
            end
            P_INIT_W: if (spi_done) begin att_now <= ATT_MAX; att_known <= 1'b1; state <= P_OFF; end
            P_OFF: begin
                sweep_ok <= 1'b0;
                // the switch moves only here, with the amplifier off for 1 us already, and then rests 1 us before it may move again
                // or the amplifier may come on
                if (sel_hold != 0) sel_hold <= sel_hold - 7'd1;
                // (nor twice within 41 us: its maker allows 25 kHz, and a stop and a start, or two dots, can come close together)
                else if (tx_sel != pol_want && sel_gap == 0) begin tx_sel <= pol_want; sel_hold <= US; sel_gap <= KEY_STEP; end
                if (at_on && go) begin
                    pa_set <= 1'b1; seen_flag <= 1'b0; cnt <= US; state <= P_ON_1US; cal_now <= cal;
                    if (load_low) load_rest <= LOAD_REST;
                end
                if (key_on) begin
                    if (key_left == 0 || !lock_ok || fault != 0) key_on <= 1'b0;                     // ended, or LOCK went, before it began
                    else if (tx_sel == key_ant && sel_hold == 0) begin pa_set <= 1'b1; cnt <= US; state <= P_ON_1US; key_div <= KEY_STEP; end
                end
            end
            P_ON_1US: if (cnt == 0 && key_on) begin holding <= 1'b1; state <= P_KEY; end
            else if (cnt == 0) begin
                spi_word <= att_word(att_eff); spi_le_att <= 1'b1; spi_start <= 1'b1; state <= P_ATT_SET;
            end
            P_ATT_SET: if (spi_done) begin att_now <= att_eff; cnt <= SETTLE; state <= P_SETTLE; end
            P_SETTLE: if (cnt == 0) begin sweep_ok <= 1'b1; state <= P_ON; end
            P_ON: begin
                if (flag_s) seen_flag <= 1'b1;
                if (seen_flag && !flag_s) begin
                    spi_word <= att_word(ATT_MAX); spi_le_att <= 1'b1; spi_start <= 1'b1; state <= P_BLANK_ATT;
                end else if (no_flag) begin                    // no flag came: the synthesizer stands at its start frequency, so the
                    fault[1] <= 1'b1; arm <= 1'b0;             // amplifier is taken off in the proper order
                    spi_word <= att_word(ATT_MAX); spi_le_att <= 1'b1; spi_start <= 1'b1; state <= P_BLANK_ATT;
                end else if (at_on) begin fault[1] <= 1'b1; state <= P_EMERG; end     // it came and never went
            end
            // the carrier: its attenuator walks to where it should stand, and home again when the time is over
            P_KEY: begin
                if (key_left != 0) key_left <= key_left - 24'd1;
                if (key_div != 0) key_div <= key_div - 11'd1;
                if (spi_done) att_now <= key_att;
                if (flag_s) begin fault[2] <= 1'b1; holding <= 1'b0; state <= P_EMERG; end           // the synthesizer is sweeping: this is no carrier
                else if (key_div == 0 && !spi_busy && !spi_start) begin
                    if (att_now != att_key) begin
                        key_att <= (att_now > att_key) ? att_now - 7'd1 : att_now + 7'd1;
                        spi_word <= att_word((att_now > att_key) ? att_now - 7'd1 : att_now + 7'd1); spi_le_att <= 1'b1; spi_start <= 1'b1; key_div <= KEY_STEP;
                    end else if (key_left == 0) begin holding <= 1'b0; cnt <= QUIET; state <= P_BLANK_WAIT; end      // home, and 41 us have passed
                end
            end
            P_BLANK_ATT: if (spi_done) begin att_now <= ATT_MAX; cnt <= QUIET; state <= P_BLANK_WAIT; end
            P_BLANK_WAIT: if (cnt == 0) begin pa_clr <= 1'b1; cnt <= US; state <= P_OFF_WAIT; end
            P_OFF_WAIT: if (cnt == 0 && key_on) begin key_on <= 1'b0; state <= P_OFF; end
            else if (cnt == 0) begin
                pa_sweeps <= pa_sweeps + 32'd1; sweep_ok <= 1'b0;
                if (n_sweeps != 0) begin
                    if (burst_left <= 16'd1) begin arm <= 1'b0; burst_left <= 16'd0; end
                    else burst_left <= burst_left - 16'd1;
                end
                state <= P_OFF;
            end
            // something went wrong with the amplifier on: off at once, then tidy up when the wires may be used
            // (no trigger is given meanwhile: the flag must stay down for the word, and a sweep with nothing in it is no sweep)
            P_EMERG: begin pa_clr <= 1'b1; arm <= 1'b0; sweep_ok <= 1'b0; key_on <= 1'b0; key_left <= 24'd0; holding <= 1'b0; cnt <= QUIET_WIRES; state <= P_EMERG_W; end
            P_EMERG_W: if (flag_s) cnt <= QUIET_WIRES;
            else if (cnt == 0 && !spi_busy) begin
                spi_word <= att_word(ATT_MAX); spi_le_att <= 1'b1; spi_start <= 1'b1; state <= P_EMERG_ATT;
            end
            P_EMERG_ATT: if (spi_done) begin att_now <= ATT_MAX; state <= P_OFF; end     // ARM is clear, so P_OFF puts the switch on the load
            default: state <= P_INIT;
        endcase

        // armed, and the coming sweep is not sent: for want of LOCK, for a fault, for the load's rest, or because the last one is not tidied up
        if (at_on && run && arm && !(state == P_OFF && go)) skipped <= skipped + 32'd1;
        // the flag rose before the attenuator was at its setting: this sweep is not what it claims to be
        if (flag_rose && (state == P_ON_1US || state == P_ATT_SET || state == P_SETTLE)) fault[2] <= 1'b1;
        // the amplifier's line was cleared by the pins (LOCK fell in a sweep), or the synchronized copies say the same
        if (pa_wanted && state != P_ON_1US && (!pa_r || ((flag_s || holding) && !lock_s))) begin
            fault[0] <= 1'b1; state <= P_EMERG;
        end

        // ------------------------------------------------------------ the host's writes
        if (bus_we) case (bus_addr)
            8'h04: begin
                run <= bus_wdata[0] & period_ok; arm <= bus_wdata[1]; cal <= bus_wdata[2]; alt <= bus_wdata[3];
                if (bus_wdata[0] && !period_ok) fault[4] <= 1'b1;
                pol_a <= bus_wdata[5:4]; pol_b <= bus_wdata[7:6];
                if (bus_wdata[1]) begin wd_left <= wdog; if (!arm) burst_left <= n_sweeps; end
                else key_left <= 24'd0;
            end
            8'h08: if (running) fault[4] <= 1'b1; else period <= bus_wdata[23:0];
            8'h0C: att <= bus_wdata[6:0];
            8'h10: if (running) fault[4] <= 1'b1; else t_on <= (bus_wdata[15:0] < T_ON_MIN) ? T_ON_MIN : bus_wdata[15:0];
            8'h14: if (running) fault[4] <= 1'b1; else lock_min <= bus_wdata[15:0];
            8'h18: n_sweeps <= bus_wdata[15:0];
            8'h1C: begin wdog <= bus_wdata[15:0]; wd_left <= bus_wdata[15:0]; end      // "the host is still here"
            8'h24: fault <= fault & ~bus_wdata[5:0];
            8'h44: if (running) fault[4] <= 1'b1; else flag_by <= bus_wdata[15:0];
            8'h50: if (running || run || key_on || state != P_OFF || bus_wdata[31:16] != LIMITS_KEY) fault[4] <= 1'b1;
                   else begin att_min <= bus_wdata[6:0]; att_load <= bus_wdata[14:8]; end
            8'h54: if (bus_wdata[31:16] != KEY_KEY || running || run || fault != 0 || !lock_ok || bus_wdata[15:14] == 2'b11 || spi_busy && !key_on
                       || !(key_on ? (key_ant == bus_wdata[15:14] && key_left != 0) : state == P_OFF)) fault[4] <= 1'b1;
                   else begin key_on <= 1'b1; key_ant <= bus_wdata[15:14]; key_left <= {bus_wdata[13:0], 10'd0}; end
            8'h3C: if (running || run || key_on || spi_busy || state != P_OFF) fault[5] <= 1'b1;
                   else begin spi_word <= bus_wdata[23:0]; spi_le_att <= 1'b0; spi_start <= 1'b1; spi_seen <= 1'b0; end
            default: ;
        endcase
        if (spi_done && state == P_OFF) spi_seen <= 1'b1;
        // every attenuator word is a read of the synthesizer's register 0: a check of the wires and of the synthesizer, for nothing
        if (spi_done && spi_le_att && rx_lo != 8'h18 && rx_hi != 8'h18 && wire_errs != 16'hFFFF) wire_errs <= wire_errs + 16'd1;
    end

    // ---------------------------------------------------------------- the host's reads
    always @(posedge clk) case (bus_addr)
        8'h00: bus_rdata <= ID;
        8'h04: bus_rdata <= {24'd0, pol_b, pol_a, alt, cal, arm, run};
        8'h08: bus_rdata <= {8'd0, period};
        8'h0C: bus_rdata <= {25'd0, att};
        8'h10: bus_rdata <= {16'd0, t_on};
        8'h14: bus_rdata <= {16'd0, lock_min};
        8'h18: bus_rdata <= {16'd0, n_sweeps};
        8'h1C: bus_rdata <= {16'd0, wdog};
        8'h20: bus_rdata <= {11'd0, lock_ok, state, 1'b0, att_now, att_known, spi_busy, running, tx_sel, pa_r, flag_s, lock_s};
        8'h24: bus_rdata <= {26'd0, fault};
        8'h28: bus_rdata <= sweeps;
        8'h2C: bus_rdata <= pa_sweeps;
        8'h30: bus_rdata <= skipped;
        8'h34: bus_rdata <= {8'd0, t_rise};
        8'h38: bus_rdata <= {8'd0, t_fall};
        8'h40: bus_rdata <= {14'd0, spi_seen, spi_busy, rx_hi, rx_lo};
        8'h44: bus_rdata <= {16'd0, flag_by};
        8'h48: bus_rdata <= {16'd0, jitter};
        8'h4C: bus_rdata <= {16'd0, wire_errs};
        8'h50: bus_rdata <= {17'd0, att_load, 1'b0, att_min};
        8'h54: bus_rdata <= {16'd0, key_on, 1'b0, key_left[23:10]};
        default: bus_rdata <= 32'd0;
    endcase
endmodule
`default_nettype wire
