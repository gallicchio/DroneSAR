// The digitizer's logic, but for its pins: the head's controller, both receivers' down-converters, the packets, the log, and the bus that a host reaches over
// Ethernet or the serial line. The same core runs in the digitizer (digitizer/..., rtl/digi_top.v) and on the bench board (bench/bench_a.v).
//
// Two clocks do the work. `clk` is this board's own 25 MHz: the bus, the Ethernet's commands, everything that must go on when the head is off. `clk50` is the head's:
// the sweeps, the converters, every time stamp. The head's clock may be missing, late or stopped; clk_watch.v decides, and page 0 and 1 then answer with an error.
//
//   0000 to 004C  head_ctrl.v's registers, as they are
//   01xx          this file, on the head's clock (below)
//   02xx          this file, on the board's own clock (below)
//   03xx          left to the top level: the digitizer's housekeeping, or the bench's echo generator
//
// Page 01                                                                  Page 02
//   00 ID        r  "DSD1"                                                   00 ID        r  "DSS1"
//   04 CTRL      rw 0 samples 1 log 2 raw captures instead of samples        04 VERSION   r  what the build says of itself
//                   3 a known pattern instead of samples                     08 MS        r  milliseconds since the FPGA was configured
//                   4 the echoes stand below zero                            0C HZ        r  the head's clock, counted over the last second of ours
//                   5 motion sensor read at each INT1                        10 STREAM    rw 1: send the packets to whoever writes this; 0: to nobody
//   08 N_PKT     rw packets a sweep (21)                                     14 TO_IP     r  18 TO_PORT r
//   0C START     rw clocks from the trigger to sample 0                      1C MY_IP     rw takes effect at once
//   10 SEQ       r  14 DROPPED r  18 CUT r  1C SWEEP r                       20 MAC_LO    r  24 MAC_HI r
//   20 T_LO      r  reading it takes both   24 T_HI r                        28 RX        r  frames good, bad (high half)
//   28 PPS       r  pulses seen  2C PPS_LO r (takes both)    30 PPS_HI       2C REQ       r  requests, repeated ones (high half)
//   34 GNSS_DIV  rw clocks a bit  38 AP_DIV rw                               30 SENT      r  frames sent
//   3C GNSS_TX   w  one byte      40 GNSS_LEVEL r  bytes waiting             34 LINK      r  what the PHY says: up, speed (2: gigabit), 8: heard
//   44 MARK      rw a pulse to the GNSS receiver every so many sweeps; 0     38 CLOCK     r  0 the head's clock is good; 15:8 how often it was lost
//   48 IMU       rw {read, register, value}; r: 8 busy, 7:0 the answer
//   4C IMU_N     r  bursts, late ones (high half)
//   50 LOG_SEQ   r  54 LOG_DROPPED r  58 BAD_CHARS r GNSS, autopilot (high)
//   5C ADC_CFG   rw what the top level's converters want      60 ADC_12 r  the first receiver's sample now {Q, I}   64 ADC_34 r the second's
//   68 RAW_NOW   w  a raw capture at once, without a sweep
`timescale 1ns/1ps
`default_nettype none
module core #(
    parameter [31:0] VERSION = 32'd0,
    parameter [31:0] IP0 = 32'h0A000002,        // 10.0.0.2
    parameter [15:0] PORT = 16'd50100,
    parameter CLKS_PER_BIT = 217,
    parameter RX_DELAY = "SCLK_CENTERED",
    parameter WATCH_GOOD = 64,
    parameter SECOND = 25_000_000,
    parameter LOG_FLUSH = 500_000,
    parameter [31:0] ADC_CFG0 = 32'd0
) (
    input  wire        clk, clk125, clk50,
    input  wire        hold,                    // clk50 is not to be trusted now
    input  wire        head_ok,                 // the head's lines may be high (it has its supply, and it is its clock we run on)
    output wire        alive, rst50,
    // Ethernet
    input  wire [47:0] my_mac,
    input  wire        rxc, rx_ctl,
    input  wire [3:0]  rxd,
    output wire        txc, tx_ctl,
    output wire [3:0]  txd,
    // serial
    input  wire        uart_rx,
    output wire        uart_tx,
    // page 3 (clk): `ext_req` for one clock, `ext_ack` for one clock, at once or later
    output wire        ext_req, ext_we,
    output wire [7:0]  ext_addr,
    output wire [31:0] ext_wdata,
    input  wire        ext_ack, ext_err,
    input  wire [31:0] ext_rdat,
    // the converters (clk50): numbers about zero
    input  wire signed [13:0] i1, q1, i2, q2,
    input  wire [3:0]  over,
    output reg  [31:0] adc_cfg,
    // the head
    output wire        sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop,
    output wire [1:0]  tx_sel,
    input  wire        miso, ramp_flag, lock,
    output wire        sweeping, sweep_tick,    // clk50
    // GNSS, autopilot, motion sensor
    input  wire        gnss_rx, pps, ap_rx,
    output wire        gnss_tx,
    output reg         gnss_mark,
    output wire        imu_sck, imu_sdi, imu_cs_n,
    input  wire        imu_sdo, imu_int1,
    output wire        streaming, any_fault
);
    // ---------------------------------------------------------------- two masters, one bus
    wire        e_req, e_we, u_req, u_we;
    wire [15:0] e_addr, u_addr;
    wire [31:0] e_wdata, u_wdata;
    reg         e_ack = 1'b0, u_ack = 1'b0, b_err;
    reg  [31:0] b_rdat;
    reg         e_wait = 1'b0, u_wait = 1'b0, busy = 1'b0, mine;       // mine: the serial line has the bus
    reg         req = 1'b0, we;
    reg  [15:0] addr;
    reg  [31:0] wdata;
    wire        ack, err;
    wire [31:0] rdat;
    always @(posedge clk) begin
        e_ack <= 1'b0; u_ack <= 1'b0; req <= 1'b0;
        if (e_req) e_wait <= 1'b1;
        if (u_req) u_wait <= 1'b1;
        if (!busy) begin
            if (e_wait) begin busy <= 1'b1; mine <= 1'b0; e_wait <= 1'b0; req <= 1'b1; we <= e_we; addr <= e_addr; wdata <= e_wdata; end
            else if (u_wait) begin busy <= 1'b1; mine <= 1'b1; u_wait <= 1'b0; req <= 1'b1; we <= u_we; addr <= u_addr; wdata <= u_wdata; end
        end else if (ack) begin busy <= 1'b0; b_err <= err; b_rdat <= rdat; e_ack <= ~mine; u_ack <= mine; end
    end
    uart_bus #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_uart (.clk(clk), .rx(uart_rx), .tx(uart_tx), .req(u_req), .we(u_we), .addr(u_addr), .wdata(u_wdata),
        .ack(u_ack), .err(b_err), .rdat(b_rdat));

    wire        to50 = (addr[15:9] == 7'd0), to_sys = (addr[15:8] == 8'h02), to_ext = (addr[15:8] == 8'h03);
    wire        c_ack, c_err, s_we, s_go;
    wire [31:0] c_rdat, s_wdata;
    wire [15:0] s_addr;
    reg  [31:0] s_rdata, sys_q;
    reg         sys_ack = 1'b0, sys_err = 1'b0;
    bus_cdc u_cdc (.clk(clk), .alive(alive), .req(req & to50), .we(we), .addr(addr), .wdata(wdata), .ack(c_ack), .err(c_err), .rdat(c_rdat),
        .clk50(clk50), .rst50(rst50), .s_we(s_we), .s_go(s_go), .s_addr(s_addr), .s_wdata(s_wdata), .s_rdata(s_rdata));
    assign ext_req = req & to_ext, ext_we = we, ext_addr = addr[7:0], ext_wdata = wdata;
    assign ack = c_ack | sys_ack | ext_ack;
    assign err = c_ack ? c_err : sys_ack ? sys_err : ext_err;
    assign rdat = c_ack ? c_rdat : sys_ack ? sys_q : ext_rdat;

    // ---------------------------------------------------------------- the head's clock, watched and counted
    clk_watch #(.GOOD(WATCH_GOOD)) u_watch (.clk_aux(clk), .clk50(clk50), .hold(hold), .alive(alive), .rst50(rst50));
    reg [24:0] sec = 25'd0;
    reg        beat = 1'b0;
    reg [14:0] msdiv = 15'd0;
    reg [31:0] ms = 32'd0;
    reg [7:0]  losses = 8'd0;
    reg        was_alive = 1'b0;
    always @(posedge clk) begin
        sec <= (sec == SECOND - 1) ? 25'd0 : sec + 25'd1;
        if (sec == SECOND - 1) beat <= ~beat;
        msdiv <= (msdiv == 15'd24999) ? 15'd0 : msdiv + 15'd1;
        if (msdiv == 15'd24999) ms <= ms + 32'd1;
        was_alive <= alive;
        if (was_alive && !alive) losses <= losses + 8'd1;
    end
    reg [63:0] now = 64'd0;                                              // the clock count that stamps everything; it stands still when the clock does
    reg [2:0]  bt = 3'd0;
    reg [31:0] last_beat = 32'd0, hz = 32'd0;
    always @(posedge clk50) begin
        now <= now + 64'd1; bt <= {bt[1:0], beat};
        if (bt[2] != bt[1]) begin hz <= now[31:0] - last_beat; last_beat <= now[31:0]; end
    end

    // ---------------------------------------------------------------- the network
    reg  [31:0] my_ip = IP0;
    reg         st_go = 1'b0, st_stop = 1'b0;
    wire [31:0] to_ip, n_sent;
    wire [15:0] to_port, n_good, n_bad, n_req, n_again;
    wire [3:0]  link;
    wire        a_we, a_commit, a_room, l_we, l_commit, l_room;
    wire [7:0]  a_waddr, l_waddr;
    wire [63:0] a_wdata, l_wdata;
    net #(.RX_DELAY(RX_DELAY)) u_net (.clk(clk), .clk125(clk125), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .txc(txc), .tx_ctl(tx_ctl), .txd(txd),
        .my_mac(my_mac), .my_ip(my_ip), .my_port(PORT), .req(e_req), .we(e_we), .addr(e_addr), .wdata(e_wdata), .ack(e_ack), .err(b_err), .rdat(b_rdat),
        .stream_go(st_go), .stream_stop(st_stop), .streaming(streaming), .to_ip(to_ip), .to_port(to_port),
        .clk_a(clk50), .a_we(a_we), .a_commit(a_commit), .a_waddr(a_waddr), .a_wdata(a_wdata), .a_room(a_room),
        .clk_b(clk50), .b_we(l_we), .b_commit(l_commit), .b_waddr(l_waddr), .b_wdata(l_wdata), .b_room(l_room),
        .n_good(n_good), .n_bad(n_bad), .n_req(n_req), .n_again(n_again), .n_sent(n_sent), .link(link));

    // ---------------------------------------------------------------- page 2
    always @(posedge clk) begin
        sys_ack <= 1'b0; sys_err <= 1'b0; st_go <= 1'b0; st_stop <= 1'b0;
        if (req && !to50 && !to_ext) begin
            sys_ack <= 1'b1; sys_err <= ~to_sys; sys_q <= 32'd0;
            if (to_sys) begin
                if (we) case (addr[7:0])
                    8'h10: if (wdata[0]) begin if (mine) sys_err <= 1'b1; else st_go <= 1'b1; end else st_stop <= 1'b1;       // the serial line has no address
                    8'h1C: my_ip <= wdata;
                    default: ;
                endcase
                case (addr[7:0])
                    8'h00: sys_q <= 32'h44535331;
                    8'h04: sys_q <= VERSION;
                    8'h08: sys_q <= ms;
                    8'h0C: sys_q <= hz;                                   // stands for a second: read it twice if it matters
                    8'h10: sys_q <= {31'd0, streaming};
                    8'h14: sys_q <= to_ip;
                    8'h18: sys_q <= {16'd0, to_port};
                    8'h1C: sys_q <= my_ip;
                    8'h20: sys_q <= my_mac[31:0];
                    8'h24: sys_q <= {16'd0, my_mac[47:32]};
                    8'h28: sys_q <= {n_bad, n_good};
                    8'h2C: sys_q <= {n_again, n_req};
                    8'h30: sys_q <= n_sent;
                    8'h34: sys_q <= {28'd0, link};
                    8'h38: sys_q <= {16'd0, losses, 7'd0, alive};
                    default: ;
                endcase
            end
        end
    end

    // ================================================================ on the head's clock
    // ---------------------------------------------------------------- the head
    wire        h_sck, h_mosi, h_ple, h_ale, h_trig, h_pa, h_chop, gate, sweep_ok;
    wire [1:0]  h_sel, pol;
    wire [31:0] h_rdata;
    wire [6:0]  att;
    head_ctrl u_head (.clk(clk50), .rst(rst50), .bus_we(s_we & ~s_addr[8]), .bus_addr(s_addr[7:0]), .bus_wdata(s_wdata), .bus_rdata(h_rdata),
        .sck(h_sck), .mosi(h_mosi), .pll_le(h_ple), .att_le(h_ale), .miso(miso & head_ok), .ramp_trig(h_trig), .ramp_flag(ramp_flag & head_ok), .lock(lock & head_ok),
        .pa_en(h_pa), .cal_chop(h_chop), .tx_sel(h_sel), .sweep_tick(sweep_tick), .sweep_gate(gate), .sweep_pol(pol), .sweep_ok(sweep_ok),
        .sweeping(sweeping), .any_fault(any_fault), .att_set(att));
    // The pins, not the logic behind them, are held low while the clock is gone or the head has no supply: a latch does not fall back to anything by itself.
    wire        open = alive & head_ok;
    assign {sck, mosi, pll_le, att_le} = {h_sck, h_mosi, h_ple, h_ale} & {4{open}};
    assign ramp_trig = h_trig & open, pa_en = h_pa & open, cal_chop = h_chop & open, tx_sel = h_sel & {2{open}};

    // ---------------------------------------------------------------- page 1
    reg         on, log_on, raw_on, test_on, up, imu_auto, raw_now;
    reg [7:0]   n_pkt;
    reg [15:0]  start_at, gnss_div, ap_div, mark_n;
    reg [31:0]  pps_n;
    reg [63:0]  snap;                                                    // a 64-bit time as it was when its low half was read
    reg [63:0]  pps_t;
    reg         tx_put, imu_cmd;
    wire [31:0] seq, sweep, dropped, l_seq, l_dropped;
    wire [15:0] cut, imu_n, imu_late, bad_g, bad_a;
    wire [11:0] tx_level;
    wire        imu_busy;
    wire [7:0]  imu_q;
    always @(posedge clk50) begin
        tx_put <= 1'b0; imu_cmd <= 1'b0; raw_now <= 1'b0;
        if (rst50) begin
            {on, log_on, raw_on, test_on, up, imu_auto} <= 6'd0; n_pkt <= 8'd21; start_at <= 16'd0; gnss_div <= 16'd434; ap_div <= 16'd868; mark_n <= 16'd0;
            adc_cfg <= ADC_CFG0;
        end else if (s_we && s_addr[8]) case (s_addr[7:0])
            8'h04: {imu_auto, up, test_on, raw_on, log_on, on} <= s_wdata[5:0];
            8'h08: n_pkt <= s_wdata[7:0];
            8'h0C: start_at <= s_wdata[15:0];
            8'h34: gnss_div <= s_wdata[15:0];
            8'h38: ap_div <= s_wdata[15:0];
            8'h3C: tx_put <= 1'b1;
            8'h44: mark_n <= s_wdata[15:0];
            8'h48: imu_cmd <= 1'b1;
            8'h5C: adc_cfg <= s_wdata;
            8'h68: raw_now <= 1'b1;
            default: ;
        endcase
        if (s_addr[8]) case (s_addr[7:0])
            8'h00: s_rdata <= 32'h44534431;
            8'h04: s_rdata <= {26'd0, imu_auto, up, test_on, raw_on, log_on, on};
            8'h08: s_rdata <= {24'd0, n_pkt};
            8'h0C: s_rdata <= {16'd0, start_at};
            8'h10: s_rdata <= seq;
            8'h14: s_rdata <= dropped;
            8'h18: s_rdata <= {16'd0, cut};
            8'h1C: s_rdata <= sweep;
            8'h20, 8'h2C: s_rdata <= snap[31:0];
            8'h24, 8'h30: s_rdata <= snap[63:32];
            8'h28: s_rdata <= pps_n;
            8'h34: s_rdata <= {16'd0, gnss_div};
            8'h38: s_rdata <= {16'd0, ap_div};
            8'h40: s_rdata <= {20'd0, tx_level};
            8'h44: s_rdata <= {16'd0, mark_n};
            8'h48: s_rdata <= {23'd0, imu_busy, imu_q};
            8'h4C: s_rdata <= {imu_late, imu_n};
            8'h50: s_rdata <= l_seq;
            8'h54: s_rdata <= l_dropped;
            8'h58: s_rdata <= {bad_a, bad_g};
            8'h5C: s_rdata <= adc_cfg;
            8'h60: s_rdata <= {{2{q1[13]}}, q1, {2{i1[13]}}, i1};
            8'h64: s_rdata <= {{2{q2[13]}}, q2, {2{i2[13]}}, i2};
            default: s_rdata <= 32'd0;
        endcase else s_rdata <= h_rdata;
        // both halves of a time are taken when the low one is asked for (one clock before s_rdata, and that one before the bridge takes it)
        if (s_go && s_addr == 16'h0120) snap <= now;
        if (s_go && s_addr == 16'h012C) snap <= pps_t;
    end

    // ---------------------------------------------------------------- the receivers
    reg  [15:0] st_cnt = 16'd0;
    reg         st_run = 1'b0, start = 1'b0;
    always @(posedge clk50) begin
        start <= 1'b0;
        if (rst50) st_run <= 1'b0;
        else if (sweep_tick) begin if (start_at == 16'd0) begin start <= 1'b1; st_run <= 1'b0; end else begin st_run <= 1'b1; st_cnt <= start_at; end end
        else if (st_run) begin st_cnt <= st_cnt - 16'd1; if (st_cnt == 16'd1) begin start <= 1'b1; st_run <= 1'b0; end end
    end
    wire        mv, mf, ov1, of1, oc1, oc2;
    wire signed [16:0] mi1, mq1, mi2, mq2;
    wire signed [15:0] oi1, oq1, oi2, oq2;
    ddc u_ddc1 (.clk(clk50), .start(start), .up(up), .in_i(i1), .in_q(q1), .mid_valid(mv), .mid_first(mf), .mid_i(mi1), .mid_q(mq1),
                .out_valid(ov1), .out_first(of1), .out_i(oi1), .out_q(oq1), .out_clip(oc1));
    ddc u_ddc2 (.clk(clk50), .start(start), .up(up), .in_i(i2), .in_q(q2), .mid_valid(), .mid_first(), .mid_i(mi2), .mid_q(mq2),
                .out_valid(), .out_first(), .out_i(oi2), .out_q(oq2), .out_clip(oc2));
    wire        rv, rf;
    wire [63:0] rd;
    raw_cap u_raw (.clk(clk50), .rst(rst50), .start(raw_now | (start & raw_on & on)), .i1(i1), .q1(q1), .i2(i2), .q2(q2), .over(over), .valid(rv), .first(rf), .data(rd));
    // the known pattern: a count and its opposite, so that a host can tell every byte
    reg  [3:0]  td = 4'd0;
    reg         tv = 1'b0, tf = 1'b0, tfn = 1'b0;
    reg  [31:0] tn = 32'd0;
    always @(posedge clk50) begin
        tv <= 1'b0; tf <= 1'b0;
        if (start) begin td <= 4'd0; tfn <= 1'b1; end
        else begin
            td <= (td == 4'd14) ? 4'd0 : td + 4'd1;
            if (td == 4'd14) begin tv <= 1'b1; tf <= tfn; tfn <= 1'b0; tn <= tn + 32'd1; end
        end
    end
    wire        raw = raw_on & ~test_on;
    reg         v, f, c;
    reg  [63:0] d;
    always @(posedge clk50) begin
        v <= test_on ? tv : raw ? rv : ov1;
        f <= test_on ? tf : raw ? rf : of1;
        d <= test_on ? {~tn, tn} : raw ? rd : {oq2, oi2, oq1, oi1};
        c <= ~test_on & ~raw & (oc1 | oc2);
    end
    pkt_samples u_pkt (.clk(clk50), .rst(rst50), .on(on), .n_pkt(raw ? 8'd12 : n_pkt), .raw(raw), .flags_in({6'd0, test_on, up, 8'd0}), .now(now),
        .valid(v), .first(f), .data(d), .clip(c), .over(over), .mid_valid(mv), .mid_first(mf), .m0(mi1), .m1(mq1), .m2(mi2), .m3(mq2),
        .tick(sweep_tick), .gate(gate), .sweep_ok(sweep_ok), .pol(pol), .att(att), .status({1'b0, pa_en, any_fault, lock & head_ok, losses[3:0]}),
        .we(a_we), .commit(a_commit), .waddr(a_waddr), .wdata(a_wdata), .room(a_room), .seq(seq), .sweep(sweep), .dropped(dropped), .cut(cut));

    // ---------------------------------------------------------------- the log: 0 PPS, 1 and 2 the motion sensor, 3 GNSS, 4 autopilot, 5 marks, 6 what went wrong
    localparam K = 7;
    wire [K-1:0]     has, took;
    wire [128*K-1:0] rec;
    pkt_log #(.N(K), .FLUSH(LOG_FLUSH)) u_log (.clk(clk50), .rst(rst50), .on(log_on), .now(now), .has(has), .rec(rec), .took(took),
        .we(l_we), .commit(l_commit), .waddr(l_waddr), .wdata(l_wdata), .room(l_room), .seq(l_seq), .dropped(l_dropped));

    reg  [2:0]  pq = 3'd0;
    reg         has_pps, has_mark, has_ev, fault_was, fresh;
    reg [127:0] rec_pps, rec_mark, rec_ev;
    reg  [15:0] mark_cnt, mark_len;
    initial begin pps_n = 32'd0; pps_t = 64'd0; gnss_mark = 1'b0; end
    always @(posedge clk50) begin
        pq <= {pq[1:0], pps};
        if (took[0]) has_pps <= 1'b0;
        if (took[5]) has_mark <= 1'b0;
        if (took[6]) has_ev <= 1'b0;
        if (pq[1] && !pq[2]) begin
            pps_n <= pps_n + 32'd1; pps_t <= now; has_pps <= 1'b1; rec_pps <= {32'd0, pps_n + 32'd1, now[47:0], 8'd4, 8'd1};
        end
        if (mark_len != 16'd0) mark_len <= mark_len - 16'd1; else gnss_mark <= 1'b0;
        if (sweep_tick && mark_n != 16'd0) begin
            if (mark_cnt >= mark_n - 16'd1) begin
                mark_cnt <= 16'd0; gnss_mark <= 1'b1; mark_len <= 16'd10000;                                          // 0.2 ms
                has_mark <= 1'b1; rec_mark <= {32'd0, sweep + 32'd1, now[47:0], 8'd4, 8'd6};
            end else mark_cnt <= mark_cnt + 16'd1;
        end
        fault_was <= any_fault;
        if (any_fault != fault_was || (fresh && log_on)) begin
            fresh <= 1'b0; has_ev <= 1'b1; rec_ev <= {24'd0, losses, 24'd0, 6'd0, fresh, any_fault, now[47:0], 8'd8, 8'd7};
        end
        if (rst50) begin has_pps <= 1'b0; has_mark <= 1'b0; has_ev <= 1'b0; fault_was <= 1'b0; fresh <= 1'b1; mark_cnt <= 16'd0; mark_len <= 16'd0; gnss_mark <= 1'b0; end
    end
    assign has[0] = has_pps, has[5] = has_mark, has[6] = has_ev;
    assign rec[127:0] = rec_pps, rec[128*5 +: 128] = rec_mark, rec[128*6 +: 128] = rec_ev;
    // The motion sensor's wires may move in the first 60 us after the flag fell: a read takes 27 us, and the next flag comes 120 us later at the soonest that is flown.
    // Without sweeps, or with sweeps that show no flag for 2 ms, at any time.
    reg [16:0]  since = 17'd0;
    reg         fell = 1'b0;
    always @(posedge clk50) if (gate) begin since <= 17'd0; fell <= 1'b1; end
        else begin if (since != 17'd100000) since <= since + 17'd1; if (since == 17'd3000) fell <= 1'b0; end
    wire        quiet = ~gate & (~sweeping | fell | (since == 17'd100000));
    imu u_imu (.clk(clk50), .rst(rst50), .auto(imu_auto), .quiet(quiet), .now(now), .cmd(imu_cmd), .cmd_word(s_wdata[15:0]), .cmd_busy(imu_busy), .cmd_q(imu_q),
        .has_a(has[1]), .has_b(has[2]), .rec_a(rec[128*1 +: 128]), .rec_b(rec[128*2 +: 128]), .took_a(took[1]), .took_b(took[2]),
        .n_read(imu_n), .n_late(imu_late), .sck(imu_sck), .sdi(imu_sdi), .cs_n(imu_cs_n), .sdo(imu_sdo), .int1(imu_int1));
    serial_rec #(.TYPE(8'd4)) u_gnss (.clk(clk50), .rst(rst50), .rx(gnss_rx), .div(gnss_div), .now(now), .has(has[3]), .rec(rec[128*3 +: 128]), .took(took[3]), .bad(bad_g));
    serial_rec #(.TYPE(8'd5)) u_ap   (.clk(clk50), .rst(rst50), .rx(ap_rx),   .div(ap_div),   .now(now), .has(has[4]), .rec(rec[128*4 +: 128]), .took(took[4]), .bad(bad_a));
    serial_tx u_gtx (.clk(clk50), .rst(rst50), .put(tx_put), .data(s_wdata[7:0]), .div(gnss_div), .level(tx_level), .tx(gnss_tx));
endmodule
`default_nettype wire
