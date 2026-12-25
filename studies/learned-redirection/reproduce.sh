#!/bin/sh
# From this study in a clean checkout on Linux x86-64 with Python 3.12.
set -eu
sha256sum -c plan.sha256
sha256sum -c driver.sha256
rev=9f4476652dc4371618fcbe1607620e2e3b9e46a2
mkdir -p work/expected
cp pairs.csv results.json example.json distance.svg work/expected/
curl -fsSL "https://codeload.github.com/huggingface/lerobot/tar.gz/$rev" -o work/source.tgz
echo 'fd0c07062334ef43d6d609037b254155628d93e639a48ff9b66d0202bb10ccf9  work/source.tgz' | sha256sum -c -
tar -xzf work/source.tgz -C work "lerobot-$rev/src" "lerobot-$rev/tests" "lerobot-$rev/LICENSE"
python3.12 -m venv work/venv
export PYTHON="$PWD/work/venv/bin/python"
"$PYTHON" -m pip install --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu torchvision==0.25.0+cpu
"$PYTHON" -m pip install --no-deps --only-binary=:all: -r requirements.txt
export PYTHONPATH="$PWD/work/lerobot-$rev/src:$PWD/work/lerobot-$rev"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
"$PYTHON" arm.py
sh batches.sh
"$PYTHON" summarize.py
"$PYTHON" check.py -v
"$PYTHON" replay.py
"$PYTHON" figure.py
for f in results.json example.json pairs.csv distance.svg; do
  cmp "$f" "work/expected/$f"
done
