// The digitizer's core on ECP5-2ADC-2DAC rev A, before there is a digitizer: its real Ethernet, its real clock crossing, real converters, and no head.
//
// Cabled: Ethernet; CLK OUT to CLK IN; DAC 1 OUT to ADC A IN; DAC 2 OUT to ADC B IN. The 50 MHz "of the head" is made from the board's oscillator, leaves by CLK OUT and
// comes back by CLK IN. echo_gen.v plays the head's I and Q:
//      receiver 1    through DAC 1 and DAC 2, the cables, and the AD9238's two channels: what real converters add shows here
//      receiver 2    the same numbers, straight from the generator: every sample can be checked bit for bit
// A pretended synthesizer answers the trigger with a flag from 20 to 1000 us and says that it is in lock, so that the controller goes through its whole sweep. Nothing leaves by
// the Pmod sockets: their pins are not in the design.
//
// Page 03:  00 ID "DSE1"    04 0 the pretended synthesizer  1 a pulse every second, as from a GNSS receiver  2 the converters asleep  3 receiver 1 straight too
//           08 w: CLK OUT stands still for so many milliseconds    0C w: the echoes' first phases are put in place, the next sweep is number 0
//           10, 20, 30, 40  the four targets: the phase's step every clock; +4 the first phase; +8 the phase's step every sweep; +C halvings (15: off)
//           80 to 9C  the digitizer's housekeeping, rtl/house.v, with what this board has for it: the same Ethernet chip on MDIO, an I2C bus with a clock chip at 60, the
//           FPGA's thermometer. What it would switch on goes nowhere
// The converters' setting (page 01, 5C): 0 take the ADC's data at the falling edge.
`timescale 1ns/1ps
`default_nettype none
module bench_a #(
    parameter [31:0] VERSION = 32'd0,
    parameter CLKS_PER_BIT = 217,
    parameter WATCH_GOOD = 64,
    parameter SECOND = 25_000_000,
    parameter RESET_MS = 10,
    parameter MS = 25_000,
    parameter QUARTER = 63
) (
    input  wire        clk_tcxo, clk_ext,
    output wire        clk_out,
    input  wire        uart_rx,
    output wire        uart_tx,
    input  wire        eth_rxc, eth_rx_ctl,
    input  wire [3:0]  eth_rxd,
    output wire        eth_txc, eth_tx_ctl,
    output wire [3:0]  eth_txd,
    output reg         eth_rst_n,
    output wire        eth_mdc,
    inout  wire        eth_mdio, i2c_scl, i2c_sda,
    output wire        adc_a_clk, adc_b_clk, adc_dcs, adc_dfs, adc_pdwn_a, adc_pdwn_b,
    input  wire [11:0] adc_a_d, adc_b_d,
    input  wire        adc_a_otr, adc_b_otr,
    output reg  [13:0] dac_p1_d, dac_p2_d,
    output wire        dac_clk1, dac_wrt1, dac_clk2, dac_wrt2, dac_mode, dac_sleep,
    output wire        usb_pullup,
    output wire        led0, led1, led2, led3
);
    wire clk125, clk50s, locked, clk50, clk;
    assign clk = clk_tcxo, clk50 = clk_ext;
    pll_25 u_pll (.clkin(clk_tcxo), .clk125(clk125), .clk50(clk50s), .locked(locked));

    // ---------------------------------------------------------------- page 3
    wire        ext_req, ext_we;
    wire [7:0]  ext_addr;
    wire [31:0] ext_wdata;
    reg         ext_ack = 1'b0, load_t = 1'b0;
    reg  [31:0] ext_q;
    reg  [3:0]  ctl = 4'd0;
    reg  [511:0] words = {4{32'd15, 96'd0}};
    reg  [15:0] still = 16'd0;
    reg  [15:0] msd = 16'd0;
    reg  [15:0] up_ms = 16'd0;
    reg         run50 = 1'b0;
    initial eth_rst_n = 1'b0;
    always @(posedge clk) begin
        ext_ack <= ext_req & ~ext_addr[7];
        ext_q <= (ext_addr == 8'h00) ? 32'h44534531 : (ext_addr == 8'h04) ? {28'd0, ctl} : (ext_addr[7:4] != 4'd0 && ext_addr[7:4] < 4'd5) ? words[{ext_addr[5:4] - 2'd1, ext_addr[3:2], 5'd0} +: 32] : 32'd0;
        msd <= (msd == MS - 1) ? 16'd0 : msd + 16'd1;
        if (msd == MS - 1) begin
            if (up_ms != 16'hFFFF) up_ms <= up_ms + 16'd1;
            if (still != 16'd0) still <= still - 16'd1;
        end
        if (up_ms >= RESET_MS) eth_rst_n <= 1'b1;
        run50 <= locked & (still == 16'd0);
        if (ext_req && ext_we && !ext_addr[7]) begin
            if (ext_addr == 8'h04) ctl <= ext_wdata[3:0];
            if (ext_addr == 8'h08) still <= ext_wdata[15:0];
            if (ext_addr == 8'h0C) load_t <= ~load_t;
            if (ext_addr[7:4] != 4'd0 && ext_addr[7:4] < 4'd5) words[{ext_addr[5:4] - 2'd1, ext_addr[3:2], 5'd0} +: 32] <= ext_wdata;
        end
    end
    wire        h_ack, h_err, mdio_low, mdio;
    wire [31:0] h_rdat;
    wire [1:0]  scl_low, sda_low;
    wire        scl, sda;
    BB b0 (.I(1'b0), .T(~mdio_low), .O(mdio), .B(eth_mdio));
    BB b1 (.I(1'b0), .T(~scl_low[0]), .O(scl), .B(i2c_scl));
    BB b2 (.I(1'b0), .T(~sda_low[0]), .O(sda), .B(i2c_sda));
    house #(.MS(MS), .SECOND(SECOND), .QUARTER(QUARTER)) u_house (.clk(clk), .req(ext_req & ext_addr[7]), .we(ext_we), .addr({1'b0, ext_addr[6:0]}), .wdata(ext_wdata), .ack(h_ack), .err(h_err), .rdat(h_rdat),
        .sweeping(1'b0), .adc_beat(2'b00), .head_en(), .drv_en(), .clk_sel(), .test_on(), .hold(), .head_ok(), .head_flt_n(1'b1), .eth_rst_low(), .mdc(eth_mdc), .mdio_low(mdio_low), .mdio(mdio), .mac(),
        .scl_low(scl_low), .sda_low(sda_low), .scl({1'b1, scl}), .sda({1'b1, sda}), .adc_sclk(), .adc_out(), .adc_oe(), .adc_in(1'b0), .adc_cs_n());
    reg [1:0] r50 = 2'b00;
    always @(posedge clk50s) r50 <= {r50[0], run50};
    ODDRX1F u_out (.SCLK(clk50s), .RST(1'b0), .D0(r50[1]), .D1(1'b0), .Q(clk_out));               // whole pulses only, or none

    // ---------------------------------------------------------------- the echoes, and the converters
    wire        tick, sweeping, alive, rst50, streaming, any_fault;
    wire signed [13:0] ei, eq;
    reg  [2:0]  lt = 3'd0;
    always @(posedge clk50) lt <= {lt[1:0], load_t};
    echo_gen u_echo (.clk(clk50), .tick(tick), .load(lt[2] ^ lt[1]), .words(words), .i(ei), .q(eq));
    // the DAC takes its data at its clock's rising edge, which is our falling one; bank 8 has no output cells with two edges, so DAC 2's clock is an ordinary signal
    always @(posedge clk50) begin dac_p1_d <= {~ei[13], ei[12:0]}; dac_p2_d <= {~eq[13], eq[12:0]}; end
    ODDRX1F u_d1c (.SCLK(clk50), .RST(1'b0), .D0(1'b0), .D1(1'b1), .Q(dac_clk1));
    ODDRX1F u_d1w (.SCLK(clk50), .RST(1'b0), .D0(1'b0), .D1(1'b1), .Q(dac_wrt1));
    assign dac_clk2 = ~clk50, dac_wrt2 = ~clk50, dac_mode = 1'b1, dac_sleep = ctl[2];
    ODDRX1F u_aca (.SCLK(clk50), .RST(1'b0), .D0(1'b1), .D1(1'b0), .Q(adc_a_clk));
    ODDRX1F u_acb (.SCLK(clk50), .RST(1'b0), .D0(1'b1), .D1(1'b0), .Q(adc_b_clk));
    assign adc_dcs = 1'b1, adc_dfs = 1'b0, adc_pdwn_a = ctl[2], adc_pdwn_b = ctl[2], usb_pullup = 1'b0;
    wire [31:0] adc_cfg;
    reg  [12:0] ap, an, bp, bn, a, b;
    always @(posedge clk50) begin ap <= {adc_a_otr, adc_a_d}; bp <= {adc_b_otr, adc_b_d}; end
    always @(negedge clk50) begin an <= {adc_a_otr, adc_a_d}; bn <= {adc_b_otr, adc_b_d}; end
    always @(posedge clk50) begin a <= adc_cfg[0] ? an : ap; b <= adc_cfg[0] ? bn : bp; end
    wire signed [13:0] i1 = ctl[3] ? ei : {~a[11], a[10:0], 2'b00}, q1 = ctl[3] ? eq : {~b[11], b[10:0], 2'b00};

    // ---------------------------------------------------------------- the pretended synthesizer, and a clock's second
    reg  [15:0] since = 16'hFFFF;
    reg         flag = 1'b0;
    reg  [1:0]  c50 = 2'b00;
    wire        trig;
    reg         trig_d = 1'b0;
    always @(posedge clk50) begin
        c50 <= {c50[0], ctl[0]}; trig_d <= trig;
        if (trig && !trig_d) since <= 16'd0; else if (since != 16'hFFFF) since <= since + 16'd1;
        flag <= c50[1] & (since >= 16'd1000) & (since < 16'd50000);
    end
    reg  [24:0] sec = 25'd0;
    reg         pps = 1'b0;
    always @(posedge clk) begin sec <= (sec == SECOND - 1) ? 25'd0 : sec + 25'd1; pps <= ctl[1] & (sec < SECOND / 10); end
    wire        gnss;

    core #(.VERSION(VERSION), .CLKS_PER_BIT(CLKS_PER_BIT), .WATCH_GOOD(WATCH_GOOD), .SECOND(SECOND)) u_core (.clk(clk), .clk125(clk125), .clk50(clk50), .hold(1'b0), .head_ok(1'b1),
        .alive(alive), .rst50(rst50), .my_mac(48'h02_44_53_41_52_0A), .rxc(eth_rxc), .rx_ctl(eth_rx_ctl), .rxd(eth_rxd), .txc(eth_txc), .tx_ctl(eth_tx_ctl), .txd(eth_txd),
        .uart_rx(uart_rx), .uart_tx(uart_tx), .ext_req(ext_req), .ext_we(ext_we), .ext_addr(ext_addr), .ext_wdata(ext_wdata), .ext_ack(ext_ack | h_ack), .ext_err(h_ack & h_err), .ext_rdat(h_ack ? h_rdat : ext_q),
        .i1(i1), .q1(q1), .i2(ei), .q2(eq), .over({2'b00, b[12], a[12]}), .adc_cfg(adc_cfg),
        .sck(), .mosi(), .pll_le(), .att_le(), .ramp_trig(trig), .pa_en(), .cal_chop(), .tx_sel(), .miso(1'b0), .ramp_flag(flag), .lock(c50[1]), .sweeping(sweeping), .sweep_tick(tick),
        .gnss_rx(gnss), .pps(pps), .ap_rx(gnss), .gnss_tx(gnss), .gnss_mark(), .imu_sck(), .imu_sdi(), .imu_cs_n(), .imu_sdo(1'b0), .imu_int1(1'b0),
        .streaming(streaming), .any_fault(any_fault));
    assign led0 = alive, led1 = sweeping, led2 = streaming, led3 = any_fault;
endmodule
`default_nettype wire
