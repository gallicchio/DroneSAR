#!/bin/sh
# run_selftest.sh: try the head's models and monitors without a controller.
#
#   sh gateware/test/models/run_selftest.sh          5 to 10 s on a busy machine
#   sh gateware/test/models/run_selftest.sh --all    under a minute: see below
#
# What runs:
#   1. models_unit.v: the two chip models alone, on the synthesizer model's short path and on its general one.
#   2. models_selftest.v, clean sequence only, with every open reading of the data sheet set the other way at once.
#   3. models_selftest.v whole: the clean sequence, then one planted breach for each rule. Shown last.
#   --all adds: the clean sequence on the general path, which must give the same sweeps to the picosecond and the
#   hertz; the clean sequence with each open reading by itself; review_table.v, the review's register table under
#   both readings of the ramp limits; the planted breaches on the general path.
# The last line is "selftest: N rules, N caught" and the exit status 0 only if all of it passed.
#
# Needs iverilog and vvp (oss-cad-suite) on the PATH. Writes nothing into the repository.

set -u
cd "$(dirname "$0")" || exit 2

out=$(mktemp -d) || exit 2
trap 'rm -rf "$out"' EXIT

IV="nice -n 19 iverilog -g2005 -Wall"
VVP="nice -n 19 vvp -n"
HEAD="head_model.v lmx2491_model.v pe43711_model.v"
failed=""

note() { failed="$failed
  $1"; }

# run NAME TOP-BENCH [iverilog options]: compile and run; the log is $out/NAME.log
run() {
    name=$1; bench=$2; shift 2
    if [ "$bench" = models_unit.v ]; then src="models_unit.v lmx2491_model.v pe43711_model.v"; else src="$bench $HEAD"; fi
    # shellcheck disable=SC2086
    if ! $IV "$@" -o "$out/$name.vvp" $src > "$out/$name.cmp" 2>&1; then
        cat "$out/$name.cmp"; note "$name: does not compile"; : > "$out/$name.log"; return 1
    fi
    if [ -s "$out/$name.cmp" ]; then cat "$out/$name.cmp"; note "$name: the compiler warns"; fi
    $VVP "$out/$name.vvp" > "$out/$name.log" 2>&1
    return 0
}

all=0
[ "${1:-}" = "--all" ] && all=1

# the chips alone
for fast in 1 0; do
    run unit$fast models_unit.v -P models_unit.FAST=$fast
    grep -E '^(  FAILED|unit:|UNIT)' "$out/unit$fast.log"
    grep -q '^UNIT PASS$' "$out/unit$fast.log" || note "models_unit.v (FAST=$fast) failed"
done

# the whole self-test is run now and shown last
run full models_selftest.v
grep -q '^SELFTEST PASS$' "$out/full.log" || note "models_selftest.v failed"

# the open readings, all the other way
OTHER="RB_EDGE=1 CLK_WHILE_LE_HIGH=0 COMMIT_LAST_ON_LE=0 LIMIT_REF=1 TRIG_SYNC_TICKS=3 N_ACTS_ON_R16=1 POR_SET=1 TRIG_CUTS_LEN=0 INC_PAST_LEN=1 TRIG_LATCHED=1"
opts=""
for o in $OTHER; do opts="$opts -P models_selftest.$o"; done
# shellcheck disable=SC2086
run other models_selftest.v $opts -P models_selftest.CLEAN_ONLY=1
if grep -q '^SELFTEST PASS' "$out/other.log"; then
    echo "clean sequence with every open reading the other way: clean"
else
    grep -E '^(ERROR|VIOLATION|clean|SELFTEST)' "$out/other.log"
    note "the clean sequence is not clean with the open readings set the other way"
fi

if [ $all = 1 ]; then
    # the general path gives the same sweeps
    run slow models_selftest.v -P models_selftest.FAST=0 -P models_selftest.CLEAN_ONLY=1
    grep -q '^SELFTEST PASS' "$out/slow.log" || note "the clean sequence fails on the general path (FAST=0)"
    if [ "$(grep '^signature:' "$out/full.log")" = "$(grep '^signature:' "$out/slow.log")" ] && grep -q '^signature:' "$out/full.log"; then
        echo "short path and general path: the same sweeps"
    else
        grep '^signature:' "$out/full.log" "$out/slow.log"
        note "the short path and the general path of lmx2491_model.v differ"
    fi
    for o in $OTHER; do
        run one models_selftest.v -P models_selftest.$o -P models_selftest.CLEAN_ONLY=1
        if grep -q '^SELFTEST PASS' "$out/one.log"; then echo "clean sequence with $o: clean"
        else grep -E '^(ERROR|VIOLATION|clean|SELFTEST)' "$out/one.log"; note "the clean sequence is not clean with $o"; fi
    done
    # the review's register table, under both readings of the ramp limits; the second is shown, not judged
    run rev0 review_table.v -P review_table.LIMIT_REF=0
    grep -v '\$finish called' "$out/rev0.log"
    grep -q '^REVIEW TABLE CLEAN$' "$out/rev0.log" || note "the review's register table is not clean with the limits read by Equation 1"
    run rev1 review_table.v -P review_table.LIMIT_REF=1
    grep -v '\$finish called' "$out/rev1.log"
    run slowfull models_selftest.v -P models_selftest.FAST=0
    if grep -q '^SELFTEST PASS$' "$out/slowfull.log"; then echo "planted breaches on the general path: $(grep '^selftest:' "$out/slowfull.log")"
    else grep -E '^(  NOT CAUGHT|  UNEXPECTED|ERROR|selftest|SELFTEST)' "$out/slowfull.log"; note "the planted breaches fail on the general path (FAST=0)"; fi
fi

# the clean sequence and the planted breaches, in full
grep -v -E '\$finish called|^SELFTEST PASS$|^selftest: [0-9]+ rules' "$out/full.log"

if [ -n "$failed" ]; then
    grep -E '^selftest: [0-9]+ rules' "$out/full.log"
    echo "run_selftest: FAILED:$failed"
    exit 1
fi
grep -E '^selftest: [0-9]+ rules' "$out/full.log"
exit 0
