# How can 87 successes hide 16 changed outcomes?

**25 December 2026 · Fetch and Meta-World · MuJoCo 3.3.0 · Simulation only**

[Plain-English brief](../../briefs/benchmark-deadlines.md) · [Decision rules](PLAN.md) · [Paired runs](cases.csv) · [Scores](results.json) · [Distance checks](margins.json)

In [our previous reach test](../redirection-drake/), two engines agreed, yet changing how they calculated motion moved some reaches just past the deadline. We took the question to six published tasks. Could an unchanged controller pass different trials when the simulator takes smaller steps between commands? Could moving the scoring time explain just as much?

**Only Fetch Slide met our rule for sensitivity to the physics step.** On the first 128 starts, the default and finest settings both scored 87. Eight successes became misses and eight misses became successes. On 128 new starts, one success became a miss and 24 misses became successes. Sensitivity repeated. The size of the change in the total did not.

## What changed

The robot in Fetch Slide hits a puck toward a target. Every 40 milliseconds the same trained controller reads the state and chooses another action. MuJoCo normally calculates motion 20 times in that interval. We also tried 40 and 80 calculations, keeping the same simulated duration, feedback schedule, and goal. We paired identical starts and first commands. As the paths diverge, the controller can choose different later commands. This measures the whole feedback loop.

We used the Fetch success flag at command 50, the usual episode limit. The object center must be less than 50 mm from the target. **This endpoint score is our choice.** The public model cards report mean reward. Meta-World instead counts reaching the goal at least once by command 500. The two suites share one physics engine in this test.

| Task and group | Starts | Default successes | Half step | Quarter step | Changed at half vs default | Changed at quarter vs default | Half vs quarter |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fetch Slide, first | 128 | 87 | 88 | 87 | 25 | 16 | 21 |
| Fetch Slide, confirmation | 128 | 79 | 95 | 102 | 22 | 25 | 23 |
| Fetch Push | 128 | 127 | 126 | 128 | 3 | 1 | 2 |
| Meta-World reach | 50 | 50 | 50 | 50 | 0 | 0 | 0 |
| Meta-World push | 50 | 50 | 50 | 50 | 0 | 0 | 0 |
| Meta-World pick and place | 50 | 50 | 50 | 50 | 0 | 0 | 0 |
| Meta-World drawer opening | 50 | 50 | 50 | 50 | 0 | 0 | 0 |

The default, half, and quarter steps are 2, 1, and 0.5 ms for Fetch, and 2.5, 1.25, and 0.625 ms for Meta-World. The latter uses 5, 10, or 20 calculations per 12.5 ms command. The integrator stayed fixed.

![Each square is one matched Fetch Slide start. At a quarter step the first set lost eight and gained eight. The next set lost one and gained 24.](starts.svg)

### How we decided

We wrote [the plan](PLAN.md) locally before scoring. The [plan digest](plan.sha256) identifies the files. It provides no independent timestamp. We required at least 10% of starts to switch verdicts at half step and at least 10% at quarter step, each compared with default. The two sets of changed cases could differ. We tested qualifying tasks again on new starts and required the same rule to pass. The thresholds are practical screens. They supply no statistical guarantee.

Changing from 2 to 0.5 ms flipped 12.5% and 19.5% in Slide. The net changes were 0 and +18.0 percentage points. Changing from 2 to 1 ms lost 12 and gained 13 in the first set, then lost 3 and gained 19 in the second. Even the two finer settings disagreed often. We have no evidence of convergence or which setting is closer to a real puck.

For readers checking seed dependence, the successive 64-start blocks had 7, 9, 13, and 12 changed outcomes at a quarter step. At a half step they had 14, 11, 13, and 9. The decision unit was a batch of 128. One start in each Slide batch was initially inside the target. Excluding it leaves the changed counts intact.

**How close were the calls?** We defined a [secondary check](MARGINS.md) after the first Slide result and before reading confirmation. For the 16 and 25 changes at a quarter step, both endpoints were more than 1 mm from the decision boundary in 16 and 21 cases. Both were at least 10 mm away in 10 and 12 cases. Among the changed cases the median absolute change in distance to the goal was 71.3 and 40.5 mm. This measures the change in how far the puck was from the goal.

## What the deadline explains

We rescored identical default histories. A one-command shift needed to change at least 5% of cases to qualify. Ending 10% earlier needed to change at least 10%. None of the six tasks met either rule. The counts below are paired changes from the primary verdict.

| Task | One earlier | One later | 10% earlier | Halfway through | Ever by the limit | At the limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Slide, first | 0 | 1 | 1 | 23 | 102/128 | 87/128 |
| Slide, confirmation | 2 | 0 | 6 | 25 | 105/128 | 79/128 |
| Fetch Push | 0 | 0 | 0 | 1 | 127/128 | 127/128 |
| Meta-World push | 0 | — | 0 | 0 | 50/50 | 20/50 |
| Each other Meta-World task | 0 | — | 0 | 0 | 50/50 | 50/50 |

For Fetch we used commands 25, 45, 49, 50, 51, and 55. For Meta-World we checked any success through 250, 450, 499, or 500. The halfway comparison is descriptive. Requiring the object to be there at the end asks a different question from ever reaching the target. For example, we kept running the Meta-World push script after success to obtain that 20/50 endpoint. Standard evaluation would have stopped at the first success.

### What the original reward measures

We summed the dense rewards, each equal to the negative distance in meters, over 50 commands. Higher is better. In the second Slide batch the default and finest settings had almost identical mean returns despite a 23-success gap at the end. This audit cannot establish a change to any published score or ranking.

| Mean return through command 50 | Default | Half step | Quarter step |
| --- | ---: | ---: | ---: |
| Slide, first | −6.37358 | −6.08311 | −7.00346 |
| Slide, confirmation | −6.43939 | −5.97483 | −6.43864 |
| Push | −1.91566 | −2.01077 | −1.80146 |

## Reproduce and inspect

From this directory, run the offline checks with Python 3.12. These need only the standard library.

```sh
sha256sum -c plan.sha256 driver.sha256 margins.sha256 extras.sha256
python3.12 -S check.py -v
python3.12 -S verify_extra.py
```

For a full CPU rerun, use `sh reproduce.sh` from a clean copy on Linux x86-64 with Python 3.12, venv, and access to the public package indexes and Hugging Face. The script installs [the pinned dependencies](requirements.txt), checks both downloaded models, runs up to six workers, selects the follow-up using the fixed rule, verifies default replays, and compares regenerated files byte for byte. CPU and library differences can change floating point paths. The first six tasks took about 193 seconds together here. Slide confirmation took about 95 seconds. These times exclude setup, scoring, and verification.

- [run.py](run.py) uses Gymnasium-Robotics 1.4.3 and Gymnasium 1.2.1. Fetch seeds are 42000–42127 and 52000–52127. We used kuds’ two MIT-licensed TQC checkpoints with SB3-Contrib 2.7.0 in deterministic CPU mode. [Model revisions and SHA-256](models.json) pin the two archives. We loaded only the policy tensors into the supplied architecture, then checked actions 1 and 50 with a second forward calculation. We checked the object coordinates against joint position, distance against reward, and the flag against the threshold.
- For Meta-World 3.1.2 we used all 50 MT1 training goals per selected task with seed 8123 and its built-in scripted policies. We checked the supplied object-to-target distance against the success flag using the task tolerances of 50, 50, 70, and 30 mm in table order. These runs have little room to improve and cannot tell us how a learned policy would behave there.
- We reset with native settings before each branch. A hash covers the MuJoCo integration state, body and site positions, initial observation, and first action. We checked simulated duration and simulator warnings. There were 584 matched starts and 1,752 measured trajectories. We separately replayed all 584 native cases in fresh worker processes. Fetch used its unextended 50-command limit and matched the saved flags, starting hash, rounded return, and endpoint distance. Meta-World matched through first success. Replays add no new starts.
- [cases.csv](cases.csv) has one row per start and setting. Batch 0 is the initial test and 1 is confirmation. Add the zero-based case number to the Fetch seed base, or use it as the Meta-World task index. The multiplier 1, 2, or 4 divides the physics step. Bit zero in the hexadecimal history records command one. The last three columns are Fetch-only. [score.py](score.py) computes totals and changes in both directions. In [results.json](results.json), `success_by_cutoff` means at that command for Fetch and by that command for Meta-World. [verify_extra.py](verify_extra.py) checks the [distance analysis](margins.py) and each plotted start independently from the saved distances.

## Sources and decision

[Fetch Slide](https://robotics.farama.org/envs/fetch/slide/) · [Fetch Push](https://robotics.farama.org/envs/fetch/push/) · [Success calculation](https://github.com/Farama-Foundation/Gymnasium-Robotics/blob/054fb72466c4cbcd3478be7d169c4bfb021f5342/gymnasium_robotics/envs/fetch/fetch_env.py#L168-L170) · [Slide model](https://huggingface.co/kuds/fetch-slide-dense-tqc/tree/ff1a079e38f2ba11846d4740f40afd5c5ab8bb91) · [Push model](https://huggingface.co/kuds/fetch-push-dense-tqc/tree/8b07abad51b22476c62061cf4ed9cc68b0d8e8e9) · [Meta-World paper](https://proceedings.mlr.press/v100/yu20a.html) · [Evaluation](https://github.com/Farama-Foundation/Metaworld/blob/b9839f6210b68c38feb2ad92df33f8fd7c38d689/metaworld/evaluation.py#L47-L85) · [Scripted policies](https://github.com/Farama-Foundation/Metaworld/blob/b9839f6210b68c38feb2ad92df33f8fd7c38d689/metaworld/policies/__init__.py)

[Earlier work on MuJoCo settings for assembly](https://doi.org/10.1016/j.procir.2023.03.149) motivates checking numerical choices. This small test uses one learned controller per Fetch task, scripted examples in Meta-World, and exact state inputs. It cannot isolate contact physics from subsequent feedback or establish an engine defect. No physical robot was tested.

**Decision.** Save the starts, command rate, scoring rule, and physics step. Report both lost and gained successes when changing settings. Stop this screen here. For a stronger claim, repeat Slide with an independently trained controller and compare matched physical trajectories before choosing a setting for real use.
