# Does a learned correction earn its place on a small arm?

Rumi Robotics · Independent CPU study · 29 December 2026

**Decision.** Keep tuned classical correction with full compensation as the default. The 70–90% schedule helped on every upward move, but a 20% weight underestimate erased the median benefit when lowering. These results cover a simulated arm carrying an attached load. We have no physical measurements or grasp data.

![Effect of weight estimate errors](weight-result.png)

[Read the interactive brief](https://rumirobotics.com/research/briefs/b601-controller/) · [Download the trial table](weights.csv) · [Reproduce the study](REPRODUCE.md)

**Quick check.** Save [recount.py](recount.py) and [weights.csv](weights.csv) in the same folder, then run `python recount.py` with Python 3.11 or newer. The script uses the standard library. It checks all 72 matched cases and recounts the six changes below.

## The final stress test

The arm carried a fixed load of 50, 100, or 150 g. One controller compensated for the full estimated weight throughout. The other started at half, then increased compensation smoothly between 70% and 90% of the commanded movement. Both used the same classical correction. We measured how far the simulated tool strayed sideways from a 160 mm vertical line.

The frozen schedule reduced drift in 59 of 72 matched cases, including all 36 lifts. The preselected rule required a median reduction of 20% in each direction at each estimate accuracy. We kept all 144 runs. Both methods held within 2 mm and 1° in every case and passed the tighter 1 mm check on the same 64 of 72 cases each.

| Weight estimate | Drift reduction lifting | Drift reduction lowering | Lowering wins | Result |
| --- | ---: | ---: | ---: | --- |
| 20% low | 23.3% | −1.4% | 5/12 | Missed |
| Correct | 30.4% | 27.3% | 8/12 | Passed |
| 20% high | 33.7% | 41.7% | 10/12 | Passed |

Underestimation added a median 0.008 mm in paired lowering drift, a small increase. The critical result was missing a useful improvement. In the 50 g lowering group alone the median changes were 3.5% worse, 1.7% worse, and 2.0% better in the table's order. Lowering 150 g with the weight underestimated caused four 1 mm hold misses per controller. Overestimation caused four other 1 mm misses per controller on lifts at the outer offsets. The largest added peak deviation after 90% travel was 0.019 mm. The broader last-30% check found three increases over 0.10 mm, the largest 0.150 mm. Time to arrival stayed the same within each pair. No method gets credit for a pickup.

See [the final test plan](WEIGHT_PLAN.md), [72 paired observations](weights_pairs.csv), and [all 144 results](weights.csv). The schedule is still of interest for lifting alone. Confirm that narrower question on a different arm model or simulator before changing any controller in practice.

## What changed the decision

1. **The corner can hide the miss.** All eight learned-policy runs reproduced the [16 December single-target table](https://github.com/LAN-GER/Rebot-PolicyIK/blob/1c2b46e8a5a3ac0631425c2a8df7ab95d74443cc/docs/pose-comparison.csv) across all 64 published fields at their reported precision. Multiple model and controller settings changed by [29 December](https://github.com/LAN-GER/Rebot-PolicyIK/tree/dfc257204f18efd5987b02f2a9dba24fd068362f). We used that later version for the squares. Only 16 of 64 reference fields matched across revisions.
2. **Classical correction sufficed.** With 24 tuning runs and 96 separate test runs, tuned damped least squares and PPO both finished 16/16 at each of two corner tolerances. Zero correction finished 12/16 at 2 mm and 9/16 at 1 mm. Identical simulated traces ran up to the first correction in each matched group. We kept the shared planner, guards, interpolation, clock, and dwell, with retries disabled. This is a new controlled comparison. Upstream's standard switch also changes execution.
3. **The largest errors came early.** In all four vertical 100 g cases with 2 mm corner tolerance the largest deviation, 2.37–3.02 mm, occurred before the first attempted correction. This exploratory observation motivated the follow-up.
4. **Gravity compensation helped during travel.** Across 24 paired square runs, a correct 100 g estimate cut median paired drift 64.7% vertically and 39.9% horizontally relative to no extra compensation. The eight zero-estimate traces matched the corresponding earlier baseline exactly. All 12 follow-up lifts passed the 3 s hold at 2 mm and 1°. Half compensation gave the straightest lifts and full compensation held closest.
5. **Late changes had a cost.** We compared four schedules over 96 runs with 50, 100, and 150 g loads and both travel directions. Waiting until the last 10% to increase from half to full exceeded our 0.10 mm allowance for extra late drift on 9 of 24 paired paths. We kept this negative result.
6. **An earlier change was more promising.** On 72 runs at four fresh offsets, the 90–100% schedule exceeded the allowance on 4 of 24 paths. The 70–90% schedule exceeded it on none. Compared with full compensation, it reduced median paired mid-travel drift 33.3% upward and 44.6% downward. Travel time was identical in each pair. The largest increase in peak lateral departure over the last 30% was 0.045 mm. The peak hold error increased by at most 0.0012 mm. All 24 earlier-schedule holds stayed within 1 mm and 1°. Two 50 g downward moves worsened by 0.010 and 0.025 mm.

![Initial timing study, before the mass stress test](timing.png)

## What the numbers mean

The 70–90% setting starts at half the estimated payload's gravity torque, increases smoothly over that fraction of commanded travel, and ends at full compensation. The baseline uses full compensation throughout. The original square score uses the worst of the four 95th percentiles of distance to the finite commanded edges, including settling. The follow-ups use the middle 80% of actual travel along each line, to separate sideways deviation from corner settling. Hold error is the maximum 3D distance from the target during all 750 samples. Reductions are medians of per-path percentage changes against the paired control. Runs at related offsets are deterministic measurements, not independent evidence about the full range of robot workloads.

The controller and simulated plant share a model family. The simulated tool site gives a separate position measurement within this model. We omitted visual meshes and used the SDK's collision hulls. Clock phases restart per motion, planning time is excluded, and real bus jitter is absent. Gravity compensation starts after a shared approach. The arm carried a rigid mass at the tool centre. No object was grasped, dropped, or released. No real robot was operated.

## Decision after the stress test

The estimated mass was identical for the two controllers in each pair. The 150 g high estimate reached 180 g in the simulation. The schedule missed the test rule only when the weight estimate was 20% low. Keep full compensation for general use in simulation. Defer the planned contact-based pickup. A narrower follow-up could examine upward motion with independent conditions, without retuning on these cases.

## How to inspect the evidence

See [reproduction instructions](REPRODUCE.md). The seven [raw trace archives](traces/) contain a total of 468 NPZ files, including the tuning set. The two JSONL files contain the 16 additional one-target reruns. Plans, scoring scripts, per-case CSV tables, and summaries are included. In the timing comparisons, 'full' is the fixed control, 'ramp' changes over 90–100%, and 'earlier' changes over 70–90%. Start with [the weight comparisons](weights_pairs.csv) or [the earlier timing results](earlier_pairs.csv). The third-party SDK and weights stay with their publishers.
