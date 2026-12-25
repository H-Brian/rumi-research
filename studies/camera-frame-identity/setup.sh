#!/bin/sh
set -eu
python3.12 -m venv work/venv
v=work/venv/bin/python
"$v" -m pip install --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.10.0+cpu torchvision==0.25.0+cpu
"$v" -m pip install --no-deps --only-binary=:all: -r requirements.txt
sha256sum -c plan.sha256 secondary.sha256
"$v" fetch.py
