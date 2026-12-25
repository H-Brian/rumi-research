# Did another recording produce the same disagreement?

**December 25, 2026 · Public recordings · No new robot trials**

We did not find a second case. In the [original NERO example](../), two different pictures shared a time and two ways of exporting the data disagreed about which picture to use. We checked for the shared time across eight more collections. On the five compatible recordings we also compared what the two readers actually returned.

## 1. Did a camera reuse a timestamp?

We found **zero repeated image times in 42 camera streams**. All 20,942 pictures had usable timestamps. A camera stream here means one color image topic within one recording. Two synchronized cameras can correctly share a time, so we always compare a camera with itself.

| Public source | Recordings | Camera streams | Image headers | Rows compared with both readers |
|---|---:|---:|---:|---:|
| [Onol NERO cup](https://huggingface.co/datasets/Onol/nero-raw-cup) | 1 | 3 | 1,338 | 445 |
| [Onol NERO pipet](https://huggingface.co/datasets/Onol/nero-raw-pipet) | 1 | 3 | 1,432 | 480 |
| [Onol NERO pipetting](https://huggingface.co/datasets/Onol/nero-raw-pipetting) | 1 | 3 | 2,945 | 984 |
| [Onol NERO plate](https://huggingface.co/datasets/Onol/nero-raw-plate) | 1 | 3 | 2,709 | 917 |
| [Onol NERO tong](https://huggingface.co/datasets/Onol/nero-raw-tong) | 1 | 3 | 2,223 | 751 |
| [BitRobot humanoid IKEA assembly](https://huggingface.co/datasets/BitRobot/2026-humanoid-ikea-assembly-challenge) | 2 | 6 | 2,070 | — |
| [danielkha GARMI pick and place](https://huggingface.co/datasets/danielkha/VLA_pick_and_place) | 3 | 9 | 2,409 | — |
| [cdcaffee Galaxea cup stacking](https://huggingface.co/datasets/cdcaffee/galaxea-r1-lite-stack-cup-2) | 3 | 12 | 5,816 | — |
| **New recordings** | **13** | **42** | **20,942** | **3,577** |

The eight recordings from other publishers contribute 10,295 image headers. We checked timestamps only on those recordings. A dash means that we did not run their conversion software.

[Selection plan](PLAN.md) · [Pinned inputs](sources.json) · [Counts by recording](results/recordings.json) · [Control and metadata](results/control.json)

We used the smallest eligible whole recording per NERO collection up to 850 MB, and up to three smallest files below 600 MB per other collection. This favors shorter recordings. We used exact positive ROS image header times in nanoseconds, including repeats far apart. We excluded depth and infrared. We checked counts against each MCAP summary and repeated the header count with direct binary parsing in log order. Both checks use the same MCAP library and topic filter. Recorder times were also unique within streams. No adjacent compressed image payloads were identical in 20,900 comparisons. Different compressed bytes alone cannot prove different pictures.

We separately searched 80 eligible NERO metadata files across 11 archives for warnings naming an RGB topic and a duplicate. None matched. Overlapping archives gave just 50 distinct start times when counted within collections. Metadata entries do not add trials to the table.

## 2. Did the two readers select different pictures?

**Zero disagreements across 10,731 comparisons** on five NERO recordings. Each of the 3,577 eligible rows requested three pictures. A row is a training time on a 30 Hz grid. The same source image may legitimately serve multiple rows.

We added [this comparison](SECONDARY.md) after seeing the timestamp results. We used the [original Cup Policy code](../REPLAY.md#sources) on each of the five recordings, with the same nearest-time settings, 80 ms tolerance and minimum of 30 consecutive valid rows. We compared the dimensions and SHA-256 of uncompressed RGB pixels at the PNG save call with the streaming reader’s output. We intercepted saves before writing the pictures. We did not re-encode video, compare whole datasets or test each release’s own exporter. Identical pixels cannot distinguish two identical exposures.

**Positive control.** We reran the same checks on Cup Policy episode 007, excluded from all new counts. The timestamp check found one pair with different decoded pictures. The two readers disagreed on the wrist camera at rows 431 and 432 and nowhere else among 1,503 requests. This matches the original full exports. [Row comparison results](results/paths.json)

## Decision for builders

Keep the [regression check](../identity_guard.py) when changing how training images are read. Preserve the original picture number as well as its time. A repeated timestamp alone does not justify deleting data or issuing a general Nightbench warning. We would reopen the question for a second independent recording with different source pictures at matching training rows in two full exports with unchanged commands. This small, size-selected sample cannot estimate how often that happens or how it affects real grasps.

## Reproduce

Check the included tables offline from this directory with Python 3.12. Use normal Python mode so assertions run.

```sh
sha256sum -c selection.sha256
python3.12 tests.py -v
```

To repeat the measurements, first follow the [study setup](../REPLAY.md) in the parent directory through `sh setup.sh`. Review the pinned source code there. A full rebuild of the learning experiment is unnecessary for this check. Allow about 14 GB free for the combined setup and follow-up. From this directory run the following commands.

```sh
# Optional audit of the selection against public inventories
../work/venv/bin/python check_selection.py
# Read the pinned sources and regenerate the three result files
sh reproduce.sh
```

The follow-up fetches 3,680,015,203 bytes of recordings plus metadata. It checks file hashes and keeps local copies in the ignored cache. The header check and recount took about 38 seconds combined here, and the reader comparison with its control took about four minutes on CPU with inputs cached. Keep a clean copy of the results for comparison. Each source retains its own terms. The repository includes references and counts, with no recordings or publisher code.
