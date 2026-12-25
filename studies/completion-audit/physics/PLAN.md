# Release and stability pilot — fixed design

Use MuJoCo 3.3.7 CPU physics, simplified translational parallel-jaw gripper with real contact forces and a free rigid cube (no attach constraint); not an SO-101 or full articulated arm. Development seed 1 only, excluded from the fixed evaluation. Twenty matched evaluation seeds (100–119) vary source pose, yaw, friction and object mass. Six deliberately engineered conditions: nominal, missed grasp (offset pickup), premature transport release, near-edge release, no release, delayed disturbance (physical shove). Also run an elevated release (bounce) condition. Interventions are not ground truth. Determine episode outcome from simulated independent measurements, not intended scenario.

Record every 8 physics steps at 30 Hz: command and measured jaw gap, gripper/cartesian position, object position/orientation and speed, and physical contacts. Compare causal earliest triggers before the final outcome window:
1. commanded reopen after closing
2. measured reopening after closure
3. measured reopening + 8 subsequent samples (waiting baseline)
4. direct object goal pose only (center horizontal radius 30 mm, height band 15 mm)
5. five consecutive pose + measured reopened samples
6. five consecutive pose + measured reopened samples with <=50 mm/s linear speed
7. optional privileged contact check: actual grasp/lift history, no finger contact and platform contact for five consecutive samples; no claim that low-cost hardware provides these signals.

Outcome: last 30 samples (1s) must show cube in target platform footprint (all transformed corners within horizontal bounds), on physical platform with normal force, no floor contact and no finger contact. Require actual prior lifted cube with both finger contacts at height >90mm. This uses different observable conditions and a future held-out time window. An independent outcome is simulator-based, not a human or real robot verdict. No controller decisions use future outcome. No tuning on evaluation cases. Unknown is reserved for truncated outcome window. Non-trigger is abstention, not a positive verdict. Report counts by intended perturbation as well as actual outcomes rather than claiming natural occurrence rates. 

Development amendment (before evaluation): add an eighth condition, boundary_release, whose center release offset varies 25–41 mm with the same paired random seeds. This is a tighter test of the 30 mm pose radius versus actual platform support/footprint. Keep all seven original conditions and thresholds unchanged.
