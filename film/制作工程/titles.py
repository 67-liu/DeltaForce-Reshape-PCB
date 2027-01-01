from story import *
import os
from PIL import ImageDraw, ImageFont
SCALE=3
def font(size,wt):
    path=os.getenv('RESHAPE_FONT','C:/Windows/Fonts/NotoSansSC-VF.ttf')
    try:font=ImageFont.truetype(path,int(size*SCALE))
    except OSError as err:raise OSError('Set RESHAPE_FONT to a Noto Sans SC variable .ttf file') from err
    font.set_variation_by_axes([wt])
    return font
def caption(n):
    # Mask channels for type, second line, contact shadow and a single foil hairline.
    W,H=(510,325) if n==3 else (354,207)
    z=SCALE
    def text(s,x,y,size,weight,spacing=0,slant=0,offset=0):
        canvas=Image.new("L",(W*z,H*z)); draw=ImageDraw.Draw(canvas)
        f=font(size,weight)
        for char in s:
            draw.text((round(x*z),round(y*z)),char,font=f,anchor="lt",fill=255)
            x+=f.getlength(char)/z+spacing
        m=np.array(canvas)
        if slant:
            return cv2.warpAffine(m,np.float32([[1.,-slant,z*slant*(y+size*.86)],[0.,1.,0.]]),(W*z,H*z),flags=cv2.INTER_CUBIC)
        return m
    if n==3:
        x,y=33,39
        a=text('重塑',x,y,174,925,-1,.151)
        # Incised detail, leaving the stem of each character intact.
        for ox,oy,l in [(42,109,77),(254,159,99)]:
            cv2.fillPoly(a,[np.array([[ox,oy],[ox+l,oy],[ox+l-6,oy+3],[ox-4,oy+3]],np.int32)*z],0)
        b=np.zeros_like(a)
        h=np.zeros_like(a)
    else:
        a=text('沉金' if n==1 else '双面彩印',30,42,72 if n==1 else 66,780,4 if n==1 else 3,.098)
        b=text('3D 工程渲染',34,142,29,520,1.85)
        h=np.zeros_like(a)
        cv2.fillPoly(h,[np.array([[37,125],[78,125],[76,127],[35,127]],np.int32)*z],240)
    c=cv2.GaussianBlur(np.maximum(a,b),(0,0),z*7.)
    c=np.clip(c.astype(float)*2.25,0,255).astype('u1')
    return np.stack([a,b,c,h],axis=-1)
def card(t,mode):
    if mode=='macro' or mode=='hero' or mode=='clean':return 0,0.,(0.,0.,0.,0.),0.
    def cue(n,x,y,st,en):
        m=sm(t,st,st+.31)
        out=1.-sm(t,en-.26,en)
        w,h=(510,325) if n==3 else (354,207)
        return n,m*out,((x+11*(m-1))/1080,(y+15*(1-m))/1920,w/1080,h/1920),(t-st)*.79-.33
    if 12.55<=t<15.88:return cue(1,76,1242,12.55,15.88)
    if 16.34<=t<19.66:return cue(2,68,1220,16.34,19.66)
    if 24.99<=t:return cue(3,62,1166,24.99,29.)
    return 0,0.,(0.,0.,0.,0.),0.
