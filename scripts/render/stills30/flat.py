"""flat.py: studio post without a cut-out. The raw's own backdrop is modelled as one smooth field (degree-4 polynomial of log light,
fitted only on backdrop pixels: darker = shadow, textured or off-hue = product are left out), the whole picture is divided by it and set on
the studio field 92/1/7. The product, its edge and its cast shadow are the raw's own pixels: nothing is cut, no halo, no torn matte.
Then the frame: product 0.72 of a 1024 square, centred, the border faded to the field."""
import sys,os,json
import numpy as np, cv2
S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/')
to_lin=lambda s:np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
to_srgb=lambda l:np.where(np.clip(l,0,None)<=.0031308,np.clip(l,0,None)*12.92,1.055*np.clip(l,1e-9,None)**(1/2.4)-.055)
lab=lambda rgb:cv2.cvtColor(np.clip(rgb,0,1).astype(np.float32),cv2.COLOR_RGB2Lab)
FIELD=to_lin(cv2.cvtColor(np.float32([[[92,1,7]]]),cv2.COLOR_Lab2RGB)[0,0].astype(np.float64))
def basis(h,w,deg):
    y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; return np.stack([x**i*y**j for i in range(deg+1) for j in range(deg+1-i)],-1)
def ratio(rgb,deg=4,keep=None,verbose=False):
    """rgb 0-1 -> (linear picture / backdrop field), and the fitted backdrop mask"""
    l=to_lin(rgb.astype(np.float64)); H,W=l.shape[:2]; k=4
    s=cv2.resize(l,(W//k,H//k),interpolation=cv2.INTER_AREA); lg=np.log(np.clip(s,1e-4,None)); h,w=lg.shape[:2]
    B=basis(h,w,deg); g=lg.mean(2); tex=np.abs(g-cv2.GaussianBlur(g,(0,0),2)); tex=cv2.GaussianBlur(tex,(0,0),2)
    yy,xx=np.mgrid[0:h,0:w]; brd=(np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))<.07*w)
    chroma=lg-g[...,None]; c0=np.median(chroma[brd],0)
    use=brd&(tex<.012)
    if keep is not None: use&=keep[::k,::k][:h,:w]
    for it in range(14):
        A=B[use]; 
        lam=1e-3*len(A)*np.diag([0]+[1]*(B.shape[-1]-1)); C=np.linalg.solve(A.T@A+lam*(.02 if it>3 else 1),A.T@lg[use])
        f=B@C; r=lg-f; rm=r.mean(2); rc=np.abs(r-rm[...,None]).max(2)
        lo,hi=(-.05,.06) if it<5 else (-.018,.03)
        use=(rm>lo)&(rm<hi)&(rc<.02)&(tex<.012)
        n,lb=cv2.connectedComponents(use.astype(np.uint8)); ids=np.unique(lb[brd&use]); use=np.isin(lb,ids[ids>0])      # only what is connected to the border
        if keep is not None: use&=keep[::k,::k][:h,:w]
        if use.mean()<.05: use=brd
    F=np.exp(np.clip(basis(H,W,deg)@C,-6,1))
    ratio.F=F
    return l/F, cv2.resize(use.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
def prod_mask(R,use,t=1.0,gc=False):
    """the product against the flat field: off the shadow line (a cast shadow darkens and warms along one line, fitted here) or textured or
    much darker; largest parts, holes kept"""
    o=to_srgb(R*FIELD); L=lab(o); lum=np.clip(R@np.array([.2126,.7152,.0722]),1e-4,None); lr=np.log(np.clip(R,1e-4,None)); ll=np.log(lum)
    hp=L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3); tx=cv2.GaussianBlur(np.abs(hp),(0,0),3)
    d=cv2.distanceTransform((~use).astype(np.uint8),cv2.DIST_L2,5)
    sm=(tx<.45)&(lum>.6)&(lum<.95)&(~use)&(d<90)
    sl=np.array([np.median(lr[...,c][sm]/ll[sm]) if sm.sum()>400 else 1. for c in range(3)]); sl=np.clip(sl,.6,1.7)
    off=np.abs(lr-sl*ll[...,None]).max(2); off=cv2.GaussianBlur(off.astype(np.float32),(0,0),1.2)
    m=((off>.05*t)|(tx>1.0*t)|(lum<.42)|(lum>1.07)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((7,7),np.uint8)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
    n,lb,st,_=cv2.connectedComponentsWithStats(m); big=st[1:,4].max() if n>1 else 0
    k=np.zeros_like(m)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a>.03*big and not(a<.3*big and (x==0 or y==0 or x+w==m.shape[1] or y+h==m.shape[0])): k[lb==i]=1
    fl=np.pad(k,1); mk=np.zeros((fl.shape[0]+2,fl.shape[1]+2),np.uint8); cv2.floodFill(fl,mk,(0,0),1); hole=(fl[1:-1,1:-1]==0)&(np.abs(lum-1)>.045)    # a smooth inside is product, a hole through to the backdrop is not
    hole=cv2.morphologyEx(hole.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); k|=hole
    k=cv2.erode(k,np.ones((3,3),np.uint8))
    # GrabCut on the flat picture plus texture and hue channels: the true edge of a product of the backdrop's own tone
    f=np.dstack([np.clip(lum,0,1.3)*170,128+np.clip(off*np.sign((lr-sl*ll[...,None])[...,2]),-.3,.3)*400,np.clip(tx*45,0,255)]).clip(0,255).astype(np.uint8)
    g=np.full(k.shape,cv2.GC_PR_BGD,np.uint8); g[cv2.dilate(k,np.ones((5,5),np.uint8))>0]=cv2.GC_PR_FGD; g[cv2.erode(k,np.ones((15,15),np.uint8))>0]=cv2.GC_FGD
    g[(d<1)|(cv2.dilate(k,np.ones((71,71),np.uint8))==0)]=cv2.GC_BGD; g[(d<1)&(k==0)]=cv2.GC_BGD
    if gc and (g==1).sum()>200:
        cv2.grabCut(f,g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8)
        q=cv2.morphologyEx(cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); n,lb,st,_=cv2.connectedComponentsWithStats(q)
        if n>1: q=np.isin(lb,[z for z in range(1,n) if st[z,4]>.05*st[1:,4].max()]).astype(np.uint8)
        k=q
    return k>0
def frame(R,m,fill=.72,size=1024,pend=False,dy=0.):
    H,W=m.shape; ys,xs=np.nonzero(m); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    if pend:   # the shade: rows wider than 12% of the widest
        wr=np.array([np.ptp(np.nonzero(m[y])[0])if m[y].any() else 0 for y in range(H)]); r=np.nonzero(wr>.15*wr.max())[0]; y0,y1=r.min(),r.max()
    k=fill*size/max(x1-x0,y1-y0); cx,cy=(x0+x1)/2,(y0+y1)/2
    M=np.float32([[k,0,size/2-k*cx],[0,k,size*(.5+dy)-k*cy]])
    fl=cv2.INTER_AREA if k<.7 else cv2.INTER_CUBIC
    a=np.zeros((H,W),np.float32); d=max(8,int(.045*W)); yy,xx=np.mgrid[0:H,0:W]; e=np.minimum(np.minimum(xx,W-1-xx),H-1-yy)
    e=e if pend else np.minimum(e,yy); a=np.clip(e/d,0,1); a=a*a*(3-2*a); D=.17*W; b=np.clip((e-.01*W)/D,0,1); b=b*b*(3-2*b); w=np.clip(cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5)/(.05*W),0,1); a=a*(1-w)+b*w
    X=(R-1)*a[...,None]
    o=cv2.warpAffine(X.astype(np.float32),M,(size,size),flags=fl,borderMode=cv2.BORDER_REPLICATE if pend else cv2.BORDER_CONSTANT)+1
    mo=cv2.warpAffine(m.astype(np.uint8)*255,M,(size,size),flags=cv2.INTER_LINEAR)>127
    if pend:   # above the raw's top the cord goes on straight
        top=int(np.ceil(M[1,2]))
        if top>0: o[:top+3]=o[top+3]; mo[:top+3]=mo[top+3]
    return o,mo,k
def save(o,p,seed=5):
    r=np.random.default_rng(seed); im=to_srgb(o*FIELD)*255; im=im+(r.normal(0,.35,im.shape[:2]))[...,None]
    cv2.imwrite(p,np.clip(im+.5,0,255).astype(np.uint8)[...,::-1])
def quiet(o,m,fl=.012):
    """the last polynomial residue off the product and its shadow -> the field (soft threshold on the low-pass)"""
    lum=o@np.array([.2126,.7152,.0722]); d=cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5)
    low=cv2.GaussianBlur(lum.astype(np.float32),(0,0),6); a=np.clip((np.abs(1-low)-.006)/.03,0,1); a=np.maximum(a,np.clip(1-(d-3)/14,0,1)); a=cv2.GaussianBlur(a.astype(np.float32),(0,0),3); a[m]=1
    return 1+(o-1)*a[...,None]
def cut(R,m,chroma=None,it=6):
    """the product's true edge for a colour change: GrabCut in Lab, the shadow (the field's hue, darker, smooth) held as backdrop"""
    o=to_srgb(R*FIELD); L=lab(o); f=np.dstack([L[...,0]*1.6,128+3*L[...,1],128+3*L[...,2]]).clip(0,255).astype(np.uint8)
    c=np.hypot(L[...,1]-1,L[...,2]-7); c=cv2.GaussianBlur(c.astype(np.float32),(0,0),1.5); hp=L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3); tx=cv2.GaussianBlur(np.abs(hp),(0,0),2.5)
    lum=np.clip(R@np.array([.2126,.7152,.0722]),1e-4,None); hc=np.median(c[cv2.erode(m.astype(np.uint8),np.ones((25,25),np.uint8))>0]) if m.any() else 10
    th=chroma if chroma else max(4.,.45*hc); sure=(m&((c>th*1.25)|(lum<.35)|(tx>1.6))).astype(np.uint8); sure=cv2.erode(cv2.morphologyEx(sure,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)),np.ones((9,9),np.uint8))
    sh=((c<th*.75)&(tx<.6)&(lum>.4)); sh=cv2.erode(sh.astype(np.uint8),np.ones((5,5),np.uint8)); far=cv2.dilate(m.astype(np.uint8),np.ones((9,9),np.uint8))==0
    g=np.full(m.shape,cv2.GC_PR_BGD,np.uint8); g[m]=cv2.GC_PR_FGD; g[(sh>0)&(sure==0)]=cv2.GC_BGD; g[far]=cv2.GC_BGD; g[sure>0]=cv2.GC_FGD
    cv2.grabCut(np.ascontiguousarray(f),g,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8)
    q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); inv=1-q; n,lb,st,_=cv2.connectedComponentsWithStats(inv)
    for z in range(1,n):
        if st[z,4]<.004*q.size: q[lb==z]=1
    n,lb,st,_=cv2.connectedComponentsWithStats(q); return np.isin(lb,[z for z in range(1,n) if st[z,4]>.04*st[1:,4].max()])
def near(A,good):
    _,lb=cv2.distanceTransformWithLabels((~good).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); y,x=np.nonzero(good); ix=np.zeros(lb.max()+1,np.int64); ix[lb[y,x]]=np.arange(len(y)); q=ix[lb]; return np.where(good[...,None],A,A[y[q],x[q]])
def dye(R,m,hexs,L=.5,ab=1.,grow=0):
    """recolour with a clean edge: product colours taken from 2 px inside, the backdrop from 4 px outside, blended over 1 px"""
    K=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n)); P=recol(np.ascontiguousarray(R),np.ones_like(m),hexs,L,ab,ref=m); u=m.astype(np.uint8)
    P=near(P,cv2.erode(u,K(5))>0); B=near(R,cv2.dilate(u,K(9))==0); al=cv2.GaussianBlur(m.astype(np.float32),(0,0),.8)[...,None]; return P*al+B*(1-al)
def recol(R,m,hexs,L=.5,ab=1.,ref=None):
    """the product's main colour moved to the SKU's: a*/b* by ab, L* by L of the gap, one gain per channel in linear light (a dye change: shading and weave stay)"""
    o=to_srgb(R*FIELD); La=lab(o); me=cv2.erode((m if ref is None else ref).astype(np.uint8),np.ones((9,9),np.uint8))>0; me=me if me.sum()>500 else m
    v=La[me]; lo,hi=np.percentile(v[:,0],[25,85]); c=np.median(v[(v[:,0]>=lo)&(v[:,0]<=hi)],0)
    t=lab(np.float32([[[int(hexs[j:j+2],16)/255 for j in (0,2,4)]]]))[0,0]; n=c+(t-c)*np.array([L,ab,ab])
    f=lambda x:to_lin(np.clip(cv2.cvtColor(np.float32(x)[None,None],cv2.COLOR_Lab2RGB)[0,0],1e-4,1).astype(np.float64))
    g=f(n)/f(c); w=cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.1)[...,None]
    print('  recol',c.round(1),'->',n.round(1),'target',t.round(1),flush=True)
    X=R*g; mx=(X*FIELD).max(2); X=np.where((mx>.93)[...,None],X*((.93+.07*np.tanh((mx-.93)/.07))/np.maximum(mx,1e-6))[...,None],X)
    return R*(1-w)+X*w
def tidy(o,mo,pend=False,clean=0):
    """the square's own border ends on the field; a hanging lamp keeps no floor under it; clean = keep only what lies within that many px of the product"""
    N=o.shape[0]; yy,xx=np.mgrid[0:N,0:N]; e=np.minimum(np.minimum(xx,N-1-xx),N-1-yy); e=e if pend else np.minimum(e,yy); a=np.clip(e/60,0,1); a=a*a*(3-2*a); d=cv2.distanceTransform((~mo).astype(np.uint8),cv2.DIST_L2,5); a=np.where(d<2,1,a)
    if pend:
        y1=np.nonzero(mo.any(1))[0].max(); a=a*np.clip(1-(yy-y1-3)/10,0,1); xs=np.nonzero(mo.any(0))[0]; b=np.clip(1-(d-6)/26,0,1); a=np.where(mo,1,a*b); w_=np.array([np.ptp(np.nonzero(q)[0]) if q.any() else 0 for q in mo]); y0=np.nonzero(w_>.15*w_.max())[0].min(); up=np.abs(o[8:max(9,y0-14)]-1).mean(2).mean(0); c_=int(np.argmax(cv2.GaussianBlur(up[None].astype(np.float32),(1,1),0)[0]*(np.abs(np.arange(N)-xs.mean())<.12*N))); a=np.where((yy<y0+4)&(np.abs(xx-c_)<13),1,a)
    if clean: a=np.where(mo,1,a*np.clip(1-(d-clean*.55)/(clean*.45),0,1))
    a=cv2.GaussianBlur(a.astype(np.float32),(0,0),1.); a[mo]=1; return 1+(o-1)*a[...,None]
def rowwarp(A,m,pts,interp=cv2.INTER_LINEAR):
    """widths of the product's rows scaled about its axis: pts = (height 0 top..1 foot, factor),..; the outline set to the SKU's"""
    ys,xs=np.nonzero(m); y0,y1=ys.min(),ys.max(); H,W=m.shape; t=(np.arange(H)-y0)/(y1-y0); p=np.array(pts).reshape(-1,2); f=np.interp(np.clip(t,0,1),p[:,0],p[:,1]); f=cv2.GaussianBlur(f[:,None].astype(np.float32),(1,0),1,sigmaY=6)[:,0]
    cx=(xs.min()+xs.max())/2; cx=np.array([(np.nonzero(m[y])[0].min()+np.nonzero(m[y])[0].max())/2 if m[y].any() else cx for y in range(H)]); cx=cv2.GaussianBlur(cx[:,None].astype(np.float32),(1,0),1,sigmaY=25)[:,0]
    X=(np.arange(W)[None]-cx[:,None])/f[:,None]+cx[:,None]; Y=np.repeat(np.arange(H)[:,None],W,1); return cv2.remap(A.astype(np.float32),X.astype(np.float32),Y.astype(np.float32),interp,borderMode=cv2.BORDER_REPLICATE)
def segm(p,flip=False):
    import seg as sg
    a=sg.alpha(p); m=(a>.5).astype(np.uint8); n,lb,st,_=cv2.connectedComponentsWithStats(m)
    if n>1: m=np.isin(lb,[z for z in range(1,n) if st[z,4]>.02*st[1:,4].max()])
    return m[:,::-1]>0 if flip else m>0
def run(i,src=None,fill=.72,flip=False,vs=1.,hs=1.,hex=None,Lg=.5,ab=1.,pend=False,keep=None,clip=None,deg=4,t=1.0,dy=0.,gc=False,ch=None,ex=None,clean=0,rows=None,seg=1,bg=None,nofill=0):
    im=cv2.imread(src or S+f'raw/{i}.png')[...,::-1]/255.
    R,u=ratio(im,deg,keep)
    if flip: R,u=R[:,::-1],u[:,::-1]
    m=segm(src or S+f'raw/{i}.png',flip) if seg and not pend else prod_mask(R,u,t,gc)
    if m.mean()<.01: print('  seg empty, code mask',i); m=prod_mask(R,u,t,gc)
    if clip:
        x0,y0,x1,y1=[int(v*s) for v,s in zip(clip,(m.shape[1],m.shape[0])*2)]; c=np.zeros_like(m); c[y0:y1,x0:x1]=1; m&=c
        cs=cv2.GaussianBlur(c.astype(np.float32),(0,0),6)[...,None]; R=1+(R-1)*cs
    if hex and seg and not nofill:
        n_,l_,t_,_=cv2.connectedComponentsWithStats((~m).astype(np.uint8)); m=m|np.isin(l_,[z for z in range(1,n_) if t_[z,4]<.0025*m.size])
    if bg is not None: q_=np.zeros(m.shape,np.float32); cv2.fillPoly(q_,[(np.array(bg).reshape(-1,2)*m.shape[1]).astype(np.int32)],1.); R=1+(R-1)*(1-cv2.GaussianBlur(q_,(0,0),7))[...,None]
    if pend:
        n_,l_,t_,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); m=l_==1+int(np.argmax(t_[1:,4]))
    if ex is not None: pg=np.zeros(m.shape,np.uint8); cv2.fillPoly(pg,[(np.array(ex).reshape(-1,2)*m.shape[1]).astype(np.int32)],1); m&=pg==0
    if hex: R=dye(R,m,hex.lstrip('#'),Lg,ab)
    if rows is not None: R=rowwarp(R,m,rows).astype(np.float64); m=rowwarp(m.astype(np.float32),m,rows)>.5
    if vs!=1. or hs!=1.:
        z=(int(R.shape[1]*hs),int(R.shape[0]*vs)); R=cv2.resize(R.astype(np.float32),z,interpolation=cv2.INTER_AREA).astype(np.float64); m=cv2.resize(m.astype(np.uint8),z,interpolation=cv2.INTER_NEAREST)>0
    o,mo,k=frame(R,m,fill,pend=pend,dy=dy); o=tidy(quiet(o,mo),mo,pend,clean); os.makedirs(S+'out',exist_ok=True)
    np.save(S+f'out/{i}.npy',o.astype(np.float16)); save(o,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255)
    return check(i,o,mo,k)
def check(i,o=None,mo=None,k=None):
    im=cv2.imread(S+f'out/{i}.png')[...,::-1]/255.; mo=cv2.imread(S+f'out/{i}-mask.png',0)>127
    L=lab(im); d=cv2.distanceTransform((~mo).astype(np.uint8),cv2.DIST_L2,5); ys,xs=np.nonzero(mo); Lb=cv2.GaussianBlur(L[...,0],(0,0),4)
    far=(d>120)&(Lb>91.3); N=1024; yy,xx=np.mgrid[0:N,0:N]; cx=(xs.min()+xs.max())/2; ring=(d>=4)&(d<=40)
    D=np.clip(92-Lb,0,None)*(~mo)*(d<200)
    q=dict(id=i,bg=[round(float(v),1) for v in np.median(L[far],0)],edgeL=[round(float(Lb[[0,-1]].min()),1),round(float(Lb.max() if 0 else max(Lb[0].max(),Lb[-1].max())),1)],hw=round(float((ys.max()-ys.min())/(xs.max()-xs.min())),3),
      fill=round(float(max(ys.max()-ys.min(),xs.max()-xs.min())/N),3),centre=[round(float((xs.min()+xs.max())/2/N),3),round(float((ys.min()+ys.max())/2/N),3)],rmax=round(float(np.hypot(yy-512,xx-512)[mo].max()/N),3),
      lighter_ring=round(float(np.percentile(Lb[ring]-92,99)),2),shadow_R_L=[int(D[xx>cx].sum()),int(D[xx<=cx].sum())],scale=round(k,3) if k else None)
    json.dump(q,open(S+f'out/{i}.json','w')); print(json.dumps(q),flush=True); return q
if __name__=='__main__':
    kw={}; ids=[]
    for a in sys.argv[1:]:
        if '=' in a:
            k,v=a.split('=',1); kw[k]=[float(x) for x in v.split(',')] if k in('clip','ex','rows','bg') else (v if k in('src','hex') else (int(v) if k=='deg' else (v=='1' if k in('flip','pend','gc') else float(v))))
        else: ids.append(a)
    for i in ids: run(i,**kw)
