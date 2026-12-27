#!/usr/bin/env bash
# Score from scratch with Godot 4.8 and Python. Preserve the published files.
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c PLAN.sha256
sha256sum -c SCORER.sha256
(cd physics && sha256sum -c PHYSICS.sha256)
out=$(mktemp -d "$PWD/rerun.XXXXXXXX")
echo "New results go to $out"
for cohort in replay fresh; do
  seed=2026122800
  count=24
  if [ "$cohort" = fresh ]; then
    seed=2026122900
    count=32
  fi
  mkdir "$out/$cohort"
  godot --headless --path physics --fixed-fps 120 --script simulate.gd -- "$out/$cohort/jolt.jsonl" "$seed" "$count" &
  jolt=$!
  godot --headless --path physics/godotphysics --fixed-fps 120 --script simulate.gd -- "$out/$cohort/godot.jsonl" "$seed" "$count" &
  godot_pid=$!
  wait "$jolt"
  wait "$godot_pid"
done
python evaluate.py --fresh "$out/fresh" --replay "$out/replay" --out "$out/results"
python recount.py "$out/results/windows.csv"
if cmp -s "$out/results/windows.csv" results/windows.csv; then
  echo "All reference intervals and decisions matched the published CSV."
else
  echo "The CSV differs. Check inputs, solver and runtime versions before interpreting the change."
  exit 1
fi
