# Which robot tests should we run first?

**Result: a simple physics-based rule beat adaptive selection on straight starts, and matched it in the main rotated-start comparison. A four-engine sensitivity check favored adaptive selection on rotated starts. Do not promote the adaptive selector.**

December 26, 2026 · H-Brian · CPU-only archived simulator replay (not fresh simulation or physical trials)

## Why this matters

A builder with time for 20 test setups could test randomly, spread tests evenly, deliberately prioritize likely trouble, or adapt after seeing each outcome. We asked which choice reveals the most **disagreements about final placement** across the original [five simulated arms](../arm-transfer/). Finding disagreement makes a case worth reviewing; it does not tell us whether a real robot succeeded or which engine is right.

The [plan](PLAN.md) was committed before running the selectors. We took the 128 original main-grid placements and separated the 64 straight and 64 rotated starts before selection. The primary pool was rotated starts. All six factors are balanced and every combination appears once in each pool. The target in a five-engine test is 1–4 of 5 successes, not a unanimous failure. Every selected setup requires all five engine outcomes (20 setups would cost 100 runs in a fresh campaign). We never reran a simulator; the selection code reveals only the target for chosen cases from the archived native `done` labels, with labels hidden for the remaining choices. Neither yaw pool uses the other pool's outcomes. The earlier source is public and the simple risk rule was informed by the already-reported tight-opening failure mode.

Four selectors share the same 200 seeded tie orderings. Random draws without replacement; coverage chooses the point farthest from observed cases in normalized Hamming distance; risk prioritizes narrow clearance and 3 mm offset, then coverage; adaptive shares eight initial coverage tests, then alternates a local estimate based on five observed neighbors with coverage. No hyperparameter tuning or training took place. See [source manifest](input-blobs.json) and [analysis](analyze.py).

## How many disagreements did each strategy discover?

Medians over 200 seeded selection orders; each cell is count at 20 / 32 / 50 unique setups within a 64-case pool, **not policy success rates**.

| Evaluation grid | Total disagreement cases | Random | Coverage | Risk + coverage | Adaptive |
|---|---:|---:|---:|---:|---:|
| Five engines, straight | 27 | 9 / 14 / 21 | 8 / 14 / 21 | 15 / 18 / 23 | 10 / 16 / 24 |
| **Five engines, rotated (primary)** | **40** | **13 / 20 / 31** | **12 / 20 / 31** | **13 / 21 / 32** | **13 / 22 / 33** |
| Four engines, straight | 6 | 2 / 3 / 5 | 2 / 3 / 5 | 6 / 6 / 6 | 3 / 6 / 6 |
| Four engines, rotated (sensitivity) | 22 | 7 / 11 / 17 | 7 / 11 / 17 | 7 / 11 / 17 | 9 / 15 / 22 |

**Primary decision:** At 20 setups the strongest control (risk; tied on median with random, higher mean) and adaptive each find median 13/40. The adaptive selector wins 71 of 200 seeds, ties 49, and loses 80. Means are 13.43 and 13.475 respectively. At 32 setups, the medians are 22 and 21. The predeclared gate requires at least two more disagreements at 20, wins in at least 120/200 seeds, and no median loss at 32. It fails. On straight starts, the risk control finds median 15/27 vs adaptive 10/27 at 20 and wins all 200 seeds; at 50, adaptive finds median 24 vs risk 23. No method dominates every budget.

**Engine sensitivity:** With Drake left out, the rotated pool has 22 disagreements; the adaptive rule finds median 9/22 at 20 vs 7/22 for the best simple control, wins 168 seeds, ties 26, and loses six. At 32 it finds median 15 vs 11. This passes the numerical screen for that narrower definition, but the primary five-engine result did not. With straight starts in four engines, the risk rule finds all six disagreement cases at 20 in all seeds. Keep both results rather than excluding an engine to obtain a positive result.

At 20 tests, median pairwise coverage of the six binary factors is 58/60 for the risk rule vs 60/60 for adaptive in all four pools. We separately report any failed engine, unanimous failures, and coverage in [summary.json](summary.json). Some unanimous failures are intrinsically important but not counted as a disagreement. Adaptive selection is not an unbiased estimator of failure probability.

**Practical recommendation:** A narrow-clearance/offset check plus some evenly distributed starts remains a strong first screen for this setup. Revisit adaptive selection only on an independent task or calibrated real recordings, with a frozen rule and outcome and without dropping engines after seeing results. In a prospective campaign, measure the cost of testing all engines and count useful outcomes other than disagreement. Do not add an automatic recommendation to Nightbench based on this archive alone.

## Reproduce

From this directory in a checkout of Rumi Research with the original sibling `arm-transfer` study, Python 3.10+ standard library:

```sh
python -m unittest -v test_analyze
python analyze.py --out /tmp/rumi-test-selection
cmp summary.json /tmp/rumi-test-selection/summary.json
cmp seed-counts.csv /tmp/rumi-test-selection/seed-counts.csv
```

The analysis verifies Git blob hashes pinned at the original research revision, IDs, binary labels, and controls. Five unit tests check reveal budgets, identical initial coverage, controls' label independence, adaptive label sensitivity, and risk priority. Full per-seed metrics are generated as `runs.csv` (9,600 rows); [seed-counts.csv](seed-counts.csv) stores all 800 seed/pool disagreement vectors compactly, [example-sequences.json](example-sequences.json) stores one complete set of sequences, and [summary.json](summary.json) records all fixed budgets and secondary outcomes. Two local runs matched byte-for-byte for all outputs; replay took about five seconds on CPU. No physical testing or paid jobs.

## Limits and prior work

The 200 seeds are selection-order sensitivity on the same finite archived grids, not independent experiments or confidence intervals on physical robots. The held-out yaw group is disjoint but the original source has already been published; retrospective replay is not a blinded prospective trial. The candidate selector is a small heuristic, not a reimplementation of [Active Real-World Factor-Based Evaluation](https://arxiv.org/abs/2607.14439), whose authors report trial savings for a Bayesian algorithm on real robot tasks. The result does not contradict or reproduce that claim. Our engine labels differ in dynamics and scoring; no engine ranking or real-world reliability claim follows.

[Interactive comparison](https://rumirobotics.com/research/briefs/test-selection/) · [Source reading notes](../../READING.md)
