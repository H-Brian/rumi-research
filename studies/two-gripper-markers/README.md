# Does a second gripper marker catch more falls?

December 27, 2026 · H-Brian · Rumi Robotics · Nightbench NB-016

**A second marker helped when the first disappeared. It could not tell two similar objects apart.** On fresh simulated releases with the first marker briefly covered and a small orange patch nearby, the detector caught 32 of 32 falls with two markers and 0 of 32 with one. Neither alerted on a retained load in that condition. With a clear view, one marker already caught every fall.

[Read the interactive brief](https://rumirobotics.com/research/briefs/two-gripper-markers/) · [Analysis plan](PROTOCOL.md) · [Results](results/summary.json) · [Decisions at every sample](results/windows.csv)

## Why run this test?

The [previous study](../gripper-drop-timing/) missed the same four releases in two physics backends. We replayed all 48 earlier episodes per backend. The one-marker decision times matched the original output. A second marker alone recovered all four misses (episode IDs 12, 24, 38 and 44), raising detections from 20/24 to 24/24 in each backend. Those examples helped design this test. We kept them out of the fresh counts.

## What changed on new scenes?

We generated 32 new pairs per backend. Each pair compares opening the support jaws with retaining the block during the same motion. We rendered eight views of each episode. For the main comparison both methods use the same object check. A single marker must be visible in all three frames used to estimate motion. The two-marker rule uses the backup only when the first marker lacks a complete window and the backup has one. It never mixes marker positions within a window.

Each row below reports **per-backend counts** that were identical in Jolt and GodotPhysics3D. Each view repeats the same 32 falls and 32 retained loads. The two engines share seeds and rendering.

| Viewing condition | One marker, hits / 32 | Two markers, hits / 32 | Two markers, false alerts / 32 | Two markers, unknown outcomes / 64 |
|---|---:|---:|---:|---:|
| Clear | 32 | 32 | 0 | 0 |
| First marker covered | 0 | 32 | 0 | 0 |
| Backup covered | 32 | 32 | 0 | 0 |
| Small orange patch alone | 32 | 32 | 0 | 0 |
| **First covered plus small patch** | **0** | **32** | **0** | **0** |
| Both markers covered | 0 | 0 | 0 | 64 |
| Two similarly sized orange objects | 0 | 0 | 0 | 64 |
| Block hidden | 0 | 0 | 0 | 64 |

The 100 ms cover was scheduled around the nominal opening time. It disrupted every sampled in-flight three-frame window for the first marker. This explains the unusually large gain. We did not estimate how often that happens in real footage.

**Unknown means the detector lacked usable observations.** A missing decision never removes a fall from the denominator. An episode with any alert is shown as an alert, even if it is late. With no alert, any missing decision makes the episode unknown. Only a fully visible episode without alerts receives “no fall detected.” In the main condition one marker produced 52 unknown episodes in Jolt and 62 in GodotPhysics3D. The other 12 and 2 episodes had late alerts only. None earned a hit.

## Two ways the headline can mislead

* **Wrong object.** Without the ambiguity check, the two-marker rule treated every orange pixel as part of one object. When a second large patch appeared, it falsely alerted on 31/32 retained loads in each backend. Rejecting a second component at least half as large as the first made all 64 outcomes unknown. It also left every fall undetected. A lone impostor or merged shapes could still fool this simple check. In the main condition the backup alone recovered 32/32 even without the object check.
* **Timing.** With two markers and the object check, the first in-flight alert came a median 75 ms after onset in the main condition (50–117 ms in simulated time). Alerts extended to or beyond the exclusive reference end on 13/32 Jolt and 5/32 GodotPhysics3D falls. There were no pre-onset alerts in this comparison. The reference end depends on height, velocity and contact thresholds. It need not be the instant of impact. See the [descriptive timing check](results/timing.log).

Both backends passed the [predefined decision criteria](PROTOCOL.md). The next step is a small recorded-video test with independent timing, retained-load controls and a look-alike that stays visible while the target disappears. Treat this cue as a research aid for reviewing footage. It has no validated role in automatic stopping.

## What this measures

The simulated block rests on retractable ledges. The reference uses 120 Hz block motion and contact impulses. Detection uses stylized 320 × 240 color projections at 20 Hz, calibrated to a known plane. It sees no simulator state or release commands. Fresh scenes cover four of the eight possible motion and camera combinations, eight pairs apiece. Camera and motion effects cannot be separated. Both backends share the same renderer and experiment design. No real camera, physical robot, learned model or external replication was involved. Zero observed false alerts in 32 negatives does not establish a zero false-alarm rate.

## Check the result

From this directory, recount the published decisions using standard Python. The optional prior file checks the original alerts and labels from the sibling study.

    python recount.py --self-test
    python recount.py --prior ../gripper-drop-timing/results/summary.json
    python timing.py

The [CSV](results/windows.csv) contains 1,120 rows including both cohorts. Each method has 50 decisions for frames 10–59. A question mark means unknown, 0 means no fall detected and 1 means alert. Reference intervals use half-open 120 Hz tick ranges. Only an alert at a sampled reference tick earns a hit. The independent [recount](recount.py) checks the entire roster, labels, paired comparisons and decision criteria. It does not regenerate the physics.

For a fresh headless CPU run, use Godot 4.8 stable 6b1d9928d on PATH and Python 3.12 with the [tested packages](requirements.txt). The runner writes to a new directory and compares all saved decisions. Solver output can vary by platform.

    sha256sum -c SHA256SUMS
    bash rerun.sh

The private archive also contains both sets of raw physics logs. From that archive, skip simulation with the commands below.

    python evaluate.py --out rescored
    cmp results/windows.csv rescored/windows.csv
    python recount.py rescored/windows.csv --prior ../gripper-drop-timing/results/summary.json

[Plan and input manifest](PLAN.sha256) · [Frozen scoring code hash](SCORER.sha256) · [Original renderer](baseline.py) · [Scoring code](evaluate.py) · [Contact fixture](physics/simulate.gd) · [Recount output](results/recount.log)
