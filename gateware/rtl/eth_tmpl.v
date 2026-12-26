// The 42 bytes before every packet of the stream: Ethernet, IP and UDP addresses. Written once, when a host switches the stream on; read by eth_tx.v.
// No packet differs from the next in them, the IP check sum included, because all have one length and the IP identification may stay 0 when "do not fragment" is set.
`timescale 1ns/1ps
`default_nettype none
module eth_tmpl #(
    parameter PAYLOAD = 1344
) (
    input  wire        clk,
    input  wire        go,                      // one clock: take the addresses below
    output reg         ready,                   // written
    input  wire [47:0] my_mac, to_mac,
    input  wire [31:0] my_ip, to_ip,
    input  wire [15:0] my_port, to_port,
    input  wire [5:0]  raddr,
    output wire [7:0]  q
);
    localparam [15:0] IPLEN = PAYLOAD + 28, UDPLEN = PAYLOAD + 8;
    reg [335:0] h;                              // byte 0 on the left
    reg [5:0]   n;
    reg [2:0]   s;
    reg [19:0]  sum;
    reg         busy;
    initial begin ready = 1'b0; busy = 1'b0; s = 3'd0; n = 6'd0; end
    wire [15:0] fold = sum[15:0] + {12'd0, sum[19:16]};
    reg [7:0] mem [0:63];
    always @(posedge clk) begin
        if (busy) mem[n] <= h[335:328];
        if (go) begin ready <= 1'b0; busy <= 1'b0; n <= 6'd0; s <= 3'd5; end
        else case (s)
            3'd1: begin sum <= 20'h04500 + {4'd0, IPLEN} + 20'h04000 + 20'h04011 + {4'd0, my_ip[31:16]} + {4'd0, my_ip[15:0]} + {4'd0, to_ip[31:16]} + {4'd0, to_ip[15:0]}; s <= 3'd2; end
            3'd2: begin sum <= {4'd0, sum[15:0]} + {16'd0, sum[19:16]}; s <= 3'd3; end                          // the carries brought round, twice
            3'd3: begin
                h <= {to_mac, my_mac, 16'h0800, 16'h4500, IPLEN, 16'h0000, 16'h4000, 16'h4011, ~fold, my_ip, to_ip, my_port, to_port, UDPLEN, 16'h0000};
                n <= 6'd0; busy <= 1'b1; s <= 3'd4;
            end
            3'd4: begin h <= {h[327:0], 8'd0}; n <= n + 6'd1; if (n == 6'd41) begin busy <= 1'b0; ready <= 1'b1; s <= 3'd0; end end
            3'd5: begin n <= n + 6'd1; if (n == 6'd63) s <= 3'd1; end          // 2.5 us: a packet that is just being addressed gets its old address whole
            default: ;
        endcase
    end
    assign q = mem[raddr];
endmodule
`default_nettype wire
