"""Post hoc sensitivity run. Raise cube hydroelastic modulus only, 2 to 10 MPa."""
from pathlib import Path
p=Path(__file__).with_name('arm.py')
s=p.read_text()
assert s.count('.01,2e6,mat')==1
p.with_name('stiff_run.py').write_text(s.replace('.01,2e6,mat','.01,1e7,mat'))
