"""Build the two follow-up drivers from frozen source. Run before the extra grid."""
from pathlib import Path
here=Path(__file__).resolve().parent
def adapt(source,changes):
    p=here/source
    txt=p.read_text()
    for key,value in changes:
        assert txt.count(key)==1
        txt=txt.replace(key,value)
    (p.parent/'extra_run.py').write_text(txt)

adapt('mj/run.py',[
 ('import protocol','import protocol,followup'),
 ('in protocol.cases():','in followup.rows():'),
 ('def trial(hz,','def trial(scenario,hz,'),
 ('row=trial(*p)','row=trial(label,*p)'),
 ('d.qpos[:6]=target(0)','d.qpos[:6]=target(0)\n    shoulder=d.qpos[0]'),
 ('d.ctrl[:]=target(i/hz)','d.ctrl[:]=target(i/hz)\n        shoulder=followup.transmit(d.ctrl[0],shoulder,scenario)\n        d.ctrl[0]=shoulder')])
adapt('drake/arm.py',[
 ('import protocol','import protocol,followup'),
 ('rows=protocol.cases()','rows=followup.rows()'),
 ('pos[ix]=command(0)','pos[ix]=command(0)\n    shoulder=pos[ix[0]]'),
 ('u=K*(command(k*dt)-p.GetPositions(ctx)[ix])+ff','target=command(k*dt)\n        shoulder=followup.transmit(target[0],shoulder,scenario)\n        target[0]=shoulder\n        u=K*(target-p.GetPositions(ctx)[ix])+ff'),
 ('Pool(3)','Pool(2)')])
