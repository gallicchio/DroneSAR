// review_table.v: the register table of docs/reviews/2026-12-24-first-principles.md ("The synthesizer:
// no pin wrong, rules missing"), written into the head's models by hand and run for one sweep.
//
// It answers one question the data sheet leaves open with a number: what that table does under each
// reading of where the ramp limits count from (LIMIT_REF of lmx2491_model.v).
//   0: from N x fPD, the numerator included, as Equation 1 (p.12) reads. The table must run clean.
//   1: from the start frequency. The low limit then lifts the whole sweep; the bench prints by how much.
//
// The values are the review's, copied; the expected frequencies are this bench's arithmetic from them.
// Last line: "REVIEW TABLE CLEAN" or "REVIEW TABLE NOT CLEAN". Run by run_selftest.sh --all.
//
// MIT licence (see LICENSE).

`timescale 1ns/1ps

module review_table;

    parameter integer LIMIT_REF = 0;
    defparam dut.u_pll.LIMIT_REF = LIMIT_REF;

    wire       clk50, miso, ramp_flag, lock;
    reg        sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, power;
    reg  [1:0] tx_sel;

    head_model dut (
        .clk50(clk50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso),
        .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .power(power)
    );
    pulldown (miso); pulldown (ramp_flag); pulldown (lock);

    reg [7:0] regs [0:141];
    integer   k;
    reg       q;
    realtime  t_trig, t_rise, t_fall;
    real      f_start, f_rise, f_fall;
    initial begin t_trig = 0.0; t_rise = 0.0; t_fall = 0.0; f_rise = 0.0; f_fall = 0.0; end
    always @(posedge ramp_trig) t_trig = $realtime;
    always @(posedge ramp_flag) begin t_rise = $realtime; f_rise = dut.u_pll.freq_hz; end
    always @(negedge ramp_flag) begin t_fall = $realtime; f_fall = dut.u_pll.freq_hz; end

    // this bench's arithmetic: fPD 100 MHz, N 56, numerator 9,227,469; 889 a step
    localparam real STEP    = 100.0e6 / 16777216.0;
    localparam real F_START = 100.0e6 * 56.0 + 9227469.0 * STEP;
    localparam real F_RISE  = F_START +  1000.0 * 889.0 * STEP;     // after the lead-in
    localparam real F_FALL  = F_START + 50000.0 * 889.0 * STEP;     // at the top

    function near;
        input real a, b;
        begin near = (a - b < 1.0) && (b - a < 1.0); end
    endfunction

    task bit_io;
        input  b;
        output qq;
        begin mosi = b; #50; sck = 1'b1; #45; qq = miso; #5; sck = 1'b0; end
    endtask

    task le_pulse;
        begin #50; pll_le = 1'b1; #50; pll_le = 1'b0; #50; end
    endtask

    task wr;
        input integer a;
        input [7:0]   d;
        reg [23:0] w; integer j;
        begin
            w = {1'b0, a[14:0], d};
            for (j = 23; j >= 0; j = j - 1) bit_io(w[j], q);
            mosi = 1'b0; le_pulse;
        end
    endtask

    task burst;                     // registers hi down to lo as one long word
        input integer hi, lo;
        integer j, b;
        begin
            bit_io(1'b0, q);
            for (j = 14; j >= 0; j = j - 1) bit_io((hi >> j) & 1, q);
            for (j = hi; j >= lo; j = j - 1)
                for (b = 7; b >= 0; b = b - 1) bit_io(regs[j][b], q);
            mosi = 1'b0; le_pulse;
        end
    endtask

    task att;                       // the attenuator's word behind a read of register 0
        input [7:0] w;
        integer j;
        begin
            bit_io(1'b1, q);
            for (j = 0; j < 15; j = j + 1) bit_io(1'b0, q);
            for (j = 0; j < 8; j = j + 1) bit_io(w[j], q);
            mosi = 1'b0;
            #50; pll_le = 1'b1; att_le = 1'b1; #50; pll_le = 1'b0; att_le = 1'b0; #50;
        end
    endtask

    reg clean;

    initial begin
        for (k = 0; k <= 141; k = k + 1) regs[k] = 8'h00;
        // the review's table
        regs[16] = 8'h38; regs[17] = 8'h00; regs[18] = 8'h3C;
        regs[19] = 8'hCD; regs[20] = 8'hCC; regs[21] = 8'h8C;
        regs[25] = 8'h01; regs[26] = 8'h00; regs[27] = 8'h09; regs[28] = 8'h30;
        regs[30] = 8'h0B; regs[31] = 8'h20; regs[33] = 8'h40; regs[34] = 8'h44; regs[35] = 8'h41;
        regs[36] = 8'h0F; regs[37] = 8'h52; regs[38] = 8'hF2; regs[39] = 8'h3A;
        regs[58] = 8'h11; regs[70] = 8'h00;
        regs[75] = 8'hB8; regs[76] = 8'h1E; regs[77] = 8'h85; regs[78] = 8'h00;
        regs[79] = 8'hEC; regs[80] = 8'h51; regs[81] = 8'h38; regs[82] = 8'h03;
        regs[86]  = 8'h00; regs[87]  = 8'h00; regs[88]  = 8'h00; regs[89]  = 8'h00; regs[90]  = 8'h64; regs[91]  = 8'h00; regs[92]  = 8'h2C;
        regs[93]  = 8'h79; regs[94]  = 8'h03; regs[95]  = 8'h00; regs[96]  = 8'h80; regs[97]  = 8'hE8; regs[98]  = 8'h03; regs[99]  = 8'h40;
        regs[100] = 8'h79; regs[101] = 8'h03; regs[102] = 8'h00; regs[103] = 8'h80; regs[104] = 8'h68; regs[105] = 8'hBF; regs[106] = 8'h61;
        regs[107] = 8'h70; regs[108] = 8'hC8; regs[109] = 8'hFF; regs[110] = 8'h3F; regs[111] = 8'h35; regs[112] = 8'h0C; regs[113] = 8'h00;

        sck = 1'b0; mosi = 1'b0; pll_le = 1'b0; att_le = 1'b0; ramp_trig = 1'b0;
        pa_en = 1'b0; cal_chop = 1'b0; tx_sel = 2'b00; power = 1'b0;
        #1000; power = 1'b1; #20000;

        // the review's order: reset, power up, R141 down to R17, R16 last
        wr(2, 8'h04); wr(2, 8'h01);
        burst(141, 17);
        wr(16, regs[16]);
        #5000;
        f_start = dut.u_pll.freq_hz;

        // one sweep on H at 4 dB, as "Between sweeps" has it
        tx_sel = 2'b01; #50000;
        pa_en = 1'b1; #1100;
        att(8'h10); #2000;
        @(posedge clk50); ramp_trig = 1'b1;
        repeat (5) @(posedge clk50);
        ramp_trig = 1'b0;
        #1100000;

        $display("review's table, ramp limits read with LIMIT_REF = %0d:", LIMIT_REF);
        $display("  start %0.6f MHz, LOCK %b; RAMP_FLAG %0.1f ns after the trigger, high for %0.1f ns, %0.6f to %0.6f MHz; then %0.6f MHz",
                 f_start / 1.0e6, lock, t_rise - t_trig, t_fall - t_rise, f_rise / 1.0e6, f_fall / 1.0e6, dut.u_pll.freq_hz / 1.0e6);
        $display("  %0d violation(s), %0d word(s) or setting(s) the data sheet forbids, %0d breach(es) of its serial timing",
                 dut.n_viol, dut.u_pll.n_misuse, dut.u_pll.n_timing);
        clean = (dut.n_viol == 0) && (dut.u_pll.n_misuse == 0) && (dut.u_pll.n_timing == 0) && (lock === 1'b1)
                && near(f_start, F_START) && near(f_rise, F_RISE) && near(f_fall, F_FALL) && near(dut.u_pll.freq_hz, F_START)
                && (t_fall - t_rise > 979999.5) && (t_fall - t_rise < 980000.5)
                && (t_rise - t_trig > 20016.5) && (t_rise - t_trig < 20017.5);    // two cycles for the trigger, 20 us of lead-in
        if (clean) $display("REVIEW TABLE CLEAN");
        else       $display("REVIEW TABLE NOT CLEAN");
        $finish;
    end

endmodule
