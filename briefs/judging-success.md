# Can AI tell whether a robot succeeded without watching it?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**A program matched 463 of 495 human ratings using only video length. That score looks promising until you need an answer while the robot is still moving.**

*Public SO-101 recordings*

You’ve recorded hundreds of attempts to put a ring on a peg. Which ones worked? Researchers call a program that decides whether a robot succeeded a **judge**. If it can handle the easy cases, a person can spend more time on the difficult ones.

Suppose the camera stops when the ring lands on the peg but runs until a timeout when the robot misses. A program could learn that short clips usually mean success without ever locating the ring. A robot deciding whether to stop mid-attempt has no way to know the final length of the video.

## A stopwatch did surprisingly well

We used human ratings from ArmnetBench for two tasks, putting a ring on a peg and putting eye drops in a basket. We tested each family of robot control models in turn, training on the other families.

| What the program knew | Correct out of 495 |
|---|---:|
| The most common training outcome for each task | 253 |
| How long the recording lasted | 463 |

The median ring attempt lasted about 12 seconds for a success and 25 for a failure. ArmnetBench documents trimming some recordings. Natural completion times and time limits could also explain the gap. We can’t say which mattered most or whether any existing AI uses this shortcut.

## What happens while the robot is still moving?

We trained a separate program on final pictures from two cameras. It got 68 of 84 outcomes right. On the same 84 attempts, recording length got 78 right.

We then showed the image program the videos as they unfolded. **It signaled success at least once in 39 of 42 attempts that ended in failure.** Requiring three positive readings in a row left that count unchanged. The human ratings cover only the ending. The robot could have briefly succeeded, so we cannot count those signals as 39 proven early stops.

## Would another camera or another AI help?

We compared three ways to judge the ending of 56 additional attempts. Half succeeded and half failed.

| Method | Failures accepted out of 28 | Successes rejected out of 28 |
|---|---:|---:|
| Front camera | 1 | 5 |
| Front and overhead cameras together | 2 | 7 |
| Front camera with a second AI review | 0 | 16 |

We let Hugging Face’s SmolVLM-256M veto an approval from the front camera. It caught the one mistaken approval and rejected 11 additional successes.

## Which clips deserve a human review?

One option is to send the disputed clips to a person before discarding them. In this sample that would mean **12 clips to review out of 56**, with a chance to recover 11 good examples. The second AI could only veto approvals, so those 12 clips leave out the five successes the first program rejected. We’d spot-check those initial rejections too.

## What builders can do

Compare the AI with a stopwatch and show it equally long clips. Count both good attempts lost and failures accepted. To test when a robot should stop, have people mark the moments of release and stable placement independently.

## Where the evidence ends

We replayed existing ArmnetBench recordings. The 56 additional attempts came from sessions already represented in the earlier sample. With just one wrong approval to catch, we can’t estimate how often the second AI would catch other mistakes. We did no live stopping tests. The results describe our classifiers on these two tasks.

## Studies and sources

- [Recording length and live replay](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/robot-judge-audit)
- [A second camera or a second opinion](https://github.com/H-Brian/rumi-research/tree/145245c4378c9bf682dd5e1dd0f45734435c9070/studies/camera-or-second-opinion)
- [Original ArmnetBench release](https://huggingface.co/datasets/armnet/armnetbench_v01_lerobot_so101)

[Read on the website](https://rumirobotics.com/research/briefs/judging-success/) · [All research briefs](README.md)
