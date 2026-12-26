// The responder: answers what eth_rx.v lets through, and turns UDP requests into reads and writes on the board's bus.
//
// Every answer is the question sent back with its addresses exchanged, so the IP header's check sum stays right by itself.
//
// A request's UDP payload, and the answer's (numbers with the lowest byte first):
//      0  "DSRQ"      4  a number that the host counts up      6  how many operations, 1 to 32      7  0; in the answer 0x80
//      8  the operations, 8 bytes each:   0  1: write, 0: read     1  0; in the answer 0, or 1 if nothing answered there     2  address     4  value
//
// **A repeated request is answered again and not carried out again.** UDP may lose a packet, and the host then asks once more with the same number: if only the answer
// was lost, a serial word or a byte for the GNSS receiver would otherwise go out twice. The last request is known by its sender's address, port and number.
//
// `req_*` say who asked last. Whoever writes the register that starts the stream becomes its destination.
`timescale 1ns/1ps
`default_nettype none
module eth_cmd (
    input  wire        clk,                     // the board's own clock
    input  wire [47:0] my_mac,
    // from eth_rx
    input  wire        avail,
    input  wire [1:0]  kind,
    input  wire [8:0]  len,
    output reg  [8:0]  raddr,
    input  wire [7:0]  rdata,
    output reg         done,
    // to eth_tx
    output reg         ans_t,
    input  wire        ans_done_t,
    output wire [8:0]  ans_len,
    input  wire        clk_tx,
    input  wire [8:0]  ans_addr,
    output wire [7:0]  ans_q,
    // the bus: `req` for one clock with address, direction and value; `ack` for one clock, with `err` if nothing is there
    output reg         req, we,
    output reg  [15:0] addr,
    output reg  [31:0] wdata,
    input  wire        ack, err,
    input  wire [31:0] rdat,
    // who asked
    output reg  [47:0] req_mac,
    output reg  [31:0] req_ip,
    output reg  [15:0] req_port,
    output reg  [15:0] n_req, n_again
);
    localparam ARP = 2'd0, PING = 2'd1, UDP = 2'd2;
    localparam W_IDLE = 0, W_KEY = 1, W_JUDGE = 2, W_COPY = 3, W_OP = 4, W_BUS = 5, W_RES = 6, W_NEXT = 7, W_SEND = 8, W_FREE = 9;
    reg [3:0]  st;
    reg [8:0]  i;                               // the place in the answer
    reg [1:0]  ph;                              // four clocks a byte: address, two for the memory, take
    reg [63:0] key, last_key;                   // sender's address, port and the request's number
    reg        last_ok, magic;
    reg [5:0]  ops;
    reg [63:0] op;
    reg [2:0]  b;
    reg [8:0]  base;
    reg [31:0] result;
    reg        failed;
    reg [7:0]  hi;                              // the first byte of a ping's new check sum
    reg        carry, fix;
    reg        out_we;
    reg [8:0]  out_a;
    reg [7:0]  out_d;
    reg        done1, done2, ans_udp;
    reg [8:0]  len_udp, len_other;
    initial begin st = W_IDLE; ans_t = 0; done = 0; req = 0; last_ok = 0; out_we = 0; done1 = 0; done2 = 0; n_req = 0; n_again = 0; ph = 0; i = 0; end

    // where byte i of the answer stands in the question
    function [8:0] from(input [8:0] i, input [1:0] kind);
        if (i < 9'd6) from = i + 9'd6;
        else if (kind == ARP) from = (i >= 9'd28 && i < 9'd32) ? i + 9'd10 : (i >= 9'd32 && i < 9'd42) ? i - 9'd10 : i;
        else from = (i >= 9'd26 && i < 9'd30) ? i + 9'd4 : (i >= 9'd30 && i < 9'd34) ? i - 9'd4 : (kind == PING) ? i :
                    (i == 9'd34 || i == 9'd35) ? i + 9'd2 : (i == 9'd36 || i == 9'd37) ? i - 9'd2 : i;
    endfunction
    function [7:0] mac(input [2:0] n); mac = my_mac[{3'd5 - n, 3'd0} +: 8]; endfunction
    // the places of the key's ten bytes (and of the four of "DSRQ" and the count) in the question
    function [8:0] keyat(input [8:0] n); keyat = (n < 9'd4) ? 9'd26 + n : (n < 9'd6) ? 9'd30 + n : (n < 9'd12) ? 9'd36 + n : (n == 9'd12) ? 9'd48 : 9'd6 + (n - 9'd13); endfunction
    wire [8:0] ping_hi = {1'b0, rdata} + 9'd8;                                  // a ping's type 8 becomes 0, so its check sum grows by 0x0800, the carry brought round
    wire [8:0] olen = (len < 9'd60) ? 9'd60 : len;

    always @(posedge clk) begin
        done <= 1'b0; req <= 1'b0; out_we <= 1'b0;
        done1 <= ans_done_t; done2 <= done1;
        ph <= ph + 2'd1;
        case (st)
            W_IDLE: begin i <= 9'd0; ph <= 2'd0; magic <= 1'b1; fix <= 1'b0; if (done2 == ans_t) ans_udp <= (kind == UDP);
                if (avail && !done && done2 == ans_t) st <= (kind == UDP) ? W_KEY : W_COPY;                     // and the last answer has left
            end
            // who asks, and which request it is: 0-3 address, 4-5 port, 6-9 "DSRQ", 10-11 the number, 12 the count, 13-18 the sender's Ethernet address
            W_KEY: begin
                raddr <= keyat(i);
                if (ph == 2'd3) begin
                    if (i < 9'd6 || i == 9'd10 || i == 9'd11) key <= {key[55:0], rdata};
                    if (i == 9'd6 && rdata != "D" || i == 9'd7 && rdata != "S" || i == 9'd8 && rdata != "R" || i == 9'd9 && rdata != "Q") magic <= 1'b0;
                    if (i == 9'd12) ops <= rdata[5:0];
                    if (i > 9'd12) req_mac <= {req_mac[39:0], rdata};
                    i <= i + 9'd1;
                    if (i == 9'd18) st <= W_JUDGE;
                end
            end
            W_JUDGE: begin
                i <= 9'd0; ph <= 2'd0; req_ip <= key[63:32]; req_port <= key[31:16];
                if (!magic || ops == 6'd0 || ops > 6'd32 || len < 9'd50 + {ops, 3'd0}) st <= W_FREE;             // not one of ours
                else if (last_ok && key == last_key) begin n_again <= n_again + 16'd1; st <= W_SEND; end         // the answer still stands in its memory
                else begin n_req <= n_req + 16'd1; last_ok <= 1'b0; st <= W_COPY; end
            end
            W_COPY: begin
                raddr <= from(i, kind);
                if (ph == 2'd3) begin
                    out_we <= 1'b1; out_a <= i; out_d <= (i < len) ? rdata : 8'd0;
                    if (i >= 9'd6 && i < 9'd12) out_d <= mac(i[2:0] - 3'd6);
                    if (kind == ARP) begin
                        if (i == 9'd21) out_d <= 8'd2;                                                          // a reply
                        if (i >= 9'd22 && i < 9'd28) out_d <= mac(i[2:0] - 3'd6);
                    end
                    if (kind == PING) begin
                        if (i == 9'd34) out_d <= 8'd0;
                        if (i == 9'd36) begin out_d <= ping_hi[7:0]; hi <= ping_hi[7:0]; carry <= ping_hi[8]; end
                        if (i == 9'd37) begin out_d <= rdata + {7'd0, carry}; fix <= carry & (rdata == 8'hFF); end
                    end
                    if (kind == UDP && (i == 9'd40 || i == 9'd41)) out_d <= 8'd0;                                // no UDP check sum
                    if (kind == UDP && i == 9'd49) out_d <= 8'h80;
                    i <= i + 9'd1;
                    if (i == olen - 9'd1) begin st <= (kind == UDP) ? W_OP : W_SEND; b <= 3'd0; base <= 9'd50; end
                    if (kind == UDP) len_udp <= olen; else len_other <= olen;
                end else if (ph == 2'd0 && fix) begin fix <= 1'b0; out_we <= 1'b1; out_a <= 9'd36; out_d <= hi + 8'd1; end
            end
            // an operation: its eight bytes, the bus, the result
            W_OP: begin
                raddr <= base + {6'd0, b};
                if (ph == 2'd3) begin
                    op <= {rdata, op[63:8]}; b <= b + 3'd1;
                    if (b == 3'd7) st <= W_BUS;
                end
            end
            W_BUS: begin req <= 1'b1; we <= op[0]; addr <= op[31:16]; wdata <= op[63:32]; st <= W_RES; end
            W_RES: if (ack) begin result <= we ? wdata : rdat; failed <= err; b <= 3'd0; st <= W_NEXT; end
            W_NEXT: begin
                b <= b + 3'd1; out_we <= 1'b1;
                if (b == 3'd4) begin out_a <= base + 9'd1; out_d <= {7'd0, failed}; end
                else begin out_a <= base + 9'd4 + {6'd0, b}; out_d <= result[7:0]; result <= {8'd0, result[31:8]}; end
                if (b == 3'd4) begin
                    b <= 3'd0; ph <= 2'd0; base <= base + 9'd8; ops <= ops - 6'd1;
                    if (ops == 6'd1) begin st <= W_SEND; last_ok <= 1'b1; last_key <= key; end else st <= W_OP;
                end
            end
            W_SEND: begin ans_t <= ~ans_t; st <= W_FREE; end
            W_FREE: begin done <= 1'b1; st <= W_IDLE; end
            default: st <= W_IDLE;
        endcase
    end
    // two places: the last request's answer must outlive a ping
    ram2k u_ans (.wclk(clk), .we(out_we), .waddr({1'b0, ans_udp, out_a}), .wdata(out_d), .rclk(clk_tx), .raddr({1'b0, ans_udp, ans_addr}), .q(ans_q));
    assign ans_len = ans_udp ? len_udp : len_other;
endmodule
`default_nettype wire
