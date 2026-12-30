"""cutfix.py <id>...: the second pass (FOR-QA-STILLS-30-6). The product alone is lifted from our own still, set to the card's proportions, its colour set,
and laid on a clean studio field with ONE shadow drawn from its own outline (light upper left). Nothing of the old backdrop stays, so no patch, cut line or halo can stay."""
import sys,os,json; sys.path.insert(0,os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills')); 
from flat import *
import seg as sg, ex, recipes
from grey import shadow
E3=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
Lb=lambda P:lab(to_srgb(P*FIELD))
def un(L,P0=None):
    s=cv2.cvtColor(np.float32(L),cv2.COLOR_Lab2RGB); return to_lin(np.clip(s,0,1).astype(np.float64))/FIELD
def load(p,thr=.5,flip=False,grey=False,smooth=0,keepall=False):
    im=cv2.imread(p)[...,::-1]/255.; R,u=ratio(im,2 if grey else 4)
    if grey: g0=to_lin(np.array([0x8B,0x8A,0x88])/255.); R=to_lin(im)/ratio.F*g0/FIELD
    a=sg.alpha(p); m=(a>thr).astype(np.uint8); n,lb,st,_=cv2.connectedComponentsWithStats(m)
    m=np.isin(lb,[z for z in range(1,n) if st[z,4]>.02*st[1:,4].max()])
    if smooth: m=cv2.GaussianBlur(m.astype(np.float32),(0,0),smooth)>.5
    return (R[:,::-1],m[:,::-1]) if flip else (R,m)
def inner(P,m,e=5):
    u=m.astype(np.uint8); thick=cv2.dilate(cv2.morphologyEx(u,cv2.MORPH_OPEN,E3(9)),E3(5)); g=(cv2.erode(u,E3(e))>0)|((thick==0)&(u>0)); return near(P,g)
def poly(m,p,s=2):
    q=np.zeros(m.shape,np.float32); cv2.fillPoly(q,[(np.array(p).reshape(-1,2)*m.shape[1]).astype(np.int32)],1.); return cv2.GaussianBlur(q,(0,0),s) if s else q
def vmap(P,m,pts):
    """heights moved: pts = (old y, new y) in shares of the picture"""
    H,W=m.shape; p=np.array(pts).reshape(-1,2)*H; Hn=int(max(H,p[-1,1]+(H-p[-1,0]))); y=np.interp(np.arange(Hn),np.r_[p[:,1],p[-1,1]+(H-p[-1,0])],np.r_[p[:,0],H]); y=cv2.GaussianBlur(y[:,None].astype(np.float32),(1,0),1,sigmaY=5)
    Y=np.repeat(y.astype(np.float32),W,1); X=np.repeat(np.arange(W,dtype=np.float32)[None],Hn,0); f=lambda A:cv2.remap(A.astype(np.float32),X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return f(P).astype(np.float64),f(m.astype(np.float32))>.5
def slab(m,st=1.):
    """the shadow of a flat piece that touches the floor along its whole lower outline, however far back its end lies"""
    H,W=m.shape; M=m.astype(np.float32); cols=np.nonzero(m.any(0))[0]; bot=H-1-np.argmax(m[::-1],0); foot=np.zeros((H,W),np.float32); out=np.zeros((H,W),np.float32)
    for x in cols: foot[max(0,bot[x]-6):bot[x]+4,x]=1
    T=lambda A,dx,dy:cv2.warpAffine(A,np.float32([[1,0,dx*W],[0,1,dy*W]]),(W,H))
    for dx,dy,s,a in((.002,.003,.004,.40),(.008,.006,.009,.22)): out=1-(1-out)*(1-a*cv2.GaussianBlur(T(foot,dx,dy),(0,0),s*W))
    for dx,dy,s,a in((.014,.008,.010,.16),(.032,.015,.020,.12),(.055,.022,.032,.07)): out=1-(1-out)*(1-a*cv2.GaussianBlur(T(M,dx,dy),(0,0),s*W))
    return 1-np.clip(out*st,0,.6)
def lay(i,parts,wall=False,sh=1.,fill=.72,k=None,nb=None):
    """parts = [(P,m,dx,dy)] back to front, in units of the biggest part -> frame, shadow, file"""
    N=1024; box=[]; 
    for P,m,dx,dy in parts: ys,xs=np.nonzero(m); box.append((xs.min()+dx,xs.max()+dx,ys.min()+dy,ys.max()+dy))
    b=np.array(box[:nb] if nb else box); x0,x1,y0,y1=b[:,0].min(),b[:,1].max(),b[:,2].min(),b[:,3].max(); k=k or fill*N/max(x1-x0,y1-y0)
    r=0
    o=np.ones((N,N,3)); al=np.zeros((N,N),np.float32); M=[]
    for P,m,dx,dy in parts:
        T=np.float32([[k,0,N/2-k*((x0+x1)/2-dx)],[0,k,N/2-k*((y0+y1)/2-dy)]]); fl=cv2.INTER_AREA if k<.7 else cv2.INTER_CUBIC; mf=cv2.GaussianBlur(m.astype(np.float32),(0,0),max(.8,.45/k)); a=np.clip(cv2.warpAffine(mf,T,(N,N),flags=cv2.INTER_AREA if k<.7 else cv2.INTER_LINEAR),0,1); p=np.clip(cv2.warpAffine(np.clip(P,0,4).astype(np.float32),T,(N,N),flags=fl,borderMode=cv2.BORDER_REPLICATE),0,None); M.append((p,a))
    for p,a in M:
        S_=(slab(a>.5,sh) if wall=='slab' else shadow(a>.5,wall,sh))[...,None]**np.array([.90,1.,1.13]); o=o*S_; o=o*(1-a[...,None])+p*a[...,None]; al=np.maximum(al,a)
    mo=al>.5; mq=mo.copy()
    if nb: mq[int(N/2+k*(y1-y0)/2)+2:]=False
    ys,xs=np.nonzero(mq); rm=np.hypot(ys-512,xs-512).max()/N
    if rm>.462: return lay(i,parts,wall,sh,fill,k*.46/rm,nb)
    o=tidy(o,mo); np.save(S+f'out/{i}.npy',o.astype(np.float16)); save(o,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255); return check(i,o,mo,k)
def rs(P,m,hs,vs):
    z=(int(m.shape[1]*hs),int(m.shape[0]*vs)); return cv2.resize(P.astype(np.float32),z,interpolation=cv2.INTER_AREA if min(hs,vs)<1 else cv2.INTER_CUBIC).astype(np.float64),cv2.resize(m.astype(np.float32),z)>.5
hx=lambda L:'%02X%02X%02X'%tuple(int(round(float(v)*255)) for v in np.clip(cv2.cvtColor(np.float32([[L]]),cv2.COLOR_Lab2RGB)[0,0],0,1))
def one(i,src,wall=False,sh=1.,hs=1.,vs=1.,flip=False,lab_=None,rows=None,vm=None,op=None,pair=None,e=5,fill=.72,g=False,thr=.5,smooth=0):
    P,m=load(src,thr,flip,g,smooth)
    if op: P,m=op(P,m)
    P=inner(P,m,e)
    if lab_ is not None: P=recol(P,m,hx(lab_),1.,1.)
    if rows: P=rowwarp(P,m,rows).astype(np.float64); m=rowwarp(m.astype(np.float32),m,rows)>.5
    if vm: P,m=vmap(P,m,vm)
    if hs!=1 or vs!=1: P,m=rs(P,m,hs,vs)
    if pair:
        xs=np.nonzero(m)[1]; w=np.ptp(xs); return lay(i,[(P,m,0,0),(P,m,w*(1+pair[0]),w*pair[1])],wall,sh,fill)
    return lay(i,[(P,m,0,0)],wall,sh,fill)
raw=recipes.raw; X=lambda n:ex.f(n)[0]; F={}
exec(open(S+'cutops.py').read()); exec(open(S+'cutops3.py').read()); exec(open(S+'cutops4.py').read())
if __name__=='__main__':
    for i in sys.argv[1:] or list(F):
        try: F[i](); open(S+f'out/{i}.done','w').write('1')
        except Exception as e:
            import traceback; traceback.print_exc()
