"""Regression check for two export paths from one recording.

Input is two private.json traces produced by observe.py from the same episode.
Exit 1 on a source selection discrepancy. An equal length alone is insufficient.
"""

import argparse
import json
from pathlib import Path


def mismatch(left, right):
    if not left["target_times"] or left["target_times"] != right["target_times"]:
        raise ValueError("Empty or non-identical sample grids")
    for trace in (left, right):
        if len(trace["used"]) != len(trace["target_times"]):
            raise ValueError("One or more missing source identities")
        if not all(type(i) is int and i >= 0 for i in trace["used"]):
            raise ValueError("Unresolved source position")
    return [
        j
        for j, (i, k) in enumerate(zip(left["used"], right["used"], strict=True))
        if i != k
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    bad = mismatch(
        json.loads(args.left.read_text()), json.loads(args.right.read_text())
    )
    print(json.dumps({"different_source_rows": bad}))
    raise SystemExit(int(bool(bad)))
