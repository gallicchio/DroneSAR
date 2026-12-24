// The serial bridge alone, in front of the controller's registers: what a person types, and what must come back.
`timescale 1ns/1ps
module tb_uart;
    parameter CPB = 8;
    localparam BIT = CPB * 20;
    real half = 10.0; reg on = 1;
    reg clk = 0; always #(half) clk = on ? ~clk : clk;
    reg uart_rx = 1; wire uart_tx;
    reg aux = 0; always #20.5 aux = ~aux;                // 24.4 MHz: the bench board's own clock, not quite half of the head's
    head_bench_top #(.CLKS_PER_BIT(CPB)) top (.clk50(clk), .clk_aux(aux), .head_alive(), .uart_rx(uart_rx), .uart_tx(uart_tx), .miso(1'b0), .ramp_flag(1'b0), .lock(1'b0),
        .sck(), .mosi(), .pll_le(), .att_le(), .ramp_trig(), .pa_en(), .cal_chop(), .tx_sel(), .sweep_tick(), .sweep_gate(), .sweep_ok(), .sweep_pol(), .led());

    reg [8*16-1:0] got; integer ngot; reg [7:0] rxb; event got_line;
    always @(negedge uart_tx) begin : receive
        integer b;
        #(BIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin rxb[b] = uart_tx; #(BIT); end
        if (rxb == 8'h0A) -> got_line; else begin got = {got[8*15-1:0], rxb}; ngot = ngot + 1; end
    end
    task send(input [7:0] c);
        integer b;
        begin uart_rx = 0; #(BIT); for (b = 0; b < 8; b = b + 1) begin uart_rx = c[b]; #(BIT); end uart_rx = 1; #(BIT); end
    endtask
    integer fails = 0;
    task watch(input want, input [8*30-1:0] what);
        if (top.head_alive !== want || (!want && (uart_tx !== 1'b1 || top.sck || top.pa_en))) begin
            fails = fails + 1; $display("FAIL the watcher, %0s: alive %b", what, top.head_alive);
        end else $display("ok   the watcher, %0s: alive %b", what, top.head_alive);
    endtask
    task ask(input [8*20-1:0] text, input [8*16-1:0] want);
        integer i; reg started;
        begin
            got = 0; ngot = 0; started = 0;
            for (i = 19; i >= 0; i = i - 1) if (text[8*i +: 8] != 0) send(text[8*i +: 8]);
            send(8'h0A);
            @(got_line);
            if (got !== want) begin fails = fails + 1; $display("FAIL %0s: got '%0s', wanted '%0s'", text, got, want); end
            else $display("ok   %0s -> %0s", text, got);
        end
    endtask

    initial begin
        #1500000;                                        // the watcher lets the design go 0.66 ms after the clock starts
        ask("R 00", "44534331");
        ask("W 0C 00000020", "K");
        ask("R 0C", "00000020");
        ask("w 18 0000abCD", "K");
        ask("r18", "0000ABCD");
        ask("R  0C \015", "00000020");
        ask("W 0C 20", "?");
        ask("X 00", "?");
        ask("R 0C 00", "?");
        ask("WR 0C", "?");
        ask("R 08", "0000D6D8");
        ask("R 10", "00000258");
        ask("W 10 00000001", "K");
        ask("R 10", "00000190");
        // the watcher: the head's clock still, back, too fast, too slow
        watch(1, "running");
        on = 0;       #20000;   watch(0, "the clock still for 20 us");
        on = 1;       #1000000; watch(1, "back for a millisecond");
        ask("R 00", "44534331");
        ask("R 0C", "0000007F");                         // and the controller began again: the 8 dB written above is gone
        half = 6.25;  #30000;   watch(0, "at 80 MHz for 30 us");
        half = 10.0;  #1000000; watch(1, "at 50 MHz again");
        half = 16.67; #30000;   watch(0, "at 30 MHz for 30 us");
        half = 10.0;  #1000000; watch(1, "at 50 MHz again");
        half = 10.4;  #1000000; watch(1, "4 % slow: within the window");
        if (fails) $display("tb_uart: %0d FAILED", fails); else $display("tb_uart: all ok");
        $finish;
    end
    initial begin #80000000; $display("tb_uart: FAILED, no answer"); $finish; end
endmodule
