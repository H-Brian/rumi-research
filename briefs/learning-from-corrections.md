# Should a robot learn from the moments when someone stepped in?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**Keeping late corrections led to 42 more pickups in 512 simulated attempts. With an earlier handoff, the difference shrank to five.**

*Public SO-101 recordings and simulated pickups*

A robot reaches toward a pen. A person takes over for the last part of the grasp. One training example can include 100 consecutive commands, so checking who started the movement can miss the person who finished it.

## A handoff can appear in many examples

Five of the 49 successful SO-101 pen pickups in TakuyaHiraoka’s public dataset included human control. We found 495 sequences that started with software in control and later included a human command. Because adjacent examples overlapped, 495 distinct human commands appeared 24,750 times in those possible training examples.

We retrained the last part of a model on the same starting images, once keeping the human commands and once ignoring them. Ignoring them reduced average command prediction error by only **0.03%**. We had measured how closely the model copied recordings. We still didn’t know how many pens it could pick up.

## Test what the student can do alone

In a separate cube simulation, one program began a demonstration and a second, better-trained program sometimes took over. After learning from those demonstrations, each student attempted the same 512 starts unaided. A pickup counted only if the cube stayed lifted at the end.

| Control changed | Keep corrections | Ignore corrections |
|---|---:|---:|
| Just before the grasp | 406/512 | 364/512 |
| Earlier in the reach | 367/512 | 362/512 |

The later corrections yielded 42 additional sustained pickups. The earlier comparison was exploratory and the difference was uncertain.

## Look for a missing grasp

An early handoff could exclude the whole final training example because it began under the second controller. In a follow-up with 512 new starts and fewer handoffs, restoring two such examples per training group raised pickups from 369 to 391. Swapping them in for two ordinary examples gave 397. We cannot tell whether swapping was better than adding them.

## What builders can do

Record who controlled the arm at each step. Inspect the examples that cover the grasp, then test the trained robot without help. Report completed pickups alongside command prediction error.

## Where the evidence ends

The pen recordings and cube trials used different tasks and models. Both simulated teachers were programs, and the student knew the cube’s position. These comparisons cannot tell us whether a camera-guided arm will benefit from human corrections.

## Studies and sources

- [Human commands in overlapping examples](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/training_targets)
- [Simulated handoffs and the follow-up](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/pickup_handoffs)
- [Design for the fresh test](https://github.com/H-Brian/nightbench/blob/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/pickup_handoffs/REPLICATION.md)

[Read on the website](https://rumirobotics.com/research/briefs/learning-from-corrections/) · [All research briefs](README.md)
