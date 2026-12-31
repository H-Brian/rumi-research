# Two simulators agreed. A 20 ms difference changed the verdict.

**December 25, 2026 · Paired simulation study · MuJoCo 3.4.0 and Drake 1.47.0**

[Original test](../learned-redirection/) · [Plain-English brief](../../briefs/learned-redirection.md) · [Plan](PLAN.md) · [All pairs](pairs.csv) · [Results by setting](results.json)

We asked whether the [earlier result](https://github.com/H-Brian/rumi-research/tree/fbb14aceebf09f2d49977be8fd6f9439e4cb36ad/studies/learned-redirection) survived a second physics engine. Drake matched the original MuJoCo reach time at every 20 ms observation for all 1,152 runs, including the control networks and unchanged requests. The simulated paths were very close. The maximum difference in the recorded change in distance over the first 20 ms was 0.00003 mm at the precision of our table.

In the main condition, the moving arm initially traveled away from its newly requested target in **192/192** immediate changes. Starting at the same pose with the same first motor command and zero joint speeds reversed that movement every time. The new request helped in all 192 pairs over the next eight movements, judged against the old request from the same moving state. One picture can mislead a builder about what an arm is doing.

## Changing the calculation

Each row below reports the result for **each engine separately**. Each setting reuses 32 layouts, two directions, and three initializations. We show the main controller trained on requests for either target. Every reach with an immediate switch met the 640 ms deadline. Eight earlier commands used the first 160 ms in the late branch.

| Physics calculation | Early fingertip moved away¹ | Late by 640 ms | Late by 960 ms | Late by 640 ms, per seed out of 64 | Timing rule |
|---|---:|---:|---:|---|---|
| Primary, Runge–Kutta at 10 ms | 192/192 | 166/192 | 192/192 | 54, 59, 53 | Fell short |
| Euler at 10 ms | 155/192 | 149/192 | 192/192 | 48, 52, 49 | Cleared |
| Euler at 1 ms | 191/192 | 165/192 | 192/192 | 54, 59, 52 | Fell short |

¹ More than 0.1 mm farther from the new target in the first 20 ms after an immediate switch. With Euler at 10 ms, 31 moved toward the target by more than 0.1 mm and six were within that band. At 1 ms the remaining case moved away by about 0.049 mm. The same first command from rest moved toward the new target by over 0.1 mm in all cases. Median moving changes were +2.43, +0.74, and +2.29 mm respectively.

**What changed the decision?** The original rule required an early advantage of at least 15 percentage points in each training run, with additional checks for command origin, helpfulness, and unchanged controls. That requires ten additional on-time reaches per 64. The three advantages were 10, 5, and 11 reaches in the primary comparison. The coarse Euler calculation changed them to 16, 12, and 15. The finer one gave 10, 5, and 12. The median paired delay was 180 ms throughout.

**After scoring**, we looked at the individual cases. All 17 additional late misses in the coarse Euler comparison moved from 640 to 660 ms, exactly one control sample. The one extra miss with finer steps made the same transition. We kept the original deadline and outcome. Two engines can agree on an answer that depends on how they calculate the motion between commands.

## What reproduced

The replication required a helpful fresh response with a sign reversal from rest in at least 95% of early cases per initialization. The primary comparison met this rule, as did fine Euler. Coarse Euler fell short. For timing stability we required unchanged original decisions and at most a five-point change in early advantage per initialization between the two primary engines. That held exactly. **The original timing hypothesis still fell short.** The sensitivity runs cannot promote it.

Training on nearer-target requests alone yielded 174, 149, and 172 late reaches by 640 ms out of 192 respectively, per engine. Every first fresh response in both training conditions cleared the original eight-action comparison. All unchanged controls reached by 960 ms. No setting cleared the training-coverage rule. There was no naturally wrong answer to diagnose on these tests.

## Physical and experimental controls

1. Rebuild the six neural networks once from the original training states and MuJoCo expert labels. Use each fixed network across all settings. Check its parameter digest every time. Require the regenerated MuJoCo baseline to match every field of the original 384 pair records. The earlier study supplied code, training recipe, and measurements. We retained no original checkpoint files.
2. [engines.py](engines.py) reads the compiled Gymnasium Reacher arm constants and builds a continuous Drake MultibodyPlant. Two revolute joints and a welded fingertip carry the same masses, centers of mass, oriented inertias, damping, and armature. Drake uses unit gear ratios for reflected inertia. The original 200× motor scaling is applied once to input torque. Drake computes its own accelerations, integrates them in its Simulator, and returns the fingertip transform. Target coordinates are virtual. The unused target and collision-free scenery play no role. We check elbow angle at command samples, MuJoCo constraints, and input bounds. The sampled absolute elbow angle stayed below 1.83 radians against a 3 radian limit.
3. At 96 separate states, the largest absolute differences in fingertip position, mass matrix, and acceleration were below 6 × 10⁻¹⁷ m, 3 × 10⁻¹⁹ kg m², and 9 × 10⁻¹⁴ rad/s². This checks the model translation for unconstrained motion. Both simulations share the same physical assumptions.
4. The primary pair uses MuJoCo RK4 and Drake RK3. Each advances 10 ms twice per 20 ms command. For the sensitivity check, use velocity-first Euler in both engines with explicit damping forces, two or twenty steps per command. Disable MuJoCo’s implicit damping adjustment. In Drake the maximum step includes 10⁻¹⁴ s of rounding slack. We enforce exact 50 Hz command boundaries and count internal steps. See the [MuJoCo integration equations](https://mujoco.readthedocs.io/en/3.4.0/computation/index.html#numerical-integration) and [Drake Euler update](https://drake.mit.edu/doxygen_cxx/classdrake_1_1systems_1_1_semi_explicit_euler_integrator.html).
5. [compare.py](compare.py) changes only the three simulation callbacks in the original test. The pinned [LeRobot worker](https://github.com/huggingface/lerobot/blob/9f4476652dc4371618fcbe1607620e2e3b9e46a2/src/lerobot/inference/rtc.py#L309) still accepts and dispatches commands. Both arms provide feedback to the network. The goal, observation, switch, and replay rules are in the [original plan](../learned-redirection/PLAN.md). A reach requires three successive samples within 15 mm. The score counts the third sample.
6. We ran 6 settings × 6 networks × 32 layouts × 2 directions × 3 branches = 6,912 simulated runs. [verify.py](verify.py) separately refits and replays every schedule directly without the queue, checking the scoring tick and motion comparisons. These checks reuse the same physics implementations and scenes. They add no independent trials.

## Repeat and inspect

Run `python3.12 check.py -v` in this directory for seven offline checks. For the full run use `sh reproduce.sh` in a clean checkout with the adjacent original study, Linux x86-64, and Python 3.12. It checks source digests, fetches LeRobot and pinned wheels, and runs six CPU workers followed by three for replay. It installs only the Drake wheel and shared dependencies needed for simulation. No optimization solver, paid service, robot, rendering, or external dataset is used. The local grid took about 151 seconds including model fitting, excluding setup and teacher generation. The separate replay took about 49 seconds plus scoring. Exact floating point digests can vary across CPU builds.

In the CSV, mj and dr denote MuJoCo and Drake. The e10 and e1 suffixes denote Euler intervals in milliseconds. Initial 0 is red and 1 is blue. Before, after, and same are reach ticks following the switch point, with 99 reserved for a miss by 48 ticks. Moving and rest give changes in target distance in millimeters. Positive means farther. Gain is the smaller of progress and the advantage over the old request after eight actions, in millimeters. At least 5 mm is helpful. The early and late counters record the number of old commands. The JSON includes comparisons against the original and against MuJoCo at the paired setting.

This is a repeated test of a two-choice simulated reach using exact target locations. It cannot validate contact, real hardware, language comprehension, frequency in use, or a particular safety response. Record physics method, step size, command rate, and the margin to the deadline before making a training decision.
