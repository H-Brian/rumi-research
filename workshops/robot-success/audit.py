"""Repeat the workshop's endpoint exercise using Python 3, no dependencies.

Put audit.py, results.csv and recovery.csv in one folder. Try
    python audit.py
    python audit.py --height 65 --radius 30
Then try a stricter radius. Which successful placements are now rejected?

Source: H-Brian/rumi-research, studies/scara-insertion, a3c7fa4f2123.
This retrospective exercise uses endpoint values rounded to 0.001 mm.
The reference label checks lift, carry and six final samples including
speed and gripper separation. Some geometric criteria are shared. Agreement
on the same examples cannot independently validate a stopping rule.
"""
import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(stream)]


def score(rows, height, radius):
    counts = dict(accepted_successes=0, accepted_failures=0, missed_successes=0, rejected_failures=0)
    for r in rows:
        # Try replacing this check with your own definition.
        accepted = r["endZ"] < height and math.hypot(r["endX"], r["endY"]) < radius
        if r["done"]:
            counts["accepted_successes" if accepted else "missed_successes"] += 1
        else:
            counts["accepted_failures" if accepted else "rejected_failures"] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height", type=float, default=65, help="Maximum height in mm (exclusive)")
    parser.add_argument("--radius", type=float, default=math.inf, help="Maximum lateral error in mm (exclusive)")
    parser.add_argument("--build", action="store_true", help="Rebuild the offline data.js file from the two CSVs")
    args = parser.parse_args()
    if not args.height > 0 or not args.radius > 0:
        parser.error("Thresholds must be positive.")
    base, follow = read("results.csv"), read("recovery.csv")
    # The 16 zero corrections repeat 16 lowered cases from the main run.
    extras = [r for r in follow if r["correction"] > 0]
    assert len(base) == 128 and len(follow) == 64 and len(extras) == 48
    for name, rows in (("Main", base), ("Corrections", extras), ("All", base + extras)):
        print(name, len(rows), score(rows, args.height, args.radius))
    if args.build:
        keys = ("width", "offset", "hz", "lower", "correction", "endX", "endY", "endZ", "done")
        records = [{k: row[k] for k in keys if k in row} for row in base + follow]
        payload = json.dumps(records, separators=(",", ":"))
        (HERE / "data.js").write_text("const runs = " + payload + ";\n", encoding="utf-8")


if __name__ == "__main__":
    main()
