"""Narration + word timings. usage: voice.py <id> <models_dir>  -> src/assets/voice_<id>.wav / .json"""
import sys, json, glob, re, difflib, numpy as np, soundfile as sf, pathlib
from kokoro_onnx import Kokoro
import sherpa_onnx
from scipy.signal import resample_poly
root=pathlib.Path(__file__).resolve().parents[1]; vid,md=sys.argv[1:3]
cfg=json.load(open(root/'src/scripts.json'))[vid]
k=Kokoro(f'{md}/kokoro-v1.0.onnx',f'{md}/voices-v1.0.bin')
d=glob.glob(f'{md}/asr/*110m*')[0]
rec=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=f'{d}/model.int8.onnx',tokens=f'{d}/tokens.txt')
norm=lambda w: re.sub(r"[^a-z0-9]","",w.lower())
SR=24000; out=[]; t=0.0; lines=[]; words=[]; heard=[]
for key,text,gap in cfg['lines']:
    a,sr=k.create(text,voice=cfg['voice'],speed=cfg['speed'],lang='en-us')
    a=a.astype(np.float32); nz=np.where(np.abs(a)>0.012)[0]; a=a[max(0,nz[0]-240):min(len(a),nz[-1]+900)]
    # pad for ASR edges, then read token timestamps
    pad=int(.4*16000); b=resample_poly(a,2,3).astype(np.float32); b=np.concatenate([np.zeros(pad),b,np.zeros(pad)]).astype(np.float32)
    s=rec.create_stream(); s.accept_waveform(16000,b); rec.decode_stream(s); r=s.result; heard.append(r.text)
    aw=[]
    for tok,ts in zip(r.tokens,r.timestamps):
        if tok.startswith(('▁',' ')) or not aw: aw.append([tok.strip('▁ '),ts-.4])
        else: aw[-1][0]+=tok
    W=text.split(); n=[norm(w) for w in W]; m=[norm(w[0]) for w in aw]; L=len(a)/SR
    st=[None]*len(W)
    for i,j,l in difflib.SequenceMatcher(None,n,m,autojunk=False).get_matching_blocks():
        for q in range(l): st[i+q]=max(0,aw[j+q][1])
    st[0]=0.0
    known=[i for i,x in enumerate(st) if x is not None]+[len(W)]; val=lambda i:L if i==len(W) else st[i]
    for p,q in zip(known,known[1:]):
        c=np.cumsum([0]+[len(n[i])+1 for i in range(p,q)]); 
        for i in range(p+1,q): st[i]=val(p)+(val(q)-val(p))*c[i-p]/c[-1]
    for i,w in enumerate(W): words.append(dict(w=w,s=round(t+st[i],3),e=round(t+(st[i+1] if i+1<len(W) else L),3),line=key))
    lines.append(dict(k=key,s=round(t,3),e=round(t+L,3),text=text)); out+= [a,np.zeros(int(gap*SR),np.float32)]; t+=len(a)/SR+int(gap*SR)/SR
x=np.concatenate(out); x*=.89/np.abs(x).max(); sf.write(root/f'src/assets/voice_{vid}.wav',x,SR)
json.dump(dict(dur=round(t,3),lines=lines,words=words),open(root/f'src/assets/voice_{vid}.json','w'),indent=0)
print(vid,round(t,2)); [print('  ',l['s'],l['k'],'|',h) for l,h in zip(lines,heard)]
