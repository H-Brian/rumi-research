"""Descriptive endpoint margins. Independent of trigger selection."""

import csv
import json
from itertools import combinations
from pathlib import Path
from statistics import median


def margins(rows):
    groups = {}
    for r in rows:
        k = r["task"]
        if k.endswith("-v3"):
            continue
        group = groups.setdefault(k + "_" + r["batch"], {})
        samples = group.setdefault(int(r["substep_multiplier"]), {})
        samples[int(r["case"])] = (
            float(r["initial_mm"]),
            float(r["step_50_mm"]),
            int(r["success_bits_hex"], 16) >> (50 - 1) & 1,
        )
    out = {}
    for key, g in groups.items():
        out[key] = {}
        for a, b in combinations((1, 2, 4), 2):
            assert g[a].keys() == g[b].keys()
            changed = []
            for i, (initial, x, yes) in g[a].items():
                other, y, again = g[b][i]
                assert initial == other
                if yes != again:
                    changed.append((min(abs(x - 50), abs(y - 50)), abs(x - y), initial))
            out[key][f"{a}_to_{b}"] = {
                "flipped": len(changed),
                "either_within_1mm": sum(m <= 1 for m, _, _ in changed),
                "both_beyond_1mm": sum(m > 1 for m, _, _ in changed),
                "both_at_least_10mm": sum(m >= 10 for m, _, _ in changed),
                "median_abs_delta_mm": round(median(v for _, v, _ in changed), 3)
                if changed
                else None,
                "started_outside": sum(t[0] >= 50 for t in g[a].values()),
                "outside_flipped": sum(i >= 50 for _, _, i in changed),
            }
    return out


if __name__ == "__main__":
    with open("cases.csv") as f:
        result = margins(csv.DictReader(f))
    Path("margins.json").write_text(json.dumps(result, indent=2) + "\n")
