// One register of 16 bits in a chip on an I2C bus, read or written: [address, register, high, low]. The monitors have such registers; a serial memory answers with two bytes in a row.
// Open drain: `scl_low`, `sda_low` pull the wire down, the board's resistors lift it. A chip may hold SCL down; after 2 ms of that, or without an answer, `bad`.
// Before the first transfer nine clocks go out, for a chip that was left in the middle of a byte when the FPGA was loaded anew.
`timescale 1ns/1ps
`default_nettype none
module i2c_reg #(parameter QUARTER = 63) (      // clocks of a quarter of a bit: 99 kHz from 25 MHz
    input  wire        clk,
    input  wire        go, read,
    input  wire [6:0]  dev,
    input  wire [7:0]  register,
    input  wire [15:0] wdata,
    output reg  [15:0] rdata,
    output reg         busy, bad,
    output reg         scl_low, sda_low,
    input  wire        scl, sda
);
    // The transfer as a list of steps, each four quarters long: 0 start, 1 to 9 a byte and its answer, and so on
    localparam [2:0] IDLE = 3'd0, CLEAR = 3'd1, START = 3'd2, BYTE = 3'd3, STOP = 3'd4;
    reg [2:0]  st = CLEAR;
    reg [1:0]  ph = 2'd0;
    reg [7:0]  t = 8'd0;
    reg [15:0] held = 16'd0;
    reg [3:0]  n = 4'd0;                        // bit of the byte; 8: the answer
    reg [2:0]  k = 3'd0;                        // which byte
    reg        rd;
    reg [8:0]  sh;
    reg [1:0]  sc = 2'b11, sd = 2'b11;
    initial begin busy = 1'b1; bad = 1'b0; scl_low = 1'b0; sda_low = 1'b0; rdata = 16'd0; end
    wire       listen = rd && k >= 3'd3;        // the chip's turn
    wire [2:0] last = rd ? 3'd4 : 3'd3;
    reg  [7:0] nextb;
    always @* case (k)                          // what byte k + 1 is; for a read: address, register, address again, two of theirs
        3'd0: nextb = register;
        3'd1: nextb = rd ? {dev, 1'b1} : wdata[15:8];
        3'd2: nextb = rd ? 8'hFF : wdata[7:0];
        default: nextb = 8'hFF;
    endcase
    always @(posedge clk) begin
        sc <= {sc[0], scl}; sd <= {sd[0], sda};
        if (st == IDLE) begin
            t <= 8'd0; ph <= 2'd0; held <= 16'd0;
            if (go) begin busy <= 1'b1; bad <= 1'b0; rd <= read; st <= START; k <= 3'd0; n <= 4'd0; sh <= {dev, 1'b0, 1'b1}; end
        end else if (ph == 2'd2 && !sc[1] && !scl_low) begin                          // we let SCL go and it stays down
            held <= held + 16'd1;
            if (held == 16'd50000) begin st <= IDLE; busy <= 1'b0; bad <= 1'b1; sda_low <= 1'b0; end
        end else if (t != QUARTER - 1) t <= t + 8'd1;
        else begin
            t <= 8'd0; ph <= ph + 2'd1; held <= 16'd0;
            case (st)
                CLEAR: case (ph)
                    2'd0: scl_low <= 1'b1;
                    2'd2: scl_low <= 1'b0;
                    2'd3: if (n == 4'd8) begin st <= STOP; n <= 4'd0; end else n <= n + 4'd1;
                    default: ;
                endcase
                START: case (ph)                                                      // SCL may be low before (a second start): both up, then SDA down, then SCL
                    2'd0: sda_low <= 1'b0;
                    2'd1: scl_low <= 1'b0;
                    2'd2: sda_low <= 1'b1;
                    2'd3: begin scl_low <= 1'b1; st <= BYTE; end
                endcase
                BYTE: case (ph)
                    2'd0: sda_low <= ~sh[8];
                    2'd1: scl_low <= 1'b0;
                    2'd2: sh <= {sh[7:0], sd[1]};
                    2'd3: begin
                        scl_low <= 1'b1;
                        if (n != 4'd8) n <= n + 4'd1;
                        else begin
                            n <= 4'd0; k <= k + 3'd1;
                            if (listen) rdata <= {rdata[7:0], sh[8:1]};
                            else if (sh[0]) bad <= 1'b1;
                            if (k == last || (!listen && sh[0])) st <= STOP;
                            else if (rd && k == 3'd1) begin st <= START; sh <= {nextb, 1'b1}; end
                            else sh <= {nextb, ~(rd && k == 3'd2)};                   // of the chip's two bytes the first is answered, the second is not
                        end
                    end
                endcase
                STOP: case (ph)
                    2'd0: begin scl_low <= 1'b1; sda_low <= 1'b1; end
                    2'd1: scl_low <= 1'b0;
                    2'd2: sda_low <= 1'b0;
                    2'd3: begin st <= IDLE; busy <= 1'b0; end
                endcase
                default: st <= IDLE;
            endcase
        end
    end
endmodule
`default_nettype wire
