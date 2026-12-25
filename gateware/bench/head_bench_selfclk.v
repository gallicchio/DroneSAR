// The bench design with a clock of its own: the controller tried on ECP5-2ADC-2DAC rev A before there is a head. The 50 MHz that the head
// would give is made from the board's 25 MHz oscillator, leaves by CLK OUT (FPGA pin A2, through the board's buffer) and comes back by an
// SMA cable into CLK IN. Nothing else is connected; both Pmod sockets are empty.
//
// The host takes the clock away by holding the serial line low (a "break") for more than 10 ms, and gives it back by letting go: so the
// loss of the head's power, which is what clk_watch.v is for, can be tried by a program, as often as wanted.
//
// What this cannot show: two clocks that drift against each other. Here both come from one oscillator.
// Built by ../build.sh selfclk; the pins are ecp5_2adc_2dac.lpf and selfclk.lpf. (../build.sh selfclk_lock: the same with a pull-up on
// LOCK in place of the pull-down, so that the controller believes a synthesizer that never answers its trigger.)
// What is tried with them, step by step: firmware/test/try_board.py.
`timescale 1ns/1ps
`default_nettype none
module head_bench_selfclk #(
    parameter BREAK = 250_000,            // clocks of 25 MHz that the line must be low: 10 ms, 115 characters' time
    parameter CLKS_PER_BIT = 434          // 115,200 baud
) (
    input  wire       clk_ext,            // CLK IN
    input  wire       clk_tcxo,           // 25 MHz
    output wire       clk_out,            // CLK OUT
    input  wire       uart_rx,
    output wire       uart_tx,
    output wire       sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx_sel0, tx_sel1,
    input  wire       miso, ramp_flag, lock,
    output wire       sweep_tick, sweep_gate, sweep_ok, head_alive,
    output wire [3:0] led
);
    wire clk50, locked;                   // ecppll -i 25 -o 50: 25 x 2, the oscillator inside at 600 MHz
    (* FREQUENCY_PIN_CLKI="25" *) (* FREQUENCY_PIN_CLKOP="50" *)
    (* ICP_CURRENT="12" *) (* LPF_RESISTOR="8" *) (* MFG_ENABLE_FILTEROPAMP="1" *) (* MFG_GMCREF_SEL="2" *)
    EHXPLLL #(.PLLRST_ENA("DISABLED"), .INTFB_WAKE("DISABLED"), .STDBY_ENABLE("DISABLED"), .DPHASE_SOURCE("DISABLED"),
        .OUTDIVIDER_MUXA("DIVA"), .OUTDIVIDER_MUXB("DIVB"), .OUTDIVIDER_MUXC("DIVC"), .OUTDIVIDER_MUXD("DIVD"),
        .CLKI_DIV(1), .CLKOP_ENABLE("ENABLED"), .CLKOP_DIV(12), .CLKOP_CPHASE(5), .CLKOP_FPHASE(0), .FEEDBK_PATH("CLKOP"), .CLKFB_DIV(2))
    u_pll (.RST(1'b0), .STDBY(1'b0), .CLKI(clk_tcxo), .CLKOP(clk50), .CLKFB(clk50), .LOCK(locked),
        .PHASESEL0(1'b0), .PHASESEL1(1'b0), .PHASEDIR(1'b1), .PHASESTEP(1'b1), .PHASELOADREG(1'b1), .PLLWAKESYNC(1'b0), .ENCLKOP(1'b0));

    reg [1:0]  rx_q = 2'b11;
    reg [23:0] low  = 24'd0;
    reg        give = 1'b0;
    always @(posedge clk_tcxo) begin
        rx_q <= {rx_q[0], uart_rx};
        low  <= rx_q[1] ? 24'd0 : (low == BREAK) ? low : low + 24'd1;
        give <= locked & (low != BREAK);
    end
    reg [1:0] give_q = 2'b00;
    always @(posedge clk50) give_q <= {give_q[0], give};
    ODDRX1F u_out (.SCLK(clk50), .RST(1'b0), .D0(give_q[1]), .D1(1'b0), .Q(clk_out));     // whole pulses only, or none

    head_bench_top #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_top (.clk50(clk_ext), .clk_aux(clk_tcxo), .uart_rx(uart_rx), .uart_tx(uart_tx),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel({tx_sel1, tx_sel0}),
        .sweep_tick(sweep_tick), .sweep_gate(sweep_gate), .sweep_ok(sweep_ok), .sweep_pol(), .head_alive(head_alive), .led(led));
endmodule
`default_nettype wire
