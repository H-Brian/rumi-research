"""Two named goals on Gymnasium's MuJoCo Reacher arm. Labels use a feedback expert."""

import hashlib
from pathlib import Path

import gymnasium
import mujoco as mj
import numpy as np
import torch
from torch import nn

XML = Path(gymnasium.__file__).parent / "envs/mujoco/assets/reacher.xml"
assert (
    hashlib.sha256(XML.read_bytes()).hexdigest()
    == "3fabc64fc738326485a8231a9a649f784090a0c3d8215f8d2ccd6038b8e60cc4"
)
MODEL = mj.MjModel.from_xml_path(str(XML))
assert MODEL.opt.timestep == 0.01 and MODEL.nu == 2
TASKS = ("reach red", "reach blue")
SEEDS = (17, 29, 43)
KINDS = ("random", "closer")
H = 12
N = 16384
ROOT = Path("work")
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)


def xy(q):
    a, b = np.moveaxis(q, -1, 0)
    return np.stack(
        (
            0.1 * np.cos(a) + 0.11 * np.cos(a + b),
            0.1 * np.sin(a) + 0.11 * np.sin(a + b),
        ),
        axis=-1,
    )


def reset(d, q, v):
    mj.mj_resetData(MODEL, d)
    d.qpos[:2] = q
    d.qvel[:2] = v
    mj.mj_forward(MODEL, d)
    return d


def pose(q, v):
    return reset(mj.MjData(MODEL), q, v)


def tip(d):
    return d.body("fingertip").xpos[:2].copy()


def step(d, u):
    d.ctrl[:] = u
    mj.mj_step(MODEL, d, nstep=2)
    mj.mj_forward(MODEL, d)
    return tip(d)


def state(d, goals):
    return np.r_[d.qpos[:2], d.qvel[:2], goals.ravel()].astype(np.float32)


def scenes(seed=421, n=32):
    """Two opposite bearing offsets, with color assigned by an independent coin toss."""
    r = np.random.default_rng(seed)
    for _ in range(n):
        start = r.uniform([-0.96, 1.05], [-0.24, 1.69])
        g = start + np.column_stack(
            ([-1, 1] * r.uniform(0.37, 0.74, 2), r.uniform(-0.24, 0.24, 2))
        )
        if r.integers(2):
            g = g[::-1]
        yield start, xy(g)


def teacher_data():
    ROOT.mkdir(exist_ok=True)
    rng = np.random.default_rng(312)
    q = rng.uniform([-1.9, 0.56], [0.7, 2.18], (N, 2))
    v = rng.uniform(-4.5, 4.5, (N, 2))
    target = rng.uniform([-1.75, 0.75], [0.55, 1.99], (N, 2, 2))
    goals = xy(target)
    x = np.column_stack((q, v, goals.reshape(N, 4)))
    choices = (
        rng.integers(2, size=N),
        np.linalg.norm(goals - xy(q)[:, None], axis=2).argmin(axis=1),
    )
    d = mj.MjData(MODEL)
    np.save(ROOT / "states.npy", x.astype("f"))
    for kind, c in zip(KINDS, choices):
        labels = np.empty((N, H, 2), dtype=np.float32)
        for i, goal in enumerate(target[np.arange(N), c]):
            reset(d, q[i], v[i])
            for j in range(H):
                d.ctrl[:] = np.clip(
                    (86 * (goal - d.qpos[:2]) - 17 * d.qvel[:2]) / 200, -1.0, 1.0
                )
                labels[i, j] = d.ctrl
                mj.mj_step(MODEL, d, nstep=2)
        np.savez(ROOT / f"{kind}.npz", u=labels, t=c)
        print(kind, len(c), int(c.sum()), flush=True)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.register_buffer(
            "offset", torch.tensor([-0.6, 1.4, 0, 0, 0.10, 0, 0.10, 0])
        )
        self.register_buffer(
            "scale", torch.tensor([1, 0.6, 4, 4, 0.10, 0.15, 0.10, 0.15])
        )
        self.layers = nn.Sequential(
            nn.Linear(10, 96),
            nn.SiLU(),
            nn.Linear(96, 96),
            nn.SiLU(),
            nn.Linear(96, 96),
            nn.SiLU(),
            nn.Linear(96, 2 * H),
        )

    def forward(self, x, t):
        z = torch.cat(((x - self.offset) / self.scale, t), -1)
        return self.layers(z).view(-1, H, 2).clamp(-1, 1)


def fit(kind, seed):
    torch.manual_seed(seed)
    net = Net()
    data = np.load(ROOT / f"{kind}.npz")
    x = torch.from_numpy(np.load(ROOT / "states.npy"))
    t = torch.eye(2)[data["t"]]
    u = torch.from_numpy(data["u"])
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    for epoch in range(40):
        if epoch == 30:
            opt.param_groups[0]["lr"] = 0.0006
        for idx in torch.randperm(len(x)).split(256):
            out = net(x[idx], t[idx])
            loss = (out - u[idx]).square().mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    net.eval()
    with torch.no_grad():
        print(
            kind,
            seed,
            "train RMSE",
            float((net(x, t) - u).square().mean().sqrt()),
            flush=True,
        )
    return net


@torch.inference_mode()
def decide(net, x, task):
    # Neither color has a fixed side. The model receives both positions in fixed color order.
    return net(torch.as_tensor(x).reshape(1, 8), torch.eye(2)[[TASKS.index(task)]])


if __name__ == "__main__":
    teacher_data()
