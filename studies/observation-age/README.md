# What if the target moves while the robot thinks?

H-Brian · Rumi Robotics · 29 December 2026 · Preliminary simulation

A delayed picture can send a peg to the wrong place. At 200 ms of observation age, accounting for that age recovered 22 of 50 placements without losing an earlier pass. It also raised peak commanded horizontal acceleration by 68%, from 1,180 to 1,988 mm/s². Fresh readings matched the score at a lower peak of 1,233 mm/s². **Check the age of each reading and the motion cost of catching up.**

## Passes out of 50 with a fitted motor response

| Observation age | Frozen clock | Stale readings | Predict from timestamps | Fresh readings |
| --- | ---: | ---: | ---: | ---: |
| 0 ms | 34 | 34 | 34 | 34 |
| 100 ms | 34 | 23 | 34 | 34 |
| 200 ms | 34 | 11 | 33 | 33 |

At 200 ms, stale readings caused 26 entry misses and 13 settling failures. Prediction cut entry misses to two. Fifteen still failed to settle. With ideal motion and instant opening, stale readings at the same age passed 36/50 and prediction passed 50/50.

[Interactive explanation](https://rumirobotics.com/clock-check/) · [Saved counts](results.csv) · [Standalone calculation](observation_age.py)

## Repeat on a CPU

Run from this folder using Python 3.11–3.13. No downloads, devices, or add-on packages are needed.

```sh
python3 -I -B observation_age.py
python3 -I -B observation_age.py --detail
```

The first command reproduces the 24 rows in the CSV. The second prints the 1,200 scene-level results. We checked all labels against the original Rumi simulation. Both calculations use the same assumptions.

## How the clocks work

- Rumi's synthetic fixture in the script has ten earlier settings and twenty further settings with their horizontal reflections. All use constant target acceleration. The 50 cases are visible and related.
- The frozen control ignores delay. For the other three columns the target starts that much farther along its path. Stale and predictive routines receive the same old readings throughout the motion. Fresh readings follow the advanced clock. This models a constant observation age. No model inference or network delay was measured.
- At 0, 200, and 400 ms, each routine uses positions rounded to 0.1 mm to estimate a stationary, constant-speed, and then constant-acceleration target. Each update fits a cubic path from the current commanded position and speed to the estimated target at 540 ms. The predictor adds the observation age to the forecast horizon. All routines keep the same opening command time.
- The fitted case models one horizontal component of a 200 mm pan arc, a 6 ms command period, 4,096 counts per turn, a 38.96 rad/s² reference ramp, 5.45 rad/s speed ceiling, and a 70 ms response time constant. The script fixes these inputs for replay. We estimated the time constant on six [SO-101 follower logs](https://github.com/KarinaKKarinaK/ActuatorID.jl/tree/d1392e9ac5b5cd34a58d62829d51df630d84c849/hardware/logs_2026_12_15/manual) and checked it on [six other logs](https://github.com/KarinaKKarinaK/ActuatorID.jl/tree/d1392e9ac5b5cd34a58d62829d51df630d84c849/hardware/logs_2026_12_15/more/follower_heldout_b). The 123.55 ms opening allowance is the median time to recorded half travel over 33 positive gripper movements in those six files. Actual object separation is unknown.
- The peg drops 3 mm to the rim. Its center must arrive within 2 mm along the modeled axis. After entry the guide holds it laterally. It must stay within 0.2 mm of a 12 mm socket floor and at or below 10 mm/s vertically at nine checks from 800 through 960 ms. Release and withdrawal are assumed successful. The model omits sideways drift, grip loss, and changing payload.

[Native-RUA](https://arxiv.org/abs/2612.28879) describes pausing simulation during reasoning. [VLALagBench](https://arxiv.org/abs/2611.03103) studies policy latency. These papers motivate this small clock comparison. We ran neither model nor benchmark. Predictability favors the correction here. A surprise reversal could change the result. No real robot performed these placements.
