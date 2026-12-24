"""Forecast functions in milliradians. No argument for a future sensor reading."""
import numpy as np
import onnxruntime as ort

from get_inputs import MODEL
from replay import H, T

SIMPLE = ("hold", "command", "lag", "physics", "physics_bias")
NEURAL = ("t0", "hybrid")


def lag(y, u):
    loss = [np.mean((y[16:] - u[16-k:H-k])**2, axis=0) for k in range(17)]
    best = np.argmin(loss, axis=0)
    return u[np.arange(H, len(T))[:, None] - best, np.arange(6)]


def session():
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 1
    opt.inter_op_num_threads = 1
    opt.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    return ort.InferenceSession(str(MODEL), sess_options=opt, providers=["CPUExecutionProvider"])


def t0(model, y, u):
    assert y.shape == (H, 6) and u.shape == (len(T), 6)
    ids = np.arange(6, dtype=np.int32)
    x = np.ascontiguousarray(u.T, dtype=np.float32)
    args = dict(target_context=np.ascontiguousarray(y.T, dtype=np.float32),
                target_group_ids=ids, future_covariate_context=x[:, :H].copy(),
                future_covariate_future=x[:, H:].copy(), future_covariate_group_ids=ids)
    q = model.run(["quantiles"], args)[0]
    assert q.shape == (6, 64, 21) and np.isfinite(q).all()
    return q[:, :, 10].T.astype(np.float64)


def methods(model, y, u, physics):
    assert y.shape == (192, 6) and u.shape == physics.shape == (256, 6)
    return {
        "hold": lambda: np.broadcast_to(y[-1], (64, 6)).copy(),
        "command": lambda: u[H:].copy(),
        "lag": lambda: lag(y, u),
        "physics": lambda: physics[H:].copy(),
        "physics_bias": lambda: physics[H:] + (y - physics[:H]).mean(0),
        "t0": lambda: t0(model, y, u),
        "hybrid": lambda: physics[H:] + t0(model, y - physics[:H], u),
    }


def synthetic(model):
    u = 100 * np.sin(T[:, None] * np.arange(1, 7))
    y = u[:H].copy()
    expected = u[H:].copy()
    np.testing.assert_array_equal(lag(y, u), expected)
    delayed = np.vstack([u[:3], u[:H-3]])
    np.testing.assert_array_equal(lag(delayed, u), u[H-3:-3])
    pred = t0(model, y, u)
    changed = u.copy()
    changed[H:, 0] *= -1
    delta = np.abs(t0(model, y, changed) - pred)
    response, other = float(delta[:, 0].max()), float(delta[:, 1:].max())
    assert response > 0.01 and other < 0.01, (response, other)
    return dict(own_max_change_mrad=response, other_max_change_mrad=other)


if __name__ == "__main__":
    print(synthetic(session()))
