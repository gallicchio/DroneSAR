// One 24-bit word onto the head's serial wires, which the synthesizer (LMX2491) and the step attenuator (PE43711) share.
//
// The word goes out highest bit first, as the synthesizer wants it. The attenuator shifts the same wires lowest bit first and keeps the
// last eight bits it saw; so its setting travels, bits reversed, as the last byte of a *read* command to the synthesizer, where the
// data byte means nothing (docs/HEAD_INTERFACE.md, "Two chips on one pair of serial wires"). After the word, one or both latch lines
// are pulsed. Nothing else ever moves these wires, and a word once begun is always finished: half a word would leave the synthesizer
// counting bits from the wrong place.
//
// Timing, in clocks of 20 ns (the head's own 50 MHz):
//   SCK is high 3 and low 3: 120 ns a bit, 8.3 MHz. The attenuator allows 10 MHz and 30 ns each way (its data sheet, table 6);
//   the synthesizer 10 ns each way (section 6.7).
//   MOSI changes as SCK falls: 60 ns of set-up and of hold (4 ns and 10 ns asked).
//   The latch rises 60 ns after the last SCK has fallen and stays high 60 ns (10 and 30 ns asked).
//
// Read-back: the synthesizer answers from the 17th clock on (figure 13), and its data sheet does not say which edge moves the data.
// So MISO is sampled twice a bit, in the middle of SCK high and in the middle of SCK low, into two bytes, and the host sees both.
`timescale 1ns/1ps
`default_nettype none
module head_spi (
    input  wire        clk,
    input  wire        rst,
    input  wire        start,        // one clock: take word, le_pll, le_att
    input  wire [23:0] word,
    input  wire        le_pll,       // pulse PLL_LE after the word
    input  wire        le_att,       // pulse ATT_LE after the word
    output reg         busy,
    output reg         done,         // one clock, when the latch has fallen
    output reg  [7:0]  rx_hi,        // MISO in the middle of SCK high, bits 17 to 24
    output reg  [7:0]  rx_lo,        // MISO in the middle of SCK low, bits 17 to 24
    output reg         sck,
    output reg         mosi,
    output reg         pll_le,
    output reg         att_le,
    input  wire        miso          // already synchronized: two clocks behind the pin
);
    localparam HALF = 3;             // clocks in half an SCK period
    localparam S_IDLE = 0, S_SETUP = 1, S_HIGH = 2, S_LOW = 3, S_LATCH = 4, S_END = 5;

    reg [2:0]  state;
    reg [1:0]  n;                    // counts the clocks of a phase
    reg [4:0]  bits;                 // bits still to send
    reg [23:0] sh;
    reg        want_pll, want_att;

    always @(posedge clk) begin
        done <= 1'b0;
        if (rst) begin
            state <= S_IDLE; busy <= 1'b0; sck <= 1'b0; mosi <= 1'b0; pll_le <= 1'b0; att_le <= 1'b0;
            n <= 0; bits <= 0; sh <= 0; want_pll <= 1'b0; want_att <= 1'b0; rx_hi <= 0; rx_lo <= 0;
        end else case (state)
            S_IDLE: begin
                sck <= 1'b0; pll_le <= 1'b0; att_le <= 1'b0; mosi <= 1'b0;
                if (start) begin
                    sh <= word; want_pll <= le_pll; want_att <= le_att;
                    mosi <= word[23]; bits <= 5'd24; n <= 0; busy <= 1'b1; state <= S_SETUP;
                end
            end
            S_SETUP: begin                       // the first bit stands for 60 ns before the first clock
                if (n == HALF - 1) begin n <= 0; sck <= 1'b1; state <= S_HIGH; end
                else n <= n + 1'b1;
            end
            S_HIGH: begin
                // the synchronized MISO is two clocks old: at n == 0 here it is the pin as it was in the middle of SCK low,
                // just before this rising edge
                if (n == 0) rx_lo <= {rx_lo[6:0], miso};
                if (n == HALF - 1) begin
                    n <= 0; sck <= 1'b0; bits <= bits - 1'b1;
                    sh <= {sh[22:0], 1'b0}; mosi <= sh[22];
                    state <= S_LOW;
                end else n <= n + 1'b1;
            end
            S_LOW: begin
                // and at n == 0 here it is the pin in the middle of SCK high
                if (n == 0) rx_hi <= {rx_hi[6:0], miso};
                if (n == HALF - 1) begin
                    n <= 0;
                    if (bits == 0) begin
                        mosi <= 1'b0; pll_le <= want_pll; att_le <= want_att; state <= S_LATCH;
                    end else begin sck <= 1'b1; state <= S_HIGH; end
                end else n <= n + 1'b1;
            end
            S_LATCH: begin
                if (n == 0) rx_lo <= {rx_lo[6:0], miso};        // the last bit's low half
                if (n == HALF - 1) begin n <= 0; pll_le <= 1'b0; att_le <= 1'b0; state <= S_END; end
                else n <= n + 1'b1;
            end
            S_END: begin
                if (n == HALF - 1) begin busy <= 1'b0; done <= 1'b1; state <= S_IDLE; end
                else n <= n + 1'b1;
            end
            default: state <= S_IDLE;
        endcase
    end
endmodule
`default_nettype wire
