"""Generate the condition breakdown from the published scores, using only Python."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
with (folder / "scores.csv").open() as f:
    data = list(csv.DictReader(f))
stats = json.loads((folder / "summary.json").read_text())
labels = {"hold": "Hold position", "command": "Copy command", "lag": "Fit lag",
          "physics": "Physics", "physics_bias": "Physics + mean error",
          "t0": "T0", "hybrid": "Physics + T0", "native": "Physics at original times"}
lines = ["# Forecast details", "",
         "Mean per-recording root mean square error, in milliradians. Lower is better. "
         "Each arm has six recordings in B and six in C. The final row in each main table "
         "uses the original command times and is outside the selection rule.", ""]
for arm in ("follower", "leader"):
    info = stats[arm]
    lines += [f"## {arm.capitalize()}", "",
              f"Wins count recordings with lower whole-second error than **{labels[info['baseline']]}**. "
              "The comparison method was chosen on B and kept for C. End is the last tick.", "",
              "| Method | B | B end | B wins | C | C end | C wins |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for m, label in labels.items():
        def cells(split):
            s = info["methods"][m][split]
            wins = "—" if m == info["baseline"] else str(s["wins"]) + "/6"
            return f"{s['mean_mrad']:.2f} | {s['end_mrad']:.2f} | {wins}"
        lines.append(f"| {label} | {cells('b')} | {cells('c')} |")
    lines += ["", "### By starting pose and joint", "",
              "Two recordings per pose and six per joint in each set. These small groups "
              "describe where the errors occurred. They do not determine the decision.", "",
              "| Set | Slice | Lag | Physics | Physics + mean error | T0 | Physics + T0 | Original times |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for split in "bc":
        for key in ["mid", "high", "side", *list(data[0])[7:]]:
            pose = key in ("mid", "high", "side")
            cells_out = []
            for m in ["lag", "physics", "physics_bias", "t0", "hybrid", "native"]:
                values = [float(row["rmse" if pose else key]) for row in data
                          if (row["arm"], row["method"], row["split"]) == (arm, m, split)
                          and (not pose or row["log"].startswith(key + "_"))]
                assert len(values) == (2 if pose else 6)
                cells_out.append(f"{mean(values):.2f}")
            label = ("Pose " if pose else "") + key.replace("_", " ")
            lines.append(f"| {split.upper()} | {label} | " + " | ".join(cells_out) + " |")
    lines.append("")
(folder / "details.md").write_text("\n".join(lines))
