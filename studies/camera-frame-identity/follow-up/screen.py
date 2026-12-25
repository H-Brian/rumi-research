"""Compare ROS image timestamps within each topic and file. No media in results."""

import hashlib
import itertools
import json
import struct
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path

from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from PIL import Image

from fetch import path, refs, verify


def decoded(msg):
    with Image.open(BytesIO(bytes(msg.data))) as img:
        return img.size, img.convert("RGB").tobytes()


def eligible(topic):
    return not any(f in topic.lower() for f in ("depth", "/ir1", "/ir2", "infrared"))


def native(msg):
    t = msg.header.stamp
    assert 0 <= t.nanosec < 10**9
    return t.sec * 10**9 + t.nanosec


def groups(times):
    c = Counter(t for t in times if t > 0)
    return {k for k, n in c.items() if n >= 2}


def screen(p):
    rows = defaultdict(list)
    with p.open("rb") as f:
        r = make_reader(f, decoder_factories=[DecoderFactory()])
        s = r.get_summary()
        topics = {
            c.topic
            for c in s.channels.values()
            if s.schemas[c.schema_id].name == "sensor_msgs/msg/CompressedImage"
            and eligible(c.topic)
        }
        assert topics
        expected = sum(
            s.statistics.channel_message_counts[k]
            for k, c in s.channels.items()
            if c.topic in topics
        )
        for _, c, m, img in r.iter_decoded_messages(
            topics=topics, log_time_order=False
        ):
            t = native(img)
            assert m.data[:4] == b"\x00\x01\x00\x00"
            sec, nanosec = struct.unpack_from("<iI", m.data, 4)
            assert t == sec * 10**9 + nanosec
            rows[c.topic].append(
                (t, m.log_time, hashlib.sha256(bytes(img.data)).digest())
            )
        assert expected == sum(map(len, rows.values()))
    tied = {name: groups(x[0] for x in seq) for name, seq in rows.items()}
    pixels = defaultdict(set)
    if any(tied.values()):
        with p.open("rb") as f:
            r = make_reader(f, decoder_factories=[DecoderFactory()])
            for _, c, m, img in r.iter_decoded_messages(
                topics=[k for k in tied if tied[k]], log_time_order=False
            ):
                t = native(img)
                if t in tied[c.topic]:
                    size, buf = decoded(img)
                    pixels[c.topic, t].add((size, hashlib.sha256(buf).digest()))
    totals = Counter()
    for name, seq in rows.items():
        h, log, packed = zip(*seq)
        totals.update(
            {
                "streams": 1,
                "images": len(h),
                "usable_headers": sum(t > 0 for t in h),
                "pairs": len(h) - 1,
                "same_log_groups": len(groups(log)),
                "same_header_groups": len(tied[name]),
                "images_in_header_groups": sum(t in tied[name] for t in h),
                "adjacent_ties": sum(
                    a == b and a > 0 for a, b in itertools.pairwise(h)
                ),
                "reversed_headers": sum(0 < b < a for a, b in itertools.pairwise(h)),
                "adjacent_same_payload": sum(
                    a == b for a, b in itertools.pairwise(packed)
                ),
                "ties_with_different_pictures": sum(
                    len(pixels[name, t]) > 1 for t in tied[name]
                ),
            }
        )
    return dict(totals)


if __name__ == "__main__":
    data = []
    for i, x in enumerate(refs["files"]):
        assert verify(path(x), x)
        result = screen(path(x))
        print(i, x["repo"], result, flush=True)
        data.append({"source_index": i, "repo": x["repo"], "counts": result})
    resultfile = Path("results/recordings.json")
    resultfile.write_text(json.dumps(data, indent=2) + "\n")
