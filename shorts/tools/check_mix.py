"""Intelligibility check: transcribe the final mix (music + sfx on) and compare with the script."""
import sys,json,glob,re,difflib,subprocess,numpy as np,sherpa_onnx
vid,wav,md=sys.argv[1:4]; d=glob.glob(md+'/asr/*110m*')[0]; r=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=d+'/model.int8.onnx',tokens=d+'/tokens.txt')
x=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',wav,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32); s=r.create_stream(); s.accept_waveform(16000,x); r.decode_stream(s)
n=lambda t: re.sub(r"[^a-z' ]"," ",t.lower().replace('-',' ')).split(); a=n(' '.join(l[1] for l in json.load(open('src/scripts.json'))[vid]['lines'])); b=n(s.result.text)
m=difflib.SequenceMatcher(None,a,b,autojunk=False); print(vid,f'{sum(q.size for q in m.get_matching_blocks())/len(a):.0%} of script words heard; diffs:',[(' '.join(a[i:j]),' '.join(b[k:l])) for o,i,j,k,l in m.get_opcodes() if o!='equal'])
