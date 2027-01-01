"""Calculate the published comparisons from aggregate data with Python 3.9+."""
from collections import Counter
import json
from math import isclose
from pathlib import Path


def check(ok, context):
    if not ok:
        raise ValueError(context)


def percentiles(changes):
    """All ordered resamples of sessions, using counts of equal totals."""
    sums = {0: 1}
    for _ in changes:
        previous, sums = sums, Counter()
        for total, count in previous.items():
            for x in changes:
                sums[total + x] += count
    n = len(changes)
    check(sum(sums.values()) == n ** n, "Session resample count")
    quantiles = []
    for threshold in (1, 39):  # 1/40 and 39/40
        seen = 0
        for total, count in sorted(sums.items()):
            seen += count
            if 40 * seen >= threshold * n ** n:
                quantiles.append(100 * total / (64 * n))
                break
    return quantiles


def verify_set(label, block):
    n = block["jobs"]
    p = block["verified_pickups"]
    first = block["first_lifts"]
    asked, tried = block["retry_requests"], block["executed_retries"]
    skipped = block["skipped_network"]
    check(n == (1024 if label == "main" else 512), label)
    check(0 <= skipped <= asked and 0 < tried <= asked <= n - first, label)
    check(all(first <= v <= first + tried for v in p.values()), label)
    print(f"  {label} · {n} jobs · {skipped}/{asked} requests skipped a network "
          f"({skipped / asked:.1%})")
    print(f"    Small corrected · {p['small_corrected']} pickups · "
          f"{p['small_corrected'] - first}/{tried} retries recovered")
    print(f"    Enlarging the raw network · {p['larger_raw'] - p['small_raw']:+d} pickups")
    for column, change_key, interval_key in (
        ("small_raw", "small_correction_gains_per_64_jobs", "small_correction_ci95_pp"),
        ("larger_corrected", "corrected_small_minus_larger_per_64_jobs",
         "corrected_small_minus_larger_ci95_pp"),
    ):
        changes = block[change_key]
        check(64 * len(changes) == n and all(abs(x) <= 64 for x in changes), change_key)
        check(p["small_corrected"] - p[column] == sum(changes), change_key)
        low, high = percentiles(changes)
        reported = block[interval_key]
        # Allow one discrete outcome of Monte Carlo variation in each endpoint.
        check(len(reported) == 2 and reported[0] <= reported[1], interval_key)
        check(all(abs(a - b) <= 100 / n + 1e-6
                  for a, b in zip((low, high), reported)), interval_key)
        print(f"    Small corrected vs {column} · {sum(changes):+d} pickups · "
              f"{100*sum(changes)/n:+.2f} pp · resampled 95% [{low:+.2f}, {high:+.2f}] pp")


def verify_timing(data):
    cpu = data["main_cpu_ms"]
    low, high = cpu["median_savings_ci95"]
    savings = cpu["larger_corrected"] - cpu["selective"]
    check(low <= savings <= high and low <= 0 <= high, "Decision timing")
    print(f"  Median CPU saving · {savings:+.2f} ms · reported 95% [{low:+.2f}, {high:+.2f}]")
    b = data["main"]
    n, attempts = b["jobs"], b["executed_retries"]
    speed = data["speed"]
    base = speed["standard"]["pickups"]
    check(base == b["verified_pickups"]["small_corrected"], "Standard timing")
    rates = {}
    for name, item in speed.items():
        done, ticks = item["pickups"], item["retry_ticks"]
        check(0 <= item["gained"] <= n - base and 0 <= item["lost"] <= base, name)
        check(done == base + item["gained"] - item["lost"], name)
        check(60 * attempts <= ticks <= 480 * attempts, name)
        seconds = (2*n + 0.12*b["retry_requests"] + ticks/240 + 0.25*attempts
                   + 3*done + 10*(n-done))
        rates[name] = 3600 * done / seconds
        check(isclose(rates[name], item["pickups_per_hour"], abs_tol=0.000051), name)
        print(f"  {name} · {ticks/240/attempts:.3f} s per retry · "
              f"{done} pickups · {rates[name]:.1f}/h")
    print(f"  Fast vs standard · {rates['fast']/rates['standard']-1:+.1%}")


def verify_replay(data):
    rows = data["replay"]
    frames = data["windows"] * data["frames_per_window"]
    for interval in (10, 20, 40):
        check(rows[f"every_{interval}"]["calls"] * interval == frames, "Replay calls")
    baseline, adaptive = rows["every_10"], rows["adaptive"]
    for row in rows.values():
        check(0 <= row["windows_beating_hold"] <= data["windows"], "Hold comparison")
        check(0 < row["calls"] <= baseline["calls"], "Plan count")
    check(data["copy_each_frame_mae"] < baseline["mae"] < baseline["matched_hold_mae"],
          "Hold comparison changed rank")
    for reference, key in ((baseline["mae"], "adaptive_minus_10_frames_ci95"),
                           (data["equal_call_schedules_mae"], "adaptive_minus_equal_calls_ci95")):
        diff = adaptive["mae"] - reference
        low, high = data[key]
        check(low <= diff <= high and low <= 0 <= high, key)
        print(f"  Adaptive minus {reference:.4f} · {diff:+.4f} · reported 95% "
              f"[{low:+.4f}, {high:+.4f}]")
    print(f"  Would skip {1-adaptive['calls']/baseline['calls']:.1%} of model calls")
    print(f"  Every-frame hold {data['copy_each_frame_mae']:.4f} · "
          f"ten-frame model {baseline['mae']:.4f} · "
          f"ten-frame hold {baseline['matched_hold_mae']:.4f}")


def main():
    data = json.loads(Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"))
    for engine in ("jolt", "godot_physics"):
        print(engine)
        record = data["simulation"][engine]
        for group in ("main", "stress"):
            verify_set(group, record[group])
        verify_timing(record)
    print("SmolVLA offline replay")
    verify_replay(data["smolvla"])
    print("Aggregate arithmetic checks passed.")


if __name__ == "__main__":
    main()
