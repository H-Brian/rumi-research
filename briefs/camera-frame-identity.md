# Which picture did the robot learn from?

*Rumi Robotics · December 25, 2026 · Published recordings and offline models*

Imagine a robot’s wrist camera taking one picture just before the fingers close and another as they close. If a training example pairs the wrong picture with the command, a robot could learn to close too early. That is the risk we wanted to test. We did not measure a failed grasp.

In [Onol’s NERO cup recordings](https://huggingface.co/datasets/Onol/nero-raw-cup-policy), the publisher had already flagged a repeated timestamp in demonstration 007 and supplied a clock correction. We followed two different pictures with that timestamp through the publisher’s two ways of building a training dataset.

## Both exports passed. They showed different pictures.

The recording contained 500 different pictures from this wrist camera and 499 distinct timestamps. The training file has its own clock, with **501 rows** sampled 30 times a second. One picture can legitimately serve more than one row. We checked exactly which picture reached each row.

| How the exporter got the images | Row 431 | Row 432 |
|---|---|---|
| Saved the images as files first | Earlier picture | Earlier picture |
| Read directly from the recording | Later picture | Later picture |
| Used the record order to apply the correction | Earlier picture | Later picture |

The first two paths used the same timing records and commands. The file writer kept the first picture for a timestamp. In the direct reader, another picture with the same timestamp replaced the first in memory. Each export passed a check against its own image source. Neither check compared the two paths.

We tried keeping the first picture’s time and applying the correction starting at the reported clock jump. The order of the camera messages supports that choice. We cannot establish the exact moment of exposure from these files.

## Did the difference matter for learning?

We trained a small model to predict commands 200 milliseconds ahead using a wrist picture and the robot’s joint positions. We changed the version of demonstration 007 in training and tested on each of 19 other demonstrations in turn.

Across **8,705 predictions**, preserving both pictures changed average prediction error by less than **0.001%** against either original path. A model using joint positions alone did slightly better. A second method chose the most similar training picture and copied its later command. It chose demonstration 007 on 326 occasions, but never chose an affected row. All 8,705 command choices stayed the same.

This was one known case in one batch. We have no evidence here of a change in physical pickup success or of the effect on a larger model.

## Did it happen elsewhere?

We checked [13 additional recordings from eight collections](../studies/camera-frame-identity/follow-up/). Across 20,942 images, no camera reused a timestamp within a recording. We could also run both readers on five of those recordings. They agreed on all 10,731 picture requests before video compression. The same test caught the two disputed rows in demonstration 007. We chose small files, so we cannot say how common the problem is.

## What a builder can check

Keep the original record position and camera name alongside the timestamp. Run the same short recording through both paths and compare which source picture each row uses before video compression. Preserve the original images while investigating a disagreement.

[Measurements, code and limits](../studies/camera-frame-identity/) · [Run the comparison](../studies/camera-frame-identity/REPLAY.md) · [All briefs](README.md)
