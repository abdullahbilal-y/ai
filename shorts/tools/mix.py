"""Music + sound design + narration -> -14 LUFS master, built on the explainer-video skill's mixer.
usage: mix.py <id> <workdir> [novoice]   (needs EXPLAINER_ROOT)
novoice writes <id>.novoice.wav: music and effects only, to lay under your own recording in an editor."""
import os, sys, json, numpy as np, subprocess, pathlib
sys.path.insert(0, os.environ['EXPLAINER_ROOT'] + '/core/audio')
import mix_master as mm, synth_audio as sa
from scipy import signal
SR=sa.SR; vid,wd=sys.argv[1:3]; VO='novoice' not in sys.argv[3:]; tag='mix' if VO else 'novoice'; meta=json.load(open(f'{wd}/{vid}.events.json')); D=meta['duration']
def bp(x,a,b,o=2): B,A=signal.butter(o,[a/(SR/2),b/(SR/2)],btype='band'); return signal.lfilter(B,A,x)
def lp(x,a,o=2): B,A=signal.butter(o,a/(SR/2)); return signal.lfilter(B,A,x)
def n(d): return int(d*SR)
def st(x,w=0): 
    k=n(.011); r=np.concatenate([np.zeros(k),x])[:len(x)]; return np.stack([x,x*(1-w)+r*w],-1)
base=sa.synth_sfx
def sfx(kind,seed=42,pan=0.):
    R=np.random.default_rng(seed); T=lambda d: np.arange(n(d))/SR
    if kind=='heartbeat':
        t=T(.55); f=lambda t0,g: g*np.sin(2*np.pi*(46+38*np.exp(-np.maximum(t-t0,0)*30))*(t-t0))*np.exp(-np.maximum(t-t0,0)*17)*(t>=t0); return st(np.tanh(1.9*(f(0,1)+f(.17,.7)))*.62)
    if kind=='burst':
        t=T(.8); x=R.standard_normal(len(t)); return st(np.tanh(1.6*(lp(x,2600)*np.exp(-t*7)*1.5+np.sin(2*np.pi*(38+110*np.exp(-t*22))*t)*np.exp(-t*7)))*.55,.7)
    if kind=='crash':
        t=T(1.3); x=R.standard_normal(len(t)); m=sum(np.sin(2*np.pi*f*t+f)*np.exp(-t*d) for f,d in ((311,6),(523,8),(742,9),(1187,12),(1873,15)))*.16; g=np.zeros(len(t))
        for _ in range(26):
            i=int(R.uniform(.03,.8)**1.4*len(t)); L=min(n(.05),len(t)-i); g[i:i+L]+=R.uniform(.2,.6)*np.sin(2*np.pi*R.uniform(2200,6200)*np.arange(L)/SR)*np.exp(-np.arange(L)/SR*70)
        return st(np.tanh(1.7*(bp(x,90,3800)*np.exp(-t*7)*1.6+m+np.sin(2*np.pi*(36+90*np.exp(-t*18))*t)*np.exp(-t*5)+g*.35*np.exp(-t*2)))*.6,.8)
    if kind=='boing':
        t=T(.75); f=190+120*np.sin(2*np.pi*13*t)*np.exp(-t*4)+90*t; return st(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*5)*.42)
    if kind=='hiss':
        t=T(1.7); return st(bp(R.standard_normal(len(t)),2400,9000)*np.minimum(t*9,1)*np.exp(-t*1.7)*.22,1)
    if kind=='rewind':
        t=T(1.1); f=500+900*np.abs(np.sin(2*np.pi*7*t))*(1-t*.5); return st((np.sin(2*np.pi*np.cumsum(f)/SR)*.10+bp(R.standard_normal(len(t)),1500,6000)*(.6+.4*np.sin(2*np.pi*22*t))*.12)*np.sin(np.pi*np.minimum(t/1.1,1))**.5,.6)
    if kind=='wind':
        t=T(4.2); a=bp(R.standard_normal(len(t)),180,900)*(.7+.3*np.sin(2*np.pi*.8*t)); b=bp(R.standard_normal(len(t)),260,1300)*(.7+.3*np.sin(2*np.pi*.7*t+2)); return np.stack([a,b],-1)*(np.sin(np.pi*np.minimum(t/4.2,1))**.7)[:,None]*.34
    if kind=='thunder':
        t=T(2.2); x=lp(R.standard_normal(len(t)),420,2); return st(np.tanh(5*x*np.exp(-t*1.7)*(.6+.4*np.sin(2*np.pi*5*t)*np.exp(-t)))*.5+bp(R.standard_normal(len(t)),900,6000)*np.exp(-t*26)*.4,.8)
    if kind=='splash':
        t=T(2.0); x=R.standard_normal(len(t)); return st(np.tanh(1.5*(lp(x,1500)*np.exp(-t*4.5)*1.5+bp(R.standard_normal(len(t)),1800,9000)*np.minimum(t*14,1)*np.exp(-t*2.6)*.8+np.sin(2*np.pi*(40+70*np.exp(-t*14))*t)*np.exp(-t*6)))*.55,.8)
    if kind=='bubbles':
        t=T(1.9); g=np.zeros(len(t))
        for _ in range(24):
            i=int(R.uniform(0,.86)*len(t)); L=min(n(R.uniform(.04,.10)),len(t)-i); q=np.arange(L)/SR; f=R.uniform(280,900); g[i:i+L]+=R.uniform(.3,1)*np.sin(2*np.pi*(f*q+f*4.5*q*q))*np.sin(np.pi*q/q[-1])
        return st(g*.26,.7)
    if kind=='thud':
        t=T(.35); return st(np.tanh(2*(np.sin(2*np.pi*(62+70*np.exp(-t*40))*t)*np.exp(-t*16)+lp(R.standard_normal(len(t)),700)*np.exp(-t*30)*.8))*.6)
    if kind=='clunk':
        t=T(.5); return st(sum(np.sin(2*np.pi*f*t)*np.exp(-t*d)*g for f,d,g in ((410,18,.5),(1180,26,.35),(2310,34,.2),(95,14,.8)))*.6,.4)
    if kind=='click':
        t=T(.16); k=lambda a: bp(R.standard_normal(len(t)),1500,7000)*np.exp(-np.maximum(t-a,0)*140)*(t>=a); return st((k(0)+.8*k(.055))*.9)
    if kind=='creak':
        t=T(.9); f=120+45*np.sin(2*np.pi*1.7*t)+20*np.sin(2*np.pi*6*t); return st(bp(signal.sawtooth(2*np.pi*np.cumsum(f)/SR)*(.5+.5*np.sin(2*np.pi*23*t)),200,2600)*np.sin(np.pi*t/.9)*.42,.5)
    if kind=='motor':
        t=T(.75); return st((signal.sawtooth(2*np.pi*(150+40*np.minimum(t*5,1))*t)*.12+bp(R.standard_normal(len(t)),500,2500)*.10)*np.minimum(t*20,1)*np.minimum((.75-t)*14,1).clip(0),.3)
    if kind=='glass':
        t=T(1.5); g=np.zeros(len(t))
        for _ in range(70):
            i=int(R.uniform(0,1)**2.2*.8*len(t)); L=min(n(.12),len(t)-i); q=np.arange(L)/SR; g[i:i+L]+=R.uniform(.2,.8)*np.sin(2*np.pi*R.uniform(2600,9000)*q)*np.exp(-q*R.uniform(35,90))
        return st(np.tanh(1.5*(g*.5+bp(R.standard_normal(len(t)),2500,12000)*np.exp(-t*16)*1.1))*.5,.8)
    return base(kind,seed,pan)
CH=dict(lake=([[50,53,57],[46,50,53],[48,52,55],[45,49,52]],20,1.0),giraffe=([[57,60,64],[53,57,60],[60,64,67],[55,59,62]],16,.9),airbag=([[52,55,59],[52,55,59],[48,52,55],[50,54,57]],18,1.1),jupiter=([[50,53,57],[46,50,53],[53,57,60],[48,52,55]],16,.6))[vid]
def bgm(style,dur,seed=7):
    """Loop-aligned beat: a whole number of bars spans the video so it restarts seamlessly."""
    chords,bars,drv=CH; bar=D/bars; step=bar/16; N=n(D); L=np.zeros(N+SR*2); Rr=np.zeros(N+SR*2); R=np.random.default_rng(3); hz=lambda m:440*2**((m-69)/12)
    def put(t0,x,g=1,p=0.):
        i=n(t0); L[i:i+len(x)]+=x*g*(1-p); Rr[i:i+len(x)]+=x*g*(1+p)
    for b in range(bars):
        c=chords[b%4]; t0=b*bar; t=np.arange(n(bar*1.08))/SR; env=np.minimum(t/.25,1)*np.minimum((t[-1]-t)/.3,1).clip(0)
        for i,m in enumerate(c):
            for dt,p in ((.997,-.5),(1.003,.5)): put(t0,lp(signal.sawtooth(2*np.pi*hz(m)*dt*t+i),900)*env,.050,p)
        for s in range(16):
            if s in (0,3,6,8,11,14): tt=np.arange(n(step*1.7))/SR; put(t0+s*step,np.tanh(2*np.sin(2*np.pi*hz(c[0]-24+(12 if s==14 else 0))*tt))*np.exp(-tt*6)*np.minimum(tt*400,1),.20*drv)
            tt=np.arange(n(.34))/SR; m=c[[0,2,1,2,0,1,2,1][s%8]]+12+(12 if s%8==4 else 0); put(t0+s*step,(np.sin(2*np.pi*hz(m)*tt)+.35*np.sin(4*np.pi*hz(m)*tt))*np.exp(-tt*13)*np.minimum(tt*300,1),.085,.55*(-1)**s)
            if s%2==0 or drv>1: h=np.arange(n(.05))/SR; put(t0+s*step,bp(R.standard_normal(len(h)),6000,14000)*np.exp(-h*90),(.10 if s%4==2 else .05)*drv,.2)
            if s in ((0,8) if drv<1 else (0,4,8,12)): k=np.arange(n(.3))/SR; put(t0+s*step,np.sin(2*np.pi*(43*k+4.2*(1-np.exp(-k*32))))*np.exp(-k*11),.42*min(1,drv+.15))
            if s in (4,12): k=np.arange(n(.2))/SR; put(t0+s*step,bp(R.standard_normal(len(k)),900,5200)*np.exp(-k*26),.16*drv)
    for a in (L,Rr): a[:SR*2]+=a[N:N+SR*2]          # wrap tails into the start for the loop
    x=np.stack([L[:N],Rr[:N]],-1); x/=np.abs(x).max(); return x if n(dur)<=N else np.concatenate([x,np.zeros((n(dur)-N+2,2))])[:max(1,n(dur))]
from scipy.ndimage import uniform_filter1d
def duck(voice,total,duck_db=-9.0):
    """Same envelope as the skill's mixer (120 ms detector, 220 ms smoothing) with running means instead of O(n*m) convolution."""
    env=np.ones(total); v=min(len(voice),total); lev=uniform_filter1d(np.abs(voice[:v]).max(1),int(.12*SR),mode='constant'); s=uniform_filter1d((lev>.015).astype(float),int(.22*SR),mode='constant')
    env[:v]=1-np.clip(s*1.25,0,1)*(1-10**(duck_db/20)); return env
mm.compute_ducking_envelope=duck; mm.synth_sfx=sfx; mm.synth_bgm=bgm; root=pathlib.Path(__file__).resolve().parents[1]
ev=[dict(e,gain=e['gain']*.62) for e in meta['events']]
r=mm.build_master_mix(D,f'{wd}/{vid}.{tag}.full.wav',bgm_style='custom',bgm_gain=.36,events=ev,voice_path=str(root/f'src/assets/voice_{vid}.wav') if VO else None,voice_offset=0.0)
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{wd}/{vid}.{tag}.full.wav','-t',f'{D:.4f}',f'{wd}/{vid}.{tag}.wav'],check=True); print(vid,r['sfxCount'],'sfx')
