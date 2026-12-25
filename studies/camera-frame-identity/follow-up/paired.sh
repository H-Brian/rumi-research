#!/bin/sh
set -eu
root="$(cd .. && pwd)"
w="$root/work"
export PYTHONPATH="$w/pipeline/data_pipeline:$w/pipeline/training"
export NERO_MCAP_READER=mcap OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
"$w/venv/bin/python" paired.py "$w"
