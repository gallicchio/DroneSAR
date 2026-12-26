// A serial line that is only listened to, as records for the log: up to eight bytes each, with the time of the first one's start bit. A record goes when it is full or
// when the line has been quiet for three characters. `div`: clocks a bit.
`timescale 1ns/1ps
`default_nettype none
module serial_rec #(
    parameter [7:0] TYPE = 8'd4
) (
    input  wire         clk, rst,
    input  wire         rx,
    input  wire [15:0]  div,
    input  wire [63:0]  now,
    output reg          has,
    output reg  [127:0] rec,
    input  wire         took,
    output reg  [15:0]  bad                     // characters without a stop bit: the rate is wrong, or the line is dead
);
    reg [1:0]  s = 2'b11;
    reg [15:0] cnt = 16'd0;
    reg [3:0]  b = 4'd0;
    reg [7:0]  sh;
    reg [47:0] t0, t;
    reg [63:0] acc;
    reg [3:0]  n = 4'd0;
    reg [4:0]  quiet;                           // bits
    initial begin has = 1'b0; bad = 16'd0; end
    always @(posedge clk) begin
        s <= {s[0], rx};
        if (took) has <= 1'b0;
        if (rst) begin b <= 4'd0; n <= 4'd0; has <= 1'b0; cnt <= 16'd0; end
        else begin
            if (cnt != 16'd0) cnt <= cnt - 16'd1;
            if (b == 4'd0) begin
                if (!s[1]) begin b <= 4'd1; cnt <= {1'b0, div[15:1]}; t0 <= now[47:0]; end
                else if (cnt == 16'd0 && n != 4'd0) begin
                    cnt <= div - 16'd1; quiet <= quiet + 5'd1;
                    if (quiet == 5'd30) begin has <= 1'b1; rec <= {acc, t, 4'd0, n, TYPE}; n <= 4'd0; end
                end
            end else if (cnt == 16'd0) begin
                cnt <= div - 16'd1;
                if (b == 4'd1) b <= s[1] ? 4'd0 : 4'd2;
                else if (b != 4'd10) begin sh <= {s[1], sh[7:1]}; b <= b + 4'd1; end
                else begin
                    b <= 4'd0; quiet <= 5'd0;
                    if (!s[1]) begin bad <= bad + 16'd1; b <= 4'd11; end                         // wait for the line to rise
                    else begin
                        if (n == 4'd0) begin t <= t0; acc <= {56'd0, sh}; end else acc[{n[2:0], 3'd0} +: 8] <= sh;
                        if (n == 4'd7) begin has <= 1'b1; rec <= {sh, acc[55:0], t, 8'd8, TYPE}; n <= 4'd0; end else n <= n + 4'd1;
                    end
                end
            end
            if (b == 4'd11) begin cnt <= 16'd0; b <= s[1] ? 4'd0 : 4'd11; end
        end
    end
endmodule
`default_nettype wire
