// bench/bench_a.v as it stands on the board: the cables, the two DACs and ADCs as the FPGA's pins see them, the serial line and the Ethernet, both played from Python.
//      X 6 c / X 7 0   the serial line's characters, as in tb_core.v
// The converters: the DAC takes its code at its clock's rising edge; the ADC samples at its clock's rising edge and shows the result seven clocks later, 4 ns after an edge
// (its data sheet: 2 to 6). In between, half a step of noise and a gain of 0.98, so that the two receivers differ as they will.
`timescale 1ns/1ps
module tb_bench_a;
    reg clk = 0;
    always #20.002 clk = ~clk;
    wire rst_n, rxc, rx_ctl, txc, tx_ctl;
    wire [3:0] rxd, txd;
    wire_pipe w (.txc(txc), .tx_ctl(tx_ctl), .txd(txd), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .rst_n(rst_n));
    wire co, aca, acb, d1c, d1w, d2c, d2w, uart_tx;
    reg  cable = 0, uart_rx = 1;
    always @(co) cable <= #7.0 co;
    wire [13:0] d1, d2;
    reg [11:0] ada = 12'h800, adb = 12'h800;
    bench_a #(.VERSION(32'h20261225), .CLKS_PER_BIT(8), .WATCH_GOOD(4), .SECOND(25_000), .RESET_MS(1), .MS(25), .QUARTER(8)) dut (.clk_tcxo(clk), .clk_ext(cable), .clk_out(co), .uart_rx(uart_rx), .uart_tx(uart_tx),
        .eth_rxc(rxc), .eth_rx_ctl(rx_ctl), .eth_rxd(rxd), .eth_txc(txc), .eth_tx_ctl(tx_ctl), .eth_txd(txd), .eth_rst_n(rst_n), .eth_mdc(mdc), .eth_mdio(mdio), .i2c_scl(scl), .i2c_sda(sda),
        .adc_a_clk(aca), .adc_b_clk(acb), .adc_dcs(), .adc_dfs(), .adc_pdwn_a(), .adc_pdwn_b(), .adc_a_d(ada), .adc_b_d(adb), .adc_a_otr(1'b0), .adc_b_otr(1'b0),
        .dac_p1_d(d1), .dac_p2_d(d2), .dac_clk1(d1c), .dac_wrt1(d1w), .dac_clk2(d2c), .dac_wrt2(d2w), .dac_mode(), .dac_sleep(), .usb_pullup(), .led0(), .led1(), .led2(), .led3());
    wire mdc, mdio, scl, sda;
    pullup (mdio); pullup (scl); pullup (sda);
    mdio_chip phy (.mdc(mdc), .mdio(mdio), .rst_n(rst_n));
    i2c_chip #(.ADDR(7'h60)) c60 (.scl(scl), .sda(sda), .here(1'b1));
    real va = 0, vb = 0;
    always @(posedge d1c) va = ($itor(d1) - 8192.0) * 0.98;
    always @(posedge d2c) vb = ($itor(d2) - 8192.0) * 0.98;
    reg [11:0] pa [0:7], pb [0:7];
    integer k, j, seed = 5;
    initial for (k = 0; k < 8; k = k + 1) begin pa[k] = 12'h800; pb[k] = 12'h800; end
    function [11:0] code(input real v, input integer r); code = $rtoi(v / 4.0 + 2048.5 + $itor(r % 1000) / 1000.0); endfunction
    always @(posedge aca) begin
        ada <= #4.0 pa[6]; adb <= #4.0 pb[6];
        for (k = 6; k > 0; k = k - 1) begin pa[k] = pa[k-1]; pb[k] = pb[k-1]; end
        pa[0] = code(va, $random(seed)); pb[0] = code(vb, $random(seed));
    end
    reg [7:0] chars [0:255];
    reg [7:0] rxb;
    integer cw = 0, cr = 0;
    localparam real BIT = 8 * 40.004;
    always @(negedge uart_tx) begin : back
        integer b;
        #(BIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin rxb[b] = uart_tx; #(BIT); end
        chars[cw % 256] = rxb; cw = cw + 1;
    end
    always @(w.x) begin
        w.xr = 0;
        case (w.xa)
            6: begin uart_rx = 0; #(BIT); for (j = 0; j < 8; j = j + 1) begin uart_rx = w.xb[j]; #(BIT); end uart_rx = 1; #(BIT); end
            7: if (cr != cw) begin w.xr = chars[cr % 256]; cr = cr + 1; end
            default: ;
        endcase
        -> w.xdone;
    end
endmodule
