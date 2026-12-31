# Can a cheap marker show when the gripper really lets go?

December 25, 2026 · H-Brian / Rumi Robotics Research

A robot can hold an object in the correct-looking place without actually letting go. We tested inexpensive printed fiducial markers in MuJoCo, with independent simulator measurements of lift, support, attachment, and later stability. The scripted grasp uses a weld proxy, not real finger forces.

In 100 held simulated attempts, the open command approved 60 of 70 unsuccessful attempts. Recalibrating the camera from fixed markers, and checking the object's position for two seconds, confirmed 18 of 30 successes and incorrectly confirmed 10 failures. All ten were objects still attached to the gripper. A diagnostic using the actual simulated release bit eliminated those final false approvals, but that bit is not available from ordinary RGB.

In another 100 fresh simulated attempts we added a marker to the gripper. Checking the object's marker alone confirmed 16/30 successes and 8/70 failures; waiting an extra half second made no final difference. Measuring that the gripper visibly moved away kept those same 16 successful approvals and reduced final incorrect approvals to zero. Seven provisional approvals were later withdrawn when the object was disturbed. Fourteen successes remained unconfirmed, including ten obscured objects.

The important change is the evidence, not the model size. A camera can provide measured object identity and height, but visible separation and later physical support are distinct from a commanded release. Use a real calibrated camera and an independently timed support or release reference before testing the detector on a physical robot. No automatic stopping or production change.

[Full methods, source logs and reproducible code](../studies/marker-placement-check/) · [Previous visual-state study](visual-state-robustness.md)
