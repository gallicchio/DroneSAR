#!/bin/sh
# Every test of the gateware and the host software, each ending in one line. "all" adds the driver against the models, twice.
# iverilog and vvp on the PATH; python3 with nothing but its standard library (numpy too, for the comparison with sim/boundary_spurs.py).
cd "$(dirname "$0")" || exit 1
mkdir -p build
bad=0
J=$(mktemp -d) || exit 1
trap 'rm -rf "$J"' EXIT
k=100
# each test runs by itself in the background; `collect` waits for those begun so far and prints them in their order
run() { k=$((k + 1)); ( name=$1; shift; if out=$("$@" 2>&1); then echo "ok    $name: $(echo "$out" | grep -v '\$finish' | tail -n 1 | cut -c1-150)"; else : > "$J/bad"; echo "FAIL  $name"; echo "$out" | tail -n 15; fi ) > "$J/$k" & }
collect() { wait; cat "$J"/[0-9]* 2>/dev/null; rm -f "$J"/[0-9]*; [ -e "$J/bad" ] && bad=1; }
# one test bench: compiled without a warning, run, and its last line looked at; build/NAME.log keeps all it printed
sim() {
    n=$1; shift
    iverilog -g2005 -Wall -o build/$n.vvp "$@" > build/$n.compile.log 2>&1
    [ -s build/$n.compile.log ] && { cat build/$n.compile.log; return 1; }
    nice -n 19 vvp -n build/$n.vvp > build/$n.log 2>&1
    grep -v '\$finish' build/$n.log | tail -n 1
    grep -q "all ok" build/$n.log && ! grep -q "FAIL\|VIOLATION" build/$n.log
}
tb() { run "$1" sim "$@"; }
PY=${PY:-python3}
run "the register calculator" $PY ../firmware/test/test_lmx2491.py
[ -x test/models/run_selftest.sh ] && run "the models' own test" test/models/run_selftest.sh
tb tb_uart  test/tb_uart.v rtl/head_spi.v rtl/head_ctrl.v rtl/uart_bridge.v rtl/clk_watch.v rtl/head_bench_top.v
run "the board without a head, simulated" $PY ../firmware/test/try_board.py sim
run "the same with LOCK pulled up" $PY ../firmware/test/try_board.py sim lock
tb tb_smoke test/tb_smoke.v rtl/head_spi.v rtl/head_ctrl.v
tb tb_reset test/tb_reset.v rtl/head_spi.v rtl/head_ctrl.v
tb tb_key test/tb_key.v rtl/head_spi.v rtl/head_ctrl.v
run "the call sign in Morse, heard by another decoder" $PY ../firmware/test/test_morse.py
run "the recorder, against disks that pause, are slow or are full" python3 ../firmware/test/test_record.py
collect
# the digitizer's: numpy, scipy and Verilator besides (EM: a python3 that has the first two)
EM=${EM:-$HOME/.local/micromamba/envs/em/bin/python}
if [ -x "$EM" ] && command -v verilator > /dev/null; then
    run "the down-converter against its model" $EM test/test_ddc.py
    run "the network side" $EM ../firmware/test/test_net.py fast
    run "the GNSS receiver's set-up" python3 ../firmware/test/test_gnss.py
    run "the digitizer's core" $EM ../firmware/test/test_core.py
    collect
    run "the whole digitizer" $EM ../firmware/test/test_digi.py
    run "the core on the bench board, simulated" $EM ../firmware/test/try_stream.py sim
    collect
else
    bad=1; echo "SKIPPED: the digitizer's five tests (no verilator, or no python with numpy: set EM)"
fi
if [ "$1" = all ]; then
    run "the driver against the models" nice -n 19 $PY ../firmware/test/test_sim.py
    run "the same, the data sheets read the other way" nice -n 19 $PY ../firmware/test/test_sim.py ALT
    collect
fi
[ $bad = 0 ] && echo "all ok" || echo "SOMETHING FAILED"
exit $bad
