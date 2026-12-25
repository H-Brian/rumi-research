#!/bin/sh
set -eu
: "${PYTHON:=python3.12}"
"$PYTHON" engines.py
for kind in random closer; do
    for seed in 17 29 43; do
        "$PYTHON" compare.py "$kind" "$seed" >"work/$kind-$seed.log" 2>&1 &
        workers="${workers:-} $!"
    done
done
failed=0
for worker in $workers; do wait "$worker" || failed=1; done
cat work/*.log
exit "$failed"
