#!/bin/sh
# Start one outside reviewer of the ORDER'S FILES with GitHub's Copilot CLI, in a folder of its own outside this repository.
#
#   design_reviews/start_order_review.sh <new folder> <model id> <Model-Version> <effort> <limit>
#   e.g. design_reviews/start_order_review.sh ~/review-runs/kimi moonshotai/kimi-k3.1-pro:floor Kimi-K3.1-Pro high 8.00
#        design_reviews/start_order_review.sh ~/review-runs/astra gpt-6.3-astra GPT-6.3-Astra max 3000
#
# The digitizer's board and circuit instead: PACKAGE=make_package_d.py WHAT="a circuit board before it is ordered" design_reviews/start_order_review.sh ...
#
# After ECP5-white-rabbit's script of 2026-12-24 (itself after Hertz to Heart's). The reviewer works on a copy made by
# make_package.py: no chat log, no git history, no names. Outside the repository Copilot's sandbox cannot write to the project,
# and nothing has to be added to ~/.copilot/settings.json.
# - The limit is AI credits ($0.01 each) for a Copilot model. For a model id with a slash it is dollars on OpenRouter, paid with
#   the key in ~/.config/openrouter/key (mode 600): watch_spend.py reads the key's usage each half minute and stops the run.
#   It counts everything the key pays for: one run at a time on one deposit, other boards' runs included. Look for a running
#   copilot first, and read what the key has left.
# - Output, usage and transcript go beside the folder, as <Model-Version>.*; copy REPORT.md, RUN.md and work/ back into
#   design_reviews/<date>_<Model-Version>_order/ when it has ended, without data sheet text and without full paths.
# - No helper agents (--excluded-tools task). Runs at nice 19, detached.
set -e
[ $# -eq 5 ] || { sed -n 4,6p "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd -P)
D=$1; MODEL=$2; NAME=$3; EFFORT=$4; LIMIT=$5
[ -e "$D" ] && { echo "$D exists"; exit 1; }
if pgrep -x copilot > /dev/null; then echo "a copilot is running already: one run at a time on one deposit"; exit 1; fi
mkdir -p "$D/tmp"
D=$(cd "$D" && pwd -P)
case $D in "$(dirname "$HERE")"/*) echo "choose a folder outside the repository"; exit 1 ;; esac
LOG=$(dirname "$D")/$NAME
python3 "$HERE/${PACKAGE:-make_package.py}" "$D/project"
KEY=
case $MODEL in
*/*)
    KEY=$HOME/.config/openrouter/key
    [ "$(stat -c %a "$KEY" 2>/dev/null)" = 600 ] || { echo "no OpenRouter key in $KEY, or others can read it"; exit 1; }
    export COPILOT_PROVIDER_BASE_URL=https://openrouter.ai/api/v1 COPILOT_PROVIDER_TYPE=openai COPILOT_PROVIDER_WIRE_API=responses
    export COPILOT_PROVIDER_API_KEY_COMMAND="cat $KEY"          # the file's name, not the key: the reviewer's shell sees these variables
    export COPILOT_PROVIDER_WIRE_MODEL=$MODEL COPILOT_PROVIDER_VISION=true
    COPILOT_PROVIDER_HEADERS="x-session-id: $(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"; export COPILOT_PROVIDER_HEADERS   # random: stay with one host and its cache
    MODEL=${MODEL%%:*}; MODEL=${MODEL##*/}
    export COPILOT_PROVIDER_MODEL_ID=$MODEL; CAP= ;;
*)  CAP="--max-ai-credits $LIMIT" ;;
esac
PROMPT="You are $NAME (model id $MODEL) at reasoning effort $EFFORT, asked to review ${WHAT:-the files of an order}. Your working directory is the only place you can \
write, and you have no network. Read project/DESIGN_REVIEW_PROMPT.md in full now, then do the whole review it describes, on the copy in project/. Nobody will answer \
questions while you work: make reasonable choices and record them in REPORT.md. Write each table row and each finding into REPORT.md as soon as it is verified: the run \
can be stopped at any moment. Keep going until every section of REPORT.md is filled."
cd "$D"
# shellcheck disable=SC2086
COPILOT_AUTO_UPDATE=false TMPDIR=$D/tmp OMP_NUM_THREADS=1 \
nohup nice -n 19 ionice -c 3 setsid copilot -p "$PROMPT" --model "$MODEL" --reasoning-effort "$EFFORT" $CAP \
    --sandbox --allow-all-tools --allow-all-paths --allow-all-urls --excluded-tools task --no-ask-user --no-custom-instructions \
    --share "$LOG.session.md" --usage-output-file "$LOG.usage.json" --log-dir "$LOG.logs" > "$LOG.out" 2>&1 < /dev/null &
PID=$!
echo $PID > "$LOG.pid"
if [ -n "$KEY" ]; then
    nohup nice -n 19 python3 -I "$HERE/watch_spend.py" "$LOG.pid" "$LIMIT" "$LOG.spend.log" > /dev/null 2>&1 < /dev/null &
    echo $! > "$LOG.watch.pid"
fi
echo "started $NAME ($MODEL, effort $EFFORT, limit $LIMIT): pid $PID, folder $D, log $LOG.out"
