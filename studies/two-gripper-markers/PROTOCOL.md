# Two gripper markers · Sprint 7 protocol

H-Brian / Rumi Robotics, 2026-12-27. Locked locally after simulation and before inspecting new labels or scores. This is a prospective analysis plan for these inputs, not an external preregistration.

**Question.** Does a second color marker recover in-flight alerts when one marker is briefly covered? Can the detector explicitly abstain when the object or both markers cannot be tracked? This is a CPU observation experiment. It does not train a policy or test a robot stop.

## Two separate cohorts

* Replay all 48 episodes per backend from NB-015 with the old projections. The known missed episode IDs 12, 24, 38, 44 informed the design. Verify the original A-only alerts exactly. Count recoveries on these four separately. No generalization claim from this replay.
* Fresh paired seeds 2026122900 through 2026122931, 32 releases and 32 retentions per Godot 4.8 backend (Jolt and GodotPhysics3D). Unchanged retractable support jaws, dynamic block, 3 s at 120 Hz, hover, fast lowering, lateral and slower lowering. Same seeds across engines. Repeated views of a trajectory and corresponding engine runs are dependent. Neither is independent replication.
* A reference interval requires at least three consecutive physics samples from step 60 with center height >35 mm, vertical velocity below −0.10 m/s and total contact impulse below 10% of weight times the 1/120 s step. No image, marker or opening command enters the reference. Count actual reference positives and negatives. Retain every episode.

## Pixel controls

Stylized calibrated projections at 320 × 240, 20 Hz with two camera poses. Add a green marker B 65 mm horizontally from cyan A, both 50 mm above the carrier, with independent 0.15 px coordinate noise for B. No second camera. Preserve the old orange and cyan pixels on replay. Fresh views share the same base image and jitter within the episode. Fresh A and object noise are 0.15 px. Both markers move rigidly with the carrier. A cover affects only that marker. Schedule all interventions relative to the paired nominal motion time, identical for release and retention, independent of labels.

1. Clear.
2. A covered from +20 to +120 ms (open endpoints).
3. B covered over the same period.
4. A small 10 × 10 px orange distractor offset to the right of the object from −120 to +200 ms.
5. **Primary, combined**. A covered plus the small distractor, modeling the prior failure.
6. Both markers covered from −20 to +270 ms.
7. Second comparable orange component at a separated image location from −20 to +270 ms.
8. Orange object fully hidden over that same period.

The small distractor follows the object. The comparable decoy tests a simple ambiguity guard only. These masks and colors are deliberately controlled. No realism claim.

## Four frozen comparisons

For object position use either the original median of all orange pixels (raw) or the median of the largest 8-connected component, rejecting another component at least half its area (guard). Each detection needs at least 12 pixels. Compare A alone and A with fallback B for each object rule. Primary comparison is guarded AB versus guarded A. Also report raw A versus raw AB to isolate the contribution of the guard. Pixel centroids use the original calibrated plane. No true state, clock of intervention, seed or future frames enter the alert rule.

At each decision from frame 10 through 59 use the three samples ending at that frame. Require the object throughout, prefer A if complete, otherwise use B only if complete and enabled. Never splice marker positions within a window. Without such a window emit **unknown**. Otherwise alert when height >32 mm, trailing 100 ms object speed <−0.22 m/s and trailing object-minus-marker speed <−0.18 m/s. All other valid windows give **no fall detected**. Check prefix invariance.

## Outcomes and decision

An in-flight hit needs an alert at a frame whose 120 Hz tick falls in a half-open reference interval. Count every positive, including missed or entirely unknown falls. Any alert on a negative is false. Report off-interval alerts on positives, fully unobservable flights, median first in-flight delay and unknown windows. Episode display outcome is alert if any alert, otherwise unknown if any unknown, otherwise no fall detected. An alert outside the reference alone never earns a hit. Any-unknown counts include episodes with alerts.

Advance only to a recorded-video study if both engines separately meet every condition below.

* At least 30 reference positives and 30 negatives. On the primary view, guarded AB hits at least 90% of positives, gains at least three net hits over guarded A, produces at most one negative alert and no more than guarded A, and has at most 10% unknown episode outcomes.
* On clear and B-covered views, no lost hits or added negative alerts versus guarded A.
* On both-covered, ambiguous and missing-object views, every affected episode has unknown decisions and none receives an all-clear episode outcome. Do not require zero alerts outside a cover. Report them.

Stop on failure. A pass does not establish safe timing, reliable identity tracking, real-camera performance, or an intervention policy. No threshold tuning on new cases.
