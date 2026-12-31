# Should a robot choose its second calibration move?

**For these SO-101 movements, a fixed pair worked just as well.** We trained an AI model to choose a second movement after watching a motor respond to the first. On 12 additional recordings, it chose the same pair as the fixed plan in 34 of 36 cases. Of the two changes it made, one helped and one hurt.

Rumi Robotics · December 24, 2026 · Two simulation tests and an offline replay of public [ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md)

## What the robot could choose

Imagine calibrating a joint with time to observe only two short movements. Is it better to choose both in advance, or let the first result guide the next choice?

We offered four step sizes, about 6°, 9°, 17°, and 26°. Every method got two different steps and a quarter-second of response from each. The time budget covers observations only. The 17° and 26° pair used more commanded travel than the other pairs.

We let a learned planner and a physics-based planner each choose the first move and react to its result. Both chose the largest opening. A separate search on development data picked the two largest steps as the best fixed pair. We then froze the planners, fitted the same motor model to each selected pair, and tested how well it predicted different movements.

| Test | Fixed pair | AI choice | Physics choice | Random pair |
|---|---:|---:|---:|---:|
| 2,048 simulated motors | 10.022 | 10.021 | 10.066 | 14.855 |
| 96 simulated six-joint arms | 12.815 | 12.818 | 13.014 | 19.062 |
| 9 previously studied recordings | 14.192 | 14.317 | 14.349 | 18.289 |
| 12 additional recordings | 14.679 | 14.726 | 15.107 | 17.798 |

Lower is better. Each entry is the mean joint prediction error in milliradians. The recording counts refer to the separate prediction targets. The same 18 calibration recordings provided the options. We used published readings from one real arm pair, with no new hardware trials.

![Prediction error for all six fixed pairs and both adaptive planners on the additional recordings](results/pairs.svg)

## How much room was there to improve?

We scored every possible pair for each test case. That lets us ask what would happen if we could see the answers before choosing. Even with hindsight, the maximum improvement over the fixed pair was **6.94% on the individual motors and 1.34% in the six-joint simulation**. Our [advance rule](PLAN.md) required 10% in each. That threshold turned out to be unreachable within this menu and fitting method.

On the 12 additional recordings, choosing the two smallest steps produced 24.94 milliradians of error. The two largest yielded 14.68. That gap was much larger than the difference between the fixed and adaptive plans. Both the AI and the fixed pair identified the same number of nominal motor profiles on the earlier recorded cases, 47 of 54.

**Decision** — Keep the fixed pair as the comparison for these recordings. Stop work on learning which of these four sizes to choose. Before testing a more complex planner, check whether a wider range of movements, such as sweeps or reversals, leaves enough room for improvement.

This experiment selected from a small menu. Replaying recorded windows cannot tell us how a physical robot would respond to the chosen sequence in real time. We did not test whether bigger movements are appropriate on a particular arm.

[Methods, sources and reproduction](METHODS.md) · [Locked choices](results/locked.json) · [Scores and intervals](results/summary.json) · [Earlier motor study](../motor-settings/)
