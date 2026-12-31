# How many old commands follow a new instruction?

**December 25, 2026 · LeRobot local CPU engines · Scripted predictions and a separate one-dimensional replay**

[Research brief](../../briefs/instruction-changes.md) · [Local decision rule](PLAN.md) · [Driver](switch.py) · [All paired results](results.json)

In 16 matched pairs, changing the instruction immediately before a pending prediction was accepted produced zero commands for the old task. Changing it just after acceptance produced 4–28 old commands. The policy always answered the new instruction correctly in the primary test. The engines correctly labeled every command we checked.

This is documented behavior. [Hugging Face describes the distinction](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/docs/source/inference.mdx#L435). In [a separate example](https://huggingface.co/blog/lerobot/language-conditioned-policies) a robot often went to the nearest cube despite a different request. Its training set favored that cube. We have no command trace for those trials. These experiments do not explain that example or demonstrate a software defect.

## What we varied

We ran LeRobot’s [local asynchronous engine](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/inference/rtc.py#L309) with its [CPU fixture](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/tests/inference/rtc_helpers.py), a mock robot that acknowledges holds, and a logical 30 Hz clock. The real background worker, invalidation, acceptance, queue, and task attribution ran locally. The scripted policy returns a direction and a call number. It ignores previous motion to isolate dispatch behavior. We checked each call number against the task the worker supplied and the engine’s dispatched task.

1. Begin moving right. Consume the first prediction down to the refill threshold and block the second prediction inside the policy.
2. With identical command history, either request left before releasing the worker or release it, wait for acceptance, and then request left. No intervening motor tick. Model responses for the first two predictions take zero simulated ticks.
3. If a hold is requested, acknowledge it and supply fresh observations. Release the first left prediction after zero or two additional control ticks from its request. Count old actions returned by the engine up to the first left command. No actuator driver or interpolation runs.

| Local mode | Predictions | Refill at | Before acceptance | After, zero tick delay | After, two ticks |
|---|---:|---:|---:|---:|---:|
| Guided replacement | 12 | 4 | 0 | 8 | 10 |
| Guided replacement | 12 | 8 | 0 | 4 | 6 |
| Guided replacement | 20 | 4 | 0 | 16 | 18 |
| Guided replacement | 20 | 8 | 0 | 12 | 14 |
| Plain append | 12 | 4 | 0 | 16 | 16 |
| Plain append | 12 | 8 | 0 | 20 | 20 |
| Plain append | 20 | 4 | 0 | 24 | 24 |
| Plain append | 20 | 8 | 0 | 28 | 28 |

All table values are command counts. Both delays gave zero old commands before acceptance. In that condition a two-tick wait still delayed the first new command. The guided mode replaces remaining actions on a fresh result. Here the old count equals the prediction length minus the refill threshold plus the new delay. With plain appending, both the unconsumed tail of the first prediction and the entire second prediction remain. [Refill logic](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/inference/execution.py#L362) · [Queue merge](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/policies/rtc/action_queue.py#L260).

**Controls.** Reversing direction preserved the counts in the 12/4/two-tick setting. An unchanged instruction caused no hold. A deliberately wrong new answer had the new task label and zero old commands. In [synchronous mode](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/inference/sync.py#L110), changing tasks between calls discarded 11 queued commands. A change inside an ongoing calculation allowed that single old result through. These are controls, excluded from the 16 pairs.

## When would the remaining time matter?

In a separate toy replay each old command moved one unit away, a wait held still, and each new command moved one unit toward a target six units away. We assumed the new direction continued. A delayed correct answer can miss a deadline even when no old command is executed.

| Schedules reaching the new target | By 12 ticks | By 24 ticks |
|---|---:|---:|
| Before acceptance, both modes | 16/16 | 16/16 |
| After acceptance, guided | 0/8 | 3/8 |
| Same guided delay spent waiting in place | 2/8 | 8/8 |
| After acceptance, append | 0/8 | 0/8 |
| Same append delay spent waiting in place | 0/8 | 2/8 |

An immediate response took six ticks. This is arithmetic on measured command sequences. The deadlines are illustrative. Neither a physical arm nor a learned policy was evaluated. Counts are specific to these lengths, thresholds, gates, and supported holds. The trials deliberately bracket the acceptance boundary and cannot estimate how often it occurs in use. No network, default-configuration, jerk, stop-distance, or safety inference follows.

## Decision and reproduction

All eight pairs in each mode exceeded the three-command threshold. Count repetitions once. Log the input change, acceptance, source task, and first fresh direction separately before assigning a cause. This addresses timing at the engine boundary, distinct from learning to switch tasks ([SwitchVLA](https://arxiv.org/abs/2506.03574)) or measuring general inference latency ([VLALagBench](https://arxiv.org/abs/2611.03103)).

From this directory, run `python3.12 check.py -v` to check the included evidence without downloads. To rebuild in a clean copy on Linux x86-64 with CPU wheels, run `sh reproduce.sh`. This retrieves the pinned Apache-2.0 [LeRobot source](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/LICENSE), checks its archive digest, uses its test helper, and compares the result with the included JSON. Keep assertions enabled. The worker uses real threads with bounded waits for synchronization. A timeout invalidates a run. The script runs every schedule twice and requires identical traces. A second process reproduced the JSON. The CPU run took about 19 seconds here, including imports, excluding setup. No third-party source, weights, or recordings are included.
