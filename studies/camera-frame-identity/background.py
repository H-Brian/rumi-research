"""Process the other nineteen recordings through the reference aligner.
Encode only the model's wrist view with LeRobot's H264 settings, without PNG staging.
"""

import hashlib
import json
import time
from pathlib import Path

import align_episode as ae
import av
import numpy as np
from alignment import image_key
from core import stamp_ns
from nero_image_preprocessing import make_contract, prepare_rgb
from PIL import Image

w = Path("work")


def shrink(im):
    return np.asarray(im.convert("L").resize((16, 12), Image.Resampling.BOX)).reshape(
        -1
    )


def digest(im):
    return hashlib.sha256(im.tobytes()).hexdigest()


def encode(images, out):
    with av.open(str(out), "w") as c:
        s = c.add_stream("h264", rate=30, options={"g": "2", "crf": "30"})
        s.width, s.height, s.pix_fmt = 640, 480, "yuv420p"
        for im in images:
            for pkt in s.encode(av.VideoFrame.from_image(im)):
                c.mux(pkt)
        for pkt in s.encode():
            c.mux(pkt)


def readvid(path):
    with av.open(str(path)) as c:
        assert (
            len(c.streams.video) == 1
            and c.streams.video[0].codec_context.name == "h264"
        )
        for i, f in enumerate(c.decode(video=0)):
            assert abs(float(f.pts * f.time_base) * 30 - i) < 1e-4
            yield f.to_image()


def contract(rep):
    return make_contract(
        {k: [v["width"], v["height"]] for k, v in rep["cameras"].items()}
    )


def process(name):
    loc = w / "background" / name
    if (loc / "data.npz").exists():
        return
    raw = w / "raw" / name
    m = json.loads((raw / "metadata.json").read_text())
    assert m["usable_for_training"] and m["state"] == "finalized"
    buf = {}
    messages = ae.messages

    def capture(*a, **kw):
        for name, msg, t in messages(*a, **kw):
            if name == "/camera/wrist/color/image_raw/compressed":
                key = stamp_ns(msg)
                assert key not in buf
                buf[key] = msg
            yield name, msg, t

    ae.messages = capture
    try:
        streams, actuators, cameras, names = ae.load_streams(raw, m)
    finally:
        ae.messages = messages
    result = ae.align(
        streams,
        actuators,
        cameras,
        m["start_ns"],
        m["stop_ns"],
        30,
        mode="ros1_nearest",
        nearest_tolerance_ns=80000000,
        state_gap_ns=30000000,
    )
    arrays, audits, segments = result
    loc.mkdir(parents=True, exist_ok=True)
    prep = contract(dict(cameras=cameras))
    valididx = []
    rawx = []
    hx = []
    sizes = []
    for seg, (start, stop) in enumerate(segments):
        if stop - start < 30:
            continue
        assert arrays["valid"][start:stop].all()
        path = loc / f"{seg}.mp4"

        def frames():
            for j in range(start, stop):
                key = image_key(audits[j]["streams"]["image/wrist"])
                frame = Image.fromarray(
                    prepare_rgb(ae.rgb_array(buf[key]), "wrist", prep)
                )
                rawx.append(shrink(frame))
                valididx.append(j)
                yield frame

        encode(frames(), path)
        hx.extend(shrink(f) for f in readvid(path))
        assert len(rawx) == len(hx)
        sizes.append(stop - start)
    assert len(valididx) == sum(sizes) > 0
    np.savez(
        loc / "data.npz",
        raw=rawx,
        video=hx,
        sizes=sizes,
        state=arrays["state"][valididx],
        action=arrays["action"][valididx],
    )
    print(name, sizes, flush=True)


if __name__ == "__main__":
    t = time.monotonic()
    selection = json.loads((w / "training_selection.json").read_text())
    assert (
        selection["alignment_mode"] == "ros1_nearest"
        and selection["nearest_tolerance_ms"] == 80
    )
    assert len(set(selection["accepted_episodes"])) == 20
    for name in selection["accepted_episodes"]:
        if name != "episode_007":
            process(name)
            print("cumulative seconds", round(time.monotonic() - t, 2), flush=True)
