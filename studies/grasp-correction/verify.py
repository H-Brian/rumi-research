"""Check the study's aggregate arithmetic. Python 3.9+, standard library only."""
import json
from math import isclose, isfinite
from pathlib import Path

METHODS = ("previous", "halfway", "risk_limit")


def check(condition, label):
    if not condition:
        raise ValueError(label)


def count(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def validate(group, expected):
    n, retries = group["jobs"], group["executed_retries"]
    check(n == expected and count(retries, n), "Job counts")
    pickups, errors = group["verified_pickups"], group["extreme_errors"]
    check(set(pickups) == set(errors) == set(METHODS), "Comparison methods")
    for method in METHODS:
        check(count(pickups[method], n), "Verified pickups")
        check(count(errors[method], retries), "Extreme errors on executed retries")


def verify_main(d):
    validate(d, 2048)
    n, first = d["jobs"], d["verified_first_lifts"]
    requested, retried = d["retry_requests"], d["executed_retries"]
    views, flagged = d["extra_images"], d["flagged_jobs"]
    check(count(first, n) and count(requested, n - first), "Initial outcomes")
    check(count(views, requested) and retried <= requested, "Requests")
    check(count(flagged, n), "Flagged jobs")
    pickups = d["verified_pickups"]
    errors = d["extreme_errors"]
    rates = {}
    for name in METHODS:
        done = pickups[name]
        check(count(done - first, retried), "Successful retries")
        kept = d["verified_pickups_in_flagged_jobs"][name]
        check(count(kept, flagged) and count(done - kept, n - flagged), "Contact check")
        seconds = (2*n + 0.12*requested + 0.25*views + 2.25*retried
                   + 3*done + 10*(n-done))
        rates[name] = 3600*done/seconds
        check(isclose(rates[name], d["modeled_pickups_per_hour"][name], abs_tol=0.000006),
              "Modeled hourly rate")
        print(f"  {name} · {done}/{n} pickups, {errors[name]}/{retried} extreme errors, "
              f"{rates[name]:.2f} modeled pickups/hour")
    for name in ("previous", "halfway"):
        key = "risk_limit_vs_" + name
        changes = d["paired_pickup_changes"][key]
        gained, lost = changes["gained"], changes["lost"]
        check(count(gained, retried - (pickups[name] - first)), "Gains")
        check(count(lost, pickups[name] - first), "Losses")
        check(gained - lost == pickups["risk_limit"] - pickups[name], "Net pickup change")
        change = d["rate_differences"][key]
        delta = rates["risk_limit"] - rates[name]
        check(isclose(delta, change["estimate"], abs_tol=0.000006), "Rate change")
        print(f"  Risk limit vs {name} · {gained} gained, {lost} lost, "
              f"{delta:+.2f} modeled pickups/hour")
    # The interval endpoints and selection across the full control set are reported.
    # The public aggregates do not contain the original paired batches for resampling.
    for change in d["rate_differences"].values():
        low, high = change["reported_ci95"]
        check(isfinite(low) and isfinite(high) and low <= change["estimate"] <= high,
              "Reported interval bounds")
    check(errors["previous"] > 0, "Nonzero reference error count")
    print(f"  Reduction vs previous · {1-errors['risk_limit']/errors['previous']:.1%}")


def verify_challenges(engine):
    for name in ("shift_30", "shift_55", "new_angles_55"):
        d = engine[name]
        validate(d, 384)
        pickups = d["verified_pickups"]
        print(f"  {name} · halfway minus risk limit "
              f"{pickups['halfway']-pickups['risk_limit']:+d} pickups")
    check(engine["shift_30"]["executed_retries"] == engine["shift_55"]["executed_retries"],
          "Matched retry counts at different displacements")
    follow = engine["new_angles_55"]
    groups = follow["by_degrees"]
    check(set(groups) == {"15", "25", "35", "45"}, "Follow-up angles")
    for group in groups.values():
        validate(group, 96)
    for key in ("jobs", "executed_retries"):
        check(sum(g[key] for g in groups.values()) == follow[key], "Angle denominators")
    for metric in ("verified_pickups", "extreme_errors"):
        for name in METHODS:
            check(sum(g[metric][name] for g in groups.values()) == follow[metric][name],
                  "Angle totals")


def main():
    data = json.loads(Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"))
    for engine in ("jolt", "godot_physics"):
        print(engine)
        study = data["simulation"][engine]
        verify_main(study["main"])
        verify_challenges(study)
    print("Aggregate arithmetic checks passed.")


if __name__ == "__main__":
    main()
