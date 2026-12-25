"""Track source content through the archived export, without persisting frames in results."""

import json
import sys

import mcap_io
import numpy as np
import pyarrow.parquet as pq
from alignment import image_key
from core import stamp_ns
from image_codec import rgb_array
from nero_image_preprocessing import prepare_rgb
from PIL import Image

import alternate as alt
from background import contract, digest, encode, readvid, shrink, w


def check(which):
    root = w / which
    folder = root / "aligned/episode_007"
    rep = json.loads((folder / "alignment.json").read_text())
    data = root / "lerobot"
    assert not (data / "INCOMPLETE").exists()
    assert rep["segments"] == [[0, 501]] and rep["valid_frames"] == 501
    rows = [
        json.loads(x) for x in (folder / "frame_audit.jsonl").read_text().splitlines()
    ]
    assert rows == [
        json.loads(x)
        for x in (data / "meta/alignment/episode_000000.jsonl").read_text().splitlines()
    ]
    prep = contract(rep)
    with np.load(folder / "aligned.npz") as src:
        tbl = pq.read_table(data / "data/chunk-000/file-000.parquet")
        assert tbl.num_rows == len(rows) == 501
        for field, key in [
            ("action", "action"),
            ("observation.state", "state"),
            ("source_timestamp_ns", "time_ns"),
        ]:
            assert np.array_equal(tbl[field].to_pylist(), src[key])
    # Independent identity dictionary, keyed by pixels rather than header.
    idx = {}
    headers = []
    rec = []
    tied = []
    for k, (_, msg, ts) in enumerate(alt.original(alt.raw, topics=[alt.topic])):
        im = Image.fromarray(prepare_rgb(rgb_array(msg), "wrist", prep))
        idx[digest(im)] = k
        headers.append(stamp_ns(msg))
        rec.append(ts)
        if k in [428, 429]:
            tied.append(np.asarray(im).astype(np.int16))
    assert len(idx) == len(headers) == 500 and headers[428] == headers[429]
    assert len(set(headers)) == 499 and rec[429] > rec[428]
    fixed = [h if j < alt.jump else alt.corrections[h] for j, h in enumerate(headers)]
    assert all(x < y for x, y in zip(fixed, fixed[1:]))
    # Look up what each route actually supplied before video encoding.
    if which == "scoped":
        alt.enable()
    if rep["images_saved"]:

        def pre():
            for row in rows:
                stamp = image_key(row["streams"]["image/wrist"])
                with Image.open(folder / "images/wrist" / f"{stamp}.png") as f:
                    yield Image.fromarray(
                        prepare_rgb(np.array(f.convert("RGB")), "wrist", prep)
                    )
    else:

        def pre():
            for images in mcap_io.aligned_rgb_frames(rep, rows, 0, len(rows)):
                yield Image.fromarray(prepare_rgb(images["wrist"], "wrist", prep))

    used = []
    rawx = []

    def frames():
        for image in pre():
            used.append(idx[digest(image)])
            rawx.append(shrink(image))
            yield image

    # Reproduce the writer's codec settings directly and require exact decoded agreement.
    ref = root / "independent.mp4"
    encode(frames(), ref)
    audit = [r["streams"]["image/wrist"] for r in rows]
    expected = [
        min(range(500), key=lambda i: abs(fixed[i] - r["time_ns"])) for r in rows
    ]
    if which == "scoped":
        assert used == expected
        assert all(fixed[i] == a["source_ns"] for i, a in zip(used, audit, strict=True))

    def vid(role):
        return data / f"videos/observation.images.{role}/chunk-000/file-000.mp4"

    hashes = {}
    hx = []
    dist = {}
    for role in rep["cameras"]:
        hashes[role] = []
        for j, frame in enumerate(readvid(vid(role))):
            hashes[role].append(digest(frame))
            if role == "wrist":
                hx.append(shrink(frame))
                if 428 <= used[j] <= 429:
                    dist[j] = [
                        round(
                            float(
                                np.abs(np.asarray(frame, dtype=np.int16) - pic).mean()
                            ),
                            6,
                        )
                        for pic in tied
                    ]
        assert len(hashes[role]) == 501
    independent = [digest(frame) for frame in readvid(ref)]
    assert len(independent) == len(used) == 501
    diff = [
        i
        for i, (a, b) in enumerate(zip(independent, hashes["wrist"], strict=True))
        if a != b
    ]
    local = dict(
        used=used,
        expected=expected,
        hashes=hashes,
        audited_times=[a["source_ns"] for a in audit],
        target_times=[r["time_ns"] for r in rows],
    )
    (root / "private.json").write_text(json.dumps(local))
    np.savez(
        root / "data.npz",
        raw=rawx,
        video=hx,
        sizes=[501],
        state=np.array(tbl["observation.state"].to_pylist(), dtype="float32"),
        action=np.array(tbl["action"].to_pylist(), dtype="float32"),
    )
    result = dict(
        rows=len(used),
        distinct_wrist_sources=len(set(used)),
        tied_pair_source_positions={
            j: v for j, v in enumerate(used) if v in [428, 429]
        },
        audit_reuse=sum(int(a["reused"]) for a in audit),
        actual_consecutive_reuses=sum(i == j for i, j in zip(used, used[1:])),
        matches_other_than_closest=sum(
            i != j for i, j in zip(used, expected, strict=True)
        ),
        distance_to_two_originals_after_codec=dist,
        decoded_reencode_discrepancies=len(diff),
        raw_pair_rgb_mae=round(float(np.abs(tied[0] - tied[1]).mean()), 6),
    )
    print(which, result, flush=True)
    (root / "summary.json").write_text(json.dumps(result, indent=2))
    assert not diff, "independent encoding disagrees with writer"


if __name__ == "__main__":
    check(sys.argv[1])
