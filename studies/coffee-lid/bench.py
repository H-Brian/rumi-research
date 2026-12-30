"""Compare the original height rule to a plane fit after the same fixed withdrawal."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np

from scene import make, replay, image, cams, watch
from motion import run_path
from lid_angle import candidate_points, estimate, verdict

ANGLES = [0, 10, 14, 15, 16, 20, 30, 60]
STATES = ["actual"] + [str(v) for v in ANGLES] + ["empty"]


def judge(frames, machine, quantized):
    from verify_lid import run as height_rule
    rim = machine["rim_z"]
    center = machine["holder_center"]
    if quantized:
        frames = [{**f, "depth": np.rint(f["depth"].astype(float) * 1000) / 1000} for f in frames]
    context = SimpleNamespace(tool=lambda _: {"cameras": frames})
    try:
        old = height_rule(context, center, rim)
    except RuntimeError as err:
        if "lid not seen" not in str(err):
            raise
        old = {"route": "review", "lid_top_above_rim_m": None}
    cloud = np.vstack([candidate_points(f, [center["x"], center["y"]], rim) for f in frames])
    if old["route"] != "review":
        top = old["lid_top_above_rim_m"] * 1000
        assert len(cloud) == old["n_lid"]
        assert abs(1000 * (np.percentile(cloud[:, 2], 95) - rim) - top) < 1e-6
    else:
        top = None
    degrees, count, rms = estimate(cloud)
    return dict(height=old["route"], height_mm=top, estimate_deg=degrees,
                points=len(cloud), inliers=count, rms_mm=rms, angle=verdict(degrees, 0),
                guarded=verdict(degrees), cloud_hash=hashlib.sha256(cloud.tobytes()).hexdigest()), cloud


def run(e, src, out, save_clouds):
    seed = src["seed"]
    path = out / f"{seed}.json"
    if path.exists():
        return
    result = dict(seed=seed, rows=[], error=src["error"], steps=src["steps"], reason=None)
    if not (src["success"] and src["verification"] and src["end"]["clear"]):
        result["reason"] = "no clear completed placement"
    else:
        replay(e, src)
        moves = [sample for _, _, sample in run_path(e, "move")]
        result["stable"] = all(x["native"] and x["clear"] for x in moves)
        if not result["stable"]:
            result["reason"] = "placement disturbed"
    if result["reason"] is None:
        h = e.sim.model.joint_name2id("coffee_machine_lid_main_joint0")
        hvel = e.sim.model._model.jnt_dofadr[h]
        for case in STATES:
            if case != "actual":
                e.sim.data.qpos[e.hinge_qpos_addr] = np.deg2rad(0 if case == "empty" else float(case))
                e.sim.data.qvel[hvel] = 0
                if case == "empty":
                    # Stage a missing pod at a closed hinge, outside the evaluation region.
                    j = e.sim.model.joint_name2id(e.coffee_pod.joints[0])
                    x = e.sim.model._model.jnt_qposadr[j]
                    e.sim.data.qpos[x:x + 3] = [0., -3., .75]
                e.sim.forward()
            snapshot = watch(e)
            views = [image(e, cam) for cam in cams]
            frames = [f for f, _ in views]
            pixels = sum(int(mask.sum()) for _, mask in views)
            assert not snapshot["touch"] and snapshot["pod"] == (case != "empty")
            for rounded in (False, True):
                answers, cloud = judge(frames, src["machine"], rounded)
                mode = "1mm" if rounded else "native"
                row = dict(seed=seed, case=case, depth=mode, hinge_deg=snapshot["lid_deg"],
                           lid_closed=snapshot["lid"], pod=snapshot["pod"], task=snapshot["native"],
                           gripper_pixels=pixels, **answers)
                result["rows"].append(row)
                if save_clouds:
                    directory = out.parent / "clouds"
                    directory.mkdir(exist_ok=True)
                    np.savez_compressed(directory / f"{seed}-{case}-{mode}.npz", points=cloud)
            print(seed, case, "ok", flush=True)
    path.with_suffix(".tmp").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    path.with_suffix(".tmp").rename(path)
    print("done", seed, result["reason"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("repo", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("seeds", nargs="+", type=int)
    p.add_argument("--clouds", action="store_true")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    env = make(args.repo)
    try:
        for number in args.seeds:
            run(env, json.loads((args.inputs / f"{number}.json").read_bytes()), args.output, args.clouds)
    finally:
        env.close()
