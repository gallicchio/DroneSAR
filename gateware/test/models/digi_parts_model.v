// The chips around the digitizer's FPGA, as far as rtl/house.v and rtl/adc9251.v see them. From their data sheets; where a sheet is silent, it says so here.
`timescale 1ns/1ps

// The ECP5's thermometer: valid 70 us after the start pulse (here 2 us). The code comes from the bench.
module DTR (input STARTPULSE, output DTROUT0, output DTROUT1, output DTROUT2, output DTROUT3, output DTROUT4, output DTROUT5, output DTROUT6, output DTROUT7);
    reg [7:0] q = 8'd0;
    reg [5:0] temp = 6'd22;                      // 25 C; the bench changes it
    assign {DTROUT7, DTROUT6, DTROUT5, DTROUT4, DTROUT3, DTROUT2, DTROUT1, DTROUT0} = q;
    always @(posedge STARTPULSE) begin q[7] = 1'b0; #2000 q = {2'b10, temp}; end
endmodule

// A chip on an I2C bus: registers of 16 bits behind a pointer, or (BYTES) a memory of bytes, which answers nobody for WRITING ns after it was written to and whose upper half cannot be.
module i2c_chip #(parameter [6:0] ADDR = 7'h48, parameter BYTES = 0, parameter WRITING = 50000) (inout scl, inout sda, input here);
    reg [15:0] r [0:255];
    reg        act = 0, rd = 0, low = 0;
    reg [7:0]  sh, ptr = 0, hi, o;
    integer    cnt = 0, nb = 0, k, writes = 0;
    realtime   deaf = 0;
    initial for (k = 0; k < 256; k = k + 1) r[k] = 0;
    assign sda = low ? 1'b0 : 1'bz;
    always @(negedge sda) if (scl) begin act = here && $realtime >= deaf; cnt = 0; nb = 0; rd = 0; low = 0; end
    always @(posedge sda) if (scl) begin if (act && !rd && BYTES != 0 && nb > 2) deaf = $realtime + WRITING; act = 0; low = 0; end
    always @(posedge scl) if (act) begin
        if (cnt < 8) sh = {sh[6:0], sda}; else if (rd && nb > 0 && sda) act = 0;
        cnt = cnt + 1;
    end
    always @(negedge scl) if (act) begin
        if (cnt == 8) begin
            if (nb == 0) begin if (sh[7:1] == ADDR) begin low <= #300 1; rd = sh[0]; end else act = 0; end
            else if (!rd) begin
                low <= #300 1;
                if (nb == 1) ptr = sh; else if (nb == 2) hi = sh; else if (nb == 3 && BYTES == 0) begin r[ptr] = {hi, sh}; writes = writes + 1; end
                if (BYTES != 0 && nb >= 2 && ptr < 8'h80) r[ptr + nb - 2] = {8'd0, sh};
            end else low <= #300 0;
        end else if (cnt == 9 || (cnt > 0 && rd && nb > 0)) begin
            if (cnt == 9) begin cnt = 0; nb = nb + 1; end
            o = (BYTES != 0) ? r[ptr + nb - 1][7:0] : (nb[0] ? r[ptr][15:8] : r[ptr][7:0]);
            low <= #300 (rd && !o[7 - cnt]);
        end
    end else low <= #300 0;
endmodule

// The Ethernet chip's MDIO side at address 1: a register gives back what was written.
module mdio_chip (input mdc, inout mdio, input rst_n);
    reg [15:0] r [0:31];
    reg [31:0] sh = 0;
    integer    n = 0, ones = 0, k;
    reg        low = 0;
    initial begin for (k = 0; k < 32; k = k + 1) r[k] = 0; r[2] = 16'h001C; r[3] = 16'hC916; end
    assign mdio = low ? 1'b0 : 1'bz;
    always @(posedge mdc) if (rst_n) begin
        if (n == 0) begin if (mdio) ones = ones + 1; else if (ones >= 32) begin n = 1; sh = 0; end else ones = 0; end
        else begin sh = {sh[30:0], mdio}; n = n + 1; end
        // sh after n bits: 0, 1, op, chip, register, turn-round, data. Reading: the chip drives from the second turn-round bit on, after the clock's edge
        if (n == 14 && sh[12:10] == 3'b110 && sh[9:5] != 5'd1) begin n = 0; ones = 0; end
        if (n >= 15 && n < 32) begin
            if (n == 15) k = sh[5:1];
            if (rd_op) low <= #100 (n == 15) ? 1'b1 : ~r[k][31 - n];
        end
        if (n == 32) begin low <= #100 0; if (!rd_op && phy == 5'd1) r[k] = sh[15:0]; n = 0; ones = 0; end
    end
    reg rd_op = 0; reg [4:0] phy = 0;
    always @(negedge mdc) begin if (n == 4) rd_op = (sh[1:0] == 2'b10); if (n == 9) phy = sh[4:0]; end
endmodule

// AD9251: its registers over three wires, and two channels on the wires of one, as figure 3 draws it. What it cannot say: 3 ns is the only number that the sheet gives for the outputs' delay.
module ad9251_model (input clk, input signed [13:0] va, input signed [13:0] vb, input csb, input sclk, inout sdio, output reg dco, output reg [13:0] d, output reg over);
    reg [7:0]  m [0:511], act [0:511];           // {channel, register}
    reg [23:0] sh;
    reg        low = 1, drv = 0;
    integer    n = 0, k, resets = 0;
    real       late = 3.0, blur = 0.1;           // the data are no data from 0.9 ns before the clock's own time to `blur` after it (the sheet's skew: 0.1)
    task reset; begin
        for (k = 0; k < 512; k = k + 1) begin m[k] = 0; end
        for (k = 0; k < 2; k = k + 1) begin m[256*k + 0] = 8'h18; m[256*k + 1] = 8'h23; m[256*k + 2] = 8'h30; m[256*k + 5] = 8'h03; m[256*k + 8] = 8'h80; m[256*k + 9'h15] = 8'h22; end
        for (k = 0; k < 512; k = k + 1) act[k] = m[k];
    end endtask
    initial begin reset; dco = 0; d = 0; over = 0; end
    assign sdio = drv ? low : 1'bz;
    always @(negedge csb) begin n = 0; drv = 0; end
    always @(posedge csb) drv = 0;
    always @(posedge sclk) if (!csb) begin
        sh = {sh[22:0], sdio}; n = n + 1;
        if (n == 24 && !sh[23]) begin
            if (sh[15:8] == 8'hFF) begin if (sh[0]) for (k = 0; k < 512; k = k + 1) act[k] = m[k]; end
            else if (sh[15:8] == 8'h00) begin if (sh[5]) begin reset; resets = resets + 1; end end
            else if (sh[15:8] == 8'h05) begin m[5] = sh[7:0]; m[261] = sh[7:0]; end
            else begin if (m[5][0]) m[{1'b0, sh[15:8]}] = sh[7:0]; if (m[5][1]) m[{1'b1, sh[15:8]}] = sh[7:0]; end
        end
    end
    always @(negedge sclk) if (!csb && n >= 16 && n < 24 && sh[n - 1]) begin drv = 1; low <= #3 m[{~m[5][0], n == 16 ? sh[7:0] : sh[n - 16 +: 8]}][23 - n]; end
    // nine clocks from the sample to the wires
    reg signed [13:0] pa [0:8], pb [0:8];
    initial for (k = 0; k < 9; k = k + 1) begin pa[k] = 0; pb[k] = 0; end
    function [14:0] word(input ch, input signed [13:0] v);
        reg [13:0] o;
        begin
            case (act[{ch, 8'h0D}][3:0]) 4'd1: o = 14'h2000; 4'd2: o = 14'h3FFF; 4'd3: o = 14'h0000; default: o = {~v[13], v[12:0]}; endcase
            word = {v == 14'sh1FFF || v == 14'sh2000, (act[{ch, 8'h14}][1:0] == 2'b01) ? {~o[13], o[12:0]} : o};
        end
    endfunction
    integer i;
    wire inter = act[9'h014][5];
    always @(posedge clk) begin
        {over, d} <= #(late > 0.9 ? late - 0.9 : 0.0) 15'h5555 ^ d; {over, d} <= #(late + blur) word(1'b0, pa[8]);         // for a nanosecond nobody knows
        for (i = 8; i > 0; i = i - 1) pa[i] = pa[i-1];
        pa[0] = va;
    end
    reg signed [13:0] pbh;
    always @(posedge clk) begin pbh = pb[8]; for (i = 8; i > 0; i = i - 1) pb[i] = pb[i-1]; pb[0] = vb; end
    always @(negedge clk) if (inter) begin {over, d} <= #(late > 0.9 ? late - 0.9 : 0.0) 15'h2AAA ^ d; {over, d} <= #(late + blur) word(1'b1, pbh); end
    integer tap = 0;                             // the delay in a variable of its own: Verilator made 19 ns of the same sum written into the #( )
    real    dly = 3.0;
    always @(posedge clk) begin tap = {24'd0, act[9'h017]}; dly = late; if (tap >= 128) dly = late + 0.56 * $itor(tap % 8 + 1); end
    always @(posedge clk) dco <= #(dly) ~act[9'h016][7];
    always @(negedge clk) dco <= #(dly) act[9'h016][7];
endmodule
