"""Recount the published aggregates and compute the illustrative probability."""
import json
from pathlib import Path


def check(ok, label):
    if not ok:
        raise ValueError(label)


def main():
    data = json.loads(Path(__file__).with_name("totals.json").read_text(encoding="utf-8"))
    rec = data["marker_recordings"]
    rows = [rec[key] for key in ("success", "failure", "timeout")]
    for r in rows:
        check(0 <= r["usable_at_original_stop"] <= r["attempts"], "Endpoint coverage")
        check(0 < r["reviewed_frames"] <= r["original_frames"], "Clip length")
    n = sum(r["attempts"] for r in rows)
    kept = sum(r["usable_at_original_stop"] for r in rows)
    won = rec["success"]["attempts"]
    kept_wins = rec["success"]["usable_at_original_stop"]
    check((n, won, kept, kept_wins) == (350, 151, 273, 150), "Recording counts")
    print(f"All attempts {won}/{n} = {won/n:.1%}. Usable stops {kept_wins}/{kept} = {kept_wins/kept:.1%}.")
    original = sum(r["original_frames"] for r in rows)
    reviewed = sum(r["reviewed_frames"] for r in rows)
    cut = sum(r["original_frames"] - r["reviewed_frames"] for r in rows[1:])
    check((original, reviewed, cut) == (143873, 118508, 23887), "Recorded time")
    before, after = [won * rec["frames_per_second"] * 60 / t for t in (original, reviewed)]
    check(round(before, 3) == 0.945 and round(after, 3) == 1.147, "Rate")
    print(f"Successes per recorded minute {before:.3f} to {after:.3f} (+{after/before-1:.1%}).")
    print(f"Failures and timeouts account for {cut/(original-reviewed):.1%} of removed time.")

    sim = data["simulated_placements"]
    jobs = sim["stations"] * sim["starts_per_station"]
    camera, target = sim["camera_approvals"], sim["on_target"]
    check(jobs == 1536 and all(0 <= row[key] <= jobs for row in (camera, target)
                              for key in ("original", "revised")), "Simulated jobs")
    check(0 <= target["lost"] <= target["original"], "Losses")
    check(0 <= target["gained"] <= jobs - target["original"], "Gains")
    change = target["revised"] - target["original"]
    approvals = camera["revised"] - camera["original"]
    check(change == target["gained"] - target["lost"] == -97 and approvals == 568, "Changes")
    print(f"{jobs} simulated placements. Approvals {approvals:+d}, on target {change:+d}.")
    shifts = data["simulated_sensor_shifts"]
    for key, expected in (("one_view", (455, 456)), ("both_views", (0, 466))):
        row = shifts[key]
        check((row["flagged"], row["shifted"]) == expected, key)
        print(f"{key} flagged {row['flagged']}/{row['shifted']} shifts.")
    diagnosis = data["simulated_diagnosis"]
    two = diagnosis["two_causes"]
    right = two["mechanical_correct"] + two["software_correct"]
    check((right, 2 * two["cases_per_cause"]) == (124, 128), "Two causes")
    print(f"Two possible causes. Correct calls {right}/{2 * two['cases_per_cause']}.")
    for name, cases, errors, skipped in (("automatic", 320, 7, 61), ("fixed", 320, 5, 179),
                                         ("automatic_combined", 64, 38, 26)):
        row = diagnosis[name]
        check(row["correct"] + row["wrong"] + row["undecided"] == row["cases"] == cases, name)
        check((row["wrong"], row["undecided"]) == (errors, skipped), name)
        print(f"{name} errors {errors}/{cases}, undecided {skipped}.")

    clock = data["simulated_work_rate"]
    seconds = clock["seconds"]
    rates = []
    check(clock["jobs"] == 4608, "Assigned jobs")
    for key, interval in (("every_fourth", 4), ("every_job", 1)):
        row = clock[key]
        check(row["checks"] * interval == clock["jobs"], key)
        elapsed = (seconds["job"] * clock["jobs"] + seconds["retry"] * row["retries"]
                   + seconds["check"] * row["checks"]
                   + seconds["rejection"] * (clock["jobs"] - row["accepted"]))
        check(elapsed == row["elapsed"], key)
        rates.append(3600 * row["accepted"] / elapsed)
        print(f"{key} {row['accepted']} accepted in {elapsed} seconds = {rates[-1]:.1f}/hour.")
    check(clock["every_job"]["accepted"] - clock["every_fourth"]["accepted"] == 88, "Job gain")
    check(round(rates[1] - rates[0], 1) == -10.5, "Hourly rate change")

    q = data["simulated_qualification"]
    check(q["passed_two"] + q["never_passed_two"] == q["stations"] == 80, "Station count")
    missed = q["passed_two"] - q["passed_follow_up"]
    check((missed, q["passed_two"]) == (15, 66), "Follow-up")
    print(f"{missed} of {q['passed_two']} simulated stations failed their next check.")

    p = data["illustrative_comparison"]
    a, b, joint = p["failure_a"], p["failure_b"], p["both_fail"]
    check(max(0, a+b-1) <= joint <= min(a, b) <= max(a, b) <= 1, "Failure probabilities")
    disagree = (a - joint) + (b - joint)
    same = (1 - disagree) ** p["paired_starts"]
    check(round(100 * same, 1) == 86.6, "Illustrative agreement")
    print(f"Chance of identical outcomes on all {p['paired_starts']} hypothetical starts = {same:.1%}.")

    fixed, planned = p["fixed"], p["planned_stops"]
    check(planned["correct_with_gain"] >= fixed["correct_with_gain"] >= .8, "Correct choice")
    check(planned["false_choice_at_tie"] <= fixed["false_choice_at_tie"] <= .05, "False choice")
    gain, tie = planned["mean_pairs_with_gain"], planned["mean_pairs_at_tie"]
    check((round(gain), fixed["pairs"], round(tie)) == (4848, 5700, 5783), "Mean pairs")
    check(gain < fixed["pairs"] < tie <= planned["max_pairs"], "Test budgets")
    print(f"Estimated pairs saved by planned stops with the assumed gain = {1-gain/fixed['pairs']:.1%}.")


if __name__ == "__main__":
    main()
