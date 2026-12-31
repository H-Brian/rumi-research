# Can a forecasting model predict where a robot arm will move?

**A simple delay estimate beat the AI on all 24 recordings.** A calibrated simulator did better still. When we asked the AI to correct the simulator, it beat a simple correction on just 4 of 24 recordings.

Rumi Robotics · December 24, 2026 · Independent analysis of [ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md)

We gave the model three seconds of joint angles and commands, plus the next second of planned commands. Then we compared its predictions with what the six joint sensors actually reported. Every joint received at least one changed command during every forecast window.

We used two real SO-101 arms from one pair. The follower is the working arm and the leader is normally used to guide it. The original researchers recorded random movements on both in one evening. Rumi ran the forecasts offline.

## What worked

The delay estimate looks back three seconds, estimates how long each motor takes to respond, and shifts that joint's commands by that much. The simulator also uses the original researchers' physical calibration for each arm.

The simplest correction adds each joint's average error over the past three seconds to the simulator's next prediction. The hybrid asks [The Forecasting Company's T0-beta](https://huggingface.co/theforecastingcompany/t0-beta-onnx-int8) to predict that changing error instead. We used the released weights without training.

| Forecast | Follower B | Leader B | Follower C | Leader C | Median CPU time |
|---|---:|---:|---:|---:|---:|
| Delay estimate | 34.46 | 37.94 | 30.72 | 43.10 | 0.17 ms |
| T0-beta alone | 133.60 | 141.39 | 120.41 | 114.11 | 1,520 ms |
| Calibrated physics | 6.15 | 15.80 | 5.53 | 20.56 | 9.01 ms |
| **Physics + average error** | **6.12** | **15.24** | **5.52** | **20.44** | **9.02 ms** |
| Physics + T0-beta | 6.46 | 16.34 | 6.35 | 43.40 | 1,489 ms |

Lower is better. Each error is the mean of six recordings' root mean square joint errors in milliradians across the next second. About 17.45 milliradians equals one degree. B is the source's locked test set. C is a separate check from the same session. Each comparison above uses a common 64 Hz grid. CPU times are warm single-thread measurements on this host.

**Decision** — Stop here with this model. We required at least 10% lower error on both arms in B, at least four wins in six recordings on each, further improvement in C, and no loss at the final tick. The hybrid won once on the follower and twice on the leader in B. In C it won once on the follower and never on the leader. At the one-second endpoint, both AI methods also had higher mean errors than the simple correction on each arm in both sets.

## What to check on your own arm

- **Keep the original timestamps.** When we ran physics with the original command times, follower error was 4.47 instead of 6.15 in B and 4.69 instead of 5.53 in C. The leader showed little change. This separate comparison also changes initialization and alignment. It makes timing worth checking before replacing a simulator.
- **Look at individual joints.** In the worst hybrid forecast, the leader's elbow error was 304.47 milliradians, versus 74.02 with the average correction. We [reran that elbow alone](check_elbow.py) after scoring and got 304.47 again. All six leader recordings in C favored the simple correction, including the five others.
- **Check the full path and the endpoint.** On the follower in B, copying commands scored 83.04 across the path and 24.16 at the last tick. Judging just the end would miss much of the tracking error.

## Limits and evidence

One forecast per file, three starting poses, one device pair, and no new Rumi hardware trials. The upcoming commands were treated as known. This test says little about unpredictable human commands, interaction with objects, task success, other robots, or models trained specifically for motor dynamics. The physical model had access to prior calibration. The delay estimate needed only the same short history available to T0.

Before scoring, we reproduced all 28 values in the [source's command and manual-fit rows](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/so101_session_2026-12-15.md) at the published precision. Those scores use full recordings and a different sampling convention. They are separate from the one-second comparison above.

[Decision plan](PLAN.md) · [Reproduce and inspect the inputs](METHODS.md) · [Results by joint, pose and endpoint](results/details.md) · [All scores](results/scores.csv) · [Decision and timing](results/summary.json) · [Source replication](results/replication.json)
