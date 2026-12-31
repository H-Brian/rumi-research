# Is a second camera better than a second opinion?

**Rumi Robotics · H. Brian · 24 December 2026**

A simple classifier that looked at the last front-camera image got **50 of 56** robot attempts right. Training it on front and overhead images together got **47** right. Asking a small AI to double-check a proposed success using the same front image got **40** right.

The AI caught the one failure the front camera had approved. It also rejected **11 additional successful attempts**. If you use a second check to decide which recordings to keep, count the good examples you would lose.

## What we compared

We used [ArmnetBench](https://huggingface.co/datasets/armnet/armnetbench_v01_lerobot_so101) recordings of an SO-101 putting eye drops in a basket or a ring on a wooden peg. The dataset's human ratings tell us how each attempt ended. We held out 56 previously unused attempts, 28 successes and 28 failures. For each prediction, we excluded that robot control model's entire family from training. These are other people's recordings. We did not run a physical robot.

The front and two-camera programs are small classifiers trained on examples of success and failure. The independent reader is Hugging Face's SmolVLM-256M-Instruct. It can reject an approval but cannot rescue a rejection. A neutral prompt asks whether the task was completed. A skeptical prompt asks the same model to look for evidence of failure before it answers the same question.

| Rule on the same 56 attempts | Failures approved / 28 | Successes rejected / 28 | Correct / 56 |
|---|---:|---:|---:|
| Front camera | 1 | 5 | **50** |
| Front + overhead images in one classifier | 2 | 7 | 47 |
| Front + neutral AI review of front image | 0 | 16 | 40 |
| Front + skeptical AI review of front image | 0 | 19 | 37 |
| Front + neutral AI review of overhead image | 0 | 16 | 40 |
| Front + skeptical AI review of overhead image | 1 | 21 | 34 |

![Each column tracks one attempt. The front model made six errors. The second camera corrected one and introduced four.](errors.svg)

### What the totals hide

* **Two cameras changed five decisions.** One error was corrected and four new ones appeared. On the ring task the front classifier got 26/28 right versus 24/28 with both views. On the basket task it got 24/28 versus 23/28. Three fewer correct calls overall is a small difference.
* **Two AI checks tied but disagreed on 14 attempts.** With the same model, prompt, and input size, switching the neutral review from front to overhead rescued seven successes and lost seven others. Both scored 40/56. All 14 disagreements involved successful attempts.
* **Skepticism changed answers even with a blank image.** With a uniform gray image the 256M model answered Yes to the ring question under the neutral prompt and No under the skeptical one. It answered No to both basket prompts. A stricter answer alone gives no assurance that the model saw a mistake.

## How well did this hold up?

**Earlier sample.** We reproduced all 84 paired image digests and all 252 front, overhead, and combined classifier decisions from our [previous study](../robot-judge-audit/). On those 84 attempts the front classifier wrongly approved 11/42 failures and missed 4/42 successes. Neutral front review brought those counts to 6 and 24. Skeptical front review brought them to 2 and 30. The two-camera classifier got 68/84 right versus 69/84 for front alone. These recordings were already studied and supplied training examples for other policy families. All 22 sessions represented in the fresh set also appeared in the reference sample. We report the sets separately.

**Cheaper checks.** On the fresh set, overhead alone scored 45/56. Requiring both camera classifiers to agree on success scored 46/56. Increasing the front threshold from 0.50 to 0.60 scored 44/56. Each alternative missed more successes than the original front classifier.

**Larger model.** With SmolVLM-500M-Instruct on the same 56 fresh attempts, neutral front review still approved the one failure and rejected 18 of 28 successes. Skeptical front review approved no failures but rejected **27 of 28 successes**. It accepted just one attempt in total. These numbers describe the combined rule, which requires both the original classifier and the AI to agree.

**Cost.** A neutral front review took a median 3.02 seconds of elapsed time on our shared CPU host, including resize and inference after loading. The front and two-camera classifiers took about 0.040 and 0.095 milliseconds of CPU time respectively for a prediction on prepared thumbnails. Those timings cover different work. Only the four AI review conditions matched image and token budgets. No paid inference was used.

## Decision

**Keep the front classifier as the baseline.** For this setup, send disagreements to a person for review before throwing away a recording. We did not test the performance or cost of human review.

Our [advance rule](PLAN.md) required at least three fewer wrong approvals, at most one extra missed success, and no increase in total errors on either task. The front model made just one wrong approval. That left too little room for any alternative to qualify. The result cannot establish which method catches failures most reliably. The next useful test would use a different recording setup with enough independently verified near misses to measure this tradeoff.

The test covers only two tasks and final images. Some successful clips are trimmed. The label describes the whole attempt, which a single image may not resolve. We would need independently timed footage to study when to stop a robot. This test does not establish whether buying another camera is worthwhile.

[Methods and reproduction](METHODS.md) · [All counts by task and policy](results.json) · [CPU measurements](timing.json) · [Recount the results](verify.py)
