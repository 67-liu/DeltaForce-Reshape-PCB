"""Check public MP4 frames, colour timing, cover and absence of audio."""
import json, subprocess as sp, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
SHORT=ROOT/'续拍素材'/'重塑_正反面翻转_无字无声8秒.mp4'
MAIN=ROOT.parent/'重塑_无声预览.mp4'
JPG=ROOT.parent/'重塑_PCB复刻_封面.jpg'

def read(*cmd):
    return sp.check_output([str(c) for c in cmd])

def check(path,n=1680):
    info=json.loads(read('ffprobe','-v','error','-show_streams','-show_format','-of','json',path))
    streams=info['streams']
    assert all(x['codec_type']=='video' for x in streams), 'Unexpected audio or data'
    main,=[x for x in streams if x['disposition']['attached_pic']==0]
    covers=[x for x in streams if x['disposition']['attached_pic']==1]
    assert main['codec_name']=='h264' and main['pix_fmt']=='yuv420p'
    assert main['width']==1080 and main['height']==1920
    assert main['color_space']==main['color_transfer']==main['color_primaries']=='bt709'
    assert int(main['nb_frames'])==n and main['avg_frame_rate']=='60/1'
    assert abs(float(info['format']['duration'])-n/60.)<.001
    assert len(covers)==(1 if n==1680 else 0)
    if covers:
        jpeg=read('ffmpeg','-nostdin','-v','error','-i',path,'-map','0:v:1','-c','copy','-f','image2pipe','-')
        assert jpeg==JPG.read_bytes()
    pts=read('ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts_time','-of','csv=p=0',path)
    times=np.sort(np.fromstring(pts.decode('ascii'),sep='\n'))
    assert times.shape==(n,) and np.max(np.abs(times-np.arange(n)/60))<.000001
    raw=read('ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',path,
             '-map','0:v:0','-an','-vf','scale=144:256:flags=area','-pix_fmt','gray','-f','rawvideo','-')
    gray=np.frombuffer(raw,'u1').reshape(n,256,144)
    assert gray.max(axis=(1,2)).min()>23,'Black frame encountered'
    assert not np.any(np.all(gray[1:]==gray[:-1],axis=(1,2))),'Duplicate frame encountered'
    if n==1680:
        near=gray[1196:1205].astype('i2')
        reveal=1197+int(np.argmax(np.abs(np.diff(near,axis=0)).mean(axis=(1,2))))
        assert reveal==1200, reveal
        raw=read('ffmpeg','-nostdin','-v','error','-ss','16','-i',path,'-map','0:v:0',
                 '-frames:v','36','-an','-vf','scale=360:640:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-')
        rgb=np.frombuffer(raw,'u1').reshape(-1,640,360,3)
        r,g,b=rgb.astype('i2').transpose(3,0,1,2)
        area=((b>175)&(g>147)&(g-r>54)).sum(axis=(1,2))
        first=960+int(np.where(area>160)[0][0])
        assert first==975,first
        print('Cyan starts at frame',first,'| full reveal cut',reveal,'| attached JPEG verified')
    print(path.name,'|',n,'frames | 60 fps | no audio | all frames decoded')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    if len(sys.argv)>1:check(Path(sys.argv[1]))
    else:
        check(MAIN)
        check(SHORT,480)
