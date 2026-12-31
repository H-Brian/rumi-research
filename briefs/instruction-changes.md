# Why does the arm keep reaching after you change the instruction?

*Rumi Robotics · December 25, 2026 · LeRobot software test and simulated motion*

A robot can get the new instruction right and still send commands for the old one. In a controlled software test, timing alone changed how many old commands got through.

## An arm reaches for the wrong cube

Imagine asking a robot to pick up the red cube, then changing your mind and asking for the blue one. The arm keeps moving toward red. Do you need to collect better training examples, or is the arm finishing movements the software already accepted?

In a demonstration by the Hugging Face team, an arm often went for the nearest cube despite requests for a farther one. Its examples always favored the nearest cube. We had no trace of the commands in those trials. We wanted a way to tell two possible causes apart in a future run.

## Change one thing at a time

Robot software can prepare a whole sequence of movements at once. While the arm executes one sequence, a background process can prepare the next. We ran LeRobot’s local software with a stand-in for the AI that always followed the new instruction in the main comparison. Each command carried a number so we could tell which prediction produced it.

In each pair, the software had issued the same number of commands at the moment we switched. We changed the instruction just before the software accepted the next batch, then repeated the test with the change just after acceptance. No extra movement happened between those two points.

## One decision changed what came next

Before acceptance, the software set aside the old movement and waited for a fresh answer. No old command came through after the change in any of the 16 settings. After acceptance, both modes could continue the previous plan.

| Local mode | Old commands after acceptance |
| --- | ---: |
| Replace remaining movements when a fresh prediction arrives | 4–18 |
| Add fresh movements to the end of the queue | 16–28 |

## Why a correct answer can come too late

In a separate test we deliberately supplied a wrong answer to the new request. It had the new instruction’s label, which distinguished it from a command left over from the previous one.

We also replayed the commands on a simple line. Suppose the new target is six steps to the left, but the arm spends eight steps going right. It now needs fourteen steps to get there. Waiting in place for eight steps would leave six to go. Even a correct answer can arrive too late.

LeRobot documents the option to keep accepted movements for continuity. The counts depend on the settings we tested. We ran no physical arm or trained language model, and the test does not establish a defect.

## What a builder can check

Record when the instruction changed, when the software accepted a prediction, and which prediction produced each command. Check the first fresh answer before deciding whether to retrain.

[Study and code](../studies/instruction-changes/) · [Numbers](../studies/instruction-changes/results.json) · [Hugging Face’s cube example](https://huggingface.co/blog/lerobot/language-conditioned-policies) · [LeRobot’s guide to changing instructions](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/docs/source/inference.mdx#L435) · [All briefs](README.md)
