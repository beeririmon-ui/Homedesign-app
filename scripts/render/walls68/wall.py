"""wall.py: plates and baskets on the wall plane of a frame, in code. The faces are our own shots; the plane is the frame's own camera (cam.py), the size is the card's cm, the light is the wall's own light, the shadow is soft and falls right and down as in the room"""
import sys,os,json; sys.path.insert(0,'/home/user/homedesign-app/scripts/render')
import cv2,numpy as np
import fb158_lib as F
from cam import MC,MED,BO,WD,H
W=__import__('os').environ.get('W68','/tmp/claude-0/s/413234451779/scratchpad/walls-stills/')
CELL=dict(S35=('sheet1',0,0),S30=('sheet1',1,0),S25=('sheet1',0,1),S20a=('sheet1',1,1),S20b=('sheet2',0,0),M25=('sheet2',1,0),M37=('sheet2',0,1),C=('sheet3',0,0),P=('sheet3',1,0),A10=('sheet4',0,0),A8=('sheet4',1,0),B=('B-t3',0,0),G=('sheet4',1,1),M55=('M55-t3',0,0))
LABT=dict(C=(91.5,1.8,7.5),A10=(87.5,.6,25.5),A8=(86.5,1.5,23),B=(84,1.5,19),G=(58,-9,9))      # main colour of the glaze, read by eye from the SKU photos
lab=lambda x:cv2.cvtColor(np.float32(x)/255,cv2.COLOR_BGR2LAB); unlab=lambda x:np.clip(cv2.cvtColor(np.float32(x),cv2.COLOR_LAB2BGR),0,1)
lin=lambda s:np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4); sr=lambda l:np.where(np.clip(l,0,None)<=.0031308,np.clip(l,0,None)*12.92,1.055*np.clip(l,1e-9,None)**(1/2.4)-.055)
E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
def true_rim(L,m,full=False,grow=0):
    L=np.nan_to_num(np.ascontiguousarray(L.astype(np.float32)))
    """the lower right of the outline: the shot's own shadow is no part of the object. A circle through the clean side, then the step from object to shadow along every ray"""
    c=max(cv2.findContours(m,0,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(np.float64); h,w=m.shape; cx,cy=w/2,h/2
    for _ in range(4):
        an=np.degrees(np.arctan2(c[:,1]-cy,c[:,0]-cx))%360; q=c[(an>125)&(an<325)]; A=np.c_[2*q,np.ones(len(q))]; z=np.linalg.lstsq(A,(q**2).sum(1),rcond=None)[0]; cx,cy=z[:2]; R=np.sqrt(z[2]+cx*cx+cy*cy)
    N=1440; pol=cv2.warpPolar(cv2.GaussianBlur(L,(0,0),1.2),(1200,N),(cx,cy),R*1.2,cv2.WARP_POLAR_LINEAR|cv2.WARP_FILL_OUTLIERS); mp=cv2.warpPolar(m,(1200,N),(cx,cy),R*1.2,cv2.WARP_POLAR_LINEAR); r=np.array([np.nonzero(v)[0].max() if v.any() else 0 for v in mp])/1000.
    pol=np.where(np.isfinite(pol)&(np.abs(pol)<200),pol,0); d=pol[:,8:]-pol[:,:-8]; st=np.linalg.norm(d*[1,1.6,1.6],axis=2); lo,hi=945,1045; pol=None; g=np.nan_to_num(st[:,lo-4:hi-4])*np.exp(-((np.arange(lo,hi)-1000)/45.)**2); e=(lo+g.argmax(1))/1000.
    e2=np.array([np.median(np.take(e,range(i-9,i+10),mode='wrap')) for i in range(N)]); e2=cv2.GaussianBlur(np.r_[e2[-20:],e2,e2[:20]].astype(np.float32)[:,None],(1,0),1,sigmaY=2.)[20:-20,0]+grow
    an=np.arange(N)*360/N; dirty=(an<135)|(an>322)|full; rr=np.where(dirty,np.minimum(e2,1.045),np.minimum(r,1.045)); t=np.radians(an); P=np.c_[cx+rr*R*np.cos(t),cy+rr*R*np.sin(t)]; o=np.zeros_like(m); cv2.fillPoly(o,[np.int32(P.round())],1); return o
def near(A,good):
    _,lb=cv2.distanceTransformWithLabels((~good).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); y,x=np.nonzero(good); ix=np.zeros(lb.max()+1,np.int64); ix[lb[y,x]]=np.arange(len(y)); q=ix[lb]; return np.where(good[...,None],A,A[y[q],x[q]])
def piece(k):
    if k[-1]=='m': c,m=get(k[:-1]); return c[:,::-1].copy(),m[:,::-1].copy()
    f,i,j=CELL[k]; im=cv2.imread(W+f'raw/{f}.png'); h,w=im.shape[:2]
    if f in('M55-t3','B-t3'): c=im
    else:
        n=2; m=1 if f=='sheet3' else 2; cw,ch=w//2,h//m; g=int(.012*w); c=im[j*ch+g:(j+1)*ch-g,i*cw+g:(i+1)*cw-g]
    if k=='B':      # the hollows a little deeper: the shade of our own drawing of the same waves
        gd=cv2.resize(cv2.cvtColor(cv2.imread(W+'guide/B3.png'),cv2.COLOR_BGR2GRAY),(c.shape[1],c.shape[0])).astype(np.float32); gd=cv2.GaussianBlur(gd,(0,0),7); y_,x_=np.mgrid[0:c.shape[0],0:c.shape[1]]; rr=np.hypot(x_-c.shape[1]/2,y_-c.shape[0]/2)/(c.shape[1]*.39); w_=np.clip((rr-.68)/.12,0,1)*np.clip((.985-rr)/.05,0,1); c=np.clip(c*(1+w_*(np.clip(gd/175.,.55,1.3)**.38-1))[...,None],0,255).astype(np.uint8)
    c=cv2.resize(c,None,fx=1000/c.shape[1],fy=1000/c.shape[1],interpolation=cv2.INTER_AREA); h,w=c.shape[:2]
    L=lab(c); q=np.concatenate([L[:40].reshape(-1,3),L[:,:30].reshape(-1,3)]); bg=np.median(q,0); d=np.linalg.norm((L-bg)*[.55,1.6,1.6],axis=2); tx=cv2.GaussianBlur(np.abs(L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3)),(0,0),3)
    g=np.full((h,w),cv2.GC_BGD,np.uint8); s=((d>8)|(L[...,0]>bg[0]+9)|(tx>2.2)).astype(np.uint8); s=cv2.morphologyEx(cv2.morphologyEx(s,cv2.MORPH_CLOSE,E(21)),cv2.MORPH_OPEN,E(21)); n,l,st,_=cv2.connectedComponentsWithStats(s); s=(l==1+np.argmax(st[1:,4])).astype(np.uint8); c0=cv2.findContours(s,0,1)[0]; s=cv2.drawContours(np.zeros_like(s),c0,-1,1,-1)
    g[cv2.dilate(s,E(25))>0]=cv2.GC_PR_BGD; g[s>0]=cv2.GC_PR_FGD; g[cv2.erode(s,E(41))>0]=cv2.GC_FGD
    f3=np.dstack([L[...,0]*2,128+3*L[...,1],128+3*L[...,2]]).clip(0,255).astype(np.uint8); cv2.grabCut(f3,g,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK); m=((g==1)|(g==3)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,E(9 if k not in('M55',) else 3)); n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8); m=cv2.drawContours(np.zeros_like(m),cv2.findContours(m,0,1)[0],-1,1,-1)
    if k in('A10','A8','B','C','P','G','M25','S20b'): m=true_rim(L,m,k not in('M25','S20b'),dict(C=.012,P=.013).get(k,0))
    if k=='M55':      # raffia: every strand by its colour, the grey between the tips stays wall
        q2=cv2.GaussianBlur(c.astype(np.float32),(0,0),.6); q2=lab(q2); al=np.clip((np.hypot(q2[...,1]-bg[1],q2[...,2]-bg[2])-5.5)/5.,0,1); core=cv2.erode(cv2.morphologyEx((al>.5).astype(np.uint8),cv2.MORPH_CLOSE,E(31)),E(75)); al=np.maximum(al,cv2.GaussianBlur(core.astype(np.float32),(0,0),6)); n,l,st,_=cv2.connectedComponentsWithStats((al>.3).astype(np.uint8)); al=al*(cv2.dilate((l==1+np.argmax(st[1:,4])).astype(np.uint8),E(3))); c=near(np.float32(c),al>.8); return np.float32(c),al.astype(np.float32)
    if k=='M37': qq=cv2.GaussianBlur(L,(0,0),1.2); sh_=(np.hypot(qq[...,1]-bg[1],qq[...,2]-bg[2])<7)&(cv2.erode(m,E(35))==0); m=cv2.morphologyEx((m&~sh_.astype(np.uint8)),cv2.MORPH_OPEN,E(5)); n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    m=cv2.erode(m,E(5)); cv2.imwrite(W+f'v/pc-{k}.png',np.uint8(np.where(m[...,None]>0,c,c*.35+[120,0,120])))
    if k in('M55','M37','M25'): L=L*np.float32([.94,1.,1.])+np.float32([6,0,0])+np.float32({'M55':[2,3,-1],'M37':[0,0,-4],'M25':[0,0,-5]}[k])*np.clip((L[...,2:]-10)/15,0,1); c=unlab(L)*255
    if k in LABT:
        me=np.median(L[cv2.erode(m,E(61))>0],0); L=L+(np.float32(LABT[k])-me); 
        if k=='G':     # the SKU is more densely speckled
            r=np.random.default_rng(4); sp=np.zeros((h,w),np.float32)
            for _ in range(900): cv2.circle(sp,(int(r.integers(0,w)),int(r.integers(0,h))),int(r.integers(1,4)),float(r.uniform(.4,1)),-1,cv2.LINE_AA)
            L=L*(1-sp[...,None]*.75)+np.float32([33,14,20])*sp[...,None]*.75
        c=unlab(L)*255
    if k=='C':     # the thin terracotta ring is whole on the SKU
        x,y,ww,hh=cv2.boundingRect(m); z=np.zeros((h,w),np.float32); cv2.ellipse(z,((x+ww/2,y+hh/2+1),(ww*.735,hh*.75*.985),0),1.,max(4,int(ww*.011)),cv2.LINE_AA); z=cv2.GaussianBlur(z,(0,0),.8)[...,None]*.8; c=c*(1-z)+np.float32([110,138,208])*z*(c.mean(2,keepdims=True)/235)
    if k=='P':     # buds: orange as on the SKU, not brown red
        q=lab(c); r=np.clip((q[...,1]-22)/10,0,1)*np.clip((q[...,2]-14)/10,0,1)*np.clip((L[...,0]-30)/10,0,1); r=cv2.GaussianBlur(r,(0,0),1.)[...,None]; q=q*(1-r)+(q*np.float32([1.12,.95,1.25])+np.float32([4,0,6]))*r; c=unlab(q)*255
    return np.float32(c),m
_c={}
def get(k):
    if k not in _c: _c[k]=piece(k)
    return _c[k]
def place(cam,k,X,Z,w,h,SS=4):
    """X,Z centre in cm, w,h cm -> a crop box on the canvas, colour (linear) and alpha"""
    c,m=get(k); x,y,ww,hh=cv2.boundingRect((m>.4).astype(np.uint8)); Q=[(X-w/2,Z+h/2),(X+w/2,Z+h/2),(X+w/2,Z-h/2),(X-w/2,Z-h/2)]; d=np.float32([cam.P(a/100,b/100) for a,b in Q]); s=np.float32([(x,y),(x+ww,y),(x+ww,y+hh),(x,y+hh)])
    x0,y0=np.floor(d.min(0)-6).astype(int); x1,y1=np.ceil(d.max(0)+6).astype(int); M=cv2.getPerspectiveTransform(s,(d-[x0,y0]).astype(np.float32)*SS); z=((x1-x0)*SS,(y1-y0)*SS)
    r=ww/(np.linalg.norm(d[1]-d[0])*SS); cc=cv2.GaussianBlur(c,(0,0),max(.01,.4*r)) if r>1.2 else c
    a=cv2.warpPerspective(m.astype(np.float32),M,z,flags=cv2.INTER_LINEAR); L=cv2.warpPerspective(lin(cc/255).astype(np.float32),M,z,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    a4=cv2.resize(a,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); P=cv2.resize(L*a[...,None],(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); P=cv2.GaussianBlur(P,(0,0),.55); a4=cv2.GaussianBlur(a4,(0,0),.55); P=P/np.maximum(a4,1e-4)[...,None]      # as soft as the room's own picture
    return (x0,y0,x1,y1),P,a4
def build(frame,cam,items,wallref,gain,sh,tint=(1,1,1)):
    fr=F.frame(frame); pl=F.im(fr['plate'])[...,:3].astype(np.float32); L=np.zeros((H,WD,3),np.float32); A=np.zeros((H,WD),np.float32); S=np.ones((H,WD),np.float32)
    il=lin(cv2.GaussianBlur(pl,(0,0),2.)/255); ref=lin(np.float32(wallref)/255); rng=np.random.default_rng(7)
    for k,X,Z,w,h,dep in items:
        (x0,y0,x1,y1),P,a=place(cam,k+('m' if k in('A10','B') else ''),X,Z,w,h); g=il[y0:y1,x0:x1]/ref; g=g*.8+.2*g.mean(2,keepdims=True); q=P*g*gain*np.float32(tint); q=sr(q)*255; q=np.where(q>12,q,12*(q/12)**.0*1.0*0+np.maximum(q,9))
        q=q+rng.normal(0,1.1,a.shape)[...,None]; aa=a[...,None]; L[y0:y1,x0:x1]=q*aa+L[y0:y1,x0:x1]*(1-aa); A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],a)
        full=np.zeros((H,WD),np.float32); full[y0:y1,x0:x1]=a; ppc=abs(cam.P(X/100+.1,1.4)[0]-cam.P(X/100,1.4)[0])/10
        for (dx,dy,bl,st) in sh:
            o=np.float32([[1,0,dx*dep*ppc],[0,1,dy*dep*ppc]]); t=cv2.GaussianBlur(cv2.warpAffine(full,o,(WD,H)),(0,0),max(.8,bl*dep*ppc)); S*=1-st*t
    # premultiplied L -> straight
    L=np.where(A[...,None]>0,L/np.maximum(A,1e-3)[...,None],0); lay=np.dstack([np.clip(L,0,255),A*255]).round().astype(np.uint8); lay[lay[...,3]<2]=0
    S8=np.clip(S*255,0,255); S8[S8>253.4]=255; return lay,S8.round().astype(np.uint8)
def compose(frame,add,hide=(),swap={}):
    fr=F.frame(frame); b=F.im(fr['plate'])[...,:3].astype(np.float32); done=False
    for r in fr['rows']:
        if r['z']>=12.5 and not done: b=F.over(b,*add); done=True
        if r['slot'] in hide: continue
        l,s=swap.get(r['slot'],(F.im(r['layer']),F.im(r['shadow']))); b=F.over(b,l,s)
    return b
SETS={
'A':dict(frame='living-room.modern-country',cam=MC(),slot='framed-art',card='framed-art-cj-country-plate-wall-a-yellow-set7',hide=('framed-art','picture-lights','wall-decor'),items=[('A10',-40,147,25.8,25.8,2.6),('A10',-69.9,147,22,22,2.5),('A10',-10.1,147,22,22,2.5),('A10',-95.75,147,17.7,17.7,2),('A10',15.75,147,17.7,17.7,2),('A10',-56,170,17.7,17.7,2),('A10',-24,170,17.7,17.7,2)]),
'B':dict(frame='living-room.modern-country',cam=MC(),slot='framed-art',card='framed-art-cj-country-plate-wall-b-cream-yellow-set5',hide=('framed-art','picture-lights','wall-decor'),items=[('B',-40,151,20.3,20.3,3)]+[('B',-40+a,151+b,20.3,20.3,3) for a in(-26,26) for b in(-26,26)]),
'C':dict(frame='living-room.modern-country',cam=MC(),slot='framed-art',card='framed-art-cj-country-plate-wall-c-rose-edge-set5',hide=('framed-art','picture-lights','wall-decor'),items=[('C',-40,150,18,18,2.2)]+[('C',-40+a,150+b,18,18,2.2) for a in(-24,24) for b in(-24,24)]),
'MED':dict(frame='living-room.mediterranean',cam=MED,slot='wall-plates',card='wall-plates-cj-med-set-a-green-and-painted-19',hide=(),items=[('G',47,157,21.6,21.6,4),('P',35.5,135.6,19,19,4),('P',58.5,135.6,19,19,4)]),
'Bw':dict(frame='living-room.modern-country',cam=MC(),slot='framed-art',card='framed-art-cj-country-plate-wall-b-cream-yellow-set5',hide=('framed-art','picture-lights','wall-decor'),items=[('B',-40+a,147+b,20.3,20.3,3) for a,b in((-43,-3),(-21.5,13),(0,-3),(21.5,13),(43,-3))]),
'Cw':dict(frame='living-room.modern-country',cam=MC(),slot='framed-art',card='framed-art-cj-country-plate-wall-c-rose-edge-set5',hide=('framed-art','picture-lights','wall-decor'),items=[('C',-40+a,147+b,18,18,2.2) for a,b in((-43,-3),(-21.5,11),(0,-3),(21.5,11),(43,-3))]),
'S5':dict(frame='living-room.boho',cam=BO,slot='framed-art',card='framed-art-cj-straw-wall-plates-5pcs',hide=('framed-art','wall-decor'),items=[('S35',68,158,35,35,2.5),('S30',33,142,30,30,2.5),('S25',0,133,25,25,2.2),('S20a',-28.5,127,20,20,2),('S20b',62,125,20,20,2)]),
'M3':dict(frame='living-room.boho',cam=BO,slot='framed-art',card='framed-art-cj-moroccan-straw-wall-baskets-anchor-55',hide=('framed-art','wall-decor'),items=[('M55',62,146,45,55,4),('M37',12,156,37,37,3),('M25',25.5,121.5,25,25,2.5)])}
SH={'living-room.modern-country':[(-.45,.75,.75,.30),(-.1,.2,.35,.28)],'living-room.mediterranean':[(.95,.35,.8,.34),(.2,.15,.3,.30)],'living-room.boho':[(1.1,.7,.7,.25),(.25,.25,.3,.20)]}
REF={'living-room.modern-country':((190,205,214),1.06),'living-room.mediterranean':((222,228,232),.88),'living-room.boho':((214,224,232),.86)}
def pair():
    fr=F.frame('living-room.mediterranean'); r=F.row('living-room.mediterranean','framed-art'); l,s=F.im(r['layer']).copy(),F.im(r['shadow']).copy(); X=1821; print('MED cut: alpha px on the cut column',int((l[:,X-3:X+4,3]>0).sum()),'shadow',int((s.reshape(H,WD,-1)[:,X-3:X+4].min(2)<250).sum())); l[:,X:]=0; t=np.clip((np.arange(WD)-(X-6))/12.,0,1); t=t[None,:] if s.ndim==2 else t[None,:,None]; s=np.uint8(np.round(s*(1-t)+255*t)); return l,s
class Flat:
    def __init__(s,x0,z0,k): s.a=(x0,z0,k)
    def P(s,X,Z): return (512+(X*100-s.a[0])*s.a[2],512-(Z*100-s.a[1])*s.a[2])
def still(i):
    """the same faces, the same sizes and the same arrangement on the studio's cream wall"""
    global WD,H
    it=SETS[i]['items']; x0=min(X-w/2 for _,X,Z,w,h,_d in it); x1=max(X+w/2 for _,X,Z,w,h,_d in it); z0=min(Z-h/2 for _,X,Z,w,h,_d in it); z1=max(Z+h/2 for _,X,Z,w,h,_d in it); k=.74*1024/max(x1-x0,z1-z0); c=Flat((x0+x1)/2,(z0+z1)/2,k)
    back=np.float32([219,231,240]); o=np.tile(back,(1024,1024,1)); S=np.ones((1024,1024),np.float32); P_=[]; M=np.zeros((1024,1024),np.float32)
    for q,X,Z,w,h,dep in it:
        b,P,a=place(c,q,X,Z,w,h,2); f=np.zeros((1024,1024),np.float32); f[b[1]:b[3],b[0]:b[2]]=a; P_.append((b,P,a)); M=np.maximum(M,f)
        dep=min(dep,26/k)
        for dx,dy,bl,st in((.9,.8,.9,.30),(.2,.25,.3,.28)): S*=1-st*cv2.GaussianBlur(cv2.warpAffine(f,np.float32([[1,0,dx*dep*k],[0,1,dy*dep*k]]),(1024,1024)),(0,0),bl*dep*k)
    o=o*S[...,None]
    for b,P,a in P_: r=o[b[1]:b[3],b[0]:b[2]]; r[:]=sr(P)*255*a[...,None]+r*(1-a[...,None])
    return np.clip(o+np.random.default_rng(2).normal(0,.35,(1024,1024))[...,None],0,255).round().astype(np.uint8),M
if __name__=='__main__':
    from cam import inv
    ids=sys.argv[1:] or list(SETS)
    for i in ids:
        q=SETS[i]; ref,g=REF[q['frame']]; lay,s=build(q['frame'],q['cam'],q['items'],ref,g,SH[q['frame']]); os.makedirs(W+'wall',exist_ok=True); cv2.imwrite(W+f'wall/{i}-layer.png',lay); cv2.imwrite(W+f'wall/{i}-shadow.png',s); im_,mm_=still(i); cv2.imwrite(W+f'wall/{i}-still.png',im_); cv2.imwrite(W+f'wall/{i}-still-mask.png',np.uint8(mm_*255))
        sw={}
        if i=='MED': p=pair(); cv2.imwrite(W+'wall/pair-layer.png',p[0]); cv2.imwrite(W+'wall/pair-shadow.png',p[1]); sw={'framed-art':p}
        b=compose(q['frame'],(lay,s),q['hide'],sw); cv2.imwrite(W+f'wall/{i}-frame.png',np.clip(b,0,255).round().astype(np.uint8)); y,x=np.nonzero(lay[...,3]); print(i,'box',x.min(),y.min(),x.max(),y.max())
