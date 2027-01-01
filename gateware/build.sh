#!/bin/sh
# The digitizer's design, and the bench designs for ECP5-2ADC-2DAC rev A, synthesized, placed, routed and packed (yosys, nextpnr-ecp5 and ecppack of the
# oss-cad-suite on the PATH). Every pin is constrained; an unconstrained one stops it.
#     ./build.sh             build/head_bench_ecp5.bit: runs from the head's own clock on CLK IN
#     ./build.sh selfclk_lock     the same, LOCK pulled up at the pin
#     ./build.sh bench_a     build/bench_a.bit: the digitizer's core on that board, with echoes of its own through the converters; what try_stream.py tries
#     ./build.sh digi_top    build/digi_top.bit: the digitizer itself. Its FPGA is the LFE5U-45F; ECP5-2ADC-2DAC rev A, which the others are for, has the LFE5U-25F
#     ./build.sh selfclk     build/head_bench_selfclk.bit: makes that clock itself, through a cable from CLK OUT to CLK IN; for trying it without a head
set -e
cd "$(dirname "$0")"
mkdir -p build
HEAD="rtl/head_spi.v rtl/head_ctrl.v rtl/clk_watch.v"
CORE="$HEAD rtl/core.v rtl/net.v rtl/eth_rx.v rtl/eth_cmd.v rtl/eth_tx.v rtl/eth_tmpl.v rtl/pkt_ring.v rtl/pkt_samples.v rtl/pkt_log.v rtl/ram2k.v rtl/bus_cdc.v rtl/uart_bus.v rtl/ddc.v rtl/raw_cap.v rtl/imu.v rtl/serial_rec.v rtl/serial_tx.v"
RTL="$HEAD rtl/uart_bridge.v rtl/head_bench_top.v"
case "$1" in
    "")      N=head_bench_ecp5; LPF=bench/ecp5_2adc_2dac.lpf ;;
    bench_a) N=bench_a; LPF=bench/bench_a.lpf; RTL="$CORE bench/echo_gen.v rtl/house.v rtl/i2c_reg.v rtl/pll_25.v"; SPEED="--freq 50"; VER="chparam -set VERSION 32'h$(date +%Y%m%d) bench_a;" ;;
    digi_top) N=digi_top; LPF=build/digi_top.lpf; python3 digi_lpf.py; RTL="$CORE rtl/house.v rtl/i2c_reg.v rtl/adc9251.v rtl/pll_25.v"; V=rtl/digi_top.v; DEV=45k; SPEED="--freq 50"; VER="chparam -set VERSION 32'h$(date +%Y%m%d) digi_top;" ;;
    selfclk) N=head_bench_selfclk; LPF=build/selfclk_all.lpf; cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf > $LPF ;;
    selfclk_lock) N=head_bench_selfclk; OUT=head_bench_selfclk_lock; LPF=build/selfclk_lock_all.lpf
             cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf | sed '/PORT "lock"/s/PULLMODE=DOWN/PULLMODE=UP/' > $LPF; grep -q 'PORT "lock".*PULLMODE=UP' $LPF ;;
    *)       echo "no design called $1"; exit 1 ;;
esac
V=${V:-bench/$N.v}; TOP=$N; N=${OUT:-$N}
yosys -q -l build/$N.yosys.log -p "read_verilog -Irtl $RTL $V; $VER synth_ecp5 -top $TOP -json build/$N.json"
python3 check_inout.py build/$N.json $TOP
grep -i -E "^Warning|^ERROR" build/$N.yosys.log | sort | uniq -c || true
P=build/$N${SEED:+_s$SEED}                       # another seed: another set of files
timeout 1800 nextpnr-ecp5 --${DEV:-25k} --package CABGA256 --speed 6 --json build/$N.json --lpf $LPF \
    --textcfg $P.config --threads ${THREADS:-2} $SPEED ${SEED:+--seed $SEED} > $P.pnr.log 2>&1 || { tail -n 30 $P.pnr.log; echo "no result: a clock missed, or half an hour over. Try another seed: SEED=2"; exit 1; }
# what nextpnr lets pass (ai-pcb-design, guide/firmware/fpga-tools.md): broken hold times, a pad on a ball that is not ours, more global clocks than one corner of the chip has
grep -i "hold/min time violation" $P.pnr.log && exit 1
[ "$(grep -c "promoting clock net" $P.pnr.log)" -le 8 ] || { echo "more than 8 global clocks"; exit 1; }
python3 check_clocks.py $P.pnr.log                # and every clock that was promoted has a tree of its own
[ "$(grep -c "^LOCATE COMP" $LPF)" = "$(sed -n 's/.*TRELLIS_IO: *\([0-9]*\)\/.*/\1/p' $P.pnr.log | head -n 1)" ] || { echo "the pads in use are not the pins of $LPF"; exit 1; }
grep -E "TRELLIS_FF:|TRELLIS_COMB:|Max frequency" $P.pnr.log | tail -n 9 | sed 's/^Info: *//'
ecppack --compress $P.config $P.bit
echo "$(wc -c < $P.bit) bytes: $P.bit"
