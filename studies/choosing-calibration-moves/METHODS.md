# Two moves per joint

## Reproduction

Run from this directory in a checkout of Rumi Research. The [source manifest](sources.json) pins the public recordings and simulator and checks the required files from two sibling studies. Use Julia 1.10.10 and Python 3.12.16 on Linux x86-64, as tested. NumPy 2.3.5 is sufficient for the first check.

```sh
python verify.py results
```

The script checks the decision rule and all published means, selection counts, intervals, and profile accuracies from the per-case rows. For the full experiment, use a clean Python environment and Julia on PATH.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r ../motor-settings/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 JULIA_NUM_THREADS=1
python prepare.py
julia --startup-file=no --project=cache/actuatorid -e 'using Pkg; Pkg.instantiate(); using ActuatorID'
python tests.py
python planner.py
julia --startup-file=no --threads=1 --project=cache/actuatorid arm_test.jl
python run.py
python verify.py out
python audit.py out
python chart.py out
```

Keep Python assertions on. The first run downloads a pinned archive of about 42 MB plus packages. Julia may take several minutes to compile. No robot, GPU, pre-trained weights, credentials, or paid service are needed. Check the new rows in `out/` against `results/`. Times and floating-point details can vary by machine. The scripts leave original readings and simulated traces in `cache/` only.

## Sources and relationship to prior work

- [Foster et al., Deep Adaptive Design](https://proceedings.mlr.press/v139/foster21a.html) train a policy to select experiments from observations. [Sobanbabu et al., SPI-Active](https://arxiv.org/abs/2505.14266) study active identification for legged robots. Here we learn a finite choice among motor tests using simulated prediction errors as training targets. We used neither project's weights or code.
- Karina Barbara Kalicka-Molin's [ActuatorID.jl](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/README.md), [MIT license](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/LICENSE), already [compares candidate movements](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/so101_design.md) using parameter sensitivities. We use its [six-joint simulator](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/src/arm_fit.jl) and public SO-101 data. Our engineering comparison uses finite differences of our small motor model. The active design idea has prior art.
- [Register descriptions](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/acceleration_registers.md), [recording routines](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/python/actuatorid/record.py), [December 15 logs](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md), and [original results](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/so101_session_2026-12-15.md). We used the manual fits for simulation templates. Set A was new to this Rumi comparison. It was available to the source authors and is distinct from their locked set B.
- Our [earlier study](../motor-settings/) provides the simplified motor, fitting grid, event filter, and 27 recordings. The previous study classified settings using multiple responses. This study chooses two observations and optimizes prediction on separate movement patterns. We knew the earlier findings before specifying this [local plan](PLAN.md). File digests are reproducibility checks, without independent timestamping.

## Design and controls

1. **One common estimator.** Each option is a step observed for 250 ms at 100 Hz. We orient displacement in the requested direction. For each chosen pair we minimize squared displacement error over the same 7,056 candidates. Each entry specifies an internal acceleration profile, effective delay, response frequency, damping ratio, acceleration bound, and speed bound. There are 3,528 candidates per nominal profile. Both simulations and the recorded comparison use this estimator.
2. **Learned planner.** Simulate all pairs on 4,096 randomized training motors. For each opening step train a 96-tree Extra Trees regressor with minimum leaf size 12. Its 25 input measurements predict three errors, one for each possible second step. Those training targets are the fitted pair's RMSE on four distinct test magnitudes (0.085, 0.225, 0.365, and 0.485 radians). Choose the action with the lowest predicted error. Select the opening by the lowest mean adaptive error on 1,024 separate development motors. Test parameters are new, while the simulation target magnitudes are fixed by design.
3. **Physics-based planner.** For each candidate, approximate the local response sensitivity to delay (1 ms perturbation scaled to 10 ms), the other four parameters (±0.05 in log units scaled to 0.5), and half the difference between the two acceleration profiles. Divide by an assumed 0.008 radian noise scale. For each probe use the sensitivity matrix J to compute JᵀJ. Choose the opening with the largest grid-average log determinant after adding the identity matrix. Choose the second probe at the first probe's best fit by maximizing the log determinant for both probes together. The discrete profile contrast makes this an approximation to D-optimal design.
4. **Fixed controls.** Search all six fixed pairs on the same development motors. The best used the two largest steps. It also happened to be the best fixed continuation for the learned opening. We retain all three names in the summary for transparency. The widest span pairs 0.10 and 0.45 radians. Random is the exact average over six pairs. The hindsight ceiling takes the minimum test error separately for every case, with the estimator and observations held fixed. Hindsight never guides a decision.
5. **Isolation.** The learned policy and information rule receive only their opening trace. We compute all six fits offline for audit. The tests replace unobserved inputs with missing values, change unused probes, check selected fits against direct residuals, exercise synthetic sampling, and test paired resampling. The local audit independently parses all 39 recordings, extracts signed steps, checks each selected grid minimum, and reconstructs 540 recorded pair errors.

## Evaluation populations

- **Individual motors.** 2,048 new draws from the training distribution, balanced by nominal acceleration class. Each response has its own drift, encoder noise, and quantization. Evaluation here measures generalization to fresh parameter draws under the same simplified model.
- **Six-joint simulation.** [arm_test.jl](arm_test.jl) uses ActuatorID.jl v0.21.0 with gravity, friction, and coupling. Two servo templates × three starting poses × 16 variants give 96 arms and 576 joint cases. Scale each non-delay parameter independently by exp(uniform(−0.2, 0.2)). Perturb delay by up to 2 ms, clipped to 0–50 ms. For each joint in each 16-variant block, randomly assign eight standard and eight fast profiles. Simulate one joint at a time while controlling the others. Reset to the same pose and allow 250 ms to settle before each step. Subtract the quantized starting angle. This is a test of model mismatch using shared templates. The 96 variants do not represent 96 physical robots.
- **Recorded replay.** Use the first eligible step within 0.002 radian of each nominal size. The signs at 0.10, 0.15, 0.30, and 0.45 radians are respectively positive, negative, positive, and negative. The calibration files are separate large and small movements for each of three poses and three conditions. The leader at setting 0 has five nominally fast joints. The leader and follower at 254 are expected to have standard profiles. These are source-based labels. We have no independent register trace. The original random1 comparison contains 675 steps from nine files and 54 joint cases. The additional set uses 994 steps in 12 other files, seeds 20–25 on each arm, pooling two files per pose for 36 cases. These reuse exactly the same selected calibration fits for the two conditions at 254. All additional profile labels refer to the calibration condition and are standard.
- **Measurement limits.** The filter requires a change of at least 0.08 radians and a stable command for 100 ms before and 260 ms after. Use logged command issue times, median pre-step position over 50 ms, and linear interpolation. Motion may continue between commands. In replay the order, initial state, direction, and other joints' motion came from the original recording. There was no intervention. The paired observations have equal duration, with no equal-travel or reset-time constraint. There are no claims about collisions, real-world safety, closed-loop execution, or task success.

## Statistics and cost

Pool squared displacement errors over ticks and events within a case, take the square root, convert to milliradians, then average the case scores. We resampled matched errors 2,000 times by motor in the first test and by whole arm in the second. The intervals are descriptive and conditional on the winning control. Both times it was the locked fixed pair.

| Simulation | AI error reduction vs fixed | 95% paired interval | AI profile accuracy | Fixed profile accuracy |
|---|---:|---:|---:|---:|
| Individual motors | +0.0096% | −0.369% to +0.390% | 94.09% | 93.95% |
| Six-joint arms | −0.0225% | −0.338% to +0.292% | 87.85% | 87.85% |

The predeclared rule required a 10% reduction on both simulations with each interval above zero, at most a two-point drop in profile accuracy, and no worsening on recorded targets. Neither simulation reached the improvement threshold. Both recorded means were slightly worse with adaptive learning. The maximum possible reduction was calculated after scoring. It is specific to this menu, these samples, and this fitting rule.

On one CPU thread on an AMD EPYC 9V74 host, synthetic training and development data generation plus grid fitting took 3.99 s, training the four planners took 7.79 s, and building the information tables took 1.71 s. Median time to choose a second move over 64 single-case calls was 6.78 ms for the tree model and 0.26 ms for the information rule. The evaluation Python run took 16.83 s, excluding Python imports, separate checks, downloads, the first lock pass, Julia compilation, and arm generation. These timings describe this implementation.

## Reading the outputs

[Motor scores](results/motors.csv) · [Arm scores](results/arms.csv) · [Recorded scores](results/recordings.csv) · [Additional scores](results/additional.csv)

The six columns beginning with `mrad_` show the per-case error for each pair. In the pair names, 10 means 0.10 radians and so on. The two decision columns give zero-based indices in the order shown in [locked.json](results/locked.json). Fit indices below 3,528 select the standard profile. In [summary.json](results/summary.json), the three counts versus fixed are wins, equal errors, and losses. Rows contain scores and fit indices only.
