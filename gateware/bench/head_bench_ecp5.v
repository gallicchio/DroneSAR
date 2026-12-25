// head_bench_top on ECP5-2ADC-2DAC rev A (LFE5U-25F, CABGA256): the head's CLK jack into the board's CLK IN, the board's own
// 25 MHz oscillator as the second clock, the serial channel of its USB, and twelve loose leads from its two Pmod sockets to the
// head's header. Pins: ecp5_2adc_2dac.lpf beside this file. Built by ../build.sh; loaded once with no clock on CLK IN (2026-12-25): silent, as it should be.
`timescale 1ns/1ps
`default_nettype none
module head_bench_ecp5 (
    input  wire       clk_ext,            // CLK IN: the head's 50 MHz, squared by the board's comparator
    input  wire       clk_tcxo,           // 25 MHz
    input  wire       uart_rx,
    output wire       uart_tx,
    output wire       sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx_sel0, tx_sel1,
    input  wire       miso, ramp_flag, lock,
    output wire       sweep_tick, sweep_gate, sweep_ok, head_alive,       // for an oscilloscope
    output wire [3:0] led
);
    head_bench_top u_top (.clk50(clk_ext), .clk_aux(clk_tcxo), .uart_rx(uart_rx), .uart_tx(uart_tx),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel({tx_sel1, tx_sel0}),
        .sweep_tick(sweep_tick), .sweep_gate(sweep_gate), .sweep_ok(sweep_ok), .sweep_pol(), .head_alive(head_alive), .led(led));
endmodule
`default_nettype wire
