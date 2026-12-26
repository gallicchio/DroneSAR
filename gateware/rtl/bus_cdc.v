// The bus from the board's own clock to the head's 50 MHz and back. `s_we` lasts one clock; an answer is taken four clocks after the address.
//
// The head's clock may stop at any moment. Then the answer is an error, at once if the watcher already knows, else after 10 us; and what was on its way when the
// clock stopped is not carried out when it comes back, because the far side is in reset by then (clk_watch.v holds it there for 0.66 ms).
`timescale 1ns/1ps
`default_nettype none
module bus_cdc (
    input  wire        clk,
    input  wire        alive,
    input  wire        req, we,
    input  wire [15:0] addr,
    input  wire [31:0] wdata,
    output reg         ack, err,
    output reg  [31:0] rdat,
    input  wire        clk50, rst50,
    output reg         s_we,
    output wire        s_go,                    // a new access: s_addr is new in this clock
    output reg  [15:0] s_addr,
    output reg  [31:0] s_wdata,
    input  wire [31:0] s_rdata
);
    reg        t = 1'b0, a1 = 1'b0, a2 = 1'b0, back = 1'b0, busy = 1'b0, h_we;
    reg [15:0] h_addr;
    reg [31:0] h_wdata, q;
    reg [7:0]  wt;
    initial begin ack = 1'b0; err = 1'b0; end
    always @(posedge clk) begin
        ack <= 1'b0; err <= 1'b0; a1 <= back; a2 <= a1;
        if (req) begin
            if (!alive || a2 != t || busy) begin ack <= 1'b1; err <= 1'b1; end      // no clock, or an older word is still stuck there
            else begin t <= ~t; h_we <= we; h_addr <= addr; h_wdata <= wdata; busy <= 1'b1; wt <= 8'd255; end
        end else if (busy) begin
            wt <= wt - 8'd1;
            if (a2 == t) begin ack <= 1'b1; rdat <= q; busy <= 1'b0; end
            else if (wt == 8'd0) begin ack <= 1'b1; err <= 1'b1; busy <= 1'b0; end
        end
    end
    reg t1 = 1'b0, t2 = 1'b0, t3 = 1'b0;
    reg [2:0] go = 3'd0;
    initial s_we = 1'b0;
    assign s_go = go[0];
    always @(posedge clk50) begin
        t1 <= t; t2 <= t1; t3 <= t2; s_we <= 1'b0;
        go <= {go[1:0], t2 != t3};
        if (t2 != t3) begin s_we <= h_we & ~rst50; s_addr <= h_addr; s_wdata <= h_wdata; end
        if (go[2]) begin q <= s_rdata; back <= t2; end
    end
endmodule
`default_nettype wire
