// pe43711_model.v: the pSemi PE43711 step attenuator's control port.
//
// Behavioural, Verilog-2005, for Icarus. From the data sheet alone
// (datasheets/pe43711_C470929.pdf, DOC-84940-2, 2/2018); "p.N" is its printed page.
// Readings the data sheet leaves open are parameters, listed in MODELS.md.
//
// MIT licence (see LICENSE at the top of the repository).

`timescale 1ns/1ps

module pe43711_model #(
    parameter integer LATCH_TRANSPARENT = 1,     // 1: while LE is high the setting follows the shift register (p.8: "transparent latch")
                                                 // 0: only LE's rising edge moves it (Table 6, p.9, read alone)
    parameter integer CLK_WHILE_LE_HIGH = 1,     // 1: the shift register clocks whatever LE is; 0: only while LE is low (Table 6's one row)
    parameter [7:0]   SR_POWERUP        = 8'h7F, // the shift register after power-up; the data sheet gives the setting (31.75 dB), not this
    parameter [6:0]   PAR_PINS          = 7'd0,  // D6..D0 as strapped; used only when P/S is low. On the head all seven are grounded
    parameter integer QUIET             = 0      // 1: do not print breaches (head_model prints them as violations)
) (
    input  wire CLK,      // pin 17
    input  wire SI,       // pin 18
    input  wire LE,       // pin 16
    input  wire PS,       // pin 3: high is serial (p.8)
    input  wire VDD       // 1, or left open: supplied. 0: no supply
);

    // ---- Table 7, p.10: serial interface, ns ----
    localparam real T_CLK   = 100.0;  // 10 MHz at most
    localparam real T_CLKH  = 30.0;   // clock high, minimum
    localparam real T_CLKL  = 30.0;   // clock low, minimum
    localparam real T_LESU  = 10.0;   // last clock rising to LE rising, minimum
    localparam real T_LEPW  = 30.0;   // LE high, minimum
    localparam real T_SISU  = 10.0;   // data set-up
    localparam real T_SIH   = 10.0;   // data hold
    localparam real EPS     = 0.0005;

    // ------------------------------------------------------------------ what a test bench may look at
    integer    att_qdb;               // the setting, in quarter dB: 0 (insertion loss only) to 127 (31.75 dB)
    real       att_db;
    reg  [7:0] sr;                    // the shift register: sr[0] went in first (D0), sr[7] last (D7)
    integer    n_latch;               // times LE has latched a word
    integer    n_change;              // times the setting has changed
    realtime   t_change;              // when it last changed
    integer    n_timing;              // breaches of Table 7 on the bits that were latched
    integer    n_word;                // words with D7 high, or latched with fewer than 8 bits clocked since power-up
    integer    n_transp;              // clocks while LE was high
    reg [8*160:1] last_msg;
    event      ev_change;             // the setting changed

    // ------------------------------------------------------------------ inside
    wire       pwr = (VDD !== 1'b0);
    integer    nclk;                  // clocks since power-up
    reg  [7:0] bad;                   // bad[0]: the newest bit broke Table 7; bad[7]: the oldest of the eight
    realtime   t_clk_r, t_clk_f, t_si, t_le_r;

    // The tasks with arguments are "automatic": see the note in lmx2491_model.v.
    task automatic say;
        input integer kind;           // 1 timing, 2 word, 3 clock while LE high
        input [8*160:1] what;
        begin
            last_msg = what;
            if (kind == 1) n_timing = n_timing + 1;
            if (kind == 2) n_word   = n_word + 1;
            if (kind == 3) n_transp = n_transp + 1;
            if (QUIET == 0) $display("PE43711 %0s at %0.3f ns: %0s",
                                     (kind == 1) ? "TIMING" : (kind == 2) ? "WORD" : "CLOCK", $realtime, what);
        end
    endtask

    task automatic set_att;
        input [6:0] v;
        begin
            if (att_qdb !== v) begin
                att_qdb  = v;
                att_db   = v / 4.0;
                n_change = n_change + 1;
                t_change = $realtime;
                -> ev_change;
            end
        end
    endtask

    task power_up;                    // p.8, "Power-up Control Settings": 31.75 dB in serial mode until a word is latched
        begin
            att_qdb = 127; att_db = 31.75;
            sr = SR_POWERUP; nclk = 0; bad = 8'h00;
            -> ev_change;
        end
    endtask

    initial begin
        n_latch = 0; n_change = 0; n_timing = 0; n_word = 0; n_transp = 0; last_msg = 0;
        t_change = -1.0e9; t_clk_r = -1.0e9; t_clk_f = -1.0e9; t_si = -1.0e9; t_le_r = -1.0e9;
        power_up;
    end

    always @(pwr) if (pwr) power_up;

    // p.8: an 8-bit serial-in, parallel-out shift register behind a transparent latch; the lowest bit goes in first.
    always @(posedge CLK) if (pwr && PS !== 1'b0) begin : clk_rise
        reg b;
        if (LE === 1'b1)
            say(3, "CLK rose while LE was high: the latch is transparent, so the setting follows each bit (p.8)");
        if (LE !== 1'b1 || CLK_WHILE_LE_HIGH != 0) begin
            b = 1'b0;
            if ($realtime - t_si    < T_SISU - EPS) b = 1'b1;
            if ($realtime - t_clk_f < T_CLKL - EPS) b = 1'b1;
            if ($realtime - t_clk_r < T_CLK  - EPS) b = 1'b1;
            bad = {bad[6:0], b};
            sr  = {SI, sr[7:1]};      // Figure 2, p.7: Q7 is last in, Q0 first in
            if (nclk < 8) nclk = nclk + 1;
            if (LE === 1'b1 && LATCH_TRANSPARENT != 0) set_att(sr[6:0]);
        end
        t_clk_r = $realtime;
    end

    always @(negedge CLK) if (pwr) begin
        if ($realtime - t_clk_r < T_CLKH - EPS) bad[0] = 1'b1;
        t_clk_f = $realtime;
    end

    always @(SI) if (pwr) begin
        if ($realtime - t_clk_r < T_SIH - EPS) bad[0] = 1'b1;
        t_si = $realtime;
    end

    always @(posedge LE) if (pwr) begin
        t_le_r = $realtime;
        n_latch = n_latch + 1;
        if (PS === 1'b0) set_att(PAR_PINS);                       // latched parallel mode (p.8): the pins' state
        else begin
            if ($realtime - t_clk_r < T_LESU - EPS)
                say(1, "TLESU: LE rose less than 10 ns after the last clock rose (Table 7, p.10)");
            if (bad != 8'h00)
                say(1, "one of the 8 bits latched broke Table 7 (p.10): 10 MHz at most, 30 ns high and low, 10 ns set-up and hold");
            if (nclk < 8)
                say(2, "latched with fewer than 8 bits clocked since power-up: the word is not defined");
            if (sr[7])
                say(2, "D7 of the latched word is high; it must be low (Figure 2, p.7)");
            set_att(sr[6:0]);                                     // Table 5, p.6: the word is the setting times four
        end
    end

    always @(negedge LE) if (pwr) begin
        if ($realtime - t_le_r < T_LEPW - EPS)
            say(1, "TLEPW: LE high for less than 30 ns (Table 7, p.10)");
    end

    always @(LE or PS) if (pwr && PS === 1'b0 && LE === 1'b1) set_att(PAR_PINS);   // direct parallel mode (p.8)

endmodule
