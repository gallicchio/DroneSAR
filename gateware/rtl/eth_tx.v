// Ethernet, outward: whole frames from three places to the RGMII pins, the check sum added.
//
//   the responder's answer    a frame that is complete but for its check sum, in the responder's own memory; it goes first
//   a packet of samples, a packet of the log    PAYLOAD bytes from a ring behind the same 42 bytes of addresses (`tmpl`, written by the responder
//                             when a host switches the stream on). Every packet has the same length, so those 42 bytes never change.
//
// Clock and data leave edge on edge: the PHY is strapped to delay its clock by 2 ns itself (docs/DIGITIZER.md, rule 8).
`timescale 1ns/1ps
`default_nettype none
module eth_tx #(
    parameter PAYLOAD = 1344
) (
    input  wire        clk,                     // 125 MHz
    output wire        txc, tx_ctl,
    output wire [3:0]  txd,
    // the answer: `ans_t` changes when one is ready, `ans_done_t` follows it when it has left
    input  wire        ans_t,
    output reg         ans_done_t,
    input  wire [8:0]  ans_len,                 // 60 to 508; steady while ans_t and ans_done_t differ
    output wire [8:0]  ans_addr,
    input  wire [7:0]  ans_q,                   // two clocks after ans_addr
    // the stream
    input  wire        stream_on,               // quasi-static: there is somebody to send to
    output wire [5:0]  tmpl_addr,
    input  wire [7:0]  tmpl_q,                  // in the same clock
    input  wire        a_avail, b_avail,
    output wire [10:0] ring_addr,
    input  wire [7:0]  a_q, b_q,                // three clocks after ring_addr
    output reg         a_rel, b_rel,
    output reg  [31:0] n_sent
);
    localparam S_IDLE = 0, S_PRE = 1, S_ANS = 2, S_HDR = 3, S_PAY = 4, S_FCS = 5, S_GAP = 6;
    localparam K_IDLE = 3'd0, K_PRE = 3'd1, K_SFD = 3'd2, K_ANS = 3'd3, K_HDR = 3'd4, K_A = 3'd5, K_B = 3'd6, K_FCS = 3'd7;
    reg [2:0]  st;
    reg [11:0] left;                            // the state's bytes that follow this one, less one: negative on the last
    reg [10:0] at;                              // the byte's number in its memory
    reg [1:0]  who;                             // 0 the answer, 1 samples, 2 the log
    reg        ans1, ans2, son1, son2, turn;
    reg [8:0]  alen;
    wire       last = left[11];
    initial begin st = S_IDLE; ans_done_t = 0; n_sent = 0; a_rel = 0; b_rel = 0; ans1 = 0; ans2 = 0; son1 = 0; son2 = 0; turn = 0; left = 0; at = 0; end
    always @(posedge clk) begin
        ans1 <= ans_t; ans2 <= ans1; son1 <= stream_on; son2 <= son1;
        a_rel <= 1'b0; b_rel <= 1'b0;
        left <= left - 12'd1; at <= at + 11'd1;
        alen <= ans_len;
        case (st)
            S_IDLE: begin
                left <= 12'd6; at <= 11'd0;
                if (ans2 != ans_done_t) begin who <= 2'd0; st <= S_PRE; end
                else if (a_avail && (!b_avail || !turn)) begin
                    if (son2) begin who <= 2'd1; st <= S_PRE; turn <= 1'b1; end else begin a_rel <= 1'b1; st <= S_GAP; left <= 12'd6; end      // nobody to send to: let it go
                end else if (b_avail) begin
                    if (son2) begin who <= 2'd2; st <= S_PRE; turn <= 1'b0; end else begin b_rel <= 1'b1; st <= S_GAP; left <= 12'd6; end
                end
            end
            S_PRE: if (last) begin
                at <= 11'd0;
                if (who == 2'd0) begin st <= S_ANS; left <= {3'd0, alen} - 12'd2; end
                else begin st <= S_HDR; left <= 12'd40; end
            end
            S_ANS: if (last) begin st <= S_FCS; left <= 12'd2; end
            S_HDR: if (last) begin st <= S_PAY; left <= PAYLOAD - 2; at <= 11'd0; end
            S_PAY: if (last) begin st <= S_FCS; left <= 12'd2; end
            S_FCS: if (last) begin
                st <= S_GAP; left <= 12'd14; n_sent <= n_sent + 32'd1;                     // 12 bytes of silence are asked; 16
                a_rel <= (who == 2'd1); b_rel <= (who == 2'd2);
                if (who == 2'd0) ans_done_t <= ans2;
            end
            S_GAP: if (last) st <= S_IDLE;
            default: st <= S_IDLE;
        endcase
    end
    // The state runs ahead of the pins by the memories' delay, and one clock more for the multiplexer.
    assign ans_addr = at[8:0];
    assign tmpl_addr = at[5:0];
    assign ring_addr = at;
    wire [2:0] k0 = (st == S_PRE) ? (last ? K_SFD : K_PRE) : (st == S_ANS) ? K_ANS : (st == S_HDR) ? K_HDR :
                    (st == S_PAY) ? ((who == 2'd1) ? K_A : K_B) : (st == S_FCS) ? K_FCS : K_IDLE;
    reg [2:0]  k1, k2, k3, k4;
    reg [7:0]  h1, h2, h3, r3, d4;
    function [31:0] crc8(input [31:0] c, input [7:0] d);
        integer i; reg [31:0] x;
        begin x = c ^ {24'd0, d}; for (i = 0; i < 8; i = i + 1) x = x[0] ? (x >> 1) ^ 32'hEDB88320 : (x >> 1); crc8 = x; end
    endfunction
    reg [31:0] crc;
    reg [7:0]  txb;
    reg        txen;
    initial begin k1 = 0; k2 = 0; k3 = 0; k4 = 0; txen = 0; txb = 0; end
    always @(posedge clk) begin
        k1 <= k0; k2 <= k1; k3 <= k2; k4 <= k3;
        h1 <= tmpl_q; h2 <= h1; h3 <= h2;
        r3 <= ans_q;
        d4 <= (k3 == K_ANS) ? r3 : (k3 == K_HDR) ? h3 : (k3 == K_A) ? a_q : (k3 == K_B) ? b_q : (k3 == K_SFD) ? 8'hD5 : 8'h55;
        txen <= (k4 != K_IDLE);
        case (k4)
            K_IDLE: txb <= 8'd0;
            K_PRE, K_SFD: begin txb <= d4; crc <= 32'hFFFFFFFF; end
            K_FCS: begin txb <= ~crc[7:0]; crc <= {8'd0, crc[31:8]}; end
            default: begin txb <= d4; crc <= crc8(crc, d4); end
        endcase
    end
    ODDRX1F o_c (.SCLK(clk), .RST(1'b0), .D0(1'b1), .D1(1'b0), .Q(txc));
    ODDRX1F o_t (.SCLK(clk), .RST(1'b0), .D0(txen), .D1(txen), .Q(tx_ctl));
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : pin
        ODDRX1F o (.SCLK(clk), .RST(1'b0), .D0(txb[g]), .D1(txb[g + 4]), .Q(txd[g]));
    end endgenerate
endmodule
`default_nettype wire
