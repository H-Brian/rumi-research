# Did the robot improve, or did the score change?

Rumi Robotics · January 2, 2027 · [Read the study](https://rumirobotics.com/research/robot-progress/) · [Aggregate data](totals.json)

**The number of successes per recorded minute rose 21.4% when we changed where the recordings ended. The robot still completed the same 151 jobs.** We found two ways the numbers could improve without the robot doing anything differently.

## What changed in 350 existing recordings?

We revisited the [marker insertion study](../marker-evaluation/) using the publisher’s outcome for each attempt. The two comparisons below change one thing at a time.

| What we changed | Original | After the change |
|---|---:|---:|
| Keep only attempts with a usable sensor reading at the original stop | 151 of 350 succeeded (43.1%) | 150 of 273 succeeded (54.9%) |
| Keep all attempts but stop the clock at the reviewed endpoint | 0.945 successes per recorded minute | 1.147 successes per recorded minute |

The filter dropped **76 failures or timeouts and one success**. The clock comparison kept all 350 attempts, but review shortened the total duration from 143,873 to 118,508 frame intervals. Failures and timeouts accounted for **94.2%** of the removed time. We counted one interval per frame through each stop at 15 frames per second. Actual downtime between jobs is unknown.

The source recordings come from [Mulligan R2](https://huggingface.co/datasets/mulligan/real-marker-d2-r02-eval/tree/d06a4aa79829308e5f2eef2b46f4461d44bc20a0) sessions b01 and b03 and [R3](https://huggingface.co/datasets/mulligan/real-marker-d2-r03-eval/tree/d0eded30bc32d1771f6884ef56342f397d98801c) session b01. The [release manifest](https://github.com/ankile/mulligan/blob/8634d36adcba1f374e0a59f0474a6dfe6b503dd1/arena/data/release.json) identifies the attempts. No new physical trials were run.

## What changed in simulation?

- **Choosing software by the camera’s score backfired.** On 1,536 matched starts, the simulated camera approved 519 placements before a software change and 1,087 after. The simulator counted 948 placements on target before and 851 after. The change fixed 241 misses but spoiled 338 good placements. When the camera was offset, aiming for its apparent target could move the object away from the target set by the simulator.
- **Two views could share one mistake.** In a separate test, comparing views flagged 455 of 456 shifts affecting only one view. When both moved together, the same check flagged zero of 466. We deliberately introduced these errors. Their frequency in real work is unknown.
- **The same weak grip had two possible causes.** When the only possibilities were a mechanical fault or a software change, testing the old software helped identify the cause in 124 of 128 cases. In a separate, broader test on 320 cases, an automatic system chose what to check. It made seven wrong calls versus five for a fixed check, while leaving fewer cases undecided (61 versus 179). When we deliberately combined both faults, it got 38 of 64 wrong and withheld the other 26 answers.
- **Extra checks took time.** On the same 4,608 simulated jobs, checking every fourth job yielded 3,047 acceptable placements in 57,899 seconds. Checking every job yielded 3,135 in 63,065 seconds. That’s **88 more good placements but 10.5 fewer per hour**. We counted placements within 6 mm and assumed six seconds per job, five per retry, two per check and 12 per rejection. These times are illustrative.
- **A pass could be temporary.** Of 80 simulated workstations, 66 met both quality and speed targets on two fresh batches of 20 jobs each within eight rounds. Of those 66, **15 failed the next batch** with unchanged settings. Short batches can give different results even when the software stays the same.

## Why a small pilot can miss a real difference

Imagine two programs succeeding on 99.4% and 99.7% of jobs. Suppose both fail together on 0.15% of starts. They would disagree on just 0.6% of starts. With 24 independent matched starts, there is an **86.6% chance of no disagreement at all**. These are example probabilities. A tie on a short test tells us little about rare failures.

In our example, 5,700 pairs was the first sample size we tested that gave a fixed comparison at least an 80% chance of picking the better program. We tried sample sizes in steps of 100 and limited the chance of falsely choosing a winner in a tie to 5%. A test with planned opportunities to stop early matched or improved both the chance of choosing correctly and the false alarm rate. It averaged **4,848 pairs with the assumed gain, but 5,783 with a true tie**, with a maximum of 5,800. Both designs depend on accurate labels and independent starts.

## Check the arithmetic

From the repository root, run the following with Python 3.9 or newer.

```sh
python3 studies/robot-progress/verify.py
```

The [checker](verify.py) uses only the standard library and the published totals. It calculates coverage, time ratios, changes in completed jobs and the probability example. It cannot independently verify the original labels or rerun the simulations.

**For your next test**, keep every assigned attempt, record when the robot is ready for the next job, and check the result against a reference that can stay fixed if the camera moves.
