// Ethernet, inward: RGMII pins to bytes, the check sum, and what is not for us thrown away.
//
// Kept are only frames that the responder can answer: an ARP request for our address, a ping, and a UDP packet to our port; whole, unfragmented, with a
// right check sum, and no longer than 508 bytes. A laboratory's network is full of others' broadcasts, and none of them reaches the slow side.
// Four slots of 512 bytes; when all are full a frame is dropped, and its sender asks again.
//
// The receiving pins and the check sum follow ECP5-2ADC-2DAC's rtl/eth_test.v, which was measured on hardware (458,745 frames without an error, 2026-12-25).
// RX_DELAY: the PHY puts its clock in the middle of the data, and the FPGA's own clock tree then brings it late; the data are delayed to match.
`timescale 1ns/1ps
`default_nettype none
module eth_rx #(
    parameter RX_DELAY = "SCLK_CENTERED"
) (
    input  wire        rxc, rx_ctl,
    input  wire [3:0]  rxd,
    input  wire [47:0] my_mac,                  // quasi-static
    input  wire [31:0] my_ip,
    input  wire [15:0] my_port,
    // the slow side
    input  wire        clk,
    output wire        avail,                   // a frame waits
    output wire [1:0]  kind,                    // 0 ARP, 1 ping, 2 UDP
    output wire [8:0]  len,                     // its bytes, without the check sum
    input  wire [8:0]  raddr,
    output wire [7:0]  rdata,                   // two clocks after raddr
    input  wire        done,                    // one clock: the frame has been dealt with
    output reg  [15:0] n_good, n_bad,           // every frame seen, ours or not (in rxc; read them twice)
    output reg  [3:0]  link                     // what the PHY says between frames: {1, speed (2: gigabit), up}, 0: nothing yet
);
    // ---------------------------------------------------------------- the pins
    wire [4:0] pad, del, q0, q1;
    assign pad = {rx_ctl, rxd};
    genvar g;
    generate for (g = 0; g < 5; g = g + 1) begin : pin
        if (RX_DELAY == "NONE") begin : no assign del[g] = pad[g]; end
        else begin : yes DELAYG #(.DEL_MODE(RX_DELAY)) dly (.A(pad[g]), .Z(del[g])); end
        IDDRX1F ddr (.D(del[g]), .SCLK(rxc), .RST(1'b0), .Q0(q0[g]), .Q1(q1[g]));
    end endgenerate

    function [31:0] crc8(input [31:0] c, input [7:0] d);
        integer i; reg [31:0] x;
        begin x = c ^ {24'd0, d}; for (i = 0; i < 8; i = i + 1) x = x[0] ? (x >> 1) ^ 32'hEDB88320 : (x >> 1); crc8 = x; end
    endfunction

    reg [7:0]  a, b;
    reg        a_dv, a_er, b_dv, b_er, b_sfd;
    reg [31:0] b_crc;
    always @(posedge rxc) begin
        a <= {q1[3:0], q0[3:0]}; a_dv <= q0[4]; a_er <= q0[4] & ~q1[4];
        b <= a; b_dv <= a_dv; b_er <= a_er; b_sfd <= (a == 8'hD5); b_crc <= crc8(32'd0, a);
        if (!a_dv && !q0[4] && !q1[4] && a[3:0] == a[7:4]) link <= {1'b1, a[2:1], a[0]};
    end

    // ---------------------------------------------------------------- the frame: bytes numbered from the destination address on
    reg         in_data, err;
    reg  [31:0] crc;
    reg  [10:0] idx;                            // of the byte in c; stops at 2047
    reg  [7:0]  c, my;                          // the byte, and our own byte that belongs at this place
    reg         c_v, c_first;
    reg         was;
    reg         res, end1, end1_err, end2, end2_good;
    initial begin in_data = 0; was = 0; c_v = 0; idx = 0; nxt = 0; n_good = 0; n_bad = 0; link = 0; end1 = 0; end2 = 0; end
    reg  [10:0] nxt;                            // of the byte in b
    always @(posedge rxc) begin
        was <= b_dv;
        if (!b_dv) in_data <= 1'b0; else if (b_sfd) in_data <= 1'b1;
        if (b_dv) begin
            err <= (was & err) | b_er;
            crc <= in_data ? crc8(crc, 8'd0) ^ b_crc : 32'hFFFFFFFF;
        end
        res <= (crc == 32'hDEBB20E3);
        if (!b_dv || !in_data) nxt <= 11'd0; else if (!(&nxt)) nxt <= nxt + 11'd1;
        c <= b; c_v <= b_dv & in_data; c_first <= b_dv & in_data & ~c_v; idx <= (b_dv & in_data) ? nxt : 11'd0;
        case (nxt[5:0])
            6'd0: my <= my_mac[47:40];  6'd1: my <= my_mac[39:32];  6'd2: my <= my_mac[31:24];
            6'd3: my <= my_mac[23:16];  6'd4: my <= my_mac[15:8];   6'd5: my <= my_mac[7:0];
            6'd30, 6'd38: my <= my_ip[31:24]; 6'd31, 6'd39: my <= my_ip[23:16]; 6'd32, 6'd40: my <= my_ip[15:8]; 6'd33, 6'd41: my <= my_ip[7:0];
            6'd36: my <= my_port[15:8]; 6'd37: my <= my_port[7:0];
            default: my <= 8'd0;
        endcase
        // two clocks after the last byte the check sum's verdict is there
        end1 <= was & ~b_dv; end1_err <= err | ~in_data;
        end2 <= end1; end2_good <= res & ~end1_err;
        if (end2) begin if (end2_good) n_good <= n_good + 16'd1; else n_bad <= n_bad + 16'd1; end
    end

    // ---------------------------------------------------------------- is it for us?
    reg to_me, to_all, is_arp, is_ip, ok_arp, ok_ip, is_udp, is_ping, ok_port;
    always @(posedge rxc) if (c_v) begin
        if (c_first) begin {to_me, to_all, is_arp, is_ip, ok_arp, ok_ip, ok_port} <= 7'b1111111; is_udp <= 1'b0; is_ping <= 1'b0; end
        if (idx < 11'd6) begin
            if (c != my) to_me <= 1'b0;
            if (c != 8'hFF) to_all <= 1'b0;
        end
        case (idx)
            11'd12: if (c != 8'h08) begin is_arp <= 1'b0; is_ip <= 1'b0; end
            11'd13: begin if (c != 8'h06) is_arp <= 1'b0; if (c != 8'h00) is_ip <= 1'b0; end
            11'd14: if (c != 8'h45) ok_ip <= 1'b0;                              // IPv4, no options
            11'd20: begin if (c[5:0] != 6'd0) ok_ip <= 1'b0; if (c != 8'h00) ok_arp <= 1'b0; end      // no fragments; an ARP request
            11'd21: begin if (c != 8'h00) ok_ip <= 1'b0; if (c != 8'h01) ok_arp <= 1'b0; end
            11'd23: begin is_udp <= (c == 8'h11); is_ping <= (c == 8'h01); end
            11'd30, 11'd31, 11'd32, 11'd33: if (c != my) ok_ip <= 1'b0;
            11'd34: if (c != 8'h08) is_ping <= 1'b0;
            11'd36, 11'd37: if (c != my) ok_port <= 1'b0;
            11'd38, 11'd39, 11'd40, 11'd41: if (c != my) ok_arp <= 1'b0;
            default: ;
        endcase
    end
    wire good_arp  = is_arp & ok_arp & (to_all | to_me);
    wire good_ping = is_ip & ok_ip & to_me & is_ping;
    wire good_udp  = is_ip & ok_ip & to_me & is_udp & ok_port;

    // ---------------------------------------------------------------- four slots
    reg [2:0]  wp, wg;                          // slots filled, and the same in Gray code
    reg [2:0]  rp, rg, rg1, rg2, wg1, wg2;
    initial begin wp = 0; wg = 0; rp = 0; rg = 0; rg1 = 0; rg2 = 0; wg1 = 0; wg2 = 0; end
    reg [8:0]  lens [0:3];
    reg [1:0]  kinds [0:3];
    reg [10:0] last;                            // bytes in the frame, the check sum's four among them
    wire       full = (wg == {~rg2[2:1], rg2[0]});
    reg        take;                            // there was a free slot when this frame began: without one it is not written, or it would lie on the frame being read
    initial take = 1'b0;
    always @(posedge rxc) begin
        rg1 <= rg; rg2 <= rg1;
        if (b_dv && b_sfd && !in_data) take <= ~full;
        if (c_v) last <= idx + 11'd1;
        if (end2 && end2_good && take && last >= 11'd46 && last <= 11'd512 && (good_arp | good_ping | good_udp)) begin
            lens[wp[1:0]] <= last[8:0] - 9'd4; kinds[wp[1:0]] <= good_arp ? 2'd0 : good_ping ? 2'd1 : 2'd2;
            wp <= wp + 3'd1; wg <= (wp + 3'd1) ^ ((wp + 3'd1) >> 1);
        end
    end
    ram2k u_ram (.wclk(rxc), .we(c_v & take & (idx < 11'd512)), .waddr({wp[1:0], idx[8:0]}), .wdata(c), .rclk(clk), .raddr({rp[1:0], raddr}), .q(rdata));

    // the slow side
    always @(posedge clk) begin
        wg1 <= wg; wg2 <= wg1;
        if (done) begin rp <= rp + 3'd1; rg <= (rp + 3'd1) ^ ((rp + 3'd1) >> 1); end
    end
    assign avail = (wg2 != (rp ^ (rp >> 1)));
    assign kind = kinds[rp[1:0]];
    assign len = lens[rp[1:0]];
endmodule
`default_nettype wire
