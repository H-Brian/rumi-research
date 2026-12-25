"""Do the tactile arrays appear in the raw stream on the indicated timeline?"""

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from study import episodes, root


def key(data):
    return np.rint(data * 10).astype("<i2").tobytes()


def audit():
    manifest = json.loads(Path("sources.json").read_bytes())
    rows = []
    for ep, fam, m, x, c, t, values in episodes():
        rel = f"sensors/paxini_fingertip/episode_{ep:06d}"
        if rel + "/alignment.json" not in manifest["sha256"]:
            continue
        sub = root / rel
        a = json.loads((sub / "alignment.json").read_bytes())
        assert a["source_raw_episode"] == m["source_raw_episode"]
        for pad in range(2):
            times = defaultdict(list)
            ts = []
            with (sub / f"sensor_{pad + 1}.csv").open(encoding="utf-8-sig") as f:
                rd = csv.reader(f)
                fields = next(rd)
                assert (
                    fields[3] == "calibrated_timestamp_ns"
                    and fields[7] == "p_00_fx"
                    and fields[-1] == "p_51_fz"
                )
                for r in rd:
                    stamp = (int(r[3]) - int(a["episode_start_timestamp_ns"])) / 1e9
                    ts.append(stamp)
                    times[key(np.array(r[7:], float))].append(stamp)
            # Repeated arrays are ambiguous. Test existence, not unique source identity.
            dif = []
            missing = 0
            unique = 0
            cnt = 0
            matched_order = 0
            last = -np.inf
            for i, v in enumerate(values[:, pad]):
                if not np.any(v):
                    continue
                cnt += 1
                options = times[key(v)]
                if not options:
                    missing += 1
                    continue
                unique += int(len(options) == 1)
                dif.append(min(abs(s - i / 30) for s in options))
                valid = [s for s in options if s >= last]
                if valid:
                    last = min(valid)
                    matched_order += 1
            rows.append(
                dict(
                    episode=ep,
                    pad=pad,
                    nonzero=cnt,
                    missing=missing,
                    unique=unique,
                    greedy_in_order=matched_order,
                    within_100ms=sum(x <= 0.1 for x in dif),
                    raw_reversals=int(np.sum(np.diff(ts) < 0)),
                )
            )
    assert len(rows) == 32
    totals = {
        k: sum(r[k] for r in rows) for k in rows[0] if k not in ("episode", "pad")
    }
    print(totals)
    Path("raw.json").write_text(
        json.dumps(dict(totals=totals, checks=rows), indent=2) + "\n"
    )


if __name__ == "__main__":
    audit()
