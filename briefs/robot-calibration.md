# Can AI teach a robot how its own body works?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A virtual arm can help you try a new move before you run it on your robot. In our tests, even a convincing replay could hide a wrong motor setting.**

*SO-101 recordings and simulation*

Suppose your robot keeps knocking over a cup. In a simulator you can try moving more slowly or closing the gripper a little sooner without setting the cup back up after every attempt. But if the virtual wrist responds faster than the real one, the timing that looks best on screen could be wrong for your arm.

**Calibration** means adjusting the virtual arm so it moves like the real one. Could AI do that from a few seconds of movement, even if you lost the motor settings? We tested three parts of that idea on the SO-101, a small robot arm. Simple methods matched or beat the AI approaches we tried.

## 1. Predict the next second

We gave The Forecasting Company’s T0-beta three seconds of movement history and the commands planned for the next second. A simple calculation estimated how long each motor took to respond, then shifted the commands by that delay. **The delay estimate beat T0-beta on all 24 recordings.** A simulator with prior calibration for each arm did better still.

We also asked T0-beta to correct the simulator’s predictions. It beat the simpler fix of adding each joint’s recent average error on just 4 of 24 recordings. On one CPU core, the median time per forecast was 1.52 seconds for T0-beta alone and 0.17 milliseconds for the delay estimate.

## 2. Identify the motor settings

Could a program tell whether a motor was set to speed up gradually or respond more quickly? We trained a separate model on 12,000 simulated movements. It identified the correct setting in 1,942 of 2,000 new simulated cases. Then we gave it ten seconds of actual commands and joint angles at a time.

A simple rule asked how quickly each joint got halfway to its target. It made the same 54 decisions as the model. **Both got 48 right.** Both missed the changes in the same two joints in all three starting poses.

We adjusted the simulator separately for each possible setting. In all six cases where the model guessed wrong, the simulator with the wrong setting actually predicted the next movement more accurately. When we kept those adjustments and tried different commands, the wrong setting won only three of nine comparisons.

For the cup, that means the virtual wrist could reproduce the original reach beautifully and still mislead you about when to close the gripper on a slower reach.

## 3. Choose the next calibration move

Each method could choose two movements from four sizes, roughly 6°, 9°, 17°, and 26°. We gave it a quarter-second of observations per move. A fixed pair chosen on separate examples performed about as well as a planner that adapted its second move after seeing the first.

| Test | Fixed pair | AI planner |
|---|---:|---:|
| 2,048 simulated motors | 10.022 | 10.021 |
| 96 simulated arms | 12.815 | 12.818 |
| 12 additional recordings | 14.679 | 14.726 |

The numbers are average joint angle errors in milliradians. Lower is better. The 12 additional recordings covered six joints in three poses on two arms. The planner chose the fixed pair in 34 of those 36 cases. One change helped and one hurt.

Even choosing the best pair with hindsight could improve the two simulation scores by only 6.94% and 1.34%. We had set a 10% target for both, so we stopped trying to optimize this choice of four moves.

## What builders can do

Keep the motor settings and timestamps. Save a different movement for the final check, such as a slower reach the simulator has never seen. Compare the predictions with a simple estimate of how long each motor takes to respond.

## Where the evidence ends

All the physical recordings came from one SO-101 arm pair in the ActuatorID.jl project. We replayed them offline and ran simulations. We knew the upcoming commands and relied on the source’s documented settings. The fixed pair used the two largest movements and covered more distance. We did no new hardware trials and did not test which movements are appropriate for another arm.

## Studies and sources

- [Forecasting joint motion](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/forecasting-vs-physics)
- [Identifying motor settings](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/motor-settings)
- [Choosing calibration movements](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/choosing-calibration-moves)
- [Original ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md)

[Read on the website](https://rumirobotics.com/research/briefs/robot-calibration/) · [All research briefs](README.md)
