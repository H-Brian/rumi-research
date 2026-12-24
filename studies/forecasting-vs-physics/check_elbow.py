"""Post-run diagnostic. Is the large C error still there in an isolated group?"""
from pathlib import Path
import csv
import bisect
import numpy as np
import onnxruntime as ort

from get_inputs import MODEL, SOURCE, CACHE, BASE, verify


def check():
    assert __debug__
    verify()
    name = "side_random45"
    folder = SOURCE / "hardware/logs_2026_12_15/more/leader_heldout_c"
    with (folder / f"{name}.csv").open() as f:
        data = list(csv.DictReader(f))

    def resample(field, clock, length):
        stamps = [float(r[clock]) for r in data]
        return np.array([float(data[bisect.bisect_right(stamps, k / 64) - 1][field])
                         for k in range(1, length + 1)]) * 1000

    command = resample("command_elbow_flex", "t", 256)
    actual = resample("angle_elbow_flex", "t_read", 256)
    sim = np.loadtxt(CACHE / "work" / f"leader_{name}_grid.out", skiprows=1,
                     delimiter=",", usecols=2) * 1000
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = opt.inter_op_num_threads = 1
    model = ort.InferenceSession(str(MODEL), sess_options=opt, providers=["CPUExecutionProvider"])
    ids = np.array([7], dtype=np.int32)
    raw, = model.run(["quantiles"], {
        "target_context": (actual[:192] - sim[:192])[None, :].astype("f"),
        "target_group_ids": ids,
        "future_covariate_context": command[None, :192].astype("f"),
        "future_covariate_future": command[None, 192:].astype("f"),
        "future_covariate_group_ids": ids,
    })
    err = raw[0, :, 10] + sim[192:] - actual[192:]
    isolated = np.sqrt(np.mean(err**2))
    with (BASE / "out" / "scores.csv").open() as f:
        batch = next(float(r["elbow_flex"]) for r in csv.DictReader(f)
                     if (r["method"], r["log"], r["arm"]) == ("hybrid", name, "leader"))
    print(f"Elbow RMSE in mrad, six groups {batch:.5f}, isolated {isolated:.5f}")
    np.testing.assert_allclose(isolated, batch, atol=0.1, rtol=0)


if __name__ == "__main__":
    check()
