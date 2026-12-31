"""Generate or audit the SO-101 bench sheet. Offline only, no control interface."""
import argparse
import csv
import json
import math
import random
import sys
from collections import Counter

METHODS = ("reset", "repeat", "reaim")
KEYS = ("order", "block", "layout", "policy")
FIELDS = (*KEYS, "session", "clip", "first", "retry", "elapsed_s",
          "observe_s", "assists", "assist_s", "incident", "error_x_mm", "error_z_mm", "notes")


def schedule():
    rng = random.Random(51231)
    layouts = ["center", "small_x_minus", "small_x_plus", "wide_x_minus",
               "wide_x_plus", "small_z_plus", "wide_z_plus", "wide_z_minus"]
    k = 0
    for session in range(1, 4):
        rng.shuffle(layouts)
        for layout in layouts:
            methods = rng.sample(METHODS, len(METHODS))
            for method in methods:
                yield dict(order=str(k+1), block=str(k//3+1), layout=layout, policy=method,
                           session=str(session))
                k += 1


def validate(rows):
    if len(rows) != 72:
        raise ValueError("Keep all 72 scheduled rows, including unrun rows")
    clips = set()
    pending = False
    complete = []
    for row, expected in zip(rows, schedule()):
        if any(row[k] != v for k, v in expected.items()):
            raise ValueError(f"Schedule mismatch at row {expected['order']}")
        if not any(row[k] for k in FIELDS[5:]):
            pending = True
            continue
        if pending:
            raise ValueError("Complete the earlier scheduled rows or log a stop")
        if not row['clip'] or row['clip'] in clips:
            raise ValueError("Missing or duplicate clip ID")
        clips.add(row['clip'])
        if row["first"] not in ("pass", "fail", "unknown", "stop"):
            raise ValueError("Bad first-attempt label")
        retry = row["first"] == "fail" and row["policy"] != "reset"
        if row["retry"] not in (("pass", "fail", "unknown", "stop", "skip") if retry else ("na",)):
            raise ValueError("Inconsistent retry")
        if row["incident"] not in ("0", "1"):
            raise ValueError("Missing incident flag")
        if "stop" in (row["first"], row["retry"]) and row["incident"] != "1":
            raise ValueError("Document a safety stop as an incident")
        if (row["incident"] == "1" or row["retry"] == "skip") and not row["notes"]:
            raise ValueError("Explain skips or incidents")
        elapsed, observe, help_s = (float(row[k]) for k in ("elapsed_s", "observe_s", "assist_s"))
        if not all(map(math.isfinite, (elapsed, observe, help_s))) or not (
                elapsed > 0 and 0 <= observe <= elapsed and 0 <= help_s <= elapsed):
            raise ValueError("Invalid clock")
        if int(row["assists"]) < 0 or bool(help_s) != bool(int(row["assists"])):
            raise ValueError("Assist count and time must agree")
        if row["policy"] == "reaim" and retry and row["retry"] != "skip" and not observe:
            raise ValueError("Record the time spent locating the cube again")
        if row["policy"] == "reaim" and retry and row["retry"] in ("pass","fail","unknown"):
            if not all(math.isfinite(float(row[k])) for k in ("error_x_mm","error_z_mm")):
                raise ValueError("Enter finite measurement errors for observed retries")
        elif row["error_x_mm"] or row["error_z_mm"]:
            raise ValueError("Unexpected measurement errors for this row")
        if row["incident"] == "1":
            pending = True
        complete.append(row)
    return complete


def summary(rows):
    per_method = {}
    for m in METHODS:
        group = [r for r in rows if r["policy"] == m]
        if not group:
            continue
        first = Counter(r["first"] for r in group)
        retry = Counter(r["retry"] for r in group)
        done = first["pass"] + retry["pass"]
        t = sum(float(r["elapsed_s"]) for r in group)
        errors = [float(r[k]) for r in group if r["error_x_mm"] for k in ("error_x_mm","error_z_mm")]
        rms = round(math.sqrt(sum(e*e for e in errors)/len(errors)),2) if errors else None
        per_method[m] = dict(n=len(group), pooled_axis_rmse_mm=rms, first=dict(first), retry=dict(retry),
            lifts=done, elapsed_s=round(t, 2), lifts_h=round(3600*done/t, 2),
            assists=sum(int(r["assists"]) for r in group),
            assist_s=round(sum(float(r["assist_s"]) for r in group), 2),
            observe_s=round(sum(float(r["observe_s"]) for r in group), 2),
            incidents=sum(int(r["incident"]) for r in group))
    return per_method


def report(rows):
    observed = validate(rows)
    result = dict(run=len(observed), scheduled=72, summary=summary(observed))
    if any(int(r["incident"]) for r in observed):
        result["status"] = "Stopped. Review incident before further testing."
    elif len(observed) < 72:
        result["status"] = "Incomplete. No comparative decision."
    else:
        result["status"] = "Exploratory pilot. Review video and uncertainty."
        layouts = {}
        for layout in sorted({r["layout"] for r in observed}):
            layouts[layout] = summary([r for r in observed if r["layout"] == layout])
        result["by_layout"] = layouts
        def lifted(r):
            return int("pass" in (r["first"], r["retry"]))
        blocks = [dict((r["policy"], lifted(r)) for r in observed[i:i+3])
                  for i in range(0, len(observed), 3)]
        for m in ("reset", "repeat"):
            delta = [b["reaim"] - b[m] for b in blocks]
            result["reaim_vs_" + m] = dict(gained=delta.count(1), lost=delta.count(-1),
                                          tied=delta.count(0))
        result["leave_out_one_session"] = {
            s: summary([r for r in observed if r["session"] != s]) for s in ("1", "2", "3")}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sheet", nargs="?")
    args = p.parse_args()
    if args.sheet:
        with open(args.sheet, newline="", encoding="utf-8-sig") as f:
            print(json.dumps(report(list(csv.DictReader(f))), indent=2))
    else:
        w = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(schedule())
