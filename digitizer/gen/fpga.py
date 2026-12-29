#!/usr/bin/env python3
"""Which ball carries what. A bank has one supply, and that decides the plan:

  banks 6, 7 (left)    1.8 V   a converter each: its data at both edges of its own clock, which must land on a clock ball (PCLKT); the 50 MHz pair
  bank 2 (right)       3.3 V   Ethernet, as on ECP5-2ADC-2DAC, with the receive clock moved to one of the bank's own clock balls; the USB serial line
  bank 3 (right)       3.3 V   motion sensor, two slow lines of the Ethernet chip, spare pins
  banks 0, 1 (top)     3.3 V   everything that leaves the board, and the lamps: the top may be driven while the FPGA has no supply (FPGA-TN-02032, 4.6)
  bank 8 (bottom)      3.3 V   configuration only: its pins have no double-rate output cells (REVB row 1 of ECP5-2ADC-2DAC)

The balls inside a bank may be exchanged at layout; the bank, and the balls marked "clock", may not.
"""
VOLTS = {"0": "3.3", "1": "3.3", "2": "3.3", "3": "3.3", "6": "1.8", "7": "1.8", "8": "3.3"}

_A = "B1 C1 B2 H2 D1 F1 C3 E1 G1 E3 D3 C2 G2 F5 J2".split()             # U21: D0 to D13, then the out-of-range line
_B = "R2 T3 R1 T2 R4 P1 N1 L3 M2 K4 N3 L2 L1 P2 M3".split()             # U22
BITS = ["D%d" % k for k in range(14)] + ["OR"]

USE = {}
for tag, balls in (("A", _A), ("B", _B)):
    for bit, ball in zip(BITS, balls):
        USE["AD%s_%s" % (tag, bit)] = (ball, "in")
CLOCK_BALLS = {"CLK50P": "K1", "CLK50N": "K2", "ADA_DCO": "J1", "ADB_DCO": "M1", "ETH_RXC": "K16", "CLK25": "C8"}
USE.update({
    "CLK50P": ("K1", "lvds"), "CLK50N": ("K2", "lvds"), "ADA_DCO": ("J1", "in"), "ADB_DCO": ("M1", "in"),
    "ADC_SCLK": ("F4", "out"), "ADC_SDIO": ("G5", "io"), "ADC_CSA": ("F3", "out"), "ADC_CSB": ("R3", "out"),
    # Ethernet
    "ETH_RXC": ("K16", "in"), "ETH_RXD0": ("F15", "in"), "ETH_RXD1": ("D16", "in"), "ETH_RXD2": ("C16", "in"), "ETH_RXD3": ("C15", "in"),
    "ETH_RXCTL": ("G16", "in"), "ETH_TXC": ("F16", "out"), "ETH_TXCTL": ("E16", "out"), "ETH_TXD0": ("E14", "out"), "ETH_TXD1": ("D14", "out"),
    "ETH_TXD2": ("B16", "out"), "ETH_TXD3": ("B15", "out"), "ETH_MDC": ("G15", "out"), "ETH_MDIO": ("R16", "od"), "ETH_INT": ("L15", "in"),
    "ETH_RST": ("J15", "od"),
    # to the head
    "SCK": ("A2", "out"), "MOSI": ("B3", "out"), "MISO": ("C4", "in"), "PLL_LE": ("D4", "out"), "ATT_LE": ("D5", "out"), "RAMP_TRIG": ("D6", "out"),
    "RAMP_FLAG": ("D7", "in"), "LOCK": ("A9", "in"), "PA_EN": ("B9", "out"), "CAL_CHOP": ("B10", "out"), "TX_SEL0": ("B11", "out"), "TX_SEL1": ("C12", "out"),
    "SDA": ("B12", "od"), "SCL": ("A13", "od"), "HEAD_EN": ("D12", "out"), "HEAD_FLT": ("D13", "in"),
    # this board's own housekeeping
    "DRV_EN": ("B4", "out"), "CLK_SEL": ("B8", "out"), "TEST_CLK": ("A10", "out"), "CLK25": ("C8", "in"),
    "SYNC6": ("A12", "out"), "SYNC3": ("A15", "out"), "SYNC1": ("E13", "out"), "MON_SDA": ("A3", "od"), "MON_SCL": ("E12", "od"),
    # off the board
    "GNSS_TX": ("C9", "out"), "GNSS_RX": ("B7", "in"), "GNSS_PPS": ("A11", "in"), "GNSS_MARK": ("B13", "out"), "AP_RX": ("A14", "in"),
    # bank 3
    "UART_TXD": ("F12", "in"), "UART_RXD": ("E15", "out"), "UART_RTS": ("C14", "in"),
    "IMU_SCK": ("M15", "out"), "IMU_SDI": ("M16", "out"), "IMU_SDO": ("N16", "in"), "IMU_CS": ("J16", "out"), "IMU_INT1": ("P16", "in"), "IMU_INT2": ("L16", "in"),
    "LED1": ("A7", "out"), "LED2": ("A8", "out"), "LED3": ("A5", "out"), "LED4": ("B6", "out"),
    "FL_CS": ("N8", "out"), "FL_D0": ("T8", "out"), "FL_D1": ("T7", "in"), "FL_D2": ("M7", "io"), "FL_D3": ("N7", "io")})
SPARE = dict(zip(("IO1", "IO2", "IO3", "IO4", "IO5", "IO6", "IO7", "IO8"), "R14 M14 H15 P15 R15 P14 T15 T14".split()))
USE.update({k: (b, "io") for k, b in SPARE.items()})


def problems(balls):
    """What the plan breaks: a ball used twice or that is no signal ball, a clock not on a clock ball, a pair not on a pair, a bank with the wrong supply."""
    at = {b["ball"]: b for b in balls}
    out, seen = [], {}
    for sig, (ball, d) in USE.items():
        b = at.get(ball)
        if b is None or not b["name"].startswith("P"):
            out.append("%s is on %s, which is no signal ball" % (sig, ball))
            continue
        if ball in seen:
            out.append("%s and %s are both on %s" % (sig, seen[ball], ball))
        seen[ball] = sig
        want = "1.8" if sig.startswith(("AD", "CLK50")) else "3.3"
        if VOLTS[b["bank"]] != want:
            out.append("%s wants a %s V bank and %s is in bank %s" % (sig, want, ball, b["bank"]))
        if b["bank"] == "8" and not sig.startswith("FL_"):
            out.append("%s is in bank 8, which is for configuration" % sig)
    for sig, ball in CLOCK_BALLS.items():
        if USE[sig][0] != ball:
            out.append("%s is on %s and the table of clocks says %s" % (sig, USE[sig][0], ball))
        if not at[ball]["use"].startswith("PCLK"):
            out.append("%s is a clock and %s is not a clock ball (%s)" % (sig, ball, at[ball]["use"]))
        elif sig != "CLK50N" and not at[ball]["use"].startswith("PCLKT"):
            out.append("%s must be on the true ball of a clock pair, not %s" % (sig, ball))
    p, n = at[USE["CLK50P"][0]]["name"], at[USE["CLK50N"][0]]["name"]
    if p[:-1] != n[:-1] or p[-1] + n[-1] not in ("AB", "CD"):
        out.append("the 50 MHz pair is on %s and %s, which are not a pair" % (p, n))
    for sig in ("GNSS_TX", "GNSS_RX", "GNSS_PPS", "GNSS_MARK", "AP_RX", "SCK", "MOSI", "MISO", "SDA", "SCL", "SYNC6", "SYNC3", "SYNC1"):
        if at[USE[sig][0]]["bank"] not in "01":
            out.append("%s leaves the board or is up before the FPGA: it wants bank 0 or 1" % sig)
    return out
