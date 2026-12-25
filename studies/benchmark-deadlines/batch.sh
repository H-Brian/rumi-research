#!/bin/sh
set -eu
batch=$1
mode=$2
shift 2
for task in "$@";do
  "${PYTHON:-python}" run.py "$task" "$batch" "$mode" >"work/$task-$batch-$mode.log" 2>&1 &
  workers="${workers:-} $!"
done
bad=0
for worker in $workers; do wait "$worker" || bad=1; done
for task in "$@";do tail -5 "work/$task-$batch-$mode.log";done
exit "$bad"
