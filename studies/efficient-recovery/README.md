# Can a better camera estimate help a smaller controller recover a missed grasp?

Rumi Robotics · December 31, 2026 · [Study page](https://rumirobotics.com/research/efficient-recovery/)

**Correcting the apparent position of a block helped more than increasing the size of the retry network in our main simulation.** The same small network finished seven more pickups in Jolt and 88 more in Godot Physics. Increasing network size with the raw position gained three and 26.

## What counted as success?

Every controller faced the same initial grasp and could retry once. We credited a pickup when the block’s center stayed at least 70 mm high for the final quarter-second and the outcome report was consistent. We counted unknown and conflicting reports as failures. The two engines shared layouts, so we report their results separately.

| Verified pickups | Jolt main / 1,024 | Godot Physics main / 1,024 | Jolt stress / 512 | Godot Physics stress / 512 |
|---|---:|---:|---:|---:|
| Earlier mathematical rule | 918 | 702 | 463 | 371 |
| Small network, raw position | 983 | 849 | 493 | 427 |
| Larger network, raw position | 986 | 875 | 492 | 434 |
| Geometry with a fallback | 987 | 921 | 473 | 405 |
| Small network, corrected position | 990 | 937 | 493 | 435 |
| Larger network, corrected position | 990 | 928 | 493 | 440 |
| Selective use of geometry and networks | 991 | 936 | 493 | 441 |

Only the component predicting the retry position differed in size, with 330 versus 101,762 parameters. Both networks received the same training examples and training budget. With correction, the small network recovered 433 of 435 executed retries in Jolt and 669 of 726 in Godot Physics.

The main set mixed ordinary images with visual disturbances. Every stress case had blur, an obscured or displaced landmark, or a duplicate landmark. Under stress, the corrected small model tied the corrected larger one in Jolt and trailed by five pickups in Godot Physics. The paired difference in the latter was −0.98 percentage points, with a descriptive 95% interval from −2.54 to +0.59. One task, one training seed, and a simulated gripper limit generalization.

## How much work did the robot save?

The selective method skipped both neural retry networks on 304 of 438 requests in Jolt (69.4%) and 518 of 727 in Godot Physics (71.3%). **Under visual stress, every retry request used a network.** The main tests included three false reports of a miss in Jolt and one in Godot Physics. The gripper did not retry those jobs.

Median CPU time per decision, including image analysis, went from 11.04 to 9.73 ms in Jolt and 8.53 to 7.87 ms in Godot Physics compared with always using the corrected larger network. The paired 95% intervals for savings covered zero in both engines (−0.94 to +4.24 ms and −0.35 to +2.61 ms, 64 requests each). Fewer network calls did not establish faster decisions.

## Does faster motion improve output?

We reran the physics with the corrected small model’s grasp proposals and varied retry duration. The fastest fixed schedule delivered the highest modeled throughput. In Godot Physics it gained five pickups and lost five relative to standard timing.

| Retry motion | Jolt pickups | Jolt pickups/hour | Godot Physics pickups | Godot Physics pickups/hour |
|---|---:|---:|---:|---:|
| Standard, 2.00 s | 990 | 557.8 | 937 | 452.8 |
| Fixed at pilot mean, 1.71 s | 990 | 569.1 | 939 | 467.9 |
| Intermediate, 1.65 s | 990 | 571.4 | 940 | 471.7 |
| Adaptive | 990 | 569.5 | 940 | 470.1 |
| Fast, 1.30 s | 990 | 585.7 | 937 | 485.9 |

The 5.0% and 7.3% gains over standard timing depend on our assumptions. We added two seconds for each first attempt, 0.12 s per retry request, the simulated retry motion plus 0.25 s per executed retry, and three seconds per pickup or ten seconds per unresolved job. We excluded decision time to isolate motion. No hardware, energy, or safety measurements support a physical speed change.

## A separate SmolVLA replay

We ran a [task-specific SmolVLA model](https://huggingface.co/Kaminoikari/smolvla-so101-pickplace-ft/tree/3ac08be53660c92f467ba1524212c65c6a577618) on 12 windows of 40 frames from its [training dataset](https://huggingface.co/datasets/lerobot/svla_so101_pickplace/tree/f641879e22172be7e8161d5e6c1503c2d2feb657). Lower mean absolute error means closer agreement with the operator’s recorded commands, in action standard deviations averaged across six joints. Predicted actions never changed the scene.

| Update schedule | Model calls | Model error | Hold last reading at the same update times |
|---|---:|---:|---:|
| Every 10 frames | 48 | 0.1864 | 0.2974 |
| Every 20 frames | 24 | 0.2101 | 0.4381 |
| Every 40 frames | 12 | 0.2774 | 0.6759 |
| Adaptive | 40 | 0.1930 | 0.3458 |

We ran all 48 predictions to compare schedules. Adaptive updates would use 16.7% fewer calls than ten-frame updates. The error increased by 0.0066, with a paired 95% interval from −0.0024 to +0.0155. Equally frequent alternatives averaged 0.1953 error. The adaptive advantage over those alternatives was uncertain.

Copying current joint readings **every frame** scored 0.1674. In an exploratory comparison with readings available only every ten frames, holding the last reading scored 0.2974. SmolVLA then beat that control in nine of 12 windows. The adaptive hold comparison reuses update times after the fact. These tests measure prediction, leaving grasp success unresolved.

On six separate synthetic input pairs, halving the [base model](https://huggingface.co/lerobot/smolvla_base)’s denoising steps from ten to five was faster three times. Median latency rose from 15.74 to 16.39 seconds on a shared CPU.

## Check the arithmetic

Run `python3 verify.py` with Python 3.9 or later. The script checks [aggregate evidence](evidence.json) and recalculates session differences, call savings, modeled throughput, and replay comparisons. The study used 10,000 paired bootstrap draws of 64-job sessions for pickup differences. The checker computes the entire empirical resampling distribution. Sampling can shift the reported percentile endpoints by one pickup. A zero-width interval reflects the observed sessions only.

The public package omits controller implementations, weights, and individual trial records. It supports arithmetic checks. Repeating the physics runs, CPU timings, and policy predictions would require the original experiments.
