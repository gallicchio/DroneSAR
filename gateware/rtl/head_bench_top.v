// The first head on a bench: head_ctrl behind a serial port, for any FPGA board that has the head's 50 MHz clock on a clock pin
// (the head's CLK jack, or CLKP/CLKN through an LVDS input), a clock of its own, one serial line each way, and eleven pins for
// loose leads to the head's header (docs/BRINGUP.md). No processor, no PLL, no memory.
//
// Everything but the watcher runs on the head's clock. While that clock is still (the head has no power, or its lead is off)
// every line to the head is held low, which is the head's own resting state, and the serial port does not answer: LED 0 blinks.
`timescale 1ns/1ps
`default_nettype none
module head_bench_top #(
    parameter CLKS_PER_BIT = 434,         // 115,200 baud
    parameter WATCH_HALF = 256            // clk_aux's cycles in 512 of the head's: 256 at 25 MHz
) (
    input  wire       clk50,              // the head's clock
    input  wire       clk_aux,            // the FPGA board's own (25 MHz, or say which with WATCH_HALF): only to see whether the head's is running
    input  wire       uart_rx,
    output wire       uart_tx,
    output wire       sck, mosi, pll_le, att_le,
    input  wire       miso,               // these three float until the synthesizer is programmed: pull them down at the pins
    output wire       ramp_trig,
    input  wire       ramp_flag, lock,
    output wire       pa_en, cal_chop,
    output wire [1:0] tx_sel,
    output wire       sweep_tick, sweep_gate, sweep_ok,
    output wire [1:0] sweep_pol,
    output wire       head_alive,
    output wire [3:0] led                 // 0: LOCK (blinking: no clock from the head)  1: sweeps running  2: the amplifier's line, stretched  3: a fault
);
    wire alive, rst;
    clk_watch #(.HALF_AUX(WATCH_HALF)) u_watch (.clk_aux(clk_aux), .clk50(clk50), .hold(1'b0), .alive(alive), .rst50(rst));
    assign head_alive = alive;

    wire        bus_we;
    wire [7:0]  bus_addr;
    wire [31:0] bus_wdata, bus_rdata;
    wire        sweeping, any_fault, tx_i;
    wire        sck_i, mosi_i, pll_le_i, att_le_i, ramp_trig_i, pa_en_i, cal_chop_i;
    wire [1:0]  tx_sel_i;
    uart_bridge #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_uart (.clk(clk50), .rst(rst), .rx(uart_rx), .tx(tx_i),
        .bus_we(bus_we), .bus_addr(bus_addr), .bus_wdata(bus_wdata), .bus_rdata(bus_rdata));
    head_ctrl u_ctrl (.clk(clk50), .rst(rst), .bus_we(bus_we), .bus_addr(bus_addr), .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .sck(sck_i), .mosi(mosi_i), .pll_le(pll_le_i), .att_le(att_le_i), .miso(miso), .ramp_trig(ramp_trig_i),
        .ramp_flag(ramp_flag), .lock(lock), .pa_en(pa_en_i), .cal_chop(cal_chop_i), .tx_sel(tx_sel_i),
        .sweep_tick(sweep_tick), .sweep_gate(sweep_gate), .sweep_pol(sweep_pol), .sweep_ok(sweep_ok),
        .sweeping(sweeping), .any_fault(any_fault));

    // the lines to the head, low while its clock is still; the serial line to the host, idle
    assign sck = sck_i & alive;             assign mosi = mosi_i & alive;
    assign pll_le = pll_le_i & alive;       assign att_le = att_le_i & alive;
    assign ramp_trig = ramp_trig_i & alive; assign pa_en = pa_en_i & alive;
    assign cal_chop = cal_chop_i & alive;   assign tx_sel = tx_sel_i & {2{alive}};
    assign uart_tx = tx_i | ~alive;

    // the amplifier's line is high for a millisecond in every 1.1: stretch it to a tenth of a second
    reg [22:0] seen = 23'd0;
    always @(posedge clk50) if (pa_en_i) seen <= 23'h7FFFFF; else if (seen != 0) seen <= seen - 23'd1;
    reg lock_q = 1'b0;
    always @(posedge clk50) lock_q <= lock;
    reg [23:0] beat = 24'd0;
    always @(posedge clk_aux) beat <= beat + 24'd1;
    assign led = alive ? {any_fault, seen != 0, sweeping, lock_q} : {3'b000, beat[23]};
endmodule
`default_nettype wire
