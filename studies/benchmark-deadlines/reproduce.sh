#!/bin/sh
# Run from a clean copy using Linux, CPython 3.12 and x86-64 CPU wheels.
set -eu
sha256sum -c plan.sha256
sha256sum -c driver.sha256
sha256sum -c margins.sha256
sha256sum -c extras.sha256
mkdir -p work/expected
cp cases.csv results.json margins.json starts.svg work/expected/
python3.12 -m venv work/venv
export PYTHON="$PWD/work/venv/bin/python"
"$PYTHON" -m pip install --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu
"$PYTHON" -m pip install --no-deps --only-binary=:all: -r requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$PYTHON" fetch.py
tasks='push slide reach-v3 drawer-open-v3 pick-place-v3 push-v3'
sh batch.sh 0 measure $tasks
follow=$("$PYTHON" score.py follow)
if test -n "$follow"; then
  sh batch.sh 1 measure $follow
  sh batch.sh 1 verify $follow
fi
sh batch.sh 0 verify $tasks
"$PYTHON" score.py
"$PYTHON" check.py -v
"$PYTHON" margins.py
"$PYTHON" figure.py
"$PYTHON" verify_extra.py
cmp cases.csv work/expected/cases.csv
cmp results.json work/expected/results.json
cmp margins.json work/expected/margins.json
cmp starts.svg work/expected/starts.svg
