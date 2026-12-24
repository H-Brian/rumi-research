# Can AI teach a robot how its own body works?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A simulator sometimes predicted an arm’s movement more accurately with the wrong motor setting. That advantage faded when we changed the commands.**

*SO-101 recordings and simulation*

Imagine borrowing a robot arm without its settings. You can ask it to move and watch how quickly each joint responds. Could AI use that short history to build an accurate virtual copy of the arm?

We tested three parts of that idea. Simple methods matched or beat the AI approaches we tried.

## 1. Predict the next second

We gave The Forecasting Company’s T0-beta three seconds of movement history and the commands planned for the next second. A simple calculation estimated how long each motor took to respond, then shifted the commands by that delay. **The delay estimate beat T0-beta on all 24 recordings.** A simulator with prior calibration for each arm did better still.

We also asked T0-beta to correct the simulator’s predictions. It beat the simpler fix of adding each joint’s recent average error on just 4 of 24 recordings. On one CPU core, the median time per forecast was 1.52 seconds for T0-beta alone and 0.17 milliseconds for the delay estimate.

## 2. Identify the motor settings

Could the model tell whether a motor was set to speed up gradually or respond more quickly? We trained it on 12,000 simulated movements. It identified the correct setting in 1,942 of 2,000 new simulated cases. Then we gave it ten seconds of actual commands and joint angles at a time.

A simple rule asked how quickly each joint got halfway to its target. It made the same 54 decisions as the model. **Both got 48 right.** Both missed the changes in the same two joints in all three starting poses.

Here’s the catch. We fitted the simulator separately under each possible setting. On all six mistakes, the fit using the wrong setting predicted the next movement more accurately. When we kept those fits and tried other commands, that happened only three times in nine comparisons. A good fit to one movement can give you false confidence about the motor.

## 3. Choose the next calibration move

Each method could choose two movements from four sizes, roughly 6°, 9°, 17° and 26°. We gave it a quarter-second of observations per move. A fixed pair chosen on separate examples performed about as well as a planner that adapted its second move after seeing the first.

| Test | Fixed pair | AI planner |
|---|---:|---:|
| 2,048 simulated motors | 10.022 | 10.021 |
| 96 simulated arms | 12.815 | 12.818 |
| 12 additional recordings | 14.679 | 14.726 |

The numbers are average joint angle errors in milliradians. Lower is better. The 12 additional recordings covered six joints in three poses on two arms. The planner chose the fixed pair in 34 of those 36 cases. One change helped and one hurt.

Even choosing the best pair with hindsight could improve the two simulation scores by only 6.94% and 1.34%. We had set a 10% target for both, so we stopped trying to optimize this choice of four moves.

## What builders can do

Save the motor settings and original timestamps with each recording. Check a calibration on a second pattern of commands. Compare any new model with a simple delay estimate before paying for more computing time.

## Where the evidence ends

All the physical recordings came from one SO-101 arm pair in the ActuatorID.jl project. We replayed them offline and ran simulations. We knew the upcoming commands and relied on the source’s documented settings. The fixed pair used the two largest movements and covered more distance. We did no new hardware trials and did not test which movements are appropriate for another arm.

## Studies and sources

- [Forecasting joint motion](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/forecasting-vs-physics)
- [Identifying motor settings](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/motor-settings)
- [Choosing calibration movements](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/choosing-calibration-moves)
- [Original ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/logs_2026_12_15/README.md)

[Read on the website](https://rumirobotics.com/research/briefs/robot-calibration/) · [All research briefs](README.md)
