# A WAV file that opens can still contain the wrong signal

**Rumi Robotics · REASSEMBLE audio conversion audit · December 24, 2026**

[Plain-English brief](../../briefs/reassemble-audio.md) · [Measurements](results/end_to_end.csv) · [Reproduction](REPLAY.md) · [Tested converter changes](https://github.com/H-Brian/reassemble-lerobot-port/commit/94255fd575b88fa57721abc41c71c3e7794c4296)

In episode 119, the published wrist microphone file reports **46.197 seconds**. The recording inside it lasts **102.120 seconds**. The converter wrote each byte of compressed MP3 data as a sound sample. A program that reads the WAV to find the click of a part snapping into place would be measuring those bytes. The ordinary LeRobot data loader leaves the separate audio files alone.

## What we confirmed

We checked the start of every WAV in [the robot-lev LeRobot export at 37d242d](https://huggingface.co/datasets/robot-lev/reassemble/tree/37d242d3532fb17b6f749a26dad6d7aaacf810cd). In all 447 files the first 64 KiB contained a sequence of MP3 frames when we packed one byte from each integer. The shortest confirmed run had 28 complete frame headers and payloads by length. PyAV separately decoded the first eight frames in every file.

| Microphone | WAV prefixes checked | Declared WAV | Encoded audio |
| --- | ---: | --- | --- |
| Wrist | 149 | 16 kHz mono | 48 kHz mono |
| External 1 | 149 | 16 kHz mono | 16 kHz stereo |
| External 2 | 149 | 16 kHz mono | 16 kHz stereo |

This finding concerns the exported audio. [TU Wien's source description](https://researchdata.tuwien.ac.at/records/0ewrv-8cb44) specifies MP3. We did not establish any error in the original data, robot state, or images, or measure effects on a trained robot.

## From the original recording to the output file

We took five original recordings and checked all three microphones, for 15 whole-file comparisons. The sample included two previously examined recordings and three additional small recordings. These were selected for feasible replication. We read the actual HDF5 audio arrays, verified the ZIP member CRCs, and ran the unmodified [upstream sidecar writer](https://github.com/lvjonok/reassemble-lerobot-port/blob/54aba4d2f688a3ffaf4afab7e2a045f13cab12c7/scripts/port_reassemble.py#L291-L300). It reproduced each published WAV byte for byte.

For example, in episode 119 the wrist WAV claims 46.197 seconds. Its MP3 decodes to 102.120 seconds. The external WAVs claim 98.010 and 97.4205 seconds. Both decode to 102.132 seconds. In another case, the first external microphone of episode 77 was within one second of the decoded duration even though it had the same defect.

## Proposed fix and validation

The included patch validates the integer range, decodes with FFmpeg, preserves the channels, and writes a 16 kHz PCM_32 WAV at the same path. It uses a temporary file to protect an existing destination during a failed decode. Merely updating the converter leaves existing WAVs unchanged.

Every corrected file matched a separate libmpg123 decode in channel count and number of samples after matched resampling. The largest absolute waveform difference was 0.00000204 or less on a normalized scale, below the preset 0.0001 tolerance. The two paths share FFmpeg resampling for the wrist stream. All 15 comparisons reproduced on a second run. Five converter tests and seven detector tests passed.

## What a builder can do now

1. Treat audio in the pinned export as unusable for acoustic features until decoded. Avoid turning up its volume or stretching it to video length.
2. Run the standalone, read-only check in this folder with `python check_wav.py /path/to/hand.wav`. It uses the standard library, reads a bounded prefix, and sends nothing anywhere.
3. For a new conversion, apply the patch to a clean checkout of the pinned converter and regenerate the audio from the original HDF5 into a fresh destination. Keep both external channels or document any later downmix.
4. Verify audio timing separately before measuring when contact occurred. The five examined source recordings had no timestamps for those audio arrays. Correct decoding cannot establish their start offset.

## Limits and next decision

None of 447 shuffled inputs matched. The five repaired mono WAVs produced no matches. The ten stereo WAVs were outside the detector's scope, so we also checked each of the 25 repaired channels individually as mono and saw zero matches. These related controls do not estimate the false-alarm rate on independent releases. The detector is a candidate for Nightbench after testing on unrelated legitimate recordings. A match should prompt review. A non-match cannot establish that the audio is correct.

The original [protocol](PLAN.md) describes the measurement phase, including its limits on outreach. Publication and the proposed upstream change came afterward. No recordings are redistributed here. The code change only affects new conversions.

## Files

- [check_wav.py](check_wav.py) is the standalone local check. [reassemble-audio.patch](reassemble-audio.patch) contains the converter, documentation, and test changes. The patch follows the [upstream Apache 2.0 license](LICENSE.upstream).
- [results/prefixes.csv](results/prefixes.csv) contains paths, hashes, signatures, decoder results, and controls. [results/end_to_end.csv](results/end_to_end.csv) contains the 15 source-to-output comparisons. No recordings are bundled.
- [PLAN.md](PLAN.md) records the decision criteria. [REPLAY.md](REPLAY.md) lists the commands, dependencies, scope, and credits. [verify.py](verify.py) checks the results offline.
