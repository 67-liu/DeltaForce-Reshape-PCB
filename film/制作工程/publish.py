"""Encode locally. Does not upload or post anything."""
import subprocess as sp
from pathlib import Path
BASE=Path(__file__).resolve().parent
CACHE=BASE/'cache';BATCH=CACHE/'clean'
EXTRA='重塑_正反面翻转_无字无声8秒.mp4'
CONV='settb=1/60000,setpts=N*1000,zscale=matrixin=gbr:matrix=709:rangein=full:range=limited:filter=lanczos:dither=error_diffusion,format=yuv420p,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv'

def clean():
    parts=[BATCH/f'no_title_{a:02d}.mkv' for a in (20,25)]
    if not all(p.is_file() for p in parts):
        raise SystemExit('First run: python film.py --job clean --start 5 --end 6')
    manifest=BATCH/'clean.ffconcat'
    manifest.write_text('ffconcat version 1.0\n'+''.join(f"file '{f.name}'\n" for f in parts),encoding='ascii')
    build=BASE/'build'
    build.mkdir(exist_ok=True)
    dst=build/EXTRA
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',str(manifest),
        '-map','0:v:0','-an','-vf',CONV,'-t','8','-fps_mode','cfr','-r','60','-c:v','libx264',
        '-preset','medium','-crf','12','-g','120','-colorspace','bt709','-color_trc','bt709',
        '-color_primaries','bt709','-color_range','tv','-movflags','+faststart',str(dst)],check=True)
    print(dst)
if __name__=='__main__':clean()
