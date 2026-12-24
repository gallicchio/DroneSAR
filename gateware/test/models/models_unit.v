// models_unit.v: the two chip models alone, tried on what the head-level self-test does not reach:
// reset values through read-back, power-down, the frequency arithmetic, the lock detector, a ramp
// that goes down, waits for a pin, is held by a limit, clears its accumulator and stops by count,
// the pin states, the software reset; and the attenuator's shift register and transparent latch.
//
// Every expected number here is this bench's own arithmetic from the data sheet's formulas.
// Last lines: "unit: N checks, N passed", then "UNIT PASS" or "UNIT FAIL".
//
// MIT licence (see LICENSE).

`timescale 1ns/1ps

module models_unit;

    parameter integer FAST = 1;     // 0: the synthesizer model's general path for every cycle

    integer n_checks, n_passed;
    task ok;                        // called from one process only
        input          cond;
        input [8*120:1] what;
        begin
            n_checks = n_checks + 1;
            if (cond === 1'b1) n_passed = n_passed + 1;
            else $display("  FAILED: %0s", what);
        end
    endtask

    function near;                  // within 1 Hz
        input real a, b;
        begin near = (a - b < 1.0) && (b - a < 1.0); end
    endfunction

    // ------------------------------------------------------------------ the synthesizer
    reg  clk, data, le, ce, osc, vcc;
    reg  trig1_d, trig2_d, mod_d;   // what the bench drives onto the pins; z: nothing
    tri  trig1, trig2, mod, muxout;
    assign (weak1, weak0) trig1 = trig1_d;
    assign (weak1, weak0) trig2 = trig2_d;
    assign (weak1, weak0) mod   = mod_d;

    lmx2491_model #(.QUIET(1), .FAST(FAST)) pll (
        .CLK(clk), .DATA(data), .LE(le), .CE(ce),
        .TRIG1(trig1), .TRIG2(trig2), .MOD(mod), .MUXout(muxout), .OSCin(osc), .VCC(vcc)
    );

    always #10 osc = ~osc;          // 50 MHz

    reg [7:0] rb;
    reg [7:0] got [0:141];
    reg [7:0] por [0:141];          // Table 9, p.14-17, typed in again here
    integer   k;

    task bit_io;
        input  b;
        output q;
        begin data = b; #25; clk = 1'b1; #20; q = muxout; #5; clk = 1'b0; end
    endtask

    task le_pulse;
        begin #25; le = 1'b1; #25; le = 1'b0; #25; end
    endtask

    task wr;
        input integer a;
        input [7:0]   d;
        reg [23:0] w; reg q; integer j;
        begin
            w = {1'b0, a[14:0], d};
            for (j = 23; j >= 0; j = j - 1) bit_io(w[j], q);
            data = 1'b0; le_pulse;
        end
    endtask

    task rd;                        // n registers from a downward, into got[]; the first also into rb
        input integer a, n;
        reg q; integer j, b;
        begin
            bit_io(1'b1, q);
            for (j = 14; j >= 0; j = j - 1) bit_io((a >> j) & 1, q);
            for (j = 0; j < n; j = j + 1)
                for (b = 7; b >= 0; b = b - 1) begin bit_io(1'b0, q); got[a-j][b] = q; end
            rb = got[a];
            data = 1'b0; le_pulse;
        end
    endtask

    localparam real FSTEP = 100.0e6 / 16777216.0;   // one count of the numerator at fPD = 100 MHz

    // ------------------------------------------------------------------ the attenuator
    reg a_clk, a_si, a_le, a_ps, a_vdd;
    pe43711_model #(.QUIET(1), .PAR_PINS(7'd20)) att (.CLK(a_clk), .SI(a_si), .LE(a_le), .PS(a_ps), .VDD(a_vdd));

    task a_bits;                    // 8 bits, D0 first, 10 MHz; no latch
        input [7:0] w;
        integer j;
        begin
            for (j = 0; j < 8; j = j + 1) begin a_si = w[j]; #50; a_clk = 1'b1; #50; a_clk = 1'b0; end
            a_si = 1'b0;
        end
    endtask

    task a_latch;
        begin #50; a_le = 1'b1; #50; a_le = 1'b0; #50; end
    endtask

    integer t0, m0;

    initial begin
        n_checks = 0; n_passed = 0;
        clk = 1'b0; data = 1'b0; le = 1'b0; ce = 1'b1; osc = 1'b0; vcc = 1'b0;
        trig1_d = 1'bz; trig2_d = 1'bz; mod_d = 1'bz;
        a_clk = 1'b0; a_si = 1'b0; a_le = 1'b0; a_ps = 1'b1; a_vdd = 1'b0;
        for (k = 0; k <= 141; k = k + 1) por[k] = 8'h00;
        por[0]  = 8'h18; por[16] = 8'h64; por[25] = 8'h04; por[27] = 8'h08; por[30] = 8'h0A; por[31] = 8'h32;
        por[33] = 8'h0F; por[35] = 8'h41; por[36] = 8'h08; por[37] = 8'h10; por[38] = 8'h18; por[39] = 8'h38;
        por[70] = 8'h08; por[79] = 8'hFF; por[80] = 8'hFF; por[81] = 8'hFF; por[82] = 8'hFF;

        #105; vcc = 1'b1; a_vdd = 1'b1; #100;

        // ---- after power-up (p.13, 7.3.12; p.18; p.22)
        ok(muxout === 1'bz && trig1 === 1'bz && trig2 === 1'bz && mod === 1'bz, "the four pins are tri-state after power-up");
        ok(pll.pll_on === 1'b0, "the synthesizer wakes in power-down");
        rd(0, 1);
        ok(rb === 8'hzz, "nothing is read back before MUXout is made an output");

        // ---- read-back (p.13, Figure 13) and the reset values (Table 9)
        wr(39, 8'h3A);
        rd(0, 1);
        ok(rb === 8'h18, "register 0 reads 0x18");
        rd(141, 142);
        por[39] = 8'h3A;
        m0 = 0;
        for (k = 0; k <= 141; k = k + 1) if (got[k] !== por[k]) begin m0 = m0 + 1; $display("  R%0d reads %02x, the map says %02x", k, got[k], por[k]); end
        ok(m0 == 0, "one long read from R141 down to R0 returns the map's reset values");
        ok(pll.n_timing == 0 && pll.n_misuse == 0, "no breach of the timing table or of the map so far");

        // ---- POWERDOWN and CE (Table 10, p.18)
        wr(2, 8'h01); ok(pll.pll_on === 1'b1, "POWERDOWN = 1 powers up");
        wr(2, 8'h02); ok(pll.pll_on === 1'b1, "POWERDOWN = 2 with CE high is up");
        ce = 1'b0; #1; ok(pll.pll_on === 1'b0, "POWERDOWN = 2 with CE low is down");
        ce = 1'b1; #1; ok(pll.pll_on === 1'b1, "and up again with CE");
        wr(2, 8'h00); ok(pll.pll_on === 1'b0, "POWERDOWN = 0 is down whatever CE is");
        wr(2, 8'h01);

        // ---- the frequency (7.3.6, p.10: fVCO = fPD x (N + NUM/DEN), fPD = fOSCin x doubler / R)
        wr(25, 8'h01); wr(27, 8'h08); wr(18, 8'h00); wr(17, 8'h00); wr(16, 8'd113);
        ok(near(pll.freq_hz, 5650.0e6), "integer mode, 50 MHz x 113 = 5650 MHz");
        wr(27, 8'h09); wr(18, 8'h30); wr(19, 8'h01); wr(22, 8'h02); wr(16, 8'd56);
        ok(near(pll.freq_hz, 5650.0e6), "doubler on, 100 MHz x (56 + 1/2) = 5650 MHz");
        wr(19, 8'h00); wr(21, 8'h80); wr(22, 8'h00);
        ok(near(pll.freq_hz, 5650.0e6), "denominator 0 read as 2^24: 100 MHz x (56 + 0x800000 / 2^24)");
        wr(25, 8'h02);
        ok(near(pll.freq_hz, 2825.0e6), "R = 2 halves it");
        wr(25, 8'h01);

        // ---- the lock detector (ideal: MODELS.md) and the pin states (Table 14, p.22)
        wr(37, 8'h5A);                  // TRIG2: DLD, push-pull
        #2000; ok(trig2 === 1'b0, "no lock while the charge pump gain is 0");
        wr(28, 8'h1F);
        #50;  ok(trig2 === 1'b0, "nor 10 cycles after the gain was set (DLD_PASS_CNT is 15)");
        #150; ok(trig2 === 1'b1, "lock 25 cycles after");
        pll.drop_lock(1.0e-6);
        #1;   ok(trig2 === 1'b0, "drop_lock takes it away");
        #1100; ok(trig2 === 1'b0, "and it stays away for the time and 15 cycles");
        #100;  ok(trig2 === 1'b1, "then it is back");
        wr(37, 8'h59); ok(trig2 === 1'bz, "open drain lets go when the signal is high");
        wr(37, 8'h5E); ok(trig2 === 1'b0, "inverted push-pull drives low when the signal is high");
        wr(37, 8'h5D); ok(trig2 === 1'b0, "inverted open drain pulls low when the signal is high");
        wr(37, 8'h5C); ok(trig2 === 1'b0, "pin state 4 is ground");

        // ---- a ramp of four segments (7.3.11, p.12; Tables 16 and 17)
        // RAMP0: 100 steps of -1000, flag 1.         RAMP1: waits for trigger B, TRIG2 falling.
        // RAMP2: 200 steps of +2000 at half speed, held at +150,000 by the upper limit.
        // RAMP3: 10 cycles, clears the accumulator, follows itself. Stops after 6 segments, RAMP_EN cleared.
        trig2_d = 1'b1;
        wr(37, 8'h17);                  // TRIG2: input
        wr(38, 8'hFA);                  // MOD: flag 1, push-pull
        wr(36, 8'h7A);                  // TRIG1: ramp limit exceeded, push-pull
        wr(59, 8'h0A);                  // trigger B: TRIG2 falling
        wr(70, 8'h00); wr(75, 8'h00); wr(76, 8'h00); wr(77, 8'h00); wr(78, 8'h00);    // lower limit 0
        wr(79, 8'hF0); wr(80, 8'h49); wr(81, 8'h82); wr(82, 8'h00);                    // upper limit 0x800000 + 150,000 = 0x8249F0
        wr(83, 8'h06); wr(84, 8'h20);   // RAMP_COUNT 6, counted at each change of segment; RAMP_AUTO
        wr(86, 8'h18); wr(87, 8'hFC); wr(88, 8'hFF); wr(89, 8'h3F);                    // -1000: 0x3FFFFC18
        wr(90, 8'd100); wr(91, 8'h00); wr(92, 8'h22);                                  // NEXT 1, on length, flag 1
        wr(93, 8'h00); wr(94, 8'h00); wr(95, 8'h00); wr(96, 8'h00);
        wr(97, 8'd1); wr(98, 8'h00); wr(99, 8'h50);                                    // NEXT 2, on trigger B
        wr(100, 8'hD0); wr(101, 8'h07); wr(102, 8'h00); wr(103, 8'h80);                // +2000, RAMP2_DLY
        wr(104, 8'd200); wr(105, 8'h00); wr(106, 8'h60);                               // NEXT 3, on length
        wr(107, 8'h00); wr(108, 8'h00); wr(109, 8'h00); wr(110, 8'h00);
        wr(111, 8'd10); wr(112, 8'h00); wr(113, 8'h64);                                // NEXT 3, on length, RST
        wr(58, 8'h01);
        ok(pll.ramp_run === 1'b0 && near(pll.freq_hz, 5650.0e6), "RAMP_EN alone starts nothing");
        wr(16, 8'd56);                  // the write that starts it
        ok(pll.ramp_run === 1'b1, "the write of R16 starts the ramp at RAMP0");
        #500;  ok(mod === 1'b1, "flag 1 is high in RAMP0");
        #700;  ok(mod === 1'b0, "and low after it");
        ok(near(pll.freq_hz, 5650.0e6 - 100000.0 * FSTEP), "RAMP0 went down by 100 steps of 1000");
        ok(pll.seg == 3'd1 && pll.waits_trig1 === 1'b0, "RAMP1 waits, and not for TRIG1");
        #2000; ok(pll.seg == 3'd1, "and goes on waiting");
        trig2_d = 1'b0;                 // trigger B
        #1000; ok(pll.seg == 3'd2 && pll.freq_hz > 5650.0e6 - 100000.0 * FSTEP, "TRIG2 falling starts RAMP2");
        ok(trig1 === 1'b0, "the limit is not reached 1 us in");
        #2000; ok(near(pll.freq_hz, 5650.0e6 + 150000.0 * FSTEP), "RAMP2 is held at the upper limit");
        ok(trig1 === 1'b1, "and the pin says so");
        #1500; ok(pll.ramp_run === 1'b0 && pll.ramps_started == 6, "after 6 segments the ramp stops (RAMP_COUNT)");
        ok(pll.sweeps_triggered == 1, "one of them was left on a trigger");
        ok(near(pll.freq_hz, 5650.0e6) && trig1 === 1'b0, "RAMP3 cleared the accumulator and the limit flag");
        rd(58, 1); ok(rb === 8'h00, "RAMP_AUTO cleared RAMP_EN");
        ok(pll.n_timing == 0 && pll.n_misuse == 0, "no breach of the timing table or of the map so far");

        // ---- fast lock (Table 12, p.20): its timer runs FL_TOC x 32 cycles from a write of R16
        wr(37, 8'hE2);                  // TRIG2: the fast-lock flag, push-pull
        wr(29, 8'h1F); wr(32, 8'h02);
        wr(16, 8'd56);
        ok(trig2 === 1'b1 && pll.cpg_now == 5'd31, "a write of R16 starts fast lock, with its own pump gain");
        #700; ok(trig2 === 1'b0, "for FL_TOC x 32 cycles");
        wr(32, 8'h00);

        // ---- FSK (7.3.10 and Table 5, p.12): with the ramp enabled, FSK_DEV is added while FSK_TRIG is 0
        wr(83, 8'h00); wr(84, 8'h00);
        wr(71, 8'hE8); wr(72, 8'h03);
        wr(58, 8'h01);
        ok(near(pll.freq_hz, 5650.0e6 + 1000.0 * FSTEP), "FSK_DEV = 1000 moves the frequency by 1000 counts");
        wr(71, 8'h00); wr(72, 8'h00);
        ok(near(pll.freq_hz, 5650.0e6), "and 0 puts it back");

        // ---- the MOD pin as the ramp's clock (RAMP_CLK, p.24) and a comparator (Table 7, p.13)
        wr(38, 8'h1F);                  // MOD: input
        wr(36, 8'h42);                  // TRIG1: comparator 0, push-pull
        wr(60, 8'hB0); wr(61, 8'h04); wr(62, 8'h80); wr(63, 8'h00); wr(64, 8'h01);    // CMP0 = 0x800000 + 1200, in RAMP0
        wr(86, 8'hF4); wr(87, 8'h01); wr(88, 8'h00); wr(89, 8'h00);                   // RAMP0: +500 a step
        wr(90, 8'd10); wr(91, 8'h00); wr(92, 8'h00);                                  // 10 steps, then itself again
        wr(58, 8'h03);                  // RAMP_CLK = 1, RAMP_EN
        wr(16, 8'd56);
        #200; ok(pll.ramp_run === 1'b1 && near(pll.freq_hz, 5650.0e6), "with RAMP_CLK = 1 the phase detector's clock steps nothing");
        mod_d = 1'b0;
        repeat (2) begin #30; mod_d = 1'b1; #30; mod_d = 1'b0; end
        #1; ok(near(pll.freq_hz, 5650.0e6 + 1000.0 * FSTEP) && trig1 === 1'b0, "two edges on MOD are two steps; the comparator is not passed");
        #30; mod_d = 1'b1; #30; mod_d = 1'b0; #1;
        ok(near(pll.freq_hz, 5650.0e6 + 1500.0 * FSTEP) && trig1 === 1'b1, "the third passes it, and its pin goes high");
        wr(58, 8'h00);
        ok(near(pll.freq_hz, 5650.0e6) && pll.ramp_run === 1'b0, "RAMP_EN = 0 stops the ramp and takes its steps away");
        mod_d = 1'bz;
        ok(pll.n_timing == 0 && pll.n_misuse == 0, "no breach of the timing table or of the map so far");

        // ---- breaches are counted
        t0 = pll.n_timing;
        data = 1'b1; #25; clk = 1'b1; #5; clk = 1'b0; #25;      // the first bit of a read of register 0
        for (k = 0; k < 23; k = k + 1) bit_io(1'b0, rb[0]);
        le_pulse;
        ok(pll.n_timing == t0 + 1, "a clock 5 ns high is counted (tCWH, p.6)");
        m0 = pll.n_misuse;
        wr(27, 8'h01);
        ok(pll.n_misuse == m0 + 1, "PFD_DLY = 0, a reserved value, is counted (p.19)");

        // ---- the software reset (p.18)
        wr(2, 8'h04);
        ok(pll.r[16] === 8'h64 && pll.r[39] === 8'h38 && pll.r[2] === 8'h00, "SWRST puts the reset values back, its own bit too");
        ok(pll.pll_on === 1'b0 && muxout === 1'bz && mod === 1'bz, "and with them power-down and tri-state pins");

        // ---- the attenuator (PE43711 p.6 to 10)
        ok(att.att_qdb == 127, "the attenuator wakes at 31.75 dB");
        a_bits(8'h08); ok(att.att_qdb == 127, "clocks alone change nothing");
        a_latch;       ok(att.att_qdb == 8, "the word 0x08, lowest bit first, is 2 dB");
        a_bits(8'h7F); a_latch; ok(att.att_qdb == 127, "0x7F is 31.75 dB");
        ok(att.n_timing == 0 && att.n_word == 0 && att.n_transp == 0, "no breach of the attenuator's table so far");
        a_le = 1'b1; #50;
        a_si = 1'b0; #50; a_clk = 1'b1; #1;
        ok(att.att_qdb == 63 && att.n_transp == 1, "with LE high the setting follows the shift register: one 0 clocked in makes 15.75 dB");
        #49; a_clk = 1'b0; #50; a_le = 1'b0; #50;
        a_bits(8'hFF); a_latch;
        ok(att.n_word == 1, "a word with D7 high is counted");
        t0 = att.n_timing;
        a_si = 1'b0; #50; a_clk = 1'b1; #20; a_clk = 1'b0; #80;
        a_bits(8'h3F); a_latch;                 // eight more bits push the short one out of the shift register
        ok(att.n_timing == t0, "a short clock that is no longer among the 8 bits latched is not counted");
        a_si = 1'b1; #50; a_clk = 1'b1; #20; a_clk = 1'b0; #80; a_si = 1'b0; a_latch;
        ok(att.n_timing == t0 + 1, "a clock 20 ns high among the 8 bits latched is counted (Table 7)");
        a_ps = 1'b0; a_latch;
        ok(att.att_qdb == 20, "with P/S low a latch takes the parallel pins");
        a_ps = 1'b1;
        a_vdd = 1'b0; #100; a_vdd = 1'b1; #1;
        ok(att.att_qdb == 127, "and after a power cycle it is 31.75 dB again");

        $display("unit: %0d checks, %0d passed", n_checks, n_passed);
        if (n_checks == n_passed && n_checks != 0) $display("UNIT PASS");
        else                                       $display("UNIT FAIL");
        $finish;
    end

    initial begin
        #50000000;
        $display("UNIT FAIL: timed out");
        $finish;
    end

endmodule
