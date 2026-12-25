"""Replay the first published trace from rounded motor values without the policy or queue."""

import json
import math
from pathlib import Path

import gymnasium
import mujoco as mj
import numpy as np

xml = Path(gymnasium.__file__).parent / "envs/mujoco/assets/reacher.xml"
model = mj.MjModel.from_xml_path(str(xml))
r = json.loads(Path("example.json").read_text())
goal = r["targets"][1]
for branch, tr in r["traces"].items():
    data = mj.MjData(model)
    data.qpos[:2] = r["q"]
    for i, move in enumerate(tr["moves"]):
        data.ctrl[:] = move[2:4]
        if i == 8 and branch == "before":
            still = mj.MjData(model)
            still.qpos[:] = data.qpos
            still.ctrl[:] = data.ctrl
            mj.mj_step(model, still, nstep=2)
            mj.mj_forward(model, still)
            dist = math.dist(still.body("fingertip").xpos[:2], goal) * 1000
            assert abs(dist - tr["probe"]["rest"]) < 1e-4
        mj.mj_step(model, data)
        mj.mj_step(model, data)
        mj.mj_forward(model, data)
        np.testing.assert_allclose(
            data.body("fingertip").xpos[:2], move[-2:], rtol=0, atol=1e-7
        )
    print(branch, len(tr["moves"]), "steps matched")
