// The network side alone (rtl/net.v), with a memory on its bus and two makers of packets behind its rings. Driven by test_net.py through wire_pipe.v.
//      X 1 n   ring A gets n packets as fast as it takes them      X 2 n   ring B      X 3 0   how many writes the memory saw     X 4 0   the pins' faults
//      X 5 n   ring A gets n packets whether it has room or not: those without room are dropped by the maker, as the real one does, 11.3 us apart
`timescale 1ns/1ps
module tb_net;
    reg clk = 0, clk125 = 0, clk50 = 0, rst_n = 0;
    always #20.003 clk = ~clk;
    always #4 clk125 = ~clk125;
    always #9.998 clk50 = ~clk50;
    initial #500 rst_n = 1;
    wire rxc, rx_ctl, txc, tx_ctl;
    wire [3:0] rxd, txd;
    wire_pipe w (.txc(txc), .tx_ctl(tx_ctl), .txd(txd), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .rst_n(rst_n));

    wire req, we, streaming, a_room, b_room;
    wire [15:0] addr;
    wire [31:0] wdata;
    reg ack = 0, err = 0;
    reg [31:0] rdat = 0;
    reg [31:0] mem [0:255];
    integer writes = 0, i;
    initial for (i = 0; i < 256; i = i + 1) mem[i] = 32'hA5000000 + i;
    reg go = 0, stop = 0;
    // the bus answers after three clocks, page EE never has anything; register 0204 switches the stream
    reg [2:0] wt = 0;
    always @(posedge clk) begin
        ack <= 0; go <= 0; stop <= 0;
        wt <= {wt[1:0], req};
        if (req) begin
            if (we) begin writes = writes + 1; if (addr[15:8] != 8'hEE) mem[addr[7:0]] <= wdata; end
            if (we && addr == 16'h0204) begin go <= wdata[0]; stop <= ~wdata[0]; end
        end
        if (wt[2]) begin ack <= 1; err <= (addr[15:8] == 8'hEE); rdat <= mem[addr[7:0]]; end
    end
    reg a_we = 0, a_commit = 0, b_we = 0, b_commit = 0;
    reg [7:0] a_wa = 0, b_wa = 0;
    reg [63:0] a_wd = 0, b_wd = 0;
    net dut (.clk(clk), .clk125(clk125), .rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .txc(txc), .tx_ctl(tx_ctl), .txd(txd),
        .my_mac(48'h02_44_53_41_52_01), .my_ip(32'h0A000002), .my_port(16'd50100), .req(req), .we(we), .addr(addr), .wdata(wdata), .ack(ack), .err(err), .rdat(rdat),
        .stream_go(go), .stream_stop(stop), .streaming(streaming), .to_ip(), .to_port(),
        .clk_a(clk50), .a_we(a_we), .a_commit(a_commit), .a_waddr(a_wa), .a_wdata(a_wd), .a_room(a_room),
        .clk_b(clk50), .b_we(b_we), .b_commit(b_commit), .b_waddr(b_wa), .b_wdata(b_wd), .b_room(b_room),
        .n_good(), .n_bad(), .n_req(), .n_again(), .n_sent(), .link());
    // packet number p of a ring: word k is {p, k, ring, ~p}
    integer na = 0, nb = 0, wa = 0, wb = 0, free = 0, ka, kb;
    always begin
        @(negedge clk50);
        if (wa > 0 && (a_room || free)) begin
            if (a_room) begin
                for (ka = 0; ka < 168; ka = ka + 1) begin a_we = 1; a_wa = ka; a_wd = {na[31:0], ka[7:0], 8'hAA, ~na[15:0]}; @(negedge clk50); end
                a_we = 0; a_commit = 1; @(negedge clk50); a_commit = 0;
            end else for (ka = 0; ka < 168; ka = ka + 1) @(negedge clk50);
            if (free) for (ka = 0; ka < 397; ka = ka + 1) @(negedge clk50);
            na = na + 1; wa = wa - 1;
            @(negedge clk50);
        end
    end
    always begin
        @(negedge clk50);
        if (wb > 0 && b_room) begin
            for (kb = 0; kb < 168; kb = kb + 1) begin b_we = 1; b_wa = kb; b_wd = {nb[31:0], kb[7:0], 8'hBB, ~nb[15:0]}; @(negedge clk50); end
            b_we = 0; b_commit = 1; @(negedge clk50); b_commit = 0; nb = nb + 1; wb = wb - 1;
            @(negedge clk50);
        end
    end
    integer rxv;
    always @(w.x) begin case (w.xa)
        1: begin free = 0; wa = wa + w.xb; w.xr = na; end
        2: begin wb = wb + w.xb; w.xr = nb; end
        3: w.xr = writes;
        4: w.xr = w.phy.tx_skew_viol + w.phy.tx_pre_bad + dut.u_rx.pin[0].ddr.viol + dut.u_rx.pin[1].ddr.viol + dut.u_rx.pin[2].ddr.viol + dut.u_rx.pin[3].ddr.viol + dut.u_rx.pin[4].ddr.viol;
        5: begin free = 1; wa = wa + w.xb; w.xr = na; end
        default: w.xr = 0;
    endcase
        -> w.xdone;
    end
endmodule
