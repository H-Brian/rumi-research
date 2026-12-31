# Reproducing the camera comparisons

Use Python 3.10 or newer from this directory. The first command works offline with the standard library.

~~~sh
python3 -I -B recount.py
~~~

This checks the recorded scene lists, coverage, earlier camera calls, simulator labels, zero gripper pixels for the final moving views, and decisions from stored measurements. It checks the method and follow-up file hashes. It cannot validate a rendering or an angle fit from a table alone.

- [starts.csv](starts.csv) records each attempted seed, released outcome and step count, local outcome, controller exit, original camera call, estimated rim in meters, action digest, and missing checks. These are selected scenes with published results.
- [rechecks.csv](rechecks.csv) contains the earlier comparison. The two gripper counts are pixels in the close and wide views. The selected count is their contribution to the height filter. The numbered views are fixed-angle stills. The other views are initial, one second, and six seconds.
- [observations.csv](observations.csv) holds natural endings, fixed angles, and missing pods at two depth precisions. [paired.csv](paired.csv) holds the follow-up with and without the hinge stop. The final number in a paired case is the elapsed step at 20 Hz. Native depth is the simulator depth image. The other mode rounds that image to the nearest millimeter before filtering.
- The hinge, pod, task, and gripper pixel fields are audit data. Each camera method gets the same images and estimated machine geometry. Height is the 95th percentile above the rim. The angle column is a decision at 15°. The guarded column adds the half-degree review band. Empty numerical fit fields indicate insufficient evidence. The RMS column is a plane residual in millimeters. Each cloud hash covers the selected XYZ points as consecutive little-endian double precision coordinates in meters.

## Optional CPU simulation

Run in a fresh, isolated Linux working copy with curl, Mesa software rendering, EGL, and development headers for evdev. Review the [source revisions](sources.txt), [archive checksums](archives.sha256), [ARISE license](ARISE-MIT-LICENSE.txt), and third-party licensing before setup. The five external archives total about 310 MB. Budget several GB including Python packages and traces, and tens of minutes on a CPU. No physical hardware, model weights, training, credentials, or paid APIs are needed. We used CPython 3.10.22 and MuJoCo 2.3.2.

~~~sh
uv venv --python 3.10.22 env
uv pip install --python env/bin/python -r requirements.txt
env/bin/python fetch.py
. ./runenv
python test_lid_angle.py

first="7100035 7100157 7100163 7100242 7100290 7100314 7100405 7100000 7100001 7100002 7100003 7100004 7100005 7100006 7100007"
fresh="7100020 7100021 7100022 7100023 7100024 7100025 7100026 7100027 7100028 7100029 7100030 7100031"
python collect.py src/arise work/first/starts $first
python experiment.py src/arise work/first $first
python stop_test.py src/arise work/first 7100035 7100242 7100405 7100002 7100005

python collect.py src/arise work/fresh/starts $fresh
python bench.py src/arise work/fresh/starts work/fresh/results $fresh --clouds
python paired.py src/arise work/fresh/starts work/fresh/paired $fresh
python export.py src/arise work/first work/fresh work/tables
python -I -B recount.py work/tables
python refit.py work/fresh/clouds --tables work/tables
for file in starts observations paired rechecks
do
    diff -u "$file.csv" "work/tables/$file.csv"
done
~~~

Use empty output folders. Simulation scripts skip completed records. The export requires a new directory. The earlier and fresh blocks can run separately. For the fresh block alone, compare the output JSON to the CSV by seed, case, and depth. To check the new clouds against the published tables, use `python refit.py work/fresh/clouds` without the tables option. The refit needs only NumPy and the filtered points. It checks the input hashes, heights, plane fits, and decisions. Full camera images, rollout traces, and third-party packages are excluded from the repository.

The collector preserves simulator scenes at camera sample times and rasterizes the frames requested by the workflow. During replay the simulator advances with the recorded actions. The camera probes render at specified checkpoints. The ordinary trajectory must reproduce the saved terminal state, including velocities and solver warm start. Paired branches must start from identical recorded dynamics. Segmentation measures visibility separately. If results vary across renderer or platform, inspect the starting records and any interrupted branches before comparing totals. A forceful withdrawal from a real machine would require a separate motion and safety assessment.
