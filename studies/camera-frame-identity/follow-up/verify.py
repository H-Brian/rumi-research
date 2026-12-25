"""Recount with a separate CDR reader and test the checker on controlled cases."""

import json
import struct
from collections import Counter
from pathlib import Path

from mcap.reader import make_reader

from fetch import path, refs
from screen import eligible, groups


def recount(p):
    with p.open("rb") as f:
        headers = {}
        for schema, ch, m in make_reader(f).iter_messages(log_time_order=True):
            if schema.name != "sensor_msgs/msg/CompressedImage" or not eligible(
                ch.topic
            ):
                continue
            assert m.data[:4] == b"\x00\x01\0\0"
            sec, ns = struct.unpack_from("<iI", m.data, 4)
            headers.setdefault(ch.topic, []).append(sec * 10**9 + ns)
    return {
        "images": sum(map(len, headers.values())),
        "streams": len(headers),
        "same_header_groups": sum(
            sum(c >= 2 for h, c in Counter(seq).items() if h > 0)
            for seq in headers.values()
        ),
    }


def run():
    assert groups([0, 0, 1, 2, 1, 2, 1, 3]) == {1, 2}
    assert groups([10, 11, 12]) == set()
    data = json.loads(Path("results/recordings.json").read_text())
    assert len(data) == len(refs["files"]) == 13
    total = Counter()
    for i, row in enumerate(data):
        assert row["source_index"] == i
        v = recount(path(refs["files"][i]))
        assert all(v[k] == row["counts"][k] for k in v)
        total.update(v)
    print(dict(total))


if __name__ == "__main__":
    run()
