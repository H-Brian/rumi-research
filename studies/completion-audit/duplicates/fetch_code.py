"""Retrieve exact comparator implementations for the component-level comparison."""
from pathlib import Path
from urllib.request import urlopen
import hashlib
ROOT=Path(__file__).resolve().parent/'inputs'
SPECS={
 'nightbench/mix_data.py':'https://raw.githubusercontent.com/H-Brian/nightbench/369bb1b9f9fa068e609d3740512cc6ecf0af4674/nightbench/mix_data.py',
 'doctor_identity.py.txt':'https://raw.githubusercontent.com/jashshah999/lerobot-doctor/38681941b6866c6d97d49502ab991c21dfbb9d9b/src/lerobot_doctor/checks/identity.py',
 'retake_integrity.py.txt':'https://raw.githubusercontent.com/TheNandinee/retake/31c9a7ae6cd5811b7ad5a7df3f0825f761b758f0/retake/integrity.py',
 'calibra/leakage.py':'https://raw.githubusercontent.com/Calibra-Robotics/Calibra/5e7954be23affb393c96a04fd49072646cf3d422/calibra/leakage.py',
 'calibra/schema/episode.py':'https://raw.githubusercontent.com/Calibra-Robotics/Calibra/5e7954be23affb393c96a04fd49072646cf3d422/calibra/schema/episode.py',
}
for path,url in SPECS.items():
 p=ROOT/'code'/path;p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(urlopen(url,timeout=30).read());print(path,hashlib.sha256(p.read_bytes()).hexdigest())
