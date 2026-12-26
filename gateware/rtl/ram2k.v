// 2048 bytes, written on one clock and read on another; q follows raddr by two clocks.
// A block RAM instantiated by hand for its output register: what yosys infers has none, and at 125 MHz that is the difference between fast enough and not
// (from ECP5-2ADC-2DAC's rtl/eth_test.v, measured there: 124 to 138 MHz without, no longer the limit with it).
`timescale 1ns/1ps
`default_nettype none
module ram2k (
    input  wire        wclk, we,
    input  wire [10:0] waddr,
    input  wire [7:0]  wdata,
    input  wire        rclk,
    input  wire [10:0] raddr,
    output wire [7:0]  q
);
    wire nc;
    DP16KD #(
        .DATA_WIDTH_A(9), .DATA_WIDTH_B(9), .REGMODE_A("NOREG"), .REGMODE_B("OUTREG"),
        .RESETMODE("ASYNC"), .ASYNC_RESET_RELEASE("ASYNC"), .CSDECODE_A("0b000"), .CSDECODE_B("0b000"),
        .WRITEMODE_A("READBEFOREWRITE"), .WRITEMODE_B("READBEFOREWRITE"), .GSR("DISABLED")
    ) ram (
        .CLKA(wclk), .CEA(1'b1), .OCEA(1'b1), .WEA(we), .RSTA(1'b0), .CSA0(1'b0), .CSA1(1'b0), .CSA2(1'b0),
        .ADA0(1'b0), .ADA1(1'b0), .ADA2(1'b0), .ADA3(waddr[0]), .ADA4(waddr[1]), .ADA5(waddr[2]), .ADA6(waddr[3]), .ADA7(waddr[4]), .ADA8(waddr[5]),
        .ADA9(waddr[6]), .ADA10(waddr[7]), .ADA11(waddr[8]), .ADA12(waddr[9]), .ADA13(waddr[10]),
        .DIA0(wdata[0]), .DIA1(wdata[1]), .DIA2(wdata[2]), .DIA3(wdata[3]), .DIA4(wdata[4]), .DIA5(wdata[5]), .DIA6(wdata[6]), .DIA7(wdata[7]), .DIA8(1'b0),
        .DIA9(1'b0), .DIA10(1'b0), .DIA11(1'b0), .DIA12(1'b0), .DIA13(1'b0), .DIA14(1'b0), .DIA15(1'b0), .DIA16(1'b0), .DIA17(1'b0),
        .DOA0(), .DOA1(), .DOA2(), .DOA3(), .DOA4(), .DOA5(), .DOA6(), .DOA7(), .DOA8(), .DOA9(), .DOA10(), .DOA11(), .DOA12(), .DOA13(), .DOA14(), .DOA15(),
        .DOA16(), .DOA17(),
        .CLKB(rclk), .CEB(1'b1), .OCEB(1'b1), .WEB(1'b0), .RSTB(1'b0), .CSB0(1'b0), .CSB1(1'b0), .CSB2(1'b0),
        .ADB0(1'b0), .ADB1(1'b0), .ADB2(1'b0), .ADB3(raddr[0]), .ADB4(raddr[1]), .ADB5(raddr[2]), .ADB6(raddr[3]), .ADB7(raddr[4]), .ADB8(raddr[5]),
        .ADB9(raddr[6]), .ADB10(raddr[7]), .ADB11(raddr[8]), .ADB12(raddr[9]), .ADB13(raddr[10]),
        .DIB0(1'b0), .DIB1(1'b0), .DIB2(1'b0), .DIB3(1'b0), .DIB4(1'b0), .DIB5(1'b0), .DIB6(1'b0), .DIB7(1'b0), .DIB8(1'b0), .DIB9(1'b0), .DIB10(1'b0),
        .DIB11(1'b0), .DIB12(1'b0), .DIB13(1'b0), .DIB14(1'b0), .DIB15(1'b0), .DIB16(1'b0), .DIB17(1'b0),
        .DOB0(q[0]), .DOB1(q[1]), .DOB2(q[2]), .DOB3(q[3]), .DOB4(q[4]), .DOB5(q[5]), .DOB6(q[6]), .DOB7(q[7]), .DOB8(nc), .DOB9(), .DOB10(), .DOB11(),
        .DOB12(), .DOB13(), .DOB14(), .DOB15(), .DOB16(), .DOB17()
    );
    wire unused = nc;
endmodule
`default_nettype wire
