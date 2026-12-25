# Can a robot tell it’s holding something just by how far its fingers close?

*Rumi Robotics · December 25, 2026 · Public SO-101 recordings and offline models*

A closed gripper is a useful clue. In 20 recordings of a robot handling a cup, the fingers looked closed on about a quarter of the frames where the sensors fell short of our two-finger pressure threshold.

## The difference between closing and holding

If you’re teaching a low-cost robot to pick up a cup, you might use the distance between its fingers to decide when it has a grip. That distance can also shrink while the fingers are still approaching the cup or closing on empty space.

The SoTac team recorded an SO-101 arm with pressure sensors on both fingertips. We hid the readings from our predictors and used them to check the answers. We counted pressure when both pads reached a fixed level on two consecutive readings. Light contact or touching with just one finger could fall below that rule.

## Can the motor tell us more?

A cup can keep the fingers from closing as far as commanded. We tested whether the gap between the requested opening and the measured opening would be more useful than the opening alone. We also trained a small model using recent movements and commands.

We set aside one demonstration to design the check. In the other 162, we held out each object family in turn. For instance, when testing the cup, the predictors had learned only from balls. We gave each family equal weight and scored how well each rule recognized both pressure and its absence.

| Information available | Balanced accuracy |
| --- | ---: |
| Measured opening | 91.1% |
| Previous requested opening | 90.6% |
| Recent movements and commands, learned model | 89.2% |
| Gap between measured and requested opening | 86.3% |

## A high average can hide the moment that matters

A gripper can stay closed for hundreds of pictures. Getting those easy moments right can hide poor timing at the beginning and end of a grasp. The position rule matched just 146 of 299 starts and 133 of 299 releases within a fifth of a second.

We checked whether brief changes were making this too hard. In 156 recordings with a complete interval lasting at least half a second, the position rule matched both ends of the longest interval in 88. A separate model couldn’t reliably distinguish higher pressure across all three object families.

## What the recordings can establish

We used 54,338 recorded time steps. The cup proved especially tricky. Of 6,633 cup readings below the two-pad rule, 1,657 triggered the position check. These readings come from 20 demonstrations and often occur in runs. They are not 1,657 separate failed grasps.

We measured agreement with fingertip readings. The recordings cannot tell us whether a grip was secure, whether pressure damaged an object, or how the same arm would perform without the pads.

## What a builder can check

Use gripper position to find parts of a recording worth reviewing. Check the video or an independent sensor before labeling a grasp or release. The evidence here is too weak to automate that decision.

[Study and code](../studies/gripper-contact/) · [Numbers](../studies/gripper-contact/results.json) · [SoTac recordings and credits](https://huggingface.co/datasets/Jingyi-Z/sotac) · [ExTra study of motor effort and contact](https://arxiv.org/abs/2612.24864) · [All briefs](README.md)
