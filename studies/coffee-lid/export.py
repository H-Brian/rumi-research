"""Convert local simulation records to the study CSV files. Use a new output directory."""
import argparse
import csv
import json
from pathlib import Path

PREVIOUS = [7100035, 7100157, 7100163, 7100242, 7100290, 7100314, 7100405]
FIRST = PREVIOUS + list(range(7100000, 7100008))
FRESH = list(range(7100020, 7100032))


def read(path):
    return json.loads(path.read_bytes())


def write(path, rows):
    with path.open("x", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def earlier(first, seed):
    for test, path in [("placement", first / "records" / str(seed) / "pair.json"),
                       ("stop", first / "stops" / str(seed) / "stop.json")]:
        if test == "stop" and seed not in FIRST[::3]:
            continue
        trial = read(path)
        if not trial.get("eligible", True):
            continue
        assert trial["wait"]["start_hash"] == trial["move"]["start_hash"]
        for branch in ("wait", "move"):
            for view, x in trial[branch]["looks"].items():
                t = x["truth"]
                v = x["views"]
                pixels = [v[c]["gripper"] for c in ("agentview", "frontview")]
                yield dict(seed=seed, group="previous" if seed in PREVIOUS else "extension",
                           test=test, branch="initial" if view == "now" else branch, view=view,
                           seconds={"now": 0, "early": 1}.get(view, 6),
                           angle_deg=t["lid_deg"], pod=int(t["pod"]), closed=int(t["lid"]),
                           camera=x["route"], p95_mm=x["mm"],
                           wrong=int((x["route"] == "closed") != t["lid"]), touch=int(t["touch"]),
                           grip_close_px=pixels[0], grip_front_px=pixels[1],
                           grip_selected_px=sum(m["in_filter"] for m in v.values()),
                           both_clear=int(not any(pixels)), joint_margin_rad=t["joint_gap"],
                           clearance_mm=t["height_mm"])


def main():
    cli = argparse.ArgumentParser()
    for name in ("repo", "first", "fresh", "out"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    held = read(a.repo / "programs/mimicgen/coffee_d1/heldout.json")
    published = {s: (ok, steps) for s, ok, steps in held["results"]}
    a.out.mkdir(parents=True, exist_ok=False)
    starts, observations, pairs, rechecks = [], [], [], []
    for group, folder, seeds in (("first", a.first, FIRST), ("fresh", a.fresh, FRESH)):
        for seed in seeds:
            name = f"{seed}.json"
            src = read(folder / "starts" / name)
            assert src["seed"] == seed and len(src["actions"]) == src["steps"]
            passed, steps = published[seed]
            starts.append(dict(group=group, seed=seed, published_pass=passed, published_steps=steps,
                               scored=src["success"], steps=src["steps"], graph=src["graph_exit"],
                               camera=(src["verification"] or {}).get("route"),
                               rim_m=(src["machine"] or {}).get("rim_z"),
                               action_hash=src["action_hash"],
                               unavailable="ambiguous yaw" if "lid yaw ambiguous" in (src["error"] or "")
                               else "" if src["verification"] else "no verification"))
            if group == "first":
                rechecks.extend(earlier(folder, seed))
            else:
                result = read(folder / "results" / name)
                assert not result["rows"] or result["stable"]
                observations.extend(result["rows"])
                pairs.extend(read(folder / "paired" / name)["rows"])
    rechecks.sort(key=lambda row: row["test"] == "stop")
    for filename, rows in (("starts", starts), ("observations", observations),
                           ("paired", pairs), ("rechecks", rechecks)):
        write(a.out / (filename + ".csv"), rows)
        print(filename, len(rows))


if __name__ == "__main__":
    main()
