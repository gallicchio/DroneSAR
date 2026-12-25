#!/bin/sh
# The bench designs for ECP5-2ADC-2DAC rev A, synthesized, placed, routed and packed (yosys, nextpnr-ecp5 and ecppack of the
# oss-cad-suite on the PATH). Every pin is constrained; an unconstrained one stops it.
#     ./build.sh             build/head_bench_ecp5.bit: runs from the head's own clock on CLK IN
#     ./build.sh selfclk_lock     the same, LOCK pulled up at the pin
#     ./build.sh selfclk     build/head_bench_selfclk.bit: makes that clock itself, through a cable from CLK OUT to CLK IN; for trying it without a head
set -e
cd "$(dirname "$0")"
mkdir -p build
case "$1" in
    "")      N=head_bench_ecp5; LPF=bench/ecp5_2adc_2dac.lpf ;;
    selfclk) N=head_bench_selfclk; LPF=build/selfclk_all.lpf; cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf > $LPF ;;
    selfclk_lock) N=head_bench_selfclk; OUT=head_bench_selfclk_lock; LPF=build/selfclk_lock_all.lpf
             cat bench/ecp5_2adc_2dac.lpf bench/selfclk.lpf | sed '/PORT "lock"/s/PULLMODE=DOWN/PULLMODE=UP/' > $LPF; grep -q 'PORT "lock".*PULLMODE=UP' $LPF ;;
    *)       echo "no design called $1"; exit 1 ;;
esac
V=bench/$N.v; TOP=$N; N=${OUT:-$N}
yosys -q -l build/$N.yosys.log -p "read_verilog rtl/head_spi.v rtl/head_ctrl.v rtl/uart_bridge.v rtl/clk_watch.v rtl/head_bench_top.v $V; synth_ecp5 -top $TOP -json build/$N.json"
python3 check_inout.py build/$N.json $TOP
grep -i -E "^Warning|^ERROR" build/$N.yosys.log | sort | uniq -c || true
nextpnr-ecp5 --25k --package CABGA256 --speed 6 --json build/$N.json --lpf $LPF \
    --textcfg build/$N.config --threads 2 > build/$N.pnr.log 2>&1 || { tail -n 30 build/$N.pnr.log; exit 1; }
grep -E "TRELLIS_FF:|TRELLIS_COMB:|Max frequency" build/$N.pnr.log | tail -n 5 | sed 's/^Info: *//'
ecppack --compress build/$N.config build/$N.bit
ls -l build/$N.bit | awk '{print $5 " bytes: build/'$N'.bit"}'
