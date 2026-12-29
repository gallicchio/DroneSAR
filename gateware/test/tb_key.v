// The carrier that stands still (head_ctrl's KEY): for a call sign in Morse and for the bench. What is watched all the time:
//   - PA_EN changes only with the attenuator at 31.75 dB, and not within 1 us of its last change;
//   - with PA_EN high the attenuator moves by one quarter decibel at a time, not sooner than 40 us after the last, and never under the limit;
//   - the transmit switch moves only with PA_EN low, not twice within 40 us, and never to the spare throw;
//   - PA_EN is low at once, without waiting for a clock, when LOCK falls under a carrier; no carrier lasts longer than asked.
// Then what is asked for and what is refused, one by one, and a reset at many moments. No chip is modelled: test_sim.py does that.
`timescale 1ns/1ps
module tb_key;
    reg clk = 0; always #10 clk = ~clk;
    reg rst = 1;
    reg bus_we = 0; reg [7:0] bus_addr = 0; reg [31:0] bus_wdata = 0; wire [31:0] bus_rdata;
    wire sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop;
    wire [1:0] tx_sel;
    reg ramp_flag = 0, lock = 1;
    head_ctrl dut (.clk(clk), .rst(rst), .bus_we(bus_we), .bus_addr(bus_addr), .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(1'b0), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel),
        .sweep_tick(), .sweep_gate(), .sweep_pol(), .sweep_ok(), .sweeping(), .any_fault());
    always @(posedge ramp_trig) begin #20000 ramp_flag = 1; #980000 ramp_flag = 0; end

    integer fails = 0;
    task bad(input [8*70-1:0] what); begin fails = fails + 1; $display("FAIL %0.2f us: %0s", $realtime / 1000.0, what); if (fails == 12) $finish; end endtask

    reg [7:0] sh = 0; integer att = 127, last = 127, least = 127, limit = 56, steps = 0;
    realtime t_att = -1e6, t_sel = -1e6, t_on = 0, len = 0;
    reg resetting = 0;                                                         // a reset is allowed to do what nothing else may
    always @(posedge sck) sh <= {mosi, sh[7:1]};
    always @(posedge att_le) begin
        last = att; att = sh[6:0];
        if (pa_en && dut.state == 13) begin                                    // under a carrier
            steps = steps + 1;
            if (att - last != 1 && last - att != 1) bad("the attenuator jumped");
            if (att < limit) bad("less attenuation than the limit");
            if ($realtime - t_att < 40000) bad("two attenuator words within 40 us");
            if (att < least) least = att;
        end
        t_att = $realtime;
    end
    always @(pa_en) if ($realtime > 0) begin
        if (pa_en) t_on = $realtime; else len = $realtime - t_on;
        if (lock && !resetting && (att != 127 || $realtime - t_att < 1000)) bad("PA_EN changed with a signal at the amplifier's input");
    end
    always @(tx_sel) if ($realtime > 0 && !resetting) begin
        if (pa_en) bad("the switch moved under the amplifier");
        if (tx_sel == 3) bad("the spare throw");
        if ($realtime - t_sel < 40000) bad("the switch moved twice within 40 us");
        t_sel = $realtime;
    end

    task wr(input [7:0] a, input [31:0] d); begin @(negedge clk); bus_addr = a; bus_wdata = d; bus_we = 1; @(negedge clk); bus_we = 0; end endtask
    reg [31:0] v;
    task rd(input [7:0] a); begin @(negedge clk); bus_addr = a; @(negedge clk); @(negedge clk); v = bus_rdata; end endtask
    function [31:0] key(input [1:0] ant, input [13:0] n); key = {16'h4B45, ant, n}; endfunction
    // a write that must be refused: fault 4, and nothing comes on
    task refused(input [31:0] d, input [8*70-1:0] what);
        begin
            wr(8'h54, d); rd(8'h24);
            if (!v[4]) bad(what);
            wr(8'h24, 32'h3F);
            #100000; if (pa_en && dut.state == 13 && !dut.key_on) bad(what);
        end
    endtask
    task rest;                                                                 // until the carrier has come home
        integer n;
        begin
            n = 0; rd(8'h54);
            while (v[15] && n < 40000) begin #2000; rd(8'h54); n = n + 1; end
            if (v[15] || pa_en) bad("the carrier did not end");
        end
    endtask

    integer k;
    initial begin
        repeat (4) @(negedge clk); rst = 0; #200000;
        // 1: into H at 20 dB for 10 ms: 47 steps down, a while there, 47 up
        wr(8'h0C, 80); steps = 0; least = 127; wr(8'h54, key(1, 488));
        #5000000; if (att != 80 || !pa_en || tx_sel != 1) bad("not at 20 dB on H after 5 ms");
        rest;
        if (steps != 94 || least != 80) bad("not 47 quarter decibels down and 47 up");
        if (len < 11.8e6 || len > 12.2e6) bad("the carrier's length is not what was asked, and the way home");
        #100000; if (tx_sel != 0) bad("the switch did not go back to the load");
        // 2: less than the limit asked: 14 dB is where it stops, and with this board's limits at 4, on the load at 8
        wr(8'h0C, 0); least = 127; wr(8'h54, key(2, 400)); #7000000; if (att != 56) bad("not at the limit after a reset"); rest;
        limit = 16; wr(8'h50, 32'h4C4D_2010); #1000;
        wr(8'h54, key(2, 400)); #7000000; if (att != 16) bad("not at this board's limit"); rest;
        limit = 32; #100000; wr(8'h54, key(0, 400)); #7000000; if (att != 32) bad("not at the load's limit"); rest; limit = 16;
        // 3: a second word lengthens it; another antenna, the spare throw, a word without the key, a serial word, the limits are refused
        wr(8'h0C, 100); #100000; wr(8'h54, key(1, 100)); #1500000; wr(8'h54, key(1, 200));
        refused(key(2, 100), "another antenna under a carrier was not refused");
        refused(32'h0000_4064, "a write without the key was not refused");
        wr(8'h50, 32'h4C4D_2010); rd(8'h24); if (!v[4]) bad("the limits were taken under a carrier"); wr(8'h24, 32'h3F);
        wr(8'h3C, 24'h800000); rd(8'h24); if (!v[5]) bad("a serial word was taken under a carrier"); wr(8'h24, 32'h3F);
        #2000000; if (!pa_en || tx_sel != 1) bad("it was not lengthened");
        rest; if (len < 5.5e6 || len > 7.0e6) bad("the lengthened carrier's length");
        refused(key(3, 100), "the spare throw was not refused");
        // 4: two dots as close as they can come
        wr(8'h54, key(1, 1)); rest; wr(8'h54, key(2, 1)); rest; wr(8'h54, key(1, 1)); rest; #100000;
        // 5: a write of CTRL ends it, slowly
        wr(8'h54, key(1, 4000)); #3000000; wr(8'h04, 0); #1400000; if (pa_en) bad("CTRL = 0 did not end the carrier");
        // 6: not while sweeps run, not with a fault standing, not without LOCK
        wr(8'h04, 32'h1); #100000; refused(key(1, 100), "a carrier while sweeps run was not refused"); wr(8'h04, 0); #2500000;
        wr(8'h50, 0); wr(8'h54, key(1, 100)); #200000; if (pa_en) bad("a carrier with a fault standing"); wr(8'h24, 32'h3F);
        lock = 0; #10000; refused(key(1, 100), "a carrier without LOCK was not refused"); lock = 1; #10000;
        // 7: LOCK falls under it: off at once, a fault, and then the attenuator back at 31.75 dB and the switch on the load
        for (k = 0; k < 40; k = k + 1) begin
            wr(8'h54, key(1, 200)); #(45000 + k * 41003.0); #7.3;
            if (!pa_en) bad("no carrier to take away");
            lock = 0; #1; if (pa_en) bad("PA_EN did not fall with LOCK"); #3000; lock = 1;
            #200000; rd(8'h24); if (!v[0] || pa_en || att != 127 || tx_sel != 0 || dut.key_on) bad("not at rest after LOCK fell");
            wr(8'h24, 32'h3F);
        end
        // 8: a sweep's flag under a carrier means that the synthesizer is not standing still: off at once, whatever is at its input
        wr(8'h54, key(1, 200)); #2000000; resetting = 1; ramp_flag = 1; #100; if (pa_en) bad("a carrier went on under a sweep"); #5000; ramp_flag = 0; #200000; resetting = 0; t_sel = -1e6;
        rd(8'h24); if (!v[2]) bad("the flag under a carrier was not named"); wr(8'h24, 32'h3F);
        // 9: a reset at many moments: every line low on the next clock, the attenuator at 31.75 dB again, and no carrier comes back
        for (k = 0; k < 60; k = k + 1) begin
            wr(8'h0C, 111); wr(8'h54, key(1, 20)); #(k * 25013.0);
            @(negedge clk); resetting = 1; rst = 1; @(negedge clk); rst = 0;
            if (pa_en || sck || mosi || pll_le || att_le || tx_sel != 0) bad("a line is high after the reset");
            #150000; if (pa_en || att != 127 || dut.key_on || dut.key_left != 0) bad("not at rest after the reset"); resetting = 0; t_sel = -1e6;
        end
        // 10: and sweeps after all that
        wr(8'h04, 32'h13); #3500000; rd(8'h2C); if (v < 2) bad("no sweeps afterwards"); wr(8'h04, 0); #2500000;
        rd(8'h24); if (v != 0 || pa_en) bad("a fault, or the amplifier on, at the end");
        if (fails == 0) $display("tb_key: all ok (a carrier walks to its setting and home, a quarter decibel each 41 us; limits, refusals, LOCK, 60 resets)");
        else $display("tb_key: %0d FAILED", fails);
        $finish;
    end
endmodule
