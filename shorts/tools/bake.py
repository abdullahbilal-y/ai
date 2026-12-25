"""Bake Jupiter surface + cloud textures (numpy only)."""
import numpy as np, pathlib, sys
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
OUT=pathlib.Path(__file__).resolve().parents[1]/'src/assets'
def fbm(h,w,f,oct=5,seed=0,ay=1.0,gain=.5):
    r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); a=1
    for k in range(oct):
        fx,fy=max(1,int(f*2**k)),max(2,int(f*ay*2**k)); g=r.standard_normal((fy+1,fx)).astype(np.float32)
        y=np.linspace(0,fy,h,endpoint=False); x=np.linspace(0,fx,w,endpoint=False); Y,X=np.meshgrid(y,x,indexing='ij'); o+=a*map_coordinates(g,[Y,X],order=3,mode='grid-wrap'); a*=gain
    return o/o.std()
def jupiter(H=1536):
    W=H*2; lat=np.linspace(-1,1,H,dtype=np.float32)[:,None]*np.ones((1,W),np.float32)
    stops=[(-1,'#6f7a86'),(-.78,'#8b8983'),(-.62,'#b9a488'),(-.5,'#e3d2b2'),(-.42,'#c79a6b'),(-.34,'#efe2c8'),(-.24,'#b8713f'),(-.13,'#8e4a28'),(-.07,'#e9cfa4'),(.03,'#f6ead2'),(.09,'#d8a873'),(.16,'#a4552f'),(.27,'#c98a57'),(.33,'#f1e3c6'),(.46,'#d6b58b'),(.55,'#ead9ba'),(.68,'#a89b88'),(.82,'#808388'),(1,'#667180')]
    sx=[s[0] for s in stops]; sc=np.array([[int(s[1][i:i+2],16)/255 for i in (1,3,5)] for s in stops])
    # stream function -> swirling flow, advect latitude lookups backwards
    psi=fbm(H,W,14,5,1,.9,.55)*7+fbm(H,W,5,3,2,1.2)*7; u=np.gradient(psi,axis=0)*2.2; v=-np.gradient(psi,axis=1)*1.35
    jet=np.sin(lat*24)*5; Y,X=np.meshgrid(np.arange(H,dtype=np.float32),np.arange(W,dtype=np.float32),indexing='ij')
    cx,cy=W*.36,H*.625; ry,rx=H*.052,H*.095; e=np.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2); sw=np.exp(-(e/1.25)**4)
    for i in range(26):
        a=map_coordinates(u,[Y,X],order=1,mode='grid-wrap'); b=map_coordinates(v,[Y,X],order=1,mode='grid-wrap'); ex=(X-cx)/rx; ey=(Y-cy)/ry; s=np.exp(-((np.sqrt(ex**2+ey**2))/1.3)**4)
        X=X-(a+jet*.6)*(1-s)-s*(-ey*rx*.10); Y=np.clip(Y-b*(1-s)-s*(ex*ry*.10),0,H-1)
    l=Y/H*2-1+fbm(H,W,40,3,5,1)*.0035; det=map_coordinates(fbm(H,W,60,4,8,3),[Y,X],order=1,mode='grid-wrap')
    c=np.stack([np.interp(l,sx,sc[:,i]) for i in range(3)],-1); c*=1+.055*det[...,None]
    spot=np.clip((1.02-e)/.14,0,1)[...,None]; ring=np.exp(-((e-1.12)/.13)**2)[...,None]; sp=np.array([.74,.30,.17])*(1+.10*np.sin(e*13+np.arctan2(Y-cy,X-cx)))[...,None]*(1+.05*det[...,None]); c=c*(1-ring*.55)+np.array([.97,.91,.80])*ring*.55; c=c*(1-spot)+sp*spot
    Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(OUT/'jupiter.jpg',quality=92)
def clouds(lite=0):
    n=384; y,x=np.mgrid[-1:1:n*1j,-1:1:n*1j]
    sheet=np.zeros((n*2,n*2,4),np.float32)
    for k in range(4):
        f=fbm(n,n,4,6,30+k,1,.56); r=np.sqrt((x*1.02)**2+(y*1.5+.12)**2); d=np.clip((1-r*1.12)*1.5+f*.23*np.clip(1.2-r,0,1),0,1.4); a=np.clip(d,0,1)**1.25*np.clip((1-np.maximum(abs(x),abs(y)))*7,0,1)
        g=gaussian_filter(d,5); sh=np.clip(.72+(np.roll(g,-7,0)-np.roll(g,7,0))*3.0+(np.roll(g,-7,1)-np.roll(g,7,1))*1.1,.32,1.1)
        i,j=divmod(k,2); sh=.80+.2*sh if lite else sh; sheet[i*n:(i+1)*n,j*n:(j+1)*n,:3]=np.clip(sh,0,1)[...,None]; sheet[i*n:(i+1)*n,j*n:(j+1)*n,3]=a
    Image.fromarray((np.clip(sheet,0,1)*255).astype(np.uint8)).save(OUT/('puffs.png' if lite else 'clouds.png'))
{'jupiter':jupiter,'clouds':clouds,'puffs':lambda:clouds(1)}[sys.argv[1]]()
