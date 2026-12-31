#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 design.py
out="${1:-rerun}"
mkdir -p "$out"
out="$(cd "$out" && pwd)"
for method in repeat 0 5 15 30; do
    for engine in builtin jolt; do
        godot --headless --fixed-fps 240 --path "$engine" --script "$PWD/run.gd" -- "$method" "$out/$engine-$method.csv"
    done
done
