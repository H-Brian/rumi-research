#!/bin/sh
set -eu
. ./env.sh
export NERO_DATA_PYTHON="$PWD/work/venv/bin/python"
mode="$1"
set --
case "$mode" in
 stream) set -- --stream-images ;;
 saved) ;;
 *) exit 1 ;;
esac
printf '{"accepted_episodes":["episode_007"]}\n' >"work/$mode-only.json"
"$NERO_DATA_PYTHON" work/pipeline/data_pipeline/convert_session.py work/raw --selection "work/$mode-only.json" --output "work/$mode" --alignment-mode ros1_nearest --nearest-tolerance-ms 80 --min-frames 30 "$@"
