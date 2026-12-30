// The digitizer's housekeeping, on the board's own 25 MHz: what is switched on and when, the thermometer, the four small buses, the Ethernet chip's reset, this board's address.
// It works without the head and without the head's clock. Page 03 of the bus (core.v); a refused write is answered with an error and changes nothing.
//
//   00 ID       r  "DSH1"
//   04 POWER    rw 0 the head's supply   1 the converters' drivers   2 the bench clock instead of the head's. Refused: 0 with 2 (rule 5); anything but the drivers in a sweep;
//                  the head's supply after a fault, until 08 is written
//   08 STATE    r  0 HEAD_EN  1 the head's lines are open (30 ms after it)  2 the head's switch reports a fault  3 it did, and the supply was taken away  4 too hot, the same
//                  5 the Ethernet chip is out of its reset  6 the address comes from the board's own chip  7 the clocks are being switched  8, 9 converters 1, 2 give their clock
//               w  forgets 3 and 4
//   0C TEMP     r  7:0 the FPGA's thermometer, its code   15:8 the highest since the last 08   31:16 how many times it was read
//   10 I2C      rw {bus (0 monitors, 1 head), read, address[6:0], register[7:0]} in 16:0: a write starts it.   r: 31 busy  30 nobody answered  15:0 what was read
//   14 I2C_DATA rw what the next write to a chip puts into its register, 16 bits
//   18 ADC      rw {converter 2, converter 1, read, address[12:0], data[7:0]} in 23:0.                         r: 31 busy  7:0 what was read. Refused in a sweep (rule 3)
//   1C MDIO     rw {read, chip[4:0], register[4:0], data[15:0]} in 26:0.                                       r: 31 busy  15:0 what was read
//
// The supply goes in this order. On: the switch, 30 ms, the lines. Off, by order or by fault: the lines, PA_EN with them, 100 us, the switch;
// and not on again for 50 ms.
`timescale 1ns/1ps
`default_nettype none
module house #(
    parameter MS = 25_000,                      // clocks a millisecond
    parameter SECOND = 25_000_000,
    parameter QUARTER = 63,                     // of an I2C bit
    parameter TICK = 12,                        // half a bit of the converters' port and of MDIO: 1 MHz
    parameter [7:0] HOT = 8'd45                 // the thermometer's code at 95 C (Lattice FPGA-TN-02210's table)
) (
    input  wire        clk,
    input  wire        req, we,
    input  wire [7:0]  addr,
    input  wire [31:0] wdata,
    output reg         ack, err,
    output reg  [31:0] rdat,
    input  wire        sweeping,                // from the other clock, and 0 while that one is not alive: a flag without a clock stays as it was
    input  wire [1:0]  adc_beat,
    // power and clocks
    output reg         head_en, drv_en, clk_sel, test_on,
    output reg         hold, head_ok,
    input  wire        head_flt_n,
    // Ethernet
    output wire        eth_rst_low,
    output reg         mdc, mdio_low,
    input  wire        mdio,
    output reg  [47:0] mac,
    // I2C: monitors, head
    output wire [1:0]  scl_low, sda_low,
    input  wire [1:0]  scl, sda,
    // the converters' port
    output reg         adc_sclk, adc_out, adc_oe,
    input  wire        adc_in,
    output reg  [1:0]  adc_cs_n
);
    reg [15:0] div = 16'd0;
    reg        ms = 1'b0;
    reg [7:0]  up = 8'd0;                       // milliseconds since the start
    always @(posedge clk) begin
        div <= (div == MS - 1) ? 16'd0 : div + 16'd1; ms <= (div == MS - 1);
        if (ms && up != 8'd255) up <= up + 8'd1;
    end
    // the Ethernet chip's sheet, 7.17 and 9.3: reset low for 10 ms at least, then 100 ms (its note 6) before a register is touched. C4031, 4.7 uF, is emptied through R4037 in some 3 ms and
    // filled again through R4031 in some 22: 20 ms of holding are 17 of reset, and the registers open 100 ms after the pin is up, and a little
    assign eth_rst_low = (up < 8'd20);
    wire eth_ready = (up >= 8'd150);
    reg [1:0] sw = 2'b00, fl = 2'b11;
    always @(posedge clk) begin sw <= {sw[0], sweeping}; fl <= {fl[0], head_flt_n}; end

    // ---------------------------------------------------------------- the thermometer: once a second; two readings in a row decide
    reg [24:0] sec = 25'd0;
    reg        start = 1'b0;
    wire [7:0] dtr;
    reg [5:0]  code = 6'd0, top = 6'd0;
    reg [15:0] reads = 16'd0;
    reg        hot1 = 1'b0, hot2 = 1'b0, forget = 1'b0;
    DTR u_dtr (.STARTPULSE(start), .DTROUT0(dtr[0]), .DTROUT1(dtr[1]), .DTROUT2(dtr[2]), .DTROUT3(dtr[3]), .DTROUT4(dtr[4]), .DTROUT5(dtr[5]), .DTROUT6(dtr[6]), .DTROUT7(dtr[7]));
    always @(posedge clk) begin
        sec <= (sec == SECOND - 1) ? 25'd0 : sec + 25'd1;
        start <= (sec < 25'd8);
        hot2 <= 1'b0;
        if (sec == SECOND - 2 && dtr[7]) begin                                         // 70 us after the start they are ready; here nearly a second has gone
            code <= dtr[5:0]; reads <= reads + 16'd1; hot1 <= (dtr[5:0] >= HOT); hot2 <= hot1 & (dtr[5:0] >= HOT);
            if (dtr[5:0] > top) top <= dtr[5:0];
        end
        if (forget) top <= code;
    end

    // ---------------------------------------------------------------- the head's supply, and whose clock it is
    reg        want = 1'b0, bench = 1'b0, tripped = 1'b0, cooked = 1'b0;
    reg [5:0]  wait_ms = 6'd0, rest = 6'd0;
    reg [11:0] off = 12'd0;
    reg [1:0]  sst = 2'd0;                      // the clock's switching: 0 rest, 1 held before, 2 held after
    reg [3:0]  hms = 4'd0;
    reg [2:0]  f_n = 3'd0;
    reg        clear = 1'b0;
    initial begin head_en = 1'b0; drv_en = 1'b0; clk_sel = 1'b0; test_on = 1'b0; hold = 1'b0; head_ok = 1'b0; end
    always @(posedge clk) begin
        if (clear) begin tripped <= 1'b0; cooked <= 1'b0; end
        // on
        if (rest != 6'd0 && ms) rest <= rest - 6'd1;                                  // 50 ms off at least: what the switch had latched is forgotten, and the head is empty
        if (want && !head_en && rest == 6'd0) begin head_en <= 1'b1; wait_ms <= 6'd0; end
        if (head_en && want && !head_ok && ms) begin
            if (wait_ms == 6'd31) head_ok <= 1'b1; else wait_ms <= wait_ms + 6'd1;
        end
        // off: the lines at once, the switch 100 us later
        if (!want && head_en) begin
            head_ok <= 1'b0; off <= off + 12'd1;
            if (off == 12'd2500) begin head_en <= 1'b0; rest <= 6'd50; end
        end else off <= 12'd0;
        if (!head_en) head_ok <= 1'b0;
        // a fault, once the switch has had its time to rise: eight looks in a row
        f_n <= (head_ok && !fl[1]) ? f_n + 3'd1 : 3'd0;
        if (&f_n) tripped <= 1'b1;
        if (hot2) cooked <= 1'b1;
        // from one clock to the other: nobody believes the clock for 2 ms before and 2 ms after
        case (sst)
            2'd0: if (bench != clk_sel) begin hold <= 1'b1; hms <= 4'd0; sst <= 2'd1; end
            2'd1: if (ms) begin if (hms == 4'd2) begin clk_sel <= bench; test_on <= bench; hms <= 4'd0; sst <= 2'd2; end else hms <= hms + 4'd1; end
            2'd2: if (ms) begin if (hms == 4'd2) begin hold <= 1'b0; sst <= 2'd0; end else hms <= hms + 4'd1; end
            default: sst <= 2'd0;
        endcase
    end

    // ---------------------------------------------------------------- the converters' clocks
    reg [2:0] b1 = 3'd0, b2 = 3'd0;
    reg [7:0] c1 = 8'd0, c2 = 8'd0;             // our clocks since the last change: 16 of 50 MHz are 8 of ours
    always @(posedge clk) begin
        b1 <= {b1[1:0], adc_beat[0]}; b2 <= {b2[1:0], adc_beat[1]};
        c1 <= (b1[2] != b1[1]) ? 8'd0 : (&c1) ? c1 : c1 + 8'd1;
        c2 <= (b2[2] != b2[1]) ? 8'd0 : (&c2) ? c2 : c2 + 8'd1;
    end

    // ---------------------------------------------------------------- I2C: first the board's own address, FA to FF of the chip at 50
    reg         i_go = 1'b0, i_rd, i_bus = 1'b0;
    reg  [6:0]  i_dev;
    reg  [7:0]  i_reg;
    reg  [15:0] i_data = 16'd0;
    wire [1:0]  ib, ie;
    wire [15:0] i0, i1;
    reg  [2:0]  ms_n = 3'd0;                    // 0 to 2: the three reads; 4: done
    reg         ms_wait = 1'b0, own = 1'b0;
    reg  [1:0]  tries = 2'd0;
    reg  [31:0] got;
    initial mac = 48'h02_44_53_41_52_01;        // until then, and if the chip does not answer: one of nobody's
    i2c_reg #(.QUARTER(QUARTER)) u_mon (.clk(clk), .go(i_go & ~i_bus), .read(i_rd), .dev(i_dev), .register(i_reg), .wdata(i_data), .rdata(i0), .busy(ib[0]), .bad(ie[0]),
        .scl_low(scl_low[0]), .sda_low(sda_low[0]), .scl(scl[0]), .sda(sda[0]));
    i2c_reg #(.QUARTER(QUARTER)) u_hd (.clk(clk), .go(i_go & i_bus), .read(i_rd), .dev(i_dev), .register(i_reg), .wdata(i_data), .rdata(i1), .busy(ib[1]), .bad(ie[1]),
        .scl_low(scl_low[1]), .sda_low(sda_low[1]), .scl(scl[1]), .sda(sda[1]));
    wire i_busy = i_go | ib[i_bus] | (ms_n != 3'd4);

    // ---------------------------------------------------------------- the converters' port: 24 bits, 1 MHz, data before the rising edge; and MDIO: 64 bits, the same pace
    reg  [23:0] a_sh = 24'd0;
    reg  [4:0]  a_n = 5'd0, tk = 5'd0;
    reg         a_busy = 1'b0, a_rd = 1'b0, half = 1'b0;
    reg  [63:0] m_sh = 64'd0;
    reg  [6:0]  m_n = 7'd0;
    reg         m_busy = 1'b0, m_rd = 1'b0, m_half = 1'b0;
    reg  [15:0] m_got = 16'd0;
    reg  [7:0]  a_got = 8'd0;
    reg  [1:0]  a_in = 2'b00, m_in = 2'b11;
    initial begin adc_sclk = 1'b0; adc_out = 1'b0; adc_oe = 1'b0; adc_cs_n = 2'b11; mdc = 1'b0; mdio_low = 1'b0; ack = 1'b0; err = 1'b0; end

    always @(posedge clk) begin
        ack <= req; err <= 1'b0; rdat <= 32'd0; i_go <= 1'b0; clear <= 1'b0; forget <= 1'b0;
        // the address, and whoever asks for a transfer
        if (ms_n != 3'd4 && !i_go && !ib[0]) begin
            if (!ms_wait) begin i_go <= 1'b1; i_bus <= 1'b0; i_rd <= 1'b1; i_dev <= 7'h50; i_reg <= 8'hFA + {4'd0, ms_n, 1'b0}; ms_wait <= 1'b1; end
            else begin
                ms_wait <= 1'b0;
                if (ie[0]) begin ms_n <= (tries == 2'd3) ? 3'd4 : 3'd0; tries <= tries + 2'd1; end
                else begin
                    got <= {got[15:0], i0}; ms_n <= ms_n + 3'd1;
                    if (ms_n == 3'd2) begin ms_n <= 3'd4; if (!got[24] && {got, i0} != 48'd0) begin mac <= {got, i0}; own <= 1'b1; end end       // a multicast address is no address
                end
            end
        end
        if (hot2 || tripped || cooked) want <= 1'b0;

        // the two serial ports
        a_in <= {a_in[0], adc_in}; m_in <= {m_in[0], mdio};
        tk <= (tk == TICK - 1) ? 5'd0 : tk + 5'd1;
        if (tk == TICK - 1) begin
            if (a_busy) begin
                half <= ~half;
                if (!half) begin
                    if (a_n == 5'd24) begin a_busy <= 1'b0; adc_cs_n <= 2'b11; adc_oe <= 1'b0; half <= 1'b0; end
                    else begin adc_sclk <= 1'b1; a_got <= {a_got[6:0], a_in[1]}; end
                end else begin
                    adc_sclk <= 1'b0; a_n <= a_n + 5'd1; a_sh <= {a_sh[22:0], 1'b0}; adc_out <= a_sh[22];
                    if (a_rd && a_n == 5'd15) adc_oe <= 1'b0;                             // the last eight are the converter's
                end
            end
            if (m_busy) begin
                m_half <= ~m_half;
                if (!m_half) begin mdc <= 1'b1; m_got <= {m_got[14:0], m_in[1]}; end      // the chip looks, and we do, at the rising edge
                else begin
                    mdc <= 1'b0; m_n <= m_n + 7'd1; m_sh <= {m_sh[62:0], 1'b1}; mdio_low <= ~m_sh[62];
                    if (m_rd && m_n >= 7'd45) mdio_low <= 1'b0;                           // turn-round and data are the chip's
                    if (m_n == 7'd63) begin m_busy <= 1'b0; mdio_low <= 1'b0; end
                end
            end
        end

        if (req) case (addr)
            8'h00: rdat <= 32'h44534831;
            8'h04: begin
                rdat <= {29'd0, bench, drv_en, want};
                if (we) begin
                    if ((wdata[0] && wdata[2]) || (sw[1] && {wdata[2], wdata[0]} != {bench, want}) || (wdata[0] && (tripped || cooked)) || (wdata[2] && head_en) || (wdata[0] && clk_sel)) err <= 1'b1;
                    else begin want <= wdata[0]; drv_en <= wdata[1]; bench <= wdata[2]; end
                end
            end
            8'h08: begin
                rdat <= {22'd0, ~&c2, ~&c1, sst != 2'd0, own, eth_ready, cooked, tripped, ~fl[1], head_ok, head_en};
                if (we) begin clear <= 1'b1; forget <= 1'b1; end
            end
            8'h0C: rdat <= {reads, 2'd0, top, 2'd0, code};
            8'h10: begin
                rdat <= {i_busy, ie[i_bus], 14'd0, i_bus ? i1 : i0};
                if (we) begin
                    if (i_busy || (wdata[16] && !head_ok)) err <= 1'b1;
                    else begin i_go <= 1'b1; i_bus <= wdata[16]; i_rd <= wdata[15]; i_dev <= wdata[14:8]; i_reg <= wdata[7:0]; end
                end
            end
            8'h14: begin rdat <= {16'd0, i_data}; if (we) begin if (i_busy) err <= 1'b1; else i_data <= wdata[15:0]; end end
            8'h18: begin
                rdat <= {a_busy, 23'd0, a_got};
                if (we) begin
                    if (a_busy || sw[1] || wdata[23:22] == 2'b00 || (wdata[21] && wdata[23:22] == 2'b11)) err <= 1'b1;
                    else begin
                        a_busy <= 1'b1; half <= 1'b0; a_n <= 5'd0; a_rd <= wdata[21]; adc_cs_n <= ~wdata[23:22]; adc_oe <= 1'b1;
                        a_sh <= {wdata[21], 2'b00, wdata[20:8], wdata[7:0]}; adc_out <= wdata[21]; tk <= 5'd0;
                    end
                end
            end
            8'h1C: begin
                rdat <= {m_busy, 15'd0, m_got};
                if (we) begin
                    if (m_busy || !eth_ready) err <= 1'b1;
                    else begin
                        m_busy <= 1'b1; m_half <= 1'b0; m_n <= 7'd0; m_rd <= wdata[26]; mdio_low <= 1'b0;
                        m_sh <= {32'hFFFFFFFF, 2'b01, wdata[26] ? 2'b10 : 2'b01, wdata[25:16], 2'b10, wdata[15:0]};
                    end
                end
            end
            default: err <= 1'b1;
        endcase
    end
endmodule
`default_nettype wire
