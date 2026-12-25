"""Pixel-only ArUco detections and calibrated object position."""
import numpy as np,cv2, math
from sim import W,H,FPS,DICT,TAG,TAG_OFFSET,ANCHORS,GOAL,LIFT
F=H/(2*math.tan(math.radians(42)/2))
K=np.array([[F,0,W/2-.5],[0,F,H/2-.5],[0,0,1.]],float)
DIST=np.zeros(5)
params=cv2.aruco.DetectorParameters();params.cornerRefinementMethod=cv2.aruco.CORNER_REFINE_SUBPIX
params.cornerRefinementWinSize=3
detector=cv2.aruco.ArucoDetector(DICT,params)
def corners_world(center,size):
    x,y,z=center;return np.array([[x-size/2,y-.0005,z+size/2],[x+size/2,y-.0005,z+size/2],[x+size/2,y-.0005,z-size/2],[x-size/2,y-.0005,z-size/2]],float)
BOARD={i:corners_world(p,.064) for i,p in ANCHORS.items()}
square=np.array([[-TAG/2,TAG/2,0],[TAG/2,TAG/2,0],[TAG/2,-TAG/2,0],[-TAG/2,-TAG/2,0]],float)
def observe(frame,t,g,o):
    gray=cv2.cvtColor(frame,cv2.COLOR_RGB2GRAY)
    cs,ids,rejected=detector.detectMarkers(gray)
    return dict(t=round(t,3),ids={} if ids is None else {str(int(i)):c.reshape(4,2).tolist() for i,c in zip(ids.ravel(),cs)},grasp_command=g,open_command=o)
def calibrate(pixels):
    pairs=[(BOARD[int(i)],np.array(y)) for i,y in pixels.items() if int(i) in BOARD]
    if len(pairs)<2:return None
    wo=np.concatenate([p[0] for p in pairs]);px=np.concatenate([p[1] for p in pairs])
    # Iterative solution initialized with SQPnP, supports even planar points when only two coplanar anchors visible.
    ok,rv,tv=cv2.solvePnP(wo,px,K,DIST,flags=cv2.SOLVEPNP_SQPNP)
    if not ok:return None
    rv,tv=cv2.solvePnPRefineLM(wo,px,K,DIST,rv,tv)
    err=np.sqrt(np.mean(np.sum((cv2.projectPoints(wo,rv,tv,K,DIST)[0].reshape(-1,2)-px)**2,axis=1)))
    rot=cv2.Rodrigues(rv)[0]
    center=-rot.T@tv.ravel()
    if err>1.5 or not (-1.3<center[1]<-.35 and .15<center[2]<.85):return None
    return rot,tv.ravel(),float(err),len(pairs)
def estimate(pixels,cal):
    if cal is None or '5' not in pixels:return None
    px=np.array(pixels['5'],float)
    if cv2.contourArea(px.astype(np.float32))<80:return None
    n,rv,tv,errors=cv2.solvePnPGeneric(square,px,K,DIST,flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not n:return None
    cR,ct,err,nanc=cal
    candidates=[]
    for rr,tt,e in zip(rv,tv,errors):
        rot=cv2.Rodrigues(rr)[0];t=tt.ravel();errtag=float(e.ravel()[0]);world_R=cR.T@rot
        # tag normal points away from the object; center behind it
        center=cR.T@(t-ct)-world_R[:,2]*(TAG_OFFSET+.0005)
        tilt=math.degrees(math.acos(float(np.clip(world_R[2,1],-1,1))))
        if not np.isfinite(center).all() or not np.isfinite(tilt) or not np.isfinite(errtag):continue
        if t[2]<=0 or errtag>1.5 or not(-.5<center[0]<.5 and -.35<center[1]<.45 and -.05<center[2]<.6):continue
        candidates.append((errtag,center,tilt))
    if not candidates:return None
    errtag,center,tilt=min(candidates,key=lambda x:x[0])
    return dict(x=float(center[0]),y=float(center[1]),z=float(center[2]),tilt=tilt,tag_err=errtag,anchor_err=err,nanchors=nanc)
def tracks(obs,nominal):
    out=[]
    for a in obs:
        cal=calibrate(a['ids']);p=estimate(a['ids'],cal);fixed=estimate(a['ids'],nominal)
        out.append(dict(t=a['t'],online=p,fixed=fixed,anchors=0 if cal is None else cal[3],grasp_command=a['grasp_command'],open_command=a['open_command'],detected=list(a['ids'])))
    return out
