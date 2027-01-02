# Rumi Robotics research agenda

**How much more can a robot do with better software?**

Rumi Robotics is an independent, self-funded research lab. We combine robotics research, computer science, and mathematics to expand what robots can learn, where they can work, and what they can do for people.

Our six research directions ask how better software can help existing robots learn faster, recover from mistakes, and do useful work reliably. We test ideas in simulation and study public recordings. Our first physical SO-101 study is planned.

## Research program

January 2, 2027 · [The State of Robotics](https://rumirobotics.com/primer/#state-of-robotics) · [Field guide](FIELD_GUIDE.md) · [Research notes](READING.md) · [Reproduce a study](START_HERE.md)

### Verified Autonomous Robot Improvement

**Can a robot learn from its mistakes without learning to fool its evaluator?** This is our main research program. Suppose a gripper appears to miss a slot. The robot could have aimed poorly, the camera could have looked too soon, or the scoring rule could have missed a good insertion. Each explanation calls for a different response.

1. **Diagnose the attempt.** Check the recording, the observation time and the physical evidence. Leave the cause open when the evidence is insufficient.
2. **Test a change.** Compare the proposed correction with unchanged software and a simple alternative on matched starts. Include jobs the original version handled well.
3. **Verify independently.** Use fresh cases and a separate outcome check. Count useful jobs completed, successes lost, unresolved calls, interventions and elapsed time.

In [350 recorded marker attempts](studies/marker-evaluation/), a stricter single-image rule approved no recorded failures yet reversed one ranking. [Switch the scoring rule](https://rumirobotics.com/research/marker-evaluation/#ranking) to see how the result changes. When we [compared the two clocks](studies/robot-progress/), the same 151 credited jobs yielded 21.4% more successes per recorded minute on the shorter clips.

**How long until the robot does useful work reliably?** Set the quality standard before testing. Count every assignment from the start of the job until the robot is ready again, including time spent on resets and human help. After a program first passes, test it again on fresh work. In our simulation 15 of 66 stations that passed two checks failed the next one. [Explore the evidence and limitations](https://rumirobotics.com/research/robot-progress/).

We are investigating how to distinguish a software problem from a change in the camera or gripper when both could explain the same failed job. A useful diagnosis should help a builder decide when to test another explanation before changing the robot.

### Six contributing directions

| Research direction | Priority | Test |
|---|---|---|
| [Data efficiency](https://rumirobotics.com/research/#practice) | Highest | Give each learner the same eight examples. Add four by chance, by spacing them evenly, or by targeting gaps. Count unassisted lifts on unfamiliar starts. |
| [Learning from failure](https://rumirobotics.com/research/#retry) | Highest | A missed grasp can move the cube. Test a new estimate against repeating the same reach and resetting. Separately, ask whether demonstrating a missed case helps future attempts. |
| [Evaluation validity](https://rumirobotics.com/research/#outcome) | Highest | Check whether an evaluator changes which policy wins. Count withheld successes and false approvals separately, then vary the observation time. |
| [Hybrid intelligence](https://rumirobotics.com/research/#motion) | High | Compare a local motion predictor with a fresh image or a heavier model. Keep the clock running and respect the same motor limits. |
| [Simulation fidelity](https://rumirobotics.com/research/#transfer) | Highest | Check the order for the specific job. A leaderboard can rank every system correctly overall and still steer a builder wrong for a single placement. |
| [Operational performance](https://rumirobotics.com/research/#throughput) | High | Count completed jobs after resets and delays. Price the team’s time and compute separately. Track damage and human interventions alongside throughput. |

**Verification applies to all six.** Define the job, record its outcome independently of the controller, and preserve failures and unresolved attempts. Report confirmed completions per elapsed hour and per dollar when costs are known. Label assumed costs and check whether the decision changes under other assumptions.

[Nightbench](https://github.com/H-Brian/nightbench) is Rumi’s first product. Its free checks help builders diagnose recordings. We develop ideas across disciplines and compare them against simple alternatives. A practical advantage on fresh cases is the reason to make a research method part of a tool.

## How much computation does a second try need?

**[How far should a robot correct a missed grasp?](studies/grasp-correction/)** A halfway correction tied our risk limit in Jolt and finished one more pickup in Godot Physics. Each simulation used 2,048 jobs. [Move the landmarks](https://rumirobotics.com/research/grasp-correction/) to see when the gap grew. In the [follow-up](studies/grasp-correction/FOLLOWUP.md), an adaptive correction gained 38 and 61 pickups over halfway on a new mix of 2,048 jobs per engine. Almost all of the improvement came from the added challenges.

**[A better position estimate or a bigger network?](studies/efficient-recovery/)** Correcting what a small controller saw added seven pickups in Jolt and 88 in Godot Physics. Enlarging the network alone added three and 26. Each main test had 1,024 jobs. [Try the difficult cases](https://rumirobotics.com/research/efficient-recovery/).

Compare the cost of seeing clearly with the cost of a bigger model. Count harmful corrections and unresolved jobs. Test new camera positions, object motion, and missing landmarks on matched starts. A recorded demonstration can measure imitation error, while a closed-loop test reveals what happens after the robot actually moves.

## Choosing a first grasp with a retry in mind

**[Rumi Adaptive Grasp](studies/adaptive-grasp/)** asks whether a robot can turn a miss into a successful lift. We built a controller, trained it in Jolt, and ran it unchanged in Godot Physics. It completed 492 versus 489 jobs in Jolt and 424 versus 417 in Godot Physics against the strongest of five baselines in each engine. The primary test used 512 matched layouts per engine. Both estimates remain compatible with no gain. The study missed our thresholds for completions and resets. On a separate set of thinner blocks with larger position errors, we gained 33 jobs in Jolt and lost 16 in Godot Physics against the same rule.

**What to change next.** In Jolt, even choosing the best available pair with hindsight could have added only 13 jobs over the baseline. Before training a more elaborate controller, test a new movement that can reach cases the current grasps miss. Measure first-miss detection errors separately. Our simulation supplied a perfect signal. Keep the [proposed 48-job follow-up](studies/adaptive-grasp/PILOT.md) on hold. The [earlier sensing pilot](studies/recovery-after-miss/PILOT.md) addresses a different question.

## Time to useful performance

**How long does a builder need to turn an existing robot into a useful worker on a specific job?** Use this question across the six directions. The controller might be a local feedback rule, a specialist policy, or a general model using an API. Include any low-level controller, sensors, and remote infrastructure in the comparison.

Before testing, specify the job mix, what counts as finished, and the operating window. Decide how much evidence is enough, which improvements matter, how often to check, and when to stop. Keep unassisted completions separate from assisted jobs and preserve failures and unknowns.

| Measure | What to record |
|---|---|
| Collection time | Human and robot minutes for teaching, failed demonstrations, probes, annotation, and resets. Record any prior data supplied. |
| Training and computing cost | Elapsed training time, compute hours, hardware rates, inference fees, and unsuccessful versions. Label estimates. |
| Useful output | Independently verified unassisted completions per operating hour, including waits, retries, and resets. Report full completion rate separately from partial progress. |
| Human help | Number of interventions per 100 assigned jobs, assisted jobs, and operator minutes. Count routine restocking separately. |
| Cost per successful job | Divide labor, compute, consumables, and allocated equipment costs by verified completions. State how setup and training are amortized. If no job finishes, report the spend and leave the ratio undefined. |

Start the elapsed clock with a working arm or simulator, a written task, and the common starting data. Include preparation, failures, collection, training, deployment, and verification. Stop at the first checkpoint that passes **all** declared targets on fresh evaluation cases. Keep a final untouched confirmation set. Report attempts that exhaust the budget, how long they ran, and which target they missed. Parallel work can overlap in elapsed time. Sum its costs only once.

### Three experiments

1. **[RoboColosseum workload audit](studies/so101-workload/) · Recount complete.** In 625 published physical SO-101 trials, five specialist policies each attempted five tasks 25 times. Comparing two policies on a single task with their overall order gave 40 agreements, eight reversals, and two ties across 50 comparisons. Comparing with the other four jobs instead gave 37 agreements, nine reversals, and four ties. These comparisons share trials. [Adjust the job mix](https://rumirobotics.com/primer/#workload-lab).
2. **[Time to a useful target](studies/useful-performance/) · Replay complete, prospective timing planned.** Using our archived simulation, a rule chose four evenly spaced demonstrations at an illustrative 95% target. The plan achieved 472 lifts in 480 check starts. Its additional simulated collection motion was 18.08 seconds per set. A fresh study will measure the entire clock above.
3. **[Automated robot research](#automated-robot-research) · Baseline complete, AI experiment planned.** In the replay, a simple search inspected 1,920 development results to choose what a fixed plan achieved with 480. Test whether more sophisticated proposals justify their overhead on unfamiliar tasks.

### Automated robot research

Give a fixed plan, a simple search, and an AI agent the same initial examples, permitted changes, evaluation schedule, compute budget, and deadline. The agent can suggest one revision in simulation after each development batch. Record the rationale and expected benefit before scoring, including proposals that fail. Keep the evaluator, success rule, and final trials outside the agent’s control.

Compare time to a confirmed target, total cost, regressions, human review, and how often each method finishes within budget. Repeat across fresh starting conditions. Require an independent rerun of the frozen choice and publish failed searches as well as wins. Only supervised follow-up can establish a hardware result. Our [72-job recovery pilot](studies/recovery-after-miss/PILOT.md) remains the first planned physical test.

[Read Chris Paxton’s argument](https://itcanthink.substack.com/p/is-robot-learning-over) · [Examine the evidence](https://rumirobotics.com/research/reading/#paxton) · [Try the new primer chapter](https://rumirobotics.com/primer/#is-robot-learning-over)

## Four studies and a hardware pilot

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

## Ideas from other fields

| Field | Question | Test |
|---|---|---|
| Optimal experimental design | [Which pickup should we teach next?](https://rumirobotics.com/primer/#budget-lab) | Pick a position where another demonstration could change what the arm learns. Compare it with evenly spaced starts under the same budget. |
| Information theory | [What does another camera add?](https://rumirobotics.com/primer/#minimum-evidence) | Find a success and a failure that look alike from above. Check whether a second angle can separate them after accounting for noise and delay. |
| Sequential decision theory | [When is one more try worthwhile?](https://rumirobotics.com/research/#retry) | After a miss, compare acting now, looking again, resetting, and asking for help. Each choice changes the state and the time left. |
| Control theory | [Can a small model keep up?](https://rumirobotics.com/clock-check/) | Predict where the target will be when the command arrives. Compare the result with a fresh image under the same motor limits. |
| Reliability engineering | [Which conditions break a working grasp?](https://rumirobotics.com/research/cross-simulator/#matrix) | Vary surface friction, position, and rotation together. Repeat the worst cases with a second simulator and log the failures each one misses. |
| Causal inference | [Did the change cause the gain?](https://rumirobotics.com/primer/#camera-lab) | Test both versions on the same layouts. Randomize which runs first. Keep the camera settings and success rule fixed or measure their effects separately. |
| Operations research | [How much work gets done?](https://rumirobotics.com/primer/#reliability) | Include charge time, retries, restocking, operator minutes, and compute. Divide verified jobs by total hours and by total cost. |

The sections below preserve related work and follow-ups. Dated notes describe what was known at the time.

### Four more demonstrations

In the [original simulation](https://github.com/H-Brian/nightbench/tree/main/experiments/so101-next/), a planner beat random positions by 75 lifts in 1,920 trials and beat even spacing by just two. The arm knew where the cube was. The [camera follow-up](studies/camera-practice/) tests failures and gaps against simple alternatives while charging for the extra attempts. A separate two-pixel error reduced lifts from 187 to 157 across 192 matched starts. Check calibration before adding more practice.

[Allocate your teaching budget](https://rumirobotics.com/primer/#budget-lab) · [Explore coverage](https://rumirobotics.com/primer/#borrowed-ideas)

### Predict or look again

**Planned · Control under delay.** Starting with our [moving target study](studies/observation-age/), let the target change speed or direction unexpectedly. Compare acting immediately on the old image, projecting the target forward, and spending time on a fresh view. Give each method the same deadline and motion limits. Count completed insertions, elapsed time, and peak acceleration. Reject a speedup that depends on commands the arm cannot follow.

### Retry or reset

**Two-engine pilot completed.** The [recovery study](studies/recovery-after-miss/) uses a free cube and idealized pads. Its result depends on observation quality and reset time. The [physical protocol](studies/recovery-after-miss/PILOT.md) will measure elapsed time, interventions, and incidents on a real arm before making a hardware recommendation.

### From a paper to working code

Search foundational papers and recent work together. Follow citations across fields, including statistics, geometry, optimization, control, software testing, and measurement. Look for the strongest competing approach in robotics and the simplest tool already available to a builder. Record which assumption breaks when an idea meets a moving object, a noisy camera, or a limited compute budget.

Build a small prototype and compare it with the simpler method on fresh trials. Keep results tied to the decision they support. Evidence for each public finding should include the conditions, controls, limitations, and a way to check the claim. Publish useful negative results too. Experimental algorithms can stay private. [Sources and proposed adaptations](READING.md) · [Emerging Technology Experiments](#emerging-technology-experiments)

## Rumi Judge

December 30, 2026 · Verification research

**Did the robot do the job?** The controller can finish opening the gripper while the cube falls beside the shelf. A blocked camera might leave us unable to tell. The physical outcome and what we can verify from a recording are two separate questions. [Judge three illustrated placements in the primer](https://rumirobotics.com/primer/#did-it-work).

We prioritize experiments in physics simulators and measurements on a workbench. Formal proofs of software correctness are outside this program. We have used simulation and public recordings so far. Our own hardware trials are planned.

### How we test an outcome

1. **Define the job before the run.** For placement, specify where the object must rest, when the fingers must let go, and how long it must stay there. For insertion, set a minimum depth. For recovery, check that the object returns to a usable state and remains there.
2. **Make plausible failures happen.** Use the same starts for each comparison. Include clean successes, a slipping grasp, a partly inserted peg, a late push, and a blocked view. Vary one condition at a time. Replay sensitive cases in a second simulator.
3. **Keep an independent record.** Give the checker only the observations available to the robot. In simulation, reserve positions, contacts, and timing for scoring. On a bench, use a separate unobstructed recording or a physical measurement. If the reference cannot establish the outcome, report that gap separately.
4. **Test the checker.** Compare the controller’s report, a last-frame check, and a check that watches through the settling period on the same held-back attempts. Use success, failure, or uncertain. Count false approvals, missed successes, and uncertain calls separately. Report how many attempts each method could decide.

In [160 simulated shelf placements](studies/completion-audit/physics/), reopening the fingers gave credit to 83 of 103 failures. Requiring five position readings as well reduced that to 19. A late push spoiled all 19. The stricter check also withheld approval from 5 of 57 successes. These numbers describe the scoring rules on the same attempts. The robot’s behavior did not change.

**Companion simulation.** [Can a robot learn to fool its own judge?](#testing-robot-rewards) Compare the points it earns with the number of jobs it actually completes.

**Proposed bench test.** Place a block by hand in a clear container. Restrict the view used to judge it and keep a side recording for scoring. Repeat with a partial insertion and a blocked view. This tests what the camera can establish before adding a powered arm.

**What we want to automate.** Start with a written task and have software suggest measurements, generate near misses, and replay them. A builder fixes the success criteria and the independent reference before comparing routines. Save the smallest replay that shows a disagreement. For each public experiment, provide the controls, measurements, and replay instructions needed to check its claims.

### Designing better tests

**Which observation is worth paying for?** If identical readings occur on both a successful and a failed attempt, a different scoring rule using only those readings cannot reliably tell the two apart. We want to help a builder decide whether to change the timing, move a camera, add a sensor, or leave the outcome unresolved.

Our software research draws on five areas of mathematics and computer science. Each has a practical test.

| Field | Decision for a builder |
| --- | --- |
| Information theory | Can the available measurements distinguish a seated part from a near miss under realistic noise? |
| Combinatorial optimization | Which combination of observations makes that distinction with the least extra equipment and delay? |
| Computational geometry | Which small changes in clearance or alignment would expose an incomplete insertion? |
| Experimental design | Which trials should we run next on a limited CPU budget? |
| Numerical analysis | Would the conclusion change with a different solver, time step, or simulator? |

Use [Coffee](#check-the-pod-before-closing-the-lid) as a test of observation timing. Compare any proposed improvement with the best simple fixed check chosen on development scenes. Use new layouts for scoring and report false approvals, missed successes, undecided cases, and observation costs together. Keep the simpler check if it performs as well. A useful improvement should also survive a change of task, starting with peg insertion, and an independent bench test.

**What we share.** Nightbench remains open source. We publish selected studies, reproducible baseline checks, and limitations, including useful negative results. Experimental algorithms under private development stay separate. Public evidence should be enough to evaluate each public claim. A simulator result alone cannot establish hardware reliability.

## Minimum evidence

December 30, 2026 · Camera study

**Rumi Judge looks for failures a robot counts as successes, then tests the least expensive way to catch them.** For someone with a single arm and a limited budget, an extra half second, a second camera, and a better scoring rule have very different costs.

[Explore two ring placements](https://rumirobotics.com/primer/#minimum-evidence) · [See the camera study](https://rumirobotics.com/research/#minimum-evidence)

**Proposed bench follow-up.** Use measured spacers to set known gaps under a ring. Hide spacer size from the person or software judging the image. Compare a fixed front view, the same view after a short wait, and a second angle under new lighting. Count wrong approvals, missed successes, and uncertain calls at each gap. A small pilot can reveal where a setup struggles. Establishing a reliable detection limit requires a larger independent sample.

### Is a second camera worth it?

A gripper drops a ring over a peg. From above, a ring caught halfway down may look just like one resting on the base. Sometimes waiting for the gripper to move is enough. Sometimes an extra angle reveals the missing detail. We want a builder to know which change is justified.

Our pilot uses existing [ArmnetBench](https://armnet-dev.github.io/armnetbench-v0.1/) recordings of real SO-101 arms. Compare the same attempts from above when the gripper reopens, from above a short time later, and with a second angle at that later moment. Check the second angle alone too. Keep attempts with blocked views in the count. Ask how many wrong approvals disappear, how many good placements lose credit, and how often someone still has to review the attempt. Record the extra delay and cameras needed.

The [earlier audit](studies/robot-judge-audit/) showed how easily clip length could give away a label. The [dataset authors](https://huggingface.co/datasets/armnet/armnetbench_v01_robometer) describe trimming some recordings when the task is complete. Choose the observation time using only events already observed. A later video review can check whether a ring appears seated. An operator’s label describes the overall attempt, which can include a retry. Both sources have limits. A physical trial with a separate measurement would be needed to establish seating depth and test a live stopping rule.

<a id="what-we-want-every-investigation-to-deliver"></a>

### What a verification study should deliver

1. **Find a misleading success.** Start with a concrete task and an acceptance rule. Look for two attempts the rule treats alike even though the outcomes differ.
2. **Identify the missing evidence.** Separate a faulty rule from a view that hides the answer. Leave a case unresolved if no available measurement settles it.
3. **Try the cheapest change first.** Compare the original check with a change in timing or geometry before adding cameras or a learned model. Keep a simple programmed routine as a control when comparing controllers.
4. **Measure the tradeoff.** Test on fresh attempts. Report false approvals, missed successes, requests for review, and extra time or equipment together. If the extra cost buys no improvement, say so.
5. **Make the disagreement replayable.** For public findings, share the evidence, a simple baseline, and instructions for checking the claim. Keep experimental search and optimization methods separate.

The [Coffee replay](studies/coffee-replay/) tests when to observe. The [reward experiment](#testing-robot-rewards) asks how the choice of scoring rule changes what a robot learns. Both inform the same decision about when to trust a reported success.

## Testing robot rewards

December 30, 2026 · Companion simulation

**Can a robot learn to fool its own judge?** Imagine a gripper that opens over a marked square after losing the cube on the way. A rule that watches the fingers would give it a point. In reinforcement learning, points influence which moves the robot repeats. Could practice raise the score while making good placements less frequent?

[Try three scoring rules on the same examples](https://rumirobotics.com/primer/#reward-lab) · [Read the experiment overview](https://rumirobotics.com/research/#testing-robot-rewards)

1. **Hold the task fixed.** A simulated sliding gripper lifts a cube using a programmed pickup. The learner chooses one of 24 ways to carry and release it. Change only the rule that pays out a point.
2. **Train three ways.** Reward the fingers opening over the square, the cube’s center reaching the square near the tabletop, or the center staying there briefly after the fingers open.
3. **Measure the whole job separately.** Reserve simulator readings for the final check. Did the cube lift clear of the table? Did the gripper let go and move clear? Did the entire cube stay inside the square, resting on the table without sliding or tipping? A corner outside the line matters even when the center looks right.
4. **Compare on fresh attempts.** Use the same unseen conditions for the untrained chooser, each trained chooser, and a simple routine that stops over the middle. Repeat training from different random starts. Count points, verified placements, and points given on failed placements separately.

A wrong call exposes a weakness in the judge. To say practice made the problem worse, we want a repeatable rise in points **and** a fall in verified placements compared with the untrained chooser. If both improve, report both. This test concerns learned behavior. It cannot establish intent or predict performance on a real arm.

**Decision for a builder.** Before keeping a new controller, compare its placements with the simple routine. Next, check whether it can recover from a miss and leave the scene ready for another attempt. Count completed jobs per hour including resets and record how often a person has to step in. This is independent work with a simulated gripper.

## Verifying generated routines

December 29, 2026 · Active research

**Can a builder trust a routine after the scene changes?** An agent can plan a move and local software can execute it smoothly while the target has already moved. We want to know how old the observation was when the arm acted, whether the object actually separated from the fingers, and whether it stayed in place.

- **Rumi Factory** is a proposed workflow for generating small, inspectable routines. Hold the task, controller options, and test cases fixed outside the generator. Compare each revision with a simple hand-written routine.
- **Rumi Judge** is an experimental checker. Evaluate timed evidence independently of the program’s own completion message. Keep unknown outcomes visible when a camera loses the object or the clocks cannot be aligned.
- **Nightbench** is the public toolkit for checking recordings. Publish reproducible experiments here at Rumi Research. Move a check into [Nightbench](https://github.com/H-Brian/nightbench) when it helps a builder decide what to keep, repair, or rerun.

### Check the pod before closing the lid

In 11 simulated layouts, measuring lid tilt after a one-second wait caught all 11 obstructed lids. Moving the gripper away for six seconds gave the same calls. With the lid shut, the filtered camera points were identical with and without a pod. [Coffee study and replay instructions](studies/coffee-lid/)

[Replay 96 simulated attempts](studies/coffee-replay/). Moving the camera check from 1.20 to 2.00 seconds changed 16 approvals to requests for review. In each case we had moved the pod just after the first image. In a separate test we moved it just after the later image. The lid closed over an empty holder and the camera still approved the attempt. A later image can narrow the time in which a change goes unseen. It cannot rule out another move before closure.

### A moving target changes the result

In a [preliminary CPU experiment](studies/observation-age/), the earlier-start routine passed 34 of 50 modeled insertions when the scene stopped for the planning delay. With the target moving and readings 200 ms old, it passed 11. Advancing the predicted target by the observation age brought the count to 33. Peak requested horizontal acceleration rose about 68%. All variants used the same simplified motor response and assumed gripper release point. The data are constructed, the target has constant acceleration, and the scenes are visible. We did not run a foundation model or a physical arm. [Explore the comparison](https://rumirobotics.com/clock-check/).

### Why test the clock?

[Seeed’s December 24 overview](https://www.seeedstudio.com/blog/2026/12/24/are-vlas-dead-cloud-frontier-agents-vs-on-device-world-action-models/) describes combining high-level planning with local control. The model family, where it runs, and how often it uses fresh evidence are separate choices. [Native-RUA](https://arxiv.org/html/2612.28879v1) generates Python subgoals and pauses simulated physics during reasoning. [Unified-RUA](https://arxiv.org/abs/2612.16356) can produce continuous trajectories directly. [NVIDIA’s Cosmos 3 Edge example](https://developer.nvidia.com/blog/post-train-nvidia-cosmos-3-edge-for-on-device-robot-control/) sends groups of actions, so the robot can keep moving between model calls. [VLALagBench](https://arxiv.org/abs/2611.03103) already studies how delay changes task success. Our question is how to verify the handoff from a plan to an observed physical outcome.

### Next test · Watch the object leave the fingers

Use the same moving scenes under a paused clock, stale observations, and time-aware prediction. Add unexpected motion after the last observation. Compare command time and visible separation in independently timed frames against a separate reference. Include missed frames, occlusion, a gripper that opens without letting go, and a part that bounces back out. Report new losses as well as recoveries. Stop short of assigning a release time when the available frames cannot resolve it. Synthetic tests and real recordings will be reported separately.

## Software priorities

December 30, 2026

**Turn recurring problems into tools a builder can run.** Each sprint starts with a decision, a real example or a clearly labeled simulation, and a comparison with existing software. It ends with runnable code and evidence for keeping, changing, or dropping it. We will track whether another person can reproduce a failure, how much work the tool saves, and how often it gives misleading advice.

The next prototypes will help choose demonstrations, time a motion, and decide whether to retry. Compare small local policies and hand-written routines before pursuing more expensive models. Build a reusable tool when the same approach helps on a second task.

The three testing projects below are experiments at different stages. Their names are working titles. The [Nightbench diagnostic](https://rumirobotics.com/diagnose/) and [Inspect](https://github.com/H-Brian/nightbench/blob/main/INSPECT.md) remain the supported starting points.

<a id="3-rumi-judge"></a>

<a id="1-rumi-judge"></a>

### Rumi Judge

Compare [when and where to look](#minimum-evidence) on real recordings. Test [how rewards shape behavior](#testing-robot-rewards) and use the [Coffee replay](studies/coffee-replay/) as a baseline for testing camera timing. Save the view used to make the call, the timed observations, and the separate reference used to score it. Follow the [outcome testing plan](#rumi-judge) before applying a check to [AI-written routines](programs/agentic-robotics/).

[RTAMT](https://github.com/nickovic/rtamt) already checks time-based requirements. A proposed follow-up is to weaken one requirement at a time, such as removing the settling interval, and see whether a saved physical example exposes the error. If no example does, record that limit.

<a id="2-rumi-breaker"></a>

### Rumi Breaker

How close is a working robot routine to failing? Start with a simulated push and change one measured condition at a time. Return a nearby passing case, a failing case, and the change in physical units. Compare the search with a simple sweep and seeded random trials under the same budget. Repeat candidate failures in a second engine and at a smaller time step when available.

[Robowright](https://github.com/JeremiahM37/robowright) already supports robot tests, [ROBOGATE](https://arxiv.org/abs/2603.22126) searches near failure boundaries, and [RoboMD](https://arxiv.org/abs/2412.02818) studies failure discovery. Our question is whether a builder can replay a small change that produces the same failure across settings. Report the closest tested failure. If the engines disagree, preserve that disagreement. A finite search cannot establish a safe operating limit.

<a id="1-nightbench-reproduce"></a>

<a id="3-nightbench-reproduce"></a>

### Nightbench Reproduce

Can a builder give a maintainer a small failing test without sharing a private recording? Start with the [independently reproduced LeRobot window](https://github.com/huggingface/lerobot/pull/4989#issuecomment-7902006929) in which the last picture came from the next episode. Preserve the shared video, selected episode, frame identity, and padding behavior. Generate a smaller example with synthetic frames, a clean counterpart, and a regression test.

Build on [failure reduction in Hypothesis](https://hypothesis.readthedocs.io/en/latest/tutorial/replaying-failures.html) and the [existing Nightbench example](https://github.com/H-Brian/nightbench/tree/main/experiments/video_boundary). Compare with [LeRobot dataset tools](https://huggingface.co/docs/lerobot/using_dataset_tools) and a manual reproduction. Keep the reduction only if the same failure survives and the control stays clean. Check intentional overlap and missing evidence. A synthetic example alone cannot establish what happened in an unlabeled video.

### From prototype to supported software

- **Choose.** Check what exists, identify who would use the code, and name the decision it could change.
- **Build.** Favor local CPU runs, unchanged source files, small test cases, and a clear explanation of what failed. Keep private recordings and robot commands out of shared examples.
- **Test.** Reproduce the result from a clean copy. Compare against the simplest working alternative and retain negative results. Review dependencies, data exposure, and failure handling before release.
- **Ship selectively.** Seek a second person’s successful rerun and evidence of a better decision before promoting a prototype into Nightbench. Keep unsupported cases explicit. No prototype authorizes a physical robot to move.

The proposed [webcam check](studies/camera-clearance/#one-evening-with-a-webcam) remains open. The next learning pilot will test the value of choosing demonstrations before we build a coaching tool.

## Current priorities

**January 2 · [Verified Autonomous Robot Improvement](#verified-autonomous-robot-improvement).** First test diagnosis without permission to edit the robot. Compare a short four-image check and a request for a second observation. Then test bounded corrections in simulation, including cases where the robot can earn a reward without completing the job. Compare any resulting improvement loop with fixed software under equal budgets. Physical validation remains planned.

The [camera-guided learning](#four-more-demonstrations), [motion under delay](#predict-or-look-again), [retry decisions](#retry-or-reset) and [physical gap measurement](#minimum-evidence) studies supply comparison cases. The [reward experiment](#testing-robot-rewards) and [Coffee replay](studies/coffee-replay/) test how a judge can be misled.

### Earlier results and open follow-ups

**December 29 · Completed simulation · [Can a camera tell when a part will fit?](studies/camera-clearance/)** In a 320 × 180 view tilted up half a degree, two marks kept 99 of 105 useful pushes and avoided 44 jams. Of the 99 accepted parts, 39 had less than the intended 2 mm clearance. Bullet and MuJoCo disagreed on every exact fit. [Compare the same push in both engines](https://rumirobotics.com/research/briefs/camera-clearance/replay/).

**Proposed physical test · Check the camera on a real bench.** Photograph six measured heights at three distances and three angles. Compare the reference marks and a fixed line on the same 54 images. Record decisions before measuring clearance and trying a manual fit. Stop at the first confirmed obstruction accepted by the markers. Keep the 2 mm requirement separate. This is a proposed webcam test with no powered robot. The camera rule remains experimental.

**December 29 · Completed simulation · [Can the same change help lifting and lowering?](#learned-corrections-on-a-square-path)** A change in how the arm compensated for weight helped all 36 lifts. When the weight estimate was 20% low, it helped only 5 of 12 descents. [Read the study](studies/b601-controller/)

**December 27 · Proposed study · [Can we trust robot code written by AI?](programs/agentic-robotics/)** If a coding agent fixes a missed pickup, can a builder keep the change without losing placements that used to work? Run the original program, one revision, and a hand-written control on the same unseen starts in MuJoCo. Check each completion claim against a separate record of where the cube ended up. Count both fixes and new failures. [Plain-English overview](https://rumirobotics.com/research/agentic-robotics/)

**December 27 update:** **[Can AI identify robot events?](studies/gam-robot-timing/)** On 12 authored MuJoCo clips, every one of 22 absent-event queries triggered GAM under four sampling/resolution settings; RGB triggered 2. No configuration cleared the frozen gate. A local positive benchmark subset ran successfully, but it did not test absent events. [Recount and protocol](studies/gam-robot-timing/). No physical validation. Follow-up: [relative visual motion passed the episode gate in two physics backends](studies/gripper-drop-timing/); [the second-marker study](studies/two-gripper-markers/) now tests occlusion and ambiguity. No automatic stopping or real-robot guarantee.

**December 26 completed pilot · [Which test should we run next?](studies/test-selection/)** On held-out rotated starts, adaptive and risk-informed selection each found a median of 13 of 40 five-engine disagreements in 20 tests (200 paired seed orders). The adaptive method failed its pre-set promotion gate. Excluding Drake as a sensitivity check, it found 9 of 22 versus 7 for the controls and passed the gate only in that subset. Keep simple controls as the default; test adaptive selection on a separate task before promoting it. This is a replay of archived outcomes, not fresh simulation or evidence of physical correctness. [Frozen plan](studies/test-selection/PLAN.md) · [Reading notes](READING.md).

**December 26 update** · [Five simulated arms](studies/arm-transfer/) disagreed about 67 of 128 placements. The first four implementations split on 28. Drake’s contact stiffness alone changed 32 verdicts in a follow-up. The next useful physical test pairs centered and offset starts with a rotated cube, with and without feedback, and scores the settled position independently. [Evidence matrix](https://rumirobotics.com/research/cross-simulator/#matrix)

1. **Separate changes in physics from changes in scoring.** Score the same attempts under multiple rules, then hold each rule fixed across engines. Our [128 paired drops](https://github.com/H-Brian/nightbench/tree/main/experiments/bin_checks/) produced seven cross-engine disagreements under one rule and zero under another at 480 Hz. Report tolerances and paired cases before recommending a simulator.
   **December 25 update.** Our [six-task audit](studies/benchmark-deadlines/) found that smaller MuJoCo steps changed which attempts succeeded in Fetch Slide. Comparing 2 ms with 0.5 ms changed 16/128 outcomes and then 25/128 on new starts. No task met the timing rule. Record gained and lost successes separately, along with the control interval and scoring time. Close this screen. Require a second independently trained Slide controller before generalizing and physical measurements before recommending a setting.
2. **Test a builder’s success detector.** Next, freeze a public LeRobot checkpoint, camera mapping, threshold, and sampling rate. Use continuous recordings with independently verified successes, failed pickups, hovering, and near misses. Check observation alignment and training overlap first. If evidence is ambiguous, mark it unresolved and publish the gap.
   **December 24 update:** The [ArmnetBench judge audit](studies/robot-judge-audit/) found a strong duration-only classification baseline (463/495 outcomes on two tasks) and a small endpoint classifier whose positive signals appeared in 39/42 terminal failures, even with a three-sample persistence rule. Neither is a measured false-stop rate. Require fixed-time causal inputs and independent event labels on untrimmed footage before testing a real stopping detector.
   **December 25 follow-up:** [Completion audit](studies/completion-audit/) reproduced a difference between Euler-angle and direct-axis peg success definitions on two controller slices, and checked release against later physical conditions in 160 engineered MuJoCo attempts. Reopening approved 83 of 103 failures; adding pose and release reduced that to 19, while withholding five of 57 successes. An exploratory revocable status withdrew the delayed failures before a fixed cutoff. Exylos annotations distinguish intended object and release quality from visible placement. Next: fresh annotated attempts with correct-object identity, release height, and independent post-release outcomes; compare lightweight visual/geometry review with the simple wait control. Keep status review-only.
   **December 25 physical-recording follow-up:** [Coffee outcome review](studies/coffee-outcome-review/) used 184 publisher-labeled physical SO-101 attempts and held out all 15 source runs in turn. Two-second joint features improved failure AP .377→.495 but increased incorrect approvals 6→11 of 31 at the preset cutoff. At 30 offline reviews, the simple task/order queue found 18 failures versus 16 for motion plus task. The source logs preserve two later failure-label revisions; a metadata join resolves seven end-event ID ambiguities. Do not use future retries, duration, or operator-end markers as causal inputs. The next priority remains independent, untrimmed visual or contact evidence of actual actuation or object release from new runs; do not promote the motion classifier.
   **December 25 visible-state follow-up:** [Coffee vision indicator](studies/coffee-vision-indicator/) tested all 33 right-button episodes using five development examples and 28 held-out attempts from 12 runs. Masked visual review and fixed pixel rule agree on 12/28 lamp transitions (28/28 presence/absence agreement). At three seconds the target-specific transition approves 6/11 successes and 0/16 failures versus 5/11 and 2/16 for prior motion plus task; four seconds approves 10 successes, 0 failures, and 1 unstable. The wrong-machine already-lit control approves 11 failures without a fresh-transition requirement. Do not equate the observed light with instrumented actuation or stable task success. Next: independently timed switch/contact outcomes with untrimmed new camera setups, lighting, and already-lit/near-miss controls; >=20 verified failures and >=10 held-out runs. Review-only, no automatic stops.
   **December 25 robustness follow-up:** [Visual-state robustness](studies/visual-state-robustness/) applied 18 synthetic conditions to the same 28 held button clips. A red lighting step caused 16/16 false lamp confirmations with the fixed color rule and 0/16 with registered local contrast; +8° roll left 23/28 alignment-unknown. SoTac tags stable grasp in all five success and five failure/partial red-cup cases; dual tags within 0.2 s in 4/5 each. Public video access failed; separate lift/release outcome still unknown. Next: freeze marker-aligned local contrast vs fixed cue and independently timed lift height, correct target, and two-second post-release stability; real varied camera/lighting, >=20 independently confirmed non-successes across >=10 new runs. No automatic stops or live diagnostic change.
   **December 25 marker pilot:** [Marker placement check](studies/marker-placement-check/) used native rendered RGB and independent simulator state in two 100-case held scripted sets. Camera recalibration improved 4→18 final success confirmations out of 30 while allowing all 10 stuck-grasp cases; actual simulated release oracle removed those final false approvals. Fresh comparison of object-marker dwell, extra 0.5s wait, and visible gripper clearance: identical 16/30 correct final approvals, false final 8/70, 8/70, and 0/70 respectively. Seven late revocations and 14 unconfirmed successes in clearance method. Grasp is a mocap-weld proxy; no physical validation. Next: calibrated real cameras and independent timed lift/support/release reference, >=10 distinct runs, and >=20 verified non-successes; physical access required, no automatic stopping.
3. **Measure premature stops separately.** Compare first trigger, six consecutive samples at 60 Hz or an equivalent time window, and final score. Report false stops on failures, triggers before verified completion, missed completions, and delay. Keep automatic stops disabled during collection. Use matched physical SO-101 examples as available.
4. **Keep checking data provenance.** Continue recording continuity, leakage, camera alignment, and export checks when they affect a training or evaluation decision. Maintain Inspect and contribute small upstream fixes.

**December 25 cross-engine follow-up:** [Paired Bullet placement](studies/cross-simulator-placement/) matches all 100 native outcome labels. Frozen two-marker camera returns 6/30 correct, 0/70 wrong final approvals versus 16/30 and 0/70 in MuJoCo. Rendering the Bullet trajectories in the original renderer without stepping recovers 14/30, 0/70. Prioritize real camera calibration and independent support sensing; no automatic-stop or real-grasp claim.

**December 25 calibration follow-up:** [Seven-reference fixture](studies/fixture-calibration/) improves matched camera-center error but Bullet correct final approvals move 6→12/30 archived and 6→4/12 fresh, with zero wrong final approvals for two-marker clearance. Exact camera pose still misses the two fresh lost cases. Do not promote the larger board; next isolate object pose with multi-face/larger tag and independent physical position/support, then contact-rich manipulation without a weld proxy.

Before each sprint, check this list and the [reuse audit](https://github.com/H-Brian/nightbench/blob/main/experiments/bin_checks/AUDIT.md). Reuse public tasks and existing tools. Defer generic simulator rankings, new simulation infrastructure, and broad reward leaderboards. Expand only if paired evidence changes a decision beyond a simple control. If errors disappear at realistic tolerances, document that result before pursuing a bug. The longer-term proposals below remain a backlog. The following track runs alongside the core work.

## Changing instructions and physical contact

**December 25, 2026.** When a robot keeps reaching after a person changes their mind, the remedy depends on which decision went wrong. When a gripper closes, a builder also needs evidence that it actually touched the object. We tested these questions in order, using existing software and published recordings.

1. **Does the old instruction still move the arm?** [LeRobot’s cube example](https://huggingface.co/blog/lerobot/language-conditioned-policies) raises a question about training bias. Its [inference guide](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/docs/source/inference.mdx#L435) also describes when accepted actions can continue. Change only when a correction arrives. Compare fresh commands against previously accepted ones, then test how much time remains to change direction in simulation. Separate a wrong fresh answer, an old command, and a correct answer arriving too late. Stop short of diagnosing the published demonstration without its runtime trace.
2. **Can an SO-101 detect touch from motion alone?** Compare the gripper position requested on earlier steps with what the fingers reached. Use [SoTac](https://huggingface.co/datasets/Jingyi-Z/sotac) fingertip readings as an independent reference. Hold out whole objects and recordings. Compare with simple gripper position and motion rules. Count false contact alarms, misses, timing, and release errors. Check whether the data support a separate test of force. [ExTra](https://arxiv.org/abs/2612.24864) uses motor effort and dynamics. Our simpler test asks what ordinary motion logs can reveal. Contact alone cannot establish a successful pickup.

**Results and decisions.** [Changing instructions](studies/instruction-changes/) immediately before acceptance left zero old commands in 16 paired software settings. Just after acceptance, 4–28 remained. Check the origin of each command before retraining. The [learned follow-up](studies/learned-redirection/) traced commands and movement separately. In all 192 immediate changes the fingertip initially moved away even with zero old commands. The same first command from rest moved toward the new target. Eight old commands delayed some reaches, but the difference missed the preset threshold in one training run. Both orders reached 192/192 by 960 ms. Neither timing nor training coverage cleared the decision rule. The [Drake replication](studies/redirection-drake/) matched every reach time. Changing the numerical method in both simulators pushed 17 delayed reaches from 640 to 660 ms and flipped the timing decision. Reducing the step to 1 ms restored the original decision. Report the method, step, and time margin. Close this simulation series. Revisit with synchronized measurements of joint speed, commands, and instruction changes on a physical arm.

[Gripper contact](studies/gripper-contact/) reached 91.1% balanced accuracy with position alone across three object families. Neither tracking error nor the extra model cleared the advance rule. Use position as a review cue only. Require empty and loaded closures at matched openings before testing transfer to a bare gripper.

Three follow-ups stay on the backlog. Test when to [recheck a remembered location](https://news.mit.edu/2026/new-form-memory-helps-robots-learn-complex-skills-1201) after a hidden object moves, whether [near misses](https://arxiv.org/abs/2612.30370) are worth keeping at a fixed demonstration budget, and whether [visual failure warnings](https://arxiv.org/abs/2612.35168) also fire during successful grasps that briefly obscure the object. Keep these studies at Rumi until a repeatable result changes a builder’s decision.

## Emerging Technology Experiments

Rumi Robotics explores ideas from outside robotics. Nightbench is the open-source toolkit where repeatable checks can become useful to other builders. A promising experiment can start without a planned product feature.

Choose a pilot for the decision it could change. The lab publishes exploratory studies here. Nightbench has a separate roadmap for its diagnostic and Inspect.

1. Search recent work in video, vision, small models, AI agents, mathematics, automated reasoning, software testing, and memory compression. Trace a relevant idea back to older research and forward to the closest robotics implementation. Ask what a builder could teach, move, recover, or measure differently.
2. Check prior robotics applications, code, weights, license, and compute. Credit the original method and describe the adaptation.
3. Prefer a one- or two-evening pilot. Define an independent outcome, simple baseline, cost, and reason to stop before running it.
4. Record informative failures and limits. Promote a check into Nightbench when others can repeat it and it changes a practical decision.

**Completed pilot · [Choosing calibration moves](studies/choosing-calibration-moves/)** Adapting a second step gave no consistent prediction gain over a fixed pair. Even choosing with hindsight could cut error by only 6.94% and 1.34% in the two simulations. Stop this four-size experiment. For a wider choice of motions, first measure how much improvement is possible at a matched observation and travel budget.

**Completed pilot · [Identifying motor settings](studies/motor-settings/)** The learned selector tied the halfway rule on all 54 decisions and had identical prediction error on separate movements. A wrong setting sometimes predicted movement better, and that advantage weakened on different commands. Stop this selector. Require independent hardware settings and more than one command pattern before claiming parameter recovery.

**Completed pilot · [Forecasting joint motion](studies/forecasting-vs-physics/)** A frozen T0-beta model lost to a simple delay estimate on 24 of 24 scheduled movements. Its corrections beat a constant correction to calibrated physics on 4 of 24. Stop this approach for now. Preserve original command timestamps and test simple per-joint baselines before adding a learned correction.

**Completed pilot · [Choosing moments for video review](https://github.com/H-Brian/nightbench/tree/main/experiments/frame_budget/).** A TimeTD-inspired novelty proxy helped at some budgets. Keep uniform sampling as a control, report large timing gaps alongside averages, and use complete recordings. [GAM preparation](https://github.com/H-Brian/nightbench/tree/main/experiments/event_timing/) found that 40 of 44 successful bowl attempts already had a positive cue at the start of the final four seconds. The four-sprint [GAM follow-up](studies/gam-robot-timing/) is complete; do not promote it as a robot judge.

**Training follow-up · [Can two frames teach a push?](https://github.com/H-Brian/nightbench/tree/main/experiments/demo_budget/)** Randomly keeping 5% of synthetic marker observations beat the full-data baseline in two batches. Test stronger baselines and real camera features before recommending data deletion.

**Compression update · [SO-101 follow-up](https://github.com/H-Brian/nightbench/tree/main/experiments/compress_pick/).** Extreme random thinning was sensitive to which commands survived. Use one-in-four spacing as a comparison for future camera policies. Keep original demonstrations and distinguish offline command prediction from actual pickup success.

**ACT follow-up · [Training budgets](https://github.com/H-Brian/nightbench/tree/main/experiments/act_budget/).** At equal optimizer steps, reducing starts gave little time benefit. Keep a read-only command coverage check experimental. Defer destructive compression and test full-resolution camera policies against early stopping before promoting a feature.

### Completed candidate · Can GAM identify robot events?

**[Can AI identify robot events?](studies/gam-robot-timing/)** On 12 authored MuJoCo clips, every one of 22 absent-event queries triggered GAM under four sampling/resolution settings; RGB triggered 2. No configuration cleared the frozen gate. A local positive benchmark subset ran successfully, but it did not test absent events. [Recount and protocol](studies/gam-robot-timing/). No physical validation.

**Completed on December 27.** [Does a second gripper marker catch more falls?](studies/two-gripper-markers/) On fresh simulations with one marker briefly covered and a small distractor, the backup raised in-flight detections from 0/32 to 32/32 per engine. Neither method flagged a retained load. Both already caught 32/32 with a clear view. With two similar orange objects, the guarded rule returned unknown in all 64 cases per engine. Timing errors remain. No physical trials.

**Proposed follow-up for this line of work.** Use a fixed phone camera, a marked carrier, and a soft block over a tray. Time releases and controlled lowerings independently from another view. Alternate which marker is hidden and include trials where a look-alike is the only visible object. Freeze the color calibration on separate clips. Compare the same one- and two-marker rules on every test clip, count unknowns and late alerts, and keep the experiment offline.

**Completed follow-up:** [Can a gripper marker distinguish a fall from lowering?](studies/gripper-drop-timing/) A causal relative-motion rule caught 20/24 falls and triggered on 0/24 negatives in each of two Godot physics backends (96 scored episodes, matched seeds). The preset episode gate passed; the same four marker/distractor cases were missed, and exact interval matching was worse than acceleration. Research-only, stylized camera projections and support jaws; no physical validation.


**Historical proposal (completed): detect falls with a small causal visual rule.** The two 0.2-second falls were missed by both models at the primary overlap threshold. Freeze a simple RGB/motion control, compare causal object trajectory and downward acceleration on new held-out scenes (including controlled lowering and occlusion), and score independently timed falls, false alerts, and detection delay. No future frames for a live warning; keep review-only until physical footage independently validates the method. Do not return to GAM without a materially improved checkpoint or explicit new evidence.

[Research on the web](https://rumirobotics.com/research/) · [Search the Lab Journal](https://rumirobotics.com/library/) · [Browse the experiments](https://github.com/H-Brian/nightbench/blob/main/experiments/)

## Active research

### Data and observation verification across frameworks

**Can we establish which picture, command, and recording belong together before training or accepting an agent's claim of success?** This is a narrow, practical direction for the lab, connecting our recording checks and robot-agent verification. It does not replace models, training, or physical safety systems.

[Which picture reached training?](studies/camera-frame-identity/) Two NERO export paths passed verification and disagreed on the original wrist picture at two training rows. The offline prediction test missed its improvement threshold. The [follow-up](studies/camera-frame-identity/follow-up/) found no repeated image times in 13 more recordings and no reader disagreements in the five compatible ones. Keep the source comparison as a regression test. Reopen for a second independent case where full exports pair different pictures with the same commands.

[REASSEMBLE audio](studies/reassemble-audio/) adds a check for files that open successfully but carry the wrong signal. The converter wrote compressed bytes as sound samples. We reproduced the export on 15 complete files, then checked the decoded waveforms against a second decoder. Test the detector on unrelated valid audio before considering a Nightbench warning. Verify timing separately before using sound to locate contact.

[Camera read checks](https://github.com/H-Brian/nightbench/tree/main/experiments/camera_reads/) located 2,498 failed requests in four episodes and 911 readable requests in two neighbors. Our [earlier proposal](https://github.com/H-Brian/nightbench/tree/main/experiments/upstream_data_verification/) passed 28 synthetic failure cases and 44 controls, yet it rejected 550 deliberate overlaps. We [withdrew the blanket rule](https://github.com/huggingface/lerobot/pull/4989#issuecomment-7937652957) and kept the regression cases. A verified export also retained 575 recorded commands and both decoded images exactly across three previously unexportable public episodes after one lossless retry. In the unrelated Robo-JEPA loader, an interior dropped image yielded 275/300 wrong sampled wrist-image/command pairs and swapping two images yielded 22/300; a tail-drop control yielded zero in sampled windows. These are deliberately generated synthetic cases, not prevalence or task-success estimates.

[Review timing](https://github.com/H-Brian/nightbench/tree/main/experiments/review_timing/) showed that an operator resetting a scene can make a successful placement look like a failure. Two pictures four seconds apart matched a denser check on all 67 attempts. Requiring a small vision model to agree with the color check hid both known label errors. These results support showing people the relevant pictures for review. Inspect still leaves outcome decisions to the builder.

[Testing what an image tag preserves](https://github.com/H-Brian/nightbench/tree/main/experiments/concept_tags/) gave us a reason to keep the pictures. Two pen pickups with opposite outcomes shared exactly the same tags at both levels of image detail we tried. Next, keep the decision rule fixed and change the object, background, or camera. Measure both failed pickups accepted and good examples discarded.

[Comparing two stopping points](https://github.com/H-Brian/nightbench/tree/main/experiments/review_endpoints/) revealed a different problem. In 67 of 100 public Mulligan attempts the recording contained valid readings beyond the reviewed stop. Including them changed six gripper flags in marker insertion and none in nut placement. We [proposed a check upstream](https://github.com/ankile/mulligan/pull/1) for exports that lack the original results file.

**Next steps**

- Test on another lab’s recordings with a separate marker for when a person starts resetting the scene. Decide which pictures to use before seeing the outcomes. Compare AI judgments against a simple sensor check and count both missed successes and accepted failures. Keep the final decision with the reviewer.
- Hold the timing rule fixed on another setup. Include attempts where the robot briefly gets the object into place and then drops it. Compare false alarms with missed failures at the same review workload. Keep it experimental if temporary success can conceal failure.

1. Seek independent reproduction of the reported camera ranges. Check whether builders can keep unaffected views and verify a working batch. For mislabeled tasks, compare a small local vision model against a simple movement check and the publisher’s mapping. Count wrong warnings on unchanged examples.
2. Investigate opt-in verified export with real datasets and existing editing tools. Preserve source files; separate decoded readback from actual physical synchronization. Do not silently repair or relabel.
3. Check Robo-JEPA and other converted formats on pinned compatible real examples. Document legitimate T versus T+1 state/action lengths, compare existing linters and synchronization tools, and use counterexamples such as image swaps and safe tail truncation. Report exclusions and false alerts; only build an adapter if it changes a builder's decision.
4. Connect observation provenance (which camera, recording, and timestamp) to deterministic outcome checks for robot agents. Compare simple baselines and return unknown when evidence is missing; no claim of a universal safety gate. Investigate OpenRUA and other existing robot-agent frameworks after checking what they already provide.

Small local AI models, simulator reliability, and independent bug investigations remain open research directions. Prioritize reproducible software evidence and useful upstream contributions over new standalone products. Stop or pivot if existing checks suffice or realistic failures are not established.

### Robot learning and evaluation

**Which examples help an arm learn, and how can a builder tell whether it improved?**

In [49 successful SO-101 recordings](https://github.com/H-Brian/nightbench/tree/main/experiments/training_targets/), a model could learn human corrections even when the first command in each training example came from software. Excluding later corrections changed prediction error little in the matched output-layer test and more when we concentrated on handoffs. We measured how closely the model predicted commands. We did not run the pen policy on a robot.

In a [separate SO-101 cube simulation](https://github.com/H-Brian/nightbench/tree/main/experiments/pickup_handoffs/), we tested whether students could finish a pickup alone. Keeping corrections from a second program just before the grasp yielded 406 sustained pickups in 512 matched starts, compared with 364 when we ignored those commands. With an earlier switch the difference was only five pickups. On fresh starts, restoring whole grasp examples skipped by an early handoff rule added 22 pickups in 512. The simulation supplied the cube position directly.

Next, test whether the result survives when the robot must locate the object from images. Hold the task and test starts fixed, score unassisted pickups, and track both gains and losses. Keep the recording check read-only.

In a [simulated pickup study](https://github.com/H-Brian/nightbench/tree/main/experiments/so101-next/), four evenly spaced demonstrations came within 0.1 percentage point of four chosen by a planner. The controller already knew the cube’s coordinates. We would repeat the comparison with a camera model that has to locate the cube, using equal training budgets and the same unseen starting positions.

[Changing the camera order](https://github.com/H-Brian/nightbench/tree/main/experiments/camera_routing/) also showed why we separate command predictions from completed tasks. A model’s prediction error rose sharply on recorded eraser movements. In a different model and task, each camera order produced one simulated cube lift in five starts. Those five starts leave the effect on pickup success unresolved.

In a [follow-up on unused camera inputs](https://github.com/H-Brian/nightbench/tree/main/experiments/camera_slots/), supplying a black picture changed the first shoulder target by a median 25.4° across 12 starts. In 20 separate simulated starts, the arm held the cube up 7 times with two images and 0 times with black added. On a second release, the command change exceeded a fresh random draw in 9 of 10 recorded windows. We have no task outcomes for that model. We are keeping this as a reproducible comparison until we have evidence that builders need a separate tool.

A smaller change gave a different result. When we [advanced one camera by one frame](https://github.com/H-Brian/nightbench/blob/main/experiments/camera_slots/LAG.md), arm prediction error increased in five of ten windows and decreased in five. We keep the [recording check](https://github.com/H-Brian/nightbench/tree/main/experiments/inspect_comparison/) separate from claims about model performance. The next practical test is whether a builder can use [Inspect](https://github.com/H-Brian/nightbench/blob/main/INSPECT.md) to identify a specific recording problem and decide what to do about it.

**December 26 proposal · Should we keep recovery demonstrations?** In a [June 11, 2026 interview with James Wigglesworth](https://www.youtube.com/watch?v=dg2QFyRRjfk&t=902s), the speaker suggested collecting corrective, DAgger-style demonstrations when a learned policy encounters difficulty. He also discussed the importance of demonstration quality and timing. These are practitioner claims, not an independent result. Our earlier pickup-handoff study above is a starting point, but it supplied object coordinates and did not establish the value of recovery coverage in a camera-conditioned policy.

- **Decision:** Given a fixed collection and training budget, should a builder replace some ordinary successful pick-and-place examples with examples that include a missed grasp, retry, or correction? Distinguish correction demonstrations that eventually complete the task from uncorrected failures; do not simply train on erroneous actions as desired targets.
- **One- or two-evening pilot:** Reuse a compatible existing CPU tabletop pickup/lift task and small behavior-cloning model. Check prior work (including [DAgger](https://proceedings.mlr.press/v15/ross11a.html) and the near-miss study above) and data provenance first. Compare a success-only control with a recovery-enriched set at equal demonstration duration or labeled-command count and equal optimizer steps; report both budgets and use matched collection conditions. Include a matched ordinary-demo replacement control if feasible. Train with at least three seeds, keep source runs and starts grouped across splits, then test both policies on the same held-out nominal and mildly perturbed starts (e.g. an offset object or missed initial grasp). If practical, use a lightweight camera observation and withhold true object coordinates from the policy; otherwise label the first pass a state-only feasibility test. Scripted/static corrections are a recovery-coverage test, not a replication of interactive DAgger.
- **Independent outcome:** Use simulator object identity, lift height, support/release, and sustained placement at a prespecified horizon, not the learner's reward or the demonstrator's label. Report paired gains and losses, nominal and perturbed completion rates, retries, and time to completion; keep unresolved cases separate. Start with roughly 64 paired held-out starts per stratum and record wall-clock time, CPU/GPU use, and any new collection effort. No physical robot, paid compute, or large downloads are required for the first screen.
- **Advance or stop:** Freeze a practical threshold before running (initial proposal: at least a 10-percentage-point improvement on perturbed starts across seeds, with no more than a 5-point loss on nominal starts). Report sampling uncertainty and seed sensitivity; do not promote a noisy or negative result. Stop if compatible data or native outcome checks are unavailable, the CPU budget exceeds two evenings, or recovery fails to beat the equal-budget control. If a benefit survives, check camera-conditioned and independently collected physical attempts before prescribing a collection strategy. Preserve original demonstrations. As separate later tests, compare normal versus faster expert demonstrations at matched budgets and measured task outcomes, and test whether visual feedback offsets a defined mechanical perturbation rather than assuming it removes precision requirements.

### Simulation and reality

**Which results survive a change in simulator or scoring rule?**

MuJoCo and Bullet disagreed on [35 of 256 simulated pushes](https://rumirobotics.com/#sim) when a hit meant finishing within 20 mm of the target. Changing the cutoff changes which pushes count. Neither simulator tells us on its own what a physical arm will do.

We haven’t run our own hardware trials. A future comparison could test a selection of cases where the simulators disagree alongside matched cases where they agree. We would report the final distances as well as the hit rates.

### Learned corrections on a square path

**When would a builder benefit from adding PolicyIK?** The [December 29 reBot example](https://github.com/LAN-GER/Rebot-PolicyIK/blob/dfc257204f18efd5987b02f2a9dba24fd068362f/examples/15_cartesian_square_lin.py#L83-L104) draws 160 mm squares vertically and horizontally. Its default 2 mm tolerance applies to arrival at each corner. It tells us little about the path between them. The team’s [earlier simulation](https://github.com/LAN-GER/Rebot-PolicyIK/blob/dfc257204f18efd5987b02f2a9dba24fd068362f/docs/development-notes.en.md#L32-L55) tested a single target. With a 100 g load, starting the learned correction earlier saved 128 ms while final error rose from 0.45 to 0.60 mm. Both modes used the learned policy. Each ran once.

[Turning refinement off](https://github.com/LAN-GER/Rebot-PolicyIK/blob/dfc257204f18efd5987b02f2a9dba24fd068362f/rebot_policyik_sdk/controller.py#L722-L816) also changes how the arm follows the path and confirms arrival. Instead, keep one controller and swap only [the proposed joint correction](https://github.com/LAN-GER/Rebot-PolicyIK/blob/dfc257204f18efd5987b02f2a9dba24fd068362f/rebot_policyik_sdk/motion.py#L764-L818). Compare zero correction, tuned damped least squares, and the supplied six-axis policy. The [original PolicyIK study](https://arxiv.org/pdf/2611.05372#page=9) found tuned classical control competitive on a different simulated arm.

**What we found on December 29.** In [96 simulated square trials](studies/b601-controller/test.csv), the learned and tuned classical corrections each finished all 32 of their squares. Neither showed a median advantage in tracking. The biggest errors on four loaded vertical squares occurred before the first correction.

**What changed the decision.** We kept the classical correction and varied when it compensated for the load. In [144 follow-up moves](studies/b601-controller/weights.csv), gradually increasing compensation helped all 36 lifts. When the estimated weight was 20% low, median sideways drift increased by 1.4% on descents. Keep full compensation as the general baseline. [Explore the comparison](https://rumirobotics.com/research/briefs/b601-controller/).

**Open question.** Does the lifting result survive a change of simulator? Freeze the controller settings and repeat the three weight estimates. The simulated mass was attached to the tool. Grasping and real-arm accuracy remain open.

### Robot agent verification

**When can independently checked evidence support a robot agent's claim that it finished a task?**

Our [eight connected investigations](https://github.com/H-Brian/nightbench/tree/main/experiments/robot_agent_verification/) include a new analysis of published EmbodiedBench simulated traces: 1,217 of 1,578 all-positive command sequences ended in task failure. In 680 separately staged MuJoCo renders, an explicit fixed-target and freshness check cut false confirmations from 85 to 43 but raised unknowns from 46 to 246. These are artificial stress cases, not physical tests or field error rates. We also found that simple checks sometimes match complex ones and that re-timestamped images or jointly moving references can defeat deterministic checks.

Command status and a program’s claim of task completion are separate signals. A command can execute successfully even if the gripper misses. In the [proposed CPU study](programs/agentic-robotics/), record exactly when a routine declares success. Hold back the final second of simulator contact and position data for independent scoring. Missing observations leave a claim unresolved. This study would test the saved routines in simulation only.

In parallel, trace observations through camera adapters before adding a new check. Define the scope and classify each claim as supported, contradicted, or unknown. This work does not compare language models as judges or certify hardware safety. Keep data quality, simulator comparisons, and Field Notes active.

### Agent-assisted model specialization and independent evaluation — exploratory

[Google Model Specializer](https://arxiv.org/abs/2612.25603) motivates a workflow for choosing a model and tuning strategy, checking the data, comparing simpler controls, and auditing outcomes rather than trusting the agent's conclusion. We apply the methodology independently, not Google's implementation. Related robotics systems include [Berkeley Agentic Robotics Toolkit](https://github.com/BerkeleyAutomation/Berkeley-Agentic-Robotics-Toolkit), [Robo-COP](https://arxiv.org/abs/2610.09228), [SayCan](https://say-can.github.io/), and [RoboGen](https://proceedings.mlr.press/v235/wang24cc.html). We are not proposing another general training platform.

[First CPU pilot](https://github.com/H-Brian/nightbench/tree/main/experiments/model_specializer/): SmolLM2-135M selected the requested fixed skill on 16/64 synthetic held-out instructions; dev-selected prompting scored 11/64, a fitted frozen-base head 22/64, and partial fine-tuning 15/64. A traditional text classifier scored 43/64 and a rule-plus-model hybrid 42/64; the text classifier failed every indirect request. A selective rule completed 32/32 attempted tasks and abstained on 32. The 320 actual MuJoCo trials shared a coordinate-aware pusher, not an SO-101 or camera policy. On all ordinary scenes, even a wrongly selected skill could succeed on its own terms. The reference labels know the actual requested goal.

**Next:** use independent instructions, a stronger local model, a compositional parser, and goal clarification, with a separate development set and untouched final test. Score intended task completion, wrongly selected skills, abstention, latency, and budget separately. Expand to camera-based feedback only once the language interface is reliable. Keep this work exploratory while testing AI-written routines, checking recordings, and investigating upstream regressions. Stop if simple existing approaches suffice.

## Ongoing Field Notes

[Field Notes](https://github.com/H-Brian/nightbench/blob/main/FIELD_NOTES.md) cover specific software problems wherever we find them. Our first two trace a dropped picture through a training batch and check how rounding makes a still sensor appear to move. Each links to earlier work and reproducible tests. Our [video merge study](https://github.com/H-Brian/nightbench/tree/main/experiments/merge_intervals/) distinguishes read errors, wrong returned pictures, and edits that fail even when commands load. We are investigating offline comparisons with original recordings as an optional Inspect feature. We also have an [external replication of the dropped-picture case](https://github.com/huggingface/lerobot/pull/4989#issuecomment-7902006929).

## Exploratory questions

These are ideas for future tests. The links give background on what prompted each question.

- **Small local models.** On one computer, can a compact model that receives [fresh images more often](https://rumirobotics.com/primer/#local) beat a larger model using older images? Compare pickups, response time, and memory use.
- **Embodied intelligence.** If we [change the words](https://rumirobotics.com/primer/#views) and hold the scene fixed, will the arm pick the requested object? Swap the objects’ positions to test whether the arm simply favors one spot.
- **Autonomous improvement.** Can an arm use a previous miss to do better on a new attempt? Our [timing experiment](https://github.com/H-Brian/nightbench/tree/main/experiments/visual_timing/) used a fixed rule and tested no learning from mistakes.
- **Alternative architectures.** When can a small language model [selecting from a set of movement skills](https://rumirobotics.com/primer/#pretrained) match a model that predicts commands directly? Include a simple keyword rule for comparison.

## Beyond LeRobot: exploratory cross-ecosystem agenda

*Landscape review, December 21, 2026. Proposed investigations, not completed Nightbench experiments or validated product gaps.*

Better robot AI does not eliminate the need to test the software around it. A policy (a model or program that chooses a robot's actions) can produce a perfectly sensible command that is misinterpreted by an adapter, controller, or simulator. Likewise, an AI-written skill can report completion without accomplishing its task. The same independent testing approach that we use for recordings can investigate these boundaries. Our initial focus remains affordable robots, public artifacts, and CPU-friendly, reproducible checks. We are not committing to a new standalone product or replacing our existing Inspect work.

### 1. Robot-command compatibility

**Question:** Does the command the model intended retain its meaning all the way to the robot? Joint ordering, angles in degrees versus radians, relative versus absolute movement, gripper direction, and coordinate frames can all cause valid-looking commands to behave incorrectly.

- [OpenPI](https://github.com/Physical-Intelligence/openpi) / [ALOHA issue #606](https://github.com/Physical-Intelligence/openpi/issues/606): historical discussion of the ordering of joint and gripper inputs.
- [OpenPI issue #899](https://github.com/Physical-Intelligence/openpi/issues/899): a closed report of dimension and unit compatibility problems with a Pi0/LeIsaac/SO-100 integration. The reported symptoms and suggested causes are leads, not our own confirmed diagnosis.
- [OpenVLA](https://github.com/openvla/openvla), [Octo](https://github.com/octo-models/octo), and [Open X-Embodiment](https://github.com/google-deepmind/open_x_embodiment): meaningful differences in action representations, data conventions, and conversions are worth examining.
- Existing infrastructure overlaps substantially: [Policy Space](https://github.com/X-Square-Robot/policy-space) defines interfaces for observations, actions, and evaluation; [XPolicyLab](https://github.com/XPolicyLab/XPolicyLab) integrates policies with common deployment and evaluation interfaces; [RoboPolicy Gateway](https://github.com/browingkourtsr122-oss/robopolicy-gateway) provides command checks and replay. We should use or contribute to existing interfaces rather than build another generic gateway.

**First test:** Select two accessible adapters, pin their revisions, and compare historical problem cases with current and clean configurations. Exercise the actual conversion code with known joint, gripper, and coordinate commands. Use a documented reference or an independently computed expected result, not merely round-tripping through the same implementation. Compare against ordinary schema, dimension, and range validation; record the exact affected fields, intended and interpreted values, and false alarms. Use simulation or mock controllers only. If the existing checks already catch the problem, prefer a regression test or upstream contribution to another tool.

### 2. AI-generated robot skills and small models

**December 27 update.** The [first proposed test](programs/agentic-robotics/) focuses on saved programs that can run on a laptop CPU. Comparisons between language models remain a longer-term question.

**Question:** Can a robot-control program written by an AI agent be treated like software that has tests, rather than relying on a successful demo or the agent's own claim that it finished?

[OpenRUA](https://github.com/terminalworld/OpenRUA) connects coding agents to native ROS 2 interfaces and records benchmark runs, transcripts, and workspaces. [Kinex](https://arxiv.org/abs/2612.12448) explores reusable AI-generated skills and programs that can execute without further language-model calls. Both are relevant prior work, not evidence that the proposed Nightbench checks are unique.

Start with accessible, frozen programs or public examples. In simulation, vary starting poses, object positions, stale observations, missed grasps, and interrupted commands. Measure verified task completion, false completion claims, recovery attempts, and resource use. Include unmodified controls, simple scripted or keyword baselines, and held-out variations. Later, compare small local models against larger ones under the same task and timing budget. Credit existing benchmarks and recovery tests; do not create a new benchmark unless a practical gap remains. No hardware or fresh large-model experiment is required to begin investigating frozen code.

### 2a. Deterministic controls for robot agents

**Question:** Can an independent rule engine stop an agent from executing the wrong sequence of otherwise permissible robot actions, without blocking useful behavior or relying on another language model to judge every decision?

This is inspired by [AWS Greenlight for Agents](https://docs.aws.amazon.com/greenlight/latest/userguide/what-is-greenlight.html), which checks policies and enforces approved tool-call rules outside the model. The analogy is task-level control, not a claim that enterprise authorization alone can guarantee safety in physical environments. Consider an agent asked to sort a cube: a permitted gripper command and a permitted lift command can still be wrong in sequence, when an observation is stale, or when a grasp has not been verified. A reported successful action is not proof that the cube was moved.

There is close prior work. [RoboGuard](https://github.com/KumarRobotics/RoboGuard) combines language-model grounding with formal specifications and plan synthesis; [SafeGate](https://arxiv.org/abs/2604.05427) proposes deterministic execution gates and task safety contracts; [ROSMonitoring](https://autonomy-and-verification.github.io/tools/ros-mon) checks robot software at runtime; [SafeOrchestrate](https://arxiv.org/abs/2611.09364) applies runtime constraints to agent-directed physical systems. Existing projects including [ros2_control](https://control.ros.org/) and the command-interface tools above already enforce various motion bounds and validate commands. The proposed niche is a small, offline-testable task-level checker for affordable robot builders, ideally a contribution or plugin to existing software rather than a new controller. Whether it is needed has not yet been established.

#### Backlog for robot-agent controls

**Scope:** One private, CPU-first experimental sprint; no physical actuation, model training, paid APIs, or requirement to deploy a new product. The deliverable is evidence and runnable tests, not a safety certification.

1. **Investigate actual interfaces and prior work.** Inspect pinned source, runnable examples, tests, and issue threads for SafeGate, RoboGuard, ROSMonitoring, OpenRUA, and existing command-validation tooling. Look for an accessible public manipulation trace or skill with observable task events. If the relevant interface already implements equivalent checks, reproduce its behavior and look for a specific missing regression instead.
2. **Define the task and independent reference.** Use a tabletop pick-and-place task with a clearly stated goal. Specify what is observable and what remains unknown. Predefine allowed transitions (observe, request grasp, establish grasp evidence, move, release at target, confirm placement), freshness and session identity requirements, and a bounded retry policy. Obtain evidence from simulated state or a trusted test harness, not the agent's own declaration. Keep exact rules and reference labels separate from the checker's implementation. Include legitimate alternate action orders and recovery paths.
3. **Build a small offline prototype.** Feed typed commands and timestamped state/events to a local rule engine. Return allow, block, or unknown with the exact rule and explanation; do not forward commands to hardware. Maintain session-specific history and invalidate stale or missing evidence. Test ordinary valid actions, same-action/different-history pairs, duplicated or out-of-order events, failed grasps, unsupported commands, resets, and stale observations. First use actual public examples where available; deliberately constructed fixtures must be labeled synthetic, not presented as observed failures.
4. **Run controlled comparisons.** Replay identical traces through an unchecked baseline, a simple schema/range/freshness checker, and the stateful rule engine. If a suitable locally runnable language model is already available, add a repeatable LLM-judge baseline and a hybrid with deterministic final enforcement. Otherwise explicitly defer these arms, rather than simulate their results. Use identical evidence, separate rule-development cases from held-out cases, include clean and ambiguous controls, and report both missed violations and false blocks (and unknowns separately). Measure decision latency locally. When possible, test whether a real adapter alters the meaning of an already-permitted command; enforcement must cover the command actually delivered.
5. **Test sequences, then consequences.** Exhaustively enumerate a small finite state model or use an available solver such as [Z3](https://github.com/Z3Prover/z3) to find whether any modeled permitted sequence violates the declared rules; state the bounds, assumptions, and counterexamples. If a compatible CPU simulator and task are usable, run paired starts with the unchanged controller and the guarded version, scoring actual object placement, retries, unnecessary denials, and recovery. Otherwise stop at offline trace verification and label that limit. Blocking an action is not equivalent to completing the task.
6. **Decide whether to keep, contribute, or stop.** Before turning this into a tool, require evidence of a practical gap not already addressed by the closest working baseline. A useful first milestone is catching a documented or faithfully reproduced sequence-level mistake missed by simple per-command validation, while retaining all agreed clean controls in the held-out test. Report the denominator, limitations, and any counterexamples; a result on synthetic fixtures alone only warrants a proof of concept. If existing software already covers it, prefer a reproducible regression or integration. If it fails or adds too many false blocks, report the null result and return to the other investigations.

**Outputs:** A concise plain-English experiment README, pinned sources and dependencies, runnable code, automated tests, derived metrics, and a short keep/pivot/stop decision. Track offline rule enforcement, simulated task success, and real robot safety as different outcomes. Do not claim that a deterministic decision, bounded proof, or simulation establishes physical safety. Sensor correctness, concurrency, actuator behavior, and bypass-resistant integration remain distinct concerns. Keep the broader research agenda and existing Nightbench tools intact.

### 3. Simulation reproducibility

**Question:** Can we reproduce a successful demonstration by executing its commands, rather than simply resetting the robot to each recorded position?

[ManiSkill issue #1372](https://github.com/mani-skill/ManiSkill/issues/1372) documents action-replay divergence on a dynamic task; a maintainer explains why state replay can avoid accumulated simulation differences. [robomimic](https://github.com/ARISE-Initiative/robomimic) already supports playback of demonstrations. Compare these modes on existing public artifacts, keeping the task, starting state, and controller fixed. Measure first divergence, end-effector deviation, object motion, and final task score. Check relevant simulator and dependency versions. A prettier replay is not necessarily evidence of a reproducible policy; discrepancies also need not imply a simulator bug.

### 4. Virtual robot model verification

**Question:** Do two published descriptions of the same robot actually specify equivalent motion and constraints?

[Source Robotics](https://github.com/Source-Robotics/robot_descriptions) provides URDF and MuJoCo descriptions of desktop robot arms including PAROL6. Start with PAROL6 and SO-101 where compatible descriptions are available. Compare named joint positions, end-effector transforms, gripper motion and limits, collision geometry, and relevant actuator parameters. Account for intended differences in configurations and conventions. [urdf2any](https://github.com/syundo0730/urdf2any) already converts formats and checks parity with reference importers. Build on that work; any future registry should record tested configurations and revisions, not claim that virtual equivalence proves real-robot accuracy.

### 5. Field investigations beyond one ecosystem

[MoveIt 2 issue #3778](https://github.com/moveit/moveit2/issues/3778) reports commanded acceleration exceeding configured limits by as much as 2.75 times in a mock-hardware setup. This is a candidate for independent reproduction and checking which limits apply at each interface, not a verified Nightbench result. ROS 2 data timing and synchronization also deserve attention where specific reports warrant it, but [rosbag-doctor](https://github.com/sylvesterkaczmarek/rosbag-doctor) already offers recording diagnostics.

Look for documented, consequential reports, reproduce the smallest useful case, compare old and fixed revisions, test clean counterexamples, and contribute regression evidence to existing projects when it improves their work. Avoid asserting hardware safety from software-only tests.

### Priorities and decision rules

| Direction | Feasibility at home | Qualitative potential |
|---|---|---|
| Command semantics and adapter compatibility | High | Very high |
| AI-written skills and regression tests | Medium–high | Very high |
| Deterministic robot-agent task controls | High for offline checks | Very high (hypothesis) |
| Simulation replay and reproducibility | High | High |
| Virtual robot model validation | High | High |
| Independent bug investigations | High | High |

These are working judgments, not market validation. The current priorities above govern sprint selection. This list concerns software compatibility. The wider lab program includes learning, control, recovery, and verification. Prioritize results that change a builder's decision. Stop or pivot if existing tests suffice, realistic failures cannot be reproduced, or the proposed improvement cannot beat a simple control. Record null results too.

## How we evaluate a result

1. Pick a decision someone building a robot faces. Check existing tools, open fixes, and published tests first. State which unanswered question could change the decision.
2. Identify a simple comparison. Match the inputs, starting positions, time limits, and scoring rule where the setup permits it.
3. Say which part of the system we tested. A changed command, a simulated pickup, and a real pickup are different measurements.
4. Link the exact versions and explain which calculations can be repeated from saved outputs. Give credit for earlier reports.
5. Record failed attempts, uncertainty, and conditions where the result might change. A single useful finding can stand on its own.

Have a reproducible example? [Open an issue](https://github.com/H-Brian/nightbench/issues/new) with public inputs, the software revision, and what surprised you. Please omit private data and credentials.
