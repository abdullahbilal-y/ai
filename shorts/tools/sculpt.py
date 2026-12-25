"""Procedural sculpting: signed-distance models -> meshes with colour + baked ambient occlusion.
usage: sculpt.py <model> ; writes src/assets/<model>.bin/.json"""
import sys, json, pathlib, numpy as np
from skimage.measure import marching_cubes
OUT=pathlib.Path(__file__).resolve().parents[1]/'src/assets'
V=lambda *a: np.array(a,np.float32)
def L(p): return np.sqrt((p*p).sum(-1))
def sph(p,c,r): return L(p-V(*c))-r
def ell(p,c,r):
    q=(p-V(*c)); r=V(*r); k0=L(q/r); k1=L(q/(r*r)); return k0*(k0-1)/np.maximum(k1,1e-6)
def cap(p,a,b,ra,rb=None):
    rb=ra if rb is None else rb; a,b=V(*a),V(*b); ab=b-a
    h=np.clip(((p-a)@ab)/(ab@ab),0,1); return L(p-a-h[...,None]*ab)-(ra+(rb-ra)*h)
def box(p,c,h,r=0.):
    q=np.abs(p-V(*c))-V(*h)+r; return L(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def cyl(p,c,r,h,ax=1,rd=.0):
    q=p-V(*c); o=[i for i in range(3) if i!=ax]; d=np.stack([np.hypot(q[...,o[0]],q[...,o[1]])-r+rd,np.abs(q[...,ax])-h+rd],-1)
    return L(np.maximum(d,0))+np.minimum(d.max(-1),0)-rd
def tor(p,c,R,r,ax=1):
    q=p-V(*c); o=[i for i in range(3) if i!=ax]; return np.hypot(np.hypot(q[...,o[0]],q[...,o[1]])-R,q[...,ax])-r
def su(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def sm(a,b,k): return -su(-a,b,k)       # smooth subtract b from a
def chain(p,pts,rs,k=.05):
    d=None
    for i in range(len(pts)-1):
        c=cap(p,pts[i],pts[i+1],rs[i],rs[i+1]); d=c if d is None else su(d,c,k)
    return d
def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return a*(1-t)+b*t
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def hx(h): return V(*[int(h[i:i+2],16)/255 for i in (1,3,5)])
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def fill(p,c): return np.broadcast_to(hx(c) if isinstance(c,str) else c,p.shape).copy()
rng=np.random.default_rng(5)
def vnoise(p,f,seed=0):
    g=np.random.default_rng(seed).random((32,32,32),dtype=np.float32); q=p*f; i=np.floor(q).astype(int); u=q-i; u=u*u*(3-2*u); r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                w=(u[...,0] if a else 1-u[...,0])*(u[...,1] if b else 1-u[...,1])*(u[...,2] if c else 1-u[...,2])
                r=r+w*g[(i[...,0]+a)%32,(i[...,1]+b)%32,(i[...,2]+c)%32]
    return r*2-1
def mesh(f,lo,hi,vox,col,ao=1.0,aos=.75,skin=None):
    lo,hi=np.array(lo,float),np.array(hi,float); n=np.ceil((hi-lo)/vox).astype(int)+1
    xs=[(lo[i]+np.arange(n[i])*vox).astype(np.float32) for i in range(3)]
    vol=np.empty(n,np.float32)
    for s in range(0,n[0],24):
        X=np.stack(np.meshgrid(xs[0][s:s+24],xs[1],xs[2],indexing='ij'),-1); vol[s:s+24]=f(X)
    v,t,_,_=marching_cubes(vol,0,spacing=(vox,)*3); v=(v+lo).astype(np.float32)
    e=vox*.6; g=np.stack([f(v+V(*(e*(np.arange(3)==i))))-f(v-V(*(e*(np.arange(3)==i)))) for i in range(3)],-1)
    g/=np.maximum(L(g)[:,None],1e-9)
    # orient faces along the gradient
    fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); 
    if (fn*g[t[:,0]]).sum()<0: t=t[:,::-1]
    occ=0;w=0
    for h,wt in ((.03,1),(.07,.9),(.15,.7),(.3,.45)):
        h*=ao; occ=occ+wt*np.clip((h-f(v+g*h))/h,0,1); w+=wt
    A=1-aos*np.clip(occ/w*1.7,0,1)
    c=lin(np.clip(col(v,g),0,1)); c=c*(A[:,None]**V(.85,1.0,1.08))
    d=dict(p=v,n=g.astype(np.float32),c=c.astype(np.float32),i=t.astype(np.uint32))
    if skin: d['si'],d['sw']=skin(v)
    return d
def save(name,parts):
    man={};blob=b''
    for k,m in parts.items():
        e={'nv':len(m['p']),'ni':int(m['i'].size)}
        for a,arr in dict(p=m['p'],n=(m['n']*32767).astype(np.int16),c=(np.clip(m['c'],0,1)*65535).astype(np.uint16),i=m['i'],**({'si':m['si'].astype(np.uint16),'sw':m['sw'].astype(np.float32)} if 'si' in m else {})).items():
            b=np.ascontiguousarray(arr).tobytes(); b+=b'\0'*(-len(b)%4); e[a]=len(blob); blob+=b
        man[k]=e; print(name,k,e['nv'],'verts',np.round(m['p'].min(0),2),np.round(m['p'].max(0),2))
    (OUT/f'{name}.bin').write_bytes(blob); json.dump(man,open(OUT/f'{name}.json','w'))

# ------------------------------------------------------------------ giraffe
NB=V(.70,2.52,0); NT=V(1.36,4.30,0); NJ=6     # neck base/top, joints
def giraffe():
    def f(p):
        q=p*V(1,1,1.22); az=np.abs(p[...,2]); s=np.stack([p[...,0],p[...,1],az],-1)
        b=cap(q,(-.72,2.12,0),(-.05,2.08,0),.40,.47); b=su(b,cap(q,(-.05,2.08,0),(.5,2.2,0),.47,.47),.1)
        b=su(b,sph(q,(.42,2.58,0),.24),.3); b=su(b,sph(q,(-.86,2.22,0),.33),.2)
        nk=chain(q,[(.62,2.42,0),(.86,2.98,0),(1.12,3.66,0),(1.36,4.30,0)],[.36,.235,.175,.15],.12); d=su(b,nk,.22)
        # head
        h=ell(p,(1.43,4.39,0),(.2,.165,.135)); h=su(h,cap(p,(1.5,4.36,0),(1.86,4.15,0),.115,.078),.09)
        h=su(h,ell(p,(1.90,4.13,0),(.095,.072,.082)),.05); h=su(h,cap(p,(1.45,4.27,0),(1.84,4.075,0),.075,.045),.05)
        h=su(h,sph(s,(1.52,4.45,.085),.05),.05)
        h=sm(h,sph(s,(1.965,4.165,.045),.017),.015)
        d=su(d,h,.08)
        o=su(cap(s,(1.37,4.5,.06),(1.30,4.74,.085),.034,.028),sph(s,(1.298,4.755,.086),.045),.025); d=su(d,o,.04)
        # ears (flattened)
        eq=s-V(1.30,4.46,.13); a=np.array([-.35,.25,.9]);a/=np.linalg.norm(a); u=eq@a.astype(np.float32); r=eq-u[...,None]*a.astype(np.float32)
        wd=.062*np.sqrt(np.clip(1-((u-.13)/.15)**2,0,1))+.004; e=np.maximum(np.hypot(r[...,0]*2.4,r[...,1])-wd,np.abs(u-.13)-.15)*.6
        d=su(d,e,.03)
        # legs
        fl=chain(s,[(.50,2.05,.17),(.53,1.55,.19),(.53,1.06,.20),(.53,.62,.20),(.52,.24,.20),(.56,.1,.20)],[.25,.135,.082,.052,.055,.06],.05)
        fl=su(fl,sph(s,(.545,1.07,.20),.088),.05); fl=su(fl,sph(s,(.52,.25,.20),.066),.03)
        hl=chain(s,[(-.76,2.05,.17),(-.62,1.55,.20),(-.86,1.02,.20),(-.80,.6,.20),(-.79,.24,.20),(-.75,.1,.20)],[.33,.17,.082,.053,.055,.06],.06)
        hl=su(hl,sph(s,(-.875,1.02,.2),.075),.05); hl=su(hl,sph(s,(-.79,.25,.20),.064),.03)
        hf=np.minimum(cap(s,(.565,.055,.2),(.565,.12,.2),.085,.06),cap(s,(-.74,.055,.2),(-.74,.12,.2),.082,.058)); hf=np.maximum(hf,-p[...,1]+.0)
        d=su(d,fl,.12); d=su(d,hl,.12); d=su(d,hf,.02)
        t=chain(p,[(-1.13,2.36,0),(-1.26,2.05,0),(-1.27,1.6,0)],[.05,.03,.022],.04); t=su(t,ell(p,(-1.28,1.42,0),(.05,.19,.05)),.04); d=su(d,t,.05)
        # mane
        ab=NT-NB; nrm=V(-ab[1],ab[0],0)/L(ab); u=np.clip(((p-NB)@ab)/(ab@ab),.0,1.02); c=NB+u[...,None]*ab+nrm*(.30-.155*np.minimum(u*1.6,1)-.0*u)[...,None]
        w=p-c; m=np.sqrt((w[...,2]*2.6)**2+(w[...,0]**2+w[...,1]**2))-.062; d=su(d,m*.7,.03)
        return d
    seeds=[]
    R=np.random.default_rng(11)
    cand=R.uniform([-1.3,.9,-.6],[1.9,4.6,.6],(40000,3)).astype(np.float32); fv=f(cand); cand=cand[np.abs(fv)<.03]
    for c in cand:
        sp=.215 if c[1]<2.75 else .165
        if all(np.linalg.norm(c-q)>sp for q in seeds): seeds.append(c)
    from scipy.spatial import cKDTree
    T=cKDTree(np.array(seeds))
    def col(v,n):
        w=v+.022*np.stack([vnoise(v,9,i) for i in range(3)],-1)
        dd,ii=T.query(w,k=2); edge=dd[:,1]-dd[:,0]; cream=hx('#f3dcae')
        tone=R.random(len(seeds))[ii[:,0]]; br=mix(fill(v,'#b06424'),fill(v,'#8a4617'),tone); br=mix(br*1.0,br*.78,ss(.12,.0,dd[:,0]))
        c=mix(fill(v,cream),br,ss(.018,.05,edge))
        c=mix(c,fill(v,cream),ss(1.15,.8,v[:,1]))                          # pale socks
        head=ss(1.38,1.52,v[:,0])*ss(3.9,4.05,v[:,1]); c=mix(c,fill(v,'#d9a566'),head)
        c=mix(c,fill(v,'#7d6152'),ss(1.80,1.92,v[:,0])*(v[:,1]>3.8))
        c=mix(c,fill(v,'#3a2a22'),((v[:,1]>4.70)).astype(float))
        c=mix(c,fill(v,'#3d2c23'),ss(.13,.10,v[:,1])); c=mix(c,fill(v,'#2e211b'),((v[:,0]<-1.18)&(v[:,1]<1.6)).astype(float))
        ab=NT-NB; nrm=V(-ab[1],ab[0],0)/L(ab); u=((v-NB)@ab)/(ab@ab); off=(v-NB)@nrm
        mane=(u>.05)&(u<1.03)&(off>(.30-.155*np.minimum(u*1.6,1))+.012)&(np.abs(v[:,2])<.04); c=mix(c,fill(v,'#8a4a20'),mane.astype(float))
        belly=ss(-.2,-.75,n[:,1])*(v[:,1]>1.4)*(v[:,1]<2.4); return mix(c,fill(v,cream),belly*.9)
    # bones: 0 body, 1..6 neck, 7 head, 8 FL,9 FR (z>0 first), 10 hind legs
    def skin(v):
        n=len(v); W=np.zeros((n,11),np.float32); ab=NT-NB; u=((v-NB)@ab)/(ab@ab)
        isn=ss(-.16,.02,u)*(v[:,0]>.2)*(v[:,1]>2.2); x=np.clip(u*NJ,0,NJ)   # x: neck param in joints
        W[:,0]=1
        nw=np.zeros((n,8),np.float32); 
        for j in range(NJ): nw[:,1+j]=np.clip(1-np.abs(x-(j+.5))/1.0,0,1)
        nw[:,1]=np.where(x<.5,1,nw[:,1]); hd=(ss(.93,1.02,u)); nw[:,1:7]*=(1-hd)[:,None]; nw[:,7]=hd; nw/=np.maximum(nw.sum(1,keepdims=True),1e-6)
        W[:,:8]=W[:,:8]*(1-isn)[:,None]+nw*isn[:,None]
        lg=ss(2.0,1.62,v[:,1])*(v[:,0]>.15); 
        for k,sg in ((8,1),(9,-1)):
            w=lg*(v[:,2]*sg>0); W*=(1-w)[:,None]; W[:,k]+=w
        w=ss(2.0,1.6,v[:,1])*(v[:,0]<-.2)*(v[:,0]>-1.1); W*=(1-w)[:,None]; W[:,10]+=w
        idx=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,idx,1); return idx,w/w.sum(1,keepdims=True)
    save('giraffe',{'body':mesh(f,(-1.4,-.03,-.62),(2.08,4.88,.62),.0125,col,ao=1.1,skin=skin)})
def organs():
    def heart(p):
        d=ell(p,(0,-.02,0),(.36,.46,.32)); d=su(d,ell(p,(.06,-.36,.05),(.2,.25,.19)),.15); d=su(d,ell(p,(-.2,.30,.04),(.2,.17,.2)),.1); d=su(d,ell(p,(.22,.30,-.04),(.19,.16,.19)),.1)
        g=np.abs(p@V(.8,.45,.5)-.04)-.0; d=d+.028*np.exp(-(g/.03)**2)
        ao=chain(p,[(.02,.2,.02),(.02,.58,.0),(.14,.76,.0),(.32,.70,-.04),(.38,.45,-.1)],[.115,.11,.105,.095,.09],.04); 
        for x in (.05,.15,.25): ao=su(ao,cap(p,(x,.72,0),(x-.02+.02*x,.95,.0),.04,.036),.03)
        d=su(d,ao,.04); vc=cap(p,(-.22,.25,.06),(-.24,.86,.06),.085,.08); d=su(d,vc,.04)
        pa=chain(p,[(.12,.22,.2),(.05,.46,.2),(-.12,.56,.1)],[.09,.085,.07],.03); return su(d,pa,.03)
    def hc(v,n):
        c=mix(fill(v,'#c8202c'),fill(v,'#8f1220'),.5+.5*vnoise(v,6)); c=mix(c,fill(v,'#ff5a4e'),ss(.40,.52,v[:,1])*(v[:,0]>-.13))
        c=mix(c,fill(v,'#3f6fd8'),ss(.40,.5,v[:,1])*(v[:,0]<-.14)); 
        # coronary vessels
        cv=np.abs(vnoise(v*V(1,.6,1),4.5,3)); c=mix(c,fill(v,'#ff8b6a'),ss(.035,.012,cv)*(v[:,1]<.25)); return c
    def brain(p):
        q=p*V(1,1,1); d=ell(q,(0,0,0),(.46,.33,.36)); w=q+.06*np.stack([vnoise(q,5,i) for i in range(3)],-1)
        fold=np.abs(vnoise(w,7.5,9)); d=d+.045*np.exp(-(fold/.12)**2)*1.0; d=d+.06*np.exp(-(p[...,2]/.02)**2)*(p[...,1]>-.1)
        cb=ell(p,(-.33,-.24,0),(.2,.14,.24))+.012*np.sin(p[...,1]*95); d=su(d,cb,.02); return su(d,cap(p,(-.18,-.2,0),(-.32,-.62,0),.09,.07),.05)
    def bc(v,n):
        c=mix(fill(v,'#f5a3a0'),fill(v,'#c65a66'),ss(-.02,-.3,-L(v*V(1/.46,1/.33,1/.36))+.93)); return mix(c,fill(v,'#f2b5a2'),ss(-.2,-.3,v[:,1]))
    save('organs',{'heart':mesh(heart,(-.6,-.72,-.5),(.6,1.05,.5),.013,hc,ao=.8),'brain':mesh(brain,(-.62,-.76,-.5),(.6,.45,.5),.011,bc,ao=.5,aos=.9)})
# ------------------------------------------------------------------ airbag
def quad(v,c,r,ax=2,sg=1):   # crash-test marker: returns mask, dark
    o=[i for i in range(3) if i!=ax]; a=v[:,o[0]]-c[o[0]]; b=v[:,o[1]]-c[o[1]]; R=np.hypot(a,b); return ((R<r)&(v[:,ax]*sg>c[ax]*sg)),((a*b>0)|(R>r*.86))
def dummy():
    SK='#f2a93b'; JT='#2c3140'
    def head(p):
        d=ell(p,(0,.13,0),(.098,.122,.08)); d=su(d,ell(p,(.03,.06,0),(.075,.07,.06)),.05); d=su(d,cap(p,(.095,.115,0),(.108,.085,0),.012,.016),.03)
        d=su(d,ell(p,(.07,.145,0),(.045,.018,.06)),.02)
        for s in (1,-1): d=sm(d,ell(p,(.096,.125,.034*s),(.018,.013,.02)),.012); d=su(d,ell(p,(-.005,.115,.083*s),(.022,.03,.01)),.012)
        d=sm(d,cap(p,(.10,.045,-.022),(.10,.045,.022),.004),.008)
        nk=cap(p,(-.02,-.09,0),(-.005,.03,0),.044); 
        for y in (-.075,-.045,-.015): nk=np.minimum(nk,tor(p,(-.015,y,0),.043,.011))
        return np.minimum(d,nk)
    def hcol(v,n):
        c=fill(v,SK); c=mix(c,fill(v,JT),((v[:,1]<.005)&(v[:,0]<.045)).astype(float))
        for sg in (1,-1):
            m,k=quad(v,(-.015,.175,.045*sg),.034,2,sg); c[m]=hx('#ffd84a'); c[m&k]=hx('#15171d')
        return c
    def torso(p):
        q=p*V(1,1,.72); d=cap(q,(-.02,.08,0),(0,.36,0),.115,.125); d=su(d,cap(p,(-.01,.44,-.15),(-.01,.44,.15),.062),.08); d=su(d,cap(p,(-.01,.45,0),(-.01,.52,0),.052),.03)
        for y in (.18,.235,.29,.345): d=d+.007*np.exp(-((p[...,1]-y)/.008)**2)*(p[...,0]>.03)*(np.abs(p[...,2])<.13)
        return d
    def tcol(v,n):
        c=fill(v,SK); c=mix(c,fill(v,JT),(v[:,1]<.07).astype(float)); c=mix(c,fill(v,JT),(v[:,1]>.495).astype(float)); 
        m,k=quad(v,(.06,.40,0),.036,0,1); m=((np.hypot(v[:,1]-.41,v[:,2])<.036)&(v[:,0]>.05)); k=((v[:,1]-.41)*v[:,2]>0)|(np.hypot(v[:,1]-.41,v[:,2])>.031); c[m]=hx('#ffd84a'); c[m&k]=hx('#15171d'); return c
    def limb(a,b,r1,r2,mk=True):
        a_,b_=V(*a),V(*b)
        def f(p):
            d=cap(p,a_,b_,r1,r2); m=(a_+b_)/2; d=su(d,sph(p,m*.9,max(r1,r2)*1.04),.04)
            return np.minimum(d,np.minimum(cyl(p,a,r1*.92,r1*1.12,2,.008),cyl(p,b,r2*.92,r2*1.15,2,.008)))
        def c(v,n):
            c=fill(v,SK); j=(L((v-a_)[:,:2])<r1*1.0)|(L((v-b_)[:,:2])<r2*1.0); j=j&(np.abs(v[:,2])>min(r1,r2)*.85); c[j]=hx(JT)
            return c
        return f,c
    def hand(p): return su(ell(p,(.04,0,0),(.05,.032,.04)),cap(p,(.06,-.02,0),(.03,-.05,0),.016),.03)
    parts={'head':mesh(head,(-.14,-.16,-.12),(.15,.28,.12),.0032,hcol,ao=.25),'torso':mesh(torso,(-.2,-.1,-.26),(.2,.6,.26),.0055,tcol,ao=.35)}
    def pel(p): q=p*V(1,1,.7); return su(ell(p,(0,0,0),(.12,.1,.16)),cap(p,(0,-.01,-.09),(0,-.01,.09),.08),.05)
    parts['pelvis']=mesh(pel,(-.2,-.16,-.22),(.2,.16,.22),.006,lambda v,n:fill(v,JT),ao=.3)
    for k,(b,r1,r2) in dict(uarm=((0,-.27,0),.05,.04),farm=((.24,0,0),.04,.03),thigh=((.42,0,0),.082,.058),shin=((0,-.40,0),.056,.042)).items():
        f,c=limb((0,0,0),b,r1,r2); lo=np.minimum(0,V(*b))-.12; hi=np.maximum(0,V(*b))+.12; parts[k]=mesh(f,lo,hi,.0045,c,ao=.25)
    parts['hand']=mesh(hand,(-.04,-.1,-.07),(.12,.06,.07),.003,lambda v,n:fill(v,SK),ao=.2)
    def shoe(p): return np.maximum(su(ell(p,(.07,-.01,0),(.13,.05,.048)),sph(p,(-.01,.01,0),.05),.04),-p[...,1]-.045)
    parts['shoe']=mesh(shoe,(-.1,-.07,-.08),(.24,.09,.08),.004,lambda v,n:fill(v,JT),ao=.2)
    save('dummy',parts)
def poly(x,y,pts):    # 2D polygon SDF
    pts=np.array(pts,np.float32); d=np.full(x.shape,1e9,np.float32); s=np.ones(x.shape,np.float32); n=len(pts)
    for i in range(n):
        a,b=pts[i],pts[i-1]; ex,ey=b-a; wx,wy=x-a[0],y-a[1]; t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey),0,1); d=np.minimum(d,(wx-ex*t)**2+(wy-ey*t)**2)
        c=np.stack([y>=a[1],y<b[1],ex*wy>ey*wx]); s=np.where(c.all(0)|(~c).all(0),-s,s)
    return s*np.sqrt(d)
def car():
    # driver faces +x. x: -2.1 tail .. 2.1 nose ; near half (z>.0) removed
    prof=[(2.08,.38),(2.12,.62),(2.02,.82),(1.05,1.0),(.28,1.46),(-.55,1.52),(-1.25,1.36),(-1.85,1.02),(-2.08,.95),(-2.1,.42),(-1.9,.28),(1.9,.28)]
    cabin=[(.98,.96),(.26,1.40),(-.55,1.45),(-1.18,1.30),(-1.62,.98),(-1.62,.40),(.98,.40)]
    bay=[(1.98,.46),(1.99,.70),(1.9,.79),(1.10,.93),(1.10,.44)]
    win=[(.86,1.0),(.26,1.37),(-.50,1.42),(-1.1,1.28),(-1.42,1.02)]
    def ext(d2,z,h,r): q=np.stack([d2+r,np.abs(z)-h+r],-1); return L(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
    def f(p):
        x,y,z=p[...,0],p[...,1],p[...,2]; tz=z*(1+.22*ss(.95,1.5,y)); 
        d=ext(poly(x,y,prof)-.03,tz,.86,.13)
        for cx in (1.32,-1.32): d=sm(d,cyl(p,(cx,.34,0),.40,2,2),.02)
        d=sm(d,ext(poly(x,y,cabin)+.01,tz,.79,.08),.02); d=sm(d,ext(poly(x,y,bay)+.0,tz,.74,.04),.02)
        d=sm(d,np.maximum(poly(x,y,win)+.03,np.abs(z)-.0-2),.03)
        # windscreen + rear glass openings
        d=np.where(True,sm(d,box(p,(.66,1.2,0),(.26,.17,.58),.05),.03),d)
        d=np.maximum(d,z-.03); return d
    def c(v,n):
        c=fill(v,'#1f9e98'); inner=(np.abs(v[:,2]*(1+.22*ss(.95,1.5,v[:,1])))<.80)&(poly(v[:,0],v[:,1],prof)<-.015)
        c[inner]=hx('#3a4256'); cut=v[:,2]>.018; c[cut]=hx('#ff6b3d'); lamp=(v[:,0]>1.93)&(v[:,1]>.62)&(v[:,1]<.76)&(np.abs(v[:,2])>.45); c[lamp]=hx('#fff3c4')
        c[(v[:,1]<.36)&~cut]=hx('#20242e'); return c
    save('car',{'shell':mesh(f,(-2.25,.15,-.98),(2.25,1.7,.08),.0135,c,ao=.8)})
    def wheel(p):
        d=cyl(p,(0,0,0),.315,.11,2,.04); d=sm(d,cyl(p,(0,0,.12),.205,.05,2),.01); 
        a=np.arctan2(p[...,1],p[...,0]); r=np.hypot(p[...,0],p[...,1]); sp=np.abs(((a/(2*np.pi/5))%1)-.5)*(2*np.pi/5)*r
        s=np.maximum(np.maximum(sp-.032,r-.21),np.abs(p[...,2]-.07)-.03); d=np.minimum(d,s); d=np.minimum(d,cyl(p,(0,0,.08),.05,.04,2,.01)); return d+.004*(np.cos(a*46)>.6)*(r>.29)
    def seat(p):
        d=box(p,(.02,.0,0),(.27,.075,.25),.06); d=su(d,cap(p,(.24,.0,-.2),(.24,.0,.2),.075),.05)
        q=p-V(-.27,.02,0); a=-.26; X=q[...,0]*np.cos(a)-q[...,1]*np.sin(a); Y=q[...,0]*np.sin(a)+q[...,1]*np.cos(a); Q=np.stack([X,Y,q[...,2]],-1)
        d=su(d,box(Q,(-.02,.33,0),(.075,.34,.235),.065),.04); d=np.minimum(d,cap(Q,(-.02,.64,-.06),(-.02,.74,-.06),.01)); d=np.minimum(d,cap(Q,(-.02,.64,.06),(-.02,.74,.06),.01)); d=np.minimum(d,box(Q,(-.01,.80,0),(.05,.085,.13),.045))
        d=d+.006*np.exp(-((np.abs(p[...,2])-.13)/.007)**2); return np.minimum(d,box(p,(0,-.14,0),(.2,.06,.16),.02))
    def sw(p):   # steering wheel: axis = y, hub faces +y
        d=tor(p,(0,0,0),.185,.0165); 
        for a in (0,np.pi,-np.pi/2): d=su(d,cap(p*V(1,1.6,1),(.05*np.cos(a),-.03,.05*np.sin(a)),(.18*np.cos(a),0,.18*np.sin(a)),.018),.012)
        d=su(d,cyl(p,(0,-.03,0),.072,.03,1,.015),.015); return su(d,cap(p,(0,-.05,0),(0,-.42,0),.026),.02)
    save('carparts',{'wheel':mesh(wheel,(-.34,-.34,-.15),(.34,.34,.17),.0075,lambda v,n:np.where((np.hypot(v[:,0],v[:,1])>.212)[:,None],hx('#1b1d24'),hx('#cfd6e2')),ao=.3),
      'seat':mesh(seat,(-.62,-.24,-.34),(.42,.98,.34),.0085,lambda v,n:mix(fill(v,'#454f6b'),fill(v,'#2f364a'),(np.abs(v[:,2])>.14).astype(float)),ao=.5),
      'steer':mesh(sw,(-.23,-.46,-.23),(.23,.04,.23),.0045,lambda v,n:mix(fill(v,'#262b38'),fill(v,'#3d465c'),(np.hypot(v[:,0],v[:,2])<.08).astype(float)),ao=.25)})
# ------------------------------------------------------------------ jupiter
def astro():
    W='#eef1f6'; G='#8d97a8'; O='#ff7a2f'
    def torso(p):
        d=su(ell(p,(0,.0,0),(.25,.31,.2)),ell(p,(0,-.24,0),(.215,.16,.18)),.1); d=su(d,cap(p,(-.2,.2,0),(.2,.2,0),.12),.08)
        h=sph(p,(0,.50,.01),.225); h=sm(h,ell(p,(0,.50,.17),(.175,.155,.15)),.03); d=su(su(d,h,.02),tor(p,(0,.31,0),.155,.032),.018)
        d=np.minimum(d,box(p,(0,.09,-.27),(.22,.31,.115),.06)); d=np.minimum(d,box(p,(0,.04,.205),(.12,.085,.04),.02)); d=np.minimum(d,cap(p,(.2,.36,-.24),(.2,.5,-.24),.018))
        for x in (-.055,0,.055): d=np.minimum(d,cyl(p,(x,.07,.25),.016,.012,2,.004))
        return d
    def tc(v,n):
        c=fill(v,W); c=mix(c,fill(v,G),ss(.045,.03,np.abs(v[:,1]-.31))*(np.hypot(v[:,0],v[:,2])<.21)); c[(v[:,2]<-.17)&(v[:,1]<.42)]=hx('#d3d9e4'); b=(v[:,2]>.19)&(np.abs(v[:,0])<.125)&(v[:,1]<.13)&(v[:,1]>-.05); c[b]=hx('#4b566c'); k=(v[:,2]>.245)&b; c[k]=hx(O)
        c[(np.abs(v[:,1]+.2)<.022)]=hx(O); c=mix(c,fill(v,O),ss(.027,.017,np.abs(v[:,0]))*(v[:,1]>.55)*ss(.175,.16,v[:,2])); return c
    def limb(pts,rs,end):
        def f(p):
            d=chain(p,pts,rs,.05)
            for i in range(1,len(pts)-1): d=d+.012*np.cos(L(p-V(*pts[i]))*95)*np.exp(-(L(p-V(*pts[i]))/.11)**2)
            return su(d,ell(p,end[0],end[1]),.03)
        return f
    a=[(0,0,0),(.27,-.03,.02),(.46,.14,.08)]; l=[(0,0,0),(.05,-.36,.04),(.03,-.66,-.14)]
    fa=limb(a,[.105,.092,.078],((.53,.22,.1),(.085,.09,.065))); fl=limb(l,[.13,.112,.10],((.035,-.80,-.13),(.1,.09,.155)))
    ca=lambda v,n: mix(mix(fill(v,W),fill(v,G),ss(.106,.092,L(v-V(.53,.22,.1)))),fill(v,O),ss(.022,.012,np.abs(L(v-V(.53,.22,.1))-.118)))
    cl=lambda v,n: mix(mix(fill(v,W),fill(v,G),ss(-.712,-.726,v[:,1])),fill(v,O),ss(.026,.014,np.abs(v[:,1]+.66)))
    def ship(p):  # Galileo descent module
        d=su(sph(p*V(1,1.25,1),(0,0,0),.5),cyl(p,(0,0,0),.5,.07,1,.02),.04); d=np.minimum(d,cyl(p,(0,.02,0),.545,.035,1,.01))
        for i in range(10):
            t=i*np.pi/5; d=np.minimum(d,box(p@np.array([[np.cos(t),0,-np.sin(t)],[0,1,0],[np.sin(t),0,np.cos(t)]],np.float32),(.53,.0,0),(.05,.085,.03),.01))
        for t in (0.3,2.0,4.3): d=np.minimum(d,cyl(p,(.28*np.cos(t),-.33,.28*np.sin(t)),.07,.05,1,.01))
        d=np.minimum(d,cyl(p,(0,.42,0),.16,.05,1,.02)); return d
    def sc(v,n):
        c=fill(v,'#c9a35a'); c=mix(c,fill(v,'#e8c77c'),.5+.5*vnoise(v,16)); c[(np.abs(v[:,1]-.02)<.045)&(np.hypot(v[:,0],v[:,2])>.5)]=hx('#d4dae4'); c[v[:,1]>.38]=hx('#8b94a5'); return c
    save('space',{'torso':mesh(torso,(-.42,-.46,-.45),(.42,.78,.34),.0062,tc,ao=.45),'arm':mesh(fa,(-.16,-.2,-.16),(.68,.38,.24),.0065,ca,ao=.35),'leg':mesh(fl,(-.2,-.94,-.34),(.24,.18,.24),.0068,cl,ao=.35),'probe':mesh(ship,(-.68,-.52,-.68),(.68,.54,.68),.0105,sc,ao=.4)})
if __name__=='__main__': [globals()[a]() for a in sys.argv[1:]]
