"""Source-scene exporter for the final eight seconds and transparent-title cutaways."""
from render import *
import os,traceback,hashlib
from datetime import datetime
def encode_pipe(filename,w,h,fps,lossless,crf=13):
    config=['-vf','vflip','-c:v','libx264rgb','-preset','ultrafast','-crf','0','-g',str(fps),'-threads','5'] if lossless else ['-vf','vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p','-c:v','libx264','-profile:v','high','-preset','fast','-crf',str(crf),'-g',str(fps*2),'-bf','3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart','-threads','5']
    return sp.Popen(['ffmpeg','-nostdin','-loglevel','error','-hide_banner','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-an',*config,str(filename)],stdin=sp.PIPE)
def finish(proc):
    proc.stdin.close()
    code=proc.wait()
    if code:raise RuntimeError('encoder failed %d'%code)
def check(path,num):
    res=sp.check_output(['ffprobe','-loglevel','error','-count_packets','-select_streams','v:0','-show_entries','stream=nb_read_packets','-of','default=noprint_wrappers=1:nokey=1',str(path)])
    assert int(res)==num,(res,num)
PARTS=[(0,4),(4,8),(8,12),(12,16),(16,20),(20,25),(25,28)]
def render_cut(args):
    batch=BASE/'cache'/args.job;batch.mkdir(parents=True,exist_ok=True)
    reprise=BASE/'续拍素材';reprise.mkdir(exist_ok=True)
    fps=args.fps; w=args.width; h=round(w*16/9)
    callback=(batch/'progress.log').open('a',encoding='utf-8')
    def log(m):
        now=datetime.now().strftime('%H:%M:%S')
        print(now,m,flush=True);callback.write(f'{now} {m}\n');callback.flush()
    based=[*(BASE/'shaders').rglob('*.*'),BASE/'render.py',BASE/'story.py',BASE/'titles.py',BASE/'film.py']
    fingerprint=hashlib.sha256(b''.join(x.read_bytes() for x in sorted(based))).hexdigest()
    receipt=batch/'config.json'
    cfg={'fingerprint':fingerprint,'w':w,'fps':fps,'s':args.samples,'taps':args.taps}
    if receipt.exists() and json.loads(receipt.read_text())!=cfg:raise RuntimeError('Use --job to choose a new job id for changed source.')
    receipt.write_text(json.dumps(cfg))
    st=Studio(w,h,args.taps);start=time.perf_counter()
    log(f'Master {w}x{h}, {fps}fps, {args.samples} temporal samples')
    for p,(a,b) in enumerate(PARTS):
        if p<args.start or p>args.end:continue
        out=batch/f'shot_{a:02d}_{b:02d}.mkv'
        if out.exists():
            check(out,(b-a)*fps);log(f'verified {a}-{b}');continue
        temp=out.with_suffix('.partial.mkv')
        proc=encode_pipe(temp,w,h,fps,True)
        saveclean=a>=20
        if saveclean: proc2=encode_pipe(batch/f'no_title_{a:02d}.mkv',w,h,fps,True)
        t0=time.perf_counter()
        for f in range(a*fps,b*fps):
            t=f/fps
            # Longer exposure for whip moves and glints. Keep detail on slow-moving foil.
            fast=4<=t<12 or 17<=t<20 or 21.35<t<22.37 or 23.57<t<24.74
            shutter=(.45 if fast else .32)/fps
            samples=(args.samples+2 if (fast and args.samples>=3) else args.samples)
            raw=st.picture(t,'film',samples,shutter)
            proc.stdin.write(raw)
            if saveclean:
                proc2.stdin.write(raw if t<24.99 else st.clean_copy(t))
            if (f+1)%(fps//2)==0:
                dt=time.perf_counter()-t0
                log('frame %4d/%d | t=%5.2f | %.2f fps | %.0f s elapsed'%(f+1,28*fps,(f+1)/fps,(f+1-a*fps)/dt,time.perf_counter()-start))
        if saveclean:finish(proc2)
        finish(proc)
        check(temp,(b-a)*fps)
        temp.replace(out)
        log(f'committed {a}-{b}, {out.stat().st_size/1048576:.1f} MiB')
    log('Render run finished.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1080);p.add_argument('--fps',type=int,default=60)
    p.add_argument('--job',default='clean')
    p.add_argument('--start',type=int,default=5);p.add_argument('--end',type=int,default=6)
    p.add_argument('--samples',type=int,default=5);p.add_argument('--taps',type=int,default=34)
    render_cut(p.parse_args())
