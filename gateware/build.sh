#!/bin/sh
# The digitizer's design, and the bench designs for ECP5-2ADC-2DAC rev A, synthesized, placed, routed and packed (yosys, nextpnr-ecp5 and ecppack of the
# oss-cad-suite on the PATH). Every pin is constrained; an unconstrained one stops it.
#     ./build.sh             build/head_bench_ecp5.bit: runs from the head's own clock on CLK IN
#     ./build.sh selfclk_lock     the same, LOCK pulled up at the pin
#     ./build.sh bench_a     build/bench_a.bit: the digitizer's core on that board, with echoes of its own through the converters; what try_stream.py tries
#     ./build.sh digi_top    build/digi_top.bit: the digitizer itself
#     ./build.sh selfclk     build/head_bench_selfclk.bit: makes that clock itself, through a cable from CLK OUT to CLK IN; for trying it without a head
set -e
cd "$(dirname "$0")"
mkdir -p build
HEAD="rtl/head_spi.v rtl/head_ctrl.v rtl/clk_watch.v"
CORE="$HEAD rtl/core.v rtl/net.v rtl/eth_rx.v rtl/eth_cmd.v rtl/eth_tx.v rtl/eth_tmpl.v rtl/pkt_ring.v rtl/pkt_samples.v rtl/pkt_log.v rtl/ram2k.v rtl/bus_cdc.v rtl/uart_bus.v rtl/ddc.v rtl/raw_cap.v rtl/imu.v rtl/serial_rec.v rtl/serial_tx.v"
RTL="$HEAD rtl/uart_bridge.v rtl/head_bench_top.v"
case "$1" in
    "")      N=head_bench_ecp5; LPF=bench/ecp5_2adc_2dac.lpf ;;
    bench_a) N=bench_a; LPF=bench/bench_a.lpf; RTL="$CORE bench/echo_gen.v rtl/pll_25.v"; SPEED="--freq 50"; VER="chparam -set VERSION 32'h$(date +%Y%m%d) bench_a;" ;;
    digi_top) N=digi_top; LPF=build/digi_top.lpf; python3 digi_lpf.py; RTL="$CORE rtl/house.v rtl/i2c_reg.v rtl/adc9251.v rtl/pll_25.v"; V=rtl/digi_top.v; SPEED="--freq 50"; VER="chparam -set VERSION 32'h$(date +%Y%m%d) digi_top;" ;;
    selfclk) N=head_bench_selfclk; LPF=build/selfclk_all.lpf; cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf > $LPF ;;
    selfclk_lock) N=head_bench_selfclk; OUT=head_bench_selfclk_lock; LPF=build/selfclk_lock_all.lpf
             cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf | sed '/PORT "lock"/s/PULLMODE=DOWN/PULLMODE=UP/' > $LPF; grep -q 'PORT "lock".*PULLMODE=UP' $LPF ;;
    *)       echo "no design called $1"; exit 1 ;;
esac
V=${V:-bench/$N.v}; TOP=$N; N=${OUT:-$N}
yosys -q -l build/$N.yosys.log -p "read_verilog -Irtl $RTL $V; $VER synth_ecp5 -top $TOP -json build/$N.json"
python3 check_inout.py build/$N.json $TOP
grep -i -E "^Warning|^ERROR" build/$N.yosys.log | sort | uniq -c || true
nextpnr-ecp5 --25k --package CABGA256 --speed 6 --json build/$N.json --lpf $LPF \
    --textcfg build/$N.config --threads 2 $SPEED ${SEED:+--seed $SEED} > build/$N.pnr.log 2>&1 || { tail -n 30 build/$N.pnr.log; exit 1; }
grep -E "TRELLIS_FF:|TRELLIS_COMB:|Max frequency" build/$N.pnr.log | tail -n 9 | sed 's/^Info: *//'
ecppack --compress build/$N.config build/$N.bit
ls -l build/$N.bit | awk '{print $5 " bytes: build/'$N'.bit"}'
