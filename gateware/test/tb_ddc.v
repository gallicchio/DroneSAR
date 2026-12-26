// The down-converter against ../dsp/ddc_design.py: build/ddc_in.hex holds a line a clock {start, up, i, q}, what comes out goes to build/ddc_out.txt.
// test_ddc.py writes the one and reads the other.
`timescale 1ns/1ps
module tb_ddc;
    reg clk = 0;
    always #10 clk = ~clk;
    reg [31:0] lines [0:199999];
    integer    n, f, k;
    reg        start = 0, up = 0;
    reg signed [13:0] i = 0, q = 0;
    wire mv, ov, of, oc;
    wire signed [16:0] mi, mq;
    wire signed [15:0] oi, oq;
    ddc dut (.clk(clk), .start(start), .up(up), .in_i(i), .in_q(q), .mid_valid(mv), .mid_first(), .mid_i(mi), .mid_q(mq),
             .out_valid(ov), .out_first(of), .out_i(oi), .out_q(oq), .out_clip(oc));
    initial begin
        n = 0;
        if (!$value$plusargs("n=%d", n)) $finish;
        $readmemh("build/ddc_in.hex", lines, 0, n - 1);
        f = $fopen("build/ddc_out.txt", "w");
        for (k = 0; k < n + 200; k = k + 1) begin
            @(negedge clk);
            if (k < n) {start, up, i, q} = {lines[k][29:0]}; else {start, i, q} = 0;
        end
        $fclose(f);
        $finish;
    end
    always @(posedge clk) begin
        if (mv === 1'b1) $fdisplay(f, "m %0d %0d", mi, mq);
        if (ov === 1'b1) $fdisplay(f, "o %0d %0d %0d %0d", oi, oq, of, oc);
    end
endmodule
