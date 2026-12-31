# Reproduce the REASSEMBLE audio audit

Use a fresh directory. These scripts never update a repository or push data. They require no paid API, sign-in, or playback. The evidence tables omit the original recordings and derived waveforms.

## Offline checks and local diagnostic

Use Python 3.12 or later without the optimization flag. The three commands below use only the standard library.

```sh
python verify.py
python -m unittest -v test_check
python check_wav.py /path/to/recording.wav
```

The first command checks the recorded counts, decoder agreement, and sample durations. It does not fetch data or repeat a decode. The third command reads up to 64 KiB per local file. It writes one JSON object per file to standard output. Exit code 1 indicates at least one review flag. Exit code 2 indicates an unsupported, unreadable, or inconclusive input in the absence of a flag. Code 0 indicates no signature match. This prototype does not diagnose a clean dataset.

The specific pattern is a mono 32-bit integer WAV in which all examined values fit in one byte. Interpreting those values as bytes must give at least eight consecutive complete MPEG-1 or MPEG-2 Layer III frames from byte zero. Bit rate may vary. Version, channel count, and sample rate must stay consistent. The parser rejects broken frame chains and invalid headers throughout the examined prefix, but does not validate the compressed frame contents. The separate catalog audit additionally decodes eight frames with PyAV. Other codecs, leading ID3 metadata, different packaging, and timing errors fall outside this rule.

## End-to-end reproduction

The tested environment used Linux x86-64, Python 3.12, Git, FFmpeg 7.1.6, the libmpg123.so.0 shared library, and the Python dependencies in requirements.txt. Use the same versions for exact hashes. Decoder output may vary slightly by platform. The project implements the comparison on selected original HDF5 members without downloading the entire archive or installing the LeRobot training stack.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python prepare.py
python acquire.py sample prefix
python reproduce.py
python integration.py
python sweep.py
python verify.py
```

Run prepare.py once. It downloads only the required upstream files to base, checks their pinned Git blob IDs, and tests the patch with git apply --check before applying it to a separate fixed directory. An optional argument accepts a local checkout at the exact revision. Full cloning and upload are unnecessary.

The acquisition step may take several minutes. It uses public HTTP ranges and a local cache. If an input times out, rerun the acquisition step. Cache files should be kept private and excluded from version control. Leave WRIST_CACHE unset on a fresh run. It is an optional local path to previously verified wrist WAVs named a21.wav and so on. The original audit reused 96 complete wrist files from the pinned revision in the preceding pilot. All catalog reads were limited to the same prefix size. To check for exact reproduction preserve a copy of results before rerunning and compare both CSVs.

- The source archive is TU Wien record 0ewrv-8cb44, data.zip, 58,881,334,586 bytes. The code reads its ZIP64 directory and the compressed ranges for five members. It verifies member name, size, and CRC32. The entire archive digest was not rechecked.
- The public LeRobot conversion is robot-lev/reassemble at 37d242d3532fb17b6f749a26dad6d7aaacf810cd. The scan checks all published WAV paths against the revision inventory. Prefix hashes cover 65,536 bytes. The smaller end-to-end table includes whole WAV hashes and compressed source hashes.
- reproduce.py executes the exact write_sidecars function and audio constants from the pinned and patched scripts in isolation. It tests all three microphones in five original recordings. It checks that the previous function reproduces the whole published WAV and recovers the original numeric byte values.
- The patch uses FFmpeg to decode to 16 kHz, preserving channels. The separate reference uses libmpg123 for MP3 decoding, with the same FFmpeg resampling stage for the wrist stream only. Only the decoding implementations are independent. The stated tolerance is maximum absolute sample error on a normalized scale. An exact output frame count is required. The reference reads until exhaustion rather than assuming the compressed file length determines a sample count.
- integration.py runs the actual patched module and its tests in fixed, using an HDF5 fixture copied from all three audio arrays of recording 21. Each channel is also checked individually as an in-scope mono control in reproduce.py. Stereo WAVs are outside the local detector's scope.
- The catalog shuffle preserves byte frequencies while disrupting frame order. It uses a deterministic seed based on 20261224, episode, and microphone. Unit controls cover silence, low values, misleading metadata, unsupported layouts, damaged and short chains. They are not a random sample of unaffected robotics releases.
- Results measure conversion fidelity. They do not validate synchronization with actions, explain missing audio at capture, or establish an improvement in robot performance. The full video conversion, shard aggregation, and training pipeline were not run.

## Provenance

Original REASSEMBLE data by Daniel Sliwowski, Shail Jadav, Sergej Stanovcic, Jędrzej Orbik, Johannes Heidersberger, and Dongheui Lee at [TU Wien](https://researchdata.tuwien.ac.at/records/0ewrv-8cb44). The [robot-lev conversion](https://huggingface.co/datasets/robot-lev/reassemble/tree/37d242d3532fb17b6f749a26dad6d7aaacf810cd) identifies the data as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tables are measurements derived by the filtering, decoding, shuffling, and comparison described here. The proposed patch modifies the [Apache-2.0 converter](https://github.com/lvjonok/reassemble-lerobot-port/tree/54aba4d2f688a3ffaf4afab7e2a045f13cab12c7). See the [patch](reassemble-audio.patch) and its [original license](LICENSE.upstream). The [libmpg123 decoding API](https://www.mpg123.de/api/group__mpg123__input.shtml) is used locally for reference.
