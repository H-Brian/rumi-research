#!/bin/sh
set -eu
sha256sum -c plan.sha256
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p work/expected
cp results.json raw.json secondary.json work/expected/
python fetch.py
python study.py
python raw_check.py
python secondary.py
python check.py -v
for f in results.json raw.json secondary.json; do cmp "$f" "work/expected/$f"; done
