"""The outline of an object in a frame: what differs from the wall without the objects (as in fidelity.py), joined to the v5 mask."""
from rl import *
_bg={}
def seg(img,k,M,a5):
  if 'L' not in _bg:
    allm=np.zeros(a5.shape[:2],np.uint8)
    for m in M.values(): allm|=m.astype(np.uint8)
    _bg['L']=lab(cv2.GaussianBlur(cv2.inpaint(a5,cv2.dilate(allm,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),2))
  m=M[k].astype(np.uint8);d=np.sqrt(((lab(img)-_bg['L'])**2).sum(2));thr={'lamp':14}.get(k,7);s=((d>thr)&(cv2.dilate(m,np.ones((25,25),np.uint8))>0)).astype(np.uint8)
  ys,xs=np.nonzero(m);s[ys.max()+2:]=0;s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));n,lb=cv2.connectedComponents(s);keep=np.isin(lb,np.unique(lb[(m>0)&(s>0)]))&(s>0)
  keep=cv2.morphologyEx(keep.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0   # the silhouette: inlets where the object has the wall's colour are not outline
  cn,_=cv2.findContours(keep.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);g=np.zeros_like(s);cv2.drawContours(g,cn,-1,1,-1);return g>0
