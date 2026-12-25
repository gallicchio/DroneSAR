# The digitizer's board against the data sheets' layout sections

Written by `tools/layout_review_d.py` from the board's file: the distances are measured, pad edge to pad edge in mm. Computed and drawn, not built.

## TPS54560 (U1, 6 V)

Rules: tps54560 11.2, page 37.

| the maker's rule | this board | |
|---|---|---|
| VIN bypassed to ground, small loop from the capacitor over VIN to the catch diode's anode | C104 (100 nF) to VIN 0.7, C102 (4.7 uF) to VIN 2.3, C104's ground to D2's anode 3.5 mm | as asked: the diode's return runs in In1, 0.1 mm under the loop |
| GND pin tied to the PowerPAD; PowerPAD to the planes by several vias | vias in the pad: 15; the pin 0.4 mm from the pad | as asked |
| diode and coil close to SW, the switched copper small | D2 to SW 4.1, L1 to SW 4.3 mm; U1_SW's pour 39 mm2 | as asked: the area is what 3 A and two 5 mm parts ask |
| RT resistor as close as possible, short | R116 to RT/CLK 0.9 mm; the node's copper 2.4 mm | as asked |
| COMP, FB, BOOT parts at their pins (figure 62) | R115 0.6, R114 1.1, C111 to BOOT 1.3 mm | as asked |
| top-side ground area to carry heat at full load | 260 mm2 of ground on the lower face within 12 mm of U1 | as asked: 2 A of the 5 A it can give |

## TPS62913 (U2, 3.3 V)

Rules: tps62913 10.1, pages 30 and 31.

| the maker's rule | this board | |
|---|---|---|
| input capacitors as close as possible to VIN and PGND, without vias | C203 (100 nF) to VIN 0.6, its ground to PGND 0.6, C202 (22 uF) to VIN 2.0, its ground to PGND 2.0 mm | as asked |
| coil close to SW, the switched copper small | L2 to SW 0.8 mm; pour 6.5 mm2 | as asked |
| output capacitor's ground close to PGND, coil to capacitor short | L2 to the nearest of the three 0.7, to C204 4.4, C204's ground to PGND 1.2 mm | as asked |
| VO directly to the first output capacitor | a line of its own, 1.2 mm from pin to C204 | as asked |
| NR/SS, VO, FB short and away from SW | C201 to NR/SS 2.0, R206 to FB 1.1 mm; the FB node's copper 2.8 mm | as asked |
| PSNS straight to the ground plane by a via | ground via 0.00 mm from the pad's edge | as asked |
| second filter near the load; the feedback's top taken after it | no second filter: the beads stand at each load (FB1, FB30, FB40, FB50), outside the loop | **differs**: nothing on this rail asks for 10 uV; the converters have their own regulators |

## TPS62913 (U3, 1.1 V)

Rules: tps62913 10.1, pages 30 and 31.

| the maker's rule | this board | |
|---|---|---|
| input capacitors as close as possible to VIN and PGND, without vias | C303 (100 nF) to VIN 0.6, its ground to PGND 0.6, C302 (22 uF) to VIN 2.0, its ground to PGND 2.0 mm | as asked |
| coil close to SW, the switched copper small | L3 to SW 0.8 mm; pour 6.5 mm2 | as asked |
| output capacitor's ground close to PGND, coil to capacitor short | L3 to the nearest of the three 0.7, to C304 4.4, C304's ground to PGND 1.2 mm | as asked |
| VO directly to the first output capacitor | a line of its own, 1.2 mm from pin to C304 | as asked |
| NR/SS, VO, FB short and away from SW | C301 to NR/SS 1.9, R306 to FB 1.1 mm; the FB node's copper 2.6 mm | as asked |
| PSNS straight to the ground plane by a via | ground via 0.00 mm from the pad's edge | as asked |
| second filter near the load; the feedback's top taken after it | no second filter: the beads stand at each load (FB1, FB30, FB40, FB50), outside the loop | **differs**: nothing on this rail asks for 10 uV; the converters have their own regulators |

## TPS259470 (U7, the head's switch)

Rules: tps259470 11.1, page 60.

| the maker's rule | this board | |
|---|---|---|
| 0.1 uF or more between IN and GND, closest to the pins | C703 (100 nF) to IN 0.6, C701 (22 uF) to IN 1.0 mm | as asked |
| 1 uF or more at OUT, physically close | C706 (22 uF) to OUT 0.7 mm | as asked |
| RILM, CdVdt, CITIMER as short as possible; ILM under 50 pF | R701 0.6, C704 0.6, C705 2.8 mm; ILM's copper 5.0 mm | as asked: C705's line goes under V6H by two vias: beside it, it cut that pour and cost 100 mV |
| a separate quiet ground island, joined at one point | one ground plane, 6 ground vias within 3 mm | **differs**: the plane is whole there, and 1.5 A over a square of 15 um copper is 1.7 mV |
| IN and OUT to as much copper as possible | V6_S 25 mm2, V6H 27 mm2 on the lower face | as asked: 0.06 W at 1.5 A and 28 mohm |
| Schottky diode at OUT against negative transients of an inductive load | none | **differs**: the load is a board 11 mm away with capacitors of its own, no coil and no cable |

## THS4521 (U31 to U34)

Rules: ths4521 11.1, page 51.

| the maker's rule | this board | |
|---|---|---|
| feedback short and direct | the farthest of eight resistors from its pins 2.0 mm | as asked: four cells alike, but that U31's lower loop stands 0.56 mm further west, clear of the screw H4 |
| planes removed under input and output pins | ground under them: 100 % in In1 | **differs**: computed: 2 pF there turns the phase margin by 1 degree at a gain of a quarter and the band's edge by 0.03 dB; a hole would cut the return of the pair beside it |
| an output resistor at each output pin | the farthest 0.7 mm | as asked: 47 ohm |
| two 0.1 uF at the supply pins | one 100 nF, the farthest 0.5 mm | **differs**: one each: the second is for the negative supply, here ground |
| two 10 uF within an inch, may be shared | C3001 (10 uF, shared), from the farthest 24.4 mm | **differs**: one, on a plane region |
| 0.22 uF from VOCM to ground near the pin | 100 nF, the farthest 4.7 mm, and C3002 (4.7 uF) shared | **differs**: 100 nF for 220: the 4.7 uF behind it carries the low end |

## AD9251 (U21, U22)

Rules: ad9251, page 35.

| the maker's rule | this board | |
|---|---|---|
| AVDD and DRVDD apart, or a bead between them | two regulators (U4, U5), and a bead for each converter's AVDD | as asked |
| decoupling close to the pins | the farthest 100 nF from the pin it serves 1.3 mm | as asked |
| paddle on ground, several vias, filled | vias in U21's paddle: 17, U22's: 22 | as asked: every via of the board is filled and capped |
| VCM 0.1 uF, VREF 1 uF with 0.1 uF, RBIAS 10 kohm at the pins | VCM 0.8, VREF 0.8, RBIAS 1.9 mm | as asked |
| the serial port still while the converter works | a rule for the FPGA's logic | as asked: docs/DIGITIZER.md; nothing in copper |

## CDCLVD1204 (U20)

Rules: cdclvd1204 11.1, pages 15 and 16.

| the maker's rule | this board | |
|---|---|---|
| a pattern of vias in the thermal land | vias in U20's land: 4 | as asked |
| supply capacitors at the VCC pins (10.2) | the farthest pin from its 100 nF 1.0 mm | as asked |
| 100 ohm at the input, and at each receiver | R2001 to INP0 2.0, R2006 to the FPGA's ball 2.5, R2011 to U21's capacitor 0.5, R2021 to U22's 0.5 mm | as asked: the head's clock runs through R2001's pads to the pins |

## RTL8211F (U40)

Rules: rtl8211f 9.1, page 51 (the maker's Layout Guide itself was not to be had).

| the maker's rule | this board | |
|---|---|---|
| 1.0 V to DVDD10 and AVDD10 alone | pads on 1V0: C4001, C4002, C4003, C4004, C4005, L40, TP8, U40 | as asked |
| low-ESR output capacitor; supply capacitors at the pins | L40 to REG_OUT 1.3, the farthest supply pin from a capacitor 0.0 mm (some stand on the other face, behind the pin) | as asked |
| the paddle on ground | vias in U40's paddle: 14 | as asked |
| RSET and the crystal at their pins (ECP5-2ADC-2DAC's working layout) | R4032 1.3, Y2 3.0 mm | as asked |
| RGMII lines alike, with the delay inside the chip | see tools/net_lengths_d.py | as asked |

## ECP5 (U10)

Rules: FPGA-TN-02038-2.1, sections 15 and 16.

| the maker's rule | this board | |
|---|---|---|
| 15.1, 1.1.1: all power from planes, a plane for the core | 1.1, 3.3 and 1.8 V are regions of In2; 2.5 V is a 0.3 mm line | **differs**: 2.5 V: 0.09 A, 5 mV lost of 20 allowed (sim/digitizer_supply_drop.py) |
| 15.2: a 100 nF at every power pin | 1V1 6 balls, 9 capacitors, farthest 0.4 mm; 1V8D 4 balls, 5 capacitors, farthest 0.4 mm; 2V5 2 balls, 3 capacitors, farthest 0.0 mm; 3V3 10 balls, 11 capacitors, farthest 1.2 mm | **differs**: 15 of them stand on the other face across a ball and its ground ball; not every ball has its own |
| 15.4: fast lines five widths from others | inside a bus down to 0.13 mm; from the receivers' lines the nearest fast line is 1.2 mm (Q2N to CLK50N), the converters' own pins left out | **differs**: the lines of a bus change together and are read half a period later; the nearest to a receiver's line is the FPGA's clock pair, 0.1 mm over its plane and at the converters' own rate, so what it leaves is a constant |
| 15.5: a ground via where a fast line changes sides | tools/ground_check_d.py: every one within 2 mm | as asked |
| 15.7: pairs matched to 0.13 mm | tools/net_lengths_d.py: 0.6 to 1.5 mm | **differs**: 1.5 mm is 9 ps on a 50 MHz clock with edges of 300 ps |
| 3.1: pulls on the configuration pins | PROGRAMN, INITN, DONE 4.7 k up; CFG 010 tied; FL_CS, D2, D3 10 k up | as asked |
| 6.4: clocks on PCLKT pins | gen/fpga.py checks each ball | as asked |
| 8.1, 8.2: TCK down; TDI, TMS, TDO up | TCK 4.7 k down, TDI and TMS 4.7 k up; TDO none | **differs**: TDO: the chip drives it whenever it is read |

53 rules, 13 of them not followed, each with its reason.
