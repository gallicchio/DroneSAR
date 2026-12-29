// The digitizer's core (rtl/core.v) with the models of the head, a motion sensor, and what a GNSS receiver and an autopilot send; the host is Python behind the
// Ethernet cable (wire_pipe.v). The converters play build/echo_in.hex, one line a clock from each trigger on: {q2, i2, q1, i1}, 14 bits each.
//      X 1 b  the head's supply      X 2 n  its clock stands still for n ns      X 3 c  a byte from the GNSS receiver      X 4 0  a second's pulse: the clock count then
//      X 5 n  broken rules at the head, all (0) or rule n      X 6 c  a character on the serial line     X 7 0  the next one that came back, or 0      X 8 0  the motion sensor's wires moved in a sweep
//      X 9 c  a byte from the autopilot     X 10 0  the lines to the head as they are now      X 11 0  sets of numbers from the motion sensor      X 12 n  over-range on channel n (15: none)
//      X 13 b  switching clocks: hold       X 14 0  a byte the GNSS receiver got, or 256
`timescale 1ns/1ps
module tb_core;
    reg clk = 0, clk125 = 0, rst_n = 0;
    always #20.003 clk = ~clk;
    always #4 clk125 = ~clk125;
    initial #500 rst_n = 1;
    wire rxc, rx_ctl, txc, tx_ctl;
    wire [3:0] rxd, txd;
    wire_pipe w (.txc(txc), .tx_ctl(tx_ctl), .txd(txd), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .rst_n(rst_n));

    reg power = 0, still = 0, hold = 0;
    initial #1000 power = 1;
    wire h50, sck, mosi, pll_le, att_le, miso, ramp_trig, ramp_flag, lock, pa_en, cal_chop;
    wire [1:0] tx_sel;
    head_model head (.clk50(h50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig),
        .ramp_flag(ramp_flag), .lock(lock), .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .power(power));
    pulldown (miso); pulldown (ramp_flag); pulldown (lock);
    wire clk50 = h50 & ~still & power;

    reg [55:0] echo [0:65535];
    reg [15:0] at = 0;
    reg [55:0] now4 = 0;
    reg [3:0]  over = 0;
    initial $readmemh("build/echo_in.hex", echo);
    wire tick, sweeping, streaming, any_fault, alive, rst50;
    reg  tick_d = 0;
    // sample 0 stands at the converters' outputs in the clock after the trigger, where the core begins to look
    always @(posedge clk50) begin at <= tick ? 16'd0 : (at == 16'hFFFF) ? at : at + 16'd1; end
    always @* now4 = echo[at];

    reg uart_rx = 1, gnss_rx = 1, ap_rx = 1, pps = 0;
    wire uart_tx, gnss_tx, gnss_mark, isck, isdi, ics, isdo, iint, ext_req, ext_we;
    wire [7:0] ext_addr;
    wire [31:0] ext_wdata, adc_cfg;
    reg ext_ack = 0;
    reg [31:0] ext_mem [0:255], ext_q = 0;
    always @(posedge clk) begin ext_ack <= ext_req; if (ext_req) begin ext_q <= ext_mem[ext_addr]; if (ext_we) ext_mem[ext_addr] <= ext_wdata; end end
    ism330_model imu (.sck(isck), .sdi(isdi), .cs_n(ics), .sdo(isdo), .int1(iint), .flag(ramp_flag));
    core #(.VERSION(32'h20261225), .CLKS_PER_BIT(8), .WATCH_GOOD(4), .SECOND(25_000), .LOG_FLUSH(20_000)) dut (.clk(clk), .clk125(clk125), .clk50(clk50), .hold(hold), .head_ok(power),
        .alive(alive), .rst50(rst50), .my_mac(48'h02_44_53_41_52_01), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .txc(txc), .tx_ctl(tx_ctl), .txd(txd),
        .uart_rx(uart_rx), .uart_tx(uart_tx), .ext_req(ext_req), .ext_we(ext_we), .ext_addr(ext_addr), .ext_wdata(ext_wdata), .ext_ack(ext_ack), .ext_err(1'b0), .ext_rdat(ext_q),
        .i1(now4[13:0]), .q1(now4[27:14]), .i2(now4[41:28]), .q2(now4[55:42]), .over(over), .adc_cfg(adc_cfg),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .ramp_trig(ramp_trig), .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel),
        .miso(miso), .ramp_flag(ramp_flag), .lock(lock), .sweeping(sweeping), .sweep_tick(tick),
        .gnss_rx(gnss_rx), .pps(pps), .ap_rx(ap_rx), .gnss_tx(gnss_tx), .gnss_mark(gnss_mark),
        .imu_sck(isck), .imu_sdi(isdi), .imu_cs_n(ics), .imu_sdo(isdo), .imu_int1(iint), .streaming(streaming), .any_fault(any_fault));

    // characters from the design's serial line, and what the GNSS receiver hears
    reg [7:0] chars [0:255], gch [0:255];
    integer cw = 0, cr = 0, gw = 0, gr = 0;
    reg [7:0] rxb, grb;
    localparam real BIT = 8 * 40.006, GBIT = 100 * 20.0;
    always @(negedge uart_tx) begin : back
        integer b;
        #(BIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin rxb[b] = uart_tx; #(BIT); end
        chars[cw % 256] = rxb; cw = cw + 1;
    end
    always @(negedge gnss_tx) begin : gback
        integer b;
        #(GBIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin grb[b] = gnss_tx; #(GBIT); end
        gch[gw % 256] = grb; gw = gw + 1;
    end
    integer k;
    reg [31:0] arg;
    always @(w.x) begin
        arg = w.xb; w.xr = 0;
        case (w.xa)
            1: power = arg[0];
            2: begin still = 1; #(arg); @(negedge h50); still = 0; end
            3: begin gnss_rx = 0; #(GBIT); for (k = 0; k < 8; k = k + 1) begin gnss_rx = arg[k]; #(GBIT); end gnss_rx = 1; #(GBIT); end
            4: begin @(negedge clk50); pps = 1; w.xr = dut.now[31:0]; #5000 pps = 0; end
            5: w.xr = (arg == 0) ? head.n_viol : head.viol[arg];
            6: begin uart_rx = 0; #(BIT); for (k = 0; k < 8; k = k + 1) begin uart_rx = arg[k]; #(BIT); end uart_rx = 1; #(BIT); end
            7: if (cr != cw) begin w.xr = chars[cr % 256]; cr = cr + 1; end
            8: w.xr = imu.noisy;
            9: begin ap_rx = 0; #(GBIT); for (k = 0; k < 8; k = k + 1) begin ap_rx = arg[k]; #(GBIT); end ap_rx = 1; #(GBIT); end
            10: w.xr = {alive, sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx_sel};
            11: w.xr = imu.n;
            12: over = (arg == 15) ? 4'd0 : 4'd1 << arg[1:0];
            13: hold = arg[0];
            14: if (gr != gw) begin w.xr = gch[gr % 256]; gr = gr + 1; end else w.xr = 256;
            15: imu.aim = arg[0];
            default: ;
        endcase
        -> w.xdone;
    end
endmodule
