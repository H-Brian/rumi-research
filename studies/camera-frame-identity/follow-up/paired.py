"""Compare actual image selection before video encoding. Only pixel digests persist in memory."""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import align_episode as ae
from alignment import image_key
from mcap_io import aligned_rgb_frames
from PIL import Image

from fetch import path, refs, verify


def paircheck(episode):
    saved = {}

    def remember(pic, dest, *args, **kwargs):
        key = (Path(dest).parent.name, int(Path(dest).stem))
        if key in saved:
            raise AssertionError("Unexpected replacement")
        assert pic.mode == "RGB"
        saved[key] = (pic.size, hashlib.sha256(pic.tobytes()).digest())

    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "alignment"
        with patch.object(Image.Image, "save", remember):
            r = ae.run(
                episode, out, images=True, mode="ros1_nearest", nearest_tolerance_ms=80
            )
        audit = [
            json.loads(line)
            for line in (out / "frame_audit.jsonl").read_text().splitlines()
        ]
        n = rows = 0
        bad = []
        segments = 0
        for a, b in r["segments"]:
            if b - a < 30:
                continue
            segments += 1
            for i, images in zip(
                range(a, b), aligned_rgb_frames(r, audit, a, b), strict=True
            ):
                assert audit[i]["valid"] and set(images) == set(r["cameras"])
                rows += 1
                for role, img in images.items():
                    t = image_key(audit[i]["streams"]["image/" + role])
                    assert img.dtype.name == "uint8" and img.shape[2] == 3
                    if saved[role, t] != (
                        (img.shape[1], img.shape[0]),
                        hashlib.sha256(img.tobytes()).digest(),
                    ):
                        bad.append([i, role])
                    n += 1
        assert rows and n == 3 * rows
        return {
            "rows": rows,
            "image_requests": n,
            "segments": segments,
            "different": bad,
        }


def main(nero_root):
    results = []
    for i, x in enumerate(refs["files"]):
        if not x["repo"].startswith("Onol/"):
            continue
        meta = next(s for s in refs["metadata"] if s["recording"] == x)
        assert verify(path(x), x) and verify(path(meta), meta)
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "metadata.json").symlink_to(path(meta).resolve())
            (p / "bag").mkdir()
            (p / "bag/bag_0.mcap").symlink_to(path(x).resolve())
            try:
                result = paircheck(p)
            except (ValueError, KeyError) as err:
                print("Unavailable", i, str(err)[:110], flush=True)
                result = {"unavailable": type(err).__name__}
            print(i, result, flush=True)
            results.append(dict(source_index=i, **result))
    positive = paircheck(nero_root / "raw/episode_007")
    print("known case", positive, flush=True)
    assert positive["different"] == [[431, "wrist"], [432, "wrist"]]
    Path("results/paths.json").write_text(
        json.dumps({"new_recordings": results, "positive": positive}, indent=2) + "\n"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
