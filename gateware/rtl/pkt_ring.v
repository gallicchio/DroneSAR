// Eight packets of up to 2048 bytes between two clocks: written 8 bytes at a time by whoever makes them, read a byte at a time by the Ethernet side.
// The writer looks at `room`, fills the slot in any order, and gives `commit`; from then on the slot is the reader's until `release`.
`timescale 1ns/1ps
`default_nettype none
module pkt_ring (
    input  wire        wclk, we,
    input  wire [7:0]  waddr,                   // in words of 8 bytes
    input  wire [63:0] wdata,                   // byte 0 of the packet is the lowest
    input  wire        commit,
    output wire        room,                    // the slot that is being written is free
    input  wire        rclk,
    output wire        avail,
    input  wire [10:0] raddr,                   // in bytes
    output reg  [7:0]  q,                       // three clocks after raddr
    input  wire        rel                      // the slot has been sent
);
    reg [3:0] wp, wg, rp, rg, rg1, rg2, wg1, wg2;
    initial begin wp = 0; wg = 0; rp = 0; rg = 0; rg1 = 0; rg2 = 0; wg1 = 0; wg2 = 0; end
    wire [3:0] wp1 = wp + 4'd1, rp1 = rp + 4'd1;
    always @(posedge wclk) begin
        rg1 <= rg; rg2 <= rg1;
        if (commit) begin wp <= wp1; wg <= wp1 ^ (wp1 >> 1); end
    end
    assign room = (wg != {~rg2[3:2], rg2[1:0]});
    always @(posedge rclk) begin
        wg1 <= wg; wg2 <= wg1;
        if (rel) begin rp <= rp1; rg <= rp1 ^ (rp1 >> 1); end
    end
    assign avail = (wg2 != rg);

    wire [63:0] lanes;
    genvar g;
    generate for (g = 0; g < 8; g = g + 1) begin : lane
        ram2k u (.wclk(wclk), .we(we), .waddr({wp[2:0], waddr}), .wdata(wdata[8*g +: 8]), .rclk(rclk), .raddr({rp[2:0], raddr[10:3]}), .q(lanes[8*g +: 8]));
    end endgenerate
    reg [2:0] s1, s2;
    always @(posedge rclk) begin s1 <= raddr[2:0]; s2 <= s1; q <= lanes[{s2, 3'd0} +: 8]; end
endmodule
`default_nettype wire
