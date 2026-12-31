# Can extra reference markers make a robot's camera judge more reliable?
December 25, 2026 · H-Brian / Rumi Robotics

We added four fixed markers around the workspace and kept the original placement rules. On 100 previous Bullet trajectories, the camera judge confirmed 12 of 30 correct placements rather than six. On 40 fresh trajectories it went the other way, from six to four of 12. Both boards had zero incorrect final two-marker approvals, but some provisional approvals needed revoking.

The extra markers improved measured camera location on matched frames in both Bullet and MuJoCo renderers. Fresh Bullet median position error fell from 30.6 to 12.1 mm; MuJoCo from 21.0 to 4.0 mm. Yet the cube center estimate did not improve on fresh frames. Even substituting the simulator's exact camera pose did not recover the two lost placements; the small cube tag's inferred location remained biased.

The original board should stay in place as the control. Test a larger or multi-face marker on the cube, or a second view, against separately measured object position and support. Simulated camera plates, known intrinsics, and a scripted attachment are not real calibration or finger physics. Do not deploy automatic stopping from these results.

[Methods, code, results and raw observations](../studies/fixture-calibration/).
