"""Weave of the wall lamp's shade by structure, at 4x frame scale: the seller cut registered on the take (ECC affine), then inside the shade
(1) the bright gaps between the strands counted as blobs, (2) the histogram of strand directions (structure of the gradient, 12 bins), (3) how much of the seller's gap mask is gap in the take.
weave(take_bgr_4x, box_4x) -> dict. Holds when gap count is within +-25 % of the seller's, direction cosine >= 0.90 and gap overlap (IoU) >= 0.30."""
from rl import *
def _struct(g,m):
  lo=cv2.GaussianBlur(g,(0,0),10);hp=g-lo;sd=float(hp[m].std())+1e-3;gap=((hp>.35*sd)&m).astype(np.uint8);gap=cv2.morphologyEx(gap,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
  n,lb,st,_=cv2.connectedComponentsWithStats(gap);cnt=int((st[1:,4]>=25).sum());gx=cv2.Sobel(cv2.GaussianBlur(g,(0,0),2),cv2.CV_32F,1,0);gy=cv2.Sobel(cv2.GaussianBlur(g,(0,0),2),cv2.CV_32F,0,1)
  ang=(np.arctan2(gy,gx)[m]%np.pi);w=np.hypot(gx,gy)[m];h,_=np.histogram(ang,bins=12,range=(0,np.pi),weights=w);return cnt,h/max(h.sum(),1e-6),gap>0
def weave(take4,box4,cutname='lamp',shade_from=.47,flip=False):
  c=cv2.imread(C71+'cut/'+cutname+'.png',-1);ys,xs=np.nonzero(c[...,3]>128);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1]
  if flip: c=c[:,::-1].copy()
  b=box4;p=40;r=cv2.copyMakeBorder(cv2.resize(c,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA),p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0));crop=take4[b[1]-p:b[3]+p,b[0]-p:b[2]+p]
  g1=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY).astype(np.float32);g0=cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
  try: cc,wm=cv2.findTransformECC(g1,g0,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-5),(cv2.erode(r[...,3],np.ones((9,9),np.uint8))>128).astype(np.uint8)*255,9)
  except cv2.error: cc=0
  rw=cv2.warpAffine(r,wm,(r.shape[1],r.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP);al=rw[...,3]>128;ys,xs=np.nonzero(al);m=al.copy();m[:int(ys.min()+(ys.max()-ys.min())*shade_from)]=False;m=cv2.erode(m.astype(np.uint8),np.ones((9,9),np.uint8))>0
  n0,h0,G0=_struct(cv2.cvtColor(rw[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32),m);n1,h1,G1=_struct(g1,m)
  out=dict(ecc=round(float(cc),3),gaps_seller=n0,gaps_take=n1,gap_ratio=round(n1/max(n0,1),2),direction_cos=round(float(h0@h1/np.linalg.norm(h0)/np.linalg.norm(h1)),3),gap_iou=round(float((G0&G1).sum()/max((G0|G1).sum(),1)),3))
  out['holds']=bool(.75<=out['gap_ratio']<=1.25 and out['direction_cos']>=.9 and out['gap_iou']>=.3);return out
if __name__=='__main__':
  a5=cv2.imread(O+'mb1--v5.png');q=[1670,348,2090,584];B=[1817,396,1942,553];b4=[(B[0]-q[0])*4,(B[1]-q[1])*4,(B[2]-q[0])*4,(B[3]-q[1])*4]
  up=lambda x: cv2.resize(x,((q[2]-q[0])*4,(q[3]-q[1])*4),interpolation=cv2.INTER_CUBIC)
  print('v5 (seller pixels)',weave(up(a5[q[1]:q[3],q[0]:q[2]]),b4));print('code lamp',weave(up(cv2.imread(W+'r2-lamp-a.png')[q[1]:q[3],q[0]:q[2]]),b4))
  t=cv2.imread(W+'r2-lamp-1.png');print('model lamp-1 (rejected by eye)',weave(cv2.resize(t,((q[2]-q[0])*4,(q[3]-q[1])*4),interpolation=cv2.INTER_AREA),b4))
