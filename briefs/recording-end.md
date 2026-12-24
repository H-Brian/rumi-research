# When does a robot’s attempt really end?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**The last frame can show someone setting up the next attempt. Looking back four seconds cleared seven false alarms in 67 bowl placements.**

*Two public recording collections*

A robot puts one bowl inside another. A person separates them to prepare for the next attempt. The camera keeps running. By the last picture, the bowls are apart again.

Now imagine testing a software update. Before the update, the operator waited for the camera to stop. Afterward, they reset the bowls immediately. A test based on the last picture could persuade you to roll back the update simply because the operator got faster.

## A reset can hide a success

Shisso Robotics documented this problem in its bowl recordings. We used the opening image to find the bowls and tried different ways of looking at the end of 67 SO-101 attempts.

| Pictures checked near the end | Good attempts flagged out of 44 | Failures flagged out of 23 |
|---|---:|---:|
| Last picture | 10 | 23 |
| Both ends of the final four seconds | 3 | 23 |
| Any of 21 samples in that window | 3 | 23 |

The two-picture check accepted a placement if it looked successful at either end of the window. All seven recovered successes had a known reset. We tried this comparison after seeing the earlier results.

If a person watched every flagged clip, their review list would shrink from **33 recordings to 26**. The seven saved reviews came from good placements. A robot that drops a bowl after briefly placing it could fool this rule, so the remaining question is who moved the bowl last.

## Extra seconds can add a movement

We checked 100 recordings from the Mulligan team. In 67, the video continued past the stopping point marked by the reviewer. We asked whether the gripper had reopened by that point, then repeated the check at the end of the recording.

For marker placement, the count rose from **9 to 15 out of 50**. For placing nuts on pegs it stayed at 28 out of 50. In one marker attempt, 106 extra frames changed the answer. An opening gripper alone cannot tell us who was in control or where the marker landed.

## What builders can do

Keep the reviewed stop time with the original recording. Show later footage separately. When the last frame looks wrong, rewind far enough to distinguish a human reset from a robot losing its grip.

## Where the evidence ends

Both comparisons used existing recordings. The bowl study reused the same clips, and none of its 23 failures looked successful in the sampled window. The six changes in Mulligan affected the gripper check. The reviewers’ outcome labels stayed the same.

## Studies and sources

- [Reviewing the bowl placements](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/review_timing)
- [Tracing the Mulligan stopping points](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/review_endpoints)
- [Shisso Robotics on resets](https://shissorobotics.com/blog/2026/10/16/judging-a-rollout-the-zero-false-positive-rule/)
- [Mulligan’s original evaluation code](https://github.com/ankile/mulligan/blob/bc42da1fe42274e41b59e6d5c84d4fceb7ad5ef8/mulligan/real/eval/outcome_results.py)

[Read on the website](https://rumirobotics.com/research/briefs/recording-end/) · [All research briefs](README.md)
