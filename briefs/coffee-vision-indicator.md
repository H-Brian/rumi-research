# Can the robot see that a button press worked?

[Rumi Robotics](https://rumirobotics.com/) · December 25, 2026

The earlier coffee study found joint motion alone could not reliably tell whether the robot completed a task. So we looked beyond the arm: does the object it interacts with visibly change?

We reviewed camera recordings of 33 attempts at the right coffee machine's blue button, using five examples to choose a tiny color check and keeping 28 attempts from twelve other runs for comparison. The machine had a pale indicator patch that developed a red halo during some presses. We fixed the camera region and required a new color transition, rather than deciding from robot position or assuming a light already on meant success.

| After 3 seconds | Successful attempts approved / 11 | Failed attempts approved / 16 |
|---|---:|---:|
| Task alone | 0 | 0 |
| Task and joint motion | 5 | 2 |
| Right target indicator | 6 | 0 |

After four seconds the camera rule approved 10 of 11 successes and none of 16 failures. It also approved the one **unstable** attempt. The last successful lamp transition was confirmed at 5.57 seconds. A two-second detector would not have confirmed any held-out attempt. "Not yet confirmed" is not "failed."

Masked visual review and the simple color detector agreed in all 28 held-out clips about whether the light transition appeared. That is agreement on the same recorded video, not an independently instrumented button test. As a negative control, watching the wrong machine's light without requiring a new transition would have approved 11 of 16 failed attempts.

## Why this matters

A zero-cost CPU color check can sometimes provide better evidence about the world than a richer model of arm motion. For a hobbyist, consider giving the robot a way to observe what happened to the object, rather than asking it to infer success from its own movements.

The light does not guarantee that the episode was stable, the switch actually actuated according to an independent sensor, or coffee was dispensed. We don't know why the operator marked the unstable attempt as such. Different camera positions, room lighting, and already-on target indicators remain untested. The footage was operator-ended and labels from the publisher, not Rumi's own physical trial. None of this justifies automatic stopping.

Next, use independently timed contact or switch evidence with different camera positions, deliberate near misses, and already-lit controls, and report missed, false, and unresolved approvals at a fixed horizon. The source only has 18 failures, below our required 20 independently confirmed failures.

[Technical results and reproducible code](../studies/coffee-vision-indicator/) · [Original pinned dataset](https://huggingface.co/datasets/nevertmr/so101_coffee_rollouts/tree/eaf2d303f4958aa87fdd1ba81cca07bcf4d7296d)
