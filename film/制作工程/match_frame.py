"""Draw a transparent engineering alignment overlay for a later physical shoot."""
from story import *
def guide():
    t=20.5
    M,P,*_=camera(t)
    c=json.loads((art/'parsed_R2_13.json').read_text())
    def proj(points,z=.8):
        point=np.array(points).reshape(-1,2)
        a=np.c_[point-[110,17.11],np.full(len(point),z),np.ones(len(point))]
        q=(P@M@a.T).T
        return (q[:,:2]/q[:,3:]+1.)*[540.,-960.]+[0.,1920.]
    origin=np.array(c['center'])
    C=proj(origin)[0]
    X=proj(c['outer'])
    th=np.linspace(0.,2.*np.pi,257)
    circ=origin+c['radius']*np.array([np.cos(th),np.sin(th)]).T
    R=proj(circ)
    scale=3
    bitmap=np.zeros((1920*scale,1080*scale,4),dtype='u1')
    def path(a,closed=False,tint=(108,242,252,245),width=2.1):
        pts=(np.asarray(a)*scale).round().astype(np.int32)
        for col,wt in [((1,5,14,190),width+2.2),(tint,width)]:
            cv2.polylines(bitmap,[pts],closed,col,round(wt*scale),cv2.LINE_AA)
    path(X,True)
    path(R,True,(255,205,95,255))
    for vec in np.array([[1,0],[0,1],[-1,0],[0,-1]]):
        path([C+vec*7,C+vec*29],False,(255,248,226,244),1.6)
    dest=BASE/'续拍素材'
    dest.mkdir(exist_ok=True)
    im=Image.fromarray(bitmap).resize((1080,1920),Image.Resampling.LANCZOS)
    im.save(dest/'实拍对位框_对应正面0.5秒.png')
    src=Image.open(dest/'实拍对位框_对应正面0.5秒.png')
    assert src.mode=='RGBA' and src.getpixel((0,0))[-1]==0
    assert np.min(X)>0 and np.max(X[:,0])<1080 and np.max(X[:,1])<1920
    print('Reference frame',int(t*60),'center',C.round(2),'rim bounds',R.min(0).round(2),R.max(0).round(2),'bbox',src.getbbox())
if __name__=='__main__':guide()