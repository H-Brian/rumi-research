"""Read the disputed rows by training index rather than sequential video decode."""

import json
import sys
from pathlib import Path

import numpy as np
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from PIL import Image

from background import readvid, shrink


def verify(route):
    root = Path("work") / route
    ds = LeRobotDataset(
        "local/verify", root=root / "lerobot", video_backend="torchcodec"
    )
    data = np.load(root / "data.npz")
    pixkey = "observation.images.wrist"
    path = root / "lerobot/videos" / pixkey / "chunk-000/file-000.mp4"
    out = {}
    for j, pic in enumerate(readvid(path)):
        if 430 <= j <= 433:
            r = ds[j]
            assert r["index"].item() == j and r["frame_index"].item() == j
            actual = np.rint(r[pixkey].numpy().transpose(1, 2, 0) * 255).astype(
                np.uint8
            )
            np.testing.assert_array_equal(r["action"].numpy(), data["action"][j])
            np.testing.assert_array_equal(
                r["observation.state"].numpy(), data["state"][j]
            )
            out[j] = dict(
                rgb_equal=bool(np.array_equal(actual, np.asarray(pic))),
                feature_equal=bool(
                    np.array_equal(shrink(Image.fromarray(actual)), data["video"][j])
                ),
                mae=float(np.mean(np.abs(actual.astype(float) - np.asarray(pic)))),
            )
        if j >= 433:
            break
    assert len(out) == 4
    print(route, out, flush=True)
    (root / "indexed.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    for r in sys.argv[1:]:
        verify(r)
