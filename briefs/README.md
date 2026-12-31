# Research Briefs

Would another camera help? Which demonstrations are worth keeping? When can you trust a simulation? These briefs explain what we tried, what changed the outcome, and what to check on your own robot.

[Read on Rumi Robotics](https://rumirobotics.com/research/briefs/) · [Lab Journal](https://rumirobotics.com/library/) · [Research agenda](../AGENDA.md)

- [Can a camera tell when a part will fit?](https://rumirobotics.com/research/briefs/camera-clearance/) Change the camera angle, then compare the same push in MuJoCo and Bullet. [Study and data](../studies/camera-clearance/)
- [Does a robot lift straighter when it knows the weight?](https://rumirobotics.com/research/briefs/b601-controller/) Compare 36 lifts and 36 descents at three weight estimates. [Study and trial data](../studies/b601-controller/)
- [Do five simulators agree on the same 128 placements?](https://rumirobotics.com/research/cross-simulator/) Compare individual trials, change the feedback conditions, or [reproduce the analysis](../studies/arm-transfer/).
- [Can a cube fit through the same hole in three simulators?](passive-insertion.md) — matched passive contact tests across three engines and two time steps.

- [Can a robot look lined up and still miss?](../studies/scara-insertion/) — 128 simulated SCARA attempts and a scripted correction test.
- [Does lowering the cube before release improve insertion?](contact-grasp-insertion.md) — force-limited contact, clearance, and repeatability across three engines.

## [Can extra reference markers make a robot’s camera judge more reliable?](fixture-calibration.md)

Seven reference markers improve camera-position estimates, but the Bullet placement judge confirms six more archived successes and two fewer fresh successes. Exact camera pose does not restore those two missed approvals. No physical trial.

*Paired 100 archived and 40 fresh Bullet trajectories, two renderers*

## [Does the low-cost marker check work in another simulator?](cross-simulator-placement.md)

All 100 paired outcomes matched, but camera approvals fell from 16 to six successes; re-rendering the exact Bullet state in MuJoCo restored 14. Zero incorrect final approvals with two markers in either simulator; no safe-stop claim.

*Paired Bullet and MuJoCo scripted simulations, renderer-only control*

## [Can a cheap marker show when the gripper really lets go?](marker-placement-check.md)

In two scripted simulation checks, a marker found the object but could not prove release. A second marker measuring visible gripper retreat kept the same correct final approvals while avoiding eight wrong ones; later disturbances still revoked seven provisional approvals. No physical trials.

*Two CPU-only MuJoCo RGB and independent simulator-state comparisons*

## [Can a change in the room fool a robot’s success detector?](visual-state-robustness.md)

A simulated lighting change made the old cue approve all 16 clips without an observed light transition. Local contrast avoided those false alarms, but simple registration failed under rotation and scale. Stable-grasp annotations appeared in successes and incomplete tasks alike.

*Counterfactual camera stress and published tactile annotation audit*

## [Can the robot see that a button press worked?](coffee-vision-indicator.md)

A tiny color check saw a new right-machine light in 12 of 28 held-out button attempts. It approved no publisher-labeled failures, but did approve an unstable attempt. The light is evidence of a state change, not the complete result.

*Physical SO-101 recordings and a CPU-only color check*

## [Can a small robot tell that it made a mistake?](coffee-outcome-review.md)

In 184 published coffee-making attempts, two seconds of joint data helped rank failures but approved more failed attempts at a fixed cutoff. Later label-review events and reused end-event IDs show why outcome provenance matters.

*Physical SO-101 recordings and offline CPU models*

## [Did the robot finish, or did it just open its gripper?](completion-audit.md)

A gripper can reopen while leaving the task incomplete. In 160 simulated attempts, checking pose and release reduced wrong approvals; the remaining false approvals needed a revocable status. Separate virtual recordings show how a final picture can miss the intended object or release quality.

*MuJoCo simulation and published ManiSkill and Exylos recordings*

## [How can 87 successes hide 16 changed outcomes?](benchmark-deadlines.md)

A simulated robot finished with the puck on target in 87 of 128 tries. We asked the simulator to calculate motion more often. The robot still scored 87, but eight wins and eight misses traded places.

*Fetch and Meta-World simulations*

## [Did the robot ignore you, or was it still slowing down?](learned-redirection.md)

We asked a moving robot arm to switch targets. In all 192 immediate switches, the fingertip moved farther from the new target for the first 20 milliseconds. The software had already switched every command.

*Learned controller in MuJoCo and Drake*

## [Why does the arm keep reaching after you change the instruction?](instruction-changes.md)

A robot can get the new instruction right and still send commands for the old one. In a controlled software test, timing alone changed how many old commands got through.

*LeRobot software test and simulated motion*

## [Can a robot tell it’s holding something just by how far its fingers close?](gripper-contact.md)

A closed gripper is a useful clue. In 20 recordings of a robot handling a cup, the fingers looked closed on about a quarter of the frames where the sensors fell short of our two-finger pressure threshold.

*Public SO-101 recordings and offline models*

## [Which picture did the robot learn from?](camera-frame-identity.md)

Two exports passed their checks but paired different wrist pictures with the same commands. We traced the difference through training and tested whether it changed the model’s predictions.

*Published NERO recordings and offline models*

## [Why did a 102-second robot recording last only 46 seconds?](reassemble-audio.md)

The wrist microphone file opened normally. A converter had treated each byte of an MP3 as a sound sample. We could recover the recording by decoding the MP3 first.

*Published REASSEMBLE recordings*

## [Can AI teach a robot how its own body works?](robot-calibration.md)

A virtual arm can help you try a new move before you run it on your robot. In our tests, even a convincing replay could hide a wrong motor setting.

*SO-101 recordings and simulation*

## [Can AI tell whether a robot succeeded without watching it?](judging-success.md)

A program matched 463 of 495 human ratings using only video length. That score looks promising until you need an answer while the robot is still moving.

*Public SO-101 recordings*

## [When does a robot’s attempt really end?](recording-end.md)

The last frame can show someone setting up the next attempt. Looking back four seconds cleared seven false alarms in 67 bowl placements.

*Two public recording collections*

## [Every command worked. Did the robot finish the job?](proof-of-completion.md)

A robot can follow every instruction and leave a box empty. In one simulation archive, 1,217 of 1,578 attempts with all commands marked successful still failed the task.

*Simulator logs, scripted cases, and staged images*

## [Does every command have the right picture?](matching-pictures.md)

A wrist video opened normally but failed on 2,498 later requests. A harder problem to catch is a picture that loads perfectly and belongs to a different command.

*Published recordings and controlled faults*

## [Should a robot learn from the moments when someone stepped in?](learning-from-corrections.md)

A demonstration that needed help can contain the very move a robot needs to learn. Keeping late corrections led to 42 more pickups in 512 simulated attempts.

*Public SO-101 recordings and simulated pickups*

## [How does a robot know when to let go?](timing-a-grasp.md)

A simulated arm carried a cube 83 times but never completed a placement. Giving the model recent joint readings helped more than adding a camera tracker.

*Simulation with controlled timing changes*

## [Would another simulator give the same score?](simulator-scores.md)

Two simulators disagreed on 35 of 256 pushes. Allowing one more centimeter of error reversed which simulator counted more hits.

*Matched MuJoCo and Bullet simulations*
