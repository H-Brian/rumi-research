#!/bin/sh
set -eu
: "${PYTHON:=python3.12}"
for seed in 17 29 43; do
    "$PYTHON" verify.py "$seed" > "work/audit-$seed.log" 2>&1 &
    workers="${workers:-} $!"
done
failed=0
for worker in $workers; do wait "$worker" || failed=1; done
cat work/audit-*.log
test "$failed" -eq 0
"$PYTHON" verify.py score
