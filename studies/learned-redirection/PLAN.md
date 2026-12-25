# Local plan · December 25, 2026

This is a prospective local rule, not an external registration. Freeze before evaluation. Do not select a network on test scenes.

## Decision

When the target changes mid-reach, can the same learned controller respond to the new target and still miss because the software executes a previous prediction? Can an arm move away even when its first fresh prediction helps? Use this to decide what to log before changing training data.

Use Gymnasium 1.4.0's Reacher arm in MuJoCo 3.4.0. Adapt the task to two target locations. Each action supplies two motor controls over 20 ms. Fit a neural network to predict 12 actions given both color positions, joint angles and speeds, and one of two categorical requests. Simulate a joint feedback teacher offline. Use 16,384 training states, seed 312, random requests. Compare with the same states labeled only for the closer target. Use three fixed initializations (17, 29, 43). No teacher at test time. Two tokens do not test general language.

Use 32 new layouts (seed 421), both initial requests per layout. For each network run paired branches from the same start. At tick 8 change the request immediately before vs after accepting batch two in the same pinned LeRobot replacement queue as the first study, 12 actions, refill at 4. Gate model completion with no intervening simulated time. Replan every eight actions on actual feedback. Include an unchanged branch. Audit request, capture, acceptance, dispatched task and actual action. Fail on stale observation, mismatched prefix, timeout, or unaccounted dispatch. Measure old commands, forward motion and distance to goal from simulator geometry. This isolates order, not normal occurrence or computer speed.

## Scoring and stop rules

* A reach requires three consecutive fingertip samples within 15 mm, scored by 32 ticks after the change and again by 48. Record paired differences and reversals. Score unchanged trials against the original target. Include every trial. No treating repeats of a layout as independent scenes.
* At the first fresh prediction play eight actions in a clone. Compare to asking for the old target at exactly the same state. Call the new answer helpful if it reduces new-target distance by at least 5 mm AND ends at least 5 mm closer to that target than the alternative does. Report the first 20 ms separately, including movements away by over 0.1 mm in helpful zero-old cases. Repeat the first action with joint speeds set to zero and the same controls to isolate initial motion. Never infer internal understanding from movement.
* Advance the timing explanation only if, for the random-request network at EACH seed, unchanged reaches by 48 are at least 80%, both branches have helpful fresh predictions on at least 80% of paired cases (jointly), the early switch has zero old commands while the late switch has at least three in every pair, and the early reach rate by 32 beats the late by at least 15 percentage points. Report the longer deadline even on failure. Check the early cases also at 24 ticks vs late at 32 for equal fresh-action budgets.
* Treat training coverage as a separate lead only if helpful responses at the early switch drop by at least 20 points for the closer-only policy at every seed. Its fitness on unchanged trials must be shown. Do not infer the cause of a published robot run, diagnose a defect, or recommend changing robot motion. Stop here regardless of result. No hardware or product changes.
