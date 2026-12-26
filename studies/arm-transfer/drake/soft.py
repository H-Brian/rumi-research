"""Additional exploratory sensitivity in the other direction after 10 MPa failed control 4."""
from pathlib import Path
p=Path(__file__).with_name('arm.py')
s=p.read_text()
assert s.count('.01,2e6,mat')==1
p.with_name('soft_run.py').write_text(s.replace('.01,2e6,mat','.01,5e5,mat'))
