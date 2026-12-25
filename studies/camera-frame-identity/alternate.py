"""Diagnostic, in-memory occurrence-based mapping for episode 007 ONLY."""

import json
from pathlib import Path

import align_episode as ae
import camera_clock
import mcap_io as io
from core import stamp_ns

raw = Path("work/raw/episode_007")
topic = "/camera/wrist/color/image_raw/compressed"
meta = json.loads((raw / "metadata.json").read_text())
info = meta["camera_clock_corrections"]["wrist"]
jump = info["jump_frame"]
old = info["jump_header_ns"]
load_map = camera_clock.load
corrections = load_map(raw, meta)["wrist"]
corrected = corrections[old]
original = io.messages
assert jump == 429 and corrected != old
assert corrected not in load_map(raw, meta)["wrist"]


def occurrence(episode, *args, **kwargs):
    """Supply a distinct identity to both the aligner and the image reader."""
    assert Path(episode).resolve() == raw.resolve()
    idx = 0
    for name, msg, received in original(episode, *args, **kwargs):
        if name == topic:
            assert (stamp_ns(msg) == old) == (idx in (jump - 1, jump))
            if idx >= jump:
                target = corrections[stamp_ns(msg)]
                msg.header.stamp.sec, msg.header.stamp.nanosec = divmod(target, 10**9)
            elif idx < jump - 1:
                assert stamp_ns(msg) not in corrections
            idx += 1
        yield name, msg, received


def scoped_map(episode, meta):
    assert Path(episode).resolve() == raw.resolve()
    mapping = load_map(episode, meta)
    # All post-jump wrist times were applied on read, keeping lookup keys in time order.
    assert mapping.pop("wrist") == corrections
    return mapping


def enable():
    io.messages = ae.messages = occurrence
    camera_clock.load = scoped_map


if __name__ == "__main__":
    from export_lerobot import export

    enable()
    dst = Path("work/scoped")
    folder = dst / "aligned" / raw.name
    report = ae.run(
        raw, folder, images=False, mode="ros1_nearest", nearest_tolerance_ms=80
    )
    print(report["valid_frames"], report["segments"], flush=True)
    res = export([folder], dst / "lerobot", "local/nero_joint", min_frames=30)
    print(res["total_frames"])
