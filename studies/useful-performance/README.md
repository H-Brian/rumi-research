# How much practice clears a useful target?

Given six possible practice plans, a simple rule selected the same four evenly spaced demonstrations a builder could have chosen at the start. **That plan recorded 472 successful lifts in 480 check starts.** The search inspected four plans before stopping at a 95% target. Testing just the fixed plan would have required a quarter as many development outcomes.

This is a retrospective CPU replay of Rumi’s [camera-guided cube simulation](../camera-practice/). We reused its recordings of outcomes. We ran no new robot trials and used no AI agent. The original scores were public before this analysis. The check sets are separate from the sets used by the rule, but the analysts knew the full-study result.

## A fast comparison

We began with eight demonstrations. The rule tests the original plan, then three plans that add four motions, then two that add eight. It selects the most lifts in the first batch that reaches the target. The search stops if none qualifies. The [design note](PLAN.md) gives the limits and tie rule.

| Target | Selected addition | Extra collection motion per set | Lifts on check starts | Check sets reaching target | Development outcomes inspected |
|---|---|---:|---:|---:|---:|
| 90% | None | 0 s | 434/480 | 8/12 | 480 |
| **95%** | **Four evenly spaced** | **18.08 s** | **472/480** | **12/12** | **1,920** |
| 98% | Four evenly spaced | 18.08 s | 472/480 | 5/12 | 1,920 |
| 99% | No plan qualified | — | — | — | 2,880 |

The rule compares the first 12 starter sets with 40 test placements each. It freezes each choice before scoring the other 12 sets. Each starter set represents a different initial practice history. All methods face the same placements within a set. A lift requires a simulated pinch and more than 5 cm of height gain at the same step. A sustained hold would be a different test.

**The average can hide a shortfall.** At 98%, only five check sets passed individually, although the pooled result was 98.3%. With 40 attempts per set, even one miss makes the rate 97.5%. These cutoffs describe the observations. They do not establish the robot’s underlying reliability. At 99%, even the best development count of 474/480 fell short of the required 476.

**The search has a cost.** At 95%, four random additions also reached the target in development (456/480), but the even plan scored higher (472/480). A single fixed plan would require only 480 development outcomes for the same check of its eligibility. The search read 1,920. Those are logged outcomes, with repeated starts across plans. We have no measured savings in elapsed time.

Each demonstration or probe occupies 226 simulated steps of 0.02 seconds. We count the extra motions of the selected plan per training set, including probes. The recorded logs already exist. Those 18.08 seconds exclude the starting eight demonstrations, other plans, evaluation, reset time, training, computation, and human work.

## Reproduce the decisions

Use Python 3.9 or newer from this folder in a checkout of the repository. No third-party packages, network, or robot are required. The input is the adjacent [per-start log at the original revision](https://github.com/H-Brian/rumi-research/blob/1576ea96e1616993626d947a7a8b805604825caa/studies/camera-practice/trials.csv). The replay checks its SHA-256 digest.

```sh
python replay.py > check.json
python verify.py check.json
python -m unittest -v test_replay
```

[Results](results.json) include every count considered by the search. The [checker](verify.py) separately enumerates all costs and counts misses by block. It can catch a reporting error. It cannot validate the simulator or replace an independent physical study.

## Next experiment · time to useful performance

1. Define a useful job with the builder. Set minimum completion and jobs per hour, maximum interventions and cost per completed job, a fixed evaluation schedule, and a stopping budget. Decide how to handle uncertainty and failures before the first run.
2. Compare a fixed four-example plan, this rule, and a constrained AI agent proposing practice changes. Give each the same starting data, action choices, simulator access, time, and spending limits. Log proposals, rejected changes, failed runs, inference, and verification. Keep control software, scoring code, and final evaluation data outside the agent’s write access.
3. Start the clock when the team receives the starting data. Run through collection, resets, training, selection, and evaluation. Report elapsed time to the first qualifying checkpoint, operator minutes, compute, and API charges separately. Preserve every run that misses the deadline. Repeat with fresh starting sets.
4. Freeze each selected version and use a separate evaluator on fresh layouts. Count accepted jobs per operating hour and per dollar, including interventions and retries. Report how often the chosen version misses the target here. Require supervised physical confirmation before making a hardware claim.
