#!/bin/sh
# Run in follow-up/ after sh setup.sh in the study directory.
set -eu
sha256sum -c selection.sha256
v=../work/venv/bin/python
"$v" fetch.py files
"$v" fetch.py metadata
"$v" screen.py
"$v" verify.py
"$v" audit.py ../work/raw/episode_007/bag/bag_0.mcap
sh paired.sh
"$v" tests.py
