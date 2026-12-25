#!/bin/sh
# The bench design for ECP5-2ADC-2DAC rev A, synthesized, placed, routed and packed: build/head_bench_ecp5.bit
# (yosys, nextpnr-ecp5 and ecppack of the oss-cad-suite on the PATH). Every pin is constrained; an unconstrained one stops it.
set -e
cd "$(dirname "$0")"
mkdir -p build
yosys -q -l build/head_bench_ecp5.yosys.log -p "read_verilog rtl/head_spi.v rtl/head_ctrl.v rtl/uart_bridge.v rtl/clk_watch.v rtl/head_bench_top.v bench/head_bench_ecp5.v; synth_ecp5 -top head_bench_ecp5 -json build/head_bench_ecp5.json"
python3 check_inout.py build/head_bench_ecp5.json head_bench_ecp5
grep -i -E "^Warning|^ERROR" build/head_bench_ecp5.yosys.log | sort | uniq -c || true
nextpnr-ecp5 --25k --package CABGA256 --speed 6 --json build/head_bench_ecp5.json --lpf bench/ecp5_2adc_2dac.lpf \
    --textcfg build/head_bench_ecp5.config --threads 2 > build/head_bench_ecp5.pnr.log 2>&1 || { tail -n 30 build/head_bench_ecp5.pnr.log; exit 1; }
grep -E "TRELLIS_FF:|TRELLIS_COMB:|Max frequency" build/head_bench_ecp5.pnr.log | tail -n 4 | sed 's/^Info: *//'
ecppack --compress build/head_bench_ecp5.config build/head_bench_ecp5.bit
ls -l build/head_bench_ecp5.bit | awk '{print $5 " bytes: build/head_bench_ecp5.bit"}'
