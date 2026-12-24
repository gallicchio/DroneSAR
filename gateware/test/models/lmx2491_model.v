// lmx2491_model.v: the TI LMX2491 synthesizer as a controller sees it through its pins.
//
// Behavioural, Verilog-2005, for Icarus. Written from the data sheet alone
// (datasheets/lmx2491.pdf, SNAS711A, January 2017); "p.N" below is that PDF's page.
// It is NOT a model of the loop: freq_hz is the frequency the registers command at
// this instant, as if the loop followed without error.
//
// Where the data sheet says nothing, or says two things, a parameter selects the
// reading; each is listed in MODELS.md, "What the data sheets do not say".
//
// MIT licence (see LICENSE at the top of the repository).

`timescale 1ns/1ps

module lmx2491_model #(
    parameter real    FOSC_HZ           = 50.0e6, // the reference on OSCin; used for freq_hz only (ticks come from OSCin's edges)

    // ---- readings of what the data sheet leaves open (MODELS.md has the reasons) ----
    parameter integer POR_SET           = 0,   // 0: reset values of the register map, Table 9 (p.14-17)
                                               // 1: those of the field tables (p.19, 21, 25) where the two differ
    parameter integer CLK_WHILE_LE_HIGH = 1,   // 1: a clock shifts whatever LE is (p.6 text); 0: ignored while LE is high (Figure 1 as drawn)
    parameter integer COMMIT_LAST_ON_LE = 1,   // 1: the last byte of a word acts at LE rising (p.6); 0: every byte acts at its 8th clock
    parameter integer RB_EDGE           = 0,   // read-back data changes on: 0 CLK falling, first at the 16th (Figure 13 as drawn)
                                               //                            1 CLK rising, first at the 17th (p.13 text)
    parameter real    RB_DELAY_NS       = 5.0, // clock edge to read-back data; the data sheet gives no figure
    parameter integer RB_MSB_FIRST      = 1,   // read-back bit order; the data sheet does not say
    parameter integer TRIG_SYNC_TICKS   = 2,   // a pin's edge acts at this many phase detector edges after it (1..15); not given
    parameter integer TRIG_LATCHED      = 0,   // 1: a trigger that came while no segment waited for it is remembered
    parameter integer TRIG_CUTS_LEN     = 1,   // 1: a trigger ends a waiting segment at once; 0: only after its length has run
    parameter integer INC_PAST_LEN      = 0,   // 1: a waiting segment goes on stepping after its length has run
    parameter integer LIMIT_REF         = 0,   // ramp limits count from: 0 N*fPD, the numerator included (Equation 1, p.12); 1 the start frequency
    parameter integer LEN0_IS_65536     = 1,   // RAMPx_LEN = 0 means 65536 steps (p.26 gives 65536 as the most; 16 bits hold 65535)
    parameter integer DEN0_IS_2P24      = 1,   // FRAC_DEN = 0 means 2^24 (p.10 allows 2^24; 24 bits hold 2^24 - 1)
    parameter integer N_ACTS_ON_R16     = 0,   // 1: R17 to R24 take effect only when R16 is written
    parameter integer RAMP_START_ON_EN  = 0,   // 1: setting RAMP_EN also starts the ramp; 0: only a write of R16 does (p.12, p.24)
    parameter integer IN_NEEDS_PIN7     = 1,   // 1: a pin is read only when its _PIN field is 7 (Input); 0: also when tri-stated
    parameter integer SWRST_KEEPS_PD    = 0,   // 1: POWERDOWN bits written together with SWRST survive the reset

    // ---- the lock detector: ideal, see MODELS.md ----
    parameter integer CPPOL_FOR_LOCK    = -1,  // the polarity this board's loop needs (0 or 1); -1: any polarity locks
    parameter real    LOCK_EXTRA_NS     = 0.0, // time the loop needs beyond DLD_PASS_CNT cycles; the loop's, not the data sheet's

    // ---- for a test bench ----
    parameter real    WATCH_LO_HZ       = 0.0,     // out_of_band says whether freq_hz is outside these two; ev_band when that changes
    parameter real    WATCH_HI_HZ       = 1.0e30,
    parameter integer FAST              = 1,   // 0: every phase detector cycle takes the general path. Slower, the same results
    parameter integer QUIET             = 0    // 1: do not print breaches (head_model prints them as violations)
) (
    input  wire CLK,      // pin 14
    input  wire DATA,     // pin 15
    input  wire LE,       // pin 16
    input  wire CE,       // pin 13
    inout  wire TRIG1,    // pin 20
    inout  wire TRIG2,    // pin 21
    inout  wire MOD,      // pin 12
    inout  wire MUXout,   // pin 17
    input  wire OSCin,    // pin 9
    input  wire VCC       // 1, or left open: supplied. 0: no supply
);

    // ---- Timing Requirements, p.6 (all minimum, ns) ----
    localparam real T_CE  = 10.0;   // clock (falling, Figure 1) to LE rising
    localparam real T_CS  = 4.0;    // data to clock set-up
    localparam real T_CH  = 4.0;    // data to clock hold
    localparam real T_CWH = 10.0;   // clock high
    localparam real T_CWL = 10.0;   // clock low
    localparam real T_CES = 10.0;   // LE falling to clock rising
    localparam real T_EWH = 10.0;   // LE high
    localparam real EPS   = 0.0005;

    localparam integer K = (TRIG_SYNC_TICKS < 1) ? 1 : (TRIG_SYNC_TICKS > 15) ? 15 : TRIG_SYNC_TICKS;

    // ------------------------------------------------------------------ what a test bench may look at
    reg  [7:0] r [0:141];            // the registers, as written or at reset
    reg        written [0:141];      // 1: written since the last reset
    real       freq_hz;              // the frequency the registers command now
    real       freq_prev_hz;         // its value before the last change
    integer    ramps_started;        // ramp segments begun, any segment, since power-up or reset
    integer    seg_started [0:7];    // the same, by segment
    integer    sweeps_triggered;     // segments left because a trigger A, B or C came
    integer    pd_count;             // phase detector cycles the model has run since power-up (it sleeps through
                                     // those in which nothing can happen: locked, and no ramp segment stepping)
    reg        pll_on;               // 1: not in power-down (POWERDOWN, and CE when POWERDOWN = 2)
    reg        ramp_run;             // 1: the ramp engine runs
    reg  [2:0] seg;                  // the segment it is in
    reg signed [63:0] acc;           // the ramp accumulator, in 2^-24 of fPD
    reg        dld;                  // digital lock detect
    reg        flag0, flag1;         // the segment's flags
    reg        fastlock;             // fast-lock timer running, or a segment with RAMPx_FL
    reg  [4:0] cpg_now;              // the charge pump gain in force
    reg        limit_exc;            // a ramp limit holds the accumulator
    reg        cnt_done;             // RAMP_COUNT reached
    reg        waits_trig1;          // 1: the segment in force leaves on a trigger made from the TRIG1 pin
    integer    n_timing;             // breaches of the timing table, p.6
    integer    n_misuse;             // words or settings the data sheet does not define or forbids
    integer    n_changes;            // register bytes whose value changed, ever
    integer    n_frames;             // words closed by LE
    reg [8*160:1] last_timing;       // text of the last breach of the timing table
    reg [8*160:1] last_misuse;       // text of the last word or setting counted in n_misuse
    event      ev_freq;              // freq_hz changed
    event      ev_seg;               // a ramp segment began: seg, seg_slew_hz_ns and seg_jump_hz describe it
    event      ev_jump;              // a register write moved the frequency while the ramp ran: jump_hz
    real       seg_slew_hz_ns;       // how fast the segment moves the frequency, Hz per ns, without sign
    real       seg_jump_hz;          // what clearing the accumulator at its start took away, Hz, without sign
    real       jump_hz;
    reg        out_of_band;          // freq_hz is below WATCH_LO_HZ or above WATCH_HI_HZ
    event      ev_band;              // out_of_band changed
    real       pd_period_ns;         // the phase detector's period as the registers set it

    // the word being clocked, and the last one closed by LE (head_model's rule V7 reads these)
    integer    bitcnt;               // clocks taken since LE last rose
    reg        frame_rw;             // its first bit: 1 read, 0 write
    reg [14:0] frame_addr;           // its address
    integer    frame_changes;        // register bytes it has changed
    integer    last_bits;
    reg        last_rw;
    reg [14:0] last_addr;
    integer    last_changes;

    // ------------------------------------------------------------------ inside
    wire       pwr = (VCC !== 1'b0);

    reg  [7:0] sh;                   // data byte being shifted in
    reg        pend;                 // a whole byte waits for LE or for the next clock
    reg [14:0] pend_addr;
    reg  [7:0] pend_data;
    reg        rb_bit;               // read-back data, on a pin whose multiplexer selects 7

    reg [17:0] n_sh;                 // shadows, used when N_ACTS_ON_R16 = 1
    reg [23:0] num_sh, den_sh;
    reg  [2:0] ord_sh;

    integer    len_left;
    reg        dly_ph;
    integer    cnt;                  // ramp counter
    reg  [2:0] lat_abc;              // triggers remembered
    reg  [2:0] trig_abc;             // triggers A, B, C at the last cycle they were worked out
    integer    fl_cnt;               // fast-lock timer, in phase detector cycles
    integer    rdiv;                 // R divider's count
    integer    good_cnt;             // lock detector's count of good cycles
    reg        dropped;
    realtime   drop_until;
    realtime   t_relock;
    reg [15:0] s1, s2, s3;           // synchronizers of TRIG1, TRIG2, MOD as inputs
    reg        sync_busy;
    reg        dld_q, flag0_q, cpgr_q;
    reg        cpg_ramp;
    reg        cmp0, cmp1;
    reg  [7:0] r35, r36, r37, r38, r39;   // copies, for the pin drivers

    // Worked out from the registers by refresh, so that a phase detector cycle costs little.
    // Every write of a register and every change of segment ends in refresh.
    reg        pd_run;               // the phase detector's clock runs
    reg        osc2x;
    integer    rdiv_top;
    reg        lock_ok;              // nothing in the registers stops lock
    real       f_base, f_step;       // freq_hz = f_base + f_step * (acc + deviation)
    reg signed [63:0] c_inc, c_off, c_hi, c_lo, c_fsk;
    reg        c_dly, c_cmp_en, c_need_abc, c_fsk_live, c_mod_clk;
    reg  [1:0] c_nt, c_tinc;
    reg  [3:0] c_src;
    integer    c_climit;
    reg        c_slow;               // the registers ask for something the short path below does not do
    reg        c_on_len, c_tr_always;
    reg        c_awake;              // never sleep: an R divider keeps its count, or FAST = 0
    reg        seg_live;             // the segment in force still steps, or ends by itself
    reg        q_stale;              // refresh ran: the next cycle takes the general path, which keeps dld_q, flag0_q, cpgr_q
    reg        dirty, acc_moved, seg_new;
    reg signed [63:0] seg_cleared;

    realtime   t_clk_r, t_clk_f, t_data, t_le_r, t_le_f;
    integer    i;

    wire in1 = (TRIG1 === 1'b1) && (r36[2:0] == 3'd7 || IN_NEEDS_PIN7 == 0);
    wire in2 = (TRIG2 === 1'b1) && (r37[2:0] == 3'd7 || IN_NEEDS_PIN7 == 0);
    wire in3 = (MOD   === 1'b1) && (r38[2:0] == 3'd7 || IN_NEEDS_PIN7 == 0);
    always @(in1 or in2 or in3) sync_busy = 1'b1;

    // ------------------------------------------------------------------ messages
    // Every task that takes an argument is "automatic". Icarus runs a task's body after the caller has copied the
    // arguments in, and lets other processes woken by the same event run in between: with a static task, two
    // callers at one instant both run with the second one's arguments. (Tried: three always blocks on one edge
    // calling one static task counted 3, 0, 0 instead of 1, 1, 1. Functions are not affected.)
    task automatic timing;
        input [8*160:1] what;
        begin
            n_timing = n_timing + 1;
            last_timing = what;
            if (QUIET == 0) $display("LMX2491 TIMING at %0.3f ns: %0s", $realtime, what);
        end
    endtask

    task automatic misuse;
        input [8*160:1] what;
        begin
            n_misuse = n_misuse + 1;
            last_misuse = what;
            if (QUIET == 0) $display("LMX2491 MISUSE at %0.3f ns: %0s", $realtime, what);
        end
    endtask

    // ------------------------------------------------------------------ reset (p.13, 7.3.12; values: Table 9, p.14-17)
    task por_regs;
        begin
            for (i = 0; i <= 141; i = i + 1) begin r[i] = 8'h00; written[i] = 1'b0; end
            r[0]  = 8'h18;
            r[16] = 8'h64;                       // PLL_N = 100
            r[25] = 8'h04;                       // PLL_R = 4
            r[27] = 8'h08;                       // PFD_DLY = 1
            r[30] = 8'h0A;
            r[31] = 8'h32;
            r[33] = 8'h0F;                       // DLD_PASS_CNT = 15
            r[35] = 8'h41;
            r[36] = 8'h08;                       // TRIG1: multiplexer 1, tri-state
            r[37] = 8'h10;                       // TRIG2: multiplexer 2, tri-state
            r[38] = 8'h18;                       // MOD: multiplexer 3, tri-state
            r[39] = 8'h38;                       // MUXout: multiplexer 7, tri-state
            r[70] = 8'h08;                       // RAMP_LIMIT_LOW[32] = 1: -2^32
            r[79] = 8'hFF; r[80] = 8'hFF; r[81] = 8'hFF; r[82] = 8'hFF;   // RAMP_LIMIT_HIGH = 2^32 - 1
            if (POR_SET == 1) begin              // the field tables' values where they differ
                r[16] = 8'd16;                   // PLL_N = 16 (Table 11, p.19)
                r[25] = 8'd1;                    // PLL_R = 1 (Table 11, p.19)
                r[33] = 8'hFF;                   // DLD_PASS_CNT = 0xFF (Table 13, p.21)
                r[70] = 8'h10;                   // RAMP_LIMIT_HIGH = 0x1FFFFFFFF, RAMP_LIMIT_LOW = 0 (Table 16, p.25)
            end
            n_sh = {r[18][1:0], r[17], r[16]}; num_sh = 24'd0; den_sh = 24'd0; ord_sh = 3'd0;
            ramp_run = 1'b0; seg = 3'd0; acc = 64'sd0; len_left = 0; dly_ph = 1'b0;
            cnt = 0; cnt_done = 1'b0; lat_abc = 3'b000; trig_abc = 3'b000; fl_cnt = 0;
            limit_exc = 1'b0; cmp0 = 1'b0; cmp1 = 1'b0;
            good_cnt = 0; dld = 1'b0; dld_q = 1'b0; flag0_q = 1'b0; cpgr_q = 1'b0;
            ramps_started = 0; sweeps_triggered = 0; seg_new = 1'b0; seg_live = 1'b0;
            for (i = 0; i <= 7; i = i + 1) seg_started[i] = 0;
        end
    endtask

    task por_all;
        begin
            por_regs;
            bitcnt = 0; frame_rw = 1'b0; frame_addr = 15'd0; frame_changes = 0; pend = 1'b0; sh = 8'h00;
            last_bits = 0; last_rw = 1'b0; last_addr = 15'd0; last_changes = 0;
            rb_bit = 1'b0; rdiv = 0; pd_count = 0; dropped = 1'b0;
            s1 = 16'd0; s2 = 16'd0; s3 = 16'd0; sync_busy = 1'b1;
            t_relock = $realtime;
            refresh;
        end
    endtask

    initial begin
        n_timing = 0; n_misuse = 0; n_changes = 0; n_frames = 0; last_timing = 0; last_misuse = 0;
        freq_hz = 0.0; freq_prev_hz = 0.0; pd_period_ns = 0.0; out_of_band = 1'b0; q_stale = 1'b1;
        seg_slew_hz_ns = 0.0; seg_jump_hz = 0.0; jump_hz = 0.0;
        t_clk_r = -1.0e9; t_clk_f = -1.0e9; t_data = -1.0e9; t_le_r = -1.0e9; t_le_f = -1.0e9;
        drop_until = 0.0; pll_on = 1'b0; fastlock = 1'b0; cpg_now = 5'd0; flag0 = 1'b0; flag1 = 1'b0; cpg_ramp = 1'b0;
        dirty = 1'b0; acc_moved = 1'b0; seg_new = 1'b0; seg_cleared = 64'sd0; waits_trig1 = 1'b0;
        por_all;
    end

    always @(pwr) begin
        if (pwr) por_all;                        // 7.3.12: all registers to their default state at power-up
        else begin
            por_regs;                            // nothing is kept without a supply
            bitcnt = 0; pend = 1'b0; rb_bit = 1'b0;
            refresh;
        end
    end

    // ------------------------------------------------------------------ fields
    function signed [63:0] sext30;
        input [29:0] v;
        begin sext30 = {{34{v[29]}}, v}; end
    endfunction

    function signed [63:0] sext33;
        input [32:0] v;
        begin sext33 = {{31{v[32]}}, v}; end
    endfunction

    function [7:0] read_reg;                     // what a read of address a returns
        input [14:0] a;
        begin
            if (a > 15'd141)      read_reg = 8'h00;
            else if (a == 15'd30) read_reg = {r[30][7], dld, r[30][5:0]};    // CPM_FLAGL, read only (p.21): 1 is above the low threshold
            else if (a == 15'd31) read_reg = {r[31][7], 1'b0, r[31][5:0]};   // CPM_FLAGH, read only: 0 is below the high threshold
            else                  read_reg = r[a];
        end
    endfunction

    function n_valid;                            // Table 1, p.9, and PLL_N's range, Table 11, p.19
        input dummy;
        reg [17:0] n; reg [2:0] o; integer nmin;
        begin
            n = (N_ACTS_ON_R16 != 0) ? n_sh : {r[18][1:0], r[17], r[16]};
            o = (N_ACTS_ON_R16 != 0) ? ord_sh : r[18][6:4];
            case (o)
                3'd0, 3'd1: nmin = 16;
                3'd2:       nmin = 17;
                3'd3:       nmin = 19;
                3'd4:       nmin = 25;
                default:    nmin = 262144;       // reserved orders: never valid
            endcase
            n_valid = (n >= nmin) && (n <= 262132) && ({r[26], r[25]} != 16'd0);
        end
    endfunction

    function fsk_on;                             // is the deviation applied? FSK_TRIG, R70[6:5] (map, p.15)
        input dummy;
        reg [3:0] src;
        begin
            case (r[70][6:5])
                2'd0: src = 4'd8;                // FSK_TRIG = 0: always on (Table 16, p.24)
                2'd1: src = r[58][7:4];
                2'd2: src = r[59][3:0];
                2'd3: src = r[59][7:4];
            endcase
            case (src)                           // a level for the pin sources and "always"; others: not applied
                4'd1:  fsk_on = s1[K-1];
                4'd2:  fsk_on = s2[K-1];
                4'd3:  fsk_on = s3[K-1];
                4'd8:  fsk_on = 1'b1;
                4'd9:  fsk_on = ~s1[K-1];
                4'd10: fsk_on = ~s2[K-1];
                4'd11: fsk_on = ~s3[K-1];
                default: fsk_on = 1'b0;
            endcase
        end
    endfunction

    // ------------------------------------------------------------------ the frequency the registers command
    task freq_now;                               // from what refresh worked out, and the accumulator
        real f, ra;
        reg signed [63:0] a;
        begin
            a = acc;
            if (c_fsk_live && fsk_on(1'b0)) a = a + c_fsk;
            ra = a;
            f  = f_base + f_step * ra;
            if (f != freq_hz) begin
                freq_prev_hz = freq_hz;
                freq_hz = f;
                if ((f < WATCH_LO_HZ || f > WATCH_HI_HZ) != out_of_band) begin out_of_band = ~out_of_band; -> ev_band; end
                -> ev_freq;
            end
        end
    endtask

    // ------------------------------------------------------------------ everything that follows from the registers
    function mux_abc;                            // does this pin put out trigger A, B or C (states 32 to 34)?
        input       top;
        input [7:0] v;
        begin mux_abc = top && (v[7:3] == 5'd0 || v[7:3] == 5'd1 || v[7:3] == 5'd2); end
    endfunction

    task refresh;
        integer b, rr;
        reg [17:0] n; reg [23:0] num, den; reg [2:0] ord;
        real fpd, rnum, rden, frac;
        begin
            dirty = 1'b0;
            q_stale = 1'b1;
            case (r[2][1:0])                     // Table 10, p.18
                2'd0:    pll_on = 1'b0;          // power down, CE ignored
                2'd1:    pll_on = 1'b1;          // power up, CE ignored
                2'd2:    pll_on = (CE === 1'b1); // CE decides
                default: pll_on = 1'b0;          // reserved
            endcase
            if (!pwr) pll_on = 1'b0;
            pd_run = pwr && pll_on;

            // the segment in force (Table 17, p.26)
            b = 86 + 7 * seg;
            c_inc    = sext30({r[b+3][5:0], r[b+2], r[b+1], r[b]});      // RAMPx_INC: 30 bits, signed
            c_dly    = r[b+3][7];                                        // RAMPx_DLY: a step every second cycle
            c_nt     = r[b+6][4:3];                                      // RAMPx_NEXT_TRIG
            case (c_nt)
                2'd1:    c_src = r[58][7:4];     // trigger A
                2'd2:    c_src = r[59][3:0];     // trigger B
                2'd3:    c_src = r[59][7:4];     // trigger C
                default: c_src = 4'd0;
            endcase
            if (!ramp_run) seg_live = 1'b0;
            flag0    = ramp_run && r[b+6][0];    // Figure 32, p.39: a level for the length of the segment
            flag1    = ramp_run && r[b+6][1];
            cpg_ramp = ramp_run && r[b+3][6];    // RAMPx_FL
            fastlock = (fl_cnt > 0) || cpg_ramp; // Table 12, p.20
            cpg_now  = fastlock ? r[29][4:0] : r[28][4:0];
            waits_trig1 = ramp_run && pll_on && (c_src == 4'd1 || c_src == 4'd9);
            r35 = r[35]; r36 = r[36]; r37 = r[37]; r38 = r[38]; r39 = r[39];

            // limits and comparators (7.3.11.2, p.12; Table 16, p.24-25): two's complement, 33 bits, top bits in R70
            c_off    = (LIMIT_REF == 0) ? $signed({40'd0, r[21], r[20], r[19]}) : 64'sd0;
            c_hi     = sext33({r[70][4], r[82], r[81], r[80], r[79]});
            c_lo     = sext33({r[70][3], r[78], r[77], r[76], r[75]});
            c_cmp_en = (r[64] != 8'h00) || (r[69] != 8'h00);
            c_fsk    = sext33({r[70][2], r[74], r[73], r[72], r[71]});   // FSK_DEV
            c_fsk_live = r[58][0] && !r[58][2] && (c_fsk != 64'sd0);
            c_mod_clk  = r[58][1];                                       // RAMP_CLK: 1, the MOD pin clocks the ramp
            c_climit   = {r[84][4:0], r[83]};                            // RAMP_COUNT; 0: not used
            c_tinc     = r[84][7:6];                                     // RAMP_TRIG_INC
            c_need_abc = (TRIG_LATCHED != 0) || (c_tinc != 2'd0) || c_mod_clk
                         || mux_abc(r[35][3], r[36]) || mux_abc(r[35][4], r[37])
                         || mux_abc(r[35][7], r[38]) || mux_abc(r[35][5], r[39]);
            // The short path steps the ramp and ends a segment on its length or on "always". A pin's edge, the
            // lock detector, the fast-lock timer and a limit make the cycle take the general path by themselves
            // (slow_any); what else needs it is collected here.
            c_on_len    = (c_nt == 2'd0);
            c_tr_always = (c_nt != 2'd0) && (c_src == 4'd8);
            c_slow      = (FAST == 0) || c_need_abc || c_cmp_en || c_fsk_live || (INC_PAST_LEN != 0)
                          || (c_nt != 2'd0 && (c_src == 4'd4 || c_src == 4'd5 || c_src == 4'd6 || c_src == 4'd7 || c_src >= 4'd12));

            // the phase detector's clock: 7.3.2 (the doubler uses both edges), 7.3.3 (R), 7.3.6: fPD = fOSCin x OSC_2X / R
            // Table 12, p.20: cycle slip reduction multiplies R (and N) by 2 or 4 while fast-lock is on
            osc2x = r[27][0];
            rr = {r[26], r[25]};
            fpd = (rr == 0) ? 0.0 : FOSC_HZ * (osc2x ? 2.0 : 1.0) / rr;
            if (rr == 0) rr = 1;
            if (fastlock && r[27][6:5] == 2'd1) rr = rr * 2;
            if (fastlock && r[27][6:5] == 2'd2) rr = rr * 4;
            rdiv_top = rr;
            c_awake  = (rr != 1) || (FAST == 0);
            pd_period_ns = 1.0e9 * rr / (FOSC_HZ * (osc2x ? 2.0 : 1.0));

            // lock: ideal (MODELS.md)
            lock_ok = pwr && pll_on && n_valid(1'b0) && (cpg_now != 5'd0)
                      && (CPPOL_FOR_LOCK < 0 || r[28][5] == (CPPOL_FOR_LOCK != 0));
            if (!lock_ok) begin good_cnt = 0; dld = 1'b0; end

            // the frequency
            if (N_ACTS_ON_R16 != 0) begin n = n_sh; num = num_sh; den = den_sh; ord = ord_sh; end
            else begin
                n   = {r[18][1:0], r[17], r[16]};
                num = {r[21], r[20], r[19]};
                den = {r[24], r[23], r[22]};
                ord = r[18][6:4];
            end
            rnum = num;
            if (ord == 3'd0) begin frac = 0.0; f_step = 0.0; end            // integer mode, 7.4.1.1, p.13: the modulator is off
            else if (r[58][0]) begin                                        // ramping: the denominator is 2^24 (7.3.11, p.12)
                frac = rnum / 16777216.0;
                f_step = fpd / 16777216.0;
            end
            else begin
                rden = (den == 24'd0) ? ((DEN0_IS_2P24 != 0) ? 16777216.0 : 0.0) : den;
                frac = (rden == 0.0) ? 0.0 : rnum / rden;
                f_step = 0.0;
            end
            f_base = fpd * (n + frac);
            freq_now;

            if (seg_new) begin                   // tell a monitor how this segment moves the frequency
                seg_new = 1'b0;
                rnum = (c_inc < 0) ? -c_inc : c_inc;
                seg_slew_hz_ns = (pd_period_ns > 0.0) ? rnum * f_step / (pd_period_ns * (c_dly ? 2.0 : 1.0)) : 0.0;
                rnum = (seg_cleared < 0) ? -seg_cleared : seg_cleared;
                seg_jump_hz = rnum * f_step;
                -> ev_seg;
            end
        end
    endtask

    // A test makes the lock detector fall for a time. It rises again DLD_PASS_CNT cycles after that.
    task automatic drop_lock;
        input real seconds;
        begin
            dropped = 1'b1;
            drop_until = $realtime + seconds * 1.0e9;
            good_cnt = 0; dld = 1'b0; q_stale = 1'b1;
        end
    endtask

    task relock;                                 // the loop has to settle again
        begin good_cnt = 0; dld = 1'b0; t_relock = $realtime; q_stale = 1'b1; end
    endtask

    // ------------------------------------------------------------------ a byte reaches a register
    task automatic write_reg;
        input [14:0] a;
        input  [7:0] d;
        reg    [7:0] old;
        reg          was_en, was_run;
        real         f_before;
        begin
            if (a > 15'd141) begin
                if (d != 8'h00) misuse("a value other than 0 written to a register above 141 (reserved, p.17)");
            end
            else if (a == 15'd0) begin
                misuse("register 0 written: the map (p.14) gives it fixed bits, 0x18; the model ignores the write");
            end
            else begin
                // registers and bits the map (Table 9, p.14-17) reserves or fixes
                if ((a == 1 || (a >= 3 && a <= 15) || (a >= 40 && a <= 57) || a == 85) && d != 8'h00)
                    misuse("a value other than 0 written to a reserved register (p.14)");
                if (a == 2  && d[7:3] != 5'd0)   misuse("R2: bits 7 to 3 must be 0 (p.14)");
                if (a == 2  && d[1:0] == 2'd3)   misuse("R2: POWERDOWN = 3 is reserved (p.18)");
                if (a == 18 && d[7])             misuse("R18: bit 7 must be 0 (p.15)");
                if (a == 18 && d[6:4] > 3'd4)    misuse("R18: FRAC_ORDER 5 to 7 are reserved (p.19)");
                if (a == 27 && (d[7] || d[1]))   misuse("R27: bits 7 and 1 must be 0 (p.15)");
                if (a == 27 && d[6:5] == 2'd3)   misuse("R27: FL_CSR = 3 is reserved (p.20)");
                if (a == 27 && d[4:3] == 2'd0)   misuse("R27: PFD_DLY = 0 is reserved (p.19)");
                if (a == 28 && d[7:6] != 2'd0)   misuse("R28: bits 7 and 6 must be 0 (p.15)");
                if ((a == 30 || a == 31) && d[7]) misuse("R30, R31: bit 7 must be 0 (p.15)");
                if (a == 34 && d[7:5] > 3'd5)    misuse("R34: DLD_TOL 6 and 7 are reserved (p.21)");
                if (a == 35 && (d[6] != 1'b1 || d[2:0] != 3'b001))
                                                 misuse("R35: bit 6 must be 1 and bits 2 to 0 must be 001 (p.15)");
                if (a >= 36 && a <= 39 && d[2:0] == 3'd3)
                                                 misuse("R36 to R39: pin state 3 is reserved (p.22)");
                if (a == 58 && d[3])             misuse("R58: bit 3 must be 0 (p.15)");
                if (a == 70 && d[7])             misuse("R70: bit 7 must be 0 (p.15)");

                old      = r[a];
                was_en   = r[58][0];
                was_run  = ramp_run;
                f_before = freq_hz;
                r[a]     = d;
                written[a] = 1'b1;
                if (old !== d) begin frame_changes = frame_changes + 1; n_changes = n_changes + 1; end

                if (a == 2 && d[2]) begin                        // SWRST: all registers to their reset values (p.18)
                    por_regs;
                    if (SWRST_KEEPS_PD != 0) r[2] = {6'd0, d[1:0]};
                    frame_changes = frame_changes + 1; n_changes = n_changes + 1;
                end
                if (a >= 17 && a <= 28 && old !== d) relock;
                if (a == 16) begin
                    // p.10: every write of PLL_N starts the fast-lock timer; p.12 and p.19: it starts the ramp at RAMP0
                    n_sh = {r[18][1:0], r[17], r[16]}; num_sh = {r[21], r[20], r[19]};
                    den_sh = {r[24], r[23], r[22]};    ord_sh = r[18][6:4];
                    if ({r[29][7:5], r[32]} != 11'd0) fl_cnt = {r[29][7:5], r[32]} * 32;   // Table 12, p.20
                    relock;
                    if (r[58][0]) begin
                        refresh;
                        if (!pll_on) misuse("R16 written with RAMP_EN = 1 in power-down: whether the ramp is armed is not said");
                        ramp_start;
                    end
                end
                if (a == 58) begin
                    if (!was_en && d[0]) begin                   // Table 16, p.25: the ramp counter is reset when RAMP_EN goes 0 to 1
                        cnt = 0; cnt_done = 1'b0;
                        if (RAMP_START_ON_EN != 0) ramp_start;
                    end
                    if (was_en && !d[0]) begin                   // 7.3.11.1, p.12: the ramp runs until RAMP_EN is set to zero
                        ramp_run = 1'b0; acc = 64'sd0; limit_exc = 1'b0;
                    end
                end
                refresh;
                if (was_run && freq_hz != f_before) begin        // the frequency moved under a running ramp
                    jump_hz = (freq_hz > f_before) ? freq_hz - f_before : f_before - freq_hz;
                    -> ev_jump;
                end
            end
        end
    endtask

    // ------------------------------------------------------------------ the serial port (p.6, Figure 1; p.14, 7.5.1)
    // A word: R/W (1 read), 15 bits of address, 8 bits of data, highest bit first. More clocks
    // before LE: each further 8 bits go to the next lower register.
    always @(posedge CLK) if (pwr) begin : clk_rise
        integer c, k, j;
        reg [14:0] a;
        reg  [7:0] v;
        if ($realtime - t_data < T_CS - EPS)                      timing("tCS: DATA changed less than 4 ns before CLK rose (p.6)");
        if ($realtime - t_clk_f < T_CWL - EPS)                    timing("tCWL: CLK low for less than 10 ns (p.6)");
        if (LE !== 1'b1 && $realtime - t_le_f < T_CES - EPS)      timing("tCES: CLK rose less than 10 ns after LE fell (p.6)");
        t_clk_r = $realtime;

        if (LE === 1'b1) misuse("CLK rose while LE was high: the data sheet does not say what that does (p.6)");
        if (LE !== 1'b1 || CLK_WHILE_LE_HIGH != 0) begin
            c = bitcnt + 1;
            if (c == 1) begin
                frame_rw = DATA; frame_addr = 15'd0; frame_changes = 0; pend = 1'b0;
            end
            else if (c <= 16) frame_addr = {frame_addr[13:0], DATA};
            else begin
                k = (c - 17) / 8;                 // which byte after the address
                j = (c - 17) % 8;                 // which bit of it, 0 first
                a = frame_addr - k;               // further bytes go to the registers below, one down each (p.6, p.14)
                if (j == 0 && pend) begin         // more clocks came: the byte before is not the last one
                    if (!frame_rw) write_reg(pend_addr, pend_data);
                    pend = 1'b0;
                end
                if (j == 0 && k > 0 && frame_addr < k)
                    misuse("a long word ran below register 0");
                sh = {sh[6:0], DATA};
                if (j == 7) begin
                    if (COMMIT_LAST_ON_LE != 0) begin pend = 1'b1; pend_addr = a; pend_data = sh; end
                    else if (!frame_rw) write_reg(a, sh);
                end
                if (RB_EDGE != 0 && frame_rw) begin               // read-back from the 17th clock (7.3.13, p.13)
                    v = read_reg(a);
                    rb_bit <= #(RB_DELAY_NS) (RB_MSB_FIRST != 0) ? v[7-j] : v[j];
                end
            end
            bitcnt = c;
        end
    end

    always @(negedge CLK) if (pwr) begin : clk_fall
        integer c, k, j;
        reg [14:0] a;
        reg  [7:0] v;
        if ($realtime - t_clk_r < T_CWH - EPS) timing("tCWH: CLK high for less than 10 ns (p.6)");
        t_clk_f = $realtime;
        if (RB_EDGE == 0 && frame_rw && bitcnt >= 16) begin       // Figure 13, p.13: the data moves where CLK falls
            c = bitcnt + 1;                                       // the clock that will sample it
            k = (c - 17) / 8;
            j = (c - 17) % 8;
            a = frame_addr - k;
            v = read_reg(a);
            rb_bit <= #(RB_DELAY_NS) (RB_MSB_FIRST != 0) ? v[7-j] : v[j];
        end
    end

    always @(DATA) if (pwr) begin
        if ($realtime - t_clk_r < T_CH - EPS) timing("tCH: DATA changed less than 4 ns after CLK rose (p.6)");
        t_data = $realtime;
    end

    always @(posedge LE) if (pwr) begin
        if (bitcnt != 0) begin
            if (CLK === 1'b1 || $realtime - t_clk_f < T_CE - EPS)
                timing("tCE: LE rose less than 10 ns after the last clock fell (p.6)");
            if (bitcnt < 24 || ((bitcnt - 24) % 8) != 0)
                misuse("LE rose on a word that is not 24 bits plus whole bytes: the bits left over are dropped");
            if (pend) begin                       // p.6: at LE rising the data goes from the shift register to its register
                if (!frame_rw) write_reg(pend_addr, pend_data);
                pend = 1'b0;
            end
            last_bits = bitcnt; last_rw = frame_rw; last_addr = frame_addr; last_changes = frame_changes;
            n_frames = n_frames + 1;
            bitcnt = 0;
            frame_changes = 0;
        end
        rb_bit <= #(RB_DELAY_NS) 1'b0;            // Figure 13: low outside the eight bits
        t_le_r = $realtime;
    end

    always @(negedge LE) if (pwr) begin
        if ($realtime - t_le_r < T_EWH - EPS) timing("tEWH: LE high for less than 10 ns (p.6)");
        t_le_f = $realtime;
    end

    // ------------------------------------------------------------------ the ramp engine (7.3.11, p.12; Tables 16 and 17, p.24-26)
    task ramp_start;                              // p.12, 7.3.11: a write of R16 starts the waveform, always at RAMP0
        begin
            ramp_run = 1'b1; acc = 64'sd0; cnt = 0; cnt_done = 1'b0; lat_abc = 3'b000; limit_exc = 1'b0;
            enter(3'd0);
        end
    endtask

    task automatic enter;
        input [2:0] s;
        integer b, l;
        begin
            b = 86 + 7 * s;
            seg = s;
            seg_cleared = 64'sd0;
            if (r[b+6][2]) begin                  // RAMPx_RST: clears the accumulator at the segment's start (p.26)
                seg_cleared = acc; acc = 64'sd0; limit_exc = 1'b0;
            end
            l = {r[b+5], r[b+4]};
            len_left = (l == 0 && LEN0_IS_65536 != 0) ? 65536 : l;
            dly_ph = 1'b0;
            lat_abc = 3'b000;
            ramps_started = ramps_started + 1;
            seg_started[s] = seg_started[s] + 1;
            seg_new = 1'b1;
            seg_live = 1'b1;
            dirty = 1'b1;
        end
    endtask

    task acc_add;                                 // one step, held by the ramp limits (7.3.11.2, p.12)
        reg signed [63:0] v;
        begin
            if (c_inc != 64'sd0) begin
                acc = acc + c_inc;
                v   = acc + c_off;
                if (v > c_hi)      begin acc = c_hi - c_off; limit_exc = 1'b1; end
                else if (v < c_lo) begin acc = c_lo - c_off; limit_exc = 1'b1; end
                else if (limit_exc) limit_exc = 1'b0;
                acc_moved = 1'b1;
            end
        end
    endtask

    function fire;                                // Table 16, p.24: trigger sources
        input [3:0] src;
        begin
            case (src)
                4'd0:  fire = 1'b0;
                4'd1:  fire =  s1[K-1] & ~s1[K];
                4'd2:  fire =  s2[K-1] & ~s2[K];
                4'd3:  fire =  s3[K-1] & ~s3[K];
                4'd4:  fire =  dld & ~dld_q;
                4'd5:  fire =  cmp0;
                4'd6:  fire =  cpg_ramp & ~cpgr_q;
                4'd7:  fire =  flag0 & ~flag0_q;
                4'd8:  fire = 1'b1;
                4'd9:  fire = ~s1[K-1] &  s1[K];
                4'd10: fire = ~s2[K-1] &  s2[K];
                4'd11: fire = ~s3[K-1] &  s3[K];
                4'd12: fire = ~dld &  dld_q;
                4'd13: fire =  cmp1;
                4'd14: fire = ~cpg_ramp &  cpgr_q;
                4'd15: fire = ~flag0 &  flag0_q;
            endcase
        end
    endfunction

    task automatic ramp_tick;                               // one cycle of the ramp's clock
        input use_lat;                            // 1: the triggers remembered since the last cycle (the MOD pin clocks the ramp)
        reg signed [63:0] c0, c1;
        reg [2:0] abc;
        reg tr;
        begin
            if (c_dly) dly_ph = ~dly_ph;
            if (!c_dly || !dly_ph) begin
                if (len_left > 0) begin acc_add; len_left = len_left - 1; end
                else if (INC_PAST_LEN != 0 && c_nt != 2'd0) acc_add;
            end
            if (c_cmp_en) begin                   // comparators (Table 7, p.13)
                c0 = sext33({r[70][0], r[63], r[62], r[61], r[60]});
                c1 = sext33({r[70][1], r[68], r[67], r[66], r[65]});
                cmp0 = r[64][seg] && ((c_inc >= 0) ? (acc + c_off > c0) : (acc + c_off < c0));
                cmp1 = r[69][seg] && ((c_inc >= 0) ? (acc + c_off > c1) : (acc + c_off < c1));
            end
            abc = (use_lat || TRIG_LATCHED != 0) ? lat_abc : trig_abc;
            // the ramp counter (Table 16, p.25)
            if (c_climit != 0 && c_tinc != 2'd0 && abc[c_tinc-1]) cnt = cnt + 1;
            // leave the segment?
            if (c_nt == 2'd0) begin
                if (len_left == 0) seg_leave(1'b0);
            end
            else begin
                tr = c_need_abc ? abc[c_nt-1] : fire(c_src);
                if (tr && (TRIG_CUTS_LEN != 0 || len_left == 0)) seg_leave(1'b1);
            end
        end
    endtask

    task automatic seg_leave;                               // the segment in force is over
        input by_trigger;
        integer b;
        begin
            if (by_trigger) sweeps_triggered = sweeps_triggered + 1;
            if (c_climit != 0 && c_tinc == 2'd0) cnt = cnt + 1;
            if (c_climit != 0 && cnt >= c_climit) begin           // RAMP_COUNT reached (Table 16, p.25)
                ramp_run = 1'b0; cnt_done = 1'b1; dirty = 1'b1;
                if (r[84][5]) begin r[58][0] = 1'b0; acc = 64'sd0; end   // RAMP_AUTO
            end
            else begin
                b = 86 + 7 * seg;
                enter(r[b+6][7:5]);               // RAMPx_NEXT
            end
        end
    endtask

    // ------------------------------------------------------------------ the phase detector's clock
    // Most cycles do one of two things: nothing, or one step of the ramp. A simulator pays for every statement
    // it runs a hundred million times a second, so:
    //   - while nothing can happen (locked or unable to lock, no pin moving, the ramp off or waiting for a pin
    //     with its steps done) the model sleeps: "awake" is low and no cycle is run;
    //   - the plain step of the ramp is written out here (the short path);
    //   - everything else goes to pd_tick, which does the same and all the rest.
    // FAST = 0 sends every cycle to pd_tick; the self-test runs its clean sequence both ways and compares.
    wire slow_any = c_slow | sync_busy | (~dld & lock_ok) | limit_exc | q_stale | (fl_cnt != 0);
    wire awake    = pd_run & (slow_any | seg_live | c_awake);

    always begin : pd_edge
        reg signed [63:0] v;
        real f, ra;
        wait (awake);
        @(OSCin);
        if (awake && pd_run && (OSCin === 1'b1 || (osc2x && OSCin === 1'b0))) begin
            rdiv = rdiv + 1;
            if (rdiv >= rdiv_top) begin
                rdiv = 0;
                pd_count = pd_count + 1;
                if (slow_any) pd_tick;
                else if (ramp_run) begin
                    if (c_dly) dly_ph = ~dly_ph;
                    if (len_left != 0 && !(c_dly && dly_ph)) begin
                        len_left = len_left - 1;
                        if (c_inc != 64'sd0) begin
                            acc = acc + c_inc;
                            v   = acc + c_off;
                            if (v > c_hi)      begin acc = c_hi - c_off; limit_exc = 1'b1; end
                            else if (v < c_lo) begin acc = c_lo - c_off; limit_exc = 1'b1; end
                            ra = acc;
                            f  = f_base + f_step * ra;
                            if (f != freq_hz) begin
                                freq_prev_hz = freq_hz;
                                freq_hz = f;
                                if ((f < WATCH_LO_HZ || f > WATCH_HI_HZ) != out_of_band) begin out_of_band = ~out_of_band; -> ev_band; end
                                -> ev_freq;
                            end
                        end
                    end
                    if (c_on_len) begin
                        if (len_left == 0) seg_leave(1'b0);
                    end
                    else if (c_tr_always) begin
                        if (TRIG_CUTS_LEN != 0 || len_left == 0) seg_leave(1'b1);
                    end
                    else if (len_left == 0) seg_live = 1'b0;      // its steps are done; only a pin can end it
                    if (dirty) begin
                        dld_q = dld; flag0_q = flag0; cpgr_q = cpg_ramp;
                        refresh;
                    end
                end
            end
        end
    end

    task pd_tick;                                 // the general path
        begin
            // the pins as inputs, through their synchronizers (Table 15, p.23, names them; their length is not given)
            if (sync_busy) begin
                s1 = {s1[14:0], in1}; s2 = {s2[14:0], in2}; s3 = {s3[14:0], in3};
                if (s1 == {16{in1}} && s2 == {16{in2}} && s3 == {16{in3}}) sync_busy = 1'b0;
                if (c_fsk_live) dirty = 1'b1;
            end
            // the lock detector, ideal: DLD_PASS_CNT good cycles in a row (Table 13, p.21)
            if (!dld) begin
                if (dropped && $realtime >= drop_until) dropped = 1'b0;
                if (lock_ok && !dropped) begin
                    if (good_cnt < 1000000) good_cnt = good_cnt + 1;
                    if (good_cnt >= r[33] && ($realtime - t_relock) >= LOCK_EXTRA_NS) dld = 1'b1;
                end
            end
            if (fl_cnt > 0) begin
                fl_cnt = fl_cnt - 1;
                if (fl_cnt == 0) dirty = 1'b1;
            end
            if (c_need_abc) begin                 // triggers A, B, C (R58[7:4], R59[3:0], R59[7:4])
                trig_abc = {fire(r[59][7:4]), fire(r[59][3:0]), fire(r[58][7:4])};
                lat_abc  = lat_abc | trig_abc;
            end
            if (ramp_run && !c_mod_clk) ramp_tick(1'b0);          // RAMP_CLK = 0: the phase detector clocks the ramp
            dld_q = dld; flag0_q = flag0; cpgr_q = cpg_ramp;
            q_stale = 1'b0;
            if (dirty) refresh;
            else if (acc_moved) freq_now;
            acc_moved = 1'b0;
        end
    endtask

    always @(posedge MOD) if (pd_run && ramp_run && c_mod_clk) begin   // RAMP_CLK = 1: the MOD pin clocks the ramp (p.24)
        ramp_tick(1'b1);
        lat_abc = 3'b000;
        refresh;
        acc_moved = 1'b0;
    end

    always @(CE) if (pwr) refresh;

    // ------------------------------------------------------------------ the four multiplexed pins (Tables 14 and 15, p.22-23)
    reg [63:0] sigv;                              // sigv[k]: what multiplexer state k puts out
    always @* begin
        sigv     = 64'd0;                         // 0: GND. States not modelled read as 0: 1 to 3 (inputs), 13, 14,
        sigv[4]  = s1[K-1];                       //    16 to 19, 22, 23, 35 to 37 (dividers, pump pulses, monitors)
        sigv[5]  = s2[K-1];
        sigv[6]  = s3[K-1];
        sigv[7]  = rb_bit;                        // read-back
        sigv[8]  = cmp0;
        sigv[9]  = cmp1;
        sigv[10] = dld;                           // LD: DLD and charge pump monitor good (the monitor is taken as good)
        sigv[11] = dld;                           // DLD
        sigv[12] = pll_on;                        // charge pump monitor good: not modelled, taken as good
        sigv[15] = limit_exc;
        sigv[28] = fastlock;
        sigv[29] = cpg_ramp;
        sigv[30] = flag0;
        sigv[31] = flag1;
        sigv[32] = trig_abc[0];
        sigv[33] = trig_abc[1];
        sigv[34] = trig_abc[2];
        sigv[38] = cnt_done;
    end

    function pin_drive;                           // Table 14, p.22
        input       on;
        input [2:0] mode;
        input       s;
        begin
            if (!on) pin_drive = 1'bz;
            else case (mode)
                3'd0: pin_drive = 1'bz;                  // tri-state, the state at reset
                3'd1: pin_drive = s ? 1'bz : 1'b0;       // open drain
                3'd2: pin_drive = s;                     // pull-up / pull-down
                3'd3: pin_drive = 1'bz;                  // reserved
                3'd4: pin_drive = 1'b0;                  // GND
                3'd5: pin_drive = s ? 1'b0 : 1'bz;       // inverted open drain (p.10: grounded in fast-lock)
                3'd6: pin_drive = ~s;                    // inverted pull-up / pull-down
                3'd7: pin_drive = 1'bz;                  // input
            endcase
        end
    endfunction

    wire [5:0] mux_t1 = {r35[3], r36[7:3]};
    wire [5:0] mux_t2 = {r35[4], r37[7:3]};
    wire [5:0] mux_md = {r35[7], r38[7:3]};
    wire [5:0] mux_mo = {r35[5], r39[7:3]};
    assign TRIG1  = pin_drive(pwr, r36[2:0], sigv[mux_t1]);
    assign TRIG2  = pin_drive(pwr, r37[2:0], sigv[mux_t2]);
    assign MOD    = pin_drive(pwr, r38[2:0], sigv[mux_md]);
    assign MUXout = pin_drive(pwr, r39[2:0], sigv[mux_mo]);

    // 1: the chip drives the pin (a test bench can see a pin fight from this)
    wire trig1_out = pwr && (r36[2:0] == 3'd1 || r36[2:0] == 3'd2 || r36[2:0] == 3'd4 || r36[2:0] == 3'd5 || r36[2:0] == 3'd6);

endmodule
