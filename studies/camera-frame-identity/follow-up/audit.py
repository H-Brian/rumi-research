"""Check metadata coverage and validate the screen against the original positive case."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from fetch import path, refs, verify
from screen import screen


def check():
    repos = defaultdict(list)
    for x in refs["metadata"]:
        assert verify(path(x), x)
        j = json.loads(path(x).read_bytes())
        assert j["usable_for_training"] and j["state"] == "finalized"
        cameras = [t for t, s in j["specs"].items() if s["kind"] == "rgb"]
        assert len(cameras) == 3
        warnings = j.get("warnings", [])
        hit = any(
            "duplicate" in msg.lower() and any(topic in msg for topic in cameras)
            for msg in warnings
        )
        repos[x["repo"]].append((j["start_ns"], hit))
    return {
        repo: {
            "eligible_files": len(d),
            "distinct_start_times": len({t for t, _ in d}),
            "duplicate_camera_warnings": sum(hit for _, hit in d),
        }
        for repo, d in sorted(repos.items())
    }


if __name__ == "__main__":
    p = Path(sys.argv[1])
    assert verify(
        p,
        {"sha256": "e848aeba9e3d32687c6b35fb49db17d1b55e90a5574796afc76a7d7100ab184d"},
    )
    out = {"known_case": screen(p), "metadata": check()}
    print(out)
    Path("results/control.json").write_text(json.dumps(out, indent=2) + "\n")
