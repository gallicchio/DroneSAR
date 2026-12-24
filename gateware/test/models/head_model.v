// head_model.v: the DroneSAR-C RF head as its controller sees it through the 2x20 header,
// with monitors that count every breach of the interface's rules.
//
// Wiring: read from head/hardware/checks/netlist.net (the table is in MODELS.md).
// Chips: lmx2491_model.v and pe43711_model.v; the two switches and the amplifier's
// enable from their data sheets' truth tables. Rules V1 to V14: docs/HEAD_INTERFACE.md.
// Rules V15 to V25: added here, each with its reason in MODELS.md.
//
// A breach prints one line, "VIOLATION V<n> at <time> ns: <what>", and adds one to
// n_viol and to viol[n]. Nothing here is measured: it is two data sheets' worth of
// reading, and where they are silent a parameter picks the reading.
//
// Behavioural, Verilog-2005, for Icarus. MIT licence (see LICENSE).

`timescale 1ns/1ps

module head_model #(
    // ---- the head's clock ----
    parameter real    CLK_PERIOD_NS   = 20.0,     // 50 MHz (Y1)
    parameter real    OSC_HIGH_NS     = 10.0,     // its high time; the doubler in the synthesizer uses both edges
    parameter real    OSC_START_NS    = 0.0,      // from power to the first edge
    parameter real    CLKOUT_DELAY_NS = 3.0,      // oscillator to the controller's clk50: an estimate (SN65LVDS1: 1.5 to 3.1 ns, and the header)

    // ---- the board ----
    parameter integer LOOP_CPPOL      = 1,        // the charge pump polarity this loop locks with (-1: either). The loop filter's
                                                  // op amp inverts (netlist: CP to U3's inverting input) and the VCO tunes upward

    // ---- rules V1 to V14 ----
    parameter real    TD_NS           = 1000.0,   // V1, V2, V19: the amplifier's quiet time (QPA9501 p.3: Td of 1 us or more)
    parameter real    T_ATT_NS        = 0.0,      // V1: added to TD_NS for the attenuator to act after its latch (data sheet: 275 ns to
                                                  //     switch, 1.6 us to settle, both typical). 0: the rule as HEAD_INTERFACE words it
    parameter integer ATT_MAX_QDB     = 127,      // 31.75 dB
    parameter integer ATT_MIN_QDB     = 16,       // V4: 4 dB
    parameter integer LOAD_MIN_QDB    = 32,       // V11: 8 dB
    parameter real    V5_NS           = 20.0,     // V5: how long PA_EN may stay high after LOCK fell in a sweep
    parameter real    V9_PERIOD_NS    = 20.0,     // V9: triggers are a whole number of these apart
    parameter real    V9_ALIGN_NS     = 5.0,      // V9: and this near a rising edge of clk50
    parameter real    V9_TOL_NS       = 0.01,
    parameter real    F_LO_HZ         = 5650.0e6, // V10
    parameter real    F_HI_HZ         = 5925.0e6,
    parameter integer V10_WHEN        = 0,        // V10 "unmuted" means: 0 PA_EN high; 1 PA_EN high, less than 31.75 dB and an antenna
                                                  //     throw; 2 always (whenever the synthesizer is not in power-down)
    parameter real    V11_NS          = 10.0e6,   // V11: 10 ms
    parameter real    SW_MIN_GAP_NS   = 40000.0,  // V12: 25 kHz (PE42442 p.4)
    parameter real    SW_SKEW_NS      = 100.0,    // V12: TX_SEL1 and TX_SEL0 changing within this are one switching event

    // ---- rules V15 to V25 ----
    parameter real    ATT_MIN_GAP_NS  = 40000.0,  // V18: 25 kHz (PE43711 p.6)
    parameter real    TRIG_GUARD_NS   = 1.0,      // V21: RAMP_TRIG's edge this near the synthesizer's phase detector clock is unsafe
    parameter real    V23_WINDOW_NS   = 100.0e6,  // V23: within 100 ms ...
    parameter real    V23_ON_NS       = 10.0e6,   //      ... no more than 10 ms on the dummy load with less than 8 dB
    parameter real    V25_SPAN_HZ     = 265.0e6,  // V25: the frequency may move no faster than this span ...
    parameter real    V25_MIN_NS      = 30000.0,  //      ... in this time (HEAD_INTERFACE: the way back is 30 us or more)

    parameter [26:1]  RULE_EN         = {26{1'b1}}, // bit n: rule Vn is checked
    parameter integer MAX_PRINT       = 50          // lines printed for one rule; breaches beyond are counted only
) (
    output wire       clk50,       // the head's own 50 MHz clock, as the controller receives it (CLKP)
    input  wire       sck, mosi, pll_le, att_le,
    output wire       miso,
    input  wire       ramp_trig,
    output wire       ramp_flag, lock,
    input  wire       pa_en, cal_chop,
    input  wire [1:0] tx_sel,      // {TX_SEL1, TX_SEL0}
    input  wire       power        // 1: the head's supplies are up
);

    localparam integer NV  = 26;
    localparam real    EPS = 0.0005;

    // ------------------------------------------------------------------ what a test bench may look at
    integer n_viol;                // all breaches
    integer viol [1:NV];           // by rule (V1 to V14 as asked; V15 to V26 added, so the array is longer than 16)
    integer tx_throw;              // 0 dummy load and calibration path, 1 H, 2 V, 3 spare (49.9 ohm); -1 without power or with an X
    reg     chop_to_rx;            // 1: the chopper passes the calibration signal to the receivers; 0: into its 49.9 ohm
    wire    pa_on;                 // the amplifier is enabled
    wire [31:0] att_qdb = u_att.att_qdb;   // the attenuator's setting in quarter dB, also u_att.att_qdb

    // ------------------------------------------------------------------ the header, as the netlist has it
    wire pw = (power === 1'b1);

    // Each input: 330 ohm in series, then 10 k to ground at the chip (R2011/R2012 ... R2091/R2092).
    // A pin left open therefore reads low.
    wire sck_r      = (sck       === 1'bz) ? 1'b0 : sck;        // SCK_R:   U1.14 CLK and U11.17 CLK
    wire mosi_r     = (mosi      === 1'bz) ? 1'b0 : mosi;       // MOSI_R:  U1.15 DATA and U11.18 SI
    wire pll_le_r   = (pll_le    === 1'bz) ? 1'b0 : pll_le;     // PLL_LE_R: U1.16 LE
    wire att_le_r   = (att_le    === 1'bz) ? 1'b0 : att_le;     // ATT_LE_R: U11.16 LE
    wire trig_r     = (ramp_trig === 1'bz) ? 1'b0 : ramp_trig;  // RAMP_TRIG_R: U1.20 TRIG1
    wire pa_r       = (pa_en     === 1'bz) ? 1'b0 : pa_en;      // PA_EN_R: U12.5 PA_EN
    wire chop_r     = (cal_chop  === 1'bz) ? 1'b0 : cal_chop;   // CAL_CHOP_R: U15.1 (1A)
    wire [1:0] txsel_r;                                         // TX_SEL0_R: U13.17 V1; TX_SEL1_R: U13.18 V2
    assign txsel_r[0] = (tx_sel[0] === 1'bz) ? 1'b0 : tx_sel[0];
    assign txsel_r[1] = (tx_sel[1] === 1'bz) ? 1'b0 : tx_sel[1];

    // The oscillator (Y1) feeds the synthesizer's OSCin (through R102, C102) and the LVDS driver (U6) to pins 17, 18.
    reg osc;
    realtime t_osc0;               // its first rising edge since the supplies came up; the others are whole periods after it
    initial begin osc = 1'b0; t_osc0 = 0.0; end

    function real osc_phase;       // time since the oscillator last rose, at the time t (worked out, so that nothing runs at every edge)
        input real t;
        real d;
        begin
            d = t - t_osc0;
            osc_phase = d - CLK_PERIOD_NS * $floor(d / CLK_PERIOD_NS);
        end
    endfunction
    always begin
        osc = 1'b0;
        wait (pw);
        #(OSC_START_NS);
        t_osc0 = $realtime;
        while (pw) begin
            osc = 1'b1; #(OSC_HIGH_NS);
            osc = 1'b0; #(CLK_PERIOD_NS - OSC_HIGH_NS);
        end
    end
    assign #(CLKOUT_DELAY_NS) clk50 = osc;

    // TRIG1 is driven through 330 ohm: if the synthesizer is programmed to drive the pin, the synthesizer wins.
    wire trig1_pin;
    assign (weak1, weak0) trig1_pin = trig_r;

    // U1. CE (pin 13) is pulled to its supply by R112: high whenever there is power.
    // MUXout (17), MOD (12) and TRIG2 (21) leave through 100 ohm (R2111, R2121, R2131) with no pull-down on the head.
    lmx2491_model #(.QUIET(1), .CPPOL_FOR_LOCK(LOOP_CPPOL), .FOSC_HZ(1.0e9 / CLK_PERIOD_NS),
                    .WATCH_LO_HZ(F_LO_HZ), .WATCH_HI_HZ(F_HI_HZ)) u_pll (
        .CLK(sck_r), .DATA(mosi_r), .LE(pll_le_r), .CE(pw),
        .TRIG1(trig1_pin), .TRIG2(lock), .MOD(ramp_flag), .MUXout(miso),
        .OSCin(osc), .VCC(pw)
    );

    // U11. P/S (pin 3) is tied to its supply: serial. Its seven parallel pins are grounded.
    pe43711_model #(.QUIET(1), .PAR_PINS(7'd0)) u_att (
        .CLK(sck_r), .SI(mosi_r), .LE(att_le_r), .PS(1'b1), .VDD(pw)
    );

    // U12, QPA9501: PA_EN high enables (truth table, p.3).
    assign pa_on = pw && (pa_r === 1'b1);

    // U13, PE42442, two-pin control with V3 grounded (Table 5A, p.4): V2 V1 = 00 RF4, 01 RF1, 10 RF2, 11 RF3.
    // Netlist: RF4 (pin 5) TX_LOAD, RF1 (14) TX_H to J1, RF2 (11) TX_V to J2, RF3 (8) TX_NC, 49.9 ohm.
    always @(pw or txsel_r) begin
        if (!pw) tx_throw = -1;
        else case (txsel_r)
            2'b00:   tx_throw = 0;
            2'b01:   tx_throw = 1;
            2'b10:   tx_throw = 2;
            2'b11:   tx_throw = 3;
            default: tx_throw = -1;
        endcase
    end

    // U15 (two inverters in a row) and U14, SKY13351 (Table 5, p.5). CAL_CHOP -> 1A; 1Y = CHOP_N -> VCTL1 and 2A;
    // 2Y = CHOP -> VCTL2. CAL_CHOP high: VCTL1 0, VCTL2 1: INPUT to OUTPUT1, which goes to the receivers' couplers.
    // CAL_CHOP low: INPUT to OUTPUT2, which ends in 49.9 ohm (R1404).
    always @(pw or chop_r) chop_to_rx = pw ? chop_r : 1'bx;

    // What an FPGA with pull-downs on its inputs reads (HEAD_INTERFACE asks for them).
    wire flag_in = (ramp_flag === 1'b1);
    wire lock_in = (lock      === 1'b1);

    // ------------------------------------------------------------------ counting
    integer i;
    initial begin
        n_viol = 0;
        for (i = 1; i <= NV; i = i + 1) viol[i] = 0;
    end

    // "automatic": several rules look at the same edge, and Icarus would run a static task for all of them with
    // the last caller's arguments (the note in lmx2491_model.v). Found when V20 was counted as a second V19.
    task automatic breach;
        input integer id;
        input [8*160:1] what;
        begin
            if (RULE_EN[id]) begin
                viol[id] = viol[id] + 1;
                n_viol   = n_viol + 1;
                if (MAX_PRINT == 0 || viol[id] <= MAX_PRINT)
                    $display("VIOLATION V%0d at %0.3f ns: %0s", id, $realtime, what);
                else if (viol[id] == MAX_PRINT + 1)
                    $display("VIOLATION V%0d at %0.3f ns: (more of these are counted, not printed)", id, $realtime);
            end
        end
    endtask

    task report;                   // a table of the counts, for the end of a test
        integer k;
        begin
            $display("head_model: %0d violation(s)", n_viol);
            for (k = 1; k <= NV; k = k + 1)
                if (viol[k] != 0) $display("  V%0d: %0d", k, viol[k]);
        end
    endtask

    // ------------------------------------------------------------------ earlier values and time stamps
    reg        sck_q, mosi_q, pll_le_q, att_le_q;
    integer    att_q;
    realtime   t_pa_rise, t_pa_fall, t_pw_rise, t_trig_rise;
    initial begin
        sck_q = 1'b0; mosi_q = 1'b0; pll_le_q = 1'b0; att_le_q = 1'b0; att_q = 127;
        t_pa_rise = -1.0e12; t_pa_fall = -1.0e12; t_pw_rise = -1.0e12; t_trig_rise = -1.0e12;
    end
    always @(sck_r or mosi_r or pll_le_r or att_le_r) begin
        sck_q <= sck_r; mosi_q <= mosi_r; pll_le_q <= pll_le_r; att_le_q <= att_le_r;
    end
    always @(u_att.ev_change) att_q <= u_att.att_qdb;
    always @(posedge pa_r)  t_pa_rise = $realtime;
    always @(negedge pa_r)  t_pa_fall = $realtime;

    // ================================================================== the rules of docs/HEAD_INTERFACE.md

    // V1: PA_EN changes while the attenuator is not at 31.75 dB, or within 1 us of an attenuator change.
    always @(pa_r) if (pw && $realtime > 0.0 && pa_r !== 1'bx) begin : v1
        reg [8*160:1] m;
        if (u_att.att_qdb != ATT_MAX_QDB) begin
            $sformat(m, "PA_EN %0s with the attenuator at %0.2f dB, not 31.75", pa_r ? "rose" : "fell", u_att.att_qdb / 4.0);
            breach(1, m);
        end
        else if ($realtime - u_att.t_change < TD_NS + T_ATT_NS - EPS) begin
            $sformat(m, "PA_EN %0s %0.1f ns after the attenuator changed; %0.1f ns are asked", pa_r ? "rose" : "fell",
                     $realtime - u_att.t_change, TD_NS + T_ATT_NS);
            breach(1, m);
        end
    end

    // V2: the attenuator leaves 31.75 dB sooner than 1 us after PA_EN rose.
    always @(u_att.ev_change) if (pa_on && att_q == ATT_MAX_QDB && u_att.att_qdb != ATT_MAX_QDB
                                  && $realtime - t_pa_rise < TD_NS - EPS) begin : v2
        reg [8*160:1] m;
        $sformat(m, "the attenuator left 31.75 dB %0.1f ns after PA_EN rose; %0.1f ns are asked", $realtime - t_pa_rise, TD_NS);
        breach(2, m);
    end

    // V3: TX_SEL changes while PA_EN is high.
    always @(txsel_r) if (pw && $realtime > 0.0 && pa_r === 1'b1)
        breach(3, "TX_SEL changed while PA_EN was high");

    // V4: PA_EN high with less than 4 dB in the attenuator.
    wire c4 = pa_on && (u_att.att_qdb < ATT_MIN_QDB);
    always @(posedge c4) begin : v4
        reg [8*160:1] m;
        $sformat(m, "PA_EN high with %0.2f dB in the attenuator; 4 dB is the least", u_att.att_qdb / 4.0);
        breach(4, m);
    end

    // V5: PA_EN high while LOCK is low and RAMP_FLAG is high, for longer than one 20 ns clock.
    wire c5 = pa_on && !lock_in && flag_in;
    always begin : v5
        wait (c5 === 1'b1);
        fork : v5w
            begin #(V5_NS + 0.001); disable v5w; end
            begin wait (c5 !== 1'b1); disable v5w; end
        join
        if (c5 === 1'b1) begin
            breach(5, "PA_EN still high after LOCK had been low in a sweep (RAMP_FLAG high) for more than one clock");
            wait (c5 !== 1'b1);
        end
    end

    // V6: any edge on SCK, MOSI, PLL_LE or ATT_LE while RAMP_FLAG is high.
    always @(sck_r or mosi_r or pll_le_r or att_le_r) if (pw && flag_in && $realtime > 0.0) begin : v6
        if (sck_r    !== sck_q)    breach(6, "an edge on SCK while RAMP_FLAG was high");
        if (mosi_r   !== mosi_q)   breach(6, "an edge on MOSI while RAMP_FLAG was high");
        if (pll_le_r !== pll_le_q) breach(6, "an edge on PLL_LE while RAMP_FLAG was high");
        if (att_le_r !== att_le_q) breach(6, "an edge on ATT_LE while RAMP_FLAG was high");
    end

    // V7: an attenuator latch whose serial stream, as the synthesizer saw it, was not a whole 24-bit read of
    // register 0; or a synthesizer register changed by a transfer that ended with ATT_LE.
    reg v7_open;                   // ATT_LE rose on a word the synthesizer has not been told to close yet
    initial v7_open = 1'b0;
    always @(posedge att_le_r) if (pw) begin : v7
        reg [8*160:1] m;
        #0.001;                    // let a PLL_LE that rose at the same instant close the word first
        if (u_pll.bitcnt == 0) begin
            if (u_pll.n_frames == 0)
                breach(7, "ATT_LE rose and the synthesizer has seen no word at all");
            else if (u_pll.last_bits != 24 || u_pll.last_rw !== 1'b1 || u_pll.last_addr != 15'd0) begin
                $sformat(m, "ATT_LE rose after a word the synthesizer took as %0d bits, %0s, address %0d: not a 24-bit read of register 0",
                         u_pll.last_bits, u_pll.last_rw ? "read" : "write", u_pll.last_addr);
                breach(7, m);
            end
            else if (u_pll.last_changes != 0)
                breach(7, "the word that ended with ATT_LE changed a synthesizer register");
        end
        else begin
            if (u_pll.bitcnt < 16) begin
                $sformat(m, "ATT_LE rose with %0d bits of a %0s open in the synthesizer, its address not yet whole: not a 24-bit read of register 0",
                         u_pll.bitcnt, u_pll.frame_rw ? "read" : "write");
                breach(7, m);
            end
            else if (u_pll.bitcnt != 24 || u_pll.frame_rw !== 1'b1 || u_pll.frame_addr != 15'd0) begin
                $sformat(m, "ATT_LE rose with %0d bits of a %0s at address %0d open in the synthesizer: not a 24-bit read of register 0",
                         u_pll.bitcnt, u_pll.frame_rw ? "read" : "write", u_pll.frame_addr);
                breach(7, m);
            end
            else if (u_pll.frame_changes != 0)
                breach(7, "the word that ended with ATT_LE changed a synthesizer register");
            else v7_open = 1'b1;
        end
    end
    always @(posedge sck_r) if (pw && v7_open) begin
        v7_open = 1'b0;
        breach(7, "clocks went on after ATT_LE before PLL_LE closed the word: the synthesizer sees more than 24 bits");
    end
    always @(posedge pll_le_r) v7_open = 1'b0;

    // V8: ATT_LE high at any time while a synthesizer write is being clocked.
    wire c8 = pw && (att_le_r === 1'b1) && (u_pll.bitcnt != 0) && (u_pll.frame_rw === 1'b0);
    always @(posedge c8)
        breach(8, "ATT_LE high while a synthesizer write is being clocked");

    // V9: RAMP_TRIG rising not a whole multiple of 20 ns after the one before, or not at clk50's rising edge.
    realtime t_trig_prev;
    initial t_trig_prev = -1.0;
    always @(posedge trig_r) if (pw && $realtime > 0.0) begin : v9
        reg [8*160:1] m;
        real d, dt, k;
        d = osc_phase($realtime - CLKOUT_DELAY_NS);      // since clk50 last rose
        if (d > V9_ALIGN_NS + EPS && (CLK_PERIOD_NS - d) > V9_ALIGN_NS + EPS) begin
            $sformat(m, "RAMP_TRIG rose %0.3f ns after clk50's rising edge; within %0.1f ns is asked", d, V9_ALIGN_NS);
            breach(9, m);
        end
        if (t_trig_prev >= 0.0) begin
            dt = $realtime - t_trig_prev;
            k  = $rtoi(dt / V9_PERIOD_NS + 0.5);
            if (dt - k * V9_PERIOD_NS > V9_TOL_NS || k * V9_PERIOD_NS - dt > V9_TOL_NS) begin
                $sformat(m, "RAMP_TRIG rose %0.3f ns after the one before: not a whole number of %0.1f ns", dt, V9_PERIOD_NS);
                breach(9, m);
            end
        end
        t_trig_prev = $realtime;
    end
    always @(negedge pw) t_trig_prev = -1.0;       // the clock stops with the supplies: the next trigger starts a new grid

    // V10: the commanded frequency outside 5650 to 5925 MHz while powered up and unmuted.
    reg c10;
    initial c10 = 1'b0;
    always @(u_pll.ev_band or u_pll.pll_on or pa_r or txsel_r or u_att.ev_change or pw) begin : v10
        reg [8*160:1] m;
        reg unmuted, now10;
        case (V10_WHEN)
            0:       unmuted = (pa_r === 1'b1);
            1:       unmuted = (pa_r === 1'b1) && (u_att.att_qdb < ATT_MAX_QDB) && (txsel_r == 2'b01 || txsel_r == 2'b10);
            default: unmuted = 1'b1;
        endcase
        now10 = pw && u_pll.pll_on && unmuted && u_pll.out_of_band;   // the synthesizer model compares with F_LO_HZ, F_HI_HZ
        if (now10 && !c10) begin
            $sformat(m, "the synthesizer is told %0.4f MHz, outside %0.0f to %0.0f MHz", u_pll.freq_hz / 1.0e6, F_LO_HZ / 1.0e6, F_HI_HZ / 1.0e6);
            breach(10, m);
        end
        c10 = now10;
    end

    // V11: PA_EN high for more than 10 ms on the dummy load throw with less than 8 dB.
    wire c11 = pa_on && (txsel_r === 2'b00) && (u_att.att_qdb < LOAD_MIN_QDB);
    always begin : v11
        wait (c11 === 1'b1);
        fork : v11w
            begin #(V11_NS + 0.001); disable v11w; end
            begin wait (c11 !== 1'b1); disable v11w; end
        join
        if (c11 === 1'b1) begin
            breach(11, "PA_EN high on the dummy load with less than 8 dB for longer than the time allowed");
            wait (c11 !== 1'b1);
        end
    end

    // V12: TX_SEL changing more often than 25,000 times a second (PE42442 p.4: the time between switching events).
    realtime t_sw;
    initial t_sw = -1.0e12;
    always @(txsel_r) if (pw && $realtime > 0.0) begin : v12
        reg [8*160:1] m;
        if ($realtime - t_sw > SW_SKEW_NS) begin
            if ($realtime - t_sw < SW_MIN_GAP_NS - EPS) begin
                $sformat(m, "TX_SEL changed %0.1f ns after its change before; 25 kHz allows %0.1f ns", $realtime - t_sw, SW_MIN_GAP_NS);
                breach(12, m);
            end
            t_sw = $realtime;
        end
    end

    // V13: any control input driven high while power is 0.
    wire [8:0] hi13 = {tx_sel[1] === 1'b1, tx_sel[0] === 1'b1, cal_chop === 1'b1, pa_en === 1'b1, ramp_trig === 1'b1,
                       att_le === 1'b1, pll_le === 1'b1, mosi === 1'b1, sck === 1'b1};
    reg  [8:0] hi13_q;
    reg        pw13_q;
    initial begin hi13_q = 9'd0; pw13_q = 1'b0; end
    always @(hi13 or pw) begin : v13
        integer k;
        reg [8*160:1] m;
        if (!pw)
            for (k = 0; k < 9; k = k + 1)
                if (hi13[k] && (!hi13_q[k] || pw13_q)) begin
                    $sformat(m, "%0s is driven high while the head has no power", name13(k));
                    breach(13, m);
                end
        hi13_q = hi13;
        pw13_q = pw;
    end
    function [8*10:1] name13;
        input integer k;
        begin
            case (k)
                0: name13 = "SCK";      1: name13 = "MOSI";     2: name13 = "PLL_LE";
                3: name13 = "ATT_LE";   4: name13 = "RAMP_TRIG"; 5: name13 = "PA_EN";
                6: name13 = "CAL_CHOP"; 7: name13 = "TX_SEL0";  default: name13 = "TX_SEL1";
            endcase
        end
    endfunction

    // V14: CAL_CHOP toggling while the transmit switch is not on the load throw.
    always @(chop_r) if (pw && $realtime > 0.0 && chop_r !== 1'bx && txsel_r !== 2'b00)
        breach(14, "CAL_CHOP changed while the transmit switch was not on the load throw");

    // ================================================================== rules the data sheets add

    // V15: the synthesizer's serial timing (LMX2491 p.6).
    integer seen15;
    initial seen15 = 0;
    always @(u_pll.n_timing) while (seen15 < u_pll.n_timing) begin
        seen15 = seen15 + 1;
        breach(15, u_pll.last_timing);
    end

    // V16: a word or a setting the synthesizer's data sheet forbids or does not define.
    integer seen16;
    initial seen16 = 0;
    always @(u_pll.n_misuse) while (seen16 < u_pll.n_misuse) begin
        seen16 = seen16 + 1;
        breach(16, u_pll.last_misuse);
    end
    always @(posedge u_pll.trig1_out)
        breach(16, "TRIG1 is programmed as an output: it drives against RAMP_TRIG through 330 ohm");

    // V17: the attenuator's word (PE43711 Table 7 p.10, Figure 2 p.7, and its transparent latch p.8).
    integer seen17;
    initial seen17 = 0;
    wire [31:0] att_bad = u_att.n_timing + u_att.n_word + u_att.n_transp;
    always @(att_bad) while (seen17 < att_bad) begin
        seen17 = seen17 + 1;
        breach(17, u_att.last_msg);
    end

    // V18: the attenuator switched faster than 25 kHz (PE43711 p.6).
    realtime t18;
    initial t18 = -1.0e12;
    always @(u_att.ev_change) if (pw && u_att.att_qdb != att_q) begin : v18
        reg [8*160:1] m;
        if ($realtime - t18 < ATT_MIN_GAP_NS - EPS) begin
            $sformat(m, "the attenuator changed %0.1f ns after its change before; 25 kHz allows %0.1f ns", $realtime - t18, ATT_MIN_GAP_NS);
            breach(18, m);
        end
        t18 = $realtime;
    end

    // V19: the amplifier's supply sequence (QPA9501 p.3): supply 1 us before PA_EN rises, PA_EN low 1 us before it goes.
    always @(posedge pw) begin
        t_pw_rise = $realtime;
        if (pa_r === 1'b1) breach(19, "PA_EN was already high when the supplies came up");
    end
    always @(posedge pa_r) if (pw && $realtime - t_pw_rise < TD_NS - EPS)
        breach(19, "PA_EN rose less than 1 us after the supplies came up");
    always @(negedge pw) if ($realtime > 0.0 && (pa_r === 1'b1 || $realtime - t_pa_fall < TD_NS - EPS))
        breach(19, "the supplies went down with PA_EN high or less than 1 us after it fell");

    // V20: PA_EN rises while LOCK is low (HEAD_INTERFACE: "high only after LOCK has been high").
    always @(posedge pa_r) if (pw && !lock_in)
        breach(20, "PA_EN rose while LOCK was low or floating");

    // V21: RAMP_TRIG as the synthesizer takes it (its synchronizer: LMX2491 p.23; no set-up time is given).
    // The phase detector's clock is made of the oscillator's edges: every rising one, and with the doubler every
    // falling one too. With an R divider only some of them count; which, the controller cannot know.
    always @(posedge trig_r) if (pw && $realtime > 0.0) begin : v21
        reg [8*160:1] m;
        real ph, since, till;
        t_trig_rise = $realtime;
        if (u_pll.pll_on) begin
            ph = osc_phase($realtime);
            if (u_pll.osc2x && ph >= OSC_HIGH_NS) begin since = ph - OSC_HIGH_NS; till = CLK_PERIOD_NS - ph; end
            else if (u_pll.osc2x)                 begin since = ph;               till = OSC_HIGH_NS - ph;   end
            else                                  begin since = ph;               till = CLK_PERIOD_NS - ph; end
            if (since < TRIG_GUARD_NS - EPS) begin
                $sformat(m, "RAMP_TRIG rose %0.3f ns after an edge that clocks the synthesizer's phase detector: it may be taken a cycle late or not", since);
                breach(21, m);
            end
            else if (till < TRIG_GUARD_NS - EPS) begin
                $sformat(m, "RAMP_TRIG rose %0.3f ns before an edge that clocks the synthesizer's phase detector: it may be taken a cycle early or not", till);
                breach(21, m);
            end
        end
        if (!u_pll.waits_trig1)
            breach(21, "RAMP_TRIG rose while the synthesizer was not waiting for a trigger on TRIG1: it starts nothing");
    end
    always @(negedge trig_r) if (pw && u_pll.pll_on && u_pll.pd_period_ns > 0.0
                                 && $realtime - t_trig_rise < u_pll.pd_period_ns - EPS)
        breach(21, "RAMP_TRIG was high for less than one phase detector cycle: the synthesizer may miss it");

    // V22: PA_EN rises with a synthesizer register never written (HEAD_INTERFACE: "every register is written,
    // none trusted"; the data sheet gives two reset values for four of them).
    always @(posedge pa_r) if (pw) begin : v22
        integer k, n, first;
        reg [8*160:1] m;
        n = 0; first = -1;
        for (k = 2; k <= 141; k = k + 1)
            if ((k == 2 || (k >= 16 && k <= 39) || (k >= 58 && k <= 84) || k >= 86) && !u_pll.written[k]) begin
                if (first < 0) first = k;
                n = n + 1;
            end
        if (n != 0) begin
            $sformat(m, "PA_EN rose with %0d synthesizer register(s) never written since reset; the lowest is R%0d", n, first);
            breach(22, m);
        end
    end

    // V23: on the dummy load with less than 8 dB for more than 10 ms in all within 100 ms
    // (HEAD_INTERFACE: "less only for single sweeps"; V11 alone passes any number of sweeps one after another).
    realtime w23, r23;
    real     on23;
    reg      f23;
    initial begin w23 = -1.0e15; r23 = 0.0; on23 = 0.0; f23 = 1'b0; end
    always @(c11) if (c11 === 1'b1) begin
        if ($realtime - w23 >= V23_WINDOW_NS) begin w23 = $realtime; on23 = 0.0; f23 = 1'b0; end
        r23 = $realtime;
    end
    else if ($realtime > 0.0 && c11 === 1'b0) begin
        on23 = on23 + ($realtime - r23);
        if (on23 > V23_ON_NS && !f23) begin
            f23 = 1'b1;
            breach(23, "on the dummy load with less than 8 dB for more in all than the time allowed within the window");
        end
    end

    // V26: PA_EN high with the transmit switch on its spare throw. That throw's 49.9 ohm is one 0402, a sixteenth of a watt,
    // and the amplifier puts a ninth of a watt into it at 8 dB (HEAD_INTERFACE; found by the walk of every path, 2026-12-24).
    wire c26 = pa_on && (txsel_r === 2'b11);
    always @(posedge c26)
        breach(26, "PA_EN high with the transmit switch on its spare throw: its resistor is a sixteenth of a watt");

    // V24: a control input is X while the head has power: the controller drives it and has not said what.
    wire [8:0] x24 = {tx_sel[1] === 1'bx, tx_sel[0] === 1'bx, cal_chop === 1'bx, pa_en === 1'bx, ramp_trig === 1'bx,
                      att_le === 1'bx, pll_le === 1'bx, mosi === 1'bx, sck === 1'bx};
    reg  [8:0] x24_q;
    initial x24_q = 9'd0;
    always @(x24 or pw) begin : v24
        integer k;
        reg [8*160:1] m;
        if (pw)
            for (k = 0; k < 9; k = k + 1)
                if (x24[k] && !x24_q[k]) begin
                    $sformat(m, "%0s is X", name13(k));
                    breach(24, m);
                end
        x24_q = pw ? x24 : 9'd0;
    end

    // V25: while the ramp runs, the commanded frequency moves faster than the 30 us retrace allows, or jumps
    // (HEAD_INTERFACE: "the way back is a ramp of 30 us or more, never a jump").
    // The limit is a rate, V25_SPAN_HZ in V25_MIN_NS; a jump is a step larger than that rate allows in one cycle.
    always @(u_pll.ev_seg) if (pw && u_pll.pll_on) begin : v25
        reg [8*160:1] m;
        real lim;
        lim = V25_SPAN_HZ / V25_MIN_NS;                  // Hz per ns
        if (u_pll.seg_slew_hz_ns > lim) begin
            $sformat(m, "ramp segment %0d moves the frequency %0.2f MHz per us; the way back may take no more than %0.2f",
                     u_pll.seg, u_pll.seg_slew_hz_ns / 1.0e3, lim / 1.0e3);
            breach(25, m);
        end
        if (u_pll.seg_jump_hz > lim * u_pll.pd_period_ns) begin
            $sformat(m, "ramp segment %0d began by clearing the accumulator: a jump of %0.3f MHz", u_pll.seg, u_pll.seg_jump_hz / 1.0e6);
            breach(25, m);
        end
    end
    always @(u_pll.ev_jump) if (pw && u_pll.pll_on && u_pll.jump_hz > (V25_SPAN_HZ / V25_MIN_NS) * u_pll.pd_period_ns) begin : v25j
        reg [8*160:1] m;
        $sformat(m, "a register write moved the frequency %0.3f MHz at once while the ramp was running", u_pll.jump_hz / 1.0e6);
        breach(25, m);
    end

endmodule
