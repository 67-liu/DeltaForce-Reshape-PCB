from story import *
from titles import card,caption
import functools,sys
sys.path.insert(0,str(BASE/"配乐剪辑"))
from timing import clock
def check():
    (BASE/"test").mkdir(exist_ok=True)
    cam=json.loads((art/'CAM_geometry_check.json').read_text())
    data=json.loads((art/'parsed_R2_13.json').read_text())
    assert len(NET)==25 and len(data['metal'])==cam['T']['n']==cam['B']['n']==46
    assert cam['T']['ring_count']==cam['B']['ring_count']==33
    assert lsb()==0
    caps=[caption(n) for n in (1,2,3)]
    bounds=[]
    contacts=np.array(data['metal'])
    c=np.array(data['outer'])
    wxyz=np.vstack([np.c_[c-[110,17.11],np.ones(len(c))*.8],np.c_[c-[110,17.11],np.ones(len(c))*-.8]])
    g=np.c_[wxyz,np.ones(len(wxyz))].T
    collisions=[]
    max_tip=0
    letters=[]
    safe=[]
    for f in range(1680):
        t=clock(f)
        M,P,_,_,_,pj=camera(t)
        p=P@M@g
        h=(p[:2].T/p[3,:,None]+1)/2
        inside=bool(np.all(p[3]>0) and h.min()>=0 and h.max()<=1)
        bounds.append([t,inside,*h.min(axis=0),*h.max(axis=0)])
        if t>=20:safe.append([(1-h[:,1].max()),1-h[:,1].min(),h[:,0].min(),h[:,0].max()])
        for xy,w in points(t):
            if w>.08:max_tip=max(max_tip,np.abs(pj(xy)-.5).max())
        n,u,dim,_=card(t,'film')
        if n and u>.05:
            am=caps[n-1]
            yy,xx=corners(n,am.shape[:2])
            TL=(np.array(dim[:2])+np.array([xx[0],yy[0]])/np.array(am.shape[1::-1])*dim[2:])*[1080,1920]
            BR=(np.array(dim[:2])+np.array([xx[1],yy[1]])/np.array(am.shape[1::-1])*dim[2:])*[1080,1920]
            co=np.c_[contacts[:,:2]-[110,17.11],np.full((len(contacts),1),.8),np.ones(len(contacts))].T
            q=P@M@co
            j=(q[:2].T/q[3,:,None]+1)*[540,-960]+[0,1920]
            r=((contacts[:,2]+.03)*P[0,0]*540/q[3])[:,None]
            if np.any(((j>TL-r)&(j<BR+r)).all(axis=1)&(q[3]>0)):collisions.append(f)
        if t in (20.5,22.80,26.):
            xy1,xy2=(123,35),(172,35)
            if t==22.8:
                xy1,xy2=xy2,xy1
            letters.append([t,list(np.round(pj(xy2)-pj(xy1),3))])
    b=np.array(bounds); indices=np.where(b[:,1]>0)[0]
    assert np.array_equal(indices,np.arange(1200,1680))
    assert max_tip<.5
    safe=np.array(safe)
    result=dict(model_mm=[220.,34.22,1.6],holes=1,ring_diam_mm=cam['hole_d'],enig_per_side=46,ring_enig_per_side=33,vector_count=len(NET),first_whole_frame=int(indices[0]),full_frame_count=len(indices),title_bbox_gold_collisions=collisions,maximum_light_distance_from_frame_center_per_axis=round(float(max_tip),4),bounds_20s_to_end=dict(top=round(safe[:,0].min(),4),bottom=round(safe[:,1].max(),4),left=round(safe[:,2].min(),4),right=round(safe[:,3].max(),4)),projected_word_directions=letters)
    print(json.dumps(result,ensure_ascii=False))
    (BASE/'test'/'geometry.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
@functools.lru_cache()
def corners(n,sz):
    ys,xs=np.nonzero(caption(n)[:,:,[0,1,3]].max(axis=2)>40)
    return (ys.min(),ys.max()),(xs.min(),xs.max())
def lsb():
    # The front and the back are the two different embedded prints, measured within their visible mask.
    meshes=Board()
    errs=[]
    for i,side in enumerate('TB'):
        a=np.array(Image.open(art/f'ART_{side}.png').convert('RGBA'))
        ok=a[:,:,3]>254
        b=meshes.face[i]
        delta=np.abs(a[:,:,:3].astype('i2')-b.astype('i2')).max(axis=2)
        # The project also has three cyan registration details on a separate silkscreen layer.
        marks=json.loads((art/'parsed_R2_13.json').read_text())['marks']
        allowed=np.zeros(delta.shape,'u1')
        for mark in marks:
            q=(np.array(mark)*[5940./220.,-924./34.22]+[0.,924.]).round().astype('i')
            cv2.fillPoly(allowed,[q],1)
        allowed=cv2.dilate(allowed,np.ones((5,5),'u1'))
        ndiff=cv2.connectedComponents((ok & (delta>0)).astype('u1'))[0]-1
        assert ndiff==3
        e=delta[ok & (allowed==0)].max()
        print(side,ndiff,'Gerber markings, max RGB delta in remainder of opaque artwork',e)
        errs.append(int(e))
    return max(errs)
if __name__=='__main__':check()
