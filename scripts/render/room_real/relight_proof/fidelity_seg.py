"""The outline (closed silhouette) of an object in a frame: what differs from the wall of THAT frame without its objects (inpainted over the v5 masks), joined to the v5 mask.
(Round 2 used the v5 wall for every frame; that fails where the wall itself was repainted, e.g. round a lamp whose halo left.)"""
from rl import *
def seg(img,k,M,a5=None,view='mb1'):
  allm=np.zeros(img.shape[:2],np.uint8)
  m=M[k].astype(np.uint8);ys,xs=np.nonzero(m);y0,y1,x0,x1=max(ys.min()-60,0),ys.max()+60,max(xs.min()-60,0),xs.max()+60
  for v in M.values(): allm|=v.astype(np.uint8)
  sub=img[y0:y1,x0:x1];bg=lab(cv2.GaussianBlur(cv2.inpaint(sub,cv2.dilate(allm[y0:y1,x0:x1],np.ones((9,9),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),2))
  d=np.zeros(img.shape[:2],np.float32);d[y0:y1,x0:x1]=np.sqrt(((lab(sub)-bg)**2).sum(2));thr=14 if k.startswith('lamp') else 7;s=((d>thr)&(cv2.dilate(m,np.ones((25,25),np.uint8))>0)).astype(np.uint8)
  s[ys.max()+2:]=0;s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));n,lb=cv2.connectedComponents(s);keep=np.isin(lb,np.unique(lb[(m>0)&(s>0)]))&(s>0)
  keep=cv2.morphologyEx(keep.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0
  cn,_=cv2.findContours(keep.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);g=np.zeros_like(s);cv2.drawContours(g,cn,-1,1,-1);return g>0
