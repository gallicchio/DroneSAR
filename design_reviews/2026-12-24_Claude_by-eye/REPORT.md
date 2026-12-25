# DroneSAR-C rev A, the RF head: a review by eye, 2026-12-24

Read only. Nothing in the repository was changed, no KiCad was started, no web search was used. Coordinates are KiCad's page
coordinates in mm (board x 150 to 250, y 100 to 158). Nothing here was measured: no board exists.

**Rank A: none. Rank B: none. Rank C: 4. Rank D: 4.** I would order this board, once the steps in the repository's own
`docs/reviews/2026-12-24-before-the-order.md` are done. No finding below asks for a change of copper before the order.

## Findings

### C1. J20 can be plugged one column off or turned round, and nothing on the side that is up says so (certain as to the wiring; the harm depends on the supply)

- Where: J20, a bare 2 x 20 pin header on the back. Pin 40 is V12, pins 37 to 39 are V6, pins 35 and 36 are GND, pin 1 is I1P.
- Evidence: `netlist.xml`; the board file's texts (all 40 names and the supply limits are on B.SilkS only); `bom_all.csv`.
- What happens: one column off puts V12 on the V6 rail, against D1 and both 5 V regulators, and V6 on GND. Turned round, V12 goes to I1P and
  its 536 ohm 0402: 0.27 W at 12 V, 1.2 W at 25 V.
- Tried to refute: `docs/HEAD_INTERFACE.md` says the outline and the standoffs must make it impossible. That holds for the
  two-board stack. It does not hold for a ribbon or loose leads, which the same document names as a use. The bring-up's 50 mA limit on 12 V
  makes the first mistake mild; a battery has no such limit.
- Smallest cure: no board change. In the bring-up, a line: check that the plug covers pin 1 and pin 40 before power, and never use a battery through loose leads.
  Rev B: a shrouded header, or "V12 26 V" printed at that end on the top.

### C2. Five tented signal vias stand 0.17 to 0.28 mm from the shield frames' lands (certain as to the distance; a bridge is only possible)

| net | via | gap to the land |
|---|---|---|
| SCK_R | (187.9, 120.8) | 0.17 |
| REF_D | (209.8, 134.9) | 0.17 |
| PA_EN_R | (190.1, 130.5), under SH2's west wall, in a gap between feet | 0.21 |
| SCK_R | (216.0, 124.5) | 0.21 |
| RAMP_FLAG_R | (207.1, 133.0) | 0.28 |

- Evidence: `my/sh.py` on the board file. The frames are soldered by hand with hot air, so only solder mask keeps solder off these vias.
- What happens if one bridges: that line is grounded. PA_EN fails safe; SCK or REF means no lock.
- Smallest cure: after the frames are on, ohms from J20's control pins and TP rails to GND, against the values before. Rev B: move them 0.5 mm.

### C3. The low-pass filter FL2 has less ground around it than Mini-Circuits' test board (certain as to the vias; the effect is to be checked)

- FL2 (LFCN-6000+) at (168.65, 120.1). Its land and the one 0.30 mm hole in each ground pad are the data sheet's drawing exactly.
  The figures were taken on TB-270 / PL-137, which draws 8 holes of 0.38 mm round the part. Here pad 2 has its next ground vias at 1.46 and
  1.51 mm; pad 4 has none nearer than 2.65 mm.
- What may happen: less rejection at the 11.6 and 17.4 GHz harmonics than the typical curve. The pass band should not notice.
- Smallest cure: none now. The bring-up already measures harmonics. Rev B: three or four ground vias west of pad 4.

### C4. The two warnings that protect the transmitter are on the back only (certain; partly known)

- "A 50 ohm load or an antenna on both TX jacks before the amplifier is on" and "Needs moving air: 10 W" are on B.SilkS. In use and on the
  bench the top is up. The top says only "OUT 28 dBm MAX" and "-10 dBm MAX".
- The bring-up says both rules in words, and its first table is the real protection. The amplifier's data sheet promises stability only up to a
  VSWR of 6:1, so an open jack is outside it.
- Smallest cure: a label on the transmitter's can cover.

### D (looks and words)

- D1. "HMC431 VCO", "buffer", "I1" and one "3.3 V" on the top are partly under the frames' lips once the frames are on.
- D2. TP4 has its net's name and no number (known: the Opus order review, F7; left on purpose).
- D3. The schematic's page 5 note allows the dummy load only at 31.75 dB; `HEAD_INTERFACE.md` allows 8 dB, with reasons. The note is the old rule.
- D4. SYN's jack J5 (198.85, 136.6) stands about 2.15 mm from SH2's cover: a fat straight plug touches it. `LAYOUT.md` already says to lead the cable south.

## Looked at and found right

**Schematic, all 11 pages as pictures.** No wire that only seems to touch and no label on a wrong wire. The LO labels cross on purpose at both
mixers, the same way in both, which only sets a sign. Receiver 2 was compared with receiver 1 net by net from the netlist: the same circuit.

**Pins against data sheets, read this evening:** U1, U2, U4, U11, U12, U13, U14, U21, U22, U31, U32, the baluns, FL1, FL20, FL30, FL2, and THS4541's pinout
(U23, U24, U33, U34: feedback pins to the right inputs, PD high is on). Truth tables of U13 and U14 agree with the net names.

**Pins compared from memory only:** U3, U6, U7, U15, U41 to U46, U51 to U53, Y1. Earlier reviews compared these with the sheets.

**Bias:** QPA9501 and the three QPL9503 match the makers' evaluation circuits part for part. Regulator straps give 5.0 V and 9.06 V.
Every RF port that needs a blocking capacitor has one.

**Wake-up state:** PA_EN, TX_SEL0, TX_SEL1 and ATT_LE are each held low by 10 k; the attenuator wakes at 31.75 dB; the switch rests on the dummy load.

**Marks:** pin 1 or cathode of every chip, diode, balun and filter agrees with the pads, on the tiles and the render. J20's 40 printed names agree with the nets.

**RF lines on copper:** 0.32 mm wide, 0.25 mm gap, short; In1 is whole under them but for the meant openings; In2, In3, In4 and B.Cu cut nothing under
an RF line. Paddles: U12 25 vias as the maker draws, QPL9503 3, ADL5380 9, TPS7A4700 9, THS4541 4.

**Lands against the makers' drawings:** the HHM1907B1, SKY13351 and LFCN-6000 match, as do the SMA jacks (132322).

**Shields:** lines cross the walls only in the gaps between feet; no part under a wall, nearest pad 0.98 mm. Empty-box resonances about 7.1 and 8.1 GHz by hand, over the band.

**Person's mistakes that are already covered:** TX into RX by cable (filter and LNA survive 28 dBm, the mixer does not; the jack says -10 dBm MAX);
supply reversed (D1, D2 with a current limit); no fan and open TX jack (first table of the bring-up); a driven header with the head unpowered (interface rule).

**Order form:** filled and capped holes are asked for in the form and the remark.

## Not looked at

- The Gerber files themselves, the placement file and prices (two order reviews did them).
- A field solution of the 50 ohm line. My plain formula, with no copper thickness or mask, gives about 56 ohm; the repository's solver says 50.6. I did not repeat it.
- The drawings of the two frames ordered (BMI-S-203 and -205): not in the repository. I used the sister parts' notch sizes.
- The loop filter's dynamics, the baseband amplifiers' stability, and the thermal model: read, not computed again.
- The digitizer, the gateware and the firmware.
