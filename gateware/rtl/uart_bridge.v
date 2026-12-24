// A serial port in front of head_ctrl's registers, so that the first head can be brought up from any FPGA board with one free
// serial line and a terminal, with no processor and no bus in the FPGA. Text, so that a person can type it:
//
//      W 04 00000003     write 0x00000003 to register 0x04          answer: K
//      R 20              read register 0x20                         answer: eight hex digits
//      anything else, ended by a new line                           answer: ?
//
// Spaces and carriage returns are ignored, letters may be small, every answer ends with a new line. 8 data bits, no parity, one stop
// bit, at clk / CLKS_PER_BIT (434: 115,200 baud from 50 MHz).
`timescale 1ns/1ps
`default_nettype none
module uart_bridge #(
    parameter CLKS_PER_BIT = 434
) (
    input  wire        clk,
    input  wire        rst,
    input  wire        rx,
    output reg         tx,
    output reg         bus_we,
    output reg  [7:0]  bus_addr,
    output reg  [31:0] bus_wdata,
    input  wire [31:0] bus_rdata
);
    // ---------------------------------------------------------------- receive a byte
    reg [1:0]  rx_q;
    always @(posedge clk) rx_q <= {rx_q[0], rx};
    wire       rx_s = rx_q[1];
    reg [15:0] rx_cnt;
    reg [3:0]  rx_bit;                 // 0: idle, 1: start, 2 to 9: data, 10: stop
    reg [7:0]  rx_sh, rx_byte;
    reg        rx_valid;
    always @(posedge clk) begin
        rx_valid <= 1'b0;
        if (rst) begin rx_bit <= 0; rx_cnt <= 0; rx_sh <= 0; rx_byte <= 0; end
        else if (rx_bit == 0) begin
            if (!rx_s) begin rx_bit <= 4'd1; rx_cnt <= CLKS_PER_BIT / 2; end
        end else if (rx_cnt != 0) rx_cnt <= rx_cnt - 16'd1;
        else begin
            rx_cnt <= CLKS_PER_BIT - 1;
            if (rx_bit == 4'd1) begin if (rx_s) rx_bit <= 0; else rx_bit <= 4'd2; end        // a start bit that did not last
            else if (rx_bit == 4'd10) begin rx_bit <= 0; if (rx_s) begin rx_byte <= rx_sh; rx_valid <= 1'b1; end end
            else begin rx_sh <= {rx_s, rx_sh[7:1]}; rx_bit <= rx_bit + 4'd1; end
        end
    end

    // ---------------------------------------------------------------- send a byte
    reg [15:0] tx_cnt;
    reg [3:0]  tx_bit;                 // 0: idle; else bits left, start and stop included
    reg [8:0]  tx_sh;
    reg        tx_go;
    reg [7:0]  tx_byte;
    wire       tx_busy = (tx_bit != 0) | tx_go;
    always @(posedge clk) begin
        if (rst) begin tx <= 1'b1; tx_bit <= 0; tx_cnt <= 0; tx_sh <= 9'h1FF; end
        else if (tx_bit == 0) begin
            tx <= 1'b1;
            if (tx_go) begin tx <= 1'b0; tx_sh <= {1'b1, tx_byte}; tx_bit <= 4'd10; tx_cnt <= CLKS_PER_BIT - 1; end
        end else if (tx_cnt != 0) tx_cnt <= tx_cnt - 16'd1;
        else begin
            tx_cnt <= CLKS_PER_BIT - 1; tx_bit <= tx_bit - 4'd1;
            if (tx_bit != 4'd1) begin tx <= tx_sh[0]; tx_sh <= {1'b1, tx_sh[8:1]}; end
        end
    end

    // ---------------------------------------------------------------- the commands
    function [4:0] hex(input [7:0] c);            // bit 4: it is a hex digit
        if (c >= "0" && c <= "9")      hex = {1'b1, c[3:0]};
        else if (c >= "A" && c <= "F") hex = {1'b1, c[3:0] + 4'd9};
        else if (c >= "a" && c <= "f") hex = {1'b1, c[3:0] + 4'd9};
        else                           hex = 5'd0;
    endfunction
    function [7:0] digit(input [3:0] n);
        digit = (n < 4'd10) ? (8'h30 + {4'd0, n}) : (8'h41 + {4'd0, n} - 8'd10);
    endfunction

    localparam C_NONE = 0, C_W = 1, C_R = 2, C_BAD = 3;
    reg [1:0]  cmd;
    reg [39:0] acc;
    reg [3:0]  ndig;
    reg [3:0]  ans;                    // answers still to send: 9 to 2 the digits, 1 the new line, 0 nothing
    reg [31:0] ans_sh;
    reg [7:0]  ans_first;              // 0: digits; else this character and then the new line
    reg [1:0]  rd_wait;
    wire [4:0] h = hex(rx_byte);

    always @(posedge clk) begin
        bus_we <= 1'b0; tx_go <= 1'b0;
        if (rst) begin
            cmd <= C_NONE; acc <= 0; ndig <= 0; ans <= 0; ans_sh <= 0; ans_first <= 0; rd_wait <= 0;
            bus_addr <= 0; bus_wdata <= 0; tx_byte <= 0;
        end else begin
            if (rx_valid) begin
                if (rx_byte == "W" || rx_byte == "w") begin cmd <= (cmd == C_NONE) ? C_W : C_BAD; acc <= 0; ndig <= 0; end
                else if (rx_byte == "R" || rx_byte == "r") begin cmd <= (cmd == C_NONE) ? C_R : C_BAD; acc <= 0; ndig <= 0; end
                else if (h[4]) begin
                    acc <= {acc[35:0], h[3:0]};
                    if (cmd == C_NONE || ndig == 4'd10) cmd <= C_BAD; else ndig <= ndig + 4'd1;
                end else if (rx_byte == 8'h0A) begin
                    cmd <= C_NONE;
                    if (cmd == C_W && ndig == 4'd10) begin
                        bus_addr <= acc[39:32]; bus_wdata <= acc[31:0]; bus_we <= 1'b1; ans_first <= "K"; ans <= 4'd2;
                    end else if (cmd == C_R && ndig == 4'd2) begin
                        bus_addr <= acc[7:0]; rd_wait <= 2'd3;
                    end else if (cmd != C_NONE || ndig != 0) begin ans_first <= "?"; ans <= 4'd2; end
                end else if (rx_byte != " " && rx_byte != 8'h0D) cmd <= C_BAD;
            end
            // a read: the address stands for two clocks, then the answer is taken
            if (rd_wait != 0) begin
                rd_wait <= rd_wait - 2'd1;
                if (rd_wait == 2'd1) begin ans_sh <= bus_rdata; ans_first <= 8'd0; ans <= 4'd9; end
            end
            if (ans != 0 && !tx_busy) begin
                tx_go <= 1'b1; ans <= ans - 4'd1;
                if (ans == 4'd1) tx_byte <= 8'h0A;
                else if (ans_first != 0) tx_byte <= ans_first;
                else begin tx_byte <= digit(ans_sh[31:28]); ans_sh <= {ans_sh[27:0], 4'd0}; end
            end
        end
    end
endmodule
`default_nettype wire
