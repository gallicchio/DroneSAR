// The whole digitizer (rtl/digi_top.v) among models of what stands around its FPGA: the head and its supply switch, the clock's selector, both converters, the monitors, the board's address,
// the Ethernet chip's management side. The host is Python behind the cable. The converters see build/echo_in.hex, one line a clock from each trigger on: {q2, i2, q1, i1}.
//      X 1 b   a short behind the head's switch       X 2 n   the thermometer's code        X 3 0   what is on: {test clock moved, V6H, CLK_SEL, DRV_EN, HEAD_EN}
//      X 4 0   the lines to the head as they are      X 5 n   broken rules at the head      X 6 n   a supply's clock, 0 SYNC6, 1 SYNC3, 2 SYNC1: {high, period} in ns, last seen
//      X 7 n   how long, in ns: 0 the Ethernet chip's reset, 1 from the head's supply to the first line that rose, 2 from PA_EN's fall to the supply's, 3 from the supply's switch to the permission for the lines
//      X 8 n   converter register {converter, channel, register[7:0]} as it acts               X 9 b   the address chip answers       X 10 n  the converters' delay, in tenths of a ns
//      X 11 0  how often a converter's port moved in a sweep       X 12 n  how long after its clock a converter's data are still blurred, tenths of a ns     X 13 n  the MDIO chip's register
//      X 14 0  what the two monitors were told     X 15 v  what they shall answer
`timescale 1ns/1ps
module tb_digi;
    reg clk = 0;
    always #20.003 clk = ~clk;
    wire rst_w, rxc, rx_ctl, txc, tx_ctl;
    wire [3:0] rxd, txd;
    wire eth_rst;
    pullup (eth_rst);
    wire_pipe w (.txc(txc), .tx_ctl(tx_ctl), .txd(txd), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .rst_n(eth_rst));

    // ---- the head behind its switch, and whose clock it is
    reg  short_ = 0, v6h = 0, latched = 0;
    wire head_en, drv_en, clk_sel, test_clk, h50;
    wire sck, mosi, pll_le, att_le, miso, ramp_trig, ramp_flag, lock, pa_en, cal_chop, tx0, tx1;
    always @(posedge head_en) begin #20000 if (head_en && !short_) v6h = 1; else if (head_en) latched = 1; end      // into a short it gives up
    always @(negedge head_en) begin latched = 0; #500 v6h = 0; end
    always @(posedge short_) if (head_en) begin latched = 1; v6h = 0; end
    wire flt_n = ~latched;
    head_model head (.clk50(h50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig),
        .ramp_flag(ramp_flag), .lock(lock), .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel({tx1, tx0}), .power(v6h));
    pulldown (miso); pulldown (ramp_flag); pulldown (lock);
    wire muxed = clk_sel ? test_clk : (h50 & v6h);
    reg  c_fpga = 0, c_adc = 0;
    always @(muxed) c_fpga <= #1.2 muxed;
    always @(muxed) c_adc <= #1.0 muxed;

    // ---- what the converters see
    reg [55:0] echo [0:65535];
    reg [55:0] now4 = 0;
    reg [15:0] at = 16'hFFFF;
    reg        tr = 0;
    initial $readmemh("build/echo_in.hex", echo);
    always @(negedge c_adc) begin tr <= ramp_trig; at <= (ramp_trig && !tr) ? 16'd0 : (at == 16'hFFFF) ? at : at + 16'd1; now4 <= echo[(ramp_trig && !tr) ? 16'd0 : (at == 16'hFFFF) ? at : at + 16'd1]; end
    wire asclk, csa, csb, asdio, adco, bdco, aor, bor;
    wire [13:0] ad, bd;
    pulldown (asdio);
    ad9251_model ua (.clk(c_adc), .va(now4[13:0]), .vb(now4[27:14]), .csb(csa), .sclk(asclk), .sdio(asdio), .dco(adco), .d(ad), .over(aor));
    ad9251_model ub (.clk(c_adc), .va(now4[41:28]), .vb(now4[55:42]), .csb(csb), .sclk(asclk), .sdio(asdio), .dco(bdco), .d(bd), .over(bor));

    // ---- the small buses
    wire msda, mscl, hsda, hscl, mdio, mdc;
    pullup (msda); pullup (mscl); pullup (hsda); pullup (hscl); pullup (mdio);
    reg  here = 1;
    i2c_chip #(.ADDR(7'h40)) c40 (.scl(mscl), .sda(msda), .here(1'b1));
    i2c_chip #(.ADDR(7'h48)) c48 (.scl(mscl), .sda(msda), .here(1'b1));
    i2c_chip #(.ADDR(7'h49)) c49 (.scl(mscl), .sda(msda), .here(1'b1));
    i2c_chip #(.ADDR(7'h50), .BYTES(1)) c50 (.scl(mscl), .sda(msda), .here(here));
    i2c_chip #(.ADDR(7'h48)) h48 (.scl(hscl), .sda(hsda), .here(v6h));
    i2c_chip #(.ADDR(7'h49)) h49 (.scl(hscl), .sda(hsda), .here(v6h));
    i2c_chip #(.ADDR(7'h50), .BYTES(1)) hrom (.scl(hscl), .sda(hsda), .here(v6h));
    mdio_chip phy (.mdc(mdc), .mdio(mdio), .rst_n(eth_rst));
    initial begin
        #1 c50.r[8'hFA] = 16'h00; c50.r[8'hFB] = 16'h04; c50.r[8'hFC] = 16'hA3; c50.r[8'hFD] = 16'h12; c50.r[8'hFE] = 16'h34; c50.r[8'hFF] = 16'h56;
        c40.r[1] = 16'd4000; c40.r[2] = 16'd12800; c48.r[1] = 16'h8583; c49.r[1] = 16'h8583; h48.r[0] = 16'h1234; h49.r[0] = 16'd5600;
        hrom.r[8'hFA] = 16'h00; hrom.r[8'hFB] = 16'h04; hrom.r[8'hFC] = 16'hA3; hrom.r[8'hFD] = 16'h65; hrom.r[8'hFE] = 16'h43; hrom.r[8'hFF] = 16'h21;
    end

    wire sync6, sync3, sync1, uart_tx, gtx, gmark, isck, isdi, ics, isdo, iint;
    ism330_model imu (.sck(isck), .sdi(isdi), .cs_n(ics), .sdo(isdo), .int1(iint), .flag(ramp_flag));
    digi_top #(.VERSION(32'h20261225), .CLKS_PER_BIT(8), .WATCH_GOOD(4), .SECOND(25_000), .MS(25), .QUARTER(4), .TICK(4)) dut (.CLK25(clk), .CLK50P(c_fpga),
        .ADA_D0(ad[0]), .ADA_D1(ad[1]), .ADA_D2(ad[2]), .ADA_D3(ad[3]), .ADA_D4(ad[4]), .ADA_D5(ad[5]), .ADA_D6(ad[6]), .ADA_D7(ad[7]), .ADA_D8(ad[8]), .ADA_D9(ad[9]), .ADA_D10(ad[10]),
        .ADA_D11(ad[11]), .ADA_D12(ad[12]), .ADA_D13(ad[13]), .ADA_OR(aor), .ADA_DCO(adco),
        .ADB_D0(bd[0]), .ADB_D1(bd[1]), .ADB_D2(bd[2]), .ADB_D3(bd[3]), .ADB_D4(bd[4]), .ADB_D5(bd[5]), .ADB_D6(bd[6]), .ADB_D7(bd[7]), .ADB_D8(bd[8]), .ADB_D9(bd[9]), .ADB_D10(bd[10]),
        .ADB_D11(bd[11]), .ADB_D12(bd[12]), .ADB_D13(bd[13]), .ADB_OR(bor), .ADB_DCO(bdco), .ADC_SCLK(asclk), .ADC_CSA(csa), .ADC_CSB(csb), .ADC_SDIO(asdio),
        .ETH_RXC(rxc), .ETH_RXD0(rxd[0]), .ETH_RXD1(rxd[1]), .ETH_RXD2(rxd[2]), .ETH_RXD3(rxd[3]), .ETH_RXCTL(rx_ctl), .ETH_TXC(txc), .ETH_TXCTL(tx_ctl), .ETH_TXD0(txd[0]), .ETH_TXD1(txd[1]),
        .ETH_TXD2(txd[2]), .ETH_TXD3(txd[3]), .ETH_MDC(mdc), .ETH_MDIO(mdio), .ETH_RST(eth_rst),
        .SCK(sck), .MOSI(mosi), .PLL_LE(pll_le), .ATT_LE(att_le), .RAMP_TRIG(ramp_trig), .PA_EN(pa_en), .CAL_CHOP(cal_chop), .TX_SEL0(tx0), .TX_SEL1(tx1), .MISO(miso), .RAMP_FLAG(ramp_flag),
        .LOCK(lock), .HEAD_FLT(flt_n), .HEAD_EN(head_en), .DRV_EN(drv_en), .CLK_SEL(clk_sel), .TEST_CLK(test_clk), .SDA(hsda), .SCL(hscl), .MON_SDA(msda), .MON_SCL(mscl),
        .SYNC6(sync6), .SYNC3(sync3), .SYNC1(sync1), .GNSS_TX(gtx), .GNSS_MARK(gmark), .GNSS_RX(1'b1), .GNSS_PPS(1'b0), .AP_RX(1'b1), .UART_TXD(1'b1), .UART_RXD(uart_tx),
        .IMU_SCK(isck), .IMU_SDI(isdi), .IMU_CS(ics), .IMU_SDO(isdo), .IMU_INT1(iint), .LED1(), .LED2(), .LED3(), .LED4());

    // ---- watching
    real t_up [0:2], high [0:2], per [0:2], t_rst = 0, t_reg = 0, t_v = 0, t_line = 0, t_pa = 0, t_off = 0, t_en = 0, t_ok = 0;
    integer k, moved = 0, tests = 0;
    initial for (k = 0; k < 3; k = k + 1) begin t_up[k] = 0; high[k] = 0; per[k] = 0; end
    wire [2:0] sy = {sync1, sync3, sync6};
    genvar g;
    generate for (g = 0; g < 3; g = g + 1) begin : s
        always @(posedge sy[g]) begin per[g] = $realtime - t_up[g]; t_up[g] = $realtime; end
        always @(negedge sy[g]) high[g] = $realtime - t_up[g];
    end endgenerate
    always @(posedge eth_rst) t_rst = $realtime;
    always @(posedge dut.u_house.eth_ready) t_reg = $realtime;
    always @(posedge v6h) begin t_v = $realtime; t_line = 0; end
    wire any = sck | mosi | pll_le | att_le | ramp_trig | pa_en | cal_chop | tx0 | tx1;
    integer early = 0;
    always @(posedge any) begin if (t_line == 0) t_line = $realtime; if (!v6h) early = early + 1; end
    always @(negedge pa_en) t_pa = $realtime;
    always @(negedge head_en) t_off = $realtime;
    always @(posedge head_en) t_en = $realtime;
    always @(posedge dut.head_ok) t_ok = $realtime;
    always @(posedge asclk) if (ramp_flag) moved = moved + 1;
    always @(posedge test_clk) tests = tests + 1;
    reg [31:0] arg;
    always @(w.x) begin
        arg = w.xb; w.xr = 0;
        case (w.xa)
            1: short_ = arg[0];
            2: dut.u_house.u_dtr.temp = arg[5:0];
            3: w.xr = {tests[15:0], 12'd0, v6h, clk_sel, drv_en, head_en};
            4: w.xr = {early[15:0], 7'd0, sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx1, tx0};
            5: w.xr = (arg == 0) ? head.n_viol : head.viol[arg];
            6: begin k = $rtoi(high[arg] + 0.5); w.xr = $rtoi(per[arg] + 0.5); w.xr = w.xr | (k << 16); end
            7: w.xr = $rtoi(arg == 0 ? t_rst : arg == 1 ? t_line - t_v : arg == 2 ? t_off - t_pa : arg == 3 ? t_ok - t_en : t_reg - t_rst);
            8: w.xr = arg[9] ? ub.act[arg[8:0]] : ua.act[arg[8:0]];
            9: here = arg[0];
            10: begin ua.late = arg / 10.0; ub.late = arg / 10.0; end
            11: w.xr = moved;
            12: begin ua.blur = arg / 10.0; ub.blur = arg / 10.0; end
            13: w.xr = phy.r[arg[4:0]];
            14: w.xr = {c49.r[1], c48.r[1]};
            16: h48.r[0] = arg[15:0];
            15: begin if (arg[31]) c49.r[0] = arg[15:0]; else c48.r[0] = arg[15:0]; end
            default: ;
        endcase
        -> w.xdone;
    end
endmodule
