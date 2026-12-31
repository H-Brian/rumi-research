# Methods and reproduction

## Check the published scores

From this directory run `python verify.py results`. This uses the Python standard library to check the plan and source code digests, class counts, matched switches, complete maps, transfer means, advancement rule, and the two comparisons of mistaken settings.

## Full rerun

Tested on Linux x86-64 with Python 3.12.16. The scripts use the CPU and require no robot, account, external model, or paid API.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python inputs.py
python tests.py
python study.py
python followup.py
python verify.py out --local
```

Use normal Python with assertions enabled. On the first run each input loader fetches the public repository archive at the pinned commit, about 42 MB per download. The loaders keep only the listed recordings under `cache/`. The local scorer reads saved forecasts from that cache and reconstructs the measurement windows separately. It also recomputes the additional predictions with a scalar implementation. Fresh summaries go to `out/`. The published files remain in `results/`. Raw records, model weights, and individual sensor traces stay out of this repository.

Four tests cover the simulator, synthetic pairing, a known case of profile recovery, sign reversal, and movement filters. A second run reproduced the scored outputs exactly apart from timings. The independent check recalculated 756 errors for the primary and smaller movements, and 108 errors for the additional recordings. The digests document our local files and do not constitute an externally timestamped registration.

## Source evidence

- Karina Barbara Kalicka-Molin's [ActuatorID.jl](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/README.md), [MIT license](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/LICENSE), [register measurements and recording conditions](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/acceleration_registers.md), [leader results](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/so101leader_per_joint_limit.md), [December 15 logs](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md), and [recording code](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/python/actuatorid/record.py). The original project already identified per-joint limits from motion. That is prior work. We did not rerun or benchmark its complete fitting algorithm.
- [Yu et al.](https://arxiv.org/abs/1702.02453) trained a model on varied simulations to infer physical parameters from recent observations and actions. [Schneider et al.](https://arxiv.org/abs/2604.09487) studied learning actuator behavior from joint positions on a muscle-driven arm. Our test uses an original, small simulation and a tree ensemble with two candidate firmware profiles. We used no code or weights from either paper.
- [Primary inputs](inputs.json) and [additional inputs](extra_inputs.json) list file paths, Git object IDs, sizes, and SHA-256 digests. Both use ActuatorID.jl revision `3435bd3f3f95c191fe59a960542ca69f32857cd5`. The source reports settings and register values. We could see those descriptions before the test. There is no independent per-event register trace. The classifier sees only movement data.

## How the calibration works

The candidate limits follow the source's rule. The standard limit is 254 × 100 × 2π / 4096, about 39 rad/s². The fast profile has 100 times that nominal value. This describes the motor controller's internal goal. The joint itself can accelerate more slowly. We use the source's setting 0 for the December 14 leader logs in `logs_leader2`, and 254 for both arms' December 15 manual recordings. Setting 0 does not imply a fast profile for every joint. Different days and recording routines could also change behavior.

For each condition and starting pose we fit independently, with no carried state. Each ten-second file contains 17 qualifying joint steps, two or three per joint. The large moves have about 0.30 or 0.45 radian changes. The small moves use about 0.10 or 0.15. We used the command pattern and timestamps to check coverage before locking the plan. No manual actuator values, source fits, or held-out responses enter training. This is a known pair of candidate limits, not unrestricted discovery of unknown dynamics.

1. **Alignment.** Use the common time column at command issue because only some logs have read timestamps. The paired angle is acquired shortly afterward. Count changes of at least 0.08 radians with command spread below 0.002 in the preceding 100 ms and next 260 ms. Require coverage through interpolation. Orient movement toward the goal, subtract the median angle over the preceding 50 ms, and sample at 10, 20, …, 250 ms after the change. The later measurements serve as labels when scoring. At prediction time only the commanded change and calibration are needed to predict displacement. Absolute-position scoring is equivalent after adding the same starting position.
2. **Synthetic training.** [motor.py](motor.py) builds paired examples with identical command size and nuisance parameters for each firmware profile. A triangular speed ramp creates the internal position goal. A damped second-order motor tracks it with delay, acceleration, and speed bounds. Integration uses 1 ms steps. We randomize timing, frequency, damping, and limits, add drift and encoder noise, and quantize to 4,096 counts per revolution. The model omits gravity, friction, joint coupling, and contact. Its fitted parameters are effective approximations.
3. **Selection.** A 96-tree Extra Trees model uses command magnitude and 25 fractional displacements. Train on 6,000 pairs and check on 1,000 fresh pairs with fixed seeds. Average the predicted fast probabilities over calibration steps per joint. Choose fast above 0.5. The halfway rule asks if the displacement exceeds half the command size at time √(size / standard limit). Use a majority with ties assigned to standard. The direct fit chooses the profile with the lower sum of squared calibration errors.
4. **Shared response fit.** For each profile search 3,528 combinations of delay, frequency, damping, drive, and speed bounds on the calibration steps. Keep the lowest squared error. Each selector uses its chosen profile's best fit. The documented-setting reference forces the expected profile while still fitting the other parameters. Consequently a wrong profile can compensate for other modeling errors. Other baselines fit a pure time delay or a mean normalized response curve on those same steps.
5. **New commands.** Each calibration file has a separate random1 recording at the same pose. The large and small calibrations both predict the same 675 qualifying steps. For each joint and file take the square root of mean squared error over all steps and ticks. Average those 54 values equally. The steps share command patterns across poses and arms. They do not establish a sample of independent robots. Each prediction restarts from measured history. We did not test continuous control, grasping, or safety.

## Results and costs

| Method | Leader 0 | Leader 254 | Follower 254 | Overall | Small calibration overall |
|---|---:|---:|---:|---:|---:|
| Always standard | 32.50 | 16.80 | 8.47 | 19.26 | 32.39 |
| Halfway rule | 18.54 | 16.14 | 8.47 | 14.39 | 30.66 |
| Direct fit | 18.54 | 16.14 | 8.59 | 14.43 | 29.16 |
| Extra Trees | 18.54 | 16.14 | 8.47 | 14.39 | 30.53 |
| Documented profile | 19.61 | 16.80 | 8.47 | 14.96 | 27.76 |
| Delay | 49.40 | 54.24 | 57.32 | 53.65 | 60.52 |
| Mean curve | 19.85 | 22.61 | 19.95 | 20.80 | 36.70 |

All figures are mean per-joint RMSE in milliradians. The first four columns use the larger calibration moves. The documented profile is a reference outside the advance rule. On large movements balanced accuracy was 86.15% for Extra Trees and the halfway rule, 84.87% for direct fit, and 50% for always standard. The mean is taken over the two classes' correct rates.

On one CPU thread on an AMD EPYC 9V74 host, training including synthetic generation took 2.05 seconds. On the nine primary files the two selection rules together averaged 96 ms per six-joint file, and fitting both profiles averaged 99 ms with reused simulation grids. The primary and stress run took 7.03 seconds including training and the synthetic check, excluding imports, downloads, and the follow-up. Timings vary by host.

The [follow-up plan](FOLLOWUP.md) was added after seeing the primary comparison. Nine additional files had 726 qualifying steps. We reused the saved large-step grid indices. One joint per file differed from the documented setting. For those nine comparisons the mistaken profile won on two of three shoulder pan recordings and one of six elbow recordings. The comparison should be read within each set because the commands and the mixture of joints changed.
