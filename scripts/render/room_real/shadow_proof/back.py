"""Return one take to the frame. ECC registration on the crop; the take's low-frequency tone is matched to the frame on what is FAR from the
products (so a drift of the whole wall is removed and the shading next to a product stays); the take's pixels are used within about one object
width of the products and fade over ~70 px; then the products get their own pixels back by mask (the 1 px contour comes from the take).
usage: back.py <base.png> <out.png> zone=take ...   -> also a x2 before/after strip per zone"""
import sys
from sp import *
NEAR=dict(shelf=dict(shelfL=80,shelfR=80),rightw=dict(pitcher=85,jar=85,candles=45),right=dict(pitcher=85,jar=85,candles=45),left=dict(nvase=60,tray=30,sill=75))
VIEW=dict(shelf=[1190,420,1790,680],rightw=[1690,700,2100,970],right=[1690,700,2100,970],left=[560,620,1110,880])
def back(b,zone,gen,M):
  x0,y0,x1,y1=ZONE[zone];w,h=x1-x0,y1-y0;c=b[y0:y1,x0:x1].copy();q=cv2.resize(cv2.imread(gen),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)
  near=np.zeros((h,w),np.uint8)
  for k,r in NEAR[zone].items(): near|=cv2.dilate(M[k][y0:y1,x0:x1],cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
  G=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY);Mx=np.eye(2,3,dtype=np.float32)
  try:
    cc,Mx=cv2.findTransformECC(G(c),G(q),Mx,cv2.MOTION_AFFINE,(3,200,1e-6),None,5)
    if np.abs(Mx-np.eye(2,3)).max()>25 or np.abs(Mx-np.eye(2,3))[:,:2].max()>.02: Mx=np.eye(2,3,dtype=np.float32);cc='rejected'
    q=cv2.warpAffine(q,Mx,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
  except cv2.error: cc='fail'
  far=(cv2.dilate(near,np.ones((91,91),np.uint8))==0).astype(np.float32);sg=30
  r=cv2.GaussianBlur(c*far[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(q*far[...,None],(0,0),sg),1e-3);wt=cv2.GaussianBlur(far,(0,0),sg)
  # next to the products the ratio is carried in from the far field (normalised blur of the far-field ratio)
  r=np.where(wt[...,None]>.02,r,1);R2=cv2.GaussianBlur(r*(wt>.02)[...,None].astype(np.float32),(0,0),60)/np.maximum(cv2.GaussianBlur((wt>.02).astype(np.float32),(0,0),60),1e-3)[...,None]
  r=np.clip(np.where(wt[...,None]>.5,r,R2),.85,1.18);q=q*r
  al=cv2.GaussianBlur(near,(0,0),24).astype(np.float32)[...,None]/255;b[y0:y1,x0:x1]=c*(1-al)+q*al
  print(zone,gen.split('/')[-1],'ecc',round(cc,4) if isinstance(cc,float) else cc,'M',np.round(Mx,3).tolist(),'tone ratio',r.min().round(3),r.max().round(3))
if __name__=='__main__':
  base,out=sys.argv[1],sys.argv[2];v2=cv2.imread(O+'mb1--v2.png');b=cv2.imread(base).astype(np.float32);M=dict(np.load(S+'mb1-masks.npz'));prod=np.zeros(b.shape[:2],np.uint8)
  for k in M: prod|=M[k]
  for a in sys.argv[3:]:
    z,t=a.split('=');back(b,z,f'{S}{z}-{t}.png',M)
  prod=cv2.erode(prod,np.ones((3,3),np.uint8))   # the 1 px contour is a mix of product and the OLD background: it comes from the take
  pm=cv2.GaussianBlur(prod,(0,0),.7).astype(np.float32)[...,None]/255;b=b*(1-pm)+v2*pm;b8=b.clip(0,255).astype(np.uint8);b8[prod>127]=v2[prod>127]
  cv2.imwrite(out,b8);print('product pixels changed:',int((np.abs(b8.astype(int)-v2).max(2)[prod>127]>0).sum()))
  for a in sys.argv[3:]:
    z,t=a.split('=');q=VIEW[z];cv2.imwrite(f'{S}x2-{z}-{t}.jpg',cv2.resize(np.vstack([v2[q[1]:q[3],q[0]:q[2]],b8[q[1]:q[3],q[0]:q[2]]]),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),[1,90])
