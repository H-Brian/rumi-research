# Why did a 102-second robot recording last only 46 seconds?

[Rumi Robotics](https://rumirobotics.com/) · [Research Briefs](README.md) · December 24, 2026

**The wrist microphone file opened normally. A converter had treated each byte of an MP3 as a sound sample. We could recover the recording by decoding the MP3 first.**

*Published REASSEMBLE recordings*

## Why listen to a robot?

Imagine teaching a robot to push a connector into a socket. A camera might show the two parts touching while the gripper hides the latch. A click could help tell you when the latch caught. Before you train a model to listen for it, you need to know what the numbers in the sound file represent.

## Two ways to read the same recording

TU Wien’s REASSEMBLE dataset includes sound from three microphones. The researchers stored compressed MP3 recordings as lists of numbers. In a public conversion to the LeRobot format, a program copied those numbers into WAV files. A WAV reader interpreted each number as the height of a sound wave at one instant. The program had skipped the step that turns compressed data into sound.

Here is what happened when we decoded the original recordings for episode 119. The two external microphones also regained their left and right channels.

| Microphone | Exported WAV | After decoding |
| --- | ---: | ---: |
| Wrist | 46.197 s | 102.120 s |
| External 1 | 98.010 s | 102.132 s |
| External 2 | 97.421 s | 102.132 s |

Stretching the short file to match a video would leave the wrong numbers in place. And a plausible duration can fool you. In episode 77, one microphone was off by less than a second and still had the same problem.

## How we checked the fix

We read the first 64 KiB of each of the 447 WAV files across 149 sessions. We recovered and decoded eight MP3 frames from the start of every file. Then we went back to five complete source recordings. The old converter reproduced all 15 published WAVs byte for byte.

We changed the converter to decode the MP3 before writing a WAV. Across all 15 files, a second decoder agreed on the number of channels and samples. The largest difference in sample values was under three millionths of full scale.

## What builders can do

If you use audio from this export, regenerate the WAVs from the original recordings with the corrected converter. Check channel counts and compare a known event in sound and video before you use the timing. The standard LeRobot loader skips these separate files.

## Where the evidence ends

This check concerns the audio in one community conversion. We compared five selected sessions in full. Both decoders used the same step to change the wrist recording’s sample rate. We did not establish when each microphone started relative to video, run a hardware trial, or measure a model’s accuracy.

## Studies and sources

- [Audit and reproduction instructions](https://github.com/H-Brian/rumi-research/tree/main/studies/reassemble-audio)
- [All 447 file checks](https://github.com/H-Brian/rumi-research/blob/main/studies/reassemble-audio/results/prefixes.csv)
- [15 complete comparisons](https://github.com/H-Brian/rumi-research/blob/main/studies/reassemble-audio/results/end_to_end.csv)
- [Read-only WAV check](https://github.com/H-Brian/rumi-research/blob/main/studies/reassemble-audio/check_wav.py)
- [Converter patch](https://github.com/H-Brian/rumi-research/blob/main/studies/reassemble-audio/reassemble-audio.patch)
- [Episode 119 wrist file](https://huggingface.co/datasets/robot-lev/reassemble/blob/37d242d3532fb17b6f749a26dad6d7aaacf810cd/audio/episode_000119/hand.wav)
- [Original recordings from TU Wien](https://researchdata.tuwien.ac.at/records/0ewrv-8cb44)

[Read on the website](https://rumirobotics.com/research/briefs/reassemble-audio/) · [All research briefs](README.md)
