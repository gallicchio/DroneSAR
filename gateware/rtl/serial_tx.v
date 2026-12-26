// Bytes for the GNSS receiver (its settings, corrections from the base): 2048 waiting at most; `level` says how many wait. `div`: clocks a bit.
`timescale 1ns/1ps
`default_nettype none
module serial_tx (
    input  wire        clk, rst,
    input  wire        put,
    input  wire [7:0]  data,
    input  wire [15:0] div,
    output wire [11:0] level,
    output reg         tx
);
    reg [7:0]  mem [0:2047];
    reg [7:0]  q;
    reg [11:0] wp = 12'd0, rp = 12'd0;
    reg [15:0] cnt = 16'd0;
    reg [3:0]  b = 4'd0;
    reg [8:0]  sh;
    reg        rd = 1'b0;
    initial tx = 1'b1;
    assign level = wp - rp;
    always @(posedge clk) begin
        if (put && level != 12'd2048) mem[wp[10:0]] <= data;
        q <= mem[rp[10:0]];
        if (rst) begin wp <= 12'd0; rp <= 12'd0; b <= 4'd0; tx <= 1'b1; rd <= 1'b0; cnt <= 16'd0; end
        else begin
            if (put && level != 12'd2048) wp <= wp + 12'd1;
            rd <= 1'b0;
            if (cnt != 16'd0) cnt <= cnt - 16'd1;
            else if (b == 4'd0) begin
                tx <= 1'b1;
                if (level != 12'd0 && !rd) rd <= 1'b1;                                             // the memory's answer comes with rd
                if (rd) begin tx <= 1'b0; sh <= {1'b1, q}; b <= 4'd9; rp <= rp + 12'd1; cnt <= div - 16'd1; end
            end else begin tx <= sh[0]; sh <= {1'b1, sh[8:1]}; b <= b - 4'd1; cnt <= div - 16'd1; end
        end
    end
endmodule
`default_nettype wire
