"""Estimated word timing for a script that has not been recorded yet. No AI voice involved.
usage: pace.py <id>  -> src/assets/voice_<id>.json   (tools/record.py replaces it with the timing of your real recording)"""
import json, re, sys, pathlib
root=pathlib.Path(__file__).resolve().parents[1]; vid=sys.argv[1]; cfg=json.load(open(root/'src/scripts.json'))[vid]; k=cfg.get('pace',1.0)
syl=lambda w: max(1,len(re.findall(r'[aeiouy]+',re.sub(r"[^a-z]","",w.lower()).removesuffix('e') or 'a')))
t=0.; lines=[]; words=[]
for key,text,gap in cfg['lines']:
    s0=t
    for w in text.split():
        d=(.115+.125*syl(w)+.008*len(w))*k; words.append(dict(w=w,s=round(t,3),e=round(t+d,3),line=key)); t+=d+(.30 if w[-1] in '.?!' else .13 if w[-1]==',' else 0)*k
    t=words[-1]['e']; lines.append(dict(k=key,s=round(s0,3),e=round(t,3),text=text)); t+=gap
json.dump(dict(dur=round(t,3),lines=lines,words=words),open(root/f'src/assets/voice_{vid}.json','w'),indent=0); print(vid,round(t,2),'s'); [print(' ',l['s'],l['e'],l['k']) for l in lines]
