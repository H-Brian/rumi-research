"""Summarize training artifacts. Differences are always zero-based unless indicated."""

import itertools
import json
from pathlib import Path

import numpy as np

from learn import routes, w


def load(route, name):
    return json.loads((w / route / (name + ".json")).read_text())


def differences(a, b):
    return [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]


def feature_diff(a, b):
    d = (a.astype(float) - b.astype(float)) / 255
    return dict(
        rows_changed=int(np.any(d != 0, axis=1).sum()),
        mean_absolute_delta_affected=float(np.abs(d[np.any(d != 0, axis=1)]).mean())
        if d.any()
        else 0.0,
        max_absolute_delta=float(np.max(np.abs(d))),
    )


def compare(left, right):
    a, b = load(left, "private"), load(right, "private")
    changes = differences(a["used"], b["used"])
    assert a["target_times"] == b["target_times"]
    assert a["expected"] == b["expected"]
    output = {}
    for key in a["hashes"]:
        idx = differences(a["hashes"][key], b["hashes"][key])
        output[key] = dict(count=len(idx), positions=idx)
        if key != "wrist":
            assert len(idx) == 0
    with np.load(w / left / "data.npz") as la, np.load(w / right / "data.npz") as ra:
        for k in ("state", "action", "sizes"):
            assert np.array_equal(la[k], ra[k])
        deltas = {f: feature_diff(la[f], ra[f]) for f in ("raw", "video")}
    return dict(
        source_changes=changes,
        all_states_and_actions_equal=True,
        all_grid_times_equal=True,
        changed_audit_times=differences(a["audited_times"], b["audited_times"]),
        decoded=output,
        model_inputs=deltas,
    )


def report(route):
    val = load(route, "verified")
    assert val["passed"] and val["frames"] == 501 and val["dimensions"] == 54
    priv = load(route, "private")
    summary = load(route, "summary")
    assert not summary["decoded_reencode_discrepancies"]
    indexed = load(route, "indexed")
    out = dict(summary)
    out["indexed_checks"] = len(indexed)
    out["indexed_rgb_matches"] = sum(int(t["rgb_equal"]) for t in indexed.values())
    out["indexed_feature_matches"] = sum(
        int(t["feature_equal"]) for t in indexed.values()
    )
    assert (
        out["indexed_feature_matches"]
        == out["indexed_rgb_matches"]
        == out["indexed_checks"]
        == 4
    )
    out.update(
        verifier_passed=True,
        verifier_max_mean_pixel_error=val["max_image_mean_absolute_error_255"],
        wrist_ms_from_grid=[
            round((priv["audited_times"][j] - priv["target_times"][j]) / 1e6, 6)
            for j in (431, 432)
        ],
    )
    return out


def main():
    comparisons = {
        a + "_" + b: compare(a, b) for a, b in itertools.combinations(routes, 2)
    }
    out = dict(routes={k: report(k) for k in routes}, comparisons=comparisons)
    print(json.dumps(comparisons))
    Path("results/export.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
