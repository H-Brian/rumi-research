# Reproduce the B601-RS CPU study

Run these commands in Bash on Linux, from a fresh copy of the unpacked study directory. Scoring replaces generated tables. A new simulation also replaces its raw traces, so keep the original archive intact. The drivers use in-memory motors and a simulated clock. Leave physical hardware disconnected. These tests require no GPU, paid service, or training.

## Unpack the traces

For the six summary comparisons, [recount.py](recount.py) only needs [weights.csv](weights.csv). For the complete check, run this in the study directory after downloading or cloning the repository. It checks the archive hashes and extracts the seven batches into their named folders. The seven archives total about 28 MB. Use a fresh directory to avoid replacing any of your own trials.

```bash
sha256sum -c traces/SHA256SUMS
python3 - <<'PYTHON'
from pathlib import Path
from zipfile import ZipFile
for path in sorted(Path('traces').glob('*.zip')):
    with ZipFile(path) as data:
        assert all(name.startswith(path.stem+'/') and '..' not in Path(name).parts for name in data.namelist())
        data.extractall()
PYTHON
```

## Check the saved measurements first

Python 3.12 and NumPy suffice for this step. Leave Python assertions enabled. If you already have NumPy, skip the first three commands.

```bash
python3.12 -m venv .score
source .score/bin/activate
python -m pip install numpy==2.3.5
python score.py dev
python score.py test
python audit.py
python load_score.py load
python load_score.py lift
python check.py
python transfer_score.py
```

The first two commands after installation score 24 tuning squares and 96 comparison squares. The selected damping in `chosen.txt` should be 0.15. The audit checks matched trajectories up to the first correction request and the last 200 ms at each successful corner. Read failures in `test.csv` alongside the scores. Zero correction can stall when the arm misses a corner.

The load checks compare 24 squares with 100 g attached and 12 vertical lifts with holds. `check.py` independently recomputes the distances on 96 square edges and 12 lift segments. The transfer experiment compares four compensation schedules across two directions, four new lateral positions, and three loads, giving 96 trials. The two square studies use different metrics. The first scores the entire edge including settling. The load study scores the middle 80% by projected distance.

Each NPZ holds a status, target vertices in metres, and a sample matrix. Its columns are elapsed simulated seconds, edge or phase number, X, Y, Z in metres, angular error in degrees, correction calls, nonzero proposals, and accepted nonzero increments. Lift phase 1 is travel and phase 2 is the three-second hold. Each completed hold has 750 samples. Commands for the transfer run include the path fraction and compensation fraction. The unit of comparison is a matched trial, with the 250 Hz samples used to score it.

## Rebuild the simulation environment

Use a separate fresh directory containing the study scripts for a full rerun. The recorded run used Debian 13, x86-64, and CPython 3.12.16. These commands use a standard virtual environment. Pinocchio 3.9.0 loaded the URDFDOM 4.0 and TinyXML2 10 shared libraries in the trial environment. Installing their matching packages directly avoids requiring a second library path. Ensure Linux has the OpenGL runtime library available for the MuJoCo import. No rendering is needed.

```bash
set -e
python3.12 -m venv .sim
source .sim/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
python -m pip install numpy==2.3.5 scipy==1.17.0 PyYAML==6.0.5 \
  mujoco==3.8.1 ompl==2.0.1 motorbridge==0.6.1 pin==3.9.0 \
  coal==3.0.2 cmeel-urdfdom==4.0.1 cmeel-tinyxml2==10.0.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -c 'import mujoco, pinocchio, torch, motorbridge, ompl, scipy, yaml'
```

## Obtain the pinned inputs

The upstream sources, calibration, models, and weights stay with their publishers. The [29 December SDK](https://github.com/LAN-GER/Rebot-PolicyIK/tree/dfc257204f18efd5987b02f2a9dba24fd068362f) supplies the square and load study. The [16 December SDK and CSV](https://github.com/LAN-GER/Rebot-PolicyIK/blob/1c2b46e8a5a3ac0631425c2a8df7ab95d74443cc/docs/pose-comparison.csv) and its [dynamics dependency](https://github.com/pioneer-yolo-12/rebot-dynamics-id/tree/50fda2f058c8c3f3d53c931daa6e83d718d00906) are for the historical check. Use Git with sparse-checkout support. Review the source and applicable terms before running third-party code or loading weights.

```bash
fetch_study_revision() {
  local folder="$1" repository="$2" revision="$3"
  shift 3
  git clone --filter=blob:none --no-checkout --no-tags "https://github.com/$repository.git" "$folder"
  git -C "$folder" sparse-checkout set --no-cone "$@"
  git -C "$folder" checkout --detach "$revision"
  test "$(git -C "$folder" rev-parse HEAD)" = "$revision"
}
inputs=('/config/rebotarm.yaml' '/config/rebotarm_rs.yaml' '/config/rs_calibration/'
  '/models/rs/*.pt' '/models/rs/b601_rs.urdf' '/models/rs/*.xml'
  '/rebot_policyik_sdk/' '/rebot_policyik/__init__.py'
  '/rebot_policyik/sim_pose.py' '/rebot_policyik/sdk_shadow_plant.py')
fetch_study_revision upstream LAN-GER/Rebot-PolicyIK \
  dfc257204f18efd5987b02f2a9dba24fd068362f "${inputs[@]}" '/examples/15_cartesian_square_lin.py'
fetch_study_revision dec16 LAN-GER/Rebot-PolicyIK \
  1c2b46e8a5a3ac0631425c2a8df7ab95d74443cc "${inputs[@]}" '/docs/pose-comparison.csv'
fetch_study_revision olddeps pioneer-yolo-12/rebot-dynamics-id \
  50fda2f058c8c3f3d53c931daa6e83d718d00906 '/src/rebot_dynamics_id/'
export PYTHONPATH="$PWD/upstream"
python headless.py
```

Both revisions have identical RS weights and arm, collision, and reach XML files. The pose weight file has Git blob ID `3ef0e7e29cf76e4a737c225cf307213e3209f31a`. The headless model uses the supplied collision hulls and omits visual meshes. The original calibration, actuator settings, and contact checks remain in the simulation.

## Verify the earlier benchmark

```bash
PYTHONPATH="$PWD/olddeps/src:$PWD/dec16" python reference.py > dec16.jsonl
python reference.py > reference.jsonl
python compare_ref.py dec16/docs/pose-comparison.csv
```

The 16 December run matched 64 of 64 CSV values for the two learned controller modes across four loads. The 29 December code matched 16 of 64 at the published precision. Multiple upstream settings changed. The count measures agreement with the earlier file. Completion and accuracy need separate scores. This single-target check excludes the legacy classical controller.

## Rerun the square and load studies

Keep the same shell so the environment variables above remain set. The first two batches take a configurable worker count. The load and transfer drivers use separate processes for their simulated clocks. For a small machine, reduce the pool sizes in those two scripts.

```bash
WORKERS=6 python batch.py dev
python score.py dev
test "$(cat chosen.txt)" = 0.15
WORKERS=8 python batch.py test
python score.py test
python audit.py
python validate_load.py
python loads.py load
python load_score.py load
test "$(cat advance.txt)" = yes
python loads.py lift
python load_score.py lift
python check.py
python transfer.py
python transfer_score.py
```

The advance check requires four completed vertical squares and a median paired drift reduction of at least 20% with the correct mass. If that check fails, inspect the paired rows in `load.csv` before proceeding. The load is rigidly attached at the simulated tool centre. This study cannot establish real-arm precision, whether a gripper can pick up the load, or whether it will slip.

## Check the exploratory timing comparison

The later timing experiment uses four fresh y offsets and 72 trials. For scoring with NumPy only, run `python earlier_score.py`. To regenerate the new trials in the simulation environment, first run `python earlier.py`. The hold starts after the SDK reports arrival. The half-to-full transition uses the height of the commanded reference and a cubic smoothstep. The first timing increases compensation over 90–100% of travel. The earlier timing uses 70–90%. In the saved traces the command array contains the reference travel fraction and the applied share of nominal static compensation.

Read `transfer_pairs.csv` and `earlier_pairs.csv` together with their separate plans. In paired tables positive reduction means less middle-of-path deviation. Positive changes in hold or late error mean more error. The last-30% comparison also measures peak displacement during a single 4 ms interval. It includes purposeful vertical motion, so this is only a screen for a possible jump. It does not measure physical vibration.

## Weight error test

Review the recorded decision rule in WEIGHT_PLAN.md. Run `python weights_score.py` for a NumPy-only recount from the supplied 144 trace files. To regenerate these trials with the simulation environment, run `python weights.py` first. The extra command column records the effective gravity compensation mass in grams before the usual controller torque limits. The simulation helper allows up to 180 g for the high estimate. The plant still uses only 50, 100, or 150 g. Optional charts can be rebuilt with `python figure.py` and `python weight_plot.py` with Matplotlib installed.
