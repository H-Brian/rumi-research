# Robotics research, explained

December 31, 2026 · Rumi Robotics · H. Brian · [Illustrated field guide](https://rumirobotics.com/field-guide/) · [Research agenda](AGENDA.md#research-program)

A robot misses the opening. Did it see the wrong spot, move too late, or lose its grip? Start with one mistake and explore twelve questions in robotics, from the mechanics of a hand to the way people trust machines.

[The State of Robotics · Seven chapters and four decisions](https://rumirobotics.com/primer/#state-of-robotics) · [Seven methods](#seven-methods-for-a-missed-pickup)

## Is Robot Learning Over?

[Chris Paxton](https://itcanthink.substack.com/p/is-robot-learning-over) argues that general models could take over a growing share of robotic perception, reasoning, and programming. A planner that finds the right cup still depends on software or a person to move the gripper. If the cup slips, better sensing and a short local feedback loop may help more than another planning step.

Give a general model and a specialist the same task and motion tools. Record what each sees, the demonstrations it used, every retry, time waiting for a reply, and human help. Try a fresh object and an unfamiliar instruction. Then change the share of the work that each job represents.

[Try the workload lesson](https://rumirobotics.com/primer/#workload-lab). The [published SO-101 trials](https://arxiv.org/html/2611.02497v1#S4.T2) compare five fine-tuned specialist policies. They illustrate why the mix of jobs matters. They cannot tell us whether general agents beat specialists under identical conditions. Our [research agenda](https://rumirobotics.com/research/#time-to-useful-performance) compares how quickly a builder can reach and confirm useful performance with either approach.

## What works today?

Robots can navigate Mars, assemble furniture in a lab, and follow unfamiliar written requests. A central question is how well a skill carries over to a new object, room, or machine. Researchers call that generalization. Another is how to recover when the skill fails.

**Divide the job**

On Mars, people choose waypoints for Perseverance. The rover builds a map of nearby hazards and chooses how to drive between them. Calling it autonomous makes more sense once you know which decisions it makes. [JPL · Perseverance, 2026](https://www.jpl.nasa.gov/news/nasas-perseverance-sets-off-world-record-for-total-distance-driven/)

**Learn from mistakes**

In 2023, the RT-2 team showed how learning from web images and text helped a robot act on new requests. By 2026, researchers were testing whether an AI model could work out which step went wrong and help the robot try again. [RT-2 and VLA-FixBench](https://rumirobotics.com/field-guide/#language)

**Measure the benefit**

In the RATULS trial, 770 people were assigned to three groups after a stroke. On the main measure of arm function at three months, the researchers found no clear advantage for the robot training over either comparison. A machine can deliver an exercise without improving that outcome. [Rodgers et al. · The Lancet, 2019](https://pubmed.ncbi.nlm.nih.gov/31128926/)

**Beyond the workbench**

The field also asks how to power a robot for longer, make devices small enough to travel inside the body, and decide who is responsible for harm. Compare two snapshots of the questions researchers considered important, eight years apart.

[Science Robotics · 2018](https://pubmed.ncbi.nlm.nih.gov/33141701/) · [Science Robotics · 2026](https://doi.org/10.1126/scirobotics.aej7050)

## Twelve research questions

This is a selective introduction, weighted toward robots that handle objects. We paired earlier work with later studies that sharpen a question or expose a limit. The pairs often use different machines and tasks. We label preprints, which can change before peer review. Study results belong to the authors. The open questions and proposed comparisons are Rumi’s interpretation.

1. [Bodies and senses](#1-bodies-and-senses) — What can a robot know about the world?
2. [Movement and control](#2-movement-and-control) — How do you turn a plan into motion?
3. [Learning and reasoning](#3-learning-and-reasoning) — How does a robot learn a skill?
4. [Reliability and people](#4-reliability-and-people) — What happens outside the lab?

## 1. Bodies and senses

**What can a robot know about the world?**

A hand, a camera, and a fingertip sensor give a robot very different kinds of information. Some problems get easier when an engineer changes the shape of the hand.

### 01 · Mechanics & soft robotics

**Can the hand itself do some of the work?**

A stiff finger needs accurate positioning to hold an egg. A flexible finger can bend around it and spread the pressure. Engineers call this ability to yield under force compliance.

- [Shepherd et al. · Multigait soft robot](https://pubmed.ncbi.nlm.nih.gov/22123978/) · PNAS, 2011 · Hardware. Air flowing through channels in a flexible body produced several ways of moving. The material and the sequence of inflation worked together.

- [Wang et al. · FlexiRay](https://www.nature.com/articles/s41467-025-67148-y) · Nature Communications, online 2025 · Hardware. A flexible hand combined deformation sensing with grip adjustment. The authors demonstrated grasps on objects including bread and an egg. How much each component contributed is a separate question.

**Still open**

When is a softer fingertip enough, and when does a job need active force control? Try the same objects after the fingertips have worn down.

### 02 · Perception & mapping

**How can a robot map a room while it moves?**

As the camera moves, a doorframe slides across the image. The robot uses those changes to estimate its own motion and build a map at the same time. Researchers call this simultaneous localization and mapping, or SLAM.

- [Mur-Artal et al. · ORB-SLAM](https://arxiv.org/abs/1502.00956) · IEEE Transactions on Robotics, 2015 · Camera sequences. The system tracked distinctive points in camera images. Recognizing a place on a return visit let it correct drift that had built up along the route.

- [Murai et al. · MASt3R-SLAM](https://openaccess.thecvf.com/content/CVPR2025/papers/Murai_MASt3R-SLAM_Real-Time_Dense_SLAM_with_3D_Reconstruction_Priors_CVPR_2025_paper.pdf) · CVPR, 2025 · Camera sequences. A model trained to infer 3D structure helped build denser maps in real time from one camera on a desktop with an RTX 4090. A good reconstruction on recorded sequences still leaves the problem of navigating around moving people.

**Still open**

Which clues can a robot trust when someone moves a chair it used as a landmark, or when a blank wall offers few clues at all?

### 03 · Grasping & touch

**Can a robot feel when a plug gets stuck?**

The fingers hide the tip just when alignment matters most. A camera can guide the approach. Pressure, tiny vibrations, or a change in grip can tell the robot what happens at contact.

- [Dong et al. · Cable manipulation with a tactile-reactive gripper](https://www.roboticsproceedings.org/rss16/p029.html) · RSS, 2020 · Hardware. Sensors in the fingertips helped a robot follow a meter of loose cable, adjusting its grip as the cable slid. Following a cable and seating a plug require different contact decisions.

- [Zorin et al. · TacO](https://arxiv.org/html/2605.21976v2) · 2026 preprint · Hardware. With the prongs of a 3D-printed plug hidden, a robot trained with a contact microphone completed 7 of 10 insertions. Training on the same demonstrations with that signal removed produced 2 successes in 10 attempts. The benefit varied across sensors and tasks.

**Still open**

Would a vibration cue help a cheap gripper back off and realign on a different socket? Ten attempts per condition leave considerable uncertainty.

## 2. Movement and control

**How do you turn a plan into motion?**

A route tells the robot where to go. Feedback means measuring what actually happened and correcting the next move. In a crowd, the best route also depends on everyone else.

### 04 · Geometry & motion planning

**Can the whole arm get there?**

The tip may reach the cup while the elbow hits a shelf. Inverse kinematics finds joint angles that put the tip in place. Motion planning finds a way to get the entire arm into that pose.

- [LaValle · Rapidly-exploring random trees](https://lavalle.pl/papers/Lav98c.pdf) · 1998 technical report · Algorithm. A search tree grows from reachable positions toward sampled ones. This gave planners a practical way to explore the many joint combinations of a robot arm.

- [Ramsey et al. · Collision-affording point trees](https://roboticsproceedings.org/rss20/p038.html) · RSS, 2024 · Computer experiments. Organizing the 3D points seen by a sensor so a processor can check many at once sped up collision checks in the authors’ tests. The planner can still miss obstacles that the sensor never saw.

**Still open**

When the scene changes quickly, is the next millisecond better spent computing a path or collecting a fresher view?

### 05 · Control & locomotion

**How does a robot keep its balance?**

Each foot can push only where it touches the ground. A controller can predict what several pushes will do, make the first correction, then measure and plan again. This is model predictive control.

- [Di Carlo et al. · MIT Cheetah 3](https://dspace.mit.edu/entities/publication/bc8c7e1e-5830-443f-a879-787947111fcf) · IROS, 2018 · Hardware. A simplified model made it possible to recalculate how each foot should push on the ground while a four-legged robot moved.

- [Hoeller et al. · ANYmal parkour](https://doi.org/10.1126/scirobotics.adi7566) · Science Robotics, 2024 · Hardware. A four-legged robot learned skills such as climbing over obstacles and combined them to cross a course. It had to estimate the terrain as well as control its legs.

- [Schperberg et al. · MOBIUS](https://roboticsproceedings.org/rss22/p024.html) · RSS, 2026 · Hardware. One two-legged machine walked, crawled, climbed, and rolled. The design gave its controller several ways through an obstacle. The three studies used different robots and courses.

**Still open**

Which strategy still works on loose footing, with a tired battery, or after a sensor loses sight of the next step?

### 06 · Multi-robot systems

**What if every robot wants the same aisle?**

The shortest route for every cart can create a traffic jam. A longer path for one cart might let the whole warehouse finish more orders. This is a problem in computer science as much as mechanics.

- [Wurman, D’Andrea & Mountz · Warehouse coordination](https://aaai.org/Papers/AAAI/2007/AAAI07-282.pdf) · IAAI, 2007 · Engineers’ deployment report. The Kiva team described how robots brought shelves to human pickers in a purpose-built warehouse. The layout and the division of work were part of the solution.

- [Zang et al. · Online guidance for multi-agent path finding](https://ojs.aaai.org/index.php/AAAI/article/download/33614/35769) · AAAI, 2025 · Simulation. In a simulated warehouse with 600 agents, changing route guidance with traffic raised completed goals per time step from 6.42 to 8.66 on one map. Translating that into orders per hour requires travel, loading, and waiting times.

**Still open**

Do the gains survive when carts stop to charge, people cross the route, and one broken cart blocks an aisle?

## 3. Learning and reasoning

**How does a robot learn a skill?**

A policy is a rule for choosing what to do next. A robot can copy a person, learn by trying things, or use knowledge from images and language. Many systems combine all three.

### 07 · Imitation learning

**Which examples should a person show?**

Copying a teacher works best when the robot sees situations it knows. If its first reach is a little off, it may get a view the teacher never saw. Even a large collection of perfect pickups can leave out the moment a correction matters.

- [Ross, Gordon & Bagnell · DAgger](https://proceedings.mlr.press/v15/ross11a.html) · AISTATS, 2011 · Theory and experiments. Let the learner act, then ask the teacher what to do in the situations the learner actually reaches. This changes which examples go into training.

- [Chen et al. · Escaping the Diversity Trap](https://proceedings.mlr.press/v306/chen26cy.html) · ICML, 2026 · Hardware. With a fixed budget, the authors repeated examples at core positions, then expanded to difficult cases. Their method beat broad sampling in their tests. They changed the training procedure too, so repetition alone cannot take all the credit.

- [Sirigiri et al. · FAKTUAL](https://arxiv.org/abs/2603.11634) · 2026 preprint · Dataset selection. The authors reported that selecting varied motions from existing recordings beat random selection. They could inspect the entire motion before selecting it. A person deciding what to record next lacks that information.

**Still open**

With time for four more examples, should a builder repeat a tricky pickup or demonstrate a new position? Choosing from a library and collecting new examples are different decisions.

### 08 · Reinforcement learning & recovery

**Who puts the pieces back after a miss?**

In reinforcement learning, a score called a reward encourages some actions over others. A real robot also needs another chance to practice. After a failed lift, the cube may be wedged against a wall. Someone has to move it.

- [Walke et al. · Don’t Start From Scratch](https://proceedings.mlr.press/v205/walke23a.html) · CoRL, proceedings 2023 · Robot learning. A robot used experience from earlier tasks to learn both a new skill and a way to restore the starting setup. Learning to reset made further practice possible.

- [Luo et al. · Human-in-the-loop reinforcement learning](https://doi.org/10.1126/scirobotics.ads5033) · Science Robotics, 2025 · Hardware. People intervened during training to correct the robot. The team showed this could teach precise assembly and coordinated two-arm skills. Human correction has a time cost that a final success percentage can hide.

**Still open**

When a grasp slips, does one more attempt finish more jobs per hour than a reset? Count human help, time spent putting things back, and any damage.

### 09 · Vision, language & action

**Does understanding a request mean the robot can carry it out?**

A vision-language-action model, or VLA, takes in a picture and a request and produces robot actions. Finding the smallest cup tests one ability. Getting a secure hold on its thin rim tests another.

- [Zitkovich et al. · RT-2](https://proceedings.mlr.press/v229/zitkovich23a.html) · CoRL, 2023 · Hardware. Training on robot actions alongside images and text from the web helped with unfamiliar requests, including placing an object on a given symbol. The robot still needed examples of physical movements.

- [Yan et al. · VLA-FixBench](https://proceedings.mlr.press/v306/yan26r.html) · ICML, 2026 · Simulation and hardware. The team tested how well 20 models that read images and text could spot errors in perception, planning, and movement. They tested ways to return to an earlier step. Human experts supplied the study’s upper estimate of possible gains.

**Still open**

Can a model tell that a cup slipped, choose a safe place to restart, and finish the job? Naming the error and fixing it need separate tests.

## 4. Reliability and people

**What happens outside the lab?**

Moving from a simulation to a workbench changes the physics. Moving from a workbench to a public space changes who bears the cost of a mistake. Both moves need evidence.

### 10 · Simulation & transfer

**Can a simulator tell us what to build?**

A simulator lets researchers repeat a difficult start many times. A real motor can respond late and a real fingertip can slip. A useful simulation may still tell us which idea to try first even if its success rate is optimistic.

- [Peng et al. · Dynamics randomization](https://xbpeng.github.io/projects/SimToReal/index.html) · ICRA, 2018 · Simulation to hardware. Varying properties such as action timing during simulated practice helped a real arm push a puck. Timing was especially important in their tests. Lifting adds a different challenge because losing contact can drop the object.

- [Jain et al. · PolaRiS](https://roboticsproceedings.org/rss22/p062.html) · RSS, 2026 · Simulation and hardware. The team reconstructed scenes from video and compared 600 physical trials with more than 93,000 simulated trials. Their method improved agreement on which policies ranked higher. It also used simulated data in training.

- [Hickok · SO-101 Bench](https://arxiv.org/abs/2610.36420) · 2026 preprint · Simulation and hardware. On one low-cost arm setup, five policies kept their overall order across simulated and physical tests even though the simulator overestimated success. This is a separate experiment on a different system.

**Still open**

When a new gripper changes friction, will the two best methods swap places? Carry the same starting positions and scoring rule over to the physical test.

### 11 · Human–robot interaction

**When will a person question a robot?**

A person can be the last chance to catch a bad instruction. Researchers need to see what people actually do when a machine points the wrong way. A questionnaire about trust only answers part of that question.

- [Robinette et al. · Overtrust of robots](https://doi.org/10.1109/HRI.2016.7451740) · HRI, 2016 · Staged evacuation. All 26 participants who completed the main exercise followed the robot to a valid exit. Half had seen it take a detour earlier. Following directions alone cannot explain why each person complied.

- [Holbrook et al. · Catastrophic overtrust in unreliable robots](https://doi.org/10.1016/j.chbah.2026.100423) · Computers in Human Behavior · Artificial Humans, 2026 · Virtual reality. In a 298-person study, most people given bad directions by the robot followed it toward simulated danger. This extended the earlier question to misleading advice. One author worked on both studies.

**Still open**

Would showing uncertainty or giving a clear alternative help people reject bad advice? These studies cannot tell us how often people would comply in a real emergency.

### 12 · Experiments & benchmarks

**What does “better” mean?**

One lab might count a job as complete when the robot releases the object. Another might wait to see whether it stays put. A benchmark is a shared test. The choice of task, start, and scoring rule determines which claim the result can support.

- [Heo et al. · FurnitureBench](https://roboticsproceedings.org/rss19/p041.html) · RSS, 2023 · Hardware and dataset. Printable parts and specified starting conditions let different labs attempt the same furniture assembly tasks. Tight control makes comparisons easier, while limiting the range of surprises.

- [Atreya et al. · RoboArena](https://proceedings.mlr.press/v305/atreya25a.html) · CoRL, 2025 · Distributed hardware trials. Evaluators chose tasks in their own settings and compared pairs of attempts without knowing which policy produced each. Over 600 paired comparisons across seven policies addressed relative preference. Both attempts could still fall short of the job.

**Still open**

Would the winner change if we required the object to stay put after the gripper left, charged for resets, and tested in a new room?

## Reading a result on a real robot

**How good is this robot?**

It depends on the job. In ArmnetBench, researchers adapted the same starting model, π0.5, separately for two tasks on a pair of low-cost SO-101 arms. Each task got 50 demonstrations and 30 attempts.

- Fold a tea towel — 70%

- Put a candle in a lantern and close the door — 30%

A person scored each attempt. Only a full success counted. The tasks, examples, and trained models differed, so the gap cannot tell us why one job was harder. Ask which job you need done before using a score to choose a robot.

[Selvaraj et al. · 2026 preprint, Tables 4 & 6](https://arxiv.org/pdf/2607.24481) · [ArmnetBench v0.1 · Data and videos](https://armnet-dev.github.io/armnetbench-v0.1/)

## Where Rumi fits

**What can we improve on the same arm?**

Rumi Robotics is H. Brian’s independent applied research lab. We combine robotics research, computer science, and mathematics to expand what robots can learn, where they can work, and what they can do for people. Affordable arms give us a place to start. When money, examples, and computing power are limited, which software change is worth making? Our evidence so far comes from simulations, software tests, and public robot recordings. Our own hardware trials are still ahead.

### Should we repeat a lesson or try something new?

Two papers give what sound like opposite answers. Chen and colleagues found value in repeating key examples before branching out. Sirigiri and colleagues found value in variety when picking from a library. The difference matters to a builder. You can watch an existing recording before choosing it. You have to pick a new starting position before you know how the attempt will go.

In our earlier Nightbench simulation, choosing four extra positions with a planner beat choosing at random by 75 successful lifts across 1,920 matched trials. Simply spacing the positions evenly came within two lifts of the planner. The controller was given the cube’s location. What if it has to find the cube in a picture?

[Compare the papers](https://rumirobotics.com/field-guide/#demos) · [Inspect the simulation](https://github.com/H-Brian/nightbench/tree/main/experiments/so101-next/)

### Camera follow-up

Four evenly spaced demonstrations matched the failure-guided plan at 944 lifts in 960 simulated starts. The four extra attempts needed to find misses doubled collection motion time, from 18.08 to 36.16 seconds. The arm used a calibrated camera and one red cube. [Inspect the trial data](studies/camera-practice/) · [Compare budgets](https://rumirobotics.com/primer/#budget-lab)

## Seven methods for a missed pickup

| Field | Question | Test |
|---|---|---|
| Optimal experimental design | [Which pickup should we teach next?](https://rumirobotics.com/primer/#budget-lab) | Pick a position where another demonstration could change what the arm learns. Compare it with evenly spaced starts under the same budget. |
| Information theory | [What does another camera add?](https://rumirobotics.com/primer/#minimum-evidence) | Find a success and a failure that look alike from above. Check whether a second angle can separate them after accounting for noise and delay. |
| Sequential decision theory | [When is one more try worthwhile?](https://rumirobotics.com/research/#retry) | After a miss, compare acting now, looking again, resetting, and asking for help. Each choice changes the state and the time left. |
| Control theory | [Can a small model keep up?](https://rumirobotics.com/clock-check/) | Predict where the target will be when the command arrives. Compare the result with a fresh image under the same motor limits. |
| Reliability engineering | [Which conditions break a working grasp?](https://rumirobotics.com/research/cross-simulator/#matrix) | Vary surface friction, position, and rotation together. Repeat the worst cases with a second simulator and log the failures each one misses. |
| Causal inference | [Did the change cause the gain?](https://rumirobotics.com/primer/#camera-lab) | Test both versions on the same layouts. Randomize which runs first. Keep the camera settings and success rule fixed or measure their effects separately. |
| Operations research | [How much work gets done?](https://rumirobotics.com/primer/#reliability) | Include charge time, retries, restocking, operator minutes, and compute. Divide verified jobs by total hours and by total cost. |

[Six research directions](AGENDA.md#research-program) · [Four studies and a hardware pilot](AGENDA.md#four-studies-and-a-hardware-pilot)

## How to interpret this year’s results

**[NVIDIA Seattle Robotics Lab](https://research.nvidia.com/labs/srl/projects/vla-iclr-2027/)** · Six of 1,162 robotics submissions matched a search for data quality or curation in titles or keywords. The count says how papers were labeled. It misses relevant work under other names.

**[Mulligan](https://arxiv.org/abs/2610.05882)** · The authors used failures and gaps in practice to guide teaching on three physical tasks. Our simulation tests a simple version and charges for the time spent finding misses.

**[Jiang and colleagues](https://github.com/ripl/ManipulationBenchmarkAudit/blob/a5ad04ab0f26d46680c4d1c24911c728d37f7d16/analysis/release_current_values/statistical_significance_pie_counts.csv)** · Of 789 LIBERO comparisons across three suites, 144 met the October significance criterion (18.3%), 165 were inconclusive, 117 improved too little to qualify, and 363 showed no gain. The June figure of 19.8% used the earlier analysis.

**[SO-101 Bench](https://arxiv.org/html/2610.36420v1#A2.T7)** · The systems ranked in the same order across 45 layouts overall. Our recount found five ranking reversals in 50 within-job comparisons. Nine layouts per job make the gaps uncertain.

**[AllenAI’s evaluation release](https://github.com/allenai/vla-evaluation-harness/releases/tag/v0.11.0)** · Correcting a camera input changed the GR00T N1.6 mean on six SimplerEnv tasks from 59.0% to 70.8%. Check the software used to run the test before attributing a gain to training.

**[Physical Intelligence’s π1 report](https://www.pi.website/blog/pi1)** · The reported horizon of nearly seven minutes uses a human expert’s task time at 50% estimated progress. Robot uptime requires its own measurement.

## Books and reviews

- [Matthew Mason · Toward Robotic Manipulation, 2018 review](https://www.annualreviews.org/content/journals/10.1146/annurev-control-060117-104848)
- [Russ Tedrake · Underactuated Robotics, course notes](https://underactuated.mit.edu/intro.html)
- [Lynch & Park · Modern Robotics, feedback control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/11-1-control-system-overview/)

## Keeping this guide useful

A new study earns a revision when it changes a practical choice, reveals a boundary, or challenges a result. Look for an independent team, the same task and scoring rule, and evidence from physical trials. Record what changed and keep contrary results visible.

[Borrowed ideas](READING.md) · [Reproduce a study](START_HERE.md) · [Beginner’s interactive primer](https://rumirobotics.com/primer/)
