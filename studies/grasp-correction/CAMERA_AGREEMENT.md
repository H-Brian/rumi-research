# Can two cameras agree and both be wrong?

Rumi Robotics · January 1, 2027 · Worked example · [Try the interactive diagram](https://rumirobotics.com/research/camera-agreement/)

After a missed grasp, two cameras both put the block 30 mm to the right of its starting point. Did the block move? The answer depends on how the cameras measure position.

Suppose both views use the same markings to turn pixels into distances. If that reference slips, both readings can shift by the same amount. Averaging the readings keeps the error. A separate mark fixed to the table lets us check for that shift.

| Example | Actual block movement | Camera A | Camera B | Apparent movement of the mark | Estimate after subtracting the mark |
|---|---:|---:|---:|---:|---:|
| The block moves | +30 mm | +30 mm | +30 mm | 0 mm | +30 mm |
| The reference shifts | 0 mm | +30 mm | +30 mm | +30 mm | 0 mm |
| Both change | +10 mm | +30 mm | +30 mm | +20 mm | +10 mm |
| The check mark also moves 10 mm right | 0 mm | +30 mm | +30 mm | +40 mm | −10 mm |

All four examples give the same pair of block readings. We chose the numbers to illustrate one-dimensional translation. They are not measurements of a camera or a robot.

## Try it

From the repository root, run the [example](camera_agreement.py) with Python 3. It has no external dependencies.

```sh
python3 studies/grasp-correction/camera_agreement.py --block 30 --offset 0
python3 studies/grasp-correction/camera_agreement.py --block 0 --offset 30
python3 studies/grasp-correction/camera_agreement.py --block 10 --offset 20
python3 studies/grasp-correction/camera_agreement.py --block 0 --offset 30 --mark 10
```

The check covers all 6,561 integer pairs of block movement and shared offset from −40 to +40 mm. It also checks how a moving mark breaks the assumption.

## Why the check works, and when it fails

Let the true block movement be *x* and the common offset be *b*. Each image reports *x + b*. Their difference is zero, and the average is still *x + b*. A stationary mark appears to move by *b*. Subtracting that apparent movement recovers *x*. If the mark itself moves by *m*, the same subtraction yields *x − m*.

This model assumes the same translation everywhere in the image. A single mark cannot establish that assumption. Rotation, changes in scale, occlusion, changing depth and measurement noise can all affect a real setup.

**A practical check.** With the arm stationary, compare a fixed target with a separate mark on a stable surface. Repeat at several positions. Record each view’s error against the known positions as well as the difference between the two views. A small difference can coexist with a large shared error.

[Compare the second-image simulation results](../second-view/) or [explore the four engines](https://rumirobotics.com/research/camera-agreement/#results). The illustrative 30 mm cases above are separate from those experiments.

[Our published landmark simulation](README.md#what-if-the-visual-landmarks-move-together) tested what happened to pickups when a group of markers moved. This arithmetic example explains one possible source of ambiguity. It makes no prediction about grasp success.
