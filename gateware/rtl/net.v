// The board's Ethernet side whole: what comes in is answered or becomes a read or a write on the bus; what the two rings hold goes out.
//
//      pins -> eth_rx (filter, check sum) -> eth_cmd (ARP, ping, commands) -> the bus
//      ring A (samples), ring B (the log) -> eth_tx (addresses before, check sum behind) -> pins
//
// The stream goes to whoever switched it on: writing 1 to the register that gives `stream_go` takes the address of the request it came in.
`timescale 1ns/1ps
`default_nettype none
module net #(
    parameter RX_DELAY = "SCLK_CENTERED",
    parameter PAYLOAD  = 1344
) (
    input  wire        clk,                     // the board's own clock
    input  wire        clk125,
    input  wire        rxc, rx_ctl,
    input  wire [3:0]  rxd,
    output wire        txc, tx_ctl,
    output wire [3:0]  txd,
    input  wire [47:0] my_mac,
    input  wire [31:0] my_ip,
    input  wire [15:0] my_port,
    // the bus (clk)
    output wire        req, we,
    output wire [15:0] addr,
    output wire [31:0] wdata,
    input  wire        ack, err,
    input  wire [31:0] rdat,
    // the stream (clk)
    input  wire        stream_go, stream_stop,
    output wire        streaming,
    output wire [31:0] to_ip,
    output wire [15:0] to_port,
    // what the makers of packets see
    input  wire        clk_a, a_we, a_commit,
    input  wire [7:0]  a_waddr,
    input  wire [63:0] a_wdata,
    output wire        a_room,
    input  wire        clk_b, b_we, b_commit,
    input  wire [7:0]  b_waddr,
    input  wire [63:0] b_wdata,
    output wire        b_room,
    // counts, for the host to read twice
    output wire [15:0] n_good, n_bad, n_req, n_again,
    output wire [31:0] n_sent,
    output wire [3:0]  link
);
    wire        avail, done, ans_t, ans_done_t, a_avail, b_avail, a_rel, b_rel, tm_ready;
    wire [1:0]  kind;
    wire [8:0]  len, raddr, ans_len, ans_addr;
    wire [7:0]  rdata, ans_q, tmpl_q, a_q, b_q;
    wire [47:0] req_mac;
    wire [31:0] req_ip;
    wire [15:0] req_port;
    wire [5:0]  tmpl_addr;
    wire [10:0] ring_addr;
    eth_rx #(.RX_DELAY(RX_DELAY)) u_rx (.rxc(rxc), .rx_ctl(rx_ctl), .rxd(rxd), .my_mac(my_mac), .my_ip(my_ip), .my_port(my_port), .clk(clk), .avail(avail),
        .kind(kind), .len(len), .raddr(raddr), .rdata(rdata), .done(done), .n_good(n_good), .n_bad(n_bad), .link(link));
    eth_cmd u_cmd (.clk(clk), .my_mac(my_mac), .avail(avail), .kind(kind), .len(len), .raddr(raddr), .rdata(rdata), .done(done), .ans_t(ans_t),
        .ans_done_t(ans_done_t), .ans_len(ans_len), .clk_tx(clk125), .ans_addr(ans_addr), .ans_q(ans_q), .req(req), .we(we), .addr(addr), .wdata(wdata),
        .ack(ack), .err(err), .rdat(rdat), .req_mac(req_mac), .req_ip(req_ip), .req_port(req_port), .n_req(n_req), .n_again(n_again));
    reg on = 1'b0;
    reg [31:0] ip = 32'd0;
    reg [15:0] port = 16'd0;
    always @(posedge clk) if (stream_go) begin on <= 1'b1; ip <= req_ip; port <= req_port; end else if (stream_stop) on <= 1'b0;
    assign streaming = on & tm_ready;
    assign to_ip = ip;
    assign to_port = port;
    eth_tmpl #(.PAYLOAD(PAYLOAD)) u_tm (.clk(clk), .go(stream_go), .ready(tm_ready), .my_mac(my_mac), .to_mac(req_mac), .my_ip(my_ip), .to_ip(req_ip),
        .my_port(my_port), .to_port(req_port), .raddr(tmpl_addr), .q(tmpl_q));
    pkt_ring u_a (.wclk(clk_a), .we(a_we), .waddr(a_waddr), .wdata(a_wdata), .commit(a_commit), .room(a_room), .rclk(clk125), .avail(a_avail),
        .raddr(ring_addr), .q(a_q), .rel(a_rel));
    pkt_ring u_b (.wclk(clk_b), .we(b_we), .waddr(b_waddr), .wdata(b_wdata), .commit(b_commit), .room(b_room), .rclk(clk125), .avail(b_avail),
        .raddr(ring_addr), .q(b_q), .rel(b_rel));
    eth_tx #(.PAYLOAD(PAYLOAD)) u_tx (.clk(clk125), .txc(txc), .tx_ctl(tx_ctl), .txd(txd), .ans_t(ans_t), .ans_done_t(ans_done_t), .ans_len(ans_len),
        .ans_addr(ans_addr), .ans_q(ans_q), .stream_on(streaming), .tmpl_addr(tmpl_addr), .tmpl_q(tmpl_q), .a_avail(a_avail), .b_avail(b_avail),
        .ring_addr(ring_addr), .a_q(a_q), .b_q(b_q), .a_rel(a_rel), .b_rel(b_rel), .n_sent(n_sent));
endmodule
`default_nettype wire
