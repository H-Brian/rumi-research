# Can a video model reliably identify robot actions?
**27 December 2026 — Rumi Robotics / H-Brian · exploratory study, not a shipped Nightbench judge.**

A hobbyist may want to know when a robot really held a block, dropped it, or left it resting at the target. We evaluated [Ground Any Moment (GAM)](https://arxiv.org/abs/2612.09057), a video temporal-grounding model, as an offline event review tool. We kept the prompts and labels fixed and compared an ordinary RGB tracking rule. The useful outcome was a negative result: none of four input configurations could reject absent events.

| Method (time IoU ≥ 0.3) | Correct matched intervals / 26 | Extra predicted intervals | Absent queries with any prediction / 22 |
|---|---:|---:|---:|
| RGB tracking (calibrated fixture) | 24 | 16 | 2 |
| GAM, Sprint 2 repeat — 256×192, 80 sampled frames | 11 | 215 | 22 |
| GAM, standard sampler — 320×256, 32 sampled frames | 11 | 136 | 22 |
| GAM, reduced resolution — 256×192, 32 sampled frames | 8 | 115 | 22 |
| GAM, denser native-aligned — 320×256, 80 sampled frames | 15 | 222 | 22 |

12 eight-second MuJoCo videos, six engineered scenarios, and two variants each; 48 text queries per setting. A query may have more than one predicted interval. Extra intervals are not the same unit as absent-query false alerts. The four settings reuse the same 22 negative queries, not 88 independent examples. All four failed the predeclared comparison with RGB (≥24 matches, ≤16 extra intervals, ≤2 absent-query alerts). The authors' main-table decoder also triggered on 22/22 absent queries at every setting. The historical Sprint 2 control repeated all four headline counts exactly.

The RGB control uses full-rate images, known fixture calibration, and fixed task-specific colors; it is not a general model or a compute-matched control. It and GAM both missed the two timed 0.2-second falls at primary IoU 0.3. The ordinary half-second model grid cannot represent those falls at IoU 0.5 (maximum 0.4); the dense 0.2-second grid can (maximum 0.6). This does not explain the absent-event alarms. RGB and model use video, while reference labels use contact, support, pose, and motion in the same simulator.

## Four sprints
- A six-clip public Koch robot-footage pilot demonstrated local checkpoint execution but did not beat color tracking.
- On our 12 authored MuJoCo clips, the fixed rule matched 11/26 with 215 extra intervals and every absent query triggered.
- On a deliberately small, short-video selection of 12 positive author-benchmark queries (OMTG-Bench and EG-VQA, six each), original settings achieved 54.6% mean union overlap, reduced resolution 57.6%, and a whole-clip guess 49.6%. This is a positive control, not a full paper replication and not an absence test.
- The paired robot follow-up tested both sampling densities and both resolutions. On an RTX 5050 laptop (8 GB VRAM, 32 GB RAM, WSL2/CUDA 12.8), all 192 queries completed. Summed evaluator time 142.6 seconds, largest reported within-evaluator peak allocation 1.87 GiB, zero decode failures. Do not interpret that allocation as full GPU memory or the time as an end-to-end benchmark.

## Reproduce or challenge
- Run `python recount.py` to recount the saved derived per-query counts with the standard library. [Summary](summary.json) · [Counts](query_counts.csv). This is not inference; the private raw predictions were checked against the original annotations, raw seconds/frame slots, and pinned authors' decoders, reproducing all reported scores.
- [Protocol and runnable fixture package](Rumi-GAM-Sprint4.zip): own source, frozen MP4s, contact/pose logs, RGB baseline, and exact configuration scripts. Extract to a fresh folder, read README, and run only with the already-prepared pinned local GAM installation. There are no model weights in the package. The runner validates inputs and checkpoint and stops on errors; no paid jobs.
- [Official code revision](https://github.com/huzhengyu477/GAM/tree/0bac28869306f9cc375c735ee9d4c88fe7ede686) · [Epoch-3 checkpoint revision](https://huggingface.co/ZhengyuHu/GAM_0.8B_high/tree/2967c87ab22bcc58cf85ee8d1fd92cd5daed6ef1) · [Benchmark snapshot](https://huggingface.co/datasets/ZhengyuHu/GAM_eval_dataset/tree/6b1d021190dcb8e711af32a190109924482bd9b5). Obtain these from their authors, check terms (the checkpoint was used privately for noncommercial research), and do not distribute the model or benchmark footage here. Aggregate statistics are shared; private raw predictions and machine logs are withheld.

**Decision:** stop this configuration series. Do not use GAM as an automatic robot completion or stop signal from these results. This small authored fixture, offline prompts, and one checkpoint cannot establish performance on other robots or benchmarks. A useful next comparison is a causal lightweight motion detector for falls against the previous RGB rule, with new controlled positive/negative scenes, followed by independently timed physical footage when available.

## Follow-up · December 27

**[Can a gripper marker distinguish a fall from lowering?](../gripper-drop-timing/)** A causal relative-motion rule caught 20/24 falls and triggered on 0/24 negatives in each of two Godot physics backends (96 scored episodes, matched seeds). The preset episode gate passed; the same four marker/distractor cases were missed, and exact interval matching was worse than acceleration. Research-only, stylized camera projections and support jaws; no physical validation.
