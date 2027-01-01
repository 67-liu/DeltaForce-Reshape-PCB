"""Render metal contacts, trace etching and movement only. No music required."""
from pathlib import Path
from scipy import signal
import soundfile as sf,numpy as np
from story import BASE,CUES,sm
import subprocess as sp,re,math
cache=BASE/'cache';rng=np.random.default_rng(25994)
sr=48000
cache.mkdir(exist_ok=True)
fx=np.zeros((sr*28,2),dtype=np.float64)
def hp(data,lo,hi):
    return signal.sosfilt(signal.butter(3,(lo,hi),fs=sr,btype='band',output='sos'),data,axis=0)
def band(n,l,h):
    f=hp(rng.standard_normal(n),l,h)
    return f/np.std(f)
def sec(d):return np.arange(int(round(sr*d)))/sr
def pan(a,p):
    angle=(np.clip(np.array(p),-1.,1.)+1.)*np.pi/4
    return np.column_stack([a*np.cos(angle),a*np.sin(angle)])
def level(x,db):
    return x*10**(db/20.)/(np.max(abs(x))+1e-10)
def stamp(start,lr):
    i=round(start*sr); j=i+len(lr)
    fx[max(i,0):min(j,len(fx))]+=lr[max(0,-i):len(lr)-max(0,j-len(fx))]
def tick(t0,db,p,grain=1.):
    # A short inharmonic switch, five to ten millisecond attack tail.
    t=sec(.105)
    a=band(len(t),3400*grain,8900*grain)*np.exp(-t*257)*.7+band(len(t),1180*grain,2870*grain)*np.exp(-t*119)
    a+=band(len(t),550,1250)*.28*np.exp(-t*55)
    a*=1.-np.exp(-t*7200)
    stamp(t0,pan(level(a,db),p))
def air(t0,duration,db,pfrom,pto,tone=1.,slow=.48):
    t=sec(duration);u=t/duration;n=len(t)
    k=(u-slow)/np.where(u<slow,slow,1.-slow)
    envelope=(np.maximum(0.,1.-k*k)**3.6)
    breath=band(n,114*tone,415*tone)*.82+band(n,482*tone,1340*tone)*.46+band(n,1280*tone,5300*tone)*np.exp(-(k*3.1)**2)*.29
    p=pfrom+(pto-pfrom)*u
    body=pan(breath*envelope,p)
    body+=np.column_stack([band(n,832*tone,5400*tone)*envelope,band(n,926*tone,5400*tone)*envelope])*.12
    stamp(t0-duration*slow,level(body,db))
def etch(begin,end,db,side):
    t=sec(end-begin);n=len(t)
    env=np.minimum(1.,t/.025)*np.minimum(1.,(t[-1]-t)/.055)
    flutter=np.clip(signal.sosfilt(signal.butter(2,58,fs=sr,output='sos'),rng.standard_normal(n))*15+.6,0.,1.23)
    noise=band(n,2450,4910)*.56+band(n,7250,10920)*.26+band(n,840,1870)*.34
    stamp(begin,pan(level(noise*env*flutter,db),np.linspace(-side,side,n)))
for j in range(5):
    tick(.09+.34*j,-30.4-1.5*(j%2),-.25+.133*j,.87+.18*rng.random())
air(1.96,.66,-24.,.60,-.37,1.30)
for j in range(7):
    tick(2.06+j*.168,-33.1+.5*(j%3),.22-j*.04,.81+rng.random()*.29)
air(3.965,.81,-22.7,-.38,.39,1.20,.75)
for i,(u,v) in enumerate(CUES):
    tick(u,-31.4+(i%4)*.5,(-.22+.22*(i%3)),.77+rng.random()*.35)
    tick(v,-35.+(i%3),.32-.24*(i%4),.8+.3*rng.random())
for k in range(4):
    etch(4.+k*2,5.94+k*2,-30.4+(k%2)*.65,.36 if k%2==0 else -.36)
    air(5.96+k*2,.5 if k<3 else .81,-25.6 if k<3 else -22.8,-.46,.50,1.85 if k<3 else 1.27,.67)
# The acoustic pause around the center ring stays open.
for j in range(10):
    t=12.+(j*.05+.04)/.27
    tick(t,-36.9+.45*(j%3),.12-.03*j,.98)
air(14.01,.62,-30.,.35,-.22,1.3)
air(15.99,1.11,-23.9,-.27,.25,.91,.70)
air(16.49,.96,-23.9,-.17,.42,1.82,.28)
for j in range(2):air(16.98+j,.57,-26.8,-.47*(-1)**j,.51*(-1)**j,1.15,.49)
air(19.958,.92,-20.8,-.35,.49,.76,.73)
air(20.071,.68,-23.2,.11,-.14,1.68,.22)
for t0,direction in ((21.878,1.),(24.129,-1.)):
    air(t0,.897,-19.8,-.68*direction,.68*direction,1.04)
    air(t0-.016,.338,-24.3,-.46*direction,.56*direction,1.74)
    tick(t0,-28.6,0.,.80)
air(25.14,.49,-27.3,-.2,.09,1.57)
tick(25.06,-31.,-.21,.95)
# Small room tail to bind the clicks. No additional notes or samples.
l=sec(.34)
for ch in [0,1]:
    ir=band(len(l),540,8500)*np.exp(-l*21)*(1-np.exp(-l*40))
    ir[:int(.015*sr)]=0.
    ir/=np.linalg.norm(ir)
    fx[:,ch]+=.215*signal.fftconvolve(fx[:,1-ch],ir,mode='full')[:len(fx)]
if __name__=='__main__':
    sf.write(str(cache/'fx.wav'),fx,sr,subtype='FLOAT')
    print('FX',fx.shape)
