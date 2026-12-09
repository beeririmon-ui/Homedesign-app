import sys, numpy as np, cv2
from PIL import Image
S=sys.argv[1]; FL='floor-lamp-aliexpress-wabi-sabi-japan-floor-217361'
im=np.asarray(Image.open(f'{S}/fix/s7_old.png').convert('RGB')).astype(np.float32)
lab=cv2.cvtColor(im/255,cv2.COLOR_RGB2LAB); C=np.hypot(lab[...,1],lab[...,2])
H,W=im.shape[:2]; yy,xx=np.mgrid[0:H,0:W]
bg0=np.median(np.concatenate([lab[:60,:60].reshape(-1,3),lab[:60,-60:].reshape(-1,3),lab[-40:,:60].reshape(-1,3),lab[-40:,-60:].reshape(-1,3)]),0)
rough=np.zeros((H,W),bool); rough[100:560,420:670]=True; rough[500:880,380:720]=True
excl=cv2.dilate(rough.astype(np.uint8),np.ones((61,61),np.uint8)).astype(bool)|((xx>230)&(xx<800)&(yy>640)&(yy<900))
ok=~excl; ys,xs=yy[ok][::7]/H,xx[ok][::7]/W; A=np.stack([np.ones_like(xs),xs,ys,xs*xs,ys*ys,xs*ys],1)
y_,x_=yy/H,xx/W; Ag=np.stack([np.ones_like(x_),x_,y_,x_*x_,y_*y_,x_*y_],-1).reshape(-1,6)
bg=np.zeros_like(im); res=[]
for c in range(3):
    co=np.linalg.lstsq(A,im[...,c][ok][::7],rcond=None)[0]; bg[...,c]=(Ag@co).reshape(H,W); res.append(float(np.std(im[...,c][ok][::7]-A@co)))
print('bg resid std',np.round(res,2))
dE=np.linalg.norm(lab-cv2.cvtColor(np.clip(bg,0,255)/255,cv2.COLOR_RGB2LAB),axis=2)
# shade: geometric (its 4 edges from the strongest luminance-gradient peaks), rounded corners, bottom edge slightly curved
Lg=cv2.GaussianBlur(lab[...,0],(0,0),1.0)
gx=np.abs(cv2.Sobel(Lg,cv2.CV_32F,1,0,ksize=3)); gy=np.abs(cv2.Sobel(Lg,cv2.CV_32F,0,1,ksize=3))
px=gx[220:440,430:660].mean(0); xl=int(np.argmax(px[:80]))+430; xr=int(np.argmax(px[120:]))+430+120
py=gy[:,xl+10:xr-10].mean(1); yt=int(np.argmax(py[110:200]))+110; yb_=int(np.argmax(py[480:560]))+480
print('shade edges',xl,xr,yt,yb_)
sh=np.zeros((H,W),np.uint8); cv2.rectangle(sh,(xl,yt),(xr,yb_),1,-1); sh=cv2.morphologyEx(sh,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))).astype(bool)
# legs + hub: oak = chroma well above the cream/patch
lg=(dE>9)&(C>30)&(yy>515)&(xx>410)&(xx<690)&(yy<870)
lg=cv2.morphologyEx(lg.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,3),np.uint8)); lg=cv2.morphologyEx(lg,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
n,lb,st,_=cv2.connectedComponentsWithStats(lg); lg=np.isin(lb,[i for i in range(1,n) if st[i,4]>60])
# centre pair: rebuilt from fitted axis lines (the highlights drop out of a colour mask)
cm=np.zeros((H,W),bool)
def axis(xa,xb,y0_,y1_):
    rows=[];
    for y in range(y0_,y1_,2):
        xs_=np.nonzero(lg[y,xa:xb])[0]
        if xs_.size>=3: rows.append((y,xs_.mean()+xa,xs_.size))
    r=np.array(rows); k=np.polyfit(r[:,0],r[:,1],1); w=np.median(r[:,2]); return k,w,r[:,0].min(),r[:,0].max()
lg=lg.astype(bool)
for xa,xb,ya,yb2 in ((532,548,600,800),(548,575,600,840)):
    k,w,ymin,ymax=axis(xa,xb,ya,yb2); print('centre leg',np.round(k,3),'w',w)
    yt0=545 if xa>540 else 548; ybot=yb2+(14 if xa>540 else 8)
    ys_=np.arange(yt0,ybot); xc=np.polyval(k,ys_)
    for y_,x_c in zip(ys_,xc): cm[y_,int(round(x_c-w/2)):int(round(x_c+w/2))+1]=True
lg=(lg&~((xx>=530)&(xx<=576)&(yy>=545)))|cm
mk=(sh|lg.astype(bool)); mk8=mk.astype(np.uint8)
print('shade bbox',[int(v) for v in np.array(np.nonzero(sh))[::-1].min(1)],[int(v) for v in np.array(np.nonzero(sh))[::-1].max(1)],'legs px',int(lg.sum()))
rng=np.random.default_rng(7); g=rng.normal(0,res[0]*0.9,(H,W,1)).astype(np.float32); g=g*np.array([1,1,1],np.float32)
bg=bg+cv2.GaussianBlur(g[...,0],(0,0),0.6)[...,None]*1.2
# contact shadow: feet line + soft ambient, only darkening
feet=np.zeros((H,W),np.float32); lb_=lg.astype(np.uint8); yb=int(np.nonzero(lg)[0].max())
f=(lb_>0)&(yy>yb-45); f=np.roll(f,5,0).astype(np.float32)
sd=0.30*np.clip(cv2.GaussianBlur(f,(0,0),7)*2.2,0,1)
cxs=np.nonzero(lg[yb-45:])[1]; cx=int(cxs.mean()); cy=yb-8
amb=np.zeros((H,W),np.float32); cv2.ellipse(amb,(cx,cy),(int(np.ptp(cxs)*0.55),16),0,0,360,1,-1); amb=0.09*cv2.GaussianBlur(amb,(0,0),16)/max(cv2.GaussianBlur(amb,(0,0),16).max(),1e-3)
dark=1-np.clip(sd+amb,0,0.4); out=bg*dark[...,None]
a=cv2.GaussianBlur(cv2.erode(mk8,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),0.7)
out=out*(1-a[...,None])+im*a[...,None]
Image.fromarray(np.clip(np.rint(out),0,255).astype(np.uint8)).save(f'{S}/fix/s7_new.png',optimize=True)
Image.fromarray(np.rint(a*255).astype(np.uint8)).save(f'{S}/fix/s7_alpha.png')
Image.fromarray((np.stack([sh,lg.astype(bool),np.zeros_like(sh)],-1)*255).astype(np.uint8)).save('/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0-n/fix/s7_masks.png')
