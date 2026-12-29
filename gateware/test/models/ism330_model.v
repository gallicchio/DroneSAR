// The motion sensor as its SPI pins show it (ISM330DHCX data sheet: mode 3, first bit 1 to read, the address counts up): 128 registers, new numbers every PERIOD, INT1 high
// from then until the last of them is read. Set n is easily known: byte b (0 to 13) of the outputs is n + 16 b. `noisy` counts the edges of the wires while `flag` is high.
// With `aim` set, the new numbers come 14 us before `flag` rises each time (the pause's length is measured on the pause before): the worst moment for whoever has to read
// 27 us of them before the next sweep. The real one gets there by itself, sooner or later; a short simulation must not wait for luck.
`timescale 1ns/1ps
module ism330_model (input sck, input sdi, input cs_n, output reg sdo, output reg int1, input flag);
    parameter real PERIOD = 1200000.0;                    // 833 Hz
    reg [7:0] r [0:127];
    reg [7:0] sh;
    reg [6:0] a;
    reg       rd;
    integer   k, b, n = 0, noisy = 0;
    reg       on = 0;
    initial begin for (k = 0; k < 128; k = k + 1) r[k] = 0; r[15] = 8'h6B; sdo = 0; int1 = 0; b = 0; end
    reg       aim = 0;
    real      fell = 0, pause = 0;
    task ready; begin
        wait (cs_n);
        n = n + 1; r[30] = 8'h07;
        for (k = 0; k < 14; k = k + 1) r[32 + k] = n + 16 * k;
        int1 = 1;
    end endtask
    always begin #(PERIOD); if (on && !aim) ready; end
    always @(posedge flag) if (fell > 0) pause = $realtime - fell;
    always @(negedge flag) begin
        fell = $realtime;
        if (on && aim && pause > 14000.0) begin #(pause - 14000.0); ready; end
    end
    always @(negedge cs_n) b = 0;
    always @(posedge sck) if (!cs_n) begin
        sh = {sh[6:0], sdi}; b = b + 1;
        if (b == 8) begin rd = sh[7]; a = sh[6:0]; end
        else if (b > 8 && b % 8 == 0) begin
            if (!rd) begin r[a] = sh; if (a == 7'h0D) on = sh[0]; end          // INT1_CTRL: the accelerometer's data ready
            if (rd && a == 7'h2D) int1 = 0;
            a = a + 1;
        end
    end
    always @(negedge sck) if (!cs_n && b >= 8) sdo <= #50 rd ? r[a][7 - b % 8] : 1'b0;
    always @(sck or sdi or cs_n) if (flag === 1'b1) noisy = noisy + 1;
endmodule
