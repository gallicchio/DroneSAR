// Is the head's clock running?
//
// The controller runs on the head's own 50 MHz, and that clock stops when the head loses its supply. Logic without a clock does
// not fall back to anything: every output would stay where it was, PA_EN among them, into a head with no power, and would still be
// there when the power came back to a synthesizer that has forgotten its registers. So a second clock, the FPGA board's own, watches
// the first: `alive` falls when the head's clock has been still for TIMEOUT of our cycles, and the top level holds every line to
// the head low while it is down. When the clock comes back the controller is held in reset until it has run for GOOD half-periods
// of the slow square wave below (33,000 clocks, 0.66 ms); only then are the lines let go, all of them low, and the controller begins
// again as from power-on: with the attenuator's word and nothing else.
//
// The clocks are compared through a square wave of 1024 of the head's clocks and not edge by edge: two oscillators at 50 and
// 25 MHz, a few parts in a million apart, would show our sampler the same level for seconds at a time.
`timescale 1ns/1ps
`default_nettype none
module clk_watch #(
    parameter TIMEOUT = 4096,           // of our cycles; at least four half-periods of the square wave (10.24 us each) in any clock we are given
    parameter GOOD    = 64
) (
    input  wire clk_aux,                // the FPGA board's own clock, 2 to 100 MHz
    input  wire clk50,                  // the head's
    output reg  alive,                  // in clk_aux; changes only while the lines it gates are low or frozen
    output wire rst50                   // in clk50: the controller's reset
);
    reg [9:0] div = 10'd0;
    always @(posedge clk50) div <= div + 10'd1;

    reg [2:0]  s     = 3'd0;
    reg [15:0] quiet = 16'd0;
    reg [7:0]  good  = 8'd0;
    initial alive = 1'b0;
    always @(posedge clk_aux) begin
        s <= {s[1:0], div[9]};
        if (s[2] != s[1]) begin
            quiet <= 16'd0;
            if (good == GOOD) alive <= 1'b1; else good <= good + 8'd1;
        end else if (quiet == TIMEOUT - 1) begin
            alive <= 1'b0; good <= 8'd0;
        end else quiet <= quiet + 16'd1;
    end

    reg [1:0] r = 2'b11;
    always @(posedge clk50) r <= {r[0], ~alive};
    assign rst50 = r[1];
endmodule
`default_nettype wire
