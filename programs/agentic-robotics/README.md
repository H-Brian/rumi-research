# Can we trust robot code written by AI?

**January 2 · [Diagnose the failure before changing the code](../../AGENDA.md#verified-autonomous-robot-improvement)**

A robot may need a different action, another observation or a better test. In [350 public marker attempts](../../studies/marker-evaluation/), one confidence rule approved no recorded failures and still reversed a software ranking. Our next test asks whether an agent can recognize when it lacks the evidence to recommend a change.

**December 30 · [Rumi Judge](../../AGENDA.md#rumi-judge)**

Start with the physical result. Compare a generated routine and a hand-written control on the same starting scenes. Keep the measurements used to score them separate from the evidence each routine can use. Our next [Coffee test](../../AGENDA.md#check-the-pod-before-closing-the-lid) asks whether an extra camera observation catches failures. Our own bench tests are still ahead.

**December 29 · [Coffee lid study](../../studies/coffee-lid/)**

On 10 of 11 new placements that passed the simulated coffee task, the controller reported failure. Keep the controller exit, camera reading, and task outcome separate. [H-Brian’s ARISE proposal](https://github.com/YolandaXZhu/ARISE-harness/pull/1) would display disagreements without changing scores.

**December 29 · Moving-target pilot** · [Reproduce the first timing check](../../studies/observation-age/) · [Follow the verification program](../../AGENDA.md#verifying-generated-routines)

A program can execute every command correctly and still miss if its picture of the scene is old. With a 200 ms observation delay, advancing the target prediction raised the modeled total from 11 to 33 of 50. The faster correction asked for about 68% more peak acceleration. The next check is whether an independently timed view can tell when the object left the fingers. The separate shelf study below remains a proposal.

**Proposed study · December 27, 2026** · [Rumi Robotics](https://rumirobotics.com/research/agentic-robotics/) · Independent research by [H. Brian](https://github.com/H-Brian)

Imagine a gripper that drops a cube just short of a shelf. A coding agent changes the release point. On the next try the cube lands neatly. **Should you keep the change?**

The answer depends on what happens to the placements that already worked. Our agentic robotics verification program starts with the code an agent leaves behind. We want to test the old and new programs on the same unfamiliar starts and check the result independently, even if both programs report success.

## Why check the outcome separately?

In [our earlier MuJoCo shelf experiment](../../studies/completion-audit/physics/), a rule that checked only whether the gripper reopened approved **83 of 103 failed attempts**. Checking position and release cut that to 19, but also withheld approval on 5 of 57 successes. In all 19 remaining cases, a late disturbance spoiled the placement. These were deliberately staged simulations. We did not test AI-written code in that experiment.

In [our analysis of public EmbodiedBench logs](https://github.com/H-Brian/nightbench/tree/main/experiments/robot_agent_verification/command_status/), 1,217 of 1,578 simulated episodes with positive status on every command still failed the overall task. The logs distinguish command execution from task success. Those counts measure the gap between the two labels. They tell us nothing about how often an agent *claimed* success.

## The first laptop test

Use the [existing simulated shelf and gripper](../../studies/completion-audit/physics/) on a CPU. The proposed comparison needs no robot, GPU, or live model calls during replay.

1. **Save three programs.** Use a hand-written controller, an AI-written pick-and-place routine, and one revision made after reviewing a miss on separate practice cases. Save the code, prompt, model version, and edits. Give each program the same observations, movement limits, time, and retry budget.
2. **Keep the test cases unseen.** Freeze the programs and scoring rules before revealing 12 new starts. Try each start unchanged, with a small pickup offset, and with a delayed push after release. Repeat the same conditions for every program. That would give 36 matched cases and 108 simulated attempts. Set the offsets, push time on the shared clock, and force in advance. Schedule the push after the planned release. Keep the trial in the count even if the gripper misses or never lets go.
3. **Record what each program says.** Give every routine the same way to signal task completion or abstain. Count only the first explicit success signal per attempt. Record later withdrawals separately. Also log when the gripper reopens and when a simple position-and-release check passes. A completed command, a timeout, or silence does not count as a success claim.
4. **Keep watching after “done.”** Stop accepting commands and claims at a common deadline. Hold the last commands constant and keep physics running for one more second. Only the independent scorer sees this final second. Check that both fingers touched the cube as it lifted. At each of the 30 final samples, the shelf must support the cube, its entire footprint must lie inside the shelf edges, and it must be clear of the fingers and floor under the [published simulator tolerances](https://github.com/H-Brian/rumi-research/blob/7a91ae9f4cbece2b1afd79a351022bbeab54c1bc/studies/completion-audit/physics/simulate.py#L102-L131). With incomplete evidence, record **unknown**.

## What would change the decision?

- **Did the fix help?** For the same starts, show each failure that became a placement and each placement that became a failure. Compare both versions with the hand-written control. Report successful placements, time, and retries for each program. Record the model calls and cost of producing the two saved versions separately from replay time.
- **Could we trust the completion signal?** Report failed placements with a success claim both as a share of all attempts and as a share of explicit claims with known outcomes. Show the counts and mark a rate undefined when its denominator is zero. Also report how often each method spoke up, how many successful placements it missed, and how many cases remain unknown. Score the two simple checks on the same traces.
- **When do we stop?** Keep the original if the revision fixes no misses or breaks a previously successful placement. If a paired outcome is unknown, resolve the evidence gap before recommending a change. Include negative results in the report.

A clean run would justify a second test on fresh scenes. This comparison could assess these specific programs in one simulator. It could neither rank coding agents generally nor justify automatic stopping on a physical robot.

## What other teams tested

- [CodeActionBench](https://arxiv.org/abs/2609.33807) (September 2026) lets agents write, run, and revise manipulation code. The authors use fixed budgets and a hidden outcome check. They report cases where the motions completed but the task failed.
- [RoboARCade](https://arxiv.org/html/2611.08209v2) (November 2026, question 3) studies agents [choosing actions directly](https://roboarcade.org/). The authors report incorrect success claims on **24–39% of attempted subtasks** in their simulation study. That rate applies to their direct-control agents. The question here is whether a saved program and its revision work on new starts.

[Research agenda](../../AGENDA.md) · [Compare five simulators](../../studies/arm-transfer/) · [Try a placement check with saved results](../../workshops/robot-success/)
