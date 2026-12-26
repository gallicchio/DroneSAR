// 25 MHz to 125 MHz (the Ethernet) and 50 MHz, from one oscillator at 500 MHz inside. After ECP5-2ADC-2DAC's gateware/bringup/rtl/pll_sys.v, whose two frequencies were measured.
`timescale 1ns/1ps
`default_nettype none
module pll_25 (input wire clkin, output wire clk125, output wire clk50, output wire locked);
    (* FREQUENCY_PIN_CLKI="25" *) (* FREQUENCY_PIN_CLKOP="125" *) (* FREQUENCY_PIN_CLKOS="50" *)
    (* ICP_CURRENT="12" *) (* LPF_RESISTOR="8" *) (* MFG_ENABLE_FILTEROPAMP="1" *) (* MFG_GMCREF_SEL="2" *)
    EHXPLLL #(.PLLRST_ENA("DISABLED"), .INTFB_WAKE("DISABLED"), .STDBY_ENABLE("DISABLED"), .DPHASE_SOURCE("DISABLED"),
        .OUTDIVIDER_MUXA("DIVA"), .OUTDIVIDER_MUXB("DIVB"), .OUTDIVIDER_MUXC("DIVC"), .OUTDIVIDER_MUXD("DIVD"),
        .CLKI_DIV(1), .CLKOP_ENABLE("ENABLED"), .CLKOP_DIV(4), .CLKOP_CPHASE(1), .CLKOP_FPHASE(0),
        .CLKOS_ENABLE("ENABLED"), .CLKOS_DIV(10), .CLKOS_CPHASE(1), .CLKOS_FPHASE(0), .FEEDBK_PATH("CLKOP"), .CLKFB_DIV(5))
    u (.RST(1'b0), .STDBY(1'b0), .CLKI(clkin), .CLKOP(clk125), .CLKOS(clk50), .CLKFB(clk125), .LOCK(locked),
        .PHASESEL0(1'b0), .PHASESEL1(1'b0), .PHASEDIR(1'b1), .PHASESTEP(1'b1), .PHASELOADREG(1'b1), .PLLWAKESYNC(1'b0),
        .ENCLKOP(1'b0), .ENCLKOS(1'b0), .ENCLKOS2(1'b0), .ENCLKOS3(1'b0), .CLKOS2(), .CLKOS3(), .INTLOCK(), .REFCLK(), .CLKINTFB());
endmodule
`default_nettype wire
