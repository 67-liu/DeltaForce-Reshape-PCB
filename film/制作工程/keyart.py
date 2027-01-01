from render import *
import story
from PIL import ImageCms
keys=[
 ('重塑_指环微距封面.jpg',[256,38.5,165,-24,10,-61,2.7,.046,-.011,.015],24.405),
 ('重塑_全貌图.jpg',[270,42,374,-14,8,-62.5,2.62,.014,-.014,.022],23.78)
]
def export(width=2160,samples=10):
    (BASE/"test").mkdir(exist_ok=True)
    original=story.shot
    st=Studio(width,round(width*16/9),38)
    srgb=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    for name,pose,t in keys:
        story.shot=lambda s,m:np.array(pose)
        frame=st.still(t,'macro',samples=samples,captions=False)
        dest=BASE/"test"/name
        frame.save(dest,quality=96,optimize=True,subsampling=0,icc_profile=srgb)
        print(dest.name,frame.size,dest.stat().st_size,flush=True)
        im=Image.open(dest);im.load()
        im.thumbnail((432,768),Image.Resampling.LANCZOS)
        im.save(BASE/'test'/('cover.jpeg' if name==keys[0][0] else 'whole.jpeg'),quality=94,subsampling=0)
    story.shot=original
if __name__=='__main__':export()