# When does a second image help a robot recover?

Rumi Robotics · January 1, 2027 · Exploratory simulation · [Compare four simulators](https://rumirobotics.com/research/camera-agreement/#results) · [Try the lesson](https://rumirobotics.com/research/camera-agreement/)

**A second image can repeat the first image’s mistake.** After a missed grasp, a block appears to have moved. The block may really have shifted, or the camera may now put it in the wrong place on the table. We tested both explanations on the same simulated layouts.

Across a deliberately equal mix of the two causes, recovery rose from **47.53% to 92.51%** with an independent reference. When the second image shared the first image’s positioning error, the rate was **49.02%**. The mix matters.

When the block moved, a second reading helped under either camera setup. When only the camera coordinates shifted, the original controller recovered **103 of 768** simulated grasps. A second image using an independent reference recovered **684**. One that shared the first image’s error recovered just **15**. In that last comparison, the new reading rescued four failures and lost 92 original successes.

## Which attempts count?

Each of 192 layouts appeared twice, once per cause. We ran these same 384 starts in Jolt, Godot Physics, MuJoCo and PyBullet. Each column therefore pools 1,536 simulation outcomes. The engines repeat the same starts. The four runs of each start are related observations.

| Cause | Original | Conditional independent | Conditional shared | Always independent |
|---|---:|---:|---:|---:|
| Block moved | 627 / 768 | 737 / 768 | 738 / 768 | 749 / 768 |
| Only camera coordinates shifted | 103 / 768 | 684 / 768 | 15 / 768 | 685 / 768 |
| Both causes combined | 730 / 1,536 | 1,421 / 1,536 | 753 / 1,536 | 1,434 / 1,536 |
| Recovery rate | 47.53% | 92.51% | 49.02% | 93.36% |

The two conditional methods asked for a second image on the same 379 of 384 starts per engine. Always requesting the independent image yielded 13 more successful pickups than requesting it conditionally across the 1,536 simulated outcomes per method. The test therefore gives little reason to prefer the request rule itself. No hardware timing or cost was measured.

## What changed between images?

- Each attempt began after an assumed miss. We scored recovery alone. A success required the block center to stay at least 70 mm above the table for the last quarter-second of the lift.
- The original method used a saved position and one synthetic image. Both conditional methods could replace that aim with a second reading. They kept the same fallback when the second reading was unusable.
- The first image could show a 54 or 72 mm shift. The independent second view avoided that imposed camera shift. Its positioning error had a standard deviation of 2 mm on each axis. The shared reference inherited the first camera’s positioning error, including the shift. The two versions used the same simulated second-image faults. This comparison changes both the large offset and the relationship between smaller errors.
- These are simulated gripper pads and rectangular blocks on three combinations of pad depth and surface friction. The extra checks reused the original scenes after we saw the initial result. Treat this as an exploratory comparison. The rate of real camera shifts, the accuracy of real sensors and the time a robot would spend waiting are unknown.

## Check the counts

From the repository root, run the following with Python 3 and its standard library.

```sh
python3 studies/second-view/check.py
```

[The eight rows](counts.csv) give one count per engine and cause. The four method columns count successful lifts. The `requests` column counts starts where both conditional methods asked for an extra image. The `won` and `lost` columns count matched changes from failure to success and success to failure against the original. The [checker](check.py) verifies the denominators, paired changes and pooled percentages. It checks arithmetic only. It cannot rerun the simulations or establish physical performance.

**[A check for builders](../grasp-correction/CAMERA_AGREEMENT.md).** With the arm stationary, mark a known location on the table. Compare each image’s estimated location with that mark and record how often both estimates miss it in the same direction. Agreement between images can conceal a common error.
