// Samples into packets: 160 words of 8 bytes behind a header of 64, into a slot of pkt_ring.v. One word comes at least 15 clocks after the last.
//
// The header (numbers with the lowest byte first; firmware/dronesar_rec/stream.py reads it):
//      0  "DSR1"                      4  type: 1 samples, 3 raw samples            6  flags, below
//      8  packet number, those that found no room counted too                     12  sweep number
//     16  clock count at the packet's first word    24  clock count at the sweep's trigger
//     32  the packet's place in its sweep           34  words in it (160)         36  over-range clocks at I1, Q1, I2, Q2 (255: that many or more)
//     40  power at the first receiver, all of the 10 MHz before the last filter  48  the same, second receiver
//     56  clocks from the trigger to the flag's rise (0: not yet)                 60  attenuator, quarter dB      61  {0, amplifier on, fault, LOCK, clock losses modulo 16}
// Flags: 0 the sweep was sent and nothing had gone wrong by the packet's end; 1 RAMP_FLAG high all through; 2 high at some time; 3 a sample was cut to 16 bits;
//        4 a converter was over its range; 5 packets were lost just before this one; 7:6 the transmit switch; 8 the oscillator turns the other way; 9 the test pattern;
//        11 the sweep's last packet.
// The power is summed over the packet's 48 us, 480 samples of I^2 + Q^2 ahead of the last filter, whose middle lies 4.45 us before its newest sample: what stands there
// and not in the samples is noise from outside the echoes' band.
`timescale 1ns/1ps
`default_nettype none
module pkt_samples (
    input  wire         clk, rst,
    input  wire         on,
    input  wire [7:0]   n_pkt,                  // packets a sweep
    input  wire         raw,                    // for the type
    input  wire [15:0]  flags_in,               // bits 8 and 9
    input  wire [63:0]  now,
    // the samples
    input  wire         valid, first,
    input  wire [63:0]  data,
    input  wire         clip,
    input  wire [3:0]   over,
    input  wire         mid_valid, mid_first,
    input  wire signed [16:0] m0, m1, m2, m3,
    // the sweep
    input  wire         tick, gate, sweep_ok,
    input  wire [1:0]   pol,
    input  wire [6:0]   att,
    input  wire [7:0]   status,
    // the ring
    output reg          we, commit,
    output reg  [7:0]   waddr,
    output reg  [63:0]  wdata,
    input  wire         room,
    // counts
    output reg  [31:0]  seq, sweep, dropped,
    output reg  [15:0]  cut                     // sweeps whose packets the next trigger cut off
);
    initial begin seq = 32'd0; sweep = 32'd0; dropped = 32'd0; cut = 16'd0; we = 1'b0; commit = 1'b0; end
    reg         busy = 1'b0, take = 1'b0, lost = 1'b0, head = 1'b0;
    reg [7:0]   n;                              // the word's place in the packet
    reg [15:0]  idx;
    reg [3:0]   h;
    reg [63:0]  t_first, t_trig, t_trig_now;
    reg [31:0]  sweep_no, rise, rise_run;
    reg         rise_seen, gate_all, gate_any, clipped, last, g_all, g_any, g_clip;
    reg [7:0]   ov [0:3], g_ov [0:3];          // what runs, and what it was when the packet was full
    reg [43:0]  p1, p2, p1_now, p2_now;
    // the squares, one after the other in one multiplier
    reg signed [16:0] sq [0:3];
    reg [2:0]   sn = 3'd4;
    reg signed [16:0] x;
    reg         xv, xs, yv, ys;
    reg [1:0]   mf = 2'd0;                      // the sweep's first is on its way through the multiplier: what is still ahead of it belongs to the last sweep
    reg signed [33:0] y;
    // One packet's window begins where the last one's ended, so that nothing that happens falls between two packets.
    wire        full = on & valid & busy & ~first & (n == 8'd159);
    wire        anew = full | (on & valid & first);
    integer     i;
    always @(posedge clk) begin
        if (mid_valid) begin sq[0] <= m0; sq[1] <= m1; sq[2] <= m2; sq[3] <= m3; sn <= 3'd0; end
        else if (sn != 3'd4) sn <= sn + 3'd1;
        x <= sq[sn[1:0]]; xv <= (sn != 3'd4); xs <= sn[1];
        y <= x * x; yv <= xv; ys <= xs;
        mf <= {mf[0], mid_valid & mid_first};
        p1_now <= mf[1] ? 44'd0 : (full ? 44'd0 : p1_now) + ((yv & ~ys) ? {10'd0, y} : 44'd0);
        p2_now <= mf[1] ? 44'd0 : (full ? 44'd0 : p2_now) + ((yv & ys) ? {10'd0, y} : 44'd0);
    end
    always @(posedge clk) begin
        we <= 1'b0; commit <= 1'b0;
        if (rst) begin busy <= 1'b0; head <= 1'b0; rise_seen <= 1'b0; rise <= 32'd0; end
        else begin
            // the sweep's own times
            if (tick) begin t_trig_now <= now; sweep <= sweep + 32'd1; rise <= 32'd0; rise_seen <= 1'b0; rise_run <= 32'd1; end
            else begin rise_run <= rise_run + 32'd1; if (gate && !rise_seen) begin rise <= rise_run; rise_seen <= 1'b1; end end
            // what is gathered while a packet fills
            if (full) begin g_all <= gate_all & gate; g_any <= gate_any | gate; g_clip <= clipped | clip; for (i = 0; i < 4; i = i + 1) g_ov[i] <= ov[i]; end
            if (anew) begin gate_all <= gate; gate_any <= gate; clipped <= first & clip; for (i = 0; i < 4; i = i + 1) ov[i] <= {7'd0, over[i]}; end
            else begin
                gate_all <= gate_all & gate; gate_any <= gate_any | gate;
                if (valid) clipped <= clipped | clip;
                for (i = 0; i < 4; i = i + 1) if (over[i] && ov[i] != 8'hFF) ov[i] <= ov[i] + 8'd1;
            end
            if (on && valid && (first || busy)) begin
                if (first) begin
                    if (busy) begin cut <= cut + 16'd1; if (n != 8'd0) begin seq <= seq + 32'd1; dropped <= dropped + 32'd1; lost <= 1'b1; end end
                    busy <= 1'b1; idx <= 16'd0; t_trig <= t_trig_now; sweep_no <= sweep;
                end
                if (first || n == 8'd0) begin
                    n <= 8'd1; take <= room; t_first <= now;
                    last <= ((first ? 16'd0 : idx) + 16'd1 >= {8'd0, n_pkt});
                    we <= room; waddr <= 8'd8;
                end else begin
                    we <= take; waddr <= 8'd8 + n; n <= n + 8'd1;
                    if (n == 8'd159) begin n <= 8'd0; head <= 1'b1; h <= 4'd0; p1 <= p1_now; p2 <= p2_now; busy <= ~last; idx <= idx + 16'd1; end
                end
                wdata <= data;
            end
            if (!on) busy <= 1'b0;
            if (head) begin
                h <= h + 4'd1; we <= take & (h < 4'd8); waddr <= {4'd0, h};
                case (h[2:0])
                    3'd0: wdata <= {4'd0, last, 1'b0, flags_in[9:8], pol, lost, |{g_ov[0], g_ov[1], g_ov[2], g_ov[3]}, g_clip, g_any, g_all, sweep_ok, raw ? 16'd3 : 16'd1, "1RSD"};
                    3'd1: wdata <= {sweep_no, seq};
                    3'd2: wdata <= t_first;
                    3'd3: wdata <= t_trig;
                    3'd4: wdata <= {g_ov[3], g_ov[2], g_ov[1], g_ov[0], 16'd160, idx - 16'd1};
                    3'd5: wdata <= {20'd0, p1};
                    3'd6: wdata <= {20'd0, p2};
                    3'd7: wdata <= {16'd0, status, 1'b0, att, rise};
                endcase
                if (h == 4'd8) begin
                    head <= 1'b0; commit <= take; seq <= seq + 32'd1; lost <= ~take;
                    if (!take) dropped <= dropped + 32'd1;
                end
            end
        end
    end
endmodule
`default_nettype wire
