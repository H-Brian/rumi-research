# Did the robot finish, or did it just open its gripper?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 25, 2026

Imagine a small arm picking up a block and lowering it onto a shelf. It opens its fingers. The block could be in the right place, outside the shelf, still caught in the gripper, or about to fall.

**The signal that the gripper reopened is not an outcome.** In our controlled MuJoCo test, reopening approved 83 of 103 engineered unsuccessful attempts. Requiring five samples of the right pose and reopened gripper cut that to 19, while withholding five of 57 successful attempts. Low recorded motion did not improve those counts.

## Keep the outcome provisional

All 19 remaining incorrect approvals came from a later physical disturbance. An exploratory ongoing check revoked all 19 before the planned decision cutoff. It still approved 52 of 57 successes and none of the 103 failures at that cutoff. This is not a real-world error rate or a guarantee of safe stopping: the cases were controlled, the cutoff known, and another disturbance could come later.

## Even the final picture can miss the task

In a separate public collection of virtual Panda attempts from Exylos, 16 of 20 publisher-labeled failures reopened the gripper. In a small picture-only review, three failed attempts visibly deposited something in the container; the publisher marked two as wrong-object and one as a drop from height. A successful-looking final image may not meet the intended object or release requirement.

## Look at the success definition too

We replayed ManiSkill upright peg placement. All 83,200 lift frame flags match the published success calculation, but 727 of 2,008 terminal-positive recordings exceed a direct 4.58° vertical-alignment tolerance. The original code checks an Euler angle; the alternative checks the actual long axis. These are two different ways to define success. The two controller recordings share most starting seeds. No physical trials or proof of policy score improvement.

## What to do on a low-cost arm

Keep the raw recording and the time at which success is first declared. Check independently that the intended object was lifted, released acceptably, occupies the destination, and remains there. If release or identity is unclear, report unknown. Keep automatic stopping disabled until a fresh, independently annotated test measures both wrong approvals and missed completions.

[Full study, code, source pins and evidence](../studies/completion-audit/) · [Research agenda](../AGENDA.md)
