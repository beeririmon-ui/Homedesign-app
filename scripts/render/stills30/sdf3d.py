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
