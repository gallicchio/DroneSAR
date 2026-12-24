// The whole bench design (serial bridge and controller) joined to the models of the head, and driven by the host's own Python
// through two named pipes: every line that firmware/dronesar_head would send to a serial port arrives here as text, goes into the
// design's serial input bit by bit, and its answer goes back. Lines that begin with "!" are for this bench and not for the design:
//
//      !wait N         let N nanoseconds pass                                  answer: !
//      !droplock N     the synthesizer's lock detector falls for N ns, from now  answer: !
//      !power B        the head's supplies on (1) or off (0)                   answer: !
//      !viol           the models' count of broken rules, then each rule's     answer: twenty-six numbers
//      !peek           attenuator (quarter dB), transmit throw, amplifier on, LOCK, edges of CAL_CHOP so far, the design alive,
//                      the synthesizer's frequency in kHz
//      !quit
//
// Run by firmware/test/test_sim.py; +cmd=<pipe> +ans=<pipe>. The serial port runs at clk/8 here, so that a test is not all waiting.
`timescale 1ns/1ps
module tb_cosim;
    parameter CPB = 8;
    localparam BIT = CPB * 20;

    wire clk50, sck, mosi, pll_le, att_le, miso, ramp_trig, ramp_flag, lock, pa_en, cal_chop, uart_tx;
    wire [1:0] tx_sel;
    reg power = 0, uart_rx = 1;
    initial #1000 power = 1;                               // the FPGA is configured first; the head's supply comes a microsecond later
    head_model head (.clk50(clk50), .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig),
        .ramp_flag(ramp_flag), .lock(lock), .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .power(power));
    reg aux = 0; always #20.5 aux = ~aux;                // the bench board's own clock
    head_bench_top #(.CLKS_PER_BIT(CPB)) top (.clk50(clk50), .clk_aux(aux), .head_alive(), .uart_rx(uart_rx), .uart_tx(uart_tx),
        .sck(sck), .mosi(mosi), .pll_le(pll_le), .att_le(att_le), .miso(miso), .ramp_trig(ramp_trig), .ramp_flag(ramp_flag), .lock(lock),
        .pa_en(pa_en), .cal_chop(cal_chop), .tx_sel(tx_sel), .sweep_tick(), .sweep_gate(), .sweep_ok(), .sweep_pol(), .led());
`ifdef ALT
    defparam head.u_pll.RB_EDGE = 1, head.u_pll.CLK_WHILE_LE_HIGH = 0, head.u_pll.COMMIT_LAST_ON_LE = 0, head.u_pll.TRIG_SYNC_TICKS = 5,
             head.u_pll.TRIG_LATCHED = 1, head.u_pll.N_ACTS_ON_R16 = 1, head.u_pll.RAMP_START_ON_EN = 1, head.u_pll.RB_DELAY_NS = 12.0,
             head.u_pll.RB_MSB_FIRST = 0;
`endif
    // the three lines that the head lets float until its synthesizer is programmed have pull-downs at the FPGA
    pulldown (miso); pulldown (ramp_flag); pulldown (lock);

    integer fin, fout, code, i, arg, k;
    reg [8*200-1:0] cmdpath, anspath;
    reg [8*100-1:0] line;
    reg [7:0] ch, rxb;
    event got_line, drop;
    real drop_s;

    // what the design sends: characters to the pipe as they come, and a mark at each line's end
    always @(negedge uart_tx) begin : receive
        integer b;
        #(BIT * 1.5);
        for (b = 0; b < 8; b = b + 1) begin rxb[b] = uart_tx; #(BIT); end
        $fwrite(fout, "%c", rxb);
        if (rxb == 8'h0A) -> got_line;
    end
    always @(drop) head.u_pll.drop_lock(drop_s);
    integer chops = 0;
    always @(posedge cal_chop) chops = chops + 1;

    task send(input [7:0] c);
        integer b;
        begin
            uart_rx = 0; #(BIT);
            for (b = 0; b < 8; b = b + 1) begin uart_rx = c[b]; #(BIT); end
            uart_rx = 1; #(BIT);
        end
    endtask

    initial begin
        if (!$value$plusargs("cmd=%s", cmdpath) || !$value$plusargs("ans=%s", anspath)) begin $display("+cmd= and +ans= are needed"); $finish; end
        fin = $fopen(cmdpath, "r"); fout = $fopen(anspath, "w");
        #1500000;                                           // the watcher lets the design go; then the attenuator's first word
        forever begin
            code = $fgets(line, fin);
            if (code == 0) $finish;
            ch = line[8 * (code - 1) +: 8];
            if (ch == "!") begin
                if ($sscanf(line, "!wait %d", arg) == 1) begin #(arg); $fwrite(fout, "!\n"); end
                else if ($sscanf(line, "!droplock %d", arg) == 1) begin drop_s = arg * 1e-9; -> drop; $fwrite(fout, "!\n"); end
                else if ($sscanf(line, "!power %d", arg) == 1) begin power = arg[0]; $fwrite(fout, "!\n"); end
                else if (line[8 * (code - 2) +: 8] == "v") begin
                    $fwrite(fout, "%0d", head.n_viol);
                    for (k = 1; k <= 26; k = k + 1) $fwrite(fout, " %0d", head.viol[k]);
                    $fwrite(fout, "\n");
                end
                else if (line[8 * (code - 2) +: 8] == "p")
                    $fwrite(fout, "%0d %0d %0d %0d %0d %0d %0d\n", head.u_att.att_qdb, head.tx_throw, head.pa_on, lock, chops, top.head_alive,
                            $rtoi(head.u_pll.freq_hz / 1000.0));
                else $finish;
            end else begin
                for (i = code - 1; i >= 0; i = i - 1) send(line[8 * i +: 8]);
                @(got_line);
            end
            $fflush(fout);
        end
    end
endmodule
