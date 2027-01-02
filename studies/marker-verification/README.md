# Why did a good placement fail the camera check?

Rumi Robotics · January 1, 2027 · Exploratory simulation and modeled workloads

[Turn the rack](https://rumirobotics.com/research/marker-verification/) · [Check the arithmetic](check.py) · [Study index](../../STUDIES.md)

A robot puts a marker in a rack. A camera looks down at its square cap. If the cap sticks up, it can look larger. But a perfectly seated cap can also look wider when the rack turns. How many good placements does a width check miss? And if the camera has the wrong slot, can marks printed on the rack help?

[Unitree’s RobotSkills marker-sorting instructions](https://github.com/unitreerobotics/unitree_robotskills/blob/30087851a2ef1548a9488719763083a18cd6e7c0/skills/r17a-marker-sort/SKILL.md) inspired the question. Rumi created the synthetic scenes and checks below. These results describe our simulation only. We did not run or score Unitree hardware or its sorting skill.

## Which good placements did the camera accept?

We reused 256 synthetic placements across views. The simulated state identified 159 as correct. Both checks used a delayed overhead image and sent 64 of the 256 cases for review in each condition. The reviewed cases could differ. The table counts correct placements that each check approved automatically, out of the same 159.

| View with correct slot map | Horizontal width | Colored area |
|---|---:|---:|
| Straight on | 113 | 120 |
| Turned +15° | 1 | 122 |
| Turned −25° | 0 | 119 |
| Turned +15°, with a chance of a second orange cap | 0 | 72 |

At +15° without the extra cap, the width check rejected 94 good placements and held 64 for review. The area check rejected zero and held 37. Neither check approved a wrong placement in the four conditions shown. These are matched examples from a diagnostic, not estimates of field accuracy. [Counts by outcome](rotation.csv)

**The geometry.** In an ideal overhead view, a square of side *s* spans *s* × (|cos θ| + |sin θ|) horizontally. At 15° this is 22.47% wider than at 0°, while its area stays *s*². Counting colored pixels avoids this particular distortion. A similar orange neighbor can merge into the same patch. Giving that neighbor a 35% chance of appearing reduced area approvals from 122 to 72.

## When is a second reference worth the time?

An accurate size measurement can still describe the wrong slot. In a separate test we compared the same delayed area check with and without two printed rack marks to locate the slot. We reused 768 new assignments in 128 groups of six under each of six scripted conditions. The rows below give three hypothetical mixes of those conditions.

| Workload | Area alone, jobs/h | With marks, jobs/h | Change | Wrong approvals per 100, alone → with marks |
|---|---:|---:|---:|---:|
| Main example | 7.95 | 8.74 | +9.95% | 3.98 → 3.38 |
| Rare faults | 11.39 | 11.32 | −0.66% | 2.39 → 2.52 |
| Frequent mark slips | 8.09 | 5.70 | −29.58% | 3.87 → 6.05 |

A job earned credit only if the check approved a correct placement without human help. The serial clock includes waits, up to one retry, interruptions, human handling and downstream correction. Stops and unknown outcomes stay in the denominator. All times and frequencies are assumptions. These figures compare two checks and do not select an overall winner.

| Share of assignments | Main | Rare faults | Frequent slips |
|---|---:|---:|---:|
| Clear | 68% | 94% | 50% |
| Map off by one slot | 10% | 1% | 5% |
| Map off and one mark hidden | 6% | 1% | 5% |
| Both marks slip on a correct map | 4% | 1% | 23% |
| Map and both marks shift together | 2% | 1% | 7% |
| Second orange cap | 10% | 2% | 10% |

The same marks can correct a displaced map or introduce a new error. If the map and marks shift together, they can agree on the wrong slot. **Before changing the check**, independently label the final slot and record whether the marks moved relative to the rack. Include similar colors and unclear views. Measure how long review and retries actually take.

## Verify the published numbers

Run `python3 studies/marker-verification/check.py` from the repository root. Python 3 needs no extra packages. The script checks the square geometry, balances the valid-placement counts and recomputes the rates and changes from [weighted totals](workloads.csv).

- `credited` and `wrong` can be fractional because the same starts receive different weights across conditions.
- Jobs per modeled hour = 3,600 × credited jobs / elapsed seconds. Wrong approvals per 100 = 100 × wrong approvals / assignments.
- Relative changes use the unrounded rates. Rounding the displayed rates first can change the last digit.

This package verifies the aggregate arithmetic. It does not regenerate scenes, validate individual labels or establish real-world performance.
