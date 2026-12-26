// uart_bridge.v for a wider bus: a second way in, for when the Ethernet does not answer or has no address yet. Text, so that a person can type it:
//
//      W 0204 00000001     write        answer: K, or ! if nothing is there
//      R 0204              read         answer: eight hex digits, or !
//      anything else, ended by a new line               answer: ?
//
// Spaces and carriage returns are ignored, letters may be small, every answer ends with a new line. 8 data bits, no parity, one stop bit, at clk / CLKS_PER_BIT.
`timescale 1ns/1ps
`default_nettype none
module uart_bus #(
    parameter CLKS_PER_BIT = 217                // 115,200 baud from 25 MHz
) (
    input  wire        clk,
    input  wire        rx,
    output reg         tx,
    output reg         req, we,
    output reg  [15:0] addr,
    output reg  [31:0] wdata,
    input  wire        ack, err,
    input  wire [31:0] rdat
);
    reg [1:0]  rx_q = 2'b11;
    reg [15:0] rx_cnt = 16'd0;
    reg [3:0]  rx_bit = 4'd0;                   // 0: idle, 1: start, 2 to 9: data, 10: stop
    reg [7:0]  rx_sh, rx_byte;
    reg        rx_valid = 1'b0;
    wire       rx_s = rx_q[1];
    always @(posedge clk) begin
        rx_q <= {rx_q[0], rx}; rx_valid <= 1'b0;
        if (rx_bit == 4'd0) begin if (!rx_s) begin rx_bit <= 4'd1; rx_cnt <= CLKS_PER_BIT / 2; end end
        else if (rx_cnt != 16'd0) rx_cnt <= rx_cnt - 16'd1;
        else begin
            rx_cnt <= CLKS_PER_BIT - 1;
            if (rx_bit == 4'd1) rx_bit <= rx_s ? 4'd0 : 4'd2;                                   // a start bit that did not last
            else if (rx_bit == 4'd10) begin rx_bit <= 4'd0; if (rx_s) begin rx_byte <= rx_sh; rx_valid <= 1'b1; end end
            else begin rx_sh <= {rx_s, rx_sh[7:1]}; rx_bit <= rx_bit + 4'd1; end
        end
    end
    reg [15:0] tx_cnt = 16'd0;
    reg [3:0]  tx_bit = 4'd0;
    reg [8:0]  tx_sh;
    reg        tx_go = 1'b0;
    reg [7:0]  tx_byte;
    wire       tx_busy = (tx_bit != 4'd0) | tx_go;
    initial begin tx = 1'b1; req = 1'b0; end
    always @(posedge clk) begin
        if (tx_bit == 4'd0) begin
            tx <= 1'b1;
            if (tx_go) begin tx <= 1'b0; tx_sh <= {1'b1, tx_byte}; tx_bit <= 4'd10; tx_cnt <= CLKS_PER_BIT - 1; end
        end else if (tx_cnt != 16'd0) tx_cnt <= tx_cnt - 16'd1;
        else begin
            tx_cnt <= CLKS_PER_BIT - 1; tx_bit <= tx_bit - 4'd1;
            if (tx_bit != 4'd1) begin tx <= tx_sh[0]; tx_sh <= {1'b1, tx_sh[8:1]}; end
        end
    end
    function [4:0] hex(input [7:0] c);
        hex = (c >= "0" && c <= "9") ? {1'b1, c[3:0]} : (c >= "A" && c <= "F" || c >= "a" && c <= "f") ? {1'b1, c[3:0] + 4'd9} : 5'd0;
    endfunction
    function [7:0] digit(input [3:0] n); digit = (n < 4'd10) ? {4'h3, n} : 8'h37 + {4'd0, n}; endfunction
    localparam C_NONE = 2'd0, C_W = 2'd1, C_R = 2'd2, C_BAD = 2'd3;
    reg [1:0]  cmd = C_NONE;
    reg [47:0] acc;
    reg [3:0]  ndig = 4'd0, ans = 4'd0;         // ans: characters still to send: 9 to 2 the digits, 1 the new line
    reg [31:0] ans_sh;
    reg [7:0]  ans_first;                       // 0: digits; else this character and then the new line
    wire [4:0] h = hex(rx_byte);
    always @(posedge clk) begin
        req <= 1'b0; tx_go <= 1'b0;
        if (rx_valid) begin
            if (rx_byte == "W" || rx_byte == "w") begin cmd <= (cmd == C_NONE) ? C_W : C_BAD; ndig <= 4'd0; end
            else if (rx_byte == "R" || rx_byte == "r") begin cmd <= (cmd == C_NONE) ? C_R : C_BAD; ndig <= 4'd0; end
            else if (h[4]) begin
                acc <= {acc[43:0], h[3:0]};
                if (cmd == C_NONE || ndig == 4'd12) cmd <= C_BAD; else ndig <= ndig + 4'd1;
            end else if (rx_byte == 8'h0A) begin
                cmd <= C_NONE;
                if (cmd == C_W && ndig == 4'd12) begin addr <= acc[47:32]; wdata <= acc[31:0]; we <= 1'b1; req <= 1'b1; end
                else if (cmd == C_R && ndig == 4'd4) begin addr <= acc[15:0]; we <= 1'b0; req <= 1'b1; end
                else if (cmd != C_NONE || ndig != 4'd0) begin ans_first <= "?"; ans <= 4'd2; end
                ndig <= 4'd0;
            end else if (rx_byte != " " && rx_byte != 8'h0D) cmd <= C_BAD;
        end
        if (ack) begin
            ans_sh <= rdat; ans_first <= err ? "!" : we ? "K" : 8'd0; ans <= (err || we) ? 4'd2 : 4'd9;
        end else if (ans != 4'd0 && !tx_busy) begin
            tx_go <= 1'b1; ans <= ans - 4'd1;
            if (ans == 4'd1) tx_byte <= 8'h0A;
            else if (ans_first != 8'd0) tx_byte <= ans_first;
            else begin tx_byte <= digit(ans_sh[31:28]); ans_sh <= {ans_sh[27:0], 4'd0}; end
        end
    end
endmodule
`default_nettype wire
