// One receiver's down-converter: I + jQ at 50 MS/s in, the echoes' side of the spectrum out at 3.333 MS/s, 16 + 16 bits.
// What each step is for, and its response, are said and computed in ../dsp/ddc_design.py, which has the same arithmetic bit for bit.
//
//   times e^(-+j 2 pi n / 30)  ->  CIC of order 5, one in 5 kept  ->  90 symmetric taps, one in 3 kept  ->  rounded, clipped
//
// `start` comes with the sweep's first sample. Everything begins anew there, as if only zeros had come before, so a sweep's numbers depend on
// that sweep alone and sample k is always the same moment after the trigger: input sample 15 k - 218.5.
//
// Multipliers: 4 in the mixer, 6 in the filter. The filter has 15 clocks for each result and 45 pairs of equal taps, so three multipliers a
// channel. Taps k = 3 j + m go to multiplier m, for j = 0 to 14. Since one sample in three gives a result, the sample that tap k wants lies in
// the bank numbered by its place modulo 3, and that is the same bank for every j: three small memories, each read at two places, do it all.
`timescale 1ns/1ps
`default_nettype none
module ddc (
    input  wire               clk,
    input  wire               start,        // this clock's sample is number 0
    input  wire               up,           // 1: the echoes stand below zero (turn the other way)
    input  wire signed [13:0] in_i, in_q,
    output reg                mid_valid,    // the CIC's output, 10 MS/s: for the power sums
    output reg                mid_first,    // with the sweep's first
    output reg  signed [16:0] mid_i, mid_q,
    output reg                out_valid,    // one clock in 15
    output reg                out_first,    // with sample 0
    output reg  signed [15:0] out_i, out_q,
    output reg                out_clip      // with out_valid: this sample was cut to 16 bits
);
`include "ddc_coef.vh"

    // ---------------------------------------------------------------- the mixer
    reg [4:0]         n;
    reg               s0, s1, s2, s3;
    reg signed [13:0] i0, q0, i1, q1;
    reg signed [15:0] co, si;
    reg signed [29:0] p_ic, p_qs, p_qc, p_is;
    reg signed [17:0] x_i, x_q;
    reg               up1, up2;
    wire signed [30:0] sum_i = up2 ? p_ic - p_qs : p_ic + p_qs;
    wire signed [30:0] sum_q = up2 ? p_qc + p_is : p_qc - p_is;
    wire signed [30:0] rnd_i = (sum_i + 31'sd2048) >>> 12;
    wire signed [30:0] rnd_q = (sum_q + 31'sd2048) >>> 12;
    always @(posedge clk) begin
        s0 <= start; i0 <= in_i; q0 <= in_q;
        n  <= start ? 5'd0 : (n == 5'd29) ? 5'd0 : n + 5'd1;
        s1 <= s0; i1 <= i0; q1 <= q0; co <= ddc_cos(n); si <= ddc_sin(n); up1 <= up;
        s2 <= s1; up2 <= up1;
        p_ic <= i1 * co; p_qs <= q1 * si; p_qc <= q1 * co; p_is <= i1 * si;
        s3 <= s2; x_i <= rnd_i[17:0]; x_q <= rnd_q[17:0];
    end

    // ---------------------------------------------------------------- the CIC: sums at 50 MS/s, differences at 10
    // The numbers wrap around in 30 bits, and it does not matter: the differences wrap back.
    reg signed [29:0] ai [1:5], aq [1:5];
    reg [5:1]         as;
    integer           ka, kc, kf;
    always @(posedge clk) begin
        ai[1] <= s3 ? {{12{x_i[17]}}, x_i} : ai[1] + {{12{x_i[17]}}, x_i};
        aq[1] <= s3 ? {{12{x_q[17]}}, x_q} : aq[1] + {{12{x_q[17]}}, x_q};
        for (ka = 2; ka <= 5; ka = ka + 1) begin
            ai[ka] <= as[ka-1] ? ai[ka-1] : ai[ka] + ai[ka-1];
            aq[ka] <= as[ka-1] ? aq[ka-1] : aq[ka] + aq[ka-1];
        end
        as <= {as[4:1], s3};
    end
    reg [2:0]  d5;
    reg        first;
    wire [2:0] d5_now = as[5] ? 3'd0 : d5;              // which of five the sums' output is
    reg [6:0]  cv, cf;
    reg signed [29:0] ci [0:5], cq [0:5], zi [1:5], zq [1:5];
    always @(posedge clk) begin
        d5 <= (d5_now == 3'd4) ? 3'd0 : d5_now + 3'd1;
        if (as[5]) first <= 1'b1; else if (d5_now == 3'd4) first <= 1'b0;
        cv[0] <= (d5_now == 3'd4); cf[0] <= first; ci[0] <= ai[5]; cq[0] <= aq[5];
        for (kc = 1; kc <= 5; kc = kc + 1) begin
            cv[kc] <= cv[kc-1]; cf[kc] <= cf[kc-1];
            if (cv[kc-1]) begin
                ci[kc] <= cf[kc-1] ? ci[kc-1] : ci[kc-1] - zi[kc]; zi[kc] <= ci[kc-1];
                cq[kc] <= cf[kc-1] ? cq[kc-1] : cq[kc-1] - zq[kc]; zq[kc] <= cq[kc-1];
            end
        end
        cv[6] <= 1'b0; cf[6] <= 1'b0;
    end
    wire signed [29:0] mr_i = (ci[5] + 30'sd4096) >>> 13;
    wire signed [29:0] mr_q = (cq[5] + 30'sd4096) >>> 13;
    always @(posedge clk) begin mid_valid <= cv[5]; mid_first <= cf[5]; mid_i <= mr_i[16:0]; mid_q <= mr_q[16:0]; end

    // ---------------------------------------------------------------- the 90 taps
    reg [1:0]  bank;                                    // the place of the coming sample modulo 3
    reg [4:0]  addr;                                    // and divided by 3, modulo 32
    reg [4:0]  have;                                    // the same, stopping at 31: how far back there is anything
    wire [1:0] bank_now = mid_first ? 2'd0 : bank;
    wire [4:0] addr_now = mid_first ? 5'd0 : addr;
    wire [4:0] have_now = mid_first ? 5'd0 : have;
    reg [33:0] mem0 [0:31], mem1 [0:31], mem2 [0:31];
    always @(posedge clk) if (mid_valid) begin
        if (bank_now == 2'd0) mem0[addr_now] <= {mid_i, mid_q};
        if (bank_now == 2'd1) mem1[addr_now] <= {mid_i, mid_q};
        if (bank_now == 2'd2) mem2[addr_now] <= {mid_i, mid_q};
        bank <= (bank_now == 2'd2) ? 2'd0 : bank_now + 2'd1;
        addr <= (bank_now == 2'd2) ? addr_now + 5'd1 : addr_now;
        have <= (bank_now == 2'd2 && have_now != 5'd31) ? have_now + 5'd1 : have_now;
    end

    reg [3:0]  j;                                       // the step, 0 to 14; 15: idle
    reg [4:0]  a, ah;
    reg        lead;                                    // this result is the sweep's first
    wire [4:0] ra = a - {1'b0, j};                      // the nearer sample of each pair
    wire [4:0] rb = a - 5'd29 + {1'b0, j};              // and the farther
    wire       oka = {1'b0, j} <= ah;
    wire       okb = {1'b0, ah} + {2'b0, j} >= 6'd29;
    // bank 2 - m holds the nearer sample for multiplier m, bank m the farther
    reg  signed [16:0] ni [0:2], nq [0:2], fi [0:2], fq [0:2];
    reg  signed [17:0] ta [0:2], tb [0:2], pi [0:2], pq [0:2];
    reg  signed [35:0] mi [0:2], mq [0:2];
    reg  signed [37:0] ti, tq;
    reg  signed [41:0] acc_i, acc_q;
    reg  [5:0]         go, z, ld;                       // valid, last step and lead, going along the pipeline
    wire [5:0]         k0 = {2'b00, j} + {1'b0, j, 1'b0};
    wire signed [41:0] r_i = (acc_i + (42'sd1 <<< (DDC_SHIFT - 1))) >>> DDC_SHIFT;
    wire signed [41:0] r_q = (acc_q + (42'sd1 <<< (DDC_SHIFT - 1))) >>> DDC_SHIFT;
    function clips(input signed [41:0] v); clips = (v > 42'sd32767) | (v < -42'sd32768); endfunction
    function signed [15:0] cut(input signed [41:0] v); cut = (v > 42'sd32767) ? 16'h7FFF : (v < -42'sd32768) ? 16'h8000 : v[15:0]; endfunction
    initial j = 4'd15;
    always @(posedge clk) begin
        if (mid_valid && bank_now == 2'd2) begin j <= 4'd0; a <= addr_now; ah <= have_now; lead <= (have_now == 5'd0); end
        else if (j != 4'd15) j <= j + 4'd1;
        // 1: the six samples and the three taps
        {ni[0], nq[0]} <= oka ? mem2[ra] : 34'd0;  {fi[0], fq[0]} <= okb ? mem0[rb] : 34'd0;
        {ni[1], nq[1]} <= oka ? mem1[ra] : 34'd0;  {fi[1], fq[1]} <= okb ? mem1[rb] : 34'd0;
        {ni[2], nq[2]} <= oka ? mem0[ra] : 34'd0;  {fi[2], fq[2]} <= okb ? mem2[rb] : 34'd0;
        go[1] <= (j != 4'd15); z[1] <= (j == 4'd14); ld[1] <= lead;
        for (kf = 0; kf < 3; kf = kf + 1) begin
            ta[kf] <= ddc_tap(k0 + kf[5:0]);
            // 2: the two samples of a pair have the same tap, so they are added first
            pi[kf] <= ni[kf] + fi[kf]; pq[kf] <= nq[kf] + fq[kf]; tb[kf] <= ta[kf];
            // 3: the products
            mi[kf] <= pi[kf] * tb[kf]; mq[kf] <= pq[kf] * tb[kf];
        end
        // 4: three products together; 5: fifteen of those
        ti <= mi[0] + mi[1] + mi[2]; tq <= mq[0] + mq[1] + mq[2];
        go[4:2] <= go[3:1]; z[5:2] <= z[4:1]; ld[5:2] <= ld[4:1];
        go[5] <= go[4] & ~z[4];                         // go[5]: the sum has something in it that belongs to the same result
        if (go[4]) begin
            acc_i <= (go[5] ? acc_i : 42'sd0) + {{4{ti[37]}}, ti};
            acc_q <= (go[5] ? acc_q : 42'sd0) + {{4{tq[37]}}, tq};
        end
        // 6: rounded and cut
        out_valid <= z[5];
        out_first <= z[5] & ld[5];
        if (z[5]) begin out_i <= cut(r_i); out_q <= cut(r_q); out_clip <= clips(r_i) | clips(r_q); end
    end
    wire unused = &{1'b0, cv[6], cf[6], go[0], z[0], ld[0], rnd_i[30:18], rnd_q[30:18], mr_i[29:17], mr_q[29:17]};
endmodule
`default_nettype wire
