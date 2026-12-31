# Would another simulator give the same score?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**Two simulators disagreed on 35 of 256 pushes. Allowing one more centimeter of error reversed which simulator counted more hits.**

*Matched MuJoCo and Bullet simulations*

Suppose you have one afternoon with a robot arm. You could use a simulator to try hundreds of starting positions overnight, then spend your time at the workbench on the pushes the virtual arm missed. How much would your practice list depend on the simulator you chose?

We compared MuJoCo and Bullet, two programs that calculate how objects move and collide. Then we took the saved results and changed how close the cube had to get to count as a hit.

## Keep the paths and move the cutoff

We ran one trained controller on 256 matched tabletop layouts. Each simulator gave it the current positions in its own world. Once the cube moved differently, the program could make different moves. We scored the same saved paths three ways.

| Maximum distance from goal | MuJoCo hits | Bullet hits |
|---|---:|---:|
| 10 millimeters | 62 | 17 |
| 20 millimeters | 96 | 79 |
| 30 millimeters | 127 | 130 |

At our original 20-millimeter cutoff, MuJoCo alone counted 26 hits and Bullet alone counted nine. Moving the cutoff out by one centimeter reversed which simulator counted more hits, without rerunning a single push.

At 30 millimeters the totals differed by only three, yet the simulators disagreed on **33 individual layouts**. Those 33 give you a shortlist for the workbench. Try a few alongside cases where both simulators agree, and see which pushes the real arm struggles with.

We also found that the cube sank slightly into the tabletop in many Bullet runs under the original settings. Increasing the physics update rate removed that particular warning. A gap in the push scores remained.

## Drop a cube into a bin

In a separate test we simulated 128 releases in both simulators. At 480 physics updates per second, a rule using the cube’s center inside a circle below the rim gave different final verdicts on seven releases. A rule checking the square opening, height, and speed gave the same 90 passes in both.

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
