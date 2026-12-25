"""Native tasks, paired after identical default resets. Run one task per process."""

import hashlib
import io
import json
import sys
import time
import warnings
import zipfile
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path("work")
MW = {"reach-v3": 0.05, "push-v3": 0.05, "pick-place-v3": 0.07, "drawer-open-v3": 0.03}
FETCH = {"push": "FetchPushDense-v4", "slide": "FetchSlideDense-v4"}
FACTORS = (1, 2, 4)
warnings.filterwarnings(
    "ignore", message="Constant.s. may be too high.*", category=UserWarning
)


def digest(values):
    h = hashlib.sha256()
    for item in values:
        h.update(np.ascontiguousarray(item).tobytes())
    return h.hexdigest()


def initial(e, obs, a):
    spec = mj.mjtState.mjSTATE_INTEGRATION
    s = np.empty(mj.mj_stateSize(e.model, spec))
    mj.mj_getState(e.model, e.data, s, spec)
    ob = list(obs.values()) if isinstance(obs, dict) else [obs]
    return digest([s, e.model.body_pos, e.model.site_pos, *ob, a])


def pack(flags):
    # Bit zero corresponds to command one.
    return format(sum(int(x) << i for i, x in enumerate(flags)), "x")


def actor(k, env):
    import torch
    from sb3_contrib.tqc.policies import MultiInputPolicy

    torch.set_num_threads(1)
    torch.manual_seed(124)
    path = ROOT / (k + ".zip")
    meta = json.loads(Path("models.json").read_text())[k]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == meta[2]
    with zipfile.ZipFile(path) as z:
        assert z.read("_stable_baselines3_version") == b"2.7.0"
        cfg = json.loads(z.read("data"))
        assert cfg["policy_kwargs"] == {
            "net_arch": [512] * 3,
            "n_critics": 2,
            "use_sde": False,
        }
        assert not cfg["use_sde"]
        assert z.getinfo("policy.pth").file_size < 20_000_000
        params = torch.load(
            io.BytesIO(z.read("policy.pth")), map_location="cpu", weights_only=True
        )
    model = MultiInputPolicy(
        env.observation_space,
        env.action_space,
        lambda _: 0.0,
        net_arch=[512] * 3,
        n_critics=2,
        use_sde=False,
    )
    model.load_state_dict(params, strict=True)
    model.set_training_mode(False)
    assert list(env.observation_space.spaces) == [
        "achieved_goal",
        "desired_goal",
        "observation",
    ]

    @torch.no_grad()
    def act(o, check=False):
        a = model.predict(o, deterministic=True)[0]
        if check:
            # Separate forward path from the actor tensors. Match SB3's final box map.
            z = torch.tensor(
                np.concatenate(
                    [
                        o[name]
                        for name in ("achieved_goal", "desired_goal", "observation")
                    ]
                ),
                dtype=torch.float32,
            ).reshape(1, -1)
            for layer in ("latent_pi.0", "latent_pi.2", "latent_pi.4", "mu"):
                key = "actor." + layer
                z = torch.nn.functional.linear(
                    z, params[key + ".weight"], params[key + ".bias"]
                )
                if layer != "mu":
                    z = z.relu()
            np.testing.assert_allclose(a, z.tanh().flatten().numpy(), rtol=0, atol=2e-7)
        return a

    return act


def fetch_cases(k, batch, verify):
    import gymnasium as gym
    import gymnasium_robotics

    gym.register_envs(gymnasium_robotics)
    task = FETCH[k]
    native = gym.make(task)
    assert native.spec.max_episode_steps == 50
    act = actor(k, native)
    native.close()
    limit = 50 if verify else 55
    env = gym.make(task) if verify else gym.make(task, max_episode_steps=limit)
    e = env.unwrapped
    assert (
        e.model.opt.timestep == 0.002
        and e.n_substeps == 20
        and e.distance_threshold == 0.05
    )
    assert np.all(e.model.site("object0").pos == 0)
    for case in range(128):
        seed = (42000 if batch == 0 else 52000) + case
        rows = []
        for f in (1,) if verify else FACTORS:
            e.model.opt.timestep, e.n_substeps = 0.002, 20
            obs, _ = env.reset(seed=seed)
            start = float(e.data.time)
            initdist = float(np.linalg.norm(obs["achieved_goal"] - obs["desired_goal"]))
            e.model.opt.timestep, e.n_substeps = 0.002 / f, 20 * f
            assert abs(e.dt - 0.04) < 1e-12
            flags = []
            reward = 0.0
            distances = []
            for i in range(1, limit + 1):
                a = act(obs, i in (1, 50))
                if i == 1:
                    ident = initial(e, obs, a)
                obs, r, term, trunc, info = env.step(a)
                assert not term and bool(trunc) == (i == limit)
                d = float(np.linalg.norm(obs["achieved_goal"] - obs["desired_goal"]))
                assert abs(float(r) + d) < 1e-9 and (d < 0.05) == bool(
                    info["is_success"]
                )
                assert (
                    np.max(
                        abs(
                            e.data.joint("object0:joint").qpos[:3]
                            - obs["achieved_goal"]
                        )
                    )
                    < 1e-10
                )
                assert abs(e.data.time - start - 0.04 * i) < 1e-8
                if i <= 50:
                    reward += float(r)
                flags.append(bool(info["is_success"]))
                distances.append(round(d * 1000, 4))
            assert not any(e.data.warning.number)
            rows.append(
                [
                    case,
                    f,
                    ident,
                    pack(flags),
                    round(initdist * 1000, 5),
                    round(reward, 6),
                    distances[49],
                ]
            )
        assert len({r[2] for r in rows}) == 1, (case, rows)
        yield rows
    env.close()


def mw_cases(k, batch, verify):
    import metaworld
    from metaworld.policies import ENV_POLICY_MAP

    seed = 8123 + 1000 * batch
    suite = metaworld.MT1(k, seed=seed)
    assert len(suite.train_tasks) == 50
    for case, task in enumerate(suite.train_tasks):
        rows = []
        for f in (1,) if verify else FACTORS:
            # Recreate each instance. Avoid carrying simulator state across branches.
            np.random.seed(seed + case)
            e = suite.train_classes[k]()
            e.set_task(task)
            ob, _ = e.reset()
            p = ENV_POLICY_MAP[k]()
            assert (
                e.max_path_length == 500
                and e.frame_skip == 5
                and e.model.opt.timestep == 0.0025
            )
            e.model.opt.timestep = 0.0025 / f
            e.frame_skip = 5 * f
            assert abs(e.dt - 0.0125) < 1e-12
            start = float(e.data.time)
            flags = []
            for i in range(1, 501):
                a = p.get_action(ob)
                if i == 1:
                    ident = initial(e, ob, a)
                ob, _, term, trunc, info = e.step(a)
                assert (
                    not term
                    and bool(trunc) == (i == 500)
                    and not e._did_see_sim_exception
                )
                assert abs(e.data.time - start - 0.0125 * i) < 1e-8
                d = float(info["obj_to_target"])
                assert np.isfinite(d) and (d <= MW[k]) == bool(info["success"]), (
                    d,
                    info,
                )
                flags.append(bool(info["success"]))
                if verify and flags[-1]:
                    break
            assert not any(e.data.warning.number) and np.isfinite(ob).all()
            rows.append([case, f, ident, pack(flags), None, None, None])
            e.close()
        assert len({r[2] for r in rows}) == 1, (case, rows)
        yield rows


def main(k, batch, verify):
    start = time.monotonic()
    tag = f"{k}-{batch}"
    path = ROOT / (tag + ".json")
    if verify:
        ref = json.loads(path.read_text())
    print(tag, "verify" if verify else "measure", flush=True)
    rows = []
    for i, group in enumerate(
        (fetch_cases if k in FETCH else mw_cases)(k, batch, verify)
    ):
        if verify:
            old = ref[i * 3]
            current = group[0]
            assert old[:3] == current[:3] and old[4:] == current[4:]
            mask = int(old[3], 16)
            expected = (mask & ((1 << 50) - 1)) if k in FETCH else (mask & -mask)
            assert int(current[3], 16) == expected, (old, current)
        rows.extend(group)
        if i % 10 == 0:
            print(i, round(time.monotonic() - start, 2), flush=True)
    if not verify:
        path.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    print(
        tag,
        "verified" if verify else "done",
        len(rows),
        round(time.monotonic() - start, 2),
        flush=True,
    )


if __name__ == "__main__":
    assert __debug__
    main(sys.argv[1], int(sys.argv[2]), len(sys.argv) > 3 and sys.argv[3] == "verify")
