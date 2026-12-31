# Does the low-cost marker check work in another simulator?
December 25, 2026 · H-Brian / Rumi Robotics

We repeated 100 previous scripted attempts in Bullet. Every final physical label matched MuJoCo: 30 successes and 70 non-successes. But the camera method confirmed just six successes in Bullet, instead of 16 in MuJoCo. The extra marker still prevented all four wrong final approvals in Bullet; a simple extra half-second wait did not. Three provisional wrong approvals were later withdrawn.

We rendered the exact Bullet poses using the original MuJoCo renderer without running MuJoCo physics, recovering 14 correct approvals and zero incorrect final approvals. Thus a large part of the gap comes from the rendering/appearance setup. This is about synthetic visual measurement, not a claim that physics is interchangeable.

Use independently timed physical footage, a rigid calibrated reference board, and independent support/contact or weight measurement before relying on visual withdrawal. The grasp is a scripted constraint, not real fingers; no robot trial, learned policy, or automatic stopping.

[Methods, code and raw logs](../studies/cross-simulator-placement/).
