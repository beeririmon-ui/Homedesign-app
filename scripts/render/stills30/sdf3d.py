"""our own 3D bodies in code (signed distance, ray march): the last try for a product whose text shot was wrong. No picture goes in."""
import numpy as np,cv2
nz=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
def noise(p,s,seed=0):
    g=np.random.default_rng(seed).random((32,32,32)); q=p*s; i=np.floor(q).astype(int); f=q-i; f=f*f*(3-2*f); o=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): o=o+g[(i[...,0]+a)%32,(i[...,1]+b)%32,(i[...,2]+c)%32]*np.where(a,f[...,0],1-f[...,0])*np.where(b,f[...,1],1-f[...,1])*np.where(c,f[...,2],1-f[...,2])
    return o
def march(d,el,cen,ext,N=1536,steps=110,dist=60.,k=.9):
    """camera at elevation el (degrees), gentle perspective; world y up, x right, z to the camera"""
    e=np.radians(el); fw=np.array([0,-np.sin(e),-np.cos(e)]); up=np.array([0,np.cos(e),-np.sin(e)]); rt=np.array([1.,0,0]); D=dist*ext; o=np.array(cen)-fw*D/10
    y,x=np.mgrid[1:-1:N*1j,-1:1:N*1j]; r=nz(fw[None,None]*(D/10)+x[...,None]*rt*ext+y[...,None]*up*ext); t=np.full((N,N),D/10-ext*1.6); hit=np.zeros((N,N),bool); act=np.ones((N,N),bool)
    for _ in range(steps):
        q=d(o+r[act]*t[act][:,None]); ta=t[act]; h=q<.0012*ext; t[act]=np.where(h,ta,ta+q*k); ii=np.nonzero(act); hit[ii[0][h],ii[1][h]]=True; act[ii[0][h],ii[1][h]]=False; act&=t<D/10+ext*1.8
        if not act.any(): break
    m=hit; p=o+r[m]*t[m][:,None]; ep=.0015*ext; n=nz(np.stack([d(p+ep*np.eye(3)[c])-d(p-ep*np.eye(3)[c]) for c in range(3)],-1)); return m,p,n,r[m]
def occ(d,p,n,s,k=6): 
    a=0
    for j in range(1,k+1): h=s*j/k; a=a+np.clip(h-d(p+n*h),0,None)/h/2**(.45*j)
    return np.clip(1-.55*a,0,1)
def shade(d,p,l,s,k=9.,n=26):
    r=np.ones(len(p)); t=np.full(len(p),.03*s)
    for _ in range(n): h=d(p+l*t[:,None]); r=np.minimum(r,k*np.clip(h,0,None)/t); t=t+np.clip(h,.015*s,.12*s)
    return np.clip(r,0,1)
def stick():
    def d(p):
        x,y,z=p[...,0],p[...,1],p[...,2]; r=np.hypot(x,z); th=.62+.42*np.clip(1-r/5.3,0,1)       # the disc: 11 cm, thin, rising a little to the tube, a round edge
        a=np.hypot(np.clip(r-4.95,0,None),np.clip(np.abs(y-th)-(th-.52),0,None))-.52; a=np.where(r<4.95,np.maximum(np.abs(y-th)-th,-9),a)*.85
        q0,q1=r-1.62,np.abs(y-2.6)-2.4+.0; tb=np.hypot(np.clip(q0+.16,0,None),np.clip(q1+.16,0,None))+np.minimum(np.maximum(q0+.16,q1+.16),0)-.16; hole=np.maximum(r-1.2,-(y-2.6)); tb=np.maximum(tb,-hole)
        h=np.clip(.5+.5*(a-tb)/.45,0,1); u=a*(1-h)+tb*h-.45*h*(1-h); rg=np.hypot(np.hypot(x-3.72,y-3.15)-1.72,z)-.5; h=np.clip(.5+.5*(u-rg)/.22,0,1); u=u*(1-h)+rg*h-.22*h*(1-h)
        return np.maximum(u,-(np.maximum(r-1.2,-(y-2.6))))
    m,p,n,v=march(d,29,[.95,2.1,0],7.6); L=nz(np.array([-.62,.95,.62])); L2=nz(np.array([.8,.35,.7])); 
    ao=occ(d,p,n,1.4); sh=shade(d,p+n*.03,L,1.); dif=np.clip((n@L+.25)/1.25,0,1)*(.35+.65*sh); amb=.5+.5*n[...,1]; E=.30*ao*(.65+.35*amb)+.66*dif*(.5+.5*ao)+.10*np.clip(n@L2,0,1)*ao
    alb=np.array([.835,.775,.705]); c0=np.ones((len(p),3))*alb; c0*=(1+.05*(noise(p,1.1,3)-.5))[:,None]
    for s,t_,sd in((5.2,.90,1),(8.5,.905,2),(3.1,.93,5)): w=np.clip((noise(p,s,sd)-t_)/.03,0,1)*.6; c0=c0*(1-w[:,None])+np.array([.33,.19,.10])*w[:,None]
    H=nz(L-v); H2=nz(nz(np.array([-.25,.9,.55]))-v); sp=.20*np.clip((n*H).sum(-1),0,1)**140*sh+.035*np.clip((n*H2).sum(-1),0,1)**22; fr=.06*(1-np.clip(-(n*v).sum(-1),0,1))**4
    in_=(np.hypot(p[:,0],p[:,2])<1.23)&(p[:,1]>2.4); E=np.where(in_,E*np.clip((p[:,1]-2.2)/2.7,.15,1),E)
    return m,c0*E[:,None]*1.12+(sp+fr*ao)[:,None]
def pumpkin():
    K=18; H=.415
    def rad(p): return np.hypot(p[...,0],p[...,2])
    def sh_(p):
        a=np.arctan2(p[...,2],p[...,0])+.12; w=np.abs(np.sin(a*K/2)); r=rad(p); return a,w,r/(1-.045*(1-w)**2.2)
    def d(p):
        a,w,r=sh_(p); y=p[...,1]/H; q=((r/1.)**2.55+np.abs(y)**2.55+1e-9)**(1/2.55); return np.minimum((q-1)*H*.75,np.maximum(np.abs(rad(p)-.205)-.012,np.abs(p[...,1]+H*1.005)-.014))
    m,p,n,v=march(d,-9,[0,0,0],1.12,k=.8); a,w,r=sh_(p); g=np.clip(-(n*v).sum(-1),0,1); y=p[:,1]/H
    B=.60+.30*g**1.1+.06*np.exp(-((y+.1)/.55)**2)-.05*np.clip(y,0,1); c=np.array([1.0,.845,.565])*(1-g[:,None]**1.3*.55)+np.array([1.,.905,.70])*(g[:,None]**1.3*.55); col=c*B[:,None]
    col*=(1+.03*(noise(p,9.,4)-.5)+.02*(noise(p*np.array([1,.25,1]),40.,6)-.5))[:,None]; wd=np.abs(np.arcsin(np.clip(w,0,1)))*2/K*np.maximum(rad(p),.05); ln=np.clip((.0075-wd)/.003,0,1)*(rad(p)>.2); col=col*(1-ln[:,None]*.82)+np.array([.17,.13,.09])*ln[:,None]*.82
    col*=(1-.10*np.clip(1-wd/.05,0,1))[:,None]; ring=(np.abs(rad(p)-.205)<.03)&(p[:,1]<-H*.985); col=np.where(ring[:,None],np.array([.30,.27,.23])*(.5+.6*g[:,None]),col); hol=(rad(p)<.19)&(p[:,1]<-.3); col=np.where(hol[:,None],np.array([1.,.93,.74])*.95,col)
    return m,col

def project(p,el,cen,ext,N=1536,dist=60.):
    e=np.radians(el); fw=np.array([0,-np.sin(e),-np.cos(e)]); up=np.array([0,np.cos(e),-np.sin(e)]); D=dist*ext/10; q=p-(np.array(cen)-fw*D); z=q@fw; return (q[...,0]/z*D/ext+1)/2*(N-1),(1-(q@up)/z*D/ext)/2*(N-1)
def pumpkin3():   # 20 ribs, ten in front, a panel in the middle: one dark line of the same width on the picture right to the outline, both sides alike
    K=20; H=.360; EL=-7; E_=2.7; rib=np.pi/2+(np.arange(K)+.5)*2*np.pi/K; rad=lambda p:np.hypot(p[...,0],p[...,2])
    def w_(p): return np.abs(np.cos((np.arctan2(p[...,2],p[...,0])-np.pi/2)*K/2))     # 0 on a rib
    f=lambda w:1-.030*(1-w)**2
    def d(p):
        q=((rad(p)/f(w_(p)))**E_+np.abs(p[...,1]/H)**E_+1e-9)**(1/E_); return np.minimum((q-1)*H*.75,np.maximum(np.abs(rad(p)-.205)-.012,np.abs(p[...,1]+H*1.005)-.014))
    m,p,n,v=march(d,EL,[0,0,0],1.12,k=.8); g=np.clip(-(n*v).sum(-1),0,1); y=p[:,1]/H; w=w_(p)
    B=.70+.24*g+.05*np.exp(-((y+.1)/.55)**2)-.05*np.clip(y,0,1); c=np.array([1.,.86,.60])*(1-g[:,None])+np.array([1.,.90,.68])*g[:,None]; col=c*B[:,None]*(1-.10*np.clip(1-w/.30,0,1))[:,None]*(1+.03*(noise(p,9.,4)-.5)+.02*(noise(p*np.array([1,.25,1]),40.,6)-.5))[:,None]
    ring=(np.abs(rad(p)-.205)<.03)&(p[:,1]<-H*.985); col=np.where(ring[:,None],np.array([.30,.27,.23])*(.5+.6*g[:,None]),col); hol=(rad(p)<.19)&(p[:,1]<-.3); col=np.where(hol[:,None],np.array([1.,.93,.74])*.95,col)
    N=m.shape[0]; ln=np.zeros((N,N),np.uint8); in_m=cv2.erode(m.astype(np.uint8),np.ones((3,3),np.uint8)); t=np.linspace(-np.pi/2+.02,np.pi/2-.02,500); e=np.radians(EL); cam=np.array([0,np.sin(e),np.cos(e)])*6.7
    for a in rib:
        ct,st=np.cos(t),np.sin(t); r=f(0.)*np.abs(ct)**(2/E_); yy=H*np.sign(st)*np.abs(st)**(2/E_); P=np.stack([r*np.cos(a),yy,r*np.sin(a)],-1); nn=np.stack([np.abs(r)**(E_-1)*np.cos(a),np.sign(yy)*np.abs(yy/H)**(E_-1)/H,np.abs(r)**(E_-1)*np.sin(a)],-1); vis=((cam-P)*nn).sum(-1)>-.10; vis&=(r>.2); X,Y=project(P,EL,[0,0,0],1.12)
        for j in range(len(t)-1):
            if vis[j] and vis[j+1]: cv2.line(ln,(int(X[j]*16),int(Y[j]*16)),(int(X[j+1]*16),int(Y[j+1]*16)),255,5,cv2.LINE_AA,4)
    l=ln[m].astype(float)/255; l=np.where(ring|hol,0,l)*.86; return m,col*(1-l[:,None])+np.array([.16,.125,.09])*l[:,None]
def stick3():   # the same body, glazed: soft joints that stay warm, window light on the rims, small round specks
    src={}; g_=dict(globals()); 
    def keep(d,*a,**k): src['d']=d; raise StopIteration
    g_['march']=keep; f=type(stick)(stick.__code__,g_)
    try: f()
    except StopIteration: pass
    d=src['d']; m,p,n,v=march(d,29,[.95,2.1,0],7.6); L=nz(np.array([-.62,.95,.62])); ao=occ(d,p,n,1.4); sh=shade(d,p+n*.03,L,1.); dif=np.clip((n@L+.35)/1.35,0,1)*(.55+.45*sh); amb=.5+.5*n[...,1]; E=.42*(.45+.55*ao)*(.7+.3*amb)+.62*dif*(.7+.3*ao)
    in_=(np.hypot(p[:,0],p[:,2])<1.23)&(p[:,1]>2.4); E=np.where(in_,E*np.clip((p[:,1]-1.2)/3.7,.45,1),E); fl=.56; E=np.where(E<fl+.12,fl+.12*np.exp((E-fl-.12)/.12),E)
    dark=np.clip((.86-E)/.32,0,1)[:,None]; alb=np.array([.955,.895,.825])*(1-dark)+np.array([.95,.86,.76])*dark; c0=alb*(1+.03*(noise(p,1.1,3)-.5))[:,None]
    rg=np.random.default_rng(11); q=p[rg.choice(len(p),150,replace=False)]; 
    for s_ in q: rr=rg.choice([.035,.045,.06,.075]); h=np.abs(p-s_).max(1)<rr*2; w=np.clip((rr-np.linalg.norm(p[h]-s_,axis=1))/.02+.5,0,1)[:,None]*rg.uniform(.45,.8); c0[h]=c0[h]*(1-w)+np.array([.36,.22,.12])*w
    R=v-2*(v*n).sum(-1)[:,None]*n; W=nz(np.array([-.55,.75,.45])); U=nz(np.cross(W,[0,1.,0])); V=np.cross(U,W); z=np.clip(R@W,1e-3,None); a,b=(R@U)/z,(R@V)/z; box=lambda a,b,wa,wb,s:np.clip((wa-np.abs(a))/s+.5,0,1)*np.clip((wb-np.abs(b))/s+.5,0,1)
    sp=box(a,b,.34,.42,.12)*(R@W>0)*sh*.42; W2=nz(np.array([.75,.45,.5])); U2=nz(np.cross(W2,[0,1.,0])); V2=np.cross(U2,W2); z2=np.clip(R@W2,1e-3,None); sp+=box((R@U2)/z2,(R@V2)/z2,.10,.45,.08)*(R@W2>0)*.16*ao; fr=.10*(1-np.clip(-(n*v).sum(-1),0,1))**4*ao
    return m,c0*E[:,None]*1.03+(sp+fr)[:,None]
def pumpkin4():   # 20 ribs, ten in front, a panel in the middle: one dark line of the same width on the picture right to the outline, both sides alike
    K=22; H=.360; EL=-7; E_=2.7; rib=np.pi/2+(np.arange(K)+.5)*2*np.pi/K; rad=lambda p:np.hypot(p[...,0],p[...,2])
    def w_(p): return np.abs(np.cos((np.arctan2(p[...,2],p[...,0])-np.pi/2)*K/2))     # 0 on a rib
    f=lambda w:1.+0*w
    def d(p):
        q=((rad(p)/f(w_(p)))**E_+np.abs(p[...,1]/H)**E_+1e-9)**(1/E_); return np.minimum((q-1)*H*.75,np.maximum(np.abs(rad(p)-.205)-.012,np.abs(p[...,1]+H*1.005)-.014))
    m,p,n,v=march(d,EL,[0,0,0],1.12,k=.8); g=np.clip(-(n*v).sum(-1),0,1); y=p[:,1]/H; w=w_(p)
    B=.70+.24*g+.05*np.exp(-((y+.1)/.55)**2)-.05*np.clip(y,0,1); c=np.array([1.,.86,.60])*(1-g[:,None])+np.array([1.,.90,.68])*g[:,None]; col=c*B[:,None]*(1-.10*np.clip(1-w/.30,0,1))[:,None]*(1+.03*(noise(p,9.,4)-.5)+.02*(noise(p*np.array([1,.25,1]),40.,6)-.5))[:,None]
    ring=(np.abs(rad(p)-.205)<.03)&(p[:,1]<-H*.985); col=np.where(ring[:,None],np.array([.30,.27,.23])*(.5+.6*g[:,None]),col); hol=(rad(p)<.19)&(p[:,1]<-.3); col=np.where(hol[:,None],np.array([1.,.93,.74])*.95,col)
    N=m.shape[0]; ln=np.zeros((N,N),np.uint8); t=np.linspace(-np.pi/2+.01,np.pi/2-.01,1600); e=np.radians(EL); cam=np.array([0,np.sin(e),np.cos(e)])*6.72*1.; ct,st=np.cos(t),np.sin(t)
    for a in rib:
        if np.sin(a)<.05: continue          # the ribs that are the outline itself need no line
        r=np.abs(ct)**(2/E_); yy=H*np.sign(st)*np.abs(st)**(2/E_); P=np.stack([r*np.cos(a),yy,r*np.sin(a)],-1); nn=np.stack([r**(E_-1)*np.cos(a),np.sign(yy)*np.abs(yy/H)**(E_-1)/H,r**(E_-1)*np.sin(a)],-1); vis=(((cam-P)*nn).sum(-1)>0)&((r>.218)|(yy>0)); k=np.nonzero(vis)[0]; X,Y=project(P,EL,[0,0,0],1.12); X,Y=X[k],Y[k]; w_k=5.2*np.clip(.40+.60*np.clip((r[k]-.2)/.7,0,1)**.9*np.sqrt(np.sin(a)),.4,1)
        dx,dy=X[-1]-X[-12],Y[-1]-Y[-12]; q=np.hypot(dx,dy)+1e-9; ex_=np.arange(0,16,.7); X=np.r_[X,X[-1]+dx/q*ex_]; Y=np.r_[Y,Y[-1]+dy/q*ex_]; w_k=np.r_[w_k,np.full(len(ex_),w_k[-1])]      # past the outline; the outline cuts it
        for x,y,z in zip(X,Y,w_k): cv2.circle(ln,(int(x*16),int(y*16)),int(z*8),255,-1,cv2.LINE_AA,4)
    l=ln[m].astype(float)/255; l=np.where(ring|hol,0,l)*.80; return m,col*(1-l[:,None])+np.array([.17,.13,.09])*l[:,None]
