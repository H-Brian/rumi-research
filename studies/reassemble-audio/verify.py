"""Offline consistency checks on the supplied numerical evidence, no network."""

import csv, hashlib, json
from pathlib import Path
from collections import Counter

base = Path("results")


def read(name):
    with (base / name).open() as f:
        return list(csv.DictReader(f))


def main():
    catalog = read("prefixes.csv")
    sample = read("end_to_end.csv")
    assert len(catalog) == 447 and len({r["path"] for r in catalog}) == 447
    assert {int(r["episode"]) for r in catalog} == set(range(149))
    assert Counter(r["microphone"] for r in catalog) == dict(
        hand=149, hama1=149, hama2=149
    )
    assert len(sample) == 15 and len({r["source"] for r in sample}) == 5
    assert len({(r["episode"], r["microphone"]) for r in sample}) == 15
    for r in catalog:
        assert (
            r["status"] == "review"
            and int(r["frames"]) >= 8
            and int(r["decoded_frames"]) == 8
        )
        assert r["shuffled_status"] == "no_match"
        assert (r["wav_hz"], r["wav_bits"], r["wav_channels"]) == ("16000", "32", "1")
        assert (r["encoded_hz"], r["encoded_channels"]) == (
            ("48000", "1") if r["microphone"] == "hand" else ("16000", "2")
        )
    for r in sample:
        assert r["old_exact"] == "True" and r["old_hz"] == r["new_hz"] == "16000"
        assert r["new_channels"] == r["source_channels"]
        assert (
            int(r["new_frames"]) * int(r["source_hz"])
            == int(r["source_samples_per_channel"]) * 16000
        )
        assert abs(float(r["old_seconds"]) - int(r["old_frames"]) / 16000) < 0.000001
        assert abs(float(r["new_seconds"]) - int(r["new_frames"]) / 16000) < 0.000001
        assert float(r["max_abs_error"]) <= 0.0001
        assert r["corrected_check"] == (
            "no_match" if r["source_channels"] == "1" else "out_of_scope"
        )
        c = next(
            k
            for k in catalog
            if k["episode"] == r["episode"] and k["microphone"] == r["microphone"]
        )
        assert (
            c["encoded_hz"] == r["source_hz"]
            and c["encoded_channels"] == r["source_channels"]
        )
        assert float(c["apparent_seconds"]) == float(r["old_seconds"])
    assert (
        hashlib.sha256(Path("PLAN.md").read_bytes()).hexdigest()
        == Path("plan.sha256").read_text().split()[0]
    )
    print("Prefix statuses", Counter(r["status"] for r in catalog))
    print("Decoder frames", Counter(r["decoded_frames"] for r in catalog))
    print("Shuffled controls", Counter(r["shuffled_status"] for r in catalog))
    print(
        "Reference decoder, validated whole files",
        len(sample),
        "max normalized error",
        max(float(r["max_abs_error"]) for r in sample),
    )
    print(
        "Mono negative channels individually checked",
        sum(int(r["source_channels"]) for r in sample),
    )
    print("All consistency checks passed.")


if __name__ == "__main__":
    main()
