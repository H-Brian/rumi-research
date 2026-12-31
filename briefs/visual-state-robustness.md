# Can a change in the room fool a robot's success detector?

December 25, 2026 · H-Brian / Rumi Robotics Research

In a previous test, a small color rule detected a coffee machine's new indicator light in 12 of 28 published physical SO-101 attempts. This time we changed the recordings in 18 controlled ways on a CPU. We also audited existing fingertip event labels from a separate public cup manipulation dataset.

## A light can be misleading

In the original 28 held-out clips, 12 had visible indicator transitions and 16 did not. A simulated red lighting change made the original fixed detector approve all 16 no-transition clips. Relative color comparison with a neighboring area avoided those false confirmations and recovered all 12 observed transitions under dim, warm, and cool lighting. The simple camera tracker was not robust to rotation or scale: at +8 degrees it confirmed only one of 12 transitions and flagged 23 of 28 clips as alignment-unknown. A pre-lit target patch was withheld by all five rules. A real world change may be much harder than a 2D transform.

## A grasp is not a finished placement

In five successful and five failed/partial publisher-reviewed red-cup episodes in SoTac, all ten contained a fingertip event tagged stable grasp. Requiring two finger tags within 0.2 seconds still gave four in each group. The source's tactile event annotations are not independent object-height or placement measurements. Video access failed, so the planned separate visual check remains unknown. We did not actuate or test the Rumi robot.

## What builders should do

Treat the signals as evidence for review, not permission to stop. Compare a fixed cue with a marker-aligned local contrast cue. Confirm the intended object's lift with a separately timed height reference, and check stability two seconds after release. Record unknowns and deliberate near misses. Keep automatic stops off. 

[Full methods, pins, results and code](../studies/visual-state-robustness/) · [Previous indicator study](coffee-vision-indicator.md) · [SoTac source](https://huggingface.co/datasets/Jingyi-Z/sotac/tree/7d1afea96bfa96290d339690c5440e67baa700fc)
