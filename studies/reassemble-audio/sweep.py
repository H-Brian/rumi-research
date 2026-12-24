"""Bounded catalog sweep. Independently decode the first eight frames using PyAV."""

import csv, hashlib, io, sys, wave, collections, itertools, json, random, time
from pathlib import Path
import av
from acquire import prefix, CAMS, N, side, meta
from check_wav import inspect_prefix


def measure(ep, cam, blob):
    assert len(blob) == N
    sig = inspect_prefix(blob)
    with wave.open(io.BytesIO(blob), "rb") as w:
        apparent = w.getnframes() / w.getframerate()
        b = w.readframes(N)
        payload = b[: len(b) // 4 * 4 : 4]
    row = dict(
        episode=ep,
        microphone=cam,
        path=side(ep, cam),
        sha256_prefix=hashlib.sha256(blob).hexdigest(),
        apparent_seconds=apparent,
        **sig,
    )
    row["decoded_frames"] = 0
    if sig["status"] == "review":
        try:
            with av.open(io.BytesIO(payload), format="mp3") as container:
                for frame in itertools.islice(container.decode(audio=0), 8):
                    if (
                        frame.sample_rate != sig["encoded_hz"]
                        or len(frame.layout.channels) != sig["encoded_channels"]
                        or frame.samples not in (576, 1152)
                    ):
                        raise ValueError("Decoder disagrees with header")
                    row["decoded_frames"] += 1
        except Exception as exc:
            row["error"] = type(exc).__name__
    # Permute the exact integer values. Preserve their distribution but
    # remove frame order. Restrict to the observed simple 44-byte RIFF header.
    if blob[36:40] == b"data" and len(payload) * 4 == len(blob) - 44:
        b = bytearray(payload)
        random.Random(20261224 + 3 * ep + CAMS.index(cam)).shuffle(b)
        altered = bytearray(blob)
        altered[44::4] = b
        row["shuffled_status"] = inspect_prefix(altered)["status"]
    else:
        row["shuffled_status"] = "not_run"
    return row


def main():
    rows = []
    total = 0.0
    for ep in range(149):
        for cam in CAMS:
            blob = prefix(ep, cam)
            start = time.perf_counter()
            rows.append(measure(ep, cam, blob))
            total += time.perf_counter() - start
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open("results/prefixes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(
        "Count by signature:",
        collections.Counter(
            (
                r["microphone"],
                r.get("encoded_hz"),
                r.get("encoded_channels"),
                r["status"],
                r["decoded_frames"],
            )
            for r in rows
        ),
    )
    print("Elapsed excluding prefix reads:", round(total, 3))
    print("Min complete headers:", min(r.get("frames", 0) for r in rows))


if __name__ == "__main__":
    main()
