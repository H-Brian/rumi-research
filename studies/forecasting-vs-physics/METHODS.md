# Reproduction and sources

## Quick check

From this study directory, use Python 3.12 to check the published numbers without downloading any model or recording.

```sh
python verify_scores.py results
python tables.py results
```

The first command checks the 192 file-by-method rows against the per-joint scores, recomputes the paired wins, timing medians, and decision, and checks the native table and plan digest. The second regenerates the [breakdown](results/details.md).

## Rerun the experiment

Tested with Python 3.12.16, Julia 1.10.10, NumPy 2.3.5, and ONNX Runtime 1.29.0 on a Linux x86-64 CPU. Use a clean environment with Julia on PATH. The model is 269 MB. The download also fetches a source archive and Julia packages. The first Julia compilation can take several minutes. No robot, accelerator, credentials, or paid service is needed.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JULIA_NUM_THREADS=1
python get_inputs.py
julia --startup-file=no --project=cache/actuatorid -e 'using Pkg; Pkg.instantiate(); using ActuatorID'
python replay.py
python evaluate.py
python verify_scores.py out --local
python check_elbow.py
python tables.py out
diff -u results/details.md out/details.md
```

Run without Python optimization flags so assertions stay active. The public scores stay in `results/`. Fresh scores go to `out/`. The local check independently selects each returned sensor reading with binary search, recomputes every error from the cached predictions, and reconstructs the three simple position and lag controls. It also confirms that each joint received a changed command in every prediction window. The separate elbow script is a post-run diagnostic of the largest hybrid miss. Small differences in floating-point results across machines are possible. Timing will vary. Removing `cache/` after checking discards inputs and forecasts.

## Evidence and credit

- Karina Barbara Kalicka-Molin's [ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md), [recording code](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/python/actuatorid/record.py), [session report](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/so101_session_2026-12-15.md), and [original calculation](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/session_2026_12_15.py). The project carries an [MIT license](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/LICENSE). We link to the source and distribute no recordings. The report describes a learned correction without reproducible numbers. We did not reproduce or compare to that correction.
- The simulator is [ActuatorID.jl](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/src/arm_fit.jl) v0.21.0 at the pinned revision. We match the December 15 manual fits from the session report. The project also reports a later, broader fit for the leader arm. We excluded it because we wanted a common calibration procedure and C kept separate from that broader training pool. The recordings originate from an earlier software version.
- The Forecasting Company's [T0-beta INT8 ONNX export](https://huggingface.co/theforecastingcompany/t0-beta-onnx-int8/tree/e6ae67765865ed371e2924a90e808415e5e05d43), Apache 2.0. Weights remain upstream. The [input manifest](inputs.json) specifies the two revisions and SHA-256 digests. The [Julia lockfile](Manifest.toml) accompanies the pinned upstream Project.toml.
- Using learned corrections alongside robot dynamics has prior work. For example, [Mower, Zong and Bou-Ammar](https://arxiv.org/abs/2512.11900) studied residual torque models. Here the frozen model forecasts *angle errors* with three seconds of context and planned commands. We make no priority claim.

## Design and checks

The [local plan](PLAN.md) was fixed before scoring these windows. The [digest](PLAN.sha256) is a reproducibility aid. The project had already published full-log scores. We use random commands 30–35 for B and 40–45 for C, with one high, middle, and side pose per three seeds on each arm. The same seed numbers appear on both arms. Each arm and set is summarized separately. C is an additional within-session check. Only B has the source's locked designation.

1. At 64 ticks per second we take the latest issued goal by the write timestamp and the latest returned angle by the read timestamp. No interpolation or padding. Each file contributes exactly one forecast, covering 3.015625 to 4.000000 seconds. The final tick uses the last reading returned by 4 s. The script checks strictly increasing times and distinct logs, and replaces all post-cutoff angles with missing values to verify input invariance.
2. The Julia process receives command tables and one starting pose for each replay. It uses the saved per-joint servo parameters, acceleration limit when present, zero initial velocity, and the upstream semi-implicit solver. It reruns the entire four-second grid. No sensor feedback resets the simulation at three seconds. A separate reference uses all original command timestamps through 4 s, the first native pose, and the source's row convention. For B the prefix agrees with the full replay. This reference also changes the initialization and sampling alignment, so its difference cannot be attributed to timing alone.
3. T0 receives six target rows with separate group IDs and each joint's own command as a known covariate. The direct target is the measured angle. For the hybrid, subtract physics from observed angles during history, predict those differences, and add them to the simulated future. Both use unscaled milliradians and the median at output index 10. The [synthetic check](predict.py) changes one future command series and tests that the response stays in its group.
4. Forecast error for a recording is the square root of the mean squared difference over 384 joint readings. Endpoint error uses six readings at the last tick. The arm/set score averages the six per-file errors equally. The comparison method is chosen separately per arm on B, then frozen for C. Selection on B favors the best comparator. Each neural candidate has to qualify on both arms.
5. Times are elapsed milliseconds on an AMD EPYC 9V74 host. One thread per runtime, with model load, file access, alignment, scoring, and compilation excluded. For each recording we timed one warm T0 call per variant, one warm four-second physics replay, and the median of 11 warm calls for simple array operations. Physics-based methods include the replay time plus the relevant Python operation. Medians across 24 files describe this implementation. They do not predict control-loop latency on a laptop.

In [scores.csv](results/scores.csv), each row identifies the source recording and method. The last six columns are per-joint errors in milliradians. The original-timing reference is scored separately and has no comparable runtime entry.
