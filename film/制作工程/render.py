"""Reproduce the film or an individual image with the real GLB mesh and supplied score."""
import moderngl as gl
import argparse,sys,subprocess as sp,time
from pathlib import Path
from story import *
from titles import caption,card
class Studio:
    def __init__(self,w=540,h=960,taps=24,ink=False):
        self.width=w;self.height=h
        self.taps=taps;self.size=(w,h)
        ctx=self.g=gl.create_standalone_context(require=430)
        print('Device:',ctx.info['GL_RENDERER'],'|',self.size,flush=True)
        sd=BASE/'shaders'
        def shader(f):
            alt=sd/'ink'/f
            return (alt if ink and alt.exists() else sd/f).read_text(encoding='utf-8')
        def program(fs,vs='full'):
            p=ctx.program(vertex_shader=shader(vs+'.vert'),fragment_shader=shader(fs+'.frag').replace('#include',shader('common.glsl')))
            if 'resolution' in p:p['resolution'].value=(float(w),float(h))
            return p
        self.bg=program('back'); self.obj=program('board','board'); self.opt=program('optics'); self.fin=program('finish'); self.post=program('out')
        self.planes={prog:ctx.vertex_array(prog,[]) for prog in (self.bg,self.opt,self.fin,self.post)}
        def tex(src,mip=True,tile=False,aniso=0):
            tp={np.dtype('u1'):'f1',np.dtype('float16'):'f2',np.dtype('float32'):'f4'}[src.dtype]
            ob=ctx.texture((src.shape[1],src.shape[0]),src.shape[2],src.tobytes(),alignment=1,dtype=tp)
            ob.repeat_x=ob.repeat_y=tile
            if mip:
                ob.build_mipmaps();ob.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            else:ob.filter=(gl.LINEAR,gl.LINEAR)
            if aniso:ob.anisotropy=aniso
            return ob
        board=Board()
        self.parts=[]
        for mt,vert,ind in board.mesh:
            vb=ctx.buffer(vert); ib=ctx.buffer(ind)
            self.parts.append((mt,ctx.vertex_array(self.obj,[(vb,'3f 3f 2f','pos','nor','tex')],index_buffer=ib,index_element_size=ind.dtype.itemsize)))
        self.faces=[tex(n,aniso=12) for n in board.face]
        rng=np.random.default_rng(875)
        self.grain=tex(rng.integers(0,256,size=(512,512,3),dtype=np.uint8),tile=True)
        self.grow=tex(net_texture(),mip=False)
        self.mask=tex(masks(),aniso=8)
        self.captions=[tex(caption(n)) for n in (1,2,3)]
        self.src=[self.grain,*self.faces,self.grow,self.mask]
        for k,o in enumerate(self.src):o.use(k)
        self.bg['grain'].value=0
        for k,u in enumerate(('grain','topTex','botTex','netTex','edgeTex')):
            self.obj[u].value=k
        def target(depth=False,dt='f2',mip=False):
            texture=ctx.texture((w,h),4,dtype=dt);texture.repeat_x=texture.repeat_y=False
            if mip:
                texture.build_mipmaps()
                texture.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            else:texture.filter=(gl.LINEAR,gl.LINEAR)
            fb=ctx.framebuffer([texture],ctx.depth_renderbuffer((w,h)) if depth else None)
            return (texture,fb)
        self.primary,self.pf=target(depth=True,mip=True)
        self.lens,self.lf=target(mip=True)
        self.all,self.af=target()
        self.video,self.vf=target(dt='f1')
        self.opt['plate'].value=5;self.opt['taps'].value=taps
        self.fin['lens'].value=6
        self.post['imageTex'].value=7;self.post['words'].value=8
    def plane(self,p,t):
        p['t'].value=float(t)
        self.planes[p].render(mode=gl.TRIANGLES,vertices=3)
    def draw(self,t,mode,jit,factor,ph):
        ctx=self.g
        M,P,focus,ap,field,project=camera(t,mode,jit)
        self.pf.use();ctx.disable(gl.BLEND|gl.DEPTH_TEST|gl.CULL_FACE)
        self.pf.clear(0,0,0,0,depth=1.)
        self.plane(self.bg,t)
        p=self.obj
        p['t'].value=float(t)
        p['focus'].value=focus
        p['aperture'].value=ap
        p['field'].value=field
        p['modelview'].write(M.T.astype('f4').tobytes())
        p['projection'].write(P.T.astype('f4').tobytes())
        ctx.enable(gl.DEPTH_TEST)
        ctx.depth_func='<='
        for k,vao in self.parts:
            p['matid'].value=k
            vao.render()
        ctx.disable(gl.DEPTH_TEST)
        self.lf.use()
        self.primary.build_mipmaps(0,4);self.primary.use(5)
        p=self.opt
        hot=points(t)
        motes=np.zeros((8,4),'f4')
        for j,(xy,strength) in enumerate(hot):
            motes[j,:2]=project(xy)
            motes[j,2]=strength
        p['motes'].write(motes.tobytes());p['count'].value=len(hot)
        p['phase'].value=float(ph);p['field'].value=field
        self.plane(p,t)
        self.af.use()
        ctx.enable(gl.BLEND);ctx.blend_func=(gl.ONE,gl.ONE)
        self.lens.build_mipmaps();self.lens.use(6)
        self.fin['factor'].value=factor
        self.plane(self.fin,t)
        ctx.disable(gl.BLEND)
    def picture(self,t,mode='film',samples=1,shutter=0.,captions=True):
        self.af.use()
        self.af.clear(0.,0.,0.,0.)
        for k in range(samples):
            it=(k+.5)/samples
            sx=(((k*({2:1,3:2,4:3,5:2,6:5,7:3,8:3,9:4}.get(samples,1)))%samples+.5)/samples-.5) if samples>1 else 0.
            sy=it-.5
            qtime=t+(it-.5)*shutter
            for cut in (0.,2.,4.,6.,8.,10.,12.,14.,16.,17.,18.,20.):
                if qtime<cut<=t:qtime=cut
                if t<cut<=qtime:qtime=cut-.00001
            self.draw(qtime,mode,(sx/self.width,sy/self.height),1/samples,k*.381966)
        self.vf.use();self.all.use(7)
        n,fill,dim,shine=card(t,mode) if captions else (0,0.,(0.,0.,0.,0.),0.)
        self.captions[max(n-1,0)].use(8)
        self.post['label'].value=n;self.post['fill'].value=float(fill)
        self.post['dim'].value=tuple(float(e) for e in dim)
        self.post['shine'].value=float(shine)
        self.plane(self.post,t)
        return self.vf.read(components=3,alignment=1)
    def clean_copy(self,t):
        self.vf.use()
        self.post['label'].value=0
        self.plane(self.post,t)
        return self.vf.read(components=3,alignment=1)
    def still(self,t,mode='film',samples=1,shutter=0.,captions=True):
        raw=self.picture(t,mode,samples,shutter,captions)
        return Image.frombytes('RGB',self.size,raw,'raw','RGB',0,-1)
def grid(images,times,path,cols=5,w=216):
    from PIL import ImageDraw,ImageFont
    h=round(w*16/9);W=cols*w;H=math.ceil(len(images)/cols)*(h+22)
    result=Image.new('RGB',(W,H),(19,19,19));draw=ImageDraw.Draw(result)
    for k,(im,t) in enumerate(zip(images,times)):
        x,y=k%cols*w,k//cols*(h+22)
        result.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+4,y+h+3),f'{t:05.2f}s',font=ImageFont.load_default(size=16),fill='#efefff')
    result.save(path,quality=94,subsampling=0)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('-w','--width',type=int,default=450);p.add_argument('-s','--samples',type=int,default=1)
    p.add_argument('--taps',type=int,default=24);p.add_argument('-o','--out',default='test/review')
    p.add_argument('--mode',default='film');p.add_argument('--clean',action='store_true')
    p.add_argument('--times',type=float,nargs='+',default=[.3,1.5,2.7,3.9,4.6,5.4,6.75,7.68,8.75,9.4,10.5,11.55,12.13,13.24,14.36,15.54,16.5,17.46,18.5,19.68,20.16,21.77,22.8,24.36,26.4])
    p.add_argument('--cols',type=int,default=5);p.add_argument('--cell',type=int,default=216)
    p.add_argument('--dump',action='store_true')
    a=p.parse_args()
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    studio=Studio(a.width,round(a.width*16/9),a.taps)
    st=time.perf_counter()
    frames=[]
    for t in a.times:
        im=studio.still(t,a.mode,a.samples,captions=not a.clean)
        if a.dump or len(a.times)==1: im.save(a.out+f'_{t:.2f}.png')
        frames.append(im)
    print('frames',len(frames),'time',round(time.perf_counter()-st,3),'sec')
    if len(frames)>1:grid(frames,a.times,a.out+'.jpg',a.cols,a.cell)
