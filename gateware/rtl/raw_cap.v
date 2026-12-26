// 1920 consecutive samples of all four channels at 50 MS/s, given out again one every 15 clocks, as the down-converters give theirs: 12 packets. For looking at the
// converters' whole band, at their test patterns, and at what the down-converters throw away. One capture for each `start` that finds it idle.
// Each channel: the 14 bits at the top of 16, bit 0 its over-range mark.
`timescale 1ns/1ps
`default_nettype none
module raw_cap #(
    parameter N = 1920
) (
    input  wire        clk, rst, start,
    input  wire [13:0] i1, q1, i2, q2,
    input  wire [3:0]  over,
    output reg         valid, first,
    output reg  [63:0] data
);
    reg [63:0] mem [0:2047];
    reg [63:0] q;
    reg [10:0] wa = 11'd0, ra = 11'd0;
    reg        filling = 1'b0, giving = 1'b0;
    reg [3:0]  d;
    initial valid = 1'b0;
    wire       in = filling | (start & ~giving);
    wire [10:0] wa_now = filling ? wa : 11'd0;
    always @(posedge clk) begin
        if (in) mem[wa_now] <= {q2, 1'b0, over[3], i2, 1'b0, over[2], q1, 1'b0, over[1], i1, 1'b0, over[0]};
        q <= mem[ra];
        valid <= 1'b0; first <= 1'b0;
        if (rst) begin filling <= 1'b0; giving <= 1'b0; end
        else if (in) begin
            filling <= (wa_now != N - 1); wa <= wa_now + 11'd1;
            if (wa_now == N - 1) begin giving <= 1'b1; ra <= 11'd0; d <= 4'd0; end
        end else if (giving) begin
            d <= (d == 4'd14) ? 4'd0 : d + 4'd1;
            if (d == 4'd14) begin
                valid <= 1'b1; first <= (ra == 11'd0); data <= q; ra <= ra + 11'd1;
                if (ra == N - 1) giving <= 1'b0;
            end
        end
    end
endmodule
`default_nettype wire
