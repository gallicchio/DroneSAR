// models_selftest.v: the head's models and monitors, tried without a controller.
//
// The pins are driven by hand: first a clean sequence that programs a plausible ramp
// and runs three sweeps (H, V, and a calibration sweep on the dummy load), which must
// leave no violation; then one planted breach for each rule, each of which must be
// counted, and counted alone: a rule that trips where it was not planted, and is not
// on that breach's short list of rules it cannot help breaking as well, fails the test.
// A monitor that cannot fail is worth nothing; one that fails at random is worth less.
//
// Last lines: "selftest: N rules, N caught", then "SELFTEST PASS" or "SELFTEST FAIL".
// run_selftest.sh turns that into the exit status.
//
// The register values are this bench's own reading of the data sheet, not the
// project's register table: fPD 100 MHz, start 5654.216 MHz, 50,000 steps of 889
// with RAMPx_DLY, 50 us back, trigger on TRIG1, flag on MOD, lock detect on TRIG2.
//
// MIT licence (see LICENSE).

`timescale 1ns/1ps

module models_selftest;

    // readings of the synthesizer's data sheet to try the clean sequence under (run_selftest.sh sets them)
    parameter integer RB_EDGE           = 0;
    parameter integer CLK_WHILE_LE_HIGH = 1;
    parameter integer COMMIT_LAST_ON_LE = 1;
    parameter integer LIMIT_REF         = 0;
    parameter integer TRIG_SYNC_TICKS   = 2;
    parameter integer N_ACTS_ON_R16     = 0;
    parameter integer POR_SET           = 0;
    parameter integer TRIG_CUTS_LEN     = 1;
    parameter integer INC_PAST_LEN      = 0;
    parameter integer TRIG_LATCHED      = 0;
    parameter integer FAST              = 1;    // 0: the synthesizer model's general path for every cycle
    parameter integer CLEAN_ONLY        = 0;    // 1: stop after the clean sequence

    defparam dut.u_pll.RB_EDGE           = RB_EDGE;
    defparam dut.u_pll.CLK_WHILE_LE_HIGH = CLK_WHILE_LE_HIGH;
    defparam dut.u_pll.COMMIT_LAST_ON_LE = COMMIT_LAST_ON_LE;
    defparam dut.u_pll.LIMIT_REF         = LIMIT_REF;
    defparam dut.u_pll.TRIG_SYNC_TICKS   = TRIG_SYNC_TICKS;
    defparam dut.u_pll.N_ACTS_ON_R16     = N_ACTS_ON_R16;
    defparam dut.u_pll.POR_SET           = POR_SET;
    defparam dut.u_pll.TRIG_CUTS_LEN     = TRIG_CUTS_LEN;
    defparam dut.u_pll.INC_PAST_LEN      = INC_PAST_LEN;
    defparam dut.u_pll.TRIG_LATCHED      = TRIG_LATCHED;
    defparam dut.u_pll.FAST              = FAST;

    localparam integer NV = 26;

    wire       clk50;
    reg        sck, mosi, pll_le, att_le;
    wire       miso;
    reg        ramp_trig;
    wire       ramp_flag, lock;
    reg        pa_en, cal_chop;
    reg  [1:0] tx_sel;
    reg        power;

    head_model dut (
        .clk50(clk50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso),
        .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .power(power)
    );

    // the pull-downs HEAD_INTERFACE asks of the FPGA's three inputs
    pulldown (miso);
    pulldown (ramp_flag);
    pulldown (lock);

    integer   errors;               // things the clean sequence expected and did not see
    integer   caught, stray;
    integer   before [1:NV];        // the counts when a breach was planted
    integer   after  [1:NV];        // and when it had been judged
    integer   i;
    reg [7:0] rb;
    reg [7:0] regs [0:141];         // what this bench programs
    realtime  t_trig0;              // the last trigger of the clean sequence; the next is a whole period after it
    integer   ntrig;
    localparam real PERIOD_NS = 1100000.0;   // 1100 us, 55,000 clocks

    // the frequency this bench expects (its own arithmetic, not the model's)
    localparam real F_START = 100.0e6 * (56.0 + 9095935.0 / 16777216.0);
    localparam real F_STEP  = 889.0 * 100.0e6 / 16777216.0;
    localparam real F_END   = F_START + 50000.0 * F_STEP;

    // what a sweep looked like
    realtime  t_trig_r, t_flag_r;
    real      flag_len;             // how long RAMP_FLAG was high, the last time
    integer   nsw;
    real      d_flag [0:3];         // RAMP_FLAG's rise after RAMP_TRIG's
    real      f_mid  [0:3];         // the frequency a third of a millisecond into the sweep
    initial begin t_trig_r = 0.0; t_flag_r = 0.0; flag_len = 0.0; nsw = 0; end
    always @(posedge ramp_trig) t_trig_r = $realtime;
    always @(negedge ramp_flag) flag_len = $realtime - t_flag_r;
    always @(posedge ramp_flag) begin
        t_flag_r = $realtime;
        if (nsw < 3) begin
            d_flag[nsw] = $realtime - t_trig_r;
            #333333;
            f_mid[nsw] = dut.u_pll.freq_hz;
            nsw = nsw + 1;
        end
    end

    function near;                  // two frequencies within 1 Hz
        input real a, b;
        begin near = (a - b < 1.0) && (b - a < 1.0); end
    endfunction

    task bad;
        input [8*100:1] what;
        begin errors = errors + 1; $display("ERROR: %0s", what); end
    endtask

    // ------------------------------------------------------------------ the serial wires, at 10 MHz
    task bit_io;                    // one clock; the data moves 50 ns before it rises
        input  b;
        output q;
        begin
            mosi = b; #50;
            sck = 1'b1; #45;
            q = miso;               // sampled late in the clock's high time: right under either reading of Figure 13
            #5;
            sck = 1'b0;
        end
    endtask

    task pll_le_pulse;
        begin #50; pll_le = 1'b1; #50; pll_le = 1'b0; #50; end
    endtask

    task pll_write;                 // one 24-bit word: 0, 15 bits of address, 8 of data
        input [14:0] a;
        input  [7:0] d;
        reg [23:0] w; reg q; integer k;
        begin
            w = {1'b0, a, d};
            for (k = 23; k >= 0; k = k - 1) bit_io(w[k], q);
            mosi = 1'b0;
            pll_le_pulse;
        end
    endtask

    task pll_read;                  // 1, the address, 8 bits that mean nothing; the answer comes on MISO
        input  [14:0] a;
        output  [7:0] d;
        reg [23:0] w; reg q; integer k;
        begin
            w = {1'b1, a, 8'h00};
            for (k = 23; k >= 0; k = k - 1) begin
                bit_io(w[k], q);
                if (k < 8) d[k] = q;
            end
            mosi = 1'b0;
            pll_le_pulse;
        end
    endtask

    task burst;                     // registers hi down to lo as one long word
        input integer hi, lo;
        reg q; integer k, b;
        begin
            bit_io(1'b0, q);
            for (k = 14; k >= 0; k = k - 1) bit_io((hi >> k) & 1, q);
            for (k = hi; k >= lo; k = k - 1)
                for (b = 7; b >= 0; b = b - 1) bit_io(regs[k][b], q);
            mosi = 1'b0;
            pll_le_pulse;
        end
    endtask

    task att_word;                  // a 24-bit read of register 0 whose last 8 bits are the attenuator's word, D0 first
        input [7:0] word;           // D7..D0 as the PE43711 names them
        input       both;           // 1: pulse PLL_LE and ATT_LE; 0: leave both low (the caller pulses)
        reg q; integer k;
        begin
            rb = 8'h00;
            bit_io(1'b1, q);
            for (k = 0; k < 15; k = k + 1) bit_io(1'b0, q);
            for (k = 0; k < 8; k = k + 1) begin
                bit_io(word[k], q);
                rb[7-k] = q;
            end
            mosi = 1'b0;
            if (both) begin
                #50; pll_le = 1'b1; att_le = 1'b1; #50; pll_le = 1'b0; att_le = 1'b0; #50;
            end
        end
    endtask

    task att_set;                   // the setting in quarter dB
        input integer qdb;
        begin
            att_word({1'b0, qdb[6:0]}, 1'b1);
            if (rb !== 8'h18) bad("the attenuator word's read of register 0 did not answer 0x18");
            if (dut.u_att.att_qdb != qdb) bad("the attenuator did not take its word");
        end
    endtask

    // ------------------------------------------------------------------ the synthesizer's registers, this bench's reading
    task fill_regs;
        integer k;
        begin
            for (k = 0; k <= 141; k = k + 1) regs[k] = 8'h00;
            regs[2]   = 8'h01;      // POWERDOWN = 1: power up, CE ignored (p.18)
            regs[16]  = 8'd56;      // PLL_N = 56
            regs[17]  = 8'h00;
            regs[18]  = 8'h3C;      // FRAC_ORDER = 3; FRAC_DITHER = 3, which is off (p.19)
            regs[19]  = 8'hFF;      // FRAC_NUM = 0x8ACAFF: 5654.215997 MHz
            regs[20]  = 8'hCA;
            regs[21]  = 8'h8A;
            regs[25]  = 8'h01;      // PLL_R = 1
            regs[27]  = 8'h09;      // PFD_DLY = 1, doubler on: fPD = 100 MHz
            regs[28]  = 8'h3F;      // CPPOL = 1 (the loop filter inverts), CPG = 31
            regs[30]  = 8'h0A;
            regs[31]  = 8'h32;
            regs[33]  = 8'h20;      // DLD_PASS_CNT = 32
            regs[34]  = 8'h44;      // DLD_TOL = 2, DLD_ERR_CNT = 4
            regs[35]  = 8'h41;      // the multiplexers' top bits 0; the fixed bits
            regs[36]  = 8'h0F;      // TRIG1: multiplexer 1, pin state 7 (input)
            regs[37]  = 8'h5A;      // TRIG2: multiplexer 11 (DLD), pin state 2 (push-pull)
            regs[38]  = 8'hF2;      // MOD: multiplexer 30 (flag 0 of the ramp), push-pull
            regs[39]  = 8'h3A;      // MUXout: multiplexer 7 (read-back), push-pull
            regs[58]  = 8'h11;      // trigger A = TRIG1 rising; RAMP_EN
            regs[70]  = 8'h00;      // top bits of the limits 0
            regs[81]  = 8'h40;      // RAMP_LIMIT_HIGH = 0x03400000: 5925 MHz counted from 5600; LOW = 0
            regs[82]  = 8'h03;
            // RAMP0: wait for trigger A, then RAMP1; clear the accumulator on entry
            regs[90]  = 8'h01;
            regs[92]  = 8'h2C;      // NEXT = 1, NEXT_TRIG = 1 (A), RST, no flag
            // RAMP1: 50,000 steps of 889, two cycles a step: 1 ms, +264.9426 MHz; flag 0
            regs[93]  = 8'h79;
            regs[94]  = 8'h03;
            regs[96]  = 8'h80;      // RAMP1_DLY
            regs[97]  = 8'h50;      // 50000 = 0xC350
            regs[98]  = 8'hC3;
            regs[99]  = 8'h41;      // NEXT = 2, on length, flag 0
            // RAMP2: 5,000 steps of -8890: 50 us back to the start; then RAMP0
            regs[100] = 8'h46;      // -8890 in 30 bits: 0x3FFFDD46
            regs[101] = 8'hDD;
            regs[102] = 8'hFF;
            regs[103] = 8'h3F;
            regs[104] = 8'h88;      // 5000 = 0x1388
            regs[105] = 8'h13;
            regs[106] = 8'h00;      // NEXT = 0, on length
        end
    endtask

    task program_pll;               // R2 first, MUXout next, then 141 down to 16 as one long word
        input integer skip;         // a register to leave out (two words then); -1: none
        begin
            pll_write(15'd2,  regs[2]);
            pll_write(15'd39, regs[39]);
            pll_read(15'd0, rb);
            if (rb !== 8'h18) bad("register 0 did not read 0x18");
            if (skip < 0) burst(141, 16);
            else begin burst(141, skip + 1); burst(skip - 1, 16); end
        end
    endtask

    task check_reg;
        input integer a;
        begin
            pll_read(a, rb);
            if (rb !== regs[a]) begin
                errors = errors + 1;
                $display("ERROR: R%0d read back %02x, wrote %02x", a, rb, regs[a]);
            end
        end
    endtask

    task wait_lock;
        integer n;
        begin
            n = 0;
            while (lock !== 1'b1 && n < 2000) begin #100; n = n + 1; end
            if (lock !== 1'b1) bad("LOCK did not rise");
        end
    endtask

    // ------------------------------------------------------------------ one sweep, as "Between sweeps" has it
    task trigger;                   // at clk50's rising edge, five clocks long
        begin
            @(posedge clk50); ramp_trig = 1'b1;
            repeat (5) @(posedge clk50);
            ramp_trig = 1'b0;
        end
    endtask

    task trigger_on_grid;           // the next trigger a whole number of 1100 us after the last
        real target;
        begin
            if (ntrig != 0) begin
                target = t_trig0 + PERIOD_NS;
                while (target < $realtime + 30.0) target = target + PERIOD_NS;
                #(target - 5.0 - $realtime);
            end
            @(posedge clk50); t_trig0 = $realtime; ramp_trig = 1'b1;
            ntrig = ntrig + 1;
            repeat (5) @(posedge clk50);
            ramp_trig = 1'b0;
        end
    endtask

    task sweep;
        input [1:0]   sel;          // the transmit switch
        input integer qdb;          // the attenuator during the sweep
        input         chop;         // 1: chop the calibration path at 500 kHz
        begin
            // PA_EN is low, the attenuator at 31.75 dB, the synthesizer on its way back or there
            tx_sel = sel;
            #70000;                 // the way back (50 us), and 40 us since the attenuator last moved
            if (lock !== 1'b1) bad("LOCK is low before a sweep");
            pa_en = 1'b1;
            #1100;                  // the amplifier's quiet time after PA_EN rises
            att_set(qdb);           // 2.5 us to send
            #2000;                  // 1.6 us to settle
            trigger_on_grid;
            wait (ramp_flag === 1'b1);
            if (chop) begin
                while (ramp_flag === 1'b1) begin
                    #1000; cal_chop = ~cal_chop;
                    #1; if (dut.chop_to_rx !== cal_chop) bad("the chopper does not follow CAL_CHOP");
                end
                cal_chop = 1'b0;
            end
            else wait (ramp_flag !== 1'b1);
            if (flag_len < 999999.5 || flag_len > 1000000.5) begin
                errors = errors + 1;
                $display("ERROR: RAMP_FLAG was high for %0.1f ns, not 1 ms", flag_len);
            end
            #100;
            att_set(127);           // back to 31.75 dB
            #2700;                  // 1.6 us to settle and the 1 us of quiet before PA_EN falls
            pa_en = 1'b0;
            #300;
        end
    endtask

    // ------------------------------------------------------------------ planted breaches
    function [NV:1] m;              // a rule as one bit
        input integer k;
        begin m = {{(NV-1){1'b0}}, 1'b1} << (k - 1); end
    endfunction

    task snap;                      // a breach is about to be planted; nothing may have tripped since the last one was judged
        integer k;
        begin
            for (k = 1; k <= NV; k = k + 1) begin
                if (dut.viol[k] != after[k]) begin
                    stray = stray + 1;
                    $display("  UNEXPECTED: V%0d tripped between two planted breaches", k);
                end
                before[k] = dut.viol[k];
            end
        end
    endtask

    task caught_p;                  // rule k must have tripped; no other may, except those in "also"
        input integer  k;
        input [NV:1]   also;
        integer j;
        begin
            if (dut.viol[k] > before[k]) begin
                caught = caught + 1;
                $display("  caught V%0d", k);
            end
            else $display("  NOT CAUGHT: V%0d", k);
            for (j = 1; j <= NV; j = j + 1) begin
                if (j != k && !also[j] && dut.viol[j] != before[j]) begin
                    stray = stray + 1;
                    $display("  UNEXPECTED: V%0d tripped with the breach planted for V%0d", j, k);
                end
                after[j] = dut.viol[j];
            end
        end
    endtask

    function needs_prog;            // does the synthesizer differ from what this bench programs, or is it not armed?
        input dummy;
        integer k;
        begin
            needs_prog = (dut.u_pll.r[2] !== regs[2]) || !dut.u_pll.waits_trig1 || (dut.u_pll.seg != 3'd0);
            for (k = 16; k <= 141; k = k + 1)
                if (dut.u_pll.r[k] !== regs[k] || !dut.u_pll.written[k]) needs_prog = 1'b1;
        end
    endfunction

    task idle;                      // back to rest by the rules: nothing sent, the synthesizer programmed, armed and locked
        begin
            ramp_trig = 1'b0; cal_chop = 1'b0; sck = 1'b0; mosi = 1'b0; pll_le = 1'b0; att_le = 1'b0;
            if (power !== 1'b1) begin pa_en = 1'b0; #2000; power = 1'b1; #20000; end
            wait (ramp_flag !== 1'b1);
            #200;
            if (dut.u_att.att_qdb != 127) begin #45000; att_set(127); #2700; end
            pa_en = 1'b0;
            #1100;
            if (tx_sel !== 2'b00) begin #45000; tx_sel = 2'b00; end
            #60000;                 // the way back, and 40 us since the switches last moved
            if (needs_prog(1'b0)) begin program_pll(-1); #1000; end
            wait_lock;
            #1000;
        end
    endtask

    task pa_up;                     // PA_EN up as the rules ask, from rest
        begin pa_en = 1'b1; #1100; end
    endtask

    reg        q0;
    integer    k0;
    reg [23:0] w0;

    initial begin
        errors = 0; caught = 0; stray = 0; ntrig = 0;
        for (i = 1; i <= NV; i = i + 1) begin before[i] = 0; after[i] = 0; end
        sck = 1'b0; mosi = 1'b0; pll_le = 1'b0; att_le = 1'b0; ramp_trig = 1'b0;
        pa_en = 1'b0; cal_chop = 1'b0; tx_sel = 2'b00; power = 1'b0;
        fill_regs;

        // ============================================================ the clean sequence
        #1000;
        if (miso !== 1'b0 || lock !== 1'b0 || ramp_flag !== 1'b0) bad("an output is not low without power");
        if (dut.tx_throw != -1) bad("the transmit switch has a throw without power");
        power = 1'b1;
        #20000;
        if (dut.u_att.att_qdb != 127)  bad("the attenuator did not wake at 31.75 dB");
        if (dut.tx_throw != 0)         bad("the transmit switch is not on the load at rest");
        if (dut.chop_to_rx !== 1'b0)   bad("the chopper is not on its 49.9 ohm at rest");
        if (dut.pa_on !== 1'b0)        bad("the amplifier is on at rest");
        if (dut.u_pll.pll_on !== 1'b0) bad("the synthesizer did not wake in power-down");
        if (miso !== 1'b0 || lock !== 1'b0 || ramp_flag !== 1'b0) bad("an output is not low before the synthesizer is programmed");

        program_pll(-1);
        check_reg(16); check_reg(21); check_reg(28); check_reg(58); check_reg(93); check_reg(99); check_reg(103);
        wait_lock;
        if (!near(dut.u_pll.freq_hz, F_START)) begin
            errors = errors + 1; $display("ERROR: start frequency %0.1f Hz, not %0.1f", dut.u_pll.freq_hz, F_START);
        end
        if (!dut.u_pll.waits_trig1) bad("the ramp is not armed");

        fork
            begin                   // the top of the first sweep
                @(negedge ramp_flag);
                if (!near(dut.u_pll.freq_hz, F_END)) begin
                    errors = errors + 1; $display("ERROR: end frequency %0.1f Hz, not %0.1f", dut.u_pll.freq_hz, F_END);
                end
            end
            begin
                sweep(2'b01, 16, 1'b0);     // H, 4 dB
                if (dut.tx_throw != 1) bad("the transmit switch is not on H");
                sweep(2'b10, 16, 1'b0);     // V, 4 dB
                if (dut.tx_throw != 2) bad("the transmit switch is not on V");
                sweep(2'b00, 32, 1'b1);     // the dummy load at 8 dB, chopper running
            end
        join
        #60000;
        if (dut.u_pll.seg_started[1] != 3) bad("not three sweeps were started");
        if (!near(dut.u_pll.freq_hz, F_START)) begin
            errors = errors + 1; $display("ERROR: after three sweeps the frequency is %0.1f Hz", dut.u_pll.freq_hz);
        end
        for (i = 0; i < 3; i = i + 1) begin
            // a third of a millisecond is 16,666 steps of 20 ns
            if (!near(f_mid[i], F_START + 16666.0 * F_STEP)) begin
                errors = errors + 1; $display("ERROR: sweep %0d: %0.1f Hz a third of a millisecond in, not %0.1f", i, f_mid[i], F_START + 16666.0 * F_STEP);
            end
            // the trigger is taken TRIG_SYNC_TICKS cycles of 10 ns on; the first comes 10 ns less the clock's delay after it
            if (d_flag[i] < 10.0 * TRIG_SYNC_TICKS - dut.CLKOUT_DELAY_NS - 0.01 || d_flag[i] > 10.0 * TRIG_SYNC_TICKS - dut.CLKOUT_DELAY_NS + 0.01) begin
                errors = errors + 1; $display("ERROR: sweep %0d: RAMP_FLAG rose %0.3f ns after RAMP_TRIG", i, d_flag[i]);
            end
        end
        $display("signature: flag %0.3f %0.3f %0.3f ns after trigger; a third in %0.3f %0.3f %0.3f Hz; %0d segments; flag high %0.3f ns",
                 d_flag[0], d_flag[1], d_flag[2], f_mid[0], f_mid[1], f_mid[2], dut.u_pll.ramps_started, flag_len);
        $display("clean sequence: %0d sweeps, %0d ramp segments, %0d violation(s), %0d error(s)",
                 dut.u_pll.seg_started[1], dut.u_pll.ramps_started, dut.n_viol, errors);
        if (dut.n_viol != 0 || errors != 0) begin
            dut.report;
            $display("SELFTEST FAIL: the clean sequence is not clean");
            $finish;
        end
        if (CLEAN_ONLY != 0) begin
            $display("SELFTEST PASS (clean sequence only)");
            $finish;
        end

        // ============================================================ one breach for each rule
        $display("planting one breach for each rule; the VIOLATION lines below are wanted");

        // V1: PA_EN falls while the attenuator is at 4 dB
        idle; snap;
        pa_up; att_set(16); #3000;
        pa_en = 1'b0;
        #100; caught_p(1, 0);

        // V2: the attenuator leaves 31.75 dB 200 ns after PA_EN rose
        idle; snap;
        att_word(8'd16, 1'b0);
        pa_en = 1'b1; #200;
        pll_le = 1'b1; att_le = 1'b1; #50; pll_le = 1'b0; att_le = 1'b0;
        #100; caught_p(2, 0);

        // V3: TX_SEL changes with PA_EN high
        idle; snap;
        pa_up;
        tx_sel = 2'b01;
        #100; caught_p(3, 0);

        // V4: 2 dB with PA_EN high
        idle; snap;
        pa_up; att_set(8);
        #100; caught_p(4, 0);

        // V5: LOCK falls in a sweep and PA_EN stays high
        idle; snap;
        tx_sel = 2'b01; #1000; pa_up; att_set(16); #2000;
        trigger; wait (ramp_flag === 1'b1); #50000;
        dut.u_pll.drop_lock(20.0e-6);
        #200; caught_p(5, 0);

        // V6: an edge on MOSI in a sweep
        idle; snap;
        trigger; wait (ramp_flag === 1'b1); #50000;
        mosi = 1'b1; #100; mosi = 1'b0;
        #100; caught_p(6, 0);

        // V7: the attenuator's word sent as 8 bits alone
        idle; snap;
        for (k0 = 0; k0 < 8; k0 = k0 + 1) bit_io(k0 < 7, q0);
        mosi = 1'b0; #50; att_le = 1'b1; #50; att_le = 1'b0;
        #100; caught_p(7, 0);
        for (k0 = 0; k0 < 16; k0 = k0 + 1) bit_io(1'b0, q0);    // the rest of a word, to leave the synthesizer's port whole
        pll_le_pulse;

        // V8: ATT_LE high for 40 ns in the middle of a synthesizer write (which also breaks V7: the stream was no read)
        idle; snap;
        w0 = {1'b0, 15'd39, regs[39]};
        for (k0 = 23; k0 >= 12; k0 = k0 - 1) bit_io(w0[k0], q0);
        #10; att_le = 1'b1; #40; att_le = 1'b0;
        for (k0 = 11; k0 >= 0; k0 = k0 - 1) bit_io(w0[k0], q0);
        mosi = 1'b0; pll_le_pulse;
        #100; caught_p(8, m(7));

        // V10: 6054 MHz with PA_EN high (the ramp switched off first, so that the step is not also a jump under a running ramp)
        idle; snap;
        pll_write(15'd58, 8'h10);
        pll_write(15'd16, 8'd60);
        #2000; pa_up;
        #100; caught_p(10, 0);

        // V23: twice 5.1 ms on the dummy load at 4 dB, which V11 passes (before V11's own breach, so that its window is fresh)
        idle; snap;
        pa_up; att_set(16); #5100000; att_set(127); #2700; pa_en = 1'b0; #100000;
        pa_up; att_set(16); #5100000; att_set(127); #2700; pa_en = 1'b0;
        #100; caught_p(23, 0);

        // V11: 10.1 ms on the dummy load at 4 dB
        idle; snap;
        pa_up; att_set(16); #10100000;
        caught_p(11, 0);

        // V12: TX_SEL changes twice in 30 us
        idle; snap;
        tx_sel = 2'b01; #30000; tx_sel = 2'b10;
        #100; caught_p(12, 0);

        // V13: SCK high with the supplies off
        idle; snap;
        #2000; power = 1'b0; #2000;
        sck = 1'b1; #100; sck = 1'b0;
        #100; caught_p(13, 0);

        // V14: CAL_CHOP with the switch on H
        idle; snap;
        tx_sel = 2'b01; #1000;
        cal_chop = 1'b1; #1000; cal_chop = 1'b0;
        #100; caught_p(14, 0);

        // V15: MOSI changes 1 ns before SCK rises
        idle; snap;
        mosi = 1'b0; #49; mosi = 1'b1; #1; sck = 1'b1; #50; sck = 1'b0;
        for (k0 = 0; k0 < 23; k0 = k0 + 1) bit_io(1'b0, q0);
        pll_le_pulse;
        #100; caught_p(15, 0);

        // V16: a 1 written to reserved register 1
        idle; snap;
        pll_write(15'd1, 8'h01);
        #100; caught_p(16, 0);
        pll_write(15'd1, 8'h00);

        // V17: an attenuator word with D7 high
        idle; snap;
        att_word(8'hFF, 1'b1);
        #100; caught_p(17, 0);

        // V18: the attenuator changed twice in 10 us
        idle; snap;
        att_set(100); #7000; att_set(127);
        #100; caught_p(18, 0);

        // V19: PA_EN 200 ns after the supplies (the synthesizer is then unprogrammed and unlocked as well: V20, V22)
        idle; snap;
        #2000; power = 1'b0; #5000; power = 1'b1; #200; pa_en = 1'b1;
        #100; caught_p(19, m(20) | m(22));
        #1100; pa_en = 1'b0;

        // V20: PA_EN rises while LOCK is low
        idle; snap;
        dut.u_pll.drop_lock(20.0e-6); #100;
        pa_en = 1'b1;
        #100; caught_p(20, 0);

        // V22: PA_EN with one synthesizer register never written since power-up (R84, whose reset value is the wanted one)
        idle; snap;
        #2000; power = 1'b0; #5000; power = 1'b1; #20000;
        program_pll(84);
        #1000; wait_lock; #1000;
        pa_up;
        #100; caught_p(22, 0);

        // V24: MOSI is X
        idle; snap;
        mosi = 1'bx; #100; mosi = 1'b0;
        #100; caught_p(24, 0);

        // V25: the way back in 10 us
        idle; snap;
        pll_write(15'd102, 8'hFF); pll_write(15'd101, 8'h52); pll_write(15'd100, 8'h5E);   // -44450: 0x3FFF525E
        pll_write(15'd105, 8'h03); pll_write(15'd104, 8'hE8);                               // 1000 steps
        trigger; wait (ramp_flag === 1'b1); wait (ramp_flag !== 1'b1);
        #20000; caught_p(25, 0);

        // V26: the amplifier on with the switch on its spare throw, at 31.75 dB
        idle; snap;
        tx_sel = 2'b11; #1000; pa_up;
        #100; caught_p(26, 0);

        // V9: a trigger 8 ns after the clock's edge (the two that leave the triggers' grid come last)
        idle; snap;
        @(posedge clk50); #8; ramp_trig = 1'b1; #100; ramp_trig = 1'b0;
        #100; caught_p(9, 0);

        // V21: a trigger half a nanosecond after the synthesizer's clock edge (which is off clk50's edge too: V9)
        idle; snap;
        @(posedge clk50); #7.5; ramp_trig = 1'b1; #100; ramp_trig = 1'b0;
        #100; caught_p(21, m(9));

        $display("selftest: %0d rules, %0d caught", NV, caught);
        if (stray != 0) $display("selftest: %0d violation(s) where none was planted", stray);
        if (caught == NV && stray == 0) $display("SELFTEST PASS");
        else                            $display("SELFTEST FAIL");
        $finish;
    end

    initial begin                   // nothing here should run away
        #400000000;
        $display("SELFTEST FAIL: timed out");
        $finish;
    end

endmodule
