// One AD9251: two 14-bit converters on one set of 14 wires, channel A after its clock's rising edge and channel B after the falling one (data sheet, figure 3).
//
// The converter must be told to: output mode (0x14) interleaved, 1.8 V, twos complement: A1; and its own clock output moved to the middle of the data: 0x17 = 87 (4.48 ns), because
// data and clock leave it together, to 0.1 ns, and 5.5 ns before the next change is where this side wants to look. The host does that (dronesar_rec/digitizer.py).
//
// The words are caught on the converter's clock and handed to the head's. The two are one oscillator, a fixed time apart: 3 ns in the converter, 4.5 ns of the delay above, the wires.
// So a word that is new at 8 to 9 ns after an edge of clk50 is taken at the next one, 11 ns later; `fall` takes it half a period earlier, for a board whose times turn out otherwise.
// Always the same edge, and no counter between the two clocks: the delay through here is the same number of clocks after every start, for both receivers.
`timescale 1ns/1ps
`default_nettype none
module adc9251 (
    input  wire        dco,
    input  wire [13:0] d,
    input  wire        over,
    input  wire        clk50,
    input  wire        fall, swap,              // swap: channel B is I
    output reg  signed [13:0] i, q,
    output reg         over_i, over_q,
    output wire        beat                     // the converter's clock over 32, for whoever wants to know whether it runs
);
    wire [14:0] a, b;                           // a: at the rising edge
    genvar g;
    generate for (g = 0; g < 15; g = g + 1) begin : bits
        IDDRX1F c (.D(g == 14 ? over : d[g % 14]), .SCLK(dco), .RST(1'b0), .Q0(a[g]), .Q1(b[g]));
    end endgenerate
    reg [29:0] w, n, p;
    reg [4:0]  cnt = 5'd0;
    always @(posedge dco) begin w <= {b, a}; cnt <= cnt + 5'd1; end
    assign beat = cnt[4];
    always @(negedge clk50) n <= w;
    wire [29:0] v = fall ? n : p;
    always @(posedge clk50) begin
        p <= w;
        {over_q, q, over_i, i} <= swap ? {v[14:0], v[29:15]} : v;
    end
endmodule
`default_nettype wire
