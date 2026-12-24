#!/bin/sh
# Requires Python packages from requirements.txt and FFmpeg/FFprobe on PATH.
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum -c PLAN.sha256
python get_inputs.py
python decode.py
python fit.py
python compare_previous.py
python review.py 256
python review.py 500
python analyze.py
python verify.py
