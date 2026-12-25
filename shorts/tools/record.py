"""Use your own voice. Read the script's lines in order, in one take, then:
usage: record.py <id> <recording.(m4a|mp3|wav)> <models_dir>  -> src/assets/voice_<id>.wav / .json
Keeps your timing. Warns about lines it could not hear, so you can re-record."""
import sys, json, glob, re, difflib, subprocess, pathlib, numpy as np, soundfile as sf, sherpa_onnx
root=pathlib.Path(__file__).resolve().parents[1]; vid,src,md=sys.argv[1:4]; SR=24000
def load(sr): return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',src,'-ac','1','-ar',str(sr),'-af','highpass=f=70','-f','f32le','-'],check=True,capture_output=True).stdout,np.float32)
d=glob.glob(f'{md}/asr/*110m*')[0]
rec=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=f'{d}/model.int8.onnx',tokens=f'{d}/tokens.txt')
s=rec.create_stream(); s.accept_waveform(16000,np.concatenate([load(16000),np.zeros(8000,np.float32)])); rec.decode_stream(s); r=s.result
heard=[]
for tok,ts in zip(r.tokens,r.timestamps):
    if tok.startswith(('▁',' ')) or not heard: heard.append([tok.strip('▁ '),ts])
    else: heard[-1][0]+=tok
norm=lambda w: re.sub(r'[^a-z0-9]','',w.lower())
W=[(w,key) for key,text,_ in json.load(open(root/'src/scripts.json'))[vid]['lines'] for w in text.split()]
n=[norm(w) for w,_ in W]; st=[None]*len(W)
for i,j,l in difflib.SequenceMatcher(None,n,[norm(h[0]) for h in heard],autojunk=False).get_matching_blocks():
    for q in range(l): st[i+q]=heard[j+q][1]
hit=sum(x is not None for x in st)
if hit<.6*len(W): sys.exit(f'Only matched {hit} of {len(W)} words. Is this the right recording for "{vid}"?')
a=load(SR); win=int(.02*SR); lev=np.sqrt(np.convolve(a**2,np.ones(win)/win,'same')); on=np.where(lev>max(.006,lev.max()*.04))[0]
t0,t1=max(0,on[0]/SR-.02),min(len(a)/SR,on[-1]/SR+.06); a=a[int(t0*SR):int(t1*SR)]; L=len(a)/SR
st=[None if x is None else max(0,x-t0) for x in st]; st[0]=0.0
known=[i for i,x in enumerate(st) if x is not None]+[len(W)]; val=lambda i:L if i==len(W) else st[i]
for p,q in zip(known,known[1:]):                       # words it missed share the gap by length
    c=np.cumsum([0]+[len(n[i])+1 for i in range(p,q)])
    for i in range(p+1,q): st[i]=val(p)+(val(q)-val(p))*c[i-p]/c[-1]
def end(i):                                            # a line ends where the voice stops, not where the next starts
    e=val(i+1) if i+1<len(W) else L
    if i+1<len(W) and W[i+1][1]!=W[i][1]:
        k=on[(on/SR-t0>st[i])&(on/SR-t0<e-.03)]; e=min(e,k[-1]/SR-t0+.05) if len(k) else e
    return e
words=[dict(w=w,s=round(st[i],3),e=round(end(i),3),line=k) for i,(w,k) in enumerate(W)]; lines=[]
for key,text,_ in json.load(open(root/'src/scripts.json'))[vid]['lines']:
    q=[w for w in words if w['line']==key]; lines.append(dict(k=key,s=q[0]['s'],e=q[-1]['e'],text=text))
    miss=[W[i][0] for i in range(len(W)) if W[i][1]==key and i not in known]
    if len(miss)>len(q)/2: print(f'  CHECK "{key}": did not hear {" ".join(miss)}')
sf.write(root/f'src/assets/voice_{vid}.wav',a*(.89/np.abs(a).max()),SR)
json.dump(dict(dur=round(L,3),lines=lines,words=words),open(root/f'src/assets/voice_{vid}.json','w'),indent=0)
print(f'{vid}: {L:.1f}s, matched {hit}/{len(W)} words')
