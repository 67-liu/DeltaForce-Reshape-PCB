"""Render the final 28 s vertical film from the R2 board. Outputs are silent."""
import argparse, json, subprocess as sp, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'配乐剪辑'))
from timing import clock,SPEED
from render import Studio,grid
from PIL import Image
from publish import CONV

COVER=ROOT.parent/'重塑_PCB复刻_封面.jpg'
BUILD=ROOT/'build'
FPS=60
FRAMES=28*FPS
KEYS=[0,112,244,356,488,600,712,825,965,975,1012,1087,1200,1350,1500]

def paint(frames,w,h,preview):
    st=None
    active=None
    try:
        for i in frames:
            ink=965<=i<1012
            if active!=ink:
                if st is not None:
                    st.g.release()
                    del st
                st=Studio(w,h,14 if preview else 34,ink=ink)
                active=ink
            t=clock(i)
            quick=(4<=t<12 or 17<=t<20 or 21.35<t<22.37 or 23.57<t<24.74)
            mult=min(1.32,float(SPEED(i))*60) if i<1200 else 1.
            shutter=.32*float(SPEED(i)) if ink else (.45 if quick else .32)*mult/FPS
            yield i,st.picture(t,'film',1 if preview else (7 if quick else 5),shutter)
    finally:
        if st is not None:st.g.release()

def stills():
    times=[0.75,4.7,9.3,13.5,16.25,17.75,20.5,22.8,26.75]
    images=[]
    for i,raw in paint([round(t*FPS) for t in times],540,960,False):
        images.append(Image.frombytes('RGB',(540,960),raw,'raw','RGB',0,-1))
    grid(images,times,BUILD/'stills.jpg',3,240)
    print(BUILD/'stills.jpg')

def movie(quick):
    w,h=(360,640) if quick else (1080,1920)
    result=BUILD/('preview.mp4' if quick else 'reshape-silent.mp4')
    raw=BUILD/('preview-video.mp4' if quick else 'master-video.mp4')
    cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
         '-video_size',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0','-map','0:v:0','-an',
         '-vf','vflip,'+CONV,'-r','60','-c:v','libx264','-profile:v','high','-level:v','4.2',
         '-preset','veryfast' if quick else 'slow','-crf','17' if quick else '14','-threads','8',
         '-g','120','-bf','3','-refs','4','-maxrate','32M','-bufsize','40M',
         '-x264-params','aq-mode=3:aq-strength=0.83:deblock=-1,-1:psy-rd=0.83,0.05',
         '-force_key_frames',','.join(str(i/FPS) for i in KEYS),'-colorspace','bt709',
         '-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         '-video_track_timescale','60000',str(raw)]
    start=time.monotonic()
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i,pixels in paint(range(FRAMES),w,h,quick):
            proc.stdin.write(pixels)
            if (i+1)%120==0:
                print(f'{i+1}/{FRAMES} frames   {time.monotonic()-start:.1f} s',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg encode failed')
    # Store the JPEG as attached artwork. No opening card and no audio tracks.
    sp.run(['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(raw),'-i',str(COVER),
            '-map','0:v:0','-map','1:v:0','-c:v','copy','-an','-disposition:v:0','default',
            '-disposition:v:1','attached_pic','-metadata','title=重塑 · PCB 复刻',
            '-movflags','+faststart','-video_track_timescale','60000',str(result)],check=True)
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(result)]))['streams']
    assert len(streams)==2 and streams[1]['disposition']['attached_pic']==1
    assert streams[0]['nb_frames']==str(FRAMES) and all(v['codec_type']=='video' for v in streams)
    assert float(streams[0]['duration'])==28.
    print(result,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--quick',action='store_true',help='360 x 640, single sample, all frames')
    group.add_argument('--stills',action='store_true',help='render a 3 x 3 contact sheet')
    args=parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    if args.stills:stills()
    else:movie(args.quick)
