"""Variant A, code only: each product harmonised in place in mb1--v5 (no shape change). Steps per object: (1) soften to the grain of the painted room,
(2) tint towards the wall beside it, (3) shading by the light sheet: window side (left in MB1) lighter, far side and underside darker, only as far as the measured
left-right difference is short of the target, (4) warm light from the wall lamp on the faces that look at it, (5) light wrap: the last 1.5-3 px of the object fade
into the wall colour. Writes relight/a.png (whole frame) and relight/a-params.json."""
from rl import *
a=cv2.imread(O+'mb1--v5.png');M=now_masks();out=a.astype(np.float32);H,Wd=a.shape[:2];X=np.arange(Wd,dtype=np.float32)[None,:].repeat(H,0);Y=np.arange(H,dtype=np.float32)[:,None].repeat(Wd,1)
allm=np.zeros((H,Wd),np.uint8)
for m in M.values(): allm|=m.astype(np.uint8)
bg=cv2.GaussianBlur(cv2.inpaint(a,cv2.dilate(allm,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),3).astype(np.float32)   # the wall without the objects
LAMP=(1880.,505.)                                       # the bulb of the right wall lamp
P=dict(shelfL=dict(grain=2.4,dl=16,under=.10,lamp=0,wrap=1.2),shelfR=dict(grain=1.8,dl=16,under=.10,lamp=.03,wrap=1.2),pitcher=dict(grain=3.3,dl=16,under=.12,lamp=.07,wrap=1.2),
       jar=dict(grain=3.3,dl=16,under=.12,lamp=.05,wrap=1.2),lamp=dict(grain=8.0,dl=14,under=0,lamp=0,wrap=1.0))
def grain(img,inner):
  g=cv2.cvtColor(img.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);return 1.4826*float(np.median(np.abs((g-cv2.GaussianBlur(g,(0,0),1.0))[inner])))
rep={}
for k,m in M.items():
  p=P[k];mu=m.astype(np.uint8);ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();w,h=x1-x0+1,y1-y0+1;inner=cv2.erode(mu,np.ones((7,7),np.uint8))>0
  o=out.copy()
  # 1 soften
  sg=0
  for s in np.arange(.3,2.01,.1):
    b=cv2.GaussianBlur(out,(0,0),float(s))
    if grain(b,inner)<=p['grain']: sg=float(s);break
  if sg or grain(out,inner)>p['grain']: o=cv2.GaussianBlur(out,(0,0),sg or 2.0)
  # 2 tint: a tenth of the wall's colour cast at the object's own luminance
  ring=(cv2.dilate(mu,np.ones((61,61),np.uint8))>0)&(cv2.dilate(allm,np.ones((13,13),np.uint8))==0)&(Y<y1-4);wc=bg[ring].mean(0);wc=wc/wc.mean()
  o=o*(1-.10)+o.mean(2,keepdims=True)*wc*.10
  # 3 shading
  l=lab(o)[...,0];lo=cv2.GaussianBlur(l*mu,(0,0),w*.08)/np.maximum(cv2.GaussianBlur(mu.astype(np.float32),(0,0),w*.08),1e-3)
  d0=float(lo[inner&(X<x0+w*.33)].mean()-lo[inner&(X>x1-w*.33)].mean());Lm=float(l[inner].mean())
  row0=np.where(mu.any(1),mu.argmax(1),0).astype(np.float32);row1=np.where(mu.any(1),Wd-1-mu[:,::-1].argmax(1),0).astype(np.float32)
  u=np.clip((X-(x0+x1)/2)/(w/2),-1,1);v=np.clip((Y-y0)/h,0,1)
  kx=float(np.clip((p['dl']-d0)/(1.3*max(Lm,1)),0,.25));G=1-kx*u-p['under']*np.clip((v-.72)/.28,0,1)**1.5
  o=o*G[...,None]
  # 4 the lamp: warm, on the faces that look at it
  if p['lamp']:
    cx,cy=(x0+x1)/2,(y0+y1)/2;dx,dy=LAMP[0]-cx,LAMP[1]-cy;n=np.hypot(dx,dy);face=np.clip(((X-cx)/(w/2))*dx/n+((Y-cy)/(h/2))*dy/n,0,1)
    o=o*(1+p['lamp']*face[...,None]*np.array([.55,.9,1.25],np.float32))
  # 5 light wrap
  A=cv2.GaussianBlur(mu.astype(np.float32),(0,0),p['wrap']);A=np.clip((A-.5)*2,0,1)[...,None]
  res=o*A+bg*(1-A);out[m]=res[m]
  band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);out[band]=cv2.GaussianBlur(out,(0,0),.7)[band]
  rep[k]=dict(soften_sigma=round(sg,2),shade_kx=round(kx,3),dL_before=round(d0,1),**p)
out=out.clip(0,255).astype(np.uint8);cv2.imwrite(W+'a.png',out);json.dump(rep,open(W+'a-params.json','w'),indent=1);print(rep)
ch=(np.abs(out.astype(int)-a).max(2)>0);print('changed outside masks+3px:',int((ch&(cv2.dilate(allm,np.ones((7,7),np.uint8))==0)).sum()))
q=[1230,380,1980,940];cv2.imwrite(W+'t_a.jpg',np.vstack([cv2.resize(x[q[1]:q[3],q[0]:q[2]],None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC) for x in (a,out)]),[1,88])
