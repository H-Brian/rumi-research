"""Recount the Coffee camera decisions offline, using the Python standard library."""
import argparse
import csv
import hashlib
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ("actual", "0", "10", "14", "15", "16", "20", "30", "60", "empty")
PAIRS = [f"{kind}-{branch}-{step}" for kind in ("ordinary", "stop")
         for branch in ("wait", "move") for step in (20, 120)]
METHODS = ("height", "angle", "guarded")


def require(ok, context):
    if not ok:
        raise ValueError(str(context))


def load(folder, name, keys):
    with (folder / (name + ".csv")).open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = {tuple(r[k] for k in keys): r for r in rows}
    require(len(index) == len(rows) > 0, (name, "empty or duplicate keys"))
    return index


def errors(rows, method):
    bad_pass = sum(r[method] == "closed" and r["lid_closed"] == "False" for r in rows)
    alarm = sum(r[method] == "open" and r["lid_closed"] == "True" for r in rows)
    review = sum(r[method] == "review" for r in rows)
    return bad_pass, alarm, review


def earlier(folder, usable):
    rows = load(folder, "rechecks", ("seed", "test", "branch", "view"))
    stops = {"7100035", "7100242", "7100405", "7100002", "7100005"}
    expected = set()
    for test, ids in (("placement", usable), ("stop", stops)):
        for seed in ids:
            expected.add((seed, test, "initial", "now"))
            for arm in ("wait", "move"):
                views = ["early", "final"] + (["14", "16", "20", "30", "120"] if test == "placement" else [])
                expected.update((seed, test, arm, v) for v in views)
        for v in ("early", "final"):
            scores = [sum(rows[s, test, arm, v]["camera"] == "closed" for s in ids)
                      for arm in ("wait", "move")]
            print("Earlier", test, v, "closed calls (wait, move)", scores, "of", len(ids))
    require(set(rows) == expected, "incomplete earlier pairs")
    for (seed, test, arm, view), r in rows.items():
        p = int(r["grip_close_px"]) + int(r["grip_front_px"])
        require((p == 0) == (r["both_clear"] == "1"), r)
        if arm == "move" and view == "final":
            require(p == 0, r)
        require(r["pod"] == "1" and r["touch"] == "0", r)
        require((float(r["angle_deg"]) < 15) == (r["closed"] == "1"), r)
        require(r["camera"] == ("closed" if float(r["p95_mm"]) < 50 else "open"), r)


def check(row):
    case = row["case"]
    angle = float(row["hinge_deg"])
    if case.isdecimal():
        require(math.isclose(angle, int(case), abs_tol=1e-9), row)
        # A radian value at the strict boundary prints as 14.999999999999998 degrees.
        angle = int(case)
    closed = angle < 15
    pod = case != "empty"
    require(row["pod"] == str(pod) and row["lid_closed"] == str(closed), row)
    require(row["task"] == str(pod and closed), row)
    require(row.get("stable", "True") == "True", row)
    if case in CASES or case.endswith("move-120"):
        require(int(row["gripper_pixels"]) == 0, row)
    h, t = row["height_mm"], row["estimate_deg"]
    require(row["height"] == ("review" if not h else "closed" if float(h) < 50 else "open"), row)
    expected = "review" if not t else "closed" if float(t) < 15 else "open"
    require(row["angle"] == expected, row)
    if t:
        require(0 <= float(t) <= 90 and int(row["inliers"]) >= max(100, .45 * int(row["points"])), row)
        if abs(float(t) - 15) <= .5:
            expected = "review"
    require(row["guarded"] == expected, row)


def main(folder):
    for name in ("METHOD.sha256", "FOLLOWUP.sha256"):
        for entry in (ROOT / name).read_text().splitlines():
            digest, file = entry.split()
            require(hashlib.sha256((ROOT / file).read_bytes()).hexdigest() == digest, file)
    attempts = list(load(folder, "starts", ("seed",)).values())
    first = {str(i) for i in [7100035, 7100157, 7100163, 7100242, 7100290, 7100314, 7100405]}
    first.update(map(str, range(7100000, 7100008)))
    fresh = set(map(str, range(7100020, 7100032)))
    require(len(attempts) == len(first | fresh), "start count")
    for group, planned in (("first", first), ("fresh", fresh)):
        rows = [x for x in attempts if x["group"] == group]
        require({x["seed"] for x in rows} == planned, group)
        usable = {x["seed"] for x in rows if x["scored"] == "True" and x["camera"]}
        print(group, len(usable), "of", len(rows), "usable. Excluded", sorted(planned - usable))
        print("Graph failures among passes", sum(x["graph"] == "failure" for x in rows if x["seed"] in usable))
        if group == "first":
            earlier(folder, usable)

    key = ("seed", "case", "depth")
    fixed = load(folder, "observations", key)
    paired = load(folder, "paired", key)
    require(set(fixed) == {(s, c, m) for s in usable for c in CASES for m in ("native", "1mm")}, "static pairs")
    require(set(paired) == {(s, c, "native") for s in usable for c in PAIRS}, "physics pairs")
    for seed in usable:
        require(fixed[seed, "actual", "native"]["cloud_hash"] ==
                paired[seed, "ordinary-move-120", "native"]["cloud_hash"], "ordinary replay differs")
    for x in [*fixed.values(), *paired.values()]:
        check(x)
    for mode in ("native", "1mm"):
        posed = [r for r in fixed.values() if r["depth"] == mode and r["case"].isdecimal()]
        print(mode, len(posed), "posed. False accepts, false alarms, reviews")
        for name in METHODS:
            print(name, errors(posed, name))
        print("Guarded reviews by angle", dict(Counter(r["case"] for r in posed if r["guarded"] == "review")))
        same = sum(fixed[s, "0", mode]["cloud_hash"] == fixed[s, "empty", mode]["cloud_hash"] for s in usable)
        print("Same filtered input with and without pod", same, "of", len(usable))
        for case in ("actual", "16", "empty"):
            print(case, "closed calls", {m: sum(fixed[s, case, mode][m] == "closed" for s in usable) for m in METHODS})
    print("Physics. Closed / open / review")
    for case in PAIRS:
        rows = [paired[s, case, "native"] for s in usable]
        print(case, *[name + " " + "/".join(str(sum(x[name] == v for x in rows))
                     for v in ("closed", "open", "review")) for name in METHODS])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, default=ROOT, nargs="?")
    main(p.parse_args().folder)
