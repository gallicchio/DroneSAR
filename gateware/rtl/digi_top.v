// The digitizer, DroneSAR-D: core.v with its pins. Every port is a line of digitizer/gen/fpga.py; digi_lpf.py writes the pin file from that list and stops if a name is missing on
// either side. What the eleven rules of docs/DIGITIZER.md ask of this design is in house.v (1, 2, 3, 5, 7, 8, 11) and here (4, 6, 9, 10).
//
// After it is configured nothing is on: the head has no supply, its lines are low, the drivers sleep, no clock but this board's own 25 MHz is trusted. The host switches on.
`timescale 1ns/1ps
`default_nettype none
module digi_top #(
    parameter [31:0] VERSION = 32'd0,
    parameter CLKS_PER_BIT = 217,
    parameter WATCH_GOOD = 64,
    parameter SECOND = 25_000_000,
    parameter MS = 25_000,
    parameter QUARTER = 63,
    parameter TICK = 12
) (
    input  wire CLK25, CLK50P,
    // the converters
    input  wire ADA_D0, ADA_D1, ADA_D2, ADA_D3, ADA_D4, ADA_D5, ADA_D6, ADA_D7, ADA_D8, ADA_D9, ADA_D10, ADA_D11, ADA_D12, ADA_D13, ADA_OR, ADA_DCO,
    input  wire ADB_D0, ADB_D1, ADB_D2, ADB_D3, ADB_D4, ADB_D5, ADB_D6, ADB_D7, ADB_D8, ADB_D9, ADB_D10, ADB_D11, ADB_D12, ADB_D13, ADB_OR, ADB_DCO,
    output wire ADC_SCLK, ADC_CSA, ADC_CSB,
    inout  wire ADC_SDIO,
    // Ethernet
    input  wire ETH_RXC, ETH_RXD0, ETH_RXD1, ETH_RXD2, ETH_RXD3, ETH_RXCTL,
    output wire ETH_TXC, ETH_TXCTL, ETH_TXD0, ETH_TXD1, ETH_TXD2, ETH_TXD3, ETH_MDC,
    inout  wire ETH_MDIO, ETH_RST,
    // the head
    output wire SCK, MOSI, PLL_LE, ATT_LE, RAMP_TRIG, PA_EN, CAL_CHOP, TX_SEL0, TX_SEL1,
    input  wire MISO, RAMP_FLAG, LOCK, HEAD_FLT,
    output wire HEAD_EN, DRV_EN, CLK_SEL, TEST_CLK,
    inout  wire SDA, SCL, MON_SDA, MON_SCL,
    // the supplies' clocks
    output reg  SYNC6, SYNC3, SYNC1,
    // GNSS, autopilot, serial line, motion sensor, lights
    output wire GNSS_TX, GNSS_MARK,
    input  wire GNSS_RX, GNSS_PPS, AP_RX, UART_TXD,
    output wire UART_RXD,
    output wire IMU_SCK, IMU_SDI, IMU_CS,
    input  wire IMU_SDO, IMU_INT1,
    output wire LED1, LED2, LED3, LED4
);
    wire clk = CLK25, clk50 = CLK50P, clk125, bench50, locked;
    pll_25 u_pll (.clkin(CLK25), .clk125(clk125), .clk50(bench50), .locked(locked));

    // ---------------------------------------------------------------- open-drain lines: the output is a constant 0 and only its enable moves
    wire       eth_rst_low, mdio_low, mdio, adc_out, adc_oe, adc_in, hold, head_ok, test_on, alive, rst50, sweeping, sweep_tick, streaming, any_fault;
    wire [1:0] scl_low, sda_low, scl, sda, beat, cs_n;
    wire       rst_seen;
    BB b0 (.I(1'b0), .T(~eth_rst_low), .O(rst_seen), .B(ETH_RST));
    BB b1 (.I(1'b0), .T(~mdio_low), .O(mdio), .B(ETH_MDIO));
    BB b2 (.I(1'b0), .T(~scl_low[0]), .O(scl[0]), .B(MON_SCL));
    BB b3 (.I(1'b0), .T(~sda_low[0]), .O(sda[0]), .B(MON_SDA));
    BB b4 (.I(1'b0), .T(~scl_low[1]), .O(scl[1]), .B(SCL));
    BB b5 (.I(1'b0), .T(~sda_low[1]), .O(sda[1]), .B(SDA));
    BB b6 (.I(adc_out), .T(~adc_oe), .O(adc_in), .B(ADC_SDIO));
    assign {ADC_CSB, ADC_CSA} = cs_n;

    // ---------------------------------------------------------------- the bench clock: whole pulses or none
    reg [1:0] tn = 2'b00;
    always @(posedge bench50) tn <= {tn[0], test_on & locked};
    ODDRX1F u_test (.SCLK(bench50), .RST(1'b0), .D0(tn[1]), .D1(1'b0), .Q(TEST_CLK));

    // ---------------------------------------------------------------- the converters
    wire [31:0] adc_cfg;                        // 0, 1: receiver 1 taken at the falling edge, its channels exchanged; 8, 9: receiver 2
    wire signed [13:0] i1, q1, i2, q2;
    wire [3:0]  over;
    adc9251 u_a (.dco(ADA_DCO), .d({ADA_D13, ADA_D12, ADA_D11, ADA_D10, ADA_D9, ADA_D8, ADA_D7, ADA_D6, ADA_D5, ADA_D4, ADA_D3, ADA_D2, ADA_D1, ADA_D0}), .over(ADA_OR),
        .clk50(clk50), .fall(adc_cfg[0]), .swap(adc_cfg[1]), .i(i1), .q(q1), .over_i(over[0]), .over_q(over[1]), .beat(beat[0]));
    adc9251 u_b (.dco(ADB_DCO), .d({ADB_D13, ADB_D12, ADB_D11, ADB_D10, ADB_D9, ADB_D8, ADB_D7, ADB_D6, ADB_D5, ADB_D4, ADB_D3, ADB_D2, ADB_D1, ADB_D0}), .over(ADB_OR),
        .clk50(clk50), .fall(adc_cfg[8]), .swap(adc_cfg[9]), .i(i2), .q(q2), .over_i(over[2]), .over_q(over[3]), .beat(beat[1]));

    // ---------------------------------------------------------------- the supplies' clocks: 1 MHz squares, half a period apart, and 80 ns every 2 us. The sweep's 1100 us are a
    // whole number of all of them, so what they leave in the echoes is the same in every sweep. Without a clock they rest where they are (rule 4).
    reg [6:0] sy = 7'd0;
    wire [5:0] sy1 = (sy >= 7'd50) ? sy[5:0] - 6'd50 : sy[5:0];
    initial {SYNC6, SYNC3, SYNC1} = 3'b000;
    always @(posedge clk50) begin
        sy <= (rst50 || sy == 7'd99) ? 7'd0 : sy + 7'd1;
        SYNC6 <= ~rst50 & (sy >= 7'd12) & (sy < 7'd16);
        SYNC3 <= ~rst50 & (sy1 < 6'd25);
        SYNC1 <= ~rst50 & (sy1 >= 6'd25);
    end

    // ---------------------------------------------------------------- housekeeping, and everything else
    wire        ext_req, ext_we, ext_ack, ext_err;
    wire [7:0]  ext_addr;
    wire [31:0] ext_wdata, ext_rdat;
    wire [47:0] mac;
    house #(.MS(MS), .SECOND(SECOND), .QUARTER(QUARTER), .TICK(TICK)) u_house (.clk(clk), .req(ext_req), .we(ext_we), .addr(ext_addr), .wdata(ext_wdata), .ack(ext_ack), .err(ext_err), .rdat(ext_rdat),
        .sweeping(sweeping & alive), .adc_beat(beat), .head_en(HEAD_EN), .drv_en(DRV_EN), .clk_sel(CLK_SEL), .test_on(test_on), .hold(hold), .head_ok(head_ok), .head_flt_n(HEAD_FLT),
        .eth_rst_low(eth_rst_low), .mdc(ETH_MDC), .mdio_low(mdio_low), .mdio(mdio), .mac(mac), .scl_low(scl_low), .sda_low(sda_low), .scl(scl), .sda(sda),
        .adc_sclk(ADC_SCLK), .adc_out(adc_out), .adc_oe(adc_oe), .adc_in(adc_in), .adc_cs_n(cs_n));
    core #(.VERSION(VERSION), .CLKS_PER_BIT(CLKS_PER_BIT), .WATCH_GOOD(WATCH_GOOD), .SECOND(SECOND)) u_core (.clk(clk), .clk125(clk125), .clk50(clk50), .hold(hold), .head_ok(head_ok),
        .alive(alive), .rst50(rst50), .my_mac(mac), .rxc(ETH_RXC), .rx_ctl(ETH_RXCTL), .rxd({ETH_RXD3, ETH_RXD2, ETH_RXD1, ETH_RXD0}),
        .txc(ETH_TXC), .tx_ctl(ETH_TXCTL), .txd({ETH_TXD3, ETH_TXD2, ETH_TXD1, ETH_TXD0}), .uart_rx(UART_TXD), .uart_tx(UART_RXD),
        .ext_req(ext_req), .ext_we(ext_we), .ext_addr(ext_addr), .ext_wdata(ext_wdata), .ext_ack(ext_ack), .ext_err(ext_err), .ext_rdat(ext_rdat),
        .i1(i1), .q1(q1), .i2(i2), .q2(q2), .over(over), .adc_cfg(adc_cfg),
        .sck(SCK), .mosi(MOSI), .pll_le(PLL_LE), .att_le(ATT_LE), .ramp_trig(RAMP_TRIG), .pa_en(PA_EN), .cal_chop(CAL_CHOP), .tx_sel({TX_SEL1, TX_SEL0}),
        .miso(MISO), .ramp_flag(RAMP_FLAG), .lock(LOCK), .sweeping(sweeping), .sweep_tick(sweep_tick), .gnss_rx(GNSS_RX), .pps(GNSS_PPS), .ap_rx(AP_RX), .gnss_tx(GNSS_TX), .gnss_mark(GNSS_MARK),
        .imu_sck(IMU_SCK), .imu_sdi(IMU_SDI), .imu_cs_n(IMU_CS), .imu_sdo(IMU_SDO), .imu_int1(IMU_INT1), .streaming(streaming), .any_fault(any_fault));

    // green: the clock is good (slowly blinking: this board alone is awake), sweeping, streaming; red: a fault of the controller, or the head has no supply although it was asked for
    reg [23:0] blink = 24'd0;
    always @(posedge clk) blink <= blink + 24'd1;
    assign LED1 = alive | (&blink[23:21]), LED2 = sweeping & alive, LED3 = streaming, LED4 = (any_fault & alive) | (HEAD_EN & ~HEAD_FLT);
endmodule
`default_nettype wire
