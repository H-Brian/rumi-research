"""Detect observed clearance with second marker; never access actual release reference."""
import numpy as np,cv2
from vision import K,DIST,calibrate,estimate
from retreat_sim import TAG_G
square=np.array([[-TAG_G/2,TAG_G/2,0],[TAG_G/2,TAG_G/2,0],[TAG_G/2,-TAG_G/2,0],[-TAG_G/2,-TAG_G/2,0]],float)
def gripper(pixels,cal):
    if cal is None or '7' not in pixels:return None
    px=np.array(pixels['7'],float)
    if cv2.contourArea(px.astype(np.float32))<80:return None
    n,rv,tv,errors=cv2.solvePnPGeneric(square,px,K,DIST,flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not n:return None
    cR,ct,err,nanc=cal
    poses=[]
    for rr,tt,e in zip(rv,tv,errors):
        t=tt.ravel();r=float(e.ravel()[0]);p=cR.T@(t-ct)
        if np.isfinite(p).all() and np.isfinite(r) and t[2]>0 and r<=1.5 and -.5<p[0]<.5 and -.35<p[1]<.45 and -.05<p[2]<.7:poses.append((r,p))
    if not poses:return None
    return min(poses,key=lambda p:p[0])[1]
def retreat_tracks(obs):
    out=[]
    for a in obs:
        cal=calibrate(a['ids']);obj=estimate(a['ids'],cal);g=gripper(a['ids'],cal)
        clear=None if obj is None or g is None else float(g[2]-obj['z'])
        out.append(dict(t=a['t'],online=obj,fixed=None,grip_marker=None if g is None else g.tolist(),clearance_z=clear,grasp_command=a['grasp_command'],open_command=a['open_command']))
    return out
def score(rows,mode):
    import evaluate
    from sim import GOAL
    if mode=='online_dwell':return evaluate.candidate(rows,mode)
    first=None;first_idx=None;prev=False;revocations=0;lift_count=0;lift=False;win=[];statuses=[];first_open=None
    for i,a in enumerate(rows):
        p=a['online']
        if a['open_command'] and first_open is None:first_open=a['t']
        if p and p['z']>=.125:lift_count+=1
        else:lift_count=0
        if lift_count>=3:lift=True
        geom=p is not None and lift and a['open_command'] and abs(p['x']-GOAL[0])<=.036 and abs(p['y']-GOAL[1])<=.036 and abs(p['z']-GOAL[2])<=.020 and p['tilt']<=25
        if mode=='wait_05_then_dwell':gate=first_open is not None and a['t']-first_open>=.5-1e-9
        elif mode=='visual_clearance_dwell':gate=a['clearance_z'] is not None and a['clearance_z']>=.14
        else:raise ValueError(mode)
        good=geom and gate
        if good:
            win.append([p['x'],p['y'],p['z']]);win=win[-21:]
            confirm=len(win)==21 and np.max(np.ptp(win,axis=0))<=.020
            state='confirmed' if confirm else 'waiting_dwell'
        else:
            win=[];confirm=False
            state='unknown_marker_or_pose' if p is None or (mode=='visual_clearance_dwell' and a['clearance_z'] is None) else 'geometry_or_clearance_not_confirmed'
        if confirm and first is None:first=a['t'];first_idx=i
        if prev and not confirm:revocations+=1
        prev=bool(confirm);statuses.append(state)
    return dict(first=first,first_index=first_idx,final_confirmed=bool(prev),ever_confirmed=first is not None,revocations=revocations,final_status=statuses[-1],observed_lift=lift,unknown_frames=sum(s=='unknown_marker_or_pose' for s in statuses),states=statuses)
