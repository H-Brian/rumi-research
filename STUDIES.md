# Rumi Robotics study index

[H. Brian](https://github.com/H-Brian) publishes Rumi’s studies here. Each starts with a question about what robots can learn, where they can work, or how they can help people. Follow the links to see how we tested an idea and what the evidence supports.

[Research agenda](AGENDA.md) · [Lab Journal](https://rumirobotics.com/library/) · [Rumi Robotics](https://rumirobotics.com/)

## January 2, 2027 · Evaluating robot software

**[Did the robot improve, or did the score change?](studies/robot-progress/)** The same 151 successes looked 21.4% faster when we timed shorter clips. In a separate simulation, software earned 568 more camera approvals but put 97 fewer objects on target. [Change what counts](https://rumirobotics.com/research/robot-progress/#compare) or [check the arithmetic](studies/robot-progress/verify.py).

**[Can a stricter check change which robot wins?](studies/marker-evaluation/)** Across 350 public marker attempts, a strict single-image rule approved no recorded failures and withheld 23 successes. In one comparison it reversed a 24–23 lead. [Try the comparison](https://rumirobotics.com/research/marker-evaluation/) or [check the counts](studies/marker-evaluation/verify.py).

## January 1, 2027 · Checking marker placement

**[Why did a good placement fail the camera check?](studies/marker-verification/)** A 15° turn made a square look 22% wider. Measuring colored area helped until another orange cap appeared. In a separate model of 768 jobs, two reference marks increased verified work per hour by 9.95% in one mix and reduced it by 29.58% when the marks often slipped. [Try the lesson](https://rumirobotics.com/research/marker-verification/) or [check the arithmetic](studies/marker-verification/check.py).

## January 1, 2027 · Camera agreement

**[When does a second image help a robot recover?](studies/second-view/)** Each of four simulators ran 192 layouts with two causes of an apparent shift. When only the camera coordinates moved, the original controller recovered 103 of 768 grasps. A second image with the same error recovered 15, while one with an independent reference recovered 684. [Compare the causes](https://rumirobotics.com/research/camera-agreement/#results) or [recount the results](studies/second-view/check.py). This exploratory check reused simulated starts.

**[Can two cameras agree and both be wrong?](studies/grasp-correction/CAMERA_AGREEMENT.md)** Four examples give the same two position readings for different reasons. [Try the interactive diagram](https://rumirobotics.com/research/camera-agreement/) or [run the arithmetic check](studies/grasp-correction/camera_agreement.py). This lesson uses illustrative distances and accompanies the [landmark simulation](studies/grasp-correction/).

## December 31 · Grasp correction

**[How far should a robot correct a missed grasp?](studies/grasp-correction/)** A halfway correction tied our risk limit in Jolt and finished one more pickup in Godot Physics. Each simulation used 2,048 jobs. [Move the landmarks](https://rumirobotics.com/research/grasp-correction/) to see when the gap grew. In the [follow-up](studies/grasp-correction/FOLLOWUP.md), an adaptive correction gained 38 and 61 pickups over halfway on a new mix of 2,048 jobs per engine. Almost all of the improvement came from the added challenges.

A more selective limit reduced large aiming errors compared with our previous controller. In a separate test where the reference marks slid at shallow angles, the halfway rule finished 51 more pickups in Jolt and 92 more in Godot Physics than the risk limit. Each engine ran 384 jobs in that test.

## December 31 · Efficient recovery

**[A better position estimate or a bigger network?](studies/efficient-recovery/)** Correcting what a small controller saw added seven pickups in Jolt and 88 in Godot Physics. Enlarging the network alone added three and 26. Each main test had 1,024 jobs. [Try the difficult cases](https://rumirobotics.com/research/efficient-recovery/).

Visual stress eliminated the savings in neural calls. We also compared movement speeds and checked when SmolVLA could reuse a plan on recordings. [Aggregate results](studies/efficient-recovery/evidence.json) · [Check the arithmetic](studies/efficient-recovery/verify.py)

## December 31 · Adaptive grasping

### [Which misses can a robot recover from?](studies/adaptive-grasp/)

On the same 512 starts, our two-attempt controller completed 492 lifts in Jolt and 424 in Godot Physics. The strongest baselines completed 489 and 417. Both paired intervals include zero. We kept the separate test with thinner blocks out of this decision.

[Interactive comparison](https://rumirobotics.com/research/adaptive-grasp/) · [Outcomes by job](studies/adaptive-grasp/outcomes.csv) · [Score the runs](studies/adaptive-grasp/score.py) · [Proposed follow-up on an SO-101](studies/adaptive-grasp/PILOT.md)

## December 31 · Time to useful performance

- **[Which controller fits the workload?](studies/so101-workload/)** GR00T N1.7 completed 103 of 125 published SO-101 attempts. π0.5 completed 97, but led 21 to 17 on cube stacking. [Change the mix and timing](https://rumirobotics.com/primer/#workload-lab).
- **[Did the search save practice?](studies/useful-performance/)** A rule inspected four times as many development outcomes as a fixed plan. Both ended up with 472 lifts in 480 check starts in an archived simulation. [See how we will measure elapsed time](AGENDA.md#time-to-useful-performance).

## December 31 · Software for affordable arms

### 1. [Which four pickups should we demonstrate?](studies/camera-practice/)

Four evenly spaced demonstrations matched the failure-guided plan at 944 lifts in 960 simulated starts. The four extra attempts needed to find misses doubled collection motion time, from 18.08 to 36.16 seconds. The arm used a calibrated camera and one red cube.

### 2. [Could a robot judge pass by watching the clock?](studies/recording-shortcuts/)

A judge using only clip length scored 87.6% balanced accuracy on 2,047 ArmnetBench attempts when trained on other ArmnetBench policies. With the same training budget drawn from coffee recordings it scored 53.5%. Tasks and labeling also differed.

### 3. [Which controller would you choose for one job?](studies/so101-ranking/)

The five controllers kept the same overall order. Across 50 comparisons within jobs, 34 agreed, five reversed, and 11 tied in at least one setting. With nine trials per job, none of the five physical gaps in the reversals cleared a two-sided exact paired test at 5% under any possible pairing.

### 4. [Should the gripper aim again after a miss?](studies/recovery-after-miss/)

With 5 mm of simulated position error per axis, re-aiming recovered 36 of 36 misses in Jolt and 39 of 55 in Godot Physics. Repeating the original aim recovered 12 in each. At 30 mm, re-aiming tied or lost. The test used idealized gripper pads and synthetic errors.

### 5. [Physical SO-101 pilot](studies/recovery-after-miss/PILOT.md)

We plan to compare resetting, repeating, and re-aiming in 24 randomized blocks of three jobs. Independent video will check the lift. The sheet records time, help, and position error. No Rumi hardware trials have run.

## [When should the camera check the coffee pod?](studies/coffee-replay/)

December 30 · CPU simulation · [Recount 96 attempts](studies/coffee-replay/#recount-all-96-attempts) · [Replay one layout](studies/coffee-replay/#repeat-the-simulation)

Moving the check from 1.2 to 2 seconds turned 16 wrong approvals into requests for review. A separate test exposed the limit. When we moved the pod just after the two-second image, the check approved an empty machine.

## [Can a closed lid fool a robot?](studies/coffee-lid/)

December 29 · CPU simulation · [Interactive comparison](https://rumirobotics.com/coffee-lid/)

In 11 simulated layouts, measuring lid tilt after a one-second wait caught all 11 obstructed lids. Moving the gripper away for six seconds gave the same calls. With the lid shut, the filtered camera points were identical with and without a pod. On 88 staged views the tilt check made 73 correct calls and left 15 undecided.

## [How old was the observation when the robot moved?](studies/observation-age/)

December 29 · CPU simulation · [Interactive comparison](https://rumirobotics.com/clock-check/)

A 200 ms observation delay changed a moving-target score from 34 to 11 of 50. A timing correction recovered 22, with a higher acceleration demand. This pilot measures a clock assumption under a fixed model. It does not rank AI systems.

## [Start here: reproduce a practical finding](START_HERE.md)

Choose an experiment by the decision you need to make, explore paired results on the [interactive evidence page](https://rumirobotics.com/research/interactive/), or read [five practical findings](https://rumirobotics.com/research/highlights/). CPU-only options and limitations are listed in the guide.

## [Research Briefs](briefs/)

[Can AI teach a robot how its own body works?](briefs/robot-calibration.md) brings together three SO-101 studies on why a simulator can predict a movement well with the wrong settings.

[Browse all research briefs](briefs/) for plain-English explanations of recording errors, AI judgments, video timing, training examples, and simulator scores. Each links to the original evidence and explains what a builder can check.

## Recent studies

**[Can a camera tell when a part will fit?](studies/camera-clearance/)** With a simulated camera tilted up half a degree, two reference marks avoided 44 jams that a fixed line allowed. They also skipped six useful pushes. The test set aside 15 exact fits where MuJoCo and Bullet disagreed. [Try the replay](https://rumirobotics.com/research/briefs/camera-clearance/replay/).

**[Does a robot lift straighter when it knows the weight?](studies/b601-controller/)** In 144 simulated moves, changing when the arm compensated for a load reduced sideways drift on all 36 matched lifts. When the estimate was 20% low, the change helped on only 5 of 12 descents. [Explore the results](https://rumirobotics.com/research/briefs/b601-controller/) · [Check the numbers](studies/b601-controller/recount.py)

**[Which test should we run next?](studies/test-selection/)** · December 26, 2026. On 64 held-out rotated starts, adaptive selection tied a physics-informed control at 13 of 40 disagreements in 20 tests. It passed the promotion gate only in the four-engine sensitivity analysis (9 of 22 versus 7). Archived replay, not new simulator runs. [Frozen plan](studies/test-selection/PLAN.md)

**[Does a placement fix work across five simulators?](studies/arm-transfer/)** · December 26, 2026. All five implementations lifted and carried the cube 128 times. They split on 67 final placements. A known 2 mm shift helped in four implementations and lost more placements than it saved in Drake. [Evidence matrix](https://rumirobotics.com/research/cross-simulator/#matrix) · [Feedback, bias, and play](https://rumirobotics.com/research/cross-simulator/#feedback)

**[Can a robot look lined up and still miss?](studies/scara-insertion/)** · December 26, 2026. In MuJoCo, an articulated arm passed the approach check yet missed 16/16 tight, offset placements after lowering. A scripted 2 mm correction restored 16/16 with known error direction. [Paired data](studies/scara-insertion/results.csv)

**[Does lowering the cube before release improve insertion?](briefs/contact-grasp-insertion.md)** · December 25, 2026. Contact-based, force-limited two-finger rig in Bullet, MuJoCo, and Godot/Jolt. All 384 trials lifted and carried; 302 placed. All 192 wide-opening trials succeeded; narrow opening fell from 86/96 centered to 24/96 with 3 mm offset. All 192 lower-first runs met an approach proxy but 48 failed completion. Bullet's high/lower preference reversed with the timestep. Jolt repeat matched all sampled numeric values and final outcomes but not every native contact flag. All 24 controls passed. No articulated or physical robot or contact calibration. [Methods, code, and raw data](studies/contact-grasp-insertion/).

**[Can a cube fit through the same hole in three simulators?](briefs/passive-insertion.md)** · December 25, 2026. A passive contact-only test of 64 starts at two physics rates across Bullet, MuJoCo, and Godot/Jolt: 384 trials, all six control pairs passed. At 240 Hz 32/38/20 passes, at 480 Hz 21/37/20; Jolt changed two individual verdicts despite unchanged totals. A same-machine rerun matched every sampled trajectory. No robot policy or physical validation. [Methods and evidence](studies/passive-insertion/).

**[Can extra reference markers make a robot’s camera judge more reliable?](briefs/fixture-calibration.md)** · December 25, 2026. Seven anchors improve camera position but correct Bullet approvals change 6→12/30 on archived paths, 6→4/12 on fresh paths; zero incorrect final clearance approvals for both boards, provisional errors remain. Exact-camera oracle still misses both fresh lost cases. [Methods and evidence](studies/fixture-calibration/).

**[Does the low-cost marker check work in another simulator?](briefs/cross-simulator-placement.md)** · December 25, 2026. Paired 100 Bullet and MuJoCo attempts agree on every native final outcome. Frozen two-marker camera confirms 6/30 successes vs 16/30 in MuJoCo, with zero final false approvals in both. Same Bullet poses rendered in MuJoCo recover 14/30 correct approvals. No physical validation or automatic stopping. [Methods and evidence](studies/cross-simulator-placement/).

**[Can a cheap marker show when the gripper really lets go?](briefs/marker-placement-check.md)** · December 25, 2026. Two scripted MuJoCo held sets of 100 each. Camera registration recovered 18/30 successes but approved 10 stuck grasps. In fresh scenes a second marker measured visible withdrawal: same 16/30 correct final approvals, 8→0 of 70 incorrect final approvals vs object marker or extra wait. Seven later revocations; no physical trial. [Methods and evidence](studies/marker-placement-check/).

**[Can a change in the room fool a robot’s success detector?](briefs/visual-state-robustness.md)** · December 25, 2026. Across 18 synthetic perturbations of 28 held button attempts, a red lighting step made the original cue approve all 16 no-transition clips; registered local contrast approved none, but missed 11 of 12 transitions at +8° camera roll. In a separate SoTac case-control slice, stable-grasp tags appeared in all five successes and five non-successes. No independent physical outcome or real-camera validation. [Methods and evidence](studies/visual-state-robustness/).

**[Can the robot see that a button press worked?](briefs/coffee-vision-indicator.md)** · December 25, 2026. On 28 held-out physical SO-101 button attempts, a tiny fixed-camera indicator check approved 6/11 successes and 0/16 failures by three seconds versus 5/11 and 2/16 for prior joint motion plus task. By four seconds it approved 10 successes, no failures, and one unstable attempt. Visual-state evidence is not a verified stop rule. [Methods and evidence](studies/coffee-vision-indicator/).

**[Can a small robot tell that it made a mistake?](briefs/coffee-outcome-review.md)** · December 25, 2026. On 184 published physical SO-101 attempts across 15 coffee runs, two-second joint telemetry improved failure ranking but increased incorrect approvals from 6/31 to 11/31. Simple task/order review caught 18/31 failures in 30 reviews versus 16/31 for telemetry plus task. Raw logs revealed two later label revisions and seven end-event ID ambiguities, all resolved by metadata matching. [Methods and evidence](studies/coffee-outcome-review/).

**[Did the robot finish, or did it just open its gripper?](briefs/completion-audit.md)** · December 25, 2026. In 160 engineered MuJoCo attempts, reopening approved 83/103 failures; pose plus release approved 19/103 and withheld 5/57 successes. A provisional monitor later revoked all 19 before the planned cutoff. Public ManiSkill and Exylos recordings show why geometry, object identity, and release quality need separate checks. [Methods and evidence](studies/completion-audit/).

**[How can 87 successes hide 16 changed outcomes?](briefs/benchmark-deadlines.md)** · December 25, 2026. In the Fetch Slide simulation, smaller physics steps changed 16 of 128 outcomes while the score stayed at 87. On 128 new starts, 25 outcomes changed and the score rose from 79 to 102. Five other tasks stayed below our threshold.

**[Did the robot ignore you, or was it still slowing down?](briefs/learned-redirection.md)** · December 25, 2026. In MuJoCo and Drake the fingertip moved farther from the new target in 192 of 192 immediate switches. Changing the calculation in both simulators pushed 17 delayed reaches over the deadline by 20 milliseconds.

**[Why does the arm keep reaching after you change the instruction?](briefs/instruction-changes.md)** · December 25, 2026. In 16 paired LeRobot tests, a correction just before a batch was accepted left zero old commands. Just after acceptance, 4 to 28 old commands still came out. The scripted policy answered every fresh request correctly.

**[Can a robot tell it’s holding something just by how far its fingers close?](briefs/gripper-contact.md)** · December 25, 2026. Across 162 SO-101 recordings, gripper position beat two more complex ways of estimating fingertip contact. It still flagged 1,657 of 6,633 negative cup frames and missed many contact and release times.

**[Which picture did the robot learn from?](briefs/camera-frame-identity.md)** · December 25, 2026. Two ways of exporting one NERO demonstration passed verification but selected different wrist pictures for the same commands. Preserving both pictures barely changed prediction error in a small offline test.

**[Why did a 102-second robot recording last only 46 seconds?](briefs/reassemble-audio.md)** · December 24, 2026. A LeRobot conversion wrote compressed MP3 bytes as sound samples. We found the pattern at the start of all 447 REASSEMBLE WAVs in that release and tested a [converter fix](studies/reassemble-audio/) on 15 complete files.

**[Should a robot choose its second calibration move?](studies/choosing-calibration-moves/)** · December 24, 2026. On 12 additional SO-101 recordings, a learned planner chose the same two movements as a fixed plan in 34 of 36 cases. Of the two changes, one helped and one hurt.

**[Can ten seconds of movement reveal a robot’s motor settings?](studies/motor-settings/)** · December 24, 2026. A model trained in simulation and a simple halfway rule made the same 54 calls on SO-101 recordings. Both got 48 right but caught only three of five motor changes in each pose. Keep a record of the actual settings even when a simulation predicts movement well.

**[Can AI predict where a robot arm will move?](studies/forecasting-vs-physics/)** · December 24, 2026. A simple motor-delay estimate beat T0-beta on all 24 SO-101 recordings. Calibrated physics did better still. Asking T0 to correct the simulator beat adding its average past error on only 4 of 24 recordings. Both arms came from one pair in one session.

**[Is a second camera better than a second opinion?](studies/camera-or-second-opinion/)** · December 24, 2026. On 56 additional ArmnetBench recordings, the front camera classifier got 50 right, a two-camera classifier got 47, and requiring a second AI to agree got 40. The AI caught the only wrong approval but rejected 11 more successful attempts. Count both errors before using a second check to discard recordings. The sample had too few wrong approvals to meet our advance rule.

**[Can a judge predict robot success without watching the robot?](studies/robot-judge-audit/)** · December 24, 2026. Using only recording length, a simple model matched **463 of 495 (93.5%)** human-scored ArmnetBench outcomes on two SO-101 tasks, compared with **253 of 495 (51.1%)** for a task-majority baseline. Each policy family was held out in turn. The dataset authors document end-trimming of some episodes; natural completion times and timeouts may also contribute. When evaluating a robot success judge, include a duration-only baseline and compare fixed-time observation windows. On a matched 84-attempt sample, it matched 78 labels, versus 68 for a two-camera endpoint classifier. That classifier produced a positive signal at some point in 39 of 42 terminal failures; three consecutive positives did not reduce that count. Endpoint failure is not independently timed false-stop evidence. These are independent reanalyses of public recordings, not measurements of a published reward model or policy performance. [Methods and reproducible code](studies/robot-judge-audit/).

## Emerging Technology

We borrow ideas from other fields and compare them with the simplest method a builder could use. Before a test, define the decision, baseline, independent outcome, and stopping rule. Publish the cost, code, failures, and limits alongside the result.

| Question | What we learned |
|---|---|
| [Which frames of a video should we keep?](https://github.com/H-Brian/nightbench/tree/main/experiments/frame_budget/) | At eight samples per second, regular spacing tracked settling more reliably than large visual changes in two simulations. |
| [Can a small model select robot skills?](https://github.com/H-Brian/nightbench/tree/main/experiments/model_specializer/) | A simple classifier led on direct commands and failed all 16 indirect instructions. |
| [Can a robot place a cube without a clock?](https://github.com/H-Brian/nightbench/tree/main/experiments/act_place/feedback/) | Recent joint movement helped in simulation. Adding a camera tracker did not improve placement in either batch. |

## Where work belongs

New exploratory studies, including agent evaluation and emerging methods, belong here. Each study should distinguish simulated trials, recorded examples, and physical tests. Earlier code and data remain at their original links so published instructions still work.

[**Nightbench**](https://github.com/H-Brian/nightbench) is the lab’s open-source toolkit. A finding can become a tool when a builder can reproduce the check, understand its limits, and use it to decide what to do next.

[Check a public dataset](https://rumirobotics.com/diagnose/) · [Inspect recordings locally](https://github.com/H-Brian/nightbench/blob/main/INSPECT.md)
