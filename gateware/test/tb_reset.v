// Reset at every clock of a sweep's period: after it every line to the head is low on the very next clock and stays low, but for
// one word that puts the attenuator at 31.75 dB, sent when the synthesizer's flag is down; and every register reads as at power-on.
// The period is shortened to 2400 clocks so that every one of them can be tried. The head here is only what answers a trigger with
// a flag; LOCK stays high. (ai-pcb-design: "a reset that leaves one valid bit set"; "test the reset at every clock".)
`timescale 1ns/1ps
module tb_reset;
    parameter PERIOD = 2400, STEP = 1;
    reg clk = 0; always #10 clk = ~clk;
    reg rst = 1;
    reg bus_we = 0; reg [7:0] bus_addr = 0; reg [31:0] bus_wdata = 0; wire [31:0] bus_rdata;
    wire sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop;
    wire [1:0] tx_sel;
    reg ramp_flag = 0;
    head_ctrl dut (.clk(clk), .rst(rst), .bus_we(bus_we), .bus_addr(bus_addr), .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(1'b0), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(1'b1),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel),
        .sweep_tick(), .sweep_gate(), .sweep_pol(), .sweep_ok(), .sweeping(), .any_fault());

    always @(posedge ramp_trig) begin #2000 ramp_flag = 1; #24000 ramp_flag = 0; end      // 100 clocks after the trigger, for 1200

    integer fails = 0, k, words, sent, k0, k1;
    reg trace = 0;
    always @(ramp_trig or ramp_flag or pa_en or att_le or rst or tx_sel) if (trace)
        $display("%0d: rst %b trig %b flag %b pa %b att_le %b tx_sel %b state %0d", $time / 20000, rst, ramp_trig, ramp_flag, pa_en, att_le, tx_sel, dut.state);
    reg quiet = 0;                                                                        // from a reset until the host starts sweeps again
    reg [7:0] sh = 0; reg [6:0] att = 0;
    always @(posedge sck) begin
        sh <= {mosi, sh[7:1]};
        if (ramp_flag) begin fails = fails + 1; $display("FAIL k=%0d: a serial clock while the flag is high", k); end
    end
    always @(posedge att_le) begin att = sh[6:0]; words = words + 1; end
    always @(posedge clk) if (quiet && (pa_en || ramp_trig || cal_chop || tx_sel != 0 || pll_le === 1'bx)) begin
        fails = fails + 1; $display("FAIL k=%0d: after the reset PA_EN %b RAMP_TRIG %b CAL_CHOP %b TX_SEL %b", k, pa_en, ramp_trig, cal_chop, tx_sel);
    end

    task wr(input [7:0] a, input [31:0] d); begin @(negedge clk); bus_addr = a; bus_wdata = d; bus_we = 1; @(negedge clk); bus_we = 0; end endtask
    task expect(input [7:0] a, input [31:0] want);
        begin
            @(negedge clk); bus_addr = a; @(negedge clk); @(negedge clk);
            if (bus_rdata !== want) begin fails = fails + 1; $display("FAIL k=%0d: register %02h reads %08h, not %08h", k, a, bus_rdata, want); end
        end
    endtask

    initial begin
        repeat (4) @(negedge clk); rst = 0;
        repeat (400) @(negedge clk);
        sent = 0; k0 = 0; k1 = PERIOD;
        if ($value$plusargs("k0=%d", k0)) begin k1 = k0 + 1; trace = 1; end
        for (k = k0; k < k1; k = k + STEP) begin
            wr(8'h08, PERIOD); wr(8'h0C, 32); wr(8'h04, 32'h9B);                         // 8 dB; run, arm, H and V in turn
            quiet = 0;
            repeat (3) @(posedge ramp_trig);
            repeat (k) @(posedge clk);
            if (pa_en) sent = sent + 1;
            @(negedge clk); rst = 1; @(negedge clk); rst = 0;
            if (sck || mosi || pll_le || att_le || ramp_trig || pa_en || cal_chop || tx_sel != 0) begin
                fails = fails + 1; $display("FAIL k=%0d: a line is high on the clock after the reset", k);
            end
            quiet = 1; words = 0;
            repeat (5700) @(negedge clk);                                               // the flag is down by now, 82 us have passed, and the word has gone
            if (words != 1 || att != 127) begin fails = fails + 1; $display("FAIL k=%0d: %0d attenuator words after the reset, the last %0d", k, words, att); end
            expect(8'h04, 0); expect(8'h08, 55000); expect(8'h0C, 127); expect(8'h50, 32'h0000_3838); expect(8'h24, 0); expect(8'h28, 0); expect(8'h2C, 0);
            expect(8'h20, 32'h0012_7F81);                                               // at rest, attenuator known and at 31.75 dB, LOCK high
        end
        if (fails) $display("tb_reset: %0d FAILED", fails);
        else $display("tb_reset: all ok (%0d resets, one at every %0d clocks of the period; the amplifier was on at %0d of them)", PERIOD / STEP, STEP, sent);
        $finish;
    end
endmodule
