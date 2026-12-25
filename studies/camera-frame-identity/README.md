# Two passing exports selected different wrist pictures

**Rumi Robotics · NERO camera alignment · December 25, 2026**

[Plain-English brief](../../briefs/camera-frame-identity.md) · [Reproduce](REPLAY.md) · [Source identity check](identity_guard.py) · [Pinned inputs](sources.json)

In our local reproduction of Onol’s NERO Cup Policy episode 007, the archived saved-image and streaming paths selected different original wrist pictures for the same two training rows. Both passed the publisher’s verifier. All 501 training rows, state vectors, action vectors and grid times survived unchanged.

Onol already flagged the repeated timestamp and supplied a clock correction. Our test traces the two pictures through the exporter and measures what changed in two small offline models. This result concerns the archived conversion paths for this recording. It does not establish a general LeRobot fault or say which path a publisher used for training.

## Where the paths diverged

[Onol’s archive](https://huggingface.co/datasets/Onol/nero-raw-cup-policy) · [Exact source links](REPLAY.md#sources) · [Clock checks](results/order.json) · [Export checks](results/export.json)

The wrist recording has 500 distinct pictures and 499 distinct image header times. Camera records 428 and 429 had different pixels, with recorder times 24.93 ms apart. The camera metadata showed consecutive counters and a hardware interval of 33.344 ms. The publisher’s 71 time corrections matched 72 records. The alignment lookup collapsed the repeated key. The 30 Hz training grid is a separate timeline.

| Path | Picture at row 431 | Picture at row 432 | Unique wrist pictures used | Verifier |
|---|---:|---:|---:|---|
| Archived saved images | 428 | 428 | 497 | Pass |
| Archived streaming | 429 | 429 | 497 | Pass |
| Diagnostic alternative | 428 | 429 | 498 | Pass |

All indices start at zero. Source positions and training indices refer to different sequences. Both archived paths recorded the same wrist times. The PNG writer kept the first file for that key. The stream cache held the later image by the time it served these rows. Verification uses each path’s own reference. Our [cross-path check](identity_guard.py) independently reports rows 431 and 432. After H.264 compression the decoded wrist videos differed on four rows, 430–433. The other two videos agreed exactly. We checked the four rows through the LeRobot training interface and a second decoder on all three paths.

The alternative applies the existing correction in memory from position 429 onward. On all 498 unambiguous wrist images, metadata order and the closest recorder receipt agreed with the header join. Both favor preserving order on this pair. That supports the test without proving exposure times. An earlier attempt using mixed corrected and raw lookup keys failed the stream reader’s ordering check and was excluded.

## Did it change the model?

[Local decision rule](PLAN.md) · [Prediction results](results/learning.json) · [Additional test](SECONDARY.md) · [Retrieval results](results/retrieval.json)

We predicted 54 joint commands 200 ms ahead with a fixed ridge regression using joint positions and a 16 × 12 grayscale wrist image. Each fit included episode 007 plus 18 other recordings. The remaining recording was held out, rotating over 19 whole recordings with 8,705 eligible predictions in total. Only episode 007 went through the full three-camera writer. For the other recordings we used the same alignment and encoded the wrist view with matching settings. An independent re-encode matched all 501 decoded wrist frames in each complete export.

| Inputs | Mean absolute error in radians |
|---|---:|
| Hold current joint positions | 0.041216616 |
| Joint positions alone | 0.024767604 |
| Joints and saved images | 0.025162642 |
| Joints and streamed images | 0.025162481 |
| Joints and both pictures in order | 0.025162518 |

Each recording counts equally. The extra decimal places show how little the scores differed. Keeping both pictures reduced error by 0.00049% against the saved path (11/19 recordings improved) and raised it by 0.00015% against streaming (7/19 improved). Neither met the advance rule of a 1% reduction and improvement on at least 15 of 19 recordings. Joint positions alone performed slightly better.

In the additional image-only check the closest training picture came from episode 007 on 326 occasions. No affected row was chosen. All 8,705 commands matched across versions. The folds overlap and only one source recording changed. No physical trials were run.

## Does it happen elsewhere?

In a [follow-up on 13 more recordings](follow-up/) across eight collections we found no repeated image times within any of 42 camera streams. On five compatible recordings the two readers agreed on all 10,731 image requests before compression. The same comparison caught both original disagreements. We selected small files, so this does not estimate frequency.

**Decision.** Add a test for agreement on original picture identity when changing export paths. Do not discard frames based on equal times or claim a training improvement from this example.
