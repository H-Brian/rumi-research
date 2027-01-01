# What if the landmarks move farther than expected?

Rumi Robotics · December 31, 2026 · Simulation only · [Change the workload](https://rumirobotics.com/research/grasp-correction/#followup)

**A new adaptive correction finished 38 more pickups in Jolt and 61 more in Godot Physics than the halfway rule.** Most of the gains came from the added challenges. On the original types of scenes alone the difference was small and changed direction between engines.

In [our earlier study](README.md), the halfway rule proved a strong comparison when markers moved. After a separate pilot here, we froze the new rule and tested 2,048 new jobs per engine. One group of 1,024 jobs represented the earlier eight types of scenes. The other 1,024 added shared shifts of 12–76 mm, including shifts almost parallel to the seam, as well as cases with partially obscured markers or a biased instrument. We mixed the groups within each batch. All methods had the same first attempts, observations, and retry opportunities.

| Method | Jolt pickups | Jolt extreme errors | Godot Physics pickups | Godot Physics extreme errors |
|---|---:|---:|---:|---:|
| Original controller | 1,873 | 70 | 1,711 | 107 |
| Earlier risk limit | 1,847 | 100 | 1,649 | 179 |
| Halfway | 1,907 | 43 | 1,735 | 79 |
| Median | 1,927 | 23 | 1,777 | 51 |
| Restricted variant | 1,931 | 20 | 1,776 | 47 |
| Adaptive | 1,945 | 9 | 1,796 | 24 |

Pickups follow the earlier 70 mm lift criterion. An extreme error means aiming at least 40 mm from the block when a retry starts. There were 854 executed retries per method in Jolt and 1,402 in Godot Physics. Against halfway, the adaptive rule rescued 45 jobs and lost seven in Jolt. It rescued 71 and lost ten in Godot Physics. It also finished 14 and 19 more pickups, respectively, than the best alternative in each engine.

## How much did the choice of jobs matter?

| Engine and group | Halfway | Adaptive | Net change |
|---|---:|---:|---:|
| Jolt · Original | 980 | 978 | −2 |
| Jolt · Added | 927 | 967 | +40 |
| Godot Physics · Original | 908 | 910 | +2 |
| Godot Physics · Added | 827 | 886 | +59 |

Each row represents 1,024 jobs. In the original group, halfway had no extreme errors. The adaptive rule had one in Jolt and two in Godot Physics. In the added group, extreme errors fell from 43 to eight in Jolt and from 79 to 22 in Godot Physics.

The workload slider reweights the observed pickup rates in these two groups. For a hypothetical share of added jobs between zero and one, multiply each group's net change by its share, add the two contributions, and multiply by 1,000/1,024. We have no estimate of that share on a real workbench.

## How much faster?

Using the [same time assumptions](README.md#how-certain-was-the-gain), we estimated an additional 21.07 pickups per hour in Jolt and 25.25 in Godot Physics relative to halfway. The paired 95% intervals were 15.06–27.25 and 19.00–31.69. Against the best of five alternatives selected again in each resample, the gains were 7.86 [3.46, 12.46] and 8.01 [3.86, 10.77]. These are modeled rates. We used 10,000 draws of 32 paired batches of 64 jobs and excluded decision time.

In 39 Godot Physics jobs, the block's center dipped below the table during at least one scored attempt. Removing all 39 jobs for every method preserved the 61-pickup difference. Jolt had no such cases. Both engines share synthetic imagery, layouts, and gripper software. We have yet to test the method on a physical arm.

Run `python3 check_followup.py --stress 50` in this folder to recompute the [aggregate comparisons](followup.json). Change 50 to any integer from 0 to 100 to explore other mixes. This checks arithmetic only. Independent reproduction of physics and uncertainty estimates would require the underlying runs.
