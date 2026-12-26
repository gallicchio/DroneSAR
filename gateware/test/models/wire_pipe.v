// The Ethernet cable as two named pipes: a program on this computer plays the whole network against the design's RGMII pins.
//
//      F 0123AB...     this frame comes in on the wire, from the destination address to the check sum     answer: .
//      G N 0123AB...   the same frame N times, with the shortest gap allowed                               answer: .
//      W N             let N nanoseconds pass                                                              answer: .
//      U N             the same, but no longer than until a frame has gone out                             answer: .
//      X N M           whatever the bench does with it (event x, numbers xa and xb; it gives xdone)                        answer: xr as a number, then .
//      Q               stop
//
// Every frame that the design sends stands before the next answer as a line "F time-in-ns hex", its check sum included; "E" before the hex if the
// preamble was wrong or a byte was marked bad. The PHY itself is rgmii_phy_model.v, whose complaints about the pins' timing count too (X 0 0).
`timescale 1ns/1ps
module wire_pipe (
    input  wire       txc, tx_ctl,
    input  wire [3:0] txd,
    output wire       rxc, rx_ctl,
    output wire [3:0] rxd,
    input  wire       rst_n
);
    rgmii_phy_model phy (.rst_n(rst_n), .loopback(1'b0), .link(1'b1), .txc(txc), .tx_ctl(tx_ctl), .txd(txd), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd));
    integer fin, fout, c, n, k, len, xa, xb;
    reg [31:0] xr;
    event x, xdone;
    reg [8*200-1:0] cmdpath, anspath;
    reg [3:0] nib;

    // what goes out
    reg txc_d = 0;
    always @(txc) txc_d <= #2.0 txc;
    reg [3:0] lo = 0;
    reg       en = 0;
    reg [7:0] tb [0:4095];
    integer   tn = 0, j, nout = 0;
    reg       tin = 0, tbad = 0;
    always @(posedge txc_d) begin lo <= txd; en <= tx_ctl; end
    always @(negedge txc_d) begin
        if (en === 1'b1) begin
            if (tx_ctl !== 1'b1) tbad = 1;
            if (!tin) begin tin = 1; tn = 0; end
            tb[tn] = {txd, lo}; tn = tn + 1;
        end else if (tin) begin
            tin = 0;
            for (j = 0; j < 8; j = j + 1) if (tb[j] !== (j == 7 ? 8'hD5 : 8'h55)) tbad = 1;
            $fwrite(fout, "%s %0d ", tbad ? "E" : "F", $rtoi($realtime));
            for (j = 8; j < tn; j = j + 1) $fwrite(fout, "%02x", tb[j]);
            $fwrite(fout, "\n");
            tbad = 0; nout = nout + 1;
        end
    end

    function [4:0] hex(input integer c);
        hex = (c >= "0" && c <= "9") ? {1'b1, c[3:0]} : (c >= "A" && c <= "F" || c >= "a" && c <= "f") ? {1'b1, c[3:0] + 4'd9} : 5'd0;
    endfunction
    task number(output integer v);                          // skips blanks, reads a decimal number, and the character behind it
        begin
            v = 0;
            while (c == " ") c = $fgetc(fin);
            while (c >= "0" && c <= "9") begin v = v * 10 + c - "0"; c = $fgetc(fin); end
        end
    endtask
    initial begin
        if (!$value$plusargs("cmd=%s", cmdpath) || !$value$plusargs("ans=%s", anspath)) begin $display("+cmd= and +ans= are needed"); $finish; end
        fin = $fopen(cmdpath, "r"); fout = $fopen(anspath, "w");
        xr = 0;
        c = $fgetc(fin);
        while (c == "F" || c == "G" || c == "W" || c == "U" || c == "X") begin
            k = c; c = $fgetc(fin); n = 1;
            if (k != "F") number(n);
            if (k == "W") #(n);
            else if (k == "U") begin xa = nout; xb = 0; while (nout == xa && xb < n) begin #500; xb = xb + 500; end end
            else if (k == "X") begin xa = n; number(xb); fork begin @(xdone); end begin #1 -> x; end join $fwrite(fout, "%0d\n", xr); end
            else begin
                while (c == " ") c = $fgetc(fin);
                len = 0;
                while (hex(c) >= 16) begin nib = hex(c); c = $fgetc(fin); phy.frame[len] = {nib, 4'd0} | {4'd0, 4'hF & hex(c)}; len = len + 1; c = $fgetc(fin); end
                repeat (n) phy.send_frame(len, 1'b0);
            end
            while (c != 10 && c > 0) c = $fgetc(fin);
            $fwrite(fout, ".\n"); $fflush(fout);
            c = $fgetc(fin);
        end
        $finish;
    end
endmodule
