# Would another simulator give the same score?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**Two simulators disagreed on 35 of 256 pushes. Changing the allowed distance by one centimeter reversed which one counted more hits.**

*Matched MuJoCo and Bullet simulations*

If two virtual robots start in the same place and run the same program, how often do they get the same result? We compared MuJoCo and Bullet, two programs that simulate forces and collisions. We also asked how much the definition of success changes the answer.

## Keep the paths and move the cutoff

We ran one trained controller on 256 matched tabletop layouts. Each simulator gave it the current positions in its own world. Once the cube moved differently, the program could make different moves. We scored the same saved paths three ways.

| Maximum distance from goal | MuJoCo hits | Bullet hits |
|---|---:|---:|
| 10 millimeters | 62 | 17 |
| 20 millimeters | 96 | 79 |
| 30 millimeters | 127 | 130 |

At our original 20-millimeter cutoff, MuJoCo alone counted 26 hits and Bullet alone counted nine. At 30 millimeters the totals looked almost identical, yet the simulators disagreed on **33 individual layouts**.

We also found that the cube sank slightly into the tabletop in many Bullet runs under the original settings. Increasing the physics update rate removed that particular warning. A gap in the push scores remained.

## Drop a cube into a bin

In a separate test we simulated 128 releases in both simulators. At 480 physics updates per second, a rule using the cube’s center inside a circle below the rim gave different final verdicts on seven releases. A rule checking the square opening, height and speed gave the same 90 passes in both.

A stricter rule required every corner to stay inside as the cube settled. Now the engines disagreed five times. In all five, a Bullet corner crossed a wall by less than 0.02 millimeters. An extra 0.05 millimeters of allowance removed the disagreements. We tried that allowance after seeing the results.

## What builders can do

Choose the tolerance before scoring. Save individual starts and final distances. Compare the same attempts across simulators, then rescore the same paths under a second rule. Look closely at cases that switch from pass to fail.

## Where the evidence ends

Both studies used simplified simulations with access to object positions. The push score ignored height. The bin test changed geometry and settling requirements together. We have no physical reference for deciding which simulator was closer to reality.

## Studies and sources

- [Paired push trajectories and score changes](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/evidence/engines)
- [Contact and timestep checks](https://github.com/H-Brian/nightbench/blob/369bb1b9f9fa068e609d3740512cc6ecf0af4674/evidence/engines/CONTACT.md)
- [Cube releases in two simulators](https://github.com/H-Brian/nightbench/tree/369bb1b9f9fa068e609d3740512cc6ecf0af4674/experiments/bin_checks)

[Read on the website](https://rumirobotics.com/research/briefs/simulator-scores/) · [All research briefs](README.md)
