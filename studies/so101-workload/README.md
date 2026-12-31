# Which policy would you test for your workload?

**GR00T N1.7 finished 103 of 125 jobs. π0.5 finished 97. For stacking cubes, π0.5 finished 21 of 25 and GR00T finished 17.** A builder choosing the overall leader could overlook the stronger result on their own task.

Rumi Robotics · December 31, 2026 · Reanalysis of 625 physical SO-101 trials recorded and scored by RoboColosseum. Rumi did no hardware runs or independent video scoring here.

## Five jobs on one arm

[Nguyen et al., Table 2](https://arxiv.org/html/2611.02497v1#S4.T2) reports the Fine-tune Track. Each policy family received the same 100 demonstrations for each task. We counted full completions from the [released scores](https://huggingface.co/datasets/RoboColosseum/RoboColosseum-25K/blob/92ce78c1e34068547a8a7759736671081373316b/fine-tune/so101-finetuning-rollouts/results.csv). Each of the 25 cells has 25 attempts. The suite averages give each task equal weight.

| Job | GR00T N1.7 | π0.5 | MolmoAct2 | G0.5 | LingBot-VLA v2 |
|---|---:|---:|---:|---:|---:|
| Stack bowls | **24** | 23 | 21 | 9 | 10 |
| Remove screwdriver | 20 | **21** | 10 | 13 | 13 |
| Stand bottle upright | **24** | 20 | 20 | 9 | 16 |
| Stack cubes | 17 | **21** | 13 | 4 | 0 |
| Cube and drawer | **18** | 12 | 10 | 15 | 7 |
| Completed / 125 | **103** | 97 | 74 | 50 | 46 |
| Full completion | **82.4%** | 77.6% | 59.2% | 40.0% | 36.8% |
| Mean progress | **89.0%** | 85.4% | 71.8% | 58.8% | 55.2% |

Full completion requires a score of 4. Progress is the mean score divided by 4, including partial credit. On the drawer task, π0.5 averaged 64% progress and G0.5 averaged 63%. Yet G0.5 completed three more jobs. Which measure matters depends on whether someone can use the unfinished work.

## How often does the order change?

For each of the ten policy pairs, compare their completion counts on each of the five jobs against three alternatives. A tie in either measure counts once as a tie. A reversal requires opposite strict leads.

| Compare each task's completion order with… | Same order | Reversed | Tied |
|---|---:|---:|---:|
| Completion across all five tasks | 40 | 8 | 2 |
| Completion across the **other four** tasks | 37 | 9 | 4 |
| Partial-credit progress on the same task | 45 | 2 | 3 |

The five-task total includes the job being checked, which can favor agreement. The second row removes that overlap. Five of the ten pairs switched leaders somewhere across the five tasks. The 50 comparisons reuse trials and the tasks were selected by the benchmark. These counts describe this release. They do not estimate a general probability of choosing incorrectly.

## What would change the decision?

Suppose a shop does just two jobs, stacking cubes and handling the drawer. Let **x** be the share of attempts spent stacking, from 0 to 1. Assume each completed job has equal value and the observed task rates carry over. The policies here use distinct task-specific checkpoints. Switching between them could have a cost.

- GR00T completion = 0.68 × x + 0.72 × (1 − x).
- π0.5 completion = 0.84 × x + 0.48 × (1 − x).

At **60% stacking**, both give **69.6%**. At 80% stacking the estimates are 68.8% and 76.8%, respectively. We chose these two tasks after seeing the results to illustrate a crossover.

**The crossover is uncertain.** One trial moves a cell by four percentage points. Change any one of those four completion counts by one in either direction and solve again. The crossover ranges from 54.5% to 66.7%. This sensitivity check measures how one outcome affects the calculation. Sampling variation and differences across sites could have much larger effects.

**How much slower could the leader be?** With the original five jobs equally represented, GR00T and π0.5 would finish the same number of jobs per hour if GR00T took 103/97 times as long per attempt, about 6.2% longer. The same ratio applies separately to average cost per attempt for jobs per dollar. Divide the success fraction by average elapsed time or cost, including failures, resets, and assistance. No actual cycle times, intervention counts, costs, or staffing levels are inferred. The recording date and video duration cannot establish the time until the station is ready for another job.

For a local test, fix the job mix and scoring rule first. Randomize the policy order on fresh matched layouts. Record the entire cycle, every failed job, assistance, and setup time. Check the holdout results before switching. This benchmark compares fine-tuned policies under one protocol. It cannot settle how frontier agents compare in the separate Open Track or how soon any system becomes economical to deploy.

## Reproduce

Python 3.10+ with the standard library. From this directory, run

```sh
python audit.py
python -B -m unittest -v test_audit.py
```

The first command fetches only the source CSV, checks its SHA-256, requires runs 1–25 exactly once per task and policy, checks scores, and rewrites the three files below. To use a local copy, run `python audit.py /path/to/results.csv`. Tests compare every published SO-101 progress and completion percentage to Table 2, including the five policy averages.

- [Standings](standings.csv) shows completion and progress with tied ranks. Policy IDs use the source spelling.
- [All 50 comparisons](comparisons.csv) gives signed differences, policy A minus policy B. Run numbers do not imply matched starting scenes.
- [Workload estimates](mix.csv) gives one row per percentage point of stacking. The last column gives the GR00T-to-π0.5 average time or cost ratio that equalizes output per hour or dollar for that mix.

[Source and limitations](https://huggingface.co/datasets/RoboColosseum/RoboColosseum-25K/tree/92ce78c1e34068547a8a7759736671081373316b) · RoboColosseum-25K, Fine-tune SO-101 · Apache 2.0. The source uses `stack_white_bowls` and `screwdriver_box_to_table` for the first two tasks. Scores depend on evaluator judgments. We used the released task, policy, run, and score columns only.

Source SHA-256 `c2599abc47527996b2d4f0d9c58d72d82edd1408c5c54908d81c4f4f5782e6b5`
