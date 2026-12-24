# Additional check after inspecting the primary results

All six large-step mistakes gave lower error on random1 than forcing the documented profile in the same simplified simulator. The errors were on the leader's shoulder pan at 0 and elbow at 254 in all three poses. This motivates a separate question. Does that apparent advantage survive a change of command sequence?

Reuse each saved large-step fit without any modification. Score all six joints, reporting the joint where the selector differed from the documentation in each additional file. At setting 0 use the other big random sequence for each pose in logs_leader2 (2, 2, 3). At 254 use all three poses in the manual leader_heldout and leader_heldout_warm folders (4–6 and 7–9). Use the original event filters, 250 ms horizon and RMSE. Compare the chosen profile and the register-based reference. Ties count separately. No changes to the original decision rule.

This check was specified after seeing the original comparison and before scoring these nine files. The arm, poses and calibration files are reused. This is a sensitivity analysis on different commands, not an independent hardware replication.
