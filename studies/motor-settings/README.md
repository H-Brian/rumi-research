# Can ten seconds of movement reveal a robot's motor settings?

**A simple halfway rule matched a machine learning model on all 54 decisions. Both got 48 right.** The mistakes matter. Both missed the same two changes on the same arm in all three poses.

Rumi Robotics · December 24, 2026 · Offline analysis of public [ActuatorID.jl recordings](https://github.com/KarinaKKarinaK/ActuatorID.jl/blob/3435bd3f3f95c191fe59a960542ca69f32857cd5/hardware/results/acceleration_registers.md)

## What we tried

A motor can ease into a move or respond to a much faster internal target. Can we tell which setting it uses just by watching the joint angles? That could help builders set up a simulator when a recording omits the settings.

We trained a classifier entirely on 12,000 simulated steps. It recognized 1,942 of 2,000 fresh simulated examples. Then we gave it ten seconds of recorded commands and joint angles at a time. It had no access to the arm name, motor settings, or previous calibration. We also tried a simpler rule. Check whether the joint has already moved halfway by the time a standard ramp would reach the midpoint.

The source documented a useful contrast. Five of the leader arm's six motors had different nominal acceleration limits between settings. Shoulder lift kept the same limit. We also checked the follower, where all six motors had the standard limit. We repeated each check in three starting poses.

| Method for selecting the motor setting | Standard correct | Fast correct | All six correct in one recording | Error on different movements |
|---|---:|---:|---:|---:|
| Always assume standard | 39/39 | 0/15 | 6/9 | 19.26 |
| Fit both possibilities directly | 35/39 | 12/15 | 2/9 | 14.43 |
| Halfway rule | 36/39 | 12/15 | 3/9 | 14.39 |
| Machine learning | 36/39 | 12/15 | 3/9 | 14.39 |

The last column is joint-angle prediction error in milliradians, lower is better. All four methods fit the same simplified motor model within the selected setting. We scored the first quarter-second after each of 675 command changes in nine separate recordings. These are many observations of one SO-101 pair.

**The apparent 89% accuracy hides a problem.** In every pose, the classifier and halfway rule missed the change in shoulder pan and the change in elbow flex. They detected just three of the five settings that changed and correctly kept shoulder lift unchanged. Their only fully correct recordings were the three from the follower. With smaller calibration moves the classifier fell to 42/54 and the halfway rule got 45/54.

## Getting the movement right can hide a wrong setting

On the six errors above, the simulator actually predicted the next recording more accurately using the mistaken setting than using the documented one. Both alternatives had their own fitted motor parameters.

We froze those fits and checked nine more leader recordings with different commands. In the affected joint the mistaken setting now won just **3 of 9** comparisons. The other five joints in each file used identical settings in both predictions.

| Affected joint in each recording | Mistaken setting | Documented setting | Lower error with mistaken setting |
|---|---:|---:|---:|
| Initial comparison, six cases | 26.31 | 31.48 | 6/6 |
| Additional check, nine cases | 55.34 | 51.72 | 3/9 |

Compare columns within a row. The follow-up used different commands and reused the same arms. This was an [exploratory check](FOLLOWUP.md) prompted by the first result. It cannot tell us why the predictions differed.

## Decision for builders

**Keep the documented settings with your recordings.** Use the halfway rule as a quick comparison for this kind of movement. A low prediction error alone cannot establish which motor settings were in effect. Test a second command pattern before trusting a calibration.

The learned selector failed the [advance rule](PLAN.md). It recognized only 80% of the fast cases and gained nothing over the halfway rule. Stop this version. We made no changes to Nightbench or any robot. The source provides expected firmware settings. We did not independently access the hardware. This study does not recover all physical parameters or establish performance on another robot.

[Methods and reproduction](METHODS.md) · [Summary](results/summary.json) · [Primary and small movements](results/scores.csv) · [Additional checks](results/extra.csv) · [Independent scoring checks](verify.py)
