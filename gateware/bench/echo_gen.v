// Echoes without a radar: up to four tones, I and Q, as the head would give them for four still or moving things at four distances. Each begins at every trigger with its
// own phase, and that phase moves by its own step from sweep to sweep, as an echo's does while the aircraft flies past. dsp/echo_model.py gives the same numbers.
//
// A target is four words: the step of its phase every clock (2^32: a turn), its phase at the first trigger, the phase's step from trigger to trigger, how often its strength
// of 8191 is halved (15: it is not there). `load` puts the first phases in place; after it, sweep 0 is the next one.
`timescale 1ns/1ps
`default_nettype none
module echo_gen (
    input  wire         clk,
    input  wire         tick, load,
    input  wire [511:0] words,                  // target 0 lowest: {shift, step, phase, inc}
    output reg  signed [13:0] i, q              // sample 0 four clocks after the tick
);
    wire signed [13:0] si [0:3], sq [0:3];
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : t
        wire [31:0] inc = words[128*g +: 32], ph0 = words[128*g+32 +: 32], step = words[128*g+64 +: 32];
        wire [3:0]  sh = words[128*g+96 +: 4];
        reg  [13:0] table_i [0:1023], table_q [0:1023];
        initial begin $readmemh("bench/sine1024.hex", table_i); $readmemh("bench/sine1024.hex", table_q); end
        reg [31:0]  first, p;
        reg signed [13:0] a, b, c, d;
        wire [9:0]  at_i = p[31:22] + 10'd256;
        always @(posedge clk) begin
            if (load) first <= ph0; else if (tick) first <= first + step;
            p <= tick ? first : p + inc;
            a <= table_i[at_i]; b <= table_q[p[31:22]];
            c <= (sh == 4'd15) ? 14'sd0 : a >>> sh; d <= (sh == 4'd15) ? 14'sd0 : b >>> sh;
        end
        assign si[g] = c, sq[g] = d;
    end endgenerate
    wire signed [15:0] ti = si[0] + si[1] + si[2] + si[3], tq = sq[0] + sq[1] + sq[2] + sq[3];
    function signed [13:0] cut(input signed [15:0] v); cut = (v > 16'sd8191) ? 14'sd8191 : (v < -16'sd8191) ? -14'sd8191 : v[13:0]; endfunction
    always @(posedge clk) begin i <= cut(ti); q <= cut(tq); end
endmodule
`default_nettype wire
