"""Post hoc support for preserving record order around the wrist-camera clock jump."""

import json
from collections import Counter
from pathlib import Path

from camera_clock import correct

from alternate import corrections, info, jump, old, original, raw, stamp_ns, topic


def check():
    mt = "/camera/wrist/color/metadata"
    images = []
    metadata = []
    device = []
    ids = []
    for name, msg, t in original(raw, topics=[topic, mt]):
        stamp = stamp_ns(msg)
        if name == topic:
            images.append((stamp, t))
        else:
            m = json.loads(msg.json_data)
            device.append((stamp, m["time_of_arrival"] * 10**6, m["hw_timestamp"]))
            ids.append(m["frame_counter"])
            metadata.append((stamp, t))
    rep, recomputed = correct(device)
    assert recomputed == corrections and rep["jump_frame"] == info["jump_frame"] == 429
    assert len(images) == len(metadata) == 500
    counts = Counter(s for s, _ in images)
    assert counts == Counter(s for s, _ in metadata)
    assert counts[old] == 2
    tie = [jump - 1, jump]
    assert ids[jump] == ids[jump - 1] + 1
    unique = [j for j, (h, t) in enumerate(images) if counts[h] == 1]

    def closest(j):
        return min(
            range(len(metadata)), key=lambda i: abs(images[j][1] - metadata[i][1])
        )

    def gap(i, j):
        return round(abs(images[i][1] - metadata[j][1]) / 1e6, 6)

    result = dict(
        unique_headers=len(unique),
        ordinal_agreement=sum(images[i][0] == metadata[i][0] for i in unique),
        nearest_receipt_agreement=sum(
            images[i][0] == metadata[closest(i)][0] for i in unique
        ),
        receipt_nearest_on_tie=[closest(i) for i in tie],
        tie_positions=tie,
        same_order_gaps_ms=[gap(i, i) for i in tie],
        swapped_gaps_ms=[gap(i, j) for i, j in zip(tie, tie[::-1], strict=True)],
        camera_counters_consecutive=True,
        correction_keys_reproduced=len(recomputed),
        jump=jump,
        hardware_step_ms=(device[jump][2] - device[jump - 1][2]) / 1000,
        fitted_time_step_ms=(corrections[old] - old) / 1e6,
        raw_log_step_ms=(images[jump][1] - images[jump - 1][1]) / 1e6,
    )
    print(result)
    Path("results/order.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    check()
