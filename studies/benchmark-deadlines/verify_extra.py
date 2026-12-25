"""Recount descriptive results from goal distances, and compare every plotted case."""

import csv
import json
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


def verify():
    with open("cases.csv") as f:
        rows = list(csv.DictReader(f))
    data = {}
    rewards = {}
    for row in rows:
        if not row["step_50_mm"]:
            continue
        key = row["task"] + "_" + row["batch"]
        rewards.setdefault(key, {}).setdefault(row["substep_multiplier"], []).append(
            float(row["return_50"])
        )
        g = data.setdefault(key, {})
        case = g.setdefault(int(row["case"]), {})
        case[int(row["substep_multiplier"])] = float(row["step_50_mm"])
        case["out"] = float(row["initial_mm"]) >= 50
    margins = json.loads(Path("margins.json").read_text())
    results = json.loads(Path("results.json").read_text())
    assert data.keys() == margins.keys()
    marks = []
    for key, items in data.items():
        task, b = key.split("_")
        label = ("screen", "confirm")[int(b)]
        report = results[task][label]
        for f, values in rewards[key].items():
            assert (
                len(values) == 128
                and round(statistics.mean(values), 5)
                == report["scale"][f]["return_50_mean"]
            )
        assert sorted(items) == list(range(128))
        for ab in ("1_to_2", "1_to_4", "2_to_4"):
            a, b = map(int, ab.split("_to_"))
            changed = [
                r for r in items.values() if min(r[a], r[b]) < 50 <= max(r[a], r[b])
            ]
            near = sum(49 <= r[a] <= 51 or 49 <= r[b] <= 51 for r in changed)
            far = sum(min(r[a], r[b]) <= 40 and max(r[a], r[b]) >= 60 for r in changed)
            assert report["physics"][ab]["flips"] == len(changed)
            assert margins[key][ab] == {
                "flipped": len(changed),
                "either_within_1mm": near,
                "both_beyond_1mm": len(changed) - near,
                "both_at_least_10mm": far,
                "median_abs_delta_mm": round(
                    statistics.median(abs(r[a] - r[b]) for r in changed), 3
                )
                if changed
                else None,
                "started_outside": sum(r["out"] for r in items.values()),
                "outside_flipped": sum(r["out"] for r in changed),
            }
        for j in (0, 64):
            group = [items[i] for i in range(j, j + 64)]
            print(
                key,
                j,
                "successes",
                *[sum(r[k] < 50 for r in group) for k in (1, 2, 4)],
                "changed vs default",
                *[sum((r[1] < 50) != (r[k] < 50) for r in group) for k in (2, 4)],
            )
        if task == "slide":
            for i in range(128):
                r = items[i]
                marks.append(
                    (("#miss", "#gain"), ("#loss", "#stay"))[r[1] < 50][r[4] < 50]
                )
    chart = ET.parse("starts.svg")
    tags = [x.attrib["href"] for x in chart.iter("{http://www.w3.org/2000/svg}use")]
    assert tags == ["#stay", "#miss", "#loss", "#gain"] + marks and len(marks) == 256
    print("Distances and 256 chart symbols verified.")


if __name__ == "__main__":
    assert __debug__
    verify()
