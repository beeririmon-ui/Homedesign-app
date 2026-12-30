from r6 import *
from sheets import go as sheet
from stack import load_all
O=load_all();a,b='mb0','mb1'
def L_(f,s,k):
    q=O[f,s,opt_(f,s,k)];l=np.zeros((H,W,4),np.float32);x0,y0,x1,y1=q['box'];l[y0:y1,x0:x1]=q['obj'];return l
def sc(l,kx,ky):   # about the foot
    ys,xs=np.where(l[...,3]>128);cx=(xs.min()+xs.max())/2;cy=ys.max();M_=np.float32([[kx,0,cx*(1-kx)],[0,ky,cy*(1-ky)]]);l=l.copy();l[...,:3]*=l[...,3:]/255;o=cv2.warpAffine(l,M_,(W,H),flags=cv2.INTER_AREA);o[...,:3]/=np.maximum(o[...,3:]/255,1e-3);return o
def vase(cx,foot,h):
    """rough guide of the flared vase: outline from the card proportions (H23 x W14), freckles from noise"""
    S=8;hh=h*S;m=np.zeros((hh+40,hh),np.uint8);c=hh//2;u=hh/267.;P_=lambda x,y:(int(c+x*u),int(20+y*u))
    cv2.fillPoly(m,[np.int32([P_(-80,10),P_(80,10),P_(54,145),P_(-54,145)])],1);cv2.ellipse(m,P_(0,10),(int(80*u),int(10*u)),0,0,360,1,-1);cv2.ellipse(m,P_(0,192),(int(76*u),int(62*u)),0,0,360,1,-1);cv2.fillPoly(m,[np.int32([P_(-39,240),P_(39,240),P_(39,265),P_(-39,265)])],1)
    r=np.random.default_rng(3);n=cv2.GaussianBlur(r.normal(size=m.shape).astype(np.float32),(0,0),S*.35);n/=n.std();y=(np.arange(m.shape[0])-20)/u;cov=np.interp(y,[0,140,150,190,225,260],[.42,.6,.78,.6,.25,.06])[:,None];t=np.clip((n-np.float32(-1.2*(2*cov-1)*1.3))*2+.5,0,1)[...,None]
    dark=np.stack([np.interp(y,[0,170,260],v) for v in((58,60,42),(72,72,48),(92,92,82))],1)[:,None];im=dark*(1-t)+np.float32([168,190,204])*t;x=(np.arange(m.shape[1])-c)/(80*u);im=im*np.clip(1.08-.35*np.clip(x+.2,0,1.2),.5,1.1)[None,:,None]
    cv2.ellipse(im,P_(0,10),(int(72*u),int(7*u)),0,0,360,(40,48,60),-1)
    im=cv2.resize(im.astype(np.float32),None,fx=1/S,fy=1/S,interpolation=cv2.INTER_AREA);mm=cv2.resize(m.astype(np.float32),None,fx=1/S,fy=1/S,interpolation=cv2.INTER_AREA);l=np.zeros((H,W,4),np.float32);hh,ww=mm.shape;x0=int(cx-ww/2);y0=int(foot-hh+20/S);l[y0:y0+hh,x0:x0+ww]=np.dstack([im,mm*255]);return l
_,T1=cell('E',3,p1);C=lambda B,l:collage(B,[l])
sheet('Y',4,2,[((a,'candle-holders',2,''),C(p0,sc(L_(a,'candle-holders',2),.79,.79)),2070,925,300),((b,'candle-holders',2,''),C(p1,sc(L_(b,'candle-holders',2),.88,.88)),1900,850,260),((a,'nightstand-vase',1,''),C(E0,vase(676,990,140)),690,905,250),((b,'nightstand-vase',1,''),C(T1,vase(967,836,101)),975,780,220),
 ((a,'planter',1,''),C(p0,sc(L_(a,'planter',1),.70,.85)),2490,1240,400),((b,'planter',1,''),C(p1,sc(L_(b,'planter',1),.68,.83)),2500,1250,420),((b,'sill-vase',1,''),C(p1,sc(L_(b,'sill-vase',1),.87,.87)),505,710,250),((a,'trinket-dish',2,''),C(E0,sc(L_(a,'trinket-dish',2),.87,.9)),750,955,190)])
