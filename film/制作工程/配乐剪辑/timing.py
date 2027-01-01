"""Beat-aligned time mapping from output frame to original GL scene time."""
from pathlib import Path
from scipy.interpolate import PchipInterpolator
import numpy as np,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
BPM=96.
FPS=60
SR=48000
# All values on right are absolute output frame indices. Camera, ink and trace lead travel together.
KNOTS=[
 (0.,0),(.43,19),(1.45,75),
 (2.,112),(2.228,131),(3.068,178),(3.64,215),
 (4.,244),(4.28,262),(5.07,300),(5.51,328),(5.79,345),
 (6.,356),(6.30,375),(7.45,450),(7.76,469),
 (8.,488),(8.53,516),(8.97,536),(9.48,563),(9.73,582),
 (10.,600),(10.28,619),(10.62,638),(11.35,676),(11.51,685),
 (12.,712),(13.,769),(14.,825),(15.,891),
 (16.,965),(16.20,975),(16.55,994),(17.,1012),
 (18.,1087),(18.87,1144),(19.5,1169),(20.,1200),
 (25.,1500),(28.,1680)]
SX=np.array([x for x,_ in KNOTS]); FX=np.array([y for _,y in KNOTS])
_C=PchipInterpolator(FX,SX)
SPEED=_C.derivative()
def clock(frame):
    if frame>=1200:return frame/60.
    if frame in FX:return float(SX[np.searchsorted(FX,frame)])
    return float(_C(frame))
def frame_at(t):
    if t>=20:return t*60.
    from scipy.optimize import brentq
    return brentq(lambda i:float(_C(i))-t,0.,1200.)
def info():
    from story import camera,points
    import json
    face=np.array(json.loads((ROOT.parents[1]/'hardware'/'assets'/'parsed_R2_13.json').read_text())['outer'])
    xyz=np.c_[face-[110.,17.11],np.ones(len(face))*.80,np.ones(len(face))].T
    full=[]; tips=[]
    for f in range(1680):
        t=clock(f)
        M,P,_,_,_,pj=camera(t)
        p=P@M@xyz;h=(p[:2]/p[3]+1.)/2
        if h.min()>=0. and h.max()<=1. and p[3].min()>0:full.append(f)
        for xy,amp in points(t):
            if amp>.20 and not np.all((pj(xy)>0.) & (pj(xy)<1.)):tips.append(f)
    assert full==list(range(1200,1680)) and not tips
    rate=np.diff([clock(f) for f in range(1201)])*60
    print('retiming speed',rate.min(),rate.max(),'first whole frame',full[0],'visible spot QC passed')
if __name__=='__main__':info()
