# Should a robot learn from the moments when someone stepped in?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A demonstration that needed help can contain the very move a robot needs to learn. Keeping late corrections led to 42 more pickups in 512 simulated attempts.**

*Public SO-101 recordings and simulated pickups*

A robot reaches for a pen and stops just short. A person nudges the gripper forward and closes it. If you’re measuring how often the robot works alone, that pickup needed help. If you’re teaching it what to do the next time it stops short, the nudge may be the most useful part of the recording.

The same clip can serve both purposes if you keep track of who was in control. That gets tricky when a model learns a sequence of moves from one picture. In our test, each example could span 100 commands, enough to include a change of operator.

## A handoff can appear in many examples

Five of the 49 successful SO-101 pen pickups in TakuyaHiraoka’s public dataset included human control. We found 495 sequences that started with software in control and later included a human command. Because adjacent examples overlapped, 495 distinct human commands appeared 24,750 times in those possible training examples.

We retrained the last part of a model on the same starting images, once keeping the human commands and once ignoring them. Ignoring them reduced average command prediction error by only **0.03%**. We had measured how closely the model copied recordings. We still didn’t know how many pens it could pick up.

## Test what the student can do alone

To count completed pickups, we ran a separate cube simulation. One program began a demonstration and a second program trained on more examples sometimes took over. We trained new programs, called students, with or without the corrections. Each group of students tried the same 512 starts unaided. A pickup counted only if the cube stayed lifted at the end.

| Control changed | Keep corrections | Ignore corrections |
|---|---:|---:|
| Just before the grasp | 406/512 | 364/512 |
| Earlier in the reach | 367/512 | 362/512 |

The later corrections yielded 42 additional sustained pickups. The earlier comparison was exploratory and the difference was uncertain.

## Look for a missing grasp

An early handoff could exclude the whole final training example because it began under the second controller. In a follow-up with 512 new starts and fewer handoffs, restoring two such examples per training group raised pickups from 369 to 391. Swapping them in for two ordinary examples gave 397. We cannot tell whether swapping was better than adding them.

## What builders can do

Mark an assisted attempt as such when reporting performance. Save the exact point of takeover for training. Before throwing away a whole recording, check which grasp examples your training program would lose.

## Where the evidence ends

The pen recordings and cube trials used different tasks and models. Both simulated teachers were programs, and the student knew the cube’s position. These comparisons cannot tell us whether a camera-guided arm will benefit from human corrections.

## Studies and sources

- [Human commands in overlapping examples](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/training_targets)
- [Simulated handoffs and the follow-up](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/pickup_handoffs)
- [Design for the fresh test](https://github.com/H-Brian/nightbench/blob/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/pickup_handoffs/REPLICATION.md)

[Read on the website](https://rumirobotics.com/research/briefs/learning-from-corrections/) · [All research briefs](README.md)
