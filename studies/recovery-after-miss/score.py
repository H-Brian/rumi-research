"""Score the archived trials, check matched states and model the time per job."""
import argparse
import csv
import json
import math
import io
from pathlib import Path
from design import cases

ROOT = Path(__file__).parent
METHODS = ["repeat", "0", "5", "15", "30"]
BASE_SECONDS = 2.5


def read_grid(folder, engine):
    grid = {}
    for method in METHODS:
        with (folder / f"{engine}-{method}.csv").open() as f:
            rows = list(csv.DictReader(f))
        design = list(cases())
        if len(rows) != len(design):
            raise ValueError(f"Missing trials for {engine}/{method}")
        grid[method] = rows
        for row, c, ref in zip(rows, design, grid["repeat"]):
            if int(row["id"]) != c["id"]:
                raise ValueError("Unexpected trial order")
            for field in ("first", "x_mm", "y_mm", "z_mm", "speed_mm_s", "state_digest"):
                if row[field] != ref[field]:
                    raise ValueError(f"Unmatched state in {engine}/{method} at {row['id']}")
            if row["first"] == "1" and row["second"] != "0":
                raise ValueError("Duplicate lift credit")
            for attempt in ("first", "second"):
                if int(row[attempt]) != int(float(row[attempt + "_min_mm"]) >= 70):
                    raise ValueError("Lift and height disagree")
            if row["first"] == "0":
                if float(row["speed_mm_s"]) >= 1:
                    raise ValueError("Recheck settling assumptions before applying delay model")
                for axis in ("x", "z"):
                    target = 0 if method == "repeat" else float(row[axis+"_mm"]) + float(method)*c["n"+axis]
                    if not math.isclose(target, float(row["aim_"+axis+"_mm"]), abs_tol=.002):
                        raise ValueError("Unexpected target")
    return grid


def pack(folder):
    """Only write the compact table after all branches pass matching checks."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    common = ["id", "x_mm", "z_mm", "y_mm", "speed_mm_s", "first_min_mm"]
    writer.writerow(["engine", *common, *[f"min_{m}_mm" for m in METHODS]])
    for engine in ("builtin", "jolt"):
        grid = read_grid(folder, engine)
        for i, r in enumerate(grid["repeat"]):
            writer.writerow([engine, *[r[k] for k in common],
                *[grid[m][i]["second_min_mm"] if r["first"] == "0" else "" for m in METHODS]])
    return out.getvalue()


def archived(path, engine):
    with path.open() as f:
        rows = [r for r in csv.DictReader(f) if r["engine"] == engine]
    if [int(r["id"]) for r in rows] != [c["id"] for c in cases()]:
        raise ValueError("Trial IDs differ from design")
    grid = {m: [] for m in METHODS}
    for row in rows:
        first = float(row["first_min_mm"]) >= 70
        for m in METHODS:
            v = row[f"min_{m}_mm"]
            if bool(v) == first:
                raise ValueError("Unexpected second attempt")
            grid[m].append(dict(row, first=int(first), second=int(bool(v) and float(v)>=70)))
    return grid


def account(n, first, recovered, method, reset=10., look=.5, restock=3., wage=30.):
    """One job per start, one manual intervention per abandoned job."""
    misses = n-first
    done = first+recovered
    failed = n-done
    retry = misses if method != "reset" else 0
    observation = 0 if method in ("reset", "repeat") else retry*look
    t = (n+retry)*BASE_SECONDS + failed*reset + done*restock + observation
    return dict(first=first, recovered=recovered, done=done, resets=failed,
                seconds=t, jobs_h=round(3600*done/t, 2),
                reset_labor_usd=round(wage*reset*failed/3600, 3))


def scenarios(grid, reset=10., look=.5):
    n = len(grid["repeat"])
    first = sum(int(r["first"]) for r in grid["repeat"])
    result = {}
    for method in ["reset", *METHODS]:
        recovered = 0 if method == "reset" else sum(int(r["second"]) for r in grid[method])
        result[method] = account(n, first, recovered, method, reset, look)
    return result


def audit(path):
    engines = {}
    for engine in ("builtin", "jolt"):
        grid = archived(path, engine)
        result = scenarios(grid)
        details = {}
        for method in METHODS[1:]:
            wins = losses = 0
            for fresh, old in zip(grid[method], grid["repeat"]):
                wins += fresh["second"] > old["second"]
                losses += fresh["second"] < old["second"]
            fresh, old = result[method], result["repeat"]
            misses = len(grid[method])-old["first"]
            crossover = .5 + (fresh["done"]*old["seconds"]/old["done"] - fresh["seconds"])/misses
            details[method] = dict(gained=wins, lost=losses,
                                   tie_vs_repeat_look_s=round(crossover, 3))
        suspect = [i for i,row in enumerate(grid["repeat"]) if row["first"] == 0
                   and not 18 <= float(row["y_mm"]) <= 22]
        filtered = {k:[r for i,r in enumerate(v) if i not in suspect] for k,v in grid.items()}
        engines[engine] = dict(base=result, paired_vs_repeat=details,
                    off_floor_ids=[int(grid["repeat"][i]["id"]) for i in suspect],
                    excluding_off_floor=scenarios(filtered),
                    sensitivity_jobs_h={f"reset_{reset}_look_{look}":
                       {k:v["jobs_h"] for k,v in scenarios(grid,reset,look).items()}
                       for reset in (0, 3, 10, 30) for look in (.5, 5, 15)})
    grids = [archived(path, name) for name in ("builtin", "jolt")]
    both = [i for i, (a,b) in enumerate(zip(*(g["repeat"] for g in grids))) if not (a["first"] or b["first"])]
    engines["common_misses"] = dict(n=len(both), **{
        name:{m:sum(g[m][i]["second"] for i in both) for m in METHODS}
        for g,name in zip(grids,("builtin","jolt"))})
    return engines


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pack", type=Path)
    p.add_argument("table", type=Path, nargs="?", default=ROOT/"trials.csv")
    args = p.parse_args()
    if args.pack:
        print(pack(args.pack), end="")
    else:
        print(json.dumps(audit(args.table), indent=2))
