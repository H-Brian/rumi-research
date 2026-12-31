# ManiSkill recorded completion audit

December 25, 2026. Nine slices and three tasks, 7,738 retained records (465,892 post-action state/label pairs); 312 same-seed repeats removed within the motion-planning insertion slice. Different controllers share seeds, especially 987 lift seeds; these are not independent scenes or independent replications. The joint-delta lift subset was exploratory; end-effector pose controller is a within-dataset check. 

The pinned lift task's success calculation checks an Euler angle and peg height; the reward code describes the long axis aligned with world vertical (either sign). We computed direct long-axis alignment within the same 0.08-rad (4.58°) tolerance and height within 5 mm of 0.12 m. Separate Euler reconstruction matches all 83,200 recorded lift frame labels. Terminal positives outside the direct orientation definition: 306/993 joint-delta and 421/1,015 end-effector pose. Respectively 868 and 715 underwent a positive-to-negative signal reversal after their first positive. All 4,042 terminal-positive cube controls met the recorded 25 mm distance goal. These measurements reproduce a difference in definitions, not recording corruption, observed physical failure, or policy performance.

Five consecutive geometry samples improved five-future-sample geometry persistence on the same episodes with follow-up for both five-step rules: from 105 to 138 of 456 joint-delta and 594 to 655 of 768 end-effector recordings versus five labels. The stricter geometry + low-speed rule had 59 triggers / 2,008, 30 unknown follow-ups, and 3/29 observed with the same low-motion condition in all five future steps. 1,949 did not trigger. A separate position-hold check after geom5 passed 0/466 and 365/769 observed cases (future pose and center excursion <=5 mm). No actual release or hypothetical controller stop is established. Insertion data lack per-scene hole dimensions/offsets; flag reversals only. See PLAN.md and results for 1/5/10-step outcomes and sensitivity. Do not promote a universal gate.

## Reproduce
Python 3.12, CPU. 
```sh
python -m pip install -r requirements.txt
python fetch_data.py data
python checks.py
python audit.py --data data --out rerun
python position_hold.py --data data --out rerun
python summarize.py rerun
```
~81 MB input ZIPs checked by SHA-256, original replay ~15s, repeated output JSON identical except wall-clock time, and episode CSV byte-identical. Saved CSV gzip-compressed; decompress if desired. 
Sources: [ManiSkill data pinned at d674485b](https://huggingface.co/datasets/haosulab/ManiSkill_Demonstrations/tree/d674485bbffdd533914e52d272fdda34c0515608/demos) (Apache-2.0 card), [lift task source](https://github.com/mani-skill/ManiSkill/blob/baab60ede2e89167c1b7aaed41a9aa8e690a9d1e/mani_skill/envs/tasks/tabletop/lift_peg_upright.py#L89-L139), [actor state format](https://github.com/mani-skill/ManiSkill/blob/baab60ede2e89167c1b7aaed41a9aa8e690a9d1e/mani_skill/utils/structs/actor.py#L132-L140), [recorder alignment](https://github.com/mani-skill/ManiSkill/blob/baab60ede2e89167c1b7aaed41a9aa8e690a9d1e/mani_skill/utils/wrappers/record.py#L462-L507), [PickCube RL](https://github.com/mani-skill/ManiSkill/blob/baab60ede2e89167c1b7aaed41a9aa8e690a9d1e/mani_skill/envs/tasks/tabletop/pick_cube.py#L111-L123), [PickCube MP](https://github.com/mani-skill/ManiSkill/blob/652ad9353c0223507a938f0e8d990dd6f1c771ad/mani_skill/envs/tasks/tabletop/pick_cube.py#L87-L99). No original data redistributed.
