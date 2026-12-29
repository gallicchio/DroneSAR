// The motion sensor (ISM330DHCX) on four wires: SPI mode 3 at 5 MHz.
//
// When it raises INT1 the time is noted, and its status, temperature, three rates and three accelerations are read in one go (17 bytes, 27 us) **as soon as no sweep is being
// received**: the wires switch 3.3 V beside the receivers, so they are still while RAMP_FLAG is high. They become two records of the log: type 2 (temperature, rates) and
// type 3 (accelerations, status), both with INT1's time. The host reads and writes single registers through `cmd` at the same quiet times.
//
// INT1 stays up until the sensor is read. If it was up before `auto` came, or a read went wrong and left it up, no edge would ever come again and the flight would have no
// motion records: so an INT1 that has stood for 0.66 ms with nothing asked is read as well (its time is then late, and it is counted among the late ones).
`timescale 1ns/1ps
`default_nettype none
module imu (
    input  wire         clk, rst,
    input  wire         auto,                   // read at each INT1
    input  wire         quiet,                  // the wires may move
    input  wire [63:0]  now,
    input  wire         cmd,                    // {write: 0 / read: 1, register, value}
    input  wire [15:0]  cmd_word,
    output reg          cmd_busy,
    output reg  [7:0]   cmd_q,
    output reg          has_a, has_b,
    output reg  [127:0] rec_a, rec_b,
    input  wire         took_a, took_b,
    output reg  [15:0]  n_read, n_late,         // bursts; INT1s that came before the last was read
    output reg          sck, sdi, cs_n,
    input  wire         sdo, int1
);
    reg [2:0]   i1 = 3'd0;
    reg [1:0]   so = 2'd0;
    reg         want = 1'b0, run = 1'b0, burst = 1'b0;
    reg [47:0]  t, t_run;
    reg [3:0]   ph;
    reg [7:0]   left;
    reg [15:0]  out, cw;
    reg [127:0] in;
    reg [3:0]   rest = 4'd0;
    reg [14:0]  up = 15'd0;                     // clocks for which INT1 has stood with nothing asked
    initial begin sck = 1'b1; sdi = 1'b1; cs_n = 1'b1; has_a = 1'b0; has_b = 1'b0; cmd_busy = 1'b0; n_read = 16'd0; n_late = 16'd0; end
    always @(posedge clk) begin
        i1 <= {i1[1:0], int1}; so <= {so[0], sdo};
        if (took_a) has_a <= 1'b0;
        if (took_b) has_b <= 1'b0;
        if (rst) begin want <= 1'b0; run <= 1'b0; sck <= 1'b1; cs_n <= 1'b1; sdi <= 1'b1; cmd_busy <= 1'b0; has_a <= 1'b0; has_b <= 1'b0; rest <= 4'd15; end
        else begin
            if (cmd && !cmd_busy) begin cmd_busy <= 1'b1; cw <= cmd_word; end
            if (rest != 4'd0) rest <= rest - 4'd1;
            if (!run) begin
                sck <= 1'b1; ph <= 4'd0; cs_n <= 1'b1;
                if (quiet && rest == 4'd0 && (cmd_busy || want)) begin
                    run <= 1'b1; cs_n <= 1'b0; burst <= ~cmd_busy;
                    out <= cmd_busy ? cw : 16'h9E00; left <= cmd_busy ? 8'd16 : 8'd136; t_run <= t;
                    if (!cmd_busy) want <= 1'b0;
                end
            end else begin
                ph <= (ph == 4'd9) ? 4'd0 : ph + 4'd1;
                if (ph == 4'd4) begin                                                             // falls: the next bit out
                    if (left == 8'd0) begin
                        run <= 1'b0; cs_n <= 1'b1; rest <= 4'd15;
                        if (burst) begin
                            n_read <= n_read + 16'd1;
                            // the first byte read is the highest of `in`: status, a reserved one, temperature, rates, accelerations, each low byte first
                            has_a <= 1'b1; has_b <= 1'b1;
                            rec_a <= {in[55:48], in[63:56], in[71:64], in[79:72], in[87:80], in[95:88], in[103:96], in[111:104], t_run, 8'd8, 8'd2};
                            rec_b <= {8'd0, in[127:120], in[7:0], in[15:8], in[23:16], in[31:24], in[39:32], in[47:40], t_run, 8'd8, 8'd3};
                        end else begin cmd_busy <= 1'b0; cmd_q <= in[7:0]; end
                    end else begin sck <= 1'b0; sdi <= out[15]; out <= {out[14:0], 1'b0}; end
                end
                if (ph == 4'd9) begin sck <= 1'b1; left <= left - 8'd1; end                       // rises: the sensor takes ours
                if (ph == 4'd1 && left != (burst ? 8'd136 : 8'd16)) in <= {in[126:0], so[1]};     // two clocks later we take its
            end
            // (last, so that an edge on the very clock at which the read begins is not lost)
            up <= (auto && i1[1] && !want && !run) ? up + 15'd1 : 15'd0;
            if (auto && i1[1] && (!i1[2] || &up)) begin want <= 1'b1; t <= now[47:0]; if (want || &up) n_late <= n_late + 16'd1; end
            else if (!auto) want <= 1'b0;
        end
    end
endmodule
`default_nettype wire
