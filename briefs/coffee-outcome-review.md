# Can a small robot tell that it made a mistake?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 25, 2026

Imagine an affordable robot pressing the button on a coffee machine. It may reach the right spot but fail to turn the machine on. A joint encoder can tell where the robot moved. Can it tell whether the job worked?

We used 184 published SO-101 attempts, including retries, from 15 coffee-making runs. We trained a tiny CPU-only classifier on the first two seconds of joint observations and commands. Each entire run was held out in turn. The outcome labels were assigned by the dataset publisher; we did not independently observe button actuation or perform physical trials.

## Better ranking did not mean reliable approval

A task-only baseline approved 6 of 31 failed attempts and 36 of 149 successes at a fixed review cutoff. Adding telemetry approved 11 failed attempts and 92 successes. The failure ranking improved, but incorrect approvals increased. At a fixed budget of two recordings to inspect per run, the simple task-and-order queue found 18 failures, compared with 16 using task and motion. That is a useful negative result: keep the new check experimental. The cutoff is for offline review, not automatic stopping.

## Watch the label history

For two recordings, the raw and converted episode summaries say success while the published merged label says failure. The original run logs include later `label_review` events changing them to failure. This is evidence of different label versions, not an accusation of incorrect final labels. Seven episode-end references also need more than an ID to join safely. Matching task, cycle, frame count, and recorded end timestamp resolved all 184 retained records.

## An easy way to cheat accidentally

The operator retried failed steps. Looking ahead at the next retained step found 28 of 31 failures without examining the robot. The end-button event was present after all 31 failures, as well as 38 successes. Neither is independent physical outcome evidence and neither belongs in an evaluator that must decide while the robot is moving.

## What builders can do

Use fixed observation windows, hold out entire recording sessions, and keep the label history. Compare with a simple task-only baseline and measure failed attempts approved, successful attempts missed, and unknowns. For the coffee button, add an independently timed view of actual actuation, not the operator's recording-end event. Keep automatic stopping off.

[Full study, reproducible code, input pins and derived results](../studies/coffee-outcome-review/) · [Research agenda](../AGENDA.md) · [Source dataset](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/tree/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d)
