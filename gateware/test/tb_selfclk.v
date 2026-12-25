// bench/head_bench_selfclk.v as it stands on the board, CLK OUT cabled to CLK IN and both Pmod sockets empty, driven through two named
// pipes by firmware/test/try_board.py sim: the script that will be run on the board is run here first, on the same steps.
//      !wait N    N nanoseconds pass        !brk N    the serial line is held low for N nanoseconds        !quit
//      !pins      sck mosi pll_le att_le ramp_trig pa_en cal_chop tx_sel1 tx_sel0 head_alive, and edges seen on pa_en so far
// The PLL and the output register are stand-ins that do what their data sheets say, not Lattice's models.
`timescale 1ns/1ps
module EHXPLLL #(parameter PLLRST_ENA="", INTFB_WAKE="", STDBY_ENABLE="", DPHASE_SOURCE="", OUTDIVIDER_MUXA="", OUTDIVIDER_MUXB="", OUTDIVIDER_MUXC="",
    OUTDIVIDER_MUXD="", CLKOP_ENABLE="", FEEDBK_PATH="", CLKI_DIV=1, CLKOP_DIV=1, CLKOP_CPHASE=0, CLKOP_FPHASE=0, CLKFB_DIV=1)
   (input RST, STDBY, CLKI, CLKFB, PHASESEL0, PHASESEL1, PHASEDIR, PHASESTEP, PHASELOADREG, PLLWAKESYNC, ENCLKOP, output reg CLKOP, output reg LOCK);
    initial begin CLKOP = 0; LOCK = 0; #20000 LOCK = 1; end
    always @(CLKI) begin CLKOP = 1; #10 CLKOP = 0; end          // 25 MHz in: a pulse of 10 ns at each of its edges, 50 MHz
endmodule
module ODDRX1F(input SCLK, RST, D0, D1, output reg Q);
    reg a, b; initial begin a = 0; b = 0; Q = 0; end
    always @(posedge SCLK) begin a <= D0; b <= D1; Q <= a; end
    always @(negedge SCLK) Q <= b;
endmodule
module tb_selfclk;
    parameter CPB = 8;
    localparam BIT = CPB * 20;
    reg tcxo = 0; always #20 tcxo = ~tcxo;
    reg uart_rx = 1; wire uart_tx, clk_out, sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx_sel0, tx_sel1, head_alive;
    wire miso, ramp_flag, lock;
    wire #3.0 clk_ext = clk_out;                                  // the cable and the two buffers, some of it
    pulldown (miso); pulldown (ramp_flag);
`ifdef LOCK_UP
    pullup (lock);
`else
    pulldown (lock);
`endif
    head_bench_selfclk #(.CLKS_PER_BIT(CPB)) top (.clk_ext(clk_ext), .clk_tcxo(tcxo), .clk_out(clk_out), .uart_rx(uart_rx), .uart_tx(uart_tx),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .ramp_trig(ramp_trig), .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel0(tx_sel0), .tx_sel1(tx_sel1),
        .miso(miso), .ramp_flag(ramp_flag), .lock(lock), .sweep_tick(), .sweep_gate(), .sweep_ok(), .head_alive(head_alive), .led());

    integer fin, fout, code, i, arg, pa = 0;
    reg [8*200-1:0] cmdpath, anspath;
    reg [8*100-1:0] line;
    reg [7:0] ch, rxb;
    event got_line;
    always @(posedge pa_en) pa = pa + 1;
    always @(negedge uart_tx) begin : receive
        integer b;
        #(BIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin rxb[b] = uart_tx; #(BIT); end
        $fwrite(fout, "%c", rxb);
        if (rxb == 8'h0A) -> got_line;
    end
    task send(input [7:0] c);
        integer b;
        begin uart_rx = 0; #(BIT); for (b = 0; b < 8; b = b + 1) begin uart_rx = c[b]; #(BIT); end uart_rx = 1; #(BIT); end
    endtask
    initial begin
        if (!$value$plusargs("cmd=%s", cmdpath) || !$value$plusargs("ans=%s", anspath)) begin $display("+cmd= and +ans= are needed"); $finish; end
        fin = $fopen(cmdpath, "r"); fout = $fopen(anspath, "w");
        #1500000;
        forever begin
            code = $fgets(line, fin);
            if (code == 0) $finish;
            ch = line[8 * (code - 1) +: 8];
            if (ch == "!") begin
                if ($sscanf(line, "!wait %d", arg) == 1) begin #(arg); $fwrite(fout, "!\n"); end
                else if ($sscanf(line, "!brk %d", arg) == 1) begin uart_rx = 0; #(arg); uart_rx = 1; $fwrite(fout, "!\n"); end
                else if (line[8 * (code - 2) +: 8] == "p")
                    $fwrite(fout, "%b%b%b%b%b%b%b%b%b%b %0d\n", sck, mosi, pll_le, att_le, ramp_trig, pa_en, cal_chop, tx_sel1, tx_sel0, head_alive, pa);
                else $finish;
            end else begin
                for (i = code - 1; i >= 0; i = i - 1) send(line[8 * i +: 8]);
                begin : answer                                    // or none within 3 ms, which is an empty line, as a serial port's time-out gives
                    fork
                        begin @(got_line); disable answer; end
                        begin #3000000; $fwrite(fout, "\n"); disable answer; end
                    join
                end
            end
            $fflush(fout);
        end
    end
endmodule
