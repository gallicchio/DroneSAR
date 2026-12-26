// The log: everything that happens beside the samples, as records of 16 bytes, up to 80 of them in a packet of the same size and header as a packet of samples (type 2).
//
//      0  type     1  how many of the data bytes count     2  clock count, 48 bits     8  eight bytes of data
//
// Each source holds its record until `took` says that it was written. A packet goes when it is full or 10 ms after its first record.
`timescale 1ns/1ps
`default_nettype none
module pkt_log #(
    parameter N = 8,
    parameter FLUSH = 500_000
) (
    input  wire             clk, rst, on,
    input  wire [63:0]      now,
    input  wire [N-1:0]     has,
    input  wire [128*N-1:0] rec,
    output reg  [N-1:0]     took,
    output reg              we, commit,
    output reg  [7:0]       waddr,
    output reg  [63:0]      wdata,
    input  wire             room,
    output reg  [31:0]      seq, dropped
);
    initial begin seq = 32'd0; dropped = 32'd0; we = 1'b0; commit = 1'b0; took = 0; end
    reg         open = 1'b0, take = 1'b0, lost = 1'b0, second = 1'b0, head = 1'b0;
    reg [6:0]   n;                              // records in the packet
    reg [3:0]   h;
    reg [18:0]  age;
    reg [63:0]  t_first, hold;
    reg [127:0] pick;
    reg         any;
    reg [N-1:0] which;
    integer     i;
    always @* begin
        pick = 128'd0; any = 1'b0; which = 0;
        for (i = N - 1; i >= 0; i = i - 1) if (has[i] && !took[i]) begin pick = rec[128*i +: 128]; any = 1'b1; which = 0; which[i] = 1'b1; end
    end
    always @(posedge clk) begin
        we <= 1'b0; commit <= 1'b0; took <= 0;
        if (rst) begin open <= 1'b0; second <= 1'b0; head <= 1'b0; end
        else if (head) begin
            h <= h + 4'd1; we <= take & (h < 4'd8); waddr <= {4'd0, h};
            case (h[2:0])
                3'd0: wdata <= {10'd0, lost, 5'd0, 16'd2, "1RSD"};
                3'd1: wdata <= {32'd0, seq};
                3'd2: wdata <= t_first;
                3'd4: wdata <= {32'd0, 9'd0, n, 16'd0};
                default: wdata <= 64'd0;
            endcase
            if (h == 4'd8) begin
                head <= 1'b0; open <= 1'b0; commit <= take; seq <= seq + 32'd1; lost <= ~take;
                if (!take) dropped <= dropped + 32'd1;
            end
        end else if (second) begin
            second <= 1'b0; we <= take; waddr <= {n, 1'b0} + 8'd9; wdata <= hold; n <= n + 7'd1;
            if (n == 7'd79) begin head <= 1'b1; h <= 4'd0; end
        end else if (any) begin
            took <= which; second <= on; hold <= pick[127:64];
            if (on) begin
                we <= open ? take : room; wdata <= pick[63:0];
                waddr <= open ? {n, 1'b0} + 8'd8 : 8'd8;
                if (!open) begin open <= 1'b1; take <= room; n <= 7'd0; t_first <= now; age <= 19'd0; end
            end
        end else if (open && age >= FLUSH) begin head <= 1'b1; h <= 4'd0; end
        if (open) age <= age + 19'd1;
        if (!on && open && !head) begin head <= 1'b1; h <= 4'd0; second <= 1'b0; end                  // switched off: what is there still goes
    end
endmodule
`default_nettype wire
