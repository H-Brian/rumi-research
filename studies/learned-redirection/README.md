# The first movement after a correction can mislead

**December 25, 2026 · Learned motor control in MuJoCo · No physical trials**

[Plain-English brief](../../briefs/learned-redirection.md) · [Local plan](PLAN.md) · [Results by seed](results.json) · [All pairs](pairs.csv) · [Example trace](example.json)

We trained a small neural controller to reach either of two targets. In **192 of 192 immediate switches**, the simulated fingertip moved farther from the new target over the first 20 ms. Every dispatched command already belonged to the new request. Keep the first command unchanged and set joint speeds to zero in a copy of the simulator, and all 192 moved toward the target instead. Initial motion alone was enough to reverse the sign of this measurement.

**Both advance rules failed.** Eight old commands delayed some reaches, but the loss at 640 ms fell short of our criterion in one of three training runs. At 960 ms both switch orders reached the goal in all cases. Training on requests for the nearer target alone also did not produce the predicted drop in useful responses.

![Distance to the new target in the first paired simulation](distance.svg)

*First layout, red to blue, initialization 17. At 160 ms the fingertip was 90 mm from blue with immediate replacement and 185 mm away with eight old commands. The chart shows one pair. [Rebuild from the trace](figure.py).*

## What changed from the scripted test?

[Our first study](../instruction-changes/) labeled commands from a stand-in policy. Here a network predicts both motor inputs for all 12 steps. Its own movements change what it sees at the next prediction. We kept the actual LeRobot replacement queue, adding physics, an explicit instruction comparison from the same moving state, and an independent outcome based on fingertip geometry. The clock and batch boundaries are controlled.

| Training requests | Initialization | Early by 640 ms | Late by 640 ms | Early advantage | Both by 960 ms |
|---|---:|---:|---:|---:|---:|
| Either target | 17 | 64/64 | 54/64 | 15.6 points | 64/64 |
| Either target | 29 | 64/64 | 59/64 | **7.8 points** | 64/64 |
| Either target | 43 | 64/64 | 53/64 | 17.2 points | 64/64 |
| Nearer only | 17 | 64/64 | 57/64 | 10.9 points | 64/64 |
| Nearer only | 29 | 64/64 | 57/64 | 10.9 points | 64/64 |
| Nearer only | 43 | 64/64 | 60/64 | 6.3 points | 64/64 |

**Unit of comparison.** Each training condition reuses 32 held-out layouts, both switch directions, and three network initializations. That gives 192 pairs per condition, plus 192 unchanged controls. The two conditions together required 1,152 simulated runs. These are repeated measurements on 32 layouts. The 26 early-only reaches at 640 ms for the main policy occurred in 11 layouts. No late-only reach occurred at that deadline. All unchanged runs reached their original goals by 640 ms.

**Decision rule.** We required an advantage of at least 15 percentage points for every initialization of the main network, along with checks on the controls, origin of commands, and responses to both instructions. The pooled gap was 26/192 or 13.5 points. The median paired delay was 9 ticks (180 ms), including 8 ticks spent on old commands. The median describes this timing choice. The deadline is a test condition, not an operating specification.

**Equal time on the new request.** At 24 fresh commands, the main network reached in 183/192 early and 166/192 late cases. The late arm had moved for eight extra ticks before its first fresh command. The comparison changes its initial physical state as well as the elapsed time.

## What counts as a helpful response?

At the first fresh prediction, replay eight actions for the new request. Clone that exact pose and speed and ask the same network for the old target instead. The new answer must bring the fingertip at least 5 mm closer to the new target than its starting distance and at least 5 mm closer than the old answer does. This checks measurable behavior over 160 ms. The first sample alone can give the opposite impression.

| Main controller, immediate replacement | Median change in distance |
|---|---:|
| First 20 ms with existing speed | +2.43 mm |
| Same controls for 20 ms from rest | −3.24 mm |
| First 160 ms with existing speed | −55.35 mm |

Both training conditions passed the response check on both branches of every pair. We had required a drop of at least 20 percentage points at the early change under nearer-only training for each initialization. The drop was zero. The simpler, structured input makes it possible to learn the color mapping even with biased examples. These data do not establish what a camera-based policy learns. We observed no naturally wrong fresh response under this definition, so this study cannot estimate how reliably a diagnostic would spot one.

## Reproduction and scope

- [arm.py](arm.py) uses the [Gymnasium Reacher](https://gymnasium.farama.org/environments/mujoco/reacher/) arm XML (Gymnasium 1.4.0, MIT, digest checked) and [MuJoCo 3.4.0](https://mujoco.readthedocs.io/en/3.4.0/overview.html) (Apache-2.0). We replace the task with two virtual target coordinates and score against the fingertip. The original target body plays no role. This is a task adaptation. Success means three consecutive samples within 15 mm after the switch, with two 10 ms physics steps per command.
- For training, sample 16,384 states with two reachable goals and random joint speeds. A proportional and derivative controller supplies 12 simulated steps per state. Use the same states and goal pairs for both training conditions. Assign either color randomly or the closer one by fingertip distance. The network gets the measured angles, velocities, both XY positions, and one of two request tokens. It learns 24 continuous control values using three 96-unit hidden layers, 40 epochs, and mean squared error. No expert or inverse kinematics chooses the target during testing. The test set starts at rest with goals on opposite sides in shoulder angle and randomized color order. This design favors reversals.
- [run.py](run.py) uses the [LeRobot worker](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/inference/rtc.py#L309) and [test fixture](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/tests/inference/rtc_helpers.py) (Apache-2.0). The fixture provides synchronization and a mock hold acknowledgment. The network ignores previous predictions and uses only the current observation and request. We exercise queue replacement, without model-side blending. At a logical 50 Hz the worker requests another 12 commands with four remaining. At tick eight the new instruction arrives immediately before or after acceptance of the second prediction. No motor tick, processing delay, or physical hold time separates those events. Every dispatched control is checked against the predicted vector, capture tick, and source task. An unchanged request supplies the control.
- In [pairs.csv](pairs.csv), initial 0 means red and 1 means blue. Each row contains both branches and the unchanged control. Reach ticks count from the switch and include the third qualifying sample. Off-task counts cover all 48 subsequent ticks. Distances are in millimeters. Start, first, and rest refer to the first fresh prediction, after any old commands. New8 and old8 are distances to the new goal under each request at the same initial state. In [example.json](example.json), each request lists the capture tick, task, and acceptance flag. Each movement lists the one-based request number, color index, two motor values, and fingertip XY in meters. Acceptance occurs at capture time on this controlled clock.
- Run `python3.12 check.py -v` here for seven offline evidence checks. For full retraining and replay, run `sh reproduce.sh` in a clean copy on Linux x86-64. The script downloads pinned dependencies and LeRobot source, checks the plan and driver digests, retrains the six networks with three CPU workers, and compares the output files. A full local repeat took about 89 seconds excluding setup. Different CPU kernels can change floating point output. [replay.py](replay.py) independently checks all 168 sample positions in the example from rounded commands without using the queue or the policy. No third-party weights or recordings are included.

[SwitchVLA](https://arxiv.org/abs/2506.03574) studies switching skills and [VLALagBench](https://arxiv.org/abs/2611.03103) studies latency. Here the question is what a particular movement can establish about command origin. This result cannot diagnose [Hugging Face’s robot demonstrations](https://huggingface.co/blog/lerobot/language-conditioned-policies), estimate real switch frequency, or establish a safe pause. Record the instruction, prediction acceptance, command source, and joint speed before assigning blame. The [second simulator check](../redirection-drake/) matched every reach time in Drake and found that numerical settings could change the decision at 640 ms.
