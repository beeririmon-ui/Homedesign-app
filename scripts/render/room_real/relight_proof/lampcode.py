"""The wall lamp in code (as r2_lamp_a.py, for any lamp and view): code_lamp(img, mask, bulb, plate, stop_x=None, arm_until=None) -> (frame with the halo off the wall, frame with the code lamp)."""
from rl import *
def _mb(x,f,s): return cv2.GaussianBlur(x*(f[...,None] if x.ndim==3 else f),(0,0),s)/(np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)[...,None] if x.ndim==3 else np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3))
def code_lamp(a,m,bulb,e,stop_x=None,strength=.8,others=None):
  mu=m.astype(np.uint8);af=a.astype(np.float32);e=e.astype(np.float32);H,Wd=a.shape[:2];X=np.arange(Wd,dtype=np.float32)[None,:].repeat(H,0);Y=np.arange(H,dtype=np.float32)[:,None].repeat(Wd,1)
  ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();sc=(y1-y0)/155.
  free=(cv2.dilate(mu,np.ones((9,9),np.uint8))==0).astype(np.float32)
  if others is not None: free*=(cv2.dilate(others.astype(np.uint8),np.ones((9,9),np.uint8))==0)
  r=np.hypot(X-bulb[0],Y-bulb[1]-10*sc);far=((r>230*sc)&(r<520*sc)).astype(np.float32)*free
  if stop_x: far*=(X<stop_x)
  tone=np.clip(_mb(af,far,80)/np.maximum(_mb(e,far,80),1e-3),.8,1.25);ref=e*tone;lo_a=_mb(af,free,14*sc);lo_r=cv2.GaussianBlur(ref,(0,0),14*sc)
  k=strength*np.clip(1-(r-150*sc)/(70*sc),0,1)*(np.clip((stop_x-X)/40,0,1) if stop_x else 1);keep=.55*np.exp(-(r/(48*sc))**2);w=(k*(1-keep)*(1 if others is None else (cv2.dilate(others.astype(np.uint8),np.ones((9,9),np.uint8))==0)))[...,None];wall=af+w*(lo_r-lo_a);wall[m]=af[m]
  ysh=y0+(y1-y0)*.47;shade=m&(Y>ysh);arm=m&~shade;o=cv2.GaussianBlur(af,(0,0),.7);L=lab(o);l=L[...,0];hp=l-_mb(l,shade.astype(np.float32),5*sc);fall=np.exp(-(np.hypot(X-bulb[0],Y-bulb[1])/(38*sc))**2)
  gap=np.clip(hp/8,0,1);strand=np.clip(-hp/8,0,1);L[...,0]=np.where(shade,l*(1+.22*fall*gap-.16*strand*(1-.5*fall))+6*fall*gap,l);L[...,2]=np.where(shade,L[...,2]+6*fall*gap,L[...,2]);L[...,1]=np.where(shade,L[...,1]+1.5*fall*gap,L[...,1])
  u=np.clip((X-(x0+x1)/2)/((x1-x0)/2),-1,1);va=np.clip((Y-y0)/(ysh-y0),0,1);L[...,0]=np.where(arm,L[...,0]*(.90-.12*u-.10*va**2),L[...,0]);L[...,2]=np.where(arm,L[...,2]*.9,L[...,2]);o=cv2.cvtColor(L,cv2.COLOR_LAB2BGR)*255
  wl=wall.clip(0,255).astype(np.uint8);bg=cv2.GaussianBlur(cv2.inpaint(wl,cv2.dilate(mu,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),3).astype(np.float32)
  A=np.clip((cv2.GaussianBlur(mu.astype(np.float32),(0,0),1.0)-.5)*2,0,1)[...,None];out=wall.copy();out[m]=(o*A+bg*(1-A))[m];band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);out[band]=cv2.GaussianBlur(out,(0,0),.7)[band]
  return wl,out.clip(0,255).astype(np.uint8)
