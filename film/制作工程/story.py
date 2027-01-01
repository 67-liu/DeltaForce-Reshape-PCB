"""《重塑》 / 28 s. All marks are in artwork coordinates, 540 x 84."""
import numpy as np
from pathlib import Path
import xml.etree.ElementTree as ET
import json,struct,io,math
from PIL import Image
import cv2
BASE=Path(__file__).resolve().parent
art=BASE.parents[1]/'hardware'/'assets'
S=np.array([220/540,-34.22/84])
O=np.array([270.,42.])
def smooth(u):
    u=max(0.,min(1.,u))
    return u*u*(3-2*u)
def sm(t,a,b):
    return smooth((t-a)/(b-a))
def sstep(t,a,b,e=.7):
    u=max(0.,min(1.,(t-a)/(b-a)))
    return u+(smooth(u)-u)*e
def mix(a,b,m):
    return np.array(a)+(np.array(b)-np.array(a))*m
def rot(ax,ay,az):
    x,y,z=np.radians([ax,ay,az])
    cx,cy,cz=np.cos([x,y,z]);sx,sy,sz=np.sin([x,y,z])
    return (np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]))
def tr(pos,z=.80):
    return np.r_[(np.array(pos)-O)*S,z]
# First white point starts at 4.000s. All 25 paths timed to the custom score.
CUES=[(4,5.51),(6,7.61),(4.14,5.65),(6.15,7.76),(4.28,5.79),(6.30,7.91),
      (5.07,5.47),(5.35,5.94),(6.23,7.45),(7.55,7.97),
      (8.,8.97),(8.13,9.10),(8.26,9.23),(8.53,9.71),(8.91,9.73),(9.15,9.73),(9.48,9.93),
      (10.,11.35),(10.08,11.43),(10.16,11.51),(10.28,10.58),(10.37,10.62),
      (11.48,11.98),(11.39,11.89),(8.10,8.77)]
def net():
    source=ET.parse(art/'ART_T.svg')
    paths=source.find('.//*[@id="nets"]').findall("{*}polyline")
    assert len(paths)==len(CUES)
    data=[]
    for k,p in enumerate(paths):
        pt=np.fromstring(p.get('points'),sep=',').reshape((-1,2))
        seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pt,axis=0),axis=1))]
        start,end=CUES[k]
        data.append((pt,seg/seg[-1]*(end-start)+start,float(p.get('stroke-width'))))
    return data
NET=net()
def trace(k,t):
    pts,times,_=NET[k]
    return np.array([np.interp(t,times,p) for p in pts.T])
def crane(k,t):
    return np.average([trace(k,t+off) for off in np.arange(-6,7)*.023],weights=[1,2,4,7,11,15,17,15,11,7,4,2,1],axis=0)
def ring_angle(t):
    if t<14: return .46*np.pi+.27*np.pi*(t-12)
    return np.pi*(1.00+.94*(t-14))
def points(t):
    out=[]
    if t<4.0:
        power=(.28+.63*sm(t,3.64,3.96)+.1*math.cos(4*math.pi*t))*sm(t,3.36,3.62)
        if power>0:out.append((trace(0,4.),power))
        if 2.<=t<3.55:
            for j in range(7):
                x=96.80-3.3*j
                y=28.38+.17*j
                out.append((np.array([x,y]),.30*math.exp(-((t-2.06-j*.168)/.083)**2)))
    if t<2:
        for j in range(5):
            t0=.09+j*.34
            out.append((np.array([83.+2.85*j,34.]),.66*math.exp(-((t-t0)/.111)**2)))
    elif t<12:
        for k,(u,v) in enumerate(CUES):
            if u-.04<=t<v+.07 and int(u/2)==int(t/2):
                out.append((trace(k,t),(.94+.15*math.cos(t*math.pi*4))*sm(t,u-.04,u+.025)*(1.-sm(t,v,v+.07))))
    if 12<=t<16.20:
        for k in range(33):
            angle=(k if k<7 else k+7)*np.pi/20.-np.pi/2.
            a=ring_angle(t)
            br=max(0,math.cos(angle-a))**155
            if br>.06:out.append((np.array([260.5+29.8*math.cos(angle),38.5+29.8*math.sin(angle)]),br*.29))
    return sorted(out,key=lambda it: -it[1])[:8]
def net_texture(scale=16):
    # Channels are signed distance to ink and local time along the centreline.
    W,H=540*scale,84*scale
    tex=np.empty((H,W,2),np.float16);tex[:]=[4.,16.]
    # assign by exact projection onto each piece of the polylines
    for pts,ts,wd in NET:
        for a,b,u,v in zip(pts[:-1],pts[1:],ts[:-1],ts[1:]):
            x0,y0=np.maximum(0,np.floor((np.minimum(a,b)-1.5)*scale)).astype(int)
            x1,y1=np.minimum([W,H],np.ceil((np.maximum(a,b)+1.5)*scale)).astype(int)
            existing=tex[y0:y1,x0:x1]
            yp,xp=np.ogrid[y0:y1,x0:x1]
            x=(xp+.5)/scale-a[0];y=(yp+.5)/scale-a[1]
            vx,vy=b-a
            fac=np.clip((vx*x+vy*y)/(vx*vx+vy*vy),0.,1.)
            d=np.hypot(x-fac*vx,y-fac*vy)-wd/2
            mask=d<existing[...,0]
            existing[mask,0]=d[mask]
            existing[mask,1]=u+fac[mask]*(v-u)
    return tex
def masks(scale=17):
    # SDF for true routed edge, simulated ink aperture and decorative features.
    data=json.loads((art/'parsed_R2_13.json').read_text())
    M=np.array([540./220.,-84./34.22])
    W,H=540*scale,84*scale
    xy=lambda pts:np.rint((np.array(pts)*M+[0,84])*scale-.5).astype('i')
    m=np.zeros((H,W),np.uint8)
    cv2.fillPoly(m,[xy(data['outer'])],255)
    cv2.circle(m,xy(data["center"]).tolist(),round(data["radius"]*M[0]*scale),0,-1)
    dist=cv2.distanceTransform(m,cv2.DIST_L2,5)/scale
    m[:]=255
    for x,y,r in data['metal']:
        cv2.circle(m,xy([x,y]).tolist(),round(r*M[0]*scale),0,-1)
    apert=cv2.distanceTransform(m,cv2.DIST_L2,5)/scale
    return np.ascontiguousarray(np.clip(np.stack([dist,apert],axis=-1)*105,0,255),dtype=np.uint8)
class Board:
    def __init__(self):
        b=next(art.glob('*.glb')).read_bytes()
        assert b[:4]==b'glTF'
        l=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+l]);sub=b[l+28:]
        def raw(i):
            v=d['bufferViews'][i];off=v.get('byteOffset',0)
            return sub[off:off+v['byteLength']]
        def field(i):
            a=d['accessors'][i];n=dict(SCALAR=1,VEC2=2,VEC3=3)[a['type']]
            return np.frombuffer(raw(a['bufferView']),offset=a.get('byteOffset',0),dtype={5126:'<f4',5123:'<u2'}[a['componentType']],count=a['count']*n).reshape(-1,n)
        self.face=[np.array(Image.open(io.BytesIO(raw(im['bufferView']))).convert('RGB')) for im in d['images']]
        self.mesh=[]
        for p in d['meshes'][0]['primitives']:
            attrs=p['attributes'];mt=p['material'];pos=field(attrs['POSITION'])*1000.;nor=field(attrs['NORMAL'])
            uv=field(attrs['TEXCOORD_0']) if 'TEXCOORD_0' in attrs else pos[:,:2]/np.array([220.,-34.22])+.5
            idx=field(p['indices']).flatten()
            if mt in (0,1):assert abs(pos[:,:2]/[220.,-34.22]+.5-uv).max()<1e-5
            self.mesh.append((mt,np.ascontiguousarray(np.c_[pos,nor,uv],dtype='f4'),idx))
        assert len(self.mesh)==5
        assert len(self.face)==2 and self.face[0].shape==(924,5940,3)
def shot(t,mode='film'):
    # Each camera frame: target in original art coordinates, width through focus,
    # bank/yaw/roll, dolly in scene widths, DOF, screen shift x/y (up positive).
    if mode=='macro':
        return np.array([260.5,38.5,105,-24,14,-50,2.35,.072,-.01,.005])
    if mode=='hero':
        return np.array([270,42,379,-9,-7,-64,2.48,.012,-.019,.02])
    def move(a,b,x,y,m=0.65):
        return mix(x,y,sstep(t,a,b,m))
    if t<2.:
        return move(0.,2.,[82.35,34.,31.5,59,25,28,2.16,.038,.044,-.046],[94.30,34.,17.8,35,10,43,2.5,.073,-.062,.035],.15)
    if t<4.:
        tar=move(2.,3.60,[97.4,28.65],[66,32.4],.25)
        return np.r_[tar,move(2.,4.,[25,-40,-25,-48,2.05,.084,.035,-.02],[19,-32,18,-28,2.,.096,-.078,.048],.34)]
    if t<6.:
        # Follow each cluster in its own plane; no screen-space warping.
        p=crane(0,min(5.53,t+.018))
        u=sm(t,4.,6.)
        tar=mix(p,[115,37.7],sm(t,5.16,5.82))
        tar=mix(tar,[89.+(t-4)*9.,37.],.12)
        return np.r_[tar,move(4,6,[22,-40,18,-29,2.12,.091,-.067,.048],[42,-19,6,-58,1.8,.061,.05,-.045],.5)]
    if t<8.:
        p=crane(1,t-.065)
        tar=mix(p,[148,37.5],.17)
        return np.r_[tar,move(6,8,[47,39,-18,42,1.8,.072,-.08,-.06],[37,55,26,19,2.13,.081,.028,.04],.35)]
    if t<10.:
        tar=move(8,10,[335.5,43],[382,35],.1)
        return np.r_[tar,move(8,10,[27,-54,24,-63,2.2,.071,-.026,.045],[36,-14,-7,-47,2.12,.083,.036,-.06],.1)]
    if t<12.:
        # Cubic dolly with an accelerating finish over the three long traces.
        tar=move(10,12,[386,28],[525.4,51],.02)
        tar[1]=29.+20.*sm(t,10.10,10.49)-6.*sm(t,10.7,11.4)+6.*sm(t,11.45,11.93)
        return np.r_[tar,move(10,12,[47,27,39,55,1.8,.076,-.06,-.08],[67,39,10,69,2,.073,.02,.025],.24)]
    if t<14.:
        ang=ring_angle(t)
        tar=np.array([260.5+29.8*np.cos(ang),38.5+29.8*np.sin(ang)])
        return np.r_[tar,move(12,14,[19,-55,8,22,2.6,.06,.03,.04],[45,-37,-15,-18,2.1,.058,-.03,.055],.24)]
    if t<16.:
        return move(14,16,[259,39,73,-52,-5,-26,2.,.05,-.015,.071],[260.5,38.5,102,-9,4,-52,2.,.058,-.017,.045],.34)
    if t<17.:
        return move(16,17,[260.5,38.5,101,-9,4,-52,2.,.058,-.017,.045],[275,36,141,-24,-11,-63,2.3,.046,.004,0.0],.28)
    if t<18.:
        return move(17,18,[335,34,101,-35,20,-38,2,.086,-.03,.03],[422,32,116,-15,7,-49,2.25,.072,.02,.05],.21)
    if t<19.5:
        return move(18,19.5,[150,37,116,-41,-23,-31,2.15,.075,-.017,.02],[65,38,140,-17,12,-54,2.2,.061,.01,.045],.42)
    if t<20.:
        return move(19.5,20,[65,38,140,-17,12,-54,2.2,.061,.01,.045],[171,41,221,-15,8,-61,2.4,.035,-.01,.015],-.55)
    if t<21.25:
        return move(20,21.25,[270,42,385,-14,11,-64,2.28,.017,-.015,.018],[270,42,360,-6,-4,-65,2.55,.018,-.019,.026],.6)
    if t<22.5:
        return move(21.25,22.5,[270,42,360,-6,-4,-65,2.55,.018,-.019,.026],[270,42,368,-175,-7,-115,2.62,.017,-.02,.026],.95)
    if t<23.47:
        return move(22.5,23.47,[270,42,368,-175,-7,-115,2.62,.017,-.02,.026],[270,42,380,-188,6,-114,2.7,.015,-.014,.022],.44)
    if t<24.87:
        return move(23.47,24.87,[270,42,380,-188,6,-114,2.7,.015,-.014,.022],[270,42,382,-350,-8,-64,2.55,.015,-.008,.022],.98)
    return move(24.87,28,[270,42,382,-350,-8,-64,2.55,.015,-.008,.022],[270,42,396,-365,-3,-66,2.7,.01,.012,.052],.79)
def camera(t,mode='film',jitter=(0.,0.)):
    x,y,w,ax,ay,az,lens,dof,sx,sy=shot(t,mode)
    if mode in ('film','clean') and t>=20:
        # Compensated dolly when the board sweeps through edge-on. Margins are measured in the export.
        u=sm(t,20.,21.2)*(1.-sm(t,23.4,24.95))
        turn=math.exp(-((t-21.89)/.49)**2)+math.exp(-((t-24.14)/.50)**2)
        w+=3.+16.*u+23.*turn+7.*sm(t,23.47,24.77)*(1.-sm(t,24.9,27.7))
        sy+=.013+.014*u+.0055*turn+.017*sm(t,23.47,24.77)*(1.-sm(t,24.9,27.7))
        sx-=.009-.008*u
    width=w*S[0];d=width*lens
    R=rot(ax,ay,az)
    pivot=tr([x,y],.8 if t<20 else 0.)
    trans=-R@pivot;trans[2]-=d
    M=np.eye(4);M[:3,:3]=R;M[:3,3]=trans
    near,far=.15,5000.
    P=np.array([[2*lens,0,-2*(sx+jitter[0]),0],[0,2*lens*9/16,-2*(sy+jitter[1]),0],[0,0,-(far+near)/(far-near),-2*far*near/(far-near)],[0,0,-1.,0]])
    def project(pt):
        q=P@M@np.r_[tr(pt),1.]
        return (q[:2]/q[3]+1.)/2.
    return M,P,d,dof,w,project
if __name__=='__main__':
    board=Board()
    print(len(NET),'paths',len(board.mesh),'meshes')
    for t in np.arange(0,28,.5):
        M,P,d,dof,w,project=camera(t)
        print('%05.2f'%t, ' '.join('%.2f %.2f'%tuple(project(pt)) for pt,amp in points(t) if amp>.4))
