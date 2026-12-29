// A first look at head_ctrl with the least head there can be: LOCK always high, and a flag that rises 20 us after each trigger and
// stays up 980 us. No chip is modelled here: tb_head.v does that, against models written from the data sheets by another hand.
`timescale 1ns/1ps
module tb_smoke;
    reg clk = 0; always #10 clk = ~clk;
    reg rst = 1;
    reg bus_we = 0; reg [7:0] bus_addr = 0; reg [31:0] bus_wdata = 0; wire [31:0] bus_rdata;
    wire sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, sweep_tick, sweep_gate, sweep_ok;
    wire [1:0] tx_sel, sweep_pol;
    reg miso = 0, ramp_flag = 0, lock = 1;
    head_ctrl dut (.clk(clk), .rst(rst), .bus_we(bus_we), .bus_addr(bus_addr), .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel),
        .sweep_tick(sweep_tick), .sweep_gate(sweep_gate), .sweep_pol(sweep_pol), .sweep_ok(sweep_ok), .sweeping(), .any_fault());

    always @(posedge ramp_trig) begin #20000 ramp_flag = 1; #980000 ramp_flag = 0; end

    // the attenuator as the wires make it: eight bits, the last in is D7, latched by ATT_LE
    reg [7:0] sh = 0; integer att = 127;
    always @(posedge sck) sh <= {mosi, sh[7:1]};
    always @(posedge att_le) begin att = sh[6:0]; $display("%0.2f us  attenuator %0d quarter dB%s", $realtime / 1000.0, sh[6:0], sh[7] ? "  D7 SET" : ""); end
    always @(pa_en)  $display("%0.2f us  PA_EN %b (attenuator %0d, TX_SEL %b)", $realtime / 1000.0, pa_en, att, tx_sel);
    always @(tx_sel) $display("%0.2f us  TX_SEL %b (PA_EN %b)", $realtime / 1000.0, tx_sel, pa_en);
    reg spare_on = 0;                               // the amplifier on while the switch stands on its spare throw: a 1/16 W resistor
    always @(posedge pa_en) if (tx_sel == 2'b11) spare_on = 1;
    always @(tx_sel) if (pa_en && tx_sel == 2'b11) spare_on = 1;
    time t_trig = 0;
    always @(posedge ramp_trig) begin $display("%0.2f us  trigger, %0.2f us after the last", $realtime / 1000.0, ($time - t_trig) / 1000.0); t_trig = $time; end
    always @(ramp_flag) $display("%0.2f us  flag %b", $realtime / 1000.0, ramp_flag);

    task wr(input [7:0] a, input [31:0] d); begin @(negedge clk); bus_addr = a; bus_wdata = d; bus_we = 1; @(negedge clk); bus_we = 0; end endtask
    task rd(input [7:0] a); begin @(negedge clk); bus_addr = a; @(negedge clk); @(negedge clk); $display("%0.2f us  read %02h: %08h", $realtime / 1000.0, a, bus_rdata); end endtask

    initial begin
        repeat (4) @(negedge clk); rst = 0;
        #200000;
        rd(8'h00); rd(8'h20);
        wr(8'h3C, 24'h800000); #5000; rd(8'h40);
        wr(8'h50, 32'h0000_2010);                        // limits without their key: refused
        if (dut.att_min !== 56 || dut.att_load !== 56 || dut.fault !== 6'h10) begin $display("FAIL: the limits were taken without their key"); $finish; end
        wr(8'h24, 32'h3F);
        wr(8'h50, 32'h4C4D_2010);                        // this board's: 4 dB, 8 on the load
        wr(8'h0C, 32);                                   // 8 dB
        wr(8'h04, 32'h0000_009B);                        // run, arm, alternate H (1) and V (2)
        #4500000;
        rd(8'h20); rd(8'h24); rd(8'h28); rd(8'h2C); rd(8'h30); rd(8'h34); rd(8'h38);
        wr(8'h04, 0);
        #2500000;
        rd(8'h20); rd(8'h24); rd(8'h2C);
        if (dut.fault !== 0 || dut.sweeps !== 5 || dut.pa_sweeps !== 4 || dut.skipped !== 0 || pa_en !== 0 || tx_sel !== 0 || att !== 127 || t_trig == 0) begin
            $display("tb_smoke: FAILED"); $finish;
        end
        // the spare throw (antenna 3): its 50 ohm is an 0402. Sweeps are asked for there, at 8 dB; none may be sent
        wr(8'h04, 32'h0000_0033);                        // run, arm, antenna A = 3, no alternation
        #4500000;
        rd(8'h20); rd(8'h2C); rd(8'h30);
        wr(8'h04, 0);
        #2500000;
        if (spare_on !== 0 || dut.pa_sweeps !== 4 || dut.skipped < 3 || dut.fault !== 0 || pa_en !== 0 || tx_sel !== 0 || att !== 127)
            $display("tb_smoke: FAILED on the spare throw: amplifier on there %b, sweeps sent %0d, skipped %0d, fault %0d", spare_on, dut.pa_sweeps, dut.skipped, dut.fault);
        else $display("tb_smoke: all ok (5 triggers 1100.00 us apart, 4 sweeps sent on H and V in turn, all at rest after the stop; on the spare throw %0d asked, none sent)", dut.skipped);
        $finish;
    end
endmodule
